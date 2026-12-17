from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect

from . import services

from .forms import (
    ArriendoFiltroForm,
    ArriendoForm,
    FacturaFiltroForm,
    FinalizarArriendoForm,
)

from .models import Arriendo, Factura

# ARRIENDOS

def lista_arriendos(request):
    arriendos = Arriendo.objects.select_related('cliente', 'vehiculo')
    filtro_form = ArriendoFiltroForm(request.GET or None)

    if filtro_form.is_valid():
        datos = filtro_form.cleaned_data

        if datos['cliente']:
            arriendos = arriendos.filter(cliente=datos['cliente'])

        if datos['vehiculo']:
            arriendos = arriendos.filter(vehiculo=datos['vehiculo'])
        
        if datos['estado']:
            arriendos = arriendos.filter(estado=datos['estado'])

    return render(
        request,
        'arriendos/lista.html',

        {
            'arriendos': arriendos,
            'filtro_form': filtro_form,
        }
    )

def detalle_arriendo(request, pk):
    arriendo = get_object_or_404(
        Arriendo.objects.select_related('cliente', 'vehiculo'),
        pk=pk
    )

    factura = Factura.objects.filter(arriendo=arriendo).first()

    return render(
        request, 
        'arriendos/detalle.html',
        
        {
            'arriendo': arriendo,
            'factura': factura,
        }
    )

def crear_arriendo(request):
    if request.method == 'POST':
        form = ArriendoForm(request.POST)

        if form.is_valid():
            try:
                arriendo = services.crear_arriendo(
                    cliente=form.cleaned_data['cliente'],
                    vehiculo=form.cleaned_data['vehiculo'],
                    fecha_inicio=form.cleaned_data['fecha_inicio']
                )

            except services.ArriendoError as e:
                form.add_error(None, str(e))
            
            else: 
                messages.success(request, f'Arriendo #{arriendo.pk} creado correctamente.')
                return redirect('arriendos:detalle', pk=arriendo.pk)

    else:
        form = ArriendoForm();

    return render(request, 'arriendos/form.html', {'form': form})

def finalizar_arriendo(request, pk):
    arriendo = get_object_or_404(
        Arriendo.objects.select_related('cliente', 'vehiculo'),
        pk=pk
    )

    if arriendo.estado != 'activo':
        messages.error(request, 'Este arriendo ya no está activo y no se puede finalizar.')
        return redirect('arriendos:detalle', pk=arriendo.pk)

    if request.method == 'POST':
        form = FinalizarArriendoForm(request.POST, instance=arriendo)

        if form.is_valid():
            try:
                factura = services.finalizar_arriendo(
                    arriendo,
                    km_fin=form.cleaned_data['km_fin'],
                    fecha_fin=form.cleaned_data['fecha_fin']
                )
            
            except services.ArriendoError as e:
                form.add_error(None, str(e))
            
            else: 
                messages.success(
                    request,
                    f'Arriendo finalizado. Factura {factura.numero} generada.'
                )

                return redirect('arriendos:factura_detalle', pk=factura.pk)

        else:
            form = FinalizarArriendoForm(instance=arriendo)

        return render(
            reuqest, 
            'arriendos/finalizar.html',

            {
                'form': form,
                'arriendo': arriendo,
            }
        )

# FACTURAS

def lista_facturas(request):
    facturas = Factura.objects.select_related(
        'arriendo__cliente',
        'arriendo__vehiculo'
    )

    filtro_form = FacturaFiltroForm(request.GET or None)

    if filtro_form.is_valid():
        datos = filtro_form.cleaned_data
        
        if datos['cliente']:
            facturas = facturas.filter(arriendo__cliente=datos['cliente'])

        if datos['fecha_desde']:
            facturas = facturas.filter(fecha_emision__date__gte=datos['fecha_desde'])

        if datos['fecha_hasta']:
            facturas = facturas.filter(fecha_emision__date__lte=datos['fecha_hasta'])

    return render(
        request, 
        'arriendos/facturas_lista.html',

        {
        'facturas': facturas,
        'filtro_form': filtro_form,
        }
    )

def detalle_factura(request, pk):
    factura = get_object_or_404(
        Factura.objects.select_related('arriendo__cliente', 'arriendo__vehiculo'),
        pk=pk,
    )

    return render(
        request,
        'arriendos/factura_detalle.html',

        {
            'factura': factura,
            'arriendo': factura.arriendo,
        }
    )