from datetime import timedelta
from django.db.models import Sum, DecimalField, F
from django.utils import timezone
from decimal import Decimal, ROUND_HALF_UP

from apps.products.models import Batch, SoldRecord, Product

def get_period(period, day):
    if period == 'week':
        start = day - timedelta(days=day.weekday())
        end = start + timedelta(days=6)
    elif period == 'month':
        start = day.replace(day=1)
        next_month = start + timedelta(days=32)
        end = next_month.replace(day=1) - timedelta(days=1)
    else:
        start = day.replace(month=1, day=1)
        end = day.replace(month=12, day=31)

    return start, end

def stock_report(user):
    today = timezone.localdate()

    record_totals = (
        SoldRecord.objects.filter(batch__product__owner=user)
        .values("batch_id")
        .annotate(total=Sum("quantity"))
    )

    used_by_batch = {}
    for row in record_totals:
        used_by_batch[row["batch_id"]] = row["total"]

    report = {}
    for product in Product.objects.filter(owner=user).order_by("name", "id"):
        report[product.id] = {
            "id": product.id,
            "name": product.name,
            "unit": product.unit,
            "arrived": Decimal("0"),
            "gone": Decimal("0"),
            "available": Decimal("0"),
            "expired": Decimal("0"),
        }

    for batch in Batch.objects.filter(product__owner=user):
        row = report[batch.product_id]
        used = used_by_batch.get(batch.id, Decimal("0"))
        remaining = batch.quantity - used

        row["arrived"] += batch.quantity
        row["gone"] += used

        if batch.expiry_date is not None and batch.expiry_date < today:
            row["expired"] += remaining
        else:
            row["available"] += remaining

    return list(report.values())

def sales_report(user, period, day=None, product_ids=None):
    if day is None:
        day = timezone.localdate()

    start, end = get_period(period, day)

    products = Product.objects.filter(owner=user).order_by("name", "id")
    if product_ids:
        products = products.filter(id__in=product_ids)

    rows = {}
    for product in products:
        rows[product.id] = {
            "id": product.id,
            "name": product.name,
            "unit": product.unit,
            "sold": Decimal("0"),
            "revenue": Decimal("0"),
            "profit": Decimal("0"),
            "loss": Decimal("0"),
        }

    money = DecimalField(max_digits=30, decimal_places=5)

    totals = (
        SoldRecord.objects.filter(
            batch__product__in=products,
            created_at__date__gte=start,
            created_at__date__lte=end,
        )
        .values("batch__product_id", "kind")
        .annotate(
            total_quantity=Sum("quantity"),
            total_revenue=Sum(F("quantity") * F("batch__sell_price"), output_field=money),
            total_cost=Sum(F("quantity") * F("batch__cost_price"), output_field=money),
        )
    )

    for item in totals:
        row = rows[item["batch__product_id"]]

        if item["kind"] == SoldRecord.Kind.SOLD:
            row["sold"] += item["total_quantity"]
            row["revenue"] += item["total_revenue"]
            row["profit"] += item["total_revenue"] - item["total_cost"]
        else:
            row["loss"] += item["total_cost"]

    summary = {
        "revenue": Decimal("0"),
        "profit": Decimal("0"),
        "loss": Decimal("0"),
    }

    for row in rows.values():
        for key in summary:
            row[key] = row[key].quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            summary[key] += row[key]

    return {
        "start": start,
        "end": end,
        "products": list(rows.values()),
        "total": summary,
    }