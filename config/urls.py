from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView
from rest_framework.routers import APIRootView

api_root = APIRootView.as_view(
    api_root_dict={
        "users": "user-list",
        "workspaces": "workspace-list",
        "documents": "document-list",
        "tags": "tag-list",
        "comments": "comment-list",
        "audit-logs": "audit-log-list",
    }
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", api_root, name="api-root"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/users/", include("users.urls")),
    path("api/workspaces/", include("workspaces.urls")),
    path("api/documents/", include("documents.urls")),
    path("api/tags/", include("tags.urls")),
    path("api/comments/", include("comments.urls")),
    path("api/audit-logs/", include("audit_logs.urls")),
]
