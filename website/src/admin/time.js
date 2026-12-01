// Times shown on the admin pages: "2026-12-01 10:00" and "10:00", in the
// browser's time zone unless one is given (tests pass "UTC").
function parts(iso, timeZone) {
  const d = new Date(iso);
  if (!iso || Number.isNaN(d.getTime())) return null;
  const f = new Intl.DateTimeFormat("en-CA", { timeZone, year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", hour12: false });
  return Object.fromEntries(f.formatToParts(d).map((p) => [p.type, p.value]));
}

export function when(iso, { timeZone } = {}) {
  const p = parts(iso, timeZone);
  return p ? `${p.year}-${p.month}-${p.day} ${p.hour === "24" ? "00" : p.hour}:${p.minute}` : "—";
}

export function clock(iso, { timeZone } = {}) {
  const p = parts(iso, timeZone);
  return p ? `${p.hour === "24" ? "00" : p.hour}:${p.minute}` : "—";
}
