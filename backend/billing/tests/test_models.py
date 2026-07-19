from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from billing.models import Campaign, Invoice, InvoiceLine, LineItem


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
