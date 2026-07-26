import json
from django.templatetags.static import static
from .models import ConfigSite


def _autodealer_ld(request, site):
    """Dados estruturados schema.org (AutoDealer) para o Google."""
    data = {
        '@context': 'https://schema.org',
        '@type': 'AutoDealer',
        'name': site.nome,
        'url': request.build_absolute_uri('/'),
        'image': request.build_absolute_uri(static('img/og-default.png')),
    }
    if site.logo:
        data['logo'] = request.build_absolute_uri(site.logo.url)
    if site.telefone:
        data['telephone'] = site.telefone
    if site.endereco:
        data['address'] = {
            '@type': 'PostalAddress',
            'streetAddress': site.endereco,
            'addressCountry': 'BR',
        }
    sameas = [u for u in (site.instagram, site.facebook) if u]
    if sameas:
        data['sameAs'] = sameas
    return json.dumps(data, ensure_ascii=False)


def site_config(request):
    site = ConfigSite.get()
    return {
        'site': site,
        'site_ld': _autodealer_ld(request, site),
    }
