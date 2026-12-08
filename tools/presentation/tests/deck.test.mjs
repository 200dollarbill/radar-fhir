import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';
import JSZip from 'jszip';
import { slides, references } from '../content.mjs';
import { TEXT_PAIRS, contrast } from '../theme.mjs';
import { slideText, parseRuns } from '../text.mjs';
import { buildDeck, onePPrPerParagraph } from '../build.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '../../..');
const proposal = fs.readFileSync(path.join(root, 'docs/proposal/proposal.md'), 'utf8');
const proposalRefs = proposal.slice(proposal.indexOf('## DAFTAR PUSTAKA'));

test('deck has 17 slides, each with speaker notes', () => {
  assert.equal(slides.length, 17);
  slides.forEach((s, i) => assert.ok(s.notes && s.notes.length > 40, `slide ${i + 1} notes`));
});

test('banned framing is absent', () => {
  const banned = [/monitoring/i, /pemantauan/i, /prediksi/i, /skor risiko/i,
    /\bpertama ke\b/i, /standar SATUSEHAT untuk/i, /\b[Rr]adar\b/];
  slides.forEach((s, i) => {
    const t = slideText(s, { notes: true });
    for (const b of banned) assert.ok(!b.test(t), `slide ${i + 1}: ${b}`);
  });
});

test('no hyphen or dash used as punctuation in slide text', () => {
  slides.forEach((s, i) => {
    const t = slideText(s, { notes: true });
    assert.ok(!/ [-–—] |—|–/.test(t), `slide ${i + 1} has a dash`);
  });
});

test('every number on a slide appears in proposal.md', () => {
  slides.forEach((s, i) => {
    if (s.kind === 'cover') return; // student number and supervisor names
    const t = slideText(s, { notes: true }).replace(/\[\d+\]/g, '');
    for (const n of t.match(/\d+(?:[.,]\d+)*/g) || []) {
      assert.ok(proposal.includes(n), `slide ${i + 1}: number ${n} not in proposal`);
    }
  });
});

test('every cited reference is listed on the reference slide and in the proposal', () => {
  const cited = new Set();
  slides.forEach((s) => (slideText(s).match(/\[(\d+)\]/g) || []).forEach((m) => cited.add(+m.slice(1, -1))));
  for (const n of cited) {
    assert.ok(references[n], `[${n}] missing from references`);
    assert.ok(proposalRefs.includes(`[${n}] `), `[${n}] not in proposal list`);
    const head = references[n].slice(0, 25);
    assert.ok(proposalRefs.includes(head), `[${n}] text differs from proposal`);
  }
  for (const n of Object.keys(references)) assert.ok(cited.has(+n), `[${n}] listed but not cited`);
});

test('every text and background pair passes contrast', () => {
  for (const [fg, bg, min] of TEXT_PAIRS) {
    assert.ok(contrast(fg, bg) >= min, `${fg} on ${bg}: ${contrast(fg, bg).toFixed(2)} < ${min}`);
  }
});

test('markup parser handles bold and subscript', () => {
  assert.deepEqual(parseRuns('a **b** K_{x}'), [
    { text: 'a ', bold: false, sub: false }, { text: 'b', bold: true, sub: false },
    { text: ' K', bold: false, sub: false }, { text: 'x', bold: false, sub: true },
  ]);
});

test('built PPTX has 17 slides, 17 notes, owner as author, no AI attribution', async () => {
  const out = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'deck-')), 'd.pptx');
  await buildDeck(out);
  const zip = await JSZip.loadAsync(fs.readFileSync(out));
  const names = Object.keys(zip.files);
  assert.equal(names.filter((n) => /^ppt\/slides\/slide\d+\.xml$/.test(n)).length, 17);
  assert.equal(names.filter((n) => /^ppt\/notesSlides\/notesSlide\d+\.xml$/.test(n)).length, 17);
  const core = await zip.file('docProps/core.xml').async('string');
  assert.match(core, /Daffa Atharuna Rijadi/);
  for (const n of names.filter((x) => x.endsWith('.xml'))) {
    const x = await zip.file(n).async('string');
    assert.ok(!/generated with|co-authored-by/i.test(x), `${n} has AI attribution`);
  }
});

test('each paragraph keeps exactly one pPr, at its start', () => {
  const xml = '<a:p><a:pPr marL="1"><a:buChar char="x"/></a:pPr><a:r>a</a:r><a:pPr indent="0"><a:buNone/></a:pPr><a:r>b</a:r></a:p><a:p><a:pPr algn="l"/><a:r>c</a:r><a:pPr/></a:p>';
  assert.equal(onePPrPerParagraph(xml),
    '<a:p><a:pPr marL="1"><a:buChar char="x"/></a:pPr><a:r>a</a:r><a:r>b</a:r></a:p><a:p><a:pPr algn="l"/><a:r>c</a:r></a:p>');
});

test('built slides have no pPr after a run inside the same paragraph', async () => {
  const out = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'deck-')), 'd.pptx');
  await buildDeck(out);
  const zip = await JSZip.loadAsync(fs.readFileSync(out));
  for (const n of Object.keys(zip.files).filter((x) => /^ppt\/slides\/slide\d+\.xml$/.test(x))) {
    const x = await zip.file(n).async('string');
    for (const p of x.match(/<a:p>.*?<\/a:p>/gs) || []) {
      assert.ok(!/<\/a:r>.*<a:pPr/s.test(p), `${n}: pPr after a run`);
    }
  }
});
