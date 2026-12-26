from django.db import transaction
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateAPIView
from rest_framework.permissions import IsAuthenticated

from .models import Batch, Product
from .serializers import BatchSerializer, ProductSerializer


class ProductListCreateView(ListCreateAPIView):
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Product.objects.filter(owner=self.request.user).order_by('name', 'id')

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

class ProductDetailView(RetrieveUpdateAPIView):
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_queryset(self):
        return Product.objects.filter(owner=self.request.user)

class BatchListCreateView(ListCreateAPIView):
    serializer_class = BatchSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Batch.objects.filter(product__owner=self.request.user)

class BatchDetailView(RetrieveUpdateAPIView):
    serializer_class = BatchSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_queryset(self):
        batches = Batch.objects.filter(product__owner=self.request.user)

        if self.request.method == 'PATCH':
            batches = batches.select_for_update(of=('self',))

        return batches

    @transaction.atomic
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)     