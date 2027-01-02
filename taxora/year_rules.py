"""Per-year federal individual tax rules for 2024, 2025 and 2026 (reviewed package).

Every value below comes from the official source named in SOURCES.  Modules take
``year=2025`` by default so existing 2025 callers do not change; pass
``year=2024`` for a 2024 return.  Unknown years are refused.

Sources (pinned SHA-256 of the saved PDFs in references/federal/irs/<year>/):

2024:
- Rev. Proc. 2023-34 (2024 inflation adjustments), rp-23-34.pdf
  sha256 544ba41c7ba64f77da521e0d174a7b7394dc72b5c7c73d10adb19952d5aaae57:
  tax rate tables (.01), kiddie tax $1,300 (.02), maximum capital gains rate
  (.03), child tax credit refundable $1,700 (.05), earned income credit (.06),
  AMT exemptions/28% threshold/phaseout (.11), educator expenses $300 (.13),
  standard deduction $29,200 / $21,900 / $14,600 and aged/blind additions
  $1,550 / $1,950 (.15), section 179 $1,220,000 / $3,050,000 / $30,500 (.25),
  QBI thresholds $383,900 / $191,950 (.27), student loan interest $2,500,
  phaseout $80,000-$95,000 / $165,000-$195,000 (.30), excess business loss
  $305,000 / $610,000 (.32), unified credit $13,610,000 (.41), annual gift
  exclusion $18,000 (.43).
- 2024 Instructions for Form 1040, i1040gi--2024.pdf
  sha256 0ae53ed5020d69e6571d40cd7955b7735f44a28df483626d128628d2810e93d4:
  standard deduction dependent limits and age/blind chart (p. 34), tax table
  (pp. 64-75) and EIC table (pp. 46-56), QBI simplified threshold (p. 33),
  estimated tax (Form 1040-ES).
- 2024 Form 6251 and instructions, f6251--2024.pdf (sha256
  7fea4e4298121b6e6889f4cba3dd8209aeaab0185ddd29b6c14188ab9ab2719a) and
  i6251--2024.pdf (sha256
  5dc1083ef813964fb00ed49fefada2b562b95feaacf9807a91164090a2327ea8):
  Part I lines 1-11, exemption phaseout (line 4 MFS extra $875,950 start,
  $66,650 cap; exemptions $85,700 / $133,300 / $66,650; phaseout starts
  $609,350 / $1,218,700 / $609,350), 28% rate threshold $232,600 / $116,300
  with $4,652 / $2,326 subtraction, Part III line 19 and line 25 amounts.
- 2024 Schedule SE and instructions, f1040sse--2024.pdf (sha256
  ac8ba97e554b67275d0e888d709e0ecadc9b45634c52cd934fa9bdcfd15179b0) and
  i1040sse--2024.pdf (sha256
  8cc5629c3032491e06b72c968f7dae958e1473d744d7f0a8fd808c71cda7a30b):
  wage base $168,600, optional method maximum $6,920, farm test $10,380 /
  $7,493, 72.189% nonfarm test, CRP filing floor $434.
- 2024 Form 8960 instructions, i8960--2024.pdf (sha256
  b2befeae2ec440ab3475e8ebad50df87a308a26512c989c8f9301938a14cb9a9):
  NIIT thresholds $250,000 / $125,000 / $200,000.

2025: the values already used by the 2025 modules
(tax_table_2025.py, eic_2025.py, individual_regular_tax.py, amt_6251.py,
individual_deductions.py, schedule_se.py, niit_8960.py).

2026:
- Rev. Proc. 2025-32, rp-25-32.pdf
  sha256 e9ada115fb43a4af5ea326ca91edd40ab0bf29b9be01d2c13d7b8fa96214635b:
  tax rate tables (.01), capital gains 0/15% amounts (.03), child tax credit
  $2,200 / refundable $1,700 (.05), earned income credit (.06), section 179
  $2,560,000 / $4,090,000 / SUV $32,000 (.24), QBI thresholds (.26), standard
  deduction $32,200 / $24,150 / $16,100 and aged/blind additions $1,650 / $2,050
  with dependent floor $1,350 and earned add $450 (.14).
- Publication 1040 (2026), p1040--2026.pdf
  sha256 c2d2ddd8a3f7a6b4cf7d77b468ff69931e3ef134d855335580e61095b78fe0e9:
  2026 tax table (pp. 2-13) and EIC table (pp. 16-27), embedded exactly in
  taxora/tax_table_2026.py and taxora/eic_table_2026.py.
- 2026 Schedule SE instructions, i1040sse--2026.pdf
  sha256 7054fa6c86d893018f69d15f461430a58a1ee3759e817de660ef6cdfe84dc2c0:
  wage base $184,500, optional method maximum $7,560, farm test $11,340 / $8,186,
  72.189% nonfarm test, CRP filing floor $434.
- 2026 Form 8960 (f8960--2026.pdf, sha256
  1f830ecfc27b7500bb3057fd9a8836f521f27532d9d5d2e3a0360cc801b2c42b): NIIT
  thresholds $250,000 / $125,000 / $200,000 (unchanged by statute); the 2026
  instructions were not posted as of December 2026.
- 2026 Form 8863 (f8863--2026.pdf, sha256
  290771de5dbbbede2de9e7cb2ba8a7d51a08aa10e89b4ed74cfdbdb631af167f): education
  credit limits unchanged ($180,000 / $90,000 phase-out ends).
- 2026 Schedule 8812 (f1040s8--2026.pdf, sha256
  05b96bd809b37cfd0c223ac0909d2d82645eb8bfd6244701189f40ab8a4ab45c): CTC $2,200,
  ACTC $1,700; 2026 Schedule 8812 instructions were not posted as of December 2026.
- 2026 Schedules 2 and 3 (final forms, checked on irs.gov 2026-12-25):
  f1040s2--2026.pdf sha256
  f77ecdf5d4cd5096e544e4f93c3263bbb0bd444f4dc20b08c627b6d01190ae88 and
  f1040s3--2026.pdf sha256
  86c6d0c15c80a287c61cbc01fa9c15690aaa4bec6f4d5a918eef2c3b1703f92c. Their line layout
  is used by taxora.individual_schedules_2_3 (year=2026). The 2026 Form 1040 instructions
  (i1040gi.pdf) are still the 2025 revision plus an early-release draft; no 2026
  instruction rule is taken from the draft.
"""
from __future__ import annotations

