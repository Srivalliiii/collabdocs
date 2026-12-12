from common.routers import ResourceRouter

from .views import CommentViewSet

router = ResourceRouter(use_regex_path=False)
router.register("", CommentViewSet, basename="comment")

urlpatterns = router.urls
