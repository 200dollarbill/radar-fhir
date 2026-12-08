"""Rules for the doctor's entries (doctor workspace D3, D5 to D7)."""
import copy

import pytest

from fhir_server.validation import parse
from fhir_server.validation.rules_careplan import validate_careplan
from fhir_server.validation.rules_clinical_impression import \
    validate_clinical_impression
from fhir_server.validation.rules_condition import validate_condition

ORG = "100000001"
PAT = "Patient/P1"
ENC = "Encounter/E1"
DOC = "Practitioner/N1"
NOW = "2026-12-01T03:00:00+00:00"
ICD = {"I10": "Essential (primary) hypertension", "I48": "Atrial fibrillation and flutter"}
VER = "http://terminology.hl7.org/CodeSystem/condition-ver-status"
CLIN = "http://terminology.hl7.org/CodeSystem/condition-clinical"

VALID_CONDITION = {
    "resourceType": "Condition",
    "identifier": [{"use": "official",
                    "system": f"http://sys-ids.kemkes.go.id/condition/{ORG}",
                    "value": "c-1"}],
    "clinicalStatus": {"coding": [{"system": CLIN, "code": "active"}]},
    "verificationStatus": {"coding": [{"system": VER, "code": "confirmed"}]},
    "category": [{"coding": [{
        "system": "http://terminology.hl7.org/CodeSystem/condition-category",
        "code": "encounter-diagnosis"}]}],
    "code": {"coding": [{"system": "http://hl7.org/fhir/sid/icd-10",
                         "code": "I10",
                         "display": "Essential (primary) hypertension"}]},
    "subject": {"reference": PAT}, "encounter": {"reference": ENC},
    "recorder": {"reference": DOC}, "recordedDate": NOW,
}
VALID_CAREPLAN = {
    "resourceType": "CarePlan", "status": "active", "intent": "plan",
    "description": "Kurangi garam; kontrol dua minggu lagi.",
    "subject": {"reference": PAT}, "encounter": {"reference": ENC},
    "author": {"reference": DOC},
}
VALID_CLINICAL_IMPRESSION = {
    "resourceType": "ClinicalImpression", "status": "completed",
    "summary": "Keluhan berdebar sejak seminggu.",
    "subject": {"reference": PAT}, "encounter": {"reference": ENC},
    "assessor": {"reference": DOC},
}


def cond(p, is_create=True):
    return validate_condition(p, org_id=ORG, icd10=ICD, is_create=is_create)


VALIDATORS = {
    "Condition": (VALID_CONDITION, cond),
    "CarePlan": (VALID_CAREPLAN,
                 lambda p, is_create=True: validate_careplan(p, is_create=is_create)),
    "ClinicalImpression": (VALID_CLINICAL_IMPRESSION,
                           lambda p, is_create=True: validate_clinical_impression(
                               p, is_create=is_create)),
}
REFS = {"Condition": ["subject", "encounter", "recorder"],
        "CarePlan": ["subject", "encounter", "author"],
        "ClinicalImpression": ["subject", "encounter", "assessor"]}


def exprs(issues):
    return {i.expression for i in issues}


@pytest.mark.parametrize("rt", VALIDATORS)
def test_valid_passes_structure_and_rules(rt):
    body, fn = VALIDATORS[rt]
    assert parse.structural_issues(rt, copy.deepcopy(body))[0] == []
    assert fn(copy.deepcopy(body)) == []


@pytest.mark.parametrize("rt,field", [(rt, f) for rt, fs in REFS.items() for f in fs])
def test_wajib_references(rt, field):
    body, fn = VALIDATORS[rt]
    p = copy.deepcopy(body)
    del p[field]
    assert f"{rt}.{field}" in exprs(fn(p))


@pytest.mark.parametrize("rt,field", [("Condition", "recordedDate")])
def test_wajib_dates(rt, field):
    body, fn = VALIDATORS[rt]
    p = copy.deepcopy(body)
    del p[field]
    assert f"{rt}.{field}" in exprs(fn(p))


