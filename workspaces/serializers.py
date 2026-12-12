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


class WorkspaceUpdateSerializer(WorkspaceDetailSerializer):
    def update(self, instance, validated_data):
        if not validated_data:
            return instance
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save(update_fields=validated_data)
        return instance


class WorkspaceSummarySerializer(serializers.Serializer):
    document_count = serializers.IntegerField(read_only=True)
    member_count = serializers.IntegerField(read_only=True)
    total_comments = serializers.IntegerField(read_only=True)
