from django.core.management.base import BaseCommand

from integracoes.models import MercadoLivreConfig
from integracoes import mercadolivre as ml


class Command(BaseCommand):
    help = 'Importa os anúncios do Mercado Livre para o estoque do site.'

    def handle(self, *args, **options):
        config = MercadoLivreConfig.get()
        if not config.conectado:
            self.stderr.write(self.style.ERROR(
                'Não conectado ao Mercado Livre. Autorize o app no admin primeiro.'))
            return
        try:
            resumo = ml.sync(config)
        except ml.MLError as e:
            self.stderr.write(self.style.ERROR(f'Erro: {e}'))
            return
        self.stdout.write(self.style.SUCCESS(f'OK — {resumo["resumo"]}.'))
