import re

from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework.test import APITestCase

CONFIRM = "/api/auth/password-reset/confirm/"


@override_settings(FRONTEND_BASE_URL="http://app.test", EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class PasswordResetTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user("carol", "carol@example.com", "OldPass#12345")

    def request_reset(self, email="carol@example.com", url="/api/auth/password-reset/request/"):
        return self.client.post(url, {"email": email}, format="json")

    def link_params(self):
        m = re.search(r"uid=([^&\s]+)&token=([^\s]+)", mail.outbox[-1].body)
        return m.group(1), m.group(2)

    def uid_token(self):
        return urlsafe_base64_encode(force_bytes(self.user.pk)), default_token_generator.make_token(self.user)

    def test_request_existing_email_sends_one_mail_with_link(self):
        r = self.request_reset()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("http://app.test/reset-password?uid=", mail.outbox[0].body)

    def test_request_unknown_email_same_response_no_mail(self):
        known = self.request_reset()
        unknown = self.request_reset("nobody@example.com")
        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(known.data, unknown.data)
        self.assertEqual(len(mail.outbox), 1)

    def test_request_invalid_email_400(self):
        self.assertEqual(self.request_reset("not-an-email").status_code, 400)

    def test_legacy_endpoint_is_alias(self):
        r = self.request_reset(url="/api/reset_password/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)

    def test_confirm_valid_token_changes_password(self):
        self.request_reset()
        uid, token = self.link_params()
        r = self.client.post(CONFIRM, {
            "uid": uid, "token": token,
            "new_password": "BrandNew#98765", "confirm_password": "BrandNew#98765"}, format="json")
        self.assertEqual(r.status_code, 200)
        old = self.client.post("/api/login/", {"username": "carol", "password": "OldPass#12345"}, format="json")
        new = self.client.post("/api/login/", {"username": "carol", "password": "BrandNew#98765"}, format="json")
        self.assertEqual(old.status_code, 401)
        self.assertEqual(new.status_code, 200)

    def test_token_is_single_use(self):
        self.request_reset()
        uid, token = self.link_params()
        body = {"uid": uid, "token": token, "new_password": "BrandNew#98765"}
        self.assertEqual(self.client.post(CONFIRM, body, format="json").status_code, 200)
        body["new_password"] = "Another#98765x"
        self.assertEqual(self.client.post(CONFIRM, body, format="json").status_code, 400)

    def test_invalid_token_and_uid_rejected(self):
        uid, _ = self.uid_token()
        r = self.client.post(CONFIRM, {"uid": uid, "token": "bad-token", "new_password": "BrandNew#98765"}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.client.post(CONFIRM, {"uid": "!!", "token": "x", "new_password": "BrandNew#98765"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("OldPass#12345"))

    def test_expired_token_rejected(self):
        uid, token = self.uid_token()
        with override_settings(PASSWORD_RESET_TIMEOUT=-1):
            r = self.client.post(CONFIRM, {"uid": uid, "token": token, "new_password": "BrandNew#98765"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_weak_or_mismatched_password_rejected(self):
        uid, token = self.uid_token()
        weak = self.client.post(CONFIRM, {"uid": uid, "token": token, "new_password": "123"}, format="json")
        mismatch = self.client.post(CONFIRM, {
            "uid": uid, "token": token,
            "new_password": "BrandNew#98765", "confirm_password": "different"}, format="json")
        self.assertEqual(weak.status_code, 400)
        self.assertEqual(mismatch.status_code, 400)

    def test_request_is_throttled(self):
        codes = [self.request_reset().status_code for _ in range(11)]
        self.assertEqual(codes[:10], [200] * 10)
        self.assertEqual(codes[10], 429)
