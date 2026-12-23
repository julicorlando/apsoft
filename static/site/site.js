  // ano
  const anoEl = document.getElementById('ano'); if (anoEl) anoEl.textContent = new Date().getFullYear();

  // header + menu
  const hd = document.querySelector('header');
  addEventListener('scroll', () => hd.classList.toggle('scrolled', scrollY > 10));
  const menu = document.getElementById('menu');
  document.getElementById('burger').onclick = () => menu.classList.toggle('open');
  menu.querySelectorAll('a').forEach(a => a.onclick = () => menu.classList.remove('open'));

  // animação de entrada
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add('on'); io.unobserve(e.target); }
  }), { threshold: .12 });
  document.querySelectorAll('.reveal').forEach(el => io.observe(el));

  // máscara WhatsApp
  const wa = document.getElementById('whatsapp');
  if (wa) wa.addEventListener('input', () => {
    let d = wa.value.replace(/\D/g, '').slice(0, 11);
    if (d.length > 6) wa.value = `(${d.slice(0,2)}) ${d.slice(2, d.length-4)}-${d.slice(-4)}`;
    else if (d.length > 2) wa.value = `(${d.slice(0,2)}) ${d.slice(2)}`;
    else wa.value = d;
  });

  // envio — vai para o backend (/api/contato), que repassa ao Telegram.
  // O token do bot e o seu chat_id NUNCA ficam aqui no navegador.
  const form = document.getElementById('form');
  const msg = document.getElementById('msg');
  const btn = document.getElementById('enviar');
  const show = (t, ok) => { msg.textContent = t; msg.className = 'msg ' + (ok ? 'ok' : 'err'); };

  if (form) form.addEventListener('submit', async e => {
    e.preventDefault();
    if (!form.checkValidity()) {
      show('Preencha os campos obrigatórios (*) e aceite o termo.', false);
      form.reportValidity();
      return;
    }
    btn.disabled = true; btn.textContent = 'Enviando…';
    const dados = Object.fromEntries(new FormData(form));
    try {
      const r = await fetch('/api/contato', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': (document.cookie.match(/csrftoken=([^;]+)/)||[])[1] || '' },
        body: JSON.stringify(dados)
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(j.erro || 'Falha no envio');
      show('Mensagem enviada! Em breve entraremos em contato. 🚀', true);
      form.reset();
    } catch (err) {
      show(err.message === 'Failed to fetch'
        ? 'Não foi possível conectar. Tente novamente em instantes.'
        : err.message, false);
    } finally {
      btn.disabled = false; btn.textContent = 'Enviar mensagem →';
    }
  });
