from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Iterable

from django.db import transaction

from .models import Claim, ClaimDetail, CPTCode, DenialReason, Insurer


def ingest_claims(list_csv: Path, detail_csv: Path, truncate: bool = False) -> tuple[int, int]:
    list_path = Path(list_csv).resolve()
    detail_path = Path(detail_csv).resolve()
    if not list_path.exists() or not detail_path.exists():
        raise FileNotFoundError("CSV file(s) not found")

    if truncate:
        ClaimDetail.objects.all().delete()
        Claim.objects.all().delete()
        DenialReason.objects.all().delete()
        CPTCode.objects.all().delete()
        Insurer.objects.all().delete()

    list_rows = _read_pipe_csv(list_path)
    detail_rows = _read_pipe_csv(detail_path)

    details_by_claim = {row.get("claim_id"): row for row in detail_rows if row.get("claim_id")}

    created, updated = 0, 0
    with transaction.atomic():
        for row in list_rows:
            external_id = row.get("id") or row.get("claim_id")
            if not external_id:
                continue

            insurer_name = (row.get("insurer_name") or "").strip()
            insurer, _ = Insurer.objects.get_or_create(name=insurer_name or "Unknown")

            defaults = {
                "patient_name": row.get("patient_name", "").strip(),
                "billed_amount": _to_decimal(row.get("billed_amount")),
                "paid_amount": _to_decimal(row.get("paid_amount")),
                "status": (row.get("status") or "Pending").strip() or "Pending",
                "insurer": insurer,
                "discharge_date": _to_date(row.get("discharge_date")),
                "source_file": str(list_path.name),
            }

            obj, is_created = Claim.objects.update_or_create(external_id=str(external_id), defaults=defaults)
            created += int(is_created)
            updated += int(not is_created)

            drow = details_by_claim.get(str(external_id))
            if drow is not None:
                denial_text = (drow.get("denial_reason") or "").strip()
                denial = None
                if denial_text:
                    denial, _ = DenialReason.objects.get_or_create(text=denial_text)
                detail, _ = ClaimDetail.objects.get_or_create(claim=obj, defaults={"denial_reason": denial})
                if denial and detail.denial_reason_id != denial.id:
                    detail.denial_reason = denial
                    detail.save(update_fields=["denial_reason"])
                codes = [c.strip() for c in (drow.get("cpt_codes") or "").split(",") if c.strip()]
                if codes:
                    cpt_objs = [CPTCode.objects.get_or_create(code=c)[0] for c in codes]
                    detail.cpt_codes.set(cpt_objs)

    return created, updated


def _read_pipe_csv(path: Path) -> Iterable[dict]:
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f, delimiter="|")
        try:
            header = next(reader)
        except StopIteration:
            return []
        fields = [h.strip() for h in header]
        for row in reader:
            if len(row) < len(fields):
                row = row + [""] * (len(fields) - len(row))
            yield {fields[i]: (row[i] if i < len(row) else "").strip() for i in range(len(fields))}


def _to_decimal(s: str | None):
    if not s:
        return 0
    try:
        return float(s)
    except Exception:
        try:
            return float(str(s).replace(",", ""))
        except Exception:
            return 0


def _to_date(s: str | None):
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s.strip(), fmt).date()
        except Exception:
            continue
    return None

