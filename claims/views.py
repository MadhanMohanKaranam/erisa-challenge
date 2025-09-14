from decimal import Decimal
from django.db.models import Count, Sum
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from pathlib import Path
from rest_framework import viewsets, mixins
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema_view, extend_schema

from .models import Claim, ClaimDetail, CPTCode, DenialReason, Insurer
from .serializers import (
    ClaimSerializer,
    ClaimListSerializer,
    MetricsSerializer,
)
from .filters import ClaimFilter
from .forms import UploadCSVForm
from .ingestion import ingest_claims
from django.http import HttpResponse, HttpResponseBadRequest


@extend_schema_view(
    list=extend_schema(tags=["claims"], summary="List claims"),
    retrieve=extend_schema(tags=["claims"], summary="Retrieve claim"),
    metrics=extend_schema(tags=["analytics"], summary="Aggregate metrics"),
)
class ClaimViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated]
    queryset = Claim.objects.select_related("insurer").prefetch_related("detail__cpt_codes")
    filterset_class = ClaimFilter
    search_fields = ["external_id", "patient_name", "insurer__name", "status"]
    ordering_fields = ["billed_amount", "paid_amount", "discharge_date", "status"]

    def get_serializer_class(self):
        if self.action == "list":
            return ClaimListSerializer
        return ClaimSerializer

    @action(detail=False, methods=["get"], url_path="metrics")
    def metrics(self, request):
        qs = self.filter_queryset(self.get_queryset())
        total_claims = qs.count()
        denied_claims = qs.filter(status__iexact="Denied").count()
        approved_claims = qs.filter(status__in=["Approved", "Paid"]).count()
        agg = qs.aggregate(total_billed=Sum("billed_amount"), total_paid=Sum("paid_amount"))
        total_billed = agg["total_billed"] or Decimal("0.00")
        total_paid = agg["total_paid"] or Decimal("0.00")

        # Top denial reasons
        denial_counts = (
            ClaimDetail.objects.filter(claim__in=qs, denial_reason__isnull=False)
            .values("denial_reason__text")
            .annotate(n=Count("id"))
            .order_by("-n")[:10]
        )
        top_denial_reasons = [(d["denial_reason__text"], d["n"]) for d in denial_counts]

        # Top CPT codes
        cpt_counts = (
            CPTCode.objects.filter(claim_details__claim__in=qs)
            .values("code")
            .annotate(n=Count("id"))
            .order_by("-n")[:10]
        )
        top_cpt_codes = [(c["code"], c["n"]) for c in cpt_counts]

        # By insurer
        insurer_counts = (
            qs.values("insurer__name")
            .annotate(n=Count("id"), total_billed=Sum("billed_amount"), total_paid=Sum("paid_amount"))
            .order_by("-n")
        )
        by_insurer = [
            (i["insurer__name"], i["n"], i["total_billed"] or 0, i["total_paid"] or 0)
            for i in insurer_counts
        ]

        data = {
            "total_claims": total_claims,
            "denied_claims": denied_claims,
            "approved_claims": approved_claims,
            "total_billed": total_billed,
            "total_paid": total_paid,
            "top_denial_reasons": top_denial_reasons,
            "top_cpt_codes": top_cpt_codes,
            "by_insurer": by_insurer,
        }
        return Response(MetricsSerializer(data).data)

    @extend_schema(tags=["claims"], summary="Toggle flag for a claim")
    @action(detail=True, methods=["post"], url_path="flag")
    def flag(self, request, pk=None):
        from django.utils import timezone
        claim = self.get_object()
        claim.flagged = not claim.flagged
        if claim.flagged:
            claim.flagged_at = timezone.now()
            claim.flagged_by = request.user if request.user.is_authenticated else None
        else:
            claim.flagged_at = None
            claim.flagged_by = None
        claim.save(update_fields=["flagged", "flagged_at", "flagged_by"])
        return Response(ClaimSerializer(claim).data)

    @extend_schema(tags=["notes"], summary="List or create notes for a claim")
    @action(detail=True, methods=["get", "post"], url_path="notes")
    def notes(self, request, pk=None):
        from .models import ClaimNote
        claim = self.get_object()
        if request.method.lower() == "post":
            text = (request.data.get("text") or "").strip()
            if not text:
                return Response({"detail": "text required"}, status=400)
            note = ClaimNote.objects.create(claim=claim, author=request.user if request.user.is_authenticated else None, text=text)
            from .serializers import ClaimNoteSerializer
            return Response(ClaimNoteSerializer(note).data, status=201)
        notes = claim.notes.select_related("author").all().order_by("-created_at")
        from .serializers import ClaimNoteSerializer
        return Response(ClaimNoteSerializer(notes, many=True).data)

    @extend_schema(tags=["notes"], summary="Delete a specific note from a claim")
    @action(detail=True, methods=["delete"], url_path=r"notes/(?P<note_id>[^/.]+)")
    def delete_note(self, request, pk=None, note_id=None):
        from .models import ClaimNote
        try:
            note = ClaimNote.objects.get(pk=note_id, claim_id=pk)
        except ClaimNote.DoesNotExist:
            return Response({"detail": "Not found"}, status=404)
        note.delete()
        return Response(status=204)


