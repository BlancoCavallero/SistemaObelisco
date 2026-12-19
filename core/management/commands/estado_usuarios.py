"""Resumen de usuarios por rol y estado, sin nombres.

Los logs de un repo publico no son lugar para listar cuentas: alcanza con saber si hay
administrador y cuantos usuarios hay de cada rol.
"""

from django.core.management.base import BaseCommand

from core.models import Rol, Usuario


class Command(BaseCommand):
    help = "Muestra cuantos usuarios hay por rol y estado, sin listar nombres."

    def handle(self, *args, **opciones):
        total = Usuario.objects.count()
        activos = Usuario.objects.filter(is_active=True).count()
        administradores = Usuario.objects.filter(rol=Rol.ADMIN, is_active=True).count()
        superusuarios = Usuario.objects.filter(is_superuser=True).count()

        self.stdout.write(f"Usuarios: {total} (activos: {activos})")
        for valor, etiqueta in Rol.choices:
            self.stdout.write(f"  {etiqueta}: {Usuario.objects.filter(rol=valor).count()}")
        self.stdout.write(f"Administradores activos: {administradores}")
        self.stdout.write(f"Superusuarios: {superusuarios}")
