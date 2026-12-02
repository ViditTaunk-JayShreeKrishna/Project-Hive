from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from rest_framework.test import APITestCase

from .models import Project


class ProjectPersistenceTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.alice = User.objects.create_user("alice", "a@example.com", "pass12345!")
        self.bob = User.objects.create_user("bob", "b@example.com", "pass12345!")

    def login(self, username):
        res = self.client.post("/api/login/", {"username": username, "password": "pass12345!"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + res.data["access"])

    @patch("core.views.call_gemini", return_value="# Plan")
    def test_generate_persists_with_real_id(self, _):
        self.login("alice")
        r1 = self.client.post("/api/generate-project-details/", {"title": "A", "skills": ["Python"]}, format="json")
        r2 = self.client.post("/api/generate-project-details/", {"title": "B", "skills": []}, format="json")
        self.assertEqual(r1.status_code, 200)
        self.assertNotEqual(r1.data["project_id"], r2.data["project_id"])
        self.assertEqual(r1.data["id"], r1.data["project_id"])
        p = Project.objects.get(pk=r1.data["project_id"])
        self.assertEqual(p.user, self.alice)
        self.assertEqual(p.title, "A")
        self.assertEqual(p.input_skills, ["Python"])
        self.assertIsNotNone(p.created_at)

    def test_generate_requires_auth(self):
        r = self.client.post("/api/generate-project-details/", {"title": "A"}, format="json")
        self.assertEqual(r.status_code, 401)

    @patch("core.views.call_gemini", return_value="x")
    def test_generate_validation(self, _):
        self.login("alice")
        self.assertEqual(self.client.post("/api/generate-project-details/", {}, format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/generate-project-details/", {"title": "A", "skills": "py"}, format="json").status_code, 400)

    @patch("core.views.call_gemini", side_effect=RuntimeError("secret upstream detail"))
    def test_generate_failure_is_safe_and_not_saved(self, _):
        self.login("alice")
        r = self.client.post("/api/generate-project-details/", {"title": "A"}, format="json")
        self.assertEqual(r.status_code, 502)
        self.assertNotIn("secret", str(r.data))
        self.assertEqual(Project.objects.count(), 0)

    def test_list_returns_only_owned_and_paginated(self):
        for i in range(12):
            Project.objects.create(user=self.alice, title=f"a{i}", description="d")
        Project.objects.create(user=self.bob, title="b", description="d")
        self.login("alice")
        r = self.client.get("/api/projects/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["count"], 12)
        self.assertEqual(len(r.data["results"]), 10)
        self.assertTrue(all(p["title"].startswith("a") for p in r.data["results"]))

    def test_other_users_project_is_404(self):
        p = Project.objects.create(user=self.bob, title="b", description="d")
        self.login("alice")
        self.assertEqual(self.client.get(f"/api/projects/{p.id}/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/project/{p.id}/").status_code, 404)

    def test_owner_can_retrieve(self):
        p = Project.objects.create(user=self.alice, title="a", description="d")
        self.login("alice")
        r = self.client.get(f"/api/projects/{p.id}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["title"], "a")

    def test_list_requires_auth(self):
        self.assertEqual(self.client.get("/api/projects/").status_code, 401)
