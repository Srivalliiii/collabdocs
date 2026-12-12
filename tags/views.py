from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated

from .serializers import TagSerializer


class TagViewSet(mixins.CreateModelMixin, viewsets.GenericViewSet):
    permission_classes = (IsAuthenticated,)
    serializer_class = TagSerializer
