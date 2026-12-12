from common.routers import ResourceRouter

from .views import DocumentViewSet

router = ResourceRouter(use_regex_path=False)
router.register("", DocumentViewSet, basename="document")

urlpatterns = router.urls
