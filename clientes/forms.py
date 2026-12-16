from django import forms

from .models import Cliente
from .validators import formatear_rut, rut_es_valido


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ['rut', 'nombre', 'email', 'telefono', 'direccion', 'tipo', 'estado']
        labels = {'rut': 'RUT', 'telefono': 'Teléfono', 'direccion': 'Dirección'}
        help_texts = {'rut': 'Ejemplo: 12.345.678-5 (con o sin puntos y guion).'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Clases de Bootstrap para que los campos se vean bien
        for nombre, campo in self.fields.items():
            clase = 'form-select' if isinstance(campo.widget, forms.Select) else 'form-control'
            campo.widget.attrs.setdefault('class', clase)

    def clean_rut(self):
        rut = self.cleaned_data['rut']
        if not rut_es_valido(rut):
            raise forms.ValidationError('El RUT ingresado no es válido (dígito verificador incorrecto).')
        rut = formatear_rut(rut)  # se guarda siempre como 12.345.678-5
        duplicado = Cliente.objects.filter(rut=rut)
        if self.instance.pk:
            duplicado = duplicado.exclude(pk=self.instance.pk)
        if duplicado.exists():
            raise forms.ValidationError('Ya existe un cliente con este RUT.')
        return rut

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()

    def clean(self):
        cleaned = super().clean()
        # No se puede dejar inactivo (ni editando) a un cliente con arriendos activos
        if (self.instance.pk and cleaned.get('estado') == Cliente.INACTIVO
                and self.instance.tiene_arriendos_activos()):
            self.add_error('estado', 'No se puede desactivar un cliente con arriendos activos.')
        return cleaned
