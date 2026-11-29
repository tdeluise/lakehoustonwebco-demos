"""Turn the launched switch on or off in an existing pro page, without rebuilding it.

Hand-edited pro pages must not be regenerated from JSON. When a business JSON
has "launched": true or false, this adjusts only the demo chrome, the offer bar,
noindex, and the contact form. JSON with no launched field is left untouched,
so a normal rebuild does not rewrite those pages.

Usage:
  python3 _tools/apply_launch.py [repo_root]
  python3 _tools/apply_launch.py --self-test
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from insert_offer import insert_into  # noqa: E402
from offer import SUBMIT_QUOTE_JS, owner_destination, strip_offer  # noqa: E402

OLD_SUBMIT = (
    "function submitQuote(e){e.preventDefault();$('#formFields').style.display='none';"
    "$('#thanks').style.display='block';return false}"
)
DEMO_NOTE = "<br><small>(Demo form: nothing was sent.)</small>"
ROBOTS = '<meta name="robots" content="noindex, nofollow">'
PRO_MARK = "Not an official site"


def _json_files(root):
    folder = os.path.join(root, "_tools", "pro")
    for name in sorted(os.listdir(folder)):
        if name.endswith(".json"):
            yield os.path.join(folder, name)


def _load(path):
    data = json.load(open(path, encoding="utf-8"))
    if isinstance(data, list):
        data = data[0]
    return data


def _set_robots(page, on):
    page = re.sub(r'\s*<meta name="robots" content="noindex(?:,\s*nofollow)?">', "", page, count=1)
    if on:
        if "<head>" in page:
            page = page.replace("<head>", "<head>\n" + ROBOTS, 1)
        else:
            page = ROBOTS + "\n" + page
    return page


def _set_banner(page, name, on):
    banner = f'<div class="demo">Website concept preview, prepared for {name}</div>'
    has = re.search(r'<div class="demo">Website concept preview, prepared for .*?</div>', page)
    if not on:
        if has:
            page = re.sub(r'\s*<div class="demo">Website concept preview, prepared for .*?</div>', "", page, count=1)
        return page
    if has and has.group(0) == banner:
        return page
    if has:
        page = re.sub(r'\s*<div class="demo">Website concept preview, prepared for .*?</div>', "", page, count=1)
    m = re.search(r"<!-- /lhwc-offer:bar -->\n?", page)
    if m:
        return page[:m.end()] + banner + "\n" + page[m.end():]
    m = re.search(r"<body[^>]*>", page, re.I)
    if not m:
        return page
    return page[:m.end()] + "\n" + banner + page[m.end():]


def _footer_sentence(b):
    src = b.get("src_short") or "the business's public listing"
    viewed = b.get("viewed") or "Nov 2026"
    return (f"Demo site prepared by Lake Houston Web Co. Not an official site. "
            f"Facts from {src} as of {viewed}.")


def _set_footer(page, sentence, on):
    page = re.sub(r"\s*<span>Demo site prepared by Lake Houston Web Co\..*?</span>", "", page, count=1, flags=re.S)
    if on and "Demo site prepared by Lake Houston Web Co" not in page and "<footer>" in page:
        span = f"<span>{sentence}</span>"
        page = page.replace("<footer>", "<footer>\n    " + span, 1)
    return page


def _set_send(page, destination, on):
    page = re.sub(r'\s*data-send="[^"]*"', "", page, count=1)
    if on and destination and '<form id="quote"' in page:
        page = page.replace('<form id="quote"', f'<form id="quote" data-send="{destination}"', 1)
    if OLD_SUBMIT in page:
        page = page.replace(OLD_SUBMIT, SUBMIT_QUOTE_JS, 1)
    if on:
        page = page.replace(DEMO_NOTE, "", 1)
    elif DEMO_NOTE not in page and 'id="thanks"' in page:
        page = page.replace("will get back to you soon.", "will get back to you soon." + DEMO_NOTE, 1)
    return page


def apply_html(page, b):
    """Return the page with demo chrome matching b['launched']."""
    launched = bool(b.get("launched"))
    name = b.get("name") or "this business"
    # Escape the name the same way the generators do, for the banner and footer.
    import html as htmlmod
    safe = htmlmod.escape(str(name), quote=True)
    sentence = htmlmod.escape(_footer_sentence(b), quote=True)
    if launched:
        page = strip_offer(page)
        page = _set_robots(page, False)
        page = _set_banner(page, safe, False)
        page = _set_footer(page, sentence, False)
        page = _set_send(page, htmlmod.escape(owner_destination(b), quote=True), True)
        return page
    page = _set_robots(page, True)
    page = _set_send(page, "", False)
    page = _set_footer(page, sentence, True)
    page = _set_banner(page, safe, True)
    if 'id="lhwc-offer"' not in page:
        page = insert_into(page, b)
    return page


def is_pro_page(page):
    return PRO_MARK in page or "Website concept preview" in page or 'id="quote"' in page and "btn-primary" in page


def main(root):
    changed = 0
    for path in _json_files(root):
        b = _load(path)
        if "launched" not in b:
            continue
        slug = b.get("slug") or os.path.splitext(os.path.basename(path))[0]
        html_path = os.path.join(root, slug, "index.html")
        if not os.path.exists(html_path):
            print("no html", slug)
            continue
        original = open(html_path, encoding="utf-8").read()
        if not is_pro_page(original):
            # A sites-template page for the same slug is rebuilt by build_demos.py.
            continue
        b.setdefault("slug", slug)
        updated = apply_html(original, b)
        if updated != original:
            open(html_path, "w", encoding="utf-8").write(updated)
            changed += 1
            print(("launched" if b.get("launched") else "demo"), slug)
    print(changed, "pro pages adjusted")
    return changed


FIXTURE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>Test Taqueria</title>
</head>
<body>
<div class="demo">Website concept preview, prepared for Test Taqueria</div>
<nav>Nav</nav>
<form id="quote" class="reveal" onsubmit="return submitQuote(event)">
<div class="thanks" id="thanks"><h3>Thanks!</h3><p style="color:var(--muted)">Test Taqueria will get back to you soon.<br><small>(Demo form: nothing was sent.)</small></p></div>
</form>
<footer>
  <div class="wrap">
    <span>Demo site prepared by Lake Houston Web Co. Not an official site. Facts from the listing as of Nov 2026.</span>
  </div>
</footer>
<script>
function submitQuote(e){e.preventDefault();$('#formFields').style.display='none';$('#thanks').style.display='block';return false}
</script>
</body>
</html>
"""


def self_test():
    b = {"slug": "test-taqueria", "name": "Test Taqueria", "phone": "(979) 775-0600",
         "theme": "taqueria", "src_short": "the listing", "viewed": "Nov 2026", "launched": True}
    live = apply_html(FIXTURE, b)
    assert "noindex" not in live, live
    assert "lhwc-offer" not in live
    assert "Website concept preview" not in live
    assert "Demo site prepared" not in live
    assert "nothing was sent" not in live
    assert 'data-send="sms:+19797750600"' in live
    assert "getAttribute('data-send')" in live
    b["launched"] = False
    demo = apply_html(live, b)
    assert "noindex" in demo
    assert 'id="lhwc-offer"' in demo
    assert "Quédesela por $29 al mes" in demo
    assert "Website concept preview, prepared for Test Taqueria" in demo
    assert "Demo site prepared by Lake Houston Web Co" in demo
    assert "nothing was sent" in demo
    assert 'data-send="' not in demo
    # Applying the demo state twice is stable.
    assert apply_html(demo, b) == demo
    b["launched"] = True
    again = apply_html(demo, b)
    assert "lhwc-offer" not in again and "noindex" not in again
    print("apply_launch.py ok")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        self_test()
    else:
        root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        main(root)
