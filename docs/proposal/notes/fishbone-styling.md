# Diagram Style Guide (fishbone and other diagrams)

Purpose: keep every diagram visually and structurally consistent across sessions. Fishbone is the reference example below, but this guide is not exclusive to fishbones. For other diagram types (flowcharts, architecture diagrams, block diagrams, mind maps, timelines, and so on), apply the general style rules (output, colors and shapes, fonts, text and item formatting, content rules, sizing approach) and adapt the layout to the diagram type. Rules under "Layout", "Bone labels" and "Head" are fishbone specific. Follow this unless the user says otherwise in the current message.

## Output
- Format: standalone .svg file (not inline widget), delivered as a file.
- Generate with a short Python script that writes the SVG (token efficient, easy to regenerate). Render to PNG once to check for overlap before sending.
- Reply briefly: what changed, plus anything flagged that needs checking. No long recap.

## Colors and shapes
- Strictly black and white. No grays, no accent colors.
- Background: white (`#fff`) rect covering the whole canvas.
- No rounded corners anywhere (no `rx`/`ry`).
- Font: Arial, Helvetica, sans-serif.

## Layout
- Horizontal spine, stroke 4, black, running left to right into the head.
- Head on the right, centered vertically on the spine.
- 6 bones: 3 above the spine, 3 below. Numbered "1." to "6." in the label.
- Bones are diagonal lines (stroke 2.5) slanting toward the head, meeting the spine at the right end of each column.
- Column width 480, left margin 30, three columns per half, head placed 30 after the last column.
- Optional 7th bone is only added when the user asks for it.

## Bone labels
- Solid black rectangle, white bold text, 14.5 px, centered, height 46, width 420.
- Above the spine: label at the top edge, items below it.
- Below the spine: items start under the spine, label at the bottom edge.
- Keep label text short (about 6 words max).

## Items under each bone
- Bullet "•" for the first line, 3-space indent for wrapped lines.
- Font size 12.5, line height 16, gap 7 between items.
- Wrap text to about 56 characters per line so it never crosses the bone line.
- Format of each item: `Author Year [n]: short claim with the key figure`.
- 5 to 6 items per bone, roughly 1 to 2 lines each, one claim per item.
- [n] is the reference number from the proposal's reference list (IEEE order of first appearance). Never invent or renumber.
- Mark unverified or incomplete sources with `(?)` right after the [n]. Do not remove a flag unless the source file confirms the citation.
- Regulations are grouped in one item as `Regulasi [16][21][22]: ...` and do not cite pasal numbers unless the sources agree.

## Head (problem box)
- White box, black border stroke 3, width 620.
- Top band: black fill, white bold 17 px centered text containing the full research title (wrapped to about 50 chars per line).
- Under the band: the problem statement as separate numbered points ("1.", "2." ...), font 13.5, line height 17, gap 7, wrapped to about 74 chars, hanging indent.
- No "MASALAH" heading or any other label inside the head.
- Problem points are split from the user's own paragraph, one idea per point, keeping their wording (only light edits for grammar).

## Content rules
- Language of diagram content: Indonesian (matches the proposal).
- Numbers and claims must come from the user's source files (daftar_sumber_dan_klaim.md, klaim_penting_latar_belakang.md, fishbone notes). If two files disagree, use the proposal file's number and tell the user.
- No em dashes. Do not use hyphens as conjunctions. Use colons or semicolons instead.
- Items that support the solution (not causes) stay out of the bones; they belong on the solution slide.

## Canvas sizing
- Height is computed from the tallest text block above and below the spine, so nothing is clipped.
- Width = 30 + 3 x 480 + 30 + 620 + 30 (about 2150).

## Reference generator parameters
W=480, X0=30, FS=12.5, LH=16, GAP=7, LBL=46, head width 620, wrap width for items int((W-100)/(FS*0.53)), title wrap 50, problem wrap 74.
