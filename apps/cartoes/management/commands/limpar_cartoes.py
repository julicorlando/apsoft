from django.core.management.base import BaseCommand

from apps.cartoes.models import limpar


class Command(BaseCommand):
    help = "Apaga dados vencidos dos cartões, conforme os prazos da Política de Privacidade."

    def handle(self, *args, **options):
        self.stdout.write(f"Limpeza dos cartões: {limpar()}")
