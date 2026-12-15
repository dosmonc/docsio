#!/usr/bin/env python3
"""Build static, HTML-first RankOps docs from the existing Docsio Markdown repo.
Run: python -m pip install -r requirements.txt && python cloudflare-build.py
Cloudflare Pages: Build command above; output directory: dist.
"""
from pathlib import Path
from html import escape
from urllib.parse import quote
from datetime import date
import json
import re
import shutil
import xml.etree.ElementTree as ET
import mistune

ROOT = Path(__file__).parent
OUT = ROOT / "dist"
DOMAIN = "https://docs.rankops.net"
STAMP = "2026-12-15"
PARSER = mistune.create_markdown(plugins=["table", "strikethrough", "url", "task_lists"])

GROUPS = [
    ("Company", ["docs/company/current-services", "docs/company/agency-partners"]),
    ("Getting Started", ["docs/getting-started/what-is-geo",
                         "docs/getting-started/how-ai-cites",
                         "docs/getting-started/three-layer-method"]),
    ("Core Concepts", ["docs/core-concepts/seo-aeo-geo",
                       "docs/core-concepts/visibility-scorecard",
                       "docs/core-concepts/entity-signals",
                       "docs/core-concepts/citation-consistency",
                       "docs/core-concepts/neighborhood-pages","docs/core-concepts/ai-data-plumbing"]),
    ("Platforms", ["docs/platforms/chatgpt-readiness",
                   "docs/platforms/perplexity-citations",
                   "docs/platforms/google-ai-overviews","docs/platforms/apple-intelligence"]),
    ("Implementation", ["docs/implementation/schema-markup",
                        "docs/implementation/review-engineering",
                        "docs/implementation/citation-cleanup"]),
    ("Research", ["docs/research/measurement-is-not-diagnosis"]),
    ("Resources", ["docs/resources/checklist", "docs/resources/faq"])
]
OVERRIDES = json.loads((ROOT / "migration" / "overrides.json").read_text(encoding="utf-8"))
OUT.mkdir(parents=True, exist_ok=True)
pages = {}
for p in (ROOT / "docs").rglob("*"):
    if p.suffix not in (".md", ".mdx") or p.name.startswith("_"):
        continue
    slug = "docs/" + str(p.relative_to(ROOT / "docs").with_suffix("")).replace("\\", "/")
    raw = p.read_text(encoding="utf-8")
    front = {}
    if raw.startswith("---\n"):
        match = re.match(r"^---\s*\n(.*?)\n---\s*\n", raw, re.S)
        if match:
            for line in match.group(1).splitlines():
                if ":" in line and not line.startswith(" "):
                    k, v = line.split(":", 1)
                    front[k.strip()] = v.strip().strip('"').strip("'")
            raw = raw[match.end():]
    pages[slug] = {
        "slug": slug,
        "title": front.get("title", slug.rsplit("/", 1)[-1].replace("-", " ").title()),
        "description": front.get("description", ""),
        "markdown": raw,
        "migrated": False
    }
# Override key is the exact path without leading or trailing slash.
for slug, item in OVERRIDES.items():
    if slug not in pages:
        pages[slug] = {"slug": slug, "title": "", "description": "", "markdown": "", "migrated": True}
    pages[slug].update(item)
    pages[slug]["migrated"] = True

# Preserve Docsio category URLs that old pages link to.
for label, entries in GROUPS:
    category_slug = "docs/category/" + label.lower().replace(" ", "-")
    links = ["- [" + pages[s]["title"] + "](" + "/" + s + ")" for s in entries if s in pages]
    pages[category_slug] = {
        "slug": category_slug,
        "title": label,
        "description": "RankOps " + label.lower() + " documentation, concepts and implementation references.",
        "markdown": "Browse RankOps documentation in the " + label.lower() + " category.\n\n" + "\n".join(links),
        "migrated": True
    }

pages[""] = {
    "slug": "",
    "title": "RankOps Documentation",
    "description": "RankOps documentation for website engineering, SEO, AEO, GEO, entity identity, AI search measurement, and the Moncrieff Method.",
    "markdown": OVERRIDES["docs/intro"]["markdown"],
    "migrated": True
}

