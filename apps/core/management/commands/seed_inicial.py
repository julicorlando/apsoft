"""Popula o banco com os dados iniciais da ApSoft. Pode rodar várias vezes (não duplica)."""
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand

from apps.comercial.models import ModeloContrato
from apps.core.models import SEO, ChecklistSEO, Empresa, Institucional, PerguntaFrequente
from apps.vitrine.models import Produto, SiteCriado

IMG = Path(settings.BASE_DIR) / "static" / "site" / "img"

FAQ = [
    ("O que a ApSoft faz?",
     "Desenvolvemos sistemas web, sites, aplicativos e plataformas SaaS sob medida, além de manter produtos próprios "
     "prontos para uso, como o ApPlanner, o ApFood, o ApPdv e o Axion Social."),
    ("Como funciona o atendimento?",
     "Atendemos de forma online, por videochamada, WhatsApp e Telegram, ou presencialmente quando o projeto pede. "
     "Você acompanha cada etapa e testa versões funcionando durante o desenvolvimento."),
    ("Quanto custa criar um sistema ou site?",
     "O valor depende do escopo: número de telas, integrações (pagamentos, WhatsApp, Instagram) e se o sistema será "
     "por assinatura. Preencha o formulário de contato para receber um orçamento sem compromisso."),
    ("Vocês fazem sistema de agendamento, PDV e cardápio digital?",
     "Sim. Temos o ApPlanner (agendamento para clínicas, barbearias e salões), o ApFood (PDV e cardápio digital para "
     "restaurantes) e o ApPdv (vendas e estoque para armazéns e lojas), além de sistemas sob medida."),
    ("Em quanto tempo o sistema fica pronto?",
     "Sites institucionais costumam ficar prontos em poucas semanas. Sistemas sob medida são entregues em etapas, com "
     "versões funcionando para você testar durante o desenvolvimento."),
    ("Vocês dão suporte depois da entrega?",
     "Sim. Cuidamos da publicação em nuvem, do treinamento da equipe e oferecemos planos de suporte e evolução para o "
     "sistema continuar acompanhando o crescimento da sua empresa."),
    ("Como recebo a proposta?",
     "Depois de entender o projeto, enviamos a proposta com escopo, prazo e investimento. Você pode aprová-la online "
     "pelo link, em PDF, por e-mail ou pelo WhatsApp, como preferir."),
]

PRODUTOS = [
    dict(titulo="ApPlanner Saúde", categoria="Saúde · Clínicas", cor="#2563EB", img="applanner-saude",
         descricao="Agenda online para clínicas de odontologia e fisioterapia, com prontuário, odontograma interativo, "
                   "documentos com assinatura e lembretes pelo WhatsApp.",
         destaques="Odontograma, Prontuário, Agenda online", url="https://applanner.com.br",
         alt="Tela real do ApPlanner Saúde: prontuário odontológico e odontograma interativo"),
    dict(titulo="ApPlanner Barber", categoria="Barbearias e salões", cor="#7C3AED", img="applanner-barber",
         descricao="Agendamento e gestão para barbearias, salões e estética: agenda por profissional, link de agendamento "
                   "na bio, comissões, vendas e fidelização.",
         destaques="Agenda da equipe, Comissões, Link na bio", url="https://barber.applanner.com.br",
         alt="Tela real do ApPlanner Barber: agenda semanal da equipe de uma barbearia"),
    dict(titulo="Axion Social", categoria="SaaS · Marketing", cor="#E1306C", img="axion-social",
         descricao="Gestão de Instagram profissional: diagnóstico do perfil, criação de artes e legendas com IA, aprovação "
                   "em equipe, agendamento de posts e link na bio.",
         destaques="Instagram, Agendamento, IA", url="https://axionsocial.dev.br/",
         alt="Tela real do Axion Social: avaliação gratuita do perfil do Instagram"),
    dict(titulo="ApFood", categoria="Restaurantes", cor="#F97316", img="apfood", tipo_link="telegram", parametro_telegram="apfood",
         descricao="Gestão, PDV e cardápio digital para restaurantes e hamburguerias: pedidos, caixa, estoque, PDV offline "
                   "para Windows e apps Android de cliente, empresa e entregador.",
         destaques="PDV, Cardápio digital, Delivery",
         alt="Tela real do ApFood: gestão, PDV e cardápio digital para restaurantes"),
    dict(titulo="ApPdv", categoria="Varejo · Armazéns", cor="#15803D", img="appdv", tipo_link="telegram", parametro_telegram="appdv",
         descricao="Sistema de vendas e gerenciamento para armazéns e lojas de material de construção, com frente de "
                   "caixa, estoque e app Android para a operação.",
         destaques="Frente de caixa, Estoque, App Android",
         alt="Tela real do ApPdv: acesso ao sistema de gestão do armazém"),
    dict(titulo="GEOP", categoria="Gestão Operacional", cor="#0F766E", img="geop",
         descricao="Gestão Operacional do Shopping Carpina: ordens de serviço, manutenção e acompanhamento das operações "
                   "em um só lugar.",
         destaques="Ordens de serviço, Manutenção, Operações", url="https://geop.shoppingcarpina.com.br/",
         alt="Tela real do GEOP: acesso ao sistema de ordens de serviço do Shopping Carpina"),
    dict(titulo="Talentos", categoria="Banco de Talentos", cor="#0891B2", img="talentos",
         descricao="Banco de talentos do Shopping Carpina: vagas abertas das lojas, cadastro de currículos com verificação "
                   "por e-mail e triagem para lojistas.",
         destaques="Vagas, Currículos, Triagem", url="https://talentos.shoppingcarpina.com.br/",
         alt="Tela real do Banco de Talentos do Shopping Carpina"),
    dict(titulo="ApPlanner Tattoo", categoria="Estúdios de tatuagem", cor="#DB2777", img=None, status="em_breve",
         tipo_link="nenhum",
         descricao="Agenda, orçamentos de arte, sinal antecipado e portfólio para estúdios de tatuagem e piercing. "
                   "Lançamento em breve.",
         destaques="Agenda, Orçamentos, Portfólio"),
]

