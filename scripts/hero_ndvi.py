# Gera img/hero.jpg: ortomosaico sintético de canavial com NDVI e falhas de plantio.
# Uso: FONTS_DIR=caminho/das/fontes python3 scripts/hero_ndvi.py  (requer numpy, opencv-python, pillow)
import numpy as np, cv2, math
from PIL import Image, ImageDraw, ImageFont
rng=np.random.default_rng(7)
S=2; W,H=1280*S,480*S
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)

def noise(scale,oct=4,seed=None,pers=.5):
    r=np.random.default_rng(seed) if seed is not None else rng
    out=np.zeros((H,W),np.float32); amp=1; tot=0
    for o in range(oct):
        gw=max(2,int(W/scale*2**o)+2); gh=max(2,int(H/scale*2**o)+2)
        g=r.random((gh,gw)).astype(np.float32)
        out+=amp*cv2.resize(g,(W,H),interpolation=cv2.INTER_CUBIC); tot+=amp; amp*=pers
    out/=tot; return (out-out.mean())/(out.std()+1e-6)

# ---------- parcel layout (warped staggered grid) ----------
dx=noise(1600,2,1)*28*S; dy=noise(1600,2,2)*20*S
xw=xx+dx; yw=yy+dy
cw,ch=190*S,140*S
bnd=np.concatenate([[-400*S],np.cumsum(rng.uniform(150,270,40))*S-400*S])
col=np.searchsorted(bnd,xw)-1
cl=bnd[col]; cr=bnd[col+1]
chs=(rng.uniform(110,190,60)*S)[col]; yo=(rng.uniform(0,200,60)*S)[col]
row=np.floor((yw+yo)/chs).astype(int)
fx=xw-cl; fy=(yw+yo)-row*chs
cw=cr-cl; ch=chs
edge=np.minimum.reduce([fx,cw-fx,fy,ch-fy])
cell=(col+10)*100+(row+10)
ids=np.unique(cell)
road=edge<3.2*S

# stream + riparian forest
sx=xx/W
sy=H*0.80+H*0.10*np.sin(sx*4.0+0.9)+H*0.03*np.sin(sx*15)+noise(300,3,9)*8*S
dist=np.abs(yy-sy)
forestw=(15+6*noise(150,3,11))*S
forest=(dist<forestw)&(xx>W*0.40)
water=(dist<1.4*S)&(xx>W*0.40)

# ---------- per-field crop ----------
stages={}
order=['mature','young','mature','young','harvest','soil','mature','young','mature']
for k,i in enumerate(ids): stages[i]=order[int(rng.integers(len(order)))]
img=np.zeros((H,W,3),np.float32)
period=8.0*S
phase=np.zeros((H,W),np.float32); along=np.zeros((H,W),np.float32)
terrain=noise(1100,2,21)
for i in ids:
    m=cell==i
    a=rng.uniform(0,math.pi)
    curved=rng.random()<0.7
    d=np.array([math.cos(a),math.sin(a)])
    ph=xx*d[0]+yy*d[1]+(terrain*38*S if curved else 0)
    phase[m]=ph[m]; along[m]=(-xx*d[1]+yy*d[0])[m]
rows_s=(0.5+0.5*np.cos(2*np.pi*phase/period))**1.8
grain=noise(6,2,31); mid=noise(60,3,32); big=noise(400,3,33)
C=lambda *v:np.array(v,np.float32)
for i in ids:
    m=cell==i; st=stages[i]
    var=rng.uniform(-.06,.06)
    if st=='mature':
        base=C(48,74,38)*(1+var); hi=C(70,98,48)*(1+var)
        k=0.42*rows_s[m]+0.30*(0.5+0.18*mid[m])+0.10*grain[m]
        img[m]=base+(hi-base)*np.clip(k,0,1.4)[:,None]
    elif st=='young':
        soil=C(112,70,50)*(1+var); can=C(84,118,52)*(1+var)
        cov=np.clip(rows_s[m]**1.6*1.25+0.15*mid[m]+0.08*grain[m],0,1)
        img[m]=soil+(can-soil)*cov[:,None]
    elif st=='harvest':
        straw=C(166,148,106)*(1+var); dark=C(120,104,72)*(1+var)
        k=np.clip(0.50+0.30*(0.5+0.5*np.cos(2*np.pi*phase[m]/(5*S)))+0.22*grain[m]+0.15*mid[m],0,1)
        img[m]=dark+(straw-dark)*k[:,None]
    else:
        s1=C(118,66,46)*(1+var); s2=C(146,88,62)*(1+var)
        k=np.clip(0.5+0.22*np.cos(2*np.pi*phase[m]/(3*S))+0.25*mid[m]+0.1*grain[m],0,1)
        img[m]=s1+(s2-s1)*k[:,None]
