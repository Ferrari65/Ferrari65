#!/usr/bin/env python3
"""Gera img/stats.svg com dados reais da conta no GitHub (somente repositórios públicos).

Uso: GITHUB_TOKEN=... python scripts/gen_stats.py <usuario> img/stats.svg
Sem dependências externas.
"""
import json, os, sys, urllib.request
from html import escape

INK="#0A0F12"; PANEL="#111A1F"; LINE="#26363D"; GOLD="#FFCB05"; TEAL="#2A9D8F"; MIST="#C7D3D6"; DIM="#8A9AA0"
FONT="'Segoe UI','Helvetica Neue',Arial,sans-serif"
LANG_COLORS={"Python":"#3776AB","JavaScript":"#F7DF1E","TypeScript":"#3178C6","Java":"#E76F00","Kotlin":"#9966CC","HTML":"#E34F26","CSS":"#2965F1","Dart":"#00B4AB","C#":"#9B4F96","PHP":"#777BB4","Shell":"#89E051","Go":"#00ADD8"}
FALLBACK=["#FFCB05","#2A9D8F","#E0663E","#6B8A2E","#8A9AA0"]

def api(path, token):
    req=urllib.request.Request("https://api.github.com"+path, headers={"Accept":"application/vnd.github+json","User-Agent":"profile-stats", **({"Authorization":"Bearer "+token} if token else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def collect(user, token):
    repos=[]; page=1
    while True:
        batch=api(f"/users/{user}/repos?per_page=100&type=owner&page={page}", token)
        if not batch: break
        repos+=batch; page+=1
    mine=[r for r in repos if not r["fork"]]
    langs={}
    for r in mine:
        try:
            for k,v in api(f"/repos/{user}/{r['name']}/languages", token).items(): langs[k]=langs.get(k,0)+v
        except Exception: pass
    stars=sum(r["stargazers_count"] for r in mine)
    return {"repos":len(mine),"stars":stars,"langs":langs}

def render(d, user):
    langs=sorted(d["langs"].items(), key=lambda kv:-kv[1])
    total=sum(v for _,v in langs) or 1
    top=langs[:5]; rest=sum(v for _,v in langs[5:])
    if rest: top.append(("Outras",rest))
    W,H=1280,330
    bx,by,bw=48,92,700
    bars=""; x=bx; leg=""
    for i,(k,v) in enumerate(top):
        c=LANG_COLORS.get(k, FALLBACK[i%len(FALLBACK)]) if k!="Outras" else DIM
        w=max(bw*v/total,2)
        bars+=f'<rect x="{x:.1f}" y="{by}" width="{w:.1f}" height="16" fill="{c}"/>'
        x+=w
        ly=146+i*28
        leg+=f'<rect x="{bx}" y="{ly-12}" width="14" height="14" rx="3" fill="{c}"/><text x="{bx+26}" y="{ly}" font-size="17" fill="{MIST}">{escape(k)}</text><text x="{bx+bw}" y="{ly}" text-anchor="end" font-size="17" font-weight="700" fill="#fff">{100*v/total:.1f}%</text><rect x="{bx+170}" y="{ly-8}" width="{(bw-260)*v/total/ (top[0][1]/total):.0f}" height="4" rx="2" fill="{c}" opacity=".55"/>'
    def tile(x,n,label,color):
        return f'<rect x="{x}" y="84" width="180" height="120" rx="14" fill="{INK}" stroke="{LINE}"/><text x="{x+20}" y="144" font-size="46" font-weight="800" fill="{color}">{n}</text><text x="{x+20}" y="176" font-size="15" fill="{MIST}">{label}</text>'
    tiles=tile(820,d["repos"],"repositórios públicos",GOLD)+tile(1020,d["stars"],"estrelas recebidas","#fff")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t">
<title id="t">Linguagens mais usadas e números de {escape(user)} no GitHub</title>
<g font-family="{FONT}">
<rect width="{W}" height="{H}" rx="18" fill="{PANEL}" stroke="{LINE}"/>
<text x="48" y="58" font-size="20" font-weight="800" fill="#fff">Linguagens por volume de código</text>
<clipPath id="c"><rect x="{bx}" y="{by}" width="{bw}" height="16" rx="8"/></clipPath>
<g clip-path="url(#c)">{bars}</g>
{leg}
<line x1="790" y1="40" x2="790" y2="290" stroke="{LINE}"/>
<text x="820" y="58" font-size="20" font-weight="800" fill="#fff">No GitHub</text>
{tiles}
<text x="820" y="244" font-size="14" fill="{DIM}">Somente repositórios públicos próprios, sem forks.</text>
<text x="820" y="266" font-size="14" fill="{DIM}">Atualizado automaticamente toda semana.</text>
</g></svg>'''

def pending():
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 330" width="1280" height="330" role="img" aria-label="Estatísticas sendo geradas">
<rect width="1280" height="330" rx="18" fill="{PANEL}" stroke="{LINE}"/>
<text x="640" y="160" text-anchor="middle" font-family="{FONT}" font-size="22" font-weight="700" fill="#fff">Gerando estatísticas</text>
<text x="640" y="196" text-anchor="middle" font-family="{FONT}" font-size="16" fill="{MIST}">O painel aparece aqui depois da primeira execução do workflow.</text></svg>'''

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--pending":
        open(sys.argv[2],"w").write(pending()); sys.exit()
    user,out=sys.argv[1],sys.argv[2]
    data=collect(user, os.environ.get("GITHUB_TOKEN"))
    open(out,"w").write(render(data,user))
    print("ok",data["repos"],"repos",len(data["langs"]),"langs")
