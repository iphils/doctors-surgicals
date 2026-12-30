# /// script
# requires-python = ">=3.10"
# dependencies = ["openpyxl"]
# ///
"""Turn products.xlsx into data/products.json.   Run: uv run tools/build.py"""
import json, sys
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
print(f"Wrote {len(out)} products")
