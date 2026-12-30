from django.contrib import admin
from django.db.models import Count, Q, Sum
from django.utils.html import format_html, format_html_join
from unfold.admin import ModelAdmin
from unfold.decorators import display

from .models import Confirmacao, Convite
from .views import TAMANHOS


@admin.register(Convite)
class ConviteAdmin(ModelAdmin):
    list_display = ["nome", "no_ar", "adultos", "criancas", "nao_vao", "links"]
    readonly_fields = ["links"]

    def has_add_permission(self, request):
        return False  # cada convite tem página própria no código

    def get_readonly_fields(self, request, obj=None):
        return [*self.readonly_fields, "slug"]

    def get_queryset(self, request):
        vai = Q(confirmacoes__vai=True)
        return super().get_queryset(request).annotate(
            n_a=Sum("confirmacoes__adultos", filter=vai), n_c=Sum("confirmacoes__criancas", filter=vai),
            n_n=Count("confirmacoes", filter=Q(confirmacoes__vai=False)))

    @display(description="Adultos")
    def adultos(self, obj):
        return obj.n_a or 0

    @display(description="Crianças")
    def criancas(self, obj):
        return obj.n_c or 0

    @display(description="Não vão")
    def nao_vao(self, obj):
        return obj.n_n

    @display(description="Links do convite")
    def links(self, obj):
        return format_html_join(format_html(" · "), '<a href="{}" target="_blank" rel="noopener">fralda {}</a>',
                                ((obj.link(t), t) for t in TAMANHOS))


@admin.register(Confirmacao)
class ConfirmacaoAdmin(ModelAdmin):
    list_display = ["nome", "resposta", "adultos", "criancas", "fralda", "fone", "recado", "criada_em"]
    list_filter = ["convite", "vai", "fralda"]
    search_fields = ["nome", "fone", "recado"]

    @display(description="Resposta", ordering="vai", label={"Vai": "success", "Não vai": "danger"})
    def resposta(self, obj):
        return "Vai" if obj.vai else "Não vai"
