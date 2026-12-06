#!/usr/bin/env python3
"""Statik site üreticisi. Yalnız Python standart kütüphanesi; JS yok, izleme yok.

  python3 build.py            -> YAYIN modu: eksik ayar/yer tutucu varsa DURUR, çıktı docs/ (GitHub Pages kaynağı)
  python3 build.py --preview  -> ÖNİZLEME: örnek değerlerle preview/ dizinine (git dışı), ekran görüntüleri için

Ayarlar: src/site.json (geliştirici, iletişim, telif yılı, base_url) ve src/apps/<id>/app.json.
"""
import html, json, re, shutil, sys, pathlib

R = pathlib.Path(__file__).resolve().parent
SRC = R / "src"
PREVIEW = "--preview" in sys.argv
OUT = R / ("preview" if PREVIEW else "docs")

SITE = json.loads((SRC / "site.json").read_text())
I18N = json.loads((SRC / "i18n.json").read_text())
LANGS = SITE["languages"]
DEF = SITE["default_language"]
APPS = [json.loads(p.read_text()) for p in sorted((SRC / "apps").glob("*/app.json"))]

if PREVIEW:  # yalnız yerel önizleme; yayın modunda KULLANILMAZ
    SITE.setdefault("_p", True)
    for k, v in {"developer_name": "Studio Name", "contact_email": "contact@example.com",
                 "base_url": "https://example.github.io"}.items():
        SITE[k] = SITE.get(k) or v

PREVIEW_DATE = {"en": "to be set at publication", "tr": "yayın sırasında belirlenecek"}  # yalnız önizleme

errors = []
if not PREVIEW:
    for k in ("developer_name", "contact_email", "base_url", "privacy_effective_date"):
        if not SITE.get(k):
            errors.append(f"site.json: '{k}' boş (kullanıcı onaylı değer gerekli)")
    if not SITE.get("privacy_approved"):
        errors.append("site.json: privacy_approved=false (gizlilik politikaları kullanıcı incelemesinden geçmedi)")
if errors:
    print("YAYIN BUILD'İ DURDURULDU:\n - " + "\n - ".join(errors)); sys.exit(2)

if OUT.name in ("docs", "preview") and OUT.parent == R and OUT.exists():
    shutil.rmtree(OUT)  # eski dosya kalmasın (tekrarlanabilir üretim)

BASE = (SITE.get("base_url") or "").rstrip("/")
PREFIX = "/" + SITE.get("site_prefix", "chilipir").strip("/")  # tüm sayfalar bu alt yol altında; kökte yalnızca app-ads.txt
DEV = SITE["developer_name"]
MAIL = SITE["contact_email"]
YEAR = SITE["copyright_year"]
E = html.escape


def url(lang, *parts):
    p = PREFIX + "/" + "/".join([lang] + [x for x in parts if x]) + "/"
    return p


def L(d, lang):
    return d[lang]


def layout(lang, title, desc, body, alt_path, canonical_path, page_class="", noindex=False):
    t = I18N[lang]
    other = [x for x in LANGS if x != lang][0]
    nav = (f'<a href="{url(lang, "apps", APPS[0]["id"], "support")}">{t["support"]}</a><a href="{url(lang, "apps", APPS[0]["id"], "privacy")}">{t["privacy"]}</a>'
           f'<a href="{alt_path[other]}" lang="{other}" hreflang="{other}" class="lang">{I18N[other]["lang_name"]}</a>')
    alts = "".join(f'<link rel="alternate" hreflang="{x}" href="{BASE}{alt_path[x]}">' for x in LANGS) if BASE else ""
    canon = f'<link rel="canonical" href="{BASE}{canonical_path}">' if BASE else ""
    robots = '<meta name="robots" content="noindex,nofollow">'  # arama motorlarında çıkmasın (kullanıcı kararı); noindex bayrağı artık hepsi için
    return f'''<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><meta name="theme-color" content="#331409">{robots}{canon}{alts}
<link rel="stylesheet" href="{PREFIX}/style.css"><link rel="icon" type="image/png" href="{PREFIX}/assets/chilipir-icon.png"><link rel="apple-touch-icon" href="{PREFIX}/assets/apple-touch-icon.png"></head>
<body class="{page_class}"><a class="skip" href="#main">{t["skip"]}</a>
<header><div class="bar"><a class="brand" href="{url(lang)}">{E(APPS[0]["name"])}</a><nav aria-label="{E(t["nav"])}">{nav}</nav></div></header>
<main id="main">{body}</main>
<footer><div class="bar"><span></span><span><a href="{url(lang, "apps", APPS[0]["id"], "privacy")}">{t["privacy"]}</a> · <a href="mailto:{E(MAIL)}">{E(MAIL)}</a></span></div></footer></body></html>'''


