from django.db import models
from django.utils.text import slugify


class Organizacion(models.Model):
    nombre = models.CharField("nombre", max_length=200)
    slug = models.SlugField("slug", unique=True)
    razon_social = models.CharField("razón social", max_length=200, blank=True)
    rfc = models.CharField("RFC", max_length=13, blank=True)
    logo = models.ImageField(
        "logo",
        upload_to="organizaciones/logos/",
        null=True,
        blank=True,
    )
    activa = models.BooleanField("activa", default=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "organización"
        verbose_name_plural = "organizaciones"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nombre)
        super().save(*args, **kwargs)


class Sucursal(models.Model):
    organizacion = models.ForeignKey(
        Organizacion,
        on_delete=models.CASCADE,
        verbose_name="organización",
        related_name="sucursales",
    )
    nombre = models.CharField("nombre", max_length=200)
    slug = models.SlugField("slug")
    direccion = models.TextField("dirección", blank=True)
    telefono = models.CharField("teléfono", max_length=20, blank=True)
    email = models.EmailField("email", blank=True)
    horario_apertura = models.TimeField("horario de apertura", null=True, blank=True)
    horario_cierre = models.TimeField("horario de cierre", null=True, blank=True)
    activa = models.BooleanField("activa", default=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "sucursal"
        verbose_name_plural = "sucursales"
        ordering = ["organizacion", "nombre"]
        unique_together = [("organizacion", "slug")]

    def __str__(self):
        return f"{self.organizacion.nombre} — {self.nombre}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nombre)
        super().save(*args, **kwargs)
