import secrets
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.template import Context, Template
from django.urls import reverse
from django.utils import timezone

from apps.crm.models import Cliente, Lead

URLS_SITE = "config.urls_site"


def gerar_token():
    return secrets.token_urlsafe(24)


def dinheiro(v):
    v = Decimal(v or 0).quantize(Decimal("0.01"))
    inteiro, dec = f"{v:,.2f}".split(".")
    return "R$ " + inteiro.replace(",", ".") + "," + dec


class Orcamento(models.Model):
    class Status(models.TextChoices):
        RASCUNHO = "rascunho", "Rascunho"
        ENVIADO = "enviado", "Enviado"
        VISUALIZADO = "visualizado", "Visualizado pelo cliente"
        APROVADO = "aprovado", "Aprovado"
        RECUSADO = "recusado", "Recusado"
        EXPIRADO = "expirado", "Expirado"

    numero = models.CharField("número", max_length=20, blank=True, editable=False, db_index=True)
    cliente = models.ForeignKey(Cliente, null=True, blank=True, on_delete=models.PROTECT, related_name="orcamentos")
    lead = models.ForeignKey(Lead, null=True, blank=True, on_delete=models.SET_NULL, related_name="orcamentos",
                             help_text="Use quando ainda não for cliente cadastrado.")
    titulo = models.CharField("título", max_length=140, help_text="Ex.: Desenvolvimento do site institucional")
    apresentacao = models.TextField("apresentação / escopo", blank=True,
                                    help_text="Texto que abre o orçamento: o que será entregue.")
    validade = models.DateField(null=True, blank=True)
    prazo_entrega = models.CharField("prazo de entrega", max_length=80, blank=True, help_text="Ex.: 30 dias úteis")
    condicoes = models.TextField("condições de pagamento", blank=True)
    desconto = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Em R$, sobre o valor único.")
    observacoes = models.TextField("observações", blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.RASCUNHO, db_index=True)
    token = models.CharField(max_length=40, default=gerar_token, unique=True, editable=False)
    enviado_em = models.DateTimeField(null=True, blank=True, editable=False)
    visualizado_em = models.DateTimeField(null=True, blank=True, editable=False)
    visualizacoes = models.PositiveIntegerField(default=0, editable=False)
    respondido_em = models.DateTimeField(null=True, blank=True, editable=False)
    aceite_nome = models.CharField("aceito por", max_length=120, blank=True, editable=False)
    aceite_documento = models.CharField("CPF/CNPJ informado no aceite", max_length=20, blank=True, editable=False)
    aceite_ip = models.GenericIPAddressField(null=True, blank=True, editable=False)
    motivo_recusa = models.TextField(blank=True, editable=False)
    criado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, editable=False)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "orçamento"

    def __str__(self):
        return f"{self.numero} · {self.titulo}"

    def save(self, *args, **kwargs):
        if not self.validade:
            from apps.core.models import Empresa
            emp = Empresa.atual()
            self.validade = timezone.localdate() + timedelta(days=emp.validade_padrao_dias)
            if not self.condicoes:
                self.condicoes = emp.condicoes_padrao
        super().save(*args, **kwargs)
        if not self.numero:
            self.numero = f"ORC-{self.criado_em:%Y}-{self.pk:04d}"
            super().save(update_fields=["numero"])

    # --- destinatário -------------------------------------------------------
    @property
    def destinatario_nome(self):
        if self.cliente:
            return self.cliente.responsavel or str(self.cliente)
        return self.lead.nome if self.lead else ""

    @property
    def destinatario_empresa(self):
        if self.cliente:
            return str(self.cliente)
        return (self.lead.empresa or self.lead.nome) if self.lead else ""

    @property
    def destinatario_email(self):
        return (self.cliente.email if self.cliente else "") or (self.lead.email if self.lead else "")

    @property
    def destinatario_whatsapp(self):
        tel = (self.cliente.telefone if self.cliente else "") or (self.lead.whatsapp if self.lead else "")
        d = "".join(c for c in tel if c.isdigit())
        return ("55" + d) if d and not d.startswith("55") and len(d) <= 11 else d

    # --- valores -------------------------------------------------------------
    @property
    def subtotal_unico(self):
        return sum((i.total for i in self.itens.all() if not i.recorrente), Decimal(0))

    @property
    def total_unico(self):
        return max(self.subtotal_unico - (self.desconto or 0), Decimal(0))

    @property
    def total_mensal(self):
        return sum((i.total for i in self.itens.all() if i.recorrente), Decimal(0))

    def total_unico_fmt(self):
        return dinheiro(self.total_unico)

    def total_mensal_fmt(self):
        return dinheiro(self.total_mensal)

    # --- links ----------------------------------------------------------------
    def link_publico(self):
        return f"{settings.SITE_URL}{reverse('orcamento_publico', args=[self.token], urlconf=URLS_SITE)}"

    def link_pdf(self):
        return f"{settings.SITE_URL}{reverse('orcamento_pdf', args=[self.token], urlconf=URLS_SITE)}"

    def link_whatsapp(self):
        from urllib.parse import quote
        texto = (f"Olá, {self.destinatario_nome.split(' ')[0] if self.destinatario_nome else ''}! "
                 f"Segue o orçamento da ApSoft para *{self.titulo}* ({self.numero}).\n\n"
                 f"Você pode ver os detalhes, baixar o PDF e aprovar por aqui:\n{self.link_publico()}")
        base = f"https://wa.me/{self.destinatario_whatsapp}" if self.destinatario_whatsapp else "https://wa.me/"
        return f"{base}?text={quote(texto)}"

    @property
    def expirado(self):
        return self.validade and self.validade < timezone.localdate() and self.status in (
            self.Status.ENVIADO, self.Status.VISUALIZADO, self.Status.RASCUNHO)

    @property
    def pode_responder(self):
        return self.status in (self.Status.ENVIADO, self.Status.VISUALIZADO) and not self.expirado


