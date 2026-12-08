// The local ICD-10 list (ValueSet/prata-icd10, spec D9) and its search.
const ICD10 = "http://hl7.org/fhir/sid/icd-10";

export function concepts(valueSet) {
  const out = [];
  for (const inc of valueSet?.compose?.include ?? []) {
    if (inc.system !== ICD10) continue;
    for (const c of inc.concept ?? []) {
      out.push({ code: c.code, display: c.display ?? "",
        label: (c.designation ?? []).find((d) => d.language === "id")?.value ?? c.display ?? "" });
    }
  }
  return out;
}

export function search(list, query, limit = 20) {
  const q = (query ?? "").trim().toLowerCase();
  if (!q) return list.slice(0, limit);
  return list.filter((c) => c.code.toLowerCase().startsWith(q)
    || c.label.toLowerCase().includes(q) || c.display.toLowerCase().includes(q)).slice(0, limit);
}
