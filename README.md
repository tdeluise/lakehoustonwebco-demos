# Lake Houston Web Co — demo previews

One folder per business: `/<slug>/index.html`. Served by GitHub Pages at
`https://lakehoustonwebco.com/<slug>/` (custom domain via `CNAME`; old github.io links redirect).

Every unlaunched demo keeps `<meta name="robots" content="noindex">`, the footer
"Demo site prepared by Lake Houston Web Co", and a bar at the top: keep the
site for $29/month, cancel anytime. `"launched": true` in the business JSON
removes all three. The Square checkout Worker sets that field when a
subscription starts, and sets it back to false if the subscription is canceled
or deactivated. Photo credits and fact notes live in each folder's `SOURCES.txt`.

The offer itself (price, button labels, Square link, Spanish line) lives in
`_tools/offer.py`. Until `SQUARE_CHECKOUT_URL` is set in `config/square.json`
or the environment, the button is a text to (979) 355-0557. Setup for taking
payment: `checkout-api/README.md`. Owners land on `/welcome/` after they pay.

## Data-driven sites and the owner editor

Sites built by `_tools/build_demos.py` come from one file each: `_tools/sites/<slug>.json`.
Rebuild with `python3 _tools/build_demos.py . [slug ...]` (a GitHub Action also does this on push).

Paying customers can edit their own site from their phone (hours, announcements, specials, menu,
photos, phone, tagline, About) at `/editor/`. Setup and per-customer steps: `editor-api/README.md`.

## $29/month bar

Both generators print the bar, so a new demo gets it without a separate edit.
Hand-edited pro pages are not rebuilt from JSON. `_tools/insert_offer.py` only
inserts the marked bar blocks; run it again after the Square URL is set and it
refreshes those blocks and nothing else.

Restaurants, taquerias, panaderias, and similar businesses (decided from the
name and category already in the JSON, not from the city) also get
"Quédesela por $29 al mes".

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

## The offer: "Make it mine", $29/month (since Nov 29, 2026)

The demo is the product. Every demo shows a bar: "This website was made for X. Keep it for
$29/month, cancel anytime. [Make it mine]". The button opens the checkout API's `/buy?slug=<slug>`, which
sends the owner to a Square $29/month subscription checkout; until that's deployed it opens a text to Todd.

- **Live site (`gh-pages` branch):** all demos load `/keep.js`, which draws the bar. Change the
  price, wording or `CHECKOUT_URL` there once.
- **Generators (this branch):** `_tools/offer.py` holds the same settings and both builders add the
  bar to demos. Set `"launched": true` in a site's JSON to make it a real site (no bar, no
  noindex, no demo labels; pro sites' request form texts the owner).
- **`checkout-api/`:** Cloudflare Worker. Square checkout. Launches the site on the live
  gh-pages branch after payment and unlaunches it on cancellation; `/welcome` (used by
  `welcome/index.html`) checks the payment and hands the owner a private editor link. `npm test` in that folder. Setup steps: `checkout-api/README.md`.
- The Action now also rebuilds a pro page when its own JSON changes (never all pro pages at once).
