"""Profundidad opcional: cuarto numero en medidas, identidad y API."""

import pytest
from django.db import IntegrityError, transaction
from rest_framework.test import APIClient

from catalogo.models import Color, Producto
from inventario.models import Movimiento


@pytest.fixture
def cliente(usuario):
    api = APIClient()
    api.force_authenticate(user=usuario)
    return api


def _payload(tipo, **over):
    base = {
        "tipo": tipo.pk,
        "color": "gris",
        "alto_cm": 85,
        "ancho_cm": 90,
        "largo_cm": 180,
        "modelo": "",
    }
    base.update(over)
    return base


def test_sin_profundidad_mantiene_medidas_y_nombre(producto):
    assert producto.profundidad_cm is None
    assert producto.medidas == "85x90x180"
    assert producto.nombre == "Sillon 3 cuerpos - Gris - 85x90x180"


def test_con_profundidad_agrega_cuarto_numero(tipo, db):
    color = Color.objects.get(nombre="gris")
    producto = Producto.objects.create(
        tipo=tipo,
        color=color,
        alto_cm=85,
        ancho_cm=90,
        largo_cm=180,
        profundidad_cm=45,
    )

    assert producto.medidas == "85x90x180x45"
    assert producto.nombre == "Sillon 3 cuerpos - Gris - 85x90x180x45"


def test_post_guarda_profundidad_y_sin_ella_queda_null(cliente, tipo):
    con = cliente.post("/api/productos/", _payload(tipo, profundidad_cm=45), format="json")
    sin = cliente.post("/api/productos/", _payload(tipo), format="json")

    assert con.status_code == 201
    assert sin.status_code == 201
    assert con.data["profundidad_cm"] == 45
    assert sin.data["profundidad_cm"] is None
    assert Producto.objects.get(pk=con.data["id"]).profundidad_cm == 45
    assert Producto.objects.get(pk=sin.data["id"]).profundidad_cm is None


def test_buscar_duplicado_distingue_con_y_sin_profundidad(cliente, tipo):
    con = cliente.post("/api/productos/", _payload(tipo, profundidad_cm=45), format="json")
    sin = cliente.post("/api/productos/", _payload(tipo), format="json")
    repetido_con = cliente.post(
        "/api/productos/", _payload(tipo, profundidad_cm=45), format="json"
    )
    repetido_sin = cliente.post("/api/productos/", _payload(tipo), format="json")

    assert con.status_code == 201
    assert sin.status_code == 201
    assert repetido_con.status_code == 409
    assert repetido_con.data["producto_existente"]["id_visible"] == con.data["id_visible"]
    assert repetido_sin.status_code == 409
    assert repetido_sin.data["producto_existente"]["id_visible"] == sin.data["id_visible"]
    assert Producto.objects.count() == 2


def test_restriccion_unica_distingue_profundidad(tipo, db):
    color = Color.objects.get(nombre="gris")
    datos = dict(tipo=tipo, color=color, alto_cm=85, ancho_cm=90, largo_cm=180, profundidad_cm=45)
    Producto.objects.create(**datos)
    Producto.objects.create(**{**datos, "profundidad_cm": None})

    with pytest.raises(IntegrityError), transaction.atomic():
        Producto.objects.create(**datos)


@pytest.mark.parametrize("valor", ["no-es-numero", 0, -5])
def test_post_con_profundidad_invalida_devuelve_400(cliente, tipo, valor):
    respuesta = cliente.post("/api/productos/", _payload(tipo, profundidad_cm=valor), format="json")

    assert respuesta.status_code == 400
    assert "profundidad_cm" in respuesta.data
    assert Producto.objects.count() == 0


def test_catalogo_publico_muestra_la_profundidad(usuario, tipo):
    color = Color.objects.get(nombre="gris")
    producto = Producto.objects.create(
        tipo=tipo,
        color=color,
        alto_cm=85,
        ancho_cm=90,
        largo_cm=180,
        profundidad_cm=45,
    )
    Movimiento.objects.create(
        producto=producto, usuario=usuario, cantidad=1, tipo="entrada_compra"
    )

    respuesta = APIClient().get("/api/catalogo/")

    assert respuesta.status_code == 200
    fila = respuesta.data["productos"][0]
    assert fila["medidas"] == "85x90x180x45"
    assert fila["color"] == "Gris"


def test_catalogo_publico_sin_profundidad_mantiene_el_formato(usuario, producto):
    Movimiento.objects.create(
        producto=producto, usuario=usuario, cantidad=1, tipo="entrada_compra"
    )

    respuesta = APIClient().get("/api/catalogo/")

    assert respuesta.status_code == 200
    assert respuesta.data["productos"][0]["medidas"] == "85x90x180"


def test_buscar_por_profundidad_filtra_el_que_la_tiene(cliente, tipo, db):
    color = Color.objects.get(nombre="gris")
    con = Producto.objects.create(
        tipo=tipo, color=color, alto_cm=85, ancho_cm=90, largo_cm=180, profundidad_cm=45
    )
    Producto.objects.create(tipo=tipo, color=color, alto_cm=85, ancho_cm=90, largo_cm=180)

    respuesta = cliente.get("/api/productos/buscar/?profundidad_cm=45")

    assert respuesta.status_code == 200
    assert [fila["id"] for fila in respuesta.data] == [con.pk]
