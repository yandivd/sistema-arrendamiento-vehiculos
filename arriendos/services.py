from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.utils import timezone

# Waiting for vehiculos app
#from vehiculos.models import Vehiculo
from .models import Arriendo, Factura

DOS_DECIMALES = Decimal('0.01')
TASA_RECARGO = Decimal('0.10')
UMBRAL_RECARGO = timedelta(days=7)

# ArriendoError is a single exception type. Views and forms will catch it and show str(e) as 
# a message, so the services never need to know about HTTP.
class ArriendoError(Exception):
    """Error de regla de negocio. El mensaje se puede mostrar al usuario"""

def _redondear(valor):
    return Decimal(valor).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)

# CÁLCULOS PUROS(no tocan la base de datos)

# calcular_montos takes a timedelta, not a number of days. I changed it from my earlier sketch. 
# (fecha_fin - fecha_inicio). days would drop partial days, so 7 days and 5 hours wouldn't get 
# the surcharge. With duracion > timedelta(days=7), 
# exactly 7 days has no surcharge and anything beyond it does.
def calcular_montos(km_recorridos, tarifa_km, duracion):
    """Devuelve (subtotal, recargo, total) como Decimal con 2 decimales. 'duración' es un timedelta. 
    Recargo del 10% si dura más de 7 días."""

    subtotal = _redondear(Decimal(km_recorridos) * Decimal(tarifa_km))

    if duración > UMBRAL_RECARGO:
        recargo = _redondear(subtotal * TASA_RECARGO)
    else:
        recargo = Decimal('0.00')

    total = subtotal + recargo
    return subtotal, recargo, total

def generar_numero_factura():
    """FAC-0001, FAC-0002, ... basado en la última factura creada."""

    ultima = Factura.objects.order_by('-id').first()
    siguiente = 1

    if ultima:
        try:
            siguiente = int(ultima.numero.split('-')[1]) + 1
        except (IndexError, ValueError):
            siguiente = ultima.pk + 1

    # FAC-0001 style, taken from the last invoice. The unique=True on numero is the 
    # safety net if two invoices ever collide.
    return f'FAC-{siguiente:04d}'

# OPERACIONES

#Wating for vehiculo app
# @transaction.atomic: if anything fails midway (for example the invoice creation), 
# the vehicle and arriendo changes roll back too.
@transaction.atomic
def crear_arriendo(cliente, vehiculo, fecha_inicio=None):
    ...
    # Releemos el vehiculo bloqueando la fila para evitar doble arriendo

    # # select_for_update() locks the row inside the transaction, which prevents two simultaneous 
    # # requests from renting the same vehicle or finalizing the same arriendo. SQLite ignores it, 
    # # so it's harmless in development and useful on PostgreSQL or MySQL.
    # vehiculo = Vehiculo.objects.select_for_update().get(pk=vehiculo.pk)

    # if vehiculo.estado != 'disponible':
    #    raise ArriendoError('El vehículo no está disponible para arriendo.')

    # if cliente.estado != 'activo':
    #    raise ArriendoError('El cliente está inactivo y no puede arrendar.')

    # arriendo = Arriendo.objects.create(
    #    cliente=cliente,
    #    vehiculo=vehiculo,
    #    fecha_inicio=fecha_inicio or timezone.now(),
    #    km_inicio=vehiculo.km_actual,
    # )

    # vehiculo.estado = 'arrendado'
    # vehiculo.save(update_fields=['estado'])
    
    # return arriendo

@transaction.atomic
def finalizar_arriendo(arriendo, km_fin, fecha_fin):
    ...
    # Releemos el arriendo bloqueándolo para evitar finalizarlo dos veces
    # arriendo = (
    #     Arriendo.objects.select_for_update()
    #     .select_related('vehiculo', 'cliente')
    #     .get(pk=arriendo.pk)
    # )

    # if arriendo.estado == 'finalizado':
    #     raise ArriendoError('El arriendo ya fue finalizado.')
    
    # if arriendo.estado != 'activo':
    #     raise ArriendoError('Solo se puede finalizar un arriendo activo.')

    # if km_fin < arriendo.km_inicio:
    #     raise ArriendoError('La fecha de finalización no puede ser anterior a la de inicio.')

    # vehiculo = arriendo.vehiculo
    # km_recorridos = km_fin - arriendo.km_inicio
    # duracion = fecha_fin - arriendo.fecha_inicio
    # subtotal, recargo, total = calcular_montos(km_recorridos, vehiculo.tarifa_km, duracion)

    # factura = Factura.objects.create(
    #     numero=generar_numero_factura(),
    #     arriendo =arriendo,
    #     km_recorridos=km_recorridos,
    # # tarifa_km is copied from the vehicle at finalization time
    #     tarifa_km=vehiculo.tarifa_km,
    #     subtotal=subtotal,
    #     recargo=recargo,
    #     total=total,
    # )

    # arriendo.km_fin = km_fin
    # arriendo.fecha_fin = fecha_fin
    # arriendo.estado = 'finalizado'
    # arriendo.save(update_fields=['km_fin', 'fecha_fin', 'estado'])

    # vehiculo.estado = 'disponible'
    # vehiculo.km_actual = km_fin
    # vehiculo.save(update_fields=['estado', 'km_actual'])

    # return factura



