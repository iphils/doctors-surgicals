(() => {
  const $ = id => document.getElementById(id);
  const inr = n => "₹" + n.toLocaleString("en-IN", { maximumFractionDigits: 2 });
  const KEY = "ds-list";
  let products = [], cat = "All", list = {};
  try { list = JSON.parse(localStorage.getItem(KEY)) || {}; } catch {}

  // Text is always set with textContent, so spreadsheet content can't inject HTML.
  const el = (tag, cls, text) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  };

  function qtyControl(p) {
    const n = list[p.id] || 0;
    const box = el("div", "qty");
    if (!p.in_stock) { box.append(el("span", "out", "Out of stock")); return box; }
    const button = (label, aria, next) => {
      const b = el("button", n ? "step" : "add", label);
      b.type = "button"; b.dataset.id = p.id; b.dataset.act = label;
      b.setAttribute("aria-label", aria);
      b.onclick = () => setQty(p.id, next, label);
      return b;
    };
    if (!n) box.append(button("Add to list", `Add ${p.name} to list`, 1));
    else box.append(button("−", `One less ${p.name}`, n - 1), el("span", "n", n), button("+", `One more ${p.name}`, n + 1));
    return box;
  }

  function setQty(id, n, act) {
    if (n > 0) list[id] = n; else delete list[id];
    try { localStorage.setItem(KEY, JSON.stringify(list)); } catch {}
    const root = $("list").open ? $("list") : $("products");
    render(); renderList();
    // Re-rendering drops focus; put it back for keyboard users.
    const near = [...root.querySelectorAll("button[data-id]")].filter(b => b.dataset.id === id);
    (near.find(b => b.dataset.act === act) || near.at(-1))?.focus({ preventScroll: true });
  }

  function price(p) {
    const box = el("p", "price");
    if (p.price == null) { box.append(el("span", "ask", "Ask for price")); return box; }
    box.append(el("strong", "", inr(p.price)));
    if (p.mrp > p.price) { const s = el("s", "", inr(p.mrp)); s.setAttribute("aria-label", "MRP " + inr(p.mrp)); box.append(s); }
    return box;
  }

  function card(p) {
    const c = el("article", "card"), pic = el("div", "pic");
    if (p.image) {
      const i = el("img"); i.src = "assets/img/products/" + encodeURIComponent(p.image);
      i.alt = p.name; i.loading = "lazy"; i.width = i.height = 480;
      i.onerror = () => pic.replaceChildren(el("span", "", "Photo coming soon"));
      pic.append(i);
    } else pic.append(el("span", "", "Photo coming soon"));
    const body = el("div", "body");
    body.append(el("h3", "", p.name), el("p", "desc", p.description), el("p", "unit", p.unit), price(p), qtyControl(p));
    c.append(pic, body);
    return c;
  }

  function render() {
    const words = $("q").value.toLowerCase().split(/\s+/).filter(Boolean), sort = $("sort").value;
    const found = products.filter(p => {
      const text = `${p.name} ${p.category} ${p.description} ${p.id} ${p.keywords}`.toLowerCase();
      return (cat === "All" || p.category === cat) && words.every(w => text.includes(w));
    });
    const by = d => (a, b) => (a.price == null) - (b.price == null) || d * (a.price - b.price);
    if (sort === "low") found.sort(by(1));
    if (sort === "high") found.sort(by(-1));
    if (sort === "name") found.sort((a, b) => a.name.localeCompare(b.name));
    $("status").textContent = `${found.length} product${found.length === 1 ? "" : "s"}`;
    const out = $("products"); out.replaceChildren();
    if (!found.length) { out.append(el("p", "empty", "Nothing matches that search. Try a shorter word or another category.")); return; }
    const groups = sort ? [["", found]] : [...new Set(found.map(p => p.category))].map(c => [c, found.filter(p => p.category === c)]);
    for (const [name, items] of groups) {
      const s = el("section"), g = el("div", "grid");
      if (name) s.append(el("h2", "", name));
      g.append(...items.map(card)); s.append(g); out.append(s);
    }
  }

  function renderCats() {
    $("cats").replaceChildren(...["All", ...new Set(products.map(p => p.category))].map(c => {
      const b = el("button", "", c); b.type = "button"; b.setAttribute("aria-pressed", c === cat);
      b.onclick = () => { cat = c; for (const x of $("cats").children) x.setAttribute("aria-pressed", x === b); render(); };
      return b;
    }));
  }

  function renderList() {
    const items = products.filter(p => p.in_stock && list[p.id]);
    $("count").textContent = items.reduce((s, p) => s + list[p.id], 0);
    $("listFoot").hidden = !items.length;
    $("listItems").replaceChildren(...(items.length ? items.map(p => {
      const r = el("div", "row"), t = el("div");
      t.append(el("strong", "", p.name), el("span", "", p.price == null ? "Ask for price" : `${inr(p.price)} · ${p.unit}`));
      r.append(t, qtyControl(p)); return r;
    }) : [el("p", "empty", "Your list is empty. Add products to send us an enquiry.")]));
    const total = inr(items.reduce((s, p) => s + (p.price || 0) * list[p.id], 0));
    $("total").textContent = total + (items.some(p => p.price == null) ? " + unpriced items" : "");
    const msg = ["Hello Doctors Surgicals, I would like to enquire about:", "",
      ...items.map((p, i) => `${i + 1}. ${p.name} (${p.id}) × ${list[p.id]}${p.price == null ? "" : " = " + inr(p.price * list[p.id])}`),
      "", `Estimated total: ${$("total").textContent}`].join("\n");
    $("send").href = `https://wa.me/${SHOP.whatsapp}?text=${encodeURIComponent(msg)}`;
  }

  $("notice").hidden = !SHOP.samplePrices;
  if (SHOP.phone) {
    const a = el("a", "", SHOP.phone); a.href = "tel:" + SHOP.phone.replace(/[^+\d]/g, "");
    $("contact").replaceChildren("Phone and WhatsApp: ", a);
  }
  $("q").oninput = $("sort").onchange = render;
  $("openList").onclick = () => $("list").showModal();
  $("closeList").onclick = () => $("list").close();
  $("list").onclick = e => { if (e.target === $("list")) $("list").close(); };
  $("clear").onclick = () => { list = {}; try { localStorage.removeItem(KEY); } catch {} render(); renderList(); };

  fetch("data/products.json").then(r => { if (!r.ok) throw r.status; return r.json(); })
    .then(d => { products = d; renderCats(); render(); renderList(); })
    .catch(() => { $("status").textContent = "The product list could not be loaded. Please refresh the page."; });
})();
