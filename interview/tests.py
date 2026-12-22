"""Authorization, scoring-flow and AI-proxy tests. No network and no real LLM: AI classes are replaced by fakes."""
import os
import subprocess
import sys
from unittest import mock

from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from interview.models import Application, InterviewSession, SessionQuestion
from organization.models import organization
from utils import llm
from utils.request_models import EvaluationResult, FinalEvaluationResponse, FollowUpDecision

PINATA = "https://gateway.pinata.cloud/ipfs/bafyexample"
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def client_for(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.get_or_create(user=user)[0].key)
    return c


class FakeEvaluator:
    score = 8.0

    def evaluate(self, req):
        return EvaluationResult(score=self.score, feedback="ok", reasoning="because")


class BrokenEvaluator:
    def evaluate(self, req):
        raise RuntimeError("provider down")


class NoFollowUp:
    def evaluate(self, req):
        return FollowUpDecision(needs_followup=False, followup_question=None)


class FakeFinal:
    def evaluate(self, req):
        return FinalEvaluationResponse(overall_score=7.5, overall_feedback="good", strengths="s", recommendation="HIRE")


class World(TestCase):
    """An organisation with one interview (2 questions), an approved candidate and a bystander."""

    def setUp(self):
        self.org_user = User.objects.create_user("org", "o@example.com", "pw-pw-pw-1")
        self.cand = User.objects.create_user("cand", "c@example.com", "pw-pw-pw-1")
        self.other = User.objects.create_user("other", "x@example.com", "pw-pw-pw-1")
        self.rival = User.objects.create_user("rival_org", "r@example.com", "pw-pw-pw-1")
        organization.objects.create(org=self.org_user, orgname="Acme", address="1 Rd", photo="p", Description="d")
        organization.objects.create(org=self.rival, orgname="Rival", address="2 Rd", photo="p", Description="d")
        self.org_c, self.cand_c, self.other_c, self.rival_c = map(client_for, (self.org_user, self.cand, self.other, self.rival))
        r = self.org_c.post("/api/interview/create-interview/", {
            "post": "Backend dev", "desc": "d", "experience": 2, "submissionDeadline": "2030-01-01T00:00:00Z",
            "startTime": "2030-01-02T00:00:00Z", "endTime": "2030-01-03T00:00:00Z", "duration": 45,
            "questions": [{"question": "What is HTTP?", "answer": "SECRET-ANSWER-1"}, {"question": "What is TCP?", "answer": "SECRET-ANSWER-2"}],
            "dsa_topics": [{"topic": "Arrays", "difficulty": "Easy", "number_of_questions": 1}],
        }, format="json")
        assert r.status_code == 201, r.content
        self.iid = r.json()["id"]
        self.topic_id = r.json()["dsa_topics"][0]["id"]

    def apply(self, client=None):
        with mock.patch("interview.views.ApplyInterviewAPIView._extract_text_from_url", return_value=None):
            r = (client or self.cand_c).post(f"/api/interview/apply-interview/{self.iid}/", {"resume_url": PINATA}, format="json")
        assert r.status_code == 201, r.content
        return r.json()["id"]

    def approved_session(self):
        app_id = self.apply()
        assert self.org_c.put(f"/api/interview/update-application/{app_id}/").json()["approved"] is True
        r = self.cand_c.post(f"/api/interview/interview-session-initializer/{self.iid}/")
        assert r.status_code == 200, r.content
        return r.json()["session_id"]


