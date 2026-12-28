from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from .models import CustomUser, SupplierProfile


def clean_phone(value):
    phone = value.replace(" ", "")
    if not phone.startswith("+998") or len(phone) != 13 or not phone[1:].isdecimal():
        raise serializers.ValidationError("Формат: +998901234567")
    return phone


class RegisterSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(max_length=20)
    password = serializers.CharField(
        write_only=True, trim_whitespace=False, validators=[validate_password]
    )
    business_name = serializers.CharField(max_length=150, write_only=True)
    contact_phone = serializers.CharField(max_length=20, write_only=True)
    telegram_username = serializers.CharField(
        max_length=32, write_only=True, required=False, allow_blank=True
    )
    address = serializers.CharField(
        max_length=255, write_only=True, required=False, allow_blank=True
    )

    class Meta:
        model = CustomUser
        fields = [
            "id", "phone", "first_name", "password",
            "business_name", "contact_phone", "telegram_username", "address",
        ]

    def validate_phone(self, value):
        phone = clean_phone(value)
        if CustomUser.objects.filter(phone=phone).exists():
            raise serializers.ValidationError("Этот номер уже зарегистрирован")
        return phone

    def validate_contact_phone(self, value):
        return clean_phone(value)

    @transaction.atomic
    def create(self, validated_data):
        profile_data = {
            "business_name": validated_data.pop("business_name"),
            "contact_phone": validated_data.pop("contact_phone"),
            "telegram_username": validated_data.pop("telegram_username", ""),
            "address": validated_data.pop("address", ""),
        }
        user = CustomUser.objects.create_user(**validated_data)
        SupplierProfile.objects.create(user=user, **profile_data)
        return user


class SupplierProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupplierProfile
        fields = ["business_name", "contact_phone", "telegram_username", "address"]

    def validate_contact_phone(self, value):
        return clean_phone(value)

class MeSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = CustomUser
        fields = ['id', 'first_name', 'last_name', 'phone']