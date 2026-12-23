from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.db.models import F
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.core.middleware import ip_cliente
from apps.core.telegram import avisar, esc

from .models import Contrato, EventoDocumento, Orcamento
from .servicos import pdf_contrato, pdf_orcamento


def _evento(request, descricao, **alvo):
    EventoDocumento.objects.create(descricao=descricao, ip=ip_cliente(request),
                                   navegador=request.META.get("HTTP_USER_AGENT", "")[:255], **alvo)


def _doc_limpo(v):
    return "".join(c for c in (v or "") if c.isdigit())[:14]


@require_http_methods(["GET", "POST"])
def orcamento_publico(request, token):
    orc = get_object_or_404(Orcamento.objects.select_related("cliente", "lead"), token=token)
    if orc.status == Orcamento.Status.RASCUNHO:
        raise Http404

    if orc.expirado and orc.status != Orcamento.Status.EXPIRADO:
        orc.status = Orcamento.Status.EXPIRADO
        orc.save(update_fields=["status"])

    if request.method == "POST":
        if not orc.pode_responder:
            messages.error(request, "Este orçamento não pode mais ser respondido.")
            return redirect(request.path)
        acao = request.POST.get("acao")
        if acao == "aprovar":
            nome = (request.POST.get("nome") or "").strip()[:120]
            doc = _doc_limpo(request.POST.get("documento"))
            if not nome or len(doc) not in (11, 14) or not request.POST.get("concordo"):
                messages.error(request, "Informe seu nome, um CPF ou CNPJ válido e marque a concordância.")
                return redirect(request.path + "#aceite")
            with transaction.atomic():
                orc.status = Orcamento.Status.APROVADO
                orc.respondido_em = timezone.now()
                orc.aceite_nome, orc.aceite_documento, orc.aceite_ip = nome, doc, ip_cliente(request)
                orc.save()
                _evento(request, f"Aprovado pelo cliente: {nome} ({doc})", orcamento=orc)
                if orc.lead:
                    orc.lead.status = "ganho"
                    orc.lead.save(update_fields=["status"])
            avisar(f"✅ <b>Orçamento aprovado!</b>\n{esc(orc.numero)} · {esc(orc.titulo)}\n"
                   f"Cliente: {esc(orc.destinatario_empresa)}\nAprovado por: {esc(nome)} ({doc})\n"
                   f"Valor: {orc.total_unico_fmt()}" + (f" + {orc.total_mensal_fmt()}/mês" if orc.total_mensal else "") +
                   f"\n\n🔗 {settings.ADMIN_URL}/comercial/orcamento/{orc.pk}/change/")
            messages.success(request, "Orçamento aprovado! A equipe ApSoft vai entrar em contato com os próximos passos.")
        elif acao == "recusar":
            motivo = (request.POST.get("motivo") or "").strip()[:1000]
            orc.status = Orcamento.Status.RECUSADO
            orc.respondido_em = timezone.now()
            orc.motivo_recusa = motivo
            orc.save()
            _evento(request, "Recusado pelo cliente", orcamento=orc)
            avisar(f"❌ <b>Orçamento recusado</b>\n{esc(orc.numero)} · {esc(orc.titulo)}\n"
                   f"Cliente: {esc(orc.destinatario_empresa)}\nMotivo: {esc(motivo) or '—'}")
            messages.info(request, "Resposta registrada. Obrigado pelo retorno!")
        return redirect(request.path)

    # visualização (não conta acessos do próprio painel)
    if not request.user.is_staff:
        primeira = orc.visualizado_em is None
        Orcamento.objects.filter(pk=orc.pk).update(visualizacoes=F("visualizacoes") + 1)
        if primeira:
            orc.visualizado_em = timezone.now()
            campos = ["visualizado_em"]
            if orc.status == Orcamento.Status.ENVIADO:
                orc.status = Orcamento.Status.VISUALIZADO
                campos.append("status")
            orc.save(update_fields=campos)
            _evento(request, "Aberto pelo cliente pela primeira vez", orcamento=orc)
            avisar(f"👀 {esc(orc.destinatario_empresa)} abriu o orçamento {esc(orc.numero)}.")

    itens = list(orc.itens.all())
    return render(request, "publico/orcamento.html", {
        "orc": orc, "unicos": [i for i in itens if not i.recorrente], "mensais": [i for i in itens if i.recorrente],
    })


def _pdf(conteudo, nome, inline=True):
    resp = HttpResponse(conteudo, content_type="application/pdf")
    resp["Content-Disposition"] = f'{"inline" if inline else "attachment"}; filename="{nome}.pdf"'
    resp["Cache-Control"] = "private, no-store"
    return resp


def orcamento_pdf(request, token):
    orc = get_object_or_404(Orcamento, token=token)
    if orc.status == Orcamento.Status.RASCUNHO and not request.user.is_staff:
        raise Http404
    return _pdf(pdf_orcamento(orc), orc.numero)


@staff_member_required
def orcamento_pdf_admin(request, pk):
    orc = get_object_or_404(Orcamento, pk=pk)
    return _pdf(pdf_orcamento(orc), orc.numero)


@require_http_methods(["GET", "POST"])
def contrato_publico(request, token):
    ctr = get_object_or_404(Contrato.objects.select_related("cliente"), token=token)
    if ctr.status == Contrato.Status.RASCUNHO:
        raise Http404
    if request.method == "POST":
        if ctr.assinado_em or ctr.status not in (Contrato.Status.AGUARDANDO,):
            messages.error(request, "Este contrato não está aguardando assinatura.")
            return redirect(request.path)
        nome = (request.POST.get("nome") or "").strip()[:120]
        doc = _doc_limpo(request.POST.get("documento"))
        if not nome or len(doc) not in (11, 14) or not request.POST.get("concordo"):
            messages.error(request, "Informe seu nome, um CPF ou CNPJ válido e marque a concordância.")
            return redirect(request.path + "#aceite")
        ctr.assinado_em = timezone.now()
        ctr.assinado_nome, ctr.assinado_documento, ctr.assinado_ip = nome, doc, ip_cliente(request)
        ctr.status = Contrato.Status.ATIVO
        ctr.save()
        _evento(request, f"Aceite eletrônico: {nome} ({doc})", contrato=ctr)
        avisar(f"🖊️ <b>Contrato aceito!</b>\n{esc(ctr.numero)} · {esc(ctr.objeto)}\nCliente: {esc(ctr.cliente)}\n"
               f"Por: {esc(nome)} ({doc})\n\n🔗 {settings.ADMIN_URL}/comercial/contrato/{ctr.pk}/change/")
        messages.success(request, "Contrato aceito com sucesso. Você pode baixar a via em PDF abaixo.")
        return redirect(request.path)
    if not request.user.is_staff and not ctr.eventos.filter(descricao__startswith="Aberto").exists():
        _evento(request, "Aberto pelo cliente", contrato=ctr)
    return render(request, "publico/contrato.html", {"ctr": ctr})


def contrato_pdf(request, token):
    ctr = get_object_or_404(Contrato, token=token)
    if ctr.status == Contrato.Status.RASCUNHO and not request.user.is_staff:
        raise Http404
    return _pdf(pdf_contrato(ctr), ctr.numero)


@staff_member_required
def contrato_pdf_admin(request, pk):
    ctr = get_object_or_404(Contrato, pk=pk)
    return _pdf(pdf_contrato(ctr), ctr.numero)
