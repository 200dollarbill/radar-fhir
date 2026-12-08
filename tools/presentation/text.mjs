// Slide text markup: **bold**, _{subscript}. Everything else is plain text.

export function parseRuns(s) {
  const out = [];
  const re = /\*\*(.+?)\*\*|_\{(.+?)\}/g;
  let last = 0, m;
  const push = (text, bold, sub) => { if (text) out.push({ text, bold, sub }); };
  while ((m = re.exec(s))) {
    push(s.slice(last, m.index), false, false);
    if (m[1] !== undefined) push(m[1], true, false); else push(m[2], false, true);
    last = re.lastIndex;
  }
  push(s.slice(last), false, false);
  return out;
}

const plain = (s) => parseRuns(String(s)).map((r) => r.text).join('');

// All visible text of one slide (and its notes if asked), markup removed.
export function slideText(slide, { notes = false } = {}) {
  const parts = [];
  const walk = (v, key) => {
    if (key === 'notes' && !notes) return;
    if (key === 'path' || key === 'kind' || key === 'section' || key === 'type' || key === 'color') return;
    if (typeof v === 'string') parts.push(plain(v));
    else if (Array.isArray(v)) v.forEach((x) => walk(x));
    else if (v && typeof v === 'object') for (const [k, x] of Object.entries(v)) walk(x, k);
  };
  walk(slide);
  return parts.join('\n');
}
