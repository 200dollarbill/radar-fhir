import hashlib, re, sys, pathlib, zipfile
import pytest
from lxml import etree

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from build_docx import build  # noqa: E402
from check_text import check, read  # noqa: E402

TEMPLATE = ROOT / "docs/proposal/revised_proposal/proposal_prata_revised.docx"
MD = ROOT / "docs/proposal/proposal.md"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
NS = {"w": W[1:-1],
      "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "w14": "http://schemas.microsoft.com/office/word/2010/wordml"}

pytestmark = pytest.mark.skipif(not TEMPLATE.exists(), reason="owner's template not present")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    before = sha(TEMPLATE)
    out = tmp_path_factory.mktemp("docx") / "v2.docx"
    build(TEMPLATE, MD, out)
    return {"out": out, "before": before, "zip": zipfile.ZipFile(out)}


def doc_root(b):
    return etree.fromstring(b["zip"].read("word/document.xml"))


def ptext(p):
    return "".join(t.text or "" for t in p.iter(W + "t"))


def paras_by_style(b, style):
    root = doc_root(b)
    return [ptext(p) for p in root.iter(W + "p")
            if p.find(f"{W}pPr/{W}pStyle") is not None
            and p.find(f"{W}pPr/{W}pStyle").get(W + "val") == style]


def test_owner_docx_untouched(built):
    assert sha(TEMPLATE) == built["before"]


def test_xml_parses(built):
    for name in built["zip"].namelist():
        if name.endswith(".xml") or name.endswith(".rels"):
            etree.fromstring(built["zip"].read(name))


def test_old_strings_gone(built):
    text = "\n".join(ptext(p) for p in doc_root(built).iter(W + "p"))
    for old in ("Pengembangan Profil Fast Healthcare", "Development of a Fast Healthcare",
                "Monitoring Kesehatan Berbasis RADAR", "Penelitian ini mengembangkan dan memvalidasi",
                "This research develops"):
        assert old not in text
    assert text.count("Pengembangan Sistem Pendukung Keputusan Klinis") >= 3
    assert "Development of a Clinical Decision Support System" in text


def test_headings(built):
    h2 = paras_by_style(built, "Heading2")
    assert "3.1 Diagram dan Alur Penelitian" in h2 and "3.10 Skenario Pengambilan Data dan Pengujian" in h2
    assert "1.1 Latar Belakang" in h2
    assert "3.4.1 Gambaran Umum" in paras_by_style(built, "Heading3")
    h1 = paras_by_style(built, "Heading1")
    assert "DAFTAR GAMBAR" in h1 and "BAB IIIMETODE PENELITIAN" in h1


def test_captions_styled(built):
    assert any(t.startswith("Tabel 3.2") for t in paras_by_style(built, "Heading6"))
    assert any(t.startswith("Gambar 2.2") for t in paras_by_style(built, "Heading5"))


def test_references(built):
    root = doc_root(built)
    texts = [ptext(p) for p in root.find(W + "body").iter(W + "p")]
    i = texts.index("DAFTAR PUSTAKA")
    j = texts.index("LAMPIRAN")
    refs = [t for t in texts[i + 1:j] if t.strip()]
    md = (ROOT / "docs/proposal/proposal.md").read_text(encoding="utf-8")
    n = len(re.findall(r"^\[\d+\] ", md.split("DAFTAR PUSTAKA", 1)[1], re.M))
    assert len(refs) == n
    assert [r.split("]")[0] for r in refs] == [f"[{k}" for k in range(1, n + 1)]


def test_ids_unique_and_embeds_resolve(built):
    root = doc_root(built)
    pids = root.xpath("//@w14:paraId", namespaces=NS)
    assert len(pids) == len(set(pids))
    dids = root.xpath("//wp:docPr/@id", namespaces=NS)
    assert len(dids) == len(set(dids))
    rels = etree.fromstring(built["zip"].read("word/_rels/document.xml.rels"))
    targets = {r.get("Id"): r.get("Target") for r in rels}
    names = set(built["zip"].namelist())
    for rid in root.xpath("//a:blip/@r:embed", namespaces=NS):
        assert rid in targets and "word/" + targets[rid] in names


def test_update_fields(built):
    s = etree.fromstring(built["zip"].read("word/settings.xml"))
    u = s.find(W + "updateFields")
    assert u is not None and u.get(W + "val") == "true"


def test_figure_count(built):
    root = doc_root(built)
    # 6 cover images plus 9 proposal figures (Gambar 2.1, 2.2, 3.1 to 3.7)
    assert len(root.xpath("//a:blip", namespaces=NS)) == 15


def test_checker_clean(built):
    # cover pages are the ITS template's own text (course code "EB184702" has a dash)
    # words proposal.md allows with <!-- check:ok w --> stay allowed in the docx
    allowed = {w.lower() for m in re.finditer(r"<!--\s*check:ok\s+([^>]*?)\s*-->", MD.read_text())
               for w in m.group(1).split()}
    text = read(str(built["out"]))
    problems = check(text[text.index("BAB I"):])
    assert [p for p in problems if p.split("banned: ")[-1] not in allowed] == []


def _runs_of(b, startswith):
    for p in doc_root(b).iter(W + "p"):
        if ptext(p).startswith(startswith):
            return p.findall(W + "r")
    raise AssertionError(startswith)


def _on(r, tag):
    x = r.find(f"{W}rPr/{W}{tag}")
    return x is not None and x.get(W + "val") in (None, "1", "true")


def test_front_matter_formatting_kept(built):
    # cover and pengesahan titles are bold in the template; the English abstract is italic
    assert all(_on(r, "b") for r in _runs_of(built, "Development of a Clinical"))
    titles = [p for p in doc_root(built).iter(W + "p")
              if ptext(p).startswith("Pengembangan Sistem Pendukung")]
    assert sum(all(_on(r, "b") for r in p.findall(W + "r")) for p in titles) >= 2
    assert all(_on(r, "i") for r in _runs_of(built, "Patients with heart failure"))


def _gantt(acts):
    from build_docx import Builder
    with zipfile.ZipFile(TEMPLATE) as z:
        return Builder(z).gantt(acts)


def test_gantt_table_structure():
    long = "K" * 60
    acts = ["Studi literatur", long, "Penulisan"]
    t = _gantt(acts)
    assert t.tag == W + "tbl"
    assert t.find(f"{W}tblPr/{W}tblLayout").get(W + "type") == "fixed"
    cols = [int(c.get(W + "w")) for c in t.findall(f"{W}tblGrid/{W}gridCol")]
    assert len(cols) == 18
    assert cols[1] >= 2200
    assert sum(cols) <= 9071
    rows = t.findall(W + "tr")
    assert len(rows) == 3 + len(acts)
    assert sum(1 for r in rows if r.find(f"{W}trPr/{W}tblHeader") is not None) == 3
    assert not list(t.iter(W + "shd"))
    for r in rows[3:]:
        cells = r.findall(W + "tc")
        assert len(cells) == 18
        assert all(ptext(c) == "" for c in cells[2:])
    assert [ptext(r.findall(W + "tc")[1]) for r in rows[3:]] == acts
    assert [ptext(r.findall(W + "tc")[0]) for r in rows[3:]] == ["1", "2", "3"]
    assert ptext(rows[0].findall(W + "tc")[2]) == "Bulan"
    h2 = [ptext(c) for c in rows[1].findall(W + "tc")]
    assert [x for x in h2 if x] == ["I", "II", "III", "IV"]
    h3 = [ptext(c) for c in rows[2].findall(W + "tc")]
    assert [x for x in h3 if x] == ["1", "2", "3", "4"] * 4
    # No. and Kegiatan merge down the three header rows
    assert rows[0].findall(W + "tc")[0].find(f"{W}tcPr/{W}vMerge").get(W + "val") == "restart"
    assert rows[1].findall(W + "tc")[0].find(f"{W}tcPr/{W}vMerge") is not None


def test_gantt_end_to_end(tmp_path):
    md = tmp_path / "p.md"
    md.write_text("## Judul:\nT\n\n## Judul (Inggris):\nE\n\n## ABSTRAK\nIsi.\n\nKata kunci: a\n\n## ABSTRACT\nBody.\n\nKeywords: a\n\n## BAB I PENDAHULUAN\n\n"
                  "Tabel 4.2 Jadwal penelitian\n\n```gantt\nStudi literatur\nPembangunan sistem\n```\n\n"
                  "## DAFTAR PUSTAKA\n[1] A.\n", encoding="utf-8")
    out = tmp_path / "o.docx"
    build(TEMPLATE, md, out)
    root = etree.fromstring(zipfile.ZipFile(out).read("word/document.xml"))
    tbls = [t for t in root.iter(W + "tbl") if len(t.findall(f"{W}tblGrid/{W}gridCol")) == 18]
    assert len(tbls) == 1
    assert any(ptext(p) == "Tabel 4.2 Jadwal penelitian" for p in root.iter(W + "p"))


def test_bab4_headings_and_tables(built):
    h1 = paras_by_style(built, "Heading1")
    assert any("BAB IV" in t and "RENCANA KERJA DAN JADWAL KEGIATAN" in t for t in h1)
    h2 = paras_by_style(built, "Heading2")
    for h in ("4.1 Tempat dan Waktu Penelitian", "4.2 Rencana Kerja",
              "4.3 Jadwal Penelitian", "4.4 Hasil yang Diharapkan"):
        assert h in h2
    caps = paras_by_style(built, "Heading6")
    assert any(t.startswith("Tabel 4.1 Status komponen sistem") for t in caps)
    assert any(t == "Tabel 4.2 Jadwal penelitian" for t in caps)
    root = doc_root(built)
    gantt = [t for t in root.iter(W + "tbl") if len(t.findall(f"{W}tblGrid/{W}gridCol")) == 18]
    assert len(gantt) == 1
    rows = gantt[0].findall(W + "tr")
    assert len(rows) == 3 + 8
    assert gantt[0].find(f".//{W}shd") is None


def test_gantt_activities_match_stage_names():
    md = (ROOT / "docs/proposal/proposal.md").read_text(encoding="utf-8")
    block = md.split("```gantt\n", 1)[1].split("```", 1)[0].strip().splitlines()
    assert block == ["Studi literatur", "Kesepakatan format data dengan cabang A sampai C",
                     "Penerimaan rekaman RADAR dan EKG", "Impor RME sintetis",
                     "Tampilan terpadu bagi dokter", "Pengujian sistem", "Analisis hasil",
                     "Penulisan buku tugas akhir"]


def _kn(p):
    return p.find(f"{W}pPr/{W}keepNext") is not None


def test_figures_use_text_width_and_sane_height(built):
    ext = built_extents(built)
    assert ext and max(cx for cx, _ in ext) == 5760000        # 16 cm, the text width
    assert all(cx <= 5760000 and cy <= 6480000 for cx, cy in ext)   # at most 18 cm tall


def built_extents(b):
    root = doc_root(b)
    out = []
    for e in root.iter("{%s}extent" % NS["wp"]):
        cx, cy = int(e.get("cx")), int(e.get("cy"))
        name = e.getnext().get("name", "")
        if not name.startswith("Gambar"):     # figures only; the cover images keep their own names
            continue
        out.append((cx, cy))
    return out


def test_gantt_caption_and_header_rows_keep_with_next(built):
    root = doc_root(built)
    cap = next(p for p in root.iter(W + "p") if ptext(p) == "Tabel 4.2 Jadwal penelitian")
    assert _kn(cap)
    tbl = next(t for t in root.iter(W + "tbl") if len(t.findall(f"{W}tblGrid/{W}gridCol")) == 18)
    rows = tbl.findall(W + "tr")
    for r in rows[:3]:
        assert all(_kn(p) for p in r.iter(W + "p"))
    assert not any(_kn(p) for p in rows[-1].iter(W + "p"))     # last row does not chain on


def test_normal_table_header_and_figure_caption_keep_with_next(built):
    root = doc_root(built)
    caps = [p for p in root.iter(W + "p") if ptext(p).startswith("Tabel 3.2")
            and p.find(f"{W}pPr/{W}pStyle") is not None
            and p.find(f"{W}pPr/{W}pStyle").get(W + "val") == "Heading6"]
    assert caps and _kn(caps[0])
    tbl = caps[0].getnext()
    assert tbl.tag == W + "tbl"
    first = tbl.findall(W + "tr")[0]
    assert all(_kn(p) for p in first.iter(W + "p"))
    img = next(p for p in root.iter(W + "p") if p.find(f".//{W}drawing") is not None
               and "Gambar 2.2" in ptext(p.getnext()))
    assert _kn(img)


def test_gantt_rows_span_18_columns_and_vmerge_pairs():
    t = _gantt(["A", "B"])
    for r in t.findall(W + "tr"):
        total = 0
        for c in r.findall(W + "tc"):
            gs = c.find(f"{W}tcPr/{W}gridSpan")
            total += int(gs.get(W + "val")) if gs is not None else 1
        assert total == 18
    rows = t.findall(W + "tr")
    for i in (0, 1):                                          # No. and Kegiatan in rows 0 to 2
        assert rows[0].findall(W + "tc")[i].find(f"{W}tcPr/{W}vMerge").get(W + "val") == "restart"
        for r in rows[1:3]:
            vm = r.findall(W + "tc")[i].find(f"{W}tcPr/{W}vMerge")
            assert vm is not None and vm.get(W + "val") is None
    assert rows[3].findall(W + "tc")[0].find(f"{W}tcPr/{W}vMerge") is None


def test_gantt_empty_cells_have_sized_paragraph_mark():
    t = _gantt(["A"])
    cell = t.findall(W + "tr")[3].findall(W + "tc")[5]
    assert cell.find(f"{W}p/{W}pPr/{W}rPr/{W}sz").get(W + "val") == "20"


def test_gantt_caption_starts_a_page_and_listing_stays_with_its_caption(built):
    root = doc_root(built)
    cap = next(p for p in root.iter(W + "p") if ptext(p) == "Tabel 4.2 Jadwal penelitian")
    assert cap.find(f"{W}pPr/{W}pageBreakBefore") is not None
    cap = next(p for p in root.iter(W + "p") if ptext(p).startswith("Listing 3.1"))
    lines = []
    p = cap.getprevious()
    while p is not None and p.find(f"{W}pPr/{W}pStyle") is not None \
            and p.find(f"{W}pPr/{W}pStyle").get(W + "val") == "Listing":
        lines.append(p)
        p = p.getprevious()
    assert len(lines) > 5 and all(_kn(l) for l in lines)


# ---- equations: rumus blocks become Word equations (OMML)
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
EQS = ["K_sampel = (N_tersimpan / N_terkirim) × 100%   (3.1)",
       "D = N_tersimpan dikurangi N_unik   (3.2)",
       "K_pemetaan = (V_terpetakan / V_wajib) × 100%   (3.3)",
       "e_i = | t_RADAR,i dikurangi t_EKG,i |   (3.4)"]


def mtext(e):
    return "".join(t.text or "" for t in e.iter(M + "t"))


def test_equation_number_is_split_from_the_equation():
    from build_docx import equation
    for line, n in zip(EQS, ("(3.1)", "(3.2)", "(3.3)", "(3.4)")):
        omath, num = equation(line)
        assert num == n
        assert omath.tag == M + "oMath"
        assert n not in mtext(omath)


def test_equation_subscripts_fraction_minus_and_absolute_value():
    from build_docx import equation
    o1, _ = equation(EQS[0])
    assert len(list(o1.iter(M + "sSub"))) == 3 and len(list(o1.iter(M + "f"))) == 1
    assert "×" in mtext(o1) and "100%" in mtext(o1) and "_" not in mtext(o1)
    o2, _ = equation(EQS[1])
    assert "dikurangi" not in mtext(o2) and "−" in mtext(o2) and not list(o2.iter(M + "f"))
    o4, _ = equation(EQS[3])
    d = list(o4.iter(M + "d"))
    assert len(d) == 1 and d[0].find(f"{M}dPr/{M}begChr").get(M + "val") == "|"
    assert d[0].find(f"{M}dPr/{M}endChr").get(M + "val") == "|"
    assert "−" in mtext(d[0]) and "RADAR" in mtext(d[0]) and "EKG" in mtext(d[0])


def test_equation_children_follow_schema_order():
    from build_docx import equation
    for line in EQS:
        omath, _ = equation(line)
        for f in omath.iter(M + "f"):
            assert [c.tag for c in f] == [M + "num", M + "den"]
        for s in omath.iter(M + "sSub"):
            assert [c.tag for c in s] == [M + "e", M + "sub"]
        for d in omath.iter(M + "d"):
            assert [c.tag for c in d] == [M + "dPr", M + "e"]
        for r in omath.iter(M + "r"):
            tags = [c.tag for c in r]
            assert tags[-1] == M + "t" and tags.count(M + "t") == 1
            assert tags[0] in (M + "rPr", W + "rPr", M + "t")


def test_running_text_subscripts():
    from build_docx import subscripted
    assert subscripted("Pada N_terkirim dan e_i, nilai t_RADAR,i.") == [
        ("Pada N", False), ("terkirim", True), (" dan e", False), ("i", True),
        (", nilai t", False), ("RADAR,i", True), (".", False)]
    assert subscripted("Authentication_Cheat_Sheet dan snake_case") == [
        ("Authentication_Cheat_Sheet dan snake_case", False)]


def test_equations_in_built_docx(built):
    root = doc_root(built)
    assert len(list(root.iter(M + "oMath"))) == 4
    body = "\n".join(ptext(p) for p in root.iter(W + "p"))
    for bad in ("dikurangi", "K_sampel", "N_tersimpan", "t_RADAR", "V_wajib"):
        assert bad not in body
    for n in ("(3.1)", "(3.2)", "(3.3)", "(3.4)"):
        assert n in body
    subs = [r for r in root.iter(W + "r")
            if r.find(f"{W}rPr/{W}vertAlign") is not None
            and r.find(f"{W}rPr/{W}vertAlign").get(W + "val") == "subscript"]
    assert len(subs) == 10     # running text only (V_wajib in the 3.3 target sentence, 8 Dec); the equations carry their own