# Existing Docsio documents sometimes contain directives not supported by plain Markdown.
def clean_md(s):
    s = re.sub(r"(?m)^:::(?:tip|note|warning|info)\s*$", "\n> **Technical note:**", s)
    s = re.sub(r"(?m)^:::\s*$", "\n", s)
    s = s.replace("https://docs.rankops.net/docs/", "/docs/")
    return s

def slug_url(slug):
    return "/" + slug if slug else "/"

def safe_article(s):
    return PARSER(clean_md(s))

def nav_html(current):
    groups = []
    home = '<a class="brand" href="/"><span class="brand-mark">R</span><span>RankOps <small>Documentation</small></span></a>'
    for label, slugs in GROUPS:
        links = []
        for key in slugs:
            p = pages.get(key)
            if not p:
                continue
            css = ' class="active"' if key == current else ""
            links.append('<a' + css + ' href="' + slug_url(key) + '">' + escape(p["title"]) + '</a>')
        groups.append('<div class="nav-group"><div class="nav-heading">' + label +
                      '</div>' + "".join(links) + '</div>')
    return home + '<a class="nav-home" href="/">Overview</a>' + "".join(groups)

def breadcrumbs(slug, title):
    if not slug:
        return ""
    path = slug.split("/")
    label = path[1].replace("-", " ").title() if len(path) >= 3 else "Documentation"
    return '<div class="crumb"><a href="/">Docs</a> <span>/</span> ' + escape(label) + ' <span>/</span> ' + escape(title) + '</div>'

