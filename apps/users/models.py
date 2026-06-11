"""Modelos de identidad del ecosistema Essenz.

Diseño:
- ``User``: identidad mínima de autenticación (email + password + estado).
  UUID como PK para poder referenciar usuarios entre servicios sin exponer
  contadores secuenciales.
- ``Role``: roles de negocio a nivel ecosistema (admin, manager, employee...).
  M2M con User: un usuario puede tener varios roles.
- ``Profile``: datos de la persona (no de la cuenta). OneToOne con User,
  creado automáticamente vía señal post_save.
"""
import uuid

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .managers import UserManager


class TimeStampedModel(models.Model):
    """Base abstracta con marcas de tiempo. Heredada por todos los modelos."""

    created_at = models.DateTimeField(_("creado"), auto_now_add=True)
    updated_at = models.DateTimeField(_("actualizado"), auto_now=True)

    class Meta:
        abstract = True


class Role(TimeStampedModel):
    """Rol de negocio a nivel ecosistema Essenz."""

    class Names(models.TextChoices):
        ADMIN = "admin", _("Administrador")
        MANAGER = "manager", _("Gerente")
        EMPLOYEE = "employee", _("Empleado")
        AUDITOR = "auditor", _("Auditor")

    name = models.CharField(
        _("nombre"), max_length=50, choices=Names.choices, unique=True
    )
    description = models.TextField(_("descripción"), blank=True)

    class Meta:
        verbose_name = _("rol")
        verbose_name_plural = _("roles")
        ordering = ["name"]

    def __str__(self):
        return self.get_name_display()


class User(AbstractBaseUser, PermissionsMixin):
    """Usuario empresarial de Essenz. Login por email, sin username."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(_("correo electrónico"), unique=True, db_index=True)

    first_name = models.CharField(_("nombres"), max_length=150, blank=True)
    last_name = models.CharField(_("apellidos"), max_length=150, blank=True)

    roles = models.ManyToManyField(
        Role,
        verbose_name=_("roles"),
        related_name="users",
        blank=True,
    )

    is_active = models.BooleanField(
        _("activo"),
        default=True,
        help_text=_("Desmarcar en lugar de borrar cuentas (soft-disable)."),
    )
    is_staff = models.BooleanField(
        _("acceso al admin"),
        default=False,
        help_text=_("Permite ingresar al sitio de administración de Django."),
    )
    date_joined = models.DateTimeField(_("fecha de alta"), default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []  # email y password ya son obligatorios por diseño

    class Meta:
        verbose_name = _("usuario")
        verbose_name_plural = _("usuarios")
        ordering = ["-date_joined"]

    def __str__(self):
        return self.email

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    def has_role(self, role_name: str) -> bool:
        """Atajo para chequeos de autorización en otros servicios/vistas."""
        return self.roles.filter(name=role_name).exists()


class Profile(TimeStampedModel):
    """Perfil extendido del usuario: datos de la persona y del puesto.

    Se crea automáticamente al crear un User (ver signals.py), de modo que
    ``user.profile`` siempre existe.
    """

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name=_("usuario"),
    )
    phone = models.CharField(_("teléfono"), max_length=30, blank=True)
    job_title = models.CharField(_("puesto"), max_length=120, blank=True)
    department = models.CharField(_("departamento"), max_length=120, blank=True)
    avatar = models.URLField(_("avatar (URL)"), blank=True)
    birth_date = models.DateField(_("fecha de nacimiento"), null=True, blank=True)
    timezone = models.CharField(_("zona horaria"), max_length=64, default="UTC")

    class Meta:
        verbose_name = _("perfil")
        verbose_name_plural = _("perfiles")

    def __str__(self):
        return f"Perfil de {self.user.email}"
