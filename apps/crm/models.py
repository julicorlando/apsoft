from django.db import models
from django.urls import reverse


class Cliente(models.Model):
    class Tipo(models.TextChoices):
        PJ = "PJ", "Pessoa jurídica"
        PF = "PF", "Pessoa física"

    tipo = models.CharField(max_length=2, choices=Tipo.choices, default=Tipo.PJ)
    nome = models.CharField("nome / razão social", max_length=180)
    nome_fantasia = models.CharField(max_length=120, blank=True)
    documento = models.CharField("CNPJ / CPF", max_length=20, blank=True)
    responsavel = models.CharField("responsável", max_length=120, blank=True)
    email = models.EmailField("e-mail", blank=True)
    telefone = models.CharField("WhatsApp / telefone", max_length=20, blank=True)
    cep = models.CharField("CEP", max_length=9, blank=True)
    endereco = models.CharField("endereço", max_length=200, blank=True)
    cidade = models.CharField(max_length=80, blank=True)
    uf = models.CharField("UF", max_length=2, blank=True, default="PE")
    site = models.URLField(blank=True)
    observacoes = models.TextField("observações", blank=True)
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "cliente"

    def __str__(self):
        return self.nome_fantasia or self.nome

    @property
    def whatsapp_digitos(self):
        d = "".join(c for c in self.telefone if c.isdigit())
        if d and not d.startswith("55") and len(d) <= 11:
            d = "55" + d
        return d


class Lead(models.Model):
    class Status(models.TextChoices):
        NOVO = "novo", "Novo"
        CONTATO = "contato", "Em contato"
        PROPOSTA = "proposta", "Proposta enviada"
        GANHO = "ganho", "Ganho"
        PERDIDO = "perdido", "Perdido"

    class Origem(models.TextChoices):
        SITE = "site", "Formulário do site"
        TELEGRAM = "telegram", "Telegram"
        INSTAGRAM = "instagram", "Instagram"
        INDICACAO = "indicacao", "Indicação"
        WHATSAPP = "whatsapp", "WhatsApp"
        OUTRO = "outro", "Outro"

    nome = models.CharField(max_length=120)
    empresa = models.CharField(max_length=120, blank=True)
    email = models.EmailField("e-mail", blank=True)
    whatsapp = models.CharField(max_length=20, blank=True)
    interesse = models.CharField(max_length=80, blank=True)
    orcamento_estimado = models.CharField("orçamento estimado", max_length=40, blank=True)
    mensagem = models.TextField(blank=True)
    origem = models.CharField(max_length=10, choices=Origem.choices, default=Origem.SITE)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.NOVO, db_index=True)
    cliente = models.ForeignKey(Cliente, null=True, blank=True, on_delete=models.SET_NULL, related_name="leads")
    proximo_contato = models.DateField("próximo contato", null=True, blank=True)
    notas = models.TextField(blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True, editable=False)
    criado_em = models.DateTimeField(auto_now_add=True, db_index=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "lead"

    def __str__(self):
        return f"{self.nome} · {self.interesse or self.get_origem_display()}"

    def converter_em_cliente(self):
        if self.cliente:
            return self.cliente
        c = Cliente.objects.create(
            nome=self.empresa or self.nome, responsavel=self.nome if self.empresa else "",
            tipo=Cliente.Tipo.PJ if self.empresa else Cliente.Tipo.PF,
            email=self.email, telefone=self.whatsapp,
            observacoes=f"Criado a partir do lead #{self.pk} ({self.get_origem_display()}).",
        )
        self.cliente = c
        self.save(update_fields=["cliente"])
        return c

    def get_admin_url(self):
        return reverse("admin:crm_lead_change", args=[self.pk])


class ConversaTelegram(models.Model):
    """Pessoa que conversou com o bot @ApSoftBrBot."""

    chat_id = models.BigIntegerField(unique=True)
    nome = models.CharField(max_length=120, blank=True)
    username = models.CharField(max_length=60, blank=True)
    produto = models.CharField("veio pelo produto", max_length=40, blank=True)
    lead = models.ForeignKey(Lead, null=True, blank=True, on_delete=models.SET_NULL)
    iniciada_em = models.DateTimeField(auto_now_add=True)
    ultima_mensagem_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-ultima_mensagem_em"]
        verbose_name = "conversa no Telegram"
        verbose_name_plural = "conversas no Telegram"

    def __str__(self):
        return f"{self.nome}{' @' + self.username if self.username else ''}"


class MensagemTelegram(models.Model):
    class Direcao(models.TextChoices):
        RECEBIDA = "in", "Cliente → ApSoft"
        ENVIADA = "out", "ApSoft → Cliente"

    conversa = models.ForeignKey(ConversaTelegram, on_delete=models.CASCADE, related_name="mensagens")
    direcao = models.CharField(max_length=3, choices=Direcao.choices)
    texto = models.TextField(blank=True)
    id_no_dono = models.BigIntegerField("id da mensagem repassada ao dono", null=True, blank=True, db_index=True)
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["criada_em"]
        verbose_name = "mensagem"
