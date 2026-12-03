"""Reference and claim checker for the proposal text.

Usage: python3 tools/proposal/check_refs.py PROPOSAL.md CLAIMS.md
Prints one line per problem and "N problem(s)"; exits 1 if any.
"""
import re
import sys

LIST_HEAD = re.compile(r"^#*\s*DAFTAR PUSTAKA", re.M)
RANGE = re.compile(r"\[(\d+)\]\s+sampai\s+\[(\d+)\]")
CITE = re.compile(r"\[(\d+)\]")
ENTRY = re.compile(r"^\[(\d+)\]", re.M)
PLACEHOLDER = re.compile(r"\[(?:insert data|new)[^\]]*\]")
XREF = re.compile(r"\b(?:Gambar|Tabel|subbab|Persamaan|Bab|BAB)\s+\d+(?:\.\d+)*", re.I)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
FIRST_NEW = 42


def split(text):
    m = LIST_HEAD.search(text)
    return (text[:m.start()], text[m.end():]) if m else (text, "")


def cited(body):
    """Citation numbers in order of first appearance; "[a] sampai [b]" is expanded."""
    out = []
    for m in re.finditer(r"\[(\d+)\](?:\s+sampai\s+\[(\d+)\])?", body):
        a = int(m.group(1))
        b = int(m.group(2)) if m.group(2) else a
        for n in range(a, b + 1):
            if n not in out:
                out.append(n)
    return out


def check_refs(text):
    body, refs = split(text)
    listed = {int(n) for n in ENTRY.findall(refs)}
    used = cited(body)
    problems = [f"cited but missing from the list: [{n}]" for n in used if n not in listed]
    problems += [f"listed but not cited: [{n}]" for n in sorted(listed - set(used))]
    new = [n for n in used if n >= FIRST_NEW]
    if new != sorted(new):
        problems.append(f"new references out of order: {new}")
    return problems


def _scope(body):
    """Lines of BAB III and BAB IV."""
    keep, on, fence = [], False, False
    for line in body.splitlines():
        if line.startswith("## "):
            on = bool(re.match(r"## BAB (III|IV)\b", line))
        if line.strip().startswith("```"):
            fence = not fence
            continue
        if on and not fence and not line.startswith("#") and not line.lstrip().startswith("!["):
            keep.append(line)
    return keep


def missing_numbers(text, claims):
    """Numbers in the prose and tables of BAB III and IV that are absent from claims."""
    out = []
    for line in _scope(split(text)[0]):
        line = PLACEHOLDER.sub("", line)
        line = XREF.sub("", CITE.sub("", line))
        for m in NUMBER.finditer(line):
            tok = m.group(0)
            if tok in out or re.search(rf"(?<![\d.,]){re.escape(tok)}(?![\d])", claims):
                continue
            out.append(tok)
    return out


def main(proposal, claims):
    with open(proposal, encoding="utf-8") as f:
        text = f.read()
    with open(claims, encoding="utf-8") as f:
        claim_text = f.read()
    problems = check_refs(text)
    problems += [f"number not in claims: {n}" for n in missing_numbers(text, claim_text)]
    for p in problems:
        print(p)
    print(f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
