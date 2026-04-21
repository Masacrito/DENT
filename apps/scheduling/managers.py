from apps.common.managers import OrganizacionScopedManager

_ROLES_ORG_COMPLETA = {"DUENO", "GERENTE_REGIONAL"}


class CitaManager(OrganizacionScopedManager):
    """
    Manager de Cita con scope por sucursal.
    DUENO y GERENTE_REGIONAL ven todas las citas de la org.
    El resto solo ve las de sus sucursales asignadas.
    """

    def for_user(self, user):
        qs = super().for_user(user)

        if user.is_superuser or not user.organizacion_id:
            return qs

        roles_usuario = set(user.usuario_sucursales.values_list("rol", flat=True))
        if roles_usuario & _ROLES_ORG_COMPLETA:
            return qs

        sucursal_ids = user.usuario_sucursales.values_list("sucursal_id", flat=True)
        return qs.filter(sucursal_id__in=sucursal_ids)

    def para_fullcalendar(self, user, sucursal_id=None, start=None, end=None):
        """
        Queryset optimizado para el endpoint de FullCalendar.
        Aplica scope del usuario y filtra por rango de fechas y sucursal.
        """
        qs = self.for_user(user).select_related(
            "cliente", "profesional__usuario", "sucursal"
        )
        if sucursal_id:
            qs = qs.filter(sucursal_id=sucursal_id)
        if start:
            qs = qs.filter(fin__gte=start)
        if end:
            qs = qs.filter(inicio__lte=end)
        return qs
