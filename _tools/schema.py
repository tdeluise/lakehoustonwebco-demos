"""schema.org LocalBusiness data for every generated page.

Search engines and AI assistants (Google, Bing, ChatGPT, Gemini, Siri) read this
hidden block to learn a business's name, type, address, phone and hours without
guessing from the page text. It only uses facts already on the page.

Deliberately left out:
  - aggregateRating / review: Google treats star ratings that a business puts on
    its own site about itself as "self-serving" and ignores or penalises them.
    The rating stays visible in the page text instead.
  - hours that don't parse cleanly: wrong hours in structured data are worse than
    none, so openingHoursSpecification is only added when all 7 days parse.

Demos are noindex, so this only starts to matter once a site is launched; it is
added to demos too so a launched site never ships without it.
"""
import json
import re

SITE = "https://lakehoustonwebco.com/"

# Most specific schema.org type we can safely claim; everything else is LocalBusiness.
THEME_TYPES = {
    "taqueria": "Restaurant", "diner": "Restaurant", "burger": "Restaurant",
    "mariscos": "Restaurant", "bakery": "Bakery", "salon": "BeautySalon",
    "barber": "HairSalon",
}
IND_TYPES = {
    "barber": "HairSalon", "salon": "BeautySalon", "nails": "NailSalon",
    "autoshop": "AutoRepair", "mechanic": "AutoRepair", "repair": "AutoRepair",
    "tire": "TireShop", "detail": "AutoWash", "food": "Restaurant",
    "cake": "Bakery", "bar": "BarOrPub", "hvac": "HVACBusiness",
    "roof": "RoofingContractor", "paint": "HousePainter",
    "contractor": "GeneralContractor", "handyman": "HomeAndConstructionBusiness",
    "fence": "HomeAndConstructionBusiness", "lawn": "HomeAndConstructionBusiness",
    "landscape": "HomeAndConstructionBusiness", "tree": "HomeAndConstructionBusiness",
    "pressure": "HomeAndConstructionBusiness", "pool": "HomeAndConstructionBusiness",
    "laundry": "DryCleaningOrLaundry", "fitness": "ExerciseGym",
    "church": "Church", "health": "MedicalBusiness", "pet": "LocalBusiness",
}
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

_T = r"(\d{1,2})(?::(\d{2}))?\s*([ap])\.?\s*m\.?"
_RANGE = re.compile(rf"^\s*{_T}\s*(?:–|-|—|to)\s*{_T}\s*$", re.I)
_24H = re.compile(r"^\s*(\d{2}):(\d{2})\s*(?:–|-)\s*(\d{2}):(\d{2})\s*$")


def _hm(h, m, ap):
    h = int(h) % 12 + (12 if ap.lower() == "p" else 0)
    return f"{h:02d}:{int(m or 0):02d}"


def _parse_day(v):
    """One day's hours -> list of (opens, closes), [] for closed, None if unparseable."""
    v = (v or "").strip()
    low = v.lower()
    if low == "closed":
        return []
    if low in ("open 24 hours", "always open", "open 24/7", "24 hours"):
        return [("00:00", "23:59")]
    spans = []
    for part in v.split(","):
        m = _RANGE.match(part)
        if m:
            spans.append((_hm(*m.group(1, 2, 3)), _hm(*m.group(4, 5, 6))))
            continue
        m = _24H.match(part)
        if m:
            spans.append((f"{m.group(1)}:{m.group(2)}", f"{m.group(3)}:{m.group(4)}"))
            continue
        return None
    return spans or None


def opening_hours(hours):
    """Weekly hours dict -> openingHoursSpecification list, or None unless all 7 days parse."""
    if not isinstance(hours, dict):
        return None
    out = []
    for d in DAYS:
        spans = _parse_day(hours.get(d))
        if spans is None:
            return None
        out += [{"@type": "OpeningHoursSpecification", "dayOfWeek": d, "opens": o, "closes": c} for o, c in spans]
    return out


def postal_address(addr, city="", st=""):
    """'1312 Finfeather Rd, Bryan, TX 77803' -> PostalAddress. Unclear shapes keep the full string."""
    a = {"@type": "PostalAddress", "addressCountry": "US"}
    parts = [p.strip() for p in (addr or "").split(",") if p.strip()]
    tail = parts[-1] if parts else ""
    m = re.match(r"^([A-Z]{2})(?:\s+(\d{5}(?:-\d{4})?))?$", tail)
    if m and len(parts) >= 3:
        a["streetAddress"] = ", ".join(parts[:-2])
        a["addressLocality"] = parts[-2]
        a["addressRegion"] = m.group(1)
        if m.group(2):
            a["postalCode"] = m.group(2)
    else:
        if addr:
            a["streetAddress"] = addr
        if city:
            a["addressLocality"] = city
        if st:
            a["addressRegion"] = st
    return a


def local_business(b, kind=None, url=None, phone=None, same_as=(), description=None, hours=None):
    """Build the JSON-LD dict. `kind` is a theme or industry key from the generators."""
    t = b.get("schema_type") or THEME_TYPES.get(kind) or IND_TYPES.get(kind) or "LocalBusiness"
    d = {"@context": "https://schema.org", "@type": t, "name": b["name"]}
    d["url"] = url or b.get("url") or SITE + b["slug"] + "/"
    if description:
        d["description"] = description
    phone = phone if phone is not None else b.get("phone")
    if phone:
        digits = "".join(c for c in phone if c.isdigit())
        d["telephone"] = "+1-" + "-".join((digits[:3], digits[3:6], digits[6:])) if len(digits) == 10 else phone
    if b.get("address") or b.get("city"):
        d["address"] = postal_address(b.get("address", ""), b.get("city", ""), b.get("st", ""))
    spec = opening_hours(hours)
    if spec:
        d["openingHoursSpecification"] = spec
    links = [s for s in same_as if s and s.startswith("http")]
    if links:
        d["sameAs"] = links
    return d


def script_tag(d):
    """<script type="application/ld+json"> with '<' escaped so text can't close the tag."""
    body = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{body}</script>'


if __name__ == "__main__":
    # Quick self-check: python3 _tools/schema.py
    assert _parse_day("11:00 AM – 3:00 PM, 5:00 PM – 9:00 PM") == [("11:00", "15:00"), ("17:00", "21:00")]
    assert _parse_day("10:00 a.m. to 6:00 p.m.") == [("10:00", "18:00")]
    assert _parse_day("12:00 PM - 12:00 AM") == [("12:00", "00:00")]
    assert _parse_day("09:00–22:00") == [("09:00", "22:00")]
    assert _parse_day("Closed") == [] and _parse_day("By appointment") is None
    assert postal_address("1312 Finfeather Rd, Bryan, TX")["addressLocality"] == "Bryan"
    assert script_tag({"name": "</script><b>"}).count("</script") == 1
    print("schema.py ok")