from django.contrib.auth.decorators import login_required


@login_required
def dashboard(request):
    # Basic metrics for charts
    qs = Claim.objects.select_related("insurer")
    agg = qs.aggregate(total_billed=Sum("billed_amount"), total_paid=Sum("paid_amount"))
    total_claims = qs.count()
    denied_claims = qs.filter(status__iexact="Denied").count()
    by_insurer = (
        qs.values("insurer__name")
        .annotate(n=Count("id"), total_billed=Sum("billed_amount"), total_paid=Sum("paid_amount"))
        .order_by("-n")
    )
    import json
    context = {
        "total_claims": total_claims,
        "denied_claims": denied_claims,
        "total_billed": agg["total_billed"] or 0,
        "total_paid": agg["total_paid"] or 0,
        "by_insurer_json": json.dumps(list(by_insurer), default=str),
    }
    return render(request, "claims/dashboard.html", context)


@login_required
def upload_view(request):
    if request.method == "POST":
        form = UploadCSVForm(request.POST, request.FILES)
        if form.is_valid():
            list_file = form.cleaned_data["list_csv"]
            detail_file = form.cleaned_data["detail_csv"]
            mode = form.cleaned_data.get("mode")
            truncate = mode == "overwrite"

            # Save to a temporary file system location and ingest
            import tempfile
            lf = tempfile.NamedTemporaryFile(delete=False, suffix=".csv")
            df = tempfile.NamedTemporaryFile(delete=False, suffix=".csv")
            try:
                lf.write(list_file.read())
                lf.flush()
                df.write(detail_file.read())
                df.flush()
                created, updated = ingest_claims(Path(lf.name), Path(df.name), truncate=truncate)
                messages.success(request, f"Ingested: created={created}, updated={updated}")
                return redirect("dashboard")
            except Exception as e:
                messages.error(request, f"Upload failed: {e}")
            finally:
                try:
                    lf.close(); df.close()
                except Exception:
                    pass
    else:
        form = UploadCSVForm()
    return render(request, "claims/upload.html", {"form": form})


# --- HTMX List + Detail Views ---
from django.core.paginator import Paginator
from django.db.models import Q


@login_required
def claim_list_view(request):
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    insurer = request.GET.get("insurer", "").strip()
    focus = request.GET.get("focus")

    qs = Claim.objects.select_related("insurer").all()
    if q:
        qs = qs.filter(
            Q(external_id__icontains=q)
            | Q(patient_name__icontains=q)
            | Q(insurer__name__icontains=q)
            | Q(status__icontains=q)
        )
    if status:
        qs = qs.filter(status__iexact=status)
    if insurer:
        qs = qs.filter(insurer__name__icontains=insurer)

    paginator = Paginator(qs, 15)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    statuses = [s for s, _ in Claim.STATUS_CHOICES]
    insurers = list(Claim.objects.values_list("insurer__name", flat=True).distinct().order_by("insurer__name"))

    ctx = {
        "page_obj": page_obj,
        "q": q,
        "status": status,
        "insurer": insurer,
        "statuses": statuses,
        "insurers": insurers,
        "focus": focus,
    }

    if request.headers.get("Hx-Request") == "true":
        return render(request, "claims/partials/_table.html", ctx)
    return render(request, "claims/claim_list.html", ctx)


def _detail_context(pk):
    claim = (
        Claim.objects.select_related("insurer")
        .prefetch_related("detail__cpt_codes", "notes", "flags")
        .get(pk=pk)
    )
    is_flagged = bool(getattr(claim, "flagged", False)) or claim.flags.filter(active=True).exists()
    notes = claim.notes.select_related("author").all()[:50]
    return {"claim": claim, "is_flagged": is_flagged, "notes": notes}


@login_required
def claim_detail_partial(request, pk: int):
    ctx = _detail_context(pk)
    return render(request, "claims/partials/_detail.html", ctx)


@login_required
def claim_detail_page(request, pk: int):
    ctx = _detail_context(pk)
    return render(request, "claims/detail_page.html", ctx)


from django.views.decorators.http import require_POST, require_http_methods


@login_required
@require_POST
def toggle_flag(request, pk: int):
    from .models import ClaimFlag

    claim = Claim.objects.get(pk=pk)
    # If an active flag exists, deactivate it; otherwise create one
    active = claim.flags.filter(active=True).first()
    if active:
        active.active = False
        active.save(update_fields=["active"])
    else:
        ClaimFlag.objects.create(claim=claim, user=request.user if request.user.is_authenticated else None, active=True)
    ctx = _detail_context(pk)
    return render(request, "claims/partials/_detail.html", ctx)


@login_required
@require_POST
def add_note(request, pk: int):
    from .models import ClaimNote

    claim = Claim.objects.get(pk=pk)
    text = (request.POST.get("text") or "").strip()
    if not text:
        messages.error(request, "Note text required")
    else:
        ClaimNote.objects.create(
            claim=claim,
            author=request.user if request.user.is_authenticated else None,
            text=text,
        )
    ctx = _detail_context(pk)
    return render(request, "claims/partials/_detail.html", ctx)


# --- HTMX partial endpoints ---

@login_required
@require_POST
def toggle_flag_htmx(request, pk: int):
    import json
    from django.utils import timezone
    claim = get_object_or_404(Claim, pk=pk)
    claim.flagged = not claim.flagged
    if claim.flagged:
        claim.flagged_at = timezone.now()
        claim.flagged_by = request.user
        msg = "Flagged"
    else:
        claim.flagged_at = None
        claim.flagged_by = None
        msg = "Unflagged"
    claim.save(update_fields=["flagged", "flagged_at", "flagged_by"])
    resp = render(request, "claims/partials/_flag_control.html", {"claim": claim})
    resp["HX-Trigger"] = json.dumps({"show-toast": {"message": f"{msg} claim {claim.external_id}"}, "flag-updated": {"id": claim.id}})
    return resp


@login_required
@require_http_methods(["POST"])
def note_create_htmx(request, pk: int):
    import json
    from .models import ClaimNote
    claim = get_object_or_404(Claim, pk=pk)
    text = (request.POST.get("text") or "").strip()
    if not text:
        return HttpResponseBadRequest("Text is required")
    note = ClaimNote.objects.create(claim=claim, author=request.user, text=text)
    resp = render(request, "claims/partials/_note_card.html", {"note": note, "claim": claim})
    resp["HX-Trigger"] = json.dumps({"show-toast": {"message": "Note saved"}})
    return resp


@login_required
@require_http_methods(["DELETE", "POST"])
def note_delete_htmx(request, pk: int, note_id: int):
    import json
    from .models import ClaimNote
    note = get_object_or_404(ClaimNote, pk=note_id, claim_id=pk)
    note.delete()
    resp = HttpResponse(status=204)
    resp["HX-Trigger"] = json.dumps({"note-deleted": {}, "show-toast": {"message": "Note deleted"}})
    return resp


