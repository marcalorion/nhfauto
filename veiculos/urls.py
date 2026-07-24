from django.urls import path
from . import views

app_name = 'veiculos'

urlpatterns = [
    path('', views.home, name='home'),
    path('carro/<slug:slug>/', views.detalhe, name='detalhe'),
]
