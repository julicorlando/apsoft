import json
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from .models import Aparelho, Ligacao, Numero, limpar, normalizar


@override_settings(ALLOWED_HOSTS=["apsoft.dev.br", "admin.apsoft.dev.br"],
                   STORAGES={"default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
                             "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}})
class ApBlockTest(TestCase):
    def setUp(self):
        self.api = Client(HTTP_HOST="apsoft.dev.br", enforce_csrf_checks=True)
        self.adm = Client(HTTP_HOST="admin.apsoft.dev.br")
        self.adm.force_login(User.objects.create_superuser("admin", "a@a.com", "senha-forte-123"))

    def aparelho(self):
        return {"HTTP_AUTHORIZATION": "Bearer " + self.api.post("/api/apblock/registrar").json()["codigo"]}

    def enviar(self, h, *itens):
        agora = int(timezone.now().timestamp() * 1000)
        corpo = {"ligacoes": [{"id": i, "numero": n, "quando": agora} for i, n in itens]}
        return self.api.post("/api/apblock/ligacoes", json.dumps(corpo), content_type="application/json", **h)

    def lista(self, h, versao=""):
        return self.api.get("/api/apblock/lista", {"versao": versao}, **h).json()

    def test_normalizar(self):
        for s in ["+5581991234567", "081991234567", "0 41 81 99123-4567", "(81) 99123-4567"]:
            self.assertEqual(normalizar(s), "81991234567")
        self.assertEqual(normalizar("+553031234567"), "03031234567")
        self.assertEqual(normalizar("+1 212 555 1234"), "+12125551234")

    def test_fluxo(self):
        a, b = self.aparelho(), self.aparelho()
        self.assertEqual(self.enviar(a, (1, "81991234567"), (2, "81991234567")).status_code, 200)
        self.enviar(a, (1, "81991234567"))  # reenvio não duplica
        self.enviar(b, (1, "+5581991234567"), (2, "8133330000"), (3, "abc"))
        self.assertEqual(Ligacao.objects.count(), 4)
        n = Numero.objects.get(numero="81991234567")
        self.assertEqual((n.ligacoes.count(), n.situacao), (3, "novo"))
        vazia = self.lista(b)
        self.assertEqual(vazia["numeros"], [])  # nada entra sem aprovação

        html = self.adm.get("/apblock/numero/").content.decode()
        self.assertIn("(81) 99123-4567", html)
        self.adm.post("/apblock/numero/", {"action": "bloquear", "_selected_action": [n.pk]})
        cheia = self.lista(b, vazia["versao"])
        self.assertEqual(cheia["numeros"], ["81991234567"])
        self.assertTrue(self.lista(b, cheia["versao"])["igual"])
        self.adm.post("/apblock/numero/", {"action": "ignorar", "_selected_action": [n.pk]})
        self.assertEqual(self.lista(b, cheia["versao"])["numeros"], [])

    def test_painel(self):
        self.enviar(self.aparelho(), (1, "81991234567"))
        n = Numero.objects.get()
        for u in ["numero/", "numero/?q=(81) 99123", f"numero/{n.pk}/change/", "numero/add/", "ligacao/", "aparelho/",
                  f"aparelho/{Aparelho.objects.get().pk}/change/"]:
            self.assertEqual(self.adm.get("/apblock/" + u).status_code, 200, u)
        # situação trocada direto na lista
        r = self.adm.post("/apblock/numero/", {"form-TOTAL_FORMS": 1, "form-INITIAL_FORMS": 1, "form-0-id": n.pk,
                                               "form-0-situacao": "lista", "_save": "Salvar"})
        self.assertEqual(r.status_code, 302)
        n.refresh_from_db(); self.assertEqual(n.situacao, "lista")
        self.adm.post("/apblock/numero/add/", {"numero": "(11) 4000-1234", "situacao": "lista", "notas": ""})
        self.assertTrue(Numero.objects.filter(numero="1140001234").exists())
        self.assertContains(self.adm.post("/apblock/numero/add/", {"numero": "011 4000-1234", "situacao": "lista"}), "já está cadastrado")

    def test_protecao(self):
        self.assertEqual(self.api.get("/api/apblock/lista").status_code, 401)
        self.assertEqual(self.enviar({}, (1, "81991234567")).status_code, 401)
        h = self.aparelho()
        self.assertEqual(self.api.post("/api/apblock/ligacoes", "[]", content_type="application/json", **h).status_code, 400)
        self.assertEqual(self.enviar(h, *[(i, "81991234567") for i in range(1, 202)]).status_code, 400)
        for k in (1, 201):
            self.assertEqual(self.enviar(h, *[(i, "81991234567") for i in range(k, k + 200)]).status_code, 200)
        self.assertEqual(self.enviar(h, *[(i, "81991234567") for i in range(401, 601)]).status_code, 429)
        x = self.aparelho()
        Aparelho.objects.order_by("-pk").update(suspenso=True)
        self.enviar(x, (1, "11911112222"))
        self.assertFalse(Numero.objects.filter(numero="11911112222").exists())
        self.assertEqual(Client(HTTP_HOST="admin.apsoft.dev.br").get("/apblock/numero/").status_code, 302)

    def test_sair_e_limpeza(self):
        h, o = self.aparelho(), self.aparelho()
        self.enviar(h, (1, "81991234567"), (2, "81988887777")); self.enviar(o, (1, "81988887777"))
        self.assertEqual(self.api.post("/api/apblock/sair", **h).status_code, 200)
        self.assertEqual(list(Numero.objects.values_list("numero", flat=True)), ["81988887777"])
        velho = timezone.now() - timedelta(days=400)
        Ligacao.objects.update(quando=velho); Aparelho.objects.update(criado_em=velho); Numero.objects.update(alterado_em=velho)
        limpar()
        self.assertEqual((Ligacao.objects.count(), Numero.objects.count(), Aparelho.objects.get().ip), (0, 0, None))
        self.assertContains(self.api.get("/privacidade/"), "ApBlock")
