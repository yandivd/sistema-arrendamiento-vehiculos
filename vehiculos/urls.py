from django.urls import path

from . import views

app_name = 'vehiculos'

urlpatterns = [
    path('', views.lista_vehiculos, name='lista'),
    path('disponibles/', views.vehiculos_disponibles, name='disponibles'),
    path('nuevo/', views.crear_vehiculo, name='crear'),
    path('<int:pk>/', views.detalle_vehiculo, name='detalle'),
    path('<int:pk>/editar/', views.editar_vehiculo, name='editar'),
    path('<int:pk>/eliminar/', views.eliminar_vehiculo, name='eliminar'),
]