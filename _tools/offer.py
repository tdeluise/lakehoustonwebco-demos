"""The offer, in one place: every demo's "Make it mine" bar reads from here.

Business model (Dec 2026): the demo IS the product. The owner taps "Make it mine",
pays $29/month through Square (card, Apple Pay, Google Pay) (cancel anytime), and the site goes live.

CHECKOUT_URL is the checkout API's /buy address (checkout-api/worker.js). It makes a
Square payment link for the $29/month plan for this site (?slug=<slug>) and sends the
owner to Square; after payment the API launches the right site.
Until CHECKOUT_URL is set, the button opens a text message to Todd instead.
"""
import html
from urllib.parse import quote

PRICE = "$29/month"
PRICE_ES = "$29 al mes"
CHECKOUT_URL = ""  # e.g. "https://lhwc-checkout.<subdomain>.workers.dev/buy"; set once deployed
TODD_SMS = "+19793550557"

# Themes / industries whose owners and customers are often Spanish-speaking: show both languages.
SPANISH_THEMES = {"taqueria", "mariscos"}
SPANISH_HINTS = ("taquer", "pupus", "mariscos", "carnicer", "panader", "tortas", "raspas", "refresquer", "tamaler")


def bilingual(b):
    if b.get("lang") == "es" or b.get("theme") in SPANISH_THEMES:
        return True
    n = (b.get("name", "") + " " + b.get("slug", "")).lower()
    return any(h in n for h in SPANISH_HINTS)


def keep_url(b):
    slug = b["slug"]
    if CHECKOUT_URL:
        return f"{CHECKOUT_URL}?slug={quote(slug)}"
    body = f"Hi Todd, I want to keep my website: {b['name']} (lakehoustonwebco.com/{slug}/)"
    return f"sms:{TODD_SMS}?&body={quote(body)}"


def bar_html(b):
    """Sticky bar for demos only. Launched sites never get it."""
    if b.get("launched"):
        return ""
    e = lambda s: html.escape(str(s), quote=True)
    es = bilingual(b)
    msg = f"This website was made for {e(b.get('short') or b['name'])}. Keep it for {PRICE}, cancel anytime."
    if es:
        msg += f' <span class="kb-es">Quédesela por {PRICE_ES}, cancele cuando quiera.</span>'
    label = "Make it mine" + (" · ¡La quiero!" if es else "")
    return (f'<div class="keepbar" role="region" aria-label="Keep this website"><p>{msg}</p>'
            f'<a class="kb-btn" href="{e(keep_url(b))}">{label}</a></div>')


CSS = (".keepbar{position:relative;z-index:6;display:flex;align-items:center;justify-content:center;gap:14px;"
       "flex-wrap:wrap;padding:10px 16px;background:#13262a;color:#fff;font:600 15px/1.35 system-ui,-apple-system,Segoe UI,Arial,sans-serif;"
       "text-align:center}.keepbar p{margin:0}.keepbar .kb-es{display:block;font-weight:500;opacity:.85;font-size:13.5px}"
       ".kb-btn{flex:none;background:#22c55e;color:#06210f!important;text-decoration:none;font-weight:800;padding:10px 18px;"
       "border-radius:999px;white-space:nowrap}.kb-btn:hover{background:#16a34a}"
       "@media(max-width:560px){.keepbar{font-size:13.5px;gap:8px;padding:8px 12px}.kb-btn{padding:9px 16px}}")
