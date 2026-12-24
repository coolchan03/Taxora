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
           "3d31c226df0d189ced80e039d01cf0f8820c1019681a0f0ca6264de277b7e982", UNVERIFIED,
           note="Fresh download; printed 2025. No repo pin and no computing module yet."),
    Source("f1040s1", 2025, _IRS_PRIOR + "f1040s1--2025.pdf",
           "8dafec719f6a4716c259a2bdaca546d9bb9e262d1eabef885fe116a7327458fa", VERIFIED,
           note="Matches PROGRESS.md pin."),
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
           note="Matches PROGRESS.md pin."),
    Source("f1040sd", 2025, _IRS_PDF + "f1040sd.pdf",
           "90564c8b7e49280363612639b804d113ebedb516c2e87c70649f29c844da1d2e", VERIFIED,
           used_by=(), note="Printed 2025 Schedule D. Matches PROGRESS.md pin."),
    Source("i1040sd", 2025, _IRS_PRIOR + "i1040sd--2025.pdf",
           "650643a686378b7573e4f4476ee4e7c9f9bab1384314dca32dc336f7b2276002", VERIFIED,
           used_by=("taxora/capital_loss_carryover.py",), note="Matches PROGRESS.md pin."),
    Source("i1040sca", 2025, _IRS_PRIOR + "i1040sca--2025.pdf",
           "b0999b12d9dc4b13868501a9c1879011c00d2fc035f13a1391251d355a6242c8", VERIFIED,
           note="Matches PROGRESS.md pin."),
    Source("f8995", 2025, _IRS_PRIOR + "f8995--2025.pdf",
           "55380ad230303e1586ce97f0f224265b8337ad18c9204f0fb7325e95a76b5cde", UNVERIFIED,
           note="Fresh download; printed 2025. No repo pin. Not computed; Form 8995-A is used."),
    Source("f8995a", 2025, _IRS_PRIOR + "f8995a--2025.pdf",
           "3362db81b8ef60cfaa93354858c6c92bac16e63984be0805c6479d272a6ec9aa", VERIFIED,
           used_by=("taxora/form8995a.py",), note="Matches PROGRESS.md pin."),

    # Business and other forms
    Source("f1120h", 2025, _IRS_PRIOR + "f1120h--2025.pdf",
           "dffaa4d3079cc0ba14e7f50c823bf19ff9595c54c274d03ffe859c60382eab6f", VERIFIED,
           used_by=("taxora/hoa_pdf.py",),
           note="2025 Form 1120-H, pinned to archived official PDF; references/federal/irs/2025/i1120h--2025.pdf is separately source pinned in taxora/rules.py."),
    Source("f1120", 2025, _IRS_PRIOR + "f1120--2025.pdf",
           "016c7fb4042a565c23a98014b17019af7ddc89e3260dd3f926b84d6688b7be6e", VERIFIED,
           used_by=("taxora/form1120_schedule_c.py", "taxora/form1120_return.py"), note="Matches PROGRESS.md pin."),
    Source("f1065", 2025, _IRS_PRIOR + "f1065--2025.pdf",
           "0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f", VERIFIED,
           used_by=("taxora/form1065_chain.py", "taxora/form1065_chain_print.py",
                    "taxora/form1065_schedules.py", "taxora/form1065_other_pass_through.py"),
           note="Official printed 2025 Form 1065; reference hash verified."),
    Source("i1065", 2025, _IRS_PRIOR + "i1065--2025.pdf",
           "f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786", VERIFIED,
           used_by=("taxora/form1065_chain.py", "taxora/form1065_other_pass_through.py"),
           note="Official 2025 Instructions for Form 1065; reference hash verified."),
    Source("f1065sm3", 2025, _IRS_PRIOR + "f1065sm3--2021.pdf",
           "e4089c97675ba01eb02d53e8a549e6b41f83f4d72fe33e25ac45172470f858c9", VERIFIED,
           used_by=("taxora/form1065_schedules.py", "taxora/form1065_m3.py"),
           note="December 2021 Schedule M-3 form remains applicable through 2025 per the 2023 instructions."),
    Source("i1065sm3", 2025, _IRS_PDF + "i1065sm3.pdf",
           "086c4b79384e4c350ee561b3fe55d7afc7f25535b376d28297b2c87d47345f10", VERIFIED,
           used_by=("taxora/form1065_schedules.py", "taxora/form1065_m3.py"),
           note="Official Instructions for Schedule M-3 (Form 1065), revised November 2023."),
    Source("f1120ss3", 2025, _IRS_PDF + "f1120ss3.pdf",
           "74a39cf3b04a97e5d9178e465ac2e1530cbdd0c0ce74cc8801f97b5b80009235", VERIFIED,
           used_by=("taxora/form1120s_m3.py",),
           note="Schedule M-3 (Form 1120-S) Rev. December 2019, the current revision for 2025 (read 2026-12-24)."),
    Source("f8813", 2025, _IRS_PRIOR + "f8813--2008.pdf",
           "6f803f18edc01170f03536c68b8073a6047d3e5b4d23e612e7afdc4245a1fb7f", VERIFIED,
           used_by=("taxora/form8813.py",),
           note="Form 8813 Rev. December 2008; irs-prior has no later revision before Rev. December 2026, so it is "
                "the voucher in use for 2025 (read 2026-12-24)."),
    Source("f1120ssb", 2025, _IRS_PDF + "f1120ssb.pdf",
           "a180dd5b655241e2459d04d2931e3a9cb6d11334cddf5d2107834f6bf9f98a99", VERIFIED,
           used_by=("taxora/form1120s_schedule_b1.py",),
           note="Schedule B-1 (Form 1120-S) Rev. December 2020 with its instructions, the current revision for 2025 "
                "(read 2026-12-24)."),
    Source("i1120ss3", 2025, _IRS_PDF + "i1120ss3.pdf",
           "64bec15a2036f70bbe5e5d3359525bff484919371bd231e2e18db28ffff10285", VERIFIED,
           used_by=("taxora/form1120s_m3.py",),
           note="Instructions for Schedule M-3 (Form 1120-S) Rev. December 2019: 'will no longer be updated "
                "annually, unless necessary' (read 2026-12-24)."),
    Source("f8996", 2025, _IRS_PDF + "f8996.pdf",
           "281599368b2fbabde08eafcdc225426a0893b1da075fa2a9e9d74ed47edd68c0", VERIFIED,
           used_by=("taxora/form8996.py",),
           note="Form 8996 Rev. December 2021, the current revision for 2025 (read 2026-12-24)."),
    Source("i8996", 2025, _IRS_PDF + "i8996.pdf",
           "ccf09a405ac71de661fc5f4a111f48a8860029b1d1732cf6b05613132da591d3", VERIFIED,
           used_by=("taxora/form8996.py",),
           note="Instructions for Form 8996 Rev. December 2024 (read 2026-12-24)."),
    Source("f8697", 2025, _IRS_PDF + "f8697.pdf",
           "d3d297657f955599a2706258848a7800c09f7f8353ecf16e3abd81193cb212c3", VERIFIED,
           used_by=("taxora/form8697_smim.py",),
           note="Form 8697 Rev. December 2025 (read 2026-12-24)."),
    Source("i8697", 2025, _IRS_PDF + "i8697.pdf",
           "216a1159c5b9c199be0bd2a1e7b8f0d7a12226f94e90bc5911a24fe0982ccbd7", VERIFIED,
           used_by=("taxora/form8697_smim.py",),
           note="Instructions for Form 8697 Rev. December 2025 (read 2026-12-24)."),
    Source("f8866", 2025, _IRS_PDF + "f8866.pdf",
           "16e17ac8bd33e81a170464d30acee2c088da2c3836b858f3331f8d3ba2fbf09a", VERIFIED,
           used_by=("taxora/form8866_passthrough.py",),
           note="Form 8866 Rev. December 2025 (read 2026-12-24)."),
    Source("i8866", 2025, _IRS_PDF + "i8866.pdf",
           "a3a296703ddf5ea6336c539f2a690c1d3d647a2744f1549dc9f61fbd5b00f4ef", VERIFIED,
           used_by=("taxora/form8866_passthrough.py",),
           note="Instructions for Form 8866 Rev. December 2025 (read 2026-12-24)."),
    Source("f7205", 2025, _IRS_PRIOR + "f7205--2023.pdf",
           "fe61e0c1e5797859d00e03306f22d988c1de9086fed75ffa56b3dc7ca8b33ae1", VERIFIED,
           used_by=("taxora/form7205.py",),
           note="December 2023 form revision is the form used for tax year 2025 per 2025 instructions."),
    Source("i7205", 2025, _IRS_PDF + "i7205.pdf",
           "78ecddf3c82c17234d9e80cf0a8098fa5f68d1204de7749b2ef712d8b96694dd", VERIFIED,
           used_by=("taxora/form7205.py",),
           note="Official instructions revised December 2025."),
    Source("f1120s", 2025, _IRS_PRIOR + "f1120s--2025.pdf",
           "c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d", VERIFIED,
           used_by=("taxora/form1120s_schedules.py", "taxora/form1120s_print.py",
                    "taxora/form1120s_m2_derive.py"),
           note="Official printed 2025 Form 1120-S; local reference SHA verified."),
    Source("i1120s", 2025, _IRS_PRIOR + "i1120s--2025.pdf",
           "eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2", VERIFIED,
           used_by=("taxora/form1120s_schedules.py", "taxora/form1120s_builtin_gains.py",
                    "taxora/form1120s_excess_net_passive.py", "taxora/form1120s_m2_derive.py",
                    "taxora/form1120s_k1_codes.py"),
           note="Official 2025 Instructions for Form 1120-S; local reference SHA verified."),
    Source("f1120ssd", 2025, _IRS_PRIOR + "f1120ssd--2025.pdf",
           "8fdd83e437cd27eb1a7fe9095973304171d48c3d82dba130a15864333c76a078", VERIFIED,
           used_by=("taxora/form1120s_builtin_gains.py",),
           note="Official 2025 Schedule D (Form 1120-S); local reference SHA verified."),
    Source("f7203", 2025, _IRS_PRIOR + "f7203--2025.pdf",
           "e138560a8c5d591f1619544cbf189658e6d4540e13e9b3726b6fcd653cb2ad1d", VERIFIED,
           used_by=("taxora/shareholder_basis.py",),
           note="Official 2025 Form 7203; pinned PDF available in references/federal/irs/2025."),
    Source("f1120ssk", 2025, _IRS_PRIOR + "f1120ssk--2025.pdf",
           "104ac7b1137cb78c9051d4e3424630dca233887f17928b311fef6fd578baacd0", VERIFIED,
           used_by=("taxora/form1120s_print.py",),
           note="Official printed 2025 Schedule K-1 (Form 1120-S); local reference SHA verified."),
    Source("i1120ssk", 2025, _IRS_PRIOR + "i1120ssk--2025.pdf",
           "fb6194da1d1f9e898385f4a5b3df1355f04c478f9422d969b182d4dc04f2a355", VERIFIED,
           used_by=("taxora/form1120s_print.py", "taxora/form1120s_k1_codes.py"),
           note="Official 2025 Instructions for Schedule K-1 (Form 1120-S); local reference SHA verified."),
    Source("f1125a", 2025, _IRS_PDF + "f1125a.pdf",
           "447270f7a058c5b8e3f3e31853bf2bf97470ccc0f5f07359fbcd5ec6a23be5c2", VERIFIED,
           used_by=("taxora/form1125a.py", "taxora/form1065_chain.py"),
           note="Official November 2024 revision applicable to tax year 2025."),
    Source("i1120", 2025, _IRS_PRIOR + "i1120--2025.pdf",
           "49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358", VERIFIED,
           used_by=("taxora/corporate_nol_roll.py", "taxora/form1120_schedule_c.py",
                    "taxora/form1120_return.py"),
           note="Matches PROGRESS.md pin."),
    Source("f1118", 2025, _IRS_PRIOR + "f1118--2025.pdf",
           "3d013b2727273854fb2888092a4c4f694f7ed9596eb861539be0474510804e00", VERIFIED,
           used_by=("taxora/form1118.py", "taxora/form1118_schedule_a_pdf.py",
                    "taxora/form1118_schedule_h_assets.py",
                    "taxora/form1118_schedule_h_assets_pdf.py",
                    "taxora/form1118_schedule_h_part_iii.py",
                    "taxora/form1118_schedule_h_part_iii_pdf.py"),
           note="Official December 2025 Form 1118."),
    Source("i1118", 2025, _IRS_PRIOR + "i1118--2025.pdf",
           "27763889bc9241a9b839ebb8137094216bf48dd6795f3d1fbf76263733c33559", VERIFIED,
           used_by=("taxora/form1118.py", "taxora/form1118_schedule_h_assets.py",
                    "taxora/form1118_schedule_h_part_iii.py"),
           note="Official December 2025 Instructions for Form 1118."),
    Source("f1118sk", 2025, _IRS_PDF + "f1118sk.pdf",
           "e31a8a3e4655ca9e4dba37d442fab4445ea934d0ca0ddb00faf5886a38d9dba3", VERIFIED,
           used_by=("taxora/form1118_schedule_k.py",),
           note="Official Schedule K (Form 1118), Rev. December 2018; still referenced by 2025 Instructions for Form 1118."),
    Source("i1118sk", 2025, _IRS_PDF + "i1118sk.pdf",
           "bc0c27359afcb799a67fb41241e2b64f0342d55afc04a07fb56d4ab212c30ba8", VERIFIED,
           used_by=("taxora/form1118_schedule_k.py",),
           note="Official Instructions for Schedule K (Form 1118), Rev. December 2018; still referenced by 2025 Instructions for Form 1118."),
    Source("f1118sl", 2025, _IRS_PRIOR + "f1118sl--2025.pdf",
           "ec3e0f4d4ecc1754dd921f09c699f41be945ada00513bb8c5efb939c666e1755", VERIFIED,
           note="Official December 2025 Schedule L (Form 1118)."),
    Source("i1118sl", 2025, _IRS_PRIOR + "i1118sl--2025.pdf",
           "777e2789c2e2d9193d131651ae3bd50bfaf3be92b523e6925d752d8ffc6f2207", VERIFIED,
           note="Official December 2025 Instructions for Schedule L (Form 1118)."),
    Source("f2439", 2025, _IRS_PDF + "f2439.pdf",
           "430e5aa3f7e79eeb600c1137dd1e0f75b2f3a94a490357defe6f6a04c44a7ecb", VERIFIED,
           used_by=("taxora/form2439.py",), note="November 2021 revision, shareholder Copy B."),
    Source("f4136", 2025, _IRS_PRIOR + "f4136--2025.pdf",
           "87ea4218f72fc7a1549d28f53e7968d6a6602a11a3be41a8e6561b3c8b35c5d6", VERIFIED,
           used_by=("taxora/form4136.py",)),
    Source("f4136sa", 2025, _IRS_PRIOR + "f4136sa--2025.pdf",
           "86ce549a7f1e44ef9dd7a800ee12063bb2755a262a4c5cb5b2a8b322c93eb411", VERIFIED,
           used_by=("taxora/form4136.py",)),
    Source("i4136", 2025, _IRS_PRIOR + "i4136--2025.pdf",
           "d3d63fc3e5af24a8d4c8466b415c3d9269233af67f24d29640a5b4581e10c9f1", VERIFIED,
           used_by=("taxora/form4136.py",)),
    Source("p510", 2025, _IRS_PDF + "p510.pdf",
           "2ac8115b2433a4a378ed57ffb61cfaea7325cf43e0a63550635951b17534f6c7", VERIFIED,
           used_by=("taxora/form4136.py",), note="Publication 510, December 2025, diesel-water emulsion blender claims."),
    Source("f8826", 2025, _IRS_PDF + "f8826.pdf",
           "480502e4167833f1758f2a0fa200c4b0b113b8cb7d7d70ae808f1812d5d16ece", VERIFIED,
           used_by=("taxora/form8826.py",), note="September 2017 revision for 2025 Form 3800 Part III 1e."),
    Source("f8611", 2025, _IRS_PDF + "f8611.pdf",
           "9ada6b3420ec591ce5b277e006dc07fcf296f78bfa422353061b8f6a6443a88e", VERIFIED,
           used_by=("taxora/hoa_form8611.py", "taxora/form1120_chain.py"),
           note="Latest IRS revision, December 2021, applicable to 2025 recapture."),
    Source("f3800", 2025, _IRS_PRIOR + "f3800--2025.pdf",
           "cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555", VERIFIED,
           used_by=("taxora/form3800.py",), note="Matches PROGRESS.md pin."),
    Source("f8810", 2025, _IRS_PRIOR + "f8810--2025.pdf",
           "54c7216971125a9108298f5ac6d6cc5ee438593471c33a3e01ac25a5d1bc0c98", VERIFIED,
           used_by=("taxora/hoa_passive_8810.py",),
           note="Official 2025 Form 8810 downloaded to canonical IRS references."),
    Source("i8810", 2025, _IRS_PRIOR + "i8810--2025.pdf",
           "f96c40cfc833011eff70802e9caa7917f648221ecdbd4a04aa97584794d7d8f1", VERIFIED,
           used_by=("taxora/hoa_passive_8810.py",),
           note="Official archived 2025 Instructions for Form 8810, revision dated October 21, 2025."),
    Source("f4562", 2025, _IRS_PRIOR + "f4562--2025.pdf",
           "c05f9d1f5e26b1b21e18b0a13adbbcd3d568bb9f3ca53bd7bba7c795c7799b4a", VERIFIED,
           used_by=("taxora/form4562_listed_property.py",), note="Matches PROGRESS.md pin."),
    Source("p946", 2025, _IRS_PDF + "p946.pdf",
           "07fadfb2a6ee34767d77b9a2d3a28413c4afa2d0bd2f0488fd6a4b1b9b5904c4", VERIFIED,
           used_by=("taxora/macrs.py", "taxora/form4562_depreciation.py", "taxora/amt_depreciation.py"),
           note="Publication 946 (2025), Tables A-1 to A-5 and A-14 to A-18; canonical IRS reference hash verified."),
    Source("i4562", 2025, _IRS_PRIOR + "i4562--2025.pdf",
           "5c1c95b78d557130f2afa0bd192bef352ef65e42ae6210fbc457f1c7ff086020", VERIFIED,
           note="Matches PROGRESS.md pin."),
    Source("f4797", 2025, _IRS_PRIOR + "f4797--2025.pdf",
           "e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54", VERIFIED,
           used_by=("taxora/form4797.py", "taxora/form1065_chain.py"), note="Matches PROGRESS.md pin."),
    Source("f4835", 2025, _IRS_PRIOR + "f4835--2025.pdf",
           "8ecc6172e79daf0224b596a4a3f7cc03f481203a71a764544ecd178a939b7b5c", VERIFIED,
           used_by=("taxora/farm_rental_4835.py",), note="Matches PROGRESS.md pin."),
    Source("f1040sf", 2025, _IRS_PRIOR + "f1040sf--2025.pdf",
           "c6f7f19e1a4f5729515b2ac4604a06e0c2215043fdf94ad0f914f76396d7ec09", VERIFIED,
           used_by=("taxora/schedule_f.py",), note="Official 2025 Schedule F; canonical reference hash verified."),
    Source("i1040sf", 2025, _IRS_PRIOR + "i1040sf--2025.pdf",
           "857bfefc9895a944b2f0094f229a59ab49e8a7395b9fad18ce85387a2e65ece2", VERIFIED,
           used_by=("taxora/schedule_f.py",), note="Official 2025 Instructions for Schedule F; canonical reference hash verified."),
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
           used_by=("taxora/business_interest_8990.py", "taxora/business_interest_8990_part2.py",
                    "taxora/business_interest_8990_schedules.py"), note="Matches PROGRESS.md pin."),
    Source("f8993", 2025, _IRS_PRIOR + "f8993--2025.pdf",
           "1d84d5af53c5ff704e4c310f3643e51d7e6eabdfebc211490f4d43c9af8ba4ad", VERIFIED,
           used_by=("taxora/form8993.py",), note="December 2025 form; includes P.L. 119-21 exclusions effective after June 16, 2025."),
    Source("i8993", 2025, _IRS_PRIOR + "i8993--2025.pdf",
           "14c03d694e0dc5e7612281f9efaad7e4e555bde7169d4ee836cddb510c5e9ef2", VERIFIED,
           used_by=("taxora/form8993.py",), note="December 2025 instructions for the Form 8993 tax year 2025 revision."),
    Source("i8990", 2025, _IRS_PRIOR + "i8990--2025.pdf",
           "001d2a9c1f4ca0d74226bc763d73049f5088ab2d5c3f2553b2dfa107de19a2f3", VERIFIED,
           used_by=("taxora/business_interest_8990.py", "taxora/business_interest_8990_part2.py",
                    "taxora/business_interest_8990_schedules.py"),
           note="Full SHA from fresh download; matches PROGRESS.md 8-char prefix."),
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
    if src.status not in STATUSES:
        raise SourceRegistryError(f"{src.form_id} {src.year}: unknown status {src.status!r}")
    if not src.sha256:
        raise SourceRegistryError(f"{src.form_id} {src.year}: missing sha256")
    if not _SHA256_RE.match(src.sha256):
        raise SourceRegistryError(f"{src.form_id} {src.year}: malformed sha256")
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
