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

const TIPOS = {
  '.html': 'text/html; charset=utf-8', '.svg': 'image/svg+xml',
  '.css': 'text/css', '.js': 'text/javascript', '.png': 'image/png',
  '.jpg': 'image/jpeg', '.ico': 'image/x-icon', '.webp': 'image/webp'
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
    const r = await fetch(`https://api.telegram.org/bot${TOKEN}/sendMessage`, {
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

function estatico(req, res) {
  let url = decodeURIComponent(req.url.split('?')[0]);
  if (url === '/') url = '/index.html';
  const arq = path.normalize(path.join(PUBLIC, url));
  if (!arq.startsWith(PUBLIC)) { res.writeHead(403); return res.end(); }
  fs.readFile(arq, (err, buf) => {
    if (err) { res.writeHead(404, { 'Content-Type': 'text/plain' }); return res.end('Não encontrado'); }
    res.writeHead(200, { 'Content-Type': TIPOS[path.extname(arq)] || 'application/octet-stream' });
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
}).listen(PORT, () => console.log(`ApSoft rodando na porta ${PORT}`));
