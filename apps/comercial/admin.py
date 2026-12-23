from django.contrib import admin, messages
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from unfold.admin import ModelAdmin, StackedInline, TabularInline
from unfold.contrib.filters.admin import ChoicesDropdownFilter
from unfold.decorators import action, display

from .models import Contrato, EventoDocumento, ItemOrcamento, ModeloContrato, Orcamento, dinheiro
from .servicos import enviar_contrato_email, enviar_orcamento_email

CORES_ORC = {"Rascunho": "info", "Enviado": "primary", "Visualizado pelo cliente": "warning",
             "Aprovado": "success", "Recusado": "danger", "Expirado": "danger"}
CORES_CTR = {"Rascunho": "info", "Aguardando assinatura": "warning", "Ativo": "success",
             "Encerrado": "primary", "Cancelado": "danger"}


class ItemInline(TabularInline):
    model = ItemOrcamento
    fields = ["descricao", "detalhes", "quantidade", "valor_unitario", "recorrente", "ordem"]
    extra = 1
    ordering_field = "ordem"
    hide_ordering_field = True


class EventoInline(TabularInline):
    model = EventoDocumento
    fields = ["quando", "descricao", "ip"]
    readonly_fields = fields
    extra = 0
    can_delete = False
    tab = True
    verbose_name_plural = "histórico"

    def has_add_permission(self, request, obj=None):
        return False


def _voltar(request):
    return redirect(request.META.get("HTTP_REFERER", ".."))


