from apps.common.managers import OrganizacionScopedManager

# Roles con visibilidad sobre todos los clientes de la organización
_ROLES_ORG_COMPLETA = {"DUENO", "GERENTE_REGIONAL"}


class ClienteManager(OrganizacionScopedManager):
    """
    Manager de Cliente que aplica scope por sucursal además de por organización.

    DUENO y GERENTE_REGIONAL ven todos los clientes de la organización.
    El resto (ADMIN_SUCURSAL, OPERATIVO, RECEPCIONISTA) solo ve clientes
    cuya sucursal_origen esté entre sus sucursales asignadas.
    """

    def for_user(self, user):
        qs = super().for_user(user)

        if user.is_superuser or not user.organizacion_id:
            return qs

        roles_usuario = set(user.usuario_sucursales.values_list("rol", flat=True))
        if roles_usuario & _ROLES_ORG_COMPLETA:
            return qs

        # Roles con scope de sucursal: filtrar por sucursales asignadas
        sucursal_ids = user.usuario_sucursales.values_list("sucursal_id", flat=True)
        return qs.filter(sucursal_origen_id__in=sucursal_ids)
