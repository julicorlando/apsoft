"""Trilha: "Jingle Bells" (James Pierpont, 1857, domínio público) em caixinha de música, com fogos no final."""
import sys, wave
import numpy as np
SR = 44100; DUR = 24.0; B = 60 / 160
rng = np.random.default_rng(3); L = np.zeros(int(SR * DUR)); R = L.copy()
F = lambda m: 440 * 2 ** ((m - 69) / 12)
def por(t, s, g=1, pan=0.0):
    i = int(t * SR); n = min(len(s), len(L) - i)
    if n > 0: L[i:i+n] += s[:n] * g * (1 - pan * .5); R[i:i+n] += s[:n] * g * (1 + pan * .5)
def sino(m, d=1.6):
    t = np.arange(int(SR * d)) / SR; f = F(m)
    return sum(a * np.sin(2*np.pi*f*h*t) * np.exp(-t*k) for h, a, k in [(1,1,3.2),(2,.35,5),(3.01,.22,7),(5.4,.1,13)]) * np.minimum(1, t/.003)
def corda(m, d):
    t = np.arange(int(SR * (d+.25))) / SR; f = F(m)
    return sum(np.sin(2*np.pi*f*h*t)/h**1.7 for h in (1,2,3)) * np.minimum(1, t/.05) * np.minimum(1, np.maximum(0, (d+.25-t)/.25))
def guizo():
    n = int(SR*.11); s = rng.standard_normal(n); s = np.diff(np.diff(s, prepend=0), prepend=0); return s*np.exp(-np.arange(n)/SR*42)*.25
E_,F_,G_,C_,D_ = 76,77,79,72,74
mel = [(E_,1),(E_,1),(E_,2),(E_,1),(E_,1),(E_,2),(E_,1),(G_,1),(C_,1.5),(D_,.5),(E_,4),
       (F_,1),(F_,1),(F_,1.5),(F_,.5),(F_,1),(E_,1),(E_,1.5),(E_,.5),(E_,1),(D_,1),(D_,1),(E_,1),(D_,2),(G_,2)]
mel2 = mel[:19] + [(G_,1),(G_,1),(F_,1),(D_,1),(C_,4)]
t = 0
for m, d in mel + mel2:
    por(t, sino(m), .30, .15); por(t, sino(m-12, 1), .07, -.3)
    if t > 12: por(t, sino(m+12, 1), .10, .5)
    t += d * B
ac = {'C':(48,60,64,67),'F':(53,60,65,69),'G':(43,59,62,67),'D':(50,60,66,69)}
for i, a in enumerate("CCCCFCDG" + "CCCCFCGC"):
    for j, m in enumerate(ac[a]): por(i*4*B, corda(m, 4*B), .045 if j else .1, (j-1.5)*.4)
for i in range(64): por(i*B, guizo(), .5 if i % 2 == 0 else .28, .4); 
FG=[14.7,15.3,15.9,16.5,17.0,17.5,18.0,18.5,19.0,19.4,19.8,20.2,20.6,20.9,21.3,21.7,22.1,22.5]
for q, t0 in enumerate(FG):
    n = int(SR*.9); s = np.cumsum(rng.standard_normal(n)); s -= np.convolve(s, np.ones(600)/600, 'same'); s /= abs(s).max()
    por(t0, s*np.exp(-np.arange(n)/SR*7), .20, ((q*37) % 10-5)/6)
    n = int(SR*.8); cr = rng.standard_normal(n)*(rng.random(n) > .994); por(t0+.35, cr*np.linspace(1,0,n), .05)
y = np.stack([L, R], 1); y[-int(SR*1.4):] *= np.linspace(1, 0, int(SR*1.4))[:, None]
y = np.tanh(y/abs(y).max()*1.3)*.82
with wave.open(sys.argv[1], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y*32767).astype('<i2').tobytes())
