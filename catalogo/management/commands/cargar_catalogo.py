"""Carga inicial del catalogo desde el dataset extraido de los catalogos de fabrica.

Es idempotente: lo que ya existe se reconoce con la misma identidad que usa Recepcion
(`ProductoSerializer.buscar_duplicado`), asi que correrlo dos veces no crea ni modifica
nada. Los productos sin las tres medidas obligatorias quedan fuera y se reportan.
"""

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalogo.models import Categoria, Color, Producto, TipoProducto

ARCHIVO_POR_DEFECTO = Path("catalogo") / "datos" / "catalogo_inicial.json"
COLOR_MARCADOR = ("sin-especificar", "Sin especificar")
MEDIDAS_OBLIGATORIAS = ("alto_cm", "ancho_cm", "largo_cm")


def _identidad(categoria, tipo, color, alto, ancho, largo, profundidad, modelo):
    """Misma identidad que `buscar_duplicado`: tipo, color, medidas y modelo."""
    return (categoria, tipo, color, alto, ancho, largo, profundidad, (modelo or "").strip())


class Command(BaseCommand):
    help = (
        "Carga categorias, tipos, colores y productos desde el dataset inicial. "
        "Es idempotente; con --dry-run informa sin escribir."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--archivo",
            default=None,
            help=f"Ruta al dataset JSON (por defecto {ARCHIVO_POR_DEFECTO}).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Informa que se crearia sin escribir en la base.",
        )

    def handle(self, *args, **opciones):
        ruta = (
            Path(opciones["archivo"])
            if opciones["archivo"]
            else Path(settings.BASE_DIR) / ARCHIVO_POR_DEFECTO
        )
        dry_run = opciones["dry_run"]
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise CommandError(f"No existe el archivo del dataset: {ruta}") from exc
        except json.JSONDecodeError as exc:
            raise CommandError(f"El archivo no es JSON valido: {ruta}: {exc}") from exc

        if dry_run:
            self.stdout.write("Simulacion (--dry-run): no se escribio nada.")

        with transaction.atomic():
            conteos, fuera = self._cargar(datos, dry_run)

        for etiqueta, palabra, clave in (
            ("Categorias", "creadas", "categorias"),
            ("Tipos de producto", "creados", "tipos"),
            ("Colores", "creados", "colores"),
            ("Productos", "creados", "productos"),
        ):
            creados, existentes = conteos[clave]
            self.stdout.write(f"{etiqueta}: {palabra} {creados}, existentes {existentes}")
        self.stdout.write(f"Productos fuera por medidas incompletas: {len(fuera)}")
        for tipo, modelo, faltantes in fuera:
            verbo = "falta" if len(faltantes) == 1 else "faltan"
            self.stdout.write(
                f"  - {tipo} / {modelo or '(sin modelo)'}: {verbo} {', '.join(faltantes)}"
            )

    def _cargar(self, datos, dry_run):
        conteos = {
            "categorias": [0, 0],
            "tipos": [0, 0],
            "colores": [0, 0],
            "productos": [0, 0],
        }

        categorias = {}
        for item in datos.get("categorias", []):
            nombre = item["nombre"]
            existente = Categoria.objects.filter(nombre=nombre).first()
            if existente is not None:
                categorias[nombre] = existente
                conteos["categorias"][1] += 1
                continue
            categorias[nombre] = None if dry_run else Categoria.objects.create(nombre=nombre)
            conteos["categorias"][0] += 1

        tipos = {}
        for item in datos.get("tipos", []):
            clave = (item["categoria"], item["nombre"])
            if item["categoria"] not in categorias:
                raise CommandError(
                    f"El tipo {item['nombre']!r} apunta a una categoria ausente: "
                    f"{item['categoria']!r}"
                )
            categoria = categorias[item["categoria"]]
            if categoria is not None:
                existente = TipoProducto.objects.filter(
                    categoria=categoria, nombre=item["nombre"]
                ).first()
                if existente is not None:
                    tipos[clave] = existente
                    conteos["tipos"][1] += 1
                    continue
            # Sin instancia de categoria (solo en --dry-run) el tipo tampoco puede existir.
            tipos[clave] = (
                None
                if dry_run
                else TipoProducto.objects.create(categoria=categoria, nombre=item["nombre"])
            )
            conteos["tipos"][0] += 1

        colores = {}
        for item in datos.get("colores", []):
            nombre = item["valor"]
            existente = Color.objects.filter(nombre=nombre).first()
            if existente is not None:
                colores[nombre] = existente
                conteos["colores"][1] += 1
                continue
            etiqueta = item.get("etiqueta") or nombre.capitalize()
            colores[nombre] = (
                None if dry_run else Color.objects.create(nombre=nombre, etiqueta=etiqueta)
            )
            conteos["colores"][0] += 1

        def color_marcador():
            """El color de los productos que el catalogo no informa, creado solo si hace falta."""
            nombre, etiqueta = COLOR_MARCADOR
            if nombre in colores:
                return colores[nombre]
            existente = Color.objects.filter(nombre=nombre).first()
            if existente is not None:
                colores[nombre] = existente
                conteos["colores"][1] += 1
                return existente
            colores[nombre] = (
                None if dry_run else Color.objects.create(nombre=nombre, etiqueta=etiqueta)
            )
            conteos["colores"][0] += 1
            return colores[nombre]

        identidades = {
            _identidad(*fila)
            for fila in Producto.objects.values_list(
                "tipo__categoria__nombre",
                "tipo__nombre",
                "color__nombre",
                "alto_cm",
                "ancho_cm",
                "largo_cm",
                "profundidad_cm",
                "modelo",
            )
        }

        fuera = []
        for item in datos.get("productos", []):
            faltantes = [medida for medida in MEDIDAS_OBLIGATORIAS if item.get(medida) is None]
            modelo = item.get("modelo") or ""
            if faltantes:
                fuera.append((item.get("tipo", ""), modelo, faltantes))
                continue

            clave_tipo = (item["categoria"], item["tipo"])
            if clave_tipo not in tipos:
                raise CommandError(
                    f"El producto {modelo or item['tipo']!r} usa un tipo ausente del dataset: "
                    f"{item['categoria']!r} / {item['tipo']!r}"
                )
            if item.get("color"):
                color_nombre = item["color"]
                if color_nombre not in colores:
                    raise CommandError(
                        f"El producto {modelo or item['tipo']!r} usa un color ausente del "
                        f"dataset: {color_nombre!r}"
                    )
                color = colores[color_nombre]
            else:
                color_nombre = COLOR_MARCADOR[0]
                color = color_marcador()

            profundidad = item.get("profundidad_cm")
            identidad = _identidad(
                *clave_tipo,
                color_nombre,
                item["alto_cm"],
                item["ancho_cm"],
                item["largo_cm"],
                profundidad,
                modelo,
            )
            if identidad in identidades:
                conteos["productos"][1] += 1
                continue
            identidades.add(identidad)
            if not dry_run:
                Producto.objects.create(
                    tipo=tipos[clave_tipo],
                    color=color,
                    alto_cm=item["alto_cm"],
                    ancho_cm=item["ancho_cm"],
                    largo_cm=item["largo_cm"],
                    profundidad_cm=profundidad,
                    modelo=modelo,
                )
            conteos["productos"][0] += 1

        return conteos, fuera
