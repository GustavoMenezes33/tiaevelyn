"""Regras da metodologia (QECR + TBLT + SRS) num só lugar, usadas pela API e pelas telas."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from accounts.models import LEVELS, StudentProfile
from curriculum.models import CanDo, TaskTemplate

from .models import ActivityAttempt, CanDoStatus, LevelChange, VocabularyItem


def _rules() -> dict:
    return settings.PROGRESSION


def next_level(level: str | None) -> str | None:
    if level is None:
        return None
    i = LEVELS.index(level)
    return LEVELS[i + 1] if i + 1 < len(LEVELS) else None


def track_level(student: StudentProfile) -> str:
    """Nível cuja trilha o aluno está cumprindo (sem nível ainda, começa pelo A1)."""
    return student.level or "A1"


# ---------------------------------------------------------------- atividades

@dataclass
class AttemptResult:
    attempt: ActivityAttempt
    can_do_status: CanDoStatus | None = None
    promoted_to: str | None = None
    message: str = ""


@transaction.atomic
def record_attempt(
    student: StudentProfile,
    *,
    skill: str,
    channel: str,
    score: int,
    can_do: CanDo | None = None,
    task: TaskTemplate | None = None,
    is_level_test: bool = False,
    summary: str = "",
    details: dict | None = None,
) -> AttemptResult:
    score = max(0, min(100, int(score)))
    if task and not can_do:
        can_do = task.can_do
    attempt = ActivityAttempt.objects.create(
        student=student, skill=skill, channel=channel, score=score, can_do=can_do, task=task,
        is_level_test=is_level_test, summary=summary[:2000], details=details or {},
    )
    result = AttemptResult(attempt=attempt)
    if can_do:
        result.can_do_status = recompute_can_do(student, can_do)
    if is_level_test:
        result.promoted_to, result.message = _apply_level_test(student, score)
    return result


def recompute_can_do(student: StudentProfile, can_do: CanDo) -> CanDoStatus:
    attempts = ActivityAttempt.objects.filter(student=student, can_do=can_do)
    passing = _rules()["PASSING_SCORE"]
    evidences = attempts.filter(score__gte=passing).count()
    best = max(attempts.values_list("score", flat=True), default=0)
    if evidences >= _rules()["CAN_DO_MIN_EVIDENCES"]:
        status = CanDoStatus.Status.DONE
    elif attempts.exists():
        status = CanDoStatus.Status.IN_PROGRESS
    else:
        status = CanDoStatus.Status.PENDING
    obj, _ = CanDoStatus.objects.update_or_create(
        student=student, can_do=can_do,
        defaults={"status": status, "evidences": evidences, "best_score": best},
    )
    return obj


def _apply_level_test(student: StudentProfile, score: int) -> tuple[str | None, str]:
    progress = level_progress(student)
    if not progress.test_unlocked:
        return None, "Avaliação registrada, mas ainda não liberada: faltam can-dos do nível."
    if progress.next_level is None:
        return None, "O aluno já está no nível máximo (C2)."
    if score < _rules()["PASSING_SCORE"]:
        return None, f"Nota {score} abaixo de {_rules()['PASSING_SCORE']}: o aluno continua no {progress.level}."
    change_level(student, progress.next_level, LevelChange.Reason.AVALIACAO, note=f"Avaliação com nota {score}")
    return progress.next_level, f"Parabéns! Subiu para {progress.next_level}."


# ---------------------------------------------------------------- progresso

@dataclass
class CanDoRow:
    can_do: CanDo
    status: str
    evidences: int
    best_score: int
    tasks: list[TaskTemplate] = field(default_factory=list)


@dataclass
class LevelProgress:
    level: str
    has_level: bool
    next_level: str | None
    required_total: int
    required_done: int
    ratio: float
    test_unlocked: bool
    rows: list[CanDoRow]

    @property
    def percent(self) -> int:
        return round(self.ratio * 100)

    @property
    def pending(self) -> list[CanDoRow]:
        return [r for r in self.rows if r.status != CanDoStatus.Status.DONE]

    @property
    def needed(self) -> int:
        """Quantos can-dos obrigatórios ainda faltam para liberar a avaliação."""
        target = math.ceil(self.required_total * _rules()["LEVEL_REQUIRED_RATIO"])
        return max(0, target - self.required_done)


def level_progress(student: StudentProfile) -> LevelProgress:
    level = track_level(student)
    can_dos = list(CanDo.objects.filter(level=level).prefetch_related("tasks"))
    statuses = {s.can_do_id: s for s in CanDoStatus.objects.filter(student=student, can_do__level=level)}
    rows = []
    for cd in can_dos:
        st = statuses.get(cd.id)
        rows.append(CanDoRow(
            can_do=cd,
            status=st.status if st else CanDoStatus.Status.PENDING,
            evidences=st.evidences if st else 0,
            best_score=st.best_score if st else 0,
            tasks=list(cd.tasks.all()),
        ))
    required = [r for r in rows if r.can_do.required]
    done = sum(1 for r in required if r.status == CanDoStatus.Status.DONE)
    ratio = done / len(required) if required else 0.0
    nxt = next_level(level)
    return LevelProgress(
        level=level,
        has_level=student.level is not None,
        next_level=nxt,
        required_total=len(required),
        required_done=done,
        ratio=ratio,
        test_unlocked=bool(required) and nxt is not None and ratio >= _rules()["LEVEL_REQUIRED_RATIO"],
        rows=rows,
    )


_SOURCE_BY_REASON = {
    LevelChange.Reason.AVALIACAO: StudentProfile.LevelSource.AVALIACAO,
    LevelChange.Reason.NIVELAMENTO: StudentProfile.LevelSource.NIVELAMENTO,
    LevelChange.Reason.OBSERVACAO: StudentProfile.LevelSource.OBSERVACAO,
    LevelChange.Reason.PROFESSOR: StudentProfile.LevelSource.PROFESSOR,
    LevelChange.Reason.MANUAL: StudentProfile.LevelSource.MANUAL,
}


@transaction.atomic
def change_level(student: StudentProfile, to_level: str, reason: str, *, by=None, note: str = "") -> LevelChange:
    if to_level not in LEVELS:
        raise ValueError(f"Nível inválido: {to_level}")
    change = LevelChange.objects.create(
        student=student, from_level=student.level, to_level=to_level, reason=reason, note=note[:300], changed_by=by,
    )
    student.level = to_level
    student.level_source = _SOURCE_BY_REASON.get(reason, StudentProfile.LevelSource.PROFESSOR)
    student.save(update_fields=["level", "level_source", "updated_at"])
    return change


# ---------------------------------------------------------------- revisão espaçada (SM-2)

#: Botões da tela de revisão -> qualidade da resposta no SM-2 (0 a 5).
REVIEW_GRADES = {"errei": 1, "dificil": 3, "bom": 4, "facil": 5}


def sm2_review(item: VocabularyItem, quality: int, now=None) -> VocabularyItem:
    """Algoritmo SM-2 (Wozniak, 1987): atualiza facilidade, intervalo e próxima revisão."""
    now = now or timezone.now()
    if quality < 3:
        item.repetitions = 0
        item.interval_days = 1
    else:
        item.repetitions += 1
        if item.repetitions == 1:
            item.interval_days = 1
        elif item.repetitions == 2:
            item.interval_days = 6
        else:
            item.interval_days = round(item.interval_days * item.ease)
    item.ease = max(1.3, item.ease + 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    item.due_at = now + timedelta(days=item.interval_days)
    item.last_reviewed_at = now
    item.save()
    return item


def due_vocabulary(student: StudentProfile, now=None):
    return student.vocabulary.filter(due_at__lte=now or timezone.now()).order_by("due_at")


def add_vocabulary(student: StudentProfile, items: list[dict], source: str = "") -> int:
    """Insere termos novos (ignorando os que já existem, sem diferenciar maiúsculas). Retorna quantos entraram."""
    existing = {t.lower() for t in student.vocabulary.values_list("term", flat=True)}
    added = 0
    for it in items:
        term = (it.get("term") or "").strip()
        meaning = (it.get("meaning") or "").strip()
        if not term or not meaning or term.lower() in existing:
            continue
        VocabularyItem.objects.create(
            student=student, term=term[:120], meaning=meaning[:300], example=(it.get("example") or "")[:1000],
            source=source[:64],
        )
        existing.add(term.lower())
        added += 1
    return added
