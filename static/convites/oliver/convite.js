(()=>{
const $=s=>document.querySelector(s),raiz=document.documentElement,calmo=matchMedia('(prefers-reduced-motion:reduce)').matches;
const caixa=$('#confirmar'),CHAVE='convite-'+caixa.dataset.convite;
const guarda=(v)=>{try{return v===undefined?localStorage.getItem(CHAVE)||'':localStorage.setItem(CHAVE,v)}catch(e){return ''}};
// no mesmo celular, outro nome é outra resposta; o mesmo nome (ou “Mudar minha resposta”) atualiza a anterior
let [chave,quem='']=guarda().split('|'),editando=false;
const igual=n=>n.toLowerCase()===quem.toLowerCase();

/* abertura e aparição ao rolar */
const obs=new IntersectionObserver(l=>l.forEach(e=>{if(e.isIntersecting){e.target.classList.add('on');obs.unobserve(e.target)}}),{threshold:.12});
$('#abertura').onclick=()=>{raiz.classList.remove('fechado');document.querySelectorAll('.surge').forEach(e=>obs.observe(e))};

/* contagem */
const alvo=new Date('2027-01-23T14:00:00-03:00');let rel;
function conta(){
  let s=Math.floor((alvo-Date.now())/1000);
  if(s<=0){$('#t-cont').textContent=s>-6*3600?'É hoje! Esperamos você.':'Obrigado por celebrar com a gente!';$('#cont').hidden=true;clearInterval(rel);return}
  const v={d:Math.floor(s/86400),h:Math.floor(s/3600)%24,m:Math.floor(s/60)%60,s:s%60};
  for(const k in v)$(`[data-u=${k}]`).textContent=v[k];
}
rel=setInterval(conta,1000);conta();

/* formulário */
const form=$('#form'),qtd={adultos:1,criancas:0};
document.querySelectorAll('.passo').forEach(p=>{
  const [a,b]=p.querySelectorAll('button'),o=p.querySelector('output'),n=p.dataset.n,min=+p.dataset.min;
  const m=()=>{o.textContent=qtd[n];a.disabled=qtd[n]<=min;b.disabled=qtd[n]>=10};
  a.onclick=()=>{qtd[n]--;m()};b.onclick=()=>{qtd[n]++;m()};m();
});
form.addEventListener('change',()=>{$('#c-qtd').hidden=form.vai.value!=='sim'});
$('#fone').oninput=e=>{const d=e.target.value.replace(/\D/g,'').slice(0,11);
  e.target.value=d.length<3?d:`(${d.slice(0,2)}) `+(d.length<7?d.slice(2):d.length<11?d.slice(2,6)+'-'+d.slice(6):d.slice(2,7)+'-'+d.slice(7))};
const erro=v=>{$('#e-nome').hidden=!v;$('#c-nome').classList.toggle('erro',v);$('#nome').setAttribute('aria-invalid',v)};
$('#nome').oninput=()=>erro(false);
const pl=(n,s,p)=>n+' '+(n===1?s:p);
form.onsubmit=async e=>{
  e.preventDefault();
  const nome=$('#nome').value.trim();if(!nome){erro(true);$('#nome').focus();return}
  const vai=form.vai.value==='sim',dados={nome,vai:vai?'true':'false',adultos:vai?qtd.adultos:0,criancas:vai?qtd.criancas:0,fone:$('#fone').value,recado:$('#recado').value.trim(),fralda:caixa.dataset.fralda,site:form.site.value,chave:editando||igual(nome)?chave:''};
  const bt=form.querySelector('.btn'),falha=t=>{$('#falha').textContent=t;$('#falha').hidden=!t};
  bt.disabled=true;bt.textContent='Enviando…';falha('');
  let r,resp={};
  try{r=await fetch(caixa.dataset.envio,{method:'POST',body:new URLSearchParams(dados)});resp=await r.json()}catch(e){}
  bt.disabled=false;bt.textContent='Confirmar presença';
  if(!r||!r.ok||!resp.chave){falha(resp.erro||'Não foi possível confirmar agora. Tente de novo ou fale com os papais.');return}
  chave=resp.chave;quem=nome;editando=false;guarda(chave+'|'+nome);
  const p=nome.split(/\s+/)[0];
  $('#ok-t').textContent=vai?`Presença confirmada, ${p}!`:`Obrigado por avisar, ${p}!`;
  $('#ok-p').textContent=vai?'Oliver e a família esperam você no sábado, 23 de janeiro, às 14h.':'Vamos sentir sua falta. Fica o nosso carinho.';
  $('#ok-r').hidden=!vai;$('#ok-r').textContent=pl(dados.adultos,'adulto','adultos')+(dados.criancas?' e '+pl(dados.criancas,'criança','crianças'):'');
  form.hidden=true;$('#ok').hidden=false;$('#ok').focus({preventScroll:true});
  $('#confirmar').scrollIntoView({block:'center',behavior:calmo?'auto':'smooth'});
  if(vai&&!calmo)for(let i=0;i<9;i++){const b=new Image;b.src=$('.balao').src;b.alt='';b.className='festa';b.style.cssText=`left:${4+i*10.5}%;width:${46+Math.random()*44}px;--t:${3.6+Math.random()*2.6}s;--dx:${Math.random()*80-40}px;animation-delay:${Math.random()*1.1}s`;b.onanimationend=()=>b.remove();document.body.append(b)}
};
$('#mudar').onclick=()=>{editando=true;$('#ok').hidden=true;form.hidden=false;$('#nome').focus()};

/* música: Cantiga de Ninar de Brahms (domínio público), caixinha de música gerada na hora; só toca se pedirem */
const N={D4:62,E4:64,F4:65,G4:67,A4:69,B4:71,C5:72,C4:60};
const mel='E4 .5 E4 .5 G4 2 E4 .5 E4 .5 G4 2 E4 .5 G4 .5 C5 1 B4 1.5 A4 .5 A4 1 G4 1 D4 .5 E4 .5 F4 1 D4 1 D4 .5 E4 .5 F4 2 D4 .5 F4 .5 B4 .5 A4 .5 G4 1 B4 1 C5 2 C4 .5 C4 .5 C5 2 A4 .5 F4 .5 G4 2 E4 .5 C4 .5 F4 1 G4 1 A4 1 G4 2 C4 .5 C4 .5 C5 2 A4 .5 F4 .5 G4 2 E4 .5 C4 .5 F4 1 E4 1 D4 1 C4 3'.split(' ');
const bx=[48,48,48,48,43,43,43,48,53,48,53,48,53,48,43,48];
let ac,ger,tm;
function sino(m,t,v){const h=440*2**((m-69)/12);[[1,1],[3,.18],[6.2,.05]].forEach(([k,a])=>{const o=ac.createOscillator(),g=ac.createGain();o.frequency.value=h*k;g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(v*a,t+.006);g.gain.exponentialRampToValueAtTime(.0001,t+1.9/Math.sqrt(k));o.connect(g).connect(ger);o.start(t);o.stop(t+2)})}
function toca(){let t=ac.currentTime+.1;const b=.68,i0=t;for(let i=0;i<mel.length;i+=2){sino(N[mel[i]]+12,t,.16);t+=mel[i+1]*b}
  bx.forEach((n,c)=>{const x=i0+(1+c*3)*b;if(x<t-b){sino(n+12,x,.07);sino(n+19,x+b,.045);sino(n+24,x+2*b,.045)}});tm=setTimeout(toca,(t-ac.currentTime+1)*1000)}
const som=$('#som');
addEventListener('scroll',()=>som.classList.toggle('min',scrollY>60),{passive:true});
som.onclick=()=>{const on=som.getAttribute('aria-pressed')!=='true';som.setAttribute('aria-pressed',on);som.lastElementChild.textContent=on?'Parar música':'Tocar música';
  if(on){ac=new(window.AudioContext||webkitAudioContext);ger=ac.createGain();ger.gain.value=.8;ger.connect(ac.destination);toca()}else{clearTimeout(tm);ac.close()}};
})();
