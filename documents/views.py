from django.http import Http404
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from common.permissions import CanEditWorkspace, IsWorkspaceMember, scope_to_workspaces

from .models import Document
from .serializers import DocumentSerializer, DocumentUpdateSerializer, DocumentVersionSerializer


class DocumentViewSet(mixins.ListModelMixin,mixins.CreateModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    http_method_names = ("get", "post", "put", "head", "options")
    lookup_value_converter = "uuid"
    serializer_class = DocumentSerializer
    permission_classes = (CanEditWorkspace,)

    def get_queryset(self):
        return scope_to_workspaces(
            Document.objects.select_related("workspace"), self.request.user
        )

    def get_serializer_class(self):
        if self.action == "update":
            return DocumentUpdateSerializer
        return super().get_serializer_class()

    def perform_create(self, serializer):
        self.check_object_permissions(self.request, serializer.validated_data["workspace"])
        serializer.save()

    def perform_update(self, serializer):
        try:
            serializer.save()
        except Document.DoesNotExist as exc:
            raise Http404 from exc

    @action(
        detail=True,
        methods=["get"],
        permission_classes=[IsWorkspaceMember],
        serializer_class=DocumentVersionSerializer,
    )
    def versions(self, request, **kwargs):
        document = self.get_object()
        versions = document.versions.order_by("version_number")
        return Response(self.get_serializer(versions, many=True).data)
    
    def get_permissions(self):
        if self.action == "list":
            return [IsWorkspaceMember()]
        return super().get_permissions()