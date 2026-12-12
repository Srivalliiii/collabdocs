from time import perf_counter


class RequestLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = perf_counter()
        response = self.get_response(request)
        elapsed_ms = (perf_counter() - start) * 1000
        print(f"{request.method} {request.path} {response.status_code} {elapsed_ms:.2f}ms")
        return response
