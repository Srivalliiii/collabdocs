from django.db import IntegrityError, transaction
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import generics, status
from rest_framework.exceptions import APIException
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import SAFE_METHODS

from common.permissions import IsWorkspaceAdmin, IsWorkspaceMember, scope_to_workspaces

from .membership_serializers import (
    WorkspaceMemberCreateSerializer,
    WorkspaceMemberRoleSerializer,
    WorkspaceMemberSerializer,
)
from .models import Workspace, WorkspaceMember


class MembershipConflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "This user is already a member of the workspace."
    default_code = "duplicate_membership"


@extend_schema_view(
    get=extend_schema(responses=WorkspaceMemberSerializer(many=True)),
    post=extend_schema(
        request=WorkspaceMemberCreateSerializer,
        responses={
            201: WorkspaceMemberSerializer,
            409: OpenApiResponse(description="This user is already a workspace member."),
        },
    ),
)
class WorkspaceMembershipView(generics.ListCreateAPIView):
    queryset = WorkspaceMember.objects.none()

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsWorkspaceAdmin()]
        if self.request.method in SAFE_METHODS:
            return [IsWorkspaceMember()]
        return super().get_permissions()

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        workspaces = scope_to_workspaces(Workspace.objects.all(), request.user, workspace_lookup="pk")
        self.workspace = get_object_or_404(workspaces, pk=self.kwargs["workspace_id"])
        self.check_object_permissions(request, self.workspace)

    def get_serializer_class(self):
        if self.request.method == "POST":
            return WorkspaceMemberCreateSerializer
        return WorkspaceMemberSerializer

    def get_queryset(self):
        return self.workspace.members.select_related("user").order_by("joined_at", "pk")

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                serializer.save(workspace=self.workspace)
        except IntegrityError as error:
            details = getattr(error.__cause__, "diag", None)
            if getattr(details, "constraint_name", None) == "unique_workspace_member":
                raise MembershipConflict() from error
            raise


class WorkspaceMembershipDetailView(generics.UpdateAPIView):
    http_method_names = ("patch", "options")
    lookup_url_kwarg = "membership_id"
    serializer_class = WorkspaceMemberRoleSerializer
    permission_classes = (IsWorkspaceAdmin,)

    def get_queryset(self):
        members = WorkspaceMember.objects.select_related("workspace", "user").filter(
            workspace_id=self.kwargs.get("workspace_id")
        )
        return scope_to_workspaces(members, self.request.user)
