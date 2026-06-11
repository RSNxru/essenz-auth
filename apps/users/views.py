"""Endpoints de autenticación de Essenz Auth."""
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers as drf_serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .serializers import (
    ChangePasswordSerializer,
    EssenzTokenObtainPairSerializer,
    LogoutSerializer,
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


@extend_schema(tags=["auth"], summary="Logout: invalidar el refresh token", request=LogoutSerializer)
class LogoutView(APIView):
    """Agrega el refresh token a la blacklist. El access token vigente expira solo."""

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            token.blacklist()
        except TokenError:
            raise drf_serializers.ValidationError(
                {"refresh": "El token es inválido o ya fue invalidado."}
            )
        return Response(
            {"success": True, "data": {"detail": "Sesión cerrada correctamente."}},
            status=status.HTTP_200_OK,
        )


@extend_schema(tags=["auth"], summary="Cambiar la contraseña", request=ChangePasswordSerializer)
class ChangePasswordView(APIView):
    """Cambia la contraseña y revoca todos los refresh tokens del usuario."""

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        # Cerrar todas las sesiones abiertas: sin esto, un refresh token
        # robado seguiría siendo válido después del cambio de contraseña.
        for outstanding in OutstandingToken.objects.filter(user=request.user):
            BlacklistedToken.objects.get_or_create(token=outstanding)

        return Response(
            {
                "success": True,
                "data": {
                    "detail": "Contraseña actualizada. Vuelve a iniciar sesión."
                },
            },
            status=status.HTTP_200_OK,
        )
