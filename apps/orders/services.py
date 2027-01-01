from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import F, Sum
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import NotFound

from apps.catalog.views import public_products
from apps.products.models import Batch, Product, SoldRecord
from apps.products.serializers import check_whole_pieces
from apps.products.services import mark_sold

from .models import Order

# action: (status it needs, status it gives)
ACTIONS = {
    "accept": (Order.Status.NEW, Order.Status.ACCEPTED),
    "reject": (Order.Status.NEW, Order.Status.REJECTED),
    "confirm": (Order.Status.ACCEPTED, Order.Status.DONE),
    "cancel": (Order.Status.ACCEPTED, Order.Status.CANCELLED),
}
REMIND_AFTER = timedelta(hours=1)


def available_quantity(product):
    """Unexpired stock that is still on the shelf."""
    today = timezone.localdate()
    total = Decimal("0")

    for batch in Batch.objects.filter(product=product):
        if batch.expiry_date is not None and batch.expiry_date < today:
            continue
        result = batch.records.aggregate(total=Sum("quantity"))
        total += batch.quantity - (result["total"] or Decimal("0"))

    return total


def reserved_quantity(product):
    result = Order.objects.filter(product=product, status=Order.Status.ACCEPTED).aggregate(total=Sum("quantity"))
    return result["total"] or Decimal("0")


@transaction.atomic
def create_order(product_id, quantity, **contacts):
    product = public_products().filter(pk=product_id).first()
    if product is None:
        raise serializers.ValidationError({"product": "Товар не найден"})

    check_whole_pieces(product, quantity)

    if quantity > available_quantity(product) - reserved_quantity(product):
        raise serializers.ValidationError({"quantity": "Столько нет в наличии"})

    return Order.objects.create(
        supplier=product.owner,
        product=product,
        product_name=product.name,
        quantity=quantity,
        price=product.open_batches[0].sell_price,
        **contacts,
    )


@transaction.atomic
def change_order(user, order_id, action):
    order = Order.objects.select_for_update().filter(pk=order_id, supplier=user).first()
    if order is None or action not in ACTIONS:
        raise NotFound("Заказ не найден")

    needed, result = ACTIONS[action]
    if order.status != needed:
        raise serializers.ValidationError({"detail": f"Заказ уже: {order.get_status_display()}"})

    if action in ["accept", "confirm"]:
        if order.product is None:
            raise serializers.ValidationError({"detail": "Товар удалён"})
        # lock the product so two orders cannot take the same stock
        Product.objects.select_for_update().get(pk=order.product_id)

    if action == "accept":
        free = available_quantity(order.product) - reserved_quantity(order.product)
        if order.quantity > free:
            raise serializers.ValidationError({"detail": "Не хватает товара"})

    if action == "confirm":
        mark_sold(order.product, order.quantity, SoldRecord.Kind.SOLD)

    order.status = result
    order.save(update_fields=["status"])
    return order


def connected_orders():
    return Order.objects.filter(supplier__is_active=True, supplier__telegram_link__chat_id__isnull=False)


def pending_notifications():
    """Orders whose current status the supplier has not been told about."""
    items = []
    orders = connected_orders().select_related("supplier__telegram_link").order_by("id")

    for order in orders.exclude(notified_status=F("status"))[:50]:
        items.append((order, order.supplier.telegram_link.chat_id))

    return items


def mark_notified(order_id, sent_status):
    Order.objects.filter(pk=order_id).update(notified_status=sent_status)


def pending_reminders():
    """New orders nobody answered for an hour. Each is reminded once."""
    items = []
    orders = connected_orders().filter(
        status=Order.Status.NEW,
        notified_status=Order.Status.NEW,
        reminded_at__isnull=True,
        created_at__lte=timezone.now() - REMIND_AFTER,
    ).select_related("supplier__telegram_link")

    for order in orders[:50]:
        items.append((order, order.supplier.telegram_link.chat_id))

    return items


def mark_reminded(order_id):
    Order.objects.filter(pk=order_id).update(reminded_at=timezone.now())
