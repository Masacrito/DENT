from django.contrib.auth.models import AbstractUser
from django.db import models

from .managers import UsuarioManager


class Rol(models.TextChoices):
    DUENO = "DUENO", "Dueño"
    GERENTE_REGIONAL = "GERENTE_REGIONAL", "Gerente Regional"
    ADMIN_SUCURSAL = "ADMIN_SUCURSAL", "Admin Sucursal"
    OPERATIVO = "OPERATIVO", "Operativo"
    RECEPCIONISTA = "RECEPCIONISTA", "Recepcionista"


class Usuario(AbstractUser):
    """
    Usuario custom del sistema. Hereda todos los campos de AbstractUser
    (username, email, first_name, last_name, password, is_active, etc.)
    y agrega la pertenencia a una organización.

    El rol específico de un usuario en cada sucursal se define en UsuarioSucursal,
    no aquí — porque un mismo usuario puede tener roles distintos en sucursales distintas.
    """

    organizacion = models.ForeignKey(
        "core.Organizacion",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="organización",
        related_name="usuarios",
        # null para superusuarios del sistema que no pertenecen a ninguna organización
    )
    sucursales = models.ManyToManyField(
        "core.Sucursal",
        through="UsuarioSucursal",
        related_name="usuarios",
        blank=True,
        verbose_name="sucursales",
    )

    objects = UsuarioManager()

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def __str__(self):
        return self.get_full_name() or self.username


class UsuarioSucursal(models.Model):
    """
    Tabla intermedia explícita entre Usuario y Sucursal.
    Define el rol que ejerce el usuario en esa sucursal específica.
    Un usuario puede tener un único rol por sucursal.
    """

    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        verbose_name="usuario",
        related_name="usuario_sucursales",
    )
    sucursal = models.ForeignKey(
        "core.Sucursal",
        on_delete=models.CASCADE,
        verbose_name="sucursal",
        related_name="usuario_sucursales",
    )
    rol = models.CharField("rol", max_length=30, choices=Rol.choices)

    class Meta:
        verbose_name = "usuario en sucursal"
        verbose_name_plural = "usuarios en sucursales"
        unique_together = [("usuario", "sucursal")]

    def __str__(self):
        return f"{self.usuario} — {self.sucursal} ({self.get_rol_display()})"