def strip_text(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", safe_article(s))).strip()

def html_page(p):
    slug, title, desc = p["slug"], p["title"], p["description"]
    canonical = DOMAIN + ("/" if slug == "docs/intro" else slug_url(slug))
    title_tag = title + " | RankOps Docs" if slug else "RankOps Documentation | SEO, AEO, GEO & Entity Engineering"
    text_body = safe_article(p["markdown"])
    if slug:
        head = '<h1>' + escape(title) + '</h1>'
        status = ('<p class="updated">Updated December 15, 2026 · RankOps reference</p>' if p["migrated"]
                 else '<aside class="notice">Legacy technical reference retained at its original URL. Some historical local-GEO examples and platform descriptions may be dated. Methods do not guarantee AI citations, recommendations, search rankings or sales. <a href="/docs/getting-started/three-layer-method">See the current Moncrieff Method.</a></aside>')
    else:
        head, status = "", ""
    schema = {
        "@context":"https://schema.org",
        "@type":"TechArticle" if slug else "WebPage",
        "headline":title,
        "description":desc,
        "url":canonical,
        "author":{"@type":"Person","name":"Tyler Moncrieff","url":"https://rankops.net/about/"},
        "publisher":{"@type":"Organization","name":"RankOps","url":"https://rankops.net/"}
    }
    if p["migrated"]:
        schema["dateModified"] = STAMP
    sidebar = nav_html(slug)
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>""" + escape(title_tag) + """</title>
<meta name="description" content='""" + escape(desc, quote=True) + """'>
<link rel="canonical" href='""" + escape(canonical, quote=True) + """'>
<meta property="og:type" content="article"><meta property="og:title" content='""" + escape(title_tag, quote=True) + """'>
<meta property="og:url" content='""" + escape(canonical, quote=True) + """'>
<link rel="stylesheet" href="/assets/style.css">
<script type="application/ld+json">""" + json.dumps(schema, ensure_ascii=False).replace("</", "<\\/") + """</script></head>
<body>
<header class="mobilebar"><a href="/">RANKOPS / DOCS</a><button type="button" id="nav-toggle" aria-controls="sidebar" aria-expanded="false">Menu</button></header>
<div class="layout"><aside class="sidebar" id="sidebar"><nav aria-label="Documentation">""" + sidebar + """</nav></aside>
<main id="main"><div class="topline"><span>Docs / 2026</span><a href="https://rankops.net/">RankOps.net ↗</a></div>
<div class="search-wrap"><label for="site-search">Find a topic</label><input id="site-search" autocomplete="off" placeholder="Search SEO, AEO, GEO, schema, entity identity...">
<div id="search-results" hidden></div></div>
<article>""" + breadcrumbs(slug, title) + head + status + text_body + """</article>
<footer><p>RankOps · Tyler Moncrieff · Charlotte, North Carolina</p><p>Research, methods, and examples are educational. No AI citation or ranking guarantee.</p>
<a href="https://rankops.net/pricing/">Current services</a> · <a href="https://rankops.net/agencies/">Agency partners</a></footer></main></div>
<script src="/assets/site.js" defer></script></body></html>"""

# HTML-first pages. No JS is required to read any document.
for slug, p in pages.items():
    target = OUT / (slug + ".html" if slug else "index.html")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html_page(p), encoding="utf-8")

assets = OUT / "assets"
assets.mkdir(exist_ok=True)
(assets / "style.css").write_text(r"""
:root{color-scheme:dark;--bg:#090d16;--panel:#111827;--line:#263448;--text:#e9f3f0;--muted:#9aaeb8;--accent:#7ae4b5}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font:16px/1.75 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--text)}
a{color:var(--accent);text-underline-offset:3px}.layout{display:grid;grid-template-columns:280px minmax(0,1fr);min-height:100vh}
.sidebar{border-right:1px solid var(--line);background:#0c1320;padding:28px 20px;height:100vh;position:sticky;top:0;overflow-y:auto}
.brand{display:flex;gap:12px;align-items:center;font-size:20px;font-weight:800;text-decoration:none;color:var(--text);line-height:1.05;margin-bottom:25px}
.brand small{display:block;color:var(--muted);font-size:12px;font-weight:500;letter-spacing:.06em;text-transform:uppercase;margin-top:7px}
.brand-mark{width:36px;height:36px;border:2px solid var(--accent);border-radius:50%;display:grid;place-items:center;color:var(--accent)}
.nav-home,.nav-group a{display:block;text-decoration:none;padding:7px 12px;border-radius:8px;color:#c1cbd3;font-size:13px;line-height:1.45}
.nav-group{margin:16px 0}.nav-heading{font-size:11px;letter-spacing:.1em;text-transform:uppercase;font-weight:800;color:#82959d;padding:6px 12px}
.nav-group a.active,.nav-group a:hover,.nav-home:hover{background:#1e3436;color:var(--accent)}
main{max-width:1050px;width:100%;padding:26px 6vw 70px}.topline{display:flex;justify-content:space-between;gap:12px;color:#94a7ab;font-size:12px;text-transform:uppercase;letter-spacing:.1em}
.search-wrap{position:relative;margin:34px 0 38px;max-width:700px}.search-wrap label{display:block;font-size:12px;letter-spacing:.05em;color:var(--muted);margin-bottom:7px}
#site-search{width:100%;border:1px solid #334956;background:#141f2d;color:white;border-radius:10px;padding:13px 16px;font:inherit;font-size:14px}
#site-search:focus{outline:2px solid var(--accent)}#search-results{position:absolute;z-index:10;top:100%;width:100%;background:#16212b;border:1px solid var(--line);box-shadow:0 12px 24px #0008;max-height:350px;overflow:auto}
#search-results a{display:block;padding:9px 14px;text-decoration:none;border-bottom:1px solid var(--line)}#search-results a:hover{background:#223b3a}
article{max-width:820px}article h1{font-size:clamp(2rem,4.4vw,3.2rem);line-height:1.16;letter-spacing:-.035em;margin:15px 0 20px}
article h2{font-size:1.55rem;line-height:1.25;margin:44px 0 12px}article h3{font-size:1.22rem;margin:25px 0 8px}
article p,article li{color:#c6d3d6}article strong{color:#edf7f6}article a{overflow-wrap:anywhere}
article ul,article ol{padding-left:26px}article li{margin-bottom:8px}
article blockquote,.notice{border-left:3px solid var(--accent);background:#13282a;padding:10px 17px;margin:20px 0;color:#c9d7d7;border-radius:0 8px 8px 0}
article pre{overflow-x:auto;border:1px solid var(--line);background:#060b12;padding:20px;border-radius:9px;font-size:13px;line-height:1.6}
article code{background:#1b2c37;padding:2px 5px;border-radius:4px;font-size:.88em}
article pre code{background:none;padding:0}article table{border-collapse:collapse;width:100%;display:block;overflow:auto;font-size:14px}
article th,article td{border:1px solid #2b3b4b;padding:9px 12px;text-align:left;min-width:120px}article th{background:#1c2e3c}
article hr{border:0;border-top:1px solid var(--line);margin:35px 0}
.crumb,.updated{color:var(--muted);font-size:12px}.crumb span{padding:0 5px}footer{margin-top:65px;border-top:1px solid var(--line);padding-top:20px;font-size:13px;color:#94a8ad}
footer p{margin:4px 0}.mobilebar{display:none}
@media(max-width:850px){.layout{display:block}.mobilebar{display:flex;position:sticky;top:0;z-index:30;background:#0b1421;border-bottom:1px solid var(--line);padding:10px 16px;justify-content:space-between;align-items:center}
.mobilebar a{font-weight:800;text-decoration:none}.mobilebar button{background:#1c3535;border:1px solid var(--accent);color:var(--accent);padding:6px 14px;border-radius:8px}
.sidebar{display:none;position:fixed;z-index:20;top:50px;bottom:0;width:min(330px,90vw);height:auto;box-shadow:15px 0 30px #0008}
.sidebar.open{display:block}main{padding:22px 22px 70px}.topline{font-size:11px}article h1{margin-top:18px}}
""", encoding="utf-8")
search_items = [{"title":p["title"],"url":slug_url(slug),"description":p["description"]} for slug,p in pages.items() if slug]
(assets / "site.js").write_text("const DOCS="+json.dumps(search_items, ensure_ascii=False)+";\n"+r"""
const input=document.getElementById("site-search"),results=document.getElementById("search-results");
input?.addEventListener("input",()=>{const term=input.value.trim().toLowerCase();results.textContent="";
if(term.length<2){results.hidden=true;return}
const hits=DOCS.filter(x=>(x.title+" "+x.description).toLowerCase().includes(term)).slice(0,12);
for(const x of hits){const a=document.createElement("a");a.href=x.url;a.textContent=x.title;results.append(a)}
if(!hits.length){const p=document.createElement("p");p.textContent="No matching page titles. Try a shorter term.";results.append(p)}
results.hidden=false});
document.addEventListener("click",e=>{if(!e.target.closest(".search-wrap"))results.hidden=true});
const toggle=document.getElementById("nav-toggle"),sidebar=document.getElementById("sidebar");
toggle?.addEventListener("click",()=>{const open=sidebar.classList.toggle("open");toggle.setAttribute("aria-expanded",String(open))});
""", encoding="utf-8")
(OUT / "_headers").write_text("/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n", encoding="utf-8")
(OUT / "_redirects").write_text("/moncrieff-method /docs/getting-started/three-layer-method 301\n/moncrieff-method/ /docs/getting-started/three-layer-method 301\n", encoding="utf-8")
(OUT / "robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+DOMAIN+"/sitemap.xml\n", encoding="utf-8")
urls = [DOMAIN + slug_url(s) for s in sorted(pages)]
sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(
    '<url><loc>'+escape(u)+'</loc></url>' for u in urls) + '</urlset>'
(OUT / "sitemap.xml").write_text(sitemap, encoding="utf-8")
(OUT / "llms.txt").write_text("# RankOps Documentation\n\n> Documentation for RankOps, an AI search and website engineering agency in Charlotte, North Carolina.\n\n- [Moncrieff Method]("+DOMAIN+"/docs/getting-started/three-layer-method)\n- [SEO, AEO, GEO]("+DOMAIN+"/docs/core-concepts/seo-aeo-geo)\n- [Measurement Is Not Diagnosis]("+DOMAIN+"/docs/research/measurement-is-not-diagnosis)\n- [Current services]("+DOMAIN+"/docs/company/current-services)\n", encoding="utf-8")
print("Built", len(pages), "HTML pages at", OUT)
