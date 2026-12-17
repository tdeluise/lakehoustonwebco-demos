"""Restaurant and bar layout for the pro demo builder.

Used when a _tools/pro record sets "layout": "restaurant".
Visuals are CSS and SVG illustrations, not photos of the business.
The reserve form never submits.
"""
import html
import re
from urllib.parse import quote_plus


def e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def hl(s):
    return re.sub(r"\*(.+?)\*", r'<span class="hl">\1</span>', e(s))


def tel(p):
    d = re.sub(r"\D", "", p or "")
    return "+1" + d[-10:] if len(d) >= 10 else ""


def mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def lum(hexc):
    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))

    def f(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


FONTS = {
    "cinzel": ("'Cinzel', Georgia, serif", "family=Cinzel:wght@600;800&family=Inter:wght@400;500;600;700", 800),
    "fraunces": ("'Fraunces', Georgia, serif", "family=Fraunces:opsz,wght@9..144,600;800&family=Inter:wght@400;500;600;700", 700),
    "anton": ("'Anton', Impact, sans-serif", "family=Anton&family=Inter:wght@400;500;600;700", 400),
    "bebas": ("'Bebas Neue', 'Arial Narrow', sans-serif", "family=Bebas+Neue&family=Inter:wght@400;500;600;700", 400),
    "archivo": ("'Archivo Black', Inter, sans-serif", "family=Archivo+Black&family=Inter:wght@400;500;600;700", 400),
    "playfair": ("'Playfair Display', Georgia, serif", "family=Playfair+Display:wght@700;800&family=Inter:wght@400;500;600;700", 800),
    "dmserif": ("'DM Serif Display', Georgia, serif", "family=DM+Serif+Display&family=Inter:wght@400;500;600;700", 400),
    "oswald": ("'Oswald', 'Arial Narrow', sans-serif", "family=Oswald:wght@600;700&family=Inter:wght@400;500;600;700", 700),
    "outfit": ("'Outfit', Inter, sans-serif", "family=Outfit:wght@600;800&family=Inter:wght@400;500;600;700", 800),
    "rye": ("'Rye', Georgia, serif", "family=Rye&family=Inter:wght@400;500;600;700", 400),
    "righteous": ("'Righteous', sans-serif", "family=Righteous&family=Inter:wght@400;500;600;700", 400),
    "barlow": ("'Barlow Condensed', 'Arial Narrow', sans-serif", "family=Barlow+Condensed:wght@700;800&family=Inter:wght@400;500;600;700", 800),
    "unbounded": ("'Unbounded', Inter, sans-serif", "family=Unbounded:wght@600;800&family=Inter:wght@400;500;600;700", 800),
    "syne": ("'Syne', Inter, sans-serif", "family=Syne:wght@700;800&family=Inter:wght@400;500;600;700", 800),
    "literata": ("'Literata', Georgia, serif", "family=Literata:opsz,wght@7..72,650;800&family=Inter:wght@400;500;600;700", 700),
    "newsreader": ("'Newsreader', Georgia, serif", "family=Newsreader:opsz,wght@6..72,650;800&family=Inter:wght@400;500;600;700", 700),
    "abril": ("'Abril Fatface', Georgia, serif", "family=Abril+Fatface&family=Inter:wght@400;500;600;700", 400),
    "libre": ("'Libre Baskerville', Georgia, serif", "family=Libre+Baskerville:wght@700&family=Inter:wght@400;500;600;700", 700),
    "bricolage": ("'Bricolage Grotesque', Inter, sans-serif", "family=Bricolage+Grotesque:opsz,wght@12..96,700&family=Inter:wght@400;500;600;700", 800),
    "figtree": ("'Figtree', Inter, sans-serif", "family=Figtree:wght@600;800&family=Inter:wght@400;500;600;700", 800),
}


def palette(br):
    a1, a2 = br["a1"], br.get("a2", br["a1"])
    mode = br.get("mode", "dark")
    if mode == "dark":
        base = br.get("bg", "#100e12")
        return dict(bg=base, bg2=mix(base, a1, .10), card=mix(base, a1, .16), line=mix(base, a1, .30),
                    text=mix("#f7f4ef", a1, .05), muted=mix("#b3aa9f", a1, .18), a1=a1, a2=a2, mode=mode)
    base = br.get("bg", "#fbf6ee")
    return dict(bg=base, bg2=mix(base, a1, .10), card="#fffdf9", line=mix(base, a1, .28),
                text=mix("#1c1410", a1, .18), muted=mix("#6d5b4e", a1, .12), a1=a1, a2=a2, mode=mode)


# Distinct illustrated scenes. Colors come from the page palette.
SCENES = {
    "spiral": '''<path d="M200 200h18a18 18 0 0 1 0 36 36 36 0 0 1-36-36 54 54 0 0 1 54-54 72 72 0 0 1 72 72 90 90 0 0 1-90 90 108 108 0 0 1-108-108 126 126 0 0 1 126-126" fill="none" stroke="var(--a1)" stroke-width="8" stroke-linecap="round"/>
      <circle cx="218" cy="218" r="6" fill="var(--a2)"/>''',
    "palma": '''<circle cx="270" cy="120" r="36" fill="var(--a2)"/>
      <path d="M200 340c0-90 8-150 8-190" stroke="var(--a1)" stroke-width="8" fill="none"/>
      <path d="M208 160c-70-50-110-20-130 10 50 10 90 10 130-10zM208 160c70-60 120-20 140 16-50 6-96 4-140-16zM208 175c-40 50-30 100 0 120 20-40 28-80 0-120zM208 175c50 40 90 40 130 10-30-30-70-36-130-10z" fill="var(--a1)"/>''',
    "scoreboard": '''<rect x="70" y="90" width="260" height="150" rx="16" fill="none" stroke="var(--a1)" stroke-width="8"/>
      <path d="M100 140h70M230 140h70M100 185h70M230 185h70" stroke="var(--a2)" stroke-width="10" stroke-linecap="round"/>
      <path d="M40 280h320M40 300h320M200 250v90M120 300l80-50 80 50" fill="none" stroke="var(--a1)" stroke-width="6" opacity=".8"/>''',
    "daiquiri": '''<path d="M145 150h110l-14 150a20 20 0 0 1-20 16h-42a20 20 0 0 1-20-16z" fill="var(--a1)"/>
      <ellipse cx="200" cy="150" rx="62" ry="22" fill="var(--a2)"/>
      <path d="M168 118c8-28 56-28 64 0" fill="none" stroke="var(--a2)" stroke-width="8" stroke-linecap="round"/>
      <circle cx="250" cy="168" r="16" fill="none" stroke="var(--a2)" stroke-width="6"/>''',
    "shell": '''<path d="M40 250c40 20 80 20 120 0s80-20 120 0 80 20 80 0" fill="none" stroke="var(--a2)" stroke-width="8" stroke-linecap="round"/>
      <path d="M40 290c40 20 80 20 120 0s80-20 120 0 80 20 80 0" fill="none" stroke="var(--a1)" stroke-width="8" stroke-linecap="round"/>
      <path d="M200 250c-70-20-90-110-20-150 70 10 110 80 20 150z" fill="var(--a1)"/>
      <path d="M190 210c10-40 30-70 50-90" fill="none" stroke="var(--a2)" stroke-width="4"/>''',
    "comal": '''<ellipse cx="200" cy="230" rx="120" ry="36" fill="none" stroke="var(--a1)" stroke-width="10"/>
      <ellipse cx="200" cy="214" rx="100" ry="26" fill="var(--a1)" opacity=".35"/>
      <path d="M250 120c30 10 40 40 20 60-30-6-40-30-20-60z" fill="var(--a2)"/>
      <path d="M300 150c20 24 8 50-16 54 4-28 2-44 16-54z" fill="var(--a1)"/>''',
    "michelada": '''<path d="M160 110h70l10 190H150z" fill="var(--a1)"/>
      <path d="M168 110h54l-8 24H176z" fill="var(--a2)"/>
      <circle cx="268" cy="150" r="28" fill="none" stroke="var(--a2)" stroke-width="8"/>
      <path d="M268 122v56M240 150h56" stroke="var(--a2)" stroke-width="4"/>
      <circle cx="175" cy="128" r="3" fill="var(--bg)"/><circle cx="190" cy="122" r="3" fill="var(--bg)"/><circle cx="206" cy="128" r="3" fill="var(--bg)"/>''',
    "stew": '''<path d="M90 200h220c-10 70-50 110-110 110S100 270 90 200z" fill="var(--a1)"/>
      <ellipse cx="200" cy="200" rx="116" ry="28" fill="var(--a2)"/>
      <path d="M160 140c0-30 10-30 10-60M200 130c0-30 8-24 8-58M236 146c0-26 12-28 12-54" fill="none" stroke="var(--a2)" stroke-width="6" stroke-linecap="round"/>''',
    "spots": '''<g fill="none" stroke="var(--a1)" stroke-width="8">
        <circle cx="150" cy="150" r="36"/><circle cx="150" cy="150" r="10" fill="var(--a2)" stroke="none"/>
        <circle cx="250" cy="170" r="44"/><circle cx="250" cy="170" r="12" fill="var(--a2)" stroke="none"/>
        <circle cx="180" cy="260" r="30"/><circle cx="180" cy="260" r="8" fill="var(--a1)" stroke="none"/>
        <circle cx="270" cy="270" r="22"/></g>''',
    "chili": '''<path d="M120 230c40-90 140-120 190-40-40 20-70 16-110 36-30 16-60 24-80 4z" fill="var(--a1)"/>
      <path d="M250 150c20-40 50-30 40 0" fill="none" stroke="var(--a2)" stroke-width="8" stroke-linecap="round"/>
      <path d="M150 250c20 40 90 50 130 10-50 6-90-6-130-10z" fill="var(--a2)"/>''',
    "grill": '''<circle cx="200" cy="210" r="90" fill="none" stroke="var(--a1)" stroke-width="10"/>
      <path d="M140 190h120M140 214h120M140 238h120" stroke="var(--a2)" stroke-width="6"/>
      <path d="M250 80l40 70M270 78l36 74" stroke="var(--a1)" stroke-width="6" stroke-linecap="round"/>''',
    "frond": '''<path d="M200 340c10-80 10-140 0-220" stroke="var(--a1)" stroke-width="8" fill="none"/>
      <path d="M200 140c-80 20-120 80-80 120 40-30 70-36 80-20zM200 160c80-10 130 40 110 100-40-36-80-40-110-16zM200 200c-70 40-80 100-30 130 16-40 28-70 30-90zM200 210c60 30 100 80 70 120-20-40-40-64-70-70z" fill="var(--a1)"/>''',
    "lights": '''<path d="M40 120c80 40 120 40 160 0s100-30 160 10" fill="none" stroke="var(--a2)" stroke-width="4"/>
      <g fill="var(--a1)"><ellipse cx="80" cy="160" rx="16" ry="24"/><ellipse cx="160" cy="178" rx="16" ry="24"/><ellipse cx="240" cy="160" rx="16" ry="24"/><ellipse cx="320" cy="150" rx="16" ry="24"/></g>
      <g fill="var(--a2)"><circle cx="80" cy="150" r="5"/><circle cx="160" cy="168" r="5"/><circle cx="240" cy="150" r="5"/><circle cx="320" cy="140" r="5"/></g>''',
    "tavern": '''<path d="M130 120h90v150a40 40 0 0 1-40 40h-10a40 40 0 0 1-40-40z" fill="var(--a1)"/>
      <path d="M220 150h40a30 30 0 0 1 0 60h-36" fill="none" stroke="var(--a1)" stroke-width="10"/>
      <path d="M148 120c10 24 44 24 54 0" fill="var(--a2)"/>
      <path d="M110 330h180" stroke="var(--a2)" stroke-width="8" stroke-linecap="round"/>''',
    "birria": '''<path d="M80 190h240c-8 80-60 130-120 130S88 270 80 190z" fill="var(--a1)"/>
      <ellipse cx="200" cy="190" rx="124" ry="30" fill="var(--a2)"/>
      <path d="M150 190c20 16 80 16 100 0" fill="none" stroke="var(--bg)" stroke-width="6" opacity=".5"/>
      <circle cx="300" cy="130" r="22" fill="none" stroke="var(--a2)" stroke-width="8"/>''',
    "oak": '''<path d="M200 300c-10-40 0-70 0-110 40-10 80 10 90 50-30 8-60 8-90 0-30 20-70 16-90-10 20-30 60-40 90-10z" fill="var(--a1)"/>
      <path d="M40 320c50 16 90 16 140 0s90-16 140 0" fill="none" stroke="var(--a2)" stroke-width="8" stroke-linecap="round"/>''',
    "tortilla": '''<ellipse cx="200" cy="250" rx="110" ry="28" fill="var(--a1)"/>
      <ellipse cx="200" cy="230" rx="110" ry="28" fill="var(--a2)"/>
      <ellipse cx="200" cy="210" rx="110" ry="28" fill="var(--a1)"/>
      <path d="M120 160c30-40 130-40 160 0" fill="none" stroke="var(--a2)" stroke-width="8" stroke-linecap="round"/>''',
    "salt": '''<path d="M155 120h90l12 190H143z" fill="var(--a1)"/>
      <path d="M150 118h100" stroke="var(--a2)" stroke-width="14" stroke-linecap="round"/>
      <circle cx="168" cy="112" r="4" fill="var(--a2)"/><circle cx="188" cy="104" r="4" fill="var(--a2)"/><circle cx="210" cy="108" r="4" fill="var(--a2)"/><circle cx="230" cy="100" r="4" fill="var(--a2)"/>
      <path d="M175 180h50" stroke="var(--a2)" stroke-width="8" stroke-linecap="round"/>''',
    "mug": '''<path d="M120 130h130v140a30 30 0 0 1-30 30H150a30 30 0 0 1-30-30z" fill="var(--a1)"/>
      <path d="M250 160h28a28 28 0 0 1 0 56h-28" fill="none" stroke="var(--a2)" stroke-width="10"/>
      <path d="M140 130c16 20 64 20 90 0" fill="var(--a2)"/>''',
    "skillet": '''<circle cx="190" cy="200" r="100" fill="none" stroke="var(--a1)" stroke-width="14"/>
      <path d="M290 200h70" stroke="var(--a1)" stroke-width="16" stroke-linecap="round"/>
      <circle cx="160" cy="180" r="22" fill="var(--a2)"/><circle cx="214" cy="200" r="22" fill="var(--a2)"/>
      <circle cx="170" cy="230" r="16" fill="var(--a1)"/>''',
}


CSS = r"""
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{background:var(--bg);color:var(--text);font-family:Inter,system-ui,sans-serif;line-height:1.6;overflow-x:hidden}
a{color:inherit;text-decoration:none}
img,svg{display:block;max-width:100%}
.wrap{max-width:1120px;margin:0 auto;padding:0 22px}
h1,h2,h3{font-family:var(--disp);font-weight:var(--dw);line-height:1.05;letter-spacing:-.02em}
.eyebrow{display:inline-block;color:var(--a2);font-weight:700;font-size:.78rem;letter-spacing:.16em;text-transform:uppercase;margin-bottom:12px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:14px 22px;border-radius:999px;font-weight:700;border:0;cursor:pointer;font-size:1rem;font-family:Inter,system-ui,sans-serif;transition:transform .2s}
.btn-primary{background:var(--a1);color:var(--on);box-shadow:0 10px 28px -14px var(--a1)}
.btn-primary:hover{transform:translateY(-2px)}
.btn-ghost{border:1.5px solid var(--line);color:var(--text);background:transparent}
.demo{background:var(--a1);color:var(--on);text-align:center;font-size:.82rem;padding:8px 16px;font-weight:600}
nav{position:sticky;top:0;z-index:40;background:color-mix(in srgb,var(--bg) 86%,transparent);backdrop-filter:blur(16px);border-bottom:1px solid var(--line)}
nav .wrap{display:flex;align-items:center;justify-content:space-between;height:72px;gap:12px}
.logo-mark{font-family:var(--disp);font-weight:var(--dw);font-size:1.25rem;letter-spacing:-.02em;white-space:nowrap}
.nav-links{display:flex;gap:22px;color:var(--muted);font-weight:600;font-size:.95rem}
.nav-links a:hover{color:var(--text)}
.nav-cta{padding:10px 16px;font-size:.9rem}
.burger{display:none;background:none;border:0;color:var(--text);font-size:1.6rem;cursor:pointer}
.hero{position:relative;padding:84px 0 72px;overflow:hidden}
.hero::before{content:"";position:absolute;inset:0;background:radial-gradient(520px 320px at 90% 0%,var(--glow1),transparent 60%),radial-gradient(480px 360px at 0% 100%,var(--glow2),transparent 60%);pointer-events:none}
.hero-grid{display:grid;grid-template-columns:1.05fr .95fr;gap:48px;align-items:center;position:relative}
.hero h1{font-size:clamp(2.6rem,6vw,4.6rem)}
.hl{background:linear-gradient(90deg,var(--a1),var(--a2));-webkit-background-clip:text;background-clip:text;color:transparent}
.lead{font-size:1.12rem;color:var(--muted);margin:18px 0 28px;max-width:46ch}
.hero-ctas{display:flex;gap:12px;flex-wrap:wrap}
.badges{display:flex;gap:10px 18px;margin-top:28px;flex-wrap:wrap}
.badge{display:flex;align-items:center;gap:8px;color:var(--muted);font-size:.9rem;font-weight:600}
.badge i{width:8px;height:8px;border-radius:50%;background:var(--a2);box-shadow:0 0 10px var(--a2)}
.stage{position:relative;aspect-ratio:1;border-radius:28px;border:1px solid var(--line);overflow:hidden;background:var(--card)}
.stage-bg{position:absolute;inset:0;background:radial-gradient(circle at 30% 20%,var(--glow1),transparent 55%),radial-gradient(circle at 80% 80%,var(--glow2),transparent 50%),linear-gradient(160deg,var(--bg2),var(--bg))}
.stage svg{position:relative;width:100%;height:100%;padding:8%}
.stage-kicker{position:absolute;left:16px;bottom:16px;padding:8px 12px;border-radius:999px;background:color-mix(in srgb,var(--bg) 72%,transparent);border:1px solid var(--line);font-size:.75rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase}
section,header.hero{scroll-margin-top:84px}
section{padding:84px 0}
.sec-head{max-width:680px;margin-bottom:36px}
.sec-head.center{margin-left:auto;margin-right:auto;text-align:center}
.sec-head h2{font-size:clamp(2rem,4vw,3.1rem)}
.sec-head p,.sec-head div p{color:var(--muted);margin-top:12px;font-size:1.05rem}
.alt{background:var(--bg2);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:22px;border-top:4px solid var(--a1)}
.card.altc{border-top-color:var(--a2)}
.card h3{font-family:Inter,system-ui,sans-serif;font-weight:700;font-size:1.15rem;margin-bottom:8px;display:flex;justify-content:space-between;gap:10px}
.card p{color:var(--muted);font-size:.96rem}
.price{color:var(--a1);white-space:nowrap;font-variant-numeric:tabular-nums}
.gallery{display:grid;grid-template-columns:1.3fr .7fr;grid-template-rows:1fr 1fr;gap:14px}
.plate{position:relative;min-height:180px;border-radius:22px;overflow:hidden;border:1px solid var(--line)}
.plate.tall{grid-row:span 2;min-height:380px}
.plate .wash{position:absolute;inset:0}
.p0 .wash{background:radial-gradient(circle at 20% 20%,var(--glow1),transparent 50%),linear-gradient(160deg,var(--a1),var(--bg))}
.p1 .wash{background:repeating-linear-gradient(135deg,transparent 0 12px,color-mix(in srgb,var(--a2) 35%,transparent) 12px 14px),linear-gradient(var(--bg2),var(--a2))}
.p2 .wash{background:radial-gradient(circle at 70% 30%,var(--a2),transparent 40%),radial-gradient(circle at 30% 80%,var(--a1),transparent 42%),var(--card)}
.cap{position:absolute;left:14px;right:14px;bottom:14px;padding:12px 14px;border-radius:14px;background:color-mix(in srgb,var(--bg) 82%,transparent);backdrop-filter:blur(8px)}
.cap b{display:block}
.cap span{color:var(--muted);font-size:.88rem}
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;counter-reset:s}
.step{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px}
.step::before{counter-increment:s;content:"0" counter(s);font-family:var(--disp);font-size:2rem;color:transparent;-webkit-text-stroke:1.5px var(--a1);display:block;margin-bottom:8px}
.step h3{font-family:Inter,system-ui,sans-serif;font-weight:700;font-size:1.05rem;margin-bottom:6px}
.step p{color:var(--muted);font-size:.92rem}
.visit-grid{display:grid;grid-template-columns:1fr 1fr;gap:28px;align-items:start}
.addr{font-size:1.15rem;font-weight:700}
.hours{width:100%;border-collapse:collapse;margin-top:14px}
.hours th,.hours td{text-align:left;padding:8px 4px;border-bottom:1px dashed var(--line)}
.hours th{font-weight:650;width:42%}
.map{border:0;width:100%;height:320px;border-radius:18px;border:1px solid var(--line);background:var(--card)}
.fine{color:var(--muted);font-size:.88rem;margin-top:10px}
.contact-grid{display:grid;grid-template-columns:1fr 1fr;gap:36px}
form{background:var(--card);border:1px solid var(--line);border-radius:20px;padding:26px;display:grid;gap:14px}
label.f{display:grid;gap:6px;font-size:.84rem;font-weight:650;color:var(--muted)}
input,select,textarea{font:inherit;color:var(--text);background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:12px 12px;width:100%}
input:focus,select:focus,textarea:focus{outline:2px solid var(--a1);border-color:transparent}
.row2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.thanks{display:none;text-align:center;padding:24px 8px}
.ci{display:flex;gap:12px;align-items:center;margin:12px 0;font-weight:650}
.ci small{display:block;color:var(--muted);font-weight:500}
footer{border-top:1px solid var(--line);padding:28px 0 36px;color:var(--muted);font-size:.9rem}
footer .wrap{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;align-items:center}
.callbar{display:none}
.reveal{opacity:0;transform:translateY(16px);animation:rise .7s ease forwards}
@keyframes rise{to{opacity:1;transform:none}}
:focus-visible{outline:2px solid var(--a1);outline-offset:3px}
@media(max-width:900px){
  .hero-grid,.visit-grid,.contact-grid,.gallery{grid-template-columns:1fr}
  .stage{order:-1;aspect-ratio:16/10;max-height:300px}
  .plate.tall{grid-row:auto;min-height:220px}
  .cards,.steps{grid-template-columns:1fr 1fr}
  .nav-links{display:none;position:absolute;top:72px;left:0;right:0;flex-direction:column;gap:0;background:var(--bg2);border-bottom:1px solid var(--line)}
  .nav-links.open{display:flex}
  .nav-links a{padding:14px 20px;border-top:1px solid var(--line)}
  .burger{display:block}
  .nav-cta{display:none}
}
@media(max-width:600px){
  .wrap{padding:0 16px}
  section{padding:64px 0}
  .hero{padding:56px 0 48px}
  .cards,.steps,.row2{grid-template-columns:1fr}
  .callbar.show{display:flex;position:fixed;left:12px;right:12px;bottom:12px;z-index:50;gap:8px;padding:8px;border-radius:18px;background:color-mix(in srgb,var(--bg) 92%,transparent);border:1px solid var(--line);backdrop-filter:blur(10px)}
  .callbar a{flex:1}
  footer{padding-bottom:92px}
}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}.reveal{opacity:1;transform:none}}
"""


def cards_html(items, alt=False):
    out = []
    for item in items:
        price = f'<span class="price">{e(item["price"])}</span>' if item.get("price") else ""
        text = f'<p>{e(item.get("text", ""))}</p>' if item.get("text") else ""
        cls = "card altc" if alt else "card"
        out.append(f'<article class="{cls} reveal"><h3>{e(item.get("title", ""))}{price}</h3>{text}</article>')
    return "".join(out)


def page_restaurant(b):
    pal = palette(b["brand"])
    font = FONTS[b.get("font", "fraunces")]
    on = "#14110e" if lum(pal["a1"]) > 0.38 else "#ffffff"
    phone = b.get("phone") or ""
    phone_href = f"tel:{tel(phone)}" if tel(phone) else ""
    visual = b.get("visual", "skillet")
    scene = SCENES.get(visual, SCENES["skillet"])
    name = b["name"]

    nav = [("menu", "Menu"), ("drinks", "Drinks"), ("atmosphere", "Atmosphere")]
    if b.get("events"):
        nav.append(("events", "Events"))
    nav += [("visit", "Location" if not b.get("hours") else "Hours"), ("reserve", "Reserve")]
    nav_html = "".join(f'<a href="#{i}">{t}</a>' for i, t in nav)

    badges = "".join(f'<span class="badge"><i></i>{e(x)}</span>' for x in b.get("badges", []))
    reserve_label = b.get("reserve_label", "Reserve / order")
    if phone_href:
        primary = f'<a class="btn btn-primary" href="{phone_href}">Call {e(phone)}</a>'
        reserve = f'<a class="btn btn-ghost" href="{phone_href}">{e(reserve_label)}</a>'
        callbar = f'<div class="callbar"><a class="btn btn-primary" href="{phone_href}">Call</a><a class="btn btn-ghost" href="{phone_href}">{e(reserve_label)}</a></div>'
        nav_cta = f'<a class="btn btn-primary nav-cta" href="{phone_href}">{e(reserve_label)}</a>'
    else:
        primary = f'<a class="btn btn-primary" href="#reserve">Plan a visit</a>'
        reserve = f'<a class="btn btn-ghost" href="#menu">See the page</a>'
        callbar = ""
        nav_cta = '<a class="btn btn-primary nav-cta" href="#reserve">Plan a visit</a>'

    menu_note = f'<p class="fine">{e(b["menu_note"])}</p>' if b.get("menu_note") else ""
    drink_note = f'<p class="fine">{e(b["drinks_note"])}</p>' if b.get("drinks_note") else ""
    about = "".join(f"<p>{e(p)}</p>" for p in b.get("about", []))
    gallery = b.get("gallery") or []
    plates = []
    for i, g in enumerate(gallery[:3]):
        cls = "plate tall" if i == 0 else "plate"
        plates.append(
            f'<figure class="{cls} p{i}"><div class="wash"></div><figcaption class="cap"><b>{e(g.get("title", ""))}</b>'
            f'<span>{e(g.get("text", ""))}</span></figcaption></figure>'
        )
    why = cards_html(b.get("why") or [])
    steps = "".join(
        f'<div class="step reveal"><h3>{e(s.get("title", ""))}</h3><p>{e(s.get("text", ""))}</p></div>'
        for s in (b.get("steps") or [])
    )
    events_html = ""
    if b.get("events"):
        events_html = f'''<section id="events"><div class="wrap"><div class="sec-head reveal"><span class="eyebrow">Events</span><h2>{e(b.get("events_title", "What's posted publicly."))}</h2></div><div class="cards">{cards_html(b["events"], alt=True)}</div></div></section>'''

    hours_html = ""
    if b.get("hours"):
        rows = "".join(f"<tr><th scope='row'>{e(d)}</th><td>{e(h)}</td></tr>" for d, h in b["hours"])
        hours_html = f'<table class="hours"><tbody>{rows}</tbody></table>'
    hours_note = f'<p class="fine">{e(b["hours_note"])}</p>' if b.get("hours_note") else ""
    visit_title = "Hours and location" if b.get("hours") else "Location"

    lat, lon = b.get("lat"), b.get("lon")
    if lat and lon:
        lat, lon = float(lat), float(lon)
        bbox = f"{lon - 0.012:.5f}%2C{lat - 0.008:.5f}%2C{lon + 0.012:.5f}%2C{lat + 0.008:.5f}"
        embed = f"https://www.openstreetmap.org/export/embed.html?bbox={bbox}&amp;layer=mapnik&amp;marker={lat:.5f}%2C{lon:.5f}"
        link = f"https://www.openstreetmap.org/?mlat={lat:.5f}&mlon={lon:.5f}#map=17/{lat:.5f}/{lon:.5f}"
        map_html = f'<iframe class="map" title="Map showing {e(name)}" loading="lazy" src="{embed}"></iframe><p class="fine"><a href="{e(link)}">Open the map</a></p>'
    else:
        q = quote_plus(b.get("address") or f'{name} {b.get("city", "")}')
        link = "https://www.openstreetmap.org/search?query=" + q
        map_html = f'<p><a class="btn btn-ghost" href="{e(link)}">Search this address on the map</a></p>'
    if b.get("map_note"):
        map_html += f'<p class="fine">{e(b["map_note"])}</p>'

    social = []
    if b.get("fb"):
        social.append(f'<a class="ci" href="{e(b["fb"])}"><span>Facebook<small>Public page</small></span></a>')
    if b.get("ig"):
        social.append(f'<a class="ci" href="{e(b["ig"])}"><span>Instagram<small>Public profile</small></span></a>')
    if phone_href:
        social.insert(0, f'<a class="ci" href="{phone_href}"><span>{e(phone)}<small>Call</small></span></a>')

    logo = b.get("logo") or name
    desc = e((b.get("lead") or name)[:155])

    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>{e(name)} — {e(b.get("city", ""))}</title>
<meta name="description" content="{desc}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?{font[1]}&display=swap" rel="stylesheet">
<style>
:root{{--bg:{pal["bg"]};--bg2:{pal["bg2"]};--card:{pal["card"]};--line:{pal["line"]};--text:{pal["text"]};--muted:{pal["muted"]};--a1:{pal["a1"]};--a2:{pal["a2"]};--on:{on};--glow1:{pal["a1"]}55;--glow2:{pal["a2"]}44;--disp:{font[0]};--dw:{font[2]};color-scheme:{pal["mode"]}}}
{CSS}
</style>
</head>
<body>
<div class="demo">Website concept preview — prepared for {e(name)}</div>
<nav>
  <div class="wrap">
    <a class="logo-mark" href="#top">{e(logo)}</a>
    <div class="nav-links" id="navLinks">{nav_html}</div>
    {nav_cta}
    <button class="burger" id="burger" type="button" aria-label="Open menu">&#9776;</button>
  </div>
</nav>
<header class="hero" id="top">
  <div class="wrap hero-grid">
    <div>
      <span class="eyebrow">{e(b.get("eyebrow", b.get("city", "")))}</span>
      <h1>{hl(b.get("h1", name))}</h1>
      <p class="lead">{e(b.get("lead", ""))}</p>
      <div class="hero-ctas">{primary}{reserve}</div>
      <div class="badges">{badges}</div>
    </div>
    <div class="stage" aria-hidden="true"><div class="stage-bg"></div><svg viewBox="0 0 400 400">{scene}</svg><span class="stage-kicker">{e(b.get("cuisine", "Illustration"))}</span></div>
  </div>
</header>
<section id="menu">
  <div class="wrap">
    <div class="sec-head reveal"><span class="eyebrow">Menu</span><h2>{e(b.get("menu_title", "From the public menu."))}</h2><p>{e(b.get("menu_intro", ""))}</p></div>
    <div class="cards">{cards_html(b.get("menu") or [])}</div>
    {menu_note}
  </div>
</section>
<section id="drinks" class="alt">
  <div class="wrap">
    <div class="sec-head reveal"><span class="eyebrow">The bar</span><h2>{e(b.get("drinks_title", "Drinks"))}</h2><p>{e(b.get("drinks_intro", ""))}</p></div>
    <div class="cards">{cards_html(b.get("drinks") or [], alt=True)}</div>
    {drink_note}
  </div>
</section>
<section id="atmosphere">
  <div class="wrap">
    <div class="sec-head reveal"><span class="eyebrow">Atmosphere</span><h2>{e(b.get("atmosphere_title", "The room."))}</h2>
      <div style="color:var(--muted);margin-top:12px">{about}</div>
    </div>
    <div class="gallery">{"".join(plates)}</div>
    <p class="fine">Illustrations on this page are original graphics for the preview, not photos of the business.</p>
  </div>
</section>
{events_html}
<section id="why" class="alt">
  <div class="wrap">
    <div class="sec-head reveal"><span class="eyebrow">Why come by</span><h2>{e(b.get("why_title", "What we can say for sure."))}</h2></div>
    <div class="cards">{why}</div>
  </div>
</section>
<section id="process">
  <div class="wrap">
    <div class="sec-head reveal"><span class="eyebrow">A visit</span><h2>{e(b.get("steps_title", "From the page to the table."))}</h2></div>
    <div class="steps">{steps}</div>
  </div>
</section>
<section id="visit" class="alt">
  <div class="wrap visit-grid">
    <div>
      <span class="eyebrow">Find us</span>
      <h2>{e(visit_title)}</h2>
      <p class="addr">{e(b.get("address", ""))}</p>
      {f'<p><a href="{phone_href}">{e(phone)}</a></p>' if phone_href else ""}
      {hours_html}{hours_note}
    </div>
    <div>{map_html}</div>
  </div>
</section>
<section id="reserve">
  <div class="wrap contact-grid">
    <div>
      <span class="eyebrow">Reserve / order</span>
      <h2>{e(b.get("contact_title", "Call to reserve or order."))}</h2>
      <p class="lead">{e(b.get("contact_text", "The buttons on this page dial the public phone number. The form is only a preview."))}</p>
      {"".join(social)}
    </div>
    <form id="reserveForm">
      <div id="formFields" style="display:grid;gap:14px">
        <div class="row2"><label class="f">Name<input name="name" required placeholder="Your name" autocomplete="name"></label>
        <label class="f">Phone<input name="phone" type="tel" placeholder="{e(phone or "Your number")}" autocomplete="tel"></label></div>
        <div class="row2"><label class="f">Party size<select name="party"><option>1</option><option>2</option><option>3–4</option><option>5–8</option><option>9 or more</option><option>Ordering, not a table</option></select></label>
        <label class="f">Day<input name="day" type="text" placeholder="A day that works"></label></div>
        <label class="f">Note<textarea name="note" rows="4" placeholder="Ask about today's specials"></textarea></label>
        <button class="btn btn-primary" type="submit">{e(b.get("submit_label", "Request a table"))}</button>
        <p class="fine">Demo form. Nothing is sent, and no reservation is made.</p>
      </div>
      <div class="thanks" id="thanks"><h3>Noted on this page only.</h3><p>Nothing was sent. Call {e(phone) if phone else "the business"} to reserve or order.</p></div>
    </form>
  </div>
</section>
<footer><div class="wrap"><span>{e(name)} · {e(b.get("city", ""))}</span><span>Demo site prepared by Lake Houston Web Co. Not an official site.</span></div></footer>
{callbar}
<script>
document.getElementById('burger').onclick=function(){{document.getElementById('navLinks').classList.toggle('open')}};
document.querySelectorAll('#navLinks a').forEach(function(a){{a.onclick=function(){{document.getElementById('navLinks').classList.remove('open')}}}});
document.getElementById('reserveForm').onsubmit=function(ev){{ev.preventDefault();document.getElementById('formFields').style.display='none';document.getElementById('thanks').style.display='block';return false}};
(function(){{
  var bar=document.querySelector('.callbar'), hero=document.querySelector('.hero');
  if(!bar||!hero) return;
  function sync(){{
    var narrow=window.matchMedia('(max-width:600px)').matches;
    var past=hero.getBoundingClientRect().bottom<72;
    bar.classList.toggle('show', narrow&&past);
  }}
  addEventListener('scroll', sync, {{passive:true}});
  addEventListener('resize', sync);
  sync();
}})();
</script>
</body>
</html>
'''


def sources_restaurant(b):
    lines = [
        f"{b['name']} — demo prepared by Lake Houston Web Co, {b.get('built', 'Nov 29, 2026')}.",
        "",
        "Facts used on this page and where they came from:",
    ]
    lines += [f"- {s}" for s in b.get("sources", [])]
    if b.get("conflicts"):
        lines += ["", "Conflicts / left off the page:"] + [f"- {c}" for c in b["conflicts"]]
    lines += [
        "",
        "Hero, atmosphere panels and icons are CSS/SVG illustrations, not photos of this business.",
        "No reviews, ratings, prices, hours or owner names were invented.",
        "The reserve form does not submit anywhere.",
    ]
    return "\n".join(lines) + "\n"
