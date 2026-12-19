"""Supplier endpoints."""

from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import GestionaNegocio

from .models import CanalContacto, Proveedor
from .serializers import ProveedorSerializer


class ProveedorViewSet(viewsets.ModelViewSet):
    permission_classes = [GestionaNegocio]
    queryset = Proveedor.objects.filter(activo=True)
    serializer_class = ProveedorSerializer
    pagination_class = None


class CanalesView(APIView):
    """The closed list of contact channels, so the front never duplicates it."""

    permission_classes = [GestionaNegocio]

    def get(self, _request):
        return Response(
            [{"valor": valor, "etiqueta": etiqueta} for valor, etiqueta in CanalContacto.choices]
        )
