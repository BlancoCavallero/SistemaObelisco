"""Role-based permissions. The role helpers on Usuario are the single source of truth."""

from rest_framework.permissions import BasePermission


class EsAdministrador(BasePermission):
    """Only the administrator manages users."""

    message = "Solo el administrador gestiona usuarios."

    def has_permission(self, request, view):
        usuario = request.user
        return bool(usuario and usuario.is_authenticated and usuario.puede_gestionar_usuarios())


class GestionaNegocio(BasePermission):
    """Prices, suppliers, customer accounts and counts: administrator and jefe."""

    message = "Necesitas ser administrador o jefe."

    def has_permission(self, request, view):
        usuario = request.user
        return bool(usuario and usuario.is_authenticated and usuario.puede_gestionar_negocio())
