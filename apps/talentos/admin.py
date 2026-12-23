from django.contrib import admin
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.filters.admin import ChoicesDropdownFilter
from unfold.decorators import display

from .models import Candidato, Candidatura, Vaga

CORES_TRIAGEM = {"Novo": "info", "Em análise": "warning", "Entrevista": "primary", "No banco de talentos": "info",
                 "Contratado": "success", "Não seguiu": "danger"}
CORES_CAND = {"Recebida": "info", "Em triagem": "warning", "Entrevista": "primary", "Teste técnico": "primary",
              "Aprovada": "success", "Não seguiu": "danger"}


class CandidaturaVagaInline(TabularInline):
    model = Candidatura
    fields = ["candidato", "status", "criada_em"]
    readonly_fields = ["candidato", "criada_em"]
    extra = 0
    show_change_link = True
    tab = True


@admin.register(Vaga)
class VagaAdmin(ModelAdmin):
    list_display = ["titulo", "area", "nivel", "contratacao", "modalidade", "status_fmt", "inscritos", "criada_em", "ver"]
    list_filter = ["status", "area", "modalidade", "contratacao"]
    search_fields = ["titulo", "descricao"]
    prepopulated_fields = {"slug": ["titulo"]}
    fieldsets = [
        (None, {"fields": ["titulo", "slug", "status", "resumo"]}),
        ("Perfil", {"fields": ["area", "nivel", "contratacao", "modalidade", "local", "faixa_salarial", "pcd"]}),
        ("Descrição", {"fields": ["descricao", "requisitos", "diferenciais", "beneficios"]}),
    ]
    inlines = [CandidaturaVagaInline]

    @display(description="Status", label={"Aberta": "success", "Pausada": "warning", "Encerrada": "danger"})
    def status_fmt(self, obj):
        return obj.get_status_display()

    @display(description="Inscritos")
    def inscritos(self, obj):
        return obj.candidaturas.count()

    @display(description="")
    def ver(self, obj):
        from django.conf import settings
        return format_html('<a href="{}{}" target="_blank">ver no site ↗</a>', settings.SITE_URL, obj.get_absolute_url())


class CandidaturaInline(TabularInline):
    model = Candidatura
    fields = ["vaga", "status", "mensagem", "criada_em"]
    readonly_fields = ["vaga", "mensagem", "criada_em"]
    extra = 0
    tab = True


@admin.register(Candidato)
class CandidatoAdmin(ModelAdmin):
    list_display = ["nome", "area", "nivel", "cidade", "triagem_fmt", "avaliacao", "cv", "contato", "atualizado_em"]
    list_filter = [("triagem", ChoicesDropdownFilter), "area", "nivel", "uf", "pcd"]
    list_filter_submit = True
    search_fields = ["nome", "email", "cidade", "tecnologias", "resumo"]
    readonly_fields = ["cv", "contato", "consentimento_em", "criado_em", "atualizado_em"]
    fieldsets = [
        ("Triagem", {"fields": ["triagem", "avaliacao", "notas"]}),
        ("Candidato", {"fields": ["nome", "email", "telefone", "contato", "cidade", "uf", "pcd"]}),
        ("Perfil", {"fields": ["area", "outras_areas", "nivel", "tecnologias", "pretensao", "disponibilidade", "resumo"]}),
        ("Links e currículo", {"fields": ["linkedin", "github", "portfolio", "cv", "curriculo"]}),
        ("LGPD", {"fields": ["consentimento_em", "criado_em", "atualizado_em"], "classes": ["collapse"]}),
    ]
    inlines = [CandidaturaInline]

    @display(description="Triagem", label=CORES_TRIAGEM)
    def triagem_fmt(self, obj):
        return obj.get_triagem_display()

    @display(description="Currículo")
    def cv(self, obj):
        return format_html('<a href="{}" target="_blank">abrir ↗</a>', obj.link_curriculo()) if obj.curriculo else "—"

    @display(description="Contato")
    def contato(self, obj):
        d = "".join(c for c in obj.telefone if c.isdigit())
        d = d if d.startswith("55") else "55" + d
        return format_html('<a href="https://wa.me/{}" target="_blank">WhatsApp</a> · <a href="mailto:{}">e-mail</a>', d, obj.email)


@admin.register(Candidatura)
class CandidaturaAdmin(ModelAdmin):
    list_display = ["candidato", "vaga", "status_fmt", "criada_em", "cv"]
    list_filter = [("status", ChoicesDropdownFilter), "vaga"]
    list_filter_submit = True
    search_fields = ["candidato__nome", "vaga__titulo"]
    list_select_related = ["candidato", "vaga"]
    autocomplete_fields = ["candidato", "vaga"]

    @display(description="Status", label=CORES_CAND)
    def status_fmt(self, obj):
        return obj.get_status_display()

    @display(description="Currículo")
    def cv(self, obj):
        return format_html('<a href="{}" target="_blank">abrir ↗</a>', obj.candidato.link_curriculo())
