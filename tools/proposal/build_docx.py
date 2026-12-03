"""Build the proposal docx from the owner's ITS template and proposal.md.

Usage: python3 tools/proposal/build_docx.py TEMPLATE.docx proposal.md OUT.docx

Keeps covers, styles, footers and TOC fields of the template; replaces titles, abstracts,
Bab I to IV and the reference list. The template file is only read.
"""
from __future__ import annotations

import copy
import pathlib
import re
import sys
import zipfile

from lxml import etree
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from md_blocks import parse  # noqa: E402

WNS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = "{%s}" % WNS
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
W14 = "{http://schemas.microsoft.com/office/word/2010/wordml}"
MNS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
M = "{%s}" % MNS
REL_IMAGE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
OLD_TITLES = ("Pengembangan Profil Fast Healthcare", "Development of a Fast Healthcare")
MAX_W, MAX_H = 5760000, 6480000          # 16 cm (the text width) by 18 cm in EMU
SETTINGS_AFTER = ("hdrShapeDefaults", "footnotePr", "endnotePr", "compat", "docVars",
                  "rsids", "mathPr", "attachedSchema", "themeFontLang", "clrSchemeMapping",
                  "doNotIncludeSubdocsInStats", "doNotAutoCompressPictures", "forceUpgrade",
                  "captions", "readModeInkLockDown", "smartTagType", "schemaLibrary",
                  "shapeDefaults", "doNotEmbedSmartTags", "decimalSymbol", "listSeparator")
LISTING_STYLE = (
    f'<w:style xmlns:w="{WNS}" w:type="paragraph" w:customStyle="1" w:styleId="Listing">'
    '<w:name w:val="Listing"/><w:basedOn w:val="Normal"/><w:pPr>'
    '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
    '<w:ind w:firstLine="0"/><w:jc w:val="left"/></w:pPr><w:rPr>'
    '<w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/>'
    '<w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr></w:style>')


PPR_ORDER = ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl",
             "numPr", "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens",
             "kinsoku", "wordWrap", "overflowPunct", "topLinePunct", "autoSpaceDE",
             "autoSpaceDN", "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind",
             "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc", "textDirection",
             "textAlignment", "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr",
             "sectPr", "pPrChange"]
RPR_ORDER = ["rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike",
             "dstrike", "outline", "shadow", "emboss", "imprint", "noProof", "snapToGrid",
             "vanish", "webHidden", "color", "spacing", "w", "kern", "position", "sz", "szCs",
             "highlight", "u", "effect", "bdr", "shd", "fitText", "vertAlign", "rtl", "cs",
             "em", "lang", "eastAsianLayout", "specVanish", "oMath"]


# ---- equations: a rumus line such as "K_sampel = (N_tersimpan / N_terkirim) * 100%   (3.1)"
# becomes a Word equation (OMML); the number goes to the right of it.
NUMBER_AT_END = re.compile(r"\s+(\(\d+\.\d+\))\s*$")
SUBSCRIPT = re.compile(r"(?<![A-Za-z0-9_])([A-Za-z])_([A-Za-z]+(?:,[A-Za-z]+)?)(?![A-Za-z0-9_])")
MATH_TOKEN = re.compile(r"\s*(?:([A-Za-z])_([A-Za-z]+(?:,[A-Za-z]+)?)|(dikurangi)|(\d+%?)|([A-Za-z]+)|(.))")


def subscripted(t):
    """Split running text into (text, is_subscript) pieces for symbols like N_terkirim."""
    out, pos = [], 0
    for m in SUBSCRIPT.finditer(t):
        if m.start() > pos or not out:
            out.append((t[pos:m.start()] + m.group(1), False))
        else:
            out.append((m.group(1), False))
        out.append((m.group(2), True))
        pos = m.end()
    if pos < len(t) or not out:
        out.append((t[pos:], False))
    if len(out) > 1 or SUBSCRIPT.search(t):
        merged = []
        for piece in out:
            if merged and not piece[1] and not merged[-1][1]:
                merged[-1] = (merged[-1][0] + piece[0], False)
            else:
                merged.append(piece)
        return merged
    return [(t, False)]


