from django.contrib import admin, messages
from django.utils.html import format_html
from unfold.admin import ModelAdmin
from unfold.decorators import action, display

from .models import Parceiro, Produto, SiteCriado


@admin.register(Parceiro)
class ParceiroAdmin(ModelAdmin):
    list_display = ["miniatura", "nome", "site", "ordem", "ativo"]
    list_display_links = ["miniatura", "nome"]
    list_editable = ["ordem", "ativo"]
    search_fields = ["nome"]
    readonly_fields = ["comparativo"]
    fields = ["nome", "site", "logo_original", "remover_fundo", "preservar_internas", "comparativo", "ordem", "ativo"]
    actions_detail = ["reprocessar"]

    @display(description="Logo")
    def miniatura(self, obj):
        if not obj.logo:
            return "—"
        return format_html('<span class="logo-mini {}"><img src="{}" alt=""></span>',
                           "escuro" if obj.logo_clara else "claro", obj.logo.url)

    @display(description="Resultado (fundo transparente)")
    def comparativo(self, obj):
        if not obj.logo:
            return "Salve para gerar a versão com fundo transparente."
        return format_html(
            '<div class="logo-comparativo">'
            '<figure><img src="{o}"><figcaption>Original</figcaption></figure>'
            '<figure class="xadrez"><img src="{t}"><figcaption>Transparente</figcaption></figure>'
            '<figure class="no-site"><img src="{t}"><figcaption>Como aparece no site</figcaption></figure></div>',
            o=obj.logo_original.url, t=obj.logo.url)

    @action(description="Reprocessar logo", icon="refresh")
    def reprocessar(self, request, object_id):
        from django.shortcuts import redirect
        obj = Parceiro.objects.get(pk=object_id)
        obj.save(reprocessar=True)
        messages.success(request, "Logo reprocessada.")
        return redirect(request.META.get("HTTP_REFERER", ".."))


@admin.register(Produto)
class ProdutoAdmin(ModelAdmin):
    list_display = ["miniatura", "titulo", "categoria", "status_fmt", "tipo_link", "ordem"]
    list_display_links = ["miniatura", "titulo"]
    list_editable = ["ordem"]
    list_filter = ["status", "tipo_link"]
    search_fields = ["titulo", "categoria", "descricao"]
    fieldsets = [
        (None, {"fields": ["titulo", "categoria", "descricao", "destaques", "cor", "status", "ordem"]}),
        ("Imagem", {"fields": ["imagem", "alt"]}),
        ("Link do card", {"fields": ["tipo_link", "url", "parametro_telegram", "texto_link"]}),
    ]

    @display(description="")
    def miniatura(self, obj):
        return format_html('<img src="{}" class="thumb-16x10">', obj.imagem.url) if obj.imagem else "—"

    @display(description="Status", label={"Publicado": "success", "Em breve": "info", "Oculto": "danger"})
    def status_fmt(self, obj):
        return obj.get_status_display()


@admin.register(SiteCriado)
class SiteCriadoAdmin(ModelAdmin):
    list_display = ["miniatura", "nome", "categoria", "url", "ordem", "ativo"]
    list_display_links = ["miniatura", "nome"]
    list_editable = ["ordem", "ativo"]

    @display(description="")
    def miniatura(self, obj):
        return format_html('<span class="site-mini" style="background:{}"><img src="{}"></span>', obj.fundo, obj.logo.url) \
            if obj.logo else "—"
