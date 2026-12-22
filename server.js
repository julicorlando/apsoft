// ApSoft — servidor do site + envio do formulário para o Telegram.
// Sem dependências: Node 18+ (usa http e fetch nativos).
// O token do bot e o chat_id ficam SOMENTE aqui, em variáveis de ambiente.
const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = process.env.PORT || 3000;
const TOKEN = process.env.TELEGRAM_BOT_TOKEN;
const CHAT_ID = process.env.TELEGRAM_CHAT_ID;
const PUBLIC = path.join(__dirname, 'public');
const API = process.env.TELEGRAM_API || 'https://api.telegram.org';

const TIPOS = {
  '.html': 'text/html; charset=utf-8', '.svg': 'image/svg+xml',
  '.css': 'text/css', '.js': 'text/javascript', '.png': 'image/png',
  '.jpg': 'image/jpeg', '.ico': 'image/x-icon', '.webp': 'image/webp',
  '.xml': 'application/xml; charset=utf-8', '.txt': 'text/plain; charset=utf-8'
};

// Limite simples anti-spam: 5 envios por IP a cada 10 minutos
const envios = new Map();
function bloqueado(ip) {
  const agora = Date.now();
  const lista = (envios.get(ip) || []).filter(t => agora - t < 10 * 60 * 1000);
  lista.push(agora);
  envios.set(ip, lista);
  return lista.length > 5;
}

const esc = s => String(s ?? '').trim()
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

function json(res, status, obj) {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(obj));
}

async function contato(req, res) {
  let corpo = '';
  for await (const parte of req) {
    corpo += parte;
    if (corpo.length > 20000) return json(res, 413, { erro: 'Mensagem muito grande.' });
  }
  let d;
  try { d = JSON.parse(corpo); } catch { return json(res, 400, { erro: 'Dados inválidos.' }); }

  // honeypot: robôs preenchem o campo escondido "site"
  if (d.site) return json(res, 200, { ok: true });

  const ip = (req.headers['x-forwarded-for'] || req.socket.remoteAddress || '').split(',')[0].trim();
  if (bloqueado(ip)) return json(res, 429, { erro: 'Muitas tentativas. Aguarde alguns minutos.' });

  const email = String(d.email || '').trim();
  if (!d.nome || !d.mensagem || !d.interesse || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    return json(res, 400, { erro: 'Preencha nome, e-mail válido, interesse e mensagem.' });
  }
  if (!TOKEN || !CHAT_ID) {
    console.error('Defina TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID');
    return json(res, 500, { erro: 'Serviço de contato indisponível no momento.' });
  }

  const texto =
`🚀 <b>Novo contato — ApSoft</b>

👤 <b>Nome:</b> ${esc(d.nome).slice(0, 80)}
🏢 <b>Empresa:</b> ${esc(d.empresa).slice(0, 80) || '—'}
📧 <b>E-mail:</b> ${esc(email).slice(0, 120)}
📱 <b>WhatsApp:</b> ${esc(d.whatsapp).slice(0, 20) || '—'}
🎯 <b>Interesse:</b> ${esc(d.interesse).slice(0, 60)}
💰 <b>Orçamento:</b> ${esc(d.orcamento).slice(0, 40) || 'Não informado'}

💬 <b>Mensagem:</b>
${esc(d.mensagem).slice(0, 2000)}

🕒 ${new Date().toLocaleString('pt-BR', { timeZone: 'America/Sao_Paulo' })}`;

  try {
    const r = await fetch(`${API}/bot${TOKEN}/sendMessage`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ chat_id: CHAT_ID, text: texto, parse_mode: 'HTML', disable_web_page_preview: true })
    });
    if (!r.ok) throw new Error(await r.text());
    return json(res, 200, { ok: true });
  } catch (e) {
    console.error('Erro Telegram:', e.message);
    return json(res, 502, { erro: 'Não foi possível enviar agora. Tente novamente.' });
  }
}

// ---------------------------------------------------------------------------
// Atendimento pelo bot do Telegram (links "Fale no Telegram" do portfólio).
// O cliente conversa com o @ApSoftBrBot; cada mensagem é repassada ao dono
// (TELEGRAM_CHAT_ID). Para responder, o dono usa "Responder" na mensagem
// repassada e o bot entrega a resposta ao cliente — sem expor o contato do dono.
// ---------------------------------------------------------------------------
const tg = (metodo, corpo) => fetch(`${API}/bot${TOKEN}/${metodo}`, {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo)
}).then(r => r.json());

const PRODUTOS = { apfood: 'ApFood', appdv: 'ApPdv', applanner: 'ApPlanner', axion: 'Axion Social' };
const conversas = new Map();   // id da mensagem repassada ao dono -> chat do cliente
const interesse = new Map();   // chat do cliente -> produto de origem
const saudados = new Set();

