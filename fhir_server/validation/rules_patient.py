from .issues import Issue, R_BAD_IDENTIFIER_SYSTEM, R_WAJIB_MISSING, \
    L_PATIENT_IDENTITY

NIK_SYSTEM = "https://fhir.kemkes.go.id/id/nik"
IHS_SYSTEM = "https://fhir.kemkes.go.id/id/ihs-number"
ADMIN_CODE_URL = ("https://fhir.kemkes.go.id/r4/StructureDefinition/"
                  "administrativeCode")
_ADMIN_SUBS = ("province", "city", "district", "village", "rt", "rw")


def _issue(text, rule, expr="Patient"):
    return Issue(code="value", details_text=text, expression=expr,
                 rule_number=rule)


def validate_patient(payload, *, is_create: bool, nik_exists_fn=None):
    out = []
    identifiers = payload.get("identifier") or []
    nik = [i for i in identifiers if i.get("system") == NIK_SYSTEM]
    if not identifiers:
        # missing NIK identifier system entirely
        out.append(_issue(f"Sistem identifier salah: {NIK_SYSTEM} wajib ada",
                          R_BAD_IDENTIFIER_SYSTEM, "Patient.identifier"))
    elif not nik:
        out.append(_issue(f"Identifier NIK belum ada, sistem {NIK_SYSTEM}",
                          L_PATIENT_IDENTITY, "Patient.identifier"))
    else:
        value = nik[0].get("value") or ""
        if not (value.isdigit() and len(value) == 16):
            out.append(_issue(f"NIK harus 16 angka, yang diisi '{value}'",
                              L_PATIENT_IDENTITY, "Patient.identifier[0].value"))
        elif is_create and nik_exists_fn is not None and nik_exists_fn(value):
            out.append(Issue(code="duplicate",
                             details_text="Data ganda ditemukan: Patient"
                                          f" NIK {value}",
                             expression="Patient.identifier"))
    if is_create:
        if any(i.get("system") == IHS_SYSTEM for i in identifiers):
            out.append(_issue(
                "identifier ihs-number dibuat oleh server; jangan dikirim",
                L_PATIENT_IDENTITY, "Patient.identifier"))
        if payload.get("id"):
            out.append(_issue("Patient.id dibuat oleh server",
                              L_PATIENT_IDENTITY, "Patient.id"))
    if not payload.get("name"):
        out.append(_issue("Elemen wajib belum diisi: Patient.name",
                          R_WAJIB_MISSING, "Patient.name"))
    if not payload.get("birthDate"):
        out.append(_issue("Pasien dengan NIK wajib punya birthDate (MPI)",
                          L_PATIENT_IDENTITY, "Patient.birthDate"))
    if payload.get("gender") not in ("male", "female"):
        out.append(_issue("gender wajib male atau female (MPI)",
                          L_PATIENT_IDENTITY, "Patient.gender"))
    addresses = payload.get("address") or []
    if not addresses:
        out.append(_issue("Pasien dengan NIK wajib punya address (MPI)",
                          L_PATIENT_IDENTITY, "Patient.address"))
    else:
        admin = [e for e in (addresses[0].get("extension") or [])
                 if e.get("url") == ADMIN_CODE_URL]
        subs = {e.get("url") for e in admin[0].get("extension") or []} \
            if admin else set()
        if not admin or not set(_ADMIN_SUBS) <= subs:
            out.append(_issue(
                "address wajib punya administrativeCode berisi"
                " province/city/district/village/rt/rw",
                L_PATIENT_IDENTITY, "Patient.address[0].extension"))
    if "multipleBirthBoolean" not in payload \
            and "multipleBirthInteger" not in payload:
        out.append(_issue("Elemen wajib belum diisi: Patient.multipleBirth[x]",
                          R_WAJIB_MISSING, "Patient.multipleBirth[x]"))
    return out
