# Proposal: evidence for each feature, Bab III and Bab IV

Date: 2026-12-03. Status: approved by the owner (2026-12-03). Follows `2026-11-26-proposal-merge-and-bab3-design.md`.

## Goal

Bab III must answer "why is this feature needed" with data from studies, not only describe
the system. Bab III and the new Bab IV follow the department format
(`docs/proposal/bab3-4format/Proposal Pra TA Daffa.pdf`, local only). The result is a Word
file ready for the owner to finish for the sidang.

Today 3.4.3 (Kebutuhan), 3.7 (Antarmuka) and 3.8 (Keamanan) have no citations, Bab IV does
not exist, and the text stops at 2026-11-26, before the roles, admin, audit and doctor work.

Out of scope: the plain-language program guide and the presentation slides (separate work).

## Decisions

| # | Decision | By |
|---|---|---|
| D1 | Evidence sits inside each design section. No summary table of features and evidence | owner |
| D2 | Full evidence for the integrated view, capture and data integrity, FHIR mapping, doctor workspace, roles and audit. Admin is covered as part of access control. The patient portal gets one short paragraph marked as planned | proposed, owner approved |
| D3 | Papers in `docs/papers/` first; online search only for the gaps in "Evidence" | owner |
| D4 | The schedule table (Tabel 4.2, after the status table) is an empty Gantt grid. The owner shades it | owner |
| D5 | Bab I and II get corrections only, no restructuring | proposed, owner approved |
| D6 | New references start at [42] in order of first appearance (a few in Bab II where a `[cite: ...]` marker is filled, the rest in Bab III), so [1] to [41] keep their numbers | proposed, owner approved |
| D7 | All proposal work is tracked in git, one commit per unit of work. Never pushed without asking | owner |
| D8 | Figures follow `docs/proposal/notes/fishbone-styling.md` | owner |

## Structure

**BAB III METODE PENELITIAN**

| Section | Content | From today's text |
|---|---|---|
| 3.1 Diagram dan Alur Penelitian | Opens with the method diagram (Gambar 3.1), then the approach | 3.1 |
| 3.2 Bahan dan Sumber Data | Radar, ECG and synthetic RME data; subjects of branches A to C | 3.2 |
| 3.3 Peralatan | Hardware and software | 3.3 |
| 3.4 Arsitektur dan Kebutuhan Sistem | Overview, use case, requirements, workflow | 3.4 |
| 3.5 Akuisisi dan Keutuhan Data | Sampling, local buffer, resend, gap and quality notes | 3.5 |
| 3.6 Pemodelan Data FHIR | Mapping table, listing, ECG and RME mapping | 3.6 |
| 3.7 Perancangan Antarmuka | Integrated view (planned), doctor workspace, admin pages, patient portal (planned, short) | 3.7 |
| 3.8 Keamanan dan Jejak Audit | Accounts, roles, assignment, board identity, audit log, known limits | 3.8 |
| 3.9 Etika Penelitian dan Perlindungan Data | | 3.10 |
| 3.10 Skenario Pengambilan Data dan Pengujian | Step by step: how data is obtained, passed through the system, measured and analysed. Test table and Persamaan 3.1 to 3.4 | 3.5 (branch data), 3.9 |

Sections 3.4 to 3.8 use one order: **the problem with data, what it means for the design,
then the design.** The format's ten questions (what, why, where, which data, sample, period,
technique, analysis, report) must each be answered somewhere in Bab III or IV.

**BAB IV RENCANA KERJA DAN JADWAL KEGIATAN**

