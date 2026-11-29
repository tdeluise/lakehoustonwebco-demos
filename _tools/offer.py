"""The $29/month offer, in one place.

Price, button labels, the Square checkout link, and the "Make it mine" bar
all come from here. build_demos.py, build_pro.py, the SEO pages, the outreach
email, and _tools/insert_offer.py import this module so a future demo picks
the offer up automatically.

The public checkout URL is SQUARE_CHECKOUT_URL, from the environment or from
config/square.json. It is not a secret (it is a link we put on the page).
Until it is set, the button is an sms: link to Todd. Access tokens and the
Square webhook signature key never live here: those are Worker secrets.
"""
import html
import json
import os
import re
import unicodedata
from urllib.parse import quote

PRICE_CENTS = 2900
PRICE_DISPLAY = "$29"
PRICE_PER = "$29/month"
OFFER_SHORT = "$29/month, cancel anytime"
BUTTON_EN = "Make it mine"
BUTTON_ES = "Quédatela"
# Exact Spanish line shown under the English offer for Spanish-eligible businesses.
LINE_ES = "Quédesela por $29 al mes"
PHONE_DISPLAY = "(979) 355-0557"
PHONE_SMS = "+19793550557"
SMS_BODY = "I want to keep the website you made for {name} ({slug})."

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONFIG_PATH = os.path.join(ROOT, "config", "square.json")

# Food words that mark a likely Spanish-speaking restaurant, taqueria, food truck,
# panaderia, marisqueria, pupuseria, and the like. Matched on the business name
# and category text already in the JSON. Not used on addresses, and not on a
# generic "restaurant" or "bakery" by itself (a donut shop is not a panaderia).
_FOOD_TERMS = (
    "taqueria", "taquerias", "taco", "tacos", "torta", "tortas", "tortilleria",
    "panaderia", "pasteleria", "pan dulce", "pupuseria", "pupusa", "pupusas",
    "marisco", "mariscos", "marisqueria", "birria", "birrieria", "carnitas", "carnita",
    "mexican", "mexicano", "mexicana", "mexico", "antojito", "antojitos",
    "paleteria", "neveria", "heladeria", "carniceria", "tamal", "tamales", "tamale",
    "elote", "quesadilla", "raspado", "raspados", "lonchera", "taquero", "taqueros",
    "barbacoa", "menudo", "pozole", "gordita", "huarache", "cemita", "polleria",
    "asadero", "cenaduria", "fonda", "jalisco", "oaxaca", "michoacan", "yucatan",
    "sinaloa", "poblano", "poblana", "veracruz", "guanajuato", "potosino", "potosina",
    "salvadoreno", "salvadorena", "hondureno", "comida mexicana", "bolillo",
)
_TERM_RE = re.compile(r"\b(?:" + "|".join(re.escape(t) for t in _FOOD_TERMS) + r")\b", re.I)
_THEMES = {"taqueria", "mariscos"}


def fold(s):
    s = unicodedata.normalize("NFKD", str(s))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def _bits(b):
    """Name and category text only. City and street are not a language signal."""
    vals = []
    for key in ("name", "short", "eyebrow", "theme", "ind", "category", "h1", "tagline", "lead", "svc_title"):
        v = b.get(key)
        if isinstance(v, str):
            vals.append(v)
    for key in ("badges", "chips"):
        for item in b.get(key) or []:
            if isinstance(item, str):
                vals.append(item)
    return " ".join(vals)


def spanish_eligible(b):
    """True for taquerias, mariscos, and other businesses whose own name or category says so."""
    if not isinstance(b, dict):
        return False
    if fold(b.get("theme", "")) in _THEMES:
        return True
    return bool(_TERM_RE.search(fold(_bits(b))))


def checkout_url():
    """Public Square checkout link, or "" when the button should use sms:."""
    env = os.environ.get("SQUARE_CHECKOUT_URL", "").strip()
    if env:
        return env
    if os.path.exists(CONFIG_PATH):
        try:
            data = json.load(open(CONFIG_PATH, encoding="utf-8"))
        except (OSError, ValueError):
            return ""
        return str(data.get("SQUARE_CHECKOUT_URL") or "").strip()
    return ""


def sms_href(slug, name):
    body = SMS_BODY.format(name=name, slug=slug)
    return f"sms:{PHONE_SMS}?body={quote(body)}"