SITES = [
    ("Preditiva Saúde", "Clínica multiespecialidades · Carpina", "logo-preditiva", "#EBEFF0", "https://preditivasaude.com.br/"),
    ("Picos de Noronha", "Agência de turismo · Fernando de Noronha", "logo-picos", "#0F172A", "https://picosdenoronha.com.br/"),
    ("Viqto Designer", "Design estratégico e branding", "logo-viqto", "#050505", "https://viqtodesigner.com.br/"),
    ("RM Locações", "Locação de motos · Pernambuco", "logo-rm", "linear-gradient(180deg,#2B2F32,#101417)", "https://rmlocacoespe.com.br/"),
]

CHECKLIST = [
    ("Verificar o site no Google Search Console",
     'Acesse o Search Console, adicione "https://apsoft.dev.br" como propriedade de prefixo de URL, escolha a '
     'verificação por "Tag HTML", copie só o valor de content="…" e cole em SEO / Google › Código de verificação. '
     "Salve e clique em Verificar no Search Console.", "https://search.google.com/search-console"),
    ("Enviar o sitemap", 'No Search Console › Sitemaps, envie "sitemap.xml".', "https://search.google.com/search-console/sitemaps"),
    ("Pedir indexação da página inicial",
     "No Search Console, use Inspeção de URL com https://apsoft.dev.br/ e clique em Solicitar indexação.",
     "https://search.google.com/search-console"),
    ("Criar o Perfil da Empresa no Google (Google Meu Negócio)",
     "Crie o perfil como empresa de serviços (sem endereço público, se preferir), categoria “Desenvolvedor de software” "
     "ou “Web designer”, defina a área de atendimento (Pernambuco), horário, site e telefone. A verificação é feita pelo dono.",
     "https://business.google.com/create"),
    ("Pedir avaliações aos clientes", "Envie o link de avaliação do perfil para clientes satisfeitos. Avaliações pesam muito na busca local.",
     "https://business.google.com/"),
    ("Colocar “Desenvolvido por ApSoft” nos sites dos clientes",
     "Um link no rodapé de cada site entregue apontando para https://apsoft.dev.br ajuda a autoridade do domínio.", ""),
    ("Configurar o Google Analytics 4", "Crie a propriedade, copie o ID (G-XXXX) e cole em SEO / Google.", "https://analytics.google.com/"),
    ("Cadastrar no Bing Webmaster Tools", "Pode importar direto do Search Console.", "https://www.bing.com/webmasters"),
    ("Publicar no Instagram com link para o site", "Coloque apsoft.dev.br na bio do @apsoftofc.", "https://www.instagram.com/apsoftofc/"),
    ("Revisar o desempenho todo mês",
     "No Search Console › Desempenho, veja por quais buscas o site aparece e ajuste título, descrição e textos.",
     "https://search.google.com/search-console/performance/search-analytics"),
]

