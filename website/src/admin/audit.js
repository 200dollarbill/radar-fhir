// The audit log on the Log page, in Indonesian.
import { when } from "./time.js";

export const ACTIONS = {
  login: "Masuk", login_failed: "Gagal masuk", login_locked: "Masuk ditolak (terkunci)",
  create: "Membuat data", update: "Mengubah data", delete: "Menghapus data",
  account_create: "Membuat akun", account_disable: "Menonaktifkan akun", account_enable: "Mengaktifkan akun",
  account_password: "Mengatur ulang kata sandi", assign: "Menugaskan dokter", unassign: "Mencabut tugas dokter",
  board_register: "Mendaftarkan papan", board_rename: "Mengganti nama papan", board_retire: "Memensiunkan papan",
  patient_create: "Membuat pasien", patient_update: "Mengubah pasien", patient_disable: "Menonaktifkan pasien",
  patient_enable: "Mengaktifkan pasien", doctor_create: "Membuat dokter", doctor_update: "Mengubah dokter",
  doctor_disable: "Menonaktifkan dokter", doctor_enable: "Mengaktifkan dokter", session_open: "Membuka sesi",
  session_end: "Mengakhiri sesi", device_provision: "Membuat token perangkat",
};

export function row(r, opts) {
  return {
    id: r.id, when: when(r.at, opts), who: `${r.actor} (${r.role || "-"})`, what: ACTIONS[r.action] ?? r.action,
    target: r.target, source: r.public ? "internet" : "laptop",
  };
}
