# Sidang proposal presentation: design

## Intent

Slides for the owner's sidang proposal, 10 minutes, in Indonesian. The proposal
(`docs/proposal/proposal.md`) is the main material, plus the system design (Bab III
figures). Output: PDF (owner's requirement), with the editable PPTX as a by-product.

## Goals, non-goals, anti-goals

- Goal: one message per slide, headline that states the point, projected sizes,
  every number traced to `proposal.md`.
- Goal: the look of the owner's earlier Canva deck
  (`docs/presentation/Daffa - PraTA Presentation/`), see "Skin".
- Non-goal: changing the proposal; new claims; redrawing the fishbone (owner: "the
  fishbone text is OK").
- Anti-goals: the old, corrected claims ("integrasi RADAR pertama ke SATUSEHAT",
  "pembuatan standar SATUSEHAT", "monitoring", diagnosis or risk score); planned parts
  shown as built; simulated results shown as clinical or hosted results.

## Approaches

1. HTML/CSS printed to PDF with Chrome: exact look, not editable.
2. **Native PPTX built with pptxgenjs (JS components), converted to PDF with
   LibreOffice. Chosen by the owner.** Editable; LibreOffice rendering needs checking.
3. Rebuild by hand in Canva: owner's labour.

## Decisions

- **Tooling:** Node + `pptxgenjs` (npm, installed locally under `tools/presentation/`).
  Reusable components are JS functions (cover, section opener, panel with label and
  bullets, figure with caption bar, big number, reference list, closing). One file per
  concern; `build.mjs` assembles the slides; `soffice --headless --convert-to pdf`
  makes the PDF.
- **Fonts:** owner's Canva font was Telegraf; owner said ignore it and use the default.
  Our call: **Lato** (installed: Regular, Bold, Black), so the PDF has no substitution.
- **Size:** 16:9, 13.333 × 7.5 in.
- **Skin (from the earlier deck):** cover and closing on dark grey `#3B3B3B` with
  vertical stripes (pale blue `#A7C9D3`, sage `#8FAE97`, green `#617C5F`, dark green
  `#51664F`, grey green `#434B45`); content slides on light grey `#D4D4D4`; solid
  panels with a small capital label and white text; section colour navy `#1B3350`
  (Pendahuluan), dark teal `#2F4F4F` (Tinjauan Pustaka), green `#6A8A63` (Metode);
  figures on white with a caption bar "Gambar n" in the section colour; key words in
  bold. Values are measured from the JPGs during build and may be adjusted.
- **Text sizes (design note, projected):** headline 30 to 40 pt, body 18 to 20 pt
  (16 minimum), captions 11 to 12 pt, big numbers 60 pt and up. About 40 words of slide
  text per slide; the talk goes in speaker notes.
- **Cover text:** "SIDANG PROPOSAL TUGAS AKHIR", the title, "Daffa Atharuna Rijadi,
  5023231024", "Dosen pembimbing: Rezki El Arif, S.T., M.T., Ph.D; Dr. Norma Hermawan,
  S.T., M.T., M.Sc.", "Informatika Medika (D)" (from the earlier cover).
- **Figures:** the PNGs in `docs/proposal/figures/`, never stretched; `fishbone_v2` as is.
- **Speaker notes:** in the notes field, Indonesian, from the proposal.
- **Output:** `docs/presentation/sidang/` (PPTX, PDF). Code in `tools/presentation/`.

## Slide map

| # | Slide | Message | Visual |
|---|---|---|---|
| 1 | Cover | Title, name, supervisors | dark, stripes |
| 2 | Opener PENDAHULUAN | Daftar isi | navy panel |
| 3 | Latar belakang 1 | Heart failure returns to hospital; congestion seen late; CVP invasive, JVP by eye depends on examiner; RADAR contactless | big numbers 19,8 juta / 32%, 10,9% / 27% |
| 4 | Latar belakang 2 | JVP cannot stand alone; data scattered (about 30 HIS per Puskesmas, 11 of 52 CDSS studies integrated with EHR); SATUSEHAT required by law | numbers + panels |
| 5 | Rumusan, batasan, tujuan, kontribusi | The four questions of 1.2 | panels |
| 6 | Opener TINJAUAN PUSTAKA | Daftar isi | teal panel |
| 7 | Kesenjangan | Three groups of studies; none joins RADAR, EKG, RME in one view (search finding, not proof) | `posisi` |
| 8 | Fishbone + rasional | Root causes | `fishbone_v2` |
| 9 | Opener METODE | Daftar isi | green panel |
| 10 | Alur penelitian + data | No new subjects; branches A to C; synthetic RME | `alur` |
| 11 | Arsitektur | Layers from board to doctor | `arsitektur` |
| 12 | Peran dan alur kerja | Admin, doctor, patient | `usecase` |
| 13 | Pengujian | Five steps; Persamaan 3.1 to 3.4 | `pengujian` + equations |
| 14 | Status + uji awal | Built vs planned (Tabel 4.1); early local simulated test | condensed table + numbers, labelled |
| 15 | Jadwal + hasil yang diharapkan | Eight stages | Gantt grid, bars blank until owner gives months |
| 16 | Daftar pustaka | Only references cited on slides | two columns |
| 17 | Terimakasih | | stripes |

## Checks

Render every slide to PNG from the PDF and look at each; no overflow, no cut words,
contrast of every text pair at least 4.5:1 (3:1 for large text); every number traced to
`proposal.md`; reference numbers on slides match the proposal's list; PPTX opens
(structure check via python-pptx); PDF has 17 pages; metadata author is the owner, no AI
attribution.

## Left to the builder

Exact layout per slide inside the skin, wording of headlines (Indonesian, plain, no
hyphens or dashes, per the proposal style), which seq figure if `usecase` reads poorly.

## Open for the owner

Gantt months for slide 15; whether the cover label and supervisor titles are right.
