// Colours, fonts and sizes for the sidang deck. Colours were measured from the
// owner's earlier Canva slides (docs/presentation/Daffa - PraTA Presentation/).

export const C = {
  dark: '3B3B3B',        // cover and closing background
  page: 'D4D4D4',        // content slide background
  white: 'FFFFFF',
  ink: '262626',         // text on the grey page
  muted: '4A4A4A',       // captions and page numbers on the grey page
  navy: '19334E',        // Pendahuluan
  teal: '315456',        // Tinjauan Pustaka
  green: '506B4F',       // Metode (darkened from 637D62 so white text passes 4.5:1)
  titleGreen: '84A888',  // cover title, line 1
  titleBlue: 'A9D6E5',   // cover title, line 2
  titleWhite: 'EEF4F5',  // cover title, line 3
  paleBlue: 'BFE0E8',    // small text on navy panels that should stand back
  coverBars: ['464B45', '556654', '61795F', 'A3CBD5'],
  closingBars: ['BEDADE', '8EAB97', '5F795E', '546754', '454C45'],
};

export const SECTION = {
  pendahuluan: { color: C.navy, name: 'Pendahuluan' },
  tinjauan: { color: C.teal, name: 'Tinjauan Pustaka' },
  metode: { color: C.green, name: 'Metode Penelitian' },
  penutup: { color: C.navy, name: 'Penutup' },
};

export const F = { body: 'Lato', head: 'Lato Black' };

// Projected sizes from design_note.md (16:9 column).
export const S = {
  coverTitle: 40, openerTitle: 54, headline: 30, label: 14, body: 18, small: 16,
  table: 15, caption: 12, number: 54, numberLabel: 15, refs: 10, page: 11,
};

export const W = 13.333, H = 7.5, M = 0.45;

// Every text and background pair the deck uses, with the ratio it must reach.
export const TEXT_PAIRS = [
  [C.white, C.dark, 4.5], [C.titleGreen, C.dark, 3], [C.titleBlue, C.dark, 3],
  [C.titleWhite, C.dark, 3], [C.white, C.navy, 4.5], [C.white, C.teal, 4.5],
  [C.white, C.green, 4.5], [C.paleBlue, C.navy, 4.5], [C.ink, C.page, 4.5],
  [C.muted, C.page, 4.5], [C.navy, C.page, 3], [C.teal, C.page, 3],
  [C.green, C.page, 3], [C.ink, C.white, 4.5], [C.navy, C.white, 4.5],
];

function lum(hex) {
  const v = [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
}

export function contrast(a, b) {
  const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p);
  return (x + 0.05) / (y + 0.05);
}
