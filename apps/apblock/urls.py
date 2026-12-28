from django.urls import path

from . import views

urlpatterns = [
    path("registrar", views.registrar, name="apblock_registrar"),
    path("ligacoes", views.ligacoes, name="apblock_ligacoes"),
    path("lista", views.lista, name="apblock_lista"),
    path("sair", views.sair, name="apblock_sair"),
]
