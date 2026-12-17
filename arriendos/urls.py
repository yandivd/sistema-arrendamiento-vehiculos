from django.urls import path
from . import views

app_name = 'arriendos'

urlpatterns = [
    path('', views.lista_arriendos, name='lista'),
    path('nuevo/', views.crear_arriendo, name='crear'),
    path('<int:pk>/', views.detalle_arriendo, name='detalle'),
    path('<int:pk>/finalizar/', views.finalizar_arriendo, name='finalizar'),
    path('facturas/', views.lista_facturas, name='facturas'),
    path('facturas/<int:pk>/', views.detalle_factura, name='factura_detalle'),
]
