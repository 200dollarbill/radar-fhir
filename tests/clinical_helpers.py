"""Helpers for the doctor-workspace HTTP tests: visits and the five entry kinds."""
import datetime as dt
import secrets

from fhir_server.repositories import resources as res

FHIR = "/fhir-r4/v1"
PW = "kata-sandi-kuat-1"
SEEDED_DOCTOR = "Practitioner/N10000000"
SEEDED_PATIENT = "Patient/P10000000001"
KINDS = ("condition", "vital", "prescription", "advice", "note")
TYPE_OF = {"condition": "Condition", "vital": "Observation",
           "prescription": "MedicationRequest", "advice": "CarePlan",
           "note": "ClinicalImpression"}


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def assign(api, admin, patient, prac, assigned=True):
    r = api.post(f"{FHIR}/admin/assignments", headers=admin,
                 json={"patient": patient, "practitioner": prac,
                       "assigned": assigned})
    assert r.status_code == 200, r.text


def make_doctor(api, admin, username):
    from test_sessions_api import login
    r = api.post(f"{FHIR}/admin/accounts", headers=admin,
                 json={"username": username, "password": PW, "role": "doctor",
                       "name": f"Dr {username}"})
    assert r.status_code == 201, r.text
    return r.json()["ref"], login(api, username, PW)


def encounter_body(conn, patient, prac):
    org = res.list(conn, "Organization")[0]["id"]
    loc = res.list(conn, "Location")[0]["id"]
    t = now()
    return {
        "resourceType": "Encounter",
        "identifier": [{"use": "official",
                        "system": f"http://sys-ids.kemkes.go.id/encounter/{org}",
                        "value": f"visit-{secrets.token_hex(4)}"}],
        "status": "arrived",
        "statusHistory": [{"status": "arrived", "period": {"start": t}}],
        "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
                  "code": "AMB", "display": "ambulatory"},
        "subject": {"reference": patient},
        "participant": [{"individual": {"reference": prac}}],
        "period": {"start": t},
        "reasonCode": [{"text": "Berdebar"}],
        "location": [{"location": {"reference": f"Location/{loc}"}}],
        "serviceProvider": {"reference": f"Organization/{org}"},
    }


def create_visit(api, who, patient, prac):
    """POST the Encounter as arrived; returns the response."""
    return api.post(f"{FHIR}/Encounter", headers=who,
                    json=encounter_body(api.conn, patient, prac))


def start_visit(api, who, patient, prac):
    """arrived, then in-progress (D1). Returns the Encounter id."""
    r = create_visit(api, who, patient, prac)
    assert r.status_code == 201, r.text
    enc = r.json()
    enc["status"] = "in-progress"
    enc["statusHistory"].append({"status": "in-progress", "period": {"start": now()}})
    r = api.put(f"{FHIR}/Encounter/{enc['id']}", headers=who, json=enc)
    assert r.status_code == 200, r.text
    return enc["id"]


def finish_visit(api, who, enc_id):
    enc = api.get(f"{FHIR}/Encounter/{enc_id}", headers=who).json()
    t = now()
    enc["status"] = "finished"
    enc["statusHistory"].append({"status": "finished",
                                 "period": {"start": t, "end": t}})
    enc["period"]["end"] = t
    return api.put(f"{FHIR}/Encounter/{enc_id}", headers=who, json=enc)


def entry(kind, patient, enc_id, prac, code="I10"):
    """(resource type, body) for one of KINDS."""
    base = {"subject": {"reference": patient},
            "encounter": {"reference": f"Encounter/{enc_id}"}}
    t = now()
    if kind == "condition":
        return "Condition", {
            "resourceType": "Condition", **base,
            "clinicalStatus": {"coding": [{
                "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                "code": "active"}]},
            "verificationStatus": {"coding": [{
                "system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                "code": "confirmed"}]},
            "category": [{"coding": [{
                "system": "http://terminology.hl7.org/CodeSystem/condition-category",
                "code": "encounter-diagnosis"}]}],
            "code": {"coding": [{"system": "http://hl7.org/fhir/sid/icd-10",
                                 "code": code}]},
            "recorder": {"reference": prac}, "recordedDate": t}
    if kind == "vital":
        return "Observation", {
            "resourceType": "Observation", **base, "status": "final",
            "category": [{"coding": [{
                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                "code": "vital-signs"}]}],
            "code": {"coding": [{"system": "http://loinc.org", "code": "29463-7"}]},
            "valueQuantity": {"value": 70, "unit": "kg",
                              "system": "http://unitsofmeasure.org", "code": "kg"},
            "performer": [{"reference": prac}], "effectiveDateTime": t}
    if kind == "prescription":
        return "MedicationRequest", {
            "resourceType": "MedicationRequest", **base, "status": "active",
            "intent": "order",
            "medicationCodeableConcept": {"text": "Amlodipin 5 mg tablet"},
            "dosageInstruction": [{"text": "1 tablet, sekali sehari, 30 hari"}],
            "requester": {"reference": prac}, "authoredOn": t}
    if kind == "advice":
        return "CarePlan", {
            "resourceType": "CarePlan", **base, "status": "active",
            "intent": "plan", "description": "Kurangi garam.",
            "author": {"reference": prac}}
    if kind == "note":
        return "ClinicalImpression", {
            "resourceType": "ClinicalImpression", **base, "status": "completed",
            "summary": "Berdebar sejak seminggu.", "assessor": {"reference": prac}}
    raise ValueError(kind)


def post_entry(api, who, kind, patient, enc_id, prac, **kw):
    rt, body = entry(kind, patient, enc_id, prac, **kw)
    return api.post(f"{FHIR}/{rt}", headers=who, json=body)


def mark_error(doc):
    """The salah input change for any entry kind (D11)."""
    doc = dict(doc)
    if doc["resourceType"] == "Condition":
        doc["verificationStatus"] = {"coding": [{
            "system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
            "code": "entered-in-error"}]}
        doc.pop("clinicalStatus", None)
    else:
        doc["status"] = "entered-in-error"
    return doc
