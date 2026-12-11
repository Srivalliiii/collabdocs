from rest_framework import serializers

from .models import Workspace


class WorkspaceSerializer(serializers.ModelSerializer):
    name = serializers.CharField(
        max_length=Workspace._meta.get_field("name").max_length,
        trim_whitespace=True,
        error_messages={"blank": "Workspace name cannot be blank."},
    )

    class Meta:
        model = Workspace
        fields = ("id", "name", "description", "owner", "is_active", "created_at")
        read_only_fields = ("id", "owner", "is_active", "created_at")


class WorkspaceDetailSerializer(WorkspaceSerializer):
    member_count = serializers.IntegerField(read_only=True)

    class Meta(WorkspaceSerializer.Meta):
        fields = (*WorkspaceSerializer.Meta.fields, "member_count")
