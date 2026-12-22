import numpy as np, json
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
import score
rng=np.random.default_rng(24)
Y0,Y1,R=.22,2.86,1.22
def prof(h):  # perfil de abeto por pisos
    k=7; f=(h*k)%1
    return R*(1-h)**.92*(1.0-.30*f)
# --- colonizacion del espacio
N=11000; h=1-np.sqrt(rng.random(N)); a=rng.random(N)*2*np.pi
r=prof(h)*np.sqrt(rng.random(N)*.85+.15)
att=np.c_[r*np.cos(a),Y0+.08+h*(Y1-Y0)-.16*r/R*1.2+.06,r*np.sin(a)*.8]
step=.032
n=int((Y1-Y0)/step); ty=Y0+np.arange(n)*step
P=[np.array([.02*np.sin(y*5),y,.02*np.cos(y*4)]) for y in ty]; par=[-1]+list(range(n-1))
trunk_ok=rng.random(n)<.5; trunk_ok[-1]=True; alive=np.ones(N,bool); last=-1
for it in range(140):
    pts=np.array(P); d,i=cKDTree(pts).query(att[alive]); ok=d<.55
    alive_idx=np.where(alive)[0]; alive[alive_idx[d<.05]]=False
    m=ok&(d>=.05); v=(att[alive_idx[m]]-pts[i[m]])/d[m,None]
    acc=np.zeros_like(pts); np.add.at(acc,i[m],v); idx=np.unique(i[m]); idx=idx[(idx>=n)|(trunk_ok[np.minimum(idx,n-1)])]
    if len(idx)==0: break
    dr=acc[idx]+rng.normal(0,.25,(len(idx),3)); dr/=np.linalg.norm(dr,axis=1)[:,None]
    new=pts[idx]+dr*step
    dd,_=cKDTree(pts).query(new); keep=dd>step*.55
    if not keep.any(): break
    P+=list(new[keep]); par+=list(idx[keep])
P=np.array(P); par=np.array(par); M=len(P)
path=np.zeros(M); limb=np.zeros(M); 
for i in range(1,M):
    path[i]=path[par[i]]+np.linalg.norm(P[i]-P[par[i]])
    limb[i]=0 if i<n else (rng.random() if par[i]<n else limb[par[i]])
cnt=np.ones(M); kids=np.zeros(M,int)
for i in range(M-1,0,-1): cnt[par[i]]+=cnt[i]; kids[par[i]]+=1
rad=.0016*cnt**.36
birth=2.6+18.5*(path/path.max())**.85
print('nodos',M,'path',path.max(),'hojas',(kids==0).sum())
rows=[]  # x y z nx ny nz tx ty tz birth seed kind path limb
def add(p,nm,tg,b,s,k,pa,l):
    m=len(p); rows.append(np.c_[p,nm,tg,np.broadcast_to(b,m),s,np.full(m,k),np.broadcast_to(pa,m),np.broadcast_to(l,m)])
# --- textos y logo como destino de particulas
f=TTFont('fonts/poppins-latin-500-normal.woff2'); f.flavor=None; f.save('p500.ttf')
def textpts(lines,cy,hgt,lead,m):
    ft=ImageFont.truetype('p500.ttf',300); im=Image.new('L',(2000,900)); d=ImageDraw.Draw(im)
    for j,l in enumerate(lines): d.text((1000,200+j*lead),l,font=ft,fill=255,anchor='mm')
    A=np.argwhere(np.array(im)>128); q=A[rng.integers(0,len(A),m)]+rng.random((m,2))
    s=hgt/300; return np.c_[(q[:,1]-1000)*s,cy-(q[:,0]-200-lead*(len(lines)-1)/2)*s,rng.normal(0,.01,m)]
LOGO_W=3.5; LOGO_Y=.33
L=np.array(Image.open('lockup.png'))[...,3]; Hh,Ww=L.shape
A=np.argwhere(L>128)
def logopts(m):
    q=A[rng.integers(0,len(A),m)]+rng.random((m,2)); s=LOGO_W/Ww
    return np.c_[(q[:,1]-Ww/2)*s,LOGO_Y-(q[:,0]-Hh/2)*s,np.zeros(m)]
# --- arbol
K=34; I=np.repeat(np.arange(1,M),K); u=rng.random(len(I))[:,None]
def warp(p):
    r=np.hypot(p[:,0],p[:,2])[:,None]; w=np.stack([np.sin(p[:,1]*7+p[:,2]*5)+.6*np.sin(p[:,2]*13+1),np.sin(p[:,0]*6+p[:,2]*4)+.8*np.sin(p[:,0]*11+p[:,1]*5+2)+.5*np.sin(p[:,2]*17),np.cos(p[:,1]*8+p[:,0]*6)+.6*np.sin(p[:,0]*12)],1)
    return p+w*.055*np.minimum(1,r*2.2)
