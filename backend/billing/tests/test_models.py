from decimal import Decimal
from unittest.mock import patch

from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from billing.models import Campaign, ChangeLog, Invoice, InvoiceLine, LineItem


class BillingModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.campaign = Campaign.objects.create(
            id=1,
            name="Test Campaign",
        )
        cls.line_item = LineItem.objects.create(
            id=1,
            campaign=cls.campaign,
            name="Test Line Item",
            booked_amount=Decimal("1000.00"),
        )
        cls.invoice = Invoice.objects.create(
            campaign=cls.campaign,
            invoice_number="INV-000001",
        )

    def test_invoice_line_rejects_line_item_from_another_campaign(self):
        other_campaign = Campaign.objects.create(id=2, name="Other Campaign")
        other_line_item = LineItem.objects.create(
            id=2,
            campaign=other_campaign,
            name="Other Line Item",
            booked_amount=Decimal("100.00"),
        )
        invoice_line = InvoiceLine(
            invoice=self.invoice,
            line_item=other_line_item,
            actual_amount=Decimal("50.00"),
            adjustment=Decimal("0.00"),
        )

        with self.assertRaises(ValidationError):
            invoice_line.full_clean()

    def test_final_amount_is_actual_amount_plus_adjustment(self):
        invoice_line = InvoiceLine.objects.create(
            invoice=self.invoice,
            line_item=self.line_item,
            actual_amount=Decimal("900.00"),
            adjustment=Decimal("-50.25"),
        )

        self.assertEqual(invoice_line.final_amount, Decimal("849.75"))

    def test_booked_amount_cannot_be_negative(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                LineItem.objects.create(
                    id=2,
                    campaign=self.campaign,
                    name="Invalid Line Item",
                    booked_amount=Decimal("-0.01"),
                )

    def test_actual_amount_cannot_be_negative(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                InvoiceLine.objects.create(
                    invoice=self.invoice,
                    line_item=self.line_item,
                    actual_amount=Decimal("-0.01"),
                    adjustment=Decimal("0.00"),
                )

    def test_adjustment_accepts_negative_zero_and_positive_values(self):
        invoice_line = InvoiceLine.objects.create(
            invoice=self.invoice,
            line_item=self.line_item,
            actual_amount=Decimal("900.00"),
        )

        for adjustment in (
            Decimal("-25.00"),
            Decimal("0.00"),
            Decimal("25.00"),
        ):
            with self.subTest(adjustment=adjustment):
                invoice_line.adjustment = adjustment
                invoice_line.save(update_fields=["adjustment"])
                invoice_line.refresh_from_db()
                self.assertEqual(invoice_line.adjustment, adjustment)

    def test_same_line_item_cannot_be_added_to_invoice_twice(self):
        InvoiceLine.objects.create(
            invoice=self.invoice,
            line_item=self.line_item,
            actual_amount=Decimal("900.00"),
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                InvoiceLine.objects.create(
                    invoice=self.invoice,
                    line_item=self.line_item,
                    actual_amount=Decimal("950.00"),
                )

    def test_campaign_with_related_records_cannot_be_deleted(self):
        with self.assertRaises(ProtectedError):
            self.campaign.delete()

    def test_invoiced_line_item_cannot_be_deleted(self):
        InvoiceLine.objects.create(
            invoice=self.invoice,
            line_item=self.line_item,
            actual_amount=Decimal("900.00"),
        )

        with self.assertRaises(ProtectedError):
            self.line_item.delete()


class ChangeLogModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.campaign = Campaign.objects.create(id=10, name="Campaign")
        cls.line_item = LineItem.objects.create(
            id=100,
            campaign=cls.campaign,
            name="Display",
            booked_amount=Decimal("1000.00"),
        )
        cls.invoice = Invoice.objects.create(
            campaign=cls.campaign,
            invoice_number="INV-CHANGE-001",
        )
        cls.invoice_line = InvoiceLine.objects.create(
            invoice=cls.invoice,
            line_item=cls.line_item,
            actual_amount=Decimal("900.00"),
            adjustment=Decimal("0.00"),
        )

    def test_create_does_not_write_change_log(self):
        self.assertFalse(ChangeLog.objects.exists())

    def test_object_lookup_index_starts_with_high_cardinality_object_id(self):
        index = next(
            index for index in ChangeLog._meta.indexes if index.name == "change_log_object_time_idx"
        )

        self.assertEqual(index.fields, ["object_id", "content_type", "-created_at"])

    def test_update_records_old_and_new_values(self):
        self.invoice_line.adjustment = Decimal("25.50")
        self.invoice_line.save(update_fields=["adjustment"])

        change_log = ChangeLog.objects.get()
        expected_content_type = ContentType.objects.get_for_model(InvoiceLine)
        self.assertEqual(change_log.content_type, expected_content_type)
        self.assertEqual(change_log.object_id, self.invoice_line.pk)
        self.assertEqual(
            change_log.changes,
            {"adjustment": {"old": "0.00", "new": "25.50"}},
        )

    def test_multiple_field_changes_create_one_log_entry(self):
        self.invoice_line.actual_amount = Decimal("950.00")
        self.invoice_line.adjustment = Decimal("-10.00")
        self.invoice_line.save(update_fields=["actual_amount", "adjustment"])

        self.assertEqual(ChangeLog.objects.count(), 1)
        self.assertEqual(
            ChangeLog.objects.get().changes,
            {
                "actual_amount": {"old": "900.00", "new": "950.00"},
                "adjustment": {"old": "0.00", "new": "-10.00"},
            },
        )

    def test_unchanged_value_does_not_write_change_log(self):
        self.invoice_line.adjustment = Decimal("0.00")
        self.invoice_line.save(update_fields=["adjustment"])

        self.assertFalse(ChangeLog.objects.exists())

    def test_outer_transaction_rollback_removes_change_and_log(self):
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                self.invoice_line.adjustment = Decimal("50.00")
                self.invoice_line.save(update_fields=["adjustment"])
                raise RuntimeError("rollback")

        self.invoice_line.refresh_from_db()
        self.assertEqual(self.invoice_line.adjustment, Decimal("0.00"))
        self.assertFalse(ChangeLog.objects.exists())

    def test_change_log_failure_rolls_back_business_change(self):
        self.invoice_line.adjustment = Decimal("75.00")

        with patch.object(ChangeLog, "save", side_effect=IntegrityError("log failed")):
            with self.assertRaises(IntegrityError):
                self.invoice_line.save(update_fields=["adjustment"])

        self.invoice_line.refresh_from_db()
        self.assertEqual(self.invoice_line.adjustment, Decimal("0.00"))
        self.assertFalse(ChangeLog.objects.exists())
