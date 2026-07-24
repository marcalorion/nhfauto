from django.contrib import admin
from django.utils.html import format_html
from .models import Carro, FotoCarro


class FotoCarroInline(admin.TabularInline):
    model = FotoCarro
    extra = 3
    fields = ('preview', 'imagem', 'legenda', 'ordem')
    readonly_fields = ('preview',)

    @admin.display(description='Prévia')
    def preview(self, obj):
        if obj and obj.imagem:
            return format_html(
                '<img src="{}" style="height:70px;border-radius:6px;object-fit:cover">',
                obj.imagem.url,
            )
        return '—'


@admin.register(Carro)
class CarroAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'ano_modelo', 'km', 'preco_fmt', 'destaque', 'vendido', 'ativo')
    list_filter = ('marca', 'cambio', 'combustivel', 'destaque', 'vendido', 'ativo')
    list_editable = ('destaque', 'vendido', 'ativo')
    search_fields = ('marca', 'modelo', 'versao')
    inlines = [FotoCarroInline]
    save_on_top = True
    fieldsets = (
        ('Identificação', {
            'fields': ('marca', 'modelo', 'versao', ('ano_fabricacao', 'ano_modelo'))
        }),
        ('Ficha técnica', {
            'fields': (('km', 'preco'), ('cambio', 'combustivel'), ('cor', 'portas', 'final_placa'))
        }),
        ('Descrição', {
            'fields': ('descricao', 'opcionais')
        }),
        ('Publicação', {
            'fields': (('destaque', 'vendido', 'ativo'),),
            'description': 'Desmarque "publicado no site" para esconder sem apagar. '
                           'Marque "destaque" para aparecer em posição de destaque na home.'
        }),
    )

    @admin.display(description='Preço', ordering='preco')
    def preco_fmt(self, obj):
        return f'R$ {obj.preco:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
