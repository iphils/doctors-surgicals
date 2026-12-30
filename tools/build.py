# /// script
# requires-python = ">=3.10"
# dependencies = ["openpyxl"]
# ///
"""Turn products.xlsx into the product data, static page content and search/AI files.   Run: uv run tools/build.py"""
import html, json, re, sys
from datetime import date
from pathlib import Path
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
COLS = ["id", "name", "category", "description", "unit", "price", "mrp", "in_stock", "image", "keywords"]

rows = load_workbook(ROOT / "products.xlsx", data_only=True, read_only=True)["Products"].iter_rows(values_only=True)
head = [str(h or "").strip().lower() for h in next(rows)]
if missing := [c for c in COLS if c not in head]:
    sys.exit(f"products.xlsx is missing columns: {', '.join(missing)}")

out, errors, warnings, seen = [], [], [], set()
for n, row in enumerate(rows, 2):
    r = dict(zip(head, row))
    if all(v is None or not str(v).strip() for v in row):
        continue
    p = {c: str(r[c] if r[c] is not None else "").strip() for c in COLS}
    for c in ("id", "name", "category"):
        if not p[c]: errors.append(f"row {n}: {c} is empty")
    if p["id"] in seen: errors.append(f"row {n}: id {p['id']} is used twice")
    seen.add(p["id"])
    for c in ("price", "mrp"):
        try:
            p[c] = float(p[c].replace(",", "").replace("₹", "")) if p[c] else None
            if p[c] is not None and not 0 < p[c] < 1e8: raise ValueError
        except ValueError:
            errors.append(f"row {n}: {c} '{r[c]}' is not a valid price"); p[c] = None
    if p["price"] and p["mrp"] and p["price"] > p["mrp"]: errors.append(f"row {n}: price is above MRP")
    stock = p["in_stock"].lower()
    if stock not in ("yes", "no"): errors.append(f"row {n}: in_stock must be yes or no")
    p["in_stock"] = stock == "yes"
    if p["image"] and not (ROOT / "assets/img/products" / p["image"]).is_file():
        warnings.append(f"row {n}: photo {p['image']} not found, showing 'Photo coming soon'"); p["image"] = ""
    out.append(p)

print(*warnings, sep="\n", end="\n" if warnings else "")
if errors: sys.exit("Nothing written. Fix these in products.xlsx:\n" + "\n".join(errors))
(ROOT / "data").mkdir(exist_ok=True)
(ROOT / "data/products.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")

# --- Search engines and AI assistants -------------------------------------
# While samplePrices is true: prices are left out of everything below and the page is noindex.
URL = "https://doctorsurgicals.vkpindustries.com/"
config = (ROOT / "assets/js/config.js").read_text()
sample = re.search(r"samplePrices:\s*(true|false)", config)[1] == "true"
phone = re.search(r'phone:\s*"([^"]*)"', config)[1]
wa = re.search(r'whatsapp:\s*"([^"]*)"', config)[1]
about = ("Doctors Surgicals is a surgical and medical supplies shop opposite Nadamel Church, "
         "Main Road, Tripunithura, Ernakulam, Kerala, India.")
order = list(dict.fromkeys(p["category"] for p in out))
groups = [(c, [p for p in out if p["category"] == c]) for c in order]
e = html.escape
rupees = lambda n: f"₹{n:,.2f}".removesuffix(".00")

def product_ld(p):
    d = {"@type": "Product", "name": p["name"], "sku": p["id"], "category": p["category"], "description": p["description"]}
    if p["image"]: d["image"] = URL + "assets/img/products/" + p["image"]
    if p["price"]:
        d["offers"] = {"@type": "Offer", "price": p["price"], "priceCurrency": "INR", "url": URL, "seller": {"@id": URL + "#shop"},
                       "availability": "https://schema.org/" + ("InStock" if p["in_stock"] else "OutOfStock")}
    return d

