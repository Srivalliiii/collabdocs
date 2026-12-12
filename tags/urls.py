from common.routers import ResourceRouter

from .views import TagViewSet

router = ResourceRouter(use_regex_path=False)
router.register("", TagViewSet, basename="tag")

urlpatterns = router.urls
