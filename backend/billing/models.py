import json
from decimal import Decimal

from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.core.serializers.json import DjangoJSONEncoder
from django.core.validators import MinValueValidator
from django.db import models, router, transaction
from django.db.models import Q


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class ChangeLog(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    content_type = models.ForeignKey(ContentType, on_delete=models.PROTECT)
    object_id = models.PositiveBigIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")
    changes = models.JSONField(encoder=DjangoJSONEncoder)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(
                fields=["object_id", "content_type", "-created_at"],
                name="change_log_object_time_idx",
            ),
        ]

    def __str__(self):
        return f"{self.content_type.app_label}.{self.content_type.model} #{self.object_id}"


class ChangeTrackedModel(TimeStampedModel):
    tracked_fields = ()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self._state.adding or not self.tracked_fields:
            return super().save(*args, **kwargs)

        update_fields = kwargs.get("update_fields")
        tracked_fields = tuple(
            field_name
            for field_name in self.tracked_fields
            if update_fields is None or field_name in update_fields
        )
        if not tracked_fields:
            return super().save(*args, **kwargs)

        using = kwargs.get("using") or router.db_for_write(type(self), instance=self)

        with transaction.atomic(using=using):
            previous = (
                type(self)
                ._base_manager.using(using)
                .select_for_update()
                .only(*tracked_fields)
                .get(pk=self.pk)
            )
            changes = {}

            for field_name in tracked_fields:
                field = self._meta.get_field(field_name)
                old_value = getattr(previous, field.attname)
                new_value = getattr(self, field.attname)

                if old_value != new_value:
                    changes[field_name] = {
                        "old": self._json_value(old_value),
                        "new": self._json_value(new_value),
                    }

            result = super().save(*args, **kwargs)

            if changes:
                content_type = ContentType.objects.db_manager(using).get_for_model(
                    self,
                    for_concrete_model=False,
                )
                ChangeLog.objects.using(using).create(
                    content_type=content_type,
                    object_id=self.pk,
                    changes=changes,
                )

            return result

    @staticmethod
    def _json_value(value):
        return json.loads(json.dumps(value, cls=DjangoJSONEncoder))


class Campaign(ChangeTrackedModel):
    tracked_fields = ("name",)

    id = models.PositiveIntegerField(primary_key=True)

    name = models.CharField(
        max_length=255,
        db_index=True,
    )

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class LineItem(ChangeTrackedModel):
    tracked_fields = ("campaign", "name", "booked_amount")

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


class Invoice(ChangeTrackedModel):
    tracked_fields = ("campaign", "invoice_number")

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


class InvoiceLine(ChangeTrackedModel):
    tracked_fields = ("invoice", "line_item", "actual_amount", "adjustment")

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
