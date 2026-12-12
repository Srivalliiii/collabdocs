from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)

    class Meta:
        model = User
        fields = ("id", "first_name", "last_name", "email", "phone", "created_at", "password")
        read_only_fields = ("id", "created_at")

    def validate_email(self, value):
        email = User.objects.normalize_email(value)
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return email

    def validate(self, attrs):
        user = User(
            email=attrs["email"],
            first_name=attrs["first_name"],
            last_name=attrs["last_name"],
        )
        try:
            validate_password(attrs["password"], user=user)
        except ValidationError as error:
            raise serializers.ValidationError({"password": error.messages}) from error
        return attrs

    def create(self, validated_data):
        try:
            with transaction.atomic():
                return User.objects.create_user(**validated_data)
        except IntegrityError:
            # A concurrent registration can claim an email or phone after validation.
            errors = {}
            for field in ("email", "phone"):
                if User.objects.filter(**{field: validated_data[field]}).exists():
                    errors[field] = [f"A user with this {field} already exists."]
            if errors:
                raise serializers.ValidationError(errors)
            raise


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "first_name", "last_name", "email", "phone", "created_at")
        read_only_fields = ("id", "email", "created_at")

    def update(self, instance, validated_data):
        if not validated_data:
            return instance
        for field, value in validated_data.items():
            setattr(instance, field, value)
        try:
            with transaction.atomic():
                instance.save(update_fields=validated_data)
        except IntegrityError:
            phone = validated_data.get("phone")
            if phone is not None and User.objects.filter(phone=phone).exclude(pk=instance.pk).exists():
                raise serializers.ValidationError({"phone": "A user with this phone already exists."})
            raise
        return instance
