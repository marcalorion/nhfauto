import secrets
from django.db import models
from django.utils import timezone


class MercadoLivreConfig(models.Model):
    """Credenciais e tokens OAuth do Mercado Livre (registro único)."""
    client_id = models.CharField('App ID (Client ID)', max_length=64, blank=True)
    client_secret = models.CharField('Client Secret', max_length=128, blank=True)
    seller_id = models.CharField('Seller ID', max_length=32, blank=True, default='107184089')

    access_token = models.TextField(blank=True)
    refresh_token = models.TextField(blank=True)
    token_expira_em = models.DateTimeField(null=True, blank=True)

    # Segredo para o endpoint de sincronização automática (cron externo grátis)
    cron_secret = models.CharField(max_length=64, blank=True)

    importar_como_ativo = models.BooleanField(
        'publicar carros importados automaticamente', default=True,
        help_text='Se desmarcado, os carros vêm despublicados para você revisar antes.'
    )
    ultima_sincronizacao = models.DateTimeField(null=True, blank=True)
    ultimo_resultado = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = 'Mercado Livre'
        verbose_name_plural = 'Mercado Livre'

    def __str__(self):
        return 'Configuração Mercado Livre'

    def save(self, *args, **kwargs):
        self.pk = 1
        if not self.cron_secret:
            self.cron_secret = secrets.token_urlsafe(24)
        super().save(*args, **kwargs)

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def conectado(self):
        return bool(self.refresh_token)

    @property
    def token_valido(self):
        return bool(self.access_token) and self.token_expira_em and self.token_expira_em > timezone.now()
