from pathlib import Path

from django.test import TestCase

from claims.ingestion import ingest_claims
from claims.models import Claim, ClaimDetail, Insurer


class IngestionTests(TestCase):
    def test_basic_ingest(self):
        base = Path("/tmp")
        list_csv = base / "test_claim_list.csv"
        detail_csv = base / "test_claim_detail.csv"

        list_csv.write_text(
            "\n".join([
                "id|patient_name|billed_amount|paid_amount|status|insurer_name|discharge_date",
                "30001|Alice Smith|1000.00|500.00|Denied|Acme Health|2024-01-01",
            ]),
            encoding="utf-8",
        )

        detail_csv.write_text(
            "\n".join([
                "id|claim_id|denial_reason|cpt_codes",
                "1|30001|Out-of-network provider|90834,90837",
            ]),
            encoding="utf-8",
        )

        created, updated = ingest_claims(list_csv, detail_csv, truncate=True)
        self.assertEqual(created, 1)
        self.assertEqual(updated, 0)
        self.assertEqual(Claim.objects.count(), 1)
        c = Claim.objects.get(external_id="30001")
        self.assertEqual(c.insurer.name, "Acme Health")
        self.assertEqual(c.detail.denial_reason.text, "Out-of-network provider")
        self.assertEqual(c.detail.cpt_codes.count(), 2)

