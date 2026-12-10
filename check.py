#!/usr/bin/env python3
"""Weekly link check for the OpenMyName archive.
For each minted card, open its fn.limo link, follow redirects, and compare where it lands
with the destination recorded when the card was issued. Never deletes anything: changes
are written as new history lines and a new state that the site shows.
Names that aren't minted yet (state "available") are skipped; their registry facts are
checked by hand or by Claude with the Freename connector."""
import json, os, sys, datetime as dt
from urllib.parse import urlparse
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(ROOT, "data", "registry.json")
D = json.load(open(P))
now = dt.datetime.now(dt.timezone.utc)
today = now.date().isoformat()
UA = {"User-Agent": "OpenMyName-LinkCheck/1.0 (+https://openmyname.com)"}

def land(url):
    """Return (final_url, http_status) after redirects, or (None, error_text)."""
    try:
        req = urllib.request.Request(url, headers=UA, method="GET")
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.geturl(), r.status
    except Exception as e:  # network error, 4xx/5xx
        return None, str(e)[:120]

def host_of(u):
    h = (urlparse(u).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h

changes = []
for c in D["cards"]:
    st = c["state"]
    if c.get("event_date") and c["event_date"] < today and st not in ("event_passed", "retired"):
        c["state"] = "event_passed"; c["history"].append([today, "Event date passed"]); changes.append(c["name"]); continue
    if st in ("available", "retired", "event_passed"):
        continue
    sld, tld = c["name"].split(".", 1)
    final, status = land(f"https://{sld}--{tld}.fn.limo")
    landed = host_of(final) if final else ""
    expected = host_of(c.get("expected", "")) if c.get("expected") else ""
    if final is None:
        new, note = "broken", f"Link check failed ({status})"
    elif landed.endswith("fn.limo"):
        new, note = ("no_website", "Link opens Freename's no-website page") if st != "live" else ("broken", "Link stopped redirecting; Freename shows no website")
    elif expected and landed == expected:
        new, note = "live", None
    else:
        new, note = "changed", f"Link now opens {landed}, not {expected or 'the recorded destination'}"
    c["checked"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    c["last_result"] = {"final": final, "status": status}
    if new != st or (note and (not c["history"] or c["history"][-1][1] != note)):
        if new != st:
            c["state"] = new
            c["history"].append([today, note or "Link checked: opens where the card says"])
            changes.append(c["name"])
    if c["state"] == "live":
        c["level"] = c["level"] if c["level"] in ("Holder confirmed", "Entity matched") else "Link checked"

json.dump(D, open(P, "w"), indent=1, ensure_ascii=False)
print("changed:", ", ".join(changes) if changes else "none")
# Exit code 0 always: a changed link is news for the archive, not a build failure.
