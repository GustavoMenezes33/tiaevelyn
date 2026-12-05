from django.db import models

from accounts.models import LEVEL_CHOICES


class Area(models.TextChoices):
    READING = "reading", "Leitura"
    LISTENING = "listening", "Compreensão oral"
    WRITING = "writing", "Escrita"
    SPEAKING = "speaking", "Produção oral"
    INTERACTION = "interaction", "Interação"
    GRAMMAR = "grammar", "Gramática"
    VOCABULARY = "vocabulary", "Vocabulário"


class Channel(models.TextChoices):
    TELEGRAM = "telegram", "Telegram"
    WEB = "web", "Portal web"


class CanDo(models.Model):
    """Descritor "consigo..." de um nível do QECR (adaptado do Companion Volume 2020)."""

    code = models.CharField(max_length=16, unique=True, help_text="Ex.: B1-W-02")
    level = models.CharField(max_length=2, choices=LEVEL_CHOICES)
    area = models.CharField(max_length=16, choices=Area.choices)
    description = models.CharField(max_length=300)
    required = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)
    source = models.CharField(max_length=120, default="CEFR Companion Volume (2020), adaptado")

    class Meta:
        ordering = ["level", "order", "code"]
        verbose_name = "can-do"
        verbose_name_plural = "can-dos"

    def __str__(self) -> str:
        return f"{self.code} · {self.description}"


class TaskTemplate(models.Model):
    """Tarefa (TBLT) que gera evidência para um can-do."""

    can_do = models.ForeignKey(CanDo, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=120)
    skill = models.CharField(max_length=64, help_text="Skill do bot que executa a tarefa (writing, reading...)")
    channel = models.CharField(max_length=16, choices=Channel.choices, default=Channel.TELEGRAM)
    prompt = models.TextField(help_text="O que o aluno pede à Tia Evelyn, ou o enunciado na web")
    min_score = models.PositiveSmallIntegerField(default=70)

    class Meta:
        ordering = ["can_do__level", "can_do__order", "id"]
        verbose_name = "tarefa"

    def __str__(self) -> str:
        return f"{self.can_do.code} · {self.title}"


class QuizQuestion(models.Model):
    """Questão de múltipla escolha respondida no portal (canal web)."""

    can_do = models.ForeignKey(CanDo, on_delete=models.CASCADE, related_name="quiz_questions")
    statement = models.TextField()
    options = models.JSONField(help_text='Lista de alternativas, ex.: ["went", "goed", "gone"]')
    correct_index = models.PositiveSmallIntegerField()
    explanation = models.TextField(blank=True)

    class Meta:
        verbose_name = "questão de quiz"
        verbose_name_plural = "questões de quiz"

    def __str__(self) -> str:
        return f"{self.can_do.code} · {self.statement[:60]}"
