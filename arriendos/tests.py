from datetime import timedelta
from decimal import Decimal

from django.test import TestCase, SimpleTestCase
from django.urls import reverse
from django.utils import timezone

from clientes.models import Cliente
from vehiculos.models import Vehiculo

from .import services
from .forms import ArriendoForm, FinalizarArriendoForm
from .models import Arriendo, Factura

DATETIME_LOCAL = '%Y-%m-%dT%H:%M'

# HELPERS

def crear_vehiculo(**kwargs):
    datos = dict(
        patente='ABC-123', 
        marca='Toyota',
        modelo='Yaris',
        anio=2022,
        tipo='sedan',
        capacidad=5,
        km_inicial=1000,
        km_actual=1000,
        tarifa_km=Decimal('500.00'),
        estado='disponible',
    )

    datos.update(kwargs)
    return Vehiculo.objects.create(**datos)

def crear_cliente(**kwargs):
    datos = dict(
        rut='12.345.678-9', 
        nombre='Cliente Test',
        email='test@example.com',
        telefono='123456789',
        direccion='Calle 1',
        tipo='persona',
        estado='activo',
    )

    datos.update(kwargs)
    return Cliente.objects.create(**datos)

def texto_local(dt):
    """Formatea un datetime como lo envia un input datetime-local."""
    return timezone.localtime(dt).strftime(DATETIME_LOCAL)

# CÁLCULOS PUROS

class CalcularMontosTests(SimpleTestCase):
    def test_subtotal(self):
        subtotal, recargo, total = services.calcular_montos(
            250, 
            Decimal('500.00'),
            timedelta(days=3),
        )

        self.assertEqual(subtotal, Decimal('125000.00'))
        self.assertEqual(recargo, Decimal('0.00'))
        self.assertEqual(total, Decimal('125000.00'))

    def test_recargo_mas_de_7_dias(self):
        subtotal, recargo, total = services.calcular_montos(
            250,
            Decimal('500.00'),
            timedelta(days=10),
        )

        self.assertEqual(subtotal, Decimal('125000.00'))
        self.assertEqual(recargo, Decimal('12500.00'))
        self.assertEqual(total, Decimal('137500.00'))

    def test_exactamente_7_dias_sin_recargo(self):
        _, recargo, _ = services.calcular_montos(
            100,
            Decimal('500.00'),
            timedelta(days=7),
        )

        self.assertEqual(recargo, Decimal('0.00'))

    def test_7_dias_y_una_hora_con_recargo(self):
        _, recargo, _ = services.calcular_montos(
            100,
            Decimal('500.00'),
            timedelta(days=7, hours=1),
        )

        self.assertEqual(recargo, Decimal('5000.00'))

    def test_redondeo_a_dos_decimales(self):
        # 3 km * 33.335 = 100.005 -> 100.01 (Round half up)
        subtotal, _, _ = services.calcular_montos(
            3,
            Decimal('33.335'),
            timedelta(days=1),
        )

        self.assertEqual(subtotal, Decimal('100.01'))

    def test_cero_km(self):
        subtotal, recargo, total = services.calcular_montos(
            0,
            Decimal('500.00'),
            timedelta(days=10),
        )

        self.assertEqual(
            (subtotal, recargo, total),
            (Decimal('0.00'), ) * 3
        )

# SERVICES

class CrearArriendoServiceTest(TestCase):
    def setUp(self):
        self.vehiculo = crear_vehiculo()
        self.cliente = crear_cliente()

    def test_crear_arriendo(self):
        arriendo = services.crear_arriendo(self.cliente, self.vehiculo)
        self.vehiculo.refresh_from_db()

        self.assertEqual(arriendo.estado, 'activo')
        self.assertEqual(arriendo.km_inicio, 1000)
        self.assertEqual(arriendo.cliente, self.cliente)
        self.assertEqual(arriendo.vehiculo, self.vehiculo)
        self.assertEqual(self.vehiculo.estado, 'arrendado')

    def test_vehiculo_no_disponible(self):
        self.vehiculo.estado = 'mantenimiento'
        self.vehiculo.save()

        with self.assertRaises(services.ArriendoError):
            services.crear_arriendo(self.cliente, self.vehiculo)

        self.assertEqual(Arriendo.objects.count(), 0)

    def test_vehiculo_ya_arrendado(self):
        services.crear_arriendo(self.cliente, self.vehiculo)
        otro_cliente = crear_cliente(rut='11.111.111-1')

        with self.assertRaises(services.ArriendoError):
            services.crear_arriendo(otro_cliente, self.vehiculo)

        self.assertEqual(Arriendo.objects.count(), 1)

    def test_cliente_inactivo(self):
        self.cliente.estado = 'inactivo'
        self.cliente.save()

        with self.assertRaises(services.ArriendoError):
            services.crear_arriendo(self.cliente, self.vehiculo)

        self.vehiculo.refresh_from_db()
        self.assertEqual(self.vehiculo.estado, 'disponible')
        self.assertEqual(Arriendo.objects.count(), 0)