class ItemOrcamento(models.Model):
    orcamento = models.ForeignKey(Orcamento, on_delete=models.CASCADE, related_name="itens")
    descricao = models.CharField("item", max_length=160)
    detalhes = models.TextField(blank=True)
    quantidade = models.DecimalField(max_digits=8, decimal_places=2, default=1)
    valor_unitario = models.DecimalField("valor unitário", max_digits=10, decimal_places=2)
    recorrente = models.BooleanField("mensal", default=False, help_text="Marque para mensalidades (hospedagem, SaaS, suporte).")
    ordem = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["ordem", "pk"]
        verbose_name = "item"

    def __str__(self):
        return self.descricao

    @property
    def total(self):
        return (self.quantidade or 0) * (self.valor_unitario or 0)

    def total_fmt(self):
        return dinheiro(self.total)

    def unitario_fmt(self):
        return dinheiro(self.valor_unitario)


class ModeloContrato(models.Model):
    nome = models.CharField(max_length=100)
    corpo = models.TextField(
        help_text="Use variáveis: {{ cliente.nome }}, {{ cliente.documento }}, {{ cliente.endereco }}, "
                  "{{ cliente.cidade }}, {{ empresa.nome }}, {{ empresa.razao_social }}, {{ empresa.cnpj }}, "
                  "{{ contrato.objeto }}, {{ contrato.valor_total_fmt }}, {{ contrato.valor_mensal_fmt }}, "
                  "{{ contrato.num_parcelas }}, {{ contrato.dia_vencimento }}, {{ contrato.inicio|date:'d/m/Y' }}, "
                  "{{ contrato.fim|date:'d/m/Y' }}, {{ contrato.prazo_entrega }}, {{ hoje|date:'d \\d\\e F \\d\\e Y' }}")
    ativo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "modelo de contrato"
        verbose_name_plural = "modelos de contrato"

    def __str__(self):
        return self.nome


