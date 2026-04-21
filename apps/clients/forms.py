from django import forms

from .models import Cliente

_INPUT = (
    "mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm "
    "shadow-sm focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-red-500"
)
_SELECT = _INPUT
_CHECKBOX = "rounded border-gray-300 text-red-600 focus:ring-red-500"


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = [
            "nombre",
            "apellidos",
            "telefono",
            "email",
            "fecha_nacimiento",
            "genero",
            "direccion",
            "sucursal_origen",
            "activo",
            "notas",
        ]
        widgets = {
            "fecha_nacimiento": forms.DateInput(attrs={"type": "date"}),
            "notas": forms.Textarea(attrs={"rows": 3}),
            "direccion": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        # Limitar sucursales visibles al usuario
        if user and not user.is_superuser and user.organizacion_id:
            self.fields["sucursal_origen"].queryset = (
                user.organizacion.sucursales.filter(activa=True)
            )

        # Aplicar clases Tailwind a todos los widgets
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", _CHECKBOX)
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault("class", _SELECT)
            else:
                widget.attrs.setdefault("class", _INPUT)
