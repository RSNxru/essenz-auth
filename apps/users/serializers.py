"""Serializers de autenticación y usuarios."""
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Profile, Role

User = get_user_model()


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ["name", "description"]


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ["phone", "job_title", "department", "avatar", "birth_date", "timezone"]


class UserSerializer(serializers.ModelSerializer):
    """Representación de lectura del usuario (para /me y respuestas)."""

    roles = RoleSerializer(many=True, read_only=True)
    profile = ProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "id", "email", "first_name", "last_name",
            "roles", "profile", "is_active", "date_joined",
        ]
        read_only_fields = fields


class RegisterSerializer(serializers.ModelSerializer):
    """Registro de un nuevo usuario con validación de contraseña."""

    password = serializers.CharField(
        write_only=True, required=True, style={"input_type": "password"}
    )
    password_confirm = serializers.CharField(
        write_only=True, required=True, style={"input_type": "password"}
    )

    class Meta:
        model = User
        fields = ["email", "first_name", "last_name", "password", "password_confirm"]

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError(
                {"password_confirm": "Las contraseñas no coinciden."}
            )
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        return User.objects.create_user(**validated_data)


class LogoutSerializer(serializers.Serializer):
    """Cuerpo del logout: el refresh token a invalidar."""

    refresh = serializers.CharField(write_only=True, required=True)


class ChangePasswordSerializer(serializers.Serializer):
    """Cambio de contraseña del usuario autenticado."""

    current_password = serializers.CharField(
        write_only=True, required=True, style={"input_type": "password"}
    )
    new_password = serializers.CharField(
        write_only=True, required=True, style={"input_type": "password"}
    )
    new_password_confirm = serializers.CharField(
        write_only=True, required=True, style={"input_type": "password"}
    )

    def validate_current_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("La contraseña actual es incorrecta.")
        return value

    def validate_new_password(self, value):
        validate_password(value, user=self.context["request"].user)
        return value

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError(
                {"new_password_confirm": "Las contraseñas no coinciden."}
            )
        if attrs["current_password"] == attrs["new_password"]:
            raise serializers.ValidationError(
                {"new_password": "La nueva contraseña debe ser distinta de la actual."}
            )
        return attrs

    def save(self, **kwargs):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save(update_fields=["password"])
        return user


class EssenzTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Login JWT enriquecido: agrega claims útiles para el resto del ecosistema."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        # Claims propios: los demás servicios Essenz pueden autorizar
        # leyendo el token, sin llamar de vuelta a este servicio.
        token["email"] = user.email
        token["full_name"] = user.full_name
        token["roles"] = list(user.roles.values_list("name", flat=True))
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        # Además de los tokens, devolvemos el usuario para evitar
        # un segundo round-trip a /me tras el login.
        data["user"] = UserSerializer(self.user).data
        return data
