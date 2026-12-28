"""Trilha: tique-taque da contagem e "Auld Lang Syne" (tradicional escocesa, séc. XVIII, domínio público)."""
import sys, wave
import numpy as np
SR=44100; DUR=24.0; MN=9.0; B=60/132; BAT=1.04
rng=np.random.default_rng(4); L=np.zeros(int(SR*DUR)); R=L.copy(); F=lambda m:440*2**((m-69)/12)
def por(t,s,g=1,pan=0.0):
    i=int(t*SR); n=min(len(s),len(L)-i)
    if n>0: L[i:i+n]+=s[:n]*g*(1-pan*.5); R[i:i+n]+=s[:n]*g*(1+pan*.5)
def sino(m,d=1.7):
    t=np.arange(int(SR*d))/SR; f=F(m); return sum(a*np.sin(2*np.pi*f*h*t)*np.exp(-t*k) for h,a,k in [(1,1,2.8),(2,.35,4.5),(3.01,.2,7),(5.4,.08,13)])*np.minimum(1,t/.003)
def corda(m,d):
    t=np.arange(int(SR*(d+.3)))/SR; f=F(m); return sum(np.sin(2*np.pi*f*h*t+.4*np.sin(2*np.pi*4.5*t))/h**1.7 for h in (1,2,3))*np.minimum(1,t/.07)*np.minimum(1,np.maximum(0,(d+.3-t)/.3))
def bumbo(f0=62,d=.32):
    t=np.arange(int(SR*d))/SR; return np.sin(2*np.pi*(f0*t+9*(1-np.exp(-t*30))))*np.exp(-t*13)
# mar
n=len(L); m=np.cumsum(rng.standard_normal(n)); m-=np.convolve(m,np.ones(900)/900,'same'); m/=abs(m).max(); m*=(.6+.4*np.sin(2*np.pi*.17*np.arange(n)/SR)); L+=m*.09; R+=np.roll(m,900)*.09
# acorde de espera e contagem
for j,k in enumerate((53,60,65,69)): por(.2,corda(k,3.6),.05,(j-1.5)*.4)
for i,k in enumerate((77,72,69,65)): por(.5+i*.8,sino(k),.13,.3)
for i in range(5):
    por(MN+(i-5)*BAT,bumbo(),.5); por(MN+(i-5)*BAT,sino(72+[0,0,0,2,4][i],.7),.26); por(MN+(i-4.5)*BAT,bumbo(90,.16),.18)
    for j,k in enumerate((48,55,60)): por(MN+(i-5)*BAT,corda(k+i,.85),.035+.012*i,(j-1)*.5)
mel=[(60,1)]+[(65,1.5),(65,.5),(65,1),(69,1),(67,1.5),(65,.5),(67,1),(69,1),(65,1.5),(65,.5),(69,1),(72,1),(74,3),(74,1),(72,1.5),(69,.5),(69,1),(65,1),(67,1.5),(65,.5),(67,1),(69,1),(65,1.5),(62,.5),(62,1),(60,1),(65,3.6)]
t=MN
for k,d in mel:
    por(t,sino(k+12),.26,.15); por(t,sino(k,1.2),.12,-.3); por(t,corda(k,d*B),.05); t+=d*B
ac={'F':(41,53,57,60,65),'C':(36,52,55,60,64),'B':(34,53,58,62,65)}
for i,a in enumerate("FCFBFCBF"):
    t=MN+(1+i*4)*B
    for j,k in enumerate(ac[a]): por(t,corda(k,4*B),.09 if j==0 else .042,(j-2)*.35)
    for q in range(4): por(t+q*B,bumbo(),.32 if q%2==0 else .16)
FG=[9,10,10.6,11.3,11.9,12.5,13.2,13.9,14.6,15.2,15.8,16.4,17,17.6,18.2,18.7,19.2,19.7,20.2,20.6,21,21.4,21.8,22.2,22.6]
FG=[MN if t<9.5 else MN+round((t-MN)/(BAT/2))*BAT/2 for t in FG]  # mesma batida do vídeo
for q,t0 in enumerate(FG):
    n=int(SR*1.0); s=np.cumsum(rng.standard_normal(n)); s-=np.convolve(s,np.ones(700)/700,'same'); s/=abs(s).max(); por(t0,s*np.exp(-np.arange(n)/SR*6.5),.42 if q==0 else .17,((q*37)%10-5)/6)
    n=int(SR*.8); por(t0+.35,rng.standard_normal(n)*(rng.random(n)>.994)*np.linspace(1,0,n),.045)
y=np.stack([L,R],1); y[-int(SR*1.2):]*=np.linspace(1,0,int(SR*1.2))[:,None]; y=np.tanh(y/abs(y).max()*1.5)*.82
with wave.open(sys.argv[1],'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y*32767).astype('<i2').tobytes())