def md_to_html(md):
    out, ul = [], False
    def inline(s):
        s = E(s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        return re.sub(r"(https?://[^\s<)]+[^\s<).,;:])", r'<a href="\1" rel="noopener">\1</a>', s)
    for line in md.splitlines():
        if not line.strip():
            if ul: out.append("</ul>"); ul = False
            continue
        if line.startswith("# "): out.append(f"<h1>{inline(line[2:])}</h1>")
        elif line.startswith("## "): out.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.startswith("- "):
            if not ul: out.append("<ul>"); ul = True
            out.append(f"<li>{inline(line[2:])}</li>")
        else:
            if ul: out.append("</ul>"); ul = False
            out.append(f"<p>{inline(line)}</p>")
    if ul: out.append("</ul>")
    return "\n".join(out)


ROOT_FILES = ("app-ads.txt", "robots.txt", "404.html", ".nojekyll")


def write(rel, content):
    p = OUT / (rel if rel in ROOT_FILES else PREFIX.lstrip("/") + "/" + rel)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)


def alt(*parts):
    return {x: url(x, *parts) for x in LANGS}


def badge(app, lang):
    """App Store bağlantısı yalnız açıkça etkinleştirilince; aksi hâlde yayın durumu hakkında hiçbir şey yazılmaz."""
    if not app.get("app_store_link_enabled"):
        return ""
    href = f'https://apps.apple.com/app/id{app["app_store_id"]}'
    return f'<p><a class="btn" href="{E(href)}" rel="noopener">{I18N[lang]["store_link"]}</a></p>'


def app_card(app, lang):
    t = I18N[lang]
    return (f'<article class="card app"><img src="{PREFIX}/{app["icon"]}" width="96" height="96" alt="{E(app["name"])} icon">'
            f'<div><h2><a href="{url(lang, "apps", app["id"])}">{E(app["name"])}</a></h2><p>{E(L(app["tagline"], lang))}</p>'
            f'<p class="muted">{E(L(app["summary"], lang))}</p>{badge(app, lang)}</div></article>')


