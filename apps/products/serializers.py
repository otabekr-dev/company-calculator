from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone
from rest_framework import serializers

from .models import Batch, Product, SoldRecord


def check_whole_pieces(product, quantity):
    if product.unit == Product.Unit.PIECE and quantity != quantity.to_integral_value():
        raise serializers.ValidationError(
            {"quantity": "Для штучного товара нужно целое число"}
        )


class OwnProductField(serializers.PrimaryKeyRelatedField):
    def get_queryset(self):
        request = self.context.get("request")
        if request is None or not request.user.is_authenticated:
            return Product.objects.none()
        return Product.objects.filter(owner=request.user)


class ProductSerializer(serializers.ModelSerializer):
    unit_display = serializers.CharField(source="get_unit_display", read_only=True)

    class Meta:
        model = Product
        fields = [
            "id", "name", "unit", "unit_display", "description",
            "image", "is_published", "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate_name(self, value):
        user = self.context["request"].user
        products = Product.objects.filter(owner=user, name__iexact=value)

        if self.instance:
            products = products.exclude(pk=self.instance.pk)

        if products.exists():
            raise serializers.ValidationError("Такой товар у вас уже есть")

        return value

    def validate_unit(self, value):
        if self.instance and value != self.instance.unit:
            if self.instance.batches.exists():
                raise serializers.ValidationError(
                    "Нельзя менять единицу после поступления товара"
                )
        return value

    def validate_image(self, value):
        if value and value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("Фото должно быть не больше 5 МБ")
        return value


class BatchSerializer(serializers.ModelSerializer):
    product = OwnProductField()

    class Meta:
        model = Batch
        fields = [
            "id", "product", "quantity", "cost_price", "percent",
            "sell_price", "expiry_date", "created_at",
        ]
        read_only_fields = ["id", "sell_price", "created_at"]

    def validate_expiry_date(self, value):
        if value is None:
            return value

        if self.instance and value == self.instance.expiry_date:
            return value

        if value < timezone.localdate():
            raise serializers.ValidationError("Срок годности уже прошёл")

        return value

    def validate(self, attrs):
        batch = self.instance

        if batch is None:
            check_whole_pieces(attrs["product"], attrs["quantity"])
            return attrs

        if "product" in attrs and attrs["product"] != batch.product:
            raise serializers.ValidationError({"product": "Товар менять нельзя"})

        quantity = attrs.get("quantity", batch.quantity)
        check_whole_pieces(batch.product, quantity)

        result = batch.records.aggregate(total=Sum("quantity"))
        used = result["total"] or Decimal("0")

        if quantity < used:
            raise serializers.ValidationError(
                {"quantity": f"Уже списано {used}, меньше указать нельзя"}
            )

        if used > 0:
            for field in ["cost_price", "percent"]:
                if field in attrs and attrs[field] != getattr(batch, field):
                    raise serializers.ValidationError(
                        {field: "Нельзя менять после продажи"}
                    )

        return attrs


class MarkSoldSerializer(serializers.Serializer):
    product = OwnProductField()
    quantity = serializers.DecimalField(
        max_digits=14, decimal_places=3, min_value=Decimal("0.001")
    )
    kind = serializers.ChoiceField(
        choices=SoldRecord.Kind.choices, default=SoldRecord.Kind.SOLD
    )
    sold_date = serializers.DateField(required=False)

    def validate_sold_date(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("Дата не может быть в будущем")
        return value

    def validate(self, attrs):
        check_whole_pieces(attrs["product"], attrs["quantity"])
        return attrs