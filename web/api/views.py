from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.services import LinkError, link_telegram, student_for_telegram
from curriculum.models import CanDo, Channel
from progress import services as progress
from progress.models import LevelChange

from .serializers import (AttemptSerializer, LinkSerializer, ProfilePatchSerializer, ProfileSerializer,
                          VocabularyAddSerializer)

RECENT_TERMS_DEFAULT = 30


class ProfileView(APIView):
    def get(self, request, tg_id):
        return Response(ProfileSerializer(student_for_telegram(tg_id)).data)

    def patch(self, request, tg_id):
        data = ProfilePatchSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        v = data.validated_data
        student = student_for_telegram(tg_id)

        for api_field, model_field in (("frequentErrors", "frequent_errors"), ("studiedTopics", "studied_topics"),
                                       ("goals", "goals"), ("interests", "interests")):
            if api_field in v:
                setattr(student, model_field, v[api_field])
        if "pendingSkill" in v:
            student.pending_skill = v["pendingSkill"]
            student.pending_since = timezone.now() if v["pendingSkill"] else None
        student.save()

        if "level" in v and v["level"] != student.level:
            reason = v.get("levelSource") or LevelChange.Reason.OBSERVACAO
            progress.change_level(student, v["level"], reason, note="Atualizado pelo bot do Telegram")
        elif "levelSource" in v and student.level and v["levelSource"] != student.level_source:
            student.level_source = v["levelSource"]
            student.save(update_fields=["level_source", "updated_at"])
        student.refresh_from_db()
        return Response(ProfileSerializer(student).data)


class VocabularyView(APIView):
    def get(self, request, tg_id):
        student = student_for_telegram(tg_id)
        try:
            limit = max(1, min(200, int(request.query_params.get("limit", RECENT_TERMS_DEFAULT))))
        except ValueError:
            limit = RECENT_TERMS_DEFAULT
        terms = list(student.vocabulary.order_by("-created_at", "-id").values_list("term", flat=True)[:limit])
        return Response({
            "count": student.vocabulary.count(),
            "recentTerms": terms,
            "dueCount": progress.due_vocabulary(student).count(),
        })

    def post(self, request, tg_id):
        data = VocabularyAddSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        student = student_for_telegram(tg_id)
        added = progress.add_vocabulary(student, data.validated_data["items"], data.validated_data["source"])
        return Response({"added": added, "count": student.vocabulary.count()}, status=status.HTTP_201_CREATED)


class AttemptView(APIView):
    def post(self, request, tg_id):
        data = AttemptSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        v = data.validated_data
        student = student_for_telegram(tg_id)
        can_do = None
        if v.get("canDo"):
            can_do = CanDo.objects.filter(code__iexact=v["canDo"].strip()).first()
        result = progress.record_attempt(
            student, skill=v["skill"], channel=Channel.TELEGRAM, score=v["score"], can_do=can_do,
            is_level_test=v["isLevelTest"], summary=v["summary"], details=v["details"],
        )
        st = result.can_do_status
        return Response({
            "id": result.attempt.id,
            "canDo": can_do.code if can_do else None,
            "canDoStatus": st.status if st else None,
            "evidences": st.evidences if st else None,
            "promotedTo": result.promoted_to,
            "message": result.message or ("" if can_do or not v.get("canDo") else "Código de can-do desconhecido; atividade registrada sem can-do."),
            "progress": _progress_payload(request, student),
        }, status=status.HTTP_201_CREATED)


class ProgressView(APIView):
    def get(self, request, tg_id):
        return Response(_progress_payload(request, student_for_telegram(tg_id)))


class LinkView(APIView):
    def post(self, request):
        data = LinkSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        try:
            student = link_telegram(data.validated_data["code"], data.validated_data["telegramUserId"])
        except LinkError as err:
            return Response({"detail": str(err)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"name": student.display_name, "level": student.level})


def _progress_payload(request, student) -> dict:
    p = progress.level_progress(student)
    pending = []
    for row in p.pending[:5]:
        pending.append({
            "code": row.can_do.code,
            "area": row.can_do.area,
            "description": row.can_do.description,
            "required": row.can_do.required,
            "status": row.status,
            "evidences": row.evidences,
            "tasks": [{"title": t.title, "skill": t.skill, "channel": t.channel, "prompt": t.prompt} for t in row.tasks],
        })
    return {
        "level": p.level,
        "hasLevel": p.has_level,
        "nextLevel": p.next_level,
        "percent": p.percent,
        "requiredDone": p.required_done,
        "requiredTotal": p.required_total,
        "needed": p.needed,
        "testUnlocked": p.test_unlocked,
        "minEvidences": settings.PROGRESSION["CAN_DO_MIN_EVIDENCES"],
        "passingScore": settings.PROGRESSION["PASSING_SCORE"],
        "pending": pending,
        "canDoCodes": [r.can_do.code for r in p.rows],
        "linked": student.user.has_usable_password(),
        "portalUrl": request.build_absolute_uri(reverse("home")),
    }
