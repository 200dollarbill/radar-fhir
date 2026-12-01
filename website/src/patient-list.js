// The doctor home's table of assigned patients. Text only: a patient name is
// data typed by people and must never become markup.

const NIK = "https://fhir.kemkes.go.id/id/nik";

function nameOf(p) {
  const n = (p.name ?? [])[0];
  if (!n) return "";
  return n.text ?? [...(n.given ?? []), n.family].filter(Boolean).join(" ");
}

export function rows(bundle) {
  return (bundle?.entry ?? []).map(({ resource: p }) => ({
    id: p.id,
    name: nameOf(p),
    nik: (p.identifier ?? []).find((i) => i.system === NIK)?.value ?? "",
    active: p.active !== false,
  }));
}

export function render(tbody, list) {
  const doc = tbody.ownerDocument;
  tbody.replaceChildren();
  for (const r of list) {
    const tr = doc.createElement("tr");
    for (const text of [r.active === false ? `${r.name} (nonaktif)` : r.name, r.nik || "—"]) {
      const td = doc.createElement("td");
      td.textContent = text;
      tr.append(td);
    }
    tbody.append(tr);
  }
}
