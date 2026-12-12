from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import mixins, viewsets
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response

from common.permissions import CanEditWorkspace, IsWorkspaceMember, scope_to_workspaces
from documents.models import Document

from .models import Comment
from .serializers import CommentCreateSerializer, CommentListParamsSerializer, CommentSerializer


@extend_schema_view(
    list=extend_schema(
        parameters=[CommentListParamsSerializer], responses=CommentSerializer(many=True)
    ),
    create=extend_schema(request=CommentCreateSerializer, responses={201: CommentSerializer}),
)
class CommentViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    queryset = Comment.objects.none()
    serializer_class = CommentSerializer
    permission_classes = (IsWorkspaceMember,)

    def get_permissions(self):
        if self.action == "create":
            return [CanEditWorkspace()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == "create":
            return CommentCreateSerializer
        return super().get_serializer_class()

    def get_document(self, document_id):
        documents = scope_to_workspaces(
            Document.objects.select_related("workspace"), self.request.user
        )
        document = get_object_or_404(documents, pk=document_id)
        self.check_object_permissions(self.request, document)
        return document

    def perform_create(self, serializer):
        document = self.get_document(serializer.validated_data["document"])
        serializer.save(document=document, author=self.request.user)

    def get_queryset(self):
        params = CommentListParamsSerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        document = self.get_document(params.validated_data["document"])
        return document.comments.select_related("author").order_by("created_at", "pk")

    def list(self, request, *args, **kwargs):
        comments = self.get_serializer(self.get_queryset(), many=True).data
        by_id = {comment["id"]: comment for comment in comments}
        roots = []
        for comment in comments:
            parent = by_id.get(comment["parent"])
            if parent is None:
                roots.append(comment)
            else:
                parent["replies"].append(comment)
        return Response(roots)