class FinalizarArriendoServiceTests(TestCase):
    def setUp(self):
        self.vehiculo = crear_vehiculo()
        self.cliente = crear_cliente()
        self.inicio = timezone.now() - timedelta(days=10)
        
        self.arriendo = services.crear_arriendo(
            self.cliente,
            self.vehiculo,
            fecha_inicio=self.inicio,
        )

    def test_km_fin_menor_a_km_inicio(self):
        with self.assertRaises(services.ArriendoError):
            services.finalizar_arriendo(self.arriendo, 999, timezone.now())

        self.arriendo.refresh_from_db()
        self.assertEqual(self.arriendo.estado, 'activo')
        self.assertEqual(Factura.objects.count(), 0)

    def test_fecha_fin_anterior_a_inicio(self):
        with self.assertRaises(services.ArriendoError):
            services.finalizar_arriendo(
                self.arriendo,
                1100,
                self.inicio - timedelta(hours=1)
            )

        self.assertEqual(Factura.objects.count(), 0)

    def test_factura_generada_con_ejemplo_del_enunciado(self):
        fin = self.inicio + timedelta(days=10)
        factura = services.finalizar_arriendo(self.arriendo, 1250, fin)

        self.assertEqual(factura.numero, 'FAC-0001')
        self.assertEqual(factura.arriendo, self.arriendo)
        self.assertEqual(factura.km_recorridos, 250)
        self.assertEqual(factura.tarifa_km, Decimal('500.00'))
        self.assertEqual(factura.subtotal, Decimal('125000.00'))
        self.assertEqual(factura.recargo, Decimal('12500.00'))
        self.assertEqual(factura.total, Decimal('137500.00'))

        self.arriendo.refresh_from_db()
        self.assertEqual(self.arriendo.estado, 'finalizado')
        self.assertEqual(self.arriendo.km_fin, 1250)
        self.assertEqual(self.arriendo.fecha_fin, fin)

    def test_vehiculo_liberado(self):
        services.finalizar_arriendo(
            self.arriendo,
            1250, 
            self.inicio + timedelta(days=10)
        )

        self.vehiculo.refresh_from_db()

        self.assertEqual(self.vehiculo.estado, 'disponible')
        self.assertEqual(self.vehiculo.km_actual, 1250)

    def test_sin_recargo_en_arriendo_corto(self):
        factura = services.finalizar_arriendo(
            self.arriendo,
            1100,
            self.inicio + timedelta(days=3)
        )

        self.assertEqual(factura.recargo, Decimal('0.00'))
        self.assertEqual(factura.total, Decimal('50000.00'))

    def test_no_se_puede_finalizar_dos_veces(self):
        fin = self.inicio + timedelta(days=2)
        services.finalizar_arriendo(self.arriendo, 1100, fin)

        with self.assertRaises(services.ArriendoError):
            services.finalizar_arriendo(self.arriendo, 1200, fin)

        self.assertEqual(Factura.objects.count(), 1)

    def test_no_se_puede_finalizar_arriendo_cancelado(self):
        self.arriendo.estado = 'cancelado'
        self.arriendo.save()

        with self.assertRaises(services.ArriendoError):
            services.finalizar_arriendo(self.arriendo, 1100, timezone.now())

    def test_numeracion_correlativa(self):
        fin = self.inicio + timedelta(days=2)
        f1 = services.finalizar_arriendo(self.arriendo, 1100, fin)

        a2 = services.crear_arriendo(
            self.cliente, 
            self.vehiculo,
            fecha_inicio=timezone.now() - timedelta(days=1),
        )

        f2 = services.finalizar_arriendo(a2, 1200, timezone.now())

        self.assertEqual(f1.numero, 'FAC-0001')
        self.assertEqual(f2.numero, 'FAC-0002')

# FORMULARIOS

class ArriendoFormTests(TestCase):
    def setUp(self):
        self.vehiculo = crear_vehiculo()
        self.cliente = crear_cliente()

    def test_formulario_valido(self):
        form = ArriendoForm({
            'cliente': self.cliente.pk,
            'vehiculo': self.vehiculo.pk,
            'fecha_inicio': '',
        })

        self.assertTrue(form.is_valid(), form.errors)

    def test_selector_excluye_clientes_inactivos(self):
        inactivo = crear_cliente(rut='11.111.111-1', estado='inactivo')
        form = ArriendoForm()

        self.assertIn(self.cliente, form.fields['cliente'].queryset)
        self.assertNotIn(inactivo, form.fields['cliente'].queryset)

    def test_selector_excluye_vehiculos_no_disponibles(self):
        arrendado = crear_vehiculo(patente='XYZ-999', estado='arrendado')
        form = ArriendoForm()

        self.assertIn(self.vehiculo, form.fields['vehiculo'].queryset)
        self.assertNotIn(arrendado, form.fields['vehiculo'].queryset)
        
    def test_rechaza_cliente_inactivo(self):
        inactivo = crear_cliente(rut='11.111.111-1', estado='inactivo')
        form = ArriendoForm({'cliente': inactivo.pk, 'vehiculo': self.vehiculo.pk})
        
        self.assertFalse(form.is_valid())
        self.assertIn('cliente', form.errors)