@admin.register(Orcamento)
class OrcamentoAdmin(ModelAdmin):
    list_display = ["numero", "titulo", "para", "valor", "status_fmt", "validade", "criado_em"]
    list_filter = [("status", ChoicesDropdownFilter), "criado_em"]
    list_filter_submit = True
    search_fields = ["numero", "titulo", "cliente__nome", "lead__nome", "lead__empresa"]
    autocomplete_fields = ["cliente", "lead"]
    date_hierarchy = "criado_em"
    readonly_fields = ["painel_envio", "totais", "numero", "status_cliente"]
    fieldsets = [
        ("Envio para o cliente", {"fields": ["painel_envio"]}),
        ("Para quem", {"fields": ["cliente", "lead"]}),
        ("Proposta", {"fields": ["titulo", "apresentacao", "prazo_entrega", "validade"]}),
        ("Valores", {"fields": ["totais", "desconto", "condicoes", "observacoes"]}),
        ("Situação", {"fields": ["status", "status_cliente"]}),
    ]
    inlines = [ItemInline, EventoInline]
    actions_detail = ["enviar_email", "enviar_whatsapp", "marcar_enviado", "gerar_contrato", "duplicar"]
    warn_unsaved_form = True

    @display(description="Para")
    def para(self, obj):
        return obj.destinatario_empresa or "—"

    @display(description="Valor")
    def valor(self, obj):
        v = obj.total_unico_fmt()
        return f"{v} + {obj.total_mensal_fmt()}/mês" if obj.total_mensal else v

    @display(description="Status", label=CORES_ORC)
    def status_fmt(self, obj):
        return "Expirado" if obj.expirado else obj.get_status_display()

    @display(description="Totais")
    def totais(self, obj):
        if not obj.pk:
            return "Salve com os itens para ver os totais."
        partes = [f"Valor único: <b>{obj.total_unico_fmt()}</b>"]
        if obj.desconto:
            partes.append(f"(subtotal {dinheiro(obj.subtotal_unico)} − desconto {dinheiro(obj.desconto)})")
        if obj.total_mensal:
            partes.append(f"Mensal: <b>{obj.total_mensal_fmt()}</b>")
        return mark_safe("<div class='totais'>" + " · ".join(partes) + "</div>")

    @display(description="Resposta do cliente")
    def status_cliente(self, obj):
        if obj.aceite_nome:
            return f"Aprovado por {obj.aceite_nome} ({obj.aceite_documento}) em {timezone.localtime(obj.respondido_em):%d/%m/%Y %H:%M} · IP {obj.aceite_ip}"
        if obj.status == Orcamento.Status.RECUSADO:
            return f"Recusado em {timezone.localtime(obj.respondido_em):%d/%m/%Y %H:%M}. Motivo: {obj.motivo_recusa or '—'}"
        if obj.visualizado_em:
            return f"Visualizado {obj.visualizacoes}× · primeira vez em {timezone.localtime(obj.visualizado_em):%d/%m/%Y %H:%M}"
        return "Ainda não visualizado."

    @display(description="")
    def painel_envio(self, obj):
        if not obj.pk:
            return "Salve o orçamento para liberar o link, o PDF e o envio."
        return format_html(
            '<div class="painel-envio">'
            '<a class="btn" href="{pub}" target="_blank">🔗 Página do cliente (aceite online)</a>'
            '<a class="btn" href="{pdf}" target="_blank">📄 Baixar PDF</a>'
            '<a class="btn whats" href="{wa}" target="_blank">💬 Enviar pelo WhatsApp</a>'
            '<input readonly value="{pub}" onclick="this.select();navigator.clipboard&&navigator.clipboard.writeText(this.value)" title="Clique para copiar">'
            '<small>Para: {nome} · {email} · {tel}</small></div>',
            pub=obj.link_publico(), pdf=reverse("orcamento_pdf_admin", args=[obj.pk]), wa=obj.link_whatsapp(),
            nome=obj.destinatario_nome or "—", email=obj.destinatario_email or "sem e-mail",
            tel=obj.destinatario_whatsapp or "sem WhatsApp")

    def save_model(self, request, obj, form, change):
        if not obj.criado_por_id:
            obj.criado_por = request.user
        super().save_model(request, obj, form, change)

    def _marcar_enviado(self, orc, como):
        if orc.status == Orcamento.Status.RASCUNHO:
            orc.status = Orcamento.Status.ENVIADO
        orc.enviado_em = orc.enviado_em or timezone.now()
        orc.save(update_fields=["status", "enviado_em"])
        EventoDocumento.objects.create(orcamento=orc, descricao=f"Enviado ao cliente ({como})")
        if orc.lead and orc.lead.status in ("novo", "contato"):
            orc.lead.status = "proposta"
            orc.lead.save(update_fields=["status"])

    @action(description="Enviar por e-mail", icon="mail", variant="primary")
    def enviar_email(self, request, object_id):
        orc = Orcamento.objects.get(pk=object_id)
        if not orc.itens.exists():
            messages.error(request, "Adicione pelo menos um item antes de enviar.")
            return _voltar(request)
        try:
            enviar_orcamento_email(orc)
        except Exception as e:  # noqa: BLE001
            messages.error(request, f"Não foi possível enviar o e-mail: {e}")
            return _voltar(request)
        self._marcar_enviado(orc, f"e-mail para {orc.destinatario_email}")
        messages.success(request, f"Orçamento enviado para {orc.destinatario_email} com o PDF anexo.")
        return _voltar(request)

    @action(description="Enviar pelo WhatsApp", icon="chat")
    def enviar_whatsapp(self, request, object_id):
        orc = Orcamento.objects.get(pk=object_id)
        self._marcar_enviado(orc, "WhatsApp")
        return redirect(orc.link_whatsapp())

    @action(description="Marcar como enviado", icon="done")
    def marcar_enviado(self, request, object_id):
        self._marcar_enviado(Orcamento.objects.get(pk=object_id), "manual")
        messages.success(request, "Marcado como enviado.")
        return _voltar(request)

    @action(description="Gerar contrato", icon="contract")
    def gerar_contrato(self, request, object_id):
        orc = Orcamento.objects.get(pk=object_id)
        try:
            ctr = Contrato.de_orcamento(orc)
        except ValueError as e:
            messages.error(request, str(e))
            return _voltar(request)
        EventoDocumento.objects.create(orcamento=orc, descricao=f"Contrato {ctr.numero} gerado")
        messages.success(request, f"Contrato {ctr.numero} criado a partir do orçamento. Revise e envie.")
        return redirect(reverse("admin:comercial_contrato_change", args=[ctr.pk]))

    @action(description="Duplicar", icon="content_copy")
    def duplicar(self, request, object_id):
        orc = Orcamento.objects.get(pk=object_id)
        itens = list(orc.itens.all())
        novo = Orcamento.objects.create(
            cliente=orc.cliente, lead=orc.lead, titulo=f"{orc.titulo} (cópia)", apresentacao=orc.apresentacao,
            prazo_entrega=orc.prazo_entrega, condicoes=orc.condicoes, desconto=orc.desconto,
            observacoes=orc.observacoes, criado_por=request.user)
        for i in itens:
            i.pk = None
            i.orcamento = novo
            i.save()
        messages.success(request, f"Cópia {novo.numero} criada.")
        return redirect(reverse("admin:comercial_orcamento_change", args=[novo.pk]))


@admin.register(ModeloContrato)
class ModeloContratoAdmin(ModelAdmin):
    list_display = ["nome", "ativo"]


