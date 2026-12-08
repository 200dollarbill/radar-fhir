"""Raw results: one JSON file per test group in the run's directory, written
atomically so an interrupted run never leaves half a file."""
import json
import os
import tempfile
from pathlib import Path


def write(run_dir, group, data):
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    target = run_dir / f"{group}.json"
    fd, tmp = tempfile.mkstemp(dir=run_dir, prefix=f".{group}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=1, sort_keys=True)
        os.replace(tmp, target)
    except BaseException:
        os.unlink(tmp)
        raise
    return target


def read(run_dir):
    return {p.stem: json.loads(p.read_text())
            for p in sorted(Path(run_dir).glob("*.json"))}
