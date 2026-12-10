#!/usr/bin/env python3
"""Build the openmyname.com Charter Card archive from data/registry.json into site/.
Every value from the data is escaped. Links are relative so the site works on any host."""
import json, html, os, shutil, datetime as dt
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "site")
D = json.load(open(os.path.join(ROOT, "data", "registry.json")))
NS = {n["tld"]: n for n in D["namespaces"]}
CARDS = [c for c in D["cards"] if c.get("public")]
E = lambda s: html.escape(str(s if s is not None else ""), quote=True)

STATE = {
    "live":       ("ok",    "Checked and working",       "This name opens where its card says."),
    "changed":    ("warn",  "Under review",              "This name now opens somewhere different from its card. Don't rely on it until we've checked."),
    "broken":     ("bad",   "Not opening",               "This name didn't open when we last checked."),
    "no_website": ("warn",  "No website set yet",        "This name is real and registered, but it doesn't open anywhere yet."),
    "available":  ("avail", "Available for lease",       "This name is registered and waiting for its first holder."),
    "retired":    ("muted", "Retired",                   "This card is no longer in use. Its record stays here."),
    "event_passed": ("muted", "Event has passed",        "This event is over. Its record stays here."),
}
LEVELS = [
    ("Listed", "The name exists and its public registry facts match.", "Automatic", "Free"),
    ("Link checked", "It opens where the card says, as of the date shown.", "Automatic, every week", "Free"),
    ("Holder confirmed", "The holder showed they control the website the name opens.", "A code on their site, or a reply from that site's own email", "With a lease or setup"),
    ("Entity matched", "The business name matches a public state business record.", "Public-records lookup", "Premium"),
]

def plural(k): return f"{k} card" if k == 1 else f"{k} cards"
def brk(n): return E(n).replace(".", "<wbr>.")
def fmt_date(s):
    return dt.date.fromisoformat(s[:10]).strftime("%b %-d, %Y")
def fmt_checked(s):
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ZoneInfo("America/New_York"))
    return t.strftime("%b %-d, %Y at %-I:%M %p").replace("AM", "a.m.").replace("PM", "p.m.") + " Eastern"
def host(c): s, t = c["name"].split(".", 1); return f"{s}--{t}.fn.limo"

def page(title, desc, body, depth, active=""):
    up = "../" * depth
    nav = [("Check a name", f"{up}#check", "check"), ("Communities", f"{up}#communities", "communities"),
           ("What a check means", f"{up}#levels", "levels"), ("Report a problem", f"{up}#report", "report")]
    navh = "".join(f'<a href="{h}"{" aria-current=page" if k == active else ""}>{t}</a>' for t, h, k in nav)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}style.css">
</head><body>
<header class="top"><div class="wrap">
<a class="brand" href="{up}index.html"><svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="14" fill="none" stroke="currentColor" stroke-width="3"/><path d="M9.5 16.5l4.5 4.5 8.5-9" fill="none" stroke="#7FE0A8" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/></svg>OpenMyName</a>
<nav>{navh}</nav></div></header>
<main>{body}</main>
<footer class="foot"><div class="wrap">
<p><b>OpenMyName.com</b> checks Web3 names before you open them and keeps a public archive of every Charter Card it issues. Records are never deleted; when something changes, the history shows it.</p>
<p>Name facts come from the Freename registry on the Polygon network. OpenMyName is not Freename. A check is not an endorsement of any person or business, and nothing here is investment advice.</p>
<p>Operated by {E(D["site"]["operator"])} Contact: {E(D["site"]["contact"])}</p>
</div></footer>
</body></html>"""

def card_html(c, ns):
    s, t = c["name"].split(".", 1)
    pairs = []
    if c["state"] == "available":
        pairs = [("Status", "Available for lease"), ("Good for", c.get("good_for", ""))]
    elif c["state"] == "no_website":
        pairs = [("Status", "Registered, no website yet"), ("Good for", c.get("good_for", ""))]
    else:
        pairs = [("In use by", c.get("holder", "")), ("Opens", c.get("opens", ""))]
    ph = "".join(f'<p class="lab">{E(a)}</p><p class="val">{E(b)}</p>' for a, b in pairs if b)
    return f"""<article class="cc" style="--m:{E(ns['main'])};--a:{E(ns['acc'])}" aria-label="Charter Card for {E(c['name'])}">
