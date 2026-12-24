"""Rotas do painel (admin.apsoft.dev.br)."""
from django.contrib import admin
from django.urls import path

from apps.cartoes import views as cartoes
from apps.core import views as core
from apps.comercial import views as comercial

admin.site.site_url = None

urlpatterns = [
    path("privado/<path:caminho>", core.media_privada, name="media_privada"),
    path("media/publico/cartoes/<path:caminho>", cartoes.video, name="cartao_video_admin"),
    path("media/publico/<path:caminho>", core.media_publica, name="media_publica_admin"),
    path("orcamentos/<int:pk>/pdf", comercial.orcamento_pdf_admin, name="orcamento_pdf_admin"),
    path("contratos/<int:pk>/pdf", comercial.contrato_pdf_admin, name="contrato_pdf_admin"),
    path("saude", core.saude),
    path("", admin.site.urls),
]
