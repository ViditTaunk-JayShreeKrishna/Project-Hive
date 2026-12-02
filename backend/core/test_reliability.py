from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.conf import settings
from rest_framework.test import APITestCase

from core import recommender


class RecommenderCacheTests(APITestCase):
    def setUp(self):
        User.objects.create_user("dave", "d@example.com", "pass12345!")
        res = self.client.post("/api/login/", {"username": "dave", "password": "pass12345!"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + res.data["access"])
        recommender._assets = None

    def test_assets_loaded_once_across_requests(self):
        with patch("core.recommender.joblib.load", wraps=recommender.joblib.load) as load, \
                patch("core.recommender.pd.read_csv", wraps=recommender.pd.read_csv) as read:
            bodies = []
            for _ in range(3):
                r = self.client.post("/api/suggest/", {"skills": ["Python"], "interests": ["AI"], "difficulty": "Easy"}, format="json")
                self.assertEqual(r.status_code, 200)
                bodies.append(r.data)
            self.assertEqual(load.call_count, 1)
            self.assertEqual(read.call_count, 1)
        self.assertEqual(bodies[0], bodies[1])
        self.assertEqual(len(bodies[0]["projects"]), 5)

    def test_output_matches_original_algorithm(self):
        import joblib
        import pandas as pd
        tfidf, _ = joblib.load(recommender.MODEL_PATH)
        df = pd.read_csv(recommender.CSV_PATH)
        df["c"] = df["skills"] + " " + df["interests"] + " " + df["difficulty"]
        scores = (tfidf.transform(df["c"]) * tfidf.transform(["Python AI Easy"]).T).toarray().flatten()
        expected = df.iloc[scores.argsort()[-5:][::-1]]["project_title"].tolist()
        self.assertEqual(recommender.top_titles("Python AI Easy"), expected)

    def test_suggest_requires_auth_and_validates(self):
        r = self.client.post("/api/suggest/", {"skills": "Python"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.client.credentials()
        self.assertEqual(self.client.post("/api/suggest/", {}, format="json").status_code, 401)

    def test_suggest_error_does_not_leak(self):
        with patch("core.views.top_titles", side_effect=RuntimeError("secret path /etc")):
            r = self.client.post("/api/suggest/", {"skills": []}, format="json")
        self.assertEqual(r.status_code, 500)
        self.assertNotIn("secret", str(r.data))


class GenerationHardeningTests(APITestCase):
    def setUp(self):
        cache.clear()
        User.objects.create_user("erin", "e@example.com", "pass12345!")
        res = self.client.post("/api/login/", {"username": "erin", "password": "pass12345!"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + res.data["access"])

    def gen(self, body):
        return self.client.post("/api/generate-project-details/", body, format="json")

    @patch("core.views.call_gemini", return_value="ok")
    def test_input_limits(self, _):
        self.assertEqual(self.gen({"title": "   "}).status_code, 400)
        self.assertEqual(self.gen({"title": "x" * 256}).status_code, 400)
        self.assertEqual(self.gen({"title": "A", "skills": ["s"] * 31}).status_code, 400)
        self.assertEqual(self.gen({"title": "A", "skills": ["s" * 51]}).status_code, 400)
        self.assertEqual(self.gen({"title": "A", "skills": [1]}).status_code, 400)
        self.assertEqual(self.gen({"title": "A", "skills": ["Python"]}).status_code, 200)

    @patch("core.views.call_gemini", return_value="ok")
    def test_generation_is_throttled(self, _):
        codes = [self.gen({"title": "A"}).status_code for _ in range(21)]
        self.assertEqual(codes[:20], [200] * 20)
        self.assertEqual(codes[20], 429)


class SecurityConfigTests(APITestCase):
    def test_middleware_has_no_duplicates(self):
        self.assertEqual(len(settings.MIDDLEWARE), len(set(settings.MIDDLEWARE)))

    def test_csrf_origins_match_cors_origins(self):
        self.assertEqual(settings.CSRF_TRUSTED_ORIGINS, settings.CORS_ALLOWED_ORIGINS)
