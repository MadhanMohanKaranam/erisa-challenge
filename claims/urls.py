from django.urls import path

from .views import (
    dashboard,
    upload_view,
    claim_list_view,
    claim_detail_partial,
    claim_detail_page,
    toggle_flag,
    add_note,
    toggle_flag_htmx,
    note_create_htmx,
    note_delete_htmx,
    auth_portal,
    admin_dashboard,
)


urlpatterns = [
    path("", dashboard, name="dashboard"),
    path("upload/", upload_view, name="upload"),
    path("claims/", claim_list_view, name="claim-list"),
    path("claims/<int:pk>/", claim_detail_page, name="claim-detail-page"),
    path("claims/<int:pk>/partial/", claim_detail_partial, name="claim-detail-partial"),
    path("claims/<int:pk>/toggle-flag/", toggle_flag, name="toggle-flag"),
    path("claims/<int:pk>/add-note/", add_note, name="add-note"),
    path("claims/<int:pk>/flag/", toggle_flag_htmx, name="claim-flag-toggle"),
    path("claims/<int:pk>/notes/", note_create_htmx, name="claim-note-create"),
    path("claims/<int:pk>/notes/<int:note_id>/", note_delete_htmx, name="claim-note-delete"),
    path("auth/", auth_portal, name="auth-portal"),
    path("admin-dashboard/", admin_dashboard, name="admin-dashboard"),
]
