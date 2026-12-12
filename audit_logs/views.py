from django.db.models import CharField, Value
from django.db.models.functions import Cast, Replace
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import mixins, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from common.permissions import workspace_memberships
from documents.models import Document
from workspaces.models import WorkspaceMember

from .models import AuditLog
from .serializers import AuditLogListParamsSerializer, AuditLogSerializer


@extend_schema_view(list=extend_schema(parameters=[AuditLogListParamsSerializer]))
class AuditLogViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = AuditLog.objects.none()
    serializer_class = AuditLogSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        memberships = workspace_memberships(self.request.user).filter(role=WorkspaceMember.Role.ADMIN)
        if not memberships.exists():
            raise PermissionDenied("Audit logs require a workspace admin role.")

        params = AuditLogListParamsSerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        filters = params.validated_data

        # Audit IDs are text, while a cast of a UUID can include hyphens depending on the database.
        document_ids = (
            Document.objects.filter(workspace_id__in=memberships.values_list("workspace_id", flat=True))
            .annotate(audit_id=Replace(Cast("pk", CharField()), Value("-"), Value("")))
            .values("audit_id")
        )
        logs = (
            AuditLog.objects.alias(document_key=Replace("object_id", Value("-"), Value("")))
            .filter(model_name="Document", document_key__in=document_ids)
            .order_by("-timestamp", "-pk")
        )
        if "actor" in filters:
            logs = logs.filter(actor_id=filters["actor"])
        if "date_from" in filters:
            logs = logs.filter(timestamp__gte=filters["date_from"])
        if "date_to" in filters:
            logs = logs.filter(timestamp__lte=filters["date_to"])
        return logs
