#!/usr/bin/env python3
"""Case file report: the FAT audit as a FAT Agent case file.

A single self-contained HTML page in the fatagent.app house style: night
background, manila case papers, rubber stamps, the agent's own artwork, and
the site's typefaces (Bowlby One, Special Elite, Archivo, JetBrains Mono).
It reads well on a phone, on a desktop, and prints to an A4 PDF from any
browser.

Where `editorial_report.py` dresses the audit in the client's brand, this one
is FAT Agent's own report. Use it when the audit is the product: prospects,
internal reviews, and anything shared from FAT HQ.

Usage:
    python scripts/case_file_report.py \
        --scores ./.fat-work/scores.json \
        --sitewide ./.fat-work/sitewide.json \
        --tag-check ./.fat-work/tag_check.json \
        --notes ./.fat-work/case_notes.json \
        --out ./.fat-work/case-file.html

`--notes` is the agent's own layer on top of the scripts (all keys optional):

    {
      "client": "Acme Tyres",
      "prepared_by": "Spruik",
      "case_no": "ACME-0042",
      "verdict": "One sentence the reader should remember.",
      "summary": "Two or three sentences: what is wrong, what it costs.",
      "drop": ["title fragment of a false positive", "..."],
      "reprioritise": {"title fragment": "P3"},
      "extra_findings": [{"priority": "P0", "title": "...", "description": "...",
                          "fix": "...", "module": "availability",
                          "evidence": ["one line per exhibit"]}],
      "stats": [{"value": "400", "label": "pages crawled"}],
      "measured": "What was and was not measured (performance, tracking).",
      "plan": [{"when": "This week", "title": "Stop the bleeding",
                "items": ["...", "..."]}]
    }
"""

import argparse
import base64
import datetime
import html as html_mod
import json
import os
import re
import sys
from urllib.parse import urlparse

PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
PRIORITY_LABEL = {"P0": "Critical", "P1": "High", "P2": "Medium", "P3": "Low"}

MODULE_LABEL = {
    "seo": "SEO",
    "security": "Security",
    "accessibility": "Accessibility",
    "performance": "Performance",
    "sitewide": "Site-wide",
    "tag_check": "Tracking",
    "analytics": "Tracking",
    "ai_search": "AI search",
    "ai_visibility": "AI search",
    "eeat": "Trust",
    "technical_seo": "Technical SEO",
    "crawlability": "Crawlability",
    "content_depth": "Content",
    "google_guidelines": "Google guidelines",
    "links": "Links",
    "ecommerce": "E-commerce",
    "local_seo": "Local SEO",
    "email_deliverability": "Email",
    "dns_infra": "Infrastructure",
    "js_bundle": "JavaScript",
    "i18n": "International",
    "video": "Video",
    "exposed_paths": "Exposed files",
    "availability": "Availability",
    "platform": "Platform",
    "content": "Content",
}

ASSET_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "report"
)

FONTS_URL = (
    "https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;700"
    "&family=Bowlby+One&family=JetBrains+Mono:wght@500&family=Special+Elite"
    "&display=swap"
)


def esc(s) -> str:
    """Escape for HTML. Em dashes become commas: house style, and the single
    biggest tell of machine-written copy."""
    text = str(s if s is not None else "")
    text = re.sub(r"\s*—\s*", ", ", text)
    return html_mod.escape(text)


def rich(s) -> str:
    """Escape, then turn `backticked` spans into <code>."""
    return re.sub(r"`([^`]{1,200})`", r"<code>\1</code>", esc(s))


def asset(name: str) -> str:
    """Bundled artwork as a data URI ('' when the file is missing)."""
    path = os.path.join(ASSET_DIR, name)
    if not os.path.isfile(path):
        return ""
    ext = os.path.splitext(name)[1].lower().lstrip(".")
    mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "svg": "image/svg+xml"}.get(
        ext, f"image/{ext}"
    )
    with open(path, "rb") as f:
        return f"data:{mime};base64,{base64.b64encode(f.read()).decode('ascii')}"


def load_json(path: str):
    if not path:
        return {}
    if not os.path.isfile(path):
        print(f"warning: {path} not found, skipped", file=sys.stderr)
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def collect_findings(scores, sitewide, tag_check, notes) -> list:
    """Every finding from every source, false positives dropped, worst first."""
    pool = []
    for src, default_module in (
        (scores, ""),
        (sitewide, "sitewide"),
        (tag_check, "tag_check"),
    ):
        for f in (src or {}).get("findings") or []:
            if isinstance(f, dict) and f.get("title"):
                item = dict(f)
                item.setdefault("module", default_module)
                if not item.get("module"):
                    item["module"] = item.get("category") or default_module
                pool.append(item)
    drops = [d.lower() for d in (notes.get("drop") or []) if d]
    reprioritise = {
        str(k).lower(): v for k, v in (notes.get("reprioritise") or {}).items()
    }
    out, seen = [], set()
    for f in list(notes.get("extra_findings") or []) + pool:
        if not isinstance(f, dict) or not f.get("title"):
            continue
        title = str(f["title"])
        key = title.lower().strip()
        if key in seen or any(d in key for d in drops):
            continue
        seen.add(key)
        for frag, new_priority in reprioritise.items():
            if frag in key and new_priority in PRIORITY_ORDER:
                f = dict(f, priority=new_priority)
        if f.get("priority") not in PRIORITY_ORDER:
            f = dict(f, priority="P3")
        out.append(f)
    out.sort(key=lambda f: PRIORITY_ORDER[f["priority"]])
    return out


