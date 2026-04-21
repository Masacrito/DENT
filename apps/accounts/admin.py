from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario, UsuarioSucursal


class UsuarioSucursalInline(admin.TabularInline):
    model = UsuarioSucursal
    extra = 1
    fields = ("sucursal", "rol")
    # autocomplete_fields requiere search_fields en SucursalAdmin (ya configurado)
    autocomplete_fields = ("sucursal",)


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    inlines = [UsuarioSucursalInline]
    list_display = ("username", "email", "first_name", "last_name", "organizacion", "is_staff", "is_active")
    list_filter = ("organizacion", "is_staff", "is_superuser", "is_active")
    search_fields = ("username", "first_name", "last_name", "email")
    fieldsets = UserAdmin.fieldsets + (
        ("Organización", {"fields": ("organizacion",)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Organización", {"fields": ("organizacion",)}),
    )


@admin.register(UsuarioSucursal)
class UsuarioSucursalAdmin(admin.ModelAdmin):
    list_display = ("usuario", "sucursal", "rol")
    list_filter = ("rol", "sucursal__organizacion")
    search_fields = ("usuario__username", "usuario__first_name", "sucursal__nombre")
