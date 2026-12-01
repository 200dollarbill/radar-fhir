"""The report: summary counts, missing groups, every number traceable."""
import re

from systest import report, results

ENV = {"target": "local", "size": "small", "run_id": "R1", "groups": "T2,T4,T6",
       "python": "3.12", "node": "v22", "os": "Linux", "git": "abc", "base_url": "http://x",
       "started": "2026-12-01T00:00:00+00:00", "cpus": 8, "machine": "x86_64"}
T2 = {"pass": True, "validator_jar": "tidak dijalankan", "params": {"chunks_per_session": 6},
      "totals": {"sessions": 2, "chunks_sent": 12, "chunks_stored": 12, "posts": 13,
                 "samples_sent": 12000, "samples_stored": 12000, "samples_unique": 12000,
                 "duplicates": 0, "gaps": 0, "round_trip_equal": 12, "valid": 12,
                 "completeness_pct": 100.0, "post_statuses": {"201": 12, "200": 1}},
      "sessions": [{"label": "T2-0", "chunks_sent": 6, "chunks_stored": 6, "duplicates": 0,
                    "round_trip_equal": 6, "samples_sent": 6000, "samples_stored": 6000},
                   {"label": "T2-1", "chunks_sent": 6, "chunks_stored": 5, "duplicates": 0,
                    "round_trip_equal": 5, "samples_sent": 6000, "samples_stored": 5000}],
      "invalid": [], "duration_s": 3.0}
T4 = {"pass": False, "summary": {"matrix": {"cases": 10, "passed": 8, "failed": 1, "not_judged": 1},
                                 "tokens": {"cases": 3, "passed": 3, "failed": 0, "not_judged": 0}},
      "sections": {"matrix": [], "tokens": []},
      "failures": [{"section": "matrix", "case": "update Patient P", "role": "doctor_assigned",
                    "expected": "deny", "got": "allowed", "status": 400}], "duration_s": 1.0}


def make(tmp_path, groups):
    d = tmp_path / "R1"
    results.write(d, "ENV", ENV)
    for name, data in groups.items():
        results.write(d, name, data)
    return d


def test_summary_counts(tmp_path):
    d = make(tmp_path, {"T2": T2, "T4": T4})
    rows = report.summary_rows([d])
    by = {(r["group"]): r for r in rows}
    assert by["T2"]["cases"] == 2 and by["T2"]["passed"] == 1 and by["T2"]["failed"] == 1
    assert by["T4"]["cases"] == 13 and by["T4"]["passed"] == 11 and by["T4"]["failed"] == 1
    assert by["T4"]["not_run"] == 1


def test_missing_group_reported(tmp_path):
    d = make(tmp_path, {"T2": T2, "T4": T4})  # ENV lists T6 but no T6.json
    rows = {r["group"]: r for r in report.summary_rows([d])}
    assert rows["T6"]["status"] == "tidak lengkap"
    md = report.build([d])
    assert "T6" in md and "tidak lengkap" in md


def test_every_number_has_source(tmp_path):
    d = make(tmp_path, {"T2": T2, "T4": T4})
    md = report.build([d])
    data = {"R1": results.read(d)}
    checked = 0
    for line in md.splitlines():
        if not line.startswith("|") or "Sumber" in line or set(line) <= set("|-: "):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        nums = [c for c in cells[:-1] if re.fullmatch(r"-?\d+(\.\d+)?", c)]
        if not nums:
            continue
        source = cells[-1]
        assert re.fullmatch(r"\S+/\w+\.json:\S+", source), line
        values = report.resolve(data, source)
        flat = {str(v) for v in report.numbers(values)}
        for n in nums:
            assert n in flat or str(float(n)) in flat, (n, source, line)
            checked += 1
    assert checked > 10
