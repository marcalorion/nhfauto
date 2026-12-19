from django.core.management.base import BaseCommand

from integracoes import mercadolivre as ml


class Command(BaseCommand):
    help = ('Remove permanentemente os carros despublicados vindos do Mercado '
            'Livre (limpeza de duplicados de anúncios relistados/removidos).')

    def handle(self, *args, **options):
        n = ml.contar_despublicados()
        if not n:
            self.stdout.write('Nenhum carro despublicado do ML para remover.')
            return
        removidos = ml.limpar_despublicados()
        self.stdout.write(self.style.SUCCESS(
            f'{removidos} carro(s) despublicado(s) do Mercado Livre removido(s).'))
