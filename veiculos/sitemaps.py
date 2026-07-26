from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from .models import Carro


class CarroSitemap(Sitemap):
    changefreq = 'daily'
    priority = 0.8

    def items(self):
        return Carro.objects.filter(ativo=True)

    def lastmod(self, obj):
        return obj.atualizado_em

    def location(self, obj):
        return obj.get_absolute_url()


class PaginasSitemap(Sitemap):
    changefreq = 'daily'
    priority = 1.0

    def items(self):
        return ['veiculos:home']

    def location(self, item):
        return reverse(item)
