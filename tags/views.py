from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from .serializers import TagSerializer


class TagViewSet(viewsets.ModelViewSet):
    standard_actions = ("create",)
    permission_classes = (IsAuthenticated,)
    serializer_class = TagSerializer
