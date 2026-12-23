from datetime import timedelta

from django.db.models import Q, Sum
from django.urls import reverse
from django.utils import timezone


def _soma(qs, campo="valor"):
    return qs.aggregate(s=Sum(campo))["s"] or 0


def dashboard_callback(request, context):
    from apps.comercial.models import Contrato, Orcamento, dinheiro
    from apps.crm.models import Lead
    from apps.financeiro.models import Lancamento
    from apps.projetos.models import Projeto
    from apps.talentos.models import Candidatura, Vaga

    hoje = timezone.localdate()
    ini_mes = hoje.replace(day=1)
    em30 = hoje + timedelta(days=30)

    receitas = Lancamento.objects.filter(tipo="receita")
    a_receber_30 = _soma(receitas.filter(pago_em__isnull=True, vencimento__lte=em30))
    atrasado_qs = receitas.filter(pago_em__isnull=True, vencimento__lt=hoje)
    recebido_mes = _soma(receitas.filter(pago_em__gte=ini_mes), "valor_pago")
    mrr = _soma(Contrato.objects.filter(status="ativo"), "valor_mensal")

    orc_mes = Orcamento.objects.filter(criado_em__date__gte=ini_mes)
    aprovados_mes = Orcamento.objects.filter(status="aprovado", respondido_em__date__gte=ini_mes)
    valor_aprovado = sum(o.total_unico for o in aprovados_mes.prefetch_related("itens"))
    enviados_total = Orcamento.objects.exclude(status="rascunho").count()
    conversao = round(100 * Orcamento.objects.filter(status="aprovado").count() / enviados_total) if enviados_total else 0

    def url(nome, qs=""):
        return reverse(nome) + (f"?{qs}" if qs else "")

    context.update({
        "kpis": [
            {"titulo": "Leads novos", "valor": Lead.objects.filter(status="novo").count(),
             "sub": f"{Lead.objects.filter(criado_em__date__gte=ini_mes).count()} no mês",
             "url": url("admin:crm_lead_changelist", "status__exact=novo"), "icone": "person_search"},
            {"titulo": "Orçamentos aprovados no mês", "valor": dinheiro(valor_aprovado),
             "sub": f"{aprovados_mes.count()} aprovados · {orc_mes.count()} criados · conversão {conversao}%",
             "url": url("admin:comercial_orcamento_changelist", "status__exact=aprovado"), "icone": "request_quote"},
            {"titulo": "Recebido no mês", "valor": dinheiro(recebido_mes), "sub": f"MRR (mensalidades): {dinheiro(mrr)}",
             "url": url("admin:financeiro_lancamento_changelist", "situacao=pago"), "icone": "savings"},
            {"titulo": "A receber em 30 dias", "valor": dinheiro(a_receber_30),
             "sub": f"Atrasado: {dinheiro(_soma(atrasado_qs))} ({atrasado_qs.count()})",
             "url": url("admin:financeiro_lancamento_changelist", "situacao=atrasado"), "icone": "schedule",
             "alerta": atrasado_qs.exists()},
        ],
        "orc_aguardando": Orcamento.objects.filter(status__in=["enviado", "visualizado"]).select_related("cliente", "lead")[:6],
        "vencimentos": receitas.filter(pago_em__isnull=True, vencimento__lte=em30).select_related("cliente").order_by("vencimento")[:8],
        "projetos": Projeto.objects.filter(status__in=["planejamento", "desenvolvimento", "homologacao"]).select_related("cliente")[:6],
        "contratos_vencendo": Contrato.objects.filter(status="ativo", fim__isnull=False, fim__lte=em30).select_related("cliente")[:5],
        "leads": Lead.objects.filter(Q(status="novo") | Q(proximo_contato__lte=hoje)).exclude(status__in=["ganho", "perdido"])[:6],
        "talentos": {
            "vagas": Vaga.objects.filter(status="aberta").count(),
            "novas": Candidatura.objects.filter(status="recebida").count(),
        },
        "hoje": hoje,
        "links": {
            "novo_orc": reverse("admin:comercial_orcamento_add"),
            "novo_lead": reverse("admin:crm_lead_add"),
            "novo_lanc": reverse("admin:financeiro_lancamento_add"),
            "nova_logo": reverse("admin:vitrine_parceiro_add"),
            "nova_vaga": reverse("admin:talentos_vaga_add"),
            "seo": reverse("admin:core_seo_changelist"),
            "candidaturas": reverse("admin:talentos_candidatura_changelist") + "?status__exact=recebida",
        },
    })
    return context
