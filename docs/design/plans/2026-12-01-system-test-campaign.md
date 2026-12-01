# System Test Campaign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A repeatable campaign that tests the built system's capability (functional, integrity, packet loss and faults, security, performance, consistency, availability) locally and on the hosted address, and a detailed report in `docs/eval/`.

**Architecture:** A Python harness in `tools/systest/` (one module per test group, shared client and result writer) plus a Node driver that runs the shipped uploader through a fault-injecting TCP proxy. Raw results go to `data/systest/<run>/*.json`; a report script turns them into `docs/eval/YYYY-MM-DD-system-test-report.md`.

**Tech Stack:** `.venv` Python with `httpx` (0.28.1, present), pytest for the harness's own tests; Node for the uploader driver; Claude in Chrome for the browser walk.

**Spec:** `docs/design/specs/2026-12-01-system-test-campaign-design.md` (T1 to T7, C1 to C10). Runs after the roles and admin dashboard plans are complete.

## Global Constraints

- The laptop server runs on `FHIR_DB_PATH=data/systest/campaign.db`, freshly seeded, for local **and** hosted runs; `data/fhir_server.db` is never touched (C10). `data/systest/` is gitignored.
- Hosted load: at most 25 concurrent users, at most 5 minutes per scenario (C4).
- Datasets (C6): small 10 patients / 50 sessions, medium 50 / 250, large 100 / 500; every identity synthetic (NIK `9900`); 6 chunks of 10 s per session from the simulator signal.
- Pass criteria (C8): completeness 100%, duplicates 0, every stored resource valid, every allowed access accepted and every other refused; latency reported without a pass mark.
- Every number in the report comes from a JSON result file the report names; every test not run is listed with its reason (C9).
- Test accounts made for the campaign are disabled at the end (C5).
- Commit per task; never push without asking.

## Review Focus

1. The proxy itself losing data and blaming the system: the proxy counts what it forwarded and dropped, and the T3 result shows both (Task 3 test `test_proxy_counts_match`).
2. Clock skew between client and laptop making latency negative or gaps appear: latency is measured on the client only; sample gaps come from slot numbers, not wall clocks (Task 2 test `test_gaps_from_slot_numbers`).
3. Rate limiting of the hosted login skewing the security results: login attempts in T4 are paced and the Worker's 429s are reported as their own outcome (Task 4 test `test_429_classified_separately`).
4. A run interrupted halfway leaving partial JSON: each result file is written atomically, and the report marks a group "tidak lengkap" if its file is missing (Task 7 test `test_missing_group_reported`).
5. Seeds colliding with leftover data: every run creates its own database file name with the run id (Task 1 test `test_run_db_is_fresh`).

---

### Task 1: Harness core and datasets

**Files:** Create `tools/systest/__init__.py`, `client.py`, `results.py`, `datasets.py`, `run.py`, `tools/systest/tests/test_core.py`; Modify `.gitignore` (`data/systest/`), `Makefile` (target `systest`)

**Interfaces:**
- Produces:
  - `client.Client(base_url: str, *, public: bool)` with `login(user, pw) -> str`, `get/post/put(path, token=None, json=None) -> httpx.Response`, timing per call recorded (`last_ms`)
  - `results.write(run_dir: Path, group: str, data: dict) -> Path` (atomic: temp file then rename); `results.read(run_dir) -> dict[group, data]`
  - `datasets.build(client, admin_token, size: "small"|"medium"|"large") -> Dataset` (patients, doctors, accounts, boards, sessions created through the admin API of the dashboard plan) and `datasets.SIZES`
  - `run.py --target {local,hosted} --groups T2,T3,... --size small` (run id = UTC timestamp; database `data/systest/campaign-<run id>.db` seeded by the CLI for local runs)
  - `make systest ARGS="..."`
- [ ] **Step 1:** Failing tests: `test_atomic_write`, `test_run_db_is_fresh`, `test_dataset_sizes` (counts per size), `test_client_records_latency` (against `TestClient`). **Step 2:** FAIL. **Step 3:** Implement. **Step 4:** Pass. **Step 5:** Commit `feat(systest): harness core and datasets`.

