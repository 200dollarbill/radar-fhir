// Parse the session card printed by the server's capture-session command.

const REQUIRED = ["token", "patient", "encounter", "device", "org", "label"];
const PREFIXES = { patient: "Patient/", encounter: "Encounter/", device: "Device/" };

export function parseCard(text) {
  if (typeof text !== "string" || text.trim() === "") {
    throw new Error("Tempel dulu kartu sesi yang dicetak server.");
  }
  let card;
  try {
    card = JSON.parse(text);
  } catch {
    throw new Error("Kartu sesi bukan JSON yang benar.");
  }
  if (card === null || typeof card !== "object" || Array.isArray(card)) {
    throw new Error("Kartu sesi harus berupa objek JSON.");
  }
  for (const f of REQUIRED) {
    if (!(f in card)) throw new Error(`Kartu sesi tidak punya isian ${f}.`);
    if (typeof card[f] !== "string" || card[f] === "") {
      throw new Error(`Isian ${f} di kartu sesi harus berupa teks yang tidak kosong.`);
    }
  }
  for (const [f, prefix] of Object.entries(PREFIXES)) {
    if (!card[f].startsWith(prefix) || card[f].length === prefix.length) {
      throw new Error(`Isian ${f} di kartu sesi harus diawali ${prefix}`);
    }
  }
  const { token, patient, encounter, device, org, label } = card;
  return { token, patient, encounter, device, org, label };
}
