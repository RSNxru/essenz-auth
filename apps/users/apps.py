from django.apps import AppConfig


class UsersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.users"
    verbose_name = "Usuarios Essenz"

    def ready(self):
        # Registra las señales (creación automática de Profile)
        from . import signals  # noqa: F401