from taxora.diagnostics import refuse

from datetime import date
from decimal import Decimal

D = Decimal
SUPPORTED_YEARS = (2024, 2025, 2026)

SOURCES = {
    2024: {
        "rev_proc": "https://www.irs.gov/pub/irs-drop/rp-23-34.pdf",
        "instructions": "https://www.irs.gov/pub/irs-prior/i1040gi--2024.pdf",
        "form_1040": "https://www.irs.gov/pub/irs-prior/f1040--2024.pdf",
        "form_6251": "https://www.irs.gov/pub/irs-prior/f6251--2024.pdf",
        "instructions_6251": "https://www.irs.gov/pub/irs-prior/i6251--2024.pdf",
        "schedule_se": "https://www.irs.gov/pub/irs-prior/f1040sse--2024.pdf",
        "instructions_schedule_se": "https://www.irs.gov/pub/irs-prior/i1040sse--2024.pdf",
        "form_8960": "https://www.irs.gov/pub/irs-prior/f8960--2024.pdf",
        "instructions_8960": "https://www.irs.gov/pub/irs-prior/i8960--2024.pdf",
        "form_8995": "https://www.irs.gov/pub/irs-prior/f8995--2024.pdf",
        "form_8995a": "https://www.irs.gov/pub/irs-prior/f8995a--2024.pdf",
        "pdf_sha256": {
            "rp-23-34.pdf": "544ba41c7ba64f77da521e0d174a7b7394dc72b5c7c73d10adb19952d5aaae57",
            "i1040gi--2024.pdf": "0ae53ed5020d69e6571d40cd7955b7735f44a28df483626d128628d2810e93d4",
            "f1040--2024.pdf": "0a7a54354283044cb41373c6faabfa50955d44bdf91b4b76fa1ca2bf13f6d718",
            "f6251--2024.pdf": "7fea4e4298121b6e6889f4cba3dd8209aeaab0185ddd29b6c14188ab9ab2719a",
            "i6251--2024.pdf": "5dc1083ef813964fb00ed49fefada2b562b95feaacf9807a91164090a2327ea8",
            "f1040sse--2024.pdf": "ac8ba97e554b67275d0e888d709e0ecadc9b45634c52cd934fa9bdcfd15179b0",
            "i1040sse--2024.pdf": "8cc5629c3032491e06b72c968f7dae958e1473d744d7f0a8fd808c71cda7a30b",
            "f8960--2024.pdf": "fca6fa8dc422ac066741f2b5ec3f8a7dea093766e405c0e261dd597c419edfb3",
            "i8960--2024.pdf": "b2befeae2ec440ab3475e8ebad50df87a308a26512c989c8f9301938a14cb9a9",
            "f8995--2024.pdf": "08f4c0332be3262fda77744c3cc1e32b03cd7a5f3ab52b748991efb273cdd822",
            "f8995a--2024.pdf": "2a6177ce524a89e16ec9ac961c7ed92ce9ff38bd569846f6d564852b4b969979",
        },
    },
    2025: {
        "instructions": "https://www.irs.gov/instructions/i1040gi",
        "form_1040": "https://www.irs.gov/pub/irs-prior/f1040--2025.pdf",
        "form_6251": "https://www.irs.gov/pub/irs-prior/f6251--2025.pdf",
        "instructions_6251": "https://www.irs.gov/pub/irs-prior/i6251--2025.pdf",
        "schedule_se": "https://www.irs.gov/pub/irs-prior/f1040sse--2025.pdf",
        "instructions_schedule_se": "https://www.irs.gov/pub/irs-prior/i1040sse--2025.pdf",
        "form_8960": "https://www.irs.gov/pub/irs-prior/f8960--2025.pdf",
        "instructions_8960": "https://www.irs.gov/pub/irs-prior/i8960--2025.pdf",
        "form_8995": "https://www.irs.gov/pub/irs-prior/f8995--2025.pdf",
        "form_8995a": "https://www.irs.gov/pub/irs-prior/f8995a--2025.pdf",
    },
    2026: {
        "rev_proc": "https://www.irs.gov/pub/irs-drop/rp-25-32.pdf",
        "tax_table": "https://www.irs.gov/pub/irs-pdf/p1040.pdf",
        "form_1040": "https://www.irs.gov/pub/irs-pdf/f1040.pdf",
        "form_1040_s1": "https://www.irs.gov/pub/irs-pdf/f1040s1.pdf",
        "form_1040_s1a": "https://www.irs.gov/pub/irs-pdf/f1040s1a.pdf",
        "form_1040_s2": "https://www.irs.gov/pub/irs-pdf/f1040s2.pdf",
        "form_1040_s3": "https://www.irs.gov/pub/irs-pdf/f1040s3.pdf",
        "form_1040_s8": "https://www.irs.gov/pub/irs-pdf/f1040s8.pdf",
        "form_6251": "https://www.irs.gov/pub/irs-pdf/f6251.pdf",
        "form_8863": "https://www.irs.gov/pub/irs-pdf/f8863.pdf",
        "instructions_8863": "https://www.irs.gov/pub/irs-pdf/i8863.pdf",
        "instructions_8995": "https://www.irs.gov/pub/irs-pdf/i8995.pdf",
        "instructions_4562": "https://www.irs.gov/pub/irs-pdf/i4562.pdf",
        "schedule_se": "https://www.irs.gov/pub/irs-pdf/f1040sse.pdf",
        "instructions_schedule_se": "https://www.irs.gov/pub/irs-pdf/i1040sse.pdf",
        "form_8960": "https://www.irs.gov/pub/irs-pdf/f8960.pdf",
        "pdf_sha256": {
            "rp-25-32.pdf": "e9ada115fb43a4af5ea326ca91edd40ab0bf29b9be01d2c13d7b8fa96214635b",
            "p1040--2026.pdf": "c2d2ddd8a3f7a6b4cf7d77b468ff69931e3ef134d855335580e61095b78fe0e9",
            "f1040--2026.pdf": "b9c7d6f6027374fdd5dc4688bd9c8b1098084fabe719910aa2607c8e897ee2ef",
            "f1040s1--2026.pdf": "975a0829bf951d2fd8e9120a7e24b795eed4d7651b0fd5969cca2c7188cb62c7",
            "f1040s1a--2026.pdf": "d9fa8bcd087b92d10cad7be644b7369e18ecd719d9524f5b0849d2a9a2840b54",
            "f1040s2--2026.pdf": "f77ecdf5d4cd5096e544e4f93c3263bbb0bd444f4dc20b08c627b6d01190ae88",
            "f1040s3--2026.pdf": "86c6d0c15c80a287c61cbc01fa9c15690aaa4bec6f4d5a918eef2c3b1703f92c",
            "f1040s8--2026.pdf": "05b96bd809b37cfd0c223ac0909d2d82645eb8bfd6244701189f40ab8a4ab45c",
            "f6251--2026.pdf": "e5fda128e9345ae30e3ac45d21abb093303018882e378b39b80303280d60d38c",
            "f8863--2026.pdf": "290771de5dbbbede2de9e7cb2ba8a7d51a08aa10e89b4ed74cfdbdb631af167f",
            "f1040sse--2026.pdf": "a42f5a19c0e84a966a49b5f4ca021d3f49c4fda2e087da0b00bf2003525f8655",
            "i1040sse--2026.pdf": "7054fa6c86d893018f69d15f461430a58a1ee3759e817de660ef6cdfe84dc2c0",
            "f8960--2026.pdf": "1f830ecfc27b7500bb3057fd9a8836f521f27532d9d5d2e3a0360cc801b2c42b",
        },
    },
}