@admin.register(Contrato)
class ContratoAdmin(ModelAdmin):
    list_display = ["numero", "cliente", "tipo", "valores", "status_fmt", "inicio", "fim", "assinado"]
    list_filter = [("status", ChoicesDropdownFilter), "tipo"]
    list_filter_submit = True
    search_fields = ["numero", "objeto", "cliente__nome", "cliente__nome_fantasia"]
    autocomplete_fields = ["cliente", "orcamento"]
    readonly_fields = ["painel_envio", "assinatura"]
    fieldsets = [
        ("Envio e assinatura", {"fields": ["painel_envio", "assinatura", "arquivo_assinado"]}),
        ("Partes e objeto", {"fields": ["cliente", "orcamento", "tipo", "objeto", "prazo_entrega"]}),
        ("Valores", {"fields": ["valor_total", "num_parcelas", "valor_mensal", "dia_vencimento"]}),
        ("Vigência", {"fields": ["inicio", "fim", "renovacao_automatica", "status"]}),
        ("Texto do contrato", {"fields": ["modelo", "conteudo"]}),
        ("Interno", {"fields": ["observacoes"]}),
    ]
    inlines = [EventoInline]
    actions_detail = ["enviar_email", "enviar_whatsapp", "gerar_financeiro", "regerar_texto", "criar_projeto"]

    @display(description="Valores")
    def valores(self, obj):
        p = [obj.valor_total_fmt()] if obj.valor_total else []
        if obj.valor_mensal:
            p.append(f"{obj.valor_mensal_fmt()}/mês")
        return " + ".join(p) or "—"

    @display(description="Status", label=CORES_CTR)
    def status_fmt(self, obj):
        return obj.get_status_display()

    @display(description="Assinado", boolean=True)
    def assinado(self, obj):
        return bool(obj.assinado_em or obj.arquivo_assinado)

    @display(description="Aceite eletrônico")
    def assinatura(self, obj):
        if obj.assinado_em:
            return (f"Aceito por {obj.assinado_nome} ({obj.assinado_documento}) em "
                    f"{timezone.localtime(obj.assinado_em):%d/%m/%Y %H:%M} · IP {obj.assinado_ip}")
        return "Ainda não aceito pelo cliente."

    @display(description="")
    def painel_envio(self, obj):
        if not obj.pk:
            return "Salve o contrato para liberar link, PDF e envio."
        return format_html(
            '<div class="painel-envio">'
            '<a class="btn" href="{pub}" target="_blank">🔗 Página de aceite do cliente</a>'
            '<a class="btn" href="{pdf}" target="_blank">📄 Baixar PDF</a>'
            '<a class="btn whats" href="{wa}" target="_blank">💬 Enviar pelo WhatsApp</a>'
            '<input readonly value="{pub}" onclick="this.select()"></div>',
            pub=obj.link_publico(), pdf=reverse("contrato_pdf_admin", args=[obj.pk]), wa=obj.link_whatsapp())

    def _aguardando(self, ctr, como):
        if ctr.status == Contrato.Status.RASCUNHO:
            ctr.status = Contrato.Status.AGUARDANDO
            ctr.save(update_fields=["status"])
        EventoDocumento.objects.create(contrato=ctr, descricao=f"Enviado para assinatura ({como})")

    @action(description="Enviar por e-mail", icon="mail", variant="primary")
    def enviar_email(self, request, object_id):
        ctr = Contrato.objects.get(pk=object_id)
        try:
            enviar_contrato_email(ctr)
        except Exception as e:  # noqa: BLE001
            messages.error(request, f"Não foi possível enviar: {e}")
            return _voltar(request)
        self._aguardando(ctr, f"e-mail {ctr.cliente.email}")
        messages.success(request, "Contrato enviado por e-mail com o link de aceite e o PDF.")
        return _voltar(request)

    @action(description="Enviar pelo WhatsApp", icon="chat")
    def enviar_whatsapp(self, request, object_id):
        ctr = Contrato.objects.get(pk=object_id)
        self._aguardando(ctr, "WhatsApp")
        return redirect(ctr.link_whatsapp())

    @action(description="Gerar parcelas e mensalidades", icon="payments")
    def gerar_financeiro(self, request, object_id):
        from apps.financeiro.models import gerar_lancamentos
        n = gerar_lancamentos(Contrato.objects.get(pk=object_id))
        messages.success(request, f"{n} lançamento(s) criado(s) no financeiro." if n else
                         "Os lançamentos deste contrato já existem.")
        return _voltar(request)

    @action(description="Regerar texto do modelo", icon="refresh")
    def regerar_texto(self, request, object_id):
        ctr = Contrato.objects.get(pk=object_id)
        if ctr.assinado_em:
            messages.error(request, "Contrato já aceito pelo cliente: o texto não pode mudar.")
            return _voltar(request)
        ctr.conteudo = ctr.renderizar()
        ctr.save(update_fields=["conteudo"])
        messages.success(request, "Texto regerado a partir do modelo.")
        return _voltar(request)

    @action(description="Criar projeto", icon="rocket_launch")
    def criar_projeto(self, request, object_id):
        from apps.projetos.models import ETAPAS_PADRAO, Etapa, Projeto
        ctr = Contrato.objects.get(pk=object_id)
        p = Projeto.objects.create(nome=ctr.objeto, cliente=ctr.cliente, contrato=ctr)
        for i, t in enumerate(ETAPAS_PADRAO):
            Etapa.objects.create(projeto=p, titulo=t, ordem=i)
        messages.success(request, "Projeto criado com as etapas padrão.")
        return redirect(reverse("admin:projetos_projeto_change", args=[p.pk]))

    def get_readonly_fields(self, request, obj=None):
        ro = list(super().get_readonly_fields(request, obj))
        if obj and obj.assinado_em:
            ro += ["conteudo", "valor_total", "valor_mensal", "num_parcelas", "objeto", "cliente"]
        return ro
