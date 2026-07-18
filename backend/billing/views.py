from rest_framework import generics

from billing.models import Campaign, Invoice, InvoiceLine, LineItem
from billing.serializers import (
    AdjustmentUpdateSerializer,
    CampaignSerializer,
    InvoiceDetailSerializer,
    InvoiceListSerializer,
    LineItemSerializer,
)


class CampaignListAPIView(generics.ListAPIView):
    queryset = Campaign.objects.all()
    serializer_class = CampaignSerializer
    search_fields = ("name",)
    ordering_fields = ("id", "name", "created_at", "updated_at")


class CampaignDetailAPIView(generics.RetrieveAPIView):
    queryset = Campaign.objects.all()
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
