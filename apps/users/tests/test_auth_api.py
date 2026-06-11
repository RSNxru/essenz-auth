"""Tests de integración de la API de autenticación de Essenz Auth.

Cubren el contrato público del servicio: endpoints, formato de respuesta
exitosa, envelope de error estándar y ciclo de vida de los tokens.
"""
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.users.models import Role, User

PASSWORD = "EssenzSecure2026!"


def register_payload(**overrides):
    payload = {
        "email": "ana@essenz.com",
        "first_name": "Ana",
        "last_name": "García",
        "password": PASSWORD,
        "password_confirm": PASSWORD,
    }
    payload.update(overrides)
    return payload


class RegisterTests(APITestCase):
    url = reverse("users:register")

    def test_register_creates_user_with_profile(self):
        response = self.client.post(self.url, register_payload(), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["success"])
        data = response.data["data"]
        self.assertEqual(data["email"], "ana@essenz.com")
        self.assertNotIn("password", data)

        user = User.objects.get(email="ana@essenz.com")
        self.assertIsNotNone(user.profile)  # creado por la señal post_save
        self.assertTrue(user.check_password(PASSWORD))

    def test_register_rejects_password_mismatch(self):
        response = self.client.post(
            self.url, register_payload(password_confirm="Otra123!"), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data["success"])
        self.assertIn("password_confirm", response.data["error"]["details"])

    def test_register_rejects_weak_password(self):
        response = self.client.post(
            self.url,
            register_payload(password="123", password_confirm="123"),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data["error"]["details"])

    def test_register_rejects_duplicate_email(self):
        self.client.post(self.url, register_payload(), format="json")
        response = self.client.post(self.url, register_payload(), format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data["error"]["details"])


class LoginTests(APITestCase):
    url = reverse("users:login")

    def setUp(self):
        self.user = User.objects.create_user(email="ana@essenz.com", password=PASSWORD)
        role = Role.objects.create(name=Role.Names.MANAGER)
        self.user.roles.add(role)

    def test_login_returns_tokens_and_user(self):
        response = self.client.post(
            self.url, {"email": "ana@essenz.com", "password": PASSWORD}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["email"], "ana@essenz.com")

    def test_access_token_contains_essenz_claims(self):
        from rest_framework_simplejwt.tokens import AccessToken

        response = self.client.post(
            self.url, {"email": "ana@essenz.com", "password": PASSWORD}, format="json"
        )
        claims = AccessToken(response.data["access"])

        self.assertEqual(claims["email"], "ana@essenz.com")
        self.assertEqual(claims["roles"], ["manager"])

    def test_login_with_wrong_password_returns_401_envelope(self):
        response = self.client.post(
            self.url, {"email": "ana@essenz.com", "password": "incorrecta"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(response.data["success"])
        self.assertIn("code", response.data["error"])
        self.assertIn("message", response.data["error"])

    def test_inactive_user_cannot_login(self):
        self.user.is_active = False
        self.user.save()

        response = self.client.post(
            self.url, {"email": "ana@essenz.com", "password": PASSWORD}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthenticatedEndpointsTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="ana@essenz.com", password=PASSWORD, first_name="Ana"
        )
        response = self.client.post(
            reverse("users:login"),
            {"email": "ana@essenz.com", "password": PASSWORD},
            format="json",
        )
        self.access = response.data["access"]
        self.refresh = response.data["refresh"]

    def auth(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")

    def test_me_requires_token(self):
        response = self.client.get(reverse("users:me"))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(response.data["success"])

    def test_me_returns_current_user(self):
        self.auth()
        response = self.client.get(reverse("users:me"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["email"], "ana@essenz.com")

    def test_refresh_returns_new_access_token(self):
        response = self.client.post(
            reverse("users:token-refresh"), {"refresh": self.refresh}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_logout_blacklists_refresh_token(self):
        self.auth()
        response = self.client.post(
            reverse("users:logout"), {"refresh": self.refresh}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # El refresh invalidado ya no sirve para renovar
        retry = self.client.post(
            reverse("users:token-refresh"), {"refresh": self.refresh}, format="json"
        )
        self.assertEqual(retry.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_with_garbage_token_returns_400(self):
        self.auth()
        response = self.client.post(
            reverse("users:logout"), {"refresh": "no-es-un-token"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("refresh", response.data["error"]["details"])


class ChangePasswordTests(APITestCase):
    url = reverse("users:change-password")
    NEW_PASSWORD = "NuevaClaveEssenz2026!"

    def setUp(self):
        self.user = User.objects.create_user(email="ana@essenz.com", password=PASSWORD)
        response = self.client.post(
            reverse("users:login"),
            {"email": "ana@essenz.com", "password": PASSWORD},
            format="json",
        )
        self.access = response.data["access"]
        self.refresh = response.data["refresh"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")

    def test_change_password_succeeds_and_revokes_sessions(self):
        response = self.client.post(
            self.url,
            {
                "current_password": PASSWORD,
                "new_password": self.NEW_PASSWORD,
                "new_password_confirm": self.NEW_PASSWORD,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(self.NEW_PASSWORD))

        # Todos los refresh tokens previos quedan revocados
        retry = self.client.post(
            reverse("users:token-refresh"), {"refresh": self.refresh}, format="json"
        )
        self.assertEqual(retry.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_rejects_wrong_current_password(self):
        response = self.client.post(
            self.url,
            {
                "current_password": "incorrecta",
                "new_password": self.NEW_PASSWORD,
                "new_password_confirm": self.NEW_PASSWORD,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("current_password", response.data["error"]["details"])

    def test_requires_authentication(self):
        self.client.credentials()  # sin token
        response = self.client.post(self.url, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class HealthCheckTests(APITestCase):
    def test_health_endpoint_is_public(self):
        response = self.client.get(reverse("core:health"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["service"], "essenz-auth")
        self.assertTrue(response.data["database"])