def module_label(f: dict) -> str:
    key = str(f.get("module") or f.get("category") or "").lower()
    return MODULE_LABEL.get(key, key.replace("_", " ").title() or "General")


def tone(score) -> str:
    if score is None:
        return "na"
    if score < 50:
        return "bad"
    if score < 75:
        return "warn"
    return "good"


def category_rows(scores: dict) -> list:
    rows = []
    for key, label in (
        ("seo", "SEO"),
        ("security", "Security"),
        ("accessibility", "Accessibility"),
        ("performance", "Performance"),
    ):
        cat = scores.get(key) or {}
        val = cat.get("score")
        note = ""
        if key == "performance" and cat.get("measured") is False:
            note = "markup estimate, not measured"
        if cat.get("assessed") is False:
            val, note = None, "not assessed"
        rows.append((label, val, note))
    return rows


def site_name(scores: dict, notes: dict) -> str:
    if notes.get("client"):
        return str(notes["client"])
    host = urlparse(scores.get("page_url") or "").netloc
    return host[4:] if host.startswith("www.") else host or "Website"


def default_case_no(host: str, today: datetime.date) -> str:
    letters = re.sub(r"[^A-Za-z]", "", host.split(".")[0]).upper()[:4] or "SITE"
    return f"{letters}-{today.strftime('%y%m%d')}"


