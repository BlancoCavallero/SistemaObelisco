"""Users and versioned business parameters."""

from django.contrib.auth.models import AbstractUser
from django.db import models, transaction
from django.utils import timezone


class Rol(models.TextChoices):
    ADMIN = "admin", "Administracion"
    JEFE = "jefe", "Jefatura"
    EMPLEADO = "empleado", "Empleado"


class Usuario(AbstractUser):
    """One user per employee. Never deleted: deactivation keeps history intact.

    There is exactly one active administrator: the account that can manage users.
    Jefes run the business (everything but user management); empleados load stock,
    sell and review stock.
    """

    rol = models.CharField(max_length=16, choices=Rol.choices, default=Rol.EMPLEADO)

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def __str__(self):
        return self.get_full_name() or self.username

    def puede_administrar(self):
        return self.rol == Rol.ADMIN

    def puede_gestionar_usuarios(self):
        """Only the administrator creates, edits and deactivates accounts."""
        return self.rol == Rol.ADMIN

    def puede_gestionar_negocio(self):
        """Prices, suppliers, customer accounts, counts and parameters: admin and jefe."""
        return self.rol in (Rol.ADMIN, Rol.JEFE)

    def puede_operar(self):
        """Load articles, sell and review stock: every staff role."""
        return self.rol in (Rol.ADMIN, Rol.JEFE, Rol.EMPLEADO)


class Parametro(models.Model):
    """A business parameter with an effective date.

    Rows are never updated in place: changing the margin today must not rewrite the
    margin of last month's sales. To change a value, add a new row with a later
    `vigente_desde`.
    """

    clave = models.CharField(max_length=64)
    valor = models.JSONField()
    vigente_desde = models.DateField()
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-vigente_desde"]
        constraints = [
            models.UniqueConstraint(
                fields=["clave", "vigente_desde"], name="parametro_clave_vigencia_unica"
            )
        ]
        verbose_name = "parametro"
        verbose_name_plural = "parametros"

    def __str__(self):
        return f"{self.clave} desde {self.vigente_desde}"

    MARGEN_POR_DEFECTO = 0.10

    @classmethod
    def margen_para(cls, categoria, fecha=None):
        """Margin for a category, falling back to the default column of the same row.

        One row holds both the default and the per-category overrides, so a single
        effective date drives the whole pricing rule.
        """
        from decimal import Decimal

        vigente = cls.valor_vigente("margen", fecha) or {}
        return Decimal(str(vigente.get(categoria, vigente.get("default", cls.MARGEN_POR_DEFECTO))))

    @classmethod
    def renombrar_categoria(cls, viejo, nuevo):
        """Carry a per-category margin override to the category's new name.

        Renaming a category today must not rewrite yesterday's margin, so a new row is
        added for today (or today's row updated) with the renamed key. Without an
        override for `viejo` there is nothing to migrate.
        """
        # `default` es la clave del piso global, no la de una categoria: ni renombrar a
        # ese nombre ni renombrar una categoria preexistente que se llamaba asi pueden
        # tocar el diccionario (la validacion ya rechaza el nombre nuevo).
        if viejo == nuevo or viejo == "default" or nuevo == "default":
            return
        with transaction.atomic():
            # Bloquea las filas de margen ANTES de leer: dos renombres concurrentes el
            # mismo dia tienen que sumarse y no pisarse con un snapshot viejo.
            list(cls.objects.select_for_update().filter(clave="margen"))
            vigente = cls.valor_vigente("margen")
            if not isinstance(vigente, dict) or viejo not in vigente:
                return
            # La clave vieja se descarta siempre y la nueva recibe el valor de la
            # categoria renombrada: su margen no cambia porque el nombre cambie.
            actualizado = {
                clave: valor for clave, valor in vigente.items() if clave != viejo
            }
            actualizado[nuevo] = vigente[viejo]
            cls.objects.update_or_create(
                clave="margen",
                vigente_desde=timezone.localdate(),
                defaults={"valor": actualizado},
            )

    @classmethod
    def valor_vigente(cls, clave, fecha=None):
        """Return the value in effect on `fecha` (default: today), or None."""
        fecha = fecha or timezone.localdate()
        return (
            cls.objects.filter(clave=clave, vigente_desde__lte=fecha)
            .order_by("-vigente_desde")
            .values_list("valor", flat=True)
            .first()
        )
