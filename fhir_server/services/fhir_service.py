import secrets

from .. import authz, ids
from ..auth.jwt import Principal
from ..authz import AuthzError
from ..repositories import devices as devices_repo
from ..repositories import resources as res
from . import visits
from .. import terminology
from ..validation import parse, rules_careplan, rules_clinical_impression, \
    rules_common, rules_condition, rules_encounter, rules_master, \
    rules_medication_request, rules_observation, rules_patient
from ..validation.issues import Issue


class FhirError(Exception):
    def __init__(self, issues, status):
        super().__init__(issues[0].details_text if issues else "error")
        self.issues = issues
        self.status = status


def _as_fhir_error(exc: AuthzError) -> FhirError:
    return FhirError(exc.issues, exc.status)


def _ensure_participant(doc, principal):
    """D10: a doctor creating/updating an Encounter is a participant of it,
    so their read access derives from the resource itself."""
    if principal.kind != "doctor" or not principal.ref:
        return doc
    participants = list(doc.get("participant") or [])
    if any((p.get("individual") or {}).get("reference") == principal.ref
           for p in participants):
        return doc
    participants.append({"individual": {"reference": principal.ref}})
    doc = dict(doc)
    doc["participant"] = participants
    return doc


class FhirService:
    def __init__(self, conn, settings):
        self.conn = conn
        self.settings = settings

    @property
    def org_id(self) -> str:
        orgs = res.list(self.conn, "Organization")
        return orgs[0].get("id", "") if orgs else ""

    def _exists(self, t, i):
        return res.exists(self.conn, t, i)

    def _rule_sets(self, resource_type, payload, *, existing=None,
                   principal=None, for_update=False):
        org = self.org_id
        out = []
        out += rules_common.check_datetimes(payload, resource_type,
                                            self.settings.earliest_date)
        out += rules_common.check_empty_strings(payload, resource_type)
        out += rules_common.check_coding_systems(payload, resource_type)
        if resource_type == "Organization":
            out += rules_master.validate_organization(payload)
        elif resource_type == "Location":
            out += rules_master.validate_location(payload)
        elif resource_type == "Practitioner":
            out += rules_master.validate_practitioner(payload)
        elif resource_type == "Device":
            out += rules_master.validate_device(payload)
        elif resource_type == "Patient":
            def nik_exists(value):
                for p_ in res.list(self.conn, "Patient"):
                    for ident in p_.get("identifier") or []:
                        if (ident.get("system") == rules_patient.NIK_SYSTEM
                                and ident.get("value") == value):
                            return True
                return False
            out += rules_patient.validate_patient(
                payload, is_create=existing is None,
                nik_exists_fn=nik_exists if existing is None else None)
        elif resource_type == "Encounter":
            def dup(value):
                for e in res.list(self.conn, "Encounter"):
                    for ident in e.get("identifier") or []:
                        if ident.get("value") == value:
                            return True
                return False
            out += rules_encounter.validate_encounter(
                payload, existing=existing, org_id=org, duplicate_fn=dup)
        elif resource_type == "Observation":
            device_ref, assigned = None, None
            if principal is not None and principal.kind == "device":
                device_ref = f"Device/{principal.device_id}"
                assigned = principal.patient_id
            def encounter_getter(ref):
                if ref and "/" in ref:
                    return res.get(self.conn, "Encounter", ref.split("/", 1)[1])
                return None
            out += rules_observation.validate_observation(
                payload, org_id=org, device_ref=device_ref,
                assigned_patient=assigned,
                encounter_getter=encounter_getter if principal is not None
                and principal.kind == "device" else None,
                doctor_entry=principal is not None and principal.kind == "doctor",
                is_create=existing is None)
        elif resource_type == "Condition":
            out += rules_condition.validate_condition(
                payload, org_id=org, icd10=terminology.icd10_concepts(self.conn),
                is_create=existing is None)
        elif resource_type == "MedicationRequest":
            out += rules_medication_request.validate_medication_request(
                payload, is_create=existing is None)
        elif resource_type == "CarePlan":
            out += rules_careplan.validate_careplan(
                payload, is_create=existing is None)
        elif resource_type == "ClinicalImpression":
            out += rules_clinical_impression.validate_clinical_impression(
                payload, is_create=existing is None)
        # (final review issue 5) references are checked on update too
        out += rules_common.check_references(payload, resource_type,
                                             self._exists)
        return out

    @staticmethod
    def _raise(issues):
        status = 409 if any(i.code == "duplicate" for i in issues) else 400
        raise FhirError(issues, status)

    def _validated(self, principal, resource_type, payload, *, existing=None,
                   for_update=False):
        issues, _ = parse.structural_issues(resource_type, payload)
        if not issues:
            issues = self._rule_sets(resource_type, payload, existing=existing,
                                     principal=principal,
                                     for_update=for_update)
        if issues:
            self._raise(issues)
        return rules_common.canonicalize_datetimes(payload, resource_type)

    def _mint(self, resource_type, doc, org):
        new_id = ids.mint(resource_type)
        doc = dict(doc)
        doc["id"] = new_id
        if resource_type == "Patient":
            idents = list(doc.get("identifier") or [])
            idents.append({"use": "official",
                           "system": "https://fhir.kemkes.go.id/id/ihs-number",
                           "value": new_id})
            doc["identifier"] = idents
        if resource_type == "Observation":
            idents = []
            for i in doc.get("identifier") or []:
                i = dict(i)
                if str(i.get("system", "")).startswith(
                        "http://sys-ids.kemkes.go.id/organization/"):
                    i["system"] = f"http://sys-ids.kemkes.go.id/observation/{org}"
                idents.append(i)
            if not idents:
                idents = [{"use": "usual",
                           "system": f"http://sys-ids.kemkes.go.id/observation/{org}",
                           "value": new_id}]
            doc["identifier"] = idents
        if resource_type == "Condition" and not doc.get("identifier"):
            doc["identifier"] = [{
                "use": "official",
                "system": f"http://sys-ids.kemkes.go.id/condition/{org}",
                "value": new_id}]
        return new_id, doc

    def create(self, principal, resource_type, payload):
        try:
            authz.check(principal, "create", resource_type, payload,
                        conn=self.conn)
        except AuthzError as exc:
            raise _as_fhir_error(exc) from exc
        doc = self._validated(principal, resource_type, payload)
        new_id, doc = self._mint(resource_type, doc, self.org_id)
        if resource_type == "Encounter":
            doc = _ensure_participant(doc, principal)
            visits.check_encounter_create(self.conn, doc)
        elif self._visit_entry(principal, resource_type, doc):
            visits.check_entry_write(self.conn, resource_type, doc, None)
        if res.exists(self.conn, resource_type, new_id):
            raise FhirError([Issue(
                code="duplicate",
                details_text=f"Id collision: {resource_type}/{new_id}"
                             " already exists (refusing to overwrite)")], 409)
        res.put(self.conn, resource_type, new_id, doc)
        self._after_entry_write(resource_type, doc)
        return new_id, res.get(self.conn, resource_type, new_id), 1

    @staticmethod
    def _visit_entry(principal, resource_type, doc):
        """D20: the lock covers what people write on a visit; a board's
        chunks (and the firmware heart rate) keep their device rules."""
        return principal.kind != "device" and \
            authz.is_doctor_entry(resource_type, doc)

    def _after_entry_write(self, resource_type, doc):
        if resource_type == "Condition":
            enc = (doc.get("encounter") or {}).get("reference", "")
            if enc.startswith("Encounter/"):
                visits.refresh_diagnosis(self.conn, enc.split("/", 1)[1])

    @staticmethod
    def _parse_if_none_exist(header):
        def bad(msg):
            return FhirError([Issue(code="value", details_text=msg,
                                    expression="If-None-Exist")], 400)
        parts = (header or "").split("&")
        if len(parts) != 1 or not parts[0].startswith("identifier="):
            raise bad("If-None-Exist must be exactly one identifier=value"
                      " parameter")
        raw = parts[0][len("identifier="):]
        value = raw.partition("|")[2] if "|" in raw else raw
        if not value:
            raise bad("If-None-Exist identifier value is empty")
        return value

    def conditional_create(self, principal, resource_type, payload,
                           if_none_exist):
        """Observation retry-safe create keyed on identifier.value.
        Returns (id, doc, created)."""
        value = self._parse_if_none_exist(if_none_exist)
        if resource_type != "Observation":
            raise FhirError([Issue(
                code="not-supported",
                details_text="Conditional create is supported for Observation"
                             " only", expression="If-None-Exist")], 400)
        idents = payload.get("identifier") if isinstance(payload, dict) else None
        if not isinstance(idents, list) or not any(
                isinstance(i, dict) and i.get("value") == value
                for i in idents):
            raise FhirError([Issue(
                code="value",
                details_text="If-None-Exist identifier value must equal an"
                             " identifier.value in the payload",
                expression="If-None-Exist")], 400)
        row = self.conn.execute(
            "SELECT resource_id FROM conditional_keys"
            " WHERE type=? AND identifier_value=?",
            (resource_type, value)).fetchone()
        if row is not None:
            existing = res.get(self.conn, resource_type, row["resource_id"])
            if existing is not None:
                # authorize against the stored row, before validation, so a
                # retry still succeeds after the Encounter has finished
                try:
                    authz.check(principal, "read", resource_type, existing,
                                conn=self.conn)
                except AuthzError as exc:
                    raise _as_fhir_error(exc) from exc
                return row["resource_id"], existing, False
            self.conn.execute(
                "DELETE FROM conditional_keys WHERE type=? AND"
                " identifier_value=?", (resource_type, value))
            self.conn.commit()
        new_id, doc, _ = self.create(principal, resource_type, payload)
        self.conn.execute(
            "INSERT INTO conditional_keys VALUES (?,?,?)",
            (resource_type, value, new_id))
        self.conn.commit()
        return new_id, doc, True

    def read(self, principal, resource_type, id_):
        doc = res.get(self.conn, resource_type, id_)
        if doc is None:
            raise FhirError([Issue(code="not-found",
                                   details_text=f"{resource_type}/{id_} not found")],
                            404)
        try:
            authz.check(principal, "read", resource_type, doc, conn=self.conn)
        except AuthzError as exc:
            raise _as_fhir_error(exc) from exc
        return doc

    def update(self, principal, resource_type, id_, payload, *, if_match=None):
        existing = res.get(self.conn, resource_type, id_)
        if existing is None:
            raise FhirError([Issue(code="not-found",
                                   details_text=f"{resource_type}/{id_} not found")],
                            404)
        if if_match is not None and if_match != res.get_version(
                self.conn, resource_type, id_):
            # D14: the page saved over a version it never saw
            raise FhirError([Issue(code="conflict",
                                   details_text="Data sudah berubah, muat ulang"
                                                " lalu ulangi")], 409)
        try:
            # (final review issue 3) participation is a fact the server holds,
            # not a claim in the payload: authorize against the stored row
            authz.check(principal, "update", resource_type, existing,
                        conn=self.conn)
        except AuthzError as exc:
            raise _as_fhir_error(exc) from exc
        doc = self._validated(principal, resource_type, payload,
                              existing=existing, for_update=True)
        doc = dict(doc)
        doc["id"] = id_
        if resource_type == "Encounter":
            doc = _ensure_participant(doc, principal)
            visits.check_encounter_update(self.conn, principal, existing, doc)
            doc = visits.before_encounter_update(self.conn, existing, doc)
        elif self._visit_entry(principal, resource_type, existing) or \
                self._visit_entry(principal, resource_type, doc):
            # review C-1: classify both rows, so an entry cannot leave the
            # lock by turning into a raw chunk (or the reverse)
            if authz.is_doctor_entry(resource_type, existing) != \
                    authz.is_doctor_entry(resource_type, doc):
                raise FhirError([Issue(
                    code="value", details_text="Jenis entri tidak boleh diubah",
                    expression=f"{resource_type}.code")], 400)
            if principal.kind == "doctor":
                try:
                    authz.check(principal, "update", resource_type, doc,
                                conn=self.conn)
                except AuthzError as exc:
                    raise _as_fhir_error(exc) from exc
            visits.check_entry_write(self.conn, resource_type, doc, existing)
        version = res.put(self.conn, resource_type, id_, doc)
        self._after_entry_write(resource_type, doc)
        return id_, res.get(self.conn, resource_type, id_), version

    def history(self, principal, resource_type, id_):
        """D13: all versions, under the read rules of the current one."""
        self.read(principal, resource_type, id_)
        rows = res.history(self.conn, resource_type, id_)
        return {"resourceType": "Bundle", "type": "history", "total": len(rows),
                "entry": [{"fullUrl": f"{resource_type}/{id_}/_history/"
                                      f"{h['version']}",
                           "resource": h["resource"],
                           "response": {"status": "200",
                                        "etag": f'W/"{h["version"]}"',
                                        "lastModified": h["recorded"]}}
                          for h in rows]}

    def delete(self, principal, resource_type, id_):
        try:
            authz.check(principal, "delete", resource_type, conn=self.conn)
        except AuthzError as exc:
            raise _as_fhir_error(exc) from exc
        if not res.delete(self.conn, resource_type, id_):
            raise FhirError([Issue(code="not-found",
                                   details_text=f"{resource_type}/{id_} not found")],
                            404)

    def provision_device(self, principal, device_id, patient_ref):
        if principal.kind != "admin":
            raise FhirError([Issue(code="forbidden",
                                   details_text="Only admins may provision devices",
                                   rule_number=20007)], 403)
        if not res.exists(self.conn, "Device", device_id):
            raise FhirError([Issue(code="not-found",
                                   details_text="Device not found")], 404)
        pid = patient_ref.split("/", 1)[-1] if "/" in patient_ref else patient_ref
        if not res.exists(self.conn, "Patient", pid):
            raise FhirError([Issue(code="not-found",
                                   details_text="Patient not found")], 404)
        token = secrets.token_urlsafe(32)
        devices_repo.create_token(self.conn, device_id, patient_ref, token)
        return token


SUPPORTED_PARAMS = {
    "Patient": {"identifier", "name", "birthdate", "gender", "id",
                "general-practitioner", "active"},
    "Practitioner": {"identifier", "name", "id"},
    "Organization": {"name", "id"},
    "Location": {"name", "organization", "id"},
    "Encounter": {"subject", "patient", "status", "participant", "id"},
    "Observation": {"subject", "encounter", "code", "date", "id", "category"},
    "Device": {"identifier", "patient", "id"},
    "ValueSet": {"id"},
    "Condition": {"subject", "patient", "encounter", "id"},
    "MedicationRequest": {"subject", "patient", "encounter", "id"},
    "CarePlan": {"subject", "patient", "encounter", "id"},
    "ClinicalImpression": {"subject", "patient", "encounter", "id"},
}


class _BadParam(Exception):
    pass


def _matches_identifier(doc, value):
    raw = str(value)
    if "|" not in raw:  # R4 token search allows value-only
        want_system, want_value = "", raw
    else:
        want_system, _, want_value = raw.partition("|")
    for ident in doc.get("identifier") or []:
        if want_value and ident.get("value") != want_value:
            continue
        if want_system and ident.get("system") != want_system:
            continue
        if want_value or want_system:
            return True
    return False


def _matches_name(doc, needle):
    needle = needle.lower()
    for n in doc.get("name") or []:
        fields = [n.get("text"), n.get("family")] + list(n.get("given") or [])
        if any(f and needle in f.lower() for f in fields):
            return True
    return False


def _search_impl(self, principal, resource_type, params):
    from ..validation.issues import L_SEARCH_PARAM

    def bad_param(message, expr):
        return FhirError([Issue(code="value", details_text=message,
                                expression=expr,
                                rule_number=L_SEARCH_PARAM)], 400)

    supported = SUPPORTED_PARAMS.get(resource_type)
    if supported is None:
        raise FhirError([Issue(code="not-found",
                               details_text=f"Unsupported resource type"
                                            f" {resource_type}")], 404)
    unknown = [k for k in params if k not in supported and k != "_count"]
    if unknown:
        raise bad_param(f"Unknown search parameter: {unknown[0]}",
                        f"{resource_type}.{unknown[0]}")
    if "name" in params and len(params["name"]) < 3:
        raise bad_param("name needs >= 3 characters", f"{resource_type}.name")
    try:
        effective = authz.filter_search(principal, resource_type, params,
                                        self.conn)
    except AuthzError as exc:
        raise _as_fhir_error(exc) from exc
    marker = effective.pop("_scope_participant", None)
    docs = res.list(self.conn, resource_type)
    try:
        matched = [d for d in docs
                   if all(self._param_match(resource_type, d, k, v)
                          for k, v in effective.items())]
    except _BadParam as exc:
        raise bad_param(str(exc), resource_type) from exc
    if principal.kind == "patient":
        # D18: a salah input entry leaves the patient's view
        matched = [d for d in matched
                   if not authz.is_entered_in_error(resource_type, d)]
    if principal.kind == "doctor":
        if resource_type in authz.CLINICAL_TYPES:
            matched = [d for d in matched
                       if authz.doctor_reads_clinical(self.conn, principal,
                                                      resource_type, d)]
        elif resource_type == "Patient":
            matched = [d for d in matched
                       if authz.doctor_sees_patient(
                           self.conn, principal.ref, d.get("id"))]
    try:
        count = int(effective.get("_count", 50))
    except (TypeError, ValueError):
        raise bad_param("_count must be an integer", f"{resource_type}._count")
    count = max(0, min(count, 100))
    bundle = {"resourceType": "Bundle", "type": "searchset",
              "total": len(matched)}
    if matched and count > 0:
        bundle["entry"] = [{"resource": d} for d in matched[:count]]
    return bundle


