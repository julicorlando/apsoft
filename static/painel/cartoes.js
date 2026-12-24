/* Envio de cartões pelo painel */
{
const $ = i => document.getElementById(i), ct = $('ct'), DEMO = 'demo' in ct.dataset;
const MODELOS = {
  amigo: '{nome}, que o seu Natal seja leve, com abraço apertado e gente querida por perto.\n\nE que 2027 chegue com saúde, bons motivos para comemorar e tempo para a gente se encontrar mais.',
  familia: '{nome}, ter você na minha vida já é presente o ano inteiro.\n\nQue a nossa mesa esteja sempre cheia, de comida e de gente. Feliz Natal e um 2027 de muita saúde para todos nós.',
  cliente: '{nome}, obrigado pela confiança em 2026.\n\nDesejo a você e à sua equipe um Natal de descanso e alegria, e um 2027 de portas abertas e bons projetos. Conte com a gente.',
};
const CONVITE = '🎄 {nome}, preparei um cartão de Natal para você! Tem um vídeo, uma mensagem e um jogo. Abra aqui:';
const campos = {msg: $('ct-msg'), de: $('ct-de'), convite: $('ct-convite')}, CHAVE = 'apsoft-cartao', FILA = 'apsoft-cartao-fila';
campos.msg.value = MODELOS.amigo; campos.convite.value = CONVITE;
try { const s = JSON.parse(localStorage.getItem(CHAVE)) || {}; for (const k in campos) if (s[k]) campos[k].value = s[k]; } catch {}
let fila = []; try { fila = JSON.parse(sessionStorage.getItem(FILA)) || []; } catch {}
let atual = fila.findIndex(p => !p.foi);

const comNome = (t, n) => t.replaceAll('{nome}', n);
const aviso = t => $('ct-aviso').textContent = t;
const csrf = () => ct.querySelector('[name=csrfmiddlewaretoken]')?.value || '';

function previa() {
  const n = $('ct-nome').value.trim() || 'Maria', o = $('ct-video').selectedOptions[0];
  $('ct-frame').contentWindow?.postMessage({tipo: 'cartao', nome: n, de: campos.de.value.trim() || 'ApSoft', mensagem: comNome(campos.msg.value, n), video: o.dataset.url, proprio: !!o.value}, '*');
}
function salvar() { try { localStorage.setItem(CHAVE, JSON.stringify(Object.fromEntries(Object.entries(campos).map(([k, e]) => [k, e.value])))); } catch {} }
$('ct-form').addEventListener('input', () => { salvar(); previa(); });
$('ct-video').addEventListener('change', previa);
addEventListener('message', e => { if (e.source === $('ct-frame').contentWindow && e.data?.tipo === 'cartao-pronto') previa(); });
$('ct-frame').addEventListener('load', previa);
ct.querySelectorAll('[data-m]').forEach(b => b.onclick = () => { campos.msg.value = MODELOS[b.dataset.m]; salvar(); previa(); });

/* contatos: o seletor da agenda existe no Chrome do Android */
function numero(t) {
  let d = (t || '').replace(/\D/g, '').replace(/^0+/, '');
  if (d.length === 10 || d.length === 11) d = '55' + d;
  return d.length >= 12 ? d : '';
}
function verFila() {
  try { sessionStorage.setItem(FILA, JSON.stringify(fila)); } catch {}
  $('ct-fila').hidden = !fila.length;
  $('ct-fila').replaceChildren(...fila.map((p, i) => {
    const li = document.createElement('li'), b = document.createElement('button'), s = document.createElement('span');
    li.className = (i === atual ? 'atual ' : '') + (p.foi ? 'foi' : ''); b.type = 'button'; b.textContent = p.nome;
    s.textContent = p.foi ? 'aberto no WhatsApp' : i === atual ? 'próximo' : ''; b.onclick = () => { atual = i; usar(); }; li.append(b, s); return li;
  }));
}
function usar() { if (fila[atual]) $('ct-nome').value = fila[atual].nome.split(' ')[0]; verFila(); previa(); }
if (DEMO || (navigator.contacts && window.ContactsManager)) {
  $('ct-agenda').hidden = false;
  $('ct-dica').textContent = 'Escolha várias pessoas de uma vez e envie uma a uma. Sem usar a agenda, digite o nome e o WhatsApp mostra os seus contatos.';
}
$('ct-agenda').onclick = async () => {
  try {
    const lista = DEMO ? [{name: ['Ana (exemplo)'], tel: ['81900000001']}, {name: ['Carlos (exemplo)'], tel: ['81900000002']}, {name: ['Beatriz (exemplo)'], tel: ['81900000003']}]
      : await navigator.contacts.select(['name', 'tel'], {multiple: true});
    if (!lista.length) return;
    fila = lista.map(p => ({nome: (p.name?.[0] || 'Sem nome').slice(0, 60), tel: numero(p.tel?.[0]), foi: false})); atual = 0; usar();
  } catch { aviso('Não consegui abrir a agenda. Digite o nome e escolha a pessoa no WhatsApp.'); }
};
$('ct-nome').addEventListener('input', () => { if (atual >= 0) { atual = -1; verFila(); } });

async function pedir(url, dados) {
  const r = await fetch(url, {method: 'POST', body: dados, headers: {'X-CSRFToken': csrf()}});
  const j = await r.json().catch(() => ({erro: 'Sua sessão pode ter expirado. Atualize a página e entre de novo.'}));
  if (!r.ok || j.erro) throw new Error(j.erro || 'Não deu certo. Tente de novo.');
  return j;
}
$('ct-form').addEventListener('submit', async e => {
  e.preventDefault();
  const n = $('ct-nome').value.trim(), b = $('ct-enviar'), pessoa = fila[atual];
  if (!n) return $('ct-nome').focus();
  b.disabled = true; aviso('');
  try {
    if (DEMO) aviso(`Prévia: nada foi enviado. No painel, o WhatsApp abriria ${pessoa ? 'na conversa com ' + pessoa.nome : 'com a sua lista de contatos'} e esta mensagem: “${comNome(campos.convite.value, n)} (link do cartão)”`);
    else {
      const d = new URLSearchParams({nome: n, remetente: campos.de.value.trim(), mensagem: campos.msg.value, video: $('ct-video').value});
      const {link} = await pedir(ct.dataset.criar, d);
      const zap = 'https://wa.me/' + (pessoa?.tel || '') + '?text=' + encodeURIComponent(comNome(campos.convite.value, n) + '\n' + link);
      setTimeout(() => { location.href = zap; }, 0);
      aviso('Cartão criado. Se o WhatsApp não abriu, copie o link: ' + link);
    }
    if (pessoa) { pessoa.foi = true; const p = fila.findIndex(q => !q.foi); atual = p; if (p >= 0) usar(); else verFila(); }
    else { $('ct-nome').value = ''; }
  } catch (err) { aviso(err.message); }
  b.disabled = false;
});

/* vídeo próprio */
$('ct-arquivo').onchange = () => {
  const a = $('ct-arquivo').files[0]; if (!a) return;
  if (a.size > 80 * 1024 * 1024) { aviso('O vídeo precisa ter até 80 MB.'); return; }
  const titulo = a.name.replace(/\.\w+$/, '').slice(0, 80) || 'Meu vídeo';
  const incluir = (id, url) => { const o = new Option(titulo, id, true, true); o.dataset.url = url; $('ct-video').add(o); $('ct-arquivo').value = ''; previa(); };
  if (DEMO) return incluir('demo', URL.createObjectURL(a));
  const d = new FormData(), x = new XMLHttpRequest(); d.append('titulo', titulo); d.append('arquivo', a);
  const fim = t => { $('ct-prog').hidden = true; $('ct-enviar').disabled = false; aviso(t); };
  $('ct-prog').hidden = false; $('ct-prog').value = 0; $('ct-enviar').disabled = true; aviso('Enviando o vídeo…');
  x.upload.onprogress = e => $('ct-prog').value = e.loaded / e.total * 100;
  x.onload = () => { let j = {}; try { j = JSON.parse(x.responseText); } catch {} if (x.status === 200 && j.id) { incluir(j.id, j.url); fim('Vídeo pronto. Confira na prévia.'); } else fim(j.erro || 'Não consegui salvar o vídeo. Tente um MP4 menor.'); };
  x.onerror = () => fim('A conexão caiu durante o envio do vídeo. Tente de novo.');
  x.open('POST', ct.dataset.subir); x.setRequestHeader('X-CSRFToken', csrf()); x.send(d);
};
verFila(); if (atual >= 0) usar();
}
