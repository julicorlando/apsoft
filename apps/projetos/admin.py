from django.contrib import admin
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.filters.admin import ChoicesDropdownFilter
from unfold.decorators import display

from .models import Etapa, Projeto

CORES = {"Planejamento": "info", "Em desenvolvimento": "primary", "Em homologação (cliente testando)": "warning",
         "Publicado": "success", "Em manutenção": "success", "Pausado": "danger", "Cancelado": "danger"}


class EtapaInline(TabularInline):
    model = Etapa
    fields = ["titulo", "prazo", "concluida", "ordem"]
    extra = 1
    ordering_field = "ordem"
    hide_ordering_field = True


@admin.register(Projeto)
class ProjetoAdmin(ModelAdmin):
    list_display = ["nome", "cliente", "status_fmt", "progresso_fmt", "prazo", "atrasado_fmt", "links"]
    list_filter = [("status", ChoicesDropdownFilter), "cliente"]
    list_filter_submit = True
    search_fields = ["nome", "cliente__nome", "cliente__nome_fantasia"]
    autocomplete_fields = ["cliente", "contrato"]
    fieldsets = [
        (None, {"fields": ["nome", "cliente", "contrato", "status", "descricao"]}),
        ("Datas", {"fields": ["inicio", "prazo", "entregue_em"]}),
        ("Técnico", {"fields": ["url_producao", "url_homologacao", "repositorio", "hospedagem", "dominio_expira_em", "notas"]}),
    ]
    inlines = [EtapaInline]

    @display(description="Status", label=CORES)
    def status_fmt(self, obj):
        return obj.get_status_display()

    @display(description="Progresso")
    def progresso_fmt(self, obj):
        p = obj.progresso
        return format_html('<div class="barra"><span style="width:{}%"></span></div><small>{}%</small>', p, p)

    @display(description="Atrasado", boolean=True)
    def atrasado_fmt(self, obj):
        return obj.atrasado

    @display(description="Links")
    def links(self, obj):
        partes = []
        for rotulo, url in (("site", obj.url_producao), ("homolog.", obj.url_homologacao), ("repo", obj.repositorio)):
            if url:
                partes.append(format_html('<a href="{}" target="_blank">{}</a>', url, rotulo))
        return format_html(" · ".join(["{}"] * len(partes)), *partes) if partes else "—"
