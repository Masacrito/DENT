from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied


def rol_requerido(*roles):
    """
    Decorador para vistas que requieren que el usuario tenga al menos
    uno de los roles especificados en alguna de sus sucursales.

    Uso:
        @rol_requerido("DUENO", "ADMIN_SUCURSAL")
        def mi_vista(request): ...

    - Usuario no autenticado → redirige a login.
    - Superusuario → acceso siempre permitido.
    - Usuario sin ninguno de los roles → PermissionDenied (403).
    """

    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())

            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)

            roles_usuario = set(
                request.user.usuario_sucursales.values_list("rol", flat=True)
            )
            if not roles_usuario.intersection(set(roles)):
                raise PermissionDenied

            return view_func(request, *args, **kwargs)

        return wrapped_view

    return decorator