RULES = {
    2024: {
        # Standard deduction (Rev. Proc. 2023-34 .15; i1040gi 2024 p. 34).
        "standard_deduction": {"single": D("14600"), "mfs": D("14600"), "mfj": D("29200"),
                               "qss": D("29200"), "hoh": D("21900")},
        "additional_age_blind": {"single": D("1950"), "hoh": D("1950"), "mfj": D("1550"),
                                 "qss": D("1550"), "mfs": D("1550")},
        "age_blind_birth_before": date(1960, 1, 2),
        "dependent_floor": D("1300"),
        "dependent_earned_add": D("450"),
        # Tax rate tables (Rev. Proc. 2023-34 .01; i1040gi 2024 pp. 64-75, 109).
        "brackets": {
            "single": (11600, 47150, 100525, 191950, 243725, 609350),
            "mfj": (23200, 94300, 201050, 383900, 487450, 731200),
            "mfs": (11600, 47150, 100525, 191950, 243725, 365600),
            "hoh": (16550, 63100, 100500, 191950, 243700, 609350),
        },
        "high": {
            "single": ((100525, 22, 494700), (191950, 24, 695750), (243725, 32, 2231350),
                       (609350, 35, 2962525), (None, 37, 4181225)),
            "mfj": ((201050, 22, 989400), (383900, 24, 1391500), (487450, 32, 4462700),
                    (731200, 35, 5925050), (None, 37, 7387450)),
            "mfs": ((100525, 22, 494700), (191950, 24, 695750), (243725, 32, 2231350),
                    (365600, 35, 2962525), (None, 37, 3693725)),
            "hoh": ((100500, 22, 664100), (191950, 24, 865100), (243700, 32, 2400700),
                    (609350, 35, 3131800), (None, 37, 4350500)),
        },
        # Maximum 0% and 15% capital-gain rate amounts (Rev. Proc. 2023-34 .03).
        "zero_rate_top": {"single": 47025, "mfs": 47025, "mfj": 94050, "qss": 94050, "hoh": 63000},
        "fifteen_rate_top": {"single": 518900, "mfs": 291850, "mfj": 583750, "qss": 583750, "hoh": 551350},
        # Section 199A threshold (Rev. Proc. 2023-34 .27; i1040gi 2024 p. 33).
        "qbi_threshold": {"mfj": D("383900"), "qss": D("191950"), "single": D("191950"),
                          "hoh": D("191950"), "mfs": D("191950")},
        "mfs_capital_loss_limit": D("1500"),
        "capital_loss_limit": D("3000"),
        # Form 6251 (f6251--2024 / i6251--2024; Rev. Proc. 2023-34 .11).
        "amt": {
            "exemption": {"single": D("85700"), "hoh": D("85700"), "mfj": D("133300"),
                          "qss": D("133300"), "mfs": D("66650")},
            "phase_start": {"single": D("609350"), "hoh": D("609350"), "mfj": D("1218700"),
                            "qss": D("1218700"), "mfs": D("609350")},
            "bracket": {"single": D("232600"), "hoh": D("232600"), "mfj": D("232600"),
                        "qss": D("232600"), "mfs": D("116300")},
            "subtract": {"single": D("4652"), "hoh": D("4652"), "mfj": D("4652"),
                         "qss": D("4652"), "mfs": D("2326")},
            "zero_rate_top": {"single": D("47025"), "mfs": D("47025"), "hoh": D("63000"),
                              "mfj": D("94050"), "qss": D("94050")},
            "fifteen_rate_top": {"single": D("518900"), "mfs": D("291850"), "hoh": D("551350"),
                                 "mfj": D("583750"), "qss": D("583750")},
            "mfs_extra_start": D("875950"),
            "mfs_extra_cap": D("66650"),
        },
        # NIIT thresholds (i8960--2024 line 14 table; section 1411).
        "niit_threshold": {"mfj": D("250000"), "qss": D("250000"), "mfs": D("125000"),
                           "single": D("200000"), "hoh": D("200000")},
        # Schedule SE (f1040sse--2024; i1040sse--2024).
        "se": {
            "wage_base": D("168600"),
            "optional_max": D("6920"),
            "farm_gross_limit": D("10380"),
            "profit_limit": D("7493"),
            "nonfarm_ratio": D("0.72189"),
            "crp_file_floor": D("434"),
        },
        # EIC (Rev. Proc. 2023-34 .06; i1040gi 2024 pp. 46-56).
        "eic": {
            "investment_limit": D("11600"),
            "limit": {False: (D("18591"), D("49084"), D("55768"), D("59899")),
                      True: (D("25511"), D("56004"), D("62688"), D("66819"))},
            "agi_threshold": {False: (D("10330"), D("22720")), True: (D("17250"), D("29640"))},
            # (phase-in rate, earned income amount, maximum credit, phase-out rate,
            #  threshold phaseout other, threshold phaseout MFJ) by child count.
            "statutory": {
                0: (D("0.0765"), 8260, D("632"), D("0.0765"), 10330, 17250),
                1: (D("0.34"), 12390, D("4213"), D("0.1598"), 22720, 29640),
                2: (D("0.40"), 17400, D("6960"), D("0.2106"), 22720, 29640),
                3: (D("0.45"), 17400, D("7830"), D("0.2106"), 22720, 29640),
            },
        },
    },
    2025: {
        "standard_deduction": {"single": D("15750"), "mfs": D("15750"), "mfj": D("31500"),
                               "qss": D("31500"), "hoh": D("23625")},
        "additional_age_blind": {"single": D("2000"), "hoh": D("2000"), "mfj": D("1600"),
                                 "qss": D("1600"), "mfs": D("1600")},
        "age_blind_birth_before": date(1961, 1, 2),
        "dependent_floor": D("1350"),
        "dependent_earned_add": D("450"),
        "brackets": {
            "single": (11925, 48475, 103350, 197300, 250525, 626350),
            "mfj": (23850, 96950, 206700, 394600, 501050, 751600),
            "mfs": (11925, 48475, 103350, 197300, 250525, 375800),
            "hoh": (17000, 64850, 103350, 197300, 250500, 626350),
        },
        "high": {
            "single": ((103350, 22, 508600), (197300, 24, 715300), (250525, 32, 2293700),
                       (626350, 35, 3045275), (None, 37, 4297975)),
            "mfj": ((206700, 22, 1017200), (394600, 24, 1430600), (501050, 32, 4587400),
                    (751600, 35, 6090550), (None, 37, 7593750)),
            "mfs": ((103350, 22, 508600), (197300, 24, 715300), (250525, 32, 2293700),
                    (375800, 35, 3045275), (None, 37, 3796875)),
            "hoh": ((103350, 22, 682500), (197300, 24, 889200), (250500, 32, 2467600),
                    (626350, 35, 3219100), (None, 37, 4471800)),
        },
        "zero_rate_top": {"single": 48350, "mfs": 48350, "mfj": 96700, "qss": 96700, "hoh": 64750},
        "fifteen_rate_top": {"single": 533400, "mfs": 300000, "mfj": 600050, "qss": 600050, "hoh": 566700},
        "qbi_threshold": {"mfj": D("394600"), "qss": D("197300"), "single": D("197300"),
                          "hoh": D("197300"), "mfs": D("197300")},
        "mfs_capital_loss_limit": D("1500"),
        "capital_loss_limit": D("3000"),
        "amt": {
            "exemption": {"single": D("88100"), "hoh": D("88100"), "mfj": D("137000"),
                          "qss": D("137000"), "mfs": D("68500")},
            "phase_start": {"single": D("626350"), "hoh": D("626350"), "mfj": D("1252700"),
                            "qss": D("1252700"), "mfs": D("626350")},
            "bracket": {"single": D("239100"), "hoh": D("239100"), "mfj": D("239100"),
                        "qss": D("239100"), "mfs": D("119550")},
            "subtract": {"single": D("4782"), "hoh": D("4782"), "mfj": D("4782"),
                         "qss": D("4782"), "mfs": D("2391")},
            "zero_rate_top": {"single": D("48350"), "mfs": D("48350"), "hoh": D("64750"),
                              "mfj": D("96700"), "qss": D("96700")},
            "fifteen_rate_top": {"single": D("533400"), "mfs": D("300000"), "hoh": D("566700"),
                                 "mfj": D("600050"), "qss": D("600050")},
            "mfs_extra_start": D("900350"),
            "mfs_extra_cap": D("68500"),
        },
        "niit_threshold": {"mfj": D("250000"), "qss": D("250000"), "mfs": D("125000"),
                           "single": D("200000"), "hoh": D("200000")},
        "se": {
            "wage_base": D("176100"),
            "optional_max": D("7240"),
            "farm_gross_limit": D("10860"),
            "profit_limit": D("7840"),
            "nonfarm_ratio": D("0.72189"),
            "crp_file_floor": D("434"),
        },
        "eic": {
            "investment_limit": D("11950"),
            "limit": {False: (D("19104"), D("50434"), D("57310"), D("61555")),
                      True: (D("26214"), D("57554"), D("64430"), D("68675"))},
            "agi_threshold": {False: (D("10620"), D("23350")), True: (D("17730"), D("30470"))},
            "statutory": {
                0: (D("0.0765"), 8490, D("649"), D("0.0765"), 10620, 17730),
                1: (D("0.34"), 12730, D("4328"), D("0.1598"), 23350, 30470),
                2: (D("0.40"), 17880, D("7152"), D("0.2106"), 23350, 30470),
                3: (D("0.45"), 17880, D("8046"), D("0.2106"), 23350, 30470),
            },
        },
    },
    2026: {
        # Standard deduction (Rev. Proc. 2025-32 .14).
        "standard_deduction": {"single": D("16100"), "mfs": D("16100"), "mfj": D("32200"),
                               "qss": D("32200"), "hoh": D("24150")},
        "additional_age_blind": {"single": D("2050"), "hoh": D("2050"), "mfj": D("1650"),
                                 "qss": D("1650"), "mfs": D("1650")},
        "age_blind_birth_before": date(1962, 1, 2),
        "dependent_floor": D("1350"),
        "dependent_earned_add": D("450"),
        # Tax rate tables (Rev. Proc. 2025-32 .01).
        "brackets": {
            "single": (12400, 50400, 105700, 201775, 256225, 640600),
            "mfj": (24800, 100800, 211400, 403550, 512450, 768700),
            "mfs": (12400, 50400, 105700, 201775, 256225, 384350),
            "hoh": (17700, 67450, 105700, 201750, 256200, 640600),
        },
        "high": {
            "single": ((105700, 22, 528800), (201775, 24, 740200), (256225, 32, 2354400),
                       (640600, 35, 3123075), (None, 37, 4404275)),
            "mfj": ((211400, 22, 1057600), (403550, 24, 1480400), (512450, 32, 4708800),
                    (768700, 35, 6246150), (None, 37, 7783550)),
            "mfs": ((105700, 22, 528800), (201775, 24, 740200), (256225, 32, 2354400),
                    (384350, 35, 3123075), (None, 37, 3891775)),
            "hoh": ((105700, 22, 709900), (201750, 24, 921300), (256200, 32, 2535300),
                    (640600, 35, 3303900), (None, 37, 4585100)),
        },
        # Maximum 0% and 15% capital-gain rate amounts (Rev. Proc. 2025-32 .03).
        "zero_rate_top": {"single": 49450, "mfs": 49450, "mfj": 98900, "qss": 98900, "hoh": 66200},
        "fifteen_rate_top": {"single": 545500, "mfs": 306850, "mfj": 613700, "qss": 613700, "hoh": 579600},
        # Section 199A thresholds (Rev. Proc. 2025-32 .26).
        "qbi_threshold": {"mfj": D("403500"), "qss": D("201750"), "single": D("201750"),
                          "hoh": D("201750"), "mfs": D("201775")},
        "mfs_capital_loss_limit": D("1500"),
        "capital_loss_limit": D("3000"),
        # Form 6251 (f6251--2026.pdf; Rev. Proc. 2025-32). Exemptions $90,100 / $140,200 /
        # $70,100; the 50% phase-out starts at $500,000 / $1,000,000 / $500,000. MFS
        # line 4 above $640,200 adds 50% of the excess, at most $70,100 (2026 instructions, below).
        "amt": {
            "exemption": {"single": D("90100"), "hoh": D("90100"), "mfj": D("140200"),
                          "qss": D("140200"), "mfs": D("70100")},
            "phase_start": {"single": D("500000"), "hoh": D("500000"), "mfj": D("1000000"),
                            "qss": D("1000000"), "mfs": D("500000")},
            "bracket": {"single": D("244500"), "hoh": D("244500"), "mfj": D("244500"),
                        "qss": D("244500"), "mfs": D("122250")},
            "subtract": {"single": D("4890"), "hoh": D("4890"), "mfj": D("4890"),
                         "qss": D("4890"), "mfs": D("2445")},
            "zero_rate_top": {"single": D("49450"), "mfs": D("49450"), "hoh": D("66200"),
                              "mfj": D("98900"), "qss": D("98900")},
            "fifteen_rate_top": {"single": D("545500"), "mfs": D("306850"), "hoh": D("579600"),
                                 "mfj": D("613700"), "qss": D("613700")},
            "mfs_extra_start": D("640200"),
            # 2026 Instructions for Form 6251 (Nov 19, 2026), line 4; read on irs.gov, not hash-pinned.
            "mfs_extra_cap": D("70100"),
        },
        # NIIT thresholds (unchanged by statute; 2026 Form 8960 line 14 table).
        "niit_threshold": {"mfj": D("250000"), "qss": D("250000"), "mfs": D("125000"),
                           "single": D("200000"), "hoh": D("200000")},
        # Schedule SE (i1040sse--2026; 2026 Schedule SE instructions).
        "se": {
            "wage_base": D("184500"),
            "optional_max": D("7560"),
            "farm_gross_limit": D("11340"),
            "profit_limit": D("8186"),
            "nonfarm_ratio": D("0.72189"),
            "crp_file_floor": D("434"),
        },
        # EIC (Rev. Proc. 2025-32 .06; 2026 EIC Table in p1040--2026.pdf).
        "eic": {
            "investment_limit": D("12200"),
            "limit": {False: (D("19540"), D("51593"), D("58629"), D("62974")),
                      True: (D("26820"), D("58863"), D("65899"), D("70244"))},
            "agi_threshold": {False: (D("10860"), D("23890")), True: (D("18140"), D("31160"))},
            "statutory": {
                0: (D("0.0765"), 8680, D("664"), D("0.0765"), 10860, 18140),
                1: (D("0.34"), 13020, D("4427"), D("0.1598"), 23890, 31160),
                2: (D("0.40"), 18290, D("7316"), D("0.2106"), 23890, 31160),
                3: (D("0.45"), 18290, D("8231"), D("0.2106"), 23890, 31160),
            },
        },
    },
}


def rules_for(year):
    """Return the reviewed rule table for a supported tax year."""
    if type(year) is not int or year not in RULES:
        raise refuse('Tax year', 'Tax year', f"Unsupported tax year {year!r}; supported years are 2024, 2025 and 2026.", 'Use a supported tax year.')
    return RULES[year]


def sources_for(year):
    rules_for(year)
    return SOURCES[year]
