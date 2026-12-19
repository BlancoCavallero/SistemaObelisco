"""Precios y stock de ejemplo para ver el sistema funcionando con datos.

No son datos reales del negocio: los precios son estimaciones de mercado y las cantidades
son al azar. Es idempotente y conservador: no pisa un precio ya cargado ni un producto que
ya tenga movimientos, asi que se puede correr sin miedo sobre una base con datos.
"""

import json
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalogo.models import PrecioLista, Producto
from core.models import Rol, Usuario
from inventario.models import Movimiento, TipoMovimiento

ARCHIVO_POR_DEFECTO = Path("catalogo") / "datos" / "demo_precios_y_stock.json"


def _autor():
    """Quien firma los movimientos: el administrador activo, o un superusuario activo."""
    return (
        Usuario.objects.filter(rol=Rol.ADMIN, is_active=True).order_by("pk").first()
        or Usuario.objects.filter(is_superuser=True, is_active=True).order_by("pk").first()
    )


def _producto(fila):
    """El articulo al que se refiere la fila: misma identidad que usa Recepcion."""
    return (
        Producto.objects.filter(
            tipo__categoria__nombre=fila["categoria"],
            tipo__nombre=fila["tipo"],
            modelo=fila["modelo"],
            alto_cm=fila["alto_cm"],
            ancho_cm=fila["ancho_cm"],
            largo_cm=fila["largo_cm"],
            profundidad_cm=fila["profundidad_cm"],
        )
        .order_by("pk")
        .first()
    )


class Command(BaseCommand):
    help = (
        "Carga costos y stock inicial de ejemplo (no son datos reales). Es idempotente; "
        "con --dry-run informa sin escribir."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--archivo",
            default=None,
            help=f"Ruta al JSON de ejemplo (por defecto {ARCHIVO_POR_DEFECTO}).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Informa que se cargaria sin escribir en la base.",
        )

    def handle(self, *args, **opciones):
        ruta = (
            Path(opciones["archivo"])
            if opciones["archivo"]
            else Path(settings.BASE_DIR) / ARCHIVO_POR_DEFECTO
        )
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise CommandError(f"No existe el archivo de ejemplo: {ruta}") from exc
        except json.JSONDecodeError as exc:
            raise CommandError(f"El archivo no es JSON valido: {ruta}: {exc}") from exc

        autor = _autor()
        if autor is None:
            raise CommandError("Hace falta un administrador activo para firmar los movimientos.")

        dry_run = opciones["dry_run"]
        fecha = datos["vigente_desde"]
        precios = [0, 0]
        stock = [0, 0]
        faltantes = []

        with transaction.atomic():
            for fila in datos["productos"]:
                producto = _producto(fila)
                if producto is None:
                    faltantes.append(f'{fila["tipo"]} / {fila["modelo"] or "(sin modelo)"}')
                    continue

                if producto.precios_lista.exists():
                    precios[1] += 1
                else:
                    precios[0] += 1
                    if not dry_run:
                        PrecioLista.objects.create(
                            producto=producto,
                            valor=Decimal(fila["costo"]),
                            vigente_desde=fecha,
                        )

                if producto.movimientos.exists():
                    stock[1] += 1
                else:
                    stock[0] += 1
                    if not dry_run:
                        Movimiento.objects.create(
                            producto=producto,
                            cantidad=fila["cantidad"],
                            tipo=TipoMovimiento.ENTRADA_INVENTARIO_INICIAL,
                            usuario=autor,
                            motivo="Stock inicial de ejemplo",
                        )

        if dry_run:
            self.stdout.write("Simulacion (--dry-run): no se escribio nada.")
        self.stdout.write(f"Precios cargados: {precios[0]} (ya tenian: {precios[1]})")
        self.stdout.write(f"Stock inicial cargado: {stock[0]} (ya tenian: {stock[1]})")
        self.stdout.write(f"Productos del archivo que no estan en la base: {len(faltantes)}")
        for nombre in faltantes:
            self.stdout.write(f"  - {nombre}")
