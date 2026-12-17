import numpy as np, base64, sys
from PIL import Image
D='build/'
rgb=np.load(D+'raw_rgb.npy'); nd=np.load(D+'raw_ndvi.npy')
def make(y0,name,rtl,seed):
    Hs=220
    a=Image.fromarray(rgb[y0:y0+Hs]).resize((1280,110),Image.LANCZOS)
    c=Image.fromarray(nd[y0:y0+Hs]).resize((1280,110),Image.LANCZOS)
    # darken base a bit so the strip sits quietly between sections
    a=Image.eval(a,lambda v:int(v*0.78))
    import io
    def enc(im):
        bio=io.BytesIO(); im.save(bio,'JPEG',quality=80,subsampling=0); return base64.b64encode(bio.getvalue()).decode()
    A,B=enc(a),enc(c)
    T=9.0; t0,t1=0.5/T,6.8/T
    G="#FFCB05"
    if rtl:
        rev=f'<rect y="0" height="110" x="1340" width="0"><animate attributeName="x" values="1340;1340;-60;-60" keyTimes="0;{t0:.3f};{t1:.3f};1" dur="{T}s" repeatCount="indefinite"/><animate attributeName="width" values="0;0;1400;1400" keyTimes="0;{t0:.3f};{t1:.3f};1" dur="{T}s" repeatCount="indefinite"/></rect>'
        path="M1340,55 L-60,55"
    else:
        rev=f'<rect y="0" height="110" x="-60" width="0"><animate attributeName="width" values="0;0;1400;1400" keyTimes="0;{t0:.3f};{t1:.3f};1" dur="{T}s" repeatCount="indefinite"/></rect>'
        path="M-60,55 L1340,55"
    mot=f'<animateMotion path="{path}" rotate="auto" keyPoints="0;0;1;1" keyTimes="0;{t0:.3f};{t1:.3f};1" calcMode="linear" dur="{T}s" repeatCount="indefinite"/>'
    def rotor(cx,cy,ph):
        return f'<g transform="translate({cx},{cy})"><circle r="12" fill="#fff" fill-opacity=".10" stroke="#fff" stroke-opacity=".28" stroke-width=".8"/><g><animateTransform attributeName="transform" type="rotate" from="{ph} 0 0" to="{ph+360} 0 0" dur="0.16s" repeatCount="indefinite"/><rect x="-11.5" y="-1.3" width="23" height="2.6" rx="1.3" fill="#E9EDEF" fill-opacity=".55"/></g><circle r="2.2" fill="#2a2f31" stroke="#8b9498" stroke-width=".6"/></g>'
    drone=f'''<path d="M-17,-17 L17,17 M-17,17 L17,-17" stroke="#24292b" stroke-width="4.2" stroke-linecap="round"/><rect x="-11" y="-7.5" width="22" height="15" rx="4" fill="#1b1f21" stroke="#5a6266" stroke-width=".8"/><circle cx="11.5" cy="0" r="3.2" fill="#0d0f10" stroke="#7d878b" stroke-width=".8"/><circle cx="-10.5" cy="0" r="1.6" fill="{G}"/>{rotor(17,17,0)}{rotor(-17,-17,40)}{rotor(17,-17,80)}{rotor(-17,17,120)}'''
    shadow='<g fill="#000"><rect x="-11" y="-7.5" width="22" height="15" rx="4"/><circle cx="17" cy="17" r="12"/><circle cx="-17" cy="-17" r="12"/><circle cx="17" cy="-17" r="12"/><circle cx="-17" cy="17" r="12"/></g>'
    foot=f'<rect x="-4" y="-55" width="8" height="110" fill="{G}" fill-opacity=".16"/><line x1="0" y1="-55" x2="0" y2="55" stroke="{G}" stroke-width="1.6"/>'
    svg=f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1280 110" width="1280" height="110" role="img" aria-label="Drone sobrevoando talhões de cana e gerando o mapa de NDVI">
<defs><clipPath id="r">{rev}</clipPath><clipPath id="f"><rect width="1280" height="110" rx="6"/></clipPath><filter id="b" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3"/></filter></defs>
<g clip-path="url(#f)">
<image width="1280" height="110" href="data:image/jpeg;base64,{A}" xlink:href="data:image/jpeg;base64,{A}"/>
<g><animate attributeName="opacity" values="1;1;0;0" keyTimes="0;{(T-1.1)/T:.3f};{(T-0.2)/T:.3f};1" dur="{T}s" repeatCount="indefinite"/><image width="1280" height="110" clip-path="url(#r)" href="data:image/jpeg;base64,{B}" xlink:href="data:image/jpeg;base64,{B}"/></g>
<g transform="translate(14,18)"><g opacity=".38" filter="url(#b)">{mot}<g transform="scale(1.3)">{shadow}</g></g></g>
<g>{mot}{foot}</g><g>{mot}<g transform="scale(1.3)">{drone}</g></g>
</g></svg>'''
    open(f'img/{name}.svg','w').write(svg); print(name,len(svg)//1024,'KB')
make(120,'voo-1',False,1)
make(560,'voo-2',True,2)
