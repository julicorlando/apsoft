from django.urls import path

from . import views

urlpatterns = [
    path("<str:token>/", views.cartao_publico, name="cartao_publico"),
    path("<str:token>/evento", views.evento, name="cartao_evento"),
    path("<str:token>/enviar", views.enviar_semelhante, name="cartao_semelhante"),
    path("<str:token>/ranking", views.ranking, name="cartao_ranking"),
]
