import json
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from billing.models import Campaign, Invoice, InvoiceLine, LineItem

MONEY_QUANTUM = Decimal("0.01")
PROGRESS_INTERVAL = 1000


def money_rounding(value):
    try:
        return Decimal(value).quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"Invalid monetary value: {value!r}") from exc


class Command(BaseCommand):
    help = "Import the json data set into DB"

    @transaction.atomic
    def handle(self, *args, **options):
        data_path = settings.BASE_DIR.parent / "data" / "placements_teaser_data.json"
        rows = self._load_rows(data_path)
        total_rows = len(rows)

        campaign_cache = {}
        invoice_cache = {}
        counts = Counter()

        for row_number, row in enumerate(rows, start=1):
            campaign_id = row["campaign_id"]
            campaign = campaign_cache.get(campaign_id)

            if campaign is None:
                campaign, campaign_created = Campaign.objects.update_or_create(
                    id=campaign_id,
                    defaults={"name": row["campaign_name"]},
                )
                campaign_cache[campaign_id] = campaign
                counts["campaigns created" if campaign_created else "campaigns updated"] += 1

            invoice = invoice_cache.get(campaign_id)

            if invoice is None:
                invoice, invoice_created = Invoice.objects.get_or_create(
                    invoice_number=f"INV-{campaign_id:06d}-001",
                    defaults={"campaign": campaign},
                )
                invoice_cache[campaign_id] = invoice
                counts["invoices created" if invoice_created else "invoices skipped"] += 1

            line_item, line_item_created = LineItem.objects.update_or_create(
                id=row["id"],
                defaults={
                    "campaign": campaign,
                    "name": row["line_item_name"],
                    "booked_amount": money_rounding(row["booked_amount"]),
                },
            )
            counts["line items created" if line_item_created else "line items updated"] += 1

            actual_amount = money_rounding(row["actual_amount"])
            invoice_line, invoice_line_created = InvoiceLine.objects.get_or_create(
                invoice=invoice,
                line_item=line_item,
                defaults={
                    "actual_amount": actual_amount,
                    "adjustment": money_rounding(row["adjustments"]),
                },
            )

            if invoice_line_created:
                counts["invoice lines created"] += 1
            elif invoice_line.actual_amount != actual_amount:
                invoice_line.actual_amount = actual_amount
                invoice_line.save(update_fields=["actual_amount", "updated_at"])
                counts["invoice lines updated"] += 1
            else:
                counts["invoice lines skipped"] += 1

            if row_number % PROGRESS_INTERVAL == 0:
                self.stdout.write(f"Processed {row_number:,}/{total_rows:,} rows...")

        for label in sorted(counts):
            self.stdout.write(f"{label}: {counts[label]:,}")
        self.stdout.write(self.style.SUCCESS(f"Imported {total_rows:,} rows."))

    def _load_rows(self, data_path):
        if not data_path.is_file():
            raise CommandError(f"Seed data file does not exist: {data_path}")

        try:
            with data_path.open(encoding="utf-8") as data_file:
                rows = json.load(data_file, parse_float=Decimal)
        except (OSError, json.JSONDecodeError) as exc:
            raise CommandError(f"Unable to read seed data: {exc}") from exc

        if not isinstance(rows, list):
            raise CommandError("Seed data must be a JSON array.")

        return rows
