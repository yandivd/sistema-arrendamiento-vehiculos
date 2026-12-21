from datetime import date

from django import forms

from .models import Vehiculo
from .validators import validar_patente

# El estado "arrendado" solo lo cambia el Módulo 3, no se elige a mano.
ESTADOS_MANUALES = [e for e in Vehiculo.ESTADOS if e[0] != 'arrendado']

# Primer año que aparece en el desplegable.
ANIO_MINIMO = 1980


class VehiculoForm(forms.ModelForm):
    patente = forms.CharField(max_length=10, validators=[validar_patente])
    anio = forms.TypedChoiceField(label='Año', coerce=int, choices=[])

    class Meta:
        model = Vehiculo
        fields = [
            'patente', 'marca', 'modelo', 'anio', 'tipo', 'capacidad',
            'km_inicial', 'km_actual', 'tarifa_km', 'estado',
        ]
        labels = {
            'km_inicial': 'Km inicial',
            'km_actual': 'Km actual',
            'tarifa_km': 'Tarifa por km',
        }
        error_messages = {
            'patente': {'unique': 'Ya existe un vehículo con esta patente.'},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        editando = self.instance.pk is not None

        # Desplegable de años: del más reciente al más antiguo.
        anio_actual = date.today().year
        anios = [(a, a) for a in range(anio_actual, ANIO_MINIMO - 1, -1)]
        self.fields['anio'].choices = [('', 'Selecciona un año')] + anios

        # Al editar, la patente no se puede cambiar.
        if editando:
            self.fields['patente'].disabled = True

        # El estado "arrendado" no se puede poner desde el formulario.
        if editando and self.instance.estado == 'arrendado':
            self.fields['estado'].disabled = True
        else:
            self.fields['estado'].choices = ESTADOS_MANUALES

    def clean_patente(self):
        return self.cleaned_data['patente'].upper()

    def clean_tarifa_km(self):
        tarifa = self.cleaned_data['tarifa_km']
        if tarifa <= 0:
            raise forms.ValidationError('La tarifa por km debe ser mayor que 0.')
        return tarifa

    def clean(self):
        datos = super().clean()
        km_inicial = datos.get('km_inicial')
        km_actual = datos.get('km_actual')
        if km_inicial is not None and km_actual is not None and km_inicial > km_actual:
            self.add_error(
                'km_inicial',
                'El km inicial no puede ser mayor que el km actual.',
            )
        return datos