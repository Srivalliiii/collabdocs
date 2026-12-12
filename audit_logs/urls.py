from rest_framework.routers import SimpleRouter

from .views import AuditLogViewSet

router = SimpleRouter(use_regex_path=False)
router.register("", AuditLogViewSet, basename="audit-log")

urlpatterns = router.urls
