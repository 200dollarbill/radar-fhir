import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from check_refs import cited, check_refs, missing_numbers

REFS = "\n\n## DAFTAR PUSTAKA\n" + "\n\n".join(f"[{n}] X." for n in range(1, 44))


def test_range_counts_middle():
    assert cited("A [4] sampai [6], lalu [2].") == [4, 5, 6, 2]


def test_missing_reference():
    assert any("[44]" in p for p in check_refs("## BAB I A\nB [44]." + REFS))


def test_new_refs_out_of_order():
    assert any("order" in p for p in check_refs("## BAB I A\nB [43], [42]." + REFS))


def test_indonesian_numbers():
    body = "## BAB III X\nAda 33% dan 2,67 di 10.260 tempat [18], lihat Gambar 3.2."
    assert missing_numbers(body, "| 33% | 2,67 |") == ["10.260"]
