"""End-to-end API smoke tests (test database; no network, no LLM calls)."""
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from users.models import VerificationCode

PW = "correct-horse-1"


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class ApiFlow(TestCase):
    def register(self, username="ana", email="ana@example.com"):
        c = APIClient()
        r = c.post("/api/users/register/", {"username": username, "email": email, "password": PW, "password_confirm": PW}, format="json")
        assert r.status_code == 200, r.content
        code = VerificationCode.objects.filter(email=email, verification_type="registration", is_used=False).latest("created_at")
        r = c.post("/api/users/verify-email/", {"verification_code": code.code, "verification_id": code.id}, format="json")
        assert r.status_code == 201, r.content
        c.credentials(HTTP_AUTHORIZATION="Token " + r.json()["token"])
        return c, r.json()

    def test_register_verify_login_logout(self):
        c, body = self.register()
        assert body["username"] == "ana"
        r = APIClient().post("/api/users/login/", {"username": "ana", "password": PW}, format="json")
        assert r.status_code == 200 and r.json()["token"]
        assert APIClient().post("/api/users/login/", {"username": "ana", "password": "wrong-pass-1"}, format="json").status_code == 401
        assert c.post("/api/users/logout/").status_code == 200

    def test_registration_validation(self):
        c = APIClient()
        r = c.post("/api/users/register/", {"username": "a", "email": "not-an-email", "password": PW, "password_confirm": "different-1"}, format="json")
        assert r.status_code == 400
        self.register()
        r = c.post("/api/users/register/", {"username": "ana", "email": "other@example.com", "password": PW, "password_confirm": PW}, format="json")
        assert r.status_code == 400 and "already exists" in r.json()["error"]

    def test_wrong_verification_code_is_rejected(self):
        c = APIClient()
        c.post("/api/users/register/", {"username": "bob", "email": "bob@example.com", "password": PW, "password_confirm": PW}, format="json")
        assert c.post("/api/users/verify-email/", {"verification_code": "000000x"}, format="json").status_code == 400

    def test_org_and_interview_crud_and_permissions(self):
        org_client, _ = self.register()
        r = org_client.post("/api/organization/create-org/", {"email": "ana@example.com", "orgname": "Acme", "address": "1 Road", "photo": "x.png", "Description": "d"}, format="json")
        assert r.status_code == 201, r.content
        assert org_client.post("/api/organization/create-org/", {"email": "ana@example.com", "orgname": "Acme", "address": "1", "photo": "p", "Description": "d"}, format="json").status_code == 400
        payload = {"post": "Backend dev", "desc": "d", "experience": 2, "submissionDeadline": "2030-01-01T00:00:00Z", "startTime": "2030-01-02T00:00:00Z",
                   "endTime": "2030-01-03T00:00:00Z", "duration": 45, "questions": [{"question": "What is HTTP?", "answer": "A protocol"}],
                   "dsa_topics": [{"topic": "Arrays", "difficulty": "Easy", "number_of_questions": 2}]}
        r = org_client.post("/api/interview/create-interview/", payload, format="json")
        assert r.status_code == 201, r.content
        iid = r.json()["id"]
        assert org_client.get(f"/api/interview/get-interview/{iid}/").status_code == 200
        assert org_client.get("/api/interview/get-interviews/").status_code == 200

        other, _ = self.register("bob", "bob@example.com")  # a user who is not an organization
        assert other.post("/api/interview/create-interview/", payload, format="json").status_code == 403
        assert APIClient().post("/api/interview/create-interview/", payload, format="json").status_code == 401
        assert other.delete(f"/api/interview/delete-interview/{iid}/").status_code in (403, 404)
        assert org_client.delete(f"/api/interview/delete-interview/{iid}/").status_code in (200, 204)
