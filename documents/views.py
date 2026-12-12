from django.db.models import Count, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.http import Http404
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from comments.models import Comment
from common.permissions import CanEditWorkspace, IsWorkspaceMember, scope_to_workspaces
from tags.serializers import DocumentTagSerializer

from .models import Document
from .serializers import (
    DocumentCreateSerializer,
    DocumentListParamsSerializer,
    DocumentSerializer,
    DocumentStatsSerializer,
    DocumentUpdateSerializer,
    DocumentVersionSerializer,
)


@extend_schema_view(list=extend_schema(parameters=[DocumentListParamsSerializer]))
class DocumentViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    http_method_names = ("get", "post", "put", "head", "options")
    lookup_value_converter = "uuid"
    serializer_class = DocumentSerializer
    permission_classes = (CanEditWorkspace,)

    def get_queryset(self):
        queryset = scope_to_workspaces(
            Document.objects.select_related("workspace"),
            self.request.user,
        )

        if self.action == "stats":
            # Count comments separately in SQL so comments and versions cannot multiply each other.
            comment_counts = (
                Comment.objects.filter(document_id=OuterRef("pk"))
                .values("document_id")
                .annotate(total=Count("pk"))
                .values("total")
            )
            return queryset.annotate(
                version_count=Count("versions"),
                comment_count=Coalesce(Subquery(comment_counts), 0),
                contributor_count=Count("versions__saved_by_id", distinct=True),
            )

        if self.action != "list":
            return queryset

        params = DocumentListParamsSerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        filters = params.validated_data

        if "workspace" in filters:
            queryset = queryset.filter(workspace_id=filters["workspace"])
        if "status" in filters:
            queryset = queryset.filter(status=filters["status"])
        if filters.get("tag"):
            queryset = queryset.filter(tags__name__in=filters["tag"]).distinct()

        title_query = Q()
        for term in filters.get("search", ()):
            if term:
                title_query |= Q(title__icontains=term)
        return queryset.filter(title_query).order_by("-updated_at", "pk")

    def get_serializer_class(self):
        if self.action == "create":
            return DocumentCreateSerializer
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

    @action(
        detail=True,
        methods=["get"],
        permission_classes=[IsWorkspaceMember],
        serializer_class=DocumentStatsSerializer,
    )
    def stats(self, request, **kwargs):
        return Response(self.get_serializer(self.get_object()).data)

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[CanEditWorkspace],
        serializer_class=DocumentTagSerializer,
    )
    def tags(self, request, **kwargs):
        document = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document.tags.add(*serializer.validated_data["tag_ids"])
        return Response(serializer.data)

    def get_permissions(self):
        if self.action == "list":
            return [IsWorkspaceMember()]
        return super().get_permissions()
