"""Catalog endpoints: search first, create second."""

from django.db import transaction
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from rest_framework import generics, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import Parametro
from core.permissions import Opera

from .models import Categoria, Color, Producto, TipoProducto
from .serializers import (
    CategoriaSerializer,
    ColorAltaSerializer,
    ColorEdicionSerializer,
    ProductoSerializer,
    TipoProductoSerializer,
)


class ProductoBuscarView(generics.ListAPIView):
    """Find candidates before creating anything."""

    permission_classes = [Opera]
    serializer_class = ProductoSerializer

    def get_queryset(self):
        queryset = (
            Producto.objects.select_related("tipo__categoria", "color")
            .filter(activo=True)
            .annotate(stock_total=Sum("movimientos__cantidad"))
            # A deactivated color, type or category hides the product only when there
            # is no stock left: with stock it is still visible and sellable.
            .filter(
                Q(color__activo=True, tipo__activo=True, tipo__categoria__activo=True)
                | Q(stock_total__gt=0)
            )
        )
        params = self.request.query_params

        exactos = (
            ("tipo", "tipo_id"),
            ("color", "color__nombre"),
            ("alto_cm", "alto_cm"),
            ("ancho_cm", "ancho_cm"),
            ("largo_cm", "largo_cm"),
            ("profundidad_cm", "profundidad_cm"),
        )
        for param, field in exactos:
            value = params.get(param)
            if value:
                queryset = queryset.filter(**{field: value})

        if params.get("categoria"):
            queryset = queryset.filter(tipo__categoria__nombre__iexact=params["categoria"])

        term = params.get("q")
        if term:
            queryset = queryset.filter(
                Q(tipo__nombre__icontains=term)
                | Q(color__nombre__icontains=term)
                | Q(color__etiqueta__icontains=term)
                | Q(modelo__icontains=term)
            )

        return queryset.order_by("tipo__nombre", "color__etiqueta", "alto_cm")


class ProductoListCreateView(generics.ListCreateAPIView):
    """Create a product, or refuse and point at the existing one."""

    permission_classes = [Opera]
    queryset = Producto.objects.select_related("tipo__categoria", "color")
    serializer_class = ProductoSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        existente = serializer.buscar_duplicado()
        if existente is not None:
            return Response(
                {
                    "detail": "Ese producto ya existe. Suma cantidad en lugar de crear otro.",
                    "producto_existente": ProductoSerializer(existente).data,
                },
                status=status.HTTP_409_CONFLICT,
            )

        self.perform_create(serializer)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CategoriaViewSet(viewsets.ModelViewSet):
    """Categories grow as the business adds lines: they are data, not code."""

    permission_classes = [Opera]
    serializer_class = CategoriaSerializer
    pagination_class = None

    def get_queryset(self):
        queryset = Categoria.objects.all()
        if self.action == "list" and not self.request.query_params.get("todos"):
            queryset = queryset.filter(activo=True)
        return queryset

    def perform_update(self, serializer):
        viejo = serializer.instance.nombre
        with transaction.atomic():
            categoria = serializer.save()
            if viejo != categoria.nombre:
                Parametro.renombrar_categoria(viejo, categoria.nombre)


class TipoProductoViewSet(viewsets.ModelViewSet):
    permission_classes = [Opera]
    serializer_class = TipoProductoSerializer
    pagination_class = None

    def get_queryset(self):
        queryset = TipoProducto.objects.select_related("categoria").all()
        params = self.request.query_params
        if self.action == "list" and not params.get("todos"):
            queryset = queryset.filter(activo=True)
        categoria = params.get("categoria")
        if categoria:
            queryset = queryset.filter(categoria_id=categoria)
        return queryset


class ColoresView(APIView):
    """Colors are data: seeded at install and grown from Recepcion without duplicates."""

    permission_classes = [Opera]

    def get(self, request):
        if request.query_params.get("todos"):
            colores = Color.objects.all()
            return Response(
                [
                    {"valor": c.nombre, "etiqueta": c.etiqueta, "activo": c.activo}
                    for c in colores
                ]
            )
        colores = Color.objects.filter(activo=True)
        return Response(
            [{"valor": color.nombre, "etiqueta": color.etiqueta} for color in colores]
        )

    def post(self, request):
        serializer = ColorAltaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        etiqueta = serializer.validated_data["etiqueta"]
        nombre = slugify(etiqueta)
        if not nombre:
            return Response(
                {"etiqueta": ["La etiqueta no es valida."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if Color.objects.filter(nombre=nombre).exists():
            return Response(
                {"detail": "Ya existe un color con ese nombre."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        color = Color.objects.create(nombre=nombre, etiqueta=etiqueta)
        return Response(
            {"valor": color.nombre, "etiqueta": color.etiqueta},
            status=status.HTTP_201_CREATED,
        )


class ColorDetalleView(APIView):
    """Rename or activate/deactivate a color. Baja is logical: there is no DELETE."""

    permission_classes = [Opera]

    def patch(self, request, nombre):
        color = get_object_or_404(Color, nombre=nombre)
        serializer = ColorEdicionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if "etiqueta" in data:
            etiqueta = data["etiqueta"]
            nuevo = slugify(etiqueta)
            if not nuevo:
                return Response(
                    {"etiqueta": ["La etiqueta no es valida."]},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            duplicado = (
                Color.objects.exclude(pk=color.pk)
                .filter(Q(nombre=nuevo) | Q(etiqueta__iexact=etiqueta))
                .exists()
            )
            if duplicado:
                return Response(
                    {"detail": "Ya existe un color con ese nombre."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            color.nombre = nuevo
            color.etiqueta = etiqueta

        if "activo" in data:
            color.activo = data["activo"]

        color.save()
        return Response(
            {"valor": color.nombre, "etiqueta": color.etiqueta, "activo": color.activo}
        )


class ProductoDetalleView(generics.RetrieveAPIView):
    """One product, for the staff sheet.

    Fetching the whole list to show one article works with ten products and stops
    working with five hundred, so the detail has its own route.
    """

    serializer_class = ProductoSerializer
    permission_classes = [Opera]
    queryset = Producto.objects.select_related("tipo__categoria", "color")
