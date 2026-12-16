from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ClienteForm
from .models import Cliente


def lista_clientes(request):
    clientes = Cliente.objects.all()
    tipo = request.GET.get('tipo', '')
    estado = request.GET.get('estado', '')
    if tipo in dict(Cliente.TIPOS):
        clientes = clientes.filter(tipo=tipo)
    if estado in dict(Cliente.ESTADOS):
        clientes = clientes.filter(estado=estado)
    return render(request, 'clientes/lista.html', {
        'clientes': clientes,
        'tipos': Cliente.TIPOS,
        'estados': Cliente.ESTADOS,
        'tipo_sel': tipo,
        'estado_sel': estado,
    })


def detalle_cliente(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    return render(request, 'clientes/detalle.html', {
        'cliente': cliente,
        'arriendos': list(cliente.arriendos())[:5],
        'tiene_activos': cliente.tiene_arriendos_activos(),
    })


def crear_cliente(request):
    if request.method == 'POST':
        form = ClienteForm(request.POST)
        if form.is_valid():
            cliente = form.save()
            messages.success(request, f'Cliente "{cliente.nombre}" creado correctamente.')
            return redirect('clientes:detalle', pk=cliente.pk)
    else:
        form = ClienteForm()
    return render(request, 'clientes/form.html', {'form': form, 'titulo': 'Nuevo cliente'})


def editar_cliente(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    if request.method == 'POST':
        form = ClienteForm(request.POST, instance=cliente)
        if form.is_valid():
            form.save()
            messages.success(request, 'Cliente actualizado correctamente.')
            return redirect('clientes:detalle', pk=cliente.pk)
    else:
        form = ClienteForm(instance=cliente)
    return render(request, 'clientes/form.html', {
        'form': form, 'cliente': cliente, 'titulo': f'Editar cliente: {cliente.nombre}',
    })


def desactivar_cliente(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    bloqueado = cliente.tiene_arriendos_activos()

    if request.method == 'POST':
        if bloqueado:
            messages.error(request, 'No se puede desactivar un cliente con arriendos activos.')
        elif not cliente.esta_activo:
            messages.info(request, 'El cliente ya estaba inactivo.')
            return redirect('clientes:detalle', pk=cliente.pk)
        else:
            cliente.estado = Cliente.INACTIVO
            cliente.save(update_fields=['estado'])
            messages.success(request, f'Cliente "{cliente.nombre}" desactivado.')
            return redirect('clientes:lista')

    return render(request, 'clientes/confirmar_desactivar.html', {
        'cliente': cliente,
        'bloqueado': bloqueado,
        'arriendos_activos': cliente.arriendos_activos(),
    })


def historial_cliente(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    return render(request, 'clientes/historial.html', {
        'cliente': cliente,
        'arriendos': cliente.arriendos(),
    })