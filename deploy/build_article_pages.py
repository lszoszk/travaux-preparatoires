"""One plain page per article of the UDHR, the ICCPR and the ICESCR, for search engines and readers who come from them.

    python3 deploy/build_article_pages.py        # writes site/article/ and site/sitemap.xml

Needs data/travaux.sqlite3 (TRAVAUX_DB), so it runs on the laptop and its output is committed. A page holds facts and links
(drafts, meetings, delegations, amendments), not the text of the records: that stays behind the API, and its OCR needs
checking against the UN's scan. Articles without a speech in the records get no page (ICCPR 52 and 53).
"""
import html
import json
import shutil
import sys
from datetime import date
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "api"))
import server  # noqa: E402

URL = "https://lszoszk.github.io/travaux-preparatoires/"
CHANGED = "2027-01-01"   # last change to the pages (the sitemap's lastmod)
NAMES = {"UDHR": "Universal Declaration of Human Rights", "ICCPR": "International Covenant on Civil and Political Rights",
         "ICESCR": "International Covenant on Economic, Social and Cultural Rights"}
COUNT = ("<script>(function(){if(navigator.doNotTrack==='1'||window.doNotTrack==='1')return;var s=document.createElement('script');s.async=true;"
         "s.src='https://gc.zgo.at/count.js';s.dataset.goatcounter='https://lszoszk.goatcounter.com/count';document.head.appendChild(s);})();</script>")
CSS = """body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 var(--body)}
main,header{max-width:900px;margin:0 auto;padding:0 18px}header{padding-top:14px;font-size:14px}header a{margin-right:16px}
a{color:var(--accent)}h1{font:600 30px/1.2 var(--display);margin:22px 0 6px}h2{font:600 21px/1.3 var(--display);margin:32px 0 8px}
.sub,footer,caption{color:var(--ink-3);font-size:14px}blockquote{margin:16px 0;padding:10px 16px;border-left:3px solid var(--accent-edge);background:var(--paper-2);white-space:pre-line}
.go{display:inline-block;margin:6px 0;padding:9px 14px;background:var(--accent);color:var(--paper);text-decoration:none;border-radius:4px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;vertical-align:top;padding:6px 10px 6px 0;border-bottom:1px solid var(--rule-soft)}
td.d{white-space:nowrap}li{margin:3px 0}footer{margin:40px 0 30px;border-top:1px solid var(--rule);padding-top:12px}
@media(max-width:640px){tr{display:block;padding:8px 0;border-bottom:1px solid var(--rule-soft)}tr:has(th){display:none}td{display:inline;border:0;padding:0 8px 0 0}
td.w{display:block}td[data-u]::after{content:" " attr(data-u)}td[data-u]{color:var(--ink-3)}td.a::before{content:"Article "}}
"""


def esc(s) -> str:
    return html.escape(str(s), quote=True)


SCANS = {r["symbol"]: r["pdf_url"] or "https://digitallibrary.un.org/search?ln=en&p=" + quote(r["symbol"])
         for r in server.rows("SELECT symbol, pdf_url FROM documents")}


def un(symbol) -> str:
    """The symbol with a link to the scan. Documents outside the corpus stay without one: the UN does not serve most of
    them, and undocs.org answers 200 for any symbol, so a dead link would not show."""
    return f'<a href="{esc(SCANS[symbol])}">{esc(symbol)}</a>' if symbol in SCANS else esc(symbol)


def day(iso) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%B %Y}"


def num(n, one, many="") -> str:
    return f"{n:,} {one if n == 1 else many or one + 's'}"


