from django.db import models


class ConfigSite(models.Model):
    """Configuração única do site (singleton). O dono edita no admin."""
    nome = models.CharField(max_length=80, default='NHF Automóveis')
    slogan = models.CharField(max_length=140, blank=True, default='Seu próximo carro está aqui')
    logo = models.ImageField(upload_to='site/', blank=True, null=True)

    telefone = models.CharField(max_length=20, blank=True, help_text='Ex.: (11) 4002-8922')
    whatsapp = models.CharField(
        max_length=20, blank=True,
        help_text='Somente números com DDD e país. Ex.: 5511999998888'
    )
    email = models.EmailField(blank=True)
    endereco = models.CharField('endereço', max_length=200, blank=True)
    horario = models.CharField('horário de funcionamento', max_length=120, blank=True,
                               default='Seg a Sex 8h-18h · Sáb 8h-13h')

    instagram = models.URLField(blank=True)
    facebook = models.URLField(blank=True)
    maps_url = models.URLField('link do Google Maps', blank=True)

    sobre = models.TextField('texto sobre a loja', blank=True)

    class Meta:
        verbose_name = 'configuração do site'
        verbose_name_plural = 'configuração do site'

    def __str__(self):
        return self.nome

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def whatsapp_link(self):
        if not self.whatsapp:
            return ''
        numero = ''.join(filter(str.isdigit, self.whatsapp))
        return f'https://wa.me/{numero}'
