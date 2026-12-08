// Reusable slide pieces. Each function draws onto a pptxgenjs slide; positions are
// in inches on a 13.333 x 7.5 slide.
import fs from 'node:fs';
import { C, F, S, W, H, M, SECTION } from './theme.mjs';
import { parseRuns } from './text.mjs';

const RECT = 'rect';

function box(slide, x, y, w, h, color) {
  slide.addShape(RECT, { x, y, w, h, fill: { color }, line: { color, width: 0 } });
}

// One string (with markup) -> pptxgenjs runs. Options apply to every run.
function runs(str, opts = {}) {
  return parseRuns(str).map((r) => ({
    text: r.text,
    options: { ...opts, bold: r.bold || opts.bold, subscript: r.sub || undefined },
  }));
}

// A list of paragraphs. Each paragraph is one string; bullets if asked.
function paragraphs(items, { bullet = true, size = S.body, color = C.white, face = F.body, gap = 6 } = {}) {
  const out = [];
  items.forEach((item) => {
    // pptxgenjs starts a new paragraph at every run that carries `bullet`, so only
    // the first run of a paragraph gets the paragraph options.
    const rs = runs(item, { fontFace: face, fontSize: size, color });
    Object.assign(rs[0].options, { bullet: bullet ? { indent: size * 0.9 } : false, paraSpaceAfter: gap });
    rs[rs.length - 1].options.breakLine = true;
    out.push(...rs);
  });
  return out;
}

