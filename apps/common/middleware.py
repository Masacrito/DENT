class OrganizacionScopeMiddleware:
    """
    Inyecta en cada request el contexto de organización y sucursales visibles
    del usuario autenticado.

    Después de este middleware, toda vista tiene disponible:
      request.organizacion          → Organizacion del usuario (o None)
      request.sucursales_visibles   → QuerySet de Sucursales a las que el usuario tiene acceso

    Las vistas NUNCA deben hacer Modelo.objects.all() sobre datos de sucursal;
    deben usar siempre el scope de request.sucursales_visibles.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        self._inject_scope(request)
        return self.get_response(request)

    def _inject_scope(self, request):
        # Importación diferida para evitar problemas de orden al arrancar Django
        from apps.core.models import Sucursal

        if not request.user.is_authenticated:
            request.organizacion = None
            request.sucursales_visibles = Sucursal.objects.none()
            return

        user = request.user
        request.organizacion = user.organizacion
        request.sucursales_visibles = self._get_sucursales_visibles(user)

    @staticmethod
    def _get_sucursales_visibles(user):
        from apps.core.models import Sucursal

        if user.is_superuser:
            return Sucursal.objects.all()

        if not user.organizacion_id:
            return Sucursal.objects.none()

        # DUENO tiene visibilidad sobre todas las sucursales activas de su organización
        es_dueno = user.usuario_sucursales.filter(rol="DUENO").exists()
        if es_dueno:
            return user.organizacion.sucursales.filter(activa=True)

        # El resto ve solo las sucursales donde está explícitamente asignado
        return Sucursal.objects.filter(
            usuario_sucursales__usuario=user,
            activa=True,
        )