<div class="k">CHARTER CARD</div>
<div class="no">.{E(t)} · No. {E(c['number'])} · {E(c['kind'])}</div>
<div class="orn" aria-hidden="true"><i></i><b></b><i></i></div>
<p class="nm">{brk(c['name'])}</p>
<p class="mean">{E(ns['meaning'])}</p>
<div class="short"></div>{ph}
<div class="ccfoot">Issued by {E(ns['issuer'])}, {E(D['site']['operator'])}<br>Checked by OpenMyName.com · {E(fmt_date(c['checked']))}</div>
</article>"""

def build_card(c):
    ns = NS[c["name"].split(".", 1)[1]]
    tone, head, line = STATE[c["state"]]
    fn = host(c)
    if c["state"] == "live":
        action = f'<a class="go" href="https://{E(fn)}">Open {E(c["name"])}</a>'
        steps = [("The name", f'{c["name"]}, registered in the Freename registry'), ("Its open-anywhere link", fn), ("Where it goes", c.get("expected", ""))]
    elif c["state"] == "available":
        action = f'<a class="go alt" href="mailto:{E(D["site"]["contact"])}?subject={E("Lease: " + c["name"])}">Ask about leasing {E(c["name"])}</a><p class="small">Or email {E(D["site"]["contact"])} with the name.</p>'
        steps = [("The name", f'{c["name"]}, registered {fmt_date(c["registered"])}'), ("Its open-anywhere link", f"{fn} (works once the name is minted and pointed)"), ("Where it goes", "Nowhere yet")]
    else:
        action = '<p class="small">No button: a name with no website has nowhere to send you. If someone shows you this name pointing somewhere, report it below.</p>'
        steps = [("The name", f'{c["name"]}, registered {fmt_date(c["registered"])}'), ("Its open-anywhere link", fn), ("Where it goes", "No website set")]
    sh = "".join(f'<li><span class="n">{i}</span><div><b>{E(a)}</b><span>{E(b)}</span></div></li>' for i, (a, b) in enumerate(steps, 1))
    facts = [("Name", c["name"]), ("Community", f'.{ns["tld"]}, {ns["meaning"]}'), ("Charter Card", f'.{ns["tld"]} No. {c["number"]}'),
             ("Registry", "Freename"), ("Network", "Polygon" if c.get("minted") else "Polygon (not minted yet)"),
             ("Registered", fmt_date(c["registered"])), ("Check level", c["level"]), ("Card issued by", f'{ns["issuer"]}, {D["site"]["operator"]}')]
    fh = "".join(f"<tr><th>{E(a)}</th><td>{E(b)}</td></tr>" for a, b in facts)
    if c.get("tx"):
        fh += f'<tr><th>Blockchain record</th><td><a href="https://polygonscan.com/tx/{E(c["tx"])}">View the transaction on Polygonscan</a></td></tr>'
    hist = "".join(f'<li><time>{E(fmt_date(d))}</time><span>{E(t)}</span></li>' for d, t in reversed(c["history"]))
    note = f'<p class="small">{E(ns["note"])}</p>' if ns.get("note") else ""
    body = f"""
<section class="status {tone}"><div class="wrap"><strong>{E(head)}</strong><span>{E(line)}</span></div></section>
<section class="band"><div class="wrap">
<h1>{brk(c['name'])}</h1>
<p class="lede">Charter Card record · last checked {E(fmt_checked(c['checked']))}</p>
<div class="two">{card_html(c, ns)}
<aside class="check"><h2>How this name opens</h2><ol class="steps">{sh}</ol>{action}
<p class="small">Your name is your identity. Your link makes it open anywhere.</p></aside></div>
</div></section>
<section class="band rule"><div class="wrap two">
<div><h2>Public facts</h2><table class="facts">{fh}</table>{note}</div>
<div><h2>History</h2><ol class="hist">{hist}</ol><p class="small">Records here are never deleted. If this name's holder or destination changes, a new line appears.</p></div>
</div></section>
<section class="band report" id="report"><div class="wrap"><h2>Something look wrong?</h2>
<p>If {E(c['name'])} opens somewhere this record doesn't say, or a printed card doesn't match this page, tell us. Email {E(D['site']['contact'])} with the name.</p></div></section>"""
    d = os.path.join(OUT, c["name"]); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w").write(page(f"{c['name']} · OpenMyName", f"Charter Card record for {c['name']}: status, where it opens and its history.", body, 1))

def build_ns(ns):
    cs = [c for c in CARDS if c["name"].endswith("." + ns["tld"])]
    rows = "".join(f'<li><a href="../../{E(c["name"])}/index.html"><b>{E(c["name"])}</b><span class="pill {STATE[c["state"]][0]}">{E(STATE[c["state"]][1])}</span></a></li>' for c in cs) \
        or '<li class="empty">No Charter Cards on this community yet.</li>'
    note = f'<p class="small">{E(ns["note"])}</p>' if ns.get("note") else ""
    body = f"""<section class="band nshead" style="--m:{E(ns['main'])}"><div class="wrap">
