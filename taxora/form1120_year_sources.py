"""Year-specific source pins and form facts for the business return builders.

2025 sources keep using ``taxora.source_registry.require_verified``.  The 2024
sources below were downloaded from the official IRS prior-year URLs and pinned
by SHA-256; every pin is checked against the local reference PDF when that file
is present (the reference folder is not part of the git repository).

Form facts recorded here are taken from the printed 2024 forms:

* 2024 Form 1120 page 1 line 32 is "Reserved for future use" (2025 line 32 is
  the section 1062 first installment), so a 2024 return must leave it at zero;
  lines 35/36 measure line 33 against lines 31 and 34 only (2024 p. 1).
* 2024 Form 1120 Schedule J has line 22 ("Elective payment election amount from
  Form 3800") and line 23 = 19 + 21 + 22; 2025 splits line 22 into 22a/22b
  (Form 1120 2024 p. 3; Form 1120 2025 p. 3).
* 2024 Form 1065 page 1 line 32 is the single overpayment line (2025 uses 32a
  and adds direct deposit rows 32b-32d).
* 2024 Form 1125-A is the same file as the 2025 map (identical SHA-256) and
  Form 1125-E is Rev. October 2016 for both years.
"""
from pathlib import Path

from taxora.model import validate_year as _validate_year
from taxora.source_registry import SourceRegistryError, require_verified

SUPPORTED_YEARS = (2024, 2025)
_ROOT = Path(__file__).resolve().parent.parent
_IRS_PRIOR = "https://www.irs.gov/pub/irs-prior/"
_IRS_PDF = "https://www.irs.gov/pub/irs-pdf/"

