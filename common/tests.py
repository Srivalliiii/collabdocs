from unittest.mock import patch

from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase

from .middleware import RequestLoggingMiddleware


class RequestLoggingTests(SimpleTestCase):
    def test_logs_method_path_status_and_elapsed_milliseconds(self):
        for status in (201, 403, 500):
            with self.subTest(status=status):
                middleware = RequestLoggingMiddleware(lambda request: HttpResponse(status=status))
                request = RequestFactory().post("/api/documents/?q=omitted", {"content": "private"})
                with patch("common.middleware.perf_counter", side_effect=(1, 1.125)):
                    with patch("builtins.print") as output:
                        self.assertEqual(middleware(request).status_code, status)
                output.assert_called_once_with(f"POST /api/documents/ {status} 125.00ms")


class RouterTests(SimpleTestCase):
    def test_model_viewsets_expose_only_supported_operations(self):
        from uuid import uuid4

        from django.urls import resolve, reverse

        pk = uuid4()
        routes = [
            ("user-list", [], {"post"}),
            ("user-detail", [pk], {"get", "patch"}),
            ("workspace-list", [], {"post"}),
            ("workspace-detail", [pk], {"get", "patch"}),
            ("document-detail", [pk], {"put"}),
            ("comment-list", [], {"get", "post"}),
            ("tag-list", [], {"post"}),
        ]
        for name, args, methods in routes:
            with self.subTest(route=name):
                actions = resolve(reverse(name, args=args)).func.actions
                self.assertEqual(set(actions) - {"head"}, methods)
