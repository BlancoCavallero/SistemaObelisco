"""Colores como datos: semilla, alta desde la API y uso en productos."""

import pytest
from rest_framework.test import APIClient

from catalogo.models import Color, Producto


@pytest.fixture
def cliente(usuario):
    api = APIClient()
    api.force_authenticate(user=usuario)
    return api


def _payload_producto(tipo, **over):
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


def test_la_migracion_siembra_los_15_colores(db):
    nombres = set(Color.objects.values_list("nombre", flat=True))

    assert len(nombres) == 15
    assert nombres == {
        "blanco",
        "negro",
        "gris",
        "beige",
        "marron",
        "natural",
        "rojo",
        "azul",
        "verde",
        "celeste",
        "bordo",
        "rosa",
        "amarillo",
        "turquesa",
        "multicolor",
    }
    assert Color.objects.get(nombre="gris").etiqueta == "Gris"


def test_get_colores_mantiene_la_forma_y_lee_de_la_base(cliente):
    Color.objects.create(nombre="oculto", etiqueta="Oculto", activo=False)

    respuesta = cliente.get("/api/colores/")

    assert respuesta.status_code == 200
    assert all(set(fila) == {"valor", "etiqueta"} for fila in respuesta.data)
    assert {"valor": "gris", "etiqueta": "Gris"} in respuesta.data
    assert "oculto" not in [fila["valor"] for fila in respuesta.data]


def test_crear_color_deriva_el_nombre_con_slugify(cliente):
    respuesta = cliente.post("/api/colores/", {"etiqueta": "Marrón claro"}, format="json")

    assert respuesta.status_code == 201
    assert respuesta.data == {"valor": "marron-claro", "etiqueta": "Marrón claro"}
    assert Color.objects.filter(nombre="marron-claro", etiqueta="Marrón claro").exists()


def test_crear_color_lo_deja_disponible_para_cargar_un_producto(cliente, tipo):
    alta = cliente.post("/api/colores/", {"etiqueta": "Verde oliva"}, format="json")
    assert alta.status_code == 201
    assert alta.data == {"valor": "verde-oliva", "etiqueta": "Verde oliva"}

    respuesta = cliente.post(
        "/api/productos/", _payload_producto(tipo, color="verde-oliva"), format="json"
    )

    assert respuesta.status_code == 201
    assert respuesta.data["color"] == "verde-oliva"
    assert respuesta.data["nombre"] == "Sillon 3 cuerpos - Verde oliva - 85x90x180"


def test_color_duplicado_devuelve_400_y_no_crea_fila(cliente):
    cliente.post("/api/colores/", {"etiqueta": "Verde oliva"}, format="json")
    cantidad = Color.objects.count()

    respuesta = cliente.post("/api/colores/", {"etiqueta": "Verde Oliva"}, format="json")

    assert respuesta.status_code == 400
    assert respuesta.data == {"detail": "Ya existe un color con ese nombre."}
    assert Color.objects.count() == cantidad
    assert Color.objects.filter(nombre="verde-oliva").count() == 1


def test_un_empleado_puede_crear_un_color(usuario):
    api = APIClient()
    api.force_authenticate(user=usuario)

    respuesta = api.post("/api/colores/", {"etiqueta": "Rosa viejo"}, format="json")

    assert respuesta.status_code == 201
    assert Color.objects.filter(nombre="rosa-viejo").exists()


def test_nombre_derivado_muestra_la_etiqueta_del_color(tipo, db):
    color = Color.objects.create(nombre="oliva", etiqueta="Verde Oliva")
    producto = Producto.objects.create(
        tipo=tipo, color=color, alto_cm=85, ancho_cm=90, largo_cm=180
    )

    assert producto.nombre == "Sillon 3 cuerpos - Verde Oliva - 85x90x180"


def test_un_producto_con_color_inactivo_se_puede_leer(cliente, producto):
    color = producto.color
    color.activo = False
    color.save()

    detalle = cliente.get(f"/api/productos/{producto.pk}/")
    listado = cliente.get("/api/productos/")

    assert detalle.status_code == 200
    assert detalle.data["color"] == "gris"
    assert listado.status_code == 200
    assert listado.data[0]["color"] == "gris"
    assert listado.data[0]["nombre"] == "Sillon 3 cuerpos - Gris - 85x90x180"


def test_buscar_producto_por_color_usa_el_nombre(cliente, producto):
    respuesta = cliente.get(
        "/api/productos/buscar/", {"color": "gris", "tipo": producto.tipo_id}
    )

    assert respuesta.status_code == 200
    assert [p["id_visible"] for p in respuesta.data] == [producto.id_visible]
