from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone as dj_tz

from apps.common.models import OrganizacionScopedModel

from .managers import CitaManager

# Estados que bloquean la agenda del profesional para validar traslapes
ESTADOS_ACTIVOS = {"PROGRAMADA", "CONFIRMADA", "EN_CURSO"}


class EstadoCita(models.TextChoices):
    PROGRAMADA = "PROGRAMADA", "Programada"
    CONFIRMADA = "CONFIRMADA", "Confirmada"
    EN_CURSO = "EN_CURSO", "En curso"
    COMPLETADA = "COMPLETADA", "Completada"
    CANCELADA = "CANCELADA", "Cancelada"
    NO_ASISTIO = "NO_ASISTIO", "No asistió"


class Profesional(models.Model):
    usuario = models.OneToOneField(
        "accounts.Usuario",
        on_delete=models.CASCADE,
        verbose_name="usuario",
        related_name="profesional",
    )
    especialidad = models.CharField("especialidad", max_length=100, blank=True)
    sucursales = models.ManyToManyField(
        "core.Sucursal",
        verbose_name="sucursales donde atiende",
        related_name="profesionales",
        blank=True,
    )
    activo = models.BooleanField("activo", default=True)

    class Meta:
        verbose_name = "profesional"
        verbose_name_plural = "profesionales"
        ordering = ["usuario__last_name", "usuario__first_name"]

    def __str__(self):
        nombre = self.usuario.get_full_name() or self.usuario.username
        if self.especialidad:
            return f"{nombre} ({self.especialidad})"
        return nombre


class Cita(OrganizacionScopedModel):
    cliente = models.ForeignKey(
        "clients.Cliente",
        on_delete=models.PROTECT,
        verbose_name="cliente",
        related_name="citas",
    )
    profesional = models.ForeignKey(
        Profesional,
        on_delete=models.PROTECT,
        verbose_name="profesional",
        related_name="citas",
    )
    sucursal = models.ForeignKey(
        "core.Sucursal",
        on_delete=models.PROTECT,
        verbose_name="sucursal",
        related_name="citas",
    )
    inicio = models.DateTimeField("inicio")
    fin = models.DateTimeField("fin")
    estado = models.CharField(
        "estado",
        max_length=20,
        choices=EstadoCita.choices,
        default=EstadoCita.PROGRAMADA,
    )
    motivo = models.CharField("motivo", max_length=200, blank=True)
    notas = models.TextField("notas", blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    objects = CitaManager()

    class Meta:
        verbose_name = "cita"
        verbose_name_plural = "citas"
        ordering = ["inicio"]

    def __str__(self):
        return f"{self.cliente} con {self.profesional} — {self.inicio:%d/%m/%Y %H:%M}"

    def clean(self):
        errors = {}

        # 1. fin debe ser posterior a inicio
        if self.inicio and self.fin and self.fin <= self.inicio:
            errors["fin"] = "La hora de fin debe ser posterior a la hora de inicio."

        # 2. La cita debe estar dentro del horario de la sucursal (si está definido)
        if self.inicio and self.fin and self.sucursal_id and not errors:
            try:
                sucursal = self.sucursal
                if sucursal.horario_apertura and sucursal.horario_cierre:
                    # Convertir a timezone configurado (America/Mexico_City) antes de comparar horas
                    inicio_time = dj_tz.localtime(self.inicio).time()
                    fin_time = dj_tz.localtime(self.fin).time()
                    if (
                        inicio_time < sucursal.horario_apertura
                        or fin_time > sucursal.horario_cierre
                    ):
                        errors["inicio"] = (
                            f"La cita debe estar dentro del horario de la sucursal "
                            f"({sucursal.horario_apertura:%H:%M} – {sucursal.horario_cierre:%H:%M})."
                        )
            except Exception:
                pass

        # 3. El profesional no puede tener dos citas activas que se solapen
        if self.inicio and self.fin and self.profesional_id and not errors:
            traslapes = Cita.objects.filter(
                profesional_id=self.profesional_id,
                estado__in=ESTADOS_ACTIVOS,
                inicio__lt=self.fin,
                fin__gt=self.inicio,
            )
            if self.pk:
                traslapes = traslapes.exclude(pk=self.pk)
            if traslapes.exists():
                errors["inicio"] = "El profesional ya tiene una cita en ese horario."

        # 4. El profesional debe atender en la sucursal seleccionada
        if self.profesional_id and self.sucursal_id:
            if not self.profesional.sucursales.filter(pk=self.sucursal_id).exists():
                errors["profesional"] = (
                    "Este profesional no atiende en la sucursal seleccionada."
                )

        if errors:
            raise ValidationError(errors)
