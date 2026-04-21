from django.db import models

from .managers import OrganizacionScopedManager


class OrganizacionScopedModel(models.Model):
    """
    Abstracto base obligatorio para todo modelo que contenga datos de negocio.
    Garantiza el aislamiento multi-tenant lógico: ninguna query debe cruzar
    datos entre organizaciones.

    Uso: heredar de este modelo en lugar de models.Model.
    El manager `objects` ya filtra por organización vía `for_organizacion()`.
    """

    organizacion = models.ForeignKey(
        "core.Organizacion",
        on_delete=models.PROTECT,
        verbose_name="organización",
        # related_name dinámico para evitar colisiones entre apps
        related_name="%(app_label)s_%(class)s_set",
    )

    objects = OrganizacionScopedManager()

    class Meta:
        abstract = True
