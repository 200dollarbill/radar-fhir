// One line under the waveform saying which method ran and why (simple Indonesian).
import { GUARD } from "./demod.js";

const SIGN = " Tanda (naik atau turun) waveform ini sembarang untuk method ini.";

function whyNotCircle(c) {
  if (!c || !c.ok || !(c.r > 0)) return "pencocokan lingkaran gagal";
  const spread = Math.round((100 * c.residualSd) / c.r);
  if (c.residualSd >= GUARD.maxResidualFrac * c.r) {
    return `titik I/Q tidak berada pada lingkaran (sebaran ${spread} % dari jari-jari, batas ${Math.round(100 * GUARD.maxResidualFrac)} %)`;
  }
  return `busur ${Math.round(c.spanDeg)}° di bawah ${GUARD.minSpanDeg}°`;
}

export function describeInfo(info, method) {
  if (info.reason === "too-short") return "Menunggu sampel selama 2 detik.";
  if (info.flat) return "Tidak ada gerakan di jendela ini (I dan Q datar). Periksa kabel dan arah radar.";
  if (method === "hybrid" && info.used === "pca") {
    return `hybrid memakai linear projection, karena ${whyNotCircle(info.circle)}.${SIGN}`;
  }
  if (method === "hybrid") return `hybrid memakai arctangent di sekitar lingkaran hasil pencocokan (busur ${Math.round(info.circle.spanDeg)}°).`;
  return `${method}.` + (method === "single" || method === "pca" ? SIGN : "");
}
