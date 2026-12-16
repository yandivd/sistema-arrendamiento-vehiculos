# from django import forms
# from django.core.exceptions import ValidationError
# from django.utils import timezone

# # Waiting for models
# # from clienter.models import clienter
# # from vehiculos.models import Vehiculo
# from .models import Arriendo

# DATETIME_LOCAL = '%Y-%m-%dT%H:%M'

# def _datetime_widget():
#     return forms.DateTimeINput(attrs={'type': 'datetime-local'}, format=DATETIME_LOCAL)

# class BootstrapFormMixin:
#     """Agrega clases de Bootstrap 5 a todos los campos."""

#     def _aplicar_bootstrap(self):
#         for field in self.fields.values():
#             clase = 'form-select' if isinstance(field.widget, forms.Select) else 'form-control'
#             field.widget.attrs['class'] = f"{field.widget.attrs.get('class', '')} {clase}".strip()

# # ArriendoForm excludes km_inicio, km_fin, estado and fecha_fin. 
# # The service sets those, so a user can never type them in.
# class ArriendoForm(BootstrapFormMixin, forms.ModelForm):
#     class Meta:
#         model = Arriendo
#         fields = ['cliente', 'vehiculo', 'fecha_inicio']
#         widgets = {'fecha_inicio': _datetime_widget()}

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)

#         # Filtered querysets mean an inactive client or unavailable vehicle never appears in the dropdown. 
#         # If someone forces such an ID in a POST, Django rejects it as an invalid choice. 

#         # Solo clienters activos y vehiculos disponibles en los selectores
#         self.fields['cliente'].queryset = Cliente.objects.filter(estado='activo').order_by('nombre')
#         self.fields['vehiculo'].queryset = Vehiculo.objects.filter(estado='disponible').order_by('patente')
#         self.fields['fecha_inicio'].input_formats = [DATETIME_LOCAL]
#         self.fields['fecha_inicio'].required = False
#         self.fields['fecha_inicio'].initial = timezone.now
#         self._aplicar_bootstrap()

#     def clean_fecha_inicio(self):
#         return self.cleaned_data.get('fecha_inicio') or timezone.now()

#     def clean(self):
#         cleaned = super().clean()
#         cliente = cleaned.get('cliente')
#         vehiculo = cleaned.get('vehiculo')

#         # The extra checks in clean() are a second line of defense, and services.crear_arriendo()
#         # is the last one (the vehicle could be rented by someone else between page load and submit).
#         if cliente and cliente.estado != 'activo':
#             self.add_error('cliente', 'El cliente está inactivo.')

#         if vehiculo and vehiculo.estado != 'disponible':
#             self.add_error('vehiculo', 'El vehiculo no está disponible.')
        
#         return cleaned

# class FinalizarArriendoForm(BootstrapFormMixin, forms.ModelForm):
#     class Meta: 
#         model = Arriendo
#         fields = ['km_fin', 'fecha_fin']
#         widgets = {'fecha_fin': _datetime_widget()}
#         labels = {'km_fin': 'Kilometraje final', 'fecha_fin': 'Fecha de término'}

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)

#         self.fields['km_fin'].required = True
#         self.fields['fecha_fin'].required = True
#         self.fields['fecha_fin'].input_formats = [DATETIME_LOCAL]
#         self.fields['fecha_fin'].initial = timezone.now
#         self.fields['km_fin'].widget.attrs['min'] = self.instance.km_inicio
#         self._aplicar_bootstrap()

#     def clean(self):
#         cleaned = super().clean()
#         arriendo = self.instance

#         if arriendo.estado != 'activo':
#             raise ValidationError('Solo se puede finalizar un arriendo activo.')

#         km_fin = cleaned.get('km_fin')
#         fecha_fin = cleaned.get('fecha_fin')

#         if km_fin is not None and km_fin < arriendo.km_inicio:
#             self.add_error(
#                 'km_fin',
#                 f'Debe ser mayor o igual al kilometraje inicial ({arriendo.km_inicio}).',
#             )

#         if fecha_fin and fecha_fin < arriendo.fecha_inicio:
#             self.add_error('fecha_fin', 'No puede ser anterior a la fecha de inicio.')
        
#         return cleaned

# # FORMJLARIOS DE FILTROS (GET) PARA LAS LISTAS

# class ArriendoFiltroForm(BootstrapFormMixin, forms.Form):
#     cliente = forms.ModelChoiceField(
#         queryset=Cliente.objects.order_by('nombre'), 
#         required=False, 
#         empty_label='Todos',
#     )

#     vehiculo = forms.ModelChoiceField(
#         queryset=Vehiculo.objects.order_by('patente'), 
#         required=False, 
#         empty_label='Todos',
#     )

#     estado = forms.ChoiceField(
#         choices=[('', 'Todos')] + Arriendo.ESTADOS,
#         required=False,
#     )

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         self._aplicar_bootstrap()

# class FacturaFiltroForm(BootstrapFormMixin, forms.Form):
#     cliente = forms.ModelChoiceField(
#         queryset=Cliente.objects.order_by('nombre'),
#         required=False,
#         empty_label='Todos',
#     )

#     fecha_desde = forms.DateField(
#         required=False,
#         widget=forms.DateInput(attrs={'type': 'date'}),
#     )

#     fecha_hasta = forms.DateField(
#         required=False,
#         widget=forms.DateInput(attrs={'type': 'date'}),
#     )

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         self._aplicar_bootstrap()

#     def clean(self):
#         cleaned = super().clean()
#         desde = clenaed.get('fecha_desde')
#         hasta = cleaned.get('fecha_hasta')

#         if desde and hasta and desde > hasta:
#             raise ValidationError('"Desde" no puede ser posterior a "Hasta".')
        
#         return cleaned