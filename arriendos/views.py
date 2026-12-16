from django.shortcuts import render

# Create your views here.

def lista_arriendos(request):
    return render(request, 'arriendos/lista.html')
