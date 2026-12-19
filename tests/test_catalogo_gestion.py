"""Gestion de categorias, tipos y colores desde Recepcion (S1-S4 de catalogo-gestion).

Reglas que se fijan aca:
- Renombrar y activar/desactivar categoria, tipo y color lo puede hacer cualquier rol del
  personal (mismo permiso que el alta en linea: Opera).
- Los duplicados de categoria y tipo responden en espanol, con el mismo criterio que colores.
- Desactivar no toca los productos: los oculta de la busqueda solo si no tienen existencias;
  con stock siguen visibles y vendibles.
- Renombrar una categoria migra el margen por categoria vigente en Parametro sin reescribir
  el pasado.
"""

import datetime as dt

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from catalogo.models import Categoria, Color, Producto, TipoProducto
from core.models import Parametro
from inventario.models import Movimiento


@pytest.fixture
def cliente(usuario):
    api = APIClient()
    api.force_authenticate(user=usuario)
    return api


def _con_stock(producto, usuario, cantidad=2):
    Movimiento.objects.create(
        producto=producto, usuario=usuario, cantidad=cantidad, tipo="entrada_compra"
    )


# --- Duplicados en espanol (S2) ---------------------------------------------------------


def test_crear_categoria_duplicada_responde_en_espanol(cliente, categoria):
    respuesta = cliente.post("/api/categorias/", {"nombre": "Muebles"}, format="json")

    assert respuesta.status_code == 400
    assert respuesta.data == {"nombre": ["Ya existe una categoría con ese nombre."]}
    assert Categoria.objects.filter(nombre="Muebles").count() == 1


def test_crear_tipo_duplicado_responde_en_espanol(cliente, categoria, tipo):
    respuesta = cliente.post(
        "/api/tipos/",
        {"categoria": categoria.pk, "nombre": "Sillon 3 cuerpos"},
        format="json",
    )

    assert respuesta.status_code == 400
    assert respuesta.data == {"nombre": ["Ya existe un tipo con ese nombre en esa categoría."]}
    assert TipoProducto.objects.filter(categoria=categoria, nombre="Sillon 3 cuerpos").count() == 1


def test_renombrar_categoria_a_otra_existente_responde_en_espanol(cliente, categoria):
    Categoria.objects.create(nombre="Exterior")

    respuesta = cliente.patch(
        f"/api/categorias/{categoria.pk}/", {"nombre": "Exterior"}, format="json"
    )

    assert respuesta.status_code == 400
    assert respuesta.data == {"nombre": ["Ya existe una categoría con ese nombre."]}
    categoria.refresh_from_db()
    assert categoria.nombre == "Muebles"


def test_renombrar_tipo_a_otro_existente_de_la_misma_categoria(cliente, categoria, tipo):
    TipoProducto.objects.create(categoria=categoria, nombre="Mesa ratona")

    respuesta = cliente.patch(
        f"/api/tipos/{tipo.pk}/", {"nombre": "Mesa ratona"}, format="json"
    )

    assert respuesta.status_code == 400
    assert respuesta.data == {"nombre": ["Ya existe un tipo con ese nombre en esa categoría."]}
    tipo.refresh_from_db()
    assert tipo.nombre == "Sillon 3 cuerpos"


# --- Renombrar (S1, S4) ----------------------------------------------------------------


def test_renombrar_categoria_cambia_el_nombre(cliente, categoria):
    respuesta = cliente.patch(
        f"/api/categorias/{categoria.pk}/", {"nombre": "Mueble"}, format="json"
    )

    assert respuesta.status_code == 200
    assert respuesta.data == {"id": categoria.pk, "nombre": "Mueble", "activo": True}
    categoria.refresh_from_db()
    assert categoria.nombre == "Mueble"


def test_renombrar_categoria_conserva_el_nombre_si_es_el_mismo(cliente, categoria):
    respuesta = cliente.patch(
        f"/api/categorias/{categoria.pk}/", {"nombre": "Muebles"}, format="json"
    )

    assert respuesta.status_code == 200
    assert respuesta.data["nombre"] == "Muebles"


def test_renombrar_tipo_cambia_el_nombre_y_el_mismo_nombre_vale_en_otra_categoria(
    cliente, categoria, tipo
):
    otra = Categoria.objects.create(nombre="Exterior")

    respuesta = cliente.patch(
        f"/api/tipos/{tipo.pk}/", {"nombre": "Sillon 2 cuerpos"}, format="json"
    )
    assert respuesta.status_code == 200
    assert respuesta.data == {
        "id": tipo.pk,
        "categoria": categoria.pk,
        "nombre": "Sillon 2 cuerpos",
        "activo": True,
    }

    en_otra = cliente.post(
        "/api/tipos/", {"categoria": otra.pk, "nombre": "Sillon 2 cuerpos"}, format="json"
    )
    assert en_otra.status_code == 201


def test_renombrar_categoria_migra_el_margen_por_categoria_vigente(cliente, categoria):
    ayer = timezone.localdate() - dt.timedelta(days=1)
    Parametro.objects.create(
        clave="margen",
        valor={"default": 0.10, "Muebles": 0.25},
        vigente_desde=ayer,
    )

    respuesta = cliente.patch(
        f"/api/categorias/{categoria.pk}/", {"nombre": "Mueble"}, format="json"
    )

    assert respuesta.status_code == 200
    hoy = timezone.localdate()
    assert Parametro.valor_vigente("margen", hoy) == {"default": 0.10, "Mueble": 0.25}
    # El pasado no se reescribe: la fila de ayer sigue con la clave vieja.
    assert Parametro.valor_vigente("margen", ayer) == {"default": 0.10, "Muebles": 0.25}


def test_renombrar_categoria_sin_margen_propio_no_agrega_parametro(cliente, categoria):
    ayer = timezone.localdate() - dt.timedelta(days=1)
    Parametro.objects.create(clave="margen", valor={"default": 0.10}, vigente_desde=ayer)

    respuesta = cliente.patch(
        f"/api/categorias/{categoria.pk}/", {"nombre": "Mueble"}, format="json"
    )

    assert respuesta.status_code == 200
    assert Parametro.objects.count() == 1


def test_renombrar_color_recalcula_el_slug_y_conserva_los_productos(cliente, producto):
    color_viejo = producto.color

    respuesta = cliente.patch(
        f"/api/colores/{color_viejo.nombre}/", {"etiqueta": "Gris perla"}, format="json"
    )

    assert respuesta.status_code == 200
    assert respuesta.data == {"valor": "gris-perla", "etiqueta": "Gris perla", "activo": True}
    color_viejo.refresh_from_db()
    assert color_viejo.nombre == "gris-perla"
    assert color_viejo.etiqueta == "Gris perla"
    producto.refresh_from_db()
    assert producto.color_id == color_viejo.pk
    assert producto.nombre == "Sillon 3 cuerpos - Gris perla - 85x90x180"


def test_renombrar_color_a_otro_existente_devuelve_400(cliente, producto):
    respuesta = cliente.patch(
        f"/api/colores/{producto.color.nombre}/", {"etiqueta": "Negro"}, format="json"
    )

    assert respuesta.status_code == 400
    assert respuesta.data == {"detail": "Ya existe un color con ese nombre."}
    producto.color.refresh_from_db()
    assert producto.color.nombre == "gris"


def test_renombrar_color_a_etiqueta_vacia_devuelve_400(cliente):
    respuesta = cliente.patch("/api/colores/gris/", {"etiqueta": "   "}, format="json")

    assert respuesta.status_code == 400
    assert respuesta.data == {"etiqueta": ["La etiqueta no es valida."]}
    assert Color.objects.get(nombre="gris").activo is True


# --- Activar y desactivar (S1, S3) -----------------------------------------------------


def test_desactivar_categoria_la_saca_del_selector_y_se_puede_reactivar(cliente, categoria):
    baja = cliente.patch(
        f"/api/categorias/{categoria.pk}/", {"activo": False}, format="json"
    )

    assert baja.status_code == 200
    assert baja.data["activo"] is False
    assert cliente.get("/api/categorias/").data == []
    todos = cliente.get("/api/categorias/", {"todos": 1}).data
    assert {"id": categoria.pk, "nombre": "Muebles", "activo": False} in todos

    alta = cliente.patch(f"/api/categorias/{categoria.pk}/", {"activo": True}, format="json")
    assert alta.status_code == 200
    assert [c["nombre"] for c in cliente.get("/api/categorias/").data] == ["Muebles"]


def test_desactivar_tipo_lo_saca_selector_y_listado_de_gestion_lo_muestra(cliente, categoria, tipo):
    baja = cliente.patch(f"/api/tipos/{tipo.pk}/", {"activo": False}, format="json")

    assert baja.status_code == 200
    assert baja.data["activo"] is False
    assert cliente.get("/api/tipos/", {"categoria": categoria.pk}).data == []
    assert cliente.get("/api/tipos/", {"categoria": categoria.pk, "todos": 1}).data == [
        {"id": tipo.pk, "categoria": categoria.pk, "nombre": "Sillon 3 cuerpos", "activo": False}
    ]

    cliente.patch(f"/api/tipos/{tipo.pk}/", {"activo": True}, format="json")
    assert [t["nombre"] for t in cliente.get("/api/tipos/", {"categoria": categoria.pk}).data] == [
        "Sillon 3 cuerpos"
    ]


def test_desactivar_color_lo_saca_del_selector_y_la_gestion_lo_muestra(cliente):
    baja = cliente.patch("/api/colores/beige/", {"activo": False}, format="json")

    assert baja.status_code == 200
    assert baja.data == {"valor": "beige", "etiqueta": "Beige", "activo": False}
    assert "beige" not in [c["valor"] for c in cliente.get("/api/colores/").data]
    todos = cliente.get("/api/colores/", {"todos": 1}).data
    assert {"valor": "beige", "etiqueta": "Beige", "activo": False} in todos
    # El selector sigue exponiendo exactamente {valor, etiqueta}.
    assert all(set(fila) == {"valor", "etiqueta"} for fila in cliente.get("/api/colores/").data)

    alta = cliente.patch("/api/colores/beige/", {"activo": True}, format="json")
    assert alta.status_code == 200
    assert "beige" in [c["valor"] for c in cliente.get("/api/colores/").data]


def test_la_baja_es_logica_no_hay_delete_ni_put(cliente, categoria, tipo, producto):
    color = producto.color

    assert cliente.delete(f"/api/categorias/{categoria.pk}/").status_code == 405
    assert (
        cliente.put(
            f"/api/categorias/{categoria.pk}/", {"nombre": "X"}, format="json"
        ).status_code
        == 405
    )
    assert cliente.delete(f"/api/tipos/{tipo.pk}/").status_code == 405
    assert cliente.delete(f"/api/colores/{color.nombre}/").status_code == 405
    assert Categoria.objects.filter(pk=categoria.pk).exists()
    assert TipoProducto.objects.filter(pk=tipo.pk).exists()
    assert Color.objects.filter(pk=color.pk).exists()


def test_el_empleado_puede_gestionar_categorias_tipos_y_colores(cliente, categoria, tipo):
    assert cliente.patch(
        f"/api/categorias/{categoria.pk}/", {"nombre": "Mueble"}, format="json"
    ).status_code == 200
    assert cliente.patch(
        f"/api/tipos/{tipo.pk}/", {"nombre": "Sillon"}, format="json"
    ).status_code == 200
    assert cliente.patch(
        "/api/colores/gris/", {"etiqueta": "Gris topo"}, format="json"
    ).status_code == 200


def test_la_gestion_requiere_sesion_del_personal(categoria, tipo):
    anonimo = APIClient()

    assert anonimo.patch(
        f"/api/categorias/{categoria.pk}/", {"nombre": "Mueble"}, format="json"
    ).status_code in (401, 403)
    assert anonimo.get("/api/categorias/", {"todos": 1}).status_code in (401, 403)
    assert anonimo.patch(
        f"/api/tipos/{tipo.pk}/", {"activo": False}, format="json"
    ).status_code in (
        401,
        403,
    )
    assert anonimo.patch("/api/colores/gris/", {"activo": False}, format="json").status_code in (
        401,
        403,
    )


# --- Visibilidad de productos con algo desactivado (S3) --------------------------------


def test_buscar_oculta_productos_de_color_inactivo_sin_stock(cliente, producto):
    producto.color.activo = False
    producto.color.save()

    assert cliente.get("/api/productos/buscar/").data == []


def test_buscar_muestra_productos_de_color_inactivo_con_stock(cliente, usuario, producto):
    _con_stock(producto, usuario)
    producto.color.activo = False
    producto.color.save()

    respuesta = cliente.get("/api/productos/buscar/")

    assert [p["id_visible"] for p in respuesta.data] == [producto.id_visible]


def test_buscar_oculta_productos_de_tipo_inactivo_sin_stock_y_muestra_con_stock(
    cliente, usuario, producto
):
    producto.tipo.activo = False
    producto.tipo.save()
    assert cliente.get("/api/productos/buscar/").data == []

    _con_stock(producto, usuario)
    assert [p["id_visible"] for p in cliente.get("/api/productos/buscar/").data] == [
        producto.id_visible
    ]


def test_buscar_oculta_productos_de_categoria_inactiva_sin_stock_y_muestra_con_stock(
    cliente, usuario, producto
):
    categoria = producto.tipo.categoria
    categoria.activo = False
    categoria.save()
    assert cliente.get("/api/productos/buscar/").data == []

    _con_stock(producto, usuario)
    assert [p["id_visible"] for p in cliente.get("/api/productos/buscar/").data] == [
        producto.id_visible
    ]


def test_catalogo_publico_sigue_mostrando_stock_con_color_inactivo(cliente, usuario, producto):
    _con_stock(producto, usuario)
    producto.color.activo = False
    producto.color.save()

    respuesta = APIClient().get("/api/catalogo/")

    assert respuesta.status_code == 200
    assert [p["id_visible"] for p in respuesta.data["productos"]] == [producto.id_visible]


def test_catalogo_publico_oculta_productos_sin_stock_de_color_inactivo(producto):
    producto.color.activo = False
    producto.color.save()

    respuesta = APIClient().get("/api/catalogo/")

    assert respuesta.status_code == 200
    assert respuesta.data["productos"] == []


# --- Alta con elementos desactivados ---------------------------------------------------


def test_no_se_puede_crear_producto_con_color_inactivo(cliente, producto):
    color = Color.objects.create(nombre="oliva", etiqueta="Oliva", activo=False)

    respuesta = cliente.post(
        "/api/productos/",
        {
            "tipo": producto.tipo_id,
            "color": color.nombre,
            "alto_cm": 80,
            "ancho_cm": 90,
            "largo_cm": 180,
        },
        format="json",
    )

    assert respuesta.status_code == 400
    assert respuesta.data == {"color": ["Ese color está desactivado."]}
    assert Producto.objects.count() == 1


def test_no_se_puede_crear_producto_con_tipo_inactivo(cliente, categoria):
    tipo = TipoProducto.objects.create(categoria=categoria, nombre="Mesa", activo=False)

    respuesta = cliente.post(
        "/api/productos/",
        {
            "tipo": tipo.pk,
            "color": "gris",
            "alto_cm": 80,
            "ancho_cm": 90,
            "largo_cm": 180,
        },
        format="json",
    )

    assert respuesta.status_code == 400
    assert respuesta.data == {"tipo": ["Ese tipo está desactivado."]}
    assert Producto.objects.count() == 0


def test_no_se_puede_crear_tipo_en_una_categoria_inactiva(cliente, categoria):
    categoria.activo = False
    categoria.save()

    respuesta = cliente.post(
        "/api/tipos/", {"categoria": categoria.pk, "nombre": "Mesa"}, format="json"
    )

    assert respuesta.status_code == 400
    assert respuesta.data == {"categoria": ["La categoría está desactivada."]}
    assert TipoProducto.objects.count() == 0


def test_no_se_puede_crear_producto_con_categoria_inactiva(cliente, categoria, tipo):
    categoria.activo = False
    categoria.save()

    respuesta = cliente.post(
        "/api/productos/",
        {
            "tipo": tipo.pk,
            "color": "gris",
            "alto_cm": 80,
            "ancho_cm": 90,
            "largo_cm": 180,
        },
        format="json",
    )

    assert respuesta.status_code == 400
    assert respuesta.data == {"tipo": ["La categoría de ese tipo está desactivada."]}
    assert Producto.objects.count() == 0


def test_default_es_un_nombre_reservado_para_categorias(cliente, categoria):
    PATCH = cliente.patch(
        f"/api/categorias/{categoria.pk}/", {"nombre": "default"}, format="json"
    )
    assert PATCH.status_code == 400
    assert PATCH.data == {"nombre": ["Ese nombre está reservado."]}
    categoria.refresh_from_db()
    assert categoria.nombre == "Muebles"

    alta = cliente.post("/api/categorias/", {"nombre": "Default"}, format="json")
    assert alta.status_code == 400
    assert alta.data == {"nombre": ["Ese nombre está reservado."]}
    assert not Categoria.objects.filter(nombre__iexact="default").exists()


def test_renombrar_categoria_no_pisa_el_margen_por_defecto(cliente, categoria):
    ayer = timezone.localdate() - dt.timedelta(days=1)
    Parametro.objects.create(
        clave="margen",
        valor={"default": 0.10, "Muebles": 0.25},
        vigente_desde=ayer,
    )

    respuesta = cliente.patch(
        f"/api/categorias/{categoria.pk}/", {"nombre": "Mueble"}, format="json"
    )

    assert respuesta.status_code == 200
    assert Parametro.valor_vigente("margen", timezone.localdate()) == {
        "default": 0.10,
        "Mueble": 0.25,
    }


def test_renombrar_categoria_mueve_su_margen_aunque_la_clave_nueva_ya_exista(
    cliente, categoria
):
    ayer = timezone.localdate() - dt.timedelta(days=1)
    Parametro.objects.create(
        clave="margen",
        valor={"default": 0.10, "Muebles": 0.25, "Mueble": 0.30},
        vigente_desde=ayer,
    )

    respuesta = cliente.patch(
        f"/api/categorias/{categoria.pk}/", {"nombre": "Mueble"}, format="json"
    )

    assert respuesta.status_code == 200
    # El margen de la categoria renombrada es el que viaja: 0.25, no el 0.30 suelto.
    assert Parametro.valor_vigente("margen", timezone.localdate()) == {
        "default": 0.10,
        "Mueble": 0.25,
    }


def test_migrar_margen_a_la_clave_reservada_no_toca_parametro(categoria):
    ayer = timezone.localdate() - dt.timedelta(days=1)
    Parametro.objects.create(
        clave="margen",
        valor={"default": 0.10, "Muebles": 0.25},
        vigente_desde=ayer,
    )
    filas = Parametro.objects.count()

    Parametro.renombrar_categoria("Muebles", "default")

    assert Parametro.objects.count() == filas
    assert Parametro.valor_vigente("margen", timezone.localdate()) == {
        "default": 0.10,
        "Muebles": 0.25,
    }


def test_renombrar_una_categoria_preexistente_llamada_default_no_toca_el_margen_global(cliente):
    # La linea base permitia una categoria llamada `default`: renombrarla no debe
    # llevarse la clave global de margen ni cambiar el piso de las demas categorias.
    preexistente = Categoria.objects.create(nombre="default")
    ayer = timezone.localdate() - dt.timedelta(days=1)
    Parametro.objects.create(
        clave="margen",
        valor={"default": 0.10, "Muebles": 0.25},
        vigente_desde=ayer,
    )
    filas = Parametro.objects.count()

    respuesta = cliente.patch(
        f"/api/categorias/{preexistente.pk}/", {"nombre": "General"}, format="json"
    )

    assert respuesta.status_code == 200
    preexistente.refresh_from_db()
    assert preexistente.nombre == "General"
    assert Parametro.objects.count() == filas
    assert Parametro.valor_vigente("margen", timezone.localdate()) == {
        "default": 0.10,
        "Muebles": 0.25,
    }


def test_renombrar_categoria_bloquea_las_filas_de_margen_antes_de_leer(cliente, categoria):
    # La migracion del margen es read-modify-write: sin lock, dos renombres concurrentes
    # el mismo dia se pisan la clave migrada. La regla: bloquear las filas de Parametro
    # ANTES de leer el valor vigente.
    from unittest.mock import patch

    from django.db.models.query import QuerySet

    ayer = timezone.localdate() - dt.timedelta(days=1)
    Parametro.objects.create(
        clave="margen",
        valor={"default": 0.10, "Muebles": 0.25},
        vigente_desde=ayer,
    )
    eventos = []
    original_lock = QuerySet.select_for_update
    original_vigente = Parametro.valor_vigente

    def espia_lock(self, *args, **kwargs):
        eventos.append("lock")
        return original_lock(self, *args, **kwargs)

    def espia_vigente(clave, fecha=None):
        eventos.append("read")
        return original_vigente(clave, fecha)

    with (
        patch.object(QuerySet, "select_for_update", espia_lock),
        patch.object(Parametro, "valor_vigente", staticmethod(espia_vigente)),
    ):
        respuesta = cliente.patch(
            f"/api/categorias/{categoria.pk}/", {"nombre": "Mueble"}, format="json"
        )

    assert respuesta.status_code == 200
    assert eventos.index("lock") < eventos.index("read")
    assert Parametro.valor_vigente("margen", timezone.localdate()) == {
        "default": 0.10,
        "Mueble": 0.25,
    }
