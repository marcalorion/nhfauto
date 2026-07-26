from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Carro(models.Model):
    class Cambio(models.TextChoices):
        MANUAL = 'manual', 'Manual'
        AUTOMATICO = 'automatico', 'Automático'
        AUTOMATIZADO = 'automatizado', 'Automatizado'
        CVT = 'cvt', 'CVT'

    class Combustivel(models.TextChoices):
        FLEX = 'flex', 'Flex'
        GASOLINA = 'gasolina', 'Gasolina'
        ETANOL = 'etanol', 'Etanol'
        DIESEL = 'diesel', 'Diesel'
        HIBRIDO = 'hibrido', 'Híbrido'
        ELETRICO = 'eletrico', 'Elétrico'
        GNV = 'gnv', 'GNV'

    marca = models.CharField(max_length=60)
    modelo = models.CharField(max_length=120)
    versao = models.CharField(
        'versão', max_length=120, blank=True,
        help_text='Ex.: 1.0 Turbo Comfortline'
    )
    ano_fabricacao = models.PositiveIntegerField('ano de fabricação')
    ano_modelo = models.PositiveIntegerField('ano do modelo')
    km = models.PositiveIntegerField('quilometragem', default=0)
    preco = models.DecimalField('preço', max_digits=10, decimal_places=2)

    cambio = models.CharField('câmbio', max_length=20, choices=Cambio.choices, default=Cambio.MANUAL)
    combustivel = models.CharField('combustível', max_length=20, choices=Combustivel.choices, default=Combustivel.FLEX)
    cor = models.CharField(max_length=40, blank=True)
    portas = models.PositiveSmallIntegerField(default=4)
    final_placa = models.CharField('final da placa', max_length=1, blank=True)

    descricao = models.TextField('descrição', blank=True)
    opcionais = models.TextField(
        blank=True,
        help_text='Um item por linha. Ex.: Ar-condicionado, Direção elétrica, Multimídia...'
    )

    destaque = models.BooleanField('destaque na home', default=False)
    vendido = models.BooleanField(default=False)
    ativo = models.BooleanField('publicado no site', default=True)

    slug = models.SlugField(max_length=180, unique=True, blank=True)

    # Vínculo com Mercado Livre (integração de importação)
    ml_id = models.CharField('ID Mercado Livre', max_length=20, blank=True, db_index=True)
    ml_permalink = models.URLField('link do anúncio no ML', blank=True)

    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-destaque', '-criado_em']
        verbose_name = 'carro'
        verbose_name_plural = 'carros'
        constraints = [
            # Impede dois carros com o mesmo anúncio do ML (carros manuais têm ml_id='')
            models.UniqueConstraint(
                fields=['ml_id'],
                condition=~models.Q(ml_id=''),
                name='carro_ml_id_unico_quando_preenchido',
            )
        ]

    def __str__(self):
        return f'{self.marca} {self.modelo} {self.ano_modelo}'

    @property
    def titulo(self):
        base = f'{self.marca} {self.modelo}'
        return f'{base} {self.versao}'.strip()

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f'{self.marca}-{self.modelo}-{self.versao}-{self.ano_modelo}')
            slug = base
            i = 2
            while Carro.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base}-{i}'
                i += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('veiculos:detalhe', args=[self.slug])

    @property
    def foto_capa(self):
        foto = self.fotos.first()
        return foto.imagem if foto else None

    @property
    def lista_opcionais(self):
        return [l.strip() for l in self.opcionais.splitlines() if l.strip()]


class FotoCarro(models.Model):
    carro = models.ForeignKey(Carro, related_name='fotos', on_delete=models.CASCADE)
    imagem = models.ImageField(upload_to='carros/')
    legenda = models.CharField(max_length=120, blank=True)
    ordem = models.PositiveSmallIntegerField(default=0, help_text='Menor número aparece primeiro')
    ml_pic_id = models.CharField('ID da foto no ML', max_length=40, blank=True, db_index=True)

    class Meta:
        ordering = ['ordem', 'id']
        verbose_name = 'foto'
        verbose_name_plural = 'fotos'

    def __str__(self):
        return f'Foto de {self.carro} (#{self.pk})'
