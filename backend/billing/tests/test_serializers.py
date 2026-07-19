from decimal import Decimal

from django.test import TestCase

from billing.models import Campaign, Invoice, InvoiceLine, LineItem
from billing.serializers import (
    AdjustmentUpdateSerializer,
    CampaignRefSerializer,
    CampaignSerializer,
    InvoiceDetailSerializer,
    InvoiceLineSerializer,
    InvoiceListSerializer,
    LineItemSerializer,
)
from billing.views import campaigns_with_totals


class BillingSerializerTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.campaign = Campaign.objects.create(id=10, name="Summer Campaign")
        cls.first_line_item = LineItem.objects.create(
            id=101,
            campaign=cls.campaign,
            name="Homepage Display",
            booked_amount=Decimal("1000.00"),
        )
        cls.second_line_item = LineItem.objects.create(
            id=102,
            campaign=cls.campaign,
            name="Newsletter",
            booked_amount=Decimal("500.00"),
        )
        cls.invoice = Invoice.objects.create(
            campaign=cls.campaign,
            invoice_number="INV-000010-001",
        )
        cls.first_invoice_line = InvoiceLine.objects.create(
            invoice=cls.invoice,
            line_item=cls.first_line_item,
            actual_amount=Decimal("900.00"),
            adjustment=Decimal("-25.50"),
        )
        cls.second_invoice_line = InvoiceLine.objects.create(
            invoice=cls.invoice,
            line_item=cls.second_line_item,
            actual_amount=Decimal("450.00"),
            adjustment=Decimal("10.00"),
        )

    def test_campaign_ref_serializer_returns_identity_fields(self):
        data = CampaignRefSerializer(self.campaign).data

        self.assertEqual(data["id"], 10)
        self.assertEqual(data["name"], "Summer Campaign")
        self.assertIn("created_at", data)
        self.assertIn("updated_at", data)

    def test_campaign_serializer_returns_annotated_totals(self):
        campaign = campaigns_with_totals().get(pk=self.campaign.pk)

        data = CampaignSerializer(campaign).data

        self.assertEqual(data["line_item_count"], 2)
        self.assertEqual(data["total_booked_amount"], "1500.00")
        self.assertEqual(data["total_actual_amount"], "1350.00")

    def test_line_item_serializer_includes_campaign_context(self):
        data = LineItemSerializer(self.first_line_item).data

        self.assertEqual(data["campaign"], 10)
        self.assertEqual(data["campaign_name"], "Summer Campaign")
        self.assertEqual(data["booked_amount"], "1000.00")

    def test_invoice_line_serializer_nests_line_item_and_calculates_final_amount(self):
        data = InvoiceLineSerializer(self.first_invoice_line).data

        self.assertEqual(data["line_item"]["id"], 101)
        self.assertEqual(data["actual_amount"], "900.00")
        self.assertEqual(data["adjustment"], "-25.50")
        self.assertEqual(data["final_amount"], "874.50")

    def test_invoice_list_serializer_returns_summary(self):
        data = InvoiceListSerializer(self.invoice).data

        self.assertEqual(data["invoice_number"], "INV-000010-001")
        self.assertEqual(data["campaign"]["id"], 10)
        self.assertEqual(data["campaign"]["name"], "Summer Campaign")
        self.assertEqual(data["total_amount"], "1334.50")
        self.assertNotIn("lines", data)

    def test_invoice_detail_serializer_returns_lines_and_totals(self):
        data = InvoiceDetailSerializer(self.invoice).data

        self.assertEqual(len(data["lines"]), 2)
        self.assertEqual(data["total_actual_amount"], "1350.00")
        self.assertEqual(data["total_adjustment"], "-15.50")
        self.assertEqual(data["total_amount"], "1334.50")

    def test_representation_serializers_expose_no_writable_fields(self):
        serializers = (
            CampaignSerializer(),
            LineItemSerializer(),
            InvoiceLineSerializer(),
            InvoiceListSerializer(),
            InvoiceDetailSerializer(),
        )

        for serializer in serializers:
            with self.subTest(serializer=serializer.__class__.__name__):
                writable_fields = [
                    name for name, field in serializer.fields.items() if not field.read_only
                ]
                self.assertEqual(writable_fields, [])

    def test_adjustment_update_serializer_updates_only_adjustment(self):
        serializer = AdjustmentUpdateSerializer(
            self.first_invoice_line,
            data={"adjustment": "125.75", "actual_amount": "1.00"},
            partial=True,
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.first_invoice_line.refresh_from_db()
        self.assertEqual(self.first_invoice_line.adjustment, Decimal("125.75"))
        self.assertEqual(self.first_invoice_line.actual_amount, Decimal("900.00"))

    def test_adjustment_update_serializer_accepts_negative_adjustment(self):
        serializer = AdjustmentUpdateSerializer(
            self.first_invoice_line,
            data={"adjustment": "-100.25"},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        updated_line = serializer.save()
        self.assertEqual(updated_line.adjustment, Decimal("-100.25"))

    def test_adjustment_update_serializer_rejects_invalid_precision(self):
        serializer = AdjustmentUpdateSerializer(
            self.first_invoice_line,
            data={"adjustment": "10.999"},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("adjustment", serializer.errors)
