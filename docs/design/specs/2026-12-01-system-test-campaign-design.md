# System test campaign and report

Date: 2026-12-01. Status: design for the owner's review. Runs after projects 1 and 2 of
`2026-12-01-system-roadmap-design.md` are built.

## Intent

The owner asked for thorough testing after the build and a detailed report on what the
website and its server can take: "packet loss, integrity, security, yada yada", heavier on
the system's capability than on unit tests. The report is evidence for the thesis (Bab IV
style results against the criteria of Tabel 3.2 in `proposal.md`), the way the senior
thesis reports black box, integration, security, consistency and benchmark tests.

## Goals

A repeatable test campaign, run against the local server and against the hosted address,
that produces one report `docs/eval/YYYY-MM-DD-system-test-report.md` with method, metrics,
pass criteria, results, and what failed or was not tested. Seven groups:

| # | Group | What it shows | Main metrics |
|---|---|---|---|
| T1 | Functional (black box) | Every role can do what the roadmap says and nothing else, through the pages | scenarios passed / total |
| T2 | Data integrity | Every sample the board sends arrives once, unchanged, valid | sample completeness (Persamaan 3.1), duplicates (3.2), round trip equality, FHIR validity |
| T3 | Packet loss and faults | Recording survives a bad network and server or tunnel outages | delivered chunks at 0, 1, 5, 10, 20% loss and with added delay; duplicates; retries; time to drain the outbox |
| T4 | Security | The access rules and hardening hold against misuse | authorization matrix pass rate, token tampering, lockout, injection and stored script, path tricks, security headers, board key misuse |
| T5 | Performance and capacity | How fast and how much, local versus hosted | latency p50/p95 per endpoint, chunk upload throughput, behaviour at 1, 10, 25 concurrent users, Worker CPU time |
| T6 | Consistency | No orphans and no broken references in the store | references that do not resolve, Observations without an open or ended session, disabled entries still linked |
| T7 | Availability | What the user sees when the laptop or tunnel is off | error shown, data kept, recovery time |

## Decisions (Claude's calls, for the owner to check)

| # | Decision |
|---|---|
| C1 | Harness in Python under `tools/systest/` (system or venv Python, `httpx` if present, else stdlib), driven by a base URL and credentials from environment variables, writing raw results as JSON in `data/systest/` (gitignored) and the report from them |
| C2 | Packet loss is simulated with a local fault-injecting TCP proxy between the client and the server (drop, delay, reset at set rates); the real uploader logic (`website/src/uploader.js`, `outbox.js`) runs in Node against it, so the measured behaviour is the shipped code's |
| C3 | Integrity and fault tests use the board simulator's known signal (`website/src/simulator.js`) so every stored value can be compared with what was sent |
| C4 | Load on the hosted address stays modest (at most 25 concurrent users, a few minutes) to stay within Cloudflare's free plan; heavier load runs only locally |
| C5 | Security tests run only against the owner's own deployment, with test accounts made for the campaign and disabled afterwards |
| C6 | Datasets in three sizes like the senior thesis: small (10 patients, 50 sessions), medium (50, 250), large (100, 500), all synthetic (NIK 9900), each session with 6 chunks of 10 s |
| C7 | Functional tests (T1) are a scripted browser walk per role (Claude in Chrome, local and hosted), recorded as a checklist with screenshots for failures |
| C8 | Pass criteria come from Tabel 3.2 where it has them (completeness 100%, duplicates 0, every resource valid, allowed access accepted and other access refused); latency has no pass mark and is reported descriptively |
| C10 | During the campaign the laptop server runs on a campaign database (`FHIR_DB_PATH=data/systest/campaign.db`, seeded fresh), also for the hosted runs, because the hosted address forwards to whatever database the laptop serves |
| C9 | The report states environment (laptop, OS, versions, network), dates, commands to rerun, and every test not run with the reason |

## Non-goals

Penetration testing by a third party, physiological validation of the radar signal, tests
of Cloudflare itself, real patient data.

## Anti-goals

- A result in the report that no command can reproduce.
- Load that gets the owner's Cloudflare account throttled or the laptop's database corrupted
  (the campaign runs on a copy of the database, never on `data/fhir_server.db` itself).
