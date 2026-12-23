import secrets

from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

AREAS = [
    ("frontend", "Front-end"), ("backend", "Back-end"), ("fullstack", "Full stack"), ("mobile", "Mobile"),
    ("design", "UI/UX Design"), ("dados", "Dados / BI"), ("devops", "DevOps / Infra"), ("qa", "Qualidade (QA)"),
    ("suporte", "Suporte técnico"), ("marketing", "Marketing digital / Social media"),
    ("comercial", "Comercial / Vendas"), ("gestao", "Gestão de projetos"), ("outros", "Outros"),
]
NIVEIS = [("estagio", "Estágio"), ("junior", "Júnior"), ("pleno", "Pleno"), ("senior", "Sênior")]


class Vaga(models.Model):
    class Status(models.TextChoices):
        ABERTA = "aberta", "Aberta"
        PAUSADA = "pausada", "Pausada"
        ENCERRADA = "encerrada", "Encerrada"

    class Contratacao(models.TextChoices):
        CLT = "clt", "CLT"
        PJ = "pj", "PJ"
        ESTAGIO = "estagio", "Estágio"
        FREELA = "freela", "Freelancer / por projeto"

    class Modalidade(models.TextChoices):
        REMOTO = "remoto", "Remoto"
        HIBRIDO = "hibrido", "Híbrido"
        PRESENCIAL = "presencial", "Presencial"

    titulo = models.CharField("cargo", max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    area = models.CharField("área", max_length=20, choices=AREAS)
    nivel = models.CharField("nível", max_length=10, choices=NIVEIS, blank=True)
    contratacao = models.CharField("contratação", max_length=10, choices=Contratacao.choices, default=Contratacao.PJ)
    modalidade = models.CharField(max_length=12, choices=Modalidade.choices, default=Modalidade.REMOTO)
    local = models.CharField(max_length=80, blank=True, default="Pernambuco")
    resumo = models.CharField(max_length=200, help_text="Uma frase que aparece na lista de vagas.")
    descricao = models.TextField("sobre a vaga")
    requisitos = models.TextField(help_text="Um por linha.")
    diferenciais = models.TextField(blank=True, help_text="Um por linha.")
    beneficios = models.TextField("benefícios", blank=True, help_text="Um por linha.")
    faixa_salarial = models.CharField("faixa de remuneração", max_length=60, blank=True)
    pcd = models.BooleanField("vaga afirmativa PcD", default=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ABERTA, db_index=True)
    criada_em = models.DateTimeField(auto_now_add=True)
    atualizada_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-criada_em"]
        verbose_name = "vaga"

    def __str__(self):
        return self.titulo

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.titulo)[:120] or "vaga"
            slug, n = base, 2
            while Vaga.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, n = f"{base}-{n}", n + 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("talentos:vaga", args=[self.slug], urlconf="config.urls_site")

    @staticmethod
    def _linhas(t):
        return [l.strip("•- ").strip() for l in t.splitlines() if l.strip()]

    def lista_requisitos(self):
        return self._linhas(self.requisitos)

    def lista_diferenciais(self):
        return self._linhas(self.diferenciais)

    def lista_beneficios(self):
        return self._linhas(self.beneficios)


def caminho_curriculo(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"privado/curriculos/{timezone.now():%Y/%m}/{secrets.token_hex(8)}.{ext}"


class Candidato(models.Model):
    class Triagem(models.TextChoices):
        NOVO = "novo", "Novo"
        ANALISE = "analise", "Em análise"
        ENTREVISTA = "entrevista", "Entrevista"
        BANCO = "banco", "No banco de talentos"
        CONTRATADO = "contratado", "Contratado"
        DESCARTADO = "descartado", "Não seguiu"

    nome = models.CharField(max_length=120)
    email = models.EmailField("e-mail", unique=True)
    telefone = models.CharField("WhatsApp", max_length=20)
    cidade = models.CharField(max_length=80)
    uf = models.CharField("UF", max_length=2, default="PE")
    area = models.CharField("área principal", max_length=20, choices=AREAS)
    outras_areas = models.CharField("outras áreas", max_length=200, blank=True)
    nivel = models.CharField("nível", max_length=10, choices=NIVEIS)
    linkedin = models.URLField(blank=True)
    github = models.URLField("GitHub", blank=True)
    portfolio = models.URLField("portfólio", blank=True)
    tecnologias = models.CharField(max_length=250, blank=True, help_text="Ex.: Python, Django, React")
    pretensao = models.CharField("pretensão", max_length=60, blank=True)
    disponibilidade = models.CharField(max_length=60, blank=True)
    pcd = models.BooleanField("pessoa com deficiência", default=False)
    resumo = models.TextField("sobre você", max_length=1500, blank=True)
    curriculo = models.FileField("currículo", upload_to=caminho_curriculo)
    consentimento_em = models.DateTimeField("consentimento LGPD em", null=True, editable=False)
    triagem = models.CharField(max_length=12, choices=Triagem.choices, default=Triagem.NOVO, db_index=True)
    avaliacao = models.PositiveSmallIntegerField("avaliação (1-5)", null=True, blank=True)
    notas = models.TextField("notas internas", blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-atualizado_em"]
        verbose_name = "candidato"

    def __str__(self):
        return f"{self.nome} · {self.get_area_display()}"

    def link_curriculo(self):
        from django.conf import settings
        if not self.curriculo:
            return ""
        return f"{settings.ADMIN_URL}/privado/{self.curriculo.name.removeprefix('privado/')}"


class Candidatura(models.Model):
    class Status(models.TextChoices):
        RECEBIDA = "recebida", "Recebida"
        TRIAGEM = "triagem", "Em triagem"
        ENTREVISTA = "entrevista", "Entrevista"
        TESTE = "teste", "Teste técnico"
        APROVADA = "aprovada", "Aprovada"
        REPROVADA = "reprovada", "Não seguiu"

    vaga = models.ForeignKey(Vaga, on_delete=models.CASCADE, related_name="candidaturas")
    candidato = models.ForeignKey(Candidato, on_delete=models.CASCADE, related_name="candidaturas")
    mensagem = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.RECEBIDA, db_index=True)
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-criada_em"]
        unique_together = [("vaga", "candidato")]
        verbose_name = "candidatura"

    def __str__(self):
        return f"{self.candidato.nome} → {self.vaga}"