function pngSize(path) {
  const b = fs.readFileSync(path);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

// Grey page, headline in the section colour, footer with section and page number.
export function page(pres, { section, headline, n }) {
  const slide = pres.addSlide();
  slide.background = { color: C.page };
  const col = SECTION[section].color;
  if (headline) {
    slide.addText(runs(headline, { fontFace: F.head, fontSize: S.headline, color: col }),
      { x: M, y: 0.28, w: W - 2 * M, h: 0.85, valign: 'middle', margin: 0, fit: 'none' });
  }
  slide.addText(`${SECTION[section].name.toUpperCase()}   ${n}`, {
    x: W - M - 4, y: H - 0.42, w: 4, h: 0.3, align: 'right', margin: 0,
    fontFace: F.body, fontSize: S.page, color: C.muted, charSpacing: 1,
  });
  return slide;
}

// Solid panel: small capital label, then bullets (or plain paragraphs).
export function panel(slide, { x, y, w, h, color, label, items, size = S.body, bullet = true, gap }) {
  box(slide, x, y, w, h, color);
  const pad = 0.22;
  let top = y + pad;
  if (label) {
    slide.addText(label.toUpperCase(), { x: x + pad, y: top, w: w - 2 * pad, h: 0.3, margin: 0,
      fontFace: F.body, fontSize: S.label, color: C.white, charSpacing: 1, valign: 'top' });
    top += 0.42;
  }
  slide.addText(paragraphs(items, { bullet, size, gap: gap ?? Math.round(size * 0.45) }), {
    x: x + pad, y: top, w: w - 2 * pad, h: y + h - top - pad * 0.6, margin: 0, valign: 'top',
  });
}

// Figure on white with a caption bar underneath, image fitted without stretching.
export function figure(slide, { x, y, w, h, path, num, caption, color, barH = 0.62 }) {
  box(slide, x, y, w, h, C.white);
  const img = pngSize(path);
  const pad = 0.12, bw = w - 2 * pad, bh = h - barH - 2 * pad;
  const scale = Math.min(bw / img.w, bh / img.h);
  const iw = img.w * scale, ih = img.h * scale;
  slide.addImage({ path, x: x + pad + (bw - iw) / 2, y: y + pad + (bh - ih) / 2, w: iw, h: ih });
  box(slide, x, y + h - barH, w, barH, color);
  slide.addText([
    { text: `Gambar ${num}`, options: { bold: true, breakLine: true } },
    { text: caption },
  ], { x: x + 0.1, y: y + h - barH, w: w - 0.2, h: barH, align: 'center', valign: 'middle',
    margin: 0, fontFace: F.body, fontSize: S.caption, color: C.white });
}

// Large figure, short label under it. Text sits on the grey page.
export function bigNumber(slide, { x, y, w, value, label, color, size = S.number }) {
  slide.addText(value, { x, y, w, h: size / 72 * 1.15, margin: 0, valign: 'bottom',
    fontFace: F.head, fontSize: size, color });
  slide.addText(runs(label, { fontFace: F.body, fontSize: S.numberLabel, color: C.ink }),
    { x, y: y + size / 72 * 1.2, w, h: 0.75, margin: 0, valign: 'top' });
}

// Plain text on the grey page (caveats, sources, short leads).
export function note(slide, { x, y, w, h, text, size = S.caption, color = C.muted, italic = true, align = 'left' }) {
  slide.addText(runs(text, { fontFace: F.body, fontSize: size, color, italic }),
    { x, y, w, h, margin: 0, valign: 'top', align });
}

// Short table: header row in the section colour, pale alternate rows.
export function table(slide, { x, y, w, colW, rows, color, size = S.table, rowH = 0.36 }) {
  const body = rows.map((r, i) => r.map((cell) => ({
    text: runs(cell, { fontFace: F.body, fontSize: size, color: i === 0 ? C.white : C.ink, bold: i === 0 }),
    options: { fill: { color: i === 0 ? color : (i % 2 ? 'FFFFFF' : 'EEF0F0') }, valign: 'middle',
      margin: [2, 6, 2, 6] },
  })));
  slide.addTable(body, { x, y, w, colW, rowH, border: { type: 'solid', pt: 0.5, color: 'C9CCCC' } });
}

// Empty Gantt grid: stage names down the left, months and weeks across.
export function gantt(slide, { x, y, w, stages, months, weeks, color, size = S.small - 1, rowH = 0.42 }) {
  const nameW = 4.3, cellW = (w - nameW) / (months * weeks);
  box(slide, x, y, w, rowH * 2 + rowH * stages.length, C.white);
  box(slide, x, y, w, rowH * 2, color);
  slide.addText('Tahap', { x: x + 0.1, y, w: nameW - 0.1, h: rowH * 2, margin: 0, valign: 'middle',
    fontFace: F.body, fontSize: size, bold: true, color: C.white });
  for (let mth = 0; mth < months; mth++) {
    slide.addText(`Bulan ${mth + 1}`, { x: x + nameW + mth * weeks * cellW, y, w: weeks * cellW, h: rowH,
      align: 'center', valign: 'middle', margin: 0, fontFace: F.body, fontSize: size - 2, bold: true, color: C.white });
    for (let wk = 0; wk < weeks; wk++) {
      slide.addText(String(wk + 1), { x: x + nameW + (mth * weeks + wk) * cellW, y: y + rowH, w: cellW, h: rowH,
        align: 'center', valign: 'middle', margin: 0, fontFace: F.body, fontSize: size - 3, color: C.white });
    }
  }
  stages.forEach((s, i) => {
    const ry = y + rowH * (2 + i);
    slide.addText(`${i + 1}. ${s}`, { x: x + 0.1, y: ry, w: nameW - 0.1, h: rowH, margin: 0, valign: 'middle',
      fontFace: F.body, fontSize: size, color: C.ink });
    slide.addShape('line', { x, y: ry, w, h: 0, line: { color: 'C9CCCC', width: 0.75 } });
  });
  for (let c = 0; c <= months * weeks; c++) {
    const cx = x + nameW + c * cellW;
    slide.addShape('line', { x: cx, y: y + rowH * 2, w: 0, h: rowH * stages.length,
      line: { color: c % weeks === 0 ? '9AA0A0' : 'DADDDD', width: c % weeks === 0 ? 1 : 0.5 } });
  }
}

// Cover: dark page, stripes on the right, three coloured title lines.
export function cover(pres, d) {
  const slide = pres.addSlide();
  slide.background = { color: C.dark };
  const bw = 0.4167;
  C.coverBars.forEach((c, i) => box(slide, W - bw * (C.coverBars.length - i), 0, bw, H, c));
  const tc = [C.titleGreen, C.titleBlue, C.titleWhite];
  const title = d.titleLines.flatMap((line, i) => [{ text: line, options: {
    color: tc[i], fontFace: F.body, fontSize: S.coverTitle, breakLine: true, charSpacing: 1 } }]);
  slide.addText(title, { x: 0.3, y: 0.3, w: 10.6, h: 3.9, margin: 0, valign: 'top', paraSpaceAfter: 0, lineSpacingMultiple: 0.95 });
  slide.addText(d.event, { x: 0.3, y: 4.25, w: 10, h: 0.45, margin: 0, fontFace: F.body, fontSize: 22, color: C.white, charSpacing: 1 });
  slide.addText(d.lines.map((l, i) => ({ text: l, options: { breakLine: true, paraSpaceAfter: i === 0 ? 8 : 0 } })), {
    x: 0.3, y: 4.85, w: 10, h: 1.5, margin: 0, valign: 'top', fontFace: F.body, fontSize: 16, color: C.white, charSpacing: 1 });
  slide.addText(d.footer, { x: 0.3, y: 6.75, w: 8, h: 0.35, margin: 0, fontFace: F.body, fontSize: 13, color: C.white, charSpacing: 1 });
  return slide;
}

// Section opener: coloured panel with the section title and its contents, lede on the right.
export function opener(pres, { section, title, items, lede, n }) {
  const slide = pres.addSlide();
  slide.background = { color: C.page };
  const col = SECTION[section].color;
  box(slide, 0.52, 1.6, 6.2, 4.3, col);
  slide.addText(title, { x: 0.8, y: 1.85, w: 5.8, h: 1.55, margin: 0, valign: 'bottom',
    fontFace: F.head, fontSize: title.length > 12 ? 40 : S.openerTitle, color: C.white, lineSpacingMultiple: 0.9 });
  slide.addText('DAFTAR ISI', { x: 0.8, y: 3.47, w: 5, h: 0.3, margin: 0, fontFace: F.head, fontSize: 13, color: C.white });
  slide.addText(paragraphs(items, { size: 20, gap: 2 }), { x: 0.85, y: 3.85, w: 5.7, h: 1.9, margin: 0, valign: 'top' });
  if (lede) {
    slide.addText(runs(lede, { fontFace: F.body, fontSize: 24, color: C.ink }),
      { x: 7.4, y: 2.4, w: 5.3, h: 2.7, margin: 0, valign: 'middle' });
  }
  slide.addText(`${n}`, { x: W - M - 1, y: H - 0.42, w: 1, h: 0.3, align: 'right', margin: 0,
    fontFace: F.body, fontSize: S.page, color: C.muted });
  return slide;
}

// Reference list: band at the top like the earlier deck, two columns below.
export function refs(pres, { list, n }) {
  const slide = pres.addSlide();
  slide.background = { color: C.page };
  box(slide, 0, 0, W, 0.75, C.teal);
  ['3E6466', '5F795E', '8EAB97'].forEach((c, i) => box(slide, W - 1.35 + i * 0.45, 0, 0.45, 0.75, c));
  slide.addText('DAFTAR PUSTAKA', { x: M, y: 0, w: 8, h: 0.75, margin: 0, valign: 'middle',
    fontFace: F.head, fontSize: 22, color: C.white });
  const fmt = ([num, t]) => {
    const q = t.match(/^(.*?)(".*?")(.*)$/);
    const parts = q ? [[`[${num}] ${q[1]}`, false], [q[2], true], [q[3], false]] : [[`[${num}] ${t}`, false]];
    return parts.map(([text, bold], i) => ({ text, options: { bold, breakLine: i === parts.length - 1,
      fontFace: F.body, fontSize: S.refs, color: C.ink, paraSpaceAfter: 4 } }));
  };
  const half = Math.ceil(list.length / 2);
  const colW = (W - 2 * M - 0.4) / 2;
  [list.slice(0, half), list.slice(half)].forEach((part, i) => {
    slide.addText(part.flatMap(fmt), { x: M + i * (colW + 0.4), y: 0.95, w: colW, h: H - 1.45, margin: 0, valign: 'top' });
  });
  slide.addText(`${n}`, { x: W - M - 1, y: H - 0.42, w: 1, h: 0.3, align: 'right', margin: 0,
    fontFace: F.body, fontSize: S.page, color: C.muted });
  return slide;
}

// Closing: dark page, stripes on the left, word on the right.
export function closing(pres, { word }) {
  const slide = pres.addSlide();
  slide.background = { color: C.dark };
  const bw = 0.4167;
  C.closingBars.forEach((c, i) => box(slide, i * bw, 0, bw, H, c));
  slide.addText(word, { x: 5, y: 3.15, w: W - 5 - 0.15, h: 1, margin: 0, align: 'right', valign: 'middle',
    fontFace: F.body, fontSize: 48, color: C.white, charSpacing: 2 });
  return slide;
}
