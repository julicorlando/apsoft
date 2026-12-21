# ApSoft — Site institucional

Página da ApSoft com portfólio e formulário de contato que envia as mensagens para o seu Telegram.
O token do bot e o seu chat_id ficam só no servidor: o cliente não vê nenhum contato seu.

## Estrutura
```
public/index.html   página
public/logo.svg     logo completa (símbolo + nome)
public/favicon.svg  símbolo (ícone da aba / avatar)
server.js           serve o site + rota POST /api/contato → Telegram
```

## 1. Criar o bot no Telegram
1. No Telegram, fale com **@BotFather** → `/newbot` → copie o **token**.
2. Mande qualquer mensagem para o seu novo bot (ex.: "oi").
3. Abra no navegador: `https://api.telegram.org/bot<SEU_TOKEN>/getUpdates`
   e copie o número em `"chat":{"id": ... }`. Esse é o **TELEGRAM_CHAT_ID**.
   (Para receber num grupo, adicione o bot ao grupo; o id do grupo começa com `-`.)

## 2. Rodar local
```bash
cp .env.example .env    # preencha token e chat_id
export $(cat .env | xargs) && npm start
# http://localhost:3000
```

## 3. Deploy no Coolify
1. Suba a pasta para um repositório no GitHub (o `.env` fica de fora: veja `.gitignore`).
2. Coolify → New Resource → Public/Private Repository → Build Pack **Nixpacks**.
3. Porta exposta: **3000**.
4. Em **Environment Variables**, cadastre `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID`.
5. Aponte o domínio e faça o deploy.

## Proteções do formulário
- Campo honeypot (escondido) contra robôs
- Limite de 5 envios por IP a cada 10 minutos
- Validação e escape do HTML de todos os campos antes de enviar ao Telegram
