"""Vídeo de Ano Novo: cidade à noite e queima de fogos simulada por partículas (luz aditiva, fumaça e reflexo na água).
Uso: python ferramentas/ano-novo-video/gerar.py [folha.jpg | --som trilha.(wav|mp3|m4a)]
Precisa de numpy, opencv, pillow, fonttools, brotli, gcc e ffmpeg."""
import ctypes, io, pathlib, subprocess, sys, tempfile
import cv2, numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
AQUI = pathlib.Path(__file__).parent; SAIDA = AQUI.parents[1] / "static/ano-novo"
W, H, HZ, FPS, DUR, MN = 720, 1280, 905, 30, 24, 9.0
BAT = 1.04  # segundos por tempo da música: contagem e fogos seguem a batida
tmp = pathlib.Path(tempfile.mkdtemp())
(tmp/"s.c").write_text('''#include <math.h>
void splat(float*b,int W,int H,int n,const float*a,const float*c){for(int i=0;i<n;i++){float x0=a[4*i],y0=a[4*i+1],dx=a[4*i+2]-x0,dy=a[4*i+3]-y0;int s=(int)(sqrtf(dx*dx+dy*dy)*1.3f)+1;
for(int k=0;k<s;k++){float x=x0+dx*(k+.5f)/s,y=y0+dy*(k+.5f)/s;int X=(int)floorf(x),Y=(int)floorf(y);if(X<0||Y<0||X>=W-1||Y>=H-1)continue;float u=x-X,v=y-Y,w[4]={(1-u)*(1-v),u*(1-v),(1-u)*v,u*v};float*p=b+3*(Y*W+X);
for(int j=0;j<3;j++){float q=c[3*i+j]/sqrtf(s);p[j]+=q*w[0];p[3+j]+=q*w[1];p[3*W+j]+=q*w[2];p[3*W+3+j]+=q*w[3];}}}}''')
subprocess.run(["gcc","-O3","-march=native","-ffast-math","-shared","-fPIC",tmp/"s.c","-o",tmp/"s.so","-lm"], check=True)
_c = ctypes.CDLL(str(tmp/"s.so")); FP = ctypes.POINTER(ctypes.c_float)
def splat(buf, seg, cor):
    if len(seg):
        a = np.ascontiguousarray(seg, np.float32); b = np.ascontiguousarray(cor, np.float32)
        _c.splat(buf.ctypes.data_as(FP), buf.shape[1], buf.shape[0], len(a), a.ctypes.data_as(FP), b.ctypes.data_as(FP))
