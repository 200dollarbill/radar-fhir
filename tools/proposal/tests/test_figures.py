"""Figure scripts: files exist, only black and white, fishbone wording corrected."""
import pathlib
import re
import subprocess
import sys

import pytest

TOOLS = pathlib.Path(__file__).resolve().parents[1]
NAMES = ["posisi", "alur", "arsitektur", "usecase", "seq_sesi", "seq_dokter",
         "protokol", "pengujian", "fishbone_v2"]
ALLOWED = {"#000", "#000000", "#fff", "#ffffff", "black", "white", "none"}


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    d = tmp_path_factory.mktemp("figs")
    for script in ("figures.py", "fishbone.py"):
        r = subprocess.run([sys.executable, str(TOOLS / script), str(d)],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
    return d


def test_all_names_both_formats(out):
    for n in NAMES:
        for ext in ("svg", "png"):
            f = out / f"{n}.{ext}"
            assert f.exists() and f.stat().st_size > 1000, f


def colours(svg):
    found = set()
    for m in re.finditer(r'\b(?:fill|stroke|stop-color|color)\s*[=:]\s*["\']?\s*([^"\';>\s]+)', svg):
        found.add(m.group(1).lower())
    return found


@pytest.mark.parametrize("name", NAMES)
def test_only_black_white(out, name):
    svg = (out / f"{name}.svg").read_text()
    bad = {c for c in colours(svg) if c not in ALLOWED}
    assert not bad, bad
    assert "rx=" not in svg and "<image" not in svg


@pytest.mark.parametrize("name", NAMES)
def test_text_stays_text_and_font(out, name):
    svg = (out / f"{name}.svg").read_text()
    assert "<text" in svg
    assert "Arial" in svg and "Liberation Sans" in svg


def test_fishbone_wording(out):
    svg = (out / "fishbone_v2.svg").read_text()
    assert "Meyer" in svg and "berlebih" in svg
    assert "Drazner" not in svg and "berulang" not in svg
    assert "preprint" not in svg and "Storrow" not in svg


@pytest.mark.parametrize("name", NAMES)
def test_no_dash_in_text(out, name):
    svg = (out / f"{name}.svg").read_text()
    for t in re.findall(r"<text[^>]*>([^<]*)</text>", svg):
        assert "–" not in t and "—" not in t and " - " not in t, t


GENERATED = [n for n in NAMES if n != "fishbone_v2"]


def svg_text(out, name):
    svg = (out / f"{name}.svg").read_text()
    return " ".join(re.findall(r"<text[^>]*>([^<]*)</text>", svg)), svg


def test_no_overflow_warnings(tmp_path):
    r = subprocess.run([sys.executable, str(TOOLS / "figures.py"), str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 0 and "WARN" not in r.stdout, r.stdout


@pytest.mark.parametrize("name", GENERATED)
def test_figure_fits_page(out, name):
    svg = (out / f"{name}.svg").read_text()
    w, h = (float(x) for x in re.search(r'width="([\d.]+)pt" height="([\d.]+)pt"', svg).groups())
    assert abs(w / 72 * 2.54 - 16) < 0.1
    assert h / w * 16 <= 17.1, name


# dashed objects beyond lifelines: planned boxes, arrows and the legend sample
MIN_DASHED = {"arsitektur": 5, "usecase": 3, "seq_dokter": 12, "protokol": 8, "pengujian": 2}


@pytest.mark.parametrize("name", list(MIN_DASHED))
def test_planned_parts_dashed_with_legend(out, name):
    text, svg = svg_text(out, name)
    assert svg.count("stroke-dasharray") >= MIN_DASHED[name]
    assert "direncanakan" in text


def test_seq_sesi_keeps_visit_open(out):
    text, _ = svg_text(out, "seq_sesi")
    assert "Encounter tetap terbuka" in text and "halaman pasien" in text


def test_alur_testing_has_five_steps(out):
    text, _ = svg_text(out, "alur")
    assert "lima langkah" in text and "temuan baru" in text


def test_arsitektur_two_sources_into_hosting(out):
    text, _ = svg_text(out, "arsitektur")
    assert text.count("HTTPS") == 2
    assert "Cloudflare Worker" in text and "Tunnel ke laptop" in text


def test_protokol_ecg_only_branch_a(out):
    text, _ = svg_text(out, "protokol")
    assert "Cabang A" in text and "tanpa acuan EKG" in text and "kembalikan" in text


def test_fishbone_other_corrections(out):
    text, _ = svg_text(out, "fishbone_v2")
    assert "tanpa angka" not in text and "27 dari 52 studi" in text
    assert "perlu dievaluasi" in text and "Brennan 2007 [8]: pemeriksaan JVP" in text and "aOR 0,96" in text
    assert "(?)" not in text
