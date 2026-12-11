from django.db.models import Count
from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated

from common.permissions import IsWorkspaceMember, scope_to_workspaces

from .models import Workspace
from .serializers import WorkspaceDetailSerializer, WorkspaceSerializer
from .services import create_workspace


class WorkspaceViewSet(mixins.CreateModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    lookup_value_converter = "uuid"
    serializer_class = WorkspaceSerializer
    permission_classes = (IsAuthenticated,)

    def get_permissions(self):
        if self.action == "retrieve":
            return [IsAuthenticated(), IsWorkspaceMember()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == "retrieve":
            return WorkspaceDetailSerializer
        return super().get_serializer_class()

    def get_queryset(self):
        return scope_to_workspaces(
            Workspace.objects.all(), self.request.user, workspace_lookup="pk"
        ).annotate(member_count=Count("members"))

    def perform_create(self, serializer):
        serializer.instance = create_workspace(
            owner=self.request.user, **serializer.validated_data
        )
