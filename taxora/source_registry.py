"""Authoritative source registry: (form or instruction id, tax year) -> official URL, SHA-256, status.

Status values:
  verified   - the official PDF was re-downloaded and its SHA-256 matches the pin.
  unverified - a pin exists or was taken from a fresh download, but the entry is not
               cleared for computation.
  blocked    - the official source could not be obtained or read.

Only verified entries with a 64-hex SHA-256 may back a computing module (any entry whose
``used_by`` is non-empty). Lookups for unregistered (form, year) pairs fail closed.
Every pin here was checked against a fresh download in the notes for item 1.3.
"""
from dataclasses import dataclass
from typing import Optional
import re

VERIFIED = "verified"
UNVERIFIED = "unverified"
BLOCKED = "blocked"
STATUSES = (VERIFIED, UNVERIFIED, BLOCKED)

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class SourceRegistryError(ValueError):
    pass


@dataclass(frozen=True)
class Source:
    form_id: str
    year: int
    url: str
    sha256: Optional[str]
    status: str
    used_by: tuple = ()
    note: str = ""


_IRS_PRIOR = "https://www.irs.gov/pub/irs-prior/"
_IRS_PDF = "https://www.irs.gov/pub/irs-pdf/"

SOURCES = (
    # Form 1040 family
    Source("f1040", 2025, _IRS_PRIOR + "f1040--2025.pdf",
           "3d31c226df0d189ced80e039d01cf0f8820c1019681a0f0ca6264de277b7e982", VERIFIED,
           used_by=("taxora/form1040_print.py",),
           note="Fresh IRS download SHA-256 verified during source-registry review; captions and line order back the 2025 Form 1040 print summary."),
    Source("f1040s1", 2025, _IRS_PRIOR + "f1040s1--2025.pdf",
           "8dafec719f6a4716c259a2bdaca546d9bb9e262d1eabef885fe116a7327458fa", VERIFIED,
           used_by=("taxora/form1040_schedule1_wiring.py",),
           note="Verified Schedule 1 line 10 routing for reviewed Schedule C/E income."),
    Source("f1040s8", 2025, _IRS_PRIOR + "f1040s8--2025.pdf",
           "6936462d67e2309d14a795aa0b88ef613cc6d79617431cfda3a2edf44aea52db", VERIFIED,
           used_by=("taxora/individual_credits.py",), note="Fresh IRS download; 2025 Schedule 8812."),
    Source("i1040s8", 2025, _IRS_PRIOR + "i1040s8--2025.pdf",
           "bb9788cdf068f9d3a666b2fc351b6bd963e1e848f295d0d01df63848628e1794", VERIFIED,
           used_by=("taxora/individual_credits.py",), note="Fresh IRS download; 2025 Schedule 8812 instructions."),
    Source("f8959", 2025, _IRS_PRIOR + "f8959--2025.pdf",
           "13e64004948331d2b708c80b1b664bf69675028edd0b84f2de6e3ca9afaa996d", VERIFIED,
           used_by=("taxora/individual_payroll.py", "taxora/individual_credits.py"),
           note="Fresh IRS download; 2025 Form 8959."),
    Source("i8959", 2025, _IRS_PRIOR + "i8959--2025.pdf",
           "1d223be73b4bac959a00e9b55784297bafa73a986567987c083671abf687b68f", VERIFIED,
           used_by=("taxora/individual_payroll.py", "taxora/individual_credits.py"),
           note="Fresh IRS download; 2025 Form 8959 instructions."),
    Source("i1040gi", 2025, _IRS_PRIOR + "i1040gi--2025.pdf",
           "482e9c487c608f1bbeaceef35bc3c0933e8b35443cfff447e4279d590468364a", VERIFIED,
           used_by=("taxora/individual_payroll.py", "taxora/individual_regular_tax.py"),
           note="Fresh IRS download; 2025 Form 1040 instructions."),
    Source("f8863", 2025, _IRS_PRIOR + "f8863--2025.pdf",
           "a251a1cfbd613d5dd81646b276b1cc3562d7efb8bed969491eada7c8eb0d8e00", VERIFIED,
           used_by=("taxora/form8863.py",), note="Fresh IRS download; 2025 Form 8863."),
    Source("i8863", 2025, _IRS_PRIOR + "i8863--2025.pdf",
           "195cfd5e93892f0db4162c5b8882236c4d27b26e2934ed99493743ceccf9ea29", VERIFIED,
           used_by=("taxora/form8863.py",), note="Fresh IRS download; 2025 Form 8863 instructions."),
    Source("f1040sa", 2025, _IRS_PRIOR + "f1040sa--2025.pdf",
           "c14acf3478f4c33f27ac6e8ecd9f94b6fb25b16745b341728bd27847d2ef56bb", VERIFIED,
           note="Matches PROGRESS.md pin."),
    Source("f1040sb", 2025, _IRS_PRIOR + "f1040sb--2025.pdf",
           "dd1ec3719954532bd219343d81385a2ada3c8e9573fc755a3893f1fbbecc63e2", VERIFIED,
           note="Full SHA from fresh download; matches PROGRESS.md 8-char prefix."),
    Source("f1040sc", 2025, _IRS_PRIOR + "f1040sc--2025.pdf",
           "ddf401dbe060467d39f90ad2abf645df1de31512821a150dc68a3882bbf19716", VERIFIED,
           note="Full SHA from fresh download; matches PROGRESS.md 8-char prefix."),
    Source("f1040se", 2025, _IRS_PRIOR + "f1040se--2025.pdf",
           "c5e2c8fa0ec5ee9153a0167734df634afe0ea8bb8483040766e5f4b1b12780f3", VERIFIED,
           note="Full SHA from fresh download; matches PROGRESS.md 8-char prefix."),
    Source("f1040sse", 2025, _IRS_PRIOR + "f1040sse--2025.pdf",
           "05bc2b3e1dfca65d8c6fc6d652af4fa3736e953c6575d6e9f82590484677d347", VERIFIED,
           used_by=("taxora/individual_payroll.py",), note="Matches PROGRESS.md pin."),
    Source("i1040sse", 2025, _IRS_PRIOR + "i1040sse--2025.pdf",
           "ea9e3120706f9d5e21ce1c6cbec256b5e2e2bf02c44759773d9236462cf4d800", VERIFIED,
           used_by=("taxora/individual_payroll.py",), note="Fresh IRS download; 2025 Schedule SE instructions."),
    Source("f1040sd", 2025, _IRS_PDF + "f1040sd.pdf",
           "90564c8b7e49280363612639b804d113ebedb516c2e87c70649f29c844da1d2e", VERIFIED,
           used_by=(), note="Printed 2025 Schedule D. Matches PROGRESS.md pin."),
    Source("i1040sd", 2025, _IRS_PRIOR + "i1040sd--2025.pdf",
           "650643a686378b7573e4f4476ee4e7c9f9bab1384314dca32dc336f7b2276002", VERIFIED,
           used_by=("taxora/capital_loss_carryover.py",), note="Matches PROGRESS.md pin."),
    Source("i1040sca", 2025, _IRS_PRIOR + "i1040sca--2025.pdf",
           "b0999b12d9dc4b13868501a9c1879011c00d2fc035f13a1391251d355a6242c8", VERIFIED,
           note="Matches PROGRESS.md pin."),
    Source("f1041", 2025, _IRS_PRIOR + "f1041--2025.pdf",
           "95540fbdb580102735b89866554bb0b556d37f3e6c8781c677c8398db7908c10", VERIFIED,
           used_by=("taxora/form1041_chain.py",),
           note="Fresh IRS download SHA-256 verified 2026-12-09; Form 1041 page 1 and Schedule B line anchors."),
    Source("i1041", 2025, _IRS_PRIOR + "i1041--2025.pdf",
           "46b0412208e267bc26c3fd1542983a9a376c2685279286f5e285773b3196ffbb", VERIFIED,
           used_by=("taxora/form1041_chain.py",),
           note="Fresh IRS download SHA-256 verified 2026-12-09; Form 1041 tax rates and qualified-dividend worksheet."),
    Source("f1041sd", 2025, _IRS_PRIOR + "f1041sd--2025.pdf",
           "de162bf099b473b182ff3d15dc0926bead7c1f86444ccbd669705d53db11fc3a", VERIFIED,
           used_by=("taxora/form1041_chain.py",),
           note="Fresh IRS download SHA-256 verified 2026-12-09; Schedule D retained-gain line anchors."),
    Source("i1041sd", 2025, _IRS_PRIOR + "i1041sd--2025.pdf",
           "edd9b0d88fac965c62da8e9ba5fb8f7ee18a90a3b57f03bac3cc6ea0fdec97c8", VERIFIED,
           used_by=("taxora/form1041_chain.py",),
           note="Fresh IRS download SHA-256 verified 2026-12-09; Schedule D Part V and tax-worksheet rules."),
    Source("f8995", 2025, _IRS_PRIOR + "f8995--2025.pdf",
           "55380ad230303e1586ce97f0f224265b8337ad18c9204f0fb7325e95a76b5cde", UNVERIFIED,
           note="Fresh download; printed 2025. No repo pin. Not computed; Form 8995-A is used."),
    Source("f8995a", 2025, _IRS_PRIOR + "f8995a--2025.pdf",
           "3362db81b8ef60cfaa93354858c6c92bac16e63984be0805c6479d272a6ec9aa", VERIFIED,
           used_by=("taxora/form8995a.py",), note="Matches PROGRESS.md pin."),

    # Business and other forms
    Source("f1120", 2025, _IRS_PRIOR + "f1120--2025.pdf",
           "016c7fb4042a565c23a98014b17019af7ddc89e3260dd3f926b84d6688b7be6e", VERIFIED,
           note="Matches PROGRESS.md pin."),
    Source("i1120", 2025, _IRS_PRIOR + "i1120--2025.pdf",
           "49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358", VERIFIED,
           used_by=("taxora/corporate_nol_roll.py",), note="Matches PROGRESS.md pin."),
    Source("f706", 2025, _IRS_PRIOR + "f706--2025.pdf",
           "7cd9b5370e1eb29f89916a00fe4fd762b13f3244926a4d1d0818385e1415885d", VERIFIED,
           used_by=("taxora/form706.py",), note="Matches the pinned 2025 IRS Form 706."),
    Source("i706", 2025, _IRS_PRIOR + "i706--2025.pdf",
           "2a770dc8b7866838395d272b0ccfd4c6d4dc24efa6a1d9adf05c28f19f3d0411", VERIFIED,
           used_by=("taxora/form706.py",), note="Matches the pinned 2025 Form 706 instructions."),
    Source("f709", 2025, _IRS_PRIOR + "f709--2025.pdf",
           "e84d666fa09fccceaac3c5408e4b0fab8528efa8122fb528e8fbe43d2a6273dc", VERIFIED,
           used_by=("taxora/form709.py",), note="Matches the pinned 2025 IRS Form 709."),
    Source("i709", 2025, _IRS_PRIOR + "i709--2025.pdf",
           "7de1ce3877fc368ec6ed685d49c5ff62face9cfb137538d70d95f08a47b75bcf", VERIFIED,
           used_by=("taxora/form709.py",), note="Matches the pinned 2025 Form 709 instructions."),
    Source("f990ez", 2025, _IRS_PRIOR + "f990ez--2025.pdf",
           "290b3f9018ae12837b0ffdc32a8cb7beca78917caffdaf313c85d17d4e73a27c", VERIFIED,
           used_by=("taxora/form990ez.py",), note="Matches the pinned 2025 IRS Form 990-EZ."),
    Source("i990ez", 2025, _IRS_PRIOR + "i990ez--2025.pdf",
           "966672706e26f6e2e8fb42755af210b0a84dd06f6d1a93027e6524b07b1650c7", VERIFIED,
           used_by=("taxora/form990ez.py",), note="Matches the pinned 2025 Form 990-EZ instructions."),
    Source("f3800", 2025, _IRS_PRIOR + "f3800--2025.pdf",
           "cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555", VERIFIED,
           used_by=("taxora/form3800.py",), note="Matches PROGRESS.md pin."),
    Source("f4562", 2025, _IRS_PRIOR + "f4562--2025.pdf",
           "c05f9d1f5e26b1b21e18b0a13adbbcd3d568bb9f3ca53bd7bba7c795c7799b4a", VERIFIED,
           used_by=("taxora/form4562_listed_property.py",), note="Matches PROGRESS.md pin."),
    Source("i4562", 2025, _IRS_PRIOR + "i4562--2025.pdf",
           "5c1c95b78d557130f2afa0bd192bef352ef65e42ae6210fbc457f1c7ff086020", VERIFIED,
           used_by=("taxora/form4562_listed_property.py", "taxora/form4562_amortization.py"),
           note="Matches PROGRESS.md pin."),
    Source("p946", 2025, _IRS_PRIOR + "p946--2025.pdf",
           "07fadfb2a6ee34767d77b9a2d3a28413c4afa2d0bd2f0488fd6a4b1b9b5904c4", VERIFIED,
           used_by=("taxora/macrs.py",), note="Fresh IRS download SHA-256 verified 2026-12-09; 2025 MACRS Tables A-1 to A-5."),
    Source("f4797", 2025, _IRS_PRIOR + "f4797--2025.pdf",
           "e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54", VERIFIED,
           used_by=("taxora/form4797.py",), note="Matches PROGRESS.md pin."),
    Source("f4835", 2025, _IRS_PRIOR + "f4835--2025.pdf",
           "8ecc6172e79daf0224b596a4a3f7cc03f481203a71a764544ecd178a939b7b5c", VERIFIED,
           used_by=("taxora/farm_rental_4835.py",), note="Matches PROGRESS.md pin."),
    Source("f6251", 2025, _IRS_PRIOR + "f6251--2025.pdf",
           "6995bfd29c6fe1b80fdc396c9c4796c7cef58a966070db0346721eae815fea3f", VERIFIED,
           used_by=("taxora/amt_6251.py",), note="Matches PROGRESS.md pin."),
    Source("i6251", 2025, _IRS_PRIOR + "i6251--2025.pdf",
           "b130e87362006177794ac29affd2637652cc4c8c03e54227891e2d1b9c976753", VERIFIED,
           note="Matches PROGRESS.md pin."),
    Source("f8582", 2025, _IRS_PRIOR + "f8582--2025.pdf",
           "d929884fe07b58aca9561aefbfe9fe2196d9e8526b4726e49460589501080537", VERIFIED,
           used_by=("taxora/form8582.py",), note="Matches PROGRESS.md pin."),
    Source("i8582", 2025, _IRS_PRIOR + "i8582--2025.pdf",
           "76787e11a385d1205faf70a07924cdec4efd5e66628e6f47e5316d29e6035f71", VERIFIED,
           used_by=("taxora/form8582_allocation.py",), note="Matches PROGRESS.md pin."),
    Source("f8949", 2025, _IRS_PDF + "f8949.pdf",
           "274513891e4e281d11e14286f14b9df724c24b6030fca0f0681da64fb2e7f525", VERIFIED,
           used_by=("taxora/form8949.py",), note="Printed 2025. Matches PROGRESS.md pin."),
    Source("f8990", 2025, _IRS_PRIOR + "f8990--2025.pdf",
           "60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5", VERIFIED,
           used_by=("taxora/business_interest_8990.py",), note="Matches PROGRESS.md pin."),
    Source("i8990", 2025, _IRS_PRIOR + "i8990--2025.pdf",
           "001d2a9c1f4ca0d74226bc763d73049f5088ab2d5c3f2553b2dfa107de19a2f3", VERIFIED,
           note="Full SHA from fresh download; matches PROGRESS.md 8-char prefix."),
    Source("f8960", 2025, _IRS_PRIOR + "f8960--2025.pdf",
           "9b323b7166b5845a776f781b8c82eef94ccd998354e88fc33a1051c3b3789731", VERIFIED,
           used_by=("taxora/niit_8960.py",), note="Fresh IRS download; 2025 Form 8960."),
    Source("i8960", 2025, _IRS_PDF + "i8960.pdf",
           "b10fbb23ff4a053db197285497a00914c558e3ae0cdf5c956b7c0c7867376428", VERIFIED,
           used_by=("taxora/niit_8960.py",), note="Printed 2025 instructions. Matches niit_8960.py docstring."),
    Source("p915", 2025, _IRS_PRIOR + "p915--2025.pdf",
           "44c4053dab046c737e4eadff7cf8a8d23fe55d6147bde995c6055b55af6db22b", VERIFIED,
           used_by=("taxora/social_security_taxable.py",),
           note="Full SHA from fresh download; matches PROGRESS.md 8-char prefix."),
)