for lang in LANGS:
    t = I18N[lang]
    # Uygulamalar
    body = f'<h1>{t["apps_title"]}</h1><p class="lead">{t["apps_lead"]}</p>' + "".join(app_card(a, lang) for a in APPS)
    write(f"{lang}/apps/index.html", layout(lang, f'{t["apps_title"]} – {DEV}', t["apps_lead"], body, alt("apps"), url(lang, "apps")))
    for app in APPS:
        aid, name = app["id"], app["name"]
        feats = "".join(f"<li><h3>{E(h)}</h3><p>{E(d)}</p></li>" for h, d in L(app["features"], lang))
        notes = "".join(f"<li>{E(n)}</li>" for n in L(app["notes"], lang))
        body = (f'<section class="hero app-hero"><img src="{PREFIX}/{app["icon"]}" width="128" height="128" alt="{E(name)} icon">'
                f'<div><h1>{E(name)}</h1><p class="lead">{E(L(app["tagline"], lang))}</p>{badge(app, lang)}</div></section>'
                f'<section><p>{E(L(app["lead"], lang))}</p></section>'
                f'<section><h2>{t["features"]}</h2><ul class="features">{feats}</ul></section>'
                f'<section><h2>{t["good_to_know"]}</h2><ul>{notes}</ul><p>{E(L(app["languages"], lang))}</p></section>'
                f'<section class="links"><a class="btn alt" href="{url(lang, "apps", aid, "support")}">{t["support"]}</a> '
                f'<a class="btn alt" href="{url(lang, "apps", aid, "privacy")}">{t["privacy"]}</a></section>')
        write(f"{lang}/apps/{aid}/index.html", layout(lang, f'{name} – {L(app["tagline"], lang)}', L(app["summary"], lang), body, alt("apps", aid), url(lang, "apps", aid)))
        if aid == APPS[0]["id"]:  # ana sayfa = tek uygulamanın sayfası (geliştirici tanıtımı yok)
            write(f"{lang}/index.html", layout(lang, f'{name} – {L(app["tagline"], lang)}', L(app["summary"], lang), body, alt(), url(lang)))
        # Destek
        faq = "".join(f"<details><summary>{E(q)}</summary><p>{E(a)}</p></details>" for q, a in L(app["faq"], lang))
        topics = "".join(f"<li>{E(x)}</li>" for x in t["topic_list"])
        body = (f'<h1>{E(name)} – {t["support_title"]}</h1><p class="lead">{t["support_lead"]}</p>'
                f'<section class="card"><h2>{t["contact"]}</h2><p><a class="btn" href="mailto:{E(MAIL)}?subject={E(name)}">{t["email_us"]}: {E(MAIL)}</a></p>'
                f'<p>{t["topics"]}:</p><ul>{topics}</ul></section><section><h2>{t["faq"]}</h2>{faq}</section>'
                f'<p><a href="{url(lang, "apps", aid)}">← {t["back_to"]} {E(name)}</a> · <a href="{url(lang, "apps", aid, "privacy")}">{t["privacy"]}</a></p>')
        write(f"{lang}/apps/{aid}/support/index.html", layout(lang, f'{name} – {t["support_title"]}', t["support_lead"], body, alt("apps", aid, "support"), url(lang, "apps", aid, "support")))
        # Gizlilik
        md = (SRC / "apps" / aid / f"privacy.{lang}.md").read_text()
        la = f"\n{SITE['legal_address']}" if SITE.get("legal_address") else ""
        vals = {"developer_name": DEV, "contact_email": MAIL, "privacy_effective_date": SITE["privacy_effective_date"], "legal_address_suffix": f" · {SITE['legal_address']}" if SITE.get("legal_address") else ""}
        for k, v in vals.items():
            md = md.replace("{{" + k + "}}", PREVIEW_DATE[lang] if v is None else v)
        if "{{" in md or re.search(r"\[[^\]]+\]", md):
            if not PREVIEW:
                print("YAYIN BUILD'İ DURDURULDU: gizlilik metninde çözülmemiş yer tutucu", aid, lang); sys.exit(2)
        body = f'<article class="policy">{md_to_html(md)}</article><p><a href="{url(lang, "apps", aid, "support")}">{t["support"]}</a></p>'
        write(f"{lang}/apps/{aid}/privacy/index.html", layout(lang, f'{name} – {t["privacy"]}', f'{name} {t["privacy"]}', body, alt("apps", aid, "privacy"), url(lang, "apps", aid, "privacy")))

# Kök: dil seçici
root = f'''<!DOCTYPE html><html lang="{DEF}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(APPS[0]["name"])}</title>
<meta name="description" content="{E(L(APPS[0]["summary"], DEF))}"><meta name="theme-color" content="#331409"><meta name="robots" content="noindex,nofollow"><link rel="stylesheet" href="{PREFIX}/style.css"><link rel="icon" type="image/png" href="{PREFIX}/assets/chilipir-icon.png"></head>
<body class="chooser"><main id="main"><h1>{E(APPS[0]["name"])}</h1><p>{"".join(f'<a class="btn" href="{url(x)}" lang="{x}">{I18N[x]["lang_name"]}</a> ' for x in LANGS)}</p></main></body></html>'''
write("index.html", root)
write("404.html", f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>404 – Page not found</title><meta name="description" content="Page not found."><meta name="robots" content="noindex,nofollow"><meta name="theme-color" content="#331409"><style>body{{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#331409;color:#fef0db;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;text-align:center}}h1{{font-size:3rem;margin:0 0 .5rem;color:#fcc238}}p{{margin:0;color:#fef0db}}</style></head><body><main id="main"><h1>404</h1><p>Page not found.</p></main></body></html>''')  # kökte nötr 404: ad/e-posta/bağ yok
write("app-ads.txt", "\n".join(SITE["admob_app_ads_lines"]) + "\n")
write("robots.txt", "User-agent: *\nAllow: /\n")  # Disallow yok: AdMob app-ads.txt tarayıcısı ve noindex meta okunabilsin; sitemap yok
for p in (SRC / "static").rglob("*"):
    if p.is_file():
        rel = p.relative_to(SRC / "static"); d = OUT / (rel if rel.name == ".nojekyll" else pathlib.Path(PREFIX.lstrip("/")) / rel); d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, d)
print(("ÖNİZLEME" if PREVIEW else "YAYIN"), "üretildi ->", OUT.name, "|", sum(1 for _ in OUT.rglob("*.html")), "html")
