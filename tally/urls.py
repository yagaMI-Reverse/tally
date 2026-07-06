from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token


def root(_request):
    """Tiny index so `/` isn't a 404 — points at the live pieces."""
    return JsonResponse(
        {
            "service": "Tally — Django REST analytics API",
            "auth": "POST /api/token/ {username, password} -> token; send 'Authorization: Token <token>'",
            "endpoints": [
                "/api/accounts/  (balance annotated per account)",
                "/api/transactions/",
                "/api/transactions/monthly/  (cash flow grouped by month)",
                "/api/transactions/by_category/  (spend breakdown)",
                "/api/transactions/summary/  (dashboard + health score)",
                "/api/categories/",
                "/admin/",
            ],
        }
    )


urlpatterns = [
    path("", root),
    path("admin/", admin.site.urls),
    path("api/", include("finance.urls")),
    path("api/token/", obtain_auth_token),
    path("api-auth/", include("rest_framework.urls")),  # browsable-API login
]
