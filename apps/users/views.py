"""Endpoints de autenticación de Essenz Auth."""
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .serializers import (
    EssenzTokenObtainPairSerializer,
    RegisterSerializer,
    UserSerializer,
)


@extend_schema(tags=["auth"], summary="Registrar un nuevo usuario")
class RegisterView(generics.CreateAPIView):
    """Crea una cuenta nueva. Endpoint público."""

    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {"success": True, "data": UserSerializer(user).data},
            status=status.HTTP_201_CREATED,
        )


@extend_schema(tags=["auth"], summary="Login: obtener par de tokens JWT")
class LoginView(TokenObtainPairView):
    """Devuelve access + refresh tokens y los datos del usuario."""

    serializer_class = EssenzTokenObtainPairSerializer


@extend_schema(tags=["auth"], summary="Refrescar el access token")
class RefreshView(TokenRefreshView):
    """Intercambia un refresh token válido por un nuevo access token."""


@extend_schema(tags=["auth"], summary="Usuario autenticado actual", responses=UserSerializer)
class MeView(APIView):
    """Devuelve la identidad del usuario dueño del token (requiere Bearer)."""

    def get(self, request):
        return Response({"success": True, "data": UserSerializer(request.user).data})
