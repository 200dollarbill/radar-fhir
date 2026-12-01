"""Synthetic NIK rule for records made through the web (admin dashboard spec A1).

Real identities never enter through the website: a Patient or Practitioner
created over HTTP, or one whose NIK is changed, needs a 16-digit NIK starting
9900. Seeded records keep their NIKs and stay editable. The laptop CLI does not
pass through here."""

import re

NIK_SYSTEM = "https://fhir.kemkes.go.id/id/nik"
DIGITS = re.compile(r"[0-9]+")  # ASCII only: str.isdigit() accepts fullwidth
PREFIX = "9900"


def value(resource):
    """The NIK as sent (any type), "" if the NIK entry has no value, None if
    absent. Malformed identifiers count as absent; validation reports them."""
    idents = (resource or {}).get("identifier") if isinstance(resource, dict) else None
    if not isinstance(idents, list):
        return None
    for ident in idents:
        if isinstance(ident, dict) and ident.get("system") == NIK_SYSTEM:
            v = ident.get("value")
            return "" if v is None else v
    return None


def rule(nik) -> str | None:
    """The Indonesian reason a NIK is refused, or None."""
    if nik is None or nik == "":
        return "NIK wajib diisi: 16 angka diawali 9900."
    if not isinstance(nik, str):
        return "NIK harus ditulis sebagai teks berisi 16 angka."
    if not DIGITS.fullmatch(nik):
        return ("NIK hanya boleh berisi angka: 16 angka tanpa spasi atau tanda"
                " baca.")
    if len(nik) != 16:
        return f"NIK harus 16 angka; yang diisi {len(nik)} angka."
    if not nik.startswith(PREFIX):
        return ("NIK harus diawali 9900 (NIK sintetis untuk uji coba; NIK asli"
                " tidak boleh dipakai).")
    return None


def check(resource, previous=None) -> str | None:
    """None if acceptable. On update (previous given) an unchanged NIK passes."""
    new = value(resource)
    if previous is not None and new == value(previous):
        return None
    return rule(new)