CSS = r"""
:root{
  --night:#101319; --asphalt:#1b1f27; --asphalt-2:#252a34; --line:#343a46;
  --manila:#e8d5a3; --manila-2:#c9ae72; --manila-ink:#2b2418; --manila-muted:#5b4d33;
  --stamp:#c8102e; --stamp-soft:#e0314c; --chrome:#d8dce2; --chrome-dim:#9aa1ad;
  --p0:#c8102e; --p1:#c2410c; --p2:#8a5f06; --p3:#5d616b; --good:#2f7d4d;
  --display:"Bowlby One","Arial Black","Helvetica Neue",Impact,sans-serif;
  --type:"Special Elite","Courier New",Courier,monospace;
  --body:"Archivo","Helvetica Neue",Arial,sans-serif;
  --mono:"JetBrains Mono",ui-monospace,Menlo,Consolas,monospace;
  --gutter:clamp(16px,4vw,48px);
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{background:var(--night);color:var(--chrome);font-family:var(--body);font-size:17px;line-height:1.6;margin:0;
  -webkit-print-color-adjust:exact;print-color-adjust:exact}
h1,h2,h3,p,ul,ol,figure{margin:0}
h1,h2,h3{text-wrap:balance;font-weight:400}
a{color:inherit}
code{font-family:var(--mono);font-size:.82em;overflow-wrap:anywhere}
.wrap{max-width:1120px;margin:0 auto;padding-inline:var(--gutter)}
.eyebrow{font-family:var(--type);font-size:15px;letter-spacing:.14em;text-transform:uppercase;color:var(--manila-2)}

/* masthead */
.mast{border-bottom:1px solid var(--line);background:#0c0e13}
.mast .wrap{display:flex;align-items:center;gap:14px;padding-block:10px}
.mast img{width:40px;height:auto;flex:none}
.mast b{font-family:var(--display);font-weight:400;font-size:20px;letter-spacing:.02em;color:var(--chrome);white-space:nowrap}
.mast span{margin-left:auto;font-family:var(--type);font-size:14px;line-height:1.35;color:var(--chrome-dim);text-align:right}
@media screen and (max-width:560px){.mast span{font-size:12.5px}}

/* hero */
.hero{position:relative;overflow:hidden;background:linear-gradient(180deg,var(--night),#0c0e13)}
.hero.scened{background:
  linear-gradient(90deg,rgba(12,14,19,.97) 0%,rgba(12,14,19,.9) 38%,rgba(12,14,19,.4) 72%,rgba(12,14,19,.6) 100%),
  var(--scene) 30% 40%/cover no-repeat,var(--night)}
.hero .wrap{padding-block:clamp(44px,7vw,84px) clamp(48px,7vw,88px);min-height:clamp(420px,48vw,560px);display:flex;flex-direction:column;justify-content:center}
.hero .inner{max-width:660px}
.hero h1{font-family:var(--display);font-size:clamp(40px,6.4vw,84px);line-height:.95;letter-spacing:-.01em;margin:14px 0 20px;color:var(--chrome);overflow-wrap:anywhere}
.hero h1 .red{display:block;color:var(--stamp-soft);font-size:.62em;line-height:1.08;margin-top:.42em;padding-bottom:.06em}
.lede{font-size:clamp(18px,1.6vw,21px);max-width:44ch;color:#c5cad3}
.facts{display:flex;flex-wrap:wrap;gap:10px 28px;margin-top:30px;font-family:var(--type);font-size:15px;color:var(--chrome-dim)}
.facts b{color:var(--chrome);font-family:var(--display);font-weight:400;font-size:24px;margin-right:7px;font-variant-numeric:tabular-nums}
.hero-caption{position:absolute;right:var(--gutter);bottom:22px;background:var(--manila);color:var(--manila-ink);font-family:var(--type);font-size:13px;letter-spacing:.1em;text-transform:uppercase;padding:6px 12px;transform:rotate(-2deg);box-shadow:0 8px 18px rgba(0,0,0,.45)}
@media screen and (max-width:880px){
  .hero.scened{background:linear-gradient(180deg,rgba(12,14,19,.6) 0%,rgba(12,14,19,.82) 45%,rgba(12,14,19,.96) 100%),var(--scene) 62% 18%/auto 115% no-repeat,var(--night)}
  .hero-caption{display:none}
}

section{padding-block:clamp(44px,6.5vw,80px)}
.sec-head{display:grid;gap:10px;max-width:760px;margin-bottom:44px}
.sec-head h2{font-family:var(--display);font-size:clamp(30px,4.2vw,50px);line-height:1;color:var(--chrome)}
.sec-head p{color:#b9bfc9;font-size:18px;max-width:62ch}
.sec-head .eyebrow{color:var(--manila-2);font-size:15px}

/* the verdict paper */
.verdict-sec{background:linear-gradient(180deg,#0c0e13,var(--asphalt) 40%)}
.dossier{display:grid;grid-template-columns:230px 1fr;gap:36px;align-items:start}
.dossier>*{min-width:0}
.dossier-side{display:grid;gap:16px;justify-items:center;text-align:center;position:sticky;top:24px}
.dossier-side img{width:min(100%,190px);height:auto;filter:drop-shadow(0 18px 28px rgba(0,0,0,.55))}
.dossier-side p{font-family:var(--type);font-size:14px;color:var(--chrome-dim);max-width:22ch}
@media screen and (max-width:880px){.dossier{grid-template-columns:1fr}.dossier-side{display:none}}
.paper{position:relative;background:var(--manila);color:var(--manila-ink);padding:clamp(22px,3vw,40px);border-radius:3px;box-shadow:0 20px 40px rgba(0,0,0,.45)}
.paper-head{display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px 16px;align-items:baseline;border-bottom:2px solid var(--manila-ink);padding-bottom:12px;margin-bottom:22px}
.paper-head h3{font-family:var(--display);font-size:clamp(24px,3vw,34px);line-height:1.05}
.case-no{font-family:var(--type);font-size:14px;letter-spacing:.1em;text-transform:uppercase;color:var(--manila-muted)}
.verdict-row{display:grid;grid-template-columns:auto 1fr;gap:clamp(20px,4vw,48px);align-items:center;margin-bottom:26px}
@media screen and (max-width:640px){.verdict-row{grid-template-columns:1fr}}
.grade{display:grid;justify-items:center;gap:10px}
.grade-ring{width:150px;height:150px;border-radius:50%;border:6px solid currentColor;display:grid;place-items:center;transform:rotate(-8deg);
  box-shadow:inset 0 0 0 5px var(--manila),inset 0 0 0 8px currentColor;font-family:var(--display);font-size:86px;line-height:1;mix-blend-mode:multiply}
.grade .of{font-family:var(--type);font-size:15px;letter-spacing:.08em;text-transform:uppercase;color:var(--manila-muted)}
.grade .of b{font-family:var(--display);font-weight:400;font-size:26px;color:var(--manila-ink);margin-right:4px}
.bad{color:var(--stamp)}.warn{color:var(--p2)}.good{color:var(--good)}.na{color:var(--manila-muted)}
.meters{display:grid;gap:14px}
.meter{display:grid;grid-template-columns:minmax(0,9.5em) 1fr 3ch;gap:12px;align-items:center}
.meter .lab{font-family:var(--type);font-size:15px;letter-spacing:.06em;text-transform:uppercase;color:var(--manila-ink);line-height:1.2}
.meter .lab small{display:block;font-size:11.5px;letter-spacing:.02em;text-transform:none;color:var(--manila-muted)}
.meter .track{height:16px;border:2px solid var(--manila-ink);border-radius:2px;background:repeating-linear-gradient(90deg,transparent 0 calc(10% - 1px),rgba(43,36,24,.28) calc(10% - 1px) 10%)}
.meter .fill{height:100%;background:currentColor}
.meter .val{font-family:var(--display);font-size:24px;line-height:1;text-align:right;font-variant-numeric:tabular-nums}
.paper .lead{font-size:19px;font-weight:500;max-width:60ch;margin-bottom:8px}
.paper .lead+.lead{font-weight:400;font-size:17px}
.tri{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:24px}
@media screen and (max-width:560px){.tri{grid-template-columns:repeat(2,1fr)}}
.tri div{border:2px solid currentColor;padding:10px 12px;border-radius:3px}
.tri b{display:block;font-family:var(--display);font-weight:400;font-size:36px;line-height:1;font-variant-numeric:tabular-nums}
.tri span{font-family:var(--type);font-size:13.5px;text-transform:uppercase;letter-spacing:.08em}
.tri .p0{color:var(--p0)}.tri .p1{color:var(--p1)}.tri .p2{color:var(--p2)}.tri .p3{color:var(--p3)}
.fineprint{font-family:var(--type);font-size:13.5px;line-height:1.5;color:var(--manila-muted);margin-top:16px}

/* stamps */
.stamp{display:inline-block;flex:none;font-family:var(--type);font-size:13px;letter-spacing:.08em;text-transform:uppercase;border:2px solid currentColor;padding:2px 7px 0;border-radius:3px;transform:rotate(-3deg);mix-blend-mode:multiply;white-space:nowrap}
.p0{color:var(--p0)}.p1{color:var(--p1)}.p2{color:var(--p2)}.p3{color:var(--p3)}

/* priority evidence cards */
.cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:46px 24px}
@media screen and (max-width:820px){.cards{grid-template-columns:1fr}}
.card{position:relative;background:var(--manila);color:var(--manila-ink);padding:24px 22px 20px;border-radius:2px 8px 4px 4px;box-shadow:0 12px 28px rgba(0,0,0,.35);display:flex;flex-direction:column;gap:12px;break-inside:avoid}
.card::before{content:attr(data-tab);position:absolute;top:-24px;left:0;background:var(--manila-2);color:var(--manila-ink);font-family:var(--type);font-size:13px;letter-spacing:.08em;text-transform:uppercase;padding:5px 14px 1px;border-radius:6px 6px 0 0;height:24px;white-space:nowrap}
.card.crit{outline:3px solid var(--stamp);outline-offset:-3px}
.card.wide{grid-column:1/-1}
.card-top{display:flex;gap:12px;align-items:flex-start;justify-content:space-between}
.card h3{font-family:var(--display);font-size:clamp(19px,2vw,23px);line-height:1.12}
.card p{font-size:16px;color:#3a3020}
.exhibits{list-style:none;padding:10px 12px;display:grid;gap:6px;background:rgba(43,36,24,.08);border:1px solid rgba(43,36,24,.22);border-radius:3px}
.exhibits li{font-family:var(--mono);font-size:12.5px;line-height:1.45;color:var(--manila-ink);overflow-wrap:anywhere}
.fix{margin-top:auto;border-top:1px dashed var(--manila-muted);padding-top:12px;font-size:15.5px;line-height:1.5;color:var(--manila-ink)}
.fix b{font-family:var(--type);font-weight:400;letter-spacing:.1em;text-transform:uppercase;color:var(--stamp);margin-right:6px}
.fix .effort{display:block;font-family:var(--type);font-size:13px;color:var(--manila-muted);margin-top:6px}
@media (min-width:821px) and (prefers-reduced-motion:no-preference){.cards .card:nth-child(4n+2){transform:rotate(.35deg)}.cards .card:nth-child(4n+3){transform:rotate(-.4deg)}}

/* sweep */
.sweep{background:var(--asphalt)}
.scene{position:relative;margin:0 0 34px;border-radius:6px;overflow:hidden;box-shadow:0 24px 50px rgba(0,0,0,.5);border:1px solid var(--line);background:#0b0d11}
.scene img{display:block;width:100%;height:auto;aspect-ratio:21/8;object-fit:cover;object-position:50% 35%}
.scene figcaption{position:absolute;left:14px;bottom:14px;background:var(--manila);color:var(--manila-ink);font-family:var(--type);font-size:13px;letter-spacing:.1em;text-transform:uppercase;padding:5px 10px;transform:rotate(-1.5deg);box-shadow:0 6px 14px rgba(0,0,0,.4)}
@media screen and (max-width:640px){.scene img{aspect-ratio:16/9}}
.counters{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0;border:1px solid var(--line);border-radius:4px;overflow:hidden;background:var(--night)}
.counters div{padding:20px 22px;border-right:1px solid var(--line);border-bottom:1px solid var(--line);margin:0 -1px -1px 0}
.counters b{display:block;font-family:var(--display);font-weight:400;font-size:clamp(26px,3.4vw,42px);line-height:1;color:var(--chrome);font-variant-numeric:tabular-nums;white-space:nowrap}
@media screen and (max-width:760px){.counters{grid-template-columns:repeat(2,minmax(0,1fr))}.counters div{padding:16px}}
.counters b.red{color:var(--stamp-soft)}
.counters span{display:block;margin-top:8px;font-family:var(--type);font-size:14px;line-height:1.35;color:var(--chrome-dim)}
.memo{margin-top:22px;border-left:3px solid var(--manila-2);padding:4px 0 4px 18px;color:#c5cad3;font-size:17px;max-width:72ch}
.memo b{font-family:var(--type);font-weight:400;letter-spacing:.1em;text-transform:uppercase;color:var(--manila);display:block;font-size:14px;margin-bottom:4px}

/* the rest of the file */
.ledger{display:grid;gap:26px}
.dept{border:1px solid var(--line);border-radius:4px;background:var(--asphalt);overflow:hidden;break-inside:avoid}
.dept h3{display:flex;justify-content:space-between;gap:12px;align-items:baseline;font-family:var(--type);font-size:15px;letter-spacing:.14em;text-transform:uppercase;color:var(--manila);padding:13px 20px 10px;border-bottom:1px solid var(--line);background:var(--asphalt-2)}
.dept h3 span{color:var(--chrome-dim);letter-spacing:.06em;font-size:13px}
.row{display:grid;grid-template-columns:84px minmax(0,1fr) minmax(0,1fr);gap:8px 22px;padding:15px 20px;border-top:1px solid var(--line);align-items:start;break-inside:avoid}
.dept h3+.row{border-top:0}
.row .tagp{font-family:var(--type);font-size:12.5px;letter-spacing:.08em;text-transform:uppercase;border:1.5px solid currentColor;border-radius:3px;padding:2px 6px 0;justify-self:start;white-space:nowrap}
.row .tagp.p2{color:#e0a92e}.row .tagp.p3{color:var(--chrome-dim)}.row .tagp.p1{color:#f08a5d}.row .tagp.p0{color:var(--stamp-soft)}
.row h4{margin:0 0 3px;font-family:var(--body);font-weight:700;font-size:16.5px;line-height:1.3;color:var(--chrome)}
.row p{font-size:15px;line-height:1.5;color:#aab1bc}
.row .do{color:#c9ced6}
.row .do b{font-family:var(--type);font-weight:400;font-size:12.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--manila-2);display:block;margin-bottom:2px}
@media screen and (max-width:760px){.row{grid-template-columns:1fr}}

/* orders */
.orders{background:radial-gradient(ellipse 50% 80% at 20% 0%,rgba(200,16,46,.14),transparent 70%),var(--night)}
.method{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));border:1px solid var(--line);border-radius:4px;overflow:hidden}
.step{padding:28px 26px;background:var(--asphalt);display:grid;gap:10px;align-content:start;border-right:1px solid var(--line);border-bottom:1px solid var(--line);margin:0 -1px -1px 0}
.letter{font-family:var(--display);font-size:64px;line-height:.85;color:var(--stamp-soft)}
.step .when{font-family:var(--type);font-size:14px;letter-spacing:.14em;text-transform:uppercase;color:var(--manila-2)}
.step h3{font-family:var(--display);font-size:22px;line-height:1.1;color:var(--chrome)}
.step ul{list-style:none;padding:0;display:grid;gap:9px}
.step li{position:relative;padding-left:20px;color:#bfc5ce;font-size:16px;line-height:1.45}
.step li::before{content:"";position:absolute;left:0;top:.5em;width:10px;height:10px;border:2px solid var(--manila-2);border-radius:2px}

/* sign-off */
.signoff{text-align:center;padding-bottom:36px}
.signoff .scene{max-width:820px;margin-inline:auto}
.signoff .scene img{aspect-ratio:16/8}
.signoff .line{font-family:var(--display);font-size:clamp(30px,5vw,56px);line-height:1.02;color:var(--chrome)}
.signoff .line span{color:var(--stamp-soft)}
.signoff .by{margin-top:16px;font-family:var(--type);font-size:15px;color:var(--chrome-dim)}
footer{border-top:1px solid var(--line)}
footer .wrap{display:flex;flex-wrap:wrap;gap:8px 28px;justify-content:space-between;padding-block:22px;font-family:var(--type);font-size:13.5px;color:var(--chrome-dim)}

/* page shell: a table so the header and footer rows repeat on every printed
   page, which gives each page its own top and bottom margin while the dark
   background still runs edge to edge */
.sheet,.sheet>tbody,.sheet>tbody>tr,.sheet>tbody>tr>td{display:block;width:100%;padding:0;border:0}
.sheet{border-collapse:collapse;border-spacing:0}
.sheet>thead,.sheet>tfoot,.run-foot{display:none}

@media print{
  @page{size:A4;margin:0}
  html,body{background:var(--night)}
  body{font-size:12.5px;line-height:1.5}
  .sheet{display:table;width:100%}
  .sheet>thead{display:table-header-group}
  .sheet>tfoot{display:table-footer-group}
  .sheet>tbody{display:table-row-group}
  .sheet>tbody>tr,.sheet>thead>tr,.sheet>tfoot>tr{display:table-row}
  .sheet>tbody>tr>td,.sheet>thead>tr>td,.sheet>tfoot>tr>td{display:table-cell;padding:0}
  .run-head{height:11mm}
  .run-foot-space{height:13mm}
  /* fixed, so it sits at the foot of every page, the last one included */
  .run-foot{position:fixed;left:0;right:0;bottom:0;height:13mm;padding:5mm 13mm 0;font-family:var(--type);font-size:9px;letter-spacing:.1em;text-transform:uppercase;color:var(--p3);display:flex;justify-content:space-between}
  .wrap{max-width:none;padding-inline:13mm}
  section{padding-block:7mm}
  .mast{background:none;border-bottom:1px solid var(--line)}
  .mast .wrap{padding-block:0 3mm}
  .mast img{width:30px}.mast b{font-size:16px}.mast span{font-size:10.5px}
  .hero .wrap{min-height:78mm;padding-block:9mm}
  .hero .inner{max-width:60%}
  .hero h1{font-size:40px;margin:8px 0 12px}
  .lede{font-size:13.5px}
  .facts{margin-top:14px;font-size:11.5px}.facts b{font-size:18px}
  .hero-caption{bottom:10px;font-size:10px}
  .eyebrow,.sec-head .eyebrow{font-size:11px}
  .sec-head{margin-bottom:16px;gap:6px;break-after:avoid}
  .sec-head h2{font-size:27px}
  .sec-head p{font-size:13px}

  .verdict-sec{background:none;padding-top:8mm}
  .dossier{grid-template-columns:1fr}
  .dossier-side{display:none}
  .paper{padding:8mm 9mm;box-shadow:none;break-inside:avoid}
  .paper-head{margin-bottom:14px;padding-bottom:8px}
  .paper-head h3{font-size:22px}
  .case-no{font-size:10.5px}
  .verdict-row{margin-bottom:16px}
  .grade-ring{width:104px;height:104px;font-size:60px;border-width:5px}
  .grade .of{font-size:11px}.grade .of b{font-size:19px}
  .meters{gap:9px}
  .meter .lab{font-size:11.5px}.meter .lab small{font-size:9px}
  .meter .track{height:12px}.meter .val{font-size:18px}
  .paper .lead{font-size:14px;max-width:none}.paper .lead+.lead{font-size:12.5px}
  .tri{margin-top:14px}.tri div{padding:7px 10px}.tri b{font-size:26px}.tri span{font-size:10px}
  .fineprint{font-size:10px;margin-top:10px}
  .stamp{font-size:10px}

  /* evidence: one card per row so nothing is split or orphaned */
  .cards{display:block}
  .card,.cards .card{display:block;transform:none;box-shadow:none;break-inside:avoid;margin:0 0 5mm;padding:0 7mm 6mm;border-radius:3px}
  .card::before{position:static;display:inline-block;height:auto;margin:0 0 4mm -7mm;padding:5px 12px 2px;border-radius:3px 0 6px 0;font-size:10px}
  .card h3{font-size:16.5px}
  .card p{font-size:12.5px;margin-top:3mm}
  .exhibits{margin-top:3mm;padding:7px 10px;gap:3px}.exhibits li{font-size:9.5px}
  .fix{margin-top:4mm;padding-top:3mm;font-size:12px}
  .fix .effort{font-size:10px;margin-top:3px}

  .sweep{background:none}
  .sweep .wrap,.signoff .wrap{break-inside:avoid}
  .scene{box-shadow:none;margin-bottom:5mm}
  .sweep .scene img{aspect-ratio:21/6.2}
  .counters div{padding:11px 14px}
  .counters b{font-size:25px}.counters span{font-size:10.5px;margin-top:5px}
  .memo{font-size:12.5px;margin-top:5mm;max-width:none}.memo b{font-size:10.5px}

  .ledger{gap:5mm}
  .dept{break-inside:auto;overflow:visible}
  .dept h3{font-size:11.5px;padding:8px 14px 6px;break-after:avoid}
  .dept h3 span{font-size:10px}
  .row{grid-template-columns:70px minmax(0,1fr) minmax(0,1fr);gap:4px 14px;padding:9px 14px;break-inside:avoid}
  .row .tagp{font-size:9px}
  .row h4{font-size:12.5px}
  .row p{font-size:11.5px;line-height:1.45}
  .row .do b{font-size:9.5px}

  .orders{background:none}
  /* the plan prints as one row per step, so it can flow across a page break */
  .method{display:block;border:0;overflow:visible}
  .step{display:grid;grid-template-columns:15mm 50mm minmax(0,1fr);grid-template-rows:auto 1fr;column-gap:5mm;row-gap:2px;align-items:start;
    padding:5mm 6mm;margin:0 0 3mm;border:1px solid var(--line);border-radius:4px;break-inside:avoid}
  .letter{grid-column:1;grid-row:1/span 2;font-size:40px}
  .step .when{grid-column:2;grid-row:1;font-size:10.5px}
  .step h3{grid-column:2;grid-row:2;font-size:16px}
  .step ul{grid-column:3;grid-row:1/span 2;display:block;columns:2;column-gap:7mm}
  .step li{font-size:12px;padding-left:16px;margin-bottom:5px;break-inside:avoid}.step li::before{width:8px;height:8px}

  .signoff{padding-bottom:0}
  .signoff .scene{max-width:120mm}
  .signoff .line{font-size:34px}
  .signoff .by{font-size:11.5px;margin-top:8px}
  footer{display:none}
}
"""


