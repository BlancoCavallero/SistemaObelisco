"""Reinicia el administrador de una instalacion: una sola cuenta admin, con clave nueva.

Es la contraparte de `bootstrap` para cuando el administrador ya existe y hay que volver a
entrar. No borra usuarios ni historial: deja al usuario indicado como el unico administrador
activo (los demas administradores pasan a jefatura sin privilegios de staff ni superusuario) y
le pone la contrasena recibida por entorno o argumento.

La contrasena nunca se imprime: los logs de un repo publico no son lugar para una credencial.
"""

import os

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q

from core.models import Rol, Usuario

MINIMO_CLAVE = 8


class Command(BaseCommand):
    help = (
        "Deja al usuario indicado como el unico administrador activo y le pone la contrasena "
        "recibida por --clave o por la variable de entorno ADMIN_CLAVE."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--usuario",
            default=None,
            help="Usuario que queda como administrador (por defecto DJANGO_SUPERUSER_USERNAME).",
        )

    def handle(self, *args, **opciones):
        usuario = (
            opciones["usuario"] or os.environ.get("DJANGO_SUPERUSER_USERNAME") or "admin"
        ).strip()
        clave = (
            os.environ.get("ADMIN_CLAVE") or os.environ.get("DJANGO_SUPERUSER_PASSWORD") or ""
        )

        if not usuario:
            raise CommandError("Falta el usuario: pasalo por --usuario.")
        if len(clave) < MINIMO_CLAVE:
            raise CommandError(
                f"La contrasena debe tener al menos {MINIMO_CLAVE} caracteres "
                "(se recibe por --clave o ADMIN_CLAVE)."
            )

        with transaction.atomic():
            admin, creado = Usuario.objects.get_or_create(username=usuario)
            admin.rol = Rol.ADMIN
            admin.is_active = True
            admin.is_staff = True
            admin.is_superuser = True
            admin.set_password(clave)
            admin.save()

            # No alcanza con bajar el rol: el administrador anterior pudo crearse como
            # superusuario (bootstrap lo hace) y conservar el acceso al admin de Django.
            # Se le quitan tambien los privilegios de staff y superusuario.
            otros = (
                Usuario.objects.exclude(pk=admin.pk)
                .filter(Q(rol=Rol.ADMIN) | Q(is_superuser=True) | Q(is_staff=True))
                .update(rol=Rol.JEFE, is_superuser=False, is_staff=False)
            )

        if creado:
            self.stdout.write(self.style.SUCCESS(f"Administrador creado: {usuario}"))
        else:
            self.stdout.write(self.style.SUCCESS(f"Administrador reiniciado: {usuario}"))
        self.stdout.write("Queda activo, con rol admin y superusuario.")
        if otros:
            self.stdout.write(
                f"Pasaron a jefatura y perdieron los privilegios de administrador: {otros}."
            )
