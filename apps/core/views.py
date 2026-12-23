import mimetypes
from pathlib import Path

from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import render
from django.views.decorators.cache import cache_control

from .models import SEO


def _arquivo(sub, caminho):
    base = (Path(settings.MEDIA_ROOT) / sub).resolve()
    alvo = (base / caminho).resolve()
    if not str(alvo).startswith(str(base)) or not alvo.is_file():
        raise Http404
    tipo = mimetypes.guess_type(str(alvo))[0] or "application/octet-stream"
    return alvo, tipo


@cache_control(public=True, max_age=60 * 60 * 24 * 7)
def media_publica(request, caminho):
    alvo, tipo = _arquivo("publico", caminho)
    return FileResponse(open(alvo, "rb"), content_type=tipo)


@staff_member_required
def media_privada(request, caminho):
    alvo, tipo = _arquivo("privado", caminho)
    resp = FileResponse(open(alvo, "rb"), content_type=tipo)
    resp["Cache-Control"] = "private, no-store"
    resp["Content-Disposition"] = f'inline; filename="{alvo.name}"'
    return resp


def robots(request):
    seo = SEO.atual()
    if not seo.indexar:
        corpo = "User-agent: *\nDisallow: /\n"
    else:
        corpo = ("User-agent: *\nAllow: /\nDisallow: /o/\nDisallow: /api/\n\n"
                 f"Sitemap: {settings.SITE_URL}/sitemap.xml\n")
    return HttpResponse(corpo, content_type="text/plain; charset=utf-8")


def saude(request):
    return HttpResponse("ok")


def erro_404(request, exception=None):
    return render(request, "site/404.html", status=404)
