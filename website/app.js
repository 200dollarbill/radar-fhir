// Capture page wiring. Logic lives in src/.
// Flow (spec 2026-11-18): connect -> ask the board BOARD? -> ask the server for that
// board's open session -> preview always, upload only while recording.
import { Outbox, IndexedDbStore, sessionKey } from "./src/outbox.js";
import { Uploader } from "./src/uploader.js";
import { Capture } from "./src/capture.js";
import { simulatorSource, virtualBoard } from "./src/simulator.js";
import { serialLines, serialSend, SERIAL_OPTIONS } from "./src/serial.js";
import { parseLine } from "./src/jsonlines.js";
import { LineHub } from "./src/hub.js";
import { requestBoard } from "./src/board.js";
import { loadAuth, clearAuth, authHeaders } from "./src/auth.js";
import { apiError } from "./src/outcome.js";
import { renderNav } from "./src/nav.js";
import { Trace, draw, drawSeries, drawScatter } from "./src/plot.js";
import { coalesce } from "./src/coalesce.js";
import { processWindow, DEFAULT_METHOD } from "./src/dsp/pipeline.js";
import { METHODS } from "./src/dsp/demod.js";
import { describeInfo } from "./src/dsp/describe.js";
import { recordingSummary } from "./src/recstate.js";
import { enforceRole, LOGIN } from "./src/roles.js";

// Role check first (spec Goal 3): no login goes to the login page, another
// role's login goes to its own home. The server still decides every access.
enforceRole(location, localStorage);

const $ = (id) => document.getElementById(id);
const outbox = new Outbox(new IndexedDbStore());

let conn = null;      // { kind, hub, send, abort }
let board = null;     // { id, key }
let card = null;      // session from the server, token = board key
let recording = null; // { sub, done }
let uploader = null;
let trace = new Trace();
let sampleFs = 100;
let framePending = false;
let stats = { samples: 0, gaps: 0, rejected: 0 };
let up = { confirmed: 0, lastRejectedReason: null, state: "idle" };
let counts = { pending: 0, rejected: 0, otherSession: 0 };
// The last recording, for the Recording panel's status line (src/recstate.js).
let rec = { phase: "idle", label: "", key: null, confirmedAtStart: 0, savedAt: null };

const showError = (msg) => { $("error").textContent = msg; };
const auth = () => loadAuth(localStorage);

function nav() {
  renderNav($("topnav"), {
    path: location.pathname, auth: auth(),
    onLogout: () => { clearAuth(localStorage); location.replace(LOGIN); },
  });
}
window.addEventListener("storage", () => { nav(); showBoard(); }); // login in another tab

// ---------- board panel ----------
let boardMsg = { text: "Belum ada papan yang tersambung. Colokkan papan lewat USB, lalu klik Sambungkan papan.", kind: "" };

function showBoard() {
  const st = $("board-status");
  st.textContent = boardMsg.text;
  st.className = "notice" + (boardMsg.kind ? " " + boardMsg.kind : "");
  const unregistered = boardMsg.state === "unregistered";
  const noSession = boardMsg.state === "no-session";
  $("board-actions").hidden = !(unregistered || noSession);
  $("register").hidden = !(unregistered && auth()?.role === "admin");
  $("to-sessions").hidden = !(unregistered || noSession);
  $("connect").disabled = !!conn || !navigator.serial;
  $("simulate").disabled = !!conn;
  $("disconnect").disabled = !conn;
  $("record").disabled = !card || !!recording;
  $("stop").disabled = !recording;
}

function setBoardMsg(text, kind = "", state = null) {
  boardMsg = { text, kind, state };
  showBoard();
}

async function checkSession() {
  if (!board) return;
  setBoardMsg(`Papan ${board.id}: mencari sesinya…`);
  let res;
  try {
    res = await fetch("/api/board/session", {
      method: "POST",
      headers: { Authorization: `Bearer ${board.key}`, "Content-Type": "application/json" },
      body: JSON.stringify({ id: board.id }),
    });
  } catch {
    setBoardMsg(`Papan ${board.id}: server tidak bisa dihubungi. Apakah server sudah berjalan?`, "warn", "no-session");
    return;
  }
  if (res.status === 200) {
    const s = await res.json();
    card = { ...s, token: board.key };
    setBoardMsg(`Papan ${board.id} · Sesi ${s.label} · ${s.patientName ?? s.patient} · ${s.encounter}`, "ok");
    startUploader();
    scheduleRefresh();
  } else if (res.status === 401) {
    card = null;
    const admin = auth()?.role === "admin";
    setBoardMsg(`Papan ${board.id} belum terdaftar.` + (admin
      ? " Sebagai admin, Anda bisa mendaftarkannya di sini."
      : " Papan harus didaftarkan oleh admin. Minta admin masuk, lalu klik Periksa lagi."),
    "warn", "unregistered");
  } else if (res.status === 404) {
    card = null;
    setBoardMsg(`Papan ${board.id} belum punya sesi yang terbuka. Buka sesi di halaman Sesi, lalu klik Periksa lagi.`,
      "warn", "no-session");
  } else {
    card = null;
    setBoardMsg(`Papan ${board.id}: ${await apiError(res)}`, "warn", "no-session");
  }
}

