"""Helpers shared by the rules of the doctor's entries (doctor workspace D26)."""
from .issues import Issue, L_OBSERVATION_VALUE, R_WAJIB_MISSING


def _wajib(text, expr):
    return Issue(code="value", details_text=f"Elemen wajib belum diisi: {text}",
                 expression=expr, rule_number=R_WAJIB_MISSING)


def wajib_refs(payload, resource_type, fields):
    """Each field holds a Reference (or a list whose first item is one)."""
    out = []
    for f in fields:
        v = payload.get(f)
        if isinstance(v, list):
            v = v[0] if v else None
        if not isinstance(v, dict) or not v.get("reference"):
            out.append(_wajib(f"{resource_type}.{f}", f"{resource_type}.{f}"))
    return out


def wajib_values(payload, resource_type, fields):
    return [_wajib(f"{resource_type}.{f}", f"{resource_type}.{f}")
            for f in fields if not payload.get(f)]


def status_issue(value, *, allowed, on_create, is_create, expr):
    ok = on_create if is_create else allowed
    if value in ok:
        return []
    if value is None:
        return [_wajib(expr, expr)]
    return [Issue(code="value",
                  details_text=f"{expr} harus salah satu dari {sorted(ok)}, bukan '{value}'",
                  expression=expr, rule_number=R_WAJIB_MISSING)]


def text_required(value, expr):
    if isinstance(value, str) and value.strip():
        return []
    return [Issue(code="value", details_text=f"{expr} tidak boleh kosong",
                  expression=expr, rule_number=L_OBSERVATION_VALUE)]


def fixed(value, want, expr):
    if value == want:
        return []
    return [Issue(code="value", details_text=f"{expr} harus '{want}'",
                  expression=expr, rule_number=R_WAJIB_MISSING)]
