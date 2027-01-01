from django.conf import settings
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from .models import Order, TelegramLink
from .serializers import OrderCreateSerializer, OrderSerializer
from .services import change_order, create_order


class OrderThrottle(AnonRateThrottle):
    scope = "orders"
    rate = "5/min"


class OrderCreateView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [OrderThrottle]

    def post(self, request):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        order = create_order(product_id=data.pop("product"), **data)
        return Response({"id": order.pk}, status=status.HTTP_201_CREATED)


class MyOrdersView(ListAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(supplier=self.request.user)


class OrderActionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk, action):
        order = change_order(request.user, pk, action)
        return Response(OrderSerializer(order).data)


class TelegramView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        link, _ = TelegramLink.objects.get_or_create(user=request.user)
        url = f"https://t.me/{settings.TELEGRAM_BOT_USERNAME}?start={link.code.hex}"
        return Response({"connected": link.chat_id is not None, "link": url})

    def delete(self, request):
        TelegramLink.objects.filter(user=request.user).update(chat_id=None)
        return Response(status=status.HTTP_204_NO_CONTENT)
