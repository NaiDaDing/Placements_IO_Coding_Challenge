from decimal import Decimal

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from billing.models import Campaign, ChangeLog, Invoice, InvoiceLine, LineItem


class BillingAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.campaign = Campaign.objects.create(id=10, name="Summer Campaign")
        cls.other_campaign = Campaign.objects.create(id=20, name="Winter Campaign")
        cls.line_item = LineItem.objects.create(
            id=101,
            campaign=cls.campaign,
            name="Homepage Display",
            booked_amount=Decimal("1000.00"),
        )
        cls.other_line_item = LineItem.objects.create(
            id=201,
            campaign=cls.other_campaign,
            name="Newsletter",
            booked_amount=Decimal("500.00"),
        )
        cls.invoice = Invoice.objects.create(
            campaign=cls.campaign,
            invoice_number="INV-000010-001",
        )
        cls.second_line_item = LineItem.objects.create(
            id=102,
            campaign=cls.campaign,
            name="Sidebar Display",
            booked_amount=Decimal("2000.00"),
        )
        cls.invoice_line = InvoiceLine.objects.create(
            invoice=cls.invoice,
            line_item=cls.line_item,
            actual_amount=Decimal("900.00"),
            adjustment=Decimal("-25.50"),
        )
        cls.second_invoice_line = InvoiceLine.objects.create(
            invoice=cls.invoice,
            line_item=cls.second_line_item,
            actual_amount=Decimal("1500.00"),
            adjustment=Decimal("0.00"),
        )

    def test_campaign_list_is_paginated_and_searchable(self):
        response = self.client.get(reverse("billing:campaign-list"), {"search": "Summer"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.campaign.id)

    def test_campaign_detail_returns_campaign_with_totals(self):
        response = self.client.get(
            reverse("billing:campaign-detail", kwargs={"pk": self.campaign.pk})
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Summer Campaign")
        self.assertEqual(response.data["line_item_count"], 2)
        self.assertEqual(response.data["total_booked_amount"], "3000.00")
        self.assertEqual(response.data["total_actual_amount"], "2400.00")

    def test_campaign_totals_are_zero_without_billing_activity(self):
        campaign = Campaign.objects.create(id=30, name="Draft Campaign")

        response = self.client.get(reverse("billing:campaign-detail", kwargs={"pk": campaign.pk}))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["line_item_count"], 0)
        self.assertEqual(response.data["total_booked_amount"], "0.00")
        self.assertEqual(response.data["total_actual_amount"], "0.00")

    def test_campaign_booked_total_is_not_inflated_by_multiple_invoices(self):
        second_invoice = Invoice.objects.create(
            campaign=self.campaign,
            invoice_number="INV-000010-002",
        )
        InvoiceLine.objects.create(
            invoice=second_invoice,
            line_item=self.line_item,
            actual_amount=Decimal("100.00"),
            adjustment=Decimal("0.00"),
        )

        response = self.client.get(
            reverse("billing:campaign-detail", kwargs={"pk": self.campaign.pk})
        )

        self.assertEqual(response.data["total_booked_amount"], "3000.00")
        self.assertEqual(response.data["total_actual_amount"], "2500.00")

    def test_line_item_list_can_be_filtered_by_campaign(self):
        response = self.client.get(
            reverse("billing:line-item-list"),
            {"campaign": self.campaign.pk},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        result_ids = {result["id"] for result in response.data["results"]}
        self.assertEqual(result_ids, {self.line_item.id, self.second_line_item.id})

    def test_line_item_detail_returns_not_found_for_unknown_id(self):
        response = self.client.get(reverse("billing:line-item-detail", kwargs={"pk": 999}))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_invoice_list_returns_summary_without_lines(self):
        response = self.client.get(reverse("billing:invoice-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        invoice = response.data["results"][0]
        self.assertEqual(invoice["invoice_number"], "INV-000010-001")
        self.assertEqual(invoice["total_amount"], "2374.50")
        self.assertNotIn("lines", invoice)

    def test_invoice_detail_returns_nested_lines_and_totals(self):
        response = self.client.get(
            reverse("billing:invoice-detail", kwargs={"pk": self.invoice.pk})
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["lines"]), 2)
        self.assertEqual(response.data["total_actual_amount"], "2400.00")
        self.assertEqual(response.data["total_adjustment"], "-25.50")
        self.assertEqual(response.data["total_amount"], "2374.50")

    def test_patch_invoice_line_adjustment(self):
        response = self.client.patch(
            reverse(
                "billing:invoice-line-adjustment",
                kwargs={"pk": self.invoice_line.pk},
            ),
            {"adjustment": "75.25"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {"adjustment": "75.25"})
        self.invoice_line.refresh_from_db()
        self.assertEqual(self.invoice_line.adjustment, Decimal("75.25"))
        self.assertEqual(self.invoice_line.actual_amount, Decimal("900.00"))
        self.assertEqual(
            ChangeLog.objects.get().changes,
            {"adjustment": {"old": "-25.50", "new": "75.25"}},
        )

    def test_invoice_line_change_history_is_paginated_and_stably_ordered(self):
        self.invoice_line.adjustment = Decimal("10.00")
        self.invoice_line.save(update_fields=["adjustment"])
        first_log = ChangeLog.objects.get()
        self.invoice_line.adjustment = Decimal("20.00")
        self.invoice_line.save(update_fields=["adjustment"])
        second_log = ChangeLog.objects.exclude(pk=first_log.pk).get()
        ChangeLog.objects.filter(pk__in=[first_log.pk, second_log.pk]).update(
            created_at=timezone.now()
        )

        response = self.client.get(
            reverse(
                "billing:invoice-line-change-history",
                kwargs={"pk": self.invoice_line.pk},
            )
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        self.assertEqual(
            [item["id"] for item in response.data["results"]],
            [second_log.id, first_log.id],
        )
        self.assertEqual(
            response.data["results"][0]["changes"],
            {"adjustment": {"old": "10.00", "new": "20.00"}},
        )

    def test_invoice_line_change_history_returns_not_found_for_unknown_line(self):
        response = self.client.get(
            reverse(
                "billing:invoice-line-change-history",
                kwargs={"pk": 999999},
            )
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch_invoice_line_adjustment_validates_precision(self):
        response = self.client.patch(
            reverse(
                "billing:invoice-line-adjustment",
                kwargs={"pk": self.invoice_line.pk},
            ),
            {"adjustment": "10.999"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("adjustment", response.data)

    def test_adjustment_endpoint_rejects_put(self):
        response = self.client.put(
            reverse(
                "billing:invoice-line-adjustment",
                kwargs={"pk": self.invoice_line.pk},
            ),
            {"adjustment": "75.25"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_read_only_list_endpoints_reject_post(self):
        urls = (
            reverse("billing:campaign-list"),
            reverse("billing:line-item-list"),
            reverse("billing:invoice-list"),
        )

        for url in urls:
            with self.subTest(url=url):
                response = self.client.post(url, {}, format="json")
                self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