rng = np.random.default_rng(12)
def ruido(w, h, oit=5, s=11):
    r = np.random.default_rng(s); o = np.zeros((h, w), np.float32)
    for k in range(oit): n = 3*2**k; o += cv2.resize(r.random((n*h//w+2, n+2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)/2**k
    return (o-o.min())/(o.max()-o.min())

# ---------- cidade (desenhada em 2x) ----------
def cidade():
    S = 2; em = np.zeros((HZ*S, W*S, 3), np.float32); al = np.zeros_like(em); mk = np.zeros((HZ*S, W*S), np.float32)
    TOM = np.array([[1, .72, .38], [1, .84, .6], [1, .93, .82], [.72, .87, 1]], np.float32)
    def face(x0, x1, y0, forca, andar, jan, tom, dens, alb):
        x0, x1 = max(0, x0), min(W*S, x1)
        if x1-x0 < 4: return
        em[y0:, x0:x1] = 0; al[y0:, x0:x1] = alb; mk[y0:, x0:x1] = 1
        for y in range(y0+andar, HZ*S-andar, andar):
            cheio = rng.random() < .13; ap = rng.random() < .10
            for x in range(x0+3, x1-jan+1, jan):
                if ap or not (cheio or rng.random() < dens): continue
                c = TOM[tom if rng.random() < .75 else rng.integers(4)]
                em[y:y+max(2, andar-4), x:x+max(2, jan-2)] = c*forca*rng.uniform(.25, 1)
    def predio(x, w, topo, forca, andar, jan, dens, alb, estilo):
        tom = int(rng.integers(4)); lado = int(w*rng.uniform(.18, .34)); esq = x < W*S/2
        a, b = (x, x+w-lado) if esq else (x+lado, x+w); la, lb = (x+w-lado, x+w) if esq else (x, x+lado)
        face(a, b, topo, forca, andar, jan, tom, dens, alb); face(la, lb, topo+3, forca*.45, andar, max(4, jan-2), tom, dens, alb*.5)
        m = (a+b)//2
        if estilo == 1:  # recuos no topo
            for k in range(1, 4): q = (b-a)//2-k*(b-a)//9; face(m-q, m+q, topo-k*andar*3, forca, andar, jan, tom, dens, alb)
            topo -= 3*andar*3
        if estilo == 2:  # coroa iluminada
            em[topo:topo+andar*2, a:b] = np.array([1, .78, .42])*forca*1.5
        if estilo in (1, 3):
            h = int(rng.integers(50, 120)); cv2.line(al, (m, topo), (m, topo-h), (.12, .12, .14), 3); cv2.line(mk, (m, topo), (m, topo-h), 1, 3); antenas.append((m/S, (topo-h)/S))
    antenas = []
    for camada, (n, alt, larg, forca, andar, jan, dens, alb) in enumerate([(34, (150, 330), (40, 84), .16, 8, 6, .4, .035), (21, (190, 440), (74, 130), .42, 11, 8, .42, .06), (15, (90, 270), (110, 190), .6, 15, 11, .3, .085)]):
        xs = np.linspace(-60, W*S-40, n)+rng.uniform(-20, 20, n)
        for x in rng.permutation(xs):
            c = 1-abs(x/(W*S)-.5)*1.05; h = rng.uniform(*alt)*(.55+.6*c); predio(int(x), int(rng.uniform(*larg)), int(HZ*S-h*S), forca, andar, jan, dens, alb, int(rng.choice([0, 0, 1, 2, 3])))
        # névoa entre as camadas
        yy = np.linspace(0, 1, HZ*S)[:, None]; nev = np.clip((yy-.62)/.38, 0, 1)**1.5*mk*(.05, .035, 0)[camada]
        em += nev[..., None]*np.array([.55, .62, 1], np.float32)
    # orla: rua com postes
    em[HZ*S-14:] = 0; al[HZ*S-14:] = .05; mk[HZ*S-14:] = 1
    for x in range(8, W*S, 46): cv2.circle(em, (x, HZ*S-20), 3, (2.6, 1.7, .8), -1)
    red = lambda i: cv2.resize(i, (W, HZ), interpolation=cv2.INTER_AREA)
    return red(em), red(al), red(mk), antenas
EM, AL, MK, ANT = cidade(); MK3 = MK[..., None]
y = np.linspace(0, 1, HZ, dtype=np.float32)[:, None, None]
CEU = (np.array([.006, .010, .030], np.float32)*(1-y)+np.array([.075, .050, .085], np.float32)*y**2.2)*np.ones((1, W, 1), np.float32)
nuv = ruido(W, HZ); CEU += (np.clip(nuv-.5, 0, 1)**1.4*.05*y[..., 0])[..., None]*np.array([1, .75, .8], np.float32)
for _ in range(150):
    a, b = rng.integers(0, W), int(HZ*.75*rng.random()**1.5); CEU[b, a] += rng.uniform(.05, .4)
FUM = ruido(W//4, HZ//4, 6, 5)

# ---------- fogos ----------
C = dict(ouro=(1, .62, .20), verm=(1, .16, .10), azul=(.22, .45, 1), verde=(.18, 1, .42), rosa=(1, .25, .62), prata=(.85, .92, 1), roxo=(.62, .28, 1), ciano=(.2, .9, 1))
T0 = [9, 9.06, 9.12, 10, 10.6, 11.3, 11.9, 12.5, 13.2, 13.9, 14.6, 15.2, 15.8, 16.4, 17, 17.6, 18.2, 18.7, 19.2, 19.7, 20.2, 20.6, 21, 21.4, 21.8, 22.2, 22.6]
POS = [(360, 330), (130, 300), (595, 310), (225, 200), (520, 165), (90, 420), (640, 400), (360, 150), (170, 250), (560, 250), (380, 380), (95, 190), (625, 190), (270, 330), (470, 140), (140, 360), (590, 370), (350, 230), (215, 150), (520, 300), (100, 270), (410, 170), (640, 260), (260, 390), (490, 390), (150, 170), (370, 290)]
T0 = T0[:3]+[MN+round((t-MN)/(BAT/2))*BAT/2 for t in T0[3:]]
KEYS = list(C); FG = []
for i, (t0, p) in enumerate(zip(T0, POS)):
    tipo = ["peonia", "salgueiro", "anel", "peonia", "palmeira"][i % 5] if i > 2 else "salgueiro" if i == 0 else "peonia"
    n = dict(peonia=420, salgueiro=340, anel=150, palmeira=110)[tipo]; r = np.random.default_rng(100+i)
    v = r.normal(size=(n, 3)); v /= np.linalg.norm(v, axis=1)[:, None]
    if tipo == "anel": a = np.linspace(0, 6.283, n); v = np.stack([np.cos(a), np.sin(a)*.45, np.sin(a)*.9], 1)
    vel = dict(peonia=470, salgueiro=430, anel=430, palmeira=500)[tipo]*r.uniform(.8, 1.15)
    v = v[:, :2]*vel*(r.uniform(.86, 1.05, n)[:, None] if tipo != "peonia" else np.where(r.random(n) < .35, .5, r.uniform(.93, 1.03, n))[:, None])
    c1 = np.array(C["ouro" if tipo in ("salgueiro", "palmeira") else KEYS[(i*3) % 8]]); c2 = np.array(C[KEYS[(i*5+2) % 8]]) if tipo == "peonia" else c1
    cor = np.where((np.linalg.norm(v, axis=1) < vel*.55)[:, None], c2, c1).astype(np.float32)
    FG.append(dict(t0=t0, p=p, v=v.astype(np.float32), cor=cor, vida=r.uniform(.8, 1.1, n)*dict(peonia=1.9, salgueiro=3.1, anel=1.7, palmeira=2.4)[tipo], g=dict(peonia=62, salgueiro=95, anel=55, palmeira=110)[tipo], k=2.5, tipo=tipo, f=r.uniform(0, 6.28, n)))
def pos(q, s): d = (1-np.exp(-q["k"]*s))/q["k"]; return np.array(q["p"])+q["v"]*d+np.array([5*s, q["g"]*(s-d)/1.6])
def lancar(buf, t):
    dt = 1/FPS
    for q in FG:
        s = t-q["t0"]
        if -1.0 < s < 0 and q["t0"] > 9.5:   # subida
            f = lambda u: np.array([q["p"][0]+10*np.sin(u*7)*(1-u), HZ-40+(q["p"][1]-HZ+40)*(1-(1-u)**2.1)]); u = s+1; m = 9
            a = f(max(0, u-dt)); b = f(u); sg = np.tile(np.r_[a, b], (m, 1))+rng.normal(0, 1.0, (m, 4)); splat(buf, sg, np.tile([1.0, .6, .25], (m, 1))*.5*(1-.5*u))
        if s <= 0 or s > 3.4: continue
        viva = s < q["vida"]; k = s/q["vida"][viva]; a, b = pos(q, max(0, s-dt))[viva], pos(q, s)[viva]
        quente = np.clip(1-s/.22, 0, 1); br = (1-k)**1.15*np.where(k > .6, .45+.9*(np.sin(s*46+q["f"][viva]*9) > .1), 1)*(2.7 if q["tipo"] != "palmeira" else 5)
        splat(buf, np.hstack([a, b]), (q["cor"][viva]*(1-quente)+np.array([1, .95, .85])*quente)*br[:, None])

# ---------- números ----------
f = TTFont(AQUI.parents[1]/"static/natal/yeseva.woff2"); f.flavor = None; f.save(tmp/"y.ttf")
def glifo(txt, tam): im = Image.new("L", (W, 420), 0); ImageDraw.Draw(im).text((W/2, 210), txt, font=ImageFont.truetype(str(tmp/"y.ttf"), tam), fill=255, anchor="mm"); return np.asarray(im, np.float32)/255
DIG = {n: glifo(str(n), 330) for n in range(1, 6)}; G27 = glifo("2027", 232)
ys, xs = np.nonzero(cv2.morphologyEx((G27 > .5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))); sel = rng.permutation(len(xs))[:2600]; CX, CY = xs[sel].astype(np.float32), ys[sel].astype(np.float32); CF = rng.uniform(0, 6.28, len(CX)); CV = rng.normal(0, 1, (len(CX), 2)).astype(np.float32)
Y27 = 408  # topo do quadro de 420 px onde fica 2027
def numeros(t):
    o = np.zeros((HZ, W, 3), np.float32)
    if MN-5*BAT <= t < MN:
        u = (t-MN)/BAT+5; n = 5-min(4, int(u)); k = u % 1; a = min(1, k/.08)*min(1, (1-k)/.22); z = 1.16-.16*(1-(1-min(1, k/.3))**3)-.05*k
        g = cv2.warpAffine(DIG[n], cv2.getRotationMatrix2D((W/2, 210), 0, z), (W, 420)); borda = np.clip(g-cv2.GaussianBlur(g, (0, 0), 5)*.75, 0, 1)
        o[240:660] += (borda[..., None]*np.array([1.9, 1.25, .5], np.float32)+g[..., None]*np.array([.62, .42, .17], np.float32))*a
    elif t >= MN:
        k = np.clip((t-MN-.1)/1.0, 0, 1); e = 1-(1-k)**3
        o[Y27:Y27+420] += G27[..., None]*np.array([.95, .54, .15], np.float32)*k**2
        px = CX+CV[:, 0]*220*(1-e); py = CY+Y27+CV[:, 1]*160*(1-e); b = (.45+.75*(np.sin(t*11+CF*7) > .55))*min(1, (t-MN)*4)
        splat(o, np.stack([px, py, px+.4, py+.4], 1), np.array([1.5, .98, .42])*b[:, None]*.75)
        m = 90; i = rng.integers(0, len(CX), m); q = rng.uniform(4, 26, m); splat(o, np.stack([CX[i], CY[i]+Y27+q, CX[i]+rng.normal(0, 2, m), CY[i]+Y27+q+7], 1), np.tile([1, .6, .2], (m, 1))*.9*k)
    return o

def numeros_mascara(t):
    m = np.zeros((HZ, W), np.float32)
    if t >= MN: m[Y27:Y27+420] = G27*min(1, (t-MN)/1.0)
    return np.clip(cv2.blur(m, (25, 25))*1.8, 0, 1)

# ---------- quadro ----------
yy, xx = np.mgrid[0:H-HZ, 0:W].astype(np.float32); prof = yy/(H-HZ)
PY = np.log(1+yy/26)*60  # ondas menores perto do horizonte
_r = np.random.default_rng(6); ONDAS = [(_r.uniform(.004, .05)*_r.choice([-1, 1]), _r.uniform(.25, 1.5), _r.uniform(1.2, 3.6), _r.uniform(.12, .3), _r.uniform(0, 6.28)) for _ in range(11)]
CAR = [(rng.uniform(0, W), rng.uniform(26, 60), rng.integers(2)) for _ in range(38)]
class Cena:
    def __init__(s): s.buf = np.zeros((HZ, W, 3), np.float32); s.fum = np.zeros((HZ//4, W//4), np.float32)
    def passo(s, t):
        s.buf *= np.float32(.875); lancar(s.buf, t); s.fum *= np.float32(.991); s.fum = cv2.warpAffine(s.fum, np.float32([[1, 0, .10], [0, 1, -.02]]), (W//4, HZ//4))
        for q in FG:
            u = t-q["t0"]
            if 0 < u < .9: d2 = ((np.mgrid[0:HZ//4, 0:W//4][1]-q["p"][0]/4)**2+(np.mgrid[0:HZ//4, 0:W//4][0]-q["p"][1]/4)**2); s.fum += np.exp(-d2/(8+u*26)**2).astype(np.float32)*.05*FUM
    def imagem(s, t):
        num = numeros(t); luz = s.buf*1.0+num*.55
        p = cv2.resize(luz, (W//4, HZ//4), interpolation=cv2.INTER_AREA); amb = cv2.GaussianBlur(p, (0, 0), 34); gl = cv2.GaussianBlur(p, (0, 0), 2.6)*.55+cv2.GaussianBlur(p, (0, 0), 10)*.55
        flash = max(0, 1-(t-MN)/.5)*(t >= MN)*.14
        ceu = CEU+cv2.resize(gl+amb*(.35+s.fum[..., None]*5.5), (W, HZ))+flash*np.array([1, .85, .65], np.float32)*.5
        media = cv2.resize(amb, (W, HZ))
        cid = EM+AL*(media*7+flash*3)
        for a, b in ANT: cv2.circle(cid, (int(a), int(b)), 2, (2.2*(np.sin(t*3+a) > 0), .12, .08), -1)
        cena = (ceu+s.buf)*(1-MK3)+cid*MK3+cv2.resize(gl, (W, HZ))*MK3*.35
        for x, v, d in CAR:
            px = (x+t*v*(1 if d else -1)) % W; cena[HZ-4-2*d:HZ-2-2*d, int(px):int(px)+3] += (1.6, 1.4, 1.1) if d else (1.5, .12, .06)
        sombra = (cv2.resize(cv2.GaussianBlur(cv2.resize(numeros_mascara(t), (W//4, HZ//4)), (0, 0), 7), (W, HZ))*.8)[..., None]; cena = cena*(1-sombra)+num
        # água: reflexo borrado na vertical, com ondulação
        on = np.zeros_like(xx)
        for fx, fy, v, am, fs in ONDAS: on += am*np.sin(xx*fx+PY*fy+t*v+fs)
        ag = 0
        for m, pw in ((.35, .34), (1, .40), (2.1, .26)):  # várias inclinações da superfície alongam a luz na vertical
            ag = ag+pw*cv2.remap(cena, xx+on*(3+20*prof)*m, np.abs(HZ-3-yy*1.55+on*(26+95*prof)*m).clip(0, HZ-1), cv2.INTER_LINEAR)
        ag = cv2.blur(ag, (3, 9))*(.60-.30*prof)[..., None]*(1+on*.55).clip(.35, 1.6)[..., None]+np.array([.004, .008, .018], np.float32)
        img = np.vstack([cena, ag]); br = cv2.resize(cv2.GaussianBlur(cv2.resize(np.clip(img-.55, 0, 3), (W//4, H//4), interpolation=cv2.INTER_AREA), (0, 0), 3.5), (W, H)); img = img+br*.5
        z = 1.0+.075*(t/DUR); img = cv2.warpAffine(img, np.float32([[z, 0, W/2*(1-z)], [0, z, 760*(1-z)]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
        img = 1-np.exp(-np.maximum(0, img-.006)*1.7); img = np.clip(img, 0, 1)**(1/1.85); img = img*img*(3-2*img)*.35+img*.65
        if t < .8: img = img*(t/.8)
        if t > DUR-.6: img = img*max(0, (DUR-t)/.6)
        return (img*255+rng.random((H, W, 1), np.float32)-.5).clip(0, 255).astype(np.uint8)
def som(arq): subprocess.run(["ffmpeg","-v","error","-y","-i",tmp/"v.mp4" if (tmp/"v.mp4").exists() else SAIDA/"ano-novo-2027.mp4","-i",arq,"-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","160k","-af",f"afade=t=out:st={DUR-1.5}:d=1.5","-t",str(DUR),"-movflags","+faststart",tmp/"f.mp4"], check=True); (SAIDA/"ano-novo-2027.mp4").write_bytes((tmp/"f.mp4").read_bytes())
if __name__ == "__main__":
    if "--som" in sys.argv: som(sys.argv[-1]); sys.exit()
    folha = sys.argv[1] if len(sys.argv) > 1 else None; ts = [round(v*FPS) for v in (1.5, 4.2, 7.4, 9.1, 9.7, 10.4, 11.7, 13.6, 16, 18.9, 21.2, 22.9)]
    c = Cena(); F = Image.new("RGB", (6*330, 2*587))
    ff = None if folha else subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-vf","scale=out_color_matrix=bt709:out_range=tv,format=yuv420p","-c:v","libx264","-preset","medium","-crf","25","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",str(tmp/"v.mp4")], stdin=subprocess.PIPE)
    for i in range(FPS*DUR):
        c.passo(i/FPS)
        if folha:
            if i in ts: j = ts.index(i); F.paste(Image.fromarray(c.imagem(i/FPS)).resize((330, 587)), (j%6*330, j//6*587))
            continue
        q = c.imagem(i/FPS); ff.stdin.write(q.tobytes())
        if i == round(13.6*FPS):
            capa = Image.fromarray(q); capa.save(SAIDA/"capa.jpg", quality=84); capa.crop((0, 400, 720, 778)).resize((1200, 630), Image.LANCZOS).save(SAIDA/"link.jpg", quality=86)
    if folha: F.save(folha, quality=92); sys.exit()
    ff.stdin.close(); assert ff.wait() == 0
    subprocess.run([sys.executable, AQUI/"musica.py", tmp/"m.wav"], check=True); som(tmp/"m.wav")
