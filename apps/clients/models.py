from django.db import models

from apps.common.models import OrganizacionScopedModel

from .managers import ClienteManager


class Genero(models.TextChoices):
    MASCULINO = "M", "Masculino"
    FEMENINO = "F", "Femenino"
    OTRO = "OTRO", "Otro"
    NO_ESPECIFICADO = "NS", "No especificado"


class Cliente(OrganizacionScopedModel):
    nombre = models.CharField("nombre", max_length=100)
    apellidos = models.CharField("apellidos", max_length=100)
    telefono = models.CharField("teléfono", max_length=20, blank=True)
    email = models.EmailField("email", blank=True)
    fecha_nacimiento = models.DateField("fecha de nacimiento", null=True, blank=True)
    genero = models.CharField(
        "género",
        max_length=10,
        choices=Genero.choices,
        default=Genero.NO_ESPECIFICADO,
    )
    direccion = models.TextField("dirección", blank=True)
    sucursal_origen = models.ForeignKey(
        "core.Sucursal",
        on_delete=models.PROTECT,
        verbose_name="sucursal de origen",
        related_name="clientes",
    )
    activo = models.BooleanField("activo", default=True)
    notas = models.TextField("notas", blank=True)
    # Cada vertical (dental, veterinaria…) puede guardar campos propios
    # sin tocar este modelo: app dental lo usa para datos clínicos extra.
    datos_extra = models.JSONField("datos extra", default=dict, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    objects = ClienteManager()

    class Meta:
        verbose_name = "cliente"
        verbose_name_plural = "clientes"
        ordering = ["apellidos", "nombre"]

    def __str__(self):
        return f"{self.apellidos}, {self.nombre}"

    @property
    def nombre_completo(self):
        return f"{self.nombre} {self.apellidos}"
