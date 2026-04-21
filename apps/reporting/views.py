from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView

from apps.common.decorators import rol_requerido
from apps.common.mixins import RequiereOrganizacionMixin

from .services import dashboard_data

ROLES_DASHBOARD = ("DUENO", "GERENTE_REGIONAL", "ADMIN_SUCURSAL")


class DashboardView(RequiereOrganizacionMixin, LoginRequiredMixin, TemplateView):
    template_name = "reporting/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(dashboard_data(self.request.user))
        return ctx
