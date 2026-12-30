"""Configurações do sistema ApSoft (site público + painel administrativo)."""
import os
from pathlib import Path

import dj_database_url
from django.templatetags.static import static
from django.urls import reverse_lazy

BASE_DIR = Path(__file__).resolve().parent.parent


def env(nome, padrao=None):
    return os.environ.get(nome, padrao)


def env_bool(nome, padrao=False):
    return str(env(nome, padrao)).lower() in ("1", "true", "yes", "sim", "on")


def _secret_key():
    """Usa DJANGO_SECRET_KEY; se não houver, gera uma e guarda no volume de mídia."""
    if env("DJANGO_SECRET_KEY"):
        return env("DJANGO_SECRET_KEY")
    arq = Path(env("MEDIA_ROOT", BASE_DIR / "media")) / ".secret_key"
    try:
        if arq.exists():
            return arq.read_text().strip()
        import secrets
        arq.parent.mkdir(parents=True, exist_ok=True)
        chave = secrets.token_urlsafe(50)
        arq.write_text(chave)
        arq.chmod(0o600)
        return chave
    except OSError:
        return "dev-inseguro-troque-em-producao"


SECRET_KEY = _secret_key()
DEBUG = env_bool("DJANGO_DEBUG", False)

SITE_HOST = env("SITE_HOST", "apsoft.dev.br")
ADMIN_HOST = env("ADMIN_HOST", "admin.apsoft.dev.br")
SITE_URL = env("SITE_URL", f"https://{SITE_HOST}")
ADMIN_URL = env("ADMIN_URL", f"https://{ADMIN_HOST}")

ALLOWED_HOSTS = [h.strip() for h in env(
    "DJANGO_ALLOWED_HOSTS", f"{SITE_HOST},www.{SITE_HOST},{ADMIN_HOST},localhost,127.0.0.1"
).split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [f"https://{h}" for h in ALLOWED_HOSTS if h not in ("localhost", "127.0.0.1")]

INSTALLED_APPS = [
    "unfold",
    "unfold.contrib.filters",
    "unfold.contrib.forms",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "django.contrib.humanize",
    "apps.core",
    "apps.vitrine",
    "apps.crm",
    "apps.comercial",
    "apps.projetos",
    "apps.financeiro",
    "apps.talentos",
    "apps.cartoes",
    "apps.apblock",
    "apps.convites",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "apps.core.middleware.RoteamentoPorDominio",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.core.middleware.ProtecaoLogin",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls_site"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
        "apps.core.context.empresa",
    ]},
}]

# PostgreSQL via DATABASE_URL. Sem ela, usa SQLite no volume de mídia (persistente).
_sqlite = Path(env("MEDIA_ROOT", BASE_DIR / "media")) / "apsoft.sqlite3" if not DEBUG else BASE_DIR / "db.sqlite3"
DATABASES = {"default": dj_database_url.config(
    default=env("DATABASE_URL") or f"sqlite:///{_sqlite}",
    conn_max_age=600,
)}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "pt-br"
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = "America/Recife"
USE_I18N = True
USE_TZ = True
USE_THOUSAND_SEPARATOR = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
if DEBUG:
    STORAGES["staticfiles"]["BACKEND"] = "django.contrib.staticfiles.storage.StaticFilesStorage"

# Arquivos enviados: "publico/" é servido no site; "privado/" (currículos,
# contratos assinados) só é baixado por usuários logados no painel.
MEDIA_ROOT = Path(env("MEDIA_ROOT", BASE_DIR / "media"))
MEDIA_URL = "/media/"
DATA_UPLOAD_MAX_MEMORY_SIZE = 12 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "/login/"
LOGIN_REDIRECT_URL = "/"

# Segurança (atrás do Cloudflare Tunnel + proxy do Coolify)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SESSION_COOKIE_AGE = 60 * 60 * 10
SESSION_COOKIE_HTTPONLY = True
X_FRAME_OPTIONS = "DENY"

# E-mail (envio de orçamentos e contratos)
EMAIL_BACKEND = env("EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend")
EMAIL_HOST = env("EMAIL_HOST", "")
EMAIL_PORT = int(env("EMAIL_PORT", "587"))
EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
EMAIL_USE_SSL = env_bool("EMAIL_USE_SSL", False)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "ApSoft <contato@apsoft.dev.br>")
EMAIL_TIMEOUT = 20

# Telegram
TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = env("TELEGRAM_CHAT_ID", "")
TELEGRAM_API = env("TELEGRAM_API", "https://api.telegram.org")
TELEGRAM_BOT_USERNAME = env("TELEGRAM_BOT_USERNAME", "ApSoftBrBot")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        "fontTools": {"level": "WARNING"},
        "weasyprint": {"level": "ERROR"},
    },
}

# ---------------------------------------------------------------------------
# Painel (Unfold)
# ---------------------------------------------------------------------------
def _link(titulo, icone, url_name):
    return {"title": titulo, "icon": icone, "link": reverse_lazy(url_name)}


