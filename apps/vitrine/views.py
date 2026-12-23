import json
import re
from datetime import timedelta

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.core.middleware import ip_cliente
from apps.core.models import SEO, Empresa
from apps.core.telegram import avisar, esc
from apps.crm.models import Lead

from .models import Parceiro, Produto, SiteCriado

FAQ = [
    ("A ApSoft desenvolve sistemas em Pernambuco?",
     "Sim. A ApSoft desenvolve sistemas web, sites, aplicativos e plataformas SaaS para empresas de Carpina, Recife e "
     "todo Pernambuco, com atendimento presencial ou online."),
    ("Quais cidades a ApSoft atende?",
     "Atendemos todo Pernambuco: Recife e Região Metropolitana, Carpina e a Zona da Mata, Caruaru e o Agreste, "
     "Petrolina e o Sertão. Projetos para outros estados são feitos 100% online."),
    ("Quanto custa criar um sistema ou site?",
     "O valor depende do escopo: número de telas, integrações (pagamentos, WhatsApp, Instagram) e se o sistema será por "
     "assinatura. Preencha o formulário de contato para receber um orçamento sem compromisso."),
    ("Vocês fazem sistema de agendamento, PDV e cardápio digital?",
     "Sim. Temos produtos prontos como o ApPlanner (agendamento para clínicas, barbearias e salões), o ApFood (PDV e "
     "cardápio digital para restaurantes) e o ApPdv (vendas e estoque para armazéns), além de sistemas sob medida."),
    ("Em quanto tempo o sistema fica pronto?",
     "Sites institucionais costumam ficar prontos em poucas semanas. Sistemas sob medida são entregues em etapas, com "
     "versões funcionando para você testar durante o desenvolvimento."),
]


def _dados_estruturados(seo, empresa, cidades):
    url = settings.SITE_URL + "/"
    same_as = [f"https://www.instagram.com/{empresa.instagram}/"] if empresa.instagram else []
    if seo.perfil_google_url:
        same_as.append(seo.perfil_google_url)
    ld = [{
        "@context": "https://schema.org", "@type": "ProfessionalService", "@id": url + "#empresa",
        "name": empresa.nome, "description": seo.descricao, "url": url,
        "logo": settings.SITE_URL + static("site/logo.png"), "image": settings.SITE_URL + static("site/og-image.png"),
        "address": {"@type": "PostalAddress", "addressRegion": empresa.uf or "PE", "addressCountry": "BR"},
        "areaServed": [{"@type": "City", "name": f"{c}, PE"} for c in cidades] + [{"@type": "State", "name": "Pernambuco"}],
        "sameAs": same_as,
        "knowsAbout": ["Desenvolvimento de sistemas", "Criação de sites", "Aplicativos", "SaaS", "Sistema de agendamento",
                       "PDV", "Cardápio digital", "Automação", "Integração com WhatsApp e Instagram"],
    }, {
        "@context": "https://schema.org", "@type": "WebSite", "name": empresa.nome, "url": url, "inLanguage": "pt-BR",
    }, {
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ],
    }]
    return json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")


def home(request):
    seo, empresa = SEO.atual(), Empresa.atual()
    cidades = seo.lista_cidades()
    produtos = Produto.objects.exclude(status=Produto.Status.OCULTO)
    sites = SiteCriado.objects.filter(ativo=True)
    return render(request, "site/home.html", {
        "produtos": produtos,
        "sites": sites,
        "parceiros": Parceiro.objects.filter(ativo=True).exclude(logo=""),
        "cidades": cidades,
        "cidades_texto": (", ".join(cidades[:-1]) + " e " + cidades[-1]) if len(cidades) > 1 else "".join(cidades),
        "faq": FAQ,
        "ld_json": _dados_estruturados(seo, empresa, cidades),
        "total_projetos": max(10, produtos.filter(status=Produto.Status.ATIVO).count() + sites.count()),
    })


EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


@require_POST
def contato(request):
    try:
        d = json.loads(request.body or b"{}")
    except ValueError:
        return JsonResponse({"erro": "Dados inválidos."}, status=400)

    if d.get("site"):  # honeypot
        return JsonResponse({"ok": True})

    ip = ip_cliente(request)
    if Lead.objects.filter(ip=ip, criado_em__gte=timezone.now() - timedelta(minutes=10)).count() >= 5:
        return JsonResponse({"erro": "Muitas tentativas. Aguarde alguns minutos."}, status=429)

    nome = (d.get("nome") or "").strip()[:120]
    email = (d.get("email") or "").strip()[:254]
    mensagem = (d.get("mensagem") or "").strip()[:2000]
    interesse = (d.get("interesse") or "").strip()[:80]
    if not nome or not mensagem or not interesse or not EMAIL_RE.match(email):
        return JsonResponse({"erro": "Preencha nome, e-mail válido, interesse e mensagem."}, status=400)

    lead = Lead.objects.create(
        nome=nome, email=email, mensagem=mensagem, interesse=interesse, ip=ip,
        empresa=(d.get("empresa") or "").strip()[:120], whatsapp=(d.get("whatsapp") or "").strip()[:20],
        orcamento_estimado=(d.get("orcamento") or "").strip()[:40], origem=Lead.Origem.SITE,
    )
    avisar(
        "🚀 <b>Novo contato — ApSoft</b>\n\n"
        f"👤 <b>Nome:</b> {esc(lead.nome)}\n🏢 <b>Empresa:</b> {esc(lead.empresa) or '—'}\n"
        f"📧 <b>E-mail:</b> {esc(lead.email)}\n📱 <b>WhatsApp:</b> {esc(lead.whatsapp) or '—'}\n"
        f"🎯 <b>Interesse:</b> {esc(lead.interesse)}\n💰 <b>Orçamento:</b> {esc(lead.orcamento_estimado) or 'Não informado'}\n\n"
        f"💬 <b>Mensagem:</b>\n{esc(lead.mensagem)}\n\n"
        f"🔗 {settings.ADMIN_URL}/crm/lead/{lead.pk}/change/"
    )
    return JsonResponse({"ok": True})
