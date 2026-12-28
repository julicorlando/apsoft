import re
from datetime import timedelta

from django import forms
from django.conf import settings
from django.db.models import Q
from django.http import Http404, HttpResponse, JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from apps.core.middleware import ip_cliente
from apps.core.telegram import avisar, esc
from apps.core.views import _arquivo

from .temas import TEMAS, para_js, tema_da_epoca
from .models import PONTOS_MAX, VERSAO_TERMOS, Cartao, EventoCartao, Solicitacao, tem_link_ou_contato

T = EventoCartao.Tipo


def _limite(qs, campo, minutos, maximo):
    return qs.filter(**{f"{campo}__gte": timezone.now() - timedelta(minutes=minutos)}).count() >= maximo


def _ranking(cartao):
    return [{"nome": r["apelido"], "pontos": r["pontos"], "eu": r["pk"] == cartao.pk} for r in Cartao.ranking(cartao.tema)]


def contexto_tema(tema):
    """O cartão usa o próprio tema; o convite “mande também” usa o da época (ninguém manda Natal em janeiro)."""
    t, envio = TEMAS[tema], TEMAS[tema_da_epoca()]
    return {"tema": t, "envio": envio, "capa": static(t["capa"]), "imagem_link": static(t["link"]),
            "dados_tema": {**para_js(t), "convite": envio["convite_visitante"]}}


def _no_ar(token):
    c = get_object_or_404(Cartao, token=token, bloqueado=False)
    if c.expirado:
        raise Http404
    return c


def cartao_publico(request, token):
    c = get_object_or_404(Cartao.objects.select_related("video"), token=token)
    if c.bloqueado or c.expirado:
        resp = render(request, "natal/fora_do_ar.html", {"cartao": c}, status=410)
    else:
        resp = render(request, "natal/cartao.html", {
            **contexto_tema(c.tema), "cartao": c, "mensagem": c.texto,
            "video_url": c.video.arquivo.url if c.video else static(TEMAS[c.tema]["video"]),
            "base_url": reverse("cartao_publico", args=[token]), "ranking": _ranking(c),
        })
    resp["X-Robots-Tag"] = "noindex, nofollow"
    resp["Cache-Control"] = "private, no-store"
    return resp


# As rotas abaixo não usam sessão nem cookie; a proteção é o token do cartão e o limite por IP.
@csrf_exempt
@require_POST
def evento(request, token):
    c = _no_ar(token)
    ip, tipo, canal = ip_cliente(request), request.POST.get("tipo", ""), request.POST.get("canal", "")
    if tipo not in (T.ABRIU, T.COMECOU, T.JOGOU, T.COMPARTILHOU) or _limite(c.eventos.filter(ip=ip), "quando", 60, 120):
        return HttpResponse(status=204)
    pontos = None
    if tipo == T.JOGOU:
        p = request.POST.get("pontos", "")
        # vale só se a partida começou há tempo suficiente (o jogo dura 57 s)
        comecou = c.eventos.filter(tipo=T.COMECOU, ip=ip).first()
        idade = (timezone.now() - comecou.quando).total_seconds() if comecou else 0
        if not re.fullmatch(r"[0-9]{1,4}", p) or int(p) > PONTOS_MAX or not 50 <= idade <= 1800:
            return HttpResponse(status=204)
        pontos = int(p)
        Cartao.objects.filter(Q(pontos=None) | Q(pontos__lt=pontos), pk=c.pk).update(pontos=pontos)
    if tipo == T.ABRIU:
        Cartao.objects.filter(pk=c.pk, aberto_em=None).update(aberto_em=timezone.now())
    EventoCartao.objects.create(cartao=c, tipo=tipo, pontos=pontos, ip=ip,
                                canal=canal if tipo == T.COMPARTILHOU and canal in EventoCartao.CANAIS else "")
    return HttpResponse(status=204)


@csrf_exempt
def ranking(request, token):
    """GET lista; POST entra com o nome escolhido; POST com sair=1 tira o nome."""
    c = _no_ar(token)
    if request.method == "POST":
        if request.POST.get("sair"):
            Cartao.objects.filter(pk=c.pk).update(apelido="", ranking_em=None)
        else:
            nome = " ".join(request.POST.get("nome", "").split())[:20]
            if not nome or tem_link_ou_contato(nome):
                return JsonResponse({"erro": "Escreva só um nome ou apelido, sem link, @ ou telefone."}, status=400)
            if not c.pontos:
                return JsonResponse({"erro": "Termine uma partida para entrar no ranking."}, status=400)
            Cartao.objects.filter(pk=c.pk).update(apelido=nome, ranking_em=timezone.now())
    return JsonResponse({"ranking": _ranking(c)})


