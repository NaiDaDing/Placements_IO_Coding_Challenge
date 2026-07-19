from decimal import Decimal

from django.db.models import Count, DecimalField, OuterRef, Subquery, Sum
from django.db.models.functions import Coalesce
from rest_framework import generics

from billing.models import Campaign, Invoice, InvoiceLine, LineItem
from billing.serializers import (
    AdjustmentUpdateSerializer,
    CampaignSerializer,
    InvoiceDetailSerializer,
    InvoiceListSerializer,
    LineItemSerializer,
)

MONEY_FIELD = DecimalField(max_digits=19, decimal_places=2)


def campaigns_with_totals():
    # Subqueries instead of joined Sum() annotations: summing across two
    # one-to-many joins in a single queryset multiplies rows and inflates totals.
    booked = (
        LineItem.objects.filter(campaign=OuterRef("pk"))
        .order_by()
        .values("campaign")
        .annotate(total=Sum("booked_amount"))
        .values("total")
    )
    actual = (
        InvoiceLine.objects.filter(line_item__campaign=OuterRef("pk"))
        .order_by()
        .values("line_item__campaign")
        .annotate(total=Sum("actual_amount"))
        .values("total")
    )

    return Campaign.objects.annotate(
        line_item_count=Count("line_items"),
        total_booked_amount=Coalesce(
            Subquery(booked, output_field=MONEY_FIELD),
            Decimal("0.00"),
            output_field=MONEY_FIELD,
        ),
        total_actual_amount=Coalesce(
            Subquery(actual, output_field=MONEY_FIELD),
            Decimal("0.00"),
            output_field=MONEY_FIELD,
        ),
        # Count()'s GROUP BY drops Campaign.Meta.ordering; restore it so
        # pagination stays stable without an explicit ?ordering= parameter.
    ).order_by("id")


class CampaignListAPIView(generics.ListAPIView):
    queryset = campaigns_with_totals()
    serializer_class = CampaignSerializer
    search_fields = ("name",)
    ordering_fields = (
        "id",
        "name",
        "created_at",
        "updated_at",
        "total_booked_amount",
        "total_actual_amount",
        "line_item_count",
    )


class CampaignDetailAPIView(generics.RetrieveAPIView):
    queryset = campaigns_with_totals()
    serializer_class = CampaignSerializer


class LineItemListAPIView(generics.ListAPIView):
    queryset = LineItem.objects.select_related("campaign")
    serializer_class = LineItemSerializer
    filterset_fields = ("campaign",)
    search_fields = ("name", "campaign__name")
    ordering_fields = ("id", "name", "booked_amount", "created_at", "updated_at")


class LineItemDetailAPIView(generics.RetrieveAPIView):
    queryset = LineItem.objects.select_related("campaign")
    serializer_class = LineItemSerializer


class InvoiceListAPIView(generics.ListAPIView):
    queryset = Invoice.objects.select_related("campaign").prefetch_related("lines")
    serializer_class = InvoiceListSerializer
    filterset_fields = ("campaign",)
    search_fields = ("invoice_number", "campaign__name")
    ordering_fields = ("id", "invoice_number", "created_at", "updated_at")


class InvoiceDetailAPIView(generics.RetrieveAPIView):
    queryset = Invoice.objects.select_related("campaign").prefetch_related(
        "lines__line_item__campaign"
    )
    serializer_class = InvoiceDetailSerializer


class InvoiceLineAdjustmentAPIView(generics.UpdateAPIView):
    queryset = InvoiceLine.objects.all()
    serializer_class = AdjustmentUpdateSerializer
    http_method_names = ("patch", "options")
