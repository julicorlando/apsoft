from django.contrib import admin, messages
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.filters.admin import ChoicesDropdownFilter
from unfold.decorators import action, display

from .models import Cliente, ConversaTelegram, Lead, MensagemTelegram

CORES_LEAD = {"Novo": "info", "Em contato": "warning", "Proposta enviada": "primary", "Ganho": "success", "Perdido": "danger"}


@admin.register(Lead)
class LeadAdmin(ModelAdmin):
    list_display = ["nome", "empresa", "interesse", "origem", "status_fmt", "contato", "proximo_contato", "criado_em"]
    list_filter = [("status", ChoicesDropdownFilter), "origem", "criado_em"]
    list_filter_submit = True
    search_fields = ["nome", "empresa", "email", "whatsapp", "mensagem"]
    date_hierarchy = "criado_em"
    autocomplete_fields = ["cliente"]
    readonly_fields = ["criado_em", "atualizado_em", "ip"]
    fieldsets = [
        ("Contato", {"fields": ["nome", "empresa", "email", "whatsapp"]}),
        ("Oportunidade", {"fields": ["interesse", "orcamento_estimado", "mensagem", "origem"]}),
        ("Acompanhamento", {"fields": ["status", "proximo_contato", "notas", "cliente"]}),
        ("Registro", {"fields": ["criado_em", "atualizado_em", "ip"], "classes": ["collapse"]}),
    ]
    actions = ["marcar_contato", "marcar_perdido"]
    actions_detail = ["converter", "criar_orcamento"]

    @display(description="Status", label=CORES_LEAD)
    def status_fmt(self, obj):
        return obj.get_status_display()

    @display(description="Contato")
    def contato(self, obj):
        partes = []
        if obj.whatsapp:
            d = "".join(c for c in obj.whatsapp if c.isdigit())
            d = d if d.startswith("55") else "55" + d
            partes.append(format_html('<a href="https://wa.me/{}" target="_blank">WhatsApp</a>', d))
        if obj.email:
            partes.append(format_html('<a href="mailto:{}">e-mail</a>', obj.email))
        return format_html(" · ".join(["{}"] * len(partes)), *partes) if partes else "—"

    @admin.action(description="Marcar como “Em contato”")
    def marcar_contato(self, request, qs):
        qs.update(status=Lead.Status.CONTATO)

    @admin.action(description="Marcar como perdido")
    def marcar_perdido(self, request, qs):
        qs.update(status=Lead.Status.PERDIDO)

    @action(description="Converter em cliente", icon="person_add")
    def converter(self, request, object_id):
        c = Lead.objects.get(pk=object_id).converter_em_cliente()
        messages.success(request, f"Cliente “{c}” criado/vinculado.")
        return redirect(reverse("admin:crm_cliente_change", args=[c.pk]))

    @action(description="Criar orçamento", icon="request_quote", variant="primary")
    def criar_orcamento(self, request, object_id):
        from apps.comercial.models import Orcamento
        lead = Lead.objects.get(pk=object_id)
        orc = Orcamento.objects.create(lead=lead, cliente=lead.cliente,
                                       titulo=lead.interesse or "Proposta de desenvolvimento",
                                       apresentacao=lead.mensagem, criado_por=request.user)
        if lead.status in (Lead.Status.NOVO, Lead.Status.CONTATO):
            lead.status = Lead.Status.PROPOSTA
            lead.save(update_fields=["status"])
        messages.success(request, f"Orçamento {orc.numero} criado. Adicione os itens.")
        return redirect(reverse("admin:comercial_orcamento_change", args=[orc.pk]))


class LeadInline(TabularInline):
    model = Lead
    fields = ["nome", "interesse", "status", "criado_em"]
    readonly_fields = fields
    extra = 0
    can_delete = False
    show_change_link = True
    tab = True
    verbose_name_plural = "leads"


@admin.register(Cliente)
class ClienteAdmin(ModelAdmin):
    list_display = ["__str__", "tipo", "documento", "responsavel", "telefone", "cidade", "ativo"]
    list_filter = ["tipo", "ativo", "cidade"]
    search_fields = ["nome", "nome_fantasia", "documento", "email", "responsavel"]
    readonly_fields = ["resumo"]
    fieldsets = [
        (None, {"fields": ["resumo"]}),
        ("Cadastro", {"fields": ["tipo", "nome", "nome_fantasia", "documento", "responsavel"]}),
        ("Contato", {"fields": ["email", "telefone", "site"]}),
        ("Endereço", {"fields": ["cep", "endereco", "cidade", "uf"]}),
        ("Outros", {"fields": ["observacoes", "ativo"]}),
    ]
    inlines = [LeadInline]

    @display(description="Resumo do cliente")
    def resumo(self, obj):
        if not obj.pk:
            return "—"
        from apps.comercial.models import dinheiro
        from django.db.models import Sum
        orc = obj.orcamentos.count()
        ctr = obj.contratos.filter(status="ativo").count()
        proj = obj.projetos.exclude(status="cancelado").count()
        aberto = obj.lancamentos.filter(tipo="receita", pago_em__isnull=True).aggregate(s=Sum("valor"))["s"] or 0
        pago = obj.lancamentos.filter(tipo="receita", pago_em__isnull=False).aggregate(s=Sum("valor_pago"))["s"] or 0

        def link(nome, rota, n):
            return f'<a href="{reverse(rota)}?cliente__id__exact={obj.pk}">{n} {nome}</a>'
        return format_html(
            '<div class="resumo-cliente">{} · {} · {} · <span>A receber: <b>{}</b></span> · <span>Recebido: <b>{}</b></span></div>',
            mark_safe(link("orçamento(s)", "admin:comercial_orcamento_changelist", orc)),
            mark_safe(link("contrato(s) ativo(s)", "admin:comercial_contrato_changelist", ctr)),
            mark_safe(link("projeto(s)", "admin:projetos_projeto_changelist", proj)),
            dinheiro(aberto), dinheiro(pago))


class MensagemInline(TabularInline):
    model = MensagemTelegram
    fields = ["criada_em", "direcao", "texto"]
    readonly_fields = fields
    extra = 0
    can_delete = False


@admin.register(ConversaTelegram)
class ConversaAdmin(ModelAdmin):
    list_display = ["__str__", "produto", "lead", "iniciada_em", "ultima_mensagem_em"]
    search_fields = ["nome", "username"]
    readonly_fields = ["chat_id", "nome", "username", "produto", "iniciada_em", "ultima_mensagem_em", "como_responder"]
    fields = ["como_responder", "nome", "username", "produto", "lead", "iniciada_em", "ultima_mensagem_em"]
    inlines = [MensagemInline]

    @display(description="Como responder")
    def como_responder(self, obj):
        return "No seu Telegram, toque em “Responder” na mensagem que o bot repassou. O bot entrega a resposta ao cliente."

    def has_add_permission(self, request):
        return False