# roads
rc=C(176,146,112)+0*0
rk=np.clip(0.55+0.2*grain+0.15*mid,0,1)[...,None]
img[road]=(C(150,122,92)+(C(190,162,126)-C(150,122,92))*rk)[road]
# forest crowns
crowns=noise(9,3,41)+0.6*noise(40,2,42)
fr=np.clip(0.5+0.32*crowns,0,1)[...,None]
fcol=C(20,36,22)+(C(58,84,44)-C(20,36,22))*fr
img[forest]=fcol[forest]
img[water]=C(30,40,38)

# ---------- NDVI analysis area ----------
sel=[i for i in ids if stages[i] in('mature','young')]
ctr={i:(xx[cell==i].mean(),yy[cell==i].mean()) for i in sel}
chosen=[i for i in sel if W*0.50<ctr[i][0]<W*0.84 and ctr[i][1]<H*0.74]
area=np.isin(cell,chosen)&~road&~forest
nd=0.67+0.07*noise(220,3,51)+0.045*noise(45,2,52)+0.05*noise(3,1,53)-0.04*big
nd+=0.26*(rows_s-0.35)
# planting gaps
rid=np.floor(phase/period+0.5).astype(np.int64)
G=cv2.GaussianBlur(rng.random((2048,512)).astype(np.float32),(0,0),sigmaX=3,sigmaY=0.01)
G=(G-G.mean())/G.std()
gi=(rid%2048); gj=((along/(3*S)).astype(np.int64))%512
gap=(G[gi,gj]>1.8)&(rows_s>0.62)&(grain>-1.2)
nd=np.where(gap,0.12+0.05*grain,nd)
# stressed patch
nd-=0.22*np.clip(noise(380,3,61)-1.1,0,None)
edges=[-1,.30,.42,.52,.60,.68,.76,.84,9]
pal=[C(197,32,22),C(232,85,32),C(244,152,48),C(246,214,80),C(186,220,94),C(104,186,82),C(36,134,64),C(14,92,52)]
cls=np.digitize(nd,edges[1:-1])
ndimg=np.stack([np.choose(cls,[p[c] for p in pal]) for c in range(3)],-1).astype(np.float32)
ndimg*=(0.9+0.1*rows_s)[...,None]

# ---------- photographic finishing ----------
img=cv2.GaussianBlur(img,(0,0),0.6*S)
# cloud shadows
cs=np.clip(noise(520,3,71)-0.7,0,None); img*=(1-0.22*np.clip(cs,0,1))[...,None]
# mute non-analysis surroundings, keep analysis vivid
lum=img.mean(-1,keepdims=True)
mut=img*0.62+lum*0.38
img=np.where(area[...,None],ndimg,mut*0.80)
# outline analysis area
amask=area.astype(np.uint8)*255
ed=cv2.morphologyEx(amask,cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8))>0
img[ed]=img[ed]*0.25+np.array([235,240,236])*0.75
# sensor grain
img+=noise(2,1,81)[...,None]*3.0
# left scrim for type
t=np.clip((xx/W-0.04)/0.50,0,1); t=t*t*(3-2*t)
dark=np.array([8,11,12],np.float32)
k=(0.06+0.94*t)[...,None]
img=img*k+dark*(1-k)
# vignette
v=1-0.28*(((xx/W-0.6)/0.8)**2+((yy/H-0.5)/0.9)**2)
img*=np.clip(v,0,1)[...,None]
img=np.clip(img,0,255).astype(np.uint8)

