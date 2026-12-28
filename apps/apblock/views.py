"""API usada pelo app ApBlock (apsoft.dev.br/api/apblock/)."""
import json
import re
import secrets
from datetime import datetime, timedelta, timezone as tz
from functools import wraps

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from apps.core.middleware import ip_cliente

from .models import Aparelho, Ligacao, Numero, normalizar

MAX_LOTE = 200
MAX_DIA = 500
# Celulares da mesma operadora dividem o IP, por isso o limite é folgado.
MAX_CADASTROS_IP = 100


def _erro(texto, status):
    return JsonResponse({"erro": texto}, status=status)


def _corpo(request):
    if len(request.body) > 100_000:
        return None
    try:
        d = json.loads(request.body or b"{}")
    except ValueError:
        return None
    return d if isinstance(d, dict) else None


def _com_aparelho(view):
    @wraps(view)
    def f(request):
        codigo = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
        ap = Aparelho.objects.filter(chave=Aparelho.hash(codigo)).first() if codigo else None
        if not ap:
            return _erro("Aparelho não reconhecido.", 401)
        ap.visto_em = timezone.now()
        ap.versao = request.headers.get("X-ApBlock", ap.versao)[:20]
        ap.save(update_fields=["visto_em", "versao"])
        return view(request, ap)
    return csrf_exempt(f)


@csrf_exempt
@require_POST
def registrar(request):
    ip = ip_cliente(request)
    if Aparelho.objects.filter(ip=ip, criado_em__gte=timezone.now() - timedelta(days=1)).count() >= MAX_CADASTROS_IP:
        return _erro("Muitos cadastros. Tente amanhã.", 429)
    codigo = secrets.token_urlsafe(32)
    Aparelho.objects.create(chave=Aparelho.hash(codigo), ip=ip, versao=request.headers.get("X-ApBlock", "")[:20])
    return JsonResponse({"codigo": codigo}, status=201)


@_com_aparelho
@require_POST
def ligacoes(request, ap):
    d = _corpo(request)
    itens = d.get("ligacoes") if d else None
    if not isinstance(itens, list) or len(itens) > MAX_LOTE:
        return _erro("Envio inválido.", 400)
    if ap.suspenso:
        return JsonResponse({"ok": True})
    agora = timezone.now()
    if ap.ligacoes.filter(recebida_em__gte=agora - timedelta(days=1)).count() + len(itens) > MAX_DIA:
        return _erro("Limite diário atingido.", 429)
    lote = []
    for i in itens:
        try:
            n, ref = normalizar(str(i["numero"])), int(i["id"])
            quando = datetime.fromtimestamp(int(i["quando"]) / 1000, tz.utc)
        except (KeyError, TypeError, ValueError, OverflowError, OSError):
            continue
        if re.fullmatch(r"\+?\d{3,15}", n) and 0 < ref < 2**63:
            # relógio do celular errado não pode jogar a ligação para o futuro
            lote.append((n, ref, min(quando, agora)))
    nomes = {n for n, _, _ in lote}
    Numero.objects.bulk_create([Numero(numero=n) for n in nomes], ignore_conflicts=True)
    ids = dict(Numero.objects.filter(numero__in=nomes).values_list("numero", "pk"))
    Ligacao.objects.bulk_create([Ligacao(aparelho=ap, numero_id=ids[n], ref=r, quando=q) for n, r, q in lote],
                                ignore_conflicts=True)
    return JsonResponse({"ok": True})


@_com_aparelho
@require_GET
def lista(request, ap):
    versao, qs = Numero.lista()
    if request.GET.get("versao") == versao:
        return JsonResponse({"versao": versao, "igual": True})
    return JsonResponse({"versao": versao, "numeros": list(qs.values_list("numero", flat=True))})


@_com_aparelho
@require_POST
def sair(request, ap):
    """Usuário parou de compartilhar: apaga tudo o que veio deste aparelho."""
    ap.delete()
    Numero.objects.filter(situacao=Numero.Situacao.NOVO, ligacoes=None, notas="").delete()
    return JsonResponse({"ok": True})
