import re

from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def contrato_html(texto):
    """Formata o texto do contrato: título e cláusulas em destaque, parágrafos."""
    blocos = []
    for i, bloco in enumerate(re.split(r"\n\s*\n", (texto or "").strip())):
        linhas = [escape(l) for l in bloco.splitlines()]
        if not linhas:
            continue
        if i == 0 and linhas[0].isupper():
            blocos.append(f'<h2 class="ctr-titulo">{linhas[0]}</h2>' + ("<p>" + "<br>".join(linhas[1:]) + "</p>" if linhas[1:] else ""))
            continue
        if linhas[0].upper().startswith("CLÁUSULA"):
            blocos.append(f'<h3 class="ctr-clausula">{linhas[0]}</h3>' + ("<p>" + "<br>".join(linhas[1:]) + "</p>" if linhas[1:] else ""))
        else:
            blocos.append("<p>" + "<br>".join(linhas) + "</p>")
    return mark_safe("\n".join(blocos))
