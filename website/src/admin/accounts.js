// Accounts on the Akun page.
const ROLE = { admin: "Admin", doctor: "Dokter", patient: "Pasien" };

export function row(a) {
  return { username: a.username, role: ROLE[a.role] ?? a.role, ref: a.ref ?? "—", active: !!a.active,
    status: a.active ? "Aktif" : "Nonaktif", admin: a.role === "admin" };
}
