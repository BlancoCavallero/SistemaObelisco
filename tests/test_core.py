"""Versioned parameters and users that are deactivated, never deleted."""

import datetime as dt

from core.models import Parametro, Rol, Usuario


def test_roles_primarios_admin_jefe_y_empleado(db):
    admin = Usuario.objects.create_user(username="admin1", rol=Rol.ADMIN)
    jefe = Usuario.objects.create_user(username="jefe1", rol=Rol.JEFE)
    empleado = Usuario.objects.create_user(username="empleado1", rol=Rol.EMPLEADO)

    assert admin.rol == "admin"
    assert jefe.rol == "jefe"
    assert empleado.rol == "empleado"


def test_solo_el_administrador_administra_y_gestiona_usuarios(db):
    admin = Usuario.objects.create_user(username="admin1", rol=Rol.ADMIN)
    jefe = Usuario.objects.create_user(username="jefe1", rol=Rol.JEFE)
    empleado = Usuario.objects.create_user(username="empleado1", rol=Rol.EMPLEADO)

    assert admin.puede_administrar() is True
    assert jefe.puede_administrar() is False
    assert empleado.puede_administrar() is False

    assert admin.puede_gestionar_usuarios() is True
    assert jefe.puede_gestionar_usuarios() is False
    assert empleado.puede_gestionar_usuarios() is False


def test_gestion_del_negocio_es_admin_y_jefe_nunca_empleado(db):
    admin = Usuario.objects.create_user(username="admin1", rol=Rol.ADMIN)
    jefe = Usuario.objects.create_user(username="jefe1", rol=Rol.JEFE)
    empleado = Usuario.objects.create_user(username="empleado1", rol=Rol.EMPLEADO)

    assert admin.puede_gestionar_negocio() is True
    assert jefe.puede_gestionar_negocio() is True
    assert empleado.puede_gestionar_negocio() is False


def test_los_tres_roles_operan_cargan_venden_y_consultan_stock(db):
    admin = Usuario.objects.create_user(username="admin1", rol=Rol.ADMIN)
    jefe = Usuario.objects.create_user(username="jefe1", rol=Rol.JEFE)
    empleado = Usuario.objects.create_user(username="empleado1", rol=Rol.EMPLEADO)

    assert admin.puede_operar() is True
    assert jefe.puede_operar() is True
    assert empleado.puede_operar() is True


def test_parametro_vigente_usa_la_ultima_fecha(db):
    Parametro.objects.create(
        clave="margen", valor={"porcentaje": 10}, vigente_desde=dt.date(2025, 1, 1)
    )
    Parametro.objects.create(
        clave="margen", valor={"porcentaje": 15}, vigente_desde=dt.date(2026, 1, 1)
    )

    assert Parametro.valor_vigente("margen", dt.date(2025, 6, 1)) == {"porcentaje": 10}
    assert Parametro.valor_vigente("margen", dt.date(2026, 6, 1)) == {"porcentaje": 15}
    assert Parametro.valor_vigente("inexistente", dt.date(2026, 6, 1)) is None


def test_usuario_se_desactiva_y_conserva_sus_movimientos(producto, usuario):
    from inventario.models import Movimiento, TipoMovimiento

    Movimiento.objects.create(
        producto=producto, usuario=usuario, cantidad=2, tipo=TipoMovimiento.ENTRADA_COMPRA
    )
    usuario.is_active = False
    usuario.save()

    usuario.refresh_from_db()
    assert usuario.is_active is False
    assert usuario.movimientos.count() == 1
