from django.urls import path
from . import views
app_name = "talentos"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("vagas/", views.vagas, name="vagas"),
    path("vagas/<slug:slug>/", views.vaga, name="vaga"),
    path("cadastro/", views.cadastro, name="cadastro"),
]
