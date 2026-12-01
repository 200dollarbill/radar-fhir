"""Diagnosis = Condition (doctor workspace D3; satusehat-condition.md)."""
from .issues import Issue, R_BAD_IDENTIFIER_SYSTEM, R_CODE_NOT_FOUND
from .rules_clinical import status_issue, wajib_refs, wajib_values

ICD10 = "http://hl7.org/fhir/sid/icd-10"
CATEGORY = "http://terminology.hl7.org/CodeSystem/condition-category"
VER = "http://terminology.hl7.org/CodeSystem/condition-ver-status"
CLIN = "http://terminology.hl7.org/CodeSystem/condition-clinical"


def _code_of(concept, system):
    for c in (concept or {}).get("coding") or []:
        if c.get("system") == system:
            return c.get("code")
    return None


def validate_condition(payload, *, org_id, icd10, is_create):
    out = wajib_refs(payload, "Condition", ["subject", "encounter", "recorder"])
    out += wajib_values(payload, "Condition", ["recordedDate"])
    codings = (payload.get("code") or {}).get("coding") or []
    if len(codings) != 1:
        out.append(Issue(code="value",
                         details_text="Condition.code needs exactly one ICD-10"
                                      " coding (one diagnosis per Condition)",
                         expression="Condition.code.coding",
                         rule_number=R_CODE_NOT_FOUND))
    else:
        c = codings[0]
        if c.get("system") != ICD10:
            out.append(Issue(code="value",
                             details_text=f"Condition.code system must be {ICD10}",
                             expression="Condition.code.coding[0].system",
                             rule_number=R_CODE_NOT_FOUND))
        elif c.get("code") not in icd10:
            out.append(Issue(code="value",
                             details_text=f"Code not found: '{c.get('code')}'"
                                          " in ValueSet prata-icd10",
                             expression="Condition.code.coding[0].code",
                             rule_number=R_CODE_NOT_FOUND))
    cats = [_code_of(cat, CATEGORY) for cat in payload.get("category") or []]
    if "encounter-diagnosis" not in cats:
        out.append(Issue(code="value",
                         details_text="Condition.category must include"
                                      " condition-category | encounter-diagnosis",
                         expression="Condition.category",
                         rule_number=R_CODE_NOT_FOUND))
    ver = _code_of(payload.get("verificationStatus"), VER)
    out += status_issue(ver, allowed={"provisional", "confirmed", "entered-in-error"},
                        on_create={"provisional", "confirmed"}, is_create=is_create,
                        expr="Condition.verificationStatus")
    clin = _code_of(payload.get("clinicalStatus"), CLIN)
    if ver == "entered-in-error":
        if payload.get("clinicalStatus") is not None:  # con-5
            out.append(Issue(code="value",
                             details_text="Condition.clinicalStatus SHALL NOT be"
                                          " present when entered-in-error (con-5)",
                             expression="Condition.clinicalStatus",
                             rule_number=R_CODE_NOT_FOUND))
    elif clin != "active":
        out.append(Issue(code="value",
                         details_text="Condition.clinicalStatus must be active",
                         expression="Condition.clinicalStatus",
                         rule_number=R_CODE_NOT_FOUND))
    want = f"http://sys-ids.kemkes.go.id/condition/{org_id}"
    for idx, ident in enumerate(payload.get("identifier") or []):
        if ident.get("system") != want:
            out.append(Issue(code="value",
                             details_text=f"Invalid identifier system:"
                                          f" {ident.get('system')}",
                             expression=f"Condition.identifier[{idx}].system",
                             rule_number=R_BAD_IDENTIFIER_SYSTEM))
    return out
