#!/usr/bin/env python3
"""Build showpiece pages and the field route from _tools/showpieces/*.json.

Only facts in each JSON are printed. Usage:
  python3 _tools/showpieces/build.py <output root>
"""
import glob
import html
import json
import os
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROUTE = "field/bcs-k7"
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def e(s):
    return html.escape(str(s or ""), quote=True)


def em(s):
    import re
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", e(s))


def fmt_min(m):
    if m is None:
        return ""
    if m == 1440:
        return "12:00 AM"
    h, mi = divmod(int(m), 60)
    ap = "AM" if h < 12 else "PM"
    h12 = h % 12 or 12
    return f"{h12}:{mi:02d} {ap}"


def hour_label(row):
    if row.get("closed"):
        return "Closed"
    if row.get("open") is None:
        return "Not listed"
    return f"{fmt_min(row['open'])} – {fmt_min(row['close'])}"


def tel(phone):
    digits = "".join(ch for ch in phone if ch.isdigit())
    return "+1" + digits[-10:]


def load():
    out = []
    for path in sorted(glob.glob(os.path.join(HERE, "*.json"))):
        out.append(json.load(open(path, encoding="utf-8")))
    return out


def page(b):
    theme = b["theme"]
    phone = b["phone"]
    t = tel(phone)
    slug = b["slug"]
    hours_js = []
    rows = []
    for i, row in enumerate(b["hours"]):
        label = hour_label(row)
        hours_js.append({
            "closed": bool(row.get("closed")),
            "listed": row.get("open") is not None or bool(row.get("closed")),
            "open": row.get("open"),
            "close": row.get("close"),
            "label": label,
        })
        rows.append(
            f'<tr data-d="{i}"><th>{DAYS[i]}</th><td>{e(label)}</td></tr>'
        )
    options = "".join(
        f'<button type="button" data-opt="{e(opt)}">{e(opt)}</button>' for opt in b["feature"]["options"]
    )
    reviews = b.get("reviews") or []
    if reviews:
        cards = "".join(
            f'<figure><blockquote>“{e(r["text"])}”</blockquote><figcaption>— {e(r["name"])}, {e(r["where"])}</figcaption></figure>'
            for r in reviews
        )
        review_html = f'<section id="reviews"><p class="kicker">Reviews</p><h2>What people wrote</h2><p class="note">{e(b.get("review_note",""))}</p><div class="quotes">{cards}</div></section>'
    else:
        review_html = f'<section id="reviews"><p class="kicker">Reviews</p><h2>What is on record</h2><p class="note">{e(b.get("review_note",""))}</p></section>'
    rating = b.get("rating") or {}
    if rating.get("value"):
        count = f' · {e(rating["count"])} reviews' if rating.get("count") else ""
        rating_html = f'<p class="rating"><b>{e(rating["value"])}</b> on {e(rating["where"])}{count}</p>'
    else:
        rating_html = ""
    about = "".join(f"<p>{e(p)}</p>" for p in b["about"])
    links = "".join(
        f'<a class="textlink" href="{e(l["href"])}" target="_blank" rel="noopener">{e(l["label"])}</a>'
        for l in b.get("links") or []
    )
    sources = "".join(f"<li>{e(s)}</li>" for s in b["sources"])
    maps = "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(b["name"] + " " + b["address"])
    embed = "https://www.google.com/maps?q=" + urllib.parse.quote(b["address"]) + "&output=embed"
    name = b["name"]
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(name)} — {e(b["city"])}, TX</title>
<meta name="description" content="{e(b["lead"])}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family={theme["fonts"]}&display=swap" rel="stylesheet">
<style>
:root{{--bg:{theme["bg"]};--ink:{theme["ink"]};--muted:{theme["muted"]};--accent:{theme["accent"]};--accent2:{theme["accent2"]};--card:{theme["card"]};--line:{theme["line"]};--display:"{theme["display"]}",Georgia,serif;--body:"{theme["body"]}",system-ui,sans-serif}}
*{{box-sizing:border-box}}
html{{overflow-wrap:anywhere;overflow-x:clip;-webkit-text-size-adjust:100%}}
body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 var(--body)}}
img,svg,iframe{{max-width:100%}}
a{{color:inherit}}
.wrap{{max-width:760px;margin:0 auto;padding:0 16px}}
header{{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:14px 16px;position:sticky;top:0;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(10px);z-index:2}}
.brand{{font-family:var(--display);font-weight:760;font-size:1.25rem;text-decoration:none;min-width:0}}
.pill{{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:8px 14px;border-radius:999px;background:var(--accent);color:#fff;text-decoration:none;font-weight:750;flex:none}}
.hero{{padding:12px 0 8px}}
.kicker{{margin:0 0 8px;font-size:.78rem;font-weight:750;letter-spacing:.12em;text-transform:uppercase;color:var(--accent)}}
h1{{font-family:var(--display);font-size:clamp(2.3rem,11vw,4.2rem);line-height:.98;margin:0 0 12px;font-weight:760}}
h1 em{{font-style:normal;color:var(--accent2)}}
h2{{font-family:var(--display);font-size:clamp(1.7rem,6vw,2.3rem);line-height:1.1;margin:0 0 10px}}
.lead,.about p,.note{{color:var(--muted)}}
.lead{{font-size:1.12rem;margin:0 0 16px}}
.status{{display:inline-flex;align-items:center;gap:8px;font-weight:750;margin:0 0 16px;padding:8px 12px;border-radius:999px;background:var(--card);border:1px solid var(--line)}}
.status i{{width:10px;height:10px;border-radius:50%;background:#9aa}}
.status.open i{{background:#16a34a}}
.status.closed i{{background:#b91c1c}}
.actions{{display:grid;grid-template-columns:1fr 1fr;gap:10px}}
.btn{{display:flex;align-items:center;justify-content:center;min-height:52px;padding:12px 14px;border-radius:14px;text-decoration:none;font-weight:750;text-align:center}}
.btn.main{{background:var(--accent);color:#fff}}
.btn.ghost{{background:transparent;color:var(--ink);border:2px solid var(--line)}}
.rating{{font-weight:700}}
.rating b{{font-family:var(--display);font-size:1.8rem}}
section{{padding:28px 0}}
.opts{{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}}
.opts button{{font:700 16px/1.2 var(--body);color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:999px;padding:12px 14px;min-height:44px}}
.opts button.on{{background:var(--accent);color:#fff;border-color:var(--accent)}}
table{{width:100%;border-collapse:collapse}}
th,td{{text-align:left;padding:8px 0;border-bottom:1px solid var(--line);font-weight:600}}
td{{text-align:right;color:var(--muted);font-weight:500}}
tr.today th,tr.today td{{color:var(--accent);font-weight:800}}
.quotes{{display:grid;gap:12px}}
figure{{margin:0;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 16px}}
blockquote{{margin:0 0 8px}}
figcaption{{color:var(--muted);font-size:.95rem}}
.map{{border:0;width:100%;height:220px;border-radius:16px;background:var(--card)}}
footer{{padding:8px 0 96px;color:var(--muted);font-size:.92rem}}
footer ul{{padding-left:18px}}
.demo{{margin-top:16px;padding-top:12px;border-top:1px solid var(--line)}}
.textlink{{font-weight:750}}
.dock{{position:fixed;left:0;right:0;bottom:0;display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:10px 12px calc(10px + env(safe-area-inset-bottom));background:color-mix(in srgb,var(--bg) 92%,transparent);border-top:1px solid var(--line)}}
</style>
</head>
<body>
<header class="wrap" style="max-width:none">
  <a class="brand" href="#top">{e(b["short"])}</a>
  <a class="pill" href="tel:{t}">Call</a>
</header>
<main id="top" class="wrap">
  <section class="hero">
    <p class="kicker">{e(b["eyebrow"])}</p>
    <h1>{em(b["headline"])}</h1>
    <p class="lead">{e(b["lead"])}</p>
    <p class="status" id="open"><i></i><span>Checking hours</span></p>
    {rating_html}
    <div class="actions">
      <a class="btn main" href="tel:{t}">Call {e(phone)}</a>
      <a class="btn ghost" href="/claim/?b={e(slug)}">Make this mine</a>
    </div>
  </section>
  <section id="ask">
    <p class="kicker">{e(b["feature"]["kicker"])}</p>
    <h2>{e(b["feature"]["title"])}</h2>
    <div class="opts" id="opts">{options}</div>
    <p class="note">{e(b["feature"]["note"])}</p>
    <p style="margin-top:14px"><a class="btn main" id="send" href="sms:{t}">Text this to {e(b["short"])}</a></p>
  </section>
  <section class="about" id="about">
    <p class="kicker">About</p>
    <h2>{e(name)}</h2>
    {about}
    {links}
  </section>
  <section id="hours">
    <p class="kicker">Hours</p>
    <h2>When the door is open</h2>
    <table>{''.join(rows)}</table>
    <p class="note">{e(b["hours_note"])}</p>
    <p><a class="textlink" href="{e(maps)}" target="_blank" rel="noopener">Directions</a></p>
    <iframe class="map" title="Map to {e(name)}" loading="lazy" referrerpolicy="no-referrer-when-downgrade" src="{e(embed)}"></iframe>
  </section>
  {review_html}
</main>
<footer class="wrap">
  <p class="demo">Demo site prepared by Lake Houston Web Co. Not the official {e(name)} site. Nothing here is a price unless a source listed one.</p>
  <p><strong>Sources</strong></p>
  <ul>{sources}</ul>
</footer>
<div class="dock">
  <a class="btn main" href="tel:{t}">Call</a>
  <a class="btn ghost" href="/claim/?b={e(slug)}">Claim it</a>
</div>
<script src="/keep.js" defer data-offer="custom" data-name="{e(name)}"></script>
<script>
(function(){{
  var H = {json.dumps(hours_js)};
  var n = new Date(new Date().toLocaleString("en-US", {{timeZone:"America/Chicago"}}));
  var d = (n.getDay()+6)%7, m = n.getHours()*60+n.getMinutes(), row = H[d];
  var el = document.getElementById("open"), label = "Hours not listed for today";
  var cls = "status";
  if (row && row.closed) {{ label = "Closed today"; cls += " closed"; }}
  else if (row && row.open != null && m >= row.open && m < row.close) {{ label = "Open now · until " + row.label.split(" – ")[1]; cls += " open"; }}
  else if (row && row.open != null && m < row.open) {{ label = "Closed now · opens " + row.label.split(" – ")[0]; cls += " closed"; }}
  else if (row && row.open != null) {{ label = "Closed now"; cls += " closed"; }}
  el.className = cls; el.querySelector("span").textContent = label;
  var tr = document.querySelector('tr[data-d="'+d+'"]'); if (tr) tr.className = "today";
  var picked = new Set();
  var send = document.getElementById("send");
  var phone = {json.dumps("sms:" + t)};
  document.getElementById("opts").addEventListener("click", function(ev){{
    var b = ev.target.closest("button"); if (!b) return;
    var v = b.getAttribute("data-opt");
    if (picked.has(v)) {{ picked.delete(v); b.classList.remove("on"); }}
    else {{ picked.add(v); b.classList.add("on"); }}
    var list = Array.from(picked).join(", ");
    var body = list ? ("Hi, I'd like: " + list + ". Please call me back. (Sent from the Lake Houston Web Co preview.)") : "";
    send.href = body ? phone + "?&body=" + encodeURIComponent(body) : phone;
  }});
}})();
</script>
</body>
</html>
"""


def sources_txt(b):
    lines = [
        f'{b["name"]} — showpiece prepared by Lake Houston Web Co.',
        "Every fact on the page is listed here. Nothing was added from outside this file.",
        "Prices are omitted because none of these sources give a current price.",
        "",
    ]
    lines += [f"- {s}" for s in b["sources"]]
    if b.get("review_note"):
        lines += ["", b["review_note"]]
    lines += ["", b.get("hours_note", ""), ""]
    return "\n".join(lines)


def route(items):
    cards = []
    data = []
    for b in items:
        t = tel(b["phone"])
        url = f"https://lakehoustonwebco.com/{b['slug']}/"
        body = (
            f"Hi, this is Todd at Lake Houston Web Co. I made a website preview for {b['name']}: {url} "
            "The custom plan is $59 a month, nothing down, and the first month is free."
        )
        data.append({"slug": b["slug"], "name": b["name"], "opener": b["opener"], "url": url})
        cards.append(f"""
<article class="card" data-slug="{e(b['slug'])}">
  <p class="kicker">{e(b['city'])}</p>
  <h2>{e(b['name'])}</h2>
  <p class="opener">{e(b['opener'])}</p>
  <p class="url"><a href="/{e(b['slug'])}/">{e(url)}</a></p>
  <div class="row">
    <a class="btn" href="tel:{t}">Call {e(b['phone'])}</a>
    <a class="btn sms" href="sms:{t}?&body={e(urllib.parse.quote(body))}">Text the demo link</a>
  </div>
  <p class="latest" data-latest>No outcome yet</p>
  <div class="outs">
    <button type="button" data-out="Called">Called</button>
    <button type="button" data-out="Texted">Texted</button>
    <button type="button" data-out="Interested">Interested</button>
    <button type="button" data-out="Not now">Not now</button>
    <button type="button" data-out="No answer">No answer</button>
  </div>
</article>""")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BCS showpiece route | Lake Houston Web Co</title>
<style>
*{{box-sizing:border-box}}
html{{overflow-wrap:anywhere;overflow-x:clip}}
body{{margin:0;font:17px/1.45 system-ui,sans-serif;background:#0d2b2f;color:#f4f7f6}}
.wrap{{max-width:720px;margin:0 auto;padding:20px 16px 40px}}
h1{{font-size:clamp(2rem,8vw,2.8rem);line-height:1;margin:8px 0}}
h2{{margin:0 0 8px;font-size:1.35rem}}
a{{color:#f2b134}}
.card{{background:#14383d;border:1px solid #24555b;border-radius:18px;padding:16px;margin:14px 0}}
.kicker{{margin:0;letter-spacing:.12em;text-transform:uppercase;font-size:.75rem;color:#f2b134;font-weight:800}}
.opener{{font-size:1.05rem}}
.row,.outs{{display:grid;gap:8px}}
.row{{grid-template-columns:1fr}}
.btn,button{{display:flex;align-items:center;justify-content:center;min-height:48px;border-radius:12px;font-weight:800;text-decoration:none;border:0;font:800 16px system-ui}}
.btn{{background:#f2b134;color:#14221f}}
.sms{{background:#e7f2f0;color:#14221f}}
.outs{{grid-template-columns:1fr 1fr;margin-top:8px}}
.outs button{{background:#0d2b2f;color:#fff;border:1px solid #3d6a70}}
.outs button.on{{background:#1f7a4d;border-color:#1f7a4d}}
.latest{{color:#b7ccc8;font-size:.95rem}}
.export{{width:100%;margin-top:8px;background:#fff;color:#0d2b2f}}
.note{{color:#c5d6d3}}
</style>
</head>
<body>
<main class="wrap">
  <p class="kicker">Field route · not for search</p>
  <h1>Bryan–College Station showpieces</h1>
  <p class="note">Call and text use the business numbers already on their public listings. Outcome taps stay in this browser until you export them.</p>
  {''.join(cards)}
  <button class="export" id="export" type="button">Export outcome log</button>
  <p class="note">La Familia Taqueria is not on this walk. The research files disagree on the address.</p>
</main>
<script>
(function(){{
  var KEY = "lhwc-bcs-route";
  function load(){{ try {{ return JSON.parse(localStorage.getItem(KEY) || "[]"); }} catch (e) {{ return []; }} }}
  function save(rows){{ localStorage.setItem(KEY, JSON.stringify(rows)); }}
  function latest(slug){{
    var rows = load().filter(function(r){{ return r.slug === slug; }});
    return rows.length ? rows[rows.length - 1] : null;
  }}
  function paint(){{
    document.querySelectorAll(".card").forEach(function(card){{
      var slug = card.getAttribute("data-slug");
      var row = latest(slug);
      card.querySelector("[data-latest]").textContent = row ? (row.outcome + " · " + row.at.slice(0,16).replace("T"," ")) : "No outcome yet";
      card.querySelectorAll("button[data-out]").forEach(function(b){{
        b.classList.toggle("on", !!(row && row.outcome === b.getAttribute("data-out")));
      }});
    }});
  }}
  document.body.addEventListener("click", function(ev){{
    var b = ev.target.closest("button[data-out]"); if (!b) return;
    var card = b.closest(".card");
    var rows = load();
    rows.push({{slug: card.getAttribute("data-slug"), name: card.querySelector("h2").textContent, outcome: b.getAttribute("data-out"), at: new Date().toISOString()}});
    save(rows); paint();
  }});
  document.getElementById("export").addEventListener("click", function(){{
    var blob = new Blob([JSON.stringify(load(), null, 2)], {{type:"application/json"}});
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "lhwc-bcs-route-log.json";
    a.click();
  }});
  paint();
}})();
</script>
</body>
</html>
"""


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    items = load()
    for b in items:
        d = os.path.join(root, b["slug"])
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page(b))
        open(os.path.join(d, "SOURCES.txt"), "w", encoding="utf-8").write(sources_txt(b))
        print("built", b["slug"])
    route_dir = os.path.join(root, ROUTE)
    os.makedirs(route_dir, exist_ok=True)
    open(os.path.join(route_dir, "index.html"), "w", encoding="utf-8").write(route(items))
    print("built", ROUTE)


if __name__ == "__main__":
    main()
