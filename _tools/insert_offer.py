"""Insert the Make-it-mine bar into demo pages that are not rebuilt from JSON.

Pro pages were hand-edited after generation. Rebuilding them would wipe that work,
so this script only adds or refreshes the marked offer blocks from _tools/offer.py.
A second run with the same config changes nothing. Pages that already match the
blocks are left byte-for-byte alone.

Usage: python3 _tools/insert_offer.py [repo_root]
"""
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from offer import bar_block, head_block, spanish_eligible  # noqa: E402

SKIP_PREFIXES = ("web-design/", "websites-for/", "editor/", "welcome/", "checkout-api/", "_tools/")
SLUG_RE = re.compile(r"^[a-z0-9-]+$")


def load_business(root, slug, prefer_pro):
    order = ("pro", "sites") if prefer_pro else ("sites", "pro")
    for folder in order:
        path = os.path.join(root, "_tools", folder, slug + ".json")
        if not os.path.exists(path):
            continue
        data = json.load(open(path, encoding="utf-8"))
        if isinstance(data, list):
            data = data[0] if data else None
        if isinstance(data, dict):
            data.setdefault("slug", slug)
            return data
    return None


def name_from_html(page):
    m = re.search(r"<title>(.*?)</title>", page, re.I | re.S)
    if not m:
        return "this business"
    title = html.unescape(re.sub(r"\s+", " ", m.group(1))).strip()
    title = re.split(r"\s+[—–|-]\s+", title, maxsplit=1)[0].strip()
    return title or "this business"


def is_demo(page):
    return "noindex" in page or "Demo site prepared" in page


def upsert(page, start, end, block):
    """Replace an existing marked block, or insert `block` at `start` of the page via the caller."""
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end) + r"\n?", re.S)
    if pattern.search(page):
        return pattern.sub(lambda _: block, page, count=1), True
    return page, False


def insert_into(page, business):
    name = business.get("name") or name_from_html(page)
    slug = business["slug"]
    spanish = spanish_eligible(business)
    head = head_block()
    bar = bar_block(name, slug, spanish)
    page, had_head = upsert(page, "<!-- lhwc-offer:head -->", "<!-- /lhwc-offer:head -->", head)
    if not had_head:
        if "</head>" not in page:
            raise ValueError("no </head>")
        page = page.replace("</head>", head + "</head>", 1)
    page, had_bar = upsert(page, "<!-- lhwc-offer:bar -->", "<!-- /lhwc-offer:bar -->", bar)
    if not had_bar:
        m = re.search(r"<body[^>]*>", page, re.I)
        if not m:
            raise ValueError("no <body>")
        at = m.end()
        # The newline after <body> stays put, so stripping the block restores the file.
        page = page[:at] + "\n" + bar.rstrip("\n") + page[at:]
    return page


def iter_pages(root):
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", ".wrangler")]
        if "index.html" not in files:
            continue
        full = os.path.join(dirpath, "index.html")
        rel = os.path.relpath(full, root).replace(os.sep, "/")
        if rel == "index.html" or rel.startswith(SKIP_PREFIXES):
            continue
        slug = rel.split("/")[0]
        if not SLUG_RE.match(slug):
            continue
        yield full, rel, slug


def main(root):
    changed = 0
    skipped = 0
    for full, rel, slug in iter_pages(root):
        original = open(full, encoding="utf-8").read()
        if not is_demo(original):
            skipped += 1
            continue
        prefer_pro = "Not an official site" in original or "Website concept preview" in original
        business = load_business(root, slug, prefer_pro) or {"slug": slug, "name": name_from_html(original)}
        try:
            updated = insert_into(original, business)
        except ValueError as err:
            print("skip", rel, err)
            continue
        if updated != original:
            open(full, "w", encoding="utf-8").write(updated)
            changed += 1
            print("bar", rel)
    print(changed, "pages updated")
    return changed


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
