"""Role enforcement on the API: the counter operates, the jefe manages the business."""

import pytest
from rest_framework.test import APIClient

from catalogo.models import Categoria, Producto, TipoProducto
from core.models import Usuario
from inventario.models import Almacen, Movimiento, Posicion
from proveedores.models import Proveedor
from ventas.models import Cliente, Venta


def _cliente(usuario):
    api = APIClient()
    api.force_authenticate(user=usuario)
    return api


def _foto():
    """Everything a rejected write could have touched: must stay exactly the same."""
    return (
        Usuario.objects.count(),
        Producto.objects.count(),
        Movimiento.objects.count(),
        Venta.objects.count(),
        Cliente.objects.count(),
        Proveedor.objects.count(),
        Almacen.objects.count(),
        Posicion.objects.count(),
        Categoria.objects.count(),
        TipoProducto.objects.count(),
    )


# Todo lo que es negocio: precios, proveedores, conteo, cuentas corrientes, entregas
# y el diseno del deposito. El empleado no entra por ninguna de estas puertas.
RUTAS_DE_NEGOCIO = [
    ("get", "/api/precios/faltantes/"),
    ("post", "/api/precios/"),
    ("get", "/api/proveedores/"),
    ("post", "/api/proveedores/"),
    ("get", "/api/proveedores/canales/"),
    ("get", "/api/conteo/"),
    ("post", "/api/conteo/"),
    ("get", "/api/clientes/morosos/"),
    ("post", "/api/clientes/"),
    ("get", "/api/clientes/1/cuenta/"),
    ("post", "/api/clientes/1/cuenta/pagos/"),
    ("get", "/api/ventas/pendientes/"),
    ("post", "/api/ventas/1/entregar/"),
    ("get", "/api/productos/1/precios/"),
    ("post", "/api/almacenes/"),
    ("post", "/api/sectores/"),
    ("post", "/api/posiciones/"),
]


@pytest.mark.parametrize("metodo,ruta", RUTAS_DE_NEGOCIO)
def test_el_empleado_queda_afuera_de_las_rutas_de_negocio(usuario, metodo, ruta, db):
    antes = _foto()

    respuesta = getattr(_cliente(usuario), metodo)(ruta, {}, format="json")

    assert respuesta.status_code == 403
    assert _foto() == antes


@pytest.mark.parametrize("metodo,ruta", RUTAS_DE_NEGOCIO)
def test_el_jefe_entra_a_las_rutas_de_negocio(jefe, producto, metodo, ruta, db):
    """El jefe no recibe 403 en ninguna: el rechazo, si lo hay, es de otro tipo."""
    # El producto existe pero su pk no es 1 (Postgres no reinicia la secuencia entre
    # tests): la ruta del historial de costos va con el pk real.
    ruta = ruta.replace("/productos/1/", f"/productos/{producto.pk}/")

    respuesta = getattr(_cliente(jefe), metodo)(ruta, {}, format="json")

    assert respuesta.status_code != 403


def test_el_jefe_lee_el_historial_de_costos_de_un_producto(jefe, producto, db):
    respuesta = _cliente(jefe).get(f"/api/productos/{producto.pk}/precios/")

    assert respuesta.status_code == 200
    assert respuesta.data == []


def test_el_historial_de_costos_de_un_producto_inexistente_da_404(jefe, db):
    respuesta = _cliente(jefe).get("/api/productos/999999/precios/")

    assert respuesta.status_code == 404


# Lo que el empleado necesita para trabajar: catalogo, stock, venta y recepcion.
RUTAS_QUE_EL_EMPLEADO_USA = [
    ("get", "/api/categorias/"),
    ("get", "/api/tipos/"),
    ("get", "/api/colores/"),
    ("get", "/api/productos/"),
    ("get", "/api/productos/buscar/"),
    ("get", "/api/stock/"),
    ("get", "/api/stock/ubicaciones/"),
    ("get", "/api/movimientos/"),
    ("get", "/api/almacenes/"),
    ("get", "/api/sectores/"),
    ("get", "/api/posiciones/"),
    ("get", "/api/clientes/"),
    ("get", "/api/ventas/"),
]


@pytest.mark.parametrize("metodo,ruta", RUTAS_QUE_EL_EMPLEADO_USA)
def test_el_empleado_usa_el_catalogo_el_stock_y_la_venta(usuario, producto, metodo, ruta, db):
    respuesta = getattr(_cliente(usuario), metodo)(ruta)

    assert respuesta.status_code == 200


def test_el_empleado_crea_categoria_y_tipo_al_recibir(usuario, db):
    """Recepcion carga lo que llega; si el color o la categoria no existen, los crea."""
    api = _cliente(usuario)

    color = api.post("/api/categorias/", {"nombre": "Blanqueria"}, format="json")
    tipo = api.post(
        "/api/tipos/", {"categoria": color.data["id"], "nombre": "Toallon"}, format="json"
    )

    assert color.status_code == 201
    assert tipo.status_code == 201


def test_sin_sesion_no_se_entra_a_ninguna_ruta_de_negocio(db):
    for metodo, ruta in RUTAS_DE_NEGOCIO:
        respuesta = getattr(APIClient(), metodo)(ruta, {}, format="json")
        assert respuesta.status_code in (401, 403), (metodo, ruta, respuesta.status_code)


def test_el_jefe_no_gestiona_usuarios(jefe, db):
    respuesta = _cliente(jefe).get("/api/usuarios/")
    assert respuesta.status_code == 403
