from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

User = get_user_model()




class RegisterSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(max_length=20)
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        validators=[validate_password],
    )

    class Meta:
        model = User
        fields = ["id", "phone", "first_name", "password"]

    def validate_phone(self, value):
        phone = value.replace(" ", "")

        if not phone.startswith("+998") or len(phone) != 13 or not phone[1:].isdecimal():
            raise serializers.ValidationError("Use the format +998901234567")

        if User.objects.filter(phone=phone).exists():
            raise serializers.ValidationError("This phone is already registered")

        return phone

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)

class MeSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = User
        fields = ['id', 'first_name', 'last_name', 'phone']