P=warp(P)
p=P[par[I]]*(1-u)+P[I]*u; j=rng.normal(size=p.shape); j/=np.linalg.norm(j,axis=1)[:,None]
p+=j*rad[I][:,None]*rng.random((len(I),1))**.5
add(p,j,logopts(len(I)),birth[par[I]]*(1-u[:,0])+birth[I]*u[:,0],rng.random(len(I)),0,path[I],limb[I])
# soma
m=5000; v=rng.normal(size=(m,3)); v/=np.linalg.norm(v,axis=1)[:,None]
add(np.array([0,Y0,0])+v*.03*rng.random((m,1))**.45*(1+.12*np.sin(v[:,:1]*4+v[:,1:2]*3)),v,logopts(m),.2,rng.random(m),0,0,0)
# --- luces en las puntas
leaf=np.where(kids==0)[0]; leaf=leaf[rng.permutation(len(leaf))]
sel=[];
for i in leaf:
    if len(sel)<620 and (not sel or np.min(np.linalg.norm(P[sel]-P[i],axis=1))>.075): sel.append(i)
sel=np.array(sel); print('luces',len(sel))
add(P[sel],P[sel]*0,logopts(len(sel)),birth[sel]+.3,rng.random(len(sel)),2,path[sel],limb[sel])
# --- cuerpo sentado (SDF)
def cap(p,a,b,ra,rb):
    a=np.array(a,float);b=np.array(b,float);ba=b-a;t=np.clip(((p-a)@ba)/(ba@ba),0,1)
    return np.linalg.norm(p-a-t[:,None]*ba,axis=1)-(ra+(rb-ra)*t)
def ell(p,c,r):
    q=(p-np.array(c))/np.array(r); k0=np.linalg.norm(q,axis=1); k1=np.linalg.norm(q/np.array(r),axis=1); return k0*(k0-1)/np.maximum(k1,1e-6)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def sdf(p):
    q=p.copy(); q[:,0]=np.abs(q[:,0])
    d=ell(q,(0,.38,-.02),(.58,.36,.42)); d=smin(d,ell(q,(0,.98,0),(.46,.62,.31)),.2)
    d=smin(d,ell(q,(0,1.62,0),(.56,.56,.35)),.2); d=smin(d,cap(q,(0,2.08,-.03),(.66,1.98,-.03),.15,.17),.16)
    d=smin(d,cap(q,(0,2.05,-.02),(0,2.5,.02),.155,.13),.12)
    hd=ell(q,(0,2.93,.05),(.285,.385,.34)); hd=smin(hd,ell(q,(0,2.72,.13),(.19,.2,.2)),.1); hd=smin(hd,ell(q,(.29,2.88,.02),(.035,.085,.06)),.03)
    d=smin(d,hd,.07)
    arm=smin(cap(q,(.70,1.95,-.03),(.92,1.12,-.02),.165,.12),cap(q,(.92,1.12,-.02),(1.12,.56,.62),.12,.075),.05)
    arm=smin(arm,ell(q,(1.17,.5,.76),(.09,.06,.16)),.06); d=smin(d,arm,.07)
    leg=cap(q,(.34,.32,.08),(1.36,.22,.62),.29,.145); d=smin(d,leg,.12)
    s1=cap(p,(1.36,.19,.62),(-.15,.12,1.0),.14,.09); s2=cap(p,(-1.36,.19,.62),(.15,.19,.86),.14,.09)
    return smin(smin(d,s1,.05),smin(s2,ell(p,(.35,.24,.86),(.24,.09,.1)),.05),.03)
def grad(p,e=2e-3):
    return np.stack([(sdf(p+np.eye(3)[i]*e)-sdf(p-np.eye(3)[i]*e))/(2*e) for i in range(3)],1)
q=rng.random((4500000,3))*np.array([3.4,3.6,1.9])+np.array([-1.7,-.15,-.6]); d=sdf(q); q=q[np.abs(d)<.03]
for _ in range(4): g=grad(q); g/=np.maximum((g**2).sum(1),1e-3)[:,None]; q-=g*sdf(q)[:,None]
g=grad(q); g/=np.linalg.norm(g,axis=1)[:,None]; q=q[np.abs(sdf(q))<.004][:260000]; g=grad(q); g/=np.linalg.norm(g,axis=1)[:,None]
m=len(q); print('cuerpo',m)
tx=textpts(['Feliz','Navidad'],2.22,.62,330,m)
add(q,g,tx,0,rng.random(m),1,q[:,1],rng.random(m))
# --- nieve
m=5000; s=(rng.random((m,3))-.5)*np.array([9,7,9])+np.array([0,1.6,0])
add(s,rng.normal(size=(m,3)),s,0,rng.random(m),3,0,rng.random(m))
D=np.concatenate(rows).astype(np.float32); D.tofile('geo.bin')
json.dump(dict(n=len(D),stride=14,notes=[x[0] for x in score.notes],beats=score.beats,end=score.END,logoW=LOGO_W,logoY=LOGO_Y),open('meta.json','w')); print(D.shape)
