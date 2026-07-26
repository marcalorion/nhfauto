from django import template

register = template.Library()


@register.filter
def moeda(valor):
    """Formata um número como R$ 45.900,00 (padrão pt-BR)."""
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return valor
    s = f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    return f'R$ {s}'


@register.filter
def numero(valor):
    """Formata inteiro com separador de milhar: 45000 -> 45.000."""
    try:
        v = int(valor)
    except (TypeError, ValueError):
        return valor
    return f'{v:,}'.replace(',', '.')


@register.filter
def cl(url, opts):
    """Insere transformações do Cloudinary na URL (ex.: 'f_auto,q_auto,w_640').
    f_auto = melhor formato (WebP/AVIF), q_auto = qualidade automática.
    Se não for URL do Cloudinary (ex.: mídia local em dev), devolve sem alterar."""
    if url and 'res.cloudinary.com' in url and '/upload/' in url:
        return url.replace('/upload/', f'/upload/{opts}/', 1)
    return url
