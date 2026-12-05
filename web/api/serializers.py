from rest_framework import serializers

from accounts.models import LEVELS, StudentProfile


class ProfileSerializer(serializers.ModelSerializer):
    """Formato espelha a interface StudentProfile do bot (camelCase)."""

    userId = serializers.CharField(source="telegram_user_id", read_only=True)
    levelSource = serializers.CharField(source="level_source", read_only=True)
    frequentErrors = serializers.ListField(source="frequent_errors", child=serializers.CharField(), read_only=True)
    studiedTopics = serializers.ListField(source="studied_topics", child=serializers.CharField(), read_only=True)
    pendingSkill = serializers.CharField(source="pending_skill", read_only=True, allow_null=True)
    pendingSince = serializers.DateTimeField(source="pending_since", read_only=True, allow_null=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)
    linked = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        fields = ["userId", "level", "levelSource", "frequentErrors", "studiedTopics", "goals", "interests",
                  "pendingSkill", "pendingSince", "updatedAt", "linked"]
        read_only_fields = fields

    def get_linked(self, obj) -> bool:
        return obj.user.has_usable_password()


class ProfilePatchSerializer(serializers.Serializer):
    level = serializers.ChoiceField(choices=LEVELS, required=False)
    levelSource = serializers.ChoiceField(choices=["nivelamento", "observacao", "manual"], required=False)
    frequentErrors = serializers.ListField(child=serializers.CharField(max_length=200), required=False, max_length=50)
    studiedTopics = serializers.ListField(child=serializers.CharField(max_length=200), required=False, max_length=100)
    goals = serializers.ListField(child=serializers.CharField(max_length=200), required=False, max_length=20)
    interests = serializers.ListField(child=serializers.CharField(max_length=200), required=False, max_length=30)
    # null limpa a skill pendente
    pendingSkill = serializers.CharField(max_length=64, required=False, allow_null=True)


class VocabularyInSerializer(serializers.Serializer):
    term = serializers.CharField(max_length=120)
    meaning = serializers.CharField(max_length=300)
    example = serializers.CharField(max_length=1000, required=False, allow_blank=True)


class VocabularyAddSerializer(serializers.Serializer):
    items = VocabularyInSerializer(many=True)
    source = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")


class AttemptSerializer(serializers.Serializer):
    skill = serializers.CharField(max_length=64)
    score = serializers.IntegerField(min_value=0, max_value=100)
    canDo = serializers.CharField(max_length=16, required=False, allow_blank=True)
    isLevelTest = serializers.BooleanField(required=False, default=False)
    summary = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")
    details = serializers.DictField(required=False, default=dict)


class LinkSerializer(serializers.Serializer):
    code = serializers.RegexField(r"^\d{6}$")
    telegramUserId = serializers.CharField(max_length=32)
