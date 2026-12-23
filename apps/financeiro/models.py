from calendar import monthrange
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from django.db import models
from django.utils import timezone

from apps.comercial.models import Contrato, dinheiro
from apps.crm.models import Cliente


class Lancamento(models.Model):
    class Tipo(models.TextChoices):
        RECEITA = "receita", "Receita"
        DESPESA = "despesa", "Despesa"

    class Categoria(models.TextChoices):
        PROJETO = "projeto", "Projeto (parcela)"
        MENSALIDADE = "mensalidade", "Mensalidade / SaaS"
        HOSPEDAGEM = "hospedagem", "Hospedagem / servidor"
        DOMINIO = "dominio", "Domínio"
        FERRAMENTAS = "ferramentas", "Ferramentas e licenças"
        IMPOSTOS = "impostos", "Impostos (DAS/MEI)"
        MARKETING = "marketing", "Marketing"
        OUTROS = "outros", "Outros"

    class Forma(models.TextChoices):
        PIX = "pix", "PIX"
        BOLETO = "boleto", "Boleto"
        CARTAO = "cartao", "Cartão"
        TRANSFERENCIA = "transferencia", "Transferência"
        DINHEIRO = "dinheiro", "Dinheiro"

    tipo = models.CharField(max_length=8, choices=Tipo.choices, default=Tipo.RECEITA, db_index=True)
    categoria = models.CharField(max_length=12, choices=Categoria.choices, default=Categoria.PROJETO)
    descricao = models.CharField("descrição", max_length=160)
    cliente = models.ForeignKey(Cliente, null=True, blank=True, on_delete=models.PROTECT, related_name="lancamentos")
    contrato = models.ForeignKey(Contrato, null=True, blank=True, on_delete=models.CASCADE, related_name="lancamentos")
    vencimento = models.DateField(db_index=True)
    valor = models.DecimalField(max_digits=12, decimal_places=2)
    pago_em = models.DateField("pago em", null=True, blank=True)
    valor_pago = models.DecimalField("valor pago", max_digits=12, decimal_places=2, null=True, blank=True)
    forma = models.CharField("forma de pagamento", max_length=14, choices=Forma.choices, blank=True)
    comprovante = models.FileField(upload_to="privado/comprovantes/", blank=True)
    observacao = models.CharField("observação", max_length=200, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["vencimento"]
        verbose_name = "lançamento"
        verbose_name_plural = "financeiro · lançamentos"

    def __str__(self):
        return f"{self.descricao} · {dinheiro(self.valor)}"

    @property
    def situacao(self):
        if self.pago_em:
            return "pago"
        return "atrasado" if self.vencimento < timezone.localdate() else "aberto"

    def valor_fmt(self):
        return dinheiro(self.valor)

    def save(self, *args, **kwargs):
        if self.pago_em and self.valor_pago is None:
            self.valor_pago = self.valor
        if self.contrato and not self.cliente_id:
            self.cliente = self.contrato.cliente
        super().save(*args, **kwargs)


def _no_dia(ano, mes, dia):
    return date(ano, mes, min(dia, monthrange(ano, mes)[1]))


def _somar_meses(d, n, dia):
    m = d.month - 1 + n
    return _no_dia(d.year + m // 12, m % 12 + 1, dia)


def gerar_lancamentos(contrato: Contrato, meses_mensalidade=12):
    """Cria as parcelas do projeto e as mensalidades de um contrato. Não duplica."""
    criados = 0
    hoje = contrato.inicio or timezone.localdate()
    dia = contrato.dia_vencimento or 10
    if contrato.valor_total and not contrato.lancamentos.filter(categoria=Lancamento.Categoria.PROJETO).exists():
        n = max(contrato.num_parcelas, 1)
        base = (contrato.valor_total / n).quantize(Decimal("0.01"), ROUND_HALF_UP)
        for i in range(n):
            valor = base if i < n - 1 else contrato.valor_total - base * (n - 1)
            Lancamento.objects.create(
                tipo=Lancamento.Tipo.RECEITA, categoria=Lancamento.Categoria.PROJETO, contrato=contrato,
                cliente=contrato.cliente, descricao=f"{contrato.objeto} · parcela {i + 1}/{n}",
                vencimento=hoje if i == 0 else _somar_meses(hoje, i, dia), valor=valor)
            criados += 1
    if contrato.valor_mensal and not contrato.lancamentos.filter(categoria=Lancamento.Categoria.MENSALIDADE).exists():
        primeiro = _somar_meses(hoje, 1, dia)
        total = meses_mensalidade
        if contrato.fim:
            total = max(0, (contrato.fim.year - primeiro.year) * 12 + contrato.fim.month - primeiro.month + 1)
        for i in range(total):
            venc = _somar_meses(primeiro, i, dia)
            Lancamento.objects.create(
                tipo=Lancamento.Tipo.RECEITA, categoria=Lancamento.Categoria.MENSALIDADE, contrato=contrato,
                cliente=contrato.cliente, descricao=f"Mensalidade {venc:%m/%Y} · {contrato.objeto}",
                vencimento=venc, valor=contrato.valor_mensal)
            criados += 1
    return criados
