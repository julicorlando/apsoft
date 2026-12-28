from datetime import timedelta

from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.urls import path, reverse
from django.utils.html import format_html
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.utils import timezone
from unfold.admin import ModelAdmin
from unfold.decorators import display

from apps.core.admin import SingletonAdmin

from .models import Campanha, Cartao, EventoCartao, Ranking, Solicitacao, VideoCartao
from .temas import TEMAS, tema_da_epoca
from .views import contexto_tema


class CartaoForm(forms.ModelForm):
    class Meta:
        model = Cartao
        fields = ["tema", "nome", "remetente", "mensagem", "video"]


class VideoForm(forms.ModelForm):
    class Meta:
        model = VideoCartao
        fields = ["titulo", "arquivo"]


def _primeiro_erro(form):
    return next(iter(form.errors.values()))[0]


@admin.register(VideoCartao)
class VideoCartaoAdmin(ModelAdmin):
    list_display = ["titulo", "criado_em"]


@admin.register(Cartao)
class CartaoAdmin(ModelAdmin):
    list_display = ["nome", "tema", "remetente", "quem", "criado_em", "situacao", "aberturas", "compartilhamentos", "pontos", "apelido", "abrir"]
    list_filter = ["tema", "publico", "bloqueado", "criado_em"]
    search_fields = ["nome", "remetente", "token", "apelido"]
    readonly_fields = ["abrir", "aberto_em", "pontos", "publico", "origem", "aceite_em", "aceite_versao", "ip"]
    actions = ["tirar_do_ar", "voltar_ao_ar", "reativar", "tirar_do_ranking"]
    list_select_related = ["origem"]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            n_abriu=Count("eventos", filter=Q(eventos__tipo="abriu")),
            n_comp=Count("eventos", filter=Q(eventos__tipo="compartilhou")))

    @display(description="Aberturas", ordering="n_abriu")
    def aberturas(self, obj):
        return obj.n_abriu

    @display(description="Compart.", ordering="n_comp")
    def compartilhamentos(self, obj):
        return obj.n_comp

    @display(description="Criado por", label={"Painel": "primary", "Visitante": "info"})
    def quem(self, obj):
        return "Visitante" if obj.publico else "Painel"

    @admin.action(description="Tirar do ar")
    def tirar_do_ar(self, request, qs):
        Cartao.objects.filter(pk__in=qs.values("pk")).update(bloqueado=True)

    @admin.action(description="Voltar ao ar")
    def voltar_ao_ar(self, request, qs):
        Cartao.objects.filter(pk__in=qs.values("pk")).update(bloqueado=False)

    @admin.action(description="Reativar por 15 dias")
    def reativar(self, request, qs):
        ate = timezone.localdate() + timedelta(days=15)
        Cartao.objects.filter(pk__in=qs.values("pk")).update(valido_ate=ate, bloqueado=False)
        messages.success(request, f"Links reativados até {ate:%d/%m/%Y}.")

    @admin.action(description="Tirar do ranking")
    def tirar_do_ranking(self, request, qs):
        Cartao.objects.filter(pk__in=qs.values("pk")).update(apelido="", ranking_em=None)

    @display(description="Situação", label={"Aberto": "success", "Ainda não abriu": "warning", "Fora do ar": "danger", "Expirado": "danger"})
    def situacao(self, obj):
        return "Fora do ar" if obj.bloqueado else "Expirado" if obj.expirado else "Aberto" if obj.aberto_em else "Ainda não abriu"

    @display(description="Cartão")
    def abrir(self, obj):
        return format_html('<a href="{}" target="_blank" rel="noopener">ver cartão</a>', obj.link) if obj.pk else "—"

    def get_urls(self):
        v = self.admin_site.admin_view
        return [
            path("enviar/", v(self.enviar), name="cartoes_cartao_enviar"),
            path("criar/", v(self.criar), name="cartoes_cartao_criar"),
            path("subir-video/", v(self.subir_video), name="cartoes_cartao_subir_video"),
            path("lgpd/", v(self.lgpd), name="cartoes_cartao_lgpd"),
            path("previa/", v(xframe_options_sameorigin(self.previa)), name="cartoes_cartao_previa"),
        ] + super().get_urls()

    def _exigir(self, request):
        if not self.has_add_permission(request):
            raise PermissionDenied

    def enviar(self, request):
        self._exigir(request)
        return render(request, "admin/cartoes/enviar.html", {
            **self.admin_site.each_context(request), "title": "Enviar cartão", "temas": TEMAS.values(), "tema_inicial": tema_da_epoca(),
            "temas_js": {k: {"modelos": t["modelos"], "convite": t["convite"], "video": static(t["video"]), "rotulo": t["video_rotulo"]} for k, t in TEMAS.items()},
            "videos": VideoCartao.objects.all(), "campanha": Campanha.atual(), "hoje": timezone.localdate(),
            "previa_url": reverse("admin:cartoes_cartao_previa"),
        })

    def lgpd(self, request):
        self._exigir(request)
        return render(request, "admin/cartoes/lgpd.html", {**self.admin_site.each_context(request), "title": "Registro LGPD"})

    def previa(self, request):
        self._exigir(request)
        tema = request.GET.get("tema") if request.GET.get("tema") in TEMAS else "natal"
        return render(request, "natal/cartao.html", {
            **contexto_tema(tema),
            "cartao": Cartao(nome="Maria", remetente="ApSoft"), "mensagem": "", "previa": True,
            "video_url": static(TEMAS[tema]["video"]), "base_url": "", "ranking": [],
        })

    def criar(self, request):
        self._exigir(request)
        form = CartaoForm(request.POST)
        if request.method != "POST" or not form.is_valid():
            return JsonResponse({"erro": _primeiro_erro(form) if form.errors else "Pedido inválido."}, status=400)
        c = form.save()
        EventoCartao.objects.create(cartao=c, tipo="compartilhou", canal="painel")
        return JsonResponse({"link": c.link})

    def subir_video(self, request):
        self._exigir(request)
        form = VideoForm(request.POST, request.FILES)
        if request.method != "POST" or not form.is_valid():
            return JsonResponse({"erro": _primeiro_erro(form) if form.errors else "Pedido inválido."}, status=400)
        vd = form.save()
        return JsonResponse({"id": vd.pk, "titulo": vd.titulo, "url": vd.arquivo.url})