# form_id -> (file name, sha256, url, reference folder)
PINS_2024 = {
    "f1120": ("f1120--2024.pdf", "abf0266bdbea750c05e53fc9f771f428d32d18e4508d1c0dd4827486aba2d7fc",
              _IRS_PRIOR + "f1120--2024.pdf", "2024"),
    "i1120": ("i1120--2024.pdf", "adb05b78d6dc3d2e7ec3856f235fcd55d9adcb6b0a7d04ced58601d99341af16",
              _IRS_PRIOR + "i1120--2024.pdf", "2024"),
    "f1120s": ("f1120s--2024.pdf", "02cd70856f7387b51a628fc116a7f12745e45781ccc48bf0d5b86d97a5a3167c",
               _IRS_PRIOR + "f1120s--2024.pdf", "2024"),
    "i1120s": ("i1120s--2024.pdf", "9de86b9c588f868cf202515f1674723667dae0db25a28590a3896eb4e343e989",
               _IRS_PRIOR + "i1120s--2024.pdf", "2024"),
    "f1120ssk": ("f1120ssk--2024.pdf", "c90fec338c02c39e56cc2dd6ebd8c5e921ec5b653cd75b149c040f88e2e54be4",
                 _IRS_PRIOR + "f1120ssk--2024.pdf", "2024"),
    "i1120ssk": ("i1120ssk--2024.pdf", "363a3f9cbe24af1b646106f0510f075319dacfaef557e4ad61fc5860113f076d",
                 _IRS_PRIOR + "i1120ssk--2024.pdf", "2024"),
    "f1120ssd": ("f1120ssd--2024.pdf", "020e01a2ab8c9fa75821c52d6ca8bb97033d5ff4de59262664bb390ad2cd1979",
                 _IRS_PRIOR + "f1120ssd--2024.pdf", "2024"),
    "f1120sd": ("f1120sd--2024.pdf", "c0e39390d07dbff9bd2312d572c3abbb8f2ed1161c30e2b730db9ebb64fb7f70",
                _IRS_PRIOR + "f1120sd--2024.pdf", "2024"),
    "i1120sd": ("i1120sd--2024.pdf", "1449d045441e648dafb343226f37def9fc6777774049f1da8ecea73f66eeeda0",
                _IRS_PRIOR + "i1120sd--2024.pdf", "2024"),
    "f1065": ("f1065--2024.pdf", "0e090f62c33132f08628c72c964cc7359f4cbbf75581786d1ffb7999ee2f01e4",
              _IRS_PRIOR + "f1065--2024.pdf", "2024"),
    "i1065": ("i1065--2024.pdf", "20a11d2179071c84e0ad5f76571f252933c9a0e2c17f678c55846e3cb5fb4e25",
              _IRS_PRIOR + "i1065--2024.pdf", "2024"),
    "f1065sk1": ("f1065sk1--2024.pdf", "58e55bd504214d6678801fda33917a851fbdf6e26e7140fc9d1bc3d5b7902f9f",
                 _IRS_PRIOR + "f1065sk1--2024.pdf", "2024"),
    "i1065sk1": ("i1065sk1--2024.pdf", "0b2fc2110bf629d7a0b46b04c5ff05a9f82feb5a6ea2b267434cc3dcc9ce968c",
                 _IRS_PRIOR + "i1065sk1--2024.pdf", "2024"),
    "f1065sd": ("f1065sd--2024.pdf", "e059dc5ce907a7331f8e8519ebf63d772fc6a3346443f55f495105b82497a18c",
                _IRS_PRIOR + "f1065sd--2024.pdf", "2024"),
    "i1065sd": ("i1065sd--2024.pdf", "17e03060f3a6b166da973fdf8e669b66b9b7a30a2aee6277220d408591fa45e4",
                _IRS_PRIOR + "i1065sd--2024.pdf", "2024"),
    "f1065sk2": ("f1065sk2--2024.pdf", "dff5045bb83174415d8a96274169df8966ab81427af18847cfc6225ba52fa332",
                 _IRS_PRIOR + "f1065sk2--2024.pdf", "2024"),
    "f1065sk3": ("f1065sk3--2024.pdf", "b41b8b23a112001417fa72e39bd390f030f5d5b85db2fc2f716e2572273209da",
                 _IRS_PRIOR + "f1065sk3--2024.pdf", "2024"),
    "f1125a": ("f1125a--2024.pdf", "447270f7a058c5b8e3f3e31853bf2bf97470ccc0f5f07359fbcd5ec6a23be5c2",
               _IRS_PRIOR + "f1125a--2024.pdf", "2024"),
    "f1125e": ("f1125e.pdf", "7d3295ba7039b4b0e84786f75f481dd1ca98df10c0695fade6fdaacc6817e729",
               _IRS_PDF + "f1125e.pdf", "2025"),
    "f4797": ("f4797--2024.pdf", "713742c771b87bfa0d0b5fea12db14fbe75197d6a600bdd198836dfb69f595e0",
              _IRS_PRIOR + "f4797--2024.pdf", "2024"),
    "i4797": ("i4797--2024.pdf", "5566b095b34c212e5e2a572adeee83c665173a89a6f0d332dc7490eae269fb59",
              _IRS_PRIOR + "i4797--2024.pdf", "2024"),
    "f4562": ("f4562--2024.pdf", "5a7b8d23cf88e21a57ad7fe3d22294941a8f1161b7a5600ffcd05fa0f6b351a5",
              _IRS_PRIOR + "f4562--2024.pdf", "2024"),
    "i4562": ("i4562--2024.pdf", "481c54f34347261dc50346c53cb0a6638344743f1c89bfd2d9212b30e9045529",
              _IRS_PRIOR + "i4562--2024.pdf", "2024"),
    "f7205": ("f7205--2023.pdf", "fe61e0c1e5797859d00e03306f22d988c1de9086fed75ffa56b3dc7ca8b33ae1",
              _IRS_PRIOR + "f7205--2023.pdf", "2024"),
    # Rev. December 2024: its worksheet is the one "for tax years beginning on or after January 1, 2024"
    # (the Rev. December 2023 instructions give the 2023 amounts). Changed 2026-12-24.
    "i7205": ("i7205--2024.pdf", "6c943c482b3da64f9c916e1afa782b3e98565f2bbd416fd51b2ca784048d1227",
              _IRS_PRIOR + "i7205--2024.pdf", "2024"),
    "f1120sm3": ("f1120sm3--2019.pdf", "2e53aa4f016b7a0d257c797421cc7ac740f4e5b1cc0596f23c774bb6beae5d57",
                 _IRS_PRIOR + "f1120sm3--2019.pdf", "2024"),
    "f1065sm3": ("f1065sm3--2021.pdf", "e4089c97675ba01eb02d53e8a549e6b41f83f4d72fe33e25ac45172470f858c9",
                 _IRS_PRIOR + "f1065sm3--2021.pdf", "2024"),
    "i1065sm3": ("i1065sm3--2023.pdf", "086c4b79384e4c350ee561b3fe55d7afc7f25535b376d28297b2c87d47345f10",
                 _IRS_PRIOR + "i1065sm3--2023.pdf", "2024"),
    "f1120h": ("f1120h--2024.pdf", "9d78b08c745e6f50c4797a77add349d8cb56af5e478e34022ff38d763da9c3ea",
               _IRS_PRIOR + "f1120h--2024.pdf", "2024"),
    "i1120h": ("i1120h--2024.pdf", "724848a5d49161c4d324b8f88df1b1900e6cdc54bc86dc17bf0956a704eb9850",
               _IRS_PRIOR + "i1120h--2024.pdf", "2024"),
}


