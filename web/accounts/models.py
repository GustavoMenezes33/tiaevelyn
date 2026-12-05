import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]
LEVEL_CHOICES = [(lv, lv) for lv in LEVELS]

STUDENT_GROUP = "aluno"
TEACHER_GROUP = "professor"


def is_teacher(user) -> bool:
    return user.is_authenticated and (user.is_superuser or user.groups.filter(name=TEACHER_GROUP).exists())


class StudentProfile(models.Model):
    """Perfil pedagógico do aluno. Espelha a antiga tabela student_profiles do bot."""

    class LevelSource(models.TextChoices):
        NIVELAMENTO = "nivelamento", "Teste de nivelamento"
        OBSERVACAO = "observacao", "Observação nas conversas"
        MANUAL = "manual", "Definido pelo aluno"
        AVALIACAO = "avaliacao", "Avaliação de nível"
        PROFESSOR = "professor", "Definido pelo professor"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="student")
    telegram_user_id = models.CharField(max_length=32, unique=True, null=True, blank=True)
    level = models.CharField(max_length=2, choices=LEVEL_CHOICES, null=True, blank=True)
    level_source = models.CharField(max_length=16, choices=LevelSource.choices, null=True, blank=True)
    frequent_errors = models.JSONField(default=list, blank=True)
    studied_topics = models.JSONField(default=list, blank=True)
    goals = models.JSONField(default=list, blank=True)
    interests = models.JSONField(default=list, blank=True)
    pending_skill = models.CharField(max_length=64, null=True, blank=True)
    pending_since = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "perfil do aluno"
        verbose_name_plural = "perfis dos alunos"

    def __str__(self) -> str:
        return f"{self.user.get_full_name() or self.user.username} ({self.level or 'sem nível'})"

    @property
    def display_name(self) -> str:
        return self.user.get_full_name() or self.user.username


class TelegramLinkCode(models.Model):
    """Código curto gerado na web para ligar a conta ao Telegram via /vincular."""

    TTL = timedelta(minutes=15)

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="link_codes")
    code = models.CharField(max_length=6, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)

    @classmethod
    def issue(cls, student: StudentProfile) -> "TelegramLinkCode":
        cls.objects.filter(student=student, used_at__isnull=True).delete()
        while True:
            code = f"{secrets.randbelow(10**6):06d}"
            if not cls.objects.filter(code=code).exists():
                return cls.objects.create(student=student, code=code)

    @property
    def is_valid(self) -> bool:
        return self.used_at is None and timezone.now() - self.created_at < self.TTL
