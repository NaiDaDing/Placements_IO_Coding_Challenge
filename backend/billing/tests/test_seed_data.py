import json
from decimal import Decimal
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from billing.models import Campaign, ChangeLog, Invoice, InvoiceLine, LineItem


class SeedDataCommandTests(TestCase):
    def setUp(self):
        self.temporary_directory = TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        temporary_root = Path(self.temporary_directory.name)
        self.base_dir = temporary_root / "backend"
        self.data_path = temporary_root / "data" / "placements_teaser_data.json"
        self.data_path.parent.mkdir()

    def write_rows(self, rows):
        self.data_path.write_text(json.dumps(rows), encoding="utf-8")

    def valid_rows(self):
        return [
            {
                "id": 1,
                "campaign_id": 10,
                "campaign_name": "Campaign A",
                "line_item_name": "Line Item A",
                "booked_amount": 100.125,
                "actual_amount": 90.125,
                "adjustments": -5.125,
            },
            {
                "id": 2,
                "campaign_id": 10,
                "campaign_name": "Campaign A",
                "line_item_name": "Line Item B",
                "booked_amount": 200,
                "actual_amount": 190,
                "adjustments": 0,
            },
            {
                "id": 3,
                "campaign_id": 20,
                "campaign_name": "Campaign B",
                "line_item_name": "Line Item C",
                "booked_amount": 300,
                "actual_amount": 280,
                "adjustments": 10,
            },
        ]

    def run_seed(self, *, stdout=None):
        command_output = stdout if stdout is not None else StringIO()

        with self.settings(BASE_DIR=self.base_dir):
            call_command("seed_data", stdout=command_output)

    def test_command_creates_expected_records_and_rounds_money(self):
        self.write_rows(self.valid_rows())

        self.run_seed()

        self.assertEqual(Campaign.objects.count(), 2)
        self.assertEqual(LineItem.objects.count(), 3)
        self.assertEqual(Invoice.objects.count(), 2)
        self.assertEqual(InvoiceLine.objects.count(), 3)
        self.assertEqual(ChangeLog.objects.count(), 0)

        line_item = LineItem.objects.get(pk=1)
        invoice_line = InvoiceLine.objects.get(line_item=line_item)
        self.assertEqual(line_item.booked_amount, Decimal("100.13"))
        self.assertEqual(invoice_line.actual_amount, Decimal("90.13"))
        self.assertEqual(invoice_line.adjustment, Decimal("-5.13"))
        self.assertEqual(invoice_line.invoice.invoice_number, "INV-000010-001")

    def test_rerun_is_idempotent_and_preserves_edited_adjustment(self):
        self.write_rows(self.valid_rows())
        self.run_seed()

        invoice_line = InvoiceLine.objects.get(line_item_id=1)
        invoice_line.adjustment = Decimal("42.00")
        invoice_line.save(update_fields=["adjustment"])

        self.run_seed()

        self.assertEqual(Campaign.objects.count(), 2)
        self.assertEqual(LineItem.objects.count(), 3)
        self.assertEqual(Invoice.objects.count(), 2)
        self.assertEqual(InvoiceLine.objects.count(), 3)
        invoice_line.refresh_from_db()
        self.assertEqual(invoice_line.adjustment, Decimal("42.00"))
        self.assertEqual(ChangeLog.objects.count(), 1)

    def test_rerun_logs_source_changes_to_existing_records(self):
        rows = self.valid_rows()
        self.write_rows(rows)
        self.run_seed()

        rows[0]["actual_amount"] = 95
        self.write_rows(rows)
        self.run_seed()

        change_log = ChangeLog.objects.get()
        invoice_line = InvoiceLine.objects.get(line_item_id=1)
        self.assertEqual(change_log.object_id, invoice_line.pk)
        self.assertEqual(
            change_log.changes,
            {"actual_amount": {"old": "90.13", "new": "95.00"}},
        )

    def test_invalid_json_raises_command_error(self):
        self.data_path.write_text("not valid JSON", encoding="utf-8")

        with self.assertRaises(CommandError):
            self.run_seed()

    def test_invalid_row_rolls_back_the_entire_import(self):
        rows = self.valid_rows()
        rows.append({"id": 4})
        self.write_rows(rows)

        with self.assertRaises(KeyError):
            self.run_seed()

        self.assertEqual(Campaign.objects.count(), 0)
        self.assertEqual(LineItem.objects.count(), 0)
        self.assertEqual(Invoice.objects.count(), 0)
        self.assertEqual(InvoiceLine.objects.count(), 0)

    def test_output_reports_summary_counts(self):
        self.write_rows(self.valid_rows())
        first_output = StringIO()
        second_output = StringIO()

        self.run_seed(stdout=first_output)
        self.run_seed(stdout=second_output)

        created_output = first_output.getvalue()
        existing_output = second_output.getvalue()

        self.assertIn("campaigns created: 2", created_output)
        self.assertIn("invoices created: 2", created_output)
        self.assertIn("line items created: 3", created_output)
        self.assertIn("invoice lines created: 3", created_output)
        self.assertIn("Imported 3 rows.", created_output)

        self.assertIn("campaigns updated: 2", existing_output)
        self.assertIn("invoices skipped: 2", existing_output)
        self.assertIn("line items updated: 3", existing_output)
        self.assertIn("invoice lines skipped: 3", existing_output)
