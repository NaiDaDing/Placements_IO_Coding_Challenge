from decimal import Decimal

from rest_framework import serializers

from billing.models import Campaign, ChangeLog, Invoice, InvoiceLine, LineItem


class CampaignRefSerializer(serializers.ModelSerializer):
    """Campaign identity fields, for nesting inside other resources."""

    class Meta:
        model = Campaign
        fields = ("id", "name", "created_at", "updated_at")
        read_only_fields = fields


class CampaignSerializer(CampaignRefSerializer):
    """Campaign with totals; requires the annotations from campaigns_with_totals()."""

    line_item_count = serializers.IntegerField(read_only=True)
    total_booked_amount = serializers.DecimalField(
        max_digits=19,
        decimal_places=2,
        read_only=True,
    )
    total_actual_amount = serializers.DecimalField(
        max_digits=19,
        decimal_places=2,
        read_only=True,
    )

    class Meta(CampaignRefSerializer.Meta):
        fields = (
            "id",
            "name",
            "line_item_count",
            "total_booked_amount",
            "total_actual_amount",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class LineItemSerializer(serializers.ModelSerializer):
    campaign_name = serializers.CharField(source="campaign.name", read_only=True)

    class Meta:
        model = LineItem
        fields = (
            "id",
            "campaign",
            "campaign_name",
            "name",
            "booked_amount",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class InvoiceLineSerializer(serializers.ModelSerializer):
    line_item = LineItemSerializer(read_only=True)
    final_amount = serializers.DecimalField(
        max_digits=19,
        decimal_places=2,
        read_only=True,
    )

    class Meta:
        model = InvoiceLine
        fields = (
            "id",
            "line_item",
            "actual_amount",
            "adjustment",
            "final_amount",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class InvoiceTotalsMixin:
    @staticmethod
    def get_total_actual_amount(invoice):
        return sum((line.actual_amount for line in invoice.lines.all()), Decimal("0.00"))

    @staticmethod
    def get_total_adjustment(invoice):
        return sum((line.adjustment for line in invoice.lines.all()), Decimal("0.00"))

    @staticmethod
    def get_total_amount(invoice):
        return sum((line.final_amount for line in invoice.lines.all()), Decimal("0.00"))

    @staticmethod
    def format_total(value):
        return f"{value:.2f}"


class InvoiceListSerializer(InvoiceTotalsMixin, serializers.ModelSerializer):
    campaign = CampaignRefSerializer(read_only=True)
    total_amount = serializers.SerializerMethodField()

    def get_total_amount(self, invoice):
        total = super().get_total_amount(invoice)
        return self.format_total(total)

    class Meta:
        model = Invoice
        fields = (
            "id",
            "invoice_number",
            "campaign",
            "total_amount",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class InvoiceDetailSerializer(InvoiceListSerializer):
    lines = InvoiceLineSerializer(many=True, read_only=True)
    total_actual_amount = serializers.SerializerMethodField()
    total_adjustment = serializers.SerializerMethodField()

    def get_total_actual_amount(self, invoice):
        total = super().get_total_actual_amount(invoice)
        return self.format_total(total)

    def get_total_adjustment(self, invoice):
        total = super().get_total_adjustment(invoice)
        return self.format_total(total)

    class Meta(InvoiceListSerializer.Meta):
        fields = (
            "id",
            "invoice_number",
            "campaign",
            "lines",
            "total_actual_amount",
            "total_adjustment",
            "total_amount",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class AdjustmentUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoiceLine
        fields = ("adjustment",)


class ChangeLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChangeLog
        fields = ("id", "created_at", "changes")
        read_only_fields = fields