def checkout_href(slug, name):
    """Square link with the slug attached, or the sms: fallback."""
    base = checkout_url()
    if not base:
        return sms_href(slug, name)
    slug_q, name_q = quote(str(slug), safe=""), quote(str(name), safe="")
    if "{slug}" in base or "{name}" in base:
        return base.replace("{slug}", slug_q).replace("{name}", name_q)
    sep = "&" if "?" in base else "?"
    return f"{base}{sep}slug={slug_q}&name={name_q}"


def owner_destination(b):
    """Where a launched contact form sends. Uses only an email or phone already on the business."""
    email = str(b.get("email") or "").strip()
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return "mailto:" + email
    digits = re.sub(r"\D", "", str(b.get("phone") or ""))
    if len(digits) >= 10:
        return "sms:+1" + digits[-10:]
    return ""


# One line, shared with build_pro.py. Demos have no data-send, so this only
# opens the owner's mail or text app after the site is launched.
SUBMIT_QUOTE_JS = (
    "function submitQuote(e){e.preventDefault();var send=e.target.getAttribute('data-send');"
    "if(send){var lines=[];e.target.querySelectorAll('input,select,textarea').forEach(function(el){"
    "if(!el.value)return;var lab=el.closest('label'),name='';if(lab){var t=lab.cloneNode(true);"
    "t.querySelectorAll('input,select,textarea').forEach(function(n){n.remove()});"
    "name=(t.textContent||'').replace(/\\s+/g,' ').trim()}lines.push((name?name+': ':'')+el.value)});"
    "var body=encodeURIComponent(lines.join('\\n'));"
    "var href=send.indexOf('mailto:')===0?send+(send.indexOf('?')<0?'?':'&')+'subject='+"
    "encodeURIComponent('New request from the website')+'&body='+body:send+(send.indexOf('?')<0?'?':'&')+'body='+body;"
    "window.location.href=href}var f=$('#formFields'),th=$('#thanks');if(f)f.style.display='none';"
    "if(th)th.style.display='block';return false}"
)

_CSS = """
.lhwc-offer{position:relative;z-index:40;background:#0d2b2f;color:#f4f7f6;font:600 0.98rem/1.45 "Segoe UI",system-ui,sans-serif;padding:12px 52px 12px 16px}
.lhwc-offer-row{max-width:1040px;margin:0 auto;display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px}
.lhwc-offer p{margin:0}
.lhwc-offer-text{flex:1 1 280px;text-wrap:pretty}
.lhwc-offer strong{font-weight:800}
.lhwc-offer-btn{display:inline-flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;min-height:44px;padding:8px 16px;border-radius:999px;background:#f2b134;color:#0d2b2f !important;text-decoration:none;font-weight:800;line-height:1.15}
.lhwc-offer-btn-es{font-size:.82rem;font-weight:700}
.lhwc-offer-es{max-width:1040px;margin:6px auto 0 !important;font-weight:650}
html.lhwc-offer-off #lhwc-offer{display:none}
.lhwc-offer-x{position:absolute;top:6px;right:6px;width:44px;height:44px;border:0;border-radius:10px;background:transparent;color:#f4f7f6;font-size:1.5rem;line-height:1;cursor:pointer}
.lhwc-offer-btn:focus-visible,.lhwc-offer-x:focus-visible{outline:3px solid #fff;outline-offset:2px}
@media (max-width:560px){.lhwc-offer{font-size:.92rem;padding-right:50px}}
@media (forced-colors: active){.lhwc-offer{border:1px solid CanvasText}}
@media (prefers-reduced-motion: reduce){.lhwc-offer,.lhwc-offer-btn{transition:none}}
""".strip()

_HEAD_JS = (
    "try{if(sessionStorage.getItem('lhwc-offer-dismissed')==='1')"
    "document.documentElement.classList.add('lhwc-offer-off')}catch(e){}"
)

_BAR_JS = (
    "(function(){var bar=document.getElementById('lhwc-offer');if(!bar)return;"
    "var btn=bar.querySelector('.lhwc-offer-x');if(!btn)return;"
    "btn.addEventListener('click',function(){document.documentElement.classList.add('lhwc-offer-off');"
    "try{sessionStorage.setItem('lhwc-offer-dismissed','1')}catch(err){}});})();"
)

HEAD_START = "<!-- lhwc-offer:head -->"
HEAD_END = "<!-- /lhwc-offer:head -->"
BAR_START = "<!-- lhwc-offer:bar -->"
BAR_END = "<!-- /lhwc-offer:bar -->"


