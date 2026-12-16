from datetime import timedelta
from unittest import skipUnless

from django.apps import apps
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import ClienteForm
from .models import Cliente
from .validators import calcular_dv, formatear_rut, rut_es_valido

RUT_OK = '12.345.678-5'
RUT_OK_2 = '11.111.111-1'


def datos_cliente(**extra):
    datos = {
        'rut': RUT_OK, 'nombre': 'Ana Pérez', 'email': 'ana@example.com',
        'telefono': '+56 9 1234 5678', 'direccion': 'Calle 1 #23',
        'tipo': 'persona', 'estado': 'activo',
    }
    datos.update(extra)
    return datos


def crear_cliente(**extra):
    datos = datos_cliente(**extra)
    return Cliente.objects.create(**datos)


# Las pruebas que dependen del Módulo 3 / Módulo 1 se omiten si aún no existen.
def _modulos_listos():
    try:
        apps.get_model('arriendos', 'Arriendo')
        apps.get_model('vehiculos', 'Vehiculo')
        return True
    except LookupError:
        return False


def crear_arriendo(cliente, estado='activo', patente='ABCD12'):
    Vehiculo = apps.get_model('vehiculos', 'Vehiculo')
    Arriendo = apps.get_model('arriendos', 'Arriendo')
    vehiculo = Vehiculo.objects.create(
        patente=patente, marca='Toyota', modelo='Yaris', anio=2022, tipo='sedan',
        capacidad=5, km_inicial=0, km_actual=1000, tarifa_km='500.00',
    )
    return Arriendo.objects.create(
        cliente=cliente, vehiculo=vehiculo, fecha_inicio=timezone.now() - timedelta(days=2),
        km_inicio=1000, estado=estado,
    )


class ValidadorRutTests(TestCase):
    def test_rut_valido(self):
        self.assertTrue(rut_es_valido(RUT_OK))
        self.assertTrue(rut_es_valido('123456785'))      # sin formato
        self.assertTrue(rut_es_valido(RUT_OK_2))

    def test_rut_invalido(self):
        self.assertFalse(rut_es_valido('12.345.678-9'))  # dígito verificador incorrecto
        self.assertFalse(rut_es_valido('abc'))
        self.assertFalse(rut_es_valido(''))

    def test_digito_verificador_k_y_cero(self):
        self.assertEqual(calcular_dv('5126663'), '3')
        self.assertEqual(calcular_dv('6'), 'K')
        self.assertEqual(calcular_dv('14'), '0')
        self.assertTrue(rut_es_valido('6-K'))
        self.assertTrue(rut_es_valido('14-0'))

    def test_formateo(self):
        self.assertEqual(formatear_rut('123456785'), '12.345.678-5')
        self.assertEqual(formatear_rut('11111111-1'), '11.111.111-1')


class ClienteFormTests(TestCase):
    def test_rut_invalido(self):
        form = ClienteForm(datos_cliente(rut='12.345.678-9'))
        self.assertFalse(form.is_valid())
        self.assertIn('rut', form.errors)

    def test_email_invalido(self):
        form = ClienteForm(datos_cliente(email='no-es-un-correo'))
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_rut_duplicado_aunque_cambie_el_formato(self):
        crear_cliente()
        form = ClienteForm(datos_cliente(rut='123456785', nombre='Otra persona'))
        self.assertFalse(form.is_valid())
        self.assertIn('rut', form.errors)

    def test_editar_no_choca_con_su_propio_rut(self):
        cliente = crear_cliente()
        form = ClienteForm(datos_cliente(nombre='Ana P.'), instance=cliente)
        self.assertTrue(form.is_valid(), form.errors)

    def test_rut_se_guarda_normalizado(self):
        form = ClienteForm(datos_cliente(rut='123456785'))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().rut, '12.345.678-5')


class ClienteVistasTests(TestCase):
    def test_crear_cliente_valido(self):
        resp = self.client.post(reverse('clientes:crear'), datos_cliente())
        self.assertEqual(Cliente.objects.count(), 1)
        self.assertRedirects(resp, reverse('clientes:detalle', args=[Cliente.objects.get().pk]))

    def test_lista_filtrada(self):
        crear_cliente()
        crear_cliente(rut=RUT_OK_2, nombre='Empresa SA', tipo='empresa', estado='inactivo')
        resp = self.client.get(reverse('clientes:lista'), {'tipo': 'empresa', 'estado': 'inactivo'})
        self.assertEqual([c.nombre for c in resp.context['clientes']], ['Empresa SA'])

    def test_desactivar_sin_arriendos(self):
        cliente = crear_cliente()
        self.client.post(reverse('clientes:desactivar', args=[cliente.pk]))
        cliente.refresh_from_db()
        self.assertEqual(cliente.estado, 'inactivo')   # no se borra
        self.assertEqual(Cliente.objects.count(), 1)

    def test_activos_excluye_inactivos(self):
        crear_cliente()
        crear_cliente(rut=RUT_OK_2, estado='inactivo')
        self.assertEqual(Cliente.objects.activos().count(), 1)

    def test_historial_sin_arriendos(self):
        cliente = crear_cliente()
        resp = self.client.get(reverse('clientes:historial', args=[cliente.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'no tiene arriendos')


@skipUnless(_modulos_listos(), 'Requiere los módulos Vehículos y Arriendos implementados.')
class ClienteConArriendosTests(TestCase):
    def test_desactivacion_bloqueada_con_arriendo_activo(self):
        cliente = crear_cliente()
        crear_arriendo(cliente, estado='activo')
        resp = self.client.post(reverse('clientes:desactivar', args=[cliente.pk]))
        cliente.refresh_from_db()
        self.assertEqual(cliente.estado, 'activo')
        self.assertContains(resp, 'arriendos activos')

    def test_edicion_no_permite_desactivar_con_arriendo_activo(self):
        cliente = crear_cliente()
        crear_arriendo(cliente, estado='activo')
        form = ClienteForm(datos_cliente(estado='inactivo'), instance=cliente)
        self.assertFalse(form.is_valid())
        self.assertIn('estado', form.errors)

    def test_desactivar_permitido_con_arriendo_finalizado(self):
        cliente = crear_cliente()
        crear_arriendo(cliente, estado='finalizado')
        self.client.post(reverse('clientes:desactivar', args=[cliente.pk]))
        cliente.refresh_from_db()
        self.assertEqual(cliente.estado, 'inactivo')

    def test_historial_muestra_arriendos(self):
        cliente = crear_cliente()
        crear_arriendo(cliente, estado='finalizado')
        resp = self.client.get(reverse('clientes:historial', args=[cliente.pk]))
        self.assertEqual(len(resp.context['arriendos']), 1)
