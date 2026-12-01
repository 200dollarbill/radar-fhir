"""Advice (Saran dokter) = CarePlan, text, patient-visible (doctor workspace D6)."""
from .rules_clinical import fixed, status_issue, text_required, wajib_refs


def validate_careplan(payload, *, is_create):
    rt = "CarePlan"
    out = wajib_refs(payload, rt, ["subject", "encounter", "author"])
    out += status_issue(payload.get("status"), allowed={"active", "entered-in-error"},
                        on_create={"active"}, is_create=is_create,
                        expr=f"{rt}.status")
    out += fixed(payload.get("intent"), "plan", f"{rt}.intent")
    out += text_required(payload.get("description"), f"{rt}.description")
    return out
