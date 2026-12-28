from django.db import transaction
from django.db.models import ProtectedError
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import (
    GenericAPIView,
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Batch, Product
from .serializers import BatchSerializer, MarkSoldSerializer, ProductSerializer
from .services import mark_sold, undo


class ProductListCreateView(ListCreateAPIView):
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Product.objects.filter(owner=self.request.user).order_by("name", "id")

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class ProductDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def get_queryset(self):
        return Product.objects.filter(owner=self.request.user)

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError(
                {"detail": "Нельзя удалить: по товару есть поступления"}
            )


class BatchListCreateView(ListCreateAPIView):
    serializer_class = BatchSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Batch.objects.filter(product__owner=self.request.user)


class BatchDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = BatchSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def get_queryset(self):
        batches = Batch.objects.filter(product__owner=self.request.user)

        if self.request.method in ["PATCH", "DELETE"]:
            batches = batches.select_for_update(of=("self",))

        return batches

    @transaction.atomic
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        return super().delete(request, *args, **kwargs)

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError(
                {"detail": "Нельзя удалить: из этой партии уже есть списания"}
            )


class MarkSoldView(GenericAPIView):
    serializer_class = MarkSoldSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        action_id = mark_sold(**serializer.validated_data)
        return Response({"action_id": action_id}, status=status.HTTP_201_CREATED)


class UndoView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, action_id):
        undo(request.user, action_id)
        return Response(status=status.HTTP_204_NO_CONTENT)