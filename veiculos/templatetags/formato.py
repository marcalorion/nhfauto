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
