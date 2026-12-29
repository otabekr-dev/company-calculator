from django.urls import path
from .views import RegisterAPIView, MeView, SupplierProfileView
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

urlpatterns = [
    path('register/', RegisterAPIView.as_view(), name='register'),
    path('me/', MeView.as_view(), name='me'),
    path('login/', TokenObtainPairView.as_view(), name='token'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path("profile/", SupplierProfileView.as_view(), name="profile"),
]