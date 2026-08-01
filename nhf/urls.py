from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from core.views import healthz, ping, robots_txt
from veiculos.sitemaps import CarroSitemap, PaginasSitemap

admin.site.site_header = 'NHF Automóveis · Painel'
admin.site.site_title = 'NHF Automóveis'
admin.site.index_title = 'Gerenciar estoque e site'

sitemaps = {'carros': CarroSitemap, 'paginas': PaginasSitemap}

urlpatterns = [
    path('admin/', admin.site.urls),
    path('healthz/', healthz, name='healthz'),
    path('up/', ping, name='ping'),
    path('robots.txt', robots_txt),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),
    path('integracoes/', include('integracoes.urls')),
    path('', include('veiculos.urls')),
]

# Em desenvolvimento (DEBUG) serve os arquivos de mídia pelo runserver
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