async function tratar(upd) {
  const m = upd.message;
  if (!m || !m.chat || m.chat.type !== 'private') return;
  const chat = String(m.chat.id);

  // Dono respondendo a um cliente
  if (chat === String(CHAT_ID)) {
    const alvo = m.reply_to_message && conversas.get(m.reply_to_message.message_id);
    if (!alvo) {
      if (m.reply_to_message) await tg('sendMessage', { chat_id: CHAT_ID, text: '⚠️ Não encontrei o cliente dessa mensagem (o servidor pode ter reiniciado).' });
      return;
    }
    const r = m.text
      ? await tg('sendMessage', { chat_id: alvo, text: m.text })
      : await tg('copyMessage', { chat_id: alvo, from_chat_id: CHAT_ID, message_id: m.message_id });
    await tg('sendMessage', { chat_id: CHAT_ID, text: r.ok ? '✅ Resposta enviada ao cliente.' : '⚠️ Não consegui entregar a resposta.', reply_to_message_id: m.message_id });
    return;
  }

  // Cliente escrevendo
  const nome = [m.from?.first_name, m.from?.last_name].filter(Boolean).join(' ') || 'Cliente';
  const user = m.from?.username ? ` (@${m.from.username})` : '';
  if (m.text && m.text.startsWith('/start')) {
    const prod = PRODUTOS[(m.text.split(' ')[1] || '').toLowerCase()];
    if (prod) interesse.set(chat, prod);
    await tg('sendMessage', { chat_id: chat, text:
      `Olá, ${m.from?.first_name || ''}! 👋 Você está falando com a ApSoft.\n\n` +
      (prod ? `Vi que você se interessou pelo ${prod}. ` : '') +
      'Conte aqui o que você precisa e a nossa equipe responde por esta conversa.' });
    saudados.add(chat);
    const t = await tg('sendMessage', { chat_id: CHAT_ID, text: `🆕 ${nome}${user} iniciou conversa no bot${prod ? ` · interesse: ${prod}` : ''}.\n↩️ Responda a esta mensagem para falar com o cliente.` });
    if (t.ok) conversas.set(t.result.message_id, chat);
    return;
  }

  const prod = interesse.get(chat);
  const cab = await tg('sendMessage', { chat_id: CHAT_ID, text: `💬 ${nome}${user}${prod ? ` · ${prod}` : ''}:\n\n${m.text || '(enviou um anexo ↓)'}\n\n↩️ Responda a esta mensagem para falar com o cliente.` });
  if (cab.ok) conversas.set(cab.result.message_id, chat);
  if (!m.text) {
    const c = await tg('copyMessage', { chat_id: CHAT_ID, from_chat_id: chat, message_id: m.message_id });
    if (c.ok) conversas.set(c.result.message_id, chat);
  }
  if (!saudados.has(chat)) {
    saudados.add(chat);
    await tg('sendMessage', { chat_id: chat, text: 'Recebemos sua mensagem! ✅ Em breve a equipe ApSoft responde por aqui.' });
  }
  if (conversas.size > 5000) conversas.delete(conversas.keys().next().value);
}

async function escutarBot() {
  if (!TOKEN || !CHAT_ID) return;
  let offset = 0;
  for (;;) {
    try {
      const r = await fetch(`${API}/bot${TOKEN}/getUpdates?timeout=50&offset=${offset}&allowed_updates=["message"]`);
      const j = await r.json();
      if (!j.ok) { console.error('getUpdates:', j.description); await new Promise(s => setTimeout(s, 10000)); continue; }
      for (const u of j.result) {
        offset = u.update_id + 1;
        try { await tratar(u); } catch (e) { console.error('bot:', e.message); }
      }
    } catch (e) {
      console.error('bot polling:', e.message);
      await new Promise(s => setTimeout(s, 5000));
    }
  }
}

function estatico(req, res) {
  let url = decodeURIComponent(req.url.split('?')[0]);
  if (url === '/') url = '/index.html';
  const arq = path.normalize(path.join(PUBLIC, url));
  if (!arq.startsWith(PUBLIC)) { res.writeHead(403); return res.end(); }
  fs.readFile(arq, (err, buf) => {
    if (err) { res.writeHead(404, { 'Content-Type': 'text/plain' }); return res.end('Não encontrado'); }
    const ext = path.extname(arq);
    const cache = ext === '.html' ? 'no-cache' : 'public, max-age=604800';
    res.writeHead(200, { 'Content-Type': TIPOS[ext] || 'application/octet-stream', 'Cache-Control': cache });
    res.end(buf);
  });
}

http.createServer((req, res) => {
  if (req.url === '/api/contato') {
    if (req.method !== 'POST') return json(res, 405, { erro: 'Método não permitido.' });
    return contato(req, res);
  }
  if (req.method === 'GET' || req.method === 'HEAD') return estatico(req, res);
  res.writeHead(405); res.end();
}).listen(PORT, () => {
  console.log(`ApSoft rodando na porta ${PORT}`);
  escutarBot();
});
