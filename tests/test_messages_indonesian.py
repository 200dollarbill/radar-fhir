"""Every server message a user can see is simple Indonesian (2026-12-02 spec, Part 2).

Scans string literals in the server source. A literal counts as a message when it holds
a space (identifiers, codes, paths and FHIRPath expressions do not) and is not a
docstring, a developer log line or an internal exception. A message fails when it holds
a whole English word from ENGLISH_WORDS. Technical terms stay English (spec glossary),
so they are not in the list.
"""
import ast
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent / "fhir_server"

ENGLISH_WORDS = {
    "must", "not", "found", "invalid", "expected", "unknown", "unsupported", "required",
    "only", "may", "cannot", "failed", "failure", "disabled", "wrong", "missing",
    "already", "allowed", "error", "should", "does", "is", "are", "the", "with", "and",
    "or", "of", "for", "to", "at", "be", "needs", "requires", "illegal", "unresolvable",
    "duplicate", "has", "no", "exactly", "characters", "account", "transition", "access", "denied",
    "in", "system", "slice", "board", "session", "visit", "signs", "simulated",
    "field", "any",
}
# Hyphenated FHIR codes (entered-in-error, in-progress) count as one word.
_WORD = re.compile(r"[A-Za-z]+(?:-[A-Za-z]+)*")
# Calls whose text is for developers, not users.
_DEV_CALLS = {"print", "debug", "info", "warning", "warn", "exception", "critical",
              "add_argument", "add_parser", "ArgumentParser", "ValueError", "KeyError",
              "TypeError", "RuntimeError", "AssertionError", "NotImplementedError",
              "SystemExit", "execute", "executescript"}

_SQL = re.compile(r"\s*(SELECT|INSERT|UPDATE|DELETE|CREATE|WHERE|AND|ORDER|FROM)\b")


def _call_name(node):
    f = node.func
    return f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")


def _skipped(tree):
    """Ids of string nodes that are docstrings or inside developer-only calls."""
    skip = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            skip.add(id(node.value))
        if isinstance(node, ast.Call) and _call_name(node) in _DEV_CALLS:
            skip.update(id(n) for n in ast.walk(node))
    return skip


def english_hits(paths):
    """[(file, line, literal)] for user messages holding an English word."""
    hits = []
    for path in paths:
        tree = ast.parse(path.read_text(), filename=str(path))
        skip = _skipped(tree)
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
                continue
            text = node.value
            if id(node) in skip or " " not in text.strip():
                continue
            if _SQL.match(text):
                continue
            if {w.lower() for w in _WORD.findall(text)} & ENGLISH_WORDS:
                hits.append((str(path.relative_to(ROOT.parent)), node.lineno, text))
    return hits


def _fmt(hits):
    return "\n".join(f"{f}:{n}: {t!r}" for f, n, t in hits)


def test_guard_catches_english():
    tmp = ROOT.parent / "tests" / "_guard_sample.py"
    tmp.write_text('x = Issue(details_text="Body must be valid JSON")\n'
                   'y = Issue(details_text="Isi permintaan bukan JSON yang benar")\n'
                   '"""Docstring with the word must."""\n')
    try:
        assert [t for _, _, t in english_hits([tmp])] == ["Body must be valid JSON"]
    finally:
        tmp.unlink()


def test_validation_messages_indonesian():
    hits = english_hits(sorted((ROOT / "validation").glob("*.py")))
    assert hits == [], _fmt(hits)


def test_all_server_messages_indonesian():
    paths = sorted(p for p in ROOT.rglob("*.py") if p.name != "cli.py")
    hits = english_hits(paths)
    assert hits == [], _fmt(hits)


def test_library_validation_text_is_indonesian():
    """pydantic's own messages are English; parse.py replaces them (final review I3)."""
    from fhir_server.validation import parse
    issues, _ = parse.structural_issues("Observation", {"resourceType": "Observation"})
    texts = [i.details_text for i in issues]
    assert texts and all(t.startswith("Elemen wajib belum diisi") for t in texts), texts
    issues, _ = parse.structural_issues("Observation", {
        "resourceType": "Observation", "status": "final", "code": {"text": "x"},
        "valueString": "a", "valueBoolean": True})
    texts = [i.details_text for i in issues]
    assert texts and not any({w.lower() for w in _WORD.findall(t)} & ENGLISH_WORDS
                             for t in texts), texts