class SemelhanteForm(forms.ModelForm):
    aceite = forms.BooleanField(error_messages={"required": "Para criar o cartão, aceite os Termos de Uso e a Política de Privacidade."})

    class Meta:
        model = Cartao
        fields = ["nome", "remetente", "mensagem"]

    def clean(self):
        d = super().clean()
        if any(tem_link_ou_contato(d.get(k, "")) for k in ("nome", "remetente", "mensagem")):
            raise forms.ValidationError("Por segurança, o cartão não aceita links, e-mails, @ ou telefones.")
        if re.search(r"a\W*p\W*s\W*o\W*f\W*t", d.get("remetente", ""), re.I):
            raise forms.ValidationError("Assine com o seu nome. O da ApSoft é reservado.")
        return d


@csrf_exempt
@require_POST
def enviar_semelhante(request, token):
    origem = _no_ar(token)
    if request.POST.get("site"):  # honeypot
        return JsonResponse({"erro": "Não deu certo. Tente de novo."}, status=400)
    ip = ip_cliente(request)
    if _limite(Cartao.objects.filter(publico=True, ip=ip), "criado_em", 60, 20):
        return JsonResponse({"erro": "Você já criou muitos cartões. Espere uma hora e tente de novo."}, status=429)
    form = SemelhanteForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"erro": next(iter(form.errors.values()))[0]}, status=400)
    c = form.save(commit=False)
    c.tema = tema_da_epoca()
    c.publico, c.origem, c.ip, c.aceite_em, c.aceite_versao = True, origem, ip, timezone.now(), VERSAO_TERMOS
    c.save()
    EventoCartao.objects.create(cartao=origem, tipo=T.CRIOU, ip=ip)
    return JsonResponse({"link": c.link, "evento": reverse("cartao_evento", args=[c.token])})


class SolicitacaoForm(forms.ModelForm):
    class Meta:
        model = Solicitacao
        fields = ["tipo", "contato", "texto"]


def privacidade(request):
    token = request.POST.get("cartao") or request.GET.get("cartao", "")
    cartao = Cartao.objects.filter(token=token).first() if token else None
    form = SolicitacaoForm(request.POST or None, initial={"tipo": "denuncia" if cartao else None})
    if request.method == "POST" and not request.POST.get("site"):
        ip = ip_cliente(request)
        if _limite(Solicitacao.objects.filter(ip=ip), "criada_em", 60, 5):
            form.add_error(None, "Recebemos vários pedidos seus. Espere uma hora para mandar outro.")
        elif form.is_valid():
            s = form.save(commit=False)
            s.cartao, s.ip = cartao, ip
            s.save()
            avisar(f"🛡 <b>{esc(s.get_tipo_display())}</b>\nProtocolo {s.protocolo}\n"
                   f"🔗 {settings.ADMIN_URL}/cartoes/solicitacao/{s.pk}/change/")
            return redirect(f"{reverse('privacidade')}?protocolo={s.protocolo}#pedido")
    protocolo = request.GET.get("protocolo", "")
    return render(request, "legal/privacidade.html", {
        "form": form, "cartao": cartao, "versao": VERSAO_TERMOS,
        "protocolo": protocolo if re.fullmatch(r"\d{11}", protocolo) else "",
    })


def termos(request):
    return render(request, "legal/termos.html", {"versao": VERSAO_TERMOS})


def video(request, caminho):
    """Serve o vídeo por partes (Range): sem isso o iPhone não toca o arquivo."""
    alvo, tipo = _arquivo("publico/cartoes", caminho)
    total = alvo.stat().st_size
    ini, fim, status = 0, total - 1, 200
    m = re.fullmatch(r"bytes=(\d*)-(\d*)", request.headers.get("Range", ""))
    if m and (m[1] or m[2]):
        if m[1]:
            ini, fim = int(m[1]), min(int(m[2] or total - 1), total - 1)
        else:
            ini = max(0, total - int(m[2]))
        if ini > fim:
            return HttpResponse(status=416, headers={"Content-Range": f"bytes */{total}"})
        status = 206

    def partes():
        with open(alvo, "rb") as f:
            f.seek(ini)
            falta = fim - ini + 1
            while falta > 0 and (b := f.read(min(falta, 256 * 1024))):
                falta -= len(b)
                yield b

    resp = StreamingHttpResponse(partes(), status=status, content_type=tipo)
    resp["Content-Length"] = fim - ini + 1
    resp["Accept-Ranges"] = "bytes"
    resp["Cache-Control"] = "public, max-age=604800"
    if status == 206:
        resp["Content-Range"] = f"bytes {ini}-{fim}/{total}"
    return resp