@admin.register(EventoCartao)
class EventoCartaoAdmin(ModelAdmin):
    list_display = ["quando", "tipo", "canal", "cartao", "pontos", "ip"]
    list_filter = ["tipo", "canal", "quando"]
    search_fields = ["cartao__nome", "cartao__token"]
    date_hierarchy = "quando"
    list_select_related = ["cartao"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Solicitacao)
class SolicitacaoAdmin(ModelAdmin):
    list_display = ["protocolo", "tipo", "cartao", "contato", "criada_em", "resolvida_em"]
    list_filter = ["tipo", ("resolvida_em", admin.EmptyFieldListFilter)]
    search_fields = ["protocolo", "contato", "texto"]
    readonly_fields = ["protocolo", "tipo", "cartao", "contato", "texto", "ip", "criada_em"]

    def has_add_permission(self, request):
        return False


@admin.register(Campanha)
class CampanhaAdmin(SingletonAdmin):
    fields = ["valida_ate"]


@admin.register(Ranking)
class RankingAdmin(ModelAdmin):
    """Continua visível depois que os links expiram."""

    list_filter = ["tema"]
    list_display = ["apelido", "pontos", "tema", "nome", "ranking_em", "ver"]
    list_display_links = None
    search_fields = ["apelido", "nome"]

    def get_queryset(self, request):
        return super().get_queryset(request).exclude(apelido="")

    @display(description="Cartão")
    def ver(self, obj):
        return format_html('<a href="{}">abrir no painel</a>', reverse("admin:cartoes_cartao_change", args=[obj.pk]))

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
