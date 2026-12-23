"""PDF e envio por e-mail de orçamentos e contratos."""
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone

from apps.core.models import Empresa


def _base_url():
    # WeasyPrint carrega imagens/CSS a partir dos arquivos estáticos locais
    return str(settings.BASE_DIR) + "/"


def pdf_orcamento(orc) -> bytes:
    from weasyprint import HTML
    html = render_to_string("pdf/orcamento.html", {"orc": orc, "empresa": Empresa.atual(),
                                                    "itens": orc.itens.all(), "hoje": timezone.localdate()})
    return HTML(string=html, base_url=_base_url()).write_pdf()


def pdf_contrato(ctr) -> bytes:
    from weasyprint import HTML
    html = render_to_string("pdf/contrato.html", {"ctr": ctr, "empresa": Empresa.atual(), "hoje": timezone.localdate()})
    return HTML(string=html, base_url=_base_url()).write_pdf()


def email_configurado():
    return bool(settings.EMAIL_HOST) or "locmem" in settings.EMAIL_BACKEND or "console" in settings.EMAIL_BACKEND


def enviar_orcamento_email(orc, mensagem_extra=""):
    if not orc.destinatario_email:
        raise ValueError("O cliente/lead não tem e-mail cadastrado.")
    if not email_configurado():
        raise ValueError("Envio de e-mail não configurado (variáveis EMAIL_HOST etc. no servidor).")
    ctx = {"orc": orc, "empresa": Empresa.atual(), "mensagem_extra": mensagem_extra}
    msg = EmailMultiAlternatives(
        subject=f"Orçamento {orc.numero} · {orc.titulo} · ApSoft",
        body=render_to_string("emails/orcamento.txt", ctx),
        to=[orc.destinatario_email],
        reply_to=[Empresa.atual().email] if Empresa.atual().email else None,
    )
    msg.attach_alternative(render_to_string("emails/orcamento.html", ctx), "text/html")
    msg.attach(f"{orc.numero}.pdf", pdf_orcamento(orc), "application/pdf")
    msg.send()


def enviar_contrato_email(ctr):
    if not ctr.cliente.email:
        raise ValueError("O cliente não tem e-mail cadastrado.")
    if not email_configurado():
        raise ValueError("Envio de e-mail não configurado (variáveis EMAIL_HOST etc. no servidor).")
    ctx = {"ctr": ctr, "empresa": Empresa.atual()}
    msg = EmailMultiAlternatives(
        subject=f"Contrato {ctr.numero} · {ctr.objeto} · ApSoft",
        body=render_to_string("emails/contrato.txt", ctx),
        to=[ctr.cliente.email],
    )
    msg.attach_alternative(render_to_string("emails/contrato.html", ctx), "text/html")
    msg.attach(f"{ctr.numero}.pdf", pdf_contrato(ctr), "application/pdf")
    msg.send()
