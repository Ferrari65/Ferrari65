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


# ---------- photographic base ----------
img=cv2.GaussianBlur(img,(0,0),0.6*S)
cs=np.clip(noise(520,3,71)-0.7,0,None); shade=(1-0.20*np.clip(cs,0,1))[...,None]
img*=shade
img+=noise(2,1,81)[...,None]*3.0
lum=img.mean(-1)

# ---------- NDVI everywhere ----------
nd=0.62+0.07*noise(220,3,51)+0.045*noise(45,2,52)+0.05*noise(3,1,53)-0.04*big
stg=np.empty((H,W),'U8')
for i in ids: stg[cell==i]=stages[i]
rid=np.floor(phase/period+0.5).astype(np.int64)
G=cv2.GaussianBlur(rng.random((2048,512)).astype(np.float32),(0,0),sigmaX=3,sigmaY=0.01)
G=(G-G.mean())/G.std()
gap=(G[rid%2048,((along/(3*S)).astype(np.int64))%512]>1.8)&(rows_s>0.62)&(grain>-1.2)
crop=(stg=='mature')|(stg=='young')
nd=np.where(stg=='mature',nd+0.10+0.12*(rows_s-0.35),nd)
nd=np.where(stg=='young',nd-0.02+0.30*(rows_s-0.35),nd)
nd=np.where(stg=='harvest',0.30+0.05*grain+0.04*mid,nd)
nd=np.where(stg=='soil',0.16+0.04*grain+0.03*mid,nd)
nd=np.where(crop&gap,0.14+0.05*grain,nd)
nd-=np.where(crop,0.22*np.clip(noise(380,3,61)-1.1,0,None),0)
nd=np.where(road,0.22+0.04*grain,nd)
nd=np.where(forest,0.86+0.05*crowns,nd)
nd=np.where(water,0.0,nd)
edges=[-1,.30,.42,.52,.60,.68,.76,.84,9]
pal=[C(197,32,22),C(232,85,32),C(244,152,48),C(246,214,80),C(186,220,94),C(104,186,82),C(36,134,64),C(14,92,52)]
cls=np.digitize(nd,edges[1:-1])
ndimg=np.stack([np.choose(cls,[p[c] for p in pal]) for c in range(3)],-1).astype(np.float32)
ndimg*=(0.88+0.24*np.clip(lum/lum.mean(),0.5,1.5)-0.24)[...,None]
ndimg*=shade
cropm=(crop&~road&~forest)[...,None]
mutd=(img*0.45+lum[...,None]*0.35)*0.62
ndimg=np.where(cropm,ndimg,mutd)
amask=(crop&~road&~forest).astype(np.uint8)*255
ed=cv2.morphologyEx(amask,cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8))>0
ndimg[ed]=ndimg[ed]*0.4+np.array([235,240,236])*0.6

def finish(a):
    t=np.clip((xx/W-0.04)/0.46,0,1); t=t*t*(3-2*t)
    k=(0.06+0.94*t)[...,None]; a=a*k+np.array([8,11,12],np.float32)*(1-k)
    v=1-0.22*(((xx/W-0.62)/0.8)**2+((yy/H-0.5)/0.9)**2)
    return np.clip(a*np.clip(v,0,1)[...,None],0,255).astype(np.uint8)

import os
F=os.environ.get('FONTS_DIR','/home/claude/fonts')+'/'
def font(size,w):
    f=ImageFont.truetype(F+'Montserrat.ttf',int(size*S)); f.set_variation_by_axes([w]); return f
WHITE=(246,248,246,255); GRAY=(186,196,196,255); DIM=(132,144,146,255)
def furniture(arr):
    im=Image.fromarray(arr).convert('RGBA'); ov=Image.new('RGBA',im.size,(0,0,0,0)); dr=ImageDraw.Draw(ov)
    dr.text((64*S,92*S),"Yasmin Ferrari",font=font(66,300),fill=WHITE)
    dr.text((66*S,184*S),"Geoprocessamento aplicado à agricultura",font=font(21,500),fill=WHITE)
    dr.text((66*S,216*S),"Full Stack Developer",font=font(21,500),fill=WHITE)
    dr.line([(66*S,262*S),(106*S,262*S)],fill=(255,203,5,255),width=2*S)
    dr.text((66*S,280*S),"Drones e ortomosaicos   ArcGIS Pro   Python",font=font(16,400),fill=GRAY)
    dr.text((66*S,306*S),"Web e APIs   Cloud   Automação",font=font(16,400),fill=GRAY)
    dr.text((66*S,448*S),"Mapa ilustrativo gerado em Python.",font=font(10.5,400),fill=DIM)
    lx,ly,lw=1112*S,40*S,136*S
    labels=["< 0,30","0,30 – 0,42","0,42 – 0,52","0,52 – 0,60","0,60 – 0,68","0,68 – 0,76","0,76 – 0,84","> 0,84"]
    lh=(28+len(pal)*22+8)*S
    dr.rectangle([lx,ly,lx+lw,ly+lh],fill=(9,12,13,214))
    dr.text((lx+14*S,ly+12*S),"NDVI",font=font(12,600),fill=WHITE)
    for n,(p,lab) in enumerate(zip(pal[::-1],labels[::-1])):
        y=ly+(34+n*22)*S
        dr.rectangle([lx+14*S,y,lx+30*S,y+18*S],fill=tuple(int(c) for c in p)+(255,))
        dr.text((lx+40*S,y+2*S),lab,font=font(10.5,400),fill=GRAY)
    bx,by=1112*S,430*S
    for n in range(4):
        dr.rectangle([bx+n*30*S,by,bx+(n+1)*30*S,by+5*S],fill=WHITE if n%2==0 else (30,34,36,255),outline=WHITE,width=1)
    for n,lab in [(0,"0"),(2,"100"),(4,"200 m")]:
        dr.text((bx+n*30*S-2*S,by+10*S),lab,font=font(10,400),fill=GRAY)
    nx,ny=1236*S,392*S
    dr.polygon([(nx,ny-16*S),(nx+8*S,ny+8*S),(nx,ny+3*S),(nx-8*S,ny+8*S)],fill=WHITE)
    dr.text((nx-4*S,ny+11*S),"N",font=font(11,600),fill=WHITE)
    return Image.alpha_composite(im,ov).convert('RGB')

OUTW,OUTH=1920,720
for name,arr in [('rgb',img),('ndvi',ndimg)]:
    furniture(finish(arr)).resize((OUTW,OUTH),Image.LANCZOS).save(f'build/{name}.jpg',quality=80,subsampling=0)
# raw (no scrim/text) copies for the strip
np.save('build/raw_rgb.npy',np.clip(img,0,255).astype(np.uint8))
np.save('build/raw_ndvi.npy',np.clip(ndimg,0,255).astype(np.uint8))
print('ok')
