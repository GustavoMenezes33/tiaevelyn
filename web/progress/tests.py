from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import StudentProfile, TelegramLinkCode
from accounts.services import create_student, link_telegram, student_for_telegram
from curriculum.models import CanDo, Channel

from . import services
from .models import ActivityAttempt, CanDoStatus, LevelChange, VocabularyItem

TOKEN = "token-de-teste"


class CurriculumMixin:
    @classmethod
    def setUpTestData(cls):
        call_command("seed_curriculum", verbosity=0)


def complete_required(student, level, ratio=1.0):
    required = list(CanDo.objects.filter(level=level, required=True))
    for cd in required[: round(len(required) * ratio)]:
        for _ in range(2):
            services.record_attempt(student, skill="grammar", channel=Channel.TELEGRAM, score=90, can_do=cd)


class LevelRuleTests(CurriculumMixin, TestCase):
    def setUp(self):
        self.student = create_student("ana", "senha-forte-123")
        services.change_level(self.student, "A2", LevelChange.Reason.NIVELAMENTO)

    def test_can_do_needs_two_passing_evidences(self):
        cd = CanDo.objects.get(code="A2-G-01")
        services.record_attempt(self.student, skill="grammar", channel="telegram", score=90, can_do=cd)
        self.assertEqual(CanDoStatus.objects.get(student=self.student, can_do=cd).status, "em_andamento")
        services.record_attempt(self.student, skill="grammar", channel="telegram", score=50, can_do=cd)
        self.assertEqual(CanDoStatus.objects.get(student=self.student, can_do=cd).status, "em_andamento")
        services.record_attempt(self.student, skill="grammar", channel="telegram", score=70, can_do=cd)
        st = CanDoStatus.objects.get(student=self.student, can_do=cd)
        self.assertEqual((st.status, st.evidences, st.best_score), ("cumprido", 2, 90))

    def test_level_test_locked_until_80_percent(self):
        complete_required(self.student, "A2", ratio=0.5)
        p = services.level_progress(self.student)
        self.assertFalse(p.test_unlocked)
        self.assertGreater(p.needed, 0)
        r = services.record_attempt(self.student, skill="placement-test", channel="telegram", score=95, is_level_test=True)
        self.assertIsNone(r.promoted_to)
        self.student.refresh_from_db()
        self.assertEqual(self.student.level, "A2")

    def test_promotion_after_unlocked_and_passing(self):
        complete_required(self.student, "A2", ratio=0.8)
        p = services.level_progress(self.student)
        self.assertTrue(p.test_unlocked)
        failed = services.record_attempt(self.student, skill="placement-test", channel="telegram", score=60, is_level_test=True)
        self.assertIsNone(failed.promoted_to)
        ok = services.record_attempt(self.student, skill="placement-test", channel="telegram", score=80, is_level_test=True)
        self.assertEqual(ok.promoted_to, "B1")
        self.student.refresh_from_db()
        self.assertEqual((self.student.level, self.student.level_source), ("B1", "avaliacao"))
        self.assertEqual(services.level_progress(self.student).level, "B1")

    def test_optional_can_dos_do_not_count(self):
        p = services.level_progress(self.student)
        self.assertEqual(p.required_total, CanDo.objects.filter(level="A2", required=True).count())


class Sm2Tests(TestCase):
    def setUp(self):
        self.student = create_student("bia", "senha-forte-123")
        self.item = VocabularyItem.objects.create(student=self.student, term="though", meaning="embora")

    def test_intervals_grow_1_6_then_ease(self):
        now = timezone.now()
        services.sm2_review(self.item, 4, now)
        self.assertEqual(self.item.interval_days, 1)
        services.sm2_review(self.item, 4, now)
        self.assertEqual(self.item.interval_days, 6)
        ease_before = self.item.ease
        services.sm2_review(self.item, 5, now)
        self.assertEqual(self.item.interval_days, round(6 * ease_before))  # 6 x 2.5 = 15
        self.assertGreater(self.item.due_at, now + timedelta(days=6))

    def test_failure_resets_and_lowers_ease(self):
        services.sm2_review(self.item, 5)
        services.sm2_review(self.item, 5)
        services.sm2_review(self.item, 1)
        self.assertEqual((self.item.repetitions, self.item.interval_days), (0, 1))
        self.assertGreaterEqual(self.item.ease, 1.3)

    def test_add_vocabulary_ignores_duplicates_case_insensitive(self):
        n = services.add_vocabulary(self.student, [{"term": "Though", "meaning": "x"}, {"term": "get over", "meaning": "superar"}])
        self.assertEqual(n, 1)


@override_settings(BOT_API_TOKEN=TOKEN)
class ApiTests(CurriculumMixin, TestCase):
    def auth(self):
        return {"HTTP_AUTHORIZATION": f"Bearer {TOKEN}"}

    def test_rejects_without_or_wrong_token(self):
        self.assertEqual(self.client.get("/api/v1/students/1/profile").status_code, 401)
        r = self.client.get("/api/v1/students/1/profile", HTTP_AUTHORIZATION="Bearer errado")
        self.assertEqual(r.status_code, 401)

    def test_profile_roundtrip_and_level_change_logged(self):
        r = self.client.get("/api/v1/students/555/profile", **self.auth())
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["userId"], "555")
        self.assertFalse(r.json()["linked"])
        r = self.client.patch("/api/v1/students/555/profile", {"level": "B1", "levelSource": "nivelamento",
                              "goals": ["trabalho"], "pendingSkill": "reading"}, content_type="application/json", **self.auth())
        self.assertEqual(r.status_code, 200, r.content)
        body = r.json()
        self.assertEqual((body["level"], body["levelSource"], body["goals"], body["pendingSkill"]),
                         ("B1", "nivelamento", ["trabalho"], "reading"))
        self.assertEqual(LevelChange.objects.filter(student__telegram_user_id="555").count(), 1)
        r = self.client.patch("/api/v1/students/555/profile", {"pendingSkill": None}, content_type="application/json", **self.auth())
        self.assertIsNone(r.json()["pendingSkill"])

    def test_vocabulary_and_attempts(self):
        r = self.client.post("/api/v1/students/7/vocabulary", {"items": [{"term": "cope", "meaning": "lidar"}], "source": "vocabulary"},
                             content_type="application/json", **self.auth())
        self.assertEqual(r.json(), {"added": 1, "count": 1})
        r = self.client.get("/api/v1/students/7/vocabulary?limit=5", **self.auth())
        self.assertEqual(r.json()["recentTerms"], ["cope"])
        r = self.client.post("/api/v1/students/7/attempts", {"skill": "grammar", "score": 85, "canDo": "a1-g-01", "summary": "ok"},
                             content_type="application/json", **self.auth())
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual((r.json()["canDo"], r.json()["canDoStatus"]), ("A1-G-01", "em_andamento"))
        self.assertEqual(r.json()["progress"]["level"], "A1")
        r = self.client.post("/api/v1/students/7/attempts", {"skill": "grammar", "score": 101},
                             content_type="application/json", **self.auth())
        self.assertEqual(r.status_code, 400)

    def test_link_merges_telegram_only_student(self):
        tg = student_for_telegram("999")
        services.add_vocabulary(tg, [{"term": "cope", "meaning": "lidar"}])
        services.record_attempt(tg, skill="grammar", channel="telegram", score=90, can_do=CanDo.objects.get(code="A1-G-01"))
        web = create_student("carla", "senha-forte-123")
        code = TelegramLinkCode.issue(web)
        r = self.client.post("/api/v1/link", {"code": code.code, "telegramUserId": "999"}, content_type="application/json", **self.auth())
        self.assertEqual(r.status_code, 200, r.content)
        web.refresh_from_db()
        self.assertEqual(web.telegram_user_id, "999")
        self.assertEqual(web.vocabulary.count(), 1)
        self.assertEqual(web.attempts.count(), 1)
        self.assertEqual(web.can_do_statuses.get().evidences, 1)
        self.assertFalse(User.objects.filter(username="tg_999").exists())
        r = self.client.post("/api/v1/link", {"code": code.code, "telegramUserId": "999"}, content_type="application/json", **self.auth())
        self.assertEqual(r.status_code, 400)


class AccessTests(CurriculumMixin, TestCase):
    def setUp(self):
        self.ana = create_student("ana", "senha-forte-123")
        self.bia = create_student("bia", "senha-forte-123")
        services.add_vocabulary(self.bia, [{"term": "secret", "meaning": "segredo"}])
        self.teacher = User.objects.create_user("prof", password="senha-forte-123")
        self.teacher.groups.add(Group.objects.get(name="professor"))

    def test_login_required(self):
        r = self.client.get(reverse("dashboard"))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse("login"), r["Location"])

    def test_student_pages_render(self):
        self.client.login(username="ana", password="senha-forte-123")
        for name in ("dashboard", "track", "history", "review", "vocabulary", "link_telegram"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertEqual(self.client.get(reverse("quiz", args=["A1-G-01"])).status_code, 200)

    def test_student_cannot_touch_other_student(self):
        self.client.login(username="ana", password="senha-forte-123")
        item = self.bia.vocabulary.get()
        r = self.client.post(reverse("review_grade", args=[item.pk]), {"grade": "facil"})
        self.assertEqual(r.status_code, 404)
        self.assertNotContains(self.client.get(reverse("vocabulary")), "secret")
        r = self.client.get(reverse("teacher_student_detail", args=[self.bia.pk]))
        self.assertEqual(r.status_code, 302)  # não é professor -> volta para o login

    def test_teacher_sees_and_promotes(self):
        self.client.login(username="prof", password="senha-forte-123")
        self.assertContains(self.client.get(reverse("teacher_students")), "bia")
        self.assertEqual(self.client.get(reverse("teacher_student_detail", args=[self.bia.pk])).status_code, 200)
        self.client.post(reverse("teacher_change_level", args=[self.bia.pk]), {"to_level": "B2", "note": "entrevista"})
        self.bia.refresh_from_db()
        self.assertEqual((self.bia.level, self.bia.level_source), ("B2", "professor"))
        self.assertEqual(LevelChange.objects.get(student=self.bia).changed_by, self.teacher)

    def test_quiz_records_web_attempt(self):
        self.client.login(username="ana", password="senha-forte-123")
        cd = CanDo.objects.get(code="A1-G-01")
        answers = {f"q{q.id}": str(q.correct_index) for q in cd.quiz_questions.all()}
        r = self.client.post(reverse("quiz", args=[cd.code]), answers)
        self.assertEqual(r.status_code, 200)
        a = ActivityAttempt.objects.get(student=self.ana)
        self.assertEqual((a.channel, a.score, a.can_do), ("web", 100, cd))