async function registerBoard() {
  const a = auth();
  if (!board || a?.role !== "admin") return;
  showError("");
  const res = await fetch("/api/boards", {
    method: "POST",
    headers: { ...authHeaders(a), "Content-Type": "application/json" },
    body: JSON.stringify({ id: board.id, key: board.key }),
  });
  if (res.status !== 200 && res.status !== 201) {
    showError(`Papan ${board.id} gagal didaftarkan: ${await apiError(res)}`);
    return;
  }
  await checkSession();
}

// ---------- connection ----------
async function connect(kind) {
  showError("");
  const abort = new AbortController();
  let lines;
  let send;
  if (kind === "sim") {
    const vb = virtualBoard(localStorage);
    const src = simulatorSource(vb, { signal: abort.signal });
    lines = src.lines;
    send = src.send;
  } else {
    try {
      const port = await navigator.serial.requestPort();
      await port.open(SERIAL_OPTIONS);
      lines = serialLines(port, { signal: abort.signal });
      send = (text) => serialSend(port, text);
    } catch (e) {
      showError(`Port serial tidak bisa dibuka: ${e.message}`);
      return;
    }
  }
  const hub = new LineHub(lines);
  conn = { kind, hub, send, abort };
  trace = new Trace();
  $("simulated").hidden = kind !== "sim";
  setBoardMsg(kind === "sim" ? "Papan simulasi tersambung. Meminta ID-nya…" : "Papan tersambung. Meminta ID-nya…");
  const ended = hub.run();
  preview(hub);
  ended.then((how) => onDisconnected(how));
  try {
    board = await requestBoard(hub, send);
  } catch (e) {
    if (conn?.hub === hub) setBoardMsg(e.message, "warn");
    return;
  }
  await checkSession();
}

async function disconnect() {
  if (recording) await stopRecording();
  conn?.abort.abort();
}

function onDisconnected(how) {
  conn = null;
  board = null;
  card = null;
  setBoardMsg(how === "disconnected" ? "Sambungan papan terputus. Colokkan lagi, lalu klik Sambungkan papan."
    : "Sambungan diputus.");
}

// The preview reads every line for the plots, recording or not.
async function preview(hub) {
  for await (const line of hub.subscribe()) {
    const r = parseLine(line);
    if (r.kind !== "sample") continue;
    trace.push(r.sample.I, r.sample.Q);
    sampleFs = r.sample.fs;
    if (!framePending) {
      framePending = true;
      requestAnimationFrame(() => { framePending = false; draw($("plot"), trace); drawProcessed(); });
    }
  }
}

// ---------- recording ----------
function startUploader() {
  if (uploader) uploader.resume(card);
  else {
    uploader = new Uploader({ outbox, fetchFn: (...a) => fetch(...a), card, onStatus: (s) => { up = s; scheduleRefresh(); } });
    uploader.start();
  }
}

function record() {
  if (!conn || !card || recording) return;
  showError("");
  const sub = conn.hub.subscribe();
  rec = { phase: "recording", label: card.label, key: sessionKey(card), confirmedAtStart: up.confirmed, savedAt: null };
  const capture = new Capture({
    outbox, sessionKey: sessionKey(card), card,
    source: conn.kind === "sim" ? "SIMULATED" : "serial",
    onStatus: (st) => { stats = st; scheduleRefresh(); },
  });
  const done = capture.run(sub).then((result) => {
    if (result === "disconnected") showError("Sambungan papan terputus saat merekam. Potongan yang sudah terekam tetap disimpan.");
    else if (result === "quota") showError("Penyimpanan browser penuh. Perekaman berhenti. Data yang belum tersimpan (sekitar 10 detik terakhir) hilang.");
  }).catch((e) => showError(`Perekaman gagal: ${e.message}`))
    .finally(() => { recording = null; rec.phase = "stopped"; showBoard(); scheduleRefresh(); });
  recording = { sub, done };
  showBoard();
}

