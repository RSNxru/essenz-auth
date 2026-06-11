"""Siembra los roles base del ecosistema. Idempotente: se puede re-ejecutar."""
from django.core.management.base import BaseCommand

from apps.users.models import Role

DESCRIPTIONS = {
    Role.Names.ADMIN: "Acceso total a la administración del ecosistema.",
    Role.Names.MANAGER: "Gestión de equipos y aprobaciones.",
    Role.Names.EMPLOYEE: "Acceso operativo estándar.",
    Role.Names.AUDITOR: "Acceso de solo lectura para auditoría.",
}


class Command(BaseCommand):
    help = "Crea los roles base de Essenz si no existen."

    def handle(self, *args, **options):
        for name, description in DESCRIPTIONS.items():
            role, created = Role.objects.get_or_create(
                name=name, defaults={"description": description}
            )
            estado = "creado" if created else "ya existía"
            self.stdout.write(f"Rol '{role.name}': {estado}")
        self.stdout.write(self.style.SUCCESS("Roles base listos."))
