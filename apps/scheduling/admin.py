from django.contrib import admin

from .models import Cita, Profesional


@admin.register(Profesional)
class ProfesionalAdmin(admin.ModelAdmin):
    list_display = ("usuario", "especialidad", "activo")
    list_filter = ("activo", "sucursales")
    search_fields = ("usuario__first_name", "usuario__last_name", "usuario__username", "especialidad")
    filter_horizontal = ("sucursales",)


@admin.register(Cita)
class CitaAdmin(admin.ModelAdmin):
    list_display = ("cliente", "profesional", "sucursal", "inicio", "fin", "estado")
    list_filter = ("estado", "sucursal", "profesional")
    search_fields = ("cliente__nombre", "cliente__apellidos", "profesional__usuario__last_name")
    readonly_fields = ("creado_en", "actualizado_en")
    date_hierarchy = "inicio"
    fieldsets = (
        (None, {"fields": ("organizacion", "sucursal", "estado")}),
        ("Participantes", {"fields": ("cliente", "profesional")}),
        ("Horario", {"fields": ("inicio", "fin")}),
        ("Detalle", {"fields": ("motivo", "notas")}),
        ("Auditoría", {"fields": ("creado_en", "actualizado_en"), "classes": ("collapse",)}),
    )
