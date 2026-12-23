from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("sobre/", views.sobre, name="sobre"),
    path("perguntas-frequentes/", views.perguntas, name="perguntas"),
    path("api/contato", views.contato, name="contato"),
]
