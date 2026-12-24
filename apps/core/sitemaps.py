from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class Paginas(Sitemap):
    protocol = "https"
    changefreq = "weekly"

    def items(self):
        return ["home", "sobre", "perguntas", "privacidade", "termos", "talentos:inicio", "talentos:vagas", "talentos:cadastro"]

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        return 1.0 if item == "home" else 0.6


class Vagas(Sitemap):
    protocol = "https"
    changefreq = "daily"
    priority = 0.5

    def items(self):
        from apps.talentos.models import Vaga
        return Vaga.objects.filter(status=Vaga.Status.ABERTA)

    def lastmod(self, obj):
        return obj.atualizada_em


SITEMAPS = {"paginas": Paginas, "vagas": Vagas}
