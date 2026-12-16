from django.urls import path
from . import views

app_name = 'arriendos'

urlpatterns = [
    path('', views.lista_arriendos, name='lista'),
]
