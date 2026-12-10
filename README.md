# openmyname.com

Public archive of Charter Cards: check a Web3 name before you open it.
Operated by Land-Grant Holdings, Ltd.

## How it works
- `data/registry.json` is the single source of truth: communities (TLDs) and cards.
- `build.py` turns it into the static site in `site/` (one page per card at `/<name>/`, one per community at `/tld/<tld>/`).
- `check.py` runs every Monday (GitHub Actions). It opens each minted name's fn.limo link, compares where it lands with the recorded destination, and writes any change as a new history line and state. Nothing is ever deleted.
- Every push to `main` rebuilds and publishes the site to GitHub Pages.

## Rules
- A card goes public only with `"public": true`. A business card stays private until the business has given written OK (`public_hold` says why).
- No minors in the public archive. Individuals opt in.
- Records are never deleted. Use states: live, changed, broken, no_website, available, retired, event_passed.
- A check says exactly what was confirmed and when. It never vouches for a person or business, and the site never discusses investment or resale value.

## States
| State | Shown as |
|---|---|
| live | Checked and working |
| changed | Under review |
| broken | Not opening |
| no_website | No website set yet |
| available | Available for lease |
| retired | Retired |
| event_passed | Event has passed |
