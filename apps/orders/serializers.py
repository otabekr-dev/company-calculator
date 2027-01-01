from decimal import Decimal

from rest_framework import serializers

from apps.user.serializers import clean_phone

from .models import Order


class OrderCreateSerializer(serializers.Serializer):
    product = serializers.IntegerField(min_value=1)
    quantity = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0.001"))
    customer_name = serializers.CharField(max_length=100)
    customer_phone = serializers.CharField(max_length=20)
    customer_telegram = serializers.CharField(max_length=32, required=False, allow_blank=True)
    customer_address = serializers.CharField(max_length=255, required=False, allow_blank=True)
    comment = serializers.CharField(max_length=255, required=False, allow_blank=True)

    def validate_customer_phone(self, value):
        return clean_phone(value)


class OrderSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Order
        fields = [
            "id", "product_name", "quantity", "price", "customer_name",
            "customer_phone", "customer_telegram", "customer_address", "comment", "status", "status_display", "created_at",
        ]