class FinalizarArriendoFormTests(TestCase):
    def setUp(self):
        self.vehiculo = crear_vehiculo()
        self.cliente = crear_cliente()

        self.arriendo = services.crear_arriendo(
            self.cliente,
            self.vehiculo,
            fecha_inicio=timezone.now() - timedelta(days=2)
        )

    def test_km_fin_menor_a_km_inicio(self):
        form = FinalizarArriendoForm(
            {'km_fin': 500, 'fecha_fin': texto_local(timezone.now())},
            instance=self.arriendo,
        )

        self.assertFalse(form.is_valid())
        self.assertIn('km_fin', form.errors)

    def test_fecha_fin_anterior_a_inicio(self):
        form = FinalizarArriendoForm(
            {
                'km_fin': 1100,
                'fecha_fin': texto_local(timezone.now() - timedelta(days=5)),
            },

            instance=self.arriendo,
        )

        self.assertFalse(form.is_valid())
        self.assertIn('fecha_fin', form.errors)

    def test_formulario_valido(self):
        form = FinalizarArriendoForm(
            {'km_fin': 1100, 'fecha_fin': texto_local(timezone.now())},
            instance=self.arriendo,
        )

        self.assertTrue(form.is_valid(), form.errors)

# VISTAS (FLUJO COMPLETO)

class ArriendoViewsTests(TestCase):
    def setUp(self):
        self.vehiculo = crear_vehiculo()
        self.cliente = crear_cliente()

    def test_paginas_de_lectura_responden(self):
        self.assertEqual(self.client.get(reverse('arriendos:lista')).status_code, 200)
        self.assertEqual(self.client.get(reverse('arriendos:crear')).status_code, 200)
        self.assertEqual(self.client.get(reverse('arriendos:facturas')).status_code, 200)

    def test_crear_arriendo_por_post(self):
        resp = self.client.post(
            reverse('arriendos:crear'),

            {
                'cliente': self.cliente.pk,
                'vehiculo': self.vehiculo.pk,
                'fecha_inicio': '',
            }
        )

        arriendo = Arriendo.objects.get()

        self.assertRedirects(
            resp,
            reverse('arriendos:detalle', args=[arriendo.pk]),
            fetch_redirect_response=False,
        )

        self.vehiculo.refresh_from_db()
        self.assertEqual(self.vehiculo.estado, 'arrendado')

    def test_crear_arriendo_con_vehiculo_no_disponible_muestra_error(self):
        self.vehiculo.estado = 'mantenimiento'
        self.vehiculo.save()

        resp = self.client.post(
            reverse('arriendos:crear'),

            {
                'cliente': self.cliente.pk,
                'vehiculo': self.vehiculo.pk,
                'fecha_inicio': '',
            }
        )

        self.assertEqual(resp.status_code, 200) # se vuelve a mostrar el form
        self.assertTrue(resp.context['form'].errors)
        self.assertEqual(Arriendo.objects.count(), 0)

    def test_finalizar_arriendo_por_post_genera_factura(self):
        arriendo = services.crear_arriendo(
            self.cliente,
            self.vehiculo,
            fecha_inicio=timezone.now() - timedelta(days=10),
        )

        resp = self.client.post(
            reverse('arriendos:finalizar', args=[arriendo.pk]),
            {'km_fin': 1250, 'fecha_fin': texto_local(timezone.now())},
        )

        factura = Factura.objects.get()

        self.assertRedirects(
            resp,
            reverse('arriendos:factura_detalle', args=[factura.pk]),
            fetch_redirect_response=False,
        )

        self.assertEqual(factura.recargo, Decimal('12500.00'))

    def test_finalizar_arriendo_ya_finalizado_redirige(self):
        arriendo = services.crear_arriendo(
            self.cliente,
            self.vehiculo,
            fecha_inicio=timezone.now() - timedelta(days=2),
        )

        services.finalizar_arriendo(arriendo, 1100, timezone.now())

        resp = self.client.get(reverse('arriendos:finalizar', args=[arriendo.pk]))

        self.assertRedirects(
            resp,
            reverse('arriendos:detalle', args=[arriendo.pk]),
            fetch_redirect_response=False,
        )

    def test_filtro_de_arriendos_por_estado(self):
        a1 = services.crear_arriendo(
            self.cliente,
            self.vehiculo,
            fecha_inicio=timezone.now() - timedelta(days=2),
        )

        services.finalizar_arriendo(a1, 1100, timezone.now())
        v2 = crear_vehiculo(patente='XYZ-999')
        a2 = services.crear_arriendo(self.cliente, v2)

        resp = self.client.get(reverse('arriendos:lista'), {'estado': 'activo'})
        
        self.assertEqual(list(resp.context['arriendos']), [a2])

    def test_detalle_de_factura_muestra_montos(self):
        arriendo = services.crear_arriendo(
            self.cliente,
            self.vehiculo,
            fecha_inicio=timezone.now() - timedelta(days=10),
        )

        factura = services.finalizar_arriendo(arriendo, 1250, timezone.now())

        resp = self.client.get(reverse('arriendos:factura_detalle', args=[factura.pk]))

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'FAC-0001')