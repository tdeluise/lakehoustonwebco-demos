# Lake Houston Web Co — demo previews

One folder per business: `/<slug>/index.html`. Served by GitHub Pages at
`https://lakehoustonwebco.com/<slug>/` (custom domain via `CNAME`; old github.io links redirect).

Every demo keeps `<meta name="robots" content="noindex">` and the footer
"Demo site prepared by Lake Houston Web Co". Remove both only when a client
pays and the site moves to their own domain. Photo credits and fact notes live
in each folder's `SOURCES.txt`.

## Data-driven sites and the owner editor

Sites built by `_tools/build_demos.py` come from one file each: `_tools/sites/<slug>.json`.
Rebuild with `python3 _tools/build_demos.py . [slug ...]` (a GitHub Action also does this on push).

Paying customers can edit their own site from their phone (hours, announcements, specials, menu,
photos, phone, tagline, About) at `/editor/`. Setup and per-customer steps: `editor-api/README.md`.

## Search and AI data (schema.org)

Both generators add a hidden `application/ld+json` LocalBusiness block (name, type, address,
phone, hours when every day parses, Facebook link) via `_tools/schema.py`. Search engines and AI
assistants read it. It has no effect while a page is `noindex` (all demos), so it starts working
when a site is launched. Star ratings are left out on purpose, because Google ignores or penalises
self-served review markup. Check it with `python3 _tools/schema.py`.

## "What ChatGPT says about you" card

`node _tools/outreach/aicard.js . <out dir> jobs.json` makes a 1000px card: the question you asked
an AI assistant, the businesses it really named, this business marked "not mentioned" (or
highlighted), and a phone shot of the demo. English or Spanish. Put in only what the AI actually
said, with the date. Keep `jobs.json` out of the repo.
