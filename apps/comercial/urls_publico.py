from django.urls import path
from . import views
urlpatterns = [
    path("<str:token>/", views.orcamento_publico, name="orcamento_publico"),
    path("<str:token>/pdf", views.orcamento_pdf, name="orcamento_pdf"),
    path("contrato/<str:token>/", views.contrato_publico, name="contrato_publico"),
    path("contrato/<str:token>/pdf", views.contrato_pdf, name="contrato_pdf"),
]
