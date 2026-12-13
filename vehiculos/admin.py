from django.contrib import admin

from .models import Vehiculo


@admin.register(Vehiculo)
class VehiculoAdmin(admin.ModelAdmin):
    list_display = ('patente', 'marca', 'modelo', 'tipo', 'estado', 'km_actual', 'tarifa_km')
    list_filter = ('estado', 'tipo')
    search_fields = ('patente', 'marca', 'modelo')