def _param_match(self, resource_type, doc, key, value):
    if key == "_count":
        return True
    if key == "id":
        return doc.get("id") == value
    if key in ("subject", "patient"):
        if resource_type == "Device":
            return (doc.get("patient") or {}).get("reference") == value
        return (doc.get("subject") or {}).get("reference") == value
    if key == "identifier":
        return _matches_identifier(doc, value)
    if key == "name":
        return _matches_name(doc, value)
    if key == "gender":
        return doc.get("gender") == value
    if key == "birthdate":
        return doc.get("birthDate") == value
    if key == "status":
        return doc.get("status") == value
    if key == "code":
        raw = str(value)
        if "|" not in raw:
            want_system, want_code = "", raw
        else:
            want_system, _, want_code = raw.partition("|")
        codings = (doc.get("code") or {}).get("coding") or []
        return any((not want_system or c.get("system") == want_system)
                   and c.get("code") == want_code for c in codings)
    if key == "category":
        system, _, code = str(value).rpartition("|")
        return any((not system or c.get("system") == system)
                   and c.get("code") == code
                   for cat in doc.get("category") or []
                   for c in cat.get("coding") or [])
    if key == "encounter":
        return (doc.get("encounter") or {}).get("reference") == value
    if key == "active":
        if value not in ("true", "false"):
            raise _BadParam("active must be true or false")
        return (doc.get("active") is not False) == (value == "true")
    if key == "general-practitioner":
        return any((gp or {}).get("reference") == value
                   for gp in doc.get("generalPractitioner") or [])
    if key == "participant":
        return any((p.get("individual") or {}).get("reference") == value
                   for p in doc.get("participant") or [])
    if key == "date":
        eff = doc.get("effectiveDateTime")
        if not eff:
            return False
        if "/" in value:
            start, _, end = value.partition("/")
            return start <= eff <= end
        return eff[:len(value)] == value
    if key == "organization":
        if resource_type == "Location":
            return (doc.get("managingOrganization") or {}).get("reference") == value
        return False
    raise _BadParam(f"Unsupported search parameter: {key}")


FhirService.search = _search_impl
FhirService._param_match = _param_match