<p class="crumb"><a href="../../index.html#communities">Communities</a></p>
<h1>.{E(ns['tld'])}</h1><p class="lede">{E(ns['meaning'])}. For {E(ns['for'][0].lower() + ns['for'][1:])}.</p>
<p class="meta">{E(ns['status'])} · Names issued by {E(ns['issuer'])} · <a href="{E(ns['store'])}">Find a .{E(ns['tld'])} name</a></p></div></section>
<section class="band"><div class="wrap"><h2>Charter Cards on .{E(ns['tld'])}</h2><ul class="list">{rows}</ul>
<p class="small">Every .{E(ns['tld'])} name also opens at <i>name</i>--{E(ns['tld'])}.fn.limo once it's minted and pointed.</p>{note}</div></section>"""
    d = os.path.join(OUT, "tld", ns["tld"]); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w").write(page(f".{ns['tld']} · OpenMyName", f"Charter Cards on the .{ns['tld']} community.", body, 2))

def build_home():
    index = [{"n": c["name"], "u": f'{c["name"]}/index.html', "s": STATE[c["state"]][1], "t": STATE[c["state"]][0]} for c in CARDS]
    index += [{"n": "." + n["tld"], "u": f'tld/{n["tld"]}/index.html', "s": "Community", "t": "muted"} for n in D["namespaces"]]
    recent = "".join(f'<li><a href="{E(c["name"])}/index.html"><b>{E(c["name"])}</b><span class="pill {STATE[c["state"]][0]}">{E(STATE[c["state"]][1])}</span><em>Checked {E(fmt_date(c["checked"]))}</em></a></li>' for c in CARDS)
    comm = "".join(f'<a class="nsc" style="--m:{E(n["main"])}" href="tld/{E(n["tld"])}/index.html"><b>.{E(n["tld"])}</b><span>{E(n["meaning"])}</span><em>{plural(sum(1 for c in CARDS if c["name"].endswith("." + n["tld"])))} · {E(n["status"])}</em></a>' for n in D["namespaces"])
    lv = "".join(f'<tr><td><b>{E(a)}</b></td><td>{E(b)}</td><td>{E(c)}</td><td class="nw">{E(d)}</td></tr>' for a, b, c, d in LEVELS)
    body = f"""<section class="hero" id="check"><div class="wrap">
<h1>Check a web name before you open it</h1>
<p class="lede">Type a name like <b>pizza.buckeye</b>. If we've issued its Charter Card, you'll see where it goes, when we last checked, and its full history.</p>
<form id="f" class="search" role="search" autocomplete="off"><label for="q" class="sr">Name to check</label>
<input id="q" name="q" type="text" inputmode="url" placeholder="name.community" spellcheck="false" autocapitalize="none"><button type="submit">Check</button></form>
<div id="out" class="results" aria-live="polite"></div>
</div></section>
<section class="band"><div class="wrap"><h2>Recently checked</h2><ul class="list">{recent}</ul></div></section>
<section class="band rule" id="communities"><div class="wrap"><h2>Communities</h2><p class="lede2">Every Web3 name belongs to a community, the part after the dot. Pick one to see its Charter Cards.</p><div class="grid">{comm}</div></div></section>
<section class="band rule" id="levels"><div class="wrap"><h2>What a check means</h2>
<p class="lede2">A check tells you exactly what we confirmed and when. It never vouches for a person or business beyond that.</p>
<div class="scroll"><table class="lv"><thead><tr><th>Level</th><th>What it means</th><th>How we check</th><th>Cost to holder</th></tr></thead><tbody>{lv}</tbody></table></div>
<h2 class="mt">How a Web3 name opens</h2>
<ol class="how"><li><b>The name</b><span>Like coffee.buckeye. It lives on a blockchain registry, not in the usual web system.</span></li>
<li><b>Its open-anywhere link</b><span>Most browsers can't open these names yet, so each one has a link that can: coffee--buckeye.fn.limo.</span></li>
<li><b>This archive</b><span>Shows where that link should go, so you can compare before you tap.</span></li></ol></div></section>
<section class="band report" id="report"><div class="wrap"><h2>Report a problem</h2>
<p>If a name opens somewhere its card doesn't say, or someone shows you a card that isn't in this archive, email {E(D['site']['contact'])} with the name. A name with no card here hasn't been checked by us. That alone doesn't make it unsafe; it just means we can't vouch for where it goes.</p></div></section>
<script>{{
const IDX={json.dumps(index)};
const q=document.getElementById('q'),out=document.getElementById('out');
const esc=s=>String(s).replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
function norm(v){{return v.trim().toLowerCase().replace(/^https?:\\/\\//,'').replace(/\\/.*$/,'').replace(/--/,'.').replace(/\\.fn\\.limo$/,'');}}
function show(v,submit){{const n=norm(v);if(!n){{out.innerHTML='';return;}}
const hits=IDX.filter(x=>x.n.includes(n)).slice(0,8);
if(submit){{const ex=IDX.find(x=>x.n===n);if(ex){{location.href=ex.u;return;}}}}
if(!hits.length){{out.innerHTML='<div class="none"><b>No Charter Card for '+esc(n)+'</b><span>We haven\\'t checked this name. That doesn\\'t make it unsafe, but we can\\'t tell you where it goes.</span></div>';return;}}
out.innerHTML='<ul class="list">'+hits.map(h=>'<li><a href="'+esc(h.u)+'"><b>'+esc(h.n)+'</b><span class="pill '+esc(h.t)+'">'+esc(h.s)+'</span></a></li>').join('')+'</ul>';}}
q.addEventListener('input',()=>show(q.value,false));
document.getElementById('f').addEventListener('submit',e=>{{e.preventDefault();show(q.value,true);}});
const p=new URLSearchParams(location.search).get('name');if(p){{q.value=p;show(p,false);}}
}}</script>"""
    open(os.path.join(OUT, "index.html"), "w").write(page("OpenMyName · Check a Web3 name", "Check a Web3 name before you open it. A public archive of Charter Cards: where each name goes, when it was checked, and its history.", body, 0, "check"))

