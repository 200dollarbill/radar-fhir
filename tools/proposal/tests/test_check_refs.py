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


def mn(body, claims):
    return missing_numbers("## BAB III X\n" + body, claims)


def test_longer_number_not_a_match():
    assert mn("Ada 2 dan 10.", "| 2,67 | 10.260 |") == ["2", "10"]
    assert mn("Ada 33%.", "| 33.5% |") == ["33%"]


def test_unit_required():
    assert mn("Ada 33%.", "[33] | 33 pasien") == ["33%"]
    assert mn("Ada 33%.", "| 33% |") == []


def test_citations_in_claims_ignored():
    assert mn("Ada 33 hal.", "lihat [33] saja") == ["33"]


def test_angka_column_only():
    claims = "| lokasi | angka |\n|---|---|\n| P29.md:33 | 7 |\n"
    assert mn("Ada 33 dan 7.", claims) == ["33"]


def test_crossref_lists():
    for s in ("Gambar 3.2 dan 3.3.", "Tabel 3.1 sampai 3.4.",
              "Persamaan 3.1, 3.2 dan 3.3.", "Kelengkapan sampel (3.1)."):
        assert mn(s, "") == [], s
    assert mn("Gambar 3.2 dan 45 pasien.", "") == ["45"]


def test_identifiers_and_list_markers():
    assert mn("FHIR R4, ICD-10, ICD 10, G7, SHA256, 8480-6.\n1. Langkah", "") == []


def test_cite_placeholder():
    assert mn("Ada [cite: sumber 77] dan [insert data: 88].", "") == []


def test_listed_but_not_cited():
    assert any("[43]" in p and "not cited" in p
               for p in check_refs("## BAB I A\nB [1]." + REFS))


def test_scope_and_skips():
    text = ("## BAB II A\nAda 91 hal.\n## BAB III X\n### 3.9 Judul 92\n"
            "```\n93\n```\n| a | 94 |\n|---|---|\n")
    assert missing_numbers(text, "") == ["94"]


def test_listing_and_regulation_number_skipped():
    assert mn("Lihat Listing 3.1.", "") == []
    assert mn("HK.01.07/MENKES/1423/2022.", "| 2022 |") == []
    assert mn("HK.01.07/Menkes/1423/2022.", "") == []


def test_thousands_after_xref_not_swallowed():
    assert mn("Lihat Tabel 3.1 dan 10.260 tempat.", "| 10.260 |") == []
    assert mn("Lihat Tabel 3.1 dan 10.260 tempat.", "| 2 |") == ["10.260"]
    assert mn("Gambar 3.2 dan 3.3.", "") == []
