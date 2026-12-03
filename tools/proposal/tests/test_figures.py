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
