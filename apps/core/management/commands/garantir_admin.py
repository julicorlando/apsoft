"""Cria (ou atualiza) o administrador do painel a partir das variáveis de ambiente.

DJANGO_SUPERUSER_USERNAME, DJANGO_SUPERUSER_PASSWORD e, opcionalmente, DJANGO_SUPERUSER_EMAIL.
Se o usuário já existir, a senha é sincronizada com a variável (útil para recuperar o acesso).
"""
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Garante que o administrador definido nas variáveis de ambiente exista."

    def handle(self, *args, **opts):
        usuario = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        senha = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        if not usuario or not senha:
            self.stdout.write("Administrador: variáveis não definidas, nada a fazer.")
            return
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
        User = get_user_model()
        user, criado = User.objects.get_or_create(username=usuario, defaults={"email": email})
        user.is_staff = user.is_superuser = user.is_active = True
        if email and not user.email:
            user.email = email
        senha_mudou = not user.check_password(senha)
        if senha_mudou:
            user.set_password(senha)
        user.save()
        if criado:
            self.stdout.write(f"Administrador '{usuario}' criado.")
        elif senha_mudou:
            self.stdout.write(f"Administrador '{usuario}': senha atualizada a partir da variável de ambiente.")
        else:
            self.stdout.write(f"Administrador '{usuario}' ok.")
