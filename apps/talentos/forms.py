from django import forms
from django.utils.safestring import mark_safe
from django.utils import timezone

from .models import AREAS, Candidato

TIPOS_OK = {".pdf": b"%PDF", ".doc": b"\xd0\xcf\x11\xe0", ".docx": b"PK"}
MAX_MB = 5


class CandidatoForm(forms.ModelForm):
    consentimento = forms.BooleanField(
        required=True,
        label=mark_safe("Autorizo a ApSoft a armazenar meus dados e currículo para processos seletivos, conforme a LGPD. "
              "Posso pedir a exclusão a qualquer momento. "
                        '<a href="/privacidade/" target="_blank" style="text-decoration:underline">Política de Privacidade</a>'))
    site = forms.CharField(required=False, widget=forms.TextInput(attrs={"class": "hp", "tabindex": "-1", "autocomplete": "off"}))

    class Meta:
        model = Candidato
        fields = ["nome", "email", "telefone", "cidade", "uf", "area", "nivel", "tecnologias", "linkedin", "github",
                  "portfolio", "pretensao", "disponibilidade", "pcd", "resumo", "curriculo"]
        widgets = {
            "resumo": forms.Textarea(attrs={"rows": 4, "placeholder": "Conte um pouco da sua experiência e do que procura."}),
            "telefone": forms.TextInput(attrs={"placeholder": "(81) 90000-0000", "inputmode": "tel"}),
            "tecnologias": forms.TextInput(attrs={"placeholder": "Ex.: Python, Django, React, Figma"}),
            "pretensao": forms.TextInput(attrs={"placeholder": "Opcional"}),
            "disponibilidade": forms.TextInput(attrs={"placeholder": "Ex.: imediata, 30 dias"}),
            "uf": forms.TextInput(attrs={"maxlength": 2}),
            "curriculo": forms.ClearableFileInput(attrs={"accept": ".pdf,.doc,.docx"}),
        }
        labels = {"pcd": "Sou pessoa com deficiência (PcD)", "curriculo": "Currículo (PDF ou Word, até 5 MB)"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["area"].choices = [("", "Selecione…")] + AREAS
        self.fields["nivel"].choices = [("", "Selecione…")] + list(self.fields["nivel"].choices)[1:]

    def clean_curriculo(self):
        f = self.cleaned_data.get("curriculo")
        if not f or not hasattr(f, "size"):
            return f
        if f.size > MAX_MB * 1024 * 1024:
            raise forms.ValidationError(f"O arquivo deve ter no máximo {MAX_MB} MB.")
        ext = "." + f.name.rsplit(".", 1)[-1].lower() if "." in f.name else ""
        if ext not in TIPOS_OK:
            raise forms.ValidationError("Envie o currículo em PDF, DOC ou DOCX.")
        inicio = f.read(8)
        f.seek(0)
        if not inicio.startswith(TIPOS_OK[ext]):
            raise forms.ValidationError("O arquivo não parece ser um PDF/Word válido.")
        return f

    def clean_uf(self):
        return (self.cleaned_data.get("uf") or "").upper()[:2]

    def validate_unique(self):
        # o mesmo e-mail atualiza o cadastro existente (tratado na view)
        pass

    def salvar(self):
        dados = self.cleaned_data
        existente = Candidato.objects.filter(email__iexact=dados["email"]).first()
        obj = existente or Candidato()
        for campo in self.Meta.fields:
            if campo == "curriculo" and not dados.get("curriculo"):
                continue
            setattr(obj, campo, dados.get(campo))
        obj.email = dados["email"].lower()
        obj.consentimento_em = timezone.now()
        obj.save()
        return obj, bool(existente)


class CandidaturaForm(CandidatoForm):
    mensagem = forms.CharField(label="Por que você quer esta vaga? (opcional)", required=False,
                               widget=forms.Textarea(attrs={"rows": 3}))
