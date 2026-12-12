from django.db.models import Count
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from common.permissions import IsWorkspaceAdmin, IsWorkspaceMember, scope_to_workspaces

from .models import Workspace
from .serializers import (
    WorkspaceDetailSerializer,
    WorkspaceSerializer,
    WorkspaceSummarySerializer,
    WorkspaceUpdateSerializer,
)
from .services import create_workspace


class WorkspaceViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    http_method_names = ("get", "post", "patch", "head", "options")
    lookup_value_converter = "uuid"
    serializer_class = WorkspaceSerializer
    permission_classes = (IsAuthenticated,)

    def get_permissions(self):
        if self.action == "retrieve":
            return [IsAuthenticated(), IsWorkspaceMember()]
        if self.action == "partial_update":
            return [IsWorkspaceAdmin()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == "retrieve":
            return WorkspaceDetailSerializer
        if self.action == "partial_update":
            return WorkspaceUpdateSerializer
        return super().get_serializer_class()

    def get_queryset(self):
        return scope_to_workspaces(
            Workspace.objects.all(), self.request.user, workspace_lookup="pk"
        ).annotate(member_count=Count("members"))

    def perform_create(self, serializer):
        serializer.instance = create_workspace(
            owner=self.request.user, **serializer.validated_data
        )

    @action(
        detail=True,
        methods=["get"],
        permission_classes=[IsWorkspaceMember],
        serializer_class=WorkspaceSummarySerializer,
    )
    def summary(self, request, **kwargs):
        workspace = self.get_object()
        counts = workspace.documents.aggregate(
            document_count=Count("pk", distinct=True), total_comments=Count("comments")
        )
        return Response(self.get_serializer({**counts, "member_count": workspace.member_count}).data)
