from django.contrib import admin
from django.db.models import Count, Max
from django.utils import timezone
from django.utils.html import format_html
from unfold.admin import ModelAdmin
from unfold.decorators import display

from .models import Aparelho, Ligacao, Numero


@admin.register(Numero)
class NumeroAdmin(ModelAdmin):
    list_display = ["telefone", "situacao", "total", "aparelhos", "ultima", "notas"]
    list_editable = ["situacao"]
    list_filter = ["situacao", "ligacoes__quando"]
    search_fields = ["numero", "notas"]
    fields = ["numero", "situacao", "notas", "total", "aparelhos", "ultima", "criado_em", "alterado_em"]
    readonly_fields = ["total", "aparelhos", "ultima", "criado_em", "alterado_em"]
    actions = ["bloquear", "ignorar", "voltar"]
    list_per_page = 50

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            n_lig=Count("ligacoes", distinct=True), n_ap=Count("ligacoes__aparelho", distinct=True),
            ult=Max("ligacoes__quando")).order_by("-ult", "-pk")

    def get_search_results(self, request, queryset, termo):
        # permite colar o telefone formatado: (81) 99999-9999
        so = "".join(c for c in termo if c.isdigit())
        return super().get_search_results(request, queryset, so if len(so) >= 4 else termo)

    def get_changeform_initial_data(self, request):
        return {"situacao": Numero.Situacao.LISTA}

    @display(description="Número", ordering="numero")
    def telefone(self, obj):
        return format_html('<span class="whitespace-nowrap">{}</span>', obj)

    @display(description="Ligações", ordering="n_lig")
    def total(self, obj):
        return getattr(obj, "n_lig", 0)

    @display(description="Aparelhos", ordering="n_ap")
    def aparelhos(self, obj):
        return getattr(obj, "n_ap", 0)

    @display(description="Última ligação", ordering="ult")
    def ultima(self, obj):
        u = getattr(obj, "ult", None)
        return f"{timezone.localtime(u):%d/%m/%Y %H:%M}" if u else "—"

    def _mudar(self, request, qs, situacao, texto):
        # sem as anotações do painel, que impedem o UPDATE
        n = Numero.objects.filter(pk__in=list(qs.values_list("pk", flat=True))).update(
            situacao=situacao, alterado_em=timezone.now())
        self.message_user(request, f"{n} número(s) {texto}")

    @admin.action(description="Bloquear por ApSoft")
    def bloquear(self, request, qs):
        self._mudar(request, qs, Numero.Situacao.LISTA, "na lista da ApSoft. Os celulares recebem na próxima atualização.")

    @admin.action(description="Ignorar (não é spam)")
    def ignorar(self, request, qs):
        self._mudar(request, qs, Numero.Situacao.IGNORADO, "fora da lista.")

    @admin.action(description="Voltar para “Novo”")
    def voltar(self, request, qs):
        self._mudar(request, qs, Numero.Situacao.NOVO, "de volta para análise.")


class SoLeitura(ModelAdmin):
    def has_add_permission(self, request):
        return False


@admin.register(Ligacao)
class LigacaoAdmin(SoLeitura):
    list_display = ["numero", "quando", "aparelho"]
    list_filter = ["quando"]
    list_select_related = ["numero", "aparelho"]
    search_fields = ["numero__numero"]
    date_hierarchy = "quando"

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Aparelho)
class AparelhoAdmin(SoLeitura):
    list_display = ["__str__", "versao", "envios", "criado_em", "visto_em", "suspenso"]
    list_filter = ["suspenso", "versao"]
    fields = ["suspenso", "versao", "criado_em", "visto_em", "ip"]
    readonly_fields = ["versao", "criado_em", "visto_em", "ip"]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(n=Count("ligacoes"))

    @display(description="Ligações enviadas", ordering="n")
    def envios(self, obj):
        return obj.n