ERROR_STATUS = {
    "Condition": lambda p: p.update(
        verificationStatus={"coding": [{"system": VER, "code": "entered-in-error"}]})
    or p.pop("clinicalStatus"),
    "CarePlan": lambda p: p.update(status="entered-in-error"),
    "ClinicalImpression": lambda p: p.update(status="entered-in-error"),
}


@pytest.mark.parametrize("rt", VALIDATORS)
def test_create_cannot_start_entered_in_error(rt):
    body, fn = VALIDATORS[rt]
    p = copy.deepcopy(body)
    ERROR_STATUS[rt](p)
    assert fn(p, is_create=True) != []
    assert fn(p, is_create=False) == []


@pytest.mark.parametrize("rt,status", [("CarePlan", "draft"),
                                       ("ClinicalImpression", "in-progress")])
def test_other_status_refused(rt, status):
    body, fn = VALIDATORS[rt]
    p = copy.deepcopy(body)
    p["status"] = status
    assert f"{rt}.status" in exprs(fn(p, is_create=False))


def test_condition_provisional_ok():
    p = copy.deepcopy(VALID_CONDITION)
    p["verificationStatus"]["coding"][0]["code"] = "provisional"
    assert cond(p) == []


def test_condition_refuted_refused():
    p = copy.deepcopy(VALID_CONDITION)
    p["verificationStatus"]["coding"][0]["code"] = "refuted"
    assert "Condition.verificationStatus" in exprs(cond(p))


def test_condition_two_codings():
    p = copy.deepcopy(VALID_CONDITION)
    p["code"]["coding"].append({"system": "http://hl7.org/fhir/sid/icd-10", "code": "I48"})
    assert "Condition.code.coding" in exprs(cond(p))


def test_condition_code_outside_list():
    p = copy.deepcopy(VALID_CONDITION)
    p["code"]["coding"][0]["code"] = "C47.0"
    issues = cond(p)
    assert any(i.rule_number == 10001 and "prata-icd10" in i.details_text for i in issues)


def test_condition_needs_icd10_system():
    p = copy.deepcopy(VALID_CONDITION)
    p["code"]["coding"][0]["system"] = "http://snomed.info/sct"
    assert "Condition.code.coding[0].system" in exprs(cond(p))


def test_condition_category_encounter_diagnosis():
    p = copy.deepcopy(VALID_CONDITION)
    p["category"][0]["coding"][0]["code"] = "problem-list-item"
    assert "Condition.category" in exprs(cond(p))


def test_condition_clinical_status_required():
    p = copy.deepcopy(VALID_CONDITION)
    del p["clinicalStatus"]
    assert "Condition.clinicalStatus" in exprs(cond(p))


def test_condition_error_with_clinical_status():
    p = copy.deepcopy(VALID_CONDITION)
    p["verificationStatus"]["coding"][0]["code"] = "entered-in-error"
    assert "Condition.clinicalStatus" in exprs(cond(p, is_create=False))


def test_condition_identifier_system():
    p = copy.deepcopy(VALID_CONDITION)
    p["identifier"][0]["system"] = "http://sys-ids.kemkes.go.id/condition/999"
    assert "Condition.identifier[0].system" in exprs(cond(p))
    del p["identifier"]
    assert cond(p) == []



def test_careplan_intent_and_description():
    p = copy.deepcopy(VALID_CAREPLAN)
    p["intent"] = "order"
    del p["description"]
    e = exprs(validate_careplan(p, is_create=True))
    assert {"CarePlan.intent", "CarePlan.description"} <= e


def test_clinical_impression_summary():
    p = copy.deepcopy(VALID_CLINICAL_IMPRESSION)
    p["summary"] = ""
    assert "ClinicalImpression.summary" in exprs(
        validate_clinical_impression(p, is_create=True))
