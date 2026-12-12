from rest_framework.routers import SimpleRouter

from .views import CommentViewSet

router = SimpleRouter(use_regex_path=False)
router.register("", CommentViewSet, basename="comment")

urlpatterns = router.urls
