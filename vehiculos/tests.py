from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from .forms import VehiculoForm
from .models import Vehiculo


def datos_validos(**cambios):
    """Datos de formulario correctos; se pueden sobrescribir campos."""
    datos = {
        'patente': 'ABC-123',
        'marca': 'Toyota',
        'modelo': 'Yaris',
        'anio': 2020,
        'tipo': 'sedan',
        'capacidad': 5,
        'km_inicial': 0,
        'km_actual': 1000,
        'tarifa_km': '500',
        'estado': 'disponible',
    }
    datos.update(cambios)
    return datos


def crear_vehiculo(**cambios):
    """Crea un vehículo directamente en la base de datos."""
    datos = datos_validos(**cambios)
    datos['tarifa_km'] = Decimal(datos['tarifa_km'])
    return Vehiculo.objects.create(**datos)


class VehiculoTests(TestCase):

    def test_creacion_valida(self):
        response = self.client.post(reverse('vehiculos:crear'), datos_validos())
        self.assertEqual(Vehiculo.objects.count(), 1)
        vehiculo = Vehiculo.objects.get(patente='ABC-123')
        self.assertEqual(vehiculo.estado, 'disponible')
        self.assertRedirects(
            response, reverse('vehiculos:detalle', args=[vehiculo.pk])
        )

    def test_patente_duplicada(self):
        crear_vehiculo(patente='ABC-123')
        form = VehiculoForm(data=datos_validos(patente='ABC-123'))
        self.assertFalse(form.is_valid())
        self.assertIn('patente', form.errors)
        self.assertEqual(Vehiculo.objects.count(), 1)

    def test_patente_con_formato_invalido(self):
        form = VehiculoForm(data=datos_validos(patente='12-ABC'))
        self.assertFalse(form.is_valid())
        self.assertIn('patente', form.errors)

    def test_tarifa_menor_o_igual_a_cero(self):
        for tarifa in ('0', '-10'):
            form = VehiculoForm(data=datos_validos(tarifa_km=tarifa))
            self.assertFalse(form.is_valid())
            self.assertIn('tarifa_km', form.errors)
        self.assertEqual(Vehiculo.objects.count(), 0)

    def test_listado_filtrado(self):
        crear_vehiculo(patente='AAA-111', tipo='sedan', estado='disponible')
        crear_vehiculo(patente='BBB-222', tipo='camioneta', estado='mantenimiento')
        crear_vehiculo(patente='CCC-333', tipo='furgon', estado='disponible')

        url = reverse('vehiculos:lista')

        response = self.client.get(url, {'estado': 'disponible'})
        self.assertEqual(len(response.context['vehiculos']), 2)

        response = self.client.get(url, {'tipo': 'camioneta'})
        self.assertEqual(len(response.context['vehiculos']), 1)

        response = self.client.get(reverse('vehiculos:disponibles'))
        self.assertEqual(len(response.context['vehiculos']), 2)

    def test_eliminacion_bloqueada(self):
        vehiculo = crear_vehiculo()
        url = reverse('vehiculos:eliminar', args=[vehiculo.pk])
        # Simula que el vehículo tiene arriendos activos.
        with patch('vehiculos.views.tiene_arriendos_activos', return_value=True):
            response = self.client.post(url)
        self.assertTrue(Vehiculo.objects.filter(pk=vehiculo.pk).exists())
        self.assertContains(response, 'arriendos activos')

    def test_km_inicial_mayor_que_km_actual(self):
        form = VehiculoForm(data=datos_validos(km_inicial=2000, km_actual=1000))
        self.assertFalse(form.is_valid())
        self.assertIn('km_inicial', form.errors)

    def test_anio_fuera_de_rango(self):
        form = VehiculoForm(data=datos_validos(anio=20201234))
        self.assertFalse(form.is_valid())
        self.assertIn('anio', form.errors)