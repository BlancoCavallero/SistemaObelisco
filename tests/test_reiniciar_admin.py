"""Reiniciar el administrador: uno solo, activo, con la clave recibida y sin imprimirla."""

from io import StringIO

import pytest
from django.contrib.auth import authenticate
from django.core.management import call_command
from django.core.management.base import CommandError

from core.models import Rol, Usuario

CLAVE = "clave-nueva-larga-1"


def _correr(monkeypatch, **kwargs):
    monkeypatch.setenv("ADMIN_CLAVE", CLAVE)
    salida = StringIO()
    call_command("reiniciar_admin", stdout=salida, **kwargs)
    return salida.getvalue()


def test_crea_el_administrador_si_no_existe(db, monkeypatch):
    salida = _correr(monkeypatch, usuario="admin")

    admin = Usuario.objects.get(username="admin")
    assert admin.rol == Rol.ADMIN
    assert admin.is_active is True
    assert admin.is_superuser is True
    assert admin.check_password(CLAVE)
    assert "Administrador creado: admin" in salida
    assert CLAVE not in salida


def test_reinicia_la_clave_del_administrador_existente(db, monkeypatch):
    admin = Usuario.objects.create_superuser(username="fede", password="vieja-clave-1")
    admin.rol = Rol.ADMIN
    admin.save()

    salida = _correr(monkeypatch, usuario="fede")

    admin.refresh_from_db()
    assert admin.check_password(CLAVE)
    assert authenticate(username="fede", password=CLAVE) is not None
    assert authenticate(username="fede", password="vieja-clave-1") is None
    assert "Administrador reiniciado: fede" in salida
    assert CLAVE not in salida


def test_deja_un_solo_administrador(db, monkeypatch):
    viejo = Usuario.objects.create_superuser(username="otro", password="clave-otro-1")
    viejo.rol = Rol.ADMIN
    viejo.save()

    salida = _correr(monkeypatch, usuario="admin")

    assert Usuario.objects.filter(rol=Rol.ADMIN).count() == 1
    viejo.refresh_from_db()
    assert viejo.rol == Rol.JEFE
    # No alcanza con el rol: el administrador anterior no puede conservar el admin de Django.
    assert viejo.is_superuser is False
    assert viejo.is_staff is False
    assert "Pasaron a jefatura" in salida


def test_no_toca_a_un_jefe_que_nunca_fue_administrador(db, monkeypatch):
    jefe = Usuario.objects.create_user(username="juan", password="clave-juan-1", rol=Rol.JEFE)

    _correr(monkeypatch, usuario="admin")

    jefe.refresh_from_db()
    assert jefe.rol == Rol.JEFE
    assert jefe.is_active is True


def test_reactiva_un_administrador_desactivado(db, monkeypatch):
    admin = Usuario.objects.create_user(username="admin", password="vieja-1", rol=Rol.ADMIN)
    admin.is_active = False
    admin.save()

    _correr(monkeypatch, usuario="admin")

    admin.refresh_from_db()
    assert admin.is_active is True


@pytest.mark.parametrize("clave", ["", "corta"])
def test_rechaza_una_clave_corta_sin_tocar_nada(db, monkeypatch, clave):
    Usuario.objects.create_user(username="admin", password="vieja-clave-1", rol=Rol.ADMIN)
    monkeypatch.setenv("ADMIN_CLAVE", clave)

    with pytest.raises(CommandError):
        call_command("reiniciar_admin", stdout=StringIO())

    admin = Usuario.objects.get(username="admin")
    assert admin.check_password("vieja-clave-1")
    assert admin.rol == Rol.ADMIN


def test_toma_el_usuario_de_la_variable_de_entorno(db, monkeypatch):
    monkeypatch.setenv("DJANGO_SUPERUSER_USERNAME", "fede")

    _correr(monkeypatch)

    assert Usuario.objects.filter(username="fede", rol=Rol.ADMIN).exists()


def test_estado_usuarios_cuenta_sin_listar_nombres(db):
    Usuario.objects.create_user(username="diego", password="clave-segura-1")
    Usuario.objects.create_user(username="fede", password="clave-segura-1", rol=Rol.ADMIN)
    salida = StringIO()

    call_command("estado_usuarios", stdout=salida)

    texto = salida.getvalue()
    assert "Usuarios: 2 (activos: 2)" in texto
    assert "Administradores activos: 1" in texto
    assert "diego" not in texto
    assert "fede" not in texto


def test_sin_usuario_reinicia_al_administrador_que_ya_existe(db, monkeypatch):
    viejo = Usuario.objects.create_superuser(username="fede", password="vieja-clave-1")
    viejo.rol = Rol.ADMIN
    viejo.save()

    salida = _correr(monkeypatch)

    viejo.refresh_from_db()
    assert viejo.check_password(CLAVE)
    assert Usuario.objects.filter(rol=Rol.ADMIN).count() == 1
    assert not Usuario.objects.filter(username="admin").exists()
    assert "Administrador reiniciado: fede" in salida