def head_block():
    return (
        f"{HEAD_START}\n<style id=\"lhwc-offer-style\">\n{_CSS}\n</style>\n"
        f"<script>{_HEAD_JS}</script>\n{HEAD_END}\n"
    )


def bar_block(name, slug, spanish):
    """The top bar. spanish adds the Spanish line and the Spanish button label."""
    href = checkout_href(slug, name)
    safe_name = html.escape(str(name), quote=True)
    safe_href = html.escape(href, quote=True)
    es_btn = f'<span class="lhwc-offer-btn-es" lang="es">{html.escape(BUTTON_ES)}</span>' if spanish else ""
    es_line = f'\n  <p class="lhwc-offer-es" lang="es">{html.escape(LINE_ES)}</p>' if spanish else ""
    body = f"""{BAR_START}
<div id="lhwc-offer" class="lhwc-offer" role="region" aria-label="Keep this website">
  <div class="lhwc-offer-row">
    <p class="lhwc-offer-text">This website was made for <strong>{safe_name}</strong>. Keep it for {PRICE_PER}, cancel anytime.</p>
    <a class="lhwc-offer-btn" href="{safe_href}">{html.escape(BUTTON_EN)}{es_btn}</a>
  </div>{es_line}
  <button type="button" class="lhwc-offer-x" aria-label="Dismiss offer">\u00d7</button>
</div>
<script>{_BAR_JS}</script>
{BAR_END}
"""
    return body


def strip_offer(page):
    """Remove the bar blocks. Used to prove an insertion did not touch the rest of the page."""
    page = re.sub(re.escape(HEAD_START) + r".*?" + re.escape(HEAD_END) + r"\n?", "", page, count=1, flags=re.S)
    page = re.sub(re.escape(BAR_START) + r".*?" + re.escape(BAR_END) + r"\n?", "", page, count=1, flags=re.S)
    return page


def email_keep_sentence():
    return ("If you like it, you can keep it for $29 a month and cancel anytime, "
            "with any changes you want. If not, no worries.")


if __name__ == "__main__":
    assert LINE_ES == "Quédesela por $29 al mes"
    assert PRICE_CENTS == 2900 and BUTTON_EN == "Make it mine" and BUTTON_ES == "Quédatela"
    os.environ.pop("SQUARE_CHECKOUT_URL", None)
    href = checkout_href("mi-pueblo-taqueria", "Mi Pueblo Taqueria")
    assert href.startswith("sms:+19793550557?body=")
    assert "Mi%20Pueblo" in href and "mi-pueblo-taqueria" in href
    os.environ["SQUARE_CHECKOUT_URL"] = "https://checkout.example/checkout"
    linked = checkout_href("mi-pueblo-taqueria", "Mi Pueblo")
    assert "slug=mi-pueblo-taqueria" in linked and linked.startswith("https://checkout.example/checkout?")
    os.environ["SQUARE_CHECKOUT_URL"] = "https://square.example/buy?ref={slug}"
    assert checkout_href("abc", "N").endswith("ref=abc")
    os.environ.pop("SQUARE_CHECKOUT_URL", None)
    assert spanish_eligible({"theme": "taqueria", "name": "North Side Grill"})
    assert spanish_eligible({"name": "Amas Mexican Restaurant", "theme": "diner"})
    assert spanish_eligible({"name": "La Panaderia", "ind": "cake"})
    assert spanish_eligible({"name": "Tacos El Rey Food Truck", "theme": "diner"})
    assert not spanish_eligible({"name": "Donut Hole", "theme": "bakery", "city": "Houston"})
    assert not spanish_eligible({"name": "Z-Man's Pressure Washing", "ind": "pressure", "city": "Mexico"})
    assert not spanish_eligible({"name": "Soul Food Kitchen", "theme": "diner"})
    assert owner_destination({"phone": "(979) 775-0600"}) == "sms:+19797750600"
    assert owner_destination({"email": "owner@example.com", "phone": "555"}) == "mailto:owner@example.com"
    assert owner_destination({}) == ""
    block = bar_block("Mi Pueblo", "mi-pueblo", True)
    assert "Quédesela por $29 al mes" in block and BUTTON_ES in block and 'id="lhwc-offer"' in block
    assert "Quédesela" not in bar_block("Donut Hole", "donut-hole", False)
    assert strip_offer("HEAD" + head_block() + "MID" + bar_block("A", "a", False) + "TAIL") == "HEADMIDTAIL"
    print("offer.py ok")