UNFOLD = {
    "SITE_TITLE": "ApSoft · Painel",
    "SITE_HEADER": "ApSoft",
    "SITE_SUBHEADER": "Gestão da empresa",
    "SITE_URL": SITE_URL,
    "SITE_SYMBOL": "code",
    "SITE_ICON": lambda request: static("site/favicon.svg"),
    "SITE_FAVICONS": [{"rel": "icon", "type": "image/svg+xml", "href": lambda request: static("site/favicon.svg")}],
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": True,
    "DASHBOARD_CALLBACK": "apps.core.dashboard.dashboard_callback",
    "STYLES": [lambda request: static("painel/painel.css")],
    "COLORS": {
        "primary": {
            "50": "#f3f0ff", "100": "#e8e2ff", "200": "#d2c7ff", "300": "#b3a1ff",
            "400": "#9478ff", "500": "#7c5cff", "600": "#6a43f5", "700": "#5a33db",
            "800": "#4a2bb3", "900": "#3d278f", "950": "#251660",
        },
    },
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "navigation": [
            {"title": "Visão geral", "items": [
                _link("Dashboard", "dashboard", "admin:index"),
            ]},
            {"title": "Comercial", "separator": True, "items": [
                _link("Leads (CRM)", "person_search", "admin:crm_lead_changelist"),
                _link("Clientes", "groups", "admin:crm_cliente_changelist"),
                _link("Orçamentos", "request_quote", "admin:comercial_orcamento_changelist"),
                _link("Contratos", "contract", "admin:comercial_contrato_changelist"),
                _link("Modelos de contrato", "description", "admin:comercial_modelocontrato_changelist"),
            ]},
            {"title": "Operação", "separator": True, "items": [
                _link("Projetos", "rocket_launch", "admin:projetos_projeto_changelist"),
                _link("Financeiro", "payments", "admin:financeiro_lancamento_changelist"),
            ]},
            {"title": "Site", "separator": True, "items": [
                _link("Empresas que confiam", "verified", "admin:vitrine_parceiro_changelist"),
                _link("Portfólio · produtos", "apps", "admin:vitrine_produto_changelist"),
                _link("Portfólio · sites", "language", "admin:vitrine_sitecriado_changelist"),
                _link("Sobre nós / seções", "info", "admin:core_institucional_changelist"),
                _link("Perguntas frequentes", "quiz", "admin:core_perguntafrequente_changelist"),
                _link("SEO / Google", "travel_explore", "admin:core_seo_changelist"),
                _link("Checklist do Google", "checklist", "admin:core_checklistseo_changelist"),
                _link("Dados da empresa", "business", "admin:core_empresa_changelist"),
            ]},
            {"title": "Banco de Talentos", "separator": True, "items": [
                _link("Vagas", "work", "admin:talentos_vaga_changelist"),
                _link("Candidatos", "badge", "admin:talentos_candidato_changelist"),
                _link("Candidaturas", "how_to_reg", "admin:talentos_candidatura_changelist"),
            ]},
            {"title": "Atendimento", "separator": True, "items": [
                _link("Conversas no Telegram", "forum", "admin:crm_conversatelegram_changelist"),
            ]},
            {"title": "Relacionamento", "separator": True, "items": [
                _link("Enviar cartão", "featured_seasonal_and_gifts", "admin:cartoes_cartao_enviar"),
                _link("Cartões enviados", "mark_email_read", "admin:cartoes_cartao_changelist"),
                _link("Ranking do jogo", "trophy", "admin:cartoes_ranking_changelist"),
                _link("Validade dos links", "event_available", "admin:cartoes_campanha_changelist"),
                _link("Aberturas e compartilhamentos", "query_stats", "admin:cartoes_eventocartao_changelist"),
                _link("Pedidos e denúncias", "shield_person", "admin:cartoes_solicitacao_changelist"),
                _link("Registro LGPD", "policy", "admin:cartoes_cartao_lgpd"),
                _link("Vídeos dos cartões", "movie", "admin:cartoes_videocartao_changelist"),
            ]},
            {"title": "Convites", "separator": True, "items": [
                _link("Convites e links", "celebration", "admin:convites_convite_changelist"),
                _link("Confirmações de presença", "how_to_reg", "admin:convites_confirmacao_changelist"),
            ]},
            {"title": "ApBlock", "separator": True, "items": [
                _link("Números que ligaram", "phone_disabled", "admin:apblock_numero_changelist"),
                _link("Ligações bloqueadas", "call_log", "admin:apblock_ligacao_changelist"),
                _link("Aparelhos", "smartphone", "admin:apblock_aparelho_changelist"),
            ]},
            {"title": "Acesso", "separator": True, "items": [
                _link("Usuários", "manage_accounts", "admin:auth_user_changelist"),
                _link("Tentativas de login", "lock", "admin:core_tentativalogin_changelist"),
            ]},
        ],
    },
}
