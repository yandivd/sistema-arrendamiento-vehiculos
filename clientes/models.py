from django.apps import apps
from django.db import models
from django.urls import reverse


class ClienteQuerySet(models.QuerySet):
    def activos(self):
        """Lo usará el Módulo 3 para el selector de crear arriendo."""
        return self.filter(estado=Cliente.ACTIVO)


class Cliente(models.Model):
    ACTIVO = 'activo'
    INACTIVO = 'inactivo'

    TIPOS = [
        ('persona', 'Persona natural'),
        ('empresa', 'Empresa'),
    ]
    ESTADOS = [
        (ACTIVO, 'Activo'),
        (INACTIVO, 'Inactivo'),
    ]

    rut = models.CharField(max_length=12, unique=True)
    nombre = models.CharField(max_length=100)
    email = models.EmailField()
    telefono = models.CharField(max_length=20)
    direccion = models.CharField(max_length=200)
    tipo = models.CharField(max_length=10, choices=TIPOS)
    estado = models.CharField(max_length=10, choices=ESTADOS, default=ACTIVO)

    objects = ClienteQuerySet.as_manager()

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return f'{self.nombre} ({self.rut})'

    def get_absolute_url(self):
        return reverse('clientes:detalle', args=[self.pk])

    @property
    def esta_activo(self):
        return self.estado == self.ACTIVO

   
    @staticmethod
    def _modelo_arriendo():
        try:
            return apps.get_model('arriendos', 'Arriendo')
        except LookupError:
            return None

    def arriendos(self):
        Arriendo = self._modelo_arriendo()
        if Arriendo is None:
            return []
        return (Arriendo.objects.filter(cliente=self)
                .select_related('vehiculo', 'factura')
                .order_by('-fecha_inicio'))

    def arriendos_activos(self):
        Arriendo = self._modelo_arriendo()
        if Arriendo is None:
            return []
        return Arriendo.objects.filter(cliente=self, estado='activo')

    def tiene_arriendos_activos(self):
        Arriendo = self._modelo_arriendo()
        if Arriendo is None:
            return False
        return Arriendo.objects.filter(cliente=self, estado='activo').exists()