from django.db import models

# Create your models here.

class Arriendo(models.Model):
    ESTADOS = [
        ('activo', 'Activo'),
        ('finalizado', 'Finalizado'),
        ('cancelado', 'Cancelado'),
    ]

    # Whating for vehiculo and cliente, migrations.
    #cliente = models.ForeignKey('clientes.Cliente', on_delete=models.PROTECT)
    #vehiculo = models.ForeignKey('vehiculos.Vehiculo', on_delete=models.PROTECT)

    # fecha_fin and km_fin are nullable because an active arriendo doesn't have them yet.
    fecha_inicio = models.DateTimeField()
    fecha_fin = models.DateTimeField(null=True, blank=True)

    km_inicio = models.PositiveIntegerField()
    km_fin = models.PositiveIntegerField(null=True, blank=True)
    
    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default='activo',
    )

    class Meta:
        ordering = ['-fecha_inicio']

    # Whating for vehiculo and cliente, migrations.
    #def __str__(self):
    #    return f'Arriendo #{self.pk} - {self.vehiculo} / {self.cliente}'

class Factura(models.Model):
    numero = models.CharField(max_length=20, unique=True)
    arriendo = models.OneToOneField(Arriendo, on_delete=models.PROTECT)
    km_recorridos = models.PositiveIntegerField()

    # Factura.tarifa_km is a copy of the vehicle's rate at the time of finalizing. That's intentional: if A later changes the vehicle's rate, old invoices must not change.
    tarifa_km = models.DecimalField(max_digits=10, decimal_places=2)

    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    recargo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    fecha_emision = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_emision']

    def __str__(self):
        return self.numero
