from common.routers import ResourceRouter

from .views import UserViewSet

router = ResourceRouter(use_regex_path=False)
router.register("", UserViewSet, basename="user")

urlpatterns = router.urls
