"""User management API. One rule above all: there is exactly one administrator.

Assigning the admin role to someone else never fails and never duplicates: the previous
administrator becomes a jefe in the same transaction, so the system can never be left
without an administrator or with two of them.
"""

from django.db import transaction
from rest_framework import generics, serializers

from .models import Rol, Usuario
from .permissions import EsAdministrador


class UsuarioSerializer(serializers.ModelSerializer):
    nombre = serializers.CharField(source="first_name", required=False, allow_blank=True)
    activo = serializers.BooleanField(source="is_active", required=False)
    password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = Usuario
        fields = ["id", "username", "nombre", "rol", "activo", "password"]

    def validate(self, attrs):
        if self.instance is None:
            if not attrs.get("password"):
                raise serializers.ValidationError({"password": "La contrasena es obligatoria."})
            if not attrs.get("rol"):
                raise serializers.ValidationError({"rol": "El rol es obligatorio."})
            return attrs

        nuevo_rol = attrs.get("rol", self.instance.rol)
        nuevo_activo = attrs.get("is_active", self.instance.is_active)
        if self.instance.rol == Rol.ADMIN and nuevo_rol != Rol.ADMIN:
            raise serializers.ValidationError(
                {
                    "rol": "El administrador no se baja su propio rol: transferi "
                    "la administracion a otro usuario."
                }
            )
        if self.instance.rol == Rol.ADMIN and not nuevo_activo:
            raise serializers.ValidationError(
                {"activo": "No se puede desactivar la cuenta del administrador."}
            )
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        with transaction.atomic():
            usuario = Usuario(**validated_data)
            usuario.set_password(password)
            usuario.save()
            self._transferir_administracion(usuario)
        return usuario

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        with transaction.atomic():
            for atributo, valor in validated_data.items():
                setattr(instance, atributo, valor)
            if password:
                instance.set_password(password)
            instance.save()
            self._transferir_administracion(instance)
        return instance

    @staticmethod
    def _transferir_administracion(usuario):
        """A new admin means the old one becomes a jefe: never two, never none."""
        if usuario.rol == Rol.ADMIN:
            Usuario.objects.exclude(pk=usuario.pk).filter(rol=Rol.ADMIN).update(rol=Rol.JEFE)


class UsuarioListCreateView(generics.ListCreateAPIView):
    permission_classes = [EsAdministrador]
    serializer_class = UsuarioSerializer
    queryset = Usuario.objects.order_by("username")


class UsuarioDetalleView(generics.RetrieveUpdateAPIView):
    permission_classes = [EsAdministrador]
    serializer_class = UsuarioSerializer
    queryset = Usuario.objects.all()
    http_method_names = ["get", "patch", "head", "options"]