### Task 2: T2 integrity and T6 consistency

**Files:** Create `tools/systest/integrity.py`, `tools/systest/consistency.py`, tests in `tools/systest/tests/`

**Interfaces:**
- Produces:
  - `integrity.run(client, dataset) -> dict` with per session: samples sent, stored, unique, gaps (from slot numbers), `completeness = stored/sent × 100` (Persamaan 3.1), `duplicates = stored − unique` (3.2), `round_trip_equal` (stored SampledData equals the sent values exactly), `valid` (every stored resource read back passes the server's own validation; plus an optional HL7 FHIR Validator jar run if `FHIR_VALIDATOR_JAR` is set, else marked "tidak dijalankan")
  - Sending reuses the conditional create of the real uploader: each chunk is posted twice on purpose for 10% of chunks to prove no duplicate
  - `consistency.run(client, admin_token) -> dict`: references that do not resolve, Observations whose Encounter has no session, sessions whose Device or Practitioner is missing, disabled entries still assigned
- [ ] **Step 1:** Failing tests on a `TestClient` app: `test_completeness_and_duplicates`, `test_gaps_from_slot_numbers` (a chunk with a filled gap counts its gap), `test_round_trip_detects_changed_value`, `test_consistency_finds_planted_orphan`. **Steps 2 to 5** as usual; commit `feat(systest): integrity and consistency`.

### Task 3: T3 packet loss and faults

**Files:** Create `tools/systest/proxy.py`, `tools/systest/upload_driver.mjs`, `tools/systest/faults.py`, tests in `tools/systest/tests/`

**Interfaces:**
- Produces:
  - `proxy.FaultProxy(listen_port, target_host, target_port, *, drop: float, delay_ms: int, reset: float, seed: int)` (asyncio TCP proxy) with counters `connections, forwarded_bytes, dropped, resets` and `start()/stop()`
  - `upload_driver.mjs --base URL --key BOARD_KEY --chunks N --card JSON`: builds chunks from `simulator.js` lines through `Chunker` and `buildObservation`, queues them in `Outbox` (`MemoryStore`), drains with `Uploader`, prints one JSON line `{sent, confirmed, retries, drain_ms}`
  - `faults.run(...) -> dict`: for loss 0, 1, 5, 10, 20% and delay 0, 200, 1000 ms: chunks sent, stored (from the server), duplicates, retries, drain time; plus scenarios **server stopped for 30 s mid recording** (local) and **tunnel stopped for 30 s** (hosted, by stopping `cloudflared` from the script with the owner present): chunks kept, recovery time after restart, duplicates
- [ ] **Step 1:** Failing tests: `test_proxy_counts_match` (bytes in = forwarded + dropped), `test_zero_loss_baseline` (all chunks stored, 0 retries), `test_loss_recovers_without_duplicates` (20% loss, all stored, duplicates 0). **Steps 2 to 5**; commit `feat(systest): packet loss and fault injection`.

### Task 4: T4 security

**Files:** Create `tools/systest/security.py`, `tools/systest/matrix.py`, tests in `tools/systest/tests/`

**Interfaces:**
- Produces `security.run(client, dataset) -> dict` with sections, each a list of `{case, expected, got, pass}`:
  - **Authorization matrix** (`matrix.CASES`): roles admin, doctor assigned, doctor unassigned, patient own, patient other, board own session, board other session, no token; against every route group (FHIR read, search, create, update, delete per resource type; admin accounts, patients, doctors, boards, sessions, audit; board session)
  - **Tokens**: expired, altered payload, `alg: none`, signed with another secret, token of a disabled account, board key used as a user token
  - **Login**: lockout through the public header, laptop login not locked, password rule, same answer for unknown user / wrong password / locked; Worker 429s classified as `throttled` separately
  - **Injection and stored script**: search parameters with quotes, `%00`, very long values; JSON with `<script>`, `<img onerror>` in names stored then fetched (must come back as data) and a check that new website modules never use `innerHTML` (grep result included)
  - **Path and transport**: `%2F` and `..` path tricks on the Worker and on static files, oversized body (10 MB), wrong content type, security headers on the hosted pages (CSP, HSTS, X-Frame-Options, nosniff, Referrer-Policy, Permissions-Policy), cookies not forwarded, CORS preflight from another origin
  - **Board key misuse**: writing into another board's session, writing after the session ended, writing with a retired board
  - Known weakness recorded as a finding, not a failure: the board hands its key to `BOARD?` (challenge and response not built)
- [ ] **Step 1:** Failing tests on `TestClient`: `test_matrix_has_every_route` (introspect the FastAPI routes; every route appears in `CASES`), `test_alg_none_refused`, `test_429_classified_separately` (fake response), `test_stored_script_returned_as_data`. **Steps 2 to 5**; commit `feat(systest): security tests`.

### Task 5: T5 performance and T7 availability

**Files:** Create `tools/systest/perf.py`, `tools/systest/availability.py`, tests in `tools/systest/tests/`

**Interfaces:**
- Produces:
  - `perf.run(client, dataset, *, users: list[int] = [1, 10, 25], seconds: int) -> dict`: per endpoint (login, Patient search, patient page reads, session list, admin summary, chunk upload) latency p50, p95, max, errors; chunk upload throughput (chunks per second and samples per second); local versus hosted side by side; Worker CPU time read from `wrangler tail` output if the owner runs it, else marked "tidak diukur"
  - Small, medium and large datasets for local; small only for hosted (C4)
  - `availability.run(client) -> dict`: laptop server stopped (hosted answers 503 with the Indonesian message, pages still load), tunnel stopped, server restarted: time until the first successful request
- [ ] **Step 1:** Failing tests: `test_percentiles` (known list → known p50/p95), `test_concurrency_runs_n_users` (counts requests per virtual user against `TestClient`). **Steps 2 to 5**; commit `feat(systest): performance and availability`.

### Task 6: T1 functional browser walk

**Files:** Create `tools/systest/functional_checklist.md` (the scripted scenarios), results recorded in `data/systest/<run>/T1.json` by hand or by the session driving Chrome.

- [ ] **Step 1:** Write the checklist: per role, every page and action of the roadmap for projects 1 and 2 (login, home, guard redirects, every admin page action, doctor *Pasien saya*, patient home, Capture recording, logout), each with expected result.
- [ ] **Step 2:** Run it with Claude in Chrome locally and on the hosted address; record pass or fail and a screenshot path for failures in `T1.json`.
- [ ] **Step 3:** Commit the checklist `test(systest): functional browser checklist`.

### Task 7: The report

**Files:** Create `tools/systest/report.py`, `tools/systest/tests/test_report.py`; output `docs/eval/YYYY-MM-DD-system-test-report.md`

**Interfaces:**
- `report.build(run_dirs: list[Path]) -> str` (Markdown, Indonesian headings with English allowed in tables) with sections: ringkasan (one table: group, cases, passed, failed, not run), lingkungan (laptop, OS, Python, Node, server and Worker versions, network, dates, commands), metode per group with the formulas (Persamaan 3.1, 3.2, latency percentiles), hasil per group (tables), temuan (failures and known weaknesses, each with severity and the JSON file it comes from), tidak diuji (with reasons), and how to rerun.
- [ ] **Step 1:** Failing tests: `test_summary_counts`, `test_missing_group_reported`, `test_every_number_has_source` (each table cell number traces to a key in a results file).
- [ ] **Step 2:** FAIL. **Step 3:** Implement. **Step 4:** Pass.
- [ ] **Step 5:** Full campaign: `make systest ARGS="--target local --groups T2,T3,T4,T5,T6,T7 --size large"`, then the same with `--target hosted --size small`, then T1; build the report; disable the campaign accounts.
- [ ] **Step 6:** Commit the report and `report.py` `docs(eval): system test report`. Summarise failures for the owner; failures found become bugs (systematic debugging), not edits to the report.
