from django.conf import settings


def empresa(request):
    from .models import SEO, Empresa, Institucional
    try:
        return {"empresa": Empresa.atual(), "seo": SEO.atual(), "inst": Institucional.atual(), "SITE_URL": settings.SITE_URL,
                "BOT_USERNAME": settings.TELEGRAM_BOT_USERNAME}
    except Exception:  # banco ainda sem tabelas (primeiro migrate)
        return {"SITE_URL": settings.SITE_URL, "BOT_USERNAME": settings.TELEGRAM_BOT_USERNAME}
