"""Product catalog. Identity is derived, never typed: this is what prevents duplicates."""

from decimal import ROUND_HALF_UP, Decimal

from django.db import models
from django.utils import timezone


class Color(models.Model):
    nombre = models.CharField(max_length=32, unique=True)
    etiqueta = models.CharField(max_length=64)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["etiqueta"]
        verbose_name = "color"
        verbose_name_plural = "colores"

    def __str__(self):
        return self.etiqueta


class Categoria(models.Model):
    nombre = models.CharField(max_length=64, unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "categoria"
        verbose_name_plural = "categorias"

    def __str__(self):
        return self.nombre


class TipoProducto(models.Model):
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="tipos")
    nombre = models.CharField(max_length=96)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["categoria__nombre", "nombre"]
        constraints = [
            models.UniqueConstraint(fields=["categoria", "nombre"], name="tipo_unico_por_categoria")
        ]
        verbose_name = "tipo de producto"
        verbose_name_plural = "tipos de producto"

    def __str__(self):
        return f"{self.categoria.nombre} / {self.nombre}"


class Producto(models.Model):
    """One row per article type, not per physical unit: identical items share stock.

    The visible name is derived from the attributes on purpose. If it were typed,
    "Sillon gris 180" and "Sillon Gris 1.80" would become two rows, stock would split
    in two, and nobody would know the real total.
    """

    tipo = models.ForeignKey(TipoProducto, on_delete=models.PROTECT, related_name="productos")
    color = models.ForeignKey(Color, on_delete=models.PROTECT, related_name="productos")
    alto_cm = models.PositiveSmallIntegerField()
    ancho_cm = models.PositiveSmallIntegerField()
    largo_cm = models.PositiveSmallIntegerField()
    profundidad_cm = models.PositiveSmallIntegerField(null=True, blank=True)
    modelo = models.CharField(max_length=64, blank=True, default="")
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["tipo__nombre", "color__etiqueta"]
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "tipo",
                    "color",
                    "alto_cm",
                    "ancho_cm",
                    "largo_cm",
                    "profundidad_cm",
                    "modelo",
                ],
                name="producto_atributos_unicos",
            ),
            # En SQL dos NULL son distintos: sin esta variante, dos productos sin
            # profundidad podrian duplicarse y partir el stock en dos.
            models.UniqueConstraint(
                fields=["tipo", "color", "alto_cm", "ancho_cm", "largo_cm", "modelo"],
                condition=models.Q(profundidad_cm__isnull=True),
                name="producto_atributos_unicos_sin_profundidad",
            ),
        ]
        verbose_name = "producto"
        verbose_name_plural = "productos"

    def __str__(self):
        return self.nombre

    @property
    def nombre(self):
        partes = [self.tipo.nombre, self.color.etiqueta, self.medidas]
        if self.modelo.strip():
            partes.append(self.modelo.strip())
        return " - ".join(partes)

    @property
    def medidas(self):
        base = f"{self.alto_cm}x{self.ancho_cm}x{self.largo_cm}"
        if self.profundidad_cm is not None:
            return f"{base}x{self.profundidad_cm}"
        return base

    def costo_vigente(self, fecha=None):
        """Factory list cost in effect on `fecha` (default: today), or None."""
        fecha = fecha or timezone.localdate()
        return (
            self.precios_lista.filter(vigente_desde__lte=fecha)
            .order_by("-vigente_desde")
            .values_list("valor", flat=True)
            .first()
        )

    def precio_venta(self, fecha=None):
        """Cost x (1 + category margin), rounded to the nearest hundred.

        Never stored: it is computed from two versioned values so that changing the
        margin today cannot rewrite the price of yesterday's sale.
        """
        from core.models import Parametro

        costo = self.costo_vigente(fecha)
        if costo is None:
            return None

        margen = Parametro.margen_para(self.tipo.categoria.nombre, fecha)
        bruto = Decimal(costo) * (Decimal("1") + margen)
        # Decimal("1E2") has exponent 2: rounds to the nearest hundred. Decimal("100")
        # would have exponent 0 and round to the nearest unit, silently.
        return bruto.quantize(Decimal("1E2"), rounding=ROUND_HALF_UP)

    @property
    def id_visible(self):
        if self.pk is None:
            return None
        prefijo = self.tipo.categoria.nombre[:3].upper()
        return f"{prefijo}-{self.pk:04d}"


class ImagenProducto(models.Model):
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name="imagenes")
    archivo = models.ImageField(upload_to="productos/%Y/%m/")
    orden = models.PositiveSmallIntegerField(default=0)
    principal = models.BooleanField(default=False)
    subida_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-principal", "orden"]
        verbose_name = "imagen de producto"
        verbose_name_plural = "imagenes de producto"

    def __str__(self):
        return f"Imagen de {self.producto_id}"


class PrecioLista(models.Model):
    """Factory list cost for a product, with an effective date.

    Rows are append-only: a new list means a new row, never an update. Rewriting the cost
    would silently change the price of every past sale, which is exactly the problem this
    table exists to avoid.
    """

    producto = models.ForeignKey(Producto, on_delete=models.PROTECT, related_name="precios_lista")
    valor = models.DecimalField(max_digits=14, decimal_places=2)
    vigente_desde = models.DateField()
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-vigente_desde"]
        constraints = [
            models.UniqueConstraint(
                fields=["producto", "vigente_desde"], name="precio_lista_unico_por_fecha"
            )
        ]
        verbose_name = "precio de lista"
        verbose_name_plural = "precios de lista"

    def __str__(self):
        return f"{self.producto_id} ${self.valor} desde {self.vigente_desde}"