def _index():
    return {(s.form_id, s.year): s for s in SOURCES}


def validate_source(src):
    """Raise SourceRegistryError if one entry is not fit to be relied on."""
    if not isinstance(src.form_id, str) or not src.form_id.strip():
        raise SourceRegistryError("source form id is required")
    if type(src.year) is not int or src.year < 2010:
        raise SourceRegistryError(f"{src.form_id}: invalid source year")
    if (not isinstance(src.url, str) or not src.url.startswith("https://")
            or "irs.gov/" not in src.url):
        raise SourceRegistryError(f"{src.form_id} {src.year}: URL must be an official HTTPS IRS source")
    if src.status not in STATUSES:
        raise SourceRegistryError(f"{src.form_id} {src.year}: unknown status {src.status!r}")
    if not src.sha256:
        raise SourceRegistryError(f"{src.form_id} {src.year}: missing sha256")
    if not _SHA256_RE.match(src.sha256):
        raise SourceRegistryError(f"{src.form_id} {src.year}: malformed sha256")
    if (not isinstance(src.used_by, tuple)
            or any(not isinstance(module, str) or not module.strip() for module in src.used_by)):
        raise SourceRegistryError(f"{src.form_id} {src.year}: used_by must contain module path strings")
    if not isinstance(src.note, str):
        raise SourceRegistryError(f"{src.form_id} {src.year}: source note must be text")
    if src.used_by and src.status != VERIFIED:
        raise SourceRegistryError(
            f"{src.form_id} {src.year}: status {src.status!r} cannot back computing modules {src.used_by}")


def validate_registry():
    seen = set()
    for src in SOURCES:
        key = (src.form_id, src.year)
        if key in seen:
            raise SourceRegistryError(f"duplicate registry entry {key}")
        seen.add(key)
        validate_source(src)


def get_source(form_id, year):
    try:
        return _index()[(form_id, year)]
    except KeyError:
        raise SourceRegistryError(f"no registered source for {form_id} {year}") from None


def require_verified(form_id, year):
    """Return the entry only if it is verified with a valid pin; otherwise refuse."""
    src = get_source(form_id, year)
    validate_source(src)
    if src.status != VERIFIED:
        raise SourceRegistryError(f"{form_id} {year} is {src.status}, not verified")
    return src
