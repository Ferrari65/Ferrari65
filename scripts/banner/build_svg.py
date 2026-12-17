import base64, math
D='build/'; FD='fonts/'
b=lambda p:base64.b64encode(open(p,'rb').read()).decode()
RGB=b(D+'rgb.jpg'); NDVI=b(D+'ndvi.jpg'); F4=b(FD+'mont400.ttf'); F6=b(FD+'mont600.ttf')
GOLD="#FFCB05"
X0,X1=560,1095; LH=80; N=6; V=230.0
# ---- path ----
segs=[]  # (kind, points/params, length)
entry=((1380,-60),(X1,40))
pts=[entry[0],entry[1]]
d=f"M{entry[0][0]},{entry[0][1]} L{X1},40"
L=[math.dist(*entry)]; lanes=[]
cur=(X1,40)
for i in range(N):
    y=i*LH+40; rtl=(i%2==0)
    xe=X0 if rtl else X1
    lanes.append((sum(L),sum(L)+(X1-X0),rtl,i))
    d+=f" L{xe},{y}"; L.append(X1-X0)
    if i<N-1:
        r=LH/2; ny=y+LH
        sweep=0 if rtl else 1
        d+=f" A{r},{r} 0 0 {sweep} {xe},{ny}"; L.append(math.pi*r)
ex=(1380,560); d+=f" L{ex[0]},{ex[1]}"; L.append(math.dist((X1,(N-1)*LH+40),ex))
total=sum(L); Tm=total/V; HOLD=4.5; T=Tm+HOLD
kt=lambda dist:(dist/V)/T
f=lambda x:f"{x:.4f}"
# ---- reveal rects ----
rects=""
for s0,s1,rtl,i in lanes:
    a,c=kt(s0),kt(s1)
    y=i*LH
    if rtl:
        rects+=f'''<rect y="{y}" height="{LH}" x="{X1}" width="0"><animate attributeName="x" values="{X1};{X1};{X0};{X0}" keyTimes="0;{f(a)};{f(c)};1" dur="{T:.2f}s" repeatCount="indefinite"/><animate attributeName="width" values="0;0;{X1-X0};{X1-X0}" keyTimes="0;{f(a)};{f(c)};1" dur="{T:.2f}s" repeatCount="indefinite"/></rect>'''
    else:
        rects+=f'''<rect y="{y}" height="{LH}" x="{X0}" width="0"><animate attributeName="width" values="0;0;{X1-X0};{X1-X0}" keyTimes="0;{f(a)};{f(c)};1" dur="{T:.2f}s" repeatCount="indefinite"/></rect>'''
