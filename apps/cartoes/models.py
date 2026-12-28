import re
import secrets
from datetime import date, timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

from apps.core.models import Singleton

from .temas import TEMAS

# Mude a versão sempre que alterar os Termos ou a Política: ela fica gravada no aceite.
VERSAO_TERMOS = "2026-12-28b"
PONTOS_MAX = 2000

_LINK = re.compile(r"https?:|www\.|@|\b[\w-]+\.(com|net|org|br|app|link|me|ly|io|xyz|site|online|info|shop|store|gg)\b|(\d[\s().-]*){7,}", re.I)


def tem_link_ou_contato(texto):
    """Texto escrito por visitante não leva link, e-mail, @ nem telefone (evita golpe com o nome da ApSoft)."""
    return bool(_LINK.search(texto))


def novo_token():
    return secrets.token_urlsafe(9)


def ate_80mb(arquivo):
    if arquivo.size > 80 * 1024 * 1024:
        raise ValidationError("O vídeo precisa ter até 80 MB.")


class Campanha(Singleton):
    """Validade dos links. Mudar a data reativa todos de uma vez; os dados continuam no painel."""

    valida_ate = models.DateField("links funcionam até", default=date(2027, 1, 7),
                                  help_text="Vale até o fim deste dia. Para reativar, escolha uma data futura.")

    class Meta:
        verbose_name = verbose_name_plural = "validade dos cartões"

    def __str__(self):
        return f"Links válidos até {self.valida_ate:%d/%m/%Y}"


class VideoCartao(models.Model):
    """Vídeo próprio para usar no lugar do vídeo padrão da ApSoft."""

    titulo = models.CharField("título", max_length=80)
    arquivo = models.FileField("vídeo", upload_to="publico/cartoes/", validators=[
        FileExtensionValidator(["mp4", "webm"], "Envie o vídeo em MP4 ou WebM."), ate_80mb])
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "vídeo de cartão"
        verbose_name_plural = "vídeos dos cartões"

    def __str__(self):
        return self.titulo


class Cartao(models.Model):
    token = models.CharField(max_length=20, unique=True, default=novo_token, editable=False)
    tema = models.CharField(max_length=10, default="natal", choices=[(k, v["rotulo"]) for k, v in TEMAS.items()])
    nome = models.CharField("para", max_length=60)
    remetente = models.CharField("de", max_length=60, default="ApSoft")
    mensagem = models.TextField(max_length=1200, help_text="Use {nome} onde o nome da pessoa deve aparecer.")
    video = models.ForeignKey(VideoCartao, null=True, blank=True, on_delete=models.SET_NULL, verbose_name="vídeo",
                              help_text="Vazio = vídeo da ApSoft para o tema do cartão.")
    criado_em = models.DateTimeField("criado em", auto_now_add=True)
    aberto_em = models.DateTimeField("aberto em", null=True, blank=True, editable=False)
    pontos = models.PositiveIntegerField("recorde no jogo", null=True, blank=True, editable=False)
    # ranking: só entra quem pediu, com o nome que a própria pessoa escolheu
    apelido = models.CharField("nome no ranking", max_length=20, blank=True)
    ranking_em = models.DateTimeField(null=True, blank=True, editable=False)
    # cartões criados por visitantes a partir de outro cartão
    publico = models.BooleanField("criado por visitante", default=False, editable=False)
    origem = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="derivados", editable=False)
    aceite_em = models.DateTimeField("aceite dos termos em", null=True, blank=True, editable=False)
    aceite_versao = models.CharField("versão dos termos", max_length=20, blank=True, editable=False)
    ip = models.GenericIPAddressField("IP de quem criou", null=True, blank=True, editable=False)
    bloqueado = models.BooleanField("fora do ar", default=False)
    valido_ate = models.DateField("validade só deste cartão", null=True, blank=True,
                                  help_text="Vazio = usa a validade geral da campanha.")

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "cartão"
        verbose_name_plural = "cartões"

    def __str__(self):
        return f"Cartão para {self.nome}"

    @property
    def texto(self):
        return self.mensagem.replace("{nome}", self.nome)

    @property
    def vence_em(self):
        return self.valido_ate or Campanha.atual().valida_ate

    @property
    def expirado(self):
        return timezone.localdate() > self.vence_em

    @property
    def link(self):
        return settings.SITE_URL + reverse("cartao_publico", args=[self.token], urlconf="config.urls_site")

    @classmethod
    def ranking(cls, tema, n=10):
        """Só nome e pontos: nada aqui identifica o cartão ou o contato da pessoa."""
        return list(cls.objects.filter(tema=tema, bloqueado=False, pontos__gt=0).exclude(apelido="")
                    .order_by("-pontos", "ranking_em").values("pk", "apelido", "pontos")[:n])


