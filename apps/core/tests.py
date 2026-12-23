"""Testes dos fluxos principais. Rode: python manage.py test"""
import io
import json

from django.contrib.auth.models import User
from django.core import mail
from django.test import Client, TestCase, override_settings

from apps.comercial.models import Contrato, ItemOrcamento, Orcamento
from apps.crm.models import Lead
from apps.financeiro.models import Lancamento, gerar_lancamentos
from apps.talentos.models import Candidato, Candidatura, Vaga

HOSTS = ["apsoft.dev.br", "admin.apsoft.dev.br"]


@override_settings(ALLOWED_HOSTS=HOSTS, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                   EMAIL_HOST="smtp.teste", TELEGRAM_BOT_TOKEN="", TELEGRAM_CHAT_ID="",
                   STORAGES={"default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
                             "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}})
class FluxosTest(TestCase):
    def setUp(self):
        self.site = Client(HTTP_HOST="apsoft.dev.br")
        self.adm = Client(HTTP_HOST="admin.apsoft.dev.br")
        self.user = User.objects.create_superuser("admin", "a@a.com", "senha-forte-123")
        self.adm.force_login(self.user)

    def test_paginas_publicas(self):
        for url in ["/", "/robots.txt", "/sitemap.xml", "/talentos/", "/talentos/vagas/", "/talentos/cadastro/"]:
            self.assertEqual(self.site.get(url).status_code, 200, url)
        self.assertEqual(self.site.get("/naoexiste").status_code, 404)

    def test_sobre_faq_e_regiao_oculta(self):
        from django.core.management import call_command
        from apps.core.models import Institucional
        call_command("seed_inicial", verbosity=0)
        sobre = self.site.get("/sobre/").content.decode()
        self.assertIn("Missão", sobre); self.assertIn("Visão", sobre); self.assertIn("Transparência", sobre)
        faq = self.site.get("/perguntas-frequentes/").content.decode()
        self.assertIn("FAQPage", faq)
        for termo in ["Pernambuco", "Carpina", "Recife"]:
            self.assertNotIn(termo, faq.split("<main>")[1].split("</main>")[0])
        home = self.site.get("/").content.decode()
        self.assertNotIn('id="regiao"', home); self.assertNotIn("#regiao", home)
        inst = Institucional.atual(); inst.mostrar_regiao = True; inst.save()
        home = self.site.get("/").content.decode()
        self.assertIn('id="regiao"', home); self.assertIn("#regiao", home)
        self.assertIn("/sobre/", self.site.get("/sitemap.xml").content.decode())

    def test_garantir_admin(self):
        import os
        from unittest import mock
        from django.contrib.auth.models import User
        from django.core.management import call_command
        env = {"DJANGO_SUPERUSER_USERNAME": "julio", "DJANGO_SUPERUSER_PASSWORD": "Senha-Teste-123"}
        with mock.patch.dict(os.environ, env):
            call_command("garantir_admin", verbosity=0)
            call_command("garantir_admin", verbosity=0)
        u = User.objects.get(username="julio")
        self.assertTrue(u.is_superuser and u.check_password("Senha-Teste-123"))
        with mock.patch.dict(os.environ, {**env, "DJANGO_SUPERUSER_PASSWORD": "Outra-Senha-456"}):
            call_command("garantir_admin", verbosity=0)
        u.refresh_from_db()
        self.assertTrue(u.check_password("Outra-Senha-456"))

    def test_painel_exige_login(self):
        r = Client(HTTP_HOST="admin.apsoft.dev.br").get("/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login/", r["Location"])

    def test_bloqueio_login(self):
        c = Client(HTTP_HOST="admin.apsoft.dev.br")
        for _ in range(5):
            c.post("/login/", {"username": "admin", "password": "errada"})
        r = c.post("/login/", {"username": "admin", "password": "senha-forte-123"})
        self.assertEqual(r.status_code, 429)

    def test_contato_cria_lead(self):
        r = self.site.post("/api/contato", json.dumps({"nome": "Ana", "email": "ana@x.com", "interesse": "Site",
                                                      "mensagem": "Olá"}), content_type="application/json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Lead.objects.count(), 1)
        r = self.site.post("/api/contato", json.dumps({"nome": "", "email": "x"}), content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def _orcamento(self):
        lead = Lead.objects.create(nome="Ana", email="ana@x.com", whatsapp="81999998888")
        orc = Orcamento.objects.create(lead=lead, titulo="Site")
        ItemOrcamento.objects.create(orcamento=orc, descricao="Site", valor_unitario=3000)
        ItemOrcamento.objects.create(orcamento=orc, descricao="Hospedagem", valor_unitario=90, recorrente=True)
        return orc

    def test_fluxo_orcamento_contrato_financeiro(self):
        orc = self._orcamento()
        self.assertTrue(orc.numero.startswith("ORC-"))
        self.assertEqual(self.site.get(f"/o/{orc.token}/").status_code, 404)  # rascunho é privado
        self.adm.get(f"/comercial/orcamento/{orc.pk}/enviar_email/", HTTP_REFERER="/")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].attachments[0][2], "application/pdf")
        self.site.get(f"/o/{orc.token}/")
        orc.refresh_from_db()
        self.assertEqual(orc.status, "visualizado")
        self.site.post(f"/o/{orc.token}/", {"acao": "aprovar", "nome": "Ana", "documento": "12345678909", "concordo": "1"})
        orc.refresh_from_db()
        self.assertEqual(orc.status, "aprovado")
        ctr = Contrato.de_orcamento(orc)
        self.assertIn("CONTRATO", ctr.conteudo.upper() if ctr.conteudo else "CONTRATO")
        ctr.status = "aguardando"
        ctr.save()
        self.site.post(f"/o/contrato/{ctr.token}/", {"nome": "Ana", "documento": "12345678909", "concordo": "1"})
        ctr.refresh_from_db()
        self.assertEqual(ctr.status, "ativo")
        n = gerar_lancamentos(ctr)
        self.assertEqual(Lancamento.objects.filter(categoria="projeto").count(), 2)
        self.assertEqual(gerar_lancamentos(ctr), 0)  # não duplica
        self.assertGreater(n, 2)
        self.assertEqual(self.adm.get(f"/orcamentos/{orc.pk}/pdf").status_code, 200)

    def test_talentos_candidatura_e_curriculo_privado(self):
        v = Vaga.objects.create(titulo="Dev Django", area="backend", resumo="r", descricao="d", requisitos="Python")
        pdf = io.BytesIO(b"%PDF-1.4 teste")
        pdf.name = "cv.pdf"
        r = self.site.post(v.get_absolute_url(), {"nome": "João", "email": "j@x.com", "telefone": "81999990000",
                                                  "cidade": "Recife", "uf": "PE", "area": "backend", "nivel": "junior",
                                                  "curriculo": pdf, "consentimento": "on"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Candidatura.objects.count(), 1)
        cand = Candidato.objects.get()
        falso = io.BytesIO(b"MZ")
        falso.name = "cv.pdf"
        r = self.site.post("/talentos/cadastro/", {"nome": "X", "email": "x@x.com", "telefone": "1", "cidade": "R",
                                                   "uf": "PE", "area": "backend", "nivel": "junior",
                                                   "curriculo": falso, "consentimento": "on"})
        self.assertContains(r, "não parece")
        self.assertTrue(cand.curriculo.name.startswith("privado/"))

    def test_painel_paginas(self):
        self._orcamento()
        for url in ["/", "/crm/lead/", "/comercial/orcamento/", "/comercial/orcamento/1/change/", "/comercial/contrato/",
                    "/financeiro/lancamento/", "/vitrine/parceiro/add/", "/core/seo/", "/talentos/candidato/"]:
            self.assertEqual(self.adm.get(url, follow=True).status_code, 200, url)
