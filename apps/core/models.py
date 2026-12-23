from django.db import models


class Singleton(models.Model):
    """Modelo com um único registro (configurações)."""

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        pass

    @classmethod
    def atual(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Empresa(Singleton):
    nome = models.CharField(max_length=120, default="ApSoft")
    razao_social = models.CharField("razão social", max_length=180, blank=True)
    cnpj = models.CharField("CNPJ", max_length=20, blank=True)
    email = models.EmailField("e-mail comercial", blank=True, default="contato@apsoft.dev.br")
    whatsapp = models.CharField("WhatsApp comercial", max_length=20, blank=True,
                                help_text="Só números com DDD. Usado nos botões de envio para clientes; não aparece no site.")
    instagram = models.CharField(max_length=60, blank=True, default="apsoftofc")
    cidade = models.CharField(max_length=80, blank=True)
    uf = models.CharField("UF", max_length=2, blank=True, default="PE")
    chave_pix = models.CharField("chave PIX", max_length=120, blank=True)
    dados_bancarios = models.TextField("dados para pagamento", blank=True,
                                       help_text="Aparece no rodapé dos orçamentos e contratos.")
    condicoes_padrao = models.TextField(
        "condições padrão do orçamento", blank=True,
        default="Pagamento: 50% na aprovação e 50% na entrega.\nHospedagem e domínio não inclusos, salvo indicação.\n"
                "Alterações fora do escopo serão orçadas à parte.")
    validade_padrao_dias = models.PositiveIntegerField("validade padrão do orçamento (dias)", default=15)

    class Meta:
        verbose_name = verbose_name_plural = "dados da empresa"

    def __str__(self):
        return self.nome


class SEO(Singleton):
    titulo = models.CharField("título do site no Google", max_length=70,
                              default="ApSoft | Sistemas, Sites e Aplicativos em Pernambuco",
                              help_text="Até ~60 caracteres. É a linha azul que aparece no Google.")
    descricao = models.CharField("descrição", max_length=170,
                                 default="Criação de sistemas web, sites, aplicativos, PDV e agendamento online para empresas "
                                         "de Recife, Carpina e todo Pernambuco. Peça um orçamento.",
                                 help_text="Até ~155 caracteres. É o texto cinza abaixo do título no Google.")
    palavras_chave = models.TextField(
        "palavras-chave", blank=True,
        default="sistemas em Pernambuco, criação de sites Recife, sistemas em Carpina, criação de sites Carpina, "
                "desenvolvimento de software Pernambuco, sistema de agendamento, PDV, cardápio digital, aplicativo")
    cidades = models.TextField(
        "cidades atendidas", help_text="Uma por linha. Vão para a seção de região e para os dados estruturados do Google.",
        default="Recife\nOlinda\nJaboatão dos Guararapes\nPaulista\nCamaragibe\nSão Lourenço da Mata\nCarpina\nPaudalho\n"
                "Lagoa de Itaenga\nTracunhaém\nNazaré da Mata\nFeira Nova\nGlória do Goitá\nLimoeiro\nBuenos Aires\n"
                "Vicência\nAliança\nTimbaúba\nGoiana\nVitória de Santo Antão\nGravatá\nCaruaru\nGaranhuns\nPetrolina")
    google_verificacao = models.CharField(
        "código de verificação do Google Search Console", max_length=120, blank=True,
        help_text='No Search Console escolha "Tag HTML" e cole aqui só o valor de content="…".')
    bing_verificacao = models.CharField("código de verificação do Bing", max_length=120, blank=True)
    ga4_id = models.CharField("ID do Google Analytics 4", max_length=30, blank=True, help_text="Ex.: G-XXXXXXX")
    perfil_google_url = models.URLField("link do Perfil da Empresa no Google", blank=True,
                                        help_text="Entra nos dados estruturados (sameAs) e no rodapé.")
    indexar = models.BooleanField("permitir que o Google indexe o site", default=True)

    class Meta:
        verbose_name = verbose_name_plural = "SEO / Google"

    def __str__(self):
        return "Configurações de SEO"

    def lista_cidades(self):
        return [c.strip() for c in self.cidades.splitlines() if c.strip()]


VALORES_PADRAO = """Foco no cliente: entendemos o negócio antes de escrever a primeira linha de código.
Transparência: escopo, prazos e investimento claros do início ao fim.
Qualidade: código limpo, testado e pensado para durar e evoluir.
Entregas contínuas: versões funcionando em ciclos curtos, com o cliente acompanhando.
Segurança e privacidade: dados protegidos e respeito à LGPD em tudo o que construímos.
Aprender sempre: tecnologia muda rápido, e a gente evolui junto com ela."""


class Institucional(Singleton):
    sobre = models.TextField(
        "quem somos",
        default="A ApSoft é uma empresa de criação de software. Desenvolvemos sistemas web, sites, aplicativos e "
                "plataformas SaaS para empresas que querem automatizar processos, vender mais e crescer com "
                "tecnologia própria.\n"
                "Além dos projetos sob medida, mantemos produtos próprios usados todos os dias por clínicas, "
                "barbearias, restaurantes, comércios e indústrias: ApPlanner, ApFood, ApPdv, Axion Social, GEOP e "
                "Talentos. Essa experiência com produto real é o que levamos para cada cliente.",
        help_text="Cada parágrafo em uma linha.")
    missao = models.TextField(
        "missão",
        default="Transformar a rotina das empresas em software simples, confiável e feito sob medida, para que nossos "
                "clientes trabalhem melhor, vendam mais e cresçam com tecnologia própria.")
    visao = models.TextField(
        "visão",
        default="Ser referência em desenvolvimento de sistemas e plataformas web, reconhecida pela qualidade das "
                "entregas, pela proximidade com os clientes e por produtos que resolvem problemas reais.")
    valores = models.TextField("valores", default=VALORES_PADRAO,
                               help_text='Um por linha, no formato "Título: descrição".')
    mostrar_regiao = models.BooleanField(
        "mostrar a seção Região no site", default=False,
        help_text="Exibe a seção de cidades atendidas na página inicial e o item Região no menu.")

    class Meta:
        verbose_name = verbose_name_plural = "sobre nós / páginas"

    def __str__(self):
        return "Sobre nós"

    def paragrafos(self):
        return [p.strip() for p in self.sobre.splitlines() if p.strip()]

    def lista_valores(self):
        itens = []
        for linha in self.valores.splitlines():
            if not linha.strip():
                continue
            titulo, _, texto = linha.partition(":")
            titulo, texto = (titulo.strip(), texto.strip()) if texto.strip() else ("", titulo.strip())
            itens.append((titulo, texto[:1].upper() + texto[1:]))
        return itens


class PerguntaFrequente(models.Model):
    ordem = models.PositiveIntegerField(default=0)
    pergunta = models.CharField(max_length=200)
    resposta = models.TextField()
    ativa = models.BooleanField(default=True)

    class Meta:
        ordering = ["ordem", "id"]
        verbose_name = "pergunta frequente"
        verbose_name_plural = "perguntas frequentes"

    def __str__(self):
        return self.pergunta


class ChecklistSEO(models.Model):
    ordem = models.PositiveIntegerField(default=0)
    item = models.CharField(max_length=160)
    como_fazer = models.TextField("como fazer", blank=True)
    link = models.URLField(blank=True)
    feito = models.BooleanField(default=False)
    feito_em = models.DateField(null=True, blank=True)
    observacao = models.CharField("observação", max_length=200, blank=True)

    class Meta:
        ordering = ["ordem"]
        verbose_name = "item do checklist do Google"
        verbose_name_plural = "checklist do Google"

    def __str__(self):
        return self.item


class TentativaLogin(models.Model):
    ip = models.GenericIPAddressField(null=True)
    usuario = models.CharField(max_length=150, blank=True)
    sucesso = models.BooleanField(default=False)
    quando = models.DateTimeField(auto_now_add=True, db_index=True)
    navegador = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-quando"]
        verbose_name = "tentativa de login"
        verbose_name_plural = "tentativas de login"

    def __str__(self):
        return f"{self.usuario or '-'} · {self.ip} · {'ok' if self.sucesso else 'falha'}"