class Ranking(Cartao):
    class Meta:
        proxy = True
        ordering = ["-pontos", "ranking_em"]
        verbose_name = "participante do ranking"
        verbose_name_plural = "ranking do jogo"


class EventoCartao(models.Model):
    class Tipo(models.TextChoices):
        ABRIU = "abriu", "Abriu o cartão"
        COMECOU = "comecou", "Começou o jogo"
        JOGOU = "jogou", "Terminou o jogo"
        COMPARTILHOU = "compartilhou", "Compartilhou"
        CRIOU = "criou", "Criou um cartão a partir deste"

    CANAIS = {"painel": "Painel", "whatsapp": "WhatsApp", "copiou": "Copiou o link", "pontuacao": "Pontuação no WhatsApp"}

    cartao = models.ForeignKey(Cartao, on_delete=models.CASCADE, related_name="eventos", verbose_name="cartão")
    tipo = models.CharField(max_length=14, choices=Tipo.choices, db_index=True)
    canal = models.CharField(max_length=12, blank=True, choices=list(CANAIS.items()))
    pontos = models.PositiveIntegerField(null=True, blank=True)
    ip = models.GenericIPAddressField("IP", null=True, blank=True)
    quando = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-quando"]
        verbose_name = "abertura ou compartilhamento"
        verbose_name_plural = "aberturas e compartilhamentos"

    def __str__(self):
        return f"{self.get_tipo_display()} · {self.cartao.nome}"


class Solicitacao(models.Model):
    """Canal do titular de dados (LGPD, art. 18) e de denúncia de cartões."""

    class Tipo(models.TextChoices):
        DENUNCIA = "denuncia", "Denunciar um cartão"
        EXCLUSAO = "exclusao", "Apagar meus dados ou um cartão"
        ACESSO = "acesso", "Saber quais dados vocês têm"
        CORRECAO = "correcao", "Corrigir meus dados"
        OPOSICAO = "oposicao", "Não quero que usem meus dados"
        OUTRO = "outro", "Outro assunto de privacidade"

    protocolo = models.CharField(max_length=12, unique=True, editable=False)
    tipo = models.CharField("assunto", max_length=10, choices=Tipo.choices)
    cartao = models.ForeignKey(Cartao, null=True, blank=True, on_delete=models.SET_NULL, verbose_name="cartão")
    contato = models.CharField("e-mail ou telefone para resposta", max_length=120)
    texto = models.TextField("detalhes", max_length=2000)
    ip = models.GenericIPAddressField("IP", null=True, blank=True, editable=False)
    criada_em = models.DateTimeField(auto_now_add=True)
    resolvida_em = models.DateTimeField("resolvida em", null=True, blank=True)
    resposta = models.TextField("o que foi feito", blank=True)

    class Meta:
        ordering = ["resolvida_em", "criada_em"]
        verbose_name = "pedido de privacidade ou denúncia"
        verbose_name_plural = "pedidos de privacidade e denúncias"

    def __str__(self):
        return f"{self.protocolo} · {self.get_tipo_display()}"

    def save(self, *args, **kwargs):
        if not self.protocolo:
            self.protocolo = f"{timezone.localdate():%y%m%d}{secrets.randbelow(10**5):05d}"
        super().save(*args, **kwargs)


def limpar():
    """Prazos prometidos na Política de Privacidade. Roda todo dia (ver entrypoint.sh)."""
    agora = timezone.now()
    corte_ip = agora - timedelta(days=184)
    return {
        "ips": EventoCartao.objects.filter(quando__lt=corte_ip).exclude(ip=None).update(ip=None)
        + Cartao.objects.filter(criado_em__lt=corte_ip).exclude(ip=None).update(ip=None),
        "cartoes": Cartao.objects.filter(criado_em__lt=agora - timedelta(days=365)).delete()[0],
        "pedidos": Solicitacao.objects.filter(resolvida_em__lt=agora - timedelta(days=5 * 365)).delete()[0],
    }
