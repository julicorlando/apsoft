from django.urls import path

from . import views

urlpatterns = [
    path("<slug:slug>/", views.convite, name="convite"),
    path("<slug:slug>/confirmar", views.confirmar, name="convite_confirmar"),
    path("<slug:slug>/<str:tamanho>/", views.convite, name="convite_tamanho"),
]
