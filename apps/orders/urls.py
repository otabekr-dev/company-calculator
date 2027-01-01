from django.urls import path

from .views import MyOrdersView, OrderActionView, OrderCreateView, TelegramView

urlpatterns = [
    path("orders/", OrderCreateView.as_view(), name="order-create"),
    path("orders/mine/", MyOrdersView.as_view(), name="my-orders"),
    path("orders/<int:pk>/<str:action>/", OrderActionView.as_view(), name="order-action"),
    path("telegram/", TelegramView.as_view(), name="telegram"),
]
