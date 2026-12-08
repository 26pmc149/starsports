from django.middleware.csrf import get_token


class CsrfCookieMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method in {'GET', 'HEAD', 'OPTIONS', 'TRACE'}:
            get_token(request)
        return self.get_response(request)