def _m(tag, children=(), val=None):
    e = etree.Element(M + tag)
    if val is not None:
        e.set(M + "val", val)
    for c in children:
        e.append(c)
    return e


def _mr(t, plain=False):
    r = _m("r")
    if plain:
        r.append(_m("rPr", [_m("sty", val="p")]))
    mt = _m("t")
    mt.text = t
    mt.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    r.append(mt)
    return r


def _sub_runs(label):
    """Subscript text: words upright, single letters italic, as in "RADAR,i"."""
    out = []
    for i, part in enumerate(label.split(",")):
        if i:
            out.append(_mr(",", plain=True))
        out.append(_mr(part, plain=len(part) > 1))
    return out


def _tokens(src):
    out = []
    for m in MATH_TOKEN.finditer(src):
        if m.group(1):
            out.append(("sub", m.group(1), m.group(2)))
        elif m.group(3):
            out.append(("op", "\u2212"))
        elif m.group(4):
            out.append(("num", m.group(4)))
        elif m.group(5):
            out.append(("var", m.group(5)))
        elif m.group(6).strip():
            out.append(("op", m.group(6)))
    return out


def _atoms(tokens):
    out = []
    for t in tokens:
        if t[0] == "sub":
            out.append(_m("sSub", [_m("e", [_mr(t[1])]), _m("sub", _sub_runs(t[2]))]))
        elif t[0] == "var":
            out.append(_mr(t[1], plain=len(t[1]) > 1))
        else:
            out.append(_mr(t[1], plain=True))
    return out


def _split_top(tokens, sep):
    depth, cur, parts = 0, [], []
    for t in tokens:
        if t == ("op", "("):
            depth += 1
        elif t == ("op", ")"):
            depth -= 1
        if depth == 0 and t == ("op", sep):
            parts.append(cur)
            cur = []
        else:
            cur.append(t)
    parts.append(cur)
    return parts


def _expr(tokens):
    """Tokens to OMML children: (a / b) becomes a fraction, | x | an absolute value."""
    out, i = [], 0
    while i < len(tokens):
        t = tokens[i]
        if t == ("op", "("):
            depth, j = 1, i + 1
            while depth:
                depth += (tokens[j] == ("op", "(")) - (tokens[j] == ("op", ")"))
                j += 1
            inner = tokens[i + 1:j - 1]
            parts = _split_top(inner, "/")
            if len(parts) == 2:
                out.append(_m("f", [_m("num", _expr(parts[0])), _m("den", _expr(parts[1]))]))
            else:
                out += [_mr("(", True)] + _expr(inner) + [_mr(")", True)]
            i = j
        elif t == ("op", "|"):
            j = next(k for k in range(i + 1, len(tokens)) if tokens[k] == ("op", "|"))
            dpr = _m("dPr", [_m("begChr", val="|"), _m("endChr", val="|")])
            out.append(_m("d", [dpr, _m("e", _expr(tokens[i + 1:j]))]))
            i = j + 1
        else:
            out += _atoms([t])
            i += 1
    return out


def equation(line):
    """One rumus line to (m:oMath, number text or None)."""
    num = None
    m = NUMBER_AT_END.search(line)
    if m:
        num, line = m.group(1), line[:m.start()]
    return _m("oMath", _expr(_tokens(line))), num


def order(e, names):
    rank = {n: i for i, n in enumerate(names)}
    kids = sorted(list(e), key=lambda c: rank.get(etree.QName(c).localname, len(names)))
    for c in kids:
        e.remove(c)
    for c in kids:
        e.append(c)
    return e


def el(tag, attrs=None, children=()):
    e = etree.Element(W + tag)
    for k, v in (attrs or {}).items():
        e.set(W + k, str(v))
    for c in children:
        e.append(c)
    return e


def text(p):
    return "".join(t.text or "" for t in p.iter(W + "t"))


