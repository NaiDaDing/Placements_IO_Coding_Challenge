from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Campaign(TimeStampedModel):
    id = models.PositiveIntegerField(primary_key=True)

    name = models.CharField(
        max_length=255,
        db_index=True,
    )

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class LineItem(TimeStampedModel):
    id = models.PositiveIntegerField(primary_key=True)

    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.PROTECT,
        related_name="line_items",
    )

    name = models.CharField(
        max_length=255,
        db_index=True,
    )

    booked_amount = models.DecimalField(
        max_digits=19,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(booked_amount__gte=0),
                name="line_item_booked_amount_non_negative",
            ),
        ]

    def __str__(self):
        return self.name


class Invoice(TimeStampedModel):
    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.PROTECT,
        related_name="invoices",
    )

    invoice_number = models.CharField(
        max_length=50,
        unique=True,
    )

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return self.invoice_number


class InvoiceLine(TimeStampedModel):
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name="lines",
    )

    line_item = models.ForeignKey(
        LineItem,
        on_delete=models.PROTECT,
        related_name="invoice_lines",
    )

    actual_amount = models.DecimalField(
        max_digits=19,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    adjustment = models.DecimalField(
        max_digits=19,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(actual_amount__gte=0),
                name="invoice_line_actual_amount_non_negative",
            ),
            models.UniqueConstraint(
                fields=["invoice", "line_item"],
                name="unique_line_item_per_invoice",
            ),
        ]

    def __str__(self):
        return f"{self.invoice.invoice_number} / {self.line_item.name}"

    def clean(self):
        if (
            self.invoice_id
            and self.line_item_id
            and self.invoice.campaign_id != self.line_item.campaign_id
        ):
            raise ValidationError("The line item must belong to the same campaign as the invoice.")

    @property
    def final_amount(self):
        return self.actual_amount + self.adjustment