# ---------- cartographic furniture ----------
im=Image.fromarray(img).convert('RGBA'); ov=Image.new('RGBA',im.size,(0,0,0,0)); dr=ImageDraw.Draw(ov)
import os
F=os.environ.get('FONTS_DIR','fonts')+'/'  # pasta com Montserrat.ttf (Google Fonts)
def font(name,size,w):
    f=ImageFont.truetype(F+name,int(size*S))
    try: f.set_variation_by_axes([w])
    except Exception:
        try: f.set_variation_by_axes([w,100])
        except Exception: pass
    return f
WHITE=(246,248,246,255); GRAY=(186,196,196,255); DIM=(132,144,146,255)
# title
dr.text((64*S,128*S),"Yasmin Ferrari",font=font('Montserrat.ttf',66,300),fill=WHITE)
dr.text((66*S,220*S),"Geoprocessamento aplicado à agricultura",font=font('Montserrat.ttf',21,500),fill=WHITE)
dr.text((66*S,252*S),"Full Stack Developer",font=font('Montserrat.ttf',21,500),fill=WHITE)
dr.line([(66*S,300*S),(106*S,300*S)],fill=(255,203,5,255),width=2*S)
dr.text((66*S,318*S),"Drones e ortomosaicos   ArcGIS Pro   Python",font=font('Montserrat.ttf',14.5,400),fill=GRAY)
dr.text((66*S,342*S),"Web e APIs   Cloud   Automação",font=font('Montserrat.ttf',14.5,400),fill=GRAY)
# caption
dr.text((66*S,438*S),"Índice de vegetação (NDVI) e falhas de plantio em canavial. Mapa ilustrativo gerado em Python.",font=font('Montserrat.ttf',10.5,400),fill=DIM)
# legend
lx,ly,lw=1112*S,40*S,136*S
labels=["< 0,30","0,30 – 0,42","0,42 – 0,52","0,52 – 0,60","0,60 – 0,68","0,68 – 0,76","0,76 – 0,84","> 0,84"]
lh=(28+len(pal)*22+44)*S
dr.rectangle([lx,ly,lx+lw,ly+lh],fill=(9,12,13,214))
dr.text((lx+14*S,ly+12*S),"NDVI",font=font('Montserrat.ttf',12,600),fill=WHITE)
for n,(p,lab) in enumerate(zip(pal[::-1],labels[::-1])):
    y=ly+(34+n*22)*S
    dr.rectangle([lx+14*S,y,lx+30*S,y+18*S],fill=tuple(int(c) for c in p)+(255,))
    dr.text((lx+40*S,y+2*S),lab,font=font('Montserrat.ttf',10.5,400),fill=GRAY)
y=ly+(34+len(pal)*22+10)*S
dr.rectangle([lx+14*S,y,lx+30*S,y+18*S],outline=WHITE,width=S)
dr.text((lx+40*S,y+2*S),"Área analisada",font=font('Montserrat.ttf',10.5,400),fill=GRAY)
# scale bar + north
bx,by=1112*S,430*S
for n in range(4):
    dr.rectangle([bx+n*30*S,by,bx+(n+1)*30*S,by+5*S],fill=WHITE if n%2==0 else (30,34,36,255),outline=WHITE,width=1)
fs=font('Montserrat.ttf',10,400)
for n,lab in [(0,"0"),(2,"100"),(4,"200 m")]:
    dr.text((bx+n*30*S-2*S,by+10*S),lab,font=fs,fill=GRAY)
nx,ny=1236*S,392*S
dr.polygon([(nx,ny-16*S),(nx+8*S,ny+8*S),(nx,ny+3*S),(nx-8*S,ny+8*S)],fill=WHITE)
dr.text((nx-4*S,ny+11*S),"N",font=font('Montserrat.ttf',11,600),fill=WHITE)
# neatline ticks (graticule)
im=Image.alpha_composite(im,ov).convert('RGB')
im.save('img/hero.jpg',quality=90,optimize=False,subsampling=0)
im.resize((1280,480),Image.LANCZOS).save('/tmp/hero_preview.png')
print("done")
