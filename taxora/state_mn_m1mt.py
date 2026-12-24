"""Minnesota 2025 Schedule M1MT, Alternative Minimum Tax (Form M1 line 11).

Source (pinned in data/mn-2025-sources-sha256.json): m1mt-25.pdf (Rev. 7/26, the schedule with its instructions).
  8 = 1 to 7; 19 = 9 to 18; 20 = 8 - 19; 21 = the exemption ($95,300 married filing jointly or qualifying surviving
  spouse, $47,660 married filing separately, $71,470 single or head of household); 22 = the phase-out start ($150,000,
  $75,000, $112,500); 23 = 20 - 22, not below zero; 24 = 25% of 23; 25 = 21 - 24, not below zero; 26 = 20 - 25;
  27 = 6.75% of 26; 28 = Form M1 line 10; 29 = 27 - 28 when line 27 is more, otherwise zero.
  Line 5 worksheet: Schedule M1M lines 1 + 2 less the non-Minnesota municipal bond interest on federal Form 6251
  line 2g.
Readings: whole dollars (the schedule's rule); line 27 zero when line 26 is zero or less.
Refused: unreviewed input, an unknown filing status or line.
Entered, not computed: lines 1-4, 6, 7, 9-18 (from Form M1, Form 6251, Schedules M1NC, M1MB, M1SA, M1M), line 28.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package
from taxora.state_mn_m1 import STATUSES

_P = "Minnesota Schedule M1MT"
EXEMPTION = {"mfj": (95300, 150000), "widowed": (95300, 150000), "mfs": (47660, 75000),
             "single": (71470, 112500), "hoh": (71470, 112500)}
ADDS = ("1", "2", "3", "4", "6", "7")
SUBS = tuple(str(n) for n in range(9, 19))
SIGNED = ("1", "2", "3")


def compute_m1mt(*, filing_status, lines=None, m1m_line1="0", m1m_line2="0", form6251_2g_non_mn="0", m1_line10="0",
                 reviewed=False):
    require_state_package("MN")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if filing_status not in STATUSES:
        raise ValueError(f"{_P}: filing status must be one of {STATUSES}.")
    given = dict(lines or {})
    extra = set(given) - set(ADDS + SUBS)
    if extra:
        raise ValueError(f"{_P}: unknown lines {sorted(extra)}.")
    l = {}
    for k in ADDS + SUBS:
        v = given.get(k)
        v = "0" if v in (None, "") else str(v)
        l[k] = signed(v) if k in SIGNED else nonneg(_P, f"line {k}", v)
    w = {"1": nonneg(_P, "Schedule M1M line 1", str(m1m_line1)) + nonneg(_P, "Schedule M1M line 2", str(m1m_line2)),
         "2": nonneg(_P, "Form 6251 line 2g non-Minnesota interest", str(form6251_2g_non_mn))}
    l["5"] = max(w["1"] - w["2"], ZERO)
    l["8"] = sum((l[k] for k in ("1", "2", "3", "4", "5", "6", "7")), ZERO)
    l["19"] = sum((l[k] for k in SUBS), ZERO)
    l["20"] = l["8"] - l["19"]
    exemption, start = EXEMPTION[filing_status]
    l["21"], l["22"] = Decimal(exemption), Decimal(start)
    l["23"] = max(l["20"] - l["22"], ZERO)
    l["24"] = whole(l["23"] * Decimal("0.25"))
    l["25"] = max(l["21"] - l["24"], ZERO)
    l["26"] = l["20"] - l["25"]
    l["27"] = whole(max(l["26"], ZERO) * Decimal("0.0675"))
    l["28"] = nonneg(_P, "line 28 (Form M1 line 10)", str(m1_line10))
    l["29"] = max(l["27"] - l["28"], ZERO)
    return l