class Authorization(World):
    def test_candidates_never_see_the_answer_key(self):
        assert "SECRET-ANSWER" not in self.cand_c.get(f"/api/interview/get-interview/{self.iid}/").content.decode()
        assert "SECRET-ANSWER-1" in self.org_c.get(f"/api/interview/get-interview/{self.iid}/").content.decode()

    def test_candidate_cannot_approve_their_own_application(self):
        app_id = self.apply()
        assert self.cand_c.put(f"/api/interview/update-application/{app_id}/").status_code == 403
        assert self.rival_c.put(f"/api/interview/update-application/{app_id}/").status_code == 403
        assert Application.objects.get(id=app_id).approved is False

    def test_unapproved_candidate_cannot_start_a_session(self):
        self.apply()
        assert self.cand_c.post(f"/api/interview/interview-session-initializer/{self.iid}/").status_code == 403

    def test_applications_and_leaderboard_are_for_the_owning_org_only(self):
        self.apply()
        for url in (f"/api/interview/get-applications/{self.iid}/", f"/api/interview/leaderboard/{self.iid}/"):
            assert self.org_c.get(url).status_code == 200
            assert self.cand_c.get(url).status_code == 403
            assert self.rival_c.get(url).status_code == 403

    def test_only_the_candidate_can_answer_or_score_their_session(self):
        sid = self.approved_session()
        with mock.patch("utils.Evaluator.Evaluator", FakeEvaluator), mock.patch("utils.FollowUpdecider.FollowUpDecider", NoFollowUp):
            assert self.other_c.post(f"/api/interview/interview-session/{sid}/", {"answer": "hi"}, format="json").status_code == 403
            assert self.org_c.post(f"/api/interview/interview-session/{sid}/", {"answer": "hi"}, format="json").status_code == 403
        url = f"/api/interview/add-dsa-scores/{sid}/{self.topic_id}/"
        assert self.other_c.post(url, {"score": 10, "code": "x"}, format="json").status_code == 403
        assert self.cand_c.post(url, {"score": 7, "code": "x"}, format="json").status_code == 201
        assert self.other_c.get(f"/api/interview/get-dsa-questions/{sid}/").status_code == 403

    def test_session_result_is_visible_to_candidate_and_org_only(self):
        sid = self.approved_session()
        url = f"/api/interview/get-session-result/{sid}/"
        assert self.cand_c.get(url).status_code == 200 and self.org_c.get(url).status_code == 200
        assert self.other_c.get(url).status_code == 403 and self.rival_c.get(url).status_code == 403

    def test_resume_url_must_come_from_our_upload_gateway(self):
        for bad in ("http://169.254.169.254/latest/meta-data/", "http://localhost:8000/admin/", "file:///etc/passwd", "https://evil.example/x.pdf"):
            r = self.cand_c.post(f"/api/interview/apply-interview/{self.iid}/", {"resume_url": bad}, format="json")
            assert r.status_code == 400, bad
        assert not Application.objects.exists()


class InterviewFlow(World):
    def answer(self, sid, text="an answer"):
        return self.cand_c.post(f"/api/interview/interview-session/{sid}/", {"answer": text}, format="json")

    def test_full_interview_with_fake_llm(self):
        sid = self.approved_session()
        with mock.patch("utils.Evaluator.Evaluator", FakeEvaluator), mock.patch("utils.FollowUpdecider.FollowUpDecider", NoFollowUp), \
                mock.patch("utils.FinalEvaluator.FinalEvaluator", FakeFinal):
            first = self.answer(sid).json()
            assert first == {"current_question": "What is TCP?", "completed": False}
            assert self.answer(sid).json() == {"completed": True}
        s = InterviewSession.objects.get(id=sid)
        assert (s.status, s.score, s.recommendation) == ("completed", 7.5, "HIRE")
        assert sorted(SessionQuestion.objects.filter(session=s).values_list("score", flat=True)) == [8.0, 8.0]
        assert self.answer(sid).json()["completed"] is True  # cannot answer again

    def test_unavailable_evaluator_records_no_score_instead_of_inventing_one(self):
        sid = self.approved_session()
        with mock.patch("utils.Evaluator.Evaluator", BrokenEvaluator), mock.patch("utils.FollowUpdecider.FollowUpDecider", NoFollowUp):
            assert self.answer(sid).status_code == 200
        sq = SessionQuestion.objects.filter(session_id=sid).order_by("id").first()
        assert sq.score is None and sq.feedback == "Evaluation unavailable."

    def test_out_of_range_model_score_is_rejected_not_clamped_to_five(self):
        from utils import Evaluator as ev

        class Chain:
            def __or__(self, other):
                return self

            def __ror__(self, other):
                return self

            def invoke(self, _):
                return {"score": 11, "feedback": "f", "reasoning": "r"}

        e = ev.Evaluator.__new__(ev.Evaluator)
        e.prompt, e.llm, e.output_parser = Chain(), Chain(), mock.Mock(get_format_instructions=lambda: "")
        req = mock.Mock(position="p", experience="1", conversation_context=[], question="q", expected_answer="a")
        with self.assertRaises(ValueError):
            e.evaluate(req)

    def test_overlong_answer_is_rejected(self):
        sid = self.approved_session()
        assert self.answer(sid, "x" * 4001).status_code == 400


