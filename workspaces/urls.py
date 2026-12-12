from django.urls import path
from rest_framework.routers import SimpleRouter

from .membership_views import WorkspaceMembershipDetailView, WorkspaceMembershipView
from .views import WorkspaceViewSet

router = SimpleRouter(use_regex_path=False)
router.register("", WorkspaceViewSet, basename="workspace")

urlpatterns = [
    path(
        "<uuid:workspace_id>/members/",
        WorkspaceMembershipView.as_view(),
        name="workspace-members",
    ),
    path(
        "<uuid:workspace_id>/members/<uuid:membership_id>/",
        WorkspaceMembershipDetailView.as_view(),
        name="workspace-member-detail",
    ),
    *router.urls,
]