def page(path, title, desc, body, node, cite="") -> str:
    up = "../" * path.count("/")
    ld = json.dumps({"@context": "https://schema.org", "@graph": [node]}, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{URL}{path}">
<meta property="og:type" content="article"><meta property="og:site_name" content="UN Travaux Préparatoires">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{URL}{path}"><meta property="og:image" content="{URL}assets/social-card.png">
<meta name="twitter:card" content="summary_large_image">
{cite}<link rel="icon" type="image/svg+xml" href="{up}assets/favicon.svg">
<link rel="stylesheet" href="{up}assets/tokens.css"><link rel="stylesheet" href="{up}article/article.css">
<script type="application/ld+json">{ld}</script>
</head>
<body>
<header><a href="{up}">UN Travaux Préparatoires</a><a href="{up}article/">All articles</a></header>
<main>
{body}
<footer>The link between a speech and an article is made by machine from the records and checked on samples (about 95% right). Check the UN document before you cite it. Independent of the United Nations. Part of <a href="https://lszoszk.github.io/humanrights/">Human Rights Law as Data</a>.<br>Cite as: Szoszkiewicz, Ł. (2026). UN Travaux Préparatoires [Database]. Adam Mickiewicz University. {URL}{path}</footer>
</main>
{COUNT}
</body>
</html>
"""


def article_page(inst, n, a, near) -> tuple[str, str]:
    path, name = f"article/{inst.lower()}-{n}/", f"Article {n} {inst}"
    meetings = [m for m in a["meetings"] if m["speeches"]]
    speeches, years = sum(m["speeches"] for m in meetings), [m["meeting_date"][:4] for m in meetings]
    span = years[0] if years[0] == years[-1] else f"{years[0]}–{years[-1]}"
    drafts = a["evolution"][:-1]
    votes = {}
    for d in a["decisions"]:
        votes[d["symbol"]] = votes.get(d["symbol"], 0) + 1
    other = [m for m in a["meetings"] if not m["speeches"]]
    moved = [m for m in a["amendments"] if m["proposers"]]
    app = f"../../#view=article&amp;i={inst}&amp;n={n}"
    title = f"{name}, travaux préparatoires: {a['title']}"
    desc = (f"Drafting history of {name} ({a['title']}): {num(len(drafts), 'earlier draft')}, "
            f"{num(len(meetings), 'meeting')} and {num(speeches, 'speech', 'speeches')}, {span}, with links to the UN records.")
    rows = "".join(f"<tr><td class=d>{day(m['meeting_date'])}</td><td class=d>{un(m['symbol'])}</td><td class=w>{esc(m['body'])}</td><td data-u={'speech' if m['speeches'] == 1 else 'speeches'}>{m['speeches']}</td>"
                   f"<td data-u={'decision' if votes.get(m['symbol']) == 1 else 'decisions'}>{votes.get(m['symbol'], 0)}</td><td class=w>{esc(', '.join(m['delegations']))}</td></tr>" for m in meetings)
    body = f"""<h1>{esc(name)}: {esc(a['title'])}</h1>
<p class="sub">Travaux préparatoires (drafting history) · {NAMES[inst]}</p>
<blockquote>{esc(a['final_text'])}</blockquote>
<p>The article was discussed at {num(len(meetings), 'recorded meeting')} between {day(meetings[0]['meeting_date'])} and {day(meetings[-1]['meeting_date'])}, in {num(speeches, 'speech', 'speeches')}. {num(len(a['delegations']), 'delegation or other participant', 'delegations or other participants')} took the floor.</p>
<p><a class="go" href="{app}">Read the speeches, drafts and votes on {esc(name)}</a></p>
"""
    if drafts:
        body += "<h2>Earlier drafts</h2><div class=scroll><table><tr><th>Date</th><th>Draft</th><th>Article then</th><th>UN document</th></tr>" + "".join(
            f"<tr><td class=d>{esc(d['date'])}</td><td class=w>{esc(d['label'])}</td><td class=a>{esc(d['draft_article'])}</td><td class=d>{un(d['symbol'])}</td></tr>" for d in drafts) + "</table></div>\n"
    body += ("<h2>Meetings</h2><div class=scroll><table><tr><th>Date</th><th>Record</th><th>Body</th><th>Speeches</th><th>Decisions</th><th>Who spoke, most active first</th></tr>"
             f"{rows}</table></div>\n")
    if moved:
        body += "<h2>Amendments and proposals</h2><ul>" + "".join(f"<li>{un(m['symbol'])}: {esc(', '.join(m['proposers']))}</li>" for m in moved) + "</ul>\n"
    if other:
        body += "<h2>Reports, drafts and other documents</h2><p>" + " · ".join(un(m["symbol"]) for m in other) + "</p>\n"
    body += '<p class="sub">' + " · ".join(f'<a href="../{inst.lower()}-{k}/">Article {k}: {esc(t)}</a>' for k, t in near) + "</p>"
    node = {"@type": "WebPage", "name": title, "description": desc, "url": URL + path, "inLanguage": "en", "dateModified": CHANGED,
            "about": {"@type": "Legislation", "name": f"{name} ({NAMES[inst]})"}, "isPartOf": {"@type": "Dataset", "name": "UN Travaux Préparatoires", "url": URL,
            "description": "Speech-level database of the drafting records of the UDHR, the ICCPR and the ICESCR, 1946–66.", "license": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
            "creator": {"@type": "Person", "name": "Łukasz Szoszkiewicz", "sameAs": "https://orcid.org/0000-0001-6671-2893"}},
            "author": {"@type": "Person", "name": "Łukasz Szoszkiewicz", "sameAs": "https://orcid.org/0000-0001-6671-2893"}}
    # what Zotero saves (`z:` names a Zotero field directly)
    cite = "".join(f'<meta name="{k}" content="{esc(v)}">\n' for k, v in (
        ("z:itemType", "webpage"), ("citation_title", f"Travaux préparatoires of {name}: {a['title']}"), ("citation_author", "Szoszkiewicz, Łukasz"),
        ("z:websiteTitle", "UN Travaux Préparatoires"), ("citation_publication_date", CHANGED.replace("-", "/")), ("citation_language", "en")))
    return path, page(path, title, desc, body, node, cite)


def main():
    out = ROOT / "site" / "article"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    (out / "article.css").write_text(CSS, encoding="utf-8")
    paths, lists = ["article/"], ""
    for inst, last in server.INSTRUMENTS.items():
        arts = {n: server.article(n, inst) for n in range(1, last + 1)}
        arts = {n: a for n, a in arts.items() if any(m["speeches"] for m in a["meetings"])}
        for n, a in arts.items():
            path, text = article_page(inst, n, a, [(k, arts[k]["title"]) for k in (n - 1, n + 1) if k in arts])
            (ROOT / "site" / path).mkdir()
            (ROOT / "site" / path / "index.html").write_text(text, encoding="utf-8")
            paths.append(path)
        lists += f"<h2>{NAMES[inst]} ({inst})</h2><ul>" + "".join(
            f'<li><a href="{inst.lower()}-{n}/">Article {n}</a>: {esc(a["title"])}</li>' for n, a in arts.items()) + "</ul>\n"
    title = "Travaux préparatoires of the UDHR, ICCPR and ICESCR, article by article"
    desc = f"The drafting history of {len(paths) - 1} articles of the Universal Declaration and the two Covenants: earlier drafts, meetings, amendments and UN records, 1946–66."
    (out / "index.html").write_text(page("article/", title, desc, f"<h1>{title}</h1>\n<p>{desc}</p>\n{lists}",
                                         {"@type": "CollectionPage", "name": title, "description": desc, "url": URL + "article/", "inLanguage": "en"}), encoding="utf-8")
    (ROOT / "site" / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url><loc>{{SITE_URL}}</loc><changefreq>monthly</changefreq></url>\n  <url><loc>{{SITE_URL}}llms.txt</loc><changefreq>monthly</changefreq></url>\n"
        + "".join(f"  <url><loc>{{{{SITE_URL}}}}{p}</loc><lastmod>{CHANGED}</lastmod></url>\n" for p in paths) + "</urlset>\n", encoding="utf-8")
    print(f"{len(paths) - 1} article pages, {sum(f.stat().st_size for f in out.rglob('*.html')) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