@override_settings(AI_MAX_PROMPT_CHARS=50, UPLOAD_MAX_BYTES=100, PINATA_JWT="test-jwt-not-real")
class AiProxy(World):
    def setUp(self):
        super().setUp()
        from django.core.cache import cache
        cache.clear()  # throttle counters live in the cache and would leak between tests

    def test_requires_login(self):
        assert APIClient().post("/api/ai/complete/", {"prompt": "hi"}, format="json").status_code == 401
        assert APIClient().post("/api/ai/upload/").status_code == 401

    def test_complete_validates_and_returns_content(self):
        assert self.cand_c.post("/api/ai/complete/", {}, format="json").status_code == 400
        assert self.cand_c.post("/api/ai/complete/", {"prompt": "x" * 51}, format="json").status_code == 413
        with mock.patch("utils.llm.complete", return_value="hello") as m:
            r = self.cand_c.post("/api/ai/complete/", {"prompt": "hi", "temperature": 7}, format="json")
        assert r.status_code == 200 and r.json() == {"content": "hello"}
        assert m.call_args.kwargs["temperature"] == 1.0  # clamped

    def test_complete_hides_provider_errors(self):
        with mock.patch("utils.llm.complete", side_effect=RuntimeError("gsk_SECRET leaked in message")):
            r = self.cand_c.post("/api/ai/complete/", {"prompt": "hi"}, format="json")
        assert r.status_code == 502 and "gsk_" not in r.content.decode()
        with mock.patch("utils.llm.complete", side_effect=llm.LLMUnavailable()):
            assert self.cand_c.post("/api/ai/complete/", {"prompt": "hi"}, format="json").status_code == 503

    def test_complete_is_rate_limited(self):
        from rest_framework.throttling import SimpleRateThrottle

        with mock.patch.dict(SimpleRateThrottle.THROTTLE_RATES, {"ai": "2/min"}), mock.patch("utils.llm.complete", return_value="x"):
            codes = [self.cand_c.post("/api/ai/complete/", {"prompt": "hi"}, format="json").status_code for _ in range(4)]
        assert codes[:2] == [200, 200] and 429 in codes, codes

    def test_upload_checks_type_size_and_hides_key(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        def post(name, data, ctype):
            return self.cand_c.post("/api/ai/upload/", {"file": SimpleUploadedFile(name, data, content_type=ctype)}, format="multipart")

        assert post("a.exe", b"MZ", "application/x-msdownload").status_code == 415
        assert post("a.png", b"x" * 101, "image/png").status_code == 413
        resp = mock.Mock(ok=True, json=lambda: {"IpfsHash": "bafyok"})
        with mock.patch("interview.ai_proxy.requests.post", return_value=resp) as m:
            r = post("a.png", b"png-bytes", "image/png")
        assert r.status_code == 201 and r.json()["url"].endswith("/ipfs/bafyok")
        assert m.call_args.kwargs["headers"]["Authorization"] == "Bearer test-jwt-not-real"
        with mock.patch("interview.ai_proxy.requests.post", side_effect=OSError("boom")):
            assert post("a.png", b"png", "image/png").status_code == 502

    @override_settings(PINATA_JWT="")
    def test_upload_unconfigured(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        f = SimpleUploadedFile("a.png", b"x", content_type="image/png")
        assert self.cand_c.post("/api/ai/upload/", {"file": f}, format="multipart").status_code == 503


class SettingsHardening(TestCase):
    def run_settings(self, **env):
        e = {k: v for k, v in os.environ.items() if k not in ("SECRET_KEY", "DEBUG", "ALLOWED_HOSTS", "CORS_ALLOWED_ORIGINS")}
        e.update(env, DJANGO_SETTINGS_MODULE="core.settings", PYTHONDONTWRITEBYTECODE="1")
        code = "import django.conf as c; s=c.settings; print(s.DEBUG, bool(s.SECRET_KEY), s.ALLOWED_HOSTS, s.CORS_ALLOWED_ORIGINS)"
        return subprocess.run([sys.executable, "-c", code], cwd=BASE, env=e, capture_output=True, text=True)

    def test_production_mode_requires_a_secret_key(self):
        r = self.run_settings(DEBUG="False", SECRET_KEY="")
        assert r.returncode != 0 and "SECRET_KEY must be set" in r.stderr

    def test_debug_defaults_off_and_hosts_are_not_wildcard(self):
        r = self.run_settings(SECRET_KEY="k" * 50, DEBUG="")  # empty = not enabled; also stops .env from supplying DEBUG=True
        assert r.returncode == 0 and r.stdout.startswith("False True")
        assert "'*'" not in r.stdout

    def test_cors_is_not_open_to_everyone(self):
        assert settings.CORS_ALLOW_ALL_ORIGINS is False if hasattr(settings, "CORS_ALLOW_ALL_ORIGINS") else True
        assert "*" not in settings.CORS_ALLOWED_ORIGINS


class ProviderSelection(TestCase):
    def test_openrouter_requires_its_key_and_lists_fallback_models(self):
        with override_settings(LLM_PROVIDER="openrouter", OPENROUTER_API_KEY="", GROQ_API_KEY="g"):
            with self.assertRaises(llm.LLMUnavailable):
                llm.make_chat_model()
        with override_settings(LLM_PROVIDER="openrouter", OPENROUTER_API_KEY="k", OPENROUTER_MODEL="a:free, b:free"):
            m = llm.make_chat_model()
            assert type(m).__name__ == "RunnableWithFallbacks" and len(m.fallbacks) == 1

    def test_groq_requires_its_key(self):
        with override_settings(LLM_PROVIDER="groq", GROQ_API_KEY=""):
            with self.assertRaises(llm.LLMUnavailable):
                llm.make_chat_model()
