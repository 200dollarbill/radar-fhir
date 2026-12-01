"""Prescription = MedicationRequest, free text (doctor workspace D5; no KFA)."""
from .issues import Issue, R_CODE_NOT_FOUND
from .rules_clinical import (fixed, status_issue, text_required, wajib_refs,
                             wajib_values)


def validate_medication_request(payload, *, is_create):
    rt = "MedicationRequest"
    out = wajib_refs(payload, rt, ["subject", "encounter", "requester"])
    out += wajib_values(payload, rt, ["authoredOn"])
    out += status_issue(payload.get("status"), allowed={"active", "entered-in-error"},
                        on_create={"active"}, is_create=is_create,
                        expr=f"{rt}.status")
    out += fixed(payload.get("intent"), "order", f"{rt}.intent")
    out += text_required((payload.get("medicationCodeableConcept") or {}).get("text"),
                         f"{rt}.medicationCodeableConcept.text")
    if "medicationReference" in payload:
        out.append(Issue(code="value",
                         details_text="Prescriptions are free text here:"
                                      " medicationReference is not used (no KFA)",
                         expression=f"{rt}.medicationReference",
                         rule_number=R_CODE_NOT_FOUND))
    dosage = payload.get("dosageInstruction") or [{}]
    out += text_required(dosage[0].get("text"), f"{rt}.dosageInstruction[0].text")
    return out
