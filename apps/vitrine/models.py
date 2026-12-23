from django.db import models

from apps.core.imagens import logo_eh_clara, para_png, para_webp, remover_fundo


class Parceiro(models.Model):
    """Empresas que confiam no trabalho da ApSoft (faixa de logos do site)."""

    nome = models.CharField(max_length=120)
    logo_original = models.ImageField("logo (envie como tiver: JPG, PNG…)", upload_to="publico/parceiros/originais/")
    logo = models.ImageField("logo tratada", upload_to="publico/parceiros/", blank=True, editable=False)
    remover_fundo = models.BooleanField("deixar o fundo transparente", default=True)
    preservar_internas = models.BooleanField(
        "preservar áreas internas", default=False,
        help_text="Marque se a logo tem partes da mesma cor do fundo que devem continuar (ex.: miolo branco proposital).")
    logo_clara = models.BooleanField("logo clara", default=False, editable=False)
    site = models.URLField(blank=True)
    ordem = models.PositiveIntegerField(default=0)
    ativo = models.BooleanField("mostrar no site", default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["ordem", "nome"]
        verbose_name = "empresa que confia"
        verbose_name_plural = "empresas que confiam"

    def __str__(self):
        return self.nome

    def processar_logo(self):
        from PIL import Image
        self.logo_original.open()
        img = Image.open(self.logo_original)
        if self.remover_fundo:
            img = remover_fundo(img, areas_internas=not self.preservar_internas)
        else:
            img = img.convert("RGBA")
        self.logo_clara = logo_eh_clara(img)
        self.logo.save(f"parceiro-{self.pk}.png", para_png(img, f"parceiro-{self.pk}.png"), save=False)

    def save(self, *args, **kwargs):
        reprocessar = kwargs.pop("reprocessar", None)
        antigo = Parceiro.objects.filter(pk=self.pk).first() if self.pk else None
        super().save(*args, **kwargs)
        mudou = (not antigo or antigo.logo_original.name != self.logo_original.name
                 or antigo.remover_fundo != self.remover_fundo or antigo.preservar_internas != self.preservar_internas)
        if (mudou or reprocessar or not self.logo) and self.logo_original:
            self.processar_logo()
            super().save(update_fields=["logo", "logo_clara"])


class Produto(models.Model):
    """Produtos/sistemas do portfólio (cards grandes com tela real)."""

    class Link(models.TextChoices):
        SITE = "site", "Abre o site do produto"
        TELEGRAM = "telegram", "Abre conversa no Telegram (bot da ApSoft)"
        NENHUM = "nenhum", "Sem link"

    class Status(models.TextChoices):
        ATIVO = "ativo", "Publicado"
        EM_BREVE = "em_breve", "Em breve"
        OCULTO = "oculto", "Oculto"

    titulo = models.CharField("título", max_length=80)
    categoria = models.CharField(max_length=60, help_text="Ex.: Saúde · Clínicas")
    descricao = models.TextField("descrição", max_length=400)
    destaques = models.CharField("destaques (separados por vírgula)", max_length=160, blank=True,
                                 help_text="Ex.: Agenda, Comissões, Link na bio")
    imagem = models.ImageField("print da tela", upload_to="publico/portfolio/", blank=True,
                               help_text="Será recortada para 800×500 (16:10), alinhada pelo topo.")
    alt = models.CharField("descrição da imagem (acessibilidade/SEO)", max_length=160, blank=True)
    tipo_link = models.CharField("link", max_length=10, choices=Link.choices, default=Link.SITE)
    url = models.URLField("endereço do site", blank=True)
    texto_link = models.CharField("texto do link", max_length=60, blank=True,
                                  help_text="Vazio = mostra o domínio do site.")
    parametro_telegram = models.SlugField("identificador no Telegram", max_length=30, blank=True,
                                          help_text="Ex.: apfood. O bot avisa de qual produto o cliente veio.")
    cor = models.CharField("cor de destaque", max_length=9, default="#7C5CFF")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ATIVO)
    ordem = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["ordem", "titulo"]
        verbose_name = "produto do portfólio"
        verbose_name_plural = "portfólio · produtos"

    def __str__(self):
        return self.titulo

    def lista_destaques(self):
        return [d.strip() for d in self.destaques.split(",") if d.strip()]

    def link(self):
        from django.conf import settings
        if self.tipo_link == self.Link.TELEGRAM:
            p = f"?start={self.parametro_telegram}" if self.parametro_telegram else ""
            return f"https://t.me/{settings.TELEGRAM_BOT_USERNAME}{p}"
        if self.tipo_link == self.Link.SITE:
            return self.url
        return ""

    def rotulo_link(self):
        if self.texto_link:
            return self.texto_link
        if self.tipo_link == self.Link.TELEGRAM:
            return "Fale no Telegram"
        return self.url.replace("https://", "").replace("http://", "").rstrip("/")

    def save(self, *args, **kwargs):
        antigo = Produto.objects.filter(pk=self.pk).first() if self.pk else None
        novo_arquivo = self.imagem and (not antigo or antigo.imagem.name != self.imagem.name) \
            and not self.imagem.name.endswith(".webp")
        if novo_arquivo:
            nome = f"{self.titulo}".lower().replace(" ", "-")[:40] + ".webp"
            self.imagem = para_webp(self.imagem, nome)
        super().save(*args, **kwargs)


class SiteCriado(models.Model):
    """Sites desenvolvidos para clientes (cards com logo)."""

    nome = models.CharField(max_length=80)
    categoria = models.CharField(max_length=80, help_text="Ex.: Agência de turismo · Fernando de Noronha")
    logo = models.ImageField(upload_to="publico/sites/")
    fundo = models.CharField("fundo do quadro da logo", max_length=80, default="#0F172A",
                             help_text="Cor CSS (ex.: #ffffff) ou gradiente.")
    url = models.URLField()
    ordem = models.PositiveIntegerField(default=0)
    ativo = models.BooleanField("mostrar no site", default=True)

    class Meta:
        ordering = ["ordem", "nome"]
        verbose_name = "site desenvolvido"
        verbose_name_plural = "portfólio · sites"

    def __str__(self):
        return self.nome

    def dominio(self):
        return self.url.replace("https://", "").replace("http://", "").rstrip("/")
