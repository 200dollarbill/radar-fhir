"""Clinical note = ClinicalImpression, doctor-only (doctor workspace D7)."""
from .rules_clinical import status_issue, text_required, wajib_refs


def validate_clinical_impression(payload, *, is_create):
    rt = "ClinicalImpression"
    out = wajib_refs(payload, rt, ["subject", "encounter", "assessor"])
    out += status_issue(payload.get("status"),
                        allowed={"completed", "entered-in-error"},
                        on_create={"completed"}, is_create=is_create,
                        expr=f"{rt}.status")
    out += text_required(payload.get("summary"), f"{rt}.summary")
    return out
