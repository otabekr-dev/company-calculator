import uuid
from decimal import Decimal

from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import NotFound

from .models import Batch, SoldRecord


@transaction.atomic
def mark_sold(product, quantity, kind, sold_date=None):
    if sold_date is None:
        sold_date = timezone.localdate()

    batches = Batch.objects.select_for_update().filter(product=product)

    if kind == SoldRecord.Kind.SOLD:
        batches = batches.filter(
            Q(expiry_date__isnull=True) | Q(expiry_date__gte=sold_date)
        )

    available = []
    total = Decimal("0")

    for batch in batches.order_by("expiry_date", "created_at", "id"):
        result = batch.records.aggregate(total=Sum("quantity"))
        used = result["total"] or Decimal("0")
        remaining = batch.quantity - used

        if remaining > 0:
            available.append((batch, remaining))
            total += remaining

    if quantity > total:
        raise serializers.ValidationError({"quantity": f"Доступно только {total}"})

    action_id = uuid.uuid4()
    left = quantity

    for batch, remaining in available:
        if left == 0:
            break

        take = min(left, remaining)
        SoldRecord.objects.create(
            batch=batch,
            quantity=take,
            kind=kind,
            action_id=action_id,
            sold_date=sold_date,
        )
        left -= take

    return action_id


def undo(user, action_id):
    records = SoldRecord.objects.filter(
        action_id=action_id, batch__product__owner=user
    )
    deleted_count, _ = records.delete()

    if deleted_count == 0:
        raise NotFound("Нечего отменять")