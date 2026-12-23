from django.db import models
from django.utils import timezone

from apps.comercial.models import Contrato
from apps.crm.models import Cliente


class Projeto(models.Model):
    class Status(models.TextChoices):
        PLANEJAMENTO = "planejamento", "Planejamento"
        DESENVOLVIMENTO = "desenvolvimento", "Em desenvolvimento"
        HOMOLOGACAO = "homologacao", "Em homologação (cliente testando)"
        PUBLICADO = "publicado", "Publicado"
        MANUTENCAO = "manutencao", "Em manutenção"
        PAUSADO = "pausado", "Pausado"
        CANCELADO = "cancelado", "Cancelado"

    nome = models.CharField(max_length=120)
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name="projetos")
    contrato = models.ForeignKey(Contrato, null=True, blank=True, on_delete=models.SET_NULL, related_name="projetos")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PLANEJAMENTO, db_index=True)
    descricao = models.TextField("descrição", blank=True)
    inicio = models.DateField("início", default=timezone.localdate)
    prazo = models.DateField(null=True, blank=True)
    entregue_em = models.DateField(null=True, blank=True)
    url_producao = models.URLField("URL em produção", blank=True)
    url_homologacao = models.URLField("URL de homologação", blank=True)
    repositorio = models.URLField("repositório (GitHub)", blank=True)
    hospedagem = models.CharField(max_length=120, blank=True, help_text="Ex.: Coolify · servidor001")
    dominio_expira_em = models.DateField("domínio expira em", null=True, blank=True)
    notas = models.TextField("notas técnicas", blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["prazo", "nome"]
        verbose_name = "projeto"

    def __str__(self):
        return self.nome

    @property
    def progresso(self):
        total = self.etapas.count()
        return round(100 * self.etapas.filter(concluida=True).count() / total) if total else 0

    @property
    def atrasado(self):
        return bool(self.prazo and self.prazo < timezone.localdate() and self.status in (
            self.Status.PLANEJAMENTO, self.Status.DESENVOLVIMENTO, self.Status.HOMOLOGACAO))


class Etapa(models.Model):
    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE, related_name="etapas")
    titulo = models.CharField("título", max_length=140)
    prazo = models.DateField(null=True, blank=True)
    concluida = models.BooleanField("concluída", default=False)
    concluida_em = models.DateField(null=True, blank=True, editable=False)
    ordem = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["ordem", "pk"]
        verbose_name = "etapa"

    def __str__(self):
        return self.titulo

    def save(self, *args, **kwargs):
        if self.concluida and not self.concluida_em:
            self.concluida_em = timezone.localdate()
        if not self.concluida:
            self.concluida_em = None
        super().save(*args, **kwargs)


ETAPAS_PADRAO = ["Briefing e levantamento de requisitos", "Protótipo / layout aprovado", "Desenvolvimento",
                 "Homologação com o cliente", "Publicação em produção", "Treinamento e entrega"]
