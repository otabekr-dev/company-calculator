import uuid
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Product(models.Model):
    class Unit(models.TextChoices):
        PIECE = "piece", "Штука"
        KG = "kg", "Килограмм"
        LITRE = "litre", "Литр"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="products",
    )
    name = models.CharField(max_length=200)
    unit = models.CharField(max_length=10, choices=Unit.choices, default=Unit.PIECE)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="products/", blank=True)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["owner", "name"], name="unique_product_per_owner"),
        ]

    def __str__(self):
        return f"{self.id}.{self.name} ({self.get_unit_display()})"


class Batch(models.Model):
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="batches")
    quantity = models.DecimalField(
        max_digits=14, decimal_places=3, validators=[MinValueValidator(Decimal("0.001"))]
    )
    cost_price = models.DecimalField(
        max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0"))]
    )
    percent = models.DecimalField(
        max_digits=7, decimal_places=2, validators=[MinValueValidator(Decimal("0"))]
    )
    sell_price = models.DecimalField(max_digits=14, decimal_places=2, editable=False)
    expiry_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["expiry_date", "created_at", "id"]
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gt=0), name="batch_quantity_gt_0"),
            models.CheckConstraint(condition=Q(cost_price__gte=0), name="batch_cost_gte_0"),
            models.CheckConstraint(condition=Q(percent__gte=0), name="batch_percent_gte_0"),
        ]

    def save(self, *args, **kwargs):
        price = self.cost_price * (1 + self.percent / Decimal("100"))
        self.sell_price = price.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            fields = set(update_fields)
            fields.add("sell_price")
            kwargs["update_fields"] = fields

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.id}.{self.product.name}: {self.quantity}"


class SoldRecord(models.Model):
    class Kind(models.TextChoices):
        SOLD = "sold", "Продано"
        DAMAGED = "damaged", "Повреждено"
        LOST = "lost", "Потеряно"
        SPOILED = "spoiled", "Испорчено"

    batch = models.ForeignKey(Batch, on_delete=models.PROTECT, related_name="records")
    quantity = models.DecimalField(
        max_digits=14, decimal_places=3, validators=[MinValueValidator(Decimal("0.001"))]
    )
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.SOLD)
    action_id = models.UUIDField(default=uuid.uuid4, db_index=True)
    sold_date = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gt=0), name="record_quantity_gt_0"),
        ]

    def __str__(self):
        return f"{self.id}.{self.get_kind_display()}:{self.batch.product.name} {self.quantity}"