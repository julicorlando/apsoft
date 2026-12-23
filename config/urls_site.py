"""Rotas do site público (apsoft.dev.br)."""
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from apps.core import views as core
from apps.core.sitemaps import SITEMAPS

urlpatterns = [
    path("", include("apps.vitrine.urls")),
    path("o/", include("apps.comercial.urls_publico")),
    path("talentos/", include("apps.talentos.urls")),
    path("robots.txt", core.robots, name="robots"),
    path("sitemap.xml", sitemap, {"sitemaps": SITEMAPS}, name="sitemap"),
    path("media/publico/<path:caminho>", core.media_publica, name="media_publica"),
    path("saude", core.saude, name="saude"),
]

handler404 = "apps.core.views.erro_404"