# Notifications removed per request.


# --- Auth portal (login/register) ---
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import login as auth_login, authenticate, logout as auth_logout
from django.views.decorators.csrf import csrf_protect
from .forms import RegisterForm, LoginForm
from .utils import send_welcome_email


@csrf_protect
def auth_portal(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    login_form = LoginForm(request.POST or None, request=request)
    register_form = RegisterForm(request.POST or None)
    action = request.POST.get("form") if request.method == "POST" else None
    if request.method == "POST":
        is_htmx = request.headers.get("HX-Request") == "true"
        if action == "login" and login_form.is_valid():
            user = login_form.get_user()
            if user is not None:
                auth_login(request, user)
                redirect_to = "/claims/"
                if is_htmx:
                    resp = HttpResponse(status=204)
                    resp["HX-Redirect"] = redirect_to
                    return resp
                return redirect(redirect_to)
        elif action == "register" and register_form.is_valid():
            user = register_form.save()
            # Send welcome email non-blocking; do not fail signup on errors
            try:
                send_welcome_email(user)
            except Exception:
                pass
            auth_login(request, user)
            redirect_to = "/claims/"
            if is_htmx:
                resp = HttpResponse(status=204)
                resp["HX-Redirect"] = redirect_to
                return resp
            return redirect(redirect_to)
        # fall-through to show errors
        if is_htmx:
            return render(request, "auth/_card.html", {"login_form": login_form, "register_form": register_form})
    # initial GET
    return render(request, "auth/portal.html", {"login_form": login_form, "register_form": register_form})


# --- Admin dashboard (staff only) ---
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum, Avg, Count, F, ExpressionWrapper, DecimalField


def admin_dashboard(request):
    from .models import Claim, ClaimFlag

    total_flags = ClaimFlag.objects.filter(active=True).count()
    qs = Claim.objects.all()
    # Underpayment = billed - paid
    under_expr = ExpressionWrapper(
        F("billed_amount") - F("paid_amount"),
        output_field=DecimalField(max_digits=12, decimal_places=2),
    )
    agg = qs.aggregate(avg_underpayment=Avg(under_expr))

    # Status breakdown (use plain queryset filters to avoid expression errors)
    denied = qs.filter(status__iexact="Denied").count()
    paid = qs.filter(status__in=["Paid", "Approved"]).count()
    total = qs.count()

    by_status = [
        {"label": "Denied", "value": denied},
        {"label": "Paid/Approved", "value": paid},
        {"label": "Other", "value": max(total - denied - paid, 0)},
    ]

    context = {
        "total_flags": total_flags,
        "avg_underpayment": agg.get("avg_underpayment") or 0,
        "by_status_json": __import__("json").dumps(by_status),
    }
    # Extra charts
    # Top insurers by claim count
    by_insurer = (
        qs.values("insurer__name").annotate(n=Count("id")).order_by("-n")[:10]
    )
    context["top_insurers_json"] = __import__("json").dumps(list(by_insurer))

    # Underpayment distribution (bins)
    bins = [
        (0, 5000, "0-5k"),
        (5000, 25000, "5k-25k"),
        (25000, 100000, "25k-100k"),
        (100000, 500000, "100k-500k"),
        (500000, 10**12, ">500k"),
    ]
    counts = {label: 0 for _, _, label in bins}
    for b, p in qs.values_list("billed_amount", "paid_amount"):
        try:
            under = float(b) - float(p)
        except Exception:
            under = 0.0
        if under < 0:
            under = 0
        for lo, hi, label in bins:
            if lo <= under < hi:
                counts[label] += 1
                break
    under_bins = [{"label": k, "value": v} for k, v in counts.items()]
    context["under_bins_json"] = __import__("json").dumps(under_bins)

    return render(request, "admin/dashboard.html", context)


def logout_view(request):
    """Logs out the user and redirects to the auth portal.

    Accepts both GET and POST for convenience in this challenge app.
    """
    auth_logout(request)
    return redirect("auth-portal")
