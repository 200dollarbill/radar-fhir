// Tables on the admin pages. Text only: values are data typed by people.

// columns: [{ key, cls? }]; actions(row) -> [{ label, onClick(button), cls? }]
export function render(tbody, rows, columns, { actions } = {}) {
  const doc = tbody.ownerDocument;
  tbody.replaceChildren();
  for (const r of rows) {
    const tr = doc.createElement("tr");
    for (const { key, cls } of columns) {
      const td = doc.createElement("td");
      td.textContent = r[key] ?? "";
      if (cls) td.className = cls;
      tr.append(td);
    }
    if (actions) {
      const td = doc.createElement("td");
      for (const a of actions(r)) {
        const b = doc.createElement("button");
        b.type = "button";
        b.textContent = a.label;
        if (a.cls) b.className = a.cls;
        b.addEventListener("click", () => a.onClick(b));
        td.append(b);
      }
      tr.append(td);
    }
    tbody.append(tr);
  }
}

export function page(rows, n, size = 50) {
  const pages = Math.max(1, Math.ceil(rows.length / size));
  const p = Math.min(Math.max(1, n), pages);
  return { rows: rows.slice((p - 1) * size, p * size), page: p, pages };
}
