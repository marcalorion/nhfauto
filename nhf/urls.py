from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

admin.site.site_header = 'NHF Automóveis · Painel'
admin.site.site_title = 'NHF Automóveis'
admin.site.index_title = 'Gerenciar estoque e site'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('integracoes/', include('integracoes.urls')),
    path('', include('veiculos.urls')),
]

# Em desenvolvimento (DEBUG) serve os arquivos de mídia pelo runserver
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