| Section | Content |
|---|---|
| 4.1 Tempat dan Waktu Penelitian | ITS; RSUD Dr. Soetomo as the place where branches A to C collect data; one semester, 16 weeks |
| 4.2 Rencana Kerja | Stages from literature to report, plus progress and the component status table (today's 3.11, 3.12) |
| 4.3 Jadwal Penelitian | Tabel 4.2: No., Kegiatan, Bulan I to IV with four weeks each, all week cells empty. Activities match the stages in 4.2 |
| 4.4 Hasil yang Diharapkan | Working system and measured test results. No clinical claim |

## Evidence

Candidate passages found on 2026-12-03 by text search. Each is read in context before use.

| Feature | Candidate evidence | Source |
|---|---|---|
| Integrated view | Venous wave phases are read against the ECG | [7] |
| | Congestion index predicted 48 of 69 HF events (70%), weight rule 24 of 69 (35%) | [14] |
| | 51.92% of reviewed CDSS are standalone | [37] |
| Buffer, resend, duplicates | 33% of systems have frequent downtime; 28.9% have robust and efficient internet | [18] |
| | Network and connectivity named by 34 of 36 informants (94.4%) | [24] |
| Gap and quality notes | Slight body movement reduces radar signal quality | [11] |
| FHIR mapping | Vendor lock-in and non-standard SIMRS formats, 29 informants (80.6%) | [24] |
| | Indonesian 12 lead ECG guide; valid syntax is not correct meaning | [20], [23] |
| Doctor workspace | Incomplete charts and delayed verification with paper notes | [30] |
| | Rights to enter, correct and view data (Pasal 30) | [16] |
| Roles, assignment, audit | Confidentiality and integrity; only authorised people change data (Pasal 29, 30) | [16] |
| | Audit records help detect insider misuse | [17] |
| Patient portal (short) | Patient access to records | [19], [22] |

**Gaps that need an online search:**
1. Display studies. Start from `docs/papers/search/L8-display-cdss.md`: Yang 2019
   (10.1016/s0735-1097(19)31332-4, 43% fewer clicks, 23% less time, conference abstract), Lai
   2022 (10.2196/35981, 10.4 to 4.6 minutes, ICU), and Waller 2019 (10.1093/jamia/ocy193, weak
   evidence) as the counterweight.
2. Login lockout and password rules.
3. Official references for the open `[cite: ...]` markers: SATUSEHAT, ICD, SNOMED CT, LOINC,
   the HL7 FHIR Validator, UU 27/2022, and time series with FHIR storage (2.5).

**Rules**
- Claim table first: `docs/proposal/notes/klaim_bab3_bab4.md`. Columns: claim, number, source,
  passage location (file and page or line), section where used, read in context (yes).
  A claim without a located passage does not enter the text.
- Evidence that limits a claim is stated next to it.
- Evidence about Puskesmas, RSUD, ICU or wearables is named as such. It is not presented as
  evidence about radar JVP or about this system.
- Pasal 30 limits corrections to 2 x 24 hours after entry. Check what the server does and
  state any difference as a limitation. Never write that the system "complies" unless checked.
- New sources go on a "baca sebelum dikirim" list in the same notes file. The owner reads them
  before submitting.

## Corrections in Bab I, II and the reference list

| Where | Now | Change |
|---|---|---|
| 1.1, 2.3 [18] | 49% need repeated entry ("entri berulang") | The paper says *excessive* data entry |
| 1.1 [15] | CDSS "meningkatkan kualitas penanganan pasien" | More contextualised care plans (aOR 2.67). The intervention did not directly improve outcomes (aOR 0.96) |
| 2.1 [3] | 27.66% mortality given for patients readmitted *within 30 days* | Check which group the figure describes, then correct |
| [8], [12], [13] | Missing or mismatched details | Complete from the DOI record: [12] is Meyer et al. 2009; [13] is ihj.23-183, not 23-181 |
| [23] | Doc06, mibe000220 | Doc08, 10.3205/mibe000222 |
| [26] | Sensors 2024 | Applied Sciences 2025, vol. 15, no. 23, art. 12803, 10.3390/app152312803 |
| 1.1 two object figures | No source | Check candidate 10.1016/j.cjco.2025.12.001. If it does not match, remove the figures |
| ABSTRAK, ABSTRACT, 1.4 | | Only where Bab III or IV changes make them wrong |

## System facts

Describe the system as it is on `master`: role login and homes, assignment, admin pages,
audit log, doctor workspace (visit, diagnosis from a draft ICD 10 list, vital signs, advice,
clinical note, corrections), simple Indonesian interface. Prescriptions do not exist any
more. Not built: the integrated view, ECG and RME import, patient portal. Every stated
behaviour is checked against the code or a test, and test counts come from a fresh `make test`.

Campaign results may appear in 4.2 only as *uji awal*: local runs on simulated data, dated
2026-12-01, before the doctor workspace was merged. They are not evidence about physiology or
the hosted site. If `data/systest/` does not hold the number, it is left out.

## Figures

Style: `docs/proposal/notes/fishbone-styling.md` (owner, 2026-12-03), so all diagrams match the
fishbone. Its general rules apply: strictly black and white, white background, no rounded
corners, Arial or Helvetica, solid black label bars with white bold text, short Indonesian
text, no em dashes, height computed from the text. Its bone, label and head layout rules are
for fishbones only.

- All generated figures are redrawn in this style, so the set is consistent: posisi, alur,
  arsitektur, usecase, seq_sesi, seq_dokter, protokol, pengujian. `fishbone.jpg` is the
  owner's and is not touched. It repeats claims corrected below (Drazner [12], 49% repeated
  entry [18], outcome aOR [15], Das as preprint [6]), so a corrected `fishbone_v2` in the same
  layout goes into the proposal.