def validate_business_year(tax_year):
    """Accept only the years the business builders have sources for (2024, 2025)."""
    _validate_year(tax_year)
    if tax_year not in SUPPORTED_YEARS:
        raise ValueError(f"Business return builders support tax years {SUPPORTED_YEARS[0]} and "
                         f"{SUPPORTED_YEARS[1]}, not {tax_year}.")
    return tax_year


def _local_path(tax_year, form_id):
    _, _, _, folder = PINS_2024[form_id]
    return _ROOT / "references" / "federal" / "irs" / folder / PINS_2024[form_id][0]


def business_source(form_id, tax_year):
    """Return the verified source for a business form, or raise SourceRegistryError.

    For 2025 this is the existing registry check.  For 2024 the pin above is used
    and, when the reference PDF exists locally, its SHA-256 must match the pin.
    """
    validate_business_year(tax_year)
    if tax_year == 2025:
        return require_verified(form_id, tax_year)
    if form_id not in PINS_2024:
        raise SourceRegistryError(f"no registered 2024 source for {form_id}")
    _, sha, url, _ = PINS_2024[form_id]
    path = _local_path(tax_year, form_id)
    if path.is_file():
        import hashlib
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != sha:
            raise SourceRegistryError(
                f"local reference {path.name} does not match the pinned 2024 SHA-256 for {form_id}")
    return {"form_id": form_id, "tax_year": 2024, "url": url, "sha256": sha, "status": "verified"}


def verify_reference_files(tax_year=2024):
    """Verify every local 2024 reference PDF against its pin. Returns sorted missing names."""
    validate_business_year(tax_year)
    if tax_year != 2024:
        return []
    import hashlib
    missing = []
    for form_id, (name, sha, _url, folder) in PINS_2024.items():
        path = _ROOT / "references" / "federal" / "irs" / folder / name
        if not path.is_file():
            missing.append(name)
            continue
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            raise SourceRegistryError(f"2024 reference {name} does not match its pinned SHA-256 ({form_id})")
    return sorted(missing)


def form_facts(tax_year):
    """Printed-form facts that differ between 2024 and 2025 for the business builders."""
    validate_business_year(tax_year)
    if tax_year == 2024:
        return {
            "tax_year": 2024,
            "section_1062_on_1120_page1": False,
            "section_1062_on_1120_schedule_j": False,
            "form1120_owed_against": ("31", "34"),
            "schedule_j_payment_lines": ("13", "14", "15", "16", "17", "18",
                                         "20a", "20b", "20c", "20z", "22"),
            "schedule_j_elective_payment_line": "22",
            "form1065_overpayment_line": "32",
            "form1125_revisions": {"f1125a": "2024", "f1125e": "Rev. October 2016"},
        }
    return {
        "tax_year": 2025,
        "section_1062_on_1120_page1": True,
        "section_1062_on_1120_schedule_j": True,
        "form1120_owed_against": ("31", "32", "34"),
        "schedule_j_payment_lines": ("13", "14", "15", "16", "17", "18",
                                     "20a", "20b", "20c", "20z", "22a", "22b"),
        "schedule_j_elective_payment_line": "22a",
        "form1065_overpayment_line": "32a",
        "form1125_revisions": {"f1125a": "December 2024", "f1125e": "Rev. October 2016"},
    }
