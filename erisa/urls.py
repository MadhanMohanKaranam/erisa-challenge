from django.contrib import admin
from django.urls import path, include
from rest_framework.schemas import get_schema_view
from django.views.generic import TemplateView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import redirect, render
from claims.views import logout_view

urlpatterns = [
    path("admin/", admin.site.urls),
    # API gate: show message for non-staff at /api/
    path("api/", login_required(lambda request: redirect("swagger-ui") if request.user.is_staff else render(request, "api_gate.html", {"message": "API access is for developers only. Please login as staff to view."}))),
    path("api/", include("claims.urls_api")),
    path("", include("claims.urls")),
    path("logout/", logout_view, name="logout"),
    path(
        "api-schema/",
        get_schema_view(title="ERISA Claims API", description="API schema"),
        name="api-schema",
    ),
    # Spectacular schema and docs
    path("api/schema/", login_required(SpectacularAPIView.as_view()), name="spectacular-schema"),
    path("api/docs/", staff_member_required(SpectacularSwaggerView.as_view(url_name="spectacular-schema")), name="swagger-ui"),
    path("api/redoc/", staff_member_required(SpectacularRedocView.as_view(url_name="spectacular-schema")), name="redoc"),
    path(
        "api-docs/",
        TemplateView.as_view(
            template_name="api_docs.html",
            extra_context={"schema_url": "api-schema"},
        ),
        name="api-docs",
    ),
]
