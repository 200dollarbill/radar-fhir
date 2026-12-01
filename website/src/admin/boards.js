// Boards on the Papan page.
export function row(b) {
  const busy = !!b.session;
  return {
    id: b.id, name: b.name || "—", kind: String(b.id).startsWith("SIM-") ? "Simulasi" : "Papan radar",
    status: b.retired ? "Dipensiunkan" : busy ? `Dipakai sesi ${b.session.label}` : "Bebas",
    retired: !!b.retired, busy,
  };
}