def build_404():
    body = """<section class="hero"><div class="wrap"><h1>No Charter Card at this address</h1>
<p class="lede" id="msg">We haven't issued a card for this name. That doesn't make it unsafe, but we can't tell you where it goes.</p>
<p><a class="go" href="/">Check another name</a></p></div></section>
<script>{const n=decodeURIComponent(location.pathname.replace(/^\\/|\\/$/g,'')).slice(0,80);if(n){document.getElementById('msg').textContent='We haven\\u2019t issued a Charter Card for '+n+'. That doesn\\u2019t make it unsafe, but we can\\u2019t tell you where it goes.';}}</script>"""
    open(os.path.join(OUT, "404.html"), "w").write(page("Not found · OpenMyName", "No Charter Card at this address.", body, 0).replace('href="style.css"', 'href="/style.css"').replace('href="index.html', 'href="/index.html').replace('href="#', 'href="/#'))

if __name__ == "__main__":
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copy(os.path.join(ROOT, "style.css"), OUT)
    open(os.path.join(OUT, "CNAME"), "w").write(D["site"]["domain"] + "\n")
    open(os.path.join(OUT, ".nojekyll"), "w").write("")
    for c in CARDS: build_card(c)
    for n in D["namespaces"]: build_ns(n)
    build_home(); build_404()
    print(f"built {len(CARDS)} cards, {len(D['namespaces'])} communities")
