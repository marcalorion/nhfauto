from django.contrib import admin
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from .models import Carro, FotoCarro


class OrigemFilter(admin.SimpleListFilter):
    title = 'origem'
    parameter_name = 'origem'

    def lookups(self, request, model_admin):
        return [('ml', 'Mercado Livre'), ('manual', 'Cadastro manual')]

    def queryset(self, request, queryset):
        if self.value() == 'ml':
            return queryset.exclude(ml_id='')
        if self.value() == 'manual':
            return queryset.filter(ml_id='')
        return queryset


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
    list_display = ('titulo', 'ano_modelo', 'km', 'preco_fmt', 'origem', 'destaque', 'vendido', 'ativo')
    list_filter = (OrigemFilter, 'marca', 'cambio', 'combustivel', 'destaque', 'vendido', 'ativo')
    list_editable = ('destaque', 'vendido', 'ativo')
    search_fields = ('marca', 'modelo', 'versao', 'ml_id')
    readonly_fields = ('ml_link',)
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
        ('Integração Mercado Livre', {
            'fields': ('ml_id', 'ml_link'),
            'description': 'Se este carro TAMBÉM está anunciado no Mercado Livre, cole aqui o '
                           'ID do anúncio (ex.: MLB1234567890) para vincular. Assim a '
                           'sincronização atualiza este carro em vez de criar uma cópia. '
                           'Deixe em branco para carros que só existem no site. '
                           'Atenção: em carros vindos do ML, os dados são sobrescritos a cada '
                           'sincronização — edite pelo Mercado Livre.',
        }),
    )

    @admin.display(description='Preço', ordering='preco')
    def preco_fmt(self, obj):
        return f'R$ {obj.preco:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')

    @admin.display(description='Origem')
    def origem(self, obj):
        if obj.ml_id:
            return mark_safe('<span style="color:#f2a900;font-weight:600">● Mercado Livre</span>')
        return mark_safe('<span style="color:#6b7482">● Manual</span>')

    @admin.display(description='Anúncio no Mercado Livre')
    def ml_link(self, obj):
        if obj and obj.ml_permalink:
            return format_html('<a href="{}" target="_blank" rel="noopener">Abrir anúncio ↗</a>',
                               obj.ml_permalink)
        return '— (sem vínculo com o Mercado Livre)'
