from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from .models import MercadoLivreConfig


@admin.register(MercadoLivreConfig)
class MercadoLivreConfigAdmin(admin.ModelAdmin):
    readonly_fields = ('status', 'acoes', 'redirect_uri_info', 'cron_info',
                       'ultima_sincronizacao', 'ultimo_resultado')
    fieldsets = (
        ('1. Credenciais do app (developers.mercadolivre.com.br)', {
            'fields': ('client_id', 'client_secret', 'redirect_uri_info'),
            'description': 'Crie um app no Mercado Livre e cole aqui o App ID e o Client Secret.',
        }),
        ('2. Conexão', {'fields': ('status', 'acoes', 'seller_id')}),
        ('3. Sincronização', {
            'fields': ('importar_como_ativo', 'ultima_sincronizacao', 'ultimo_resultado', 'cron_info'),
        }),
    )

    def has_add_permission(self, request):
        return not MercadoLivreConfig.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description='Status')
    def status(self, obj):
        if obj and obj.conectado:
            estado = 'token válido' if obj.token_valido else 'token expira e será renovado no próximo uso'
            return format_html('<b style="color:#1a9e4b">✓ Conectado</b> (vendedor {}) — {}',
                               obj.seller_id, estado)
        return mark_safe('<b style="color:#c0392b">✗ Não conectado</b>')

    @admin.display(description='Ações')
    def acoes(self, obj):
        if not obj or not obj.pk:
            return 'Salve as credenciais primeiro.'
        conectar = reverse('integracoes:ml_connect')
        sincronizar = reverse('integracoes:ml_sync_now')
        botoes = format_html(
            '<a class="button" href="{}">🔗 Conectar ao Mercado Livre</a>', conectar)
        if obj.conectado:
            botoes = format_html(
                '{} &nbsp; <a class="button" style="background:#1a9e4b" href="{}">⟳ Sincronizar agora</a>',
                botoes, sincronizar)
        return botoes

    @admin.display(description='Redirect URI (registre esta URL no app do ML)')
    def redirect_uri_info(self, obj):
        try:
            path = reverse('integracoes:ml_callback')
        except Exception:
            path = '/integracoes/ml/callback/'
        return format_html(
            'Cadastre no app do Mercado Livre como "URI de redirect":<br>'
            '<code>https://nhfauto.onrender.com{}</code>', path)

    @admin.display(description='Sincronização automática (opcional)')
    def cron_info(self, obj):
        if not obj or not obj.cron_secret:
            return 'Disponível após salvar.'
        try:
            path = reverse('integracoes:ml_sync_cron')
        except Exception:
            path = '/integracoes/ml/sync/'
        return format_html(
            'Para sincronizar sozinho de tempos em tempos, aponte um agendador grátis '
            '(GitHub Actions ou cron-job.org) para:<br>'
            '<code>https://nhfauto.onrender.com{}?token={}</code><br>'
            '<small>Mantenha esse endereço em segredo.</small>',
            path, obj.cron_secret)
