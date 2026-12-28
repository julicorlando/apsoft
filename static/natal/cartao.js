/* Cartões de Natal e de Ano Novo: abertura, vídeo com o nome, mensagem e mini jogo */
{
const $ = i => document.getElementById(i), corpo = document.body, previa = 'previa' in corpo.dataset;
const TEMA = JSON.parse($('dados-tema').textContent), ANO = TEMA.id === 'ano';
const todos = (s, t) => document.querySelectorAll(s).forEach(e => e.textContent = t);
let nome = document.querySelector('[data-nome]').textContent;
const evento = (dados, url) => {
  if (previa) return Promise.resolve();
  return fetch(url || corpo.dataset.base + 'evento', {method: 'POST', body: new URLSearchParams(dados), keepalive: true}).catch(() => {});
};

/* ---------- vídeo: as falas acompanham o tempo do vídeo ---------- */
const v = $('v'), fala = $('fala');
const falasPadrao = TEMA.falas.map(([a, b, s, fim]) => [a, b, s, () => nome + fim]);
// num vídeo próprio só o nome aparece, no começo; as outras falas são do vídeo da ApSoft
let linhas = 'proprio' in corpo.dataset ? falasPadrao.slice(0, 1) : falasPadrao, atual = -1;
function mostrarFala() {
  const i = linhas.findIndex(l => v.currentTime >= l[0] && v.currentTime < l[1]);
  if (i === atual) return;
  atual = i; fala.classList.toggle('on', i >= 0);
  if (i < 0) return;
  const s = document.createElement('small'), b = document.createElement('b'), txt = linhas[i][3]();
  s.textContent = linhas[i][2]; b.textContent = txt;
  b.style.setProperty('--tam', Math.max(30, Math.min(62, 560 / Math.max(8, Math.min(18, txt.length)))) + 'px');
  fala.replaceChildren(s, b);
}
v.addEventListener('timeupdate', mostrarFala);
const rotulo = () => $('tocar').textContent = v.ended ? 'Ver de novo' : v.paused ? 'Continuar' : 'Pausar';
['play', 'pause', 'ended'].forEach(e => v.addEventListener(e, rotulo));
v.addEventListener('ended', () => { if (scrollY < innerHeight * .4) $('mensagem').scrollIntoView(); });
$('tocar').onclick = () => { if (v.paused) v.play().catch(() => {}); else v.pause(); };
$('som').onclick = () => { v.muted = !v.muted; $('som').textContent = v.muted ? 'Ligar o som' : 'Tirar o som'; };
document.querySelector('.controles a').onclick = e => { e.preventDefault(); v.pause(); $('mensagem').scrollIntoView(); };
$('abrir').onclick = () => {
  v.play().catch(rotulo);
  $('abertura').classList.add('sai');
  evento({tipo: 'abriu'});
  setTimeout(() => { $('abertura').hidden = true; $('cartao').hidden = false; scrollTo(0, 0); }, 600);
};

/* ---------- mini jogo ---------- */
const g = $('g'), x = g.getContext('2d'), W = 400, H = 600, T1 = 30, T2 = 25;
const dpr = Math.min(2, devicePixelRatio || 1); g.width = W * dpr; g.height = H * dpr;
const calmo = matchMedia('(prefers-reduced-motion:reduce)').matches;
const sorte = (a, b) => a + Math.random() * (b - a), CORES = ['#ffd34d', '#ff6b8b', '#6ff0e0', '#ff9a3d', '#ffffff'];
let fase = 'parado', t = 0, pontos = 0, saco = 200, alvo = 200, itens = [], fogos = [], faiscas = [], avisos = [], prox = 0, ult = 0, teclas = {};
const neve = Array.from({length: 50}, () => [sorte(0, W), sorte(0, H), sorte(1, 3), sorte(20, 50)]);
let recorde = 0; try { recorde = +localStorage.getItem(TEMA.id + '-recorde') || 0; } catch {}

// ---- tema Ano Novo: pular as sete ondas ----
const CHAO = 512; let ondas = [], pulo = 0, vy = 0, puladas = 0, lancadas = 0, molhou = 0;
function pular() { if (pulo <= 0) vy = 560; }
function praia(tempo, noite) {
  const q = x.createLinearGradient(0, 0, 0, 400); (noite ? ['#081a40', '#1a4a78', '#f09a7a'] : ['#062640', '#0f5876', '#67b9b4']).forEach((c, i) => q.addColorStop(i / 2, c)); x.fillStyle = q; x.fillRect(0, 0, W, 400);
  x.fillStyle = '#fff'; neve.forEach(([a, b, s], i) => { x.globalAlpha = calmo ? .6 : .35 + .4 * Math.abs(Math.sin(tempo + i)); x.beginPath(); x.arc(a, b * .6, s * .5, 0, 7); x.fill(); }); x.globalAlpha = 1;
  x.fillStyle = noite ? '#26365e' : '#0d4058'; x.beginPath(); x.moveTo(0, 400); x.lineTo(0, 366); x.bezierCurveTo(30, 360, 44, 306, 78, 306); x.bezierCurveTo(112, 306, 112, 366, 170, 376); x.lineTo(190, 400); x.fill(); x.beginPath(); x.moveTo(W, 400); x.lineTo(W, 350); x.bezierCurveTo(360, 348, 340, 374, 300, 380); x.lineTo(270, 400); x.fill();
  x.fillStyle = '#0c5670'; x.fillRect(0, 398, W, 90); x.strokeStyle = 'rgba(210,248,246,.45)'; x.lineWidth = 2; for (let i = 0; i < 12; i++) { const y = 408 + i * 6.5, a = ((i * 97 - (calmo ? 0 : tempo * (14 + i * 3))) % 480 + 480) % 480 - 50; x.beginPath(); x.moveTo(a, y); x.quadraticCurveTo(a + 16, y - 4, a + 32 + i * 2, y); x.stroke(); }
  x.fillStyle = '#e9fbf8'; x.fillRect(0, 484, W, 8); x.fillStyle = '#1b8391'; x.fillRect(0, 490, W, 34); x.fillStyle = '#d8ab7c'; x.fillRect(0, 522, W, 78); x.fillStyle = '#c4946a'; x.fillRect(0, 522, W, 7);
}
function pulador(tempo) {
  const no = pulo > 0, k = no ? 0 : Math.sin(tempo * 11); x.save(); x.translate(104, CHAO + 8 - pulo); x.lineCap = 'round'; x.strokeStyle = '#a56d49'; x.lineWidth = 8;
  x.beginPath(); if (no) { x.moveTo(-6, -34); x.lineTo(-15, -18); x.lineTo(-7, -8); x.moveTo(6, -34); x.lineTo(16, -20); x.lineTo(11, -8); } else { x.moveTo(-6, -34); x.lineTo(-6 - k * 7, 0); x.moveTo(6, -34); x.lineTo(6 + k * 7, 0); } x.stroke();
  x.lineWidth = 7; x.beginPath(); for (const l of [-1, 1]) { x.moveTo(l * 12, -72); x.lineTo(l * 25, no ? -98 : -58 + l * k * 5); } x.stroke();
  x.fillStyle = '#fffdf8'; x.beginPath(); x.moveTo(-14, -80); x.lineTo(14, -80); x.lineTo(16, -50); x.lineTo(16, -26); x.lineTo(-16, -26); x.lineTo(-16, -50); x.fill(); x.fillStyle = '#ffd34d'; x.fillRect(-16, -52, 32, 5);
  x.fillStyle = '#a56d49'; x.beginPath(); x.arc(0, -94, 13, 0, 7); x.fill(); x.fillStyle = '#241715'; x.beginPath(); x.arc(-2, -98, 13, 2.7, 6.6); x.fill(); x.fillStyle = '#241715'; x.beginPath(); x.arc(6, -94, 1.8, 0, 7); x.fill();
  if (molhou > 0) { x.fillStyle = '#9fe8ee'; for (let i = 0; i < 6; i++) { x.beginPath(); x.arc(Math.cos(i * 1.05) * 30, -50 + Math.sin(i * 1.05) * 34 - molhou * 14, 4, 0, 7); x.fill(); } } x.restore();
}
function onda(o) {
  const h = o.h, T = 522 - h; x.save(); x.translate(o.x, 0);
  x.fillStyle = o.ok === false ? '#5fb4bd' : '#1fa3b0'; x.beginPath(); x.moveTo(-72, 526); x.bezierCurveTo(-44, 522, -40, T, -4, T); x.bezierCurveTo(32, T, 34, 522, 72, 526); x.fill();
  x.fillStyle = 'rgba(255,255,255,.22)'; x.beginPath(); x.moveTo(-44, 526); x.bezierCurveTo(-24, 520, -22, T + h * .45, -2, T + h * .45); x.bezierCurveTo(18, T + h * .45, 22, 520, 44, 526); x.fill();
  x.fillStyle = '#f4fffd'; for (const [a, b, r] of [[-24, 11, 7], [-13, 3, 9], [0, 0, 10], [13, 4, 9], [24, 13, 7], [-58, h - 1, 5], [-46, h, 6], [48, h, 6], [60, h, 5]]) { x.beginPath(); x.arc(a, T + b, r, 0, 7); x.fill(); }
  x.restore();
}
function faseOndas(dt, tempo) {
  if (lancadas < 7 && (prox -= dt) <= 0) {
    lancadas++; const v = 165 + lancadas * 17; ondas.push({x: W + 50, v, h: sorte(38, 50) + lancadas * 1.6, n: lancadas}); prox = 3.75;
    itens.push({tipo: 'estrela', x: W + 50 + v * sorte(1.5, 2.1), y: CHAO - sorte(140, 185), v, g: 0});
  }
  vy -= 1250 * dt; pulo += vy * dt; if (pulo <= 0) { pulo = 0; vy = 0; } molhou = Math.max(0, molhou - dt);
  for (const o of ondas) { o.x -= o.v * dt; if (o.ok === undefined && Math.abs(o.x - 104) < 24 && pulo < o.h * .62) { o.ok = false; molhou = .8; aviso(150, 400, 'Molhou!', '#a9f0f5'); } if (o.ok === undefined && o.x < 74) { o.ok = true; puladas++; soma(50, 130, 400); } }
  for (const i of itens) { i.x -= i.v * dt; i.g += dt * 2; if (!i.fim && Math.hypot(i.x - 104, i.y - (CHAO - 60 - pulo)) < 48) { i.fim = true; soma(20, i.x, i.y - 14); explode(i.x, i.y, 10, 100); } }
  ondas = ondas.filter(o => o.x > -60); itens = itens.filter(i => !i.fim && i.x > -30); itens.forEach(item); pulador(tempo); ondas.forEach(onda);
  texto('Ondas puladas: ' + puladas + ' de 7', 200, 66, '700 18px Figtree,sans-serif', '#ffe89a');
}
function fundo(tempo, noite) {
  if (ANO) return praia(tempo, noite);
  const q = x.createLinearGradient(0, 0, 0, H);
  (noite ? ['#180826', '#4a1248', '#b03a68'] : ['#3a0a24', '#8e1c3e', '#f78462']).forEach((c, i) => q.addColorStop(i / 2, c));
  x.fillStyle = q; x.fillRect(0, 0, W, H);
  const pin = (px, py, s) => { x.fillStyle = noite ? '#1d3f45' : '#14574a'; for (let i = 0; i < 3; i++) { const w = (34 - i * 8) * s, y = py - i * 24 * s; x.beginPath(); x.moveTo(px - w, y); x.lineTo(px, y - 46 * s); x.lineTo(px + w, y); x.fill(); } };
  [[30, 1.1], [82, .8], [330, .9], [378, 1.25]].forEach(([a, s]) => pin(a, 545, s));
  x.fillStyle = noite ? '#dcbedc' : '#fff0e8'; x.beginPath(); x.moveTo(0, H); x.lineTo(0, 545); x.quadraticCurveTo(110, 520, 220, 542); x.quadraticCurveTo(320, 560, W, 536); x.lineTo(W, H); x.fill();
  x.fillStyle = '#fff'; for (const [a, b, s, vel] of neve) { x.globalAlpha = .7; x.beginPath(); x.arc(a, calmo ? b : (b + tempo * vel) % H, s, 0, 7); x.fill(); } x.globalAlpha = 1;
}
function estrela(a, b, R, giro) { x.save(); x.translate(a, b); x.rotate(giro); x.beginPath(); for (let i = 0; i < 10; i++) { const an = -Math.PI / 2 + i * Math.PI / 5, q = i % 2 ? R * .45 : R; x.lineTo(Math.cos(an) * q, Math.sin(an) * q); } x.closePath(); x.fillStyle = '#ffd34d'; x.fill(); x.strokeStyle = '#fff3c4'; x.lineWidth = 2; x.stroke(); x.restore(); }
function item(i) {
  if (i.tipo === 'estrela') return estrela(i.x, i.y, 20, i.g);
  x.save(); x.translate(i.x, i.y); x.rotate(Math.sin(i.g) * .25);
  if (i.tipo === 'carvao') { x.fillStyle = '#1b1220'; x.beginPath(); [[-18, 4], [-12, -13], [4, -18], [18, -7], [16, 11], [1, 18], [-13, 14]].forEach(p => x.lineTo(...p)); x.closePath(); x.fill(); x.strokeStyle = '#8d7f96'; x.lineWidth = 2.5; x.stroke(); x.beginPath(); x.moveTo(-8, -6); x.lineTo(2, -2); x.lineTo(10, 6); x.stroke(); }
  else { x.fillStyle = i.cor; x.fillRect(-17, -13, 34, 30); x.fillStyle = i.fita; x.fillRect(-4, -13, 8, 30); x.fillRect(-19, -16, 38, 7); x.strokeStyle = i.fita; x.lineWidth = 4; for (const s of [-1, 1]) { x.beginPath(); x.ellipse(s * 8, -22, 8, 5, s * -.5, 0, 7); x.stroke(); } }
  x.restore();
}
function desenhaSaco() {
  x.save(); x.translate(saco, 520); x.fillStyle = '#c81e45'; x.beginPath(); x.moveTo(-32, -28); x.bezierCurveTo(-62, 8, -54, 50, -28, 52); x.lineTo(28, 52); x.bezierCurveTo(54, 50, 62, 8, 32, -28); x.fill();
  x.fillStyle = 'rgba(80,0,30,.28)'; x.beginPath(); x.moveTo(12, -26); x.bezierCurveTo(48, 8, 40, 48, 14, 52); x.lineTo(28, 52); x.bezierCurveTo(54, 50, 62, 8, 32, -28); x.fill();
  x.fillStyle = '#5a0b26'; x.beginPath(); x.ellipse(0, -30, 36, 9, 0, 0, 7); x.fill(); x.strokeStyle = '#fff3ea'; x.lineWidth = 9; x.stroke(); x.strokeStyle = '#ffd34d'; x.lineWidth = 5; x.beginPath(); x.moveTo(-37, -14); x.quadraticCurveTo(0, 0, 37, -14); x.stroke(); x.restore();
}
function explode(a, b, n, forca) { const c = CORES[Math.floor(sorte(0, 5))], d = CORES[Math.floor(sorte(0, 5))]; for (let i = 0; i < n; i++) { const an = i / n * 6.283, f = forca * (i % 2 ? 1 : .6); faiscas.push({x: a, y: b, vx: Math.cos(an) * f, vy: Math.sin(an) * f, v: 1, c: i % 2 ? c : d}); } }
const aviso = (a, b, s, c) => avisos.push({x: a, y: b, s, c, v: 1});
function soma(n, a, b) { pontos = Math.max(0, pontos + n); aviso(a, b, (n > 0 ? '+' : '−') + Math.abs(n), n > 0 ? '#ffe89a' : '#ff8d9d'); }
function estoura(q) { q.fim = true; const alto = q.y < 210; soma(alto ? 30 : q.y < 360 ? 20 : 10, q.x, q.y - 18); explode(q.x, q.y, 34, alto ? 210 : 150); }

function texto(s, a, b, tam, cor, al = 'center') { x.font = tam; x.textAlign = al; x.lineWidth = 5; x.strokeStyle = 'rgba(45,5,28,.75)'; x.lineJoin = 'round'; x.strokeText(s, a, b); x.fillStyle = cor; x.fillText(s, a, b); }
function quadro(agora) {
  const dt = Math.min(.05, (agora - ult) / 1000 || 0); ult = agora;
  if (fase !== 'parado') t += dt;
  x.setTransform(dpr, 0, 0, dpr, 0, 0);
  const noite = fase === 'virada' || fase === 'ano';
  fundo(agora / 1000, noite);
  if (fase === 'natal' && ANO) {
    faseOndas(dt, agora / 1000);
    if (t >= T1) { fase = 'virada'; t = 0; itens = []; ondas = []; }
  } else if (fase === 'natal') {
    if (teclas.ArrowLeft) alvo -= 420 * dt; if (teclas.ArrowRight) alvo += 420 * dt;
    alvo = Math.max(42, Math.min(W - 42, alvo)); saco += (alvo - saco) * Math.min(1, dt * 18);
    if ((prox -= dt) <= 0) { prox = sorte(.38, .7) - t * .007; const r = Math.random(), k = Math.floor(sorte(0, 4));
      itens.push({tipo: r < .24 ? 'carvao' : r < .4 ? 'estrela' : 'presente', x: sorte(30, W - 30), y: -30, v: sorte(140, 200) + t * 5, g: sorte(0, 6), cor: ['#f0b429', '#1c8a86', '#f7e6d2', '#e8436a'][k], fita: ['#a3123a', '#ffd34d', '#c81e45', '#fff0dc'][k]}); }
    for (const i of itens) { i.y += i.v * dt; i.g += dt * 3;
      if (!i.fim && i.y > 470 && i.y < 515 && Math.abs(i.x - saco) < 50) { i.fim = true; soma(i.tipo === 'carvao' ? -15 : i.tipo === 'estrela' ? 20 : 10, i.x, 450); if (i.tipo !== 'carvao') explode(i.x, 488, 8, 90); } }
    itens = itens.filter(i => !i.fim && i.y < H + 30); itens.forEach(item); desenhaSaco();
    if (t >= T1) { fase = 'virada'; t = 0; itens = []; }
  } else if (fase === 'virada') {
    texto('Meia-noite!', 200, 250, '46px "Yeseva One",Georgia,serif', '#ffd34d'); texto('Agora toque nos foguetes', 200, 296, '700 19px Figtree,sans-serif', '#fff3ea');
    if (t >= 2.4) { fase = 'ano'; t = 0; prox = 0; }
  } else if (fase === 'ano') {
    x.setLineDash([6, 8]); x.strokeStyle = 'rgba(255,211,77,.6)'; x.lineWidth = 2; x.beginPath(); x.moveTo(0, 210); x.lineTo(W, 210); x.stroke(); x.setLineDash([]);
    texto('acima da linha: +30', W - 12, 202, '600 14px Figtree,sans-serif', '#ffe89a', 'right');
    if ((prox -= dt) <= 0 && t < T2 - 1.6) { prox = sorte(.45, .85) - t * .012; fogos.push({x: sorte(40, W - 40), y: 560, v: sorte(230, 310) + t * 5, c: CORES[Math.floor(sorte(0, 4))]}); }
    for (const q of fogos) { q.y -= q.v * dt; if (Math.random() < .6) faiscas.push({x: q.x, y: q.y + 24, vx: sorte(-14, 14), vy: 60, v: .5, c: '#ffcf7a'});
      x.fillStyle = q.c; x.fillRect(q.x - 8, q.y - 12, 16, 32); x.fillStyle = '#c81e45'; x.beginPath(); x.moveTo(q.x - 13, q.y - 11); x.lineTo(q.x, q.y - 32); x.lineTo(q.x + 13, q.y - 11); x.fill(); x.fillStyle = '#7a0f35'; x.fillRect(q.x - 8, q.y + 2, 16, 5); }
    fogos = fogos.filter(q => !q.fim && q.y > -40);
    if (t >= T2) fim();
  }
  for (const p of faiscas) { p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 90 * dt; p.vx *= 1 - dt; p.v -= dt * 1.1; if (p.v > 0) { x.globalAlpha = Math.min(1, p.v * 1.4); x.strokeStyle = p.c; x.lineWidth = 3; x.lineCap = 'round'; x.beginPath(); x.moveTo(p.x, p.y); x.lineTo(p.x - p.vx * .05, p.y - p.vy * .05); x.stroke(); } }
  x.globalAlpha = 1; faiscas = faiscas.filter(p => p.v > 0);
  for (const a of avisos) { a.y -= 45 * dt; a.v -= dt * 1.2; x.globalAlpha = Math.max(0, a.v); texto(a.s, a.x, a.y, '700 24px Figtree,sans-serif', a.c); } x.globalAlpha = 1; avisos = avisos.filter(a => a.v > 0);
  if (fase !== 'parado') { texto(pontos + ' pontos', 14, 32, '700 20px Figtree,sans-serif', '#fff', 'left'); if (fase !== 'virada') texto(Math.max(0, Math.ceil((fase === 'natal' ? T1 : T2) - t)) + ' s', W - 14, 32, '700 20px Figtree,sans-serif', '#fff', 'right'); }
  if (fase !== 'parado' || faiscas.length) requestAnimationFrame(quadro);
}
function comecar() {
  v.pause(); fase = 'natal'; t = pontos = 0; prox = ANO ? .5 : .3; ondas = []; pulo = vy = puladas = lancadas = molhou = 0; saco = alvo = 200; itens = []; fogos = []; faiscas = []; avisos = []; teclas = {};
  $('painel-jogo').hidden = true; corpo.classList.add('jogando'); g.scrollIntoView({block: 'center'}); g.focus({preventScroll: true});
  $('entrar').hidden = true; evento({tipo: 'comecou'});
  ult = performance.now(); requestAnimationFrame(quadro);
}
function fim() {
  fase = 'parado'; corpo.classList.remove('jogando'); fogos = []; for (let i = 0; i < 4; i++) explode(sorte(60, 340), sorte(100, 330), 30, 170);
  const novo = pontos > recorde; if (novo) { recorde = pontos; try { localStorage.setItem(TEMA.id + '-recorde', recorde); } catch {} }
  const salvo = evento({tipo: 'jogou', pontos});
  setTimeout(async () => {
    await salvo;
    $('jt').textContent = pontos + ' pontos!'; $('regras').hidden = true; $('jr').hidden = false;
    $('jr').textContent = (novo ? 'É o seu novo recorde.' : 'Seu recorde é ' + recorde + '.') + '\nFeliz 2027, ' + nome + '!';
    $('jogar').textContent = 'Jogar de novo'; $('desafiar').hidden = previa;
    $('desafiar').href = 'https://wa.me/?text=' + encodeURIComponent(TEMA.desafio.replace('{pontos}', pontos));
    $('painel-jogo').hidden = false;
    if (ranking.some(r => r.eu)) lerRanking(); else if (pontos > 0) { $('entrar').hidden = false; if (!$('apelido').value) $('apelido').value = nome.split(' ')[0].slice(0, 20); }
  }, 1300);
}
$('jogar').onclick = comecar;
const pos = e => { const r = g.getBoundingClientRect(); return [(e.clientX - r.left) / r.width * W, (e.clientY - r.top) / r.height * H]; };
g.addEventListener('pointerdown', e => {
  const [a, b] = pos(e);
  if (fase === 'natal' && ANO) pular();
  else if (fase === 'natal') { alvo = a; try { g.setPointerCapture(e.pointerId); } catch {} }
  if (fase === 'ano') { let m = null, d = 52; for (const q of fogos) { const k = Math.hypot(q.x - a, q.y - b); if (!q.fim && k < d) { d = k; m = q; } } if (m) estoura(m); }
});
g.addEventListener('pointermove', e => { if (fase === 'natal') alvo = pos(e)[0]; });
g.addEventListener('keydown', e => {
  if (fase === 'parado') return;
  if (['ArrowLeft', 'ArrowRight', ' '].includes(e.key)) e.preventDefault();
  teclas[e.key] = true;
  if (ANO && fase === 'natal' && (e.key === ' ' || e.key === 'ArrowUp')) { e.preventDefault(); pular(); }
  if (e.key === ' ' && fase === 'ano' && !e.repeat) { const q = fogos.filter(f => !f.fim).sort((a, b) => a.y - b.y)[0]; if (q) estoura(q); }
});
addEventListener('keyup', e => teclas[e.key] = false);
addEventListener('blur', () => teclas = {});
x.setTransform(dpr, 0, 0, dpr, 0, 0); fundo(0, false); if (ANO) { onda({x: 230, h: 48}); pulo = 74; pulador(0); pulo = 0; } else desenhaSaco();

$('desafiar').addEventListener('click', () => evento({tipo: 'compartilhou', canal: 'pontuacao'}));

/* ---------- ranking: só nome e pontos, entra quem quiser ---------- */
let ranking = previa ? [{nome: 'Duda', pontos: 640}, {nome: 'Seu Antônio', pontos: 590}, {nome: 'Lívia', pontos: 455}, {nome: 'Rafa', pontos: 380}] : JSON.parse($('dados-ranking').textContent);
function verRanking() {
  $('lista').replaceChildren(...(ranking.length ? ranking.map((r, i) => {
    const li = document.createElement('li'); li.className = r.eu ? 'eu' : '';
    li.append(...[['i', i + 1 + 'º'], ['span', r.nome], ['b', r.pontos]].map(([t, s]) => { const e = document.createElement(t); e.textContent = s; e.style.fontStyle = 'normal'; return e; })); return li;
  }) : [Object.assign(document.createElement('li'), {className: 'vazio', textContent: 'Ninguém entrou ainda. O primeiro lugar pode ser seu.'})]));
  $('sair').hidden = !ranking.some(r => r.eu);
}
async function lerRanking(dados) {
  if (previa) {
    const meu = ranking.find(r => r.eu), n = dados ? dados.nome : meu?.nome; ranking = ranking.filter(r => !r.eu);
    if (n) ranking.push({nome: n, pontos: Math.max(recorde, pontos), eu: true});
    ranking.sort((a, b) => b.pontos - a.pontos); return verRanking();
  }
  const r = await fetch(corpo.dataset.base + 'ranking', dados ? {method: 'POST', body: new URLSearchParams(dados)} : {}), j = await r.json();
  if (!r.ok) throw new Error(j.erro); ranking = j.ranking; verRanking();
}
$('entrar').onsubmit = async e => {
  e.preventDefault(); const p = $('entrar').querySelector('p');
  try { await lerRanking({nome: $('apelido').value.trim()}); $('entrar').hidden = true; $('ranking').scrollIntoView({block: 'center'}); if (!ranking.some(r => r.eu)) $('sair').hidden = false; }
  catch (err) { p.textContent = err instanceof SyntaxError || err instanceof TypeError ? 'Sem conexão agora. Tente de novo.' : err.message; }
};
$('sair').onclick = () => lerRanking(previa ? {nome: ''} : {sair: 1}).then(() => { $('sair').hidden = true; }).catch(() => {});
verRanking();

/* ---------- quem recebeu também envia ---------- */
let novo = null;
$('novo').onsubmit = async e => {
  e.preventDefault(); const d = new FormData(e.target), para = d.get('nome').trim();
  $('n-aviso').textContent = '';
  if (previa) { $('n-aviso').textContent = 'Prévia: no site, o WhatsApp abre com os contatos para enviar o cartão de ' + para + '.'; return; }
  $('n-criar').disabled = true;
  try {
    const r = await fetch(corpo.dataset.base + 'enviar', {method: 'POST', body: new URLSearchParams(d)}), j = await r.json();
    if (!r.ok) throw new Error(j.erro);
    novo = j; $('p-ver').href = j.link; $('novo').hidden = true; $('pronto').hidden = false;
    $('p-zap').href = 'https://wa.me/?text=' + encodeURIComponent(TEMA.convite.replace('{nome}', () => para) + '\n' + j.link);
    evento({tipo: 'compartilhou', canal: 'whatsapp'}, j.evento); location.href = $('p-zap').href;
  } catch (err) { $('n-aviso').textContent = err instanceof SyntaxError || err instanceof TypeError ? 'Sem conexão agora. Tente de novo.' : err.message; }
  $('n-criar').disabled = false;
};
$('p-copiar').onclick = async () => {
  try { await navigator.clipboard.writeText(novo.link); $('p-copiar').textContent = 'Link copiado'; evento({tipo: 'compartilhou', canal: 'copiou'}, novo.evento); }
  catch { prompt('Copie o link:', novo.link); }
};
$('p-outro').onclick = () => { $('pronto').hidden = true; $('novo').hidden = false; $('n-nome').value = ''; $('p-copiar').textContent = 'Copiar o link'; $('n-nome').focus(); };

/* ---------- prévia dentro do painel: recebe o texto enquanto é digitado ---------- */
if (previa) {
  addEventListener('message', e => {
    if (e.source !== parent || !e.data || e.data.tipo !== 'cartao') return;
    const d = e.data; nome = d.nome; atual = -2; todos('[data-nome]', d.nome); todos('[data-de]', d.de); todos('[data-mensagem]', d.mensagem);
    linhas = d.proprio ? falasPadrao.slice(0, 1) : falasPadrao;
    if (d.video && d.video !== v.getAttribute('src')) v.src = d.video;
    mostrarFala();
  });
  parent.postMessage({tipo: 'cartao-pronto'}, '*');
}
}
