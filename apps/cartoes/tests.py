import tempfile
from datetime import timedelta
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from .models import Cartao, Solicitacao, VideoCartao, limpar

TMP = tempfile.mkdtemp()


@override_settings(ALLOWED_HOSTS=["apsoft.dev.br", "admin.apsoft.dev.br"], MEDIA_ROOT=Path(TMP),
                   STORAGES={"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
                             "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}})
class CartoesTest(TestCase):
    def setUp(self):
        self.site = Client(HTTP_HOST="apsoft.dev.br")
        self.adm = Client(HTTP_HOST="admin.apsoft.dev.br")
        self.adm.force_login(User.objects.create_superuser("admin", "a@a.com", "senha-forte-123"))

    def criar(self, **k):
        return self.adm.post("/cartoes/cartao/criar/", {"tema": "natal", "nome": "Zé <b>", "remetente": "Júlio", "mensagem": "Oi, {nome}!", "video": "", **k})

    def test_fluxo(self):
        for u in ["enviar/", "previa/", ""]:
            self.assertEqual(self.adm.get(f"/cartoes/cartao/{u}").status_code, 200, u)
        r = self.criar()
        c = Cartao.objects.get()
        self.assertEqual(r.json()["link"], f"https://apsoft.dev.br/natal/{c.token}/")
        html = self.site.get(f"/natal/{c.token}/").content.decode()
        self.assertIn("Oi, Zé &lt;b&gt;!", html)
        self.assertNotIn("Zé <b>", html)
        ev = f"/natal/{c.token}/evento"
        self.assertEqual(Client(HTTP_HOST="apsoft.dev.br", enforce_csrf_checks=True).post(ev, {"tipo": "abriu"}).status_code, 204)
        c.refresh_from_db()
        self.assertTrue(c.aberto_em)
        self.assertEqual(self.adm.get("/cartoes/cartao/").status_code, 200)

    def test_protegido(self):
        self.assertEqual(self.criar(nome="").status_code, 400)
        anon = Client(HTTP_HOST="admin.apsoft.dev.br")
        for u in ["enviar/", "criar/", "previa/", "subir-video/"]:
            self.assertEqual(anon.get(f"/cartoes/cartao/{u}").status_code, 302)
        self.assertEqual(self.site.get("/natal/nao-existe/").status_code, 404)

    def test_video_proprio(self):
        sobe = lambda n: self.adm.post("/cartoes/cartao/subir-video/", {"titulo": "Meu", "arquivo": SimpleUploadedFile(n, b"0123456789")})
        self.assertEqual(sobe("x.html").status_code, 400)
        url = sobe("x.mp4").json()["url"]
        for cli in (self.site, self.adm):
            r = cli.get(url, HTTP_RANGE="bytes=2-5")
            self.assertEqual((r.status_code, r.getvalue(), r["Content-Range"]), (206, b"2345", "bytes 2-5/10"))
        self.assertEqual(self.site.get(url).getvalue(), b"0123456789")
        self.assertEqual(self.site.get(url, HTTP_RANGE="bytes=50-").status_code, 416)
        self.criar(video=VideoCartao.objects.get().pk)
        self.assertIn(url, self.site.get(f"/natal/{Cartao.objects.get().token}/").content.decode())

    def novo(self, **k):
        c = Cartao.objects.create(nome="Bia", mensagem="Oi", **k)
        return c, f"/natal/{c.token}/"

    def test_semelhante(self):
        c, u = self.novo()
        ok = {"nome": "Rita", "remetente": "Bia", "mensagem": "Feliz Natal, {nome}", "aceite": "on"}
        self.assertIn("apsoft.dev.br", self.site.get(u).content.decode())
        for ruim in [{"aceite": ""}, {"mensagem": "ganhe em golpe.com"}, {"mensagem": "liga 81 99999-1234"}, {"remetente": "Ap Soft"}, {"site": "x"}]:
            self.assertEqual(self.site.post(u + "enviar", {**ok, **ruim}).status_code, 400, ruim)
        j = self.site.post(u + "enviar", ok).json()
        n = Cartao.objects.get(nome="Rita")
        self.assertTrue(n.publico and n.aceite_em and n.aceite_versao and n.ip and n.origem == c)
        self.site.post(j["evento"], {"tipo": "compartilhou", "canal": "whatsapp"})
        for _ in range(3):
            self.site.post(j["evento"], {"tipo": "abriu"})
        self.assertEqual(n.eventos.filter(tipo="abriu").count(), 3)
        self.assertEqual(n.eventos.get(tipo="compartilhou").canal, "whatsapp")
        self.assertEqual(c.eventos.get().tipo, "criou")
        for _ in range(19):
            self.site.post(u + "enviar", ok)
        self.assertEqual(self.site.post(u + "enviar", ok).status_code, 429)
        n.bloqueado = True; n.save()
        self.assertEqual(self.site.get(f"/natal/{n.token}/").status_code, 410)

    def jogar(self, c, u, pontos, segundos=60):
        self.site.post(u + "evento", {"tipo": "comecou"})
        c.eventos.filter(tipo="comecou").update(quando=timezone.now() - timedelta(seconds=segundos))
        self.site.post(u + "evento", {"tipo": "jogou", "pontos": pontos})

    def test_ranking(self):
        a, ua = self.novo(); b, ub = self.novo()
        self.assertEqual(self.site.post(ua + "ranking", {"nome": "Bia"}).status_code, 400)
        self.jogar(a, ua, 500, segundos=5)  # rápido demais: não vale
        a.refresh_from_db(); self.assertIsNone(a.pontos)
        self.jogar(a, ua, 300); self.jogar(a, ua, 100); self.jogar(b, ub, 9999); self.jogar(b, ub, 400)
        self.assertEqual(self.site.get(ua + "ranking").json()["ranking"], [])  # ninguém entra sem pedir
        self.assertEqual(self.site.post(ua + "ranking", {"nome": "81999991234"}).status_code, 400)
        self.site.post(ua + "ranking", {"nome": "Bia"})
        r = self.site.post(ub + "ranking", {"nome": "Leo"}).json()["ranking"]
        self.assertEqual(r, [{"nome": "Leo", "pontos": 400, "eu": True}, {"nome": "Bia", "pontos": 300, "eu": False}])
        r = self.site.post(ub + "ranking", {"sair": "1"}).json()["ranking"]
        self.assertEqual([x["nome"] for x in r], ["Bia"])

    def test_privacidade_e_limpeza(self):
        c, u = self.novo(ip="1.2.3.4")
        self.assertContains(self.site.get("/termos/"), "Denúncia e remoção")
        self.assertContains(self.site.get(f"/privacidade/?cartao={c.token}"), "Sobre o cartão enviado para")
        r = self.site.post("/privacidade/", {"tipo": "denuncia", "contato": "a@a.com", "texto": "Ofensa", "cartao": c.token})
        s = Solicitacao.objects.get()
        self.assertEqual(s.cartao, c); self.assertContains(self.site.get(r["Location"]), s.protocolo)
        for p in ["lgpd/", "", f"{c.pk}/change/"]:
            self.assertEqual(self.adm.get(f"/cartoes/cartao/{p}").status_code, 200)
        self.site.post(u + "evento", {"tipo": "abriu"})
        for p in ["eventocartao/", "solicitacao/", f"solicitacao/{s.pk}/change/"]:
            self.assertEqual(self.adm.get(f"/cartoes/{p}").status_code, 200)
        c.eventos.update(quando=timezone.now() - timedelta(days=200))
        Cartao.objects.update(criado_em=timezone.now() - timedelta(days=200))
        limpar(); c.refresh_from_db()
        self.assertIsNone(c.ip); self.assertIsNone(c.eventos.get().ip)
        Cartao.objects.update(criado_em=timezone.now() - timedelta(days=366)); limpar()
        self.assertFalse(Cartao.objects.exists())

    def test_validade(self):
        from datetime import date
        from unittest import mock
        from .models import Campanha
        c, u = self.novo(pontos=50, apelido="Bia")
        hoje = lambda *d: mock.patch("apps.cartoes.models.timezone.localdate", return_value=date(*d))
        with hoje(2027, 1, 7):
            self.assertEqual(self.site.get(u).status_code, 200)
        with hoje(2027, 1, 8):
            self.assertContains(self.site.get(u), "07/01/2027", status_code=410)
            self.assertEqual(self.site.post(u + "evento", {"tipo": "abriu"}).status_code, 404)
            self.assertEqual(self.site.post(u + "enviar", {}).status_code, 404)
            for p in ["ranking/", "cartao/", "eventocartao/", "cartao/enviar/", "campanha/1/change/"]:
                self.assertEqual(self.adm.get(f"/cartoes/{p}").status_code, 200, p)
            self.assertContains(self.adm.get("/cartoes/ranking/"), "Bia")
            self.adm.post("/cartoes/campanha/1/change/", {"valida_ate": "31/01/2027"})
            self.assertEqual(Campanha.atual().valida_ate, date(2027, 1, 31))
            self.assertEqual(self.site.get(u).status_code, 200)
        with hoje(2027, 3, 1):
            self.assertEqual(self.site.get(u).status_code, 410)
            Cartao.objects.update(valido_ate=date(2027, 3, 16))
            self.assertEqual(self.site.get(u).status_code, 200)
        self.adm.post("/cartoes/cartao/", {"action": "reativar", "_selected_action": [c.pk]})
        c.refresh_from_db()
        self.assertEqual(c.valido_ate, timezone.localdate() + timedelta(days=15))

    def test_temas(self):
        from datetime import date
        from unittest import mock
        for t in ("natal", "ano"):
            self.assertContains(self.adm.get(f"/cartoes/cartao/previa/?tema={t}"), f"tema-{t}")
        self.assertEqual(self.criar(tema="ano").status_code, 200)
        self.assertEqual(self.criar(tema="pascoa").status_code, 400)
        c = Cartao.objects.get()
        html = self.site.get(f"/natal/{c.token}/").content.decode()
        self.assertIn("ano-novo-2027", html); self.assertIn("um cartão de Ano Novo para você", html)
        self.assertNotIn("natal-2027.mp4", html)
        n, un = self.novo(apelido="Duda", pontos=900)
        Cartao.objects.filter(pk=c.pk).update(apelido="Leo", pontos=100)
        nomes = lambda u: [r["nome"] for r in self.site.get(u + "ranking").json()["ranking"]]
        self.assertEqual(nomes(un), ["Duda"]); self.assertEqual(nomes(f"/natal/{c.token}/"), ["Leo"])
        # quem recebeu um cartão de Natal e envia depois do dia 26 manda o de Ano Novo
        for dia, tema in [(date(2026, 12, 24), "natal"), (date(2026, 12, 28), "ano"), (date(2027, 1, 2), "ano")]:
            with mock.patch("apps.cartoes.temas.timezone.localdate", return_value=dia):
                self.site.post(un + "enviar", {"nome": "Rita", "remetente": "Bia", "mensagem": "Oi", "aceite": "on"})
            self.assertEqual(Cartao.objects.filter(publico=True).order_by("-pk").first().tema, tema)
