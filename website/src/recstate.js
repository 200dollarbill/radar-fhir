// The Recording panel's status line: is it recording, saving, saved, or stuck?
// phase: "idle" | "recording" | "stopped". saved = chunks this recording confirmed by
// the server; pending/rejected = this session's chunks still in the browser.

const chunks = (n) => `${n} potongan`;
const seconds = (samples, fs) => `${Math.round(samples / (fs || 100))} detik`;

export function recordingSummary({ phase, label, fs, samples, saved, pending, rejected, uploader, reason, savedAt }) {
  if (phase === "idle") return null;
  if (phase === "recording") {
    return { kind: "rec", text: `● Merekam ${label}: ${seconds(samples, fs)} · ${chunks(saved)} sudah tersimpan.` };
  }
  if (samples === 0 && saved === 0 && pending === 0) {
    return { kind: "warn", text: "Tidak ada yang terekam: tidak ada sampel yang masuk selama merekam." };
  }
  if (pending > 0) {
    const kept = `${chunks(pending)} masih disimpan di browser ini.`;
    if (uploader === "retry" || uploader === "error") {
      return { kind: "warn", text: `Belum tersimpan: server tidak bisa dihubungi, mencoba lagi. ${kept}` };
    }
    if (uploader === "auth") {
      return { kind: "warn", text: `Tidak tersimpan: server menolak kunci papan (sesi sudah selesai?). ${kept}` };
    }
    return { kind: "busy", text: `Menyimpan ${label}: ${chunks(pending)} lagi akan diunggah…` };
  }
  if (rejected > 0) {
    return { kind: "warn",
      text: `Tersimpan dengan masalah: ${chunks(saved)} tersimpan, ${rejected} ditolak server` +
        (reason ? ` (${reason}).` : ".") };
  }
  return { kind: "ok", text: `✓ Tersimpan: ${seconds(samples, fs)} dari ${label} (${chunks(saved)}) tersimpan di server pada ${savedAt}.` };
}
