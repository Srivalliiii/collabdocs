from rest_framework.routers import SimpleRouter

from .views import TagViewSet

router = SimpleRouter(use_regex_path=False)
router.register("", TagViewSet, basename="tag")

urlpatterns = router.urls
