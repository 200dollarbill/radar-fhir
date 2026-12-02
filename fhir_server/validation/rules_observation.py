import re

from .issues import (Issue, R_WAJIB_MISSING, R_CODE_NOT_FOUND,
                     R_BAD_IDENTIFIER_SYSTEM, L_OBSERVATION_VALUE,
                     L_DEVICE_RULE)


def _wajib(text, expr):
    return Issue(code="value", details_text=f"Elemen wajib belum diisi: {text}",
                 expression=expr, rule_number=R_WAJIB_MISSING)


RAW_SYSTEM = "urn:prata:radar-signal"
RAW_CODE = "raw-capture"
RAW_MAX_SAMPLES = 1000
RAW_COMPONENT_CODES = {"i-voltage", "q-voltage", "accel-x", "accel-y", "accel-z",
                       "gyro-x", "gyro-y", "gyro-z"}
_TOKEN_RE = re.compile(r"^-?\d+(\.\d+)?([eE][+-]?\d+)?$")
_ERROR_TOKENS = {"E", "L", "U"}


def _raw_issue(text, expr):
    return Issue(code="value", details_text=text, expression=expr,
                 rule_number=L_OBSERVATION_VALUE)


def _heart_rate_rules(payload, c0):
    out = []
    if c0 is not None and (c0.get("system") != "http://loinc.org"
                           or c0.get("code") != "8867-4"):
        out.append(Issue(code="value",
                         details_text=f"Kode tidak ditemukan: '{c0.get('code')}' in system:"
                                      " http://loinc.org (heart-rate slice)",
                         expression="Observation.code.coding[0]",
                         rule_number=R_CODE_NOT_FOUND))
    categories = payload.get("category") or []
    cat_codings = categories[0].get("coding") or [] if categories else []
    if cat_codings and not any(
            c.get("system") == "http://terminology.hl7.org/CodeSystem/observation-category"
            and c.get("code") == "vital-signs" for c in cat_codings):
        out.append(Issue(code="value",
                         details_text="Category harus memuat observation-category | vital-signs",
                         expression="Observation.category[0].coding",
                         rule_number=R_CODE_NOT_FOUND))
    vq = payload.get("valueQuantity")
    if vq is None:
        out.append(_wajib("Observation.valueQuantity (heart-rate slice)",
                          "Observation.valueQuantity"))
    else:
        if (vq.get("system") != "http://unitsofmeasure.org"
                or vq.get("code") != "/min"):
            out.append(Issue(code="value",
                             details_text="Denyut jantung harus memakai UCUM /min",
                             expression="Observation.valueQuantity",
                             rule_number=L_OBSERVATION_VALUE))
        val = vq.get("value")
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            out.append(Issue(code="value",
                             details_text="valueQuantity.value harus berupa angka",
                             expression="Observation.valueQuantity.value",
                             rule_number=L_OBSERVATION_VALUE))
        elif not 0 < val < 300:
            out.append(Issue(code="value",
                             details_text="Denyut jantung di luar rentang (0,300)",
                             expression="Observation.valueQuantity.value",
                             rule_number=L_OBSERVATION_VALUE))
    return out


# Doctor workspace D4: LOINC -> UCUM code. 85354-9 is the blood pressure panel
# (components 8480-6 and 8462-4, both mm[Hg]). SpO2 59408-5 is our choice: no
# SpO2 code is in the SATUSEHAT corpus.
VITALS = {"8867-4": "/min", "9279-1": "/min", "8310-5": "Cel", "8302-2": "cm",
          "29463-7": "kg", "59408-5": "%", "85354-9": "mm[Hg]"}
BP_PANEL = "85354-9"
BP_COMPONENTS = ("8480-6", "8462-4")
_UCUM = "http://unitsofmeasure.org"
_VITAL_CAT = "http://terminology.hl7.org/CodeSystem/observation-category"


def _quantity_issues(vq, unit, expr):
    out = []
    if not isinstance(vq, dict):
        return [_wajib(f"{expr} ({unit})", expr)]
    if vq.get("system") != _UCUM or vq.get("code") != unit:
        out.append(Issue(code="value", details_text=f"{expr} harus memakai UCUM {unit}",
                         expression=expr, rule_number=L_OBSERVATION_VALUE))
    val = vq.get("value")
    if isinstance(val, bool) or not isinstance(val, (int, float)) or val <= 0:
        out.append(Issue(code="value",
                         details_text=f"{expr}.value harus angka lebih dari 0",
                         expression=f"{expr}.value", rule_number=L_OBSERVATION_VALUE))
    return out


