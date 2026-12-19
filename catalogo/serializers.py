"""Serializers for the product catalog."""

from rest_framework import serializers

from .models import Categoria, Color, Producto, TipoProducto


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ["id", "nombre", "activo"]
        # Duplicados checked case-insensitively with a Spanish message; the DB
        # constraint still guards.
        extra_kwargs = {"nombre": {"validators": []}}

    def validate_nombre(self, nombre):
        # `default` es la clave del margen global en Parametro: una categoria con ese
        # nombre pisaria el piso de todas las demas al renombrarla o al buscar su margen.
        if nombre.strip().lower() == "default":
            raise serializers.ValidationError("Ese nombre está reservado.")
        existentes = Categoria.objects.filter(nombre__iexact=nombre)
        if self.instance is not None:
            existentes = existentes.exclude(pk=self.instance.pk)
        if existentes.exists():
            raise serializers.ValidationError("Ya existe una categoría con ese nombre.")
        return nombre


class TipoProductoSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoProducto
        fields = ["id", "categoria", "nombre", "activo"]
        # Duplicados checked case-insensitively with a Spanish message; the DB
        # constraint still guards.
        validators = []

    def validate(self, attrs):
        if "categoria" in attrs and not attrs["categoria"].activo:
            raise serializers.ValidationError({"categoria": ["La categoría está desactivada."]})

        categoria = attrs.get("categoria", getattr(self.instance, "categoria", None))
        nombre = attrs.get("nombre", getattr(self.instance, "nombre", None))
        if categoria is not None and nombre is not None:
            existentes = TipoProducto.objects.filter(categoria=categoria, nombre__iexact=nombre)
            if self.instance is not None:
                existentes = existentes.exclude(pk=self.instance.pk)
            if existentes.exists():
                raise serializers.ValidationError(
                    {"nombre": ["Ya existe un tipo con ese nombre en esa categoría."]}
                )
        return attrs


class ColorAltaSerializer(serializers.Serializer):
    etiqueta = serializers.CharField(max_length=64)


class ColorEdicionSerializer(serializers.Serializer):
    etiqueta = serializers.CharField(max_length=64, required=False, allow_blank=True)
    activo = serializers.BooleanField(required=False)


class ProductoSerializer(serializers.ModelSerializer):
    nombre = serializers.ReadOnlyField()
    id_visible = serializers.ReadOnlyField()
    color = serializers.SlugRelatedField(slug_field="nombre", queryset=Color.objects.all())
    profundidad_cm = serializers.IntegerField(
        required=False, allow_null=True, min_value=1, max_value=32767
    )
    precio_venta = serializers.SerializerMethodField()
    stock = serializers.SerializerMethodField()

    class Meta:
        model = Producto
        fields = [
            "id",
            "tipo",
            "color",
            "alto_cm",
            "ancho_cm",
            "largo_cm",
            "profundidad_cm",
            "modelo",
            "nombre",
            "id_visible",
            "precio_venta",
            "stock",
            "activo",
        ]
        read_only_fields = ["activo"]
        # The generated unique-together validator would answer 400 and lose the useful
        # detail. `buscar_duplicado` answers 409 with the existing product instead, so
        # the operator can add stock to it. The database constraint still guards.
        validators = []

    def validate_color(self, color):
        if not color.activo:
            raise serializers.ValidationError("Ese color está desactivado.")
        return color

    def validate_tipo(self, tipo):
        if not tipo.activo:
            raise serializers.ValidationError("Ese tipo está desactivado.")
        # Desactivar una categoria no desactiva sus tipos: el alta tiene que mirar
        # tambien la categoria para que un formulario viejo o un cliente directo no
        # cree un producto bajo una categoria retirada.
        if not tipo.categoria.activo:
            raise serializers.ValidationError("La categoría de ese tipo está desactivada.")
        return tipo

    def get_stock(self, producto):
        from inventario.stock import stock_de

        return stock_de(producto)

    def get_precio_venta(self, producto):
        precio = producto.precio_venta()
        # Decimal("11000").quantize(Decimal("1E2")) prints as "1.1E+4": format it fixed.
        return None if precio is None else f"{precio:.2f}"

    def buscar_duplicado(self):
        """Return the existing product with the same attributes, if any.

        This is the guard that stops the same article from being created twice and
        splitting its stock in two.
        """
        data = self.validated_data
        required = ("tipo", "color", "alto_cm", "ancho_cm", "largo_cm")
        if not all(field in data for field in required):
            return None
        return Producto.objects.filter(
            tipo=data["tipo"],
            color=data["color"],
            alto_cm=data["alto_cm"],
            ancho_cm=data["ancho_cm"],
            largo_cm=data["largo_cm"],
            profundidad_cm=data.get("profundidad_cm"),
            modelo=(data.get("modelo") or "").strip(),
        ).first()
