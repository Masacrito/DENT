from django import forms

from apps.clients.models import Cliente

from .models import Cita, Profesional

_INPUT = (
    "mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm "
    "shadow-sm focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-red-500"
)
_SELECT = _INPUT


class CitaForm(forms.ModelForm):
    class Meta:
        model = Cita
        fields = ["cliente", "profesional", "sucursal", "inicio", "fin", "estado", "motivo", "notas"]
        widgets = {
            "inicio": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "fin": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "notas": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        # Formatear los valores iniciales para el input datetime-local
        for field_name in ("inicio", "fin"):
            value = getattr(self.instance, field_name, None)
            if value:
                self.initial[field_name] = value.strftime("%Y-%m-%dT%H:%M")
            self.fields[field_name].input_formats = ["%Y-%m-%dT%H:%M"]

        # Limitar opciones al scope del usuario
        if user and not user.is_superuser and user.organizacion_id:
            self.fields["cliente"].queryset = Cliente.objects.for_user(user)
            self.fields["sucursal"].queryset = user.organizacion.sucursales.filter(activa=True)
            self.fields["profesional"].queryset = Profesional.objects.filter(
                sucursales__organizacion=user.organizacion, activo=True
            ).distinct()

        # Clases Tailwind
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.Select):
                widget.attrs.setdefault("class", _SELECT)
            elif not isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", _INPUT)