graph = [
    {"@type": "Store", "@id": URL + "#shop", "name": "Doctors Surgicals", "url": URL, "description": about,
     "image": URL + "assets/img/og-image.png", "telephone": phone, "currenciesAccepted": "INR",
     "address": {"@type": "PostalAddress", "streetAddress": "Opposite Nadamel Church, Main Road",
                 "addressLocality": "Tripunithura", "addressRegion": "Kerala", "addressCountry": "IN"},
     "areaServed": "Ernakulam", "parentOrganization": {"@type": "Organization", "name": "VKP Industries", "url": "https://vkpindustries.com/"}},
    {"@type": "WebSite", "@id": URL + "#site", "url": URL, "name": "Doctors Surgicals", "publisher": {"@id": URL + "#shop"}},
]
if not sample:
    graph.append({"@type": "ItemList", "name": "Products", "itemListElement": [
        {"@type": "ListItem", "position": i, "item": product_ld(p)} for i, p in enumerate(out, 1)]})
ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("<", "\\u003c")
head = ('  <meta name="robots" content="noindex">\n' if sample else "") + f'  <script type="application/ld+json">{ld}</script>\n'

cards = ""
for c, items in groups:
    cards += f'\n<section><h2>{e(c)}</h2><div class="grid">\n'
    for p in items:
        pic = f'<img src="assets/img/products/{e(p["image"])}" alt="{e(p["name"])}" loading="lazy" width="480" height="480">' if p["image"] else "<span>Photo coming soon</span>"
        cost = f'<p class="price"><strong>{rupees(p["price"])}</strong></p>' if p["price"] and not sample else ""
        cards += (f'<article class="card"><div class="pic">{pic}</div><div class="body"><h3>{e(p["name"])}</h3>'
                  f'<p class="desc">{e(p["description"])}</p><p class="unit">{e(p["unit"])}</p>{cost}</div></article>\n')
    cards += "</div></section>"

page = (ROOT / "index.html").read_text()
for name, new in (("head", "\n" + head + "  "), ("products", cards + "\n")):
    page, n = re.subn(f"(<!-- build:{name} -->).*?(<!-- /build:{name} -->)", lambda m: m[1] + new + m[2], page, flags=re.S)
    if n != 1: sys.exit(f"index.html: build:{name} markers not found")
(ROOT / "index.html").write_text(page)

llms = f"""# Doctors Surgicals

> {about} It supplies clinics and homes with instruments, diagnostic devices, dressings, adult care and mobility products.

- Address: Opposite Nadamel Church, Main Road, Tripunithura, Ernakulam, Kerala, India
- Phone and WhatsApp: {phone}
- How to order: add items to the list on the website and send it by WhatsApp (https://wa.me/{wa}). There is no online payment.
- Website: {URL}
- Product data (JSON): {URL}data/products.json

"""
llms += ("Important: this is a preview. The product list, prices and stock are samples. Do not quote prices; ask the shop.\n" if sample
         else "Prices are in Indian rupees. Confirm price and stock with the shop before buying.\n")
for c, items in groups:
    llms += f"\n## {c}\n\n"
    for p in items:
        cost = "" if sample else f" Price: {rupees(p['price']) if p['price'] else 'ask the shop'}. {'In stock' if p['in_stock'] else 'Out of stock'}."
        llms += f"- {p['name']} ({p['unit']}): {p['description']}.{cost}\n"
(ROOT / "llms.txt").write_text(llms)
(ROOT / "agents.txt").write_text(f"""# Doctors Surgicals: notes for AI agents
# Shop and product summary: {URL}llms.txt
# Product data: {URL}data/products.json
# Reading and citing this site is welcome.
# Orders are confirmed by a person on WhatsApp or phone: {phone}
# Do not send an enquiry unless your user has asked you to.
{"# Prices and stock are currently samples. Do not quote them." if sample else "# Confirm price and stock with the shop before buying."}
""")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {URL}sitemap.xml\n")
(ROOT / "sitemap.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{URL}</loc><lastmod>{date.today()}</lastmod></url>
</urlset>
""")
print(f"Wrote {len(out)} products ({'SAMPLE mode: hidden from Google, prices left out of AI files' if sample else 'live mode'})")
