from datetime import timedelta

from django import forms
from django.conf import settings
from django.db.models import Sum
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from apps.core.middleware import ip_cliente
from apps.core.telegram import avisar, esc

from .models import Confirmacao, Convite

TAMANHOS = ("P", "M", "G")
LIMITE_POR_HORA = 60  # alto porque muita gente divide o mesmo IP (Wi-Fi da família, rede do celular)


def _no_ar(slug):
    return get_object_or_404(Convite, slug=slug, no_ar=True)


def convite(request, slug, tamanho=""):
    c = _no_ar(slug)
    tamanho = (tamanho or request.GET.get("fralda", "")).upper()
    if tamanho not in TAMANHOS:
        if request.resolver_match.url_name == "convite_tamanho":
            raise Http404
        tamanho = ""
    resp = render(request, f"convites/{c.slug}.html", {
        "convite": c, "fralda": tamanho, "link": c.link(tamanho), "site": settings.SITE_URL,
        "capa": f"convites/{c.slug}/capa{'-' + tamanho.lower() if tamanho else ''}.jpg",
    })
    resp["X-Robots-Tag"] = "noindex, nofollow"
    resp["Cache-Control"] = "no-cache"
    return resp


class ConfirmacaoForm(forms.ModelForm):
    class Meta:
        model = Confirmacao
        fields = ["nome", "vai", "adultos", "criancas", "fone", "recado", "fralda"]

    def clean(self):
        d = super().clean()
        if not d.get("vai"):
            d["adultos"] = d["criancas"] = 0
        elif d.get("adultos") == 0:
            self.add_error("adultos", "Informe pelo menos um adulto.")
        return d


def _plural(n, um, varios):
    return f"{n} {um if n == 1 else varios}"


def _aviso(c, conf, mudou):
    titulo = ("🔁 Mudou a resposta" if mudou else "🎉 Presença confirmada") if conf.vai else (
        "🔁 Mudou a resposta: não vai" if mudou else "😢 Não poderá ir")
    linhas = [f"<b>{titulo}</b>", esc(c.nome), "", f"👤 {esc(conf.nome)}"]
    if conf.vai:
        linhas.append(f"👨‍👩‍👧 {_plural(conf.adultos, 'adulto', 'adultos')}, {_plural(conf.criancas, 'criança', 'crianças')}")
    if conf.fralda:
        linhas.append(f"🎁 Convite da fralda {conf.fralda}")
    if conf.fone:
        linhas.append(f"📱 {esc(conf.fone)}")
    if conf.recado:
        linhas.append(f"💬 {esc(conf.recado)}")
    t = c.confirmacoes.filter(vai=True).aggregate(a=Sum("adultos"), k=Sum("criancas"))
    linhas += ["", f"Total até agora: {_plural(t['a'] or 0, 'adulto', 'adultos')} e {_plural(t['k'] or 0, 'criança', 'crianças')}",
               f"{settings.ADMIN_URL}/convites/confirmacao/"]
    avisar("\n".join(linhas))


# Sem sessão nem cookie: a proteção é o limite por IP e o campo-isca.
@csrf_exempt
@require_POST
def confirmar(request, slug):
    c = _no_ar(slug)
    if request.POST.get("site"):
        return JsonResponse({"erro": "Não deu certo. Tente de novo."}, status=400)
    ip = ip_cliente(request)
    chave = request.POST.get("chave", "")
    atual = c.confirmacoes.filter(chave=chave).first() if chave else None
    recentes = c.confirmacoes.filter(ip=ip, atualizada_em__gte=timezone.now() - timedelta(hours=1))
    if not atual and recentes.count() >= LIMITE_POR_HORA:
        return JsonResponse({"erro": "Recebemos muitas respostas agora. Tente de novo mais tarde ou fale com os papais."}, status=429)
    antes = atual and tuple(getattr(atual, k) for k in ConfirmacaoForm.Meta.fields)
    form = ConfirmacaoForm(request.POST, instance=atual)
    if not form.is_valid():
        return JsonResponse({"erro": next(iter(form.errors.values()))[0]}, status=400)
    conf = form.save(commit=False)
    conf.convite, conf.ip = c, ip
    conf.save()
    if antes != tuple(getattr(conf, k) for k in ConfirmacaoForm.Meta.fields):
        _aviso(c, conf, bool(atual))
    return JsonResponse({"chave": conf.chave})
