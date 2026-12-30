from decimal import Decimal

from django.db.models import DecimalField, F, Prefetch, Q, Sum, Value
from django.utils.decorators import method_decorator
from django.core.cache import cache
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework.filters import SearchFilter
from rest_framework.response import Response
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny

from apps.products.models import Product, Batch

from .serializers import CatalogSerializer


def public_products():
    today = timezone.localdate()
    used = Coalesce(
        Sum('records__quantity'),
        Value(Decimal('0')),
        output_field=DecimalField(max_digits=14, decimal_places=3),
    )

    batches = (
        Batch.objects.filter(Q(expiry_date__isnull=True) | Q(expiry_date__gte=today))
        .annotate(used=used)
        .filter(quantity__gt=F('used'))
        .order_by('expiry_date', 'created_at', 'id')
    )

    return (
        Product.objects.filter(
            is_published=True,
            owner__is_active=True,
            owner__is_approved=True,
            owner__supplier_profile__contact_phone__gt='',
        )
        .select_related('owner__supplier_profile')
        .prefetch_related(Prefetch('batches', queryset=batches, to_attr='open_batches'))
        .order_by('name','id')
    )

class CatalogPagination(PageNumberPagination):
    page_size = 20

class CatalogListView(ListAPIView):
    serializer_class = CatalogSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    pagination_class = CatalogPagination
    filter_backends = [SearchFilter]
    search_fields = [
        'name',
        'description',
        'owner__supplier_profile__business_name'
    ]

    def list(self, request, *args, **kwargs):
        cache_key = f"catalog:list:{request.get_full_path()}"
        cached_response = cache.get(cache_key)

        if cached_response is not None:
            return Response(cached_response)

        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)

        if page is not None:
            serializer = self.get_serializer(page, many=True)
            response = self.get_paginated_response(serializer.data)
        else:
            serializer = self.get_serializer(queryset, many=True)
            response = Response(serializer.data)

        cache.set(cache_key, response.data, timeout=60)

        return response

    def get_queryset(self):
        return public_products()

class CatalogDetailView(RetrieveAPIView):
    serializer_class = CatalogSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def get_queryset(self):
        return public_products()