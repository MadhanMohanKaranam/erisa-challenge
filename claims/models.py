from __future__ import annotations

from django.db import models
from django.conf import settings


class Insurer(models.Model):
    name = models.CharField(max_length=200, unique=True)

    def __str__(self) -> str:  # pragma: no cover
        return self.name


class Claim(models.Model):
    STATUS_CHOICES = (
        ("Denied", "Denied"),
        ("Under Review", "Under Review"),
        ("Approved", "Approved"),
        ("Paid", "Paid"),
        ("Pending", "Pending"),
    )

    external_id = models.CharField(max_length=64, unique=True, db_index=True)
    patient_name = models.CharField(max_length=200)
    billed_amount = models.DecimalField(max_digits=12, decimal_places=2)
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=32, choices=STATUS_CHOICES)
    insurer = models.ForeignKey(Insurer, on_delete=models.PROTECT, related_name="claims")
    discharge_date = models.DateField(null=True, blank=True)

    source_file = models.CharField(max_length=255, blank=True)
    ingested_at = models.DateTimeField(auto_now_add=True)

    # Review/flag fields
    flagged = models.BooleanField(default=False)
    flagged_at = models.DateTimeField(null=True, blank=True)
    flagged_by = models.ForeignKey(
        getattr(settings, "AUTH_USER_MODEL", "auth.User"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="flagged_claims",
    )

    class Meta:
        ordering = ["-discharge_date", "-id"]

    def __str__(self) -> str:  # pragma: no cover
        return f"Claim {self.external_id} - {self.patient_name}"


class DenialReason(models.Model):
    text = models.CharField(max_length=255, unique=True)

    def __str__(self) -> str:  # pragma: no cover
        return self.text


class CPTCode(models.Model):
    code = models.CharField(max_length=16, unique=True)

    def __str__(self) -> str:  # pragma: no cover
        return self.code


class ClaimDetail(models.Model):
    claim = models.OneToOneField(Claim, on_delete=models.CASCADE, related_name="detail")
    denial_reason = models.ForeignKey(
        DenialReason, on_delete=models.SET_NULL, null=True, blank=True, related_name="claim_details"
    )
    cpt_codes = models.ManyToManyField(CPTCode, related_name="claim_details", blank=True)

    def __str__(self) -> str:  # pragma: no cover
        return f"Detail for {self.claim.external_id}"


class ClaimFlag(models.Model):
    claim = models.ForeignKey(Claim, on_delete=models.CASCADE, related_name="flags")
    user = models.ForeignKey(getattr(settings, "AUTH_USER_MODEL", "auth.User"), on_delete=models.SET_NULL, null=True, blank=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:  # pragma: no cover
        return f"Flag({self.claim.external_id}, active={self.active})"


class ClaimNote(models.Model):
    claim = models.ForeignKey(Claim, on_delete=models.CASCADE, related_name="notes")
    author = models.ForeignKey(
        getattr(settings, "AUTH_USER_MODEL", "auth.User"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="claim_notes",
    )
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:  # pragma: no cover
        return f"Note({self.claim.external_id})"


"""Notification feature removed as per request."""