class Contrato(models.Model):
    class Tipo(models.TextChoices):
        DESENVOLVIMENTO = "desenvolvimento", "Desenvolvimento (projeto)"
        SAAS = "saas", "Licença SaaS (mensal)"
        HOSPEDAGEM = "hospedagem", "Hospedagem e manutenção"
        SUPORTE = "suporte", "Suporte / evolução mensal"
        OUTRO = "outro", "Outro"

    class Status(models.TextChoices):
        RASCUNHO = "rascunho", "Rascunho"
        AGUARDANDO = "aguardando", "Aguardando assinatura"
        ATIVO = "ativo", "Ativo"
        ENCERRADO = "encerrado", "Encerrado"
        CANCELADO = "cancelado", "Cancelado"

    numero = models.CharField("número", max_length=20, blank=True, editable=False, db_index=True)
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name="contratos")
    orcamento = models.ForeignKey(Orcamento, null=True, blank=True, on_delete=models.SET_NULL, related_name="contratos")
    modelo = models.ForeignKey(ModeloContrato, null=True, blank=True, on_delete=models.SET_NULL)
    tipo = models.CharField(max_length=20, choices=Tipo.choices, default=Tipo.DESENVOLVIMENTO)
    objeto = models.CharField(max_length=200, help_text="O que está sendo contratado.")
    valor_total = models.DecimalField("valor do projeto", max_digits=12, decimal_places=2, default=0)
    num_parcelas = models.PositiveIntegerField("parcelas do projeto", default=1)
    valor_mensal = models.DecimalField("mensalidade", max_digits=10, decimal_places=2, default=0)
    dia_vencimento = models.PositiveSmallIntegerField("dia de vencimento", default=10)
    prazo_entrega = models.CharField("prazo de entrega", max_length=80, blank=True)
    inicio = models.DateField("início", default=timezone.localdate)
    fim = models.DateField("término", null=True, blank=True, help_text="Vazio = prazo indeterminado.")
    renovacao_automatica = models.BooleanField("renovação automática", default=True)
    conteudo = models.TextField("texto do contrato", blank=True,
                                help_text="Gerado a partir do modelo ao salvar (se vazio). Pode ser editado.")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.RASCUNHO, db_index=True)
    token = models.CharField(max_length=40, default=gerar_token, unique=True, editable=False)
    assinado_em = models.DateTimeField(null=True, blank=True, editable=False)
    assinado_nome = models.CharField("assinado por", max_length=120, blank=True, editable=False)
    assinado_documento = models.CharField("CPF/CNPJ do assinante", max_length=20, blank=True, editable=False)
    assinado_ip = models.GenericIPAddressField(null=True, blank=True, editable=False)
    arquivo_assinado = models.FileField("contrato assinado (PDF)", upload_to="privado/contratos/", blank=True,
                                        help_text="Opcional: anexe a via assinada (ex.: gov.br, cartório).")
    observacoes = models.TextField("observações internas", blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "contrato"

    def __str__(self):
        return f"{self.numero} · {self.cliente}"

    def valor_total_fmt(self):
        return dinheiro(self.valor_total)

    def valor_mensal_fmt(self):
        return dinheiro(self.valor_mensal)

    def renderizar(self):
        from apps.core.models import Empresa
        if not self.modelo:
            return ""
        return Template(self.modelo.corpo).render(Context({
            "cliente": self.cliente, "empresa": Empresa.atual(), "contrato": self, "hoje": timezone.localdate()}))

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        mudou = []
        if not self.numero:
            self.numero = f"CTR-{self.criado_em:%Y}-{self.pk:04d}"
            mudou.append("numero")
        if not self.conteudo and self.modelo:
            self.conteudo = self.renderizar()
            mudou.append("conteudo")
        if mudou:
            super().save(update_fields=mudou)

    def link_publico(self):
        return f"{settings.SITE_URL}{reverse('contrato_publico', args=[self.token], urlconf=URLS_SITE)}"

    def link_whatsapp(self):
        from urllib.parse import quote
        texto = (f"Olá! Segue o contrato {self.numero} da ApSoft ({self.objeto}) para leitura e aceite eletrônico:\n"
                 f"{self.link_publico()}")
        d = self.cliente.whatsapp_digitos
        return f"https://wa.me/{d}?text={quote(texto)}" if d else f"https://wa.me/?text={quote(texto)}"

    @property
    def vence_em_breve(self):
        return self.fim and self.status == self.Status.ATIVO and self.fim <= timezone.localdate() + timedelta(days=30)

    @classmethod
    def de_orcamento(cls, orc: "Orcamento"):
        cliente = orc.cliente or (orc.lead.converter_em_cliente() if orc.lead else None)
        if not cliente:
            raise ValueError("O orçamento precisa de um cliente ou lead.")
        if not orc.cliente:
            orc.cliente = cliente
            orc.save(update_fields=["cliente"])
        modelo = ModeloContrato.objects.filter(ativo=True).first()
        tipo = cls.Tipo.SAAS if orc.total_unico == 0 and orc.total_mensal > 0 else cls.Tipo.DESENVOLVIMENTO
        return cls.objects.create(
            cliente=cliente, orcamento=orc, modelo=modelo, tipo=tipo, objeto=orc.titulo,
            valor_total=orc.total_unico, valor_mensal=orc.total_mensal, prazo_entrega=orc.prazo_entrega,
            num_parcelas=2 if orc.total_unico > 0 else 1,
        )


class EventoDocumento(models.Model):
    """Histórico do que aconteceu com orçamentos e contratos (auditoria)."""

    orcamento = models.ForeignKey(Orcamento, null=True, blank=True, on_delete=models.CASCADE, related_name="eventos")
    contrato = models.ForeignKey(Contrato, null=True, blank=True, on_delete=models.CASCADE, related_name="eventos")
    descricao = models.CharField(max_length=200)
    ip = models.GenericIPAddressField(null=True, blank=True)
    navegador = models.CharField(max_length=255, blank=True)
    quando = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-quando"]
        verbose_name = "evento"

    def __str__(self):
        return self.descricao
