"""Alunos vindos do Telegram e vínculo com a conta da web."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction
from django.utils import timezone

from .models import STUDENT_GROUP, StudentProfile, TelegramLinkCode

User = get_user_model()


class LinkError(Exception):
    pass


def student_for_telegram(telegram_user_id: str) -> StudentProfile:
    """Perfil ligado a este ID do Telegram. Se ainda não existe, cria um aluno provisório
    (usuário `tg_<id>` sem senha), para o bot funcionar antes do /vincular."""
    telegram_user_id = str(telegram_user_id)
    profile = StudentProfile.objects.select_related("user").filter(telegram_user_id=telegram_user_id).first()
    if profile:
        return profile
    with transaction.atomic():
        user, created = User.objects.get_or_create(username=f"tg_{telegram_user_id}")
        if created:
            user.set_unusable_password()
            user.save()
            user.groups.add(Group.objects.get_or_create(name=STUDENT_GROUP)[0])
        profile, _ = StudentProfile.objects.get_or_create(user=user, defaults={"telegram_user_id": telegram_user_id})
        return profile


def create_student(username: str, password: str, first_name: str = "", last_name: str = "", email: str = "") -> StudentProfile:
    with transaction.atomic():
        user = User.objects.create_user(username=username, password=password, first_name=first_name,
                                        last_name=last_name, email=email)
        user.groups.add(Group.objects.get_or_create(name=STUDENT_GROUP)[0])
        return StudentProfile.objects.create(user=user)


@transaction.atomic
def link_telegram(code: str, telegram_user_id: str) -> StudentProfile:
    """Confirma o código gerado na web. Se já havia um aluno provisório do Telegram,
    traz o histórico dele para a conta da web e apaga o provisório."""
    link = TelegramLinkCode.objects.select_for_update().select_related("student__user").filter(code=code).first()
    if not link or not link.is_valid:
        raise LinkError("Código inválido ou expirado. Gere outro no portal.")
    target = link.student
    telegram_user_id = str(telegram_user_id)

    other = StudentProfile.objects.filter(telegram_user_id=telegram_user_id).exclude(pk=target.pk).first()
    if other:
        if other.user.has_usable_password():
            raise LinkError("Este Telegram já está vinculado a outra conta do portal.")
        _merge_into(other, target)

    target.telegram_user_id = telegram_user_id
    target.save()
    link.used_at = timezone.now()
    link.save(update_fields=["used_at"])
    return target


def _merge_into(src: StudentProfile, dst: StudentProfile) -> None:
    from progress.models import ActivityAttempt, CanDoStatus, LevelChange, VocabularyItem
    from progress.services import recompute_can_do

    ActivityAttempt.objects.filter(student=src).update(student=dst)
    LevelChange.objects.filter(student=src).update(student=dst)
    dst_terms = {t.lower() for t in dst.vocabulary.values_list("term", flat=True)}
    for item in VocabularyItem.objects.filter(student=src):
        if item.term.lower() in dst_terms:
            item.delete()
        else:
            item.student = dst
            item.save(update_fields=["student"])
    can_do_ids = set(CanDoStatus.objects.filter(student=src).values_list("can_do_id", flat=True))
    CanDoStatus.objects.filter(student=src).delete()
    from curriculum.models import CanDo
    for cd in CanDo.objects.filter(id__in=can_do_ids):
        recompute_can_do(dst, cd)

    if not dst.level and src.level:
        dst.level, dst.level_source = src.level, src.level_source
    for field in ("frequent_errors", "studied_topics", "goals", "interests"):
        merged = list(dict.fromkeys(getattr(dst, field) + getattr(src, field)))
        setattr(dst, field, merged)
    src_user = src.user
    src.delete()
    src_user.delete()
