from rest_framework import serializers

from apps.products.models import Product
from apps.user.models import SupplierProfile


class PublicSupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupplierProfile
        fields = ["business_name", "contact_phone", "telegram_username", "address"]


class CatalogSerializer(serializers.ModelSerializer):
    unit = serializers.CharField(source="get_unit_display")
    price = serializers.SerializerMethodField()
    availability = serializers.SerializerMethodField()
    supplier = PublicSupplierSerializer(source="owner.supplier_profile")

    class Meta:
        model = Product
        fields = [
            "id", "name", "description", "image", "unit",
            "price", "availability", "supplier",
        ]

    def get_price(self, product):
        if product.open_batches:
            return str(product.open_batches[0].sell_price)
        return None

    def get_availability(self, product):
        if product.open_batches:
            return "В наличии"
        return "Нет в наличии"