from django.shortcuts import get_object_or_404, render
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Carro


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
    })
