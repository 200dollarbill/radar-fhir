// The doctor home's table of assigned patients. Text only: a patient name is
// data typed by people and must never become markup.

const NIK = "https://fhir.kemkes.go.id/id/nik";

function nameOf(p) {
  const n = (p.name ?? [])[0];
  if (!n) return "";
  return n.text ?? [...(n.given ?? []), n.family].filter(Boolean).join(" ");
}

export function rows(bundle, openPatientIds = new Set()) {
  return (bundle?.entry ?? []).map(({ resource: p }) => ({
    id: p.id,
    name: nameOf(p),
    nik: (p.identifier ?? []).find((i) => i.system === NIK)?.value ?? "",
    active: p.active !== false,
    open: openPatientIds.has(p.id),
  }));
}

// The name opens the patient page (doctor workspace Goal 1); a patient with an
// open visit is marked.
export function render(tbody, list) {
  const doc = tbody.ownerDocument;
  tbody.replaceChildren();
  for (const r of list) {
    const tr = doc.createElement("tr");
    const name = doc.createElement("td");
    const a = doc.createElement("a");
    a.href = `pasien.html?${new URLSearchParams({ id: r.id })}`;
    a.textContent = r.active === false ? `${r.name} (nonaktif)` : r.name;
    name.append(a);
    if (r.open) {
      const mark = doc.createElement("span");
      mark.className = "muted";
      mark.textContent = " · kunjungan terbuka";
      name.append(mark);
    }
    const nik = doc.createElement("td");
    nik.textContent = r.nik || "—";
    tr.append(name, nik);
    tbody.append(tr);
  }
}
