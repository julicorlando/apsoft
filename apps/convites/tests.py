from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import Client, TestCase, override_settings

from .models import Confirmacao, Convite


@override_settings(ALLOWED_HOSTS=["apsoft.dev.br", "admin.apsoft.dev.br"], SITE_URL="https://apsoft.dev.br",
                   STORAGES={"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
                             "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}})
class ConvitesTest(TestCase):
    def setUp(self):
        self.site = Client(HTTP_HOST="apsoft.dev.br", enforce_csrf_checks=True)
        p = patch("apps.convites.views.avisar")
        self.avisar = p.start()
        self.addCleanup(p.stop)

    def enviar(self, **k):
        return self.site.post("/convite/oliver/confirmar", {"nome": "Zé <b>", "vai": "true", "adultos": 2, "criancas": 1, "fralda": "M", **k})

    def test_paginas(self):
        for t in "pmg":
            html = self.site.get(f"/convite/oliver/{t}/").content.decode()
            self.assertIn(f"fralda {t.upper()}</b>", html)
            self.assertIn(f"https://apsoft.dev.br/static/convites/oliver/capa-{t}.jpg", html)
        self.assertContains(self.site.get("/convite/oliver/"), "fralda P, M ou G</b>")
        self.assertContains(self.site.get("/convite/oliver/?fralda=g"), "fralda G</b>")
        for u in ("oliver/x/", "outro/"):
            self.assertEqual(self.site.get(f"/convite/{u}").status_code, 404)

    def test_mapa_e_fora_do_ar(self):
        self.assertNotContains(self.site.get("/convite/oliver/"), "Como chegar")
        Convite.objects.update(mapa_url="https://maps.app.goo.gl/x")
        self.assertContains(self.site.get("/convite/oliver/"), "Como chegar")
        Convite.objects.update(no_ar=False)
        self.assertEqual(self.site.get("/convite/oliver/").status_code, 404)
        self.assertEqual(self.enviar().status_code, 404)

    def test_confirma_avisa_e_muda(self):
        chave = self.enviar().json()["chave"]
        texto = self.avisar.call_args[0][0]
        for t in ("Zé &lt;b&gt;", "2 adultos, 1 criança", "fralda M"):
            self.assertIn(t, texto)
        self.enviar(chave=chave)
        self.assertEqual(self.avisar.call_count, 1)  # nada mudou, não avisa de novo
        self.enviar(chave=chave, vai="false")
        c = Confirmacao.objects.get()
        self.assertEqual((c.vai, c.adultos, c.criancas), (False, 0, 0))
        self.assertIn("não vai", self.avisar.call_args[0][0])
        self.enviar(nome="Ana")
        self.assertEqual(Confirmacao.objects.count(), 2)

    def test_recusa(self):
        for k in ({"nome": " "}, {"adultos": 0}, {"adultos": 99}, {"adultos": -1}, {"fralda": "X"}, {"site": "spam"}):
            self.assertEqual(self.enviar(**k).status_code, 400, k)
        self.assertEqual(self.site.get("/convite/oliver/confirmar").status_code, 405)
        self.assertFalse(Confirmacao.objects.exists())
        with patch("apps.convites.views.LIMITE_POR_HORA", 1):
            self.assertEqual([self.enviar().status_code, self.enviar().status_code], [200, 429])

    def test_painel(self):
        self.enviar()
        adm = Client(HTTP_HOST="admin.apsoft.dev.br")
        self.assertEqual(adm.get("/convites/confirmacao/").status_code, 302)
        adm.force_login(User.objects.create_superuser("admin", "a@a.com", "senha-forte-123"))
        self.assertContains(adm.get("/convites/convite/"), "https://apsoft.dev.br/convite/oliver/m/")
        self.assertContains(adm.get("/convites/confirmacao/"), "Zé &lt;b&gt;")
        pk = Convite.objects.get().pk
        self.assertEqual(adm.get(f"/convites/convite/{pk}/change/").status_code, 200)
        self.assertEqual(adm.get(f"/convites/confirmacao/{Confirmacao.objects.get().pk}/change/").status_code, 200)
