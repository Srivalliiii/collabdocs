from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import WorkspaceMember


class MemberUserSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = get_user_model()
        fields = ("id", "display_name")

    def get_display_name(self, user) -> str:
        return f"{user.first_name} {user.last_name}".strip()


class WorkspaceMemberSerializer(serializers.ModelSerializer):
    user = MemberUserSerializer(read_only=True)

    class Meta:
        model = WorkspaceMember
        fields = ("id", "user", "role", "joined_at")


class WorkspaceMemberCreateSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(
        queryset=get_user_model().objects.all(), pk_field=serializers.UUIDField()
    )

    class Meta:
        model = WorkspaceMember
        fields = ("user", "role")

    def to_representation(self, instance):
        return WorkspaceMemberSerializer(instance, context=self.context).data
