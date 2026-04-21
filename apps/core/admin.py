from django.contrib import admin

from .models import Organizacion, Sucursal


class SucursalInline(admin.TabularInline):
    model = Sucursal
    extra = 1
    fields = ("nombre", "slug", "telefono", "email", "activa")
    prepopulated_fields = {"slug": ("nombre",)}


@admin.register(Organizacion)
class OrganizacionAdmin(admin.ModelAdmin):
    list_display = ("nombre", "slug", "rfc", "activa", "creado_en")
    list_filter = ("activa",)
    search_fields = ("nombre", "slug", "rfc", "razon_social")
    prepopulated_fields = {"slug": ("nombre",)}
    readonly_fields = ("creado_en", "actualizado_en")
    inlines = [SucursalInline]
    fieldsets = (
        (None, {"fields": ("nombre", "slug", "logo")}),
        ("Datos fiscales", {"fields": ("razon_social", "rfc"), "classes": ("collapse",)}),
        ("Estado", {"fields": ("activa", "creado_en", "actualizado_en")}),
    )


@admin.register(Sucursal)
class SucursalAdmin(admin.ModelAdmin):
    list_display = ("nombre", "organizacion", "telefono", "activa")
    list_filter = ("organizacion", "activa")
    search_fields = ("nombre", "organizacion__nombre")
    prepopulated_fields = {"slug": ("nombre",)}
    readonly_fields = ("creado_en", "actualizado_en")
    fieldsets = (
        (None, {"fields": ("organizacion", "nombre", "slug")}),
        ("Contacto", {"fields": ("direccion", "telefono", "email")}),
        ("Horario", {"fields": ("horario_apertura", "horario_cierre")}),
        ("Estado", {"fields": ("activa", "creado_en", "actualizado_en")}),
    )
