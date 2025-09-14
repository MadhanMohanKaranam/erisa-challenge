from django.core.management.base import BaseCommand, CommandError
from pathlib import Path

from claims.ingestion import ingest_claims


class Command(BaseCommand):
    help = "Ingest claims list and detail CSVs (pipe-delimited)."

    def add_arguments(self, parser):
        parser.add_argument("list_csv", type=str, help="Path to claim_list_data.csv (| delimited)")
        parser.add_argument("detail_csv", type=str, help="Path to claim_detail_data.csv (| delimited)")
        parser.add_argument("--truncate", action="store_true", help="Delete existing data before import")

    def handle(self, *args, **options):
        list_path = Path(options["list_csv"]).resolve()
        detail_path = Path(options["detail_csv"]).resolve()
        if not list_path.exists() or not detail_path.exists():
            raise CommandError("CSV file(s) not found.")

        created, updated = ingest_claims(list_path, detail_path, truncate=options["truncate"])
        self.stdout.write(self.style.SUCCESS(f"Ingest complete. created={created} updated={updated}"))
