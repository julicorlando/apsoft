"""ApBlock: números que o app bloqueou e a lista "Bloqueado por ApSoft"."""
import hashlib
import re
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

ESPECIAIS = ("0303", "0800", "0300", "0500", "0900")


def normalizar(bruto):
    """Mesma regra do app (Numero.java): DDD + número, sem +55, sem zero e sem operadora. "" = inválido."""
    s = (bruto or "").strip()
    d = re.sub(r"[^0-9]", "", s)
    if s.startswith("+"):
        if not d.startswith("55"):
            return f"+{d}" if d else ""
        d = d[2:]
    elif d.startswith("55") and len(d) in (12, 13):
        d = d[2:]
    if d.startswith("0") and not d.startswith(ESPECIAIS):
        r = d[1:]
        if len(r) in (12, 13):
            r = r[2:]
        if len(r) in (10, 11):
            d = r
    elif len(d) == 10 and f"0{d}".startswith(ESPECIAIS):
        d = f"0{d}"
    return d


def formatar(n):
    if n.startswith("+"):
        return n
    if n.startswith("0") and len(n) >= 10:
        return f"{n[:4]} {n[4:7]} {n[7:]}"
    if len(n) in (10, 11):
        return f"({n[:2]}) {n[2:-4]}-{n[-4:]}"
    return n


class Aparelho(models.Model):
    """Instalação do app. Anônima: só guardamos o hash do código que o app recebeu."""

    chave = models.CharField(max_length=64, unique=True, editable=False)
    versao = models.CharField("versão do app", max_length=20, blank=True, editable=False)
    ip = models.GenericIPAddressField("IP do cadastro", null=True, blank=True, editable=False)
    criado_em = models.DateTimeField("instalado em", auto_now_add=True)
    visto_em = models.DateTimeField("última conexão", default=timezone.now, editable=False)
    suspenso = models.BooleanField("ignorar envios", default=False,
                                   help_text="Marque se este aparelho manda números falsos. Ele continua recebendo a lista.")

    class Meta:
        ordering = ["-visto_em"]

    def __str__(self):
        return f"Aparelho {self.pk}"

    @staticmethod
    def hash(codigo):
        return hashlib.sha256(codigo.encode()).hexdigest()


class Numero(models.Model):
    class Situacao(models.TextChoices):
        NOVO = "novo", "Novo"
        LISTA = "lista", "Bloqueado por ApSoft"
        IGNORADO = "ignorado", "Ignorado"

    numero = models.CharField("número", max_length=20, unique=True)
    situacao = models.CharField("situação", max_length=8, choices=Situacao.choices, default=Situacao.NOVO, db_index=True)
    notas = models.CharField("anotação", max_length=200, blank=True)
    criado_em = models.DateTimeField("primeira vez", auto_now_add=True)
    alterado_em = models.DateTimeField("alterado em", auto_now=True)

    class Meta:
        verbose_name = "número"
        verbose_name_plural = "números que ligaram"

    def __str__(self):
        return formatar(self.numero)

    def clean(self):
        self.numero = normalizar(self.numero)
        if not re.fullmatch(r"\+?\d{8,15}", self.numero):
            raise ValidationError({"numero": "Digite o telefone com DDD."})
        if Numero.objects.filter(numero=self.numero).exclude(pk=self.pk).exists():
            raise ValidationError({"numero": "Este número já está cadastrado."})

    @classmethod
    def lista(cls):
        """Versão + números bloqueados. A versão muda sempre que algo entra ou sai."""
        qs = cls.objects.filter(situacao=cls.Situacao.LISTA)
        r = qs.aggregate(n=models.Count("pk"), m=models.Max("alterado_em"))
        return f"{r['n']}-{int(r['m'].timestamp() * 1e6) if r['m'] else 0}", qs


class Ligacao(models.Model):
    aparelho = models.ForeignKey(Aparelho, on_delete=models.CASCADE, related_name="ligacoes")
    numero = models.ForeignKey(Numero, on_delete=models.CASCADE, related_name="ligacoes", verbose_name="número")
    ref = models.BigIntegerField(editable=False)
    quando = models.DateTimeField(db_index=True)
    recebida_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-quando"]
        verbose_name = "ligação bloqueada"
        verbose_name_plural = "ligações bloqueadas"
        # reenvio por falha de internet não conta duas vezes
        constraints = [models.UniqueConstraint(fields=["aparelho", "ref"], name="ligacao_unica")]

    def __str__(self):
        return f"{self.numero} · {timezone.localtime(self.quando):%d/%m/%Y %H:%M}"


def limpar():
    """Prazos prometidos na Política de Privacidade. Roda todo dia (ver entrypoint.sh)."""
    agora = timezone.now()
    ano = agora - timedelta(days=365)
    return {
        "ips": Aparelho.objects.filter(criado_em__lt=agora - timedelta(days=184)).exclude(ip=None).update(ip=None),
        "ligacoes": Ligacao.objects.filter(quando__lt=ano).delete()[0],
        "aparelhos": Aparelho.objects.filter(visto_em__lt=ano).delete()[0],
        "numeros": Numero.objects.filter(ligacoes=None, alterado_em__lt=ano).delete()[0],
    }