m0=kt(lanes[0][0]); m1=kt(lanes[-1][1])
fade=f'values="1;1;0;0" keyTimes="0;{f((T-1.3)/T)};{f((T-0.3)/T)};1"'
motion=f'<animateMotion dur="{T:.2f}s" repeatCount="indefinite" rotate="auto" keyPoints="0;1;1" keyTimes="0;{f(Tm/T)};1" calcMode="linear" path="{d}"/>'
def rotor(cx,cy,ph):
    return f'''<g transform="translate({cx},{cy})"><circle r="12" fill="#fff" fill-opacity=".10" stroke="#fff" stroke-opacity=".28" stroke-width=".8"/>
<g><animateTransform attributeName="transform" type="rotate" from="{ph} 0 0" to="{ph+360} 0 0" dur="0.16s" repeatCount="indefinite"/>
<rect x="-11.5" y="-1.3" width="23" height="2.6" rx="1.3" fill="#E9EDEF" fill-opacity=".55"/></g>
<circle r="2.2" fill="#2a2f31" stroke="#8b9498" stroke-width=".6"/></g>'''
arms='<path d="M-17,-17 L17,17 M-17,17 L17,-17" stroke="#24292b" stroke-width="4.2" stroke-linecap="round"/><path d="M-17,-17 L17,17 M-17,17 L17,-17" stroke="#454c4f" stroke-width="1.2" stroke-linecap="round"/>'
drone=f'''{arms}
<rect x="-11" y="-7.5" width="22" height="15" rx="4" fill="#1b1f21" stroke="#5a6266" stroke-width=".8"/>
<rect x="-7" y="-4.5" width="12" height="9" rx="2" fill="#2b3134"/>
<circle cx="11.5" cy="0" r="3.2" fill="#0d0f10" stroke="#7d878b" stroke-width=".8"/><circle cx="12.3" cy="-.6" r=".9" fill="#9fd3ff" fill-opacity=".8"/>
<circle cx="-10.5" cy="0" r="1.6" fill="{GOLD}"><animate attributeName="fill-opacity" values="1;.2;1" dur="1.2s" repeatCount="indefinite"/></circle>
{rotor(17,17,0)}{rotor(-17,-17,40)}{rotor(17,-17,80)}{rotor(-17,17,120)}'''
shadow='<g fill="#000"><path d="M-17,-17 L17,17 M-17,17 L17,-17" stroke="#000" stroke-width="5"/><rect x="-11" y="-7.5" width="22" height="15" rx="4"/><circle cx="17" cy="17" r="12"/><circle cx="-17" cy="-17" r="12"/><circle cx="17" cy="-17" r="12"/><circle cx="-17" cy="17" r="12"/></g>'
foot=f'''<rect x="-4" y="-{LH/2}" width="8" height="{LH}" fill="{GOLD}" fill-opacity=".16"/>
<line x1="0" y1="-{LH/2}" x2="0" y2="{LH/2}" stroke="{GOLD}" stroke-width="1.6"/>
<line x1="-5" y1="-{LH/2}" x2="5" y2="-{LH/2}" stroke="{GOLD}" stroke-width="1.6"/><line x1="-5" y1="{LH/2}" x2="5" y2="{LH/2}" stroke="{GOLD}" stroke-width="1.6"/>'''
# ---- mission panel ----
px,py=66,362
panel=f'''<g font-family="M,'Segoe UI',Helvetica,Arial,sans-serif">
<text x="{px}" y="{py}" font-size="15" font-weight="600" fill="#F6F8F6">Missão de mapeamento</text>
<text x="{px}" y="{py+22}" font-size="13" fill="#8A9AA0">Altitude 120 m<tspan dx="16">Sobreposição 80%</tspan><tspan dx="16">GSD 3 cm/px</tspan></text>
<rect x="{px}" y="{py+36}" width="320" height="5" fill="#26302f"/>
<rect x="{px}" y="{py+36}" width="0" height="5" fill="{GOLD}"><animate attributeName="width" values="0;0;320;320" keyTimes="0;{f(m0)};{f(m1)};1" dur="{T:.2f}s" repeatCount="indefinite"/></rect>
<g font-size="13" fill="#C7D3D6">
<text x="{px}" y="{py+62}" opacity="0">Voando o plano de voo e gerando o NDVI<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;{f(m0*0.5)};{f(m1)};{f(m1+0.002)};1" dur="{T:.2f}s" repeatCount="indefinite"/></text>
<text x="{px}" y="{py+62}" opacity="0" fill="{GOLD}">Mapa de NDVI pronto<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{f(m1)};{f(m1+0.01)};{f((T-1.3)/T)};1" dur="{T:.2f}s" repeatCount="indefinite"/></text>
</g></g>'''
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1280 480" width="1280" height="480" role="img" aria-labelledby="t d">
<title id="t">Yasmin Ferrari: geoprocessamento aplicado à agricultura e Full Stack Developer</title>
<desc id="d">Um drone voa o plano de voo sobre um canavial e, por onde passa, o ortomosaico vira um mapa de NDVI com as falhas de plantio.</desc>
<defs>
<style>@font-face{{font-family:M;font-weight:400;src:url(data:font/ttf;base64,{F4}) format('truetype')}}@font-face{{font-family:M;font-weight:600;src:url(data:font/ttf;base64,{F6}) format('truetype')}}</style>
<clipPath id="rev">{rects}</clipPath>
<clipPath id="frame"><rect width="1280" height="480" rx="8"/></clipPath>
<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3"/></filter>
</defs>
<g clip-path="url(#frame)">
<image width="1280" height="480" preserveAspectRatio="none" href="data:image/jpeg;base64,{RGB}" xlink:href="data:image/jpeg;base64,{RGB}"/>
<g><animate attributeName="opacity" {fade} dur="{T:.2f}s" repeatCount="indefinite"/>
<image width="1280" height="480" preserveAspectRatio="none" clip-path="url(#rev)" href="data:image/jpeg;base64,{NDVI}" xlink:href="data:image/jpeg;base64,{NDVI}"/></g>
<rect x="{X0}" y="1" width="{X1-X0}" height="478" fill="none" stroke="#F6F8F6" stroke-opacity=".35" stroke-dasharray="4 6"/>
{panel}
<g transform="translate(16,22)"><g opacity=".38" filter="url(#blur)">{motion}<g transform="scale(1.3)">{shadow}</g></g></g>
<g>{motion}{foot}</g>
<g>{motion}<g transform="scale(1.3)">{drone}</g></g>
</g></svg>'''
open('img/hero.svg','w').write(svg)
print(f"T={T:.1f}s Tm={Tm:.1f}s size={len(svg)/1e6:.2f}MB")
