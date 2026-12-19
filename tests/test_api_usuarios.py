"""User management API: only the administrator, and there is exactly one of them."""

import pytest
from rest_framework.test import APIClient

from core.models import Rol, Usuario


@pytest.fixture
def admin(db):
    return Usuario.objects.create_user(username="admin", password="admin-clave-1", rol=Rol.ADMIN)


@pytest.fixture
def jefe(db):
    return Usuario.objects.create_user(username="juan", password="jefe-clave-1", rol=Rol.JEFE)


@pytest.fixture
def cliente_admin(admin):
    client = APIClient()
    client.force_authenticate(user=admin)
    return client


def test_usuarios_requiere_sesion():
    assert APIClient().get("/api/usuarios/").status_code in (401, 403)


def test_empleado_no_lista_usuarios(usuario):
    client = APIClient()
    client.force_authenticate(user=usuario)

    assert client.get("/api/usuarios/").status_code == 403
    assert client.post("/api/usuarios/", {}, format="json").status_code == 403


def test_jefe_no_gestiona_usuarios(jefe):
    client = APIClient()
    client.force_authenticate(user=jefe)

    assert client.get("/api/usuarios/").status_code == 403
    assert client.post("/api/usuarios/", {}, format="json").status_code == 403


def test_admin_lista_usuarios_sin_contrasenas(cliente_admin, usuario, jefe):
    respuesta = cliente_admin.get("/api/usuarios/")

    assert respuesta.status_code == 200
    nombres = {fila["username"] for fila in respuesta.data}
    assert nombres == {"admin", "diego", "juan"}
    for fila in respuesta.data:
        assert "password" not in fila
        assert set(fila) == {"id", "username", "nombre", "rol", "activo"}


def test_admin_crea_empleado_que_puede_entrar(cliente_admin):
    respuesta = cliente_admin.post(
        "/api/usuarios/",
        {
            "username": "maria",
            "password": "maria-clave-1",
            "nombre": "Maria Perez",
            "rol": "empleado",
        },
        format="json",
    )

    assert respuesta.status_code == 201
    assert respuesta.data["rol"] == "empleado"
    assert respuesta.data["nombre"] == "Maria Perez"
    assert respuesta.data["activo"] is True

    maria = Usuario.objects.get(username="maria")
    assert maria.check_password("maria-clave-1")

    client = APIClient()
    login = client.post(
        "/api/auth/login/", {"username": "maria", "password": "maria-clave-1"}, format="json"
    )
    assert login.status_code == 200


def test_crear_usuario_exige_username_password_y_rol_valido(cliente_admin):
    assert cliente_admin.post("/api/usuarios/", {}, format="json").status_code == 400
    assert (
        cliente_admin.post(
            "/api/usuarios/",
            {"username": "x", "password": "y", "rol": "gerente"},
            format="json",
        ).status_code
        == 400
    )


def test_username_duplicado_devuelve_400(cliente_admin, usuario):
    respuesta = cliente_admin.post(
        "/api/usuarios/",
        {"username": "diego", "password": "otra-clave-1", "rol": "empleado"},
        format="json",
    )
    assert respuesta.status_code == 400


def test_crear_un_segundo_admin_transfiere_la_administracion(cliente_admin, admin):
    respuesta = cliente_admin.post(
        "/api/usuarios/",
        {"username": "nuevo", "password": "nueva-clave-1", "rol": "admin"},
        format="json",
    )

    assert respuesta.status_code == 201
    admin.refresh_from_db()
    nuevo = Usuario.objects.get(username="nuevo")
    assert nuevo.rol == Rol.ADMIN
    assert admin.rol == Rol.JEFE
    assert Usuario.objects.filter(rol=Rol.ADMIN).count() == 1


def test_editar_rol_a_admin_transfiere_la_administracion(cliente_admin, admin, usuario):
    respuesta = cliente_admin.patch(f"/api/usuarios/{usuario.pk}/", {"rol": "admin"}, format="json")

    assert respuesta.status_code == 200
    usuario.refresh_from_db()
    admin.refresh_from_db()
    assert usuario.rol == Rol.ADMIN
    assert admin.rol == Rol.JEFE


def test_no_se_puede_desactivar_la_cuenta_de_administrador(cliente_admin, admin):
    respuesta = cliente_admin.patch(f"/api/usuarios/{admin.pk}/", {"activo": False}, format="json")

    assert respuesta.status_code == 400
    admin.refresh_from_db()
    assert admin.is_active is True


def test_el_admin_no_se_baja_su_propio_rol(cliente_admin, admin):
    respuesta = cliente_admin.patch(f"/api/usuarios/{admin.pk}/", {"rol": "jefe"}, format="json")

    assert respuesta.status_code == 400
    admin.refresh_from_db()
    assert admin.rol == Rol.ADMIN


def test_admin_desactiva_empleado_y_no_puede_entrar(cliente_admin, usuario):
    respuesta = cliente_admin.patch(
        f"/api/usuarios/{usuario.pk}/", {"activo": False}, format="json"
    )

    assert respuesta.status_code == 200
    assert respuesta.data["activo"] is False

    login = APIClient().post(
        "/api/auth/login/", {"username": "diego", "password": "clave-segura-1"}, format="json"
    )
    assert login.status_code == 400


def test_admin_resetea_contrasena_y_la_vieja_muere(cliente_admin, usuario):
    respuesta = cliente_admin.patch(
        f"/api/usuarios/{usuario.pk}/", {"password": "nueva-clave-2"}, format="json"
    )

    assert respuesta.status_code == 200

    client = APIClient()
    assert (
        client.post(
            "/api/auth/login/", {"username": "diego", "password": "clave-segura-1"}, format="json"
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/auth/login/", {"username": "diego", "password": "nueva-clave-2"}, format="json"
        ).status_code
        == 200
    )


def test_admin_edita_nombre(cliente_admin, usuario):
    respuesta = cliente_admin.patch(
        f"/api/usuarios/{usuario.pk}/", {"nombre": "Diego Lopez"}, format="json"
    )

    assert respuesta.status_code == 200
    assert respuesta.data["nombre"] == "Diego Lopez"


def test_empleado_no_edita_usuarios(usuario, jefe):
    client = APIClient()
    client.force_authenticate(user=usuario)

    respuesta = client.patch(
        f"/api/usuarios/{jefe.pk}/", {"rol": "empleado"}, format="json"
    )
    assert respuesta.status_code == 403
