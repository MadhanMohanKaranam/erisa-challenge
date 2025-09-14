from django.contrib import admin

from .models import Claim, ClaimDetail, CPTCode, DenialReason, Insurer, ClaimFlag, ClaimNote


@admin.register(Insurer)
class InsurerAdmin(admin.ModelAdmin):
    search_fields = ["name"]


class ClaimDetailInline(admin.StackedInline):
    model = ClaimDetail
    can_delete = False
    extra = 0


@admin.register(Claim)
class ClaimAdmin(admin.ModelAdmin):
    list_display = (
        "external_id",
        "patient_name",
        "insurer",
        "status",
        "billed_amount",
        "paid_amount",
        "discharge_date",
        "flagged",
        "flagged_at",
        "flagged_by",
    )
    list_filter = ("status", "insurer", "flagged")
    search_fields = ("external_id", "patient_name")
    inlines = [ClaimDetailInline]

    actions = ["mark_flagged", "mark_unflagged"]

    def mark_flagged(self, request, queryset):
        from django.utils import timezone

        queryset.update(flagged=True, flagged_at=timezone.now(), flagged_by=request.user)
    mark_flagged.short_description = "Flag selected claims"

    def mark_unflagged(self, request, queryset):
        queryset.update(flagged=False, flagged_at=None, flagged_by=None)
    mark_unflagged.short_description = "Unflag selected claims"


@admin.register(CPTCode)
class CPTCodeAdmin(admin.ModelAdmin):
    search_fields = ["code"]


@admin.register(DenialReason)
class DenialReasonAdmin(admin.ModelAdmin):
    search_fields = ["text"]


@admin.register(ClaimFlag)
class ClaimFlagAdmin(admin.ModelAdmin):
    list_display = ("claim", "active", "user", "created_at")
    list_filter = ("active",)
    search_fields = ("claim__external_id",)


@admin.register(ClaimNote)
class ClaimNoteAdmin(admin.ModelAdmin):
    list_display = ("claim", "author", "created_at", "updated_at")
    search_fields = ("claim__external_id", "text")

