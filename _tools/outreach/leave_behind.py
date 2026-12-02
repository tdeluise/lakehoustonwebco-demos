"""Printable leave-behind cards for showpiece demos: four 4.25 x 5.5 in cards per US Letter page.

Each card: who it's for, "I built you a website", a QR code to the demo, the short URL and Todd's number.
Cut along the light guides, or print on card stock and fold.

Usage: python3 _tools/outreach/leave_behind.py cards.json out.pdf
cards.json: [{"name": "Dr. Kool A/C & Heating", "greet": "Patrick", "slug": "dr-kool", "line": "185 five-star reviews deserve a website that works."}, ...]
Needs: pip install reportlab "qrcode[pil]"
"""
import io
import json
import sys

import qrcode
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

INK = HexColor("#0d2b2f")
LAKE = HexColor("#1d6b74")
SUN = HexColor("#f2b134")
SOFT = HexColor("#4a6468")
GUIDE = HexColor("#cfdcd8")
SITE = "lakehoustonwebco.com"
PHONE = "(979) 355-0557"
CARD_W, CARD_H = 4.25 * inch, 5.5 * inch


def qr_image(url):
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=1)
    q.add_data(url)
    q.make(fit=True)
    img = q.make_image(fill_color="#0d2b2f", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return ImageReader(buf)


def wrap(c, text, font, size, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if c.stringWidth(t, font, size) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def card(c, x, y, d):
    pad = 0.32 * inch
    inner = CARD_W - 2 * pad
    # sun band
    c.setFillColor(INK)
    c.rect(x, y + CARD_H - 0.62 * inch, CARD_W, 0.62 * inch, fill=1, stroke=0)
    c.setFillColor(SUN)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(x + pad, y + CARD_H - 0.38 * inch, "LAKE HOUSTON WEB CO")
    c.setFillColor(HexColor("#ffffff"))
    c.setFont("Helvetica", 9)
    c.drawRightString(x + CARD_W - pad, y + CARD_H - 0.38 * inch, "Brazos Valley")

    ty = y + CARD_H - 1.0 * inch
    c.setFillColor(SOFT)
    c.setFont("Helvetica", 11)
    c.drawString(x + pad, ty, ("Hi " + d["greet"] + ",") if d.get("greet") else "For the owner,")
    ty -= 0.34 * inch
    c.setFillColor(INK)
    for ln in wrap(c, "I built " + d["name"] + " a new website.", "Helvetica-Bold", 17, inner):
        c.setFont("Helvetica-Bold", 17)
        c.drawString(x + pad, ty, ln)
        ty -= 0.27 * inch
    if d.get("line"):
        ty -= 0.02 * inch
        for ln in wrap(c, d["line"], "Helvetica", 10.5, inner):
            c.setFont("Helvetica", 10.5)
            c.setFillColor(SOFT)
            c.drawString(x + pad, ty, ln)
            ty -= 0.18 * inch

    url = "https://" + SITE + "/" + d["slug"] + "/"
    qs = 1.55 * inch
    qx, qy = x + (CARD_W - qs) / 2, y + 1.18 * inch
    c.drawImage(qr_image(url), qx, qy, qs, qs)
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 10.5)
    c.drawCentredString(x + CARD_W / 2, qy - 0.2 * inch, SITE + "/" + d["slug"])

    c.setFillColor(LAKE)
    c.rect(x + pad, y + 0.3 * inch, inner, 0.5 * inch, fill=1, stroke=0)
    c.setFillColor(HexColor("#ffffff"))
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(x + CARD_W / 2, y + 0.6 * inch, "Free to look. Live this week if you like it.")
    c.setFont("Helvetica", 10)
    c.drawCentredString(x + CARD_W / 2, y + 0.41 * inch, "Todd De Luise  ·  call or text " + PHONE)


def main(src, out):
    cards = json.load(open(src))
    c = canvas.Canvas(out, pagesize=letter)
    c.setTitle("Lake Houston Web Co leave-behind cards")
    W, H = letter
    slots = [(0, H / 2), (W / 2, H / 2), (0, 0), (W / 2, 0)]
    for i, d in enumerate(cards):
        if i and i % 4 == 0:
            c.showPage()
        sx, sy = slots[i % 4]
        x, y = sx + (W / 2 - CARD_W) / 2, sy + (H / 2 - CARD_H) / 2
        card(c, x, y, d)
        c.setStrokeColor(GUIDE)
        c.setLineWidth(0.4)
        c.setDash(2, 3)
        c.line(W / 2, 0, W / 2, H)
        c.line(0, H / 2, W, H / 2)
        c.setDash()
    c.save()
    print("wrote", out, len(cards), "cards")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
