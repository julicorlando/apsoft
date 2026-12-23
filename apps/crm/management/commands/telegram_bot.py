"""Escuta o bot do Telegram (long polling) e repassa as conversas. Rode junto com o site."""
import json
import logging
import time
import urllib.request

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import close_old_connections

from apps.crm.bot import tratar_update

log = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Atendimento pelo bot do Telegram"

    def handle(self, *args, **opts):
        if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
            self.stdout.write("Telegram não configurado; bot desligado.")
            while True:
                time.sleep(3600)
        base = f"{settings.TELEGRAM_API}/bot{settings.TELEGRAM_BOT_TOKEN}"
        offset = 0
        self.stdout.write("Bot do Telegram escutando…")
        while True:
            try:
                url = f'{base}/getUpdates?timeout=50&offset={offset}&allowed_updates=["message"]'
                with urllib.request.urlopen(url, timeout=65) as r:
                    j = json.loads(r.read())
                if not j.get("ok"):
                    log.error("getUpdates: %s", j.get("description"))
                    time.sleep(10)
                    continue
                for u in j["result"]:
                    offset = u["update_id"] + 1
                    close_old_connections()
                    try:
                        tratar_update(u)
                    except Exception:  # noqa: BLE001
                        log.exception("erro tratando update")
            except Exception as e:  # noqa: BLE001
                log.warning("polling: %s", e)
                time.sleep(5)
