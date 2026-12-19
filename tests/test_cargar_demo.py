"""Carga de precios y stock de ejemplo: idempotente y sin pisar datos reales."""

import json
from decimal import Decimal
from io import StringIO
from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError

from catalogo.models import Color, PrecioLista, Producto
from core.models import Rol, Usuario
from inventario.models import Movimiento


@pytest.fixture
def admin(db):
    return Usuario.objects.create_superuser(username="emi", password="clave-emi-1")


def _fila(**cambios):
    fila = {
        "categoria": "Muebles",
        "tipo": "Sillon 3 cuerpos",
        "modelo": "",
        "alto_cm": 85,
        "ancho_cm": 90,
        "largo_cm": 180,
        "profundidad_cm": None,
        "costo": "100000.00",
        "cantidad": 4,
    }
    fila.update(cambios)
    return fila


def _correr(tmp_path, filas, **opciones):
    ruta = tmp_path / "demo.json"
    ruta.write_text(
        json.dumps({"vigente_desde": "2026-12-19", "productos": filas}), encoding="utf-8"
    )
    salida = StringIO()
    call_command("cargar_demo", archivo=str(ruta), stdout=salida, **opciones)
    return salida.getvalue()


def test_carga_precio_y_stock_inicial(admin, producto, tmp_path):
    salida = _correr(tmp_path, [_fila()])

    precio = PrecioLista.objects.get(producto=producto)
    assert str(precio.valor) == "100000.00"
    assert str(precio.vigente_desde) == "2026-12-19"

    movimiento = Movimiento.objects.get(producto=producto)
    assert movimiento.cantidad == 4
    assert movimiento.tipo == "entrada_inventario_inicial"
    assert movimiento.usuario == admin
    assert "Precios cargados: 1 (ya tenian: 0)" in salida
    assert "Stock inicial cargado: 1 (ya tenian: 0)" in salida


def test_segunda_corrida_no_carga_nada(admin, producto, tmp_path):
    _correr(tmp_path, [_fila()])

    salida = _correr(tmp_path, [_fila()])

    assert PrecioLista.objects.count() == 1
    assert Movimiento.objects.count() == 1
    assert "Precios cargados: 0 (ya tenian: 1)" in salida
    assert "Stock inicial cargado: 0 (ya tenian: 1)" in salida


def test_no_pisa_un_precio_ni_un_movimiento_existentes(admin, producto, tmp_path):
    PrecioLista.objects.create(producto=producto, valor="50000.00", vigente_desde="2026-01-01")
    Movimiento.objects.create(
        producto=producto, cantidad=2, tipo="entrada_compra", usuario=admin
    )

    _correr(tmp_path, [_fila(cantidad=9, costo="999999.00")])

    assert PrecioLista.objects.count() == 1
    assert str(PrecioLista.objects.get().valor) == "50000.00"
    assert Movimiento.objects.count() == 1
    assert Movimiento.objects.get().cantidad == 2


def test_reporta_los_productos_que_no_estan_en_la_base(admin, producto, tmp_path):
    salida = _correr(tmp_path, [_fila(), _fila(tipo="Sillon inexistente")])

    assert "Productos del archivo que no estan en la base: 1" in salida
    assert "Sillon inexistente" in salida
    assert PrecioLista.objects.count() == 1


def test_sin_administrador_no_carga_nada(producto, tmp_path):
    Usuario.objects.all().delete()

    with pytest.raises(CommandError):
        _correr(tmp_path, [_fila()])

    assert PrecioLista.objects.count() == 0
    assert Movimiento.objects.count() == 0


def test_dry_run_no_escribe(admin, producto, tmp_path):
    salida = _correr(tmp_path, [_fila()], dry_run=True)

    assert PrecioLista.objects.count() == 0
    assert Movimiento.objects.count() == 0
    assert "Simulacion (--dry-run)" in salida
    assert "Precios cargados: 1" in salida


def test_toma_al_administrador_de_rol_admin_como_autor(db, producto, tmp_path):
    jefe = Usuario.objects.create_user(username="juan", password="clave-juan-1", rol=Rol.JEFE)
    creador = Usuario.objects.create_user(username="emi", password="clave-emi-1", rol=Rol.ADMIN)

    _correr(tmp_path, [_fila()])

    movimiento = Movimiento.objects.get(producto=producto)
    assert movimiento.usuario == creador
    assert movimiento.usuario != jefe


def test_dataset_sin_claves_falla_con_un_mensaje_claro(admin, tmp_path):
    ruta = tmp_path / "demo.json"
    ruta.write_text(
        json.dumps({"vigente_desde": "2026-12-19", "productos": [{"categoria": "Muebles"}]}),
        encoding="utf-8",
    )

    with pytest.raises(CommandError, match="Fila 1 del dataset sin: tipo"):
        call_command("cargar_demo", archivo=str(ruta), stdout=StringIO())


@pytest.mark.parametrize("costo", ["no-es-un-numero", "0", "-5"])
def test_costo_invalido_falla_antes_de_escribir(admin, producto, tmp_path, costo):
    with pytest.raises(CommandError):
        _correr(tmp_path, [_fila(costo=costo)])

    assert PrecioLista.objects.count() == 0
    assert Movimiento.objects.count() == 0


def test_el_color_es_opcional_y_afina_la_identidad(admin, producto, tmp_path):
    negro = Color.objects.get(nombre="negro")
    otra = Producto.objects.create(
        tipo=producto.tipo,
        color=negro,
        alto_cm=85,
        ancho_cm=90,
        largo_cm=180,
        profundidad_cm=None,
        modelo="",
    )

    # `producto` (gris) tiene el pk mas bajo: si el color no filtrara, ganaria ese.
    _correr(tmp_path, [_fila(color="negro")])

    assert PrecioLista.objects.filter(producto=otra).exists()
    assert not PrecioLista.objects.filter(producto=producto).exists()


def test_el_dataset_real_apunta_a_los_18_productos_del_catalogo():
    """Cada fila del dataset de ejemplo identifica un producto que cargar_catalogo crea."""
    datos_base = Path(settings.BASE_DIR) / "catalogo" / "datos"
    catalogo = json.loads((datos_base / "catalogo_inicial.json").read_text(encoding="utf-8"))
    demo = json.loads((datos_base / "demo_precios_y_stock.json").read_text(encoding="utf-8"))

    def clave(fila):
        return (
            fila["categoria"],
            fila["tipo"],
            fila["modelo"],
            fila["alto_cm"],
            fila["ancho_cm"],
            fila["largo_cm"],
            fila["profundidad_cm"],
        )

    cargables = {
        clave(p)
        for p in catalogo["productos"]
        if p["alto_cm"] and p["ancho_cm"] and p["largo_cm"]
    }
    filas = [clave(f) for f in demo["productos"]]

    assert len(filas) == 18
    assert len(set(filas)) == 18
    assert set(filas) == cargables
    assert all(1 <= f["cantidad"] <= 10 for f in demo["productos"])
    assert all(Decimal(f["costo"]) > 0 for f in demo["productos"])
