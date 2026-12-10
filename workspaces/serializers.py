from rest_framework import serializers

from .models import Workspace


class WorkspaceSerializer(serializers.ModelSerializer):
    name = serializers.CharField(
        max_length=120,
        trim_whitespace=True,
        error_messages={"blank": "Workspace name cannot be blank."},
    )

    class Meta:
        model = Workspace
        fields = ("id", "name", "description", "owner", "is_active", "created_at")
        read_only_fields = ("id", "owner", "is_active", "created_at")