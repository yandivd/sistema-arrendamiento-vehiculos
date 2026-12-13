from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from .forms import VehiculoForm
from .models import Vehiculo


def tiene_arriendos_activos(vehiculo):
    # Provisional: se cambia cuando exista el modelo Arriendo (Módulo 3).
    return False


def lista_vehiculos(request):
    vehiculos = Vehiculo.objects.all()
    estado = request.GET.get('estado', '')
    tipo = request.GET.get('tipo', '')
    if estado:
        vehiculos = vehiculos.filter(estado=estado)
    if tipo:
        vehiculos = vehiculos.filter(tipo=tipo)
    return render(request, 'vehiculos/lista.html', {
        'vehiculos': vehiculos,
        'estados': Vehiculo.ESTADOS,
        'tipos': Vehiculo.TIPOS,
        'estado_sel': estado,
        'tipo_sel': tipo,
        'titulo': 'Vehículos',
    })


def vehiculos_disponibles(request):
    vehiculos = Vehiculo.objects.filter(estado='disponible')
    return render(request, 'vehiculos/lista.html', {
        'vehiculos': vehiculos,
        'titulo': 'Vehículos disponibles',
    })


def detalle_vehiculo(request, pk):
    vehiculo = get_object_or_404(Vehiculo, pk=pk)
    return render(request, 'vehiculos/detalle.html', {'vehiculo': vehiculo})


def crear_vehiculo(request):
    if request.method == 'POST':
        form = VehiculoForm(request.POST)
        if form.is_valid():
            vehiculo = form.save()
            messages.success(request, 'Vehículo creado correctamente.')
            return redirect('vehiculos:detalle', pk=vehiculo.pk)
    else:
        form = VehiculoForm()
    return render(request, 'vehiculos/form.html', {
        'form': form,
        'titulo': 'Nuevo vehículo',
    })


def editar_vehiculo(request, pk):
    vehiculo = get_object_or_404(Vehiculo, pk=pk)
    if request.method == 'POST':
        form = VehiculoForm(request.POST, instance=vehiculo)
        if form.is_valid():
            form.save()
            messages.success(request, 'Vehículo actualizado correctamente.')
            return redirect('vehiculos:detalle', pk=vehiculo.pk)
    else:
        form = VehiculoForm(instance=vehiculo)
    return render(request, 'vehiculos/form.html', {
        'form': form,
        'titulo': 'Editar vehículo',
    })


def eliminar_vehiculo(request, pk):
    vehiculo = get_object_or_404(Vehiculo, pk=pk)
    bloqueado = tiene_arriendos_activos(vehiculo)
    if request.method == 'POST':
        if bloqueado:
            messages.error(
                request,
                'No se puede eliminar un vehículo con arriendos activos.',
            )
        else:
            vehiculo.delete()
            messages.success(request, 'Vehículo eliminado correctamente.')
            return redirect('vehiculos:lista')
    return render(request, 'vehiculos/confirmar_eliminar.html', {
        'vehiculo': vehiculo,
        'bloqueado': bloqueado,
    })