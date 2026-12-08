"""Category visuals for pro demos: illustrated heroes, galleries, why-us, and a map.

Art is CSS and SVG only. Nothing here is a photo of the business.
New sections render only when a business JSON asks for them, so older demos
stay the same.
"""
import html


def e(s):
    return html.escape(str(s), quote=True)


EXTRA_CSS = """
.scene-card{position:relative;aspect-ratio:1;border-radius:24px;overflow:hidden;border:1px solid var(--line);background:radial-gradient(circle at 18% 12%,var(--glow1),transparent 42%),radial-gradient(circle at 88% 88%,var(--glow2),transparent 46%),var(--card)}
.scene-card svg{width:100%;height:100%;display:block}
.gal{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.gcard{margin:0;background:var(--card);border:1px solid var(--line);border-radius:18px;overflow:hidden}
.gcard .scene-card{border:0;border-radius:0;aspect-ratio:1}
.gcard figcaption{padding:12px 14px 16px;font-weight:700;font-size:.95rem}
.gcard figcaption small{display:block;font-weight:500;color:var(--muted);margin-top:3px}
.why-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}
.why{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:22px 20px;border-top:4px solid var(--a1)}
.why h3{font-family:Inter,system-ui,sans-serif;font-weight:700;font-size:1.08rem;margin:0 0 8px}
.why p{color:var(--muted);font-size:.96rem;margin:0}
.place-grid{display:grid;grid-template-columns:1fr 1.05fr;gap:20px;align-items:stretch}
.placecard{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:22px}
.placecard h3{font-family:Inter,system-ui,sans-serif;font-weight:700;font-size:1.15rem;margin:0 0 8px}
.addr{font-weight:700;font-size:1.12rem;margin:0 0 8px}
.follow{font-size:clamp(1.25rem,3vw,1.6rem);font-weight:800;line-height:1.25;margin:0 0 12px}
.hours{width:100%;border-collapse:collapse;margin-top:12px;font-variant-numeric:tabular-nums}
.hours th,.hours td{text-align:left;padding:8px 4px;border-bottom:1px dashed var(--line);font-size:.95rem}
.hours th{width:44%;font-weight:600}
.shine-bar{animation:shine 3.2s ease-in-out infinite}
@keyframes shine{from{transform:translateX(-40px) skewX(-20deg)}to{transform:translateX(460px) skewX(-20deg)}}
.hours tr.today th,.hours tr.today td{background:color-mix(in srgb,var(--a1) 12%,transparent)}
.hours tr.today th::after{content:" · today";color:var(--a1);font-weight:800}
.mapframe{background:var(--card);border:1px solid var(--line);border-radius:18px;overflow:hidden;display:flex;flex-direction:column;min-height:300px}
.mapframe iframe{flex:1;width:100%;min-height:260px;border:0}
.mapnote,.fine{color:var(--muted);font-size:.85rem}
.mapnote{padding:10px 14px}
.nomap{flex:1;min-height:260px;display:grid;place-items:center;text-align:center;padding:28px;background:radial-gradient(circle at 30% 20%,var(--glow1),transparent 55%),var(--bg)}
.socs{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.socs a{display:inline-flex;align-items:center;min-height:40px;padding:8px 14px;border-radius:999px;border:1px solid var(--line);font-weight:700;font-size:.9rem}
.socs a:hover{border-color:var(--a1)}
.illus{color:var(--muted);font-size:.85rem;margin-top:14px}
@media (max-width:800px){.place-grid,.gal{grid-template-columns:1fr}}
@media (max-width:1180px){
  .nav-links{display:none;position:absolute;top:70px;left:0;right:0;flex-direction:column;gap:0;background:var(--bg2);border-bottom:1px solid var(--line)}
  .nav-links.open{display:flex}
  .nav-links a{padding:16px 20px;border-top:1px solid var(--line)}
  .burger{display:block}
  .nav-cta{display:none}
}
"""


def _svg_open(prefix):
    return f'<svg viewBox="0 0 400 400" role="presentation"><defs>'


def cones_svg(prefix, variant):
    """variant 0 trio, 1 one cup, 2 cup plus citrus."""
    def one(x, y, sy, s=1):
        return f'''<g transform="translate({x} {y}) scale({s})">
          <rect x="-7" y="-78" width="8" height="92" rx="3" fill="{sy}" transform="rotate(16)"/>
          <ellipse cx="0" cy="-6" rx="46" ry="40" fill="url(#{prefix}ice)"/>
          <path d="M-28 -8h56l10 18H-38z" fill="{sy}" opacity=".9"/>
          <path d="M-40 10h80l18 78H-58z" fill="url(#{prefix}paper)"/>
          <path d="M-34 28h68" stroke="{sy}" stroke-width="6" fill="none" stroke-linecap="round"/>
        </g>'''
    if variant == 1:
        body = one(200, 210, "var(--a1)", 1.35)
    elif variant == 2:
        body = one(150, 220, "var(--a2)", 1.15) + f'<circle cx="300" cy="150" r="46" fill="#f2c94c"/><circle cx="300" cy="150" r="34" fill="#ffe58a"/><path d="M300 104v92M254 150h92" stroke="#e2b000" stroke-width="3"/>'
    else:
        body = one(90, 230, "#e23b4a", 0.92) + one(200, 214, "var(--a2)", 1.05) + one(310, 236, "#f2c94c", 0.88)
    return f'''<svg viewBox="0 0 400 400" role="presentation">
      <defs>
        <linearGradient id="{prefix}ice" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#c9f1fb"/></linearGradient>
        <linearGradient id="{prefix}paper" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#e7eef2"/></linearGradient>
      </defs>
      <rect width="400" height="400" fill="#e7f7fb"/>
      <circle cx="40" cy="40" r="90" fill="#fff" opacity=".45"/>
      <circle cx="360" cy="330" r="80" fill="var(--a1)" opacity=".12"/>
      {body}
    </svg>'''


def cups_svg(prefix, variant, palette):
    """palette: list of (liquid, foam) colors. variant picks composition."""
    def cup(x, liquid, foam, h=150):
        return f'''<g transform="translate({x} 250)">
          <path d="M-34 0h68l10 {h}H-44z" fill="#f7fbff" stroke="#d5e2ea" stroke-width="3"/>
          <path d="M-30 18h60l8 {h-28}H-38z" fill="{liquid}"/>
          <ellipse cx="0" cy="16" rx="32" ry="14" fill="{foam}"/>
          <ellipse cx="0" cy="16" rx="18" ry="7" fill="#fff" opacity=".85"/>
          <path d="M34 36h16a18 18 0 0 1 0 36H40" fill="none" stroke="#d5e2ea" stroke-width="4"/>
        </g>'''
    colors = palette
    if variant == 1:
        body = cup(200, colors[0][0], colors[0][1], 170)
    elif variant == 2:
        body = cup(130, colors[0][0], colors[0][1]) + cup(270, colors[-1][0], colors[-1][1], 130)
    else:
        body = "".join(cup(x, c[0], c[1], h) for x, c, h in ((100, colors[0], 140), (200, colors[1 % len(colors)], 168), (300, colors[2 % len(colors)], 132)))
    return f'''<svg viewBox="0 0 400 400" role="presentation">
      <rect width="400" height="400" fill="var(--card)"/>
      <circle cx="320" cy="70" r="70" fill="var(--a2)" opacity=".18"/>
      <circle cx="60" cy="300" r="80" fill="var(--a1)" opacity=".1"/>
      {body}
    </svg>'''


def truck_svg(prefix, sign, sky, ground, night=False):
    moon = '<circle cx="330" cy="68" r="28" fill="#f6e7b2"/>' if night else '<circle cx="330" cy="72" r="34" fill="#ffe08a"/>'
    stars = ""
    if night:
        stars = "".join(f'<circle cx="{x}" cy="{y}" r="2" fill="#fff"/>' for x, y in ((40, 40), (80, 90), (140, 36), (200, 70), (250, 30), (300, 110)))
    return f'''<svg viewBox="0 0 400 400" role="presentation">
      <defs>
        <linearGradient id="{prefix}sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sky[0]}"/><stop offset="1" stop-color="{sky[1]}"/></linearGradient>
      </defs>
      <rect width="400" height="400" fill="url(#{prefix}sky)"/>
      {stars}{moon}
      <rect x="0" y="300" width="400" height="100" fill="{ground}"/>
      <rect x="28" y="318" width="344" height="8" fill="#000" opacity=".25"/>
      <g>
        <rect x="48" y="168" width="210" height="120" rx="10" fill="var(--a1)"/>
        <rect x="64" y="184" width="120" height="52" rx="6" fill="#123" opacity=".35"/>
        <text x="124" y="218" text-anchor="middle" font-size="22" font-family="Inter,sans-serif" font-weight="800" fill="#fff">{e(sign)}</text>
        <path d="M258 200h70l28 40v48H258z" fill="var(--a2)"/>
        <path d="M278 214h40l16 22H278z" fill="#d7f1ff" opacity=".8"/>
        <circle cx="110" cy="292" r="28" fill="#1b1b1b"/><circle cx="110" cy="292" r="12" fill="#cfcfcf"/>
        <circle cx="300" cy="292" r="28" fill="#1b1b1b"/><circle cx="300" cy="292" r="12" fill="#cfcfcf"/>
        <rect x="70" y="150" width="150" height="16" rx="4" fill="#fff" opacity=".85"/>
      </g>
    </svg>'''


def frames_svg(prefix, variant):
    def frame(x, y, w, h, fill):
        return f'<g><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="#6b4428"/><rect x="{x+8}" y="{y+8}" width="{w-16}" height="{h-16}" fill="{fill}"/></g>'
    if variant == 1:
        inner = frame(110, 70, 180, 230, "#f3e6cf") + '<circle cx="200" cy="160" r="36" fill="var(--a1)" opacity=".8"/><rect x="160" y="210" width="80" height="10" fill="var(--a2)"/>'
    elif variant == 2:
        inner = frame(70, 90, 120, 160, "#efe2cf") + frame(210, 120, 120, 150, "#e7d3b5") + '<rect x="90" y="280" width="230" height="14" rx="3" fill="#6b4428"/>'
    else:
        inner = frame(40, 80, 100, 130, "#f6ead6") + frame(155, 50, 130, 170, "#f3e0c4") + frame(300, 100, 70, 100, "#efe6d4") + '<rect x="36" y="300" width="330" height="16" rx="3" fill="#5c3b24"/>'
    return f'''<svg viewBox="0 0 400 400" role="presentation">
      <rect width="400" height="400" fill="#f6f0e6"/>
      {inner}
    </svg>'''


def car_svg(prefix, variant):
    shine = f'<rect class="shine-bar" x="-80" y="150" width="50" height="90" fill="#fff" opacity=".35" transform="skewX(-20)"/>' if variant == 0 else ""
    return f'''<svg viewBox="0 0 400 400" role="presentation">
      <rect width="400" height="400" fill="#121418"/>
      <circle cx="300" cy="80" r="70" fill="#fff" opacity=".06"/>
      <path d="M40 250h320" stroke="#2a2e36" stroke-width="8"/>
      <path d="M70 240l28-58h150l40 58z" fill="#d9dde3"/>
      <path d="M108 188h120l22 40H96z" fill="#9fd7ff" opacity=".85"/>
      <path d="M68 240h270c8 0 16 10 16 18v22H52v-22c0-8 6-18 16-18z" fill="#f4f5f7"/>
      <circle cx="120" cy="282" r="28" fill="#1b1b1b"/><circle cx="120" cy="282" r="12" fill="#e8e8e8"/>
      <circle cx="290" cy="282" r="28" fill="#1b1b1b"/><circle cx="290" cy="282" r="12" fill="#e8e8e8"/>
      {shine}
    </svg>'''


def room_svg(prefix, variant):
    return f'''<svg viewBox="0 0 400 400" role="presentation">
      <rect width="400" height="400" fill="#f4f7f5"/>
      <rect x="70" y="60" width="260" height="250" rx="8" fill="#fff" stroke="var(--a1)" stroke-width="6"/>
      <path d="M200 60v250M70 185h260" stroke="var(--a2)" stroke-width="4"/>
      <circle cx="300" cy="110" r="8" fill="#fff"/>
      <circle cx="318" cy="96" r="4" fill="var(--a2)"/>
      <path d="M40 330h320" stroke="var(--a1)" stroke-width="6" stroke-linecap="round" opacity=".4"/>
    </svg>'''


def burger_svg(prefix, variant):
    sesame = "".join(f'<ellipse cx="{x}" cy="{y}" rx="5" ry="3" fill="#f3e2b0"/>' for x, y in ((150, 128), (190, 120), (230, 132), (210, 112)))
    return f'''<svg viewBox="0 0 400 400" role="presentation">
      <rect width="400" height="400" fill="#1a120c"/>
      <circle cx="320" cy="70" r="40" fill="var(--a2)" opacity=".5"/>
      <g transform="translate(200 210)">
        <path d="M-90 -70h180a70 70 0 0 1-180 0z" fill="#c9842a"/>
        {sesame}
        <rect x="-92" y="-8" width="184" height="16" rx="4" fill="#6fbf4a"/>
        <rect x="-96" y="14" width="192" height="22" rx="6" fill="#5a3418"/>
        <rect x="-88" y="42" width="176" height="14" rx="4" fill="#f2c200"/>
        <path d="M-96 62h192c0 28-30 48-96 48s-96-20-96-48z" fill="#e7b56a"/>
      </g>
    </svg>'''


def dog_svg(prefix, variant):
    return f'''<svg viewBox="0 0 400 400" role="presentation">
      <rect width="400" height="400" fill="#fbf6ee"/>
      <circle cx="200" cy="210" r="92" fill="#f0d7a2"/>
      <ellipse cx="120" cy="140" rx="28" ry="48" fill="#e2b56a" transform="rotate(-18 120 140)"/>
      <ellipse cx="280" cy="140" rx="28" ry="48" fill="#e2b56a" transform="rotate(18 280 140)"/>
      <ellipse cx="160" cy="210" rx="10" ry="14" fill="#3a3128"/>
      <ellipse cx="230" cy="210" rx="10" ry="14" fill="#3a3128"/>
      <ellipse cx="195" cy="242" rx="14" ry="10" fill="#c48b6a"/>
      <path d="M175 258c12 14 28 14 40 0" fill="none" stroke="#3a3128" stroke-width="4" stroke-linecap="round"/>
      <circle cx="90" cy="300" r="36" fill="var(--a1)" opacity=".15"/>
    </svg>'''


def coffee_rig(prefix, variant, dark=False):
    bg = "#1a1612" if dark else "#f7f1ea"
    cup = "#e7d3b0" if dark else "#fff"
    liquid = "#6b3a22" if variant != 2 else "#7d9a62"
    foam = "#f3e6d4" if variant != 2 else "#e7f0d8"
    return f'''<svg viewBox="0 0 400 400" role="presentation">
      <rect width="400" height="400" fill="{bg}"/>
      <circle cx="300" cy="80" r="46" fill="var(--a2)" opacity=".35"/>
      <g transform="translate(190 250)">
        <path d="M-70 10h140l16 90H-86z" fill="{cup}" stroke="var(--a1)" stroke-width="3"/>
        <path d="M-58 28h116l10 60H-68z" fill="{liquid}"/>
        <ellipse cx="0" cy="26" rx="58" ry="16" fill="{foam}"/>
        <path d="M70 40h22a24 24 0 0 1 0 48H78" fill="none" stroke="var(--a1)" stroke-width="5"/>
        <path d="M-20 -40c8 16 8 16 0 32M10 -50c8 16 8 16 0 32M-4 -18c6 12 6 12 0 24" fill="none" stroke="var(--a2)" stroke-width="3" stroke-linecap="round" opacity=".8"/>
      </g>
      <rect x="70" y="330" width="240" height="12" rx="6" fill="var(--a1)" opacity=".35"/>
    </svg>'''


HERO = {
    "cones": lambda b: cones_svg("h", 0),
    "sips": lambda b: cups_svg("h", 0, [("#ff8b7a", "#fff"), ("#d6ee7a", "#fff"), ("#ffe08a", "#fff6d0")]),
    "reef": lambda b: truck_svg("h", "REEF", ("#0e2428", "#163a40"), "#0b1c20", True),
    "vintage": lambda b: frames_svg("h", 0),
    "taco": lambda b: truck_svg("h", "TACOS", ("#1a0a0c", "#3a1014"), "#14080a", True),
    "morning": lambda b: truck_svg("h", "JEFA", ("#ffe7c2", "#ffd59a"), "#e7c39a", False),
    "diamond": lambda b: car_svg("h", 0),
    "blush": lambda b: cups_svg("h", 0, [("#6f4e37", "#f3e6d8"), ("#e7b7c4", "#fff"), ("#9caf84", "#f3f6ea")]),
    "iron": lambda b: coffee_rig("h", 0, True),
    "fresh": lambda b: room_svg("h", 0),
    "smash": lambda b: burger_svg("h", 0),
    "paws": lambda b: dog_svg("h", 0),
}

GALLERY = {
    "cones": lambda: [cones_svg("g0", 0), cones_svg("g1", 1), cones_svg("g2", 2)],
    "sips": lambda: [
        cups_svg("g0", 0, [("#ff8b7a", "#fff"), ("#d6ee7a", "#fff"), ("#ffe08a", "#fff")]),
        cups_svg("g1", 1, [("#6f4e37", "#f6e7d6")]),
        cones_svg("g2", 1),
    ],
    "reef": lambda: [
        truck_svg("g0", "REEF", ("#0e2428", "#163a40"), "#0b1c20", True),
        truck_svg("g1", "BEEF", ("#102028", "#1a3a44"), "#0e1c22", True),
        cups_svg("g2", 1, [("#1aa6a6", "#e7fffb")]),
    ],
    "vintage": lambda: [frames_svg("g0", 0), frames_svg("g1", 1), frames_svg("g2", 2)],
    "taco": lambda: [
        truck_svg("g0", "TACOS", ("#1a0a0c", "#3a1014"), "#14080a", True),
        truck_svg("g1", "CASH", ("#14080c", "#2a0c10"), "#100608", True),
        truck_svg("g2", "BRYAN", ("#1c1014", "#401820"), "#160c10", True),
    ],
    "morning": lambda: [
        truck_svg("g0", "JEFA", ("#ffe7c2", "#ffd59a"), "#e7c39a", False),
        truck_svg("g1", "AM", ("#fff1d6", "#ffd7a8"), "#efcba0", False),
        cups_svg("g2", 1, [("#e07a3d", "#ffe7c4")]),
    ],
    "diamond": lambda: [car_svg("g0", 0), car_svg("g1", 1), car_svg("g2", 1)],
    "blush": lambda: [
        cups_svg("g0", 0, [("#6f4e37", "#f3e6d8"), ("#e7b7c4", "#fff"), ("#9caf84", "#f3f6ea")]),
        cups_svg("g1", 1, [("#e7b7c4", "#fff")]),
        coffee_rig("g2", 2, False),
    ],
    "iron": lambda: [coffee_rig("g0", 0, True), coffee_rig("g1", 1, True), truck_svg("g2", "IRON", ("#1a1612", "#2a241c"), "#14110e", True)],
    "fresh": lambda: [room_svg("g0", 0), room_svg("g1", 1), room_svg("g2", 0)],
    "smash": lambda: [
        burger_svg("g0", 0),
        truck_svg("g1", "BEEF", ("#1a120c", "#3a2414"), "#140e0a", True),
        burger_svg("g2", 1),
    ],
    "paws": lambda: [dog_svg("g0", 0), dog_svg("g1", 1), dog_svg("g2", 0)],
}


def ftags(b):
    return "".join(f'<span class="ftag f{i}">{e(t)}</span>' for i, t in enumerate(b.get("badges", [])[:3]))


def scene_hero(b):
    kind = b.get("scene")
    if kind not in HERO:
        return ""
    label = b.get("scene_label", "Illustrated hero")
    return f'<div class="scene-card" aria-hidden="true" data-scene="{e(kind)}">{HERO[kind](b)}{ftags(b)}</div>'


def why_html(b):
    items = [x for x in b.get("why") or [] if len(x) >= 2]
    if not items:
        return ""
    cards = "".join(f'<article class="why reveal"><h3>{e(t)}</h3><p>{e(d)}</p></article>' for t, d in items)
    title = b.get("why_title", "Why us")
    return f'''<section id="why">
  <div class="wrap">
    <div class="sec-head reveal"><span class="eyebrow">Why us</span><h2>{e(title)}</h2></div>
    <div class="why-grid">{cards}</div>
  </div>
</section>'''


def gallery_html(b):
    kind = b.get("gallery")
    if kind not in GALLERY:
        return ""
    caps = b.get("gallery_caps") or []
    arts = GALLERY[kind]()
    cards = []
    for i, art in enumerate(arts):
        cap = caps[i] if i < len(caps) else "Illustrated"
        title, _, note = (cap + "||").partition("|")
        # caption may be "Title|note"
        if "|" in cap:
            title, note = cap.split("|", 1)
        else:
            title, note = cap, "Illustrated, not a photo."
        cards.append(f'<figure class="gcard reveal"><div class="scene-card" aria-hidden="true">{art}</div><figcaption>{e(title)}<small>{e(note)}</small></figcaption></figure>')
    return f'''<section id="gallery" class="alt">
  <div class="wrap">
    <div class="sec-head reveal"><span class="eyebrow">Gallery</span><h2>{e(b.get("gallery_title", "A look, illustrated."))}</h2>
      <p>{e(b.get("gallery_text", "Drawn for this demo. These are not photos of the business."))}</p></div>
    <div class="gal">{"".join(cards)}</div>
  </div>
</section>'''


