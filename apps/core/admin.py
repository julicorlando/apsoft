from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group, User
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from unfold.admin import ModelAdmin
from unfold.decorators import display
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from .models import SEO, ChecklistSEO, Empresa, Institucional, PerguntaFrequente, TentativaLogin

admin.site.unregister(User)
admin.site.unregister(Group)


@admin.register(User)
class UsuarioAdmin(BaseUserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm
    list_display = ["username", "first_name", "email", "is_superuser", "is_active", "last_login"]


@admin.register(Group)
class GrupoAdmin(BaseGroupAdmin, ModelAdmin):
    pass


class SingletonAdmin(ModelAdmin):
    def has_add_permission(self, request):
        return not self.model.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        obj = self.model.atual()
        return redirect(reverse(f"admin:{obj._meta.app_label}_{obj._meta.model_name}_change", args=[obj.pk]))


@admin.register(Empresa)
class EmpresaAdmin(SingletonAdmin):
    fieldsets = [
        ("Identificação", {"fields": ["nome", "razao_social", "cnpj", "cidade", "uf"]}),
        ("Contato (usado nos orçamentos e contratos)", {"fields": ["email", "whatsapp", "instagram"]}),
        ("Pagamentos", {"fields": ["chave_pix", "dados_bancarios"]}),
        ("Padrões do orçamento", {"fields": ["condicoes_padrao", "validade_padrao_dias"]}),
    ]


@admin.register(Institucional)
class InstitucionalAdmin(SingletonAdmin):
    fieldsets = [
        ("Sobre nós (apsoft.dev.br/sobre)", {"fields": ["sobre", "missao", "visao", "valores"]}),
        ("Seções da página inicial", {"fields": ["mostrar_regiao"]}),
    ]


@admin.register(PerguntaFrequente)
class PerguntaFrequenteAdmin(ModelAdmin):
    list_display = ["pergunta", "ordem", "ativa"]
    list_editable = ["ordem", "ativa"]
    search_fields = ["pergunta", "resposta"]


@admin.register(SEO)
class SEOAdmin(SingletonAdmin):
    readonly_fields = ["previa_google", "links_uteis"]
    fieldsets = [
        ("Como o site aparece no Google", {"fields": ["previa_google", "titulo", "descricao", "palavras_chave"]}),
        ("Região atendida", {"fields": ["cidades"]}),
        ("Verificações e medição", {"fields": ["google_verificacao", "bing_verificacao", "ga4_id", "perfil_google_url", "indexar"]}),
        ("Atalhos", {"fields": ["links_uteis"]}),
    ]

    @display(description="Prévia no Google")
    def previa_google(self, obj):
        return format_html(
            '<div class="previa-google"><small>apsoft.dev.br</small><b>{}</b><p>{}</p>'
            '<em>Título: {} de ~60 caracteres · Descrição: {} de ~155</em></div>',
            obj.titulo, obj.descricao, len(obj.titulo), len(obj.descricao))

    @display(description="Links úteis")
    def links_uteis(self, obj):
        links = [
            ("Google Search Console", "https://search.google.com/search-console"),
            ("Perfil da Empresa no Google", "https://business.google.com/"),
            ("Teste de resultados avançados (dados estruturados)", "https://search.google.com/test/rich-results?url=https%3A%2F%2Fapsoft.dev.br%2F"),
            ("PageSpeed Insights", "https://pagespeed.web.dev/analysis?url=https%3A%2F%2Fapsoft.dev.br%2F"),
            ("Sitemap do site", "https://apsoft.dev.br/sitemap.xml"),
            ("Bing Webmaster Tools", "https://www.bing.com/webmasters"),
        ]
        return mark_safe("<ul class='lista-links'>" + "".join(
            f"<li><a href='{u}' target='_blank' rel='noopener'>{t} ↗</a></li>" for t, u in links) + "</ul>")


@admin.register(ChecklistSEO)
class ChecklistSEOAdmin(ModelAdmin):
    list_display = ["ordem", "item", "feito", "feito_em", "abrir"]
    list_display_links = ["item"]
    list_editable = ["feito"]
    list_filter = ["feito"]
    fields = ["ordem", "item", "como_fazer", "link", "feito", "feito_em", "observacao"]

    @display(description="")
    def abrir(self, obj):
        return format_html("<a href='{}' target='_blank' rel='noopener'>abrir ↗</a>", obj.link) if obj.link else ""

    def save_model(self, request, obj, form, change):
        from django.utils import timezone
        if obj.feito and not obj.feito_em:
            obj.feito_em = timezone.localdate()
        super().save_model(request, obj, form, change)


@admin.register(TentativaLogin)
class TentativaLoginAdmin(ModelAdmin):
    list_display = ["quando", "usuario", "ip", "resultado", "navegador"]
    list_filter = ["sucesso"]
    search_fields = ["usuario", "ip"]

    @display(description="Resultado", label={"ok": "success", "falha": "danger"})
    def resultado(self, obj):
        return "ok" if obj.sucesso else "falha"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
