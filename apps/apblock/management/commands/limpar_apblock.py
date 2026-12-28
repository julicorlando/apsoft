from django.core.management.base import BaseCommand

from apps.apblock.models import limpar


class Command(BaseCommand):
    help = "Apaga dados vencidos do ApBlock, conforme os prazos da Política de Privacidade."

    def handle(self, *args, **options):
        self.stdout.write(f"Limpeza do ApBlock: {limpar()}")
