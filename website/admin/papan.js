// Papan: registered boards, their session, rename and retire (admin dashboard
// goal 5, A3, A4). Registering stays on the Capture page.
import { $, start, api, json, say, armed } from "../src/admin/page.js";
import { row } from "../src/admin/boards.js";
import { render } from "../src/admin/table.js";

const auth = start();
let boards = [];
let renaming = null;

function show() {
  const rows = boards.map(row).filter((r) => $("show-retired").checked || !r.retired);
  render($("rows"), rows, [{ key: "id", cls: "mono" }, { key: "name" }, { key: "kind" }, { key: "status" }],
    { actions: (r) => (r.retired ? [] : [
      { label: "Ganti nama", onClick: () => openRename(r) },
      { label: "Pensiunkan", cls: "danger",
        onClick: (btn) => { if (armed(btn, "Pensiunkan", "Yakin pensiunkan?")) retireBoard(r.id); } },
    ]) });
}

async function load() {
  $("error").textContent = "";
  try {
    boards = await json(auth, "/api/boards");
    show();
  } catch (err) {
    $("error").textContent = `Daftar papan gagal dimuat: ${err.message}`;
  }
}

function openRename(r) {
  renaming = r.id;
  $("rename-id").textContent = r.id;
  $("rename-name").value = r.name === "—" ? "" : r.name;
  $("rename-panel").hidden = false;
  $("rename-name").focus();
}

async function retireBoard(id) {
  try {
    await api(auth, `/api/boards/${encodeURIComponent(id)}/retire`, { method: "POST" });
    say("form-msg", `Papan ${id} dipensiunkan; unggahan darinya kini ditolak.`, true);
    await load();
  } catch (err) {
    say("form-msg", err.message);
  }
}

if (auth) {
  $("show-retired").addEventListener("change", show);
  $("rename-cancel").addEventListener("click", () => { $("rename-panel").hidden = true; });
  $("rename-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api(auth, `/api/boards/${encodeURIComponent(renaming)}/name`,
        { method: "POST", body: { name: $("rename-name").value } });
      $("rename-panel").hidden = true;
      say("form-msg", "Nama papan disimpan.", true);
      await load();
    } catch (err) {
      say("form-msg", err.message);
    }
  });
  load();
}

window.prataLoaded = true;