MODELO_CONTRATO = """CONTRATO DE PRESTAÇÃO DE SERVIÇOS DE DESENVOLVIMENTO DE SOFTWARE

CONTRATADA: {{ empresa.razao_social|default:empresa.nome }}{% if empresa.cnpj %}, inscrita no CNPJ sob o nº {{ empresa.cnpj }}{% endif %}{% if empresa.cidade %}, com sede em {{ empresa.cidade }}/{{ empresa.uf }}{% endif %}.

CONTRATANTE: {{ cliente.nome }}{% if cliente.documento %}, inscrito(a) no CPF/CNPJ sob o nº {{ cliente.documento }}{% endif %}{% if cliente.endereco %}, com endereço em {{ cliente.endereco }}{% if cliente.cidade %}, {{ cliente.cidade }}/{{ cliente.uf }}{% endif %}{% endif %}{% if cliente.responsavel %}, neste ato representado(a) por {{ cliente.responsavel }}{% endif %}.

As partes acima identificadas celebram o presente contrato, que se regerá pelas cláusulas a seguir.

CLÁUSULA 1ª – DO OBJETO
1.1. O presente contrato tem por objeto: {{ contrato.objeto }}, conforme escopo descrito no orçamento {{ contrato.orcamento.numero|default:"anexo" }}, que integra este contrato.
1.2. Alterações ou funcionalidades não previstas no escopo serão orçadas à parte e só executadas após aprovação por escrito do CONTRATANTE.

CLÁUSULA 2ª – DO PRAZO
2.1. O prazo estimado de entrega é de {{ contrato.prazo_entrega|default:"a combinar" }}, contado a partir do recebimento de todo o material necessário (textos, imagens, acessos) e do pagamento da primeira parcela.
2.2. Atrasos causados pela demora no envio de materiais, aprovações ou informações pelo CONTRATANTE prorrogam o prazo pelo mesmo período.

CLÁUSULA 3ª – DO VALOR E DA FORMA DE PAGAMENTO
{% if contrato.valor_total %}3.1. Pelo desenvolvimento, o CONTRATANTE pagará {{ contrato.valor_total_fmt }}, em {{ contrato.num_parcelas }} parcela(s), com vencimento no dia {{ contrato.dia_vencimento }} de cada mês, sendo a primeira na assinatura deste contrato.
{% endif %}{% if contrato.valor_mensal %}3.2. Pela hospedagem, licença de uso, manutenção e suporte, o CONTRATANTE pagará a mensalidade de {{ contrato.valor_mensal_fmt }}, com vencimento todo dia {{ contrato.dia_vencimento }}, a partir do mês seguinte à publicação.
{% endif %}3.3. O atraso no pagamento implicará multa de 2% e juros de 1% ao mês. Após 15 dias de atraso, a CONTRATADA poderá suspender os serviços até a regularização.
{% if empresa.chave_pix %}3.4. Os pagamentos poderão ser feitos por PIX (chave: {{ empresa.chave_pix }}).
{% endif %}
CLÁUSULA 4ª – DAS OBRIGAÇÕES DA CONTRATADA
4.1. Desenvolver o objeto com qualidade técnica, seguindo boas práticas de segurança e desempenho.
4.2. Manter o CONTRATANTE informado sobre o andamento e disponibilizar versões para homologação.
4.3. Corrigir sem custo, por 90 dias após a entrega, falhas que impeçam o funcionamento do que foi contratado.
4.4. Manter sigilo sobre as informações do CONTRATANTE a que tiver acesso.

CLÁUSULA 5ª – DAS OBRIGAÇÕES DO CONTRATANTE
5.1. Fornecer, no prazo combinado, os materiais e informações necessários.
5.2. Homologar as entregas em até 7 dias; sem manifestação, a entrega será considerada aprovada.
5.3. Efetuar os pagamentos nas datas acordadas.
5.4. Responsabilizar-se pelo conteúdo (textos, imagens, marcas) que fornecer, garantindo ter os direitos de uso.

CLÁUSULA 6ª – DA PROPRIEDADE INTELECTUAL
6.1. Após a quitação integral do desenvolvimento, o CONTRATANTE terá o direito de uso do sistema/site entregue para as finalidades do seu negócio.
6.2. Bibliotecas, componentes e frameworks de uso geral da CONTRATADA, bem como produtos próprios licenciados como serviço (SaaS), permanecem de propriedade da CONTRATADA.
6.3. A CONTRATADA poderá citar o projeto em seu portfólio, salvo pedido expresso em contrário do CONTRATANTE.

CLÁUSULA 7ª – DA PROTEÇÃO DE DADOS (LGPD)
7.1. As partes cumprirão a Lei nº 13.709/2018. Quando a CONTRATADA tratar dados pessoais em nome do CONTRATANTE, atuará como operadora, seguindo as instruções do CONTRATANTE e adotando medidas de segurança adequadas.

CLÁUSULA 8ª – DA VIGÊNCIA E RESCISÃO
8.1. Este contrato vigora a partir de {{ contrato.inicio|date:"d/m/Y" }}{% if contrato.fim %} até {{ contrato.fim|date:"d/m/Y" }}{% else %} por prazo indeterminado no que se refere aos serviços mensais{% endif %}{% if contrato.renovacao_automatica and contrato.fim %}, renovando-se automaticamente por iguais períodos, salvo aviso com 30 dias de antecedência{% endif %}.
8.2. Qualquer parte pode rescindir mediante aviso prévio de 30 dias. Os valores referentes a etapas já executadas são devidos.

CLÁUSULA 9ª – DO FORO
9.1. Fica eleito o foro da comarca de {{ empresa.cidade|default:"Recife" }}/{{ empresa.uf|default:"PE" }} para dirimir questões oriundas deste contrato.

E, por estarem de acordo, as partes firmam o presente contrato eletronicamente.

{{ empresa.cidade|default:"Pernambuco" }}, {{ hoje|date:"d \\d\\e F \\d\\e Y" }}.
"""