def _vital_rules(payload, code):
    if code != BP_PANEL:
        return _quantity_issues(payload.get("valueQuantity"), VITALS[code],
                                "Observation.valueQuantity")
    out = []
    if any(k.startswith("value") for k in payload):
        out.append(Issue(code="value",
                         details_text="Nilai panel tekanan darah hanya boleh"
                                      " ada di component",
                         expression="Observation.valueQuantity",
                         rule_number=L_OBSERVATION_VALUE))
    comps = payload.get("component") or []
    found = {}
    for idx, comp in enumerate(comps):
        cc = ((comp.get("code") or {}).get("coding") or [{}])[0]
        if cc.get("system") == "http://loinc.org" and cc.get("code") in BP_COMPONENTS:
            found[cc["code"]] = idx
            out += _quantity_issues(comp.get("valueQuantity"), "mm[Hg]",
                                    f"Observation.component[{idx}].valueQuantity")
    if set(found) != set(BP_COMPONENTS) or len(comps) != 2:
        out.append(Issue(code="value",
                         details_text="Panel tekanan darah perlu component"
                                      " 8480-6 dan 8462-4",
                         expression="Observation.component",
                         rule_number=R_WAJIB_MISSING))
    return out


def _doctor_entry_rules(payload, is_create):
    out = []
    perf = payload.get("performer") or [{}]
    if not (perf[0] or {}).get("reference"):
        out.append(_wajib("Observation.performer", "Observation.performer"))
    if not payload.get("effectiveDateTime"):
        out.append(_wajib("Observation.effectiveDateTime",
                          "Observation.effectiveDateTime"))
    cats = [c for cat in payload.get("category") or []
            for c in cat.get("coding") or []]
    if not any(c.get("system") == _VITAL_CAT and c.get("code") == "vital-signs"
               for c in cats):
        out.append(_wajib("Observation.category (vital-signs)", "Observation.category"))
    ok = {"final"} if is_create else {"final", "entered-in-error"}
    if payload.get("status") is not None and payload.get("status") not in ok:
        out.append(Issue(code="value",
                         details_text=f"Observation.status harus salah satu dari {sorted(ok)}",
                         expression="Observation.status", rule_number=R_WAJIB_MISSING))
    return out


def _raw_capture_rules(payload):
    out = []
    if "valueQuantity" in payload or any(
            k.startswith("value") for k in payload):
        out.append(_raw_issue("Potongan rekaman mentah tidak boleh punya value[x] di tingkat atas",
                              "Observation.value"))
    idents = payload.get("identifier") or []
    if len(idents) != 1:
        out.append(_raw_issue("Potongan rekaman mentah harus punya tepat satu identifier",
                              "Observation.identifier"))
    for idx, ident in enumerate(idents):
        if not ident.get("value"):
            out.append(_raw_issue("identifier.value wajib diisi",
                                  f"Observation.identifier[{idx}].value"))
    seen = set()
    periods = set()
    counts = set()
    comps = payload.get("component") or []
    for idx, comp in enumerate(comps):
        base = f"Observation.component[{idx}]"
        ccodings = (comp.get("code") or {}).get("coding") or []
        cc = ccodings[0] if ccodings else {}
        code = cc.get("code")
        if cc.get("system") != RAW_SYSTEM or code not in RAW_COMPONENT_CODES:
            out.append(_raw_issue(f"Kode komponen mentah tidak dikenal: '{code}'",
                                  f"{base}.code"))
        elif code in seen:
            out.append(_raw_issue(f"Kode komponen mentah ganda: '{code}'",
                                  f"{base}.code"))
        else:
            seen.add(code)
        sd = comp.get("valueSampledData")
        if not isinstance(sd, dict):
            out.append(_raw_issue("Komponen mentah harus memakai valueSampledData",
                                  f"{base}.valueSampledData"))
            continue
        if sd.get("dimensions") != 1 or isinstance(sd.get("dimensions"), bool):
            out.append(_raw_issue("valueSampledData.dimensions harus 1",
                                  f"{base}.valueSampledData.dimensions"))
        period = sd.get("period")
        if isinstance(period, bool) or not isinstance(period, (int, float)) or period <= 0:
            out.append(_raw_issue("valueSampledData.period harus lebih dari 0",
                                  f"{base}.valueSampledData.period"))
        else:
            periods.add(period)
        data = sd.get("data")
        tokens = data.split() if isinstance(data, str) else []
        if not tokens:
            out.append(_raw_issue("valueSampledData.data tidak boleh kosong",
                                  f"{base}.valueSampledData.data"))
            continue
        counts.add(len(tokens))
        if len(tokens) > RAW_MAX_SAMPLES:
            out.append(_raw_issue(f"Paling banyak {RAW_MAX_SAMPLES} sampel per potongan",
                                  f"{base}.valueSampledData.data"))
        bad = next((t for t in tokens
                    if t not in _ERROR_TOKENS and not _TOKEN_RE.match(t)), None)
        if bad is not None:
            out.append(_raw_issue(f"Token data salah: '{bad}'",
                                  f"{base}.valueSampledData.data"))
    for need in ("i-voltage", "q-voltage"):
        if need not in seen:
            out.append(_raw_issue(f"Rekaman mentah wajib punya component '{need}'",
                                  "Observation.component"))
    if len(periods) > 1:
        out.append(_raw_issue("Semua komponen harus memakai period yang sama",
                              "Observation.component"))
    if len(counts) > 1:
        out.append(_raw_issue("Semua komponen harus punya jumlah sampel yang sama",
                              "Observation.component"))
    return out