async function stopRecording() {
  if (!recording) return;
  conn?.hub.unsubscribe(recording.sub);
  await recording.done;
}

// ---------- status ----------
async function refresh() {
  const key = rec.key ?? (card ? sessionKey(card) : null); // the recording's session, even after Disconnect
  if (key) {
    try { counts = await outbox.counts(key); } catch (e) { showError(`Penyimpanan bermasalah: ${e.message}`); }
  }
  if (rec.phase === "stopped" && counts.pending === 0 && !rec.savedAt) {
    rec.savedAt = new Date().toLocaleTimeString("id-ID", { hour: "2-digit", minute: "2-digit" });
  }
  const summary = recordingSummary({
    phase: rec.phase, label: rec.label, fs: sampleFs, samples: stats.samples,
    saved: up.confirmed - rec.confirmedAtStart, pending: counts.pending, rejected: counts.rejected,
    uploader: up.state, reason: up.lastRejectedReason, savedAt: rec.savedAt,
  });
  $("rec-state").hidden = !summary;
  if (summary) {
    $("rec-state").textContent = summary.text;
    $("rec-state").className = `notice ${summary.kind}`;
  }
  $("status").textContent =
    `Sampel ${stats.samples} | Potongan tersimpan ${up.confirmed} | Potongan menunggu ${counts.pending} | ` +
    `Celah ${stats.gaps} | Baris ditolak ${stats.rejected}`;
  const notes = [];
  if (up.state === "auth") {
    notes.push("Server menolak kunci papan: mungkin sesinya sudah selesai, atau papan didaftarkan ulang. Potongan tetap disimpan di browser ini.");
  } else if (up.state === "retry") notes.push("Server tidak bisa dihubungi, mencoba lagi.");
  else if (up.state === "error") notes.push("Penyimpanan lokal bermasalah saat mengunggah, mencoba lagi.");
  if (counts.rejected > 0) {
    notes.push(`${counts.rejected} potongan ditolak server` +
      (up.lastRejectedReason ? `; alasan terakhir: ${up.lastRejectedReason}` : "") + ".");
  }
  if (counts.otherSession > 0) {
    notes.push(`${counts.otherSession} potongan milik sesi lain. Sambungkan papan sesi itu untuk mengirimnya.`);
  }
  $("notes").textContent = notes.join(" ");
}
const scheduleRefresh = coalesce(refresh, 250);

// ---------- display ----------
for (const m of METHODS) {
  const opt = document.createElement("option");
  opt.value = m;
  opt.textContent = m === DEFAULT_METHOD ? `${m} (bawaan)` : m;
  $("method").append(opt);
}
$("method").value = DEFAULT_METHOD;

let lastProcessed = 0;
function drawProcessed(force = false) {
  const now = performance.now();
  if (!force && now - lastProcessed < 100) return;
  lastProcessed = now;
  const out = processWindow(trace.i, trace.q, { fs: sampleFs, method: $("method").value, band: $("band").value });
  drawSeries($("wave"), [{ values: out.breath, colour: "#c2571b" }, { values: out.wave, colour: "#1b6ec2" }]);
  drawScatter($("iq"), trace.i, trace.q, out.info.used === "arctan-fit" ? out.info.circle : null);
  $("proc-info").textContent = describeInfo(out.info, $("method").value);
}

// ---------- events ----------
$("connect").addEventListener("click", () => connect("serial"));
$("simulate").addEventListener("click", () => connect("sim"));
$("disconnect").addEventListener("click", disconnect);
$("check").addEventListener("click", checkSession);
$("register").addEventListener("click", registerBoard);
$("record").addEventListener("click", record);
$("stop").addEventListener("click", stopRecording);
$("method").addEventListener("change", () => drawProcessed(true));
$("band").addEventListener("change", () => drawProcessed(true));

nav();
showBoard();
if (!navigator.serial) {
  $("connect").title = "Browser ini tidak punya Web Serial. Pakai Chrome atau Edge.";
  showError("Browser ini tidak punya Web Serial. Pakai Chrome atau Edge, atau pakai papan simulasi.");
}
(async () => {
  try {
    const rows = await outbox.store.all();
    if (rows.length > 0) {
      $("notes").textContent = `${rows.length} potongan dari rekaman sebelumnya masih menunggu. Sambungkan papan sesi itu untuk mengirimnya.`;
    }
  } catch (e) {
    showError(`Penyimpanan bermasalah: ${e.message}`);
  }
})();

window.prataLoaded = true;
