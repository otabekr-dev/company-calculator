from rest_framework import serializers
from apps.products.models import Product

class SalesReportSerializer(serializers.Serializer):
    period = serializers.ChoiceField(choices=['week', 'month', 'year'])
    date = serializers.DateField(required=False)
    products = serializers.ListField(
        child=serializers.IntegerField(min_value=1), required=False
    )


    def validate_products(self, value):
        ids = set(value)
        user = self.context['request'].user
        count = Product.objects.filter(owner=user, id__in=ids).count()

        if count != len(ids):
            raise serializers.ValidationError('Товар не найден')

        return list(ids)

    