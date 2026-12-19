"""Carga inicial del catalogo desde el dataset de los catalogos de fabrica."""

import io
import json
from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import call_command

from catalogo.models import Categoria, Color, PrecioLista, Producto, TipoProducto


def _producto(
    categoria="Exterior",
    tipo="Reposera",
    modelo="Atena",
    color="grafito",
    alto_cm=37,
    ancho_cm=75,
    largo_cm=195,
    profundidad_cm=None,
):
    return {
        "categoria": categoria,
        "tipo": tipo,
        "modelo": modelo,
        "color": color,
        "alto_cm": alto_cm,
        "ancho_cm": ancho_cm,
        "largo_cm": largo_cm,
        "profundidad_cm": profundidad_cm,
        "precio_lista": None,
        "fuente": "catalogo de prueba p.1",
        "notas": "",
    }


def _dataset(**cambios):
    datos = {
        "fuentes": ["catalogo de prueba"],
        "categorias": [{"nombre": "Exterior"}],
        "tipos": [{"categoria": "Exterior", "nombre": "Reposera"}],
        "colores": [
            {"valor": "grafito", "etiqueta": "Grafito"},
            {"valor": "gris", "etiqueta": "Gris"},
        ],
        "productos": [_producto()],
    }
    datos.update(cambios)
    return datos


def _archivo(tmp_path, datos):
    ruta = tmp_path / "catalogo.json"
    ruta.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    return ruta


def _cargar(ruta=None, **opciones):
    salida = io.StringIO()
    argumentos = {"archivo": str(ruta)} if ruta is not None else {}
    call_command("cargar_catalogo", stdout=salida, **argumentos, **opciones)
    return salida.getvalue()


@pytest.mark.django_db
def test_crea_categorias_tipos_colores_y_productos(tmp_path):
    datos = _dataset(
        categorias=[{"nombre": "Exterior"}, {"nombre": "Muebles"}],
        tipos=[
            {"categoria": "Exterior", "nombre": "Reposera"},
            {"categoria": "Muebles", "nombre": "Mesa"},
        ],
        productos=[
            _producto(),
            _producto(
                categoria="Muebles",
                tipo="Mesa",
                modelo="Norden",
                color="grafito",
                alto_cm=79,
                ancho_cm=100,
                largo_cm=200,
                profundidad_cm=45,
            ),
        ],
    )

    salida = _cargar(_archivo(tmp_path, datos))

    assert set(Categoria.objects.values_list("nombre", flat=True)) == {"Exterior", "Muebles"}
    assert TipoProducto.objects.count() == 2
    assert Color.objects.filter(nombre="grafito", etiqueta="Grafito").exists()
    assert Color.objects.filter(nombre="gris", etiqueta="Gris").count() == 1
    assert Producto.objects.count() == 2
    reposera = Producto.objects.get(tipo__nombre="Reposera")
    assert reposera.modelo == "Atena"
    assert reposera.color.nombre == "grafito"
    assert (reposera.alto_cm, reposera.ancho_cm, reposera.largo_cm) == (37, 75, 195)
    assert reposera.profundidad_cm is None
    mesa = Producto.objects.get(tipo__nombre="Mesa")
    assert mesa.modelo == "Norden"
    assert mesa.profundidad_cm == 45
    assert PrecioLista.objects.count() == 0
    assert "Categorias: creadas 2, existentes 0" in salida
    assert "Tipos de producto: creados 2, existentes 0" in salida
    assert "Colores: creados 1, existentes 1" in salida
    assert "Productos: creados 2, existentes 0" in salida


@pytest.mark.django_db
def test_asigna_color_marcador_cuando_el_producto_no_trae_color(tmp_path):
    datos = _dataset(productos=[_producto(color=None), _producto(modelo="Otra", color=None)])

    salida = _cargar(_archivo(tmp_path, datos))

    assert Color.objects.filter(nombre="sin-especificar", etiqueta="Sin especificar").exists()
    assert set(Producto.objects.values_list("color__nombre", flat=True)) == {"sin-especificar"}
    assert Color.objects.filter(nombre="sin-especificar").count() == 1
    assert "Colores: creados 2, existentes 1" in salida


@pytest.mark.django_db
def test_saltea_y_reporta_productos_sin_las_tres_medidas(tmp_path):
    datos = _dataset(
        categorias=[{"nombre": "Exterior"}, {"nombre": "Muebles"}],
        tipos=[
            {"categoria": "Exterior", "nombre": "Banqueta"},
            {"categoria": "Exterior", "nombre": "Reposera"},
            {"categoria": "Muebles", "nombre": "Living"},
        ],
        productos=[
            _producto(tipo="Reposera"),
            _producto(tipo="Banqueta", modelo="", largo_cm=None),
            _producto(
                categoria="Muebles",
                tipo="Living",
                modelo="001",
                alto_cm=None,
                ancho_cm=None,
                largo_cm=None,
            ),
        ],
    )

    salida = _cargar(_archivo(tmp_path, datos))

    assert Producto.objects.count() == 1
    assert Producto.objects.get().tipo.nombre == "Reposera"
    assert "Productos: creados 1, existentes 0" in salida
    assert "Productos fuera por medidas incompletas: 2" in salida
    assert "Banqueta / (sin modelo): falta largo_cm" in salida
    assert "Living / 001: faltan alto_cm, ancho_cm, largo_cm" in salida


@pytest.mark.django_db
def test_segunda_corrida_no_crea_ni_modifica_nada(tmp_path):
    datos = _dataset(
        productos=[
            _producto(),
            _producto(modelo="Otra", profundidad_cm=45),
            _producto(tipo="Reposera", modelo="Sin color", color=None),
        ]
    )
    ruta = _archivo(tmp_path, datos)

    _cargar(ruta)
    antes = {
        "categorias": list(Categoria.objects.values_list("id", "nombre")),
        "tipos": list(TipoProducto.objects.values_list("id", "nombre")),
        "colores": list(Color.objects.values_list("id", "nombre", "etiqueta")),
        "productos": list(
            Producto.objects.values_list("id", "modelo", "color__nombre", "profundidad_cm")
        ),
    }

    salida = _cargar(ruta)

    assert list(Categoria.objects.values_list("id", "nombre")) == antes["categorias"]
    assert list(TipoProducto.objects.values_list("id", "nombre")) == antes["tipos"]
    assert list(Color.objects.values_list("id", "nombre", "etiqueta")) == antes["colores"]
    assert (
        list(
            Producto.objects.values_list("id", "modelo", "color__nombre", "profundidad_cm")
        )
        == antes["productos"]
    )
    assert "Categorias: creadas 0, existentes 1" in salida
    assert "Tipos de producto: creados 0, existentes 1" in salida
    assert "Colores: creados 0, existentes 3" in salida
    assert "Productos: creados 0, existentes 3" in salida


@pytest.mark.django_db
def test_dry_run_informa_sin_escribir(tmp_path):
    ruta = _archivo(tmp_path, _dataset())

    salida = _cargar(ruta, dry_run=True)

    assert Categoria.objects.count() == 0
    assert TipoProducto.objects.count() == 0
    assert Producto.objects.count() == 0
    assert Color.objects.count() == 15
    assert "Categorias: creadas 1, existentes 0" in salida
    assert "Productos: creados 1, existentes 0" in salida
    assert "dry-run" in salida.lower()

    _cargar(ruta)

    assert Categoria.objects.count() == 1
    assert Producto.objects.count() == 1
    assert Color.objects.count() == 16


@pytest.mark.django_db
def test_dataset_real_carga_los_conteos_esperados():
    ruta = Path(settings.BASE_DIR) / "catalogo" / "datos" / "catalogo_inicial.json"

    salida = _cargar(ruta)

    assert Categoria.objects.count() == 2
    assert TipoProducto.objects.count() == 14
    assert Producto.objects.count() == 18
    assert Color.objects.filter(nombre="sin-especificar", etiqueta="Sin especificar").exists()
    assert Color.objects.count() == 16
    assert PrecioLista.objects.count() == 0
    assert "Productos fuera por medidas incompletas: 14" in salida
