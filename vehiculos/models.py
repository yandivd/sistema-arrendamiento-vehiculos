from django.db import models
from django.db.models import Q


class Vehiculo(models.Model):
    ESTADOS = [
        ('disponible', 'Disponible'),
        ('arrendado', 'Arrendado'),
        ('mantenimiento', 'Mantenimiento'),
    ]
    TIPOS = [
        ('sedan', 'Sedán'),
        ('camioneta', 'Camioneta'),
        ('furgon', 'Furgón'),
    ]

    patente = models.CharField(max_length=10, unique=True)
    marca = models.CharField(max_length=50)
    modelo = models.CharField(max_length=50)
    anio = models.PositiveIntegerField()
    tipo = models.CharField(max_length=20, choices=TIPOS)
    capacidad = models.PositiveIntegerField()
    km_inicial = models.PositiveIntegerField(default=0)
    km_actual = models.PositiveIntegerField(default=0)
    tarifa_km = models.DecimalField(max_digits=10, decimal_places=2)
    estado = models.CharField(
        max_length=20,
        choices=ESTADOS,
        default='disponible',
        db_index=True,
    )

    class Meta:
        ordering = ['patente']
        verbose_name = 'Vehículo'
        verbose_name_plural = 'Vehículos'
        constraints = [
            models.CheckConstraint(
                condition=Q(tarifa_km__gt=0),
                name='vehiculo_tarifa_km_positiva',
            ),
        ]

    def __str__(self):
        return f'{self.patente} - {self.marca} {self.modelo}'