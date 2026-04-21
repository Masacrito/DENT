from django.contrib import messages
from django.shortcuts import redirect


class RequiereOrganizacionMixin:
    """
    Mixin para vistas que crean o modifican datos de negocio.

    Garantiza que el usuario tenga una organización asignada antes de continuar.
    Los superusuarios sin organización deben operar desde el Django Admin.

    Uso: añadir ANTES de LoginRequiredMixin en el MRO:
        class MiVista(RequiereOrganizacionMixin, LoginRequiredMixin, CreateView):
    """

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not request.user.organizacion_id:
            messages.warning(
                request,
                "Tu usuario no tiene una organización asignada. "
                "Usa el panel de administración para gestionar datos.",
            )
            return redirect("admin:index")
        return super().dispatch(request, *args, **kwargs)