- Content changes: arsitektur, usecase and seq_dokter follow the current system. The others
  change only where the text does. Planned parts have dashed outlines, with a legend.
- A Python script writes each figure as a standalone `.svg` and renders a `.png` beside it,
  because the Word builder embeds PNG.
- Canvas sizes fit an A4 text column. Text must be readable at printed size, so the font is
  larger in proportion than on the wide fishbone canvas.
- Each PNG is looked at for overlap and clipped text before it is used.

## Files and build

- `docs/proposal/proposal.md`: new working text. The first commit is an exact copy of
  `archive/proposal.md`, so `git diff` shows every later change.
- `docs/proposal/revised_proposal/proposal_prata_revised_v3.docx`, built by
  `tools/proposal/build_docx.py` from the same template as v2. v1 and v2 are never written.
- The builder needs Bab IV and a Gantt table with merged header cells (Bulan over weeks).
  Its tests and the paths in `tools/proposal/`, `README.md`, the project brief and
  the thesis brief move to the new folders.
- Commits are small: baseline, claim table, corrections, each group of sections, figures,
  builder, docx.

## Writing rules

`docs/ethics_proposal/panduan_proposal.md` section 1: Indonesian, flowing paragraphs, no
hyphens or dashes, IEEE numbers, no invented figures. Framing from the project brief: decision
support, never diagnosis, prediction or risk score; *pengukuran*, never monitoring, for the
radar; the contribution is the system.

## Left for the owner

Placeholders stay for the mapping target, time tolerance, subjects and criteria, ethics
details, synthetic RME source, and whether branch A's ECG is 12 lead. The owner also shades
Tabel 4.2, changes the cover year (2023), and adds the approval page.

## Acceptance

1. Every section from 3.4 to 3.8 opens with at least one cited problem before its design.
2. Every number in Bab III and IV is in the claim table, or comes from code or a test named there.
3. Every citation has a reference entry and every entry is cited. [42] onwards follow first
   appearance. [1] to [41] keep their numbers even though their order is not strictly first
   appearance (checked 2026-12-03), because the fishbone and the notes use them.
4. `tools/proposal/check_text.py` reports 0 problems, and the proposal tool tests pass.
5. The format's fixed sections are present with their titles, and Tabel 4.2 has no shading.
6. v3 is rendered to PDF and every page is looked at: no broken tables, figures or captions.
   Word itself is not available here, so the owner does the final check in Word.
7. The only placeholders left are those under "Left for the owner".
