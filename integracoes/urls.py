from django.urls import path
from . import views

app_name = 'integracoes'

urlpatterns = [
    path('ml/conectar/', views.ml_connect, name='ml_connect'),
    path('ml/callback/', views.ml_callback, name='ml_callback'),
    path('ml/sincronizar/', views.ml_sync_now, name='ml_sync_now'),
    path('ml/limpar/', views.ml_limpar, name='ml_limpar'),
    path('ml/sync/', views.ml_sync_cron, name='ml_sync_cron'),
]
