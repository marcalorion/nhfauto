import json
from django.shortcuts import get_object_or_404, render
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Carro


def _carro_ld(request, carro):
    """Dados estruturados schema.org (Car + Offer) para o Google."""
    fotos = [request.build_absolute_uri(f.imagem.url) for f in carro.fotos.all()[:6]]
    data = {
        '@context': 'https://schema.org',
        '@type': 'Car',
        'name': carro.titulo,
        'brand': {'@type': 'Brand', 'name': carro.marca},
        'model': carro.modelo,
        'vehicleModelDate': str(carro.ano_modelo),
        'productionDate': str(carro.ano_fabricacao),
        'mileageFromOdometer': {'@type': 'QuantitativeValue', 'value': carro.km, 'unitCode': 'KMT'},
        'fuelType': carro.get_combustivel_display(),
        'vehicleTransmission': carro.get_cambio_display(),
        'url': request.build_absolute_uri(carro.get_absolute_url()),
        'offers': {
            '@type': 'Offer',
            'price': str(carro.preco),
            'priceCurrency': 'BRL',
            'availability': ('https://schema.org/SoldOut' if carro.vendido
                             else 'https://schema.org/InStock'),
            'url': request.build_absolute_uri(carro.get_absolute_url()),
        },
    }
    if fotos:
        data['image'] = fotos
    if carro.cor:
        data['color'] = carro.cor
    if carro.descricao:
        data['description'] = carro.descricao[:500]
    return json.dumps(data, ensure_ascii=False)


def home(request):
    qs = Carro.objects.filter(ativo=True).prefetch_related('fotos')

    busca = request.GET.get('q', '').strip()
    marca = request.GET.get('marca', '').strip()
    cambio = request.GET.get('cambio', '').strip()
    ordenar = request.GET.get('ordenar', '').strip()

    if busca:
        qs = qs.filter(
            Q(marca__icontains=busca) | Q(modelo__icontains=busca) | Q(versao__icontains=busca)
        )
    if marca:
        qs = qs.filter(marca__iexact=marca)
    if cambio:
        qs = qs.filter(cambio=cambio)

    if ordenar == 'menor_preco':
        qs = qs.order_by('vendido', 'preco')
    elif ordenar == 'maior_preco':
        qs = qs.order_by('vendido', '-preco')
    elif ordenar == 'menor_km':
        qs = qs.order_by('vendido', 'km')
    elif ordenar == 'mais_novo':
        qs = qs.order_by('vendido', '-ano_modelo')
    else:
        qs = qs.order_by('vendido', '-destaque', '-criado_em')

    paginator = Paginator(qs, 12)
    page = paginator.get_page(request.GET.get('pagina'))

    marcas = (
        Carro.objects.filter(ativo=True)
        .values_list('marca', flat=True)
        .distinct()
        .order_by('marca')
    )

    querystring = request.GET.copy()
    querystring.pop('pagina', None)

    return render(request, 'veiculos/home.html', {
        'page': page,
        'marcas': marcas,
        'cambios': Carro.Cambio.choices,
        'filtros': {'q': busca, 'marca': marca, 'cambio': cambio, 'ordenar': ordenar},
        'querystring': querystring.urlencode(),
        'total': paginator.count,
    })


def detalhe(request, slug):
    carro = get_object_or_404(
        Carro.objects.prefetch_related('fotos').filter(ativo=True),
        slug=slug,
    )
    relacionados = (
        Carro.objects.filter(ativo=True, vendido=False)
        .exclude(pk=carro.pk)
        .prefetch_related('fotos')[:3]
    )
    return render(request, 'veiculos/detalhe.html', {
        'carro': carro,
        'relacionados': relacionados,
        'carro_ld': _carro_ld(request, carro),
    })
