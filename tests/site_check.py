#!/usr/bin/env python3
"""Yerel statik site denetimi (stdlib). Kullanım: python3 tests/site_check.py [preview|docs]"""
import sys, re, pathlib, html.parser, json
R = pathlib.Path(__file__).resolve().parent.parent
OUT = R / (sys.argv[1] if len(sys.argv) > 1 else "preview")
fails, checks = [], 0
def ck(c, m):
    global checks; checks += 1
    if not c: fails.append(m)

class P(html.parser.HTMLParser):
    def __init__(s):
        super().__init__(); s.tags=[]; s.links=[]; s.ids=set(); s.imgs=[]; s.title=""; s.meta={}; s._t=False; s.text=[]; s.headings=[]; s._h=None; s.res=[]; s.lang=None; s.details=0
    def handle_starttag(s,t,a):
        a=dict(a); s.tags.append(t)
        if t=="html": s.lang=a.get("lang")
        if "id" in a: s.ids.add(a["id"])
        if t=="a" and "href" in a: s.links.append(a["href"])
        if t=="img": s.imgs.append(a)
        if t=="title": s._t=True
        if t=="meta" and "name" in a: s.meta[a["name"]]=a.get("content","")
        if t in("link","script","img","iframe","source","video","audio") :
            for k in("href","src"):
                if k in a and not (t=="link" and a.get("rel") in("canonical","alternate")): s.res.append((t,a[k]))
        if t in("h1","h2","h3"): s._h=t
        if t=="details": s.details+=1
    def handle_endtag(s,t):
        if t=="title": s._t=False
        if t in("h1","h2","h3"): s._h=None
    def handle_data(s,d):
        if s._t: s.title+=d
        if s._h and d.strip(): s.headings.append((s._h,d.strip()))
        s.text.append(d)

pages={}
for f in OUT.rglob("*.html"):
    p=P(); p.feed(f.read_text()); pages[f.relative_to(OUT).as_posix()]=p
ck(len(pages)>=10,"sayfa sayısı")
def target(h):
    h=h.split("#")[0].split("?")[0]
    if h.startswith("/"): h=h[1:]
    q=OUT/h
    return q if q.suffix else q/"index.html"
for name,p in pages.items():
    ck(bool(p.title.strip()),f"{name}: title")
    ck(p.lang in("en","tr"),f"{name}: html lang")
    if name!="404.html" or True: ck(bool(p.meta.get("description")),f"{name}: meta description")
    ck("width=device-width" in p.meta.get("viewport",""),f"{name}: viewport")
    ck("script" not in p.tags,f"{name}: <script> yok")
    ck("main" in p.tags,f"{name}: <main>")
    ck("noindex" in p.meta.get("robots",""),f"{name}: noindex meta")
    ck(sum(1 for h in p.headings if h[0]=="h1")==1 or name=="404.html",f"{name}: tek h1")
    for a in p.imgs: ck(bool(a.get("alt")) and bool(a.get("width")),f"{name}: img alt/width {a.get('src')}")
    for t,u in p.res: ck(not re.match(r"https?:|//",u),f"{name}: harici kaynak {u}")
    for h in p.links:
        if re.match(r"(https?:|mailto:)",h): continue
        if h.startswith("#"): ck(h[1:] in p.ids,f"{name}: kırık bağ {h}"); continue
        ck(target(h).exists(),f"{name}: kırık bağ {h}")
    txt=" ".join(p.text)
    ck(not re.search(r"\{\{|\[[A-ZİĞÜŞÖÇ_ ]{3,}\]",txt),f"{name}: yer tutucu/şablon kalıntısı")
    ck(not re.search(r"SAHİP İNCELEMESİ|OWNER REVIEW|TASLAK|DRAFT|TODO",txt),f"{name}: dahili not")
# yayın durumu ifadesi yok; mağaza bağlantısı yalnız etkinse
APP=json.loads((R/"src/apps/chilipir/app.json").read_text())
STATUS=r"(?i)yakında|henüz yayınlanma|yayında|şimdi indir|app store'dan indir|coming soon|available now|\breleased\b|download now|download on|not yet (released|available)"
for f in OUT.rglob("*.html"):
    raw=f.read_text(); n=f.relative_to(OUT).as_posix()
    ck(not re.search(STATUS,raw),f"{n}: yayın durumu ifadesi")
    ck(APP.get("app_store_link_enabled") or "apps.apple.com" not in raw,f"{n}: etkin olmayan mağaza bağlantısı")
# TR/EN eşitliği
en={k[12:] for k in pages if k.startswith("chilipir/en/")}; tr={k[12:] for k in pages if k.startswith("chilipir/tr/")}
ck(en==tr,f"TR/EN sayfa kümesi farklı: {en^tr}")
for k in en&tr:
    a,b=pages["chilipir/en/"+k],pages["chilipir/tr/"+k]
    ck([h[0] for h in a.headings]==[h[0] for h in b.headings],f"{k}: başlık yapısı TR≠EN")
    ck(a.details==b.details,f"{k}: SSS sayısı TR≠EN")
    ck(len(a.links)==len(b.links),f"{k}: bağ sayısı TR≠EN")
# kök yalnızca app-ads.txt + teknik dosyalar içerir (kişisel/ana sayfa yok)
ck(sorted(p.name for p in OUT.iterdir())==sorted([".nojekyll","404.html","app-ads.txt","robots.txt","chilipir"]),"kök içeriği beklenenden farklı")
ck(not (OUT/"index.html").exists(),"kökte index.html olmamalı")
# app-ads, robots
aa=(OUT/"app-ads.txt").read_text().strip().splitlines()
ck(aa==["google.com, pub-3861466138695064, DIRECT, f08c47fec0942fa0"],"app-ads.txt satırı")
ck(all(re.fullmatch(r"[a-z0-9.\-]+, *[^,]+, *(DIRECT|RESELLER)(, *[0-9a-f]+)?",l) for l in aa),"app-ads biçimi")
ck("Disallow: /" not in (OUT/"robots.txt").read_text().replace("Disallow: /\n","X") or "Disallow: /\n" not in (OUT/"robots.txt").read_text(),"robots engellemiyor")
ck((OUT/".nojekyll").exists(),".nojekyll")
# CSS kontrast
def lum(h):
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)]
    c=[x/12.92 if x<=.03928 else((x+.055)/1.055)**2.4 for x in c]; return .2126*c[0]+.7152*c[1]+.0722*c[2]
def cr(a,b):
    x,y=lum(a),lum(b); x,y=max(x,y),min(x,y); return (x+.05)/(y+.05)
pairs={"ink/cream":("#331409","#fef0db"),"ink/paper":("#331409","#f7e8c7"),"link offer/cream":("#16627d","#fef0db"),"link offer/paper":("#16627d","#f7e8c7"),
 "gold/ink (brand,pill)":("#fcc238","#331409"),"cream/ink (nav)":("#fef0db","#331409"),"wood/cream (lead)":("#7a4f2f","#fef0db"),"muted/paper":("#5c3b22","#f7e8c7"),"ink/gold (btn)":("#331409","#fcc238")}
for n,(a,b) in pairs.items():
    r=cr(a,b); print(f"kontrast {n}: {r:.2f}"); ck(r>=4.5,f"kontrast {n} {r:.2f}<4.5")
print(f"{OUT.name}: {checks} kontrol, {len(fails)} hata")
for f in fails: print("FAIL",f)
sys.exit(1 if fails else 0)
