"""T6 consistency: no orphans and no broken references in the store.

Reads the campaign database file read-only (the laptop holds it on local and
hosted runs alike), because the FHIR search returns at most 100 rows and has
no paging, and the check must see every row."""
import json
import re
import sqlite3
from pathlib import Path

REF = re.compile(r"^(Patient|Practitioner|Organization|Location|Encounter|Observation|Device)/(.+)$")


def _refs(node, out):
    if isinstance(node, dict):
        ref = node.get("reference")
        if isinstance(ref, str):
            out.append(ref)
        for v in node.values():
            _refs(v, out)
    elif isinstance(node, list):
        for v in node:
            _refs(v, out)
    return out


def run(db_path):
    db = sqlite3.connect(f"file:{Path(db_path)}?mode=ro", uri=True)
    rows = db.execute("SELECT type, id, json FROM resources").fetchall()
    present = {(t, i) for t, i, _ in rows}
    docs = {(t, i): json.loads(j) for t, i, j in rows}
    sessions = db.execute(
        "SELECT id, label, patient_ref, encounter_ref, practitioner_ref, device_id FROM board_sessions"
    ).fetchall()
    session_encounters = {s[3] for s in sessions}
    examples, broken, orphans, bad_sessions, inactive_links = [], 0, 0, 0, 0

    def note(kind, what):
        if len(examples) < 20:
            examples.append({"kind": kind, "what": what})

    for (t, i), doc in docs.items():
        for ref in _refs(doc, []):
            m = REF.match(ref)
            if m and (m.group(1), m.group(2)) not in present:
                broken += 1
                note("broken_reference", f"{t}/{i} -> {ref}")
        if t == "Observation" and any(
                c.get("code") == "raw-capture" for c in (doc.get("code") or {}).get("coding") or []):
            enc = (doc.get("encounter") or {}).get("reference")
            if enc not in session_encounters:
                orphans += 1
                note("orphan_observation", f"{t}/{i} ({enc})")
        if t == "Patient":
            for g in doc.get("generalPractitioner") or []:
                ref = (g or {}).get("reference", "")
                d = docs.get(("Practitioner", ref.partition("/")[2]))
                if d and d.get("active") is False:
                    inactive_links += 1
    for sid, label, p, e, pr, dev in sessions:
        for ref in (p, e, pr, f"Device/{dev}"):
            t, _, i = ref.partition("/")
            if (t, i) not in present:
                bad_sessions += 1
                note("session_missing_reference", f"session {label}: {ref}")
    accounts = db.execute("SELECT username, subject_ref FROM accounts").fetchall()
    bad_accounts = 0
    for user, ref in accounts:
        if ref and tuple(ref.split("/", 1)) not in present:
            bad_accounts += 1
            note("account_missing_record", f"{user}: {ref}")
    counts = {t: n for t, n in db.execute("SELECT type, count(*) FROM resources GROUP BY type")}
    return {"resources": counts, "sessions": len(sessions), "broken_references": broken,
            "orphan_observations": orphans, "sessions_missing_references": bad_sessions,
            "accounts_missing_record": bad_accounts,
            "assignments_to_inactive_doctors": inactive_links,
            "examples": examples,
            "pass": broken == 0 and orphans == 0 and bad_sessions == 0 and bad_accounts == 0}


def run_ctx(ctx):
    import os
    db = ctx["run"].db_path if ctx["target"] == "local" else os.environ["PRATA_CAMPAIGN_DB"]
    return run(db)
