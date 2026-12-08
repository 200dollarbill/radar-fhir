"""T5 percentiles and the concurrent load runner; T7 recovery watch."""
import threading
import time

from systest import availability, perf


def test_percentiles():
    xs = list(range(1, 101))  # 1..100 ms
    s = perf.stats(xs, errors=2, seconds=10)
    assert s["p50_ms"] == 50 and s["p95_ms"] == 95 and s["max_ms"] == 100
    assert s["requests"] == 100 and s["errors"] == 2 and s["rps"] == 10.0
    assert perf.stats([], errors=0, seconds=1)["p50_ms"] is None
    assert perf.percentile([3.0], 95) == 3.0


def test_concurrency_runs_n_users():
    seen, lock = {}, threading.Lock()

    def make(user):
        def call():
            with lock:
                seen[user] = seen.get(user, 0) + 1
            time.sleep(0.01)
            return 200
        return call
    out = perf.load(make, users=5, seconds=0.3)
    assert sorted(seen) == [0, 1, 2, 3, 4] and all(n >= 5 for n in seen.values())
    assert out["requests"] == sum(seen.values()) and out["errors"] == 0
    assert out["users"] == 5


def test_errors_and_throttles_counted():
    codes = iter([200, 500, 429, 200] * 100)
    out = perf.load(lambda u: (lambda: next(codes)), users=1, seconds=0.05)
    assert out["errors"] >= 1 and out["throttled"] >= 1


def test_watch_reports_down_and_recovery():
    answers = iter([200, None, None, 503, 200, 200])
    out = availability.watch(lambda: next(answers), until_recovered=True, interval=0, timeout=5)
    assert [t["state"] for t in out["transitions"]] == ["up", "down", "up"]
    assert out["down_answers"] == {"no connection": 2, "503": 1}
    assert out["recovery_s"] is not None
