import json

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin

from apps.common.mixins import RequiereOrganizacionMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.utils.dateparse import parse_datetime
from django.views.generic import CreateView, DeleteView, TemplateView, UpdateView

from .forms import CitaForm
from .models import ESTADOS_ACTIVOS, Cita, EstadoCita

# Colores por estado para FullCalendar
_COLOR_ESTADO = {
    EstadoCita.PROGRAMADA: "#3B82F6",   # azul
    EstadoCita.CONFIRMADA: "#10B981",   # verde
    EstadoCita.EN_CURSO: "#F59E0B",     # amarillo
    EstadoCita.COMPLETADA: "#6B7280",   # gris
    EstadoCita.CANCELADA: "#EF4444",    # rojo
    EstadoCita.NO_ASISTIO: "#9CA3AF",   # gris claro
}


class CalendarioSucursalView(LoginRequiredMixin, TemplateView):
    """Calendario de citas filtrado por sucursal visible al usuario."""

    template_name = "scheduling/calendario.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        sucursales = self.request.sucursales_visibles
        ctx["sucursales"] = sucursales

        sucursal_id = self.request.GET.get("sucursal")
        if sucursal_id:
            ctx["sucursal_activa"] = sucursales.filter(pk=sucursal_id).first()
        else:
            ctx["sucursal_activa"] = sucursales.first()
        return ctx


class CalendarioGlobalView(LoginRequiredMixin, TemplateView):
    """Calendario consolidado multi-sucursal. Solo para DUENO y GERENTE_REGIONAL."""

    template_name = "scheduling/calendario_global.html"

    def dispatch(self, request, *args, **kwargs):
        # Verificar acceso antes de pasar al handler normal
        response = super().dispatch(request, *args, **kwargs)
        if request.user.is_authenticated and not request.user.is_superuser:
            roles = set(request.user.usuario_sucursales.values_list("rol", flat=True))
            if not roles & {"DUENO", "GERENTE_REGIONAL"}:
                raise PermissionDenied
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["sucursales"] = self.request.sucursales_visibles
        return ctx


@login_required
def cita_eventos_api(request):
    """
    GET /agenda/eventos/?sucursal=<id>&start=<iso>&end=<iso>
    Devuelve eventos en formato JSON para FullCalendar.
    """
    sucursal_id = request.GET.get("sucursal") or None
    start_dt = parse_datetime(request.GET.get("start", "")) if request.GET.get("start") else None
    end_dt = parse_datetime(request.GET.get("end", "")) if request.GET.get("end") else None

    citas = Cita.objects.para_fullcalendar(
        user=request.user,
        sucursal_id=sucursal_id,
        start=start_dt,
        end=end_dt,
    )

    eventos = [
        {
            "id": cita.pk,
            "title": f"{cita.cliente.nombre_completo} — {cita.profesional}",
            "start": cita.inicio.isoformat(),
            "end": cita.fin.isoformat(),
            "color": _COLOR_ESTADO.get(cita.estado, "#3B82F6"),
            "extendedProps": {
                "estado": cita.get_estado_display(),
                "motivo": cita.motivo,
                "sucursal": cita.sucursal.nombre,
                "edit_url": reverse_lazy("scheduling:cita_update", kwargs={"pk": cita.pk}),
            },
        }
        for cita in citas
    ]
    return JsonResponse(eventos, safe=False)


@login_required
def cita_mover(request, pk):
    """
    POST /agenda/citas/<pk>/mover/
    Mueve una cita (drag and drop en FullCalendar).
    Devuelve 200 OK o 400 con mensaje de error para que FullCalendar revierta.
    """
    if request.method != "POST":
        return JsonResponse({"error": "Método no permitido"}, status=405)

    cita = get_object_or_404(Cita.objects.for_user(request.user), pk=pk)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON inválido"}, status=400)

    start = parse_datetime(data.get("start", ""))
    end = parse_datetime(data.get("end", ""))

    if not start or not end:
        return JsonResponse({"error": "Fechas inválidas"}, status=400)

    cita.inicio = start
    cita.fin = end

    try:
        cita.full_clean()
        cita.save(update_fields=["inicio", "fin", "actualizado_en"])
        return JsonResponse({"status": "ok"})
    except ValidationError as e:
        return JsonResponse({"error": e.message_dict}, status=400)


class CitaCreateView(RequiereOrganizacionMixin, LoginRequiredMixin, CreateView):
    model = Cita
    form_class = CitaForm
    template_name = "scheduling/cita_form.html"
    success_url = reverse_lazy("scheduling:calendario")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.organizacion = self.request.user.organizacion
        return super().form_valid(form)


class CitaUpdateView(RequiereOrganizacionMixin, LoginRequiredMixin, UpdateView):
    model = Cita
    form_class = CitaForm
    template_name = "scheduling/cita_form.html"
    success_url = reverse_lazy("scheduling:calendario")

    def get_queryset(self):
        return Cita.objects.for_user(self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs


class CitaDeleteView(LoginRequiredMixin, DeleteView):
    model = Cita
    template_name = "scheduling/cita_confirm_delete.html"
    context_object_name = "cita"
    success_url = reverse_lazy("scheduling:calendario")

    def get_queryset(self):
        return Cita.objects.for_user(self.request.user)