def _socials(b):
    links = []
    if b.get("fb"):
        links.append(f'<a href="{e(b["fb"])}" target="_blank" rel="noopener">Facebook</a>')
    ig = b.get("ig_url") or (f'https://www.instagram.com/{b["ig"]}/' if b.get("ig") else "")
    if ig:
        links.append(f'<a href="{e(ig)}" target="_blank" rel="noopener">Instagram</a>')
    return f'<div class="socs">{"".join(links)}</div>' if links else ""


def place_html(b):
    p = b.get("place")
    if not p:
        return ""
    heading = p.get("heading") or ("Location" if not p.get("hours") else "Hours")
    bits = []
    if p.get("follow"):
        bits.append(f'<p class="follow">{e(p["follow"])}</p>')
    if p.get("address"):
        bits.append(f'<p class="addr">{e(p["address"])}</p>')
    if p.get("intro"):
        bits.append(f'<p>{e(p["intro"])}</p>')
    hours = p.get("hours") or {}
    if hours:
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        rows = "".join(
            f'<tr data-day="{i}"><th scope="row">{d}</th><td>{e(hours.get(d, "Not listed"))}</td></tr>'
            for i, d in enumerate(days)
        )
        bits.append(f'<table class="hours"><tbody>{rows}</tbody></table>')
    if p.get("hours_note"):
        bits.append(f'<p class="fine">{e(p["hours_note"])}</p>')
    phone = b.get("phone")
    if phone:
        digits = "".join(ch for ch in phone if ch.isdigit())
        href = "+1" + digits[-10:] if len(digits) >= 10 else digits
        bits.append(f'<p style="margin-top:12px"><a href="tel:{e(href)}"><b>Call {e(phone)}</b></a></p>')
    bits.append(_socials(b))
    if p.get("lat") is not None and p.get("lon") is not None:
        lat, lon = float(p["lat"]), float(p["lon"])
        bbox = f"{lon - 0.012:.5f}%2C{lat - 0.008:.5f}%2C{lon + 0.012:.5f}%2C{lat + 0.008:.5f}"
        src = f"https://www.openstreetmap.org/export/embed.html?bbox={bbox}&amp;layer=mapnik&amp;marker={lat:.5f}%2C{lon:.5f}"
        osm = f"https://www.openstreetmap.org/?mlat={lat:.5f}&amp;mlon={lon:.5f}#map=17/{lat:.5f}/{lon:.5f}"
        title = p.get("map_title") or f'Map of {b["name"]}'
        note = p.get("map_note") or "Map data from OpenStreetMap."
        visual = f'''<div class="mapframe">
      <iframe title="{e(title)}" loading="lazy" referrerpolicy="no-referrer-when-downgrade" src="{src}"></iframe>
      <p class="mapnote">{e(note)} <a href="{osm}" target="_blank" rel="noopener">Open the map</a></p>
    </div>'''
    else:
        visual = f'''<div class="mapframe"><div class="nomap"><p class="follow">{e(p.get("follow") or "No fixed stop is published.")}</p><p class="fine">No map pin, because a fixed address was not published.</p></div></div>'''
    script = ""
    if hours:
        script = (
            "<script>(function(){try{var d=new Intl.DateTimeFormat('en-US',{timeZone:'America/Chicago',weekday:'long'}).format(new Date());"
            "var i=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'].indexOf(d);"
            "document.querySelectorAll('#visit tr[data-day=\"'+i+'\"]').forEach(function(r){r.classList.add('today');});"
            "}catch(err){}})();</script>"
        )
    return f'''<section id="visit" class="alt">
  <div class="wrap">
    <div class="sec-head reveal"><span class="eyebrow">Find us</span><h2>{e(heading)}</h2></div>
    <div class="place-grid">
      <div class="placecard reveal">{"".join(bits)}</div>
      {visual}
    </div>
  </div>
</section>
{script}'''


def extras_html(b):
    return why_html(b) + gallery_html(b) + place_html(b)


def extra_nav(b):
    items = []
    if b.get("why"):
        items.append(("why", "Why Us"))
    if b.get("gallery"):
        items.append(("gallery", "Gallery"))
    if b.get("place"):
        heading = (b["place"].get("heading") or ("Location" if not b["place"].get("hours") else "Hours"))
        items.append(("visit", heading))
    return items
