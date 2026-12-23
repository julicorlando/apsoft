from django.contrib import admin
from django.db.models import Q, Sum
from django.utils import timezone
from unfold.admin import ModelAdmin
from unfold.decorators import display

from apps.comercial.models import dinheiro

from .models import Lancamento


class SituacaoFiltro(admin.SimpleListFilter):
    title = "situação"
    parameter_name = "situacao"

    def lookups(self, request, model_admin):
        return [("aberto", "A vencer"), ("atrasado", "Atrasados"), ("pago", "Pagos"), ("mes", "Vencem este mês")]

    def queryset(self, request, qs):
        hoje = timezone.localdate()
        v = self.value()
        if v == "aberto":
            return qs.filter(pago_em__isnull=True, vencimento__gte=hoje)
        if v == "atrasado":
            return qs.filter(pago_em__isnull=True, vencimento__lt=hoje)
        if v == "pago":
            return qs.filter(pago_em__isnull=False)
        if v == "mes":
            return qs.filter(vencimento__year=hoje.year, vencimento__month=hoje.month)
        return qs


@admin.register(Lancamento)
class LancamentoAdmin(ModelAdmin):
    list_display = ["vencimento", "descricao", "cliente", "categoria", "tipo_fmt", "valor_fmt_col", "situacao_fmt", "pago_em"]
    list_filter = [SituacaoFiltro, "tipo", "categoria", "vencimento"]
    search_fields = ["descricao", "cliente__nome", "cliente__nome_fantasia", "contrato__numero"]
    autocomplete_fields = ["cliente", "contrato"]
    date_hierarchy = "vencimento"
    actions = ["marcar_pago_hoje"]
    fieldsets = [
        (None, {"fields": ["tipo", "categoria", "descricao", "cliente", "contrato"]}),
        ("Valores", {"fields": ["vencimento", "valor", "pago_em", "valor_pago", "forma", "comprovante", "observacao"]}),
    ]

    @display(description="Tipo", label={"Receita": "success", "Despesa": "danger"})
    def tipo_fmt(self, obj):
        return obj.get_tipo_display()

    @display(description="Valor", ordering="valor")
    def valor_fmt_col(self, obj):
        return obj.valor_fmt()

    @display(description="Situação", label={"pago": "success", "aberto": "info", "atrasado": "danger"})
    def situacao_fmt(self, obj):
        return obj.situacao

    @admin.action(description="Marcar como pago hoje")
    def marcar_pago_hoje(self, request, qs):
        hoje = timezone.localdate()
        for l in qs.filter(pago_em__isnull=True):
            l.pago_em = hoje
            l.save()

    def changelist_view(self, request, extra_context=None):
        resp = super().changelist_view(request, extra_context)
        try:
            qs = resp.context_data["cl"].queryset
        except (AttributeError, KeyError):
            return resp
        hoje = timezone.localdate()
        rec = qs.filter(tipo="receita")
        desp = qs.filter(tipo="despesa")
        resp.context_data["resumo_financeiro"] = [
            ("Receitas a receber", dinheiro(rec.filter(pago_em__isnull=True).aggregate(s=Sum("valor"))["s"])),
            ("Recebido", dinheiro(rec.filter(pago_em__isnull=False).aggregate(s=Sum("valor_pago"))["s"])),
            ("Atrasado", dinheiro(rec.filter(pago_em__isnull=True, vencimento__lt=hoje).aggregate(s=Sum("valor"))["s"])),
            ("Despesas em aberto", dinheiro(desp.filter(pago_em__isnull=True).aggregate(s=Sum("valor"))["s"])),
        ]
        return resp

    list_before_template = "admin/financeiro_resumo.html"
