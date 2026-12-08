// Builds the sidang deck: content.mjs -> PPTX, then LibreOffice -> PDF.
// Usage: node tools/presentation/build.mjs [out.pptx]
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import PptxGenJS from 'pptxgenjs';
import JSZip from 'jszip';
import { slides, references, meta } from './content.mjs';
import { SECTION } from './theme.mjs';
import * as K from './components.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '../..');
const fig = (name) => path.join(root, 'docs/proposal/figures', name);

function drawBlock(slide, b, color) {
  switch (b.type) {
    case 'panel': return K.panel(slide, { color: b.color ?? color, ...b });
    case 'figure': return K.figure(slide, { color, ...b, path: fig(b.path) });
    case 'number': return K.bigNumber(slide, { color, ...b });
    case 'note': return K.note(slide, b);
    case 'table': return K.table(slide, { color, ...b });
    case 'gantt': return K.gantt(slide, { color, ...b });
    default: throw new Error(`unknown block type ${b.type}`);
  }
}

// pptxgenjs writes one <a:pPr> per run, so a paragraph with mixed bold and plain runs
// gets several, placed between runs. That is invalid OOXML, and LibreOffice applies the
// last one (which drops the bullet). Keep only the first, which must lead the paragraph.
export function onePPrPerParagraph(xml) {
  const pPr = /<a:pPr\b[^>]*\/>|<a:pPr\b[^>]*>.*?<\/a:pPr>/gs;
  return xml.replace(/<a:p>(.*?)<\/a:p>/gs, (whole, inner) => {
    let seen = false;
    return `<a:p>${inner.replace(pPr, (m) => (seen ? '' : ((seen = true), m)))}</a:p>`;
  });
}

export async function buildDeck(outPptx) {
  const pres = new PptxGenJS();
  pres.layout = 'LAYOUT_WIDE';
  Object.assign(pres, { author: meta.author, company: meta.company, title: meta.title, subject: meta.subject });
  slides.forEach((s, i) => {
    const n = i + 1;
    let slide;
    if (s.kind === 'cover') slide = K.cover(pres, s);
    else if (s.kind === 'opener') slide = K.opener(pres, { ...s, n });
    else if (s.kind === 'refs') slide = K.refs(pres, { list: Object.entries(references), n });
    else if (s.kind === 'closing') slide = K.closing(pres, s);
    else {
      slide = K.page(pres, { section: s.section, headline: s.headline, n });
      s.blocks.forEach((b) => drawBlock(slide, b, SECTION[s.section].color));
    }
    slide.addNotes(s.notes);
  });
  const zip = await JSZip.loadAsync(await pres.write({ outputType: 'nodebuffer' }));
  for (const name of Object.keys(zip.files).filter((n) => /^ppt\/slides\/slide\d+\.xml$/.test(n))) {
    zip.file(name, onePPrPerParagraph(await zip.file(name).async('string')));
  }
  fs.writeFileSync(outPptx, await zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' }));
  return outPptx;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const out = path.resolve(process.argv[2] ?? path.join(root, 'docs/presentation/sidang/sidang_proposal_prata.pptx'));
  await buildDeck(out);
  execFileSync('soffice', ['--headless', '--convert-to', 'pdf', '--outdir', path.dirname(out), out], { stdio: 'inherit' });
  console.log(`wrote ${out} and ${out.replace(/\.pptx$/, '.pdf')}`);
}