def run(t, bold=False, italic=False, rpr=None, unbold=False):
    """A text run. rpr (template formatting) is kept as is unless bold or unbold is asked."""
    r = el("r")
    rp = copy.deepcopy(rpr) if rpr is not None else el("rPr")
    if bold or unbold:
        for tag in ("b", "bCs"):
            for x in rp.findall(W + tag):
                rp.remove(x)
        val = "1" if bold else "0"
        rp.append(el("b", {"val": val}))
        rp.append(el("bCs", {"val": val}))
    if italic:
        rp.append(el("i", {"val": "1"}))
    if len(rp):
        r.append(order(rp, RPR_ORDER))
    tt = el("t")
    tt.text = t
    tt.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    r.append(tt)
    return r


def para(runs_, style=None, center=False, no_indent=False, page_break=False, keep_next=False,
         extra_ppr=()):
    ppr = el("pPr")
    if style:
        ppr.append(el("pStyle", {"val": style}))
    if keep_next:
        ppr.append(el("keepNext", {"val": "1"}))
    if page_break:
        ppr.append(el("pageBreakBefore", {"val": "1"}))
    for x in extra_ppr:
        ppr.append(x)
    if no_indent or center:
        ppr.append(el("ind", {"left": 0, "firstLine": 0}))
    if center:
        ppr.append(el("jc", {"val": "center"}))
    seen, keep = set(), []
    for c in ppr:                       # first occurrence of a tag wins
        n = etree.QName(c).localname
        if n not in seen:
            seen.add(n)
            keep.append(c)
    for c in list(ppr):
        if c not in keep:
            ppr.remove(c)
    p = el("p", children=[order(ppr, PPR_ORDER)])
    for r in runs_:
        p.append(r)
    return p


def caption(t, style, page_break=False):
    m = re.match(r"((?:Gambar|Tabel|Listing) [\d.]+)(.*)", t)
    head, rest = (m.group(1), m.group(2)) if m else (t, "")
    return para([run(head, bold=True), run(rest, unbold=True)], style=style, center=True,
                keep_next=style == "Heading6", page_break=page_break)


