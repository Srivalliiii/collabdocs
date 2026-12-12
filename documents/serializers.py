from django.shortcuts import get_object_or_404
from rest_framework import serializers

from common.permissions import scope_to_workspaces
from workspaces.models import Workspace

from .models import Document, DocumentVersion
from .services import create_document, update_document


class DocumentSerializer(serializers.ModelSerializer):
    # Preserve whitespace in the document body and in its snapshots.
    content = serializers.CharField(trim_whitespace=False)

    class Meta:
        model = Document
        fields = ("id", "title", "content", "workspace", "created_by", "status", "updated_at")
        read_only_fields = ("id", "created_by", "updated_at")

    def create(self, validated_data):
        return create_document(actor=self.context["request"].user, **validated_data)


class ScopedWorkspaceField(serializers.PrimaryKeyRelatedField):
    def to_internal_value(self, data):
        workspace_id = self.pk_field.to_internal_value(data)
        workspaces = scope_to_workspaces(
            self.get_queryset(), self.context["request"].user, workspace_lookup="pk"
        )
        return get_object_or_404(workspaces, pk=workspace_id)


class DocumentCreateSerializer(DocumentSerializer):
    workspace = ScopedWorkspaceField(
        queryset=Workspace.objects.all(), pk_field=serializers.UUIDField()
    )


class DocumentUpdateSerializer(DocumentSerializer):
    class Meta(DocumentSerializer.Meta):
        read_only_fields = (*DocumentSerializer.Meta.read_only_fields, "workspace")

    def update(self, instance, validated_data):
        return update_document(
            actor=self.context["request"].user,
            document_id=instance.pk,
            **validated_data,
        )


class DocumentVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentVersion
        fields = ("id", "content", "version_number", "saved_by", "saved_at")
        read_only_fields = fields


class DocumentStatsSerializer(serializers.Serializer):
    version_count = serializers.IntegerField(read_only=True)
    comment_count = serializers.IntegerField(read_only=True)
    contributor_count = serializers.IntegerField(read_only=True)


class DocumentListParamsSerializer(serializers.Serializer):
    workspace = serializers.UUIDField(required=False)
    status = serializers.ChoiceField(
        choices=Document._meta.get_field("status").choices,
        required=False,
    )
    tag = serializers.ListField(child=serializers.CharField(max_length=100), required=False)
    search = serializers.ListField(child=serializers.CharField(allow_blank=True), required=False)
