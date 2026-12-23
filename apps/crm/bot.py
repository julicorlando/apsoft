"""Atendimento pelo bot do Telegram: cliente ↔ bot ↔ dono, sem expor o contato do dono."""
import logging

from django.conf import settings
from django.utils import timezone

from apps.core.telegram import chamar, enviar, esc

from .models import ConversaTelegram, Lead, MensagemTelegram

log = logging.getLogger(__name__)


def _produtos():
    from apps.vitrine.models import Produto
    return {p.parametro_telegram: p.titulo for p in Produto.objects.exclude(parametro_telegram="")}


def tratar_update(upd: dict):
    m = upd.get("message")
    if not m or (m.get("chat") or {}).get("type") != "private":
        return
    chat = int(m["chat"]["id"])
    dono = int(settings.TELEGRAM_CHAT_ID)
    texto = m.get("text") or ""

    # ---------------- dono respondendo -----------------
    if chat == dono:
        ref = m.get("reply_to_message")
        if not ref:
            return
        alvo = MensagemTelegram.objects.filter(id_no_dono=ref["message_id"]).select_related("conversa").first()
        if not alvo:
            enviar(dono, "⚠️ Não encontrei o cliente desta mensagem.", reply_to_message_id=m["message_id"])
            return
        conv = alvo.conversa
        if texto:
            r = chamar("sendMessage", {"chat_id": conv.chat_id, "text": texto})
        else:
            r = chamar("copyMessage", {"chat_id": conv.chat_id, "from_chat_id": dono, "message_id": m["message_id"]})
        MensagemTelegram.objects.create(conversa=conv, direcao="out", texto=texto or "(anexo)")
        enviar(dono, "✅ Resposta enviada ao cliente." if r.get("ok") else "⚠️ Não consegui entregar a resposta.",
               reply_to_message_id=m["message_id"])
        return

    # ---------------- cliente escrevendo ---------------
    de = m.get("from") or {}
    nome = " ".join(filter(None, [de.get("first_name"), de.get("last_name")])) or "Cliente"
    conv, nova = ConversaTelegram.objects.get_or_create(
        chat_id=chat, defaults={"nome": nome[:120], "username": (de.get("username") or "")[:60]})
    conv.ultima_mensagem_em = timezone.now()
    user = f" (@{conv.username})" if conv.username else ""

    if texto.startswith("/start"):
        param = (texto.split(" ", 1)[1] if " " in texto else "").strip().lower()
        prod = _produtos().get(param, "")
        if prod:
            conv.produto = prod
        if not conv.lead:
            conv.lead = Lead.objects.create(nome=conv.nome, origem=Lead.Origem.TELEGRAM, interesse=prod,
                                            notas=f"Conversa iniciada no Telegram{user}.")
        conv.save()
        enviar(chat, f"Olá, {esc(de.get('first_name') or '')}! 👋 Você está falando com a <b>ApSoft</b>.\n\n"
                     + (f"Vi que você se interessou pelo <b>{esc(prod)}</b>. " if prod else "")
                     + "Conte aqui o que você precisa e a nossa equipe responde por esta conversa.")
        r = enviar(dono, f"🆕 <b>{esc(conv.nome)}</b>{esc(user)} iniciou conversa no bot"
                         + (f" · interesse: <b>{esc(prod)}</b>" if prod else "")
                         + f".\n↩️ Responda a esta mensagem para falar com o cliente.\n🔗 {settings.ADMIN_URL}/crm/lead/{conv.lead_id}/change/")
        MensagemTelegram.objects.create(conversa=conv, direcao="in", texto=texto,
                                        id_no_dono=(r.get("result") or {}).get("message_id"))
        return

    if not conv.lead:
        conv.lead = Lead.objects.create(nome=conv.nome, origem=Lead.Origem.TELEGRAM, mensagem=texto[:2000])
    conv.save()
    cab = enviar(dono, f"💬 <b>{esc(conv.nome)}</b>{esc(user)}{' · ' + esc(conv.produto) if conv.produto else ''}:\n\n"
                       f"{esc(texto) if texto else '(enviou um anexo ↓)'}\n\n↩️ Responda a esta mensagem para falar com o cliente.")
    MensagemTelegram.objects.create(conversa=conv, direcao="in", texto=texto or "(anexo)",
                                    id_no_dono=(cab.get("result") or {}).get("message_id"))
    if not texto:
        c = chamar("copyMessage", {"chat_id": dono, "from_chat_id": chat, "message_id": m["message_id"]})
        if c.get("ok"):
            MensagemTelegram.objects.create(conversa=conv, direcao="in", texto="(anexo)", id_no_dono=c["result"]["message_id"])
    if nova or conv.mensagens.filter(direcao="in").count() == 1:
        enviar(chat, "Recebemos sua mensagem! ✅ Em breve a equipe ApSoft responde por aqui.")
