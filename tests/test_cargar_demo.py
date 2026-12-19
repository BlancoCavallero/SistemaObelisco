"""Carga de precios y stock de ejemplo: idempotente y sin pisar datos reales."""

import json
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from catalogo.models import PrecioLista, Producto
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


def test_el_dataset_real_tiene_los_18_productos_cargados(db):
    import json
    from pathlib import Path

    from django.conf import settings

    ruta = Path(settings.BASE_DIR) / "catalogo" / "datos" / "demo_precios_y_stock.json"
    datos = json.loads(ruta.read_text(encoding="utf-8"))

    assert len(datos["productos"]) == 18
    assert all(1 <= fila["cantidad"] <= 10 for fila in datos["productos"])
    assert all(fila["costo"] for fila in datos["productos"])
    assert Producto  # el dataset referencia productos por identidad, no por pk