class Builder:
    def __init__(self, zin: zipfile.ZipFile):
        self.parts = {n: zin.read(n) for n in zin.namelist()}
        self.doc = etree.fromstring(self.parts["word/document.xml"])
        self.body = self.doc.find(W + "body")
        self.rels = etree.fromstring(self.parts["word/_rels/document.xml.rels"])
        nums = [int(m) for r in self.rels for m in re.findall(r"\d+", r.get("Id"))]
        self.next_rid = max(nums) + 1
        ids = [int(x) for x in self.doc.xpath(
            "//wp:docPr/@id",
            namespaces={"wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"})]
        self.next_docpr = max(ids) + 1
        self.n_media = 0

    # ---------- front matter ----------
    def set_text(self, p, runs_):
        first = p.find(W + "r")
        rpr = first.find(W + "rPr") if first is not None else None
        for child in list(p):
            if child.tag != W + "pPr":
                p.remove(child)
        for t, b in runs_:
            p.append(run(t, bold=b, rpr=rpr))

    def front(self, d):
        for p in list(self.body.iter(W + "p")):
            t = text(p)
            if t.startswith(OLD_TITLES[0]):
                self.set_text(p, [(d.title_id, False)])
            elif t.startswith(OLD_TITLES[1]):
                self.set_text(p, [(d.title_en, False)])
            elif t.startswith("Penelitian ini mengembangkan"):
                self.abstract(p, d.abstrak)
            elif t.startswith("This research develops"):
                self.abstract(p, d.abstract)
            elif t.startswith("Kata kunci:"):
                self.set_text(p, [("Kata kunci:", True), (d.kata_kunci[len("Kata kunci:"):], False)])
            elif t.startswith("Keywords:"):
                self.set_text(p, [("Keywords:", True), (d.keywords[len("Keywords:"):], False)])

    def abstract(self, p, paras):
        self.set_text(p, [(paras[0], False)])
        prev = p
        for extra in paras[1:]:
            q = copy.deepcopy(p)
            self.set_text(q, [(extra, False)])
            prev.addnext(q)
            prev = q

    # ---------- body ----------
    def top_heading(self, pred):
        for c in self.body:
            s = c.find(f"{W}pPr/{W}pStyle")
            if c.tag == W + "p" and s is not None and s.get(W + "val") == "Heading1" and pred(text(c)):
                return c
        raise ValueError("heading not found")

    def image(self, path):
        self.n_media += 1
        ext = path.suffix.lower().lstrip(".")
        name = f"media/proposal_fig{self.n_media}.{ext}"
        self.parts["word/" + name] = path.read_bytes()
        rid = f"rId{self.next_rid}"
        self.next_rid += 1
        rel = etree.SubElement(self.rels, "{http://schemas.openxmlformats.org/package/2006/relationships}Relationship")
        rel.set("Id", rid)
        rel.set("Type", REL_IMAGE)
        rel.set("Target", name)
        with Image.open(path) as im:
            iw, ih = im.size
        cx = MAX_W
        cy = int(cx * ih / iw)
        if cy > MAX_H:
            cy, cx = MAX_H, int(MAX_H * iw / ih)
        did = self.next_docpr
        self.next_docpr += 1
        xml = f'''<w:r xmlns:w="{WNS}"><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"
 xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">
<wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{did}" name="Gambar {did}"/>
<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>
<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
<pic:nvPicPr><pic:cNvPr id="{did}" name="{path.name}"/><pic:cNvPicPr/></pic:nvPicPr>
<pic:blipFill><a:blip xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>
</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>'''
        return etree.fromstring(xml)

    def table(self, rows):
        border = lambda tag: el(tag, {"val": "single", "sz": 4, "space": 0, "color": "000000"})
        tblpr = el("tblPr", children=[
            el("tblW", {"w": 5000, "type": "pct"}), el("jc", {"val": "center"}),
            el("tblBorders", children=[border(t) for t in
                                       ("top", "left", "bottom", "right", "insideH", "insideV")]),
            el("tblLayout", {"type": "autofit"}),
            el("tblCellMar", children=[el("left", {"w": 80, "type": "dxa"}),
                                       el("right", {"w": 80, "type": "dxa"})])])
        ncol = max(len(r) for r in rows)
        grid = el("tblGrid", children=[el("gridCol", {"w": 9000 // ncol}) for _ in range(ncol)])
        tbl = el("tbl", children=[tblpr, grid])
        for i, r in enumerate(rows):
            trpr = el("trPr", children=[el("tblHeader")]) if i == 0 else el("trPr", children=[el("cantSplit")])
            tr = el("tr", children=[trpr])
            for c in r + [""] * (ncol - len(r)):
                rp = el("rPr", children=[el("sz", {"val": 20}), el("szCs", {"val": 20})])
                p = para([run(c, bold=i == 0, rpr=rp)], no_indent=True, keep_next=i == 0,
                         extra_ppr=[el("spacing", {"before": 0, "after": 0, "line": 240, "lineRule": "auto"}),
                                    el("jc", {"val": "left"})])
                tr.append(el("tc", children=[el("tcPr", children=[el("tcW", {"w": 0, "type": "auto"})]), p]))
            tbl.append(tr)
        return tbl

    def gantt(self, activities):
        """Empty schedule table: No., Kegiatan and 16 week columns (4 months of 4 weeks).

        Fixed layout, 9071 twips = the text width of the template body section.
        Week cells stay empty and unshaded: the owner shades them by hand in Word.
        """
        no_w, week_w = 450, 390
        act_w = 9071 - no_w - 16 * week_w
        border = lambda tag: el(tag, {"val": "single", "sz": 4, "space": 0, "color": "000000"})
        tblpr = el("tblPr", children=[
            el("tblW", {"w": 9071, "type": "dxa"}), el("jc", {"val": "center"}),
            el("tblBorders", children=[border(t) for t in
                                       ("top", "left", "bottom", "right", "insideH", "insideV")]),
            el("tblLayout", {"type": "fixed"}),
            el("tblCellMar", children=[el("left", {"w": 40, "type": "dxa"}),
                                       el("right", {"w": 40, "type": "dxa"})])])
        widths = [no_w, act_w] + [week_w] * 16
        tbl = el("tbl", children=[tblpr, el("tblGrid", children=[el("gridCol", {"w": w}) for w in widths])])

        def cell(t, w, bold=False, span=1, vmerge=None, left=False, keep=False):
            tcpr = el("tcPr", children=[el("tcW", {"w": w, "type": "dxa"})])
            if span > 1:
                tcpr.append(el("gridSpan", {"val": span}))
            if vmerge is not None:
                tcpr.append(el("vMerge", {"val": "restart"} if vmerge == "restart" else {}))
            tcpr.append(el("vAlign", {"val": "center"}))
            rp = el("rPr", children=[el("sz", {"val": 20}), el("szCs", {"val": 20})])
            p = para([run(t, bold=bold, rpr=rp)] if t else [], no_indent=True, keep_next=keep,
                     extra_ppr=[el("spacing", {"before": 0, "after": 0, "line": 240, "lineRule": "auto"}),
                                el("jc", {"val": "left" if left else "center"}),
                                el("rPr", children=[el("sz", {"val": 20}), el("szCs", {"val": 20})])])
            return el("tc", children=[order(tcpr, ["tcW", "gridSpan", "vMerge", "vAlign"]), p])

        def row(cells, header):
            if header:                      # header rows stay with the next row and the caption
                for p in (x for c in cells for x in c.findall(W + "p")):
                    ppr = p.find(W + "pPr")
                    ppr.append(el("keepNext", {"val": "1"}))
                    order(ppr, PPR_ORDER)
            trpr = el("trPr", children=[el("cantSplit"), el("tblHeader")] if header else [el("cantSplit")])
            return el("tr", children=[trpr] + cells)

        tbl.append(row([cell("No.", no_w, True, vmerge="restart"),
                        cell("Kegiatan", act_w, True, vmerge="restart"),
                        cell("Bulan", 16 * week_w, True, span=16)], True))
        tbl.append(row([cell("", no_w, vmerge="cont"), cell("", act_w, vmerge="cont")]
                       + [cell(m, 4 * week_w, True, span=4) for m in ("I", "II", "III", "IV")], True))
        tbl.append(row([cell("", no_w, vmerge="cont"), cell("", act_w, vmerge="cont")]
                       + [cell(str(w), week_w, True) for _ in range(4) for w in range(1, 5)], True))
        for i, a in enumerate(activities, start=1):
            tbl.append(row([cell(str(i), no_w), cell(a, act_w, left=True)]
                           + [cell("", week_w) for _ in range(16)], False))
        return tbl

    @staticmethod
    def text_run(t, bold, sub):
        r = run(t, bold=bold)
        if sub:
            rp = r.find(W + "rPr")
            if rp is None:
                rp = el("rPr")
                r.insert(0, rp)
            rp.append(el("vertAlign", {"val": "subscript"}))
            order(rp, RPR_ORDER)
        return r

    def formula(self, line):
        """Borderless table: empty cell, the equation centred, its number at the right."""
        omath, num = equation(line)
        widths = (900, 7271, 900)
        none = lambda tag: el(tag, {"val": "nil"})
        tblpr = el("tblPr", children=[
            el("tblW", {"w": 9071, "type": "dxa"}), el("jc", {"val": "center"}),
            el("tblBorders", children=[none(t) for t in
                                       ("top", "left", "bottom", "right", "insideH", "insideV")]),
            el("tblLayout", {"type": "fixed"})])
        tbl = el("tbl", children=[tblpr, el("tblGrid", children=[el("gridCol", {"w": w}) for w in widths])])
        sp = el("spacing", {"before": 60, "after": 60, "line": 240, "lineRule": "auto"})
        left = para([], no_indent=True, extra_ppr=[copy.deepcopy(sp)])
        mid = para([], no_indent=True, extra_ppr=[copy.deepcopy(sp), el("jc", {"val": "center"})])
        mid.append(etree.Element(M + "oMathPara"))
        mid[-1].append(_m("oMathParaPr", [_m("jc", val="center")]))
        mid[-1].append(omath)
        right = para([run(num)] if num else [], no_indent=True,
                     extra_ppr=[copy.deepcopy(sp), el("jc", {"val": "right"})])
        cells = [left, mid, right]
        tr = el("tr", children=[el("trPr", children=[el("cantSplit")])])
        for w, p in zip(widths, cells):
            tr.append(el("tc", children=[el("tcPr", children=[el("tcW", {"w": w, "type": "dxa"}),
                                                              el("vAlign", {"val": "center"})]), p]))
        tbl.append(tr)
        return tbl

    def blocks(self, body):
        out, first_h1 = [], True
        for b in body:
            if b.kind == "h1":
                m = re.match(r"(BAB [IVX]+) (.*)", b.text)
                p = para([], style="Heading1", no_indent=True, page_break=not first_h1)
                r = run(m.group(1))
                r.append(el("br"))
                t = el("t")
                t.text = m.group(2)
                r.append(t)
                p.append(r)
                out.append(p)
                first_h1 = False
            elif b.kind in ("h2", "h3"):
                out.append(para([run(b.text)], style="Heading2" if b.kind == "h2" else "Heading3"))
            elif b.kind == "p":
                out.append(para([self.text_run(t, bb, sub)
                                 for t, bb in b.runs for t, sub in subscripted(t)]))
            elif b.kind == "img":
                out.append(para([self.image(b.path)], center=True, keep_next=True))
                out.append(caption(b.text, "Heading5"))
            elif b.kind == "table":
                if b.text:
                    out.append(caption(b.text, "Heading6"))
                out.append(self.table(b.rows))
                out.append(para([], no_indent=True))
            elif b.kind == "gantt":
                # LibreOffice strands a keep-with-next caption above this table; the grid is a
                # full width table, so it starts on its own page in every renderer
                out.append(caption(b.text, "Heading6", page_break=True))
                out.append(self.gantt(b.lines))
                out.append(para([], no_indent=True))
            elif b.kind == "listing":
                for line in b.lines:           # the listing stays whole and with its caption
                    out.append(para([run(line)], style="Listing", keep_next=bool(b.text)))
                if b.text:
                    out.append(caption(b.text, None))
            elif b.kind == "formula":
                for line in b.lines:
                    out.append(self.formula(line))
        return out

    def replace_body(self, d):
        bab1 = self.top_heading(lambda t: t.startswith("BAB I") and "PENDAHULUAN" in t)
        pustaka = self.top_heading(lambda t: t == "DAFTAR PUSTAKA")
        lampiran = self.top_heading(lambda t: t == "LAMPIRAN")
        kids = list(self.body)
        for c in kids[kids.index(bab1):kids.index(pustaka)] + kids[kids.index(pustaka) + 1:kids.index(lampiran)]:
            self.body.remove(c)
        for p in self.blocks(d.body):
            pustaka.addprevious(p)
        prev = pustaka
        for ref in d.references:
            q = para([run(ref)], extra_ppr=[el("ind", {"left": 567, "hanging": 567}),
                                           el("jc", {"val": "left"})])
            prev.addnext(q)
            prev = q
        for h in (pustaka, lampiran):
            ppr = h.find(W + "pPr")
            ppr.append(el("pageBreakBefore", {"val": "1"}))
            order(ppr, PPR_ORDER)

    def list_of_figures(self):
        tabel = self.top_heading(lambda t: t == "DAFTAR TABEL")
        sdt = tabel.getnext()
        while sdt is not None and sdt.tag != W + "sdt":
            sdt = sdt.getnext()
        if sdt is None:
            raise ValueError("DAFTAR TABEL field not found")
        head = copy.deepcopy(tabel)
        for x in list(head.iter(W + "bookmarkStart", W + "bookmarkEnd")):
            x.getparent().remove(x)
        self.set_text(head, [("DAFTAR GAMBAR", False)])
        order(head.find(W + "pPr"), PPR_ORDER).append(el("pageBreakBefore", {"val": "1"}))
        order(head.find(W + "pPr"), PPR_ORDER)
        toc = copy.deepcopy(sdt)
        toc.find(f"{W}sdtPr/{W}id").set(W + "val", "-1017473979")
        self.reset_toc(toc, ' TOC \\h \\u \\z \\t "Heading 5,1," ')
        sdt.addnext(head)
        head.addnext(toc)

    def reset_toc(self, sdt, instr_text=None):
        """Drop cached entries (they hold the old headings); Word rebuilds on open."""
        content = sdt.find(W + "sdtContent")
        paras = content.findall(W + "p")
        first = paras[0]
        if instr_text is None:
            instr_text = "".join(t.text or "" for t in sdt.iter(W + "instrText"))
        for p in paras[1:]:
            content.remove(p)
        ppr = first.find(W + "pPr")
        for c in list(first):
            if c is not ppr:
                first.remove(c)
        instr = el("instrText")
        instr.text = instr_text
        instr.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        first.extend([el("r", children=[el("fldChar", {"fldCharType": "begin", "dirty": "true"})]),
                      el("r", children=[instr]),
                      el("r", children=[el("fldChar", {"fldCharType": "separate"})]),
                      run("Perbarui daftar ini di Word (klik kanan, Update Field)."),
                      el("r", children=[el("fldChar", {"fldCharType": "end"})])])

    def reset_all_tocs(self):
        for sdt in list(self.body.iter(W + "sdt")):
            if any("TOC" in (t.text or "") for t in sdt.iter(W + "instrText")):
                self.reset_toc(sdt)

    def renumber_docpr(self):
        wp = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
        for i, d in enumerate(self.doc.iter(wp + "docPr"), start=1):
            d.set("id", str(i))

    # ---------- other parts ----------
    def cleanup(self):
        for tag in ("commentRangeStart", "commentRangeEnd", "commentReference"):
            for x in list(self.doc.iter(W + tag)):
                parent = x.getparent()
                parent.remove(x)
                if parent.tag == W + "r" and not len([c for c in parent if c.tag != W + "rPr"]):
                    parent.getparent().remove(parent)
        seen = set()
        for x in self.doc.iter():
            for a in (W14 + "paraId", W14 + "textId"):
                v = x.get(a)
                if v is None:
                    continue
                if a == W14 + "paraId" and v in seen:
                    del x.attrib[a]
                    x.attrib.pop(W14 + "textId", None)
                seen.add(v)
        for name in ("word/comments.xml", "word/commentsExtended.xml",
                     "word/commentsIds.xml", "word/commentsExtensible.xml"):
            if name in self.parts:
                root = etree.fromstring(self.parts[name])
                for c in list(root):
                    root.remove(c)
                self.parts[name] = etree.tostring(root, xml_declaration=True,
                                                  encoding="UTF-8", standalone=True)

    def settings(self):
        s = etree.fromstring(self.parts["word/settings.xml"])
        for x in s.findall(W + "updateFields"):
            s.remove(x)
        u = el("updateFields", {"val": "true"})
        after = next((c for c in s if etree.QName(c).localname in SETTINGS_AFTER), None)
        if after is not None:
            after.addprevious(u)
        else:
            s.append(u)
        self.parts["word/settings.xml"] = etree.tostring(s, xml_declaration=True,
                                                         encoding="UTF-8", standalone=True)

    def styles(self):
        s = etree.fromstring(self.parts["word/styles.xml"])
        if s.find(f"{W}style[@{W}styleId='Listing']") is None:
            s.append(etree.fromstring(LISTING_STYLE))
        self.parts["word/styles.xml"] = etree.tostring(s, xml_declaration=True,
                                                       encoding="UTF-8", standalone=True)

    def write(self, out):
        self.parts["word/document.xml"] = etree.tostring(self.doc, xml_declaration=True,
                                                         encoding="UTF-8", standalone=True)
        self.parts["word/_rels/document.xml.rels"] = etree.tostring(
            self.rels, xml_declaration=True, encoding="UTF-8", standalone=True)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for name in ["[Content_Types].xml"] + [n for n in self.parts if n != "[Content_Types].xml"]:
                z.writestr(name, self.parts[name])


def build(template: pathlib.Path, md: pathlib.Path, out: pathlib.Path) -> None:
    template, md, out = map(pathlib.Path, (template, md, out))
    if out.resolve() == template.resolve():
        raise ValueError("refusing to overwrite the template")
    d = parse(md.read_text(encoding="utf-8"), md.parent)
    with zipfile.ZipFile(template) as zin:
        b = Builder(zin)
    b.front(d)
    b.replace_body(d)
    b.reset_all_tocs()
    b.list_of_figures()
    b.renumber_docpr()
    b.cleanup()
    b.settings()
    b.styles()
    b.write(out)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    build(*map(pathlib.Path, sys.argv[1:]))
    print(f"wrote {sys.argv[3]}")
