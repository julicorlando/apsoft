from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.core.middleware import ip_cliente
from apps.core.telegram import avisar, esc

from .forms import CandidatoForm, CandidaturaForm
from .models import AREAS, Candidatura, Vaga


def _limite(request):
    chave = f"talentos:{ip_cliente(request)}"
    n = cache.get(chave, 0)
    if n >= 8:
        return True
    cache.set(chave, n + 1, 60 * 60)
    return False


def inicio(request):
    vagas = Vaga.objects.filter(status=Vaga.Status.ABERTA)[:6]
    return render(request, "talentos/inicio.html", {"vagas": vagas, "total_vagas": Vaga.objects.filter(status="aberta").count()})


def vagas(request):
    qs = Vaga.objects.filter(status=Vaga.Status.ABERTA)
    q = request.GET.get("q", "").strip()
    area = request.GET.get("area", "")
    if q:
        qs = qs.filter(Q(titulo__icontains=q) | Q(resumo__icontains=q) | Q(descricao__icontains=q))
    if area:
        qs = qs.filter(area=area)
    if request.GET.get("pcd"):
        qs = qs.filter(pcd=True)
    return render(request, "talentos/vagas.html", {"vagas": qs, "areas": AREAS, "q": q, "area": area,
                                                   "pcd": bool(request.GET.get("pcd"))})


def vaga(request, slug):
    v = get_object_or_404(Vaga, slug=slug)
    aberta = v.status == Vaga.Status.ABERTA
    form = CandidaturaForm(request.POST or None, request.FILES or None) if aberta else None
    if request.method == "POST" and aberta:
        if form.data.get("site"):
            return redirect(v.get_absolute_url())
        if _limite(request):
            messages.error(request, "Muitos envios a partir da sua conexão. Tente novamente mais tarde.")
        elif form.is_valid():
            cand, atualizado = form.salvar()
            if not cand.curriculo:
                form.add_error("curriculo", "Anexe seu currículo.")
            else:
                ctd, criada = Candidatura.objects.get_or_create(
                    vaga=v, candidato=cand, defaults={"mensagem": form.cleaned_data.get("mensagem", "")})
                if criada:
                    avisar(f"📄 <b>Nova candidatura</b>\n{esc(cand.nome)} → {esc(v.titulo)}\n"
                           f"{esc(cand.get_area_display())} · {esc(cand.get_nivel_display())} · {esc(cand.cidade)}/{esc(cand.uf)}\n\n"
                           f"🔗 {settings.ADMIN_URL}/talentos/candidatura/{ctd.pk}/change/")
                    messages.success(request, "Candidatura enviada! Se o seu perfil avançar, entraremos em contato.")
                else:
                    messages.info(request, "Você já se candidatou a esta vaga. Atualizamos seus dados.")
                return redirect(v.get_absolute_url() + "#enviado")
    return render(request, "talentos/vaga.html", {"v": v, "form": form, "aberta": aberta})


def cadastro(request):
    form = CandidatoForm(request.POST or None, request.FILES or None)
    if request.method == "POST":
        if form.data.get("site"):
            return redirect("talentos:inicio")
        if _limite(request):
            messages.error(request, "Muitos envios a partir da sua conexão. Tente novamente mais tarde.")
        elif form.is_valid():
            if not form.cleaned_data.get("curriculo") and not form.instance.pk:
                from .models import Candidato
                if not Candidato.objects.filter(email__iexact=form.cleaned_data["email"]).exclude(curriculo="").exists():
                    form.add_error("curriculo", "Anexe seu currículo.")
                    return render(request, "talentos/cadastro.html", {"form": form})
            cand, atualizado = form.salvar()
            if not atualizado:
                avisar(f"🗂️ <b>Novo cadastro no Banco de Talentos</b>\n{esc(cand.nome)} · {esc(cand.get_area_display())} · "
                       f"{esc(cand.get_nivel_display())}\n\n🔗 {settings.ADMIN_URL}/talentos/candidato/{cand.pk}/change/")
            messages.success(request, "Cadastro atualizado! Obrigado." if atualizado else
                             "Pronto! Seu perfil está no Banco de Talentos da ApSoft.")
            return redirect("talentos:inicio")
    return render(request, "talentos/cadastro.html", {"form": form})
