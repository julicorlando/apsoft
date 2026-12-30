import secrets

from django.conf import settings
from django.core.validators import MaxValueValidator
from django.db import models
from django.urls import reverse


def nova_chave():
    return secrets.token_urlsafe(24)


class Convite(models.Model):
    """Um convite animado. A página fica em templates/convites/<slug>.html."""

    nome = models.CharField(max_length=80)
    slug = models.SlugField("endereço", max_length=40, unique=True, help_text="apsoft.dev.br/convite/<endereço>/")
    mapa_url = models.URLField("link do Google Maps", max_length=500, blank=True,
                               help_text="Preencha para aparecer o botão “Como chegar” no convite.")
    no_ar = models.BooleanField("no ar", default=True)

    class Meta:
        ordering = ["-pk"]
        verbose_name = "convite"

    def __str__(self):
        return self.nome

    def link(self, fralda=""):
        args = [self.slug, fralda.lower()] if fralda else [self.slug]
        return settings.SITE_URL + reverse("convite_tamanho" if fralda else "convite", args=args, urlconf="config.urls_site")


class Confirmacao(models.Model):
    class Fralda(models.TextChoices):
        P = "P", "P"
        M = "M", "M"
        G = "G", "G"

    convite = models.ForeignKey(Convite, on_delete=models.CASCADE, related_name="confirmacoes")
    # guardada só no aparelho de quem respondeu; permite mudar a própria resposta
    chave = models.CharField(max_length=40, unique=True, default=nova_chave, editable=False)
    nome = models.CharField(max_length=80)
    vai = models.BooleanField("vai", default=True)
    adultos = models.PositiveSmallIntegerField(default=1, validators=[MaxValueValidator(10)])
    criancas = models.PositiveSmallIntegerField("crianças", default=0, validators=[MaxValueValidator(10)])
    fone = models.CharField("WhatsApp", max_length=20, blank=True)
    recado = models.TextField(max_length=400, blank=True)
    fralda = models.CharField("fralda do convite", max_length=1, choices=Fralda.choices, blank=True)
    ip = models.GenericIPAddressField("IP", null=True, blank=True, editable=False)
    criada_em = models.DateTimeField("respondeu em", auto_now_add=True)
    atualizada_em = models.DateTimeField("atualizada em", auto_now=True)

    class Meta:
        ordering = ["-criada_em"]
        verbose_name = "confirmação"
        verbose_name_plural = "confirmações"

    def __str__(self):
        return self.nome
