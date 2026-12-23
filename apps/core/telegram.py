"""Envio de mensagens pelo bot do Telegram (token e chat_id só no servidor)."""
import html
import json
import logging
import threading
import urllib.request

from django.conf import settings

log = logging.getLogger(__name__)


def esc(texto):
    return html.escape(str(texto or ""), quote=False)


def chamar(metodo, dados, timeout=15):
    if not settings.TELEGRAM_BOT_TOKEN:
        return {"ok": False, "description": "TELEGRAM_BOT_TOKEN não configurado"}
    url = f"{settings.TELEGRAM_API}/bot{settings.TELEGRAM_BOT_TOKEN}/{metodo}"
    req = urllib.request.Request(url, data=json.dumps(dados).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:  # noqa: BLE001
        log.warning("Telegram %s falhou: %s", metodo, e)
        return {"ok": False, "description": str(e)}


def enviar(chat_id, texto, **extra):
    return chamar("sendMessage", {"chat_id": chat_id, "text": texto, "parse_mode": "HTML",
                                  "disable_web_page_preview": True, **extra})


def avisar(texto, em_segundo_plano=True):
    """Avisa o dono da ApSoft. Não bloqueia a requisição."""
    if not settings.TELEGRAM_CHAT_ID:
        return None
    if em_segundo_plano:
        threading.Thread(target=enviar, args=(settings.TELEGRAM_CHAT_ID, texto), daemon=True).start()
        return None
    return enviar(settings.TELEGRAM_CHAT_ID, texto)
