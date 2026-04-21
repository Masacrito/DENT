from django.contrib import admin

from .models import Cliente


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("apellidos", "nombre", "telefono", "email", "sucursal_origen", "activo", "creado_en")
    list_filter = ("organizacion", "sucursal_origen", "activo", "genero")
    search_fields = ("nombre", "apellidos", "telefono", "email")
    readonly_fields = ("creado_en", "actualizado_en")
    fieldsets = (
        (None, {"fields": ("organizacion", "sucursal_origen", "activo")}),
        ("Datos personales", {"fields": ("nombre", "apellidos", "fecha_nacimiento", "genero")}),
        ("Contacto", {"fields": ("telefono", "email", "direccion")}),
        ("Notas", {"fields": ("notas", "datos_extra")}),
        ("Auditoría", {"fields": ("creado_en", "actualizado_en"), "classes": ("collapse",)}),
    )
