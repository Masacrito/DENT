from django.urls import path

from . import views

app_name = "scheduling"

urlpatterns = [
    path("", views.CalendarioSucursalView.as_view(), name="calendario"),
    path("global/", views.CalendarioGlobalView.as_view(), name="calendario_global"),
    path("eventos/", views.cita_eventos_api, name="cita_eventos"),
    path("citas/nueva/", views.CitaCreateView.as_view(), name="cita_create"),
    path("citas/<int:pk>/editar/", views.CitaUpdateView.as_view(), name="cita_update"),
    path("citas/<int:pk>/eliminar/", views.CitaDeleteView.as_view(), name="cita_delete"),
    path("citas/<int:pk>/mover/", views.cita_mover, name="cita_mover"),
]
