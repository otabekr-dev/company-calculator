from django.db import transaction
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateAPIView, GenericAPIView
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.request import Request

from .models import Batch, Product
from .serializers import BatchSerializer, ProductSerializer, MarkSoldSerializer
from .services import mark_sold, unmark_sold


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

class MarkSoldView(GenericAPIView):
    serializer_class = MarkSoldSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request:Request) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        action_id = mark_sold(**serializer.validated_data)
        return Response({'action_id': action_id}, status=201)

class UnMarkSoldView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request:Request, action_id) -> Response:
        unmark_sold(user=request.user, action_id=action_id)
        return Response(status=204)