"""Shared fixtures."""

import pytest

from catalogo.models import Categoria, Color, Producto, TipoProducto
from core.models import Rol, Usuario


@pytest.fixture(autouse=True)
def sin_tls(settings):
    """Tests run over plain HTTP; production keeps the redirects on."""
    settings.SECURE_SSL_REDIRECT = False
    settings.SESSION_COOKIE_SECURE = False
    settings.CSRF_COOKIE_SECURE = False


@pytest.fixture
def usuario(db):
    """An empleado: the counter, the warehouse, receiving. Can operate, cannot manage."""
    return Usuario.objects.create_user(username="diego", password="clave-segura-1")


@pytest.fixture
def jefe(db):
    """A jefe: runs the business (prices, suppliers, accounts, counts), not users."""
    return Usuario.objects.create_user(username="jefe", password="clave-jefe-1", rol=Rol.JEFE)


@pytest.fixture
def categoria(db):
    return Categoria.objects.create(nombre="Muebles")


@pytest.fixture
def tipo(categoria):
    return TipoProducto.objects.create(categoria=categoria, nombre="Sillon 3 cuerpos")


@pytest.fixture
def producto(tipo):
    color = Color.objects.get(nombre="gris")
    return Producto.objects.create(tipo=tipo, color=color, alto_cm=85, ancho_cm=90, largo_cm=180)
