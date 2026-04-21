from django.db import models


class OrganizacionScopedManager(models.Manager):
    """
    Manager base para modelos con aislamiento por organización y sucursal.

    Métodos principales:
      .for_organizacion(org)  → filtra por organización directamente
      .for_user(user)         → filtra por lo visible al usuario según su rol y sucursales

    Para modelos que además tienen FK a Sucursal, sobrescribir `for_user` en el
    manager concreto para añadir el filtro adicional por sucursal.
    """

    def for_organizacion(self, organizacion):
        return self.get_queryset().filter(organizacion=organizacion)

    def for_user(self, user):
        """
        Retorna un queryset filtrado por la organización visible al usuario.
        Este método es el punto de entrada estándar para queries en vistas.

        Comportamiento por rol:
          - Superusuario    → todos los registros sin filtro
          - Sin organización → queryset vacío
          - Cualquier rol   → solo registros de su organización

        Nota: el filtrado por sucursal específica se aplica en managers
        concretos de modelos que tienen campo `sucursal` (ej. apps/clients).
        """
        if user.is_superuser:
            return self.get_queryset()

        if not user.organizacion_id:
            return self.get_queryset().none()

        return self.get_queryset().filter(organizacion=user.organizacion)
