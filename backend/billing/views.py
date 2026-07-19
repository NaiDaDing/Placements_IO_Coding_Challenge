from decimal import Decimal

from django.contrib.contenttypes.models import ContentType
from django.db.models import Count, DecimalField, IntegerField, OuterRef, Subquery, Sum
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from rest_framework import generics

from billing.models import Campaign, ChangeLog, Invoice, InvoiceLine, LineItem
from billing.serializers import (
    AdjustmentUpdateSerializer,
    CampaignSerializer,
    ChangeLogSerializer,
    InvoiceDetailSerializer,
    InvoiceListSerializer,
    LineItemSerializer,
)

MONEY_FIELD = DecimalField(max_digits=19, decimal_places=2)


def campaigns_with_totals():
    # All three annotations are correlated subqueries rather than joined
    # aggregates, for two reasons: joined Sum() across two one-to-many joins
    # multiplies rows and inflates totals, and a joined Count() adds a GROUP BY
    # that stops Django from stripping unused annotations in pagination's
    # count() query (which made the campaign list ~20x slower).
    line_items = LineItem.objects.filter(campaign=OuterRef("pk")).order_by().values("campaign")
    booked = line_items.annotate(total=Sum("booked_amount")).values("total")
    counts = line_items.annotate(total=Count("id")).values("total")
    actual = (
        InvoiceLine.objects.filter(line_item__campaign=OuterRef("pk"))
        .order_by()
        .values("line_item__campaign")
        .annotate(total=Sum("actual_amount"))
        .values("total")
    )

    return Campaign.objects.annotate(
        line_item_count=Coalesce(
            Subquery(counts, output_field=IntegerField()),
            0,
        ),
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


class InvoiceLineChangeHistoryAPIView(generics.ListAPIView):
    serializer_class = ChangeLogSerializer

    def get_queryset(self):
        invoice_line = get_object_or_404(InvoiceLine, pk=self.kwargs["pk"])
        content_type = ContentType.objects.get_for_model(
            InvoiceLine,
            for_concrete_model=False,
        )
        return ChangeLog.objects.filter(
            content_type=content_type,
            object_id=invoice_line.pk,
        )
