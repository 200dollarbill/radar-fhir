"""The local ICD-10 list (doctor workspace D9), stored once as a FHIR ValueSet."""
import json
from pathlib import Path

from .repositories import resources as res

ICD10_SYSTEM = "http://hl7.org/fhir/sid/icd-10"
VALUESET_ID = "prata-icd10"
ICD10_FILE = Path(__file__).resolve().parent / "data" / "icd10-prata.json"


def _from_file() -> dict:
    with open(ICD10_FILE, encoding="utf-8") as fh:
        return json.load(fh)


def load_icd10(conn, *, overwrite=False) -> bool:
    """Store the file's ValueSet. Leaves a stored one alone unless asked;
    True when written."""
    if not overwrite and res.exists(conn, "ValueSet", VALUESET_ID):
        return False
    res.put(conn, "ValueSet", VALUESET_ID, _from_file())
    return True


def icd10_concepts(conn) -> dict:
    """code -> display of the stored list; empty when it is missing."""
    doc = res.get(conn, "ValueSet", VALUESET_ID) or {}
    out = {}
    for inc in (doc.get("compose") or {}).get("include") or []:
        if inc.get("system") != ICD10_SYSTEM:
            continue
        for c in inc.get("concept") or []:
            out[c["code"]] = c.get("display", "")
    return out
