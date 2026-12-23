from datetime import timedelta

from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone


def ip_cliente(request):
    for h in ("HTTP_CF_CONNECTING_IP", "HTTP_X_REAL_IP"):
        if request.META.get(h):
            return request.META[h].strip()
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


class RoteamentoPorDominio:
    """admin.apsoft.dev.br → painel; demais domínios → site público."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        host = request.get_host().split(":")[0].lower()
        if host == settings.ADMIN_HOST or host.startswith("admin."):
            request.urlconf = "config.urls_admin"
            request.eh_painel = True
        else:
            request.eh_painel = False
        resposta = self.get_response(request)
        if request.eh_painel:
            resposta["X-Robots-Tag"] = "noindex, nofollow"
        return resposta


class ProtecaoLogin:
    """Bloqueia o IP por 15 min após 5 falhas de login no painel e registra as tentativas."""

    LIMITE = 5
    JANELA = timedelta(minutes=15)

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        eh_login = getattr(request, "eh_painel", False) and request.method == "POST" and request.path.rstrip("/").endswith("/login")
        if not eh_login:
            return self.get_response(request)

        from .models import TentativaLogin
        ip = ip_cliente(request)
        desde = timezone.now() - self.JANELA
        falhas = TentativaLogin.objects.filter(ip=ip, sucesso=False, quando__gte=desde).count()
        if falhas >= self.LIMITE:
            return HttpResponse("Muitas tentativas de login. Aguarde 15 minutos e tente novamente.", status=429)

        resposta = self.get_response(request)
        sucesso = resposta.status_code in (301, 302) and request.user.is_authenticated
        TentativaLogin.objects.create(
            ip=ip, usuario=request.POST.get("username", "")[:150], sucesso=sucesso,
            navegador=request.META.get("HTTP_USER_AGENT", "")[:255],
        )
        if not sucesso and falhas + 1 >= self.LIMITE:
            from .telegram import avisar
            avisar(f"🔒 Painel ApSoft: IP {ip} bloqueado por {self.LIMITE} tentativas de login erradas.")
        return resposta
