from django import template
from django.conf import settings

from accounts.models import LEVELS
from curriculum.models import Area, Channel
from progress.models import CanDoStatus

register = template.Library()

_STATUS = dict(CanDoStatus.Status.choices)
_AREA = dict(Area.choices)
_CHANNEL = dict(Channel.choices)
_SKILL = {
    "writing": "Escrita", "grammar": "Gramática", "reading": "Leitura", "vocabulary": "Vocabulário",
    "lesson-plan": "Aula", "conversation-practice": "Conversação", "placement-test": "Nivelamento",
    "quiz": "Quiz",
}


@register.filter
def status_label(value):
    return _STATUS.get(value, value)


@register.filter
def area_label(value):
    return _AREA.get(value, value)


@register.filter
def channel_label(value):
    return _CHANNEL.get(value, value)


@register.filter
def skill_label(value):
    return _SKILL.get(value, value)


@register.filter
def score_class(value):
    return "good" if (value or 0) >= settings.PROGRESSION["PASSING_SCORE"] else "bad"


@register.filter
def grade_class(value):
    """Nota abaixo do mínimo aparece riscada a lápis; as demais, na caneta vermelha."""
    return "" if (value or 0) >= settings.PROGRESSION["PASSING_SCORE"] else "below"


_MARK = {"cumprido": "feito", "em_andamento": "em andamento", "pendente": "a fazer"}


@register.filter
def mark_label(value):
    """Como a professora anota o status de uma meta na margem."""
    return _MARK.get(value, value)


@register.simple_tag
def ladder_class(level, current):
    if current not in LEVELS:
        return "future"
    if level == current:
        return "now"
    return "past" if LEVELS.index(level) < LEVELS.index(current) else "future"


@register.simple_tag
def rule(name):
    return settings.PROGRESSION[name]
