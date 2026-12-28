from rest_framework.views import APIView
from rest_framework.generics import RetrieveAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema
from rest_framework.generics import CreateAPIView, RetrieveUpdateAPIView 
from rest_framework.permissions import AllowAny

from .models import SupplierProfile
from .serializers import RegisterSerializer, MeSerializer, SupplierProfileSerializer

User = get_user_model()

class MeView(RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    queryset = User.objects.all()
    serializer_class = MeSerializer

    def get_object(self):
        return self.request.user


@extend_schema(request=RegisterSerializer)
class RegisterAPIView(CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    authentication_classes = []


class SupplierProfileView(RetrieveUpdateAPIView):
    serializer_class = SupplierProfileSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        profile, _ = SupplierProfile.objects.get_or_create(user=self.request.user)
        return profile