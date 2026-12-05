from django.conf import settings
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone

from accounts.models import LEVEL_CHOICES, StudentProfile
from curriculum.models import CanDo, Channel, TaskTemplate


class ActivityAttempt(models.Model):
    """Uma atividade feita pelo aluno, no Telegram ou na web."""

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="attempts")
    can_do = models.ForeignKey(CanDo, on_delete=models.SET_NULL, null=True, blank=True, related_name="attempts")
    task = models.ForeignKey(TaskTemplate, on_delete=models.SET_NULL, null=True, blank=True)
    skill = models.CharField(max_length=64)
    channel = models.CharField(max_length=16, choices=Channel.choices)
    score = models.PositiveSmallIntegerField(help_text="0 a 100")
    is_level_test = models.BooleanField(default=False)
    summary = models.TextField(blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["student", "-created_at"])]
        verbose_name = "atividade"

    def __str__(self) -> str:
        return f"{self.student} · {self.skill} · {self.score}"


class CanDoStatus(models.Model):
    class Status(models.TextChoices):
        PENDING = "pendente", "Pendente"
        IN_PROGRESS = "em_andamento", "Em andamento"
        DONE = "cumprido", "Cumprido"

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="can_do_statuses")
    can_do = models.ForeignKey(CanDo, on_delete=models.CASCADE, related_name="statuses")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    evidences = models.PositiveSmallIntegerField(default=0)
    best_score = models.PositiveSmallIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["student", "can_do"], name="uniq_student_cando")]


class LevelChange(models.Model):
    class Reason(models.TextChoices):
        AVALIACAO = "avaliacao", "Avaliação de nível"
        NIVELAMENTO = "nivelamento", "Teste de nivelamento"
        OBSERVACAO = "observacao", "Observação da Tia Evelyn"
        PROFESSOR = "professor", "Professor"
        MANUAL = "manual", "Aluno"

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="level_changes")
    from_level = models.CharField(max_length=2, choices=LEVEL_CHOICES, null=True, blank=True)
    to_level = models.CharField(max_length=2, choices=LEVEL_CHOICES)
    reason = models.CharField(max_length=16, choices=Reason.choices)
    note = models.CharField(max_length=300, blank=True)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class VocabularyItem(models.Model):
    """Caderno de vocabulário com agendamento de revisão espaçada (SM-2)."""

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="vocabulary")
    term = models.CharField(max_length=120)
    meaning = models.CharField(max_length=300)
    example = models.TextField(blank=True)
    source = models.CharField(max_length=64, blank=True)
    ease = models.FloatField(default=2.5)
    interval_days = models.PositiveIntegerField(default=0)
    repetitions = models.PositiveIntegerField(default=0)
    due_at = models.DateTimeField(default=timezone.now)
    last_reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint("student", Lower("term"), name="uniq_student_term_ci"),
        ]
        verbose_name = "termo do vocabulário"
        verbose_name_plural = "vocabulário"

    def __str__(self) -> str:
        return self.term
