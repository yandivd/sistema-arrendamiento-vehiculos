from django.contrib import admin
from .models import Arriendo, Factura

# Register your models here.

@admin.register(Arriendo)
class ArriendoAdmin(admin.ModelAdmin):
    # Waiting for vehiculo and cliente migrations.
    #list_display = ('id', 'cliente', 'vehiculo', 'estado', 'fecha_inicio', 'fecha_fin')
    list_display = ('id', 'estado', 'fecha_inicio', 'fecha_fin')
    list_filter = ('estado',)


@admin.register(Factura)
class FacturaAdmin(admin.ModelAdmin):
    list_display = ('numero', 'arriendo', 'km_recorridos', 'subtotal', 'recargo', 'total')
    readonly_fields = ('fecha_emision',)


