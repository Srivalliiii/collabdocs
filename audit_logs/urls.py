from common.routers import ResourceRouter

from .views import AuditLogViewSet

router = ResourceRouter(use_regex_path=False)
router.register("", AuditLogViewSet, basename="audit-log")

urlpatterns = router.urls
