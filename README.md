# ApSoft — site + painel de gestão

Django 5 + PostgreSQL. Um único sistema serve:

- **apsoft.dev.br** — site público (portfólio, logos de clientes, SEO, formulário de contato), páginas de orçamento/contrato para o cliente e o **Banco de Talentos** (`/talentos/`).
- **admin.apsoft.dev.br** — painel (Unfold): dashboard, CRM de leads, clientes, orçamentos, contratos, projetos, financeiro, portfólio, "empresas que confiam", SEO/Google, vagas e candidatos, conversas do Telegram.

## Módulos

| Módulo | O que faz |
|---|---|
| CRM | Leads do formulário do site e do bot do Telegram (status, próximo contato, converter em cliente, criar orçamento). |
| Orçamentos | Itens únicos e mensais, desconto, validade. Envio por e-mail (PDF anexo), WhatsApp ou link. O cliente vê, baixa o PDF e **aprova online** (nome, CPF/CNPJ, IP e data registrados). Aviso no Telegram quando abre/aprova/recusa. |
| Contratos | Gerados a partir do orçamento com modelo editável (variáveis `{{ cliente.nome }}` etc.), PDF, **aceite eletrônico**, anexo da via assinada, geração automática de parcelas e mensalidades. |
| Projetos | Etapas com progresso, prazos, URLs de produção/homologação, repositório, vencimento de domínio. |
| Financeiro | Receitas e despesas, situação (aberto/atrasado/pago), totais por filtro, MRR no dashboard. |
| Site | Empresas que confiam (logo com **fundo removido automaticamente**), produtos e sites do portfólio. |
| SEO | Título/descrição com prévia do Google, cidades atendidas, verificação do Search Console/Bing, GA4, sitemap e robots automáticos, checklist do Google. |
| Banco de Talentos | Vagas, cadastro de currículo (PDF/Word validado), candidaturas, triagem. Currículos ficam **privados** (só abrem logado no painel). |
| Convites | Convites animados com confirmação de presença em `/convite/<endereço>/` (e `/p/`, `/m/`, `/g/` para o tamanho da fralda). Cada resposta vai para o painel e para o Telegram. |
| ApBlock | Números bloqueados pelo app ApBlock. O que você marca como “Bloqueado por ApSoft” vai para a lista que os celulares baixam. API em `/api/apblock/`. |

## Variáveis de ambiente
Veja `.env.example`. Mínimo em produção: `DATABASE_URL`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
Para envio de e-mail: `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`.
Primeiro acesso: `DJANGO_SUPERUSER_USERNAME` + `DJANGO_SUPERUSER_PASSWORD` (cria o admin na inicialização).

## Deploy (Coolify)
- Build pack **Dockerfile**, porta **3000**.
- Armazenamento persistente montado em **/app/media** (logos, prints, currículos, contratos).
- Domínios: `https://apsoft.dev.br,https://admin.apsoft.dev.br`.
- Cloudflare Tunnel: rota para cada domínio → `https://localhost:443` (HTTP Host Header e Origin Server Name = domínio; TLS verify off).

O contêiner roda `migrate`, `seed_inicial`, o bot do Telegram e o gunicorn.

## Desenvolvimento
```bash
pip install -r requirements.txt
DJANGO_DEBUG=1 python manage.py migrate && DJANGO_DEBUG=1 python manage.py seed_inicial
DJANGO_DEBUG=1 python manage.py createsuperuser
DJANGO_DEBUG=1 DJANGO_ALLOWED_HOSTS='*' ADMIN_HOST=admin.localhost python manage.py runserver
# site: http://localhost:8000  ·  painel: http://admin.localhost:8000
DJANGO_DEBUG=1 python manage.py test
```