def validate_observation(payload, *, org_id, device_ref, assigned_patient,
                         encounter_getter=None, doctor_entry=False,
                         is_create=False):
    out = []
    if not payload.get("status"):
        out.append(_wajib("Observation.status", "Observation.status"))
    codings = (payload.get("code") or {}).get("coding") or []
    c0 = codings[0] if codings else None
    if c0 is None:
        out.append(_wajib("Observation.code.coding", "Observation.code.coding"))
    if (c0 or {}).get("system") == RAW_SYSTEM and c0.get("code") == RAW_CODE:
        out.extend(_raw_capture_rules(payload))
    elif c0 is not None:
        code = c0.get("code")
        if c0.get("system") == "http://loinc.org" and code == "8867-4":
            out.extend(_heart_rate_rules(payload, c0))
        elif c0.get("system") == "http://loinc.org" and code in VITALS:
            out.extend(_vital_rules(payload, code))
        else:
            out.append(Issue(code="value",
                             details_text=f"Kode tidak ditemukan: '{code}' in system:"
                                          " http://loinc.org (vital signs)",
                             expression="Observation.code.coding[0]",
                             rule_number=R_CODE_NOT_FOUND))
        if doctor_entry:
            out.extend(_doctor_entry_rules(payload, is_create))
    if not (payload.get("subject") or {}).get("reference"):
        out.append(_wajib("Observation.subject", "Observation.subject"))
    if not (payload.get("encounter") or {}).get("reference"):
        out.append(_wajib("Observation.encounter", "Observation.encounter"))
    dev = (payload.get("device") or {}).get("reference")
    if device_ref is not None and dev != device_ref:
        out.append(Issue(code="value",
                         details_text=f"Observation.device harus {device_ref}",
                         expression="Observation.device", rule_number=L_DEVICE_RULE))
    subj = (payload.get("subject") or {}).get("reference")
    if assigned_patient is not None and subj != assigned_patient:
        out.append(Issue(code="value",
                         details_text=f"Perangkat ditugaskan untuk {assigned_patient}, bukan {subj}",
                         expression="Observation.subject", rule_number=L_DEVICE_RULE))
    enc_ref = (payload.get("encounter") or {}).get("reference")
    if (assigned_patient is not None and enc_ref and encounter_getter is not None):
        enc = encounter_getter(enc_ref)
        if enc is not None:
            if enc.get("status") != "in-progress":
                out.append(Issue(
                    code="value",
                    details_text="Perangkat hanya boleh menulis ke Encounter"
                                 f" yang in-progress (status={enc.get('status')})",
                    expression="Observation.encounter",
                    rule_number=L_DEVICE_RULE))
            enc_subj = (enc.get("subject") or {}).get("reference")
            if enc_subj != assigned_patient:
                out.append(Issue(
                    code="value",
                    details_text="Pasien di Encounter tidak sama dengan"
                                 f" pasien perangkat ({assigned_patient})",
                    expression="Observation.encounter",
                    rule_number=L_DEVICE_RULE))
    for idx, ident in enumerate(payload.get("identifier") or []):
        system = ident.get("system")
        allowed = {f"http://sys-ids.kemkes.go.id/observation/{org_id}",
                   f"http://sys-ids.kemkes.go.id/organization/{org_id}"}
        if system is not None and system not in allowed:
            out.append(Issue(code="value",
                             details_text=f"Sistem identifier salah: {system}",
                             expression=f"Observation.identifier[{idx}].system",
                             rule_number=R_BAD_IDENTIFIER_SYSTEM))
    return out
