import numpy as np, score
from scipy.signal import fftconvolve, butter, sosfilt
from scipy.io import wavfile
sr=48000; n=int(score.END*sr); rng=np.random.default_rng(3); L=np.zeros((n,2)); W=np.zeros((n,2))
f=lambda m:440*2**((m-69)/12)
def put(b,x,t,pan=0,g=1):
    i=int(t*sr); x=x[:max(0,n-i)]; a=(pan+1)*np.pi/4; b[i:i+len(x)]+=np.c_[x*np.cos(a),x*np.sin(a)]*g
def bell(m,d=4.5,br=1):
    t=np.arange(int(d*sr))/sr; F=f(m); x=0
    for k,a,dc in [(1,1,1.1),(2.001,.45*br,1.9),(3.01,.22*br,3.2),(4.2,.13*br,5),(6.8,.05*br,9)]:
        if F*k<18000: x=x+a*np.sin(2*np.pi*F*k*t)*np.exp(-t*dc*(F/600)**.4)
    return x*np.minimum(1,t/.003)*np.minimum(1,(d-t)/.1)
for i,(t,m,d) in enumerate(score.notes):
    p=.35*np.sin(i*1.7); build=.55+.45*min(1,i/14)
    put(L,bell(m+12),t,p,.13*build); put(L,bell(m,5,.5),t,-p,.10*build)
    if t>=22: put(L,bell(m+24,3),t+.01,-p,.045)
    put(W,bell(m+12),t,p,.07)
def pad(m,d,at,rl,b):
    t=np.arange(int((d+rl)*sr))/sr; x=0
    for det in (-.06,0,.07):
        F=f(m+det); ph=rng.random()*6
        for k in range(1,7): x=x+np.sin(2*np.pi*F*k*t+ph*k+.25*np.sin(2*np.pi*(4.6+det*5)*t))/k**(2.3-b)
    return x*np.clip(t/at,0,1)**1.5*np.clip((d+rl-t)/rl,0,1)**1.5
bar=score.BAR
for i,ch in enumerate(score.chords):
    t=score.T0+i*bar; g=.006+.010*min(1,i/9)+(.006 if i>=8 else 0); d=bar if i<15 else 4.5
    for j,m in enumerate(ch):
        put(L,pad(m+5,d,.9,1.3,.25*min(1,i/9)),max(0,t-.35),(-.6,-.1,.3,.6)[j],g)
    if i>=4: put(L,pad(ch[0]-7,d,.5,1.,0),max(0,t-.1),0,g*1.5)
put(L,pad(41,6,3,3,0),.3,0,.012)
# latido (con armonicos para que se oiga en un movil)
def thump(F,d=.32):
    t=np.arange(int(d*sr))/sr; ph=2*np.pi*np.cumsum(F*(1+1.6*np.exp(-t*38)))/sr
    return np.tanh(2.2*np.sin(ph))*np.exp(-t*15)*np.minimum(1,t/.004)
for b in score.beats:
    g=.38 if b<6 else .20
    put(L,thump(62),b,0,g); put(L,thump(74),b+.28,0,g*.62); put(W,thump(62),b,0,g*.3)
# chispas mientras crecen las ramas
sc=[77,79,81,84,86,88,89,91,93,96]
for t in np.r_[rng.uniform(6.5,22,70),rng.uniform(24,27,36),rng.uniform(34,38,46)]:
    put(W,bell(rng.choice(sc)+12,1.5),t,rng.uniform(-.9,.9),.012*rng.random()+.004)
def noise(d,lo,hi):
    s=butter(2,[lo,hi],'band',fs=sr,output='sos'); return sosfilt(s,rng.normal(size=int(d*sr)))
def swell(d,pk): 
    x=np.linspace(0,1,int(d*sr)); return np.where(x<pk,(x/pk)**2,((1-x)/(1-pk))**1.8)
x=noise(2.4,900,7000)*np.linspace(0,1,int(2.4*sr))**3; put(W,x,21.6,0,.05)
t=np.arange(3*sr)/sr; put(L,np.sin(2*np.pi*np.cumsum(43.65*(1+.5*np.exp(-t*9)))/sr)*np.exp(-t*1.4),24,0,.22)
for k,m in enumerate((77,81,84,89,93)): put(W,bell(m+12,4),24+k*.05,(k-2)*.35,.035)
put(L,noise(3.4,350,1700)*swell(3.4,.8),30.0,0,.055); put(L,noise(3.6,250,1300)*swell(3.6,.22),33.6,0,.08); put(W,noise(3.6,1500,6000)*swell(3.6,.3),33.7,0,.018)
for k,m in enumerate((65,72,77,81,84,89,93,96)): put(L,bell(m+12,6),34+k*.2,(-1)**k*.4,.055)
put(L,bell(89,6),38.6,.2,.06); put(L,bell(96,6),39.2,-.2,.05)
N=int(4.2*sr); t=np.arange(N)/sr; ir=rng.normal(size=(N,2))*(np.exp(-t*1.7)*np.minimum(1,t/.02))[:,None]
ir=sosfilt(butter(1,[220,5200],'band',fs=sr,output='sos'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0))
S=L*.35+W*1.1; rev=np.stack([fftconvolve(S[:,c],ir[:,c])[:n] for c in (0,1)],1)
y=L+W*.4+rev*.75; T=np.arange(n)/sr; y*=(10**(np.interp(T,[0,22,24,33.5,36,40,44],[1,0,-2,-2.5,1.5,6,7])/20))[:,None]; e=np.minimum(1,(score.END-np.arange(n)/sr)/2.2)[:,None]; y*=np.clip(e,0,1); y/=np.abs(y).max(); y=np.tanh(y*1.6)/np.tanh(1.6)
wavfile.write('m.wav',sr,(y*.8*32767).astype(np.int16))
for a in range(0,44,4): print(a,round(20*np.log10(np.sqrt((y[a*sr:(a+4)*sr]**2).mean())),1),end=' | ')
