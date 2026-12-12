from rest_framework.routers import DefaultRouter


class ResourceRouter(DefaultRouter):
    # config.urls provides one shared API root for all six app routers.
    include_root_view = False
    include_format_suffixes = False

    def get_method_map(self, viewset, method_map):
        methods = super().get_method_map(viewset, method_map)
        allowed = getattr(viewset, "standard_actions", None)
        if allowed is None:
            return methods
        return {
            method: action for method, action in methods.items()
            if action in allowed or hasattr(getattr(viewset, action), "mapping")
        }
