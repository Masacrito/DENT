from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.common.mixins import RequiereOrganizacionMixin

from .forms import ClienteForm
from .models import Cliente


class ClienteListView(LoginRequiredMixin, ListView):
    model = Cliente
    context_object_name = "clientes"
    paginate_by = 25

    def get_queryset(self):
        qs = Cliente.objects.for_user(self.request.user).select_related("sucursal_origen")
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(nombre__icontains=q)
                | Q(apellidos__icontains=q)
                | Q(telefono__icontains=q)
                | Q(email__icontains=q)
            )
        return qs

    def get_template_names(self):
        if self.request.headers.get("HX-Request"):
            return ["clients/_cliente_table.html"]
        return ["clients/cliente_list.html"]


class ClienteDetailView(LoginRequiredMixin, DetailView):
    model = Cliente
    template_name = "clients/cliente_detail.html"
    context_object_name = "cliente"

    def get_queryset(self):
        return Cliente.objects.for_user(self.request.user).select_related("sucursal_origen")


class ClienteCreateView(RequiereOrganizacionMixin, LoginRequiredMixin, CreateView):
    model = Cliente
    form_class = ClienteForm
    template_name = "clients/cliente_form.html"
    success_url = reverse_lazy("clients:cliente_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.organizacion = self.request.user.organizacion
        return super().form_valid(form)


class ClienteUpdateView(RequiereOrganizacionMixin, LoginRequiredMixin, UpdateView):
    model = Cliente
    form_class = ClienteForm
    template_name = "clients/cliente_form.html"

    def get_queryset(self):
        return Cliente.objects.for_user(self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def get_success_url(self):
        return reverse_lazy("clients:cliente_detail", kwargs={"pk": self.object.pk})


class ClienteDeleteView(RequiereOrganizacionMixin, LoginRequiredMixin, DeleteView):
    model = Cliente
    template_name = "clients/cliente_confirm_delete.html"
    context_object_name = "cliente"
    success_url = reverse_lazy("clients:cliente_list")

    def get_queryset(self):
        return Cliente.objects.for_user(self.request.user)