class Command(BaseCommand):
    help = "Cria os dados iniciais (empresa, SEO, checklist, portfólio, modelo de contrato)."

    def handle(self, *args, **opts):
        Empresa.atual()
        SEO.atual()
        Institucional.atual()

        if not PerguntaFrequente.objects.exists():
            for i, (q, a) in enumerate(FAQ):
                PerguntaFrequente.objects.create(ordem=i + 1, pergunta=q, resposta=a)
            self.stdout.write("✓ perguntas frequentes")

        if not ChecklistSEO.objects.exists():
            for i, (item, como, link) in enumerate(CHECKLIST):
                ChecklistSEO.objects.create(ordem=i + 1, item=item, como_fazer=como, link=link)
            self.stdout.write("✓ checklist do Google")

        if not ModeloContrato.objects.exists():
            ModeloContrato.objects.create(nome="Desenvolvimento + mensalidade (padrão ApSoft)", corpo=MODELO_CONTRATO)
            self.stdout.write("✓ modelo de contrato")

        if not Produto.objects.exists():
            for i, p in enumerate(PRODUTOS):
                p = dict(p)
                img = p.pop("img")
                obj = Produto(ordem=i, **p)
                if img and (IMG / f"{img}.webp").exists():
                    with open(IMG / f"{img}.webp", "rb") as f:
                        obj.imagem.save(f"{img}.webp", File(f), save=False)
                obj.save()
            self.stdout.write(f"✓ {len(PRODUTOS)} produtos do portfólio")

        if not SiteCriado.objects.exists():
            for i, (nome, cat, img, fundo, url) in enumerate(SITES):
                obj = SiteCriado(nome=nome, categoria=cat, fundo=fundo, url=url, ordem=i)
                with open(IMG / f"{img}.webp", "rb") as f:
                    obj.logo.save(f"{img}.webp", File(f), save=False)
                obj.save()
            self.stdout.write(f"✓ {len(SITES)} sites do portfólio")

        self.stdout.write(self.style.SUCCESS("Dados iniciais ok."))