def render(scores, sitewide, tag_check, notes) -> str:
    today = datetime.date.today()
    host = urlparse(scores.get("page_url") or "").netloc or site_name(scores, notes)
    site = site_name(scores, notes)
    case_no = notes.get("case_no") or default_case_no(host, today)
    prepared_by = notes.get("prepared_by") or "FAT Agent"
    date_str = today.strftime("%d %B %Y").lstrip("0")

    overall = scores.get("overall") or {}
    grade = overall.get("grade") or "?"
    score = overall.get("score")
    findings = collect_findings(scores, sitewide, tag_check, notes)
    counts = {p: sum(1 for f in findings if f["priority"] == p) for p in PRIORITY_ORDER}
    urgent = [f for f in findings if f["priority"] in ("P0", "P1")]
    rest = [f for f in findings if f["priority"] in ("P2", "P3")]

    img_badge = asset("badge.webp")
    img_hero = asset("stakeout.webp")
    img_side = asset("agent-magnifier.webp")
    img_lineup = asset("lineup.webp")
    img_closed = asset("case-closed.webp")

    # ---- masthead + hero ----
    verdict = notes.get("verdict") or (
        f"{counts['P0'] + counts['P1']} priority issues on file."
        if urgent
        else "Nothing urgent on file."
    )
    crawl_stats = ((sitewide or {}).get("module_scores") or {}).get("sitewide") or {}
    pages = (crawl_stats.get("stats") or {}).get("pages")
    facts = []
    if score is not None:
        facts.append((f"{score}/100", "FAT score"))
    facts.append((str(len(findings)), "findings"))
    if counts["P0"] + counts["P1"]:
        facts.append((str(counts["P0"] + counts["P1"]), "need action now"))
    if pages:
        facts.append((str(pages), "pages swept"))
    facts_html = "".join(f"<span><b>{esc(v)}</b>{esc(l)}</span>" for v, l in facts)
    hero_cls = "hero scened" if img_hero else "hero"
    hero_style = f' style="--scene:url({img_hero})"' if img_hero else ""
    badge_html = f'<img src="{img_badge}" alt="" width="40" height="45">' if img_badge else ""

    parts = [f"""<header class="mast"><div class="wrap">{badge_html}<b>FAT Agent</b>
<span>Case file {esc(case_no)} · {esc(date_str)}</span></div></header>
<div class="{hero_cls}"{hero_style}><div class="wrap"><div class="inner">
  <p class="eyebrow">Site audit · {esc(host)}</p>
  <h1>{esc(site)}<span class="red">{esc(verdict)}</span></h1>
  {f'<p class="lede">{rich(notes["lede"])}</p>' if notes.get("lede") else ""}
  <div class="facts">{facts_html}</div>
</div></div>{'<div class="hero-caption">Exhibit A: the stakeout</div>' if img_hero else ""}</div>"""]

    # ---- verdict paper ----
    meters = ""
    for label, val, note in category_rows(scores):
        t = tone(val)
        width = max(0, min(100, val)) if val is not None else 0
        meters += f"""<div class="meter {t}">
  <div class="lab">{esc(label)}{f"<small>{esc(note)}</small>" if note else ""}</div>
  <div class="track"><div class="fill" style="width:{width}%"></div></div>
  <div class="val">{val if val is not None else "n/a"}</div></div>"""
    summary = notes.get("summary") or ""
    if isinstance(summary, str):
        summary = [summary] if summary else []
    if not summary:
        summary = [
            f"{len(findings)} findings on file: {counts['P0']} critical, "
            f"{counts['P1']} high, {counts['P2']} medium and {counts['P3']} low."
        ]
    lead_html = "".join(f'<p class="lead">{rich(p)}</p>' for p in summary)
    tri = "".join(
        f'<div class="{p.lower()}"><b>{counts[p]}</b><span>{PRIORITY_LABEL[p]}</span></div>'
        for p in ("P0", "P1", "P2", "P3")
    )
    measured = notes.get("measured") or (
        "Scores follow the FAT method: SEO 40%, security 25%, performance 20%, "
        "accessibility 15%."
    )
    side = (
        f'<aside class="dossier-side"><img src="{img_side}" alt="" width="220" height="503">'
        f"<p>Every line in this file was checked against the live site.</p></aside>"
        if img_side
        else "<span></span>"
    )
    of_html = f"<b>{esc(score)}</b>out of 100" if score is not None else "not scored"
    parts.append(f"""<section class="verdict-sec"><div class="wrap"><div class="dossier">
{side}
<div class="paper">
  <div class="paper-head"><h3>The verdict</h3><span class="case-no">Case {esc(case_no)} · {esc(host)}</span></div>
  <div class="verdict-row">
    <div class="grade {tone(score)}"><div class="grade-ring">{esc(grade)}</div><div class="of">{of_html}</div></div>
    <div class="meters">{meters}</div>
  </div>
  {lead_html}
  <div class="tri">{tri}</div>
  <p class="fineprint">{rich(measured)}</p>
</div></div></div></section>""")

    # ---- priority evidence ----
    if urgent:
        cards = ""
        for i, f in enumerate(urgent, 1):
            p = f["priority"]
            exhibits = f.get("evidence") or []
            if isinstance(exhibits, str):
                exhibits = [exhibits]
            ex_html = (
                '<ul class="exhibits">' + "".join(f"<li>{esc(e)}</li>" for e in exhibits[:8]) + "</ul>"
                if exhibits
                else ""
            )
            effort = f.get("effort")
            fix = f.get("fix") or ""
            fix_html = (
                f'<div class="fix"><b>The fix</b>{rich(fix)}'
                f'{f"<span class=effort>Effort: {esc(effort)}</span>" if effort else ""}</div>'
                if fix
                else ""
            )
            cls = "card" + (" crit" if p == "P0" else "") + (" wide" if exhibits and p == "P0" else "")
            cards += f"""<article class="{cls}" data-tab="Exhibit {i:02d} · {esc(module_label(f))}">
  <div class="card-top"><h3>{esc(f["title"])}</h3><span class="stamp {p.lower()}">{p} {PRIORITY_LABEL[p]}</span></div>
  <p>{rich(f.get("description") or "")}</p>{ex_html}{fix_html}</article>"""
        parts.append(f"""<section><div class="wrap">
<div class="sec-head"><p class="eyebrow">Priority evidence</p>
<h2>{len(urgent)} {"thing" if len(urgent) == 1 else "things"} to fix first</h2>
<p>These cost traffic, leads or trust today. Worst first.</p></div>
<div class="cards">{cards}</div></div></section>""")

    # ---- site-wide sweep ----
    stats = notes.get("stats") or []
    if not stats and crawl_stats.get("stats"):
        s = crawl_stats["stats"]
        stats = [
            {"value": s.get("pages"), "label": "pages swept"},
            {"value": s.get("indexable"), "label": "indexable pages"},
            {"value": s.get("in_sitemap"), "label": "in the sitemap"},
            {"value": s.get("internal_links"), "label": "internal links followed"},
        ]
        stats = [x for x in stats if x["value"] is not None]
    if stats:
        cells = "".join(
            f'<div><b{" class=red" if x.get("alert") else ""}>{esc(x.get("value"))}</b>'
            f'<span>{esc(x.get("label"))}</span></div>'
            for x in stats
        )
        scene = (
            f'<figure class="scene"><img src="{img_lineup}" alt="" width="1100" height="619">'
            "<figcaption>Exhibit B: the line-up</figcaption></figure>"
            if img_lineup
            else ""
        )
        memo = (
            f'<p class="memo"><b>Field note</b>{rich(notes["sweep_note"])}</p>'
            if notes.get("sweep_note")
            else ""
        )
        parts.append(f"""<section class="sweep"><div class="wrap">
<div class="sec-head"><p class="eyebrow">The sweep</p><h2>What the numbers say</h2></div>
{scene}<div class="counters">{cells}</div>{memo}</div></section>""")

    # ---- the rest of the file ----
    if rest:
        groups = {}
        for f in rest:
            groups.setdefault(module_label(f), []).append(f)
        ordered = sorted(
            groups.items(),
            key=lambda kv: (min(PRIORITY_ORDER[f["priority"]] for f in kv[1]), -len(kv[1]), kv[0]),
        )
        depts = ""
        for label, items in ordered:
            rows = ""
            for f in items:
                p = f["priority"]
                fix = f.get("fix") or ""
                rows += f"""<div class="row"><span class="tagp {p.lower()}">{p} {PRIORITY_LABEL[p]}</span>
  <div><h4>{esc(f["title"])}</h4><p>{rich(f.get("description") or "")}</p></div>
  <p class="do">{f"<b>The fix</b>{rich(fix)}" if fix else ""}</p></div>"""
            n = len(items)
            depts += f'<div class="dept"><h3>{esc(label)}<span>{n} {"item" if n == 1 else "items"}</span></h3>{rows}</div>'
        parts.append(f"""<section><div class="wrap">
<div class="sec-head"><p class="eyebrow">The rest of the file</p>
<h2>{len(rest)} more, by department</h2>
<p>Not urgent, still worth doing. Work through them once the priority evidence is cleared.</p></div>
<div class="ledger">{depts}</div></div></section>""")

    # ---- orders ----
    plan = notes.get("plan") or []
    if plan:
        steps = ""
        for i, st in enumerate(plan, 1):
            items = "".join(f"<li>{rich(x)}</li>" for x in st.get("items") or [])
            steps += f"""<div class="step"><div class="letter">{i}</div>
  <p class="when">{esc(st.get("when") or "")}</p><h3>{esc(st.get("title") or "")}</h3><ul>{items}</ul></div>"""
        parts.append(f"""<section class="orders"><div class="wrap">
<div class="sec-head"><p class="eyebrow">Orders</p><h2>What to do, in order</h2></div>
<div class="method">{steps}</div></div></section>""")

    # ---- sign-off ----
    closed = (
        f'<figure class="scene"><img src="{img_closed}" alt="" width="1100" height="619">'
        f'<figcaption>{"Next stop: case closed" if urgent else "Case closed"}</figcaption></figure>'
        if img_closed
        else ""
    )
    parts.append(f"""<section class="signoff"><div class="wrap">{closed}
<p class="line">Fix. Audit. <span>Test.</span></p>
<p class="by">Every fix gets re-checked against the live site before this case is closed.</p>
</div></section>
<footer><div class="wrap"><span>Prepared by {esc(prepared_by)} with FAT Agent · fatagent.app</span>
<span>Case {esc(case_no)} · {esc(date_str)}</span></div></footer>""")

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{esc(site)}: FAT Agent case file</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS_URL}">
<style>{CSS}</style></head>
<body>
<table class="sheet" role="presentation">
<thead><tr><td><div class="run-head"></div></td></tr></thead>
<tfoot><tr><td><div class="run-foot-space"></div></td></tr></tfoot>
<tbody><tr><td>
{"".join(parts)}
</td></tr></tbody></table>
<div class="run-foot"><span>FAT Agent case file {esc(case_no)} · {esc(host)}</span><span>Prepared by {esc(prepared_by)} · {esc(date_str)}</span></div>
</body></html>"""


def main() -> int:
    ap = argparse.ArgumentParser(description="FAT Agent case file report (HTML)")
    ap.add_argument("--scores", required=True, help="calculate-score.py output")
    ap.add_argument("--sitewide", default="", help="sitewide.py --json output")
    ap.add_argument("--tag-check", default="", help="tag_check.py --json output")
    ap.add_argument("--notes", default="", help="agent-written case notes JSON")
    ap.add_argument("--out", default=os.path.join(".fat-work", "case-file.html"))
    args = ap.parse_args()

    scores = load_json(args.scores)
    if not scores:
        print(f"error: could not read scores from {args.scores}", file=sys.stderr)
        return 1
    doc = render(
        scores,
        load_json(args.sitewide),
        load_json(args.tag_check),
        load_json(args.notes),
    )
    parent = os.path.dirname(args.out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(doc)
    print(f"Case file written: {args.out} ({len(doc) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
