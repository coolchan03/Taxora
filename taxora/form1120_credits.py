"""Form 1120 Schedule J credit limits: Form 3800 (line 5c) and Form 8827 (line 5d), 2025.

Sources (downloaded from irs.gov, hashes pinned in tests/test_source_pins_business.py):
- f3800--2025.pdf (sha256 cdfb169a...feef555) Part II Section A lines 7-17, corporate lines:
  line 7 corporations = Form 1120 Schedule J line 2; i3800--2025.pdf "Line 7" excludes the
  amounts on lines 1c, 1e and 1f. Line 8 corporations = Form 4626 Part II line 13 (Schedule J
  line 3). Line 10b corporations = Schedule J line 5b plus any Form 8978 amount on line 5f;
  "If line 11 is zero or less, these corporations must enter -0- on line 11, skip lines 12
  through 15, and enter -0- on line 16." Line 13 = 25% of the excess of line 12 "(line 11 for
  corporations)" over $25,000; line 14 corporations = -0-. Line 17 = smaller of line 6 or 16.
  Sections B-D (lines 18-38) reuse taxora.form3800.form3800_bcd. i1120--2025.pdf Schedule J
  line 5c: "Enter on line 5c the allowable credit from Form 3800, Part II, line 38."
- f8827--2025.pdf (Rev. December 2025, sha256 377d8bd0...50e4c1e5) lines 1-12; i1120--2025.pdf
  Schedule J line 5d: "Enter any allowable credit from Form 8827 ... line 11." Line 4 regular
  tax liability (section 26(b)) is taken as Schedule J line 2 less lines 1c, 1e and 1f, the
  same corporate regular tax the Form 3800 instructions use for line 7; line 5 is the base
  erosion minimum tax (Schedule J line 1f); line 7 = Schedule J lines 5a through 5c (Form 8827
  Line 7 instructions).

Refused, not guessed: section 383/384 limits (both forms say to attach a separate
computation), a controlled group member without its reviewed share of the $25,000
(section 38(c)(6)(B)), and negative inputs. Part I line 6 and the Part III/IV amounts on
lines 25, 30, 33, 34 and 35 are reviewed inputs here unless the credits are given
(then Part I lines 1-6 and the credit use come from taxora.form1120_gbc); Form 1118 (line 5a) stays entered.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.form3800 import form3800_bcd
from taxora.form1120_gbc import (EMPOWERMENT_ZONE_LINES, SPECIFIED_LINES,
                                 GeneralBusinessCreditError, credit_use, empowerment_zone_part,
                                 part_i, specified_part)
from taxora.money import money

ZERO = Decimal("0.00")
GBC_THRESHOLD = Decimal("25000")
GBC_SHARE = Decimal("0.25")

FORM_3800_KEYS = {"part1_line6", "credits", "passive_8810", "specified_credits", "empowerment_zone", "line25", "line30", "line33", "line34", "line35",
                  "controlled_group_member", "controlled_group_share", "section_383_384"}
FORM_8827_KEYS = {"prior_year_camt", "prior_year_carryforward", "tentative_minimum_tax",
                  "applicable_corporation", "section_383_384"}


class CorporateCreditError(ValueError):
    pass


def _amount(label, value):
    if value is None or isinstance(value, bool):
        raise CorporateCreditError(f"Enter a reviewed amount for {label}.")
    amount = money(value)
    if amount < 0:
        raise CorporateCreditError(f"{label} cannot be negative.")
    return amount


def _regular_tax(j):
    """Schedule J line 2 without lines 1c, 1e and 1f (i3800--2025 Line 7, corporations)."""
    return j["2"] - j["1c"] - j["1e"] - j["1f"]


def form3800_corporate(j, raw, *, unit=Decimal("0.01")) -> dict:
    """Form 3800 Part II for a Form 1120 filer; returns lines 6-38 (line 38 goes to 5c).

    j: Schedule J values with lines 1c, 1e, 1f, 2, 3, 5a, 5b and 5f (Decimal).
    raw: dict with part1_line6 (Part I line 6) or credits (taxora.form1120_gbc: nonpassive Part III
      lines 1a-1zz and 2005-2024 carryforwards; adds part_i and credit_use to the result),
      optional line25/30/33/34/35 (Part III/IV), or specified_credits (Part III lines 4a-4z and
      their carryforwards to 2025: lines 30 and 34 figured, used under line 37; adds specified and
      specified_credit_use), or empowerment_zone (Part III line 3 and its carryforwards: lines 22
      and 25 figured, used under line 26; adds empowerment_zone and empowerment_zone_credit_use),
      controlled_group_member (bool) with controlled_group_share, section_383_384 (bool).
    """
    if type(raw) is not dict:
        raise CorporateCreditError("Form 3800 needs a dict of reviewed amounts.")
    extra = set(raw) - FORM_3800_KEYS
    if extra:
        raise CorporateCreditError(f"Form 3800 input not supported: {', '.join(sorted(extra))}.")
    if raw.get("section_383_384", False) is not False:
        raise CorporateCreditError("Form 3800 line 17 under section 383 or 384 needs its own "
                                   "attached computation; it isn't built.")
    member = raw.get("controlled_group_member", False)
    if type(member) is not bool:
        raise CorporateCreditError("controlled_group_member must be true or false.")
    if member:
        threshold = _amount("the controlled group member's share of $25,000",
                            raw.get("controlled_group_share"))
        if threshold > GBC_THRESHOLD:
            raise CorporateCreditError("A controlled group member's share cannot exceed $25,000.")
    else:
        if "controlled_group_share" in raw:
            raise CorporateCreditError("Enter controlled_group_share only for a controlled group member.")
        threshold = GBC_THRESHOLD
    figured = None
    if "credits" in raw:
        if "part1_line6" in raw:
            raise CorporateCreditError("Form 3800 Part I line 6 is figured from the credits; don't enter it too.")
        try:
            figured = part_i(raw["credits"])
        except GeneralBusinessCreditError as exc:
            raise CorporateCreditError(str(exc)) from None
        line6 = figured["6"]
    else:
        line6 = _amount("Form 3800 Part I line 6", raw.get("part1_line6"))
    # Form 8810 (closely held and personal service corporations): i8810 "Include on the applicable line
    # (3, 24, or 33) of Form 3800 each passive activity general business credit allowed from Worksheet 6,
    # column (d)"; lines 2, 23 and 32 hold this year's passive credits.
    passive = raw.get("passive_8810")
    if passive is not None:
        if type(passive) is not dict or type(passive.get("form3800")) is not dict:
            raise CorporateCreditError("passive_8810 must be the result of taxora.form1120_8810.form8810.")
        p3800 = passive["form3800"]
        if p3800["3"] and figured is None:
            raise CorporateCreditError("Form 8810 allowed credits on Form 3800 line 3 go with the itemized "
                                       "credits, so line 6 can be figured; enter credits, not part1_line6.")
        if p3800["24"] and "empowerment_zone" not in raw:
            raise CorporateCreditError("Form 8810 allowed credits on Form 3800 line 24 need the empowerment_zone "
                                       "credits, so line 25 can be figured.")
        if p3800["33"] and "line33" in raw:
            raise CorporateCreditError("Form 3800 line 33 comes from Form 8810; don't enter it too.")
        if figured is not None:
            figured = dict(figured, **{"2": p3800["2"], "3": p3800["3"]})
            figured["6"] = figured["1"] + figured["3"] + figured["4"] + figured["5"]
            line6 = figured["6"]
    more = {k: _amount(f"Form 3800 {k.replace('line', 'line ')}", raw.get(k, "0.00"))
            for k in ("line25", "line30", "line33", "line34", "line35")}
    zone = None
    if "empowerment_zone" in raw:
        if "line25" in raw:
            raise CorporateCreditError("Form 3800 line 25 is figured from the empowerment zone "
                                       "credits; don't enter it too.")
        try:
            zone = empowerment_zone_part(raw["empowerment_zone"])
        except GeneralBusinessCreditError as exc:
            raise CorporateCreditError(str(exc)) from None
        if passive is not None and passive["form3800"]["24"]:
            zone = dict(zone, **{"23": passive["form3800"]["23"], "24": passive["form3800"]["24"]})
            zone["25"] = zone["22"] + zone["24"]
        more["line25"] = zone["25"]
        zone_lines = {"22": zone["22"], "24": zone["24"]}
    specified = None
    if "specified_credits" in raw:
        if {"line30", "line33", "line34", "line35"} & set(raw):
            raise CorporateCreditError("Form 3800 lines 30 and 34 are figured from the specified "
                                       "credits; lines 30, 33, 34 and 35 can't be entered with them "
                                       "(passive specified credits and carrybacks from 2026 aren't "
                                       "built for this route).")
        try:
            specified = specified_part(raw["specified_credits"])
        except GeneralBusinessCreditError as exc:
            raise CorporateCreditError(str(exc)) from None
        more["line30"], more["line34"] = specified["30"], specified["34"]
    if passive is not None and passive["form3800"]["33"]:
        more["line33"] = passive["form3800"]["33"]
    line7 = _regular_tax(j)
    line8 = j["3"]
    line9 = line7 + line8
    line10a = j["5a"]
    line10b = j["5b"] + j["5f"]
    line10c = line10a + line10b
    line11 = max(line9 - line10c, ZERO)
    lines = {"6": line6, "7": line7, "8": line8, "9": line9, "10a": line10a, "10b": line10b,
             "10c": line10c, "11": line11}
    if line11 > 0:
        line12 = max(line7 - line10c, ZERO)
        line13 = ((line11 - threshold) * GBC_SHARE).quantize(unit, rounding=ROUND_HALF_UP)
        line13 = max(line13, ZERO)
        line15 = line13  # line 14 is -0- for corporations
        line16 = max(line11 - line15, ZERO)
        lines.update({"12": line12, "13": line13, "14": ZERO, "15": line15})
    else:
        line13 = ZERO
        line16 = ZERO
    line17 = min(line6, line16)
    lines.update({"16": line16, "17": line17})
    text = lambda d: f"{d:.2f}"
    bcd = form3800_bcd(line11=text(line11), line13=text(line13), line14="0.00",
                       line17=text(line17), **{k: text(v) for k, v in more.items()})
    for key, value in bcd.items():
        lines[key[4:]] = money(value)
    lines.update({"25": more["line25"], "30": more["line30"], "33": more["line33"],
                  "34": more["line34"], "35": more["line35"]})
    if figured is not None:
        lines["part_i"] = figured
        lines["credit_use"] = credit_use(raw["credits"], line17,
                                         passive_allowed=passive["form3800"]["3"] if passive else ZERO)
    if zone is not None:
        lines.update(zone_lines)
        lines["empowerment_zone"] = zone
        try:
            lines["empowerment_zone_credit_use"] = credit_use(
                raw["empowerment_zone"], lines["26"], allowed=EMPOWERMENT_ZONE_LINES, label="line 26",
                passive_allowed=passive["form3800"]["24"] if passive else ZERO)
        except GeneralBusinessCreditError as exc:
            raise CorporateCreditError(str(exc)) from None
    if specified is not None:
        lines["specified"] = specified
        try:
            lines["specified_credit_use"] = credit_use(raw["specified_credits"], lines["37"],
                                                       allowed=SPECIFIED_LINES, label="line 37",
                                                       passive_allowed=passive["form3800"]["33"] if passive else ZERO)
        except GeneralBusinessCreditError as exc:
            raise CorporateCreditError(str(exc)) from None
    return lines


def form8827(j, raw) -> dict:
    """Form 8827 (Rev. December 2025) lines 1-12; line 11 goes to Schedule J line 5d.

    j: Schedule J values with lines 1c, 1e, 1f, 2, 5a, 5b and 5c (Decimal).
    raw: prior_year_camt (prior Form 4626 Part II line 13), prior_year_carryforward (prior Form
      8827 line 12), tentative_minimum_tax (current Form 4626 Part II line 9) or
      applicable_corporation False (line 9 is then zero, i4626--2025.pdf "Calculating CAMT"),
      section_383_384.
    """
    if type(raw) is not dict:
        raise CorporateCreditError("Form 8827 needs a dict of reviewed amounts.")
    extra = set(raw) - FORM_8827_KEYS
    if extra:
        raise CorporateCreditError(f"Form 8827 input not supported: {', '.join(sorted(extra))}.")
    if raw.get("section_383_384", False) is not False:
        raise CorporateCreditError("Form 8827 line 11 under section 383 or 384 needs its own "
                                   "attached computation; it isn't built.")
    line1 = _amount("Form 8827 line 1 prior-year CAMT", raw.get("prior_year_camt"))
    line2 = _amount("Form 8827 line 2 prior-year carryforward", raw.get("prior_year_carryforward"))
    applicable = raw.get("applicable_corporation", True)
    if type(applicable) is not bool:
        raise CorporateCreditError("applicable_corporation must be true or false.")
    if applicable:
        line9 = _amount("Form 8827 line 9 tentative minimum tax", raw.get("tentative_minimum_tax"))
    else:
        # i4626--2025.pdf "Calculating CAMT": for any corporation that is not an applicable
        # corporation, the tentative minimum tax for the tax year is zero.
        if "tentative_minimum_tax" in raw:
            raise CorporateCreditError("A corporation that isn't an applicable corporation has a "
                                       "tentative minimum tax of zero; don't enter one.")
        if j.get("3", ZERO) != 0:
            raise CorporateCreditError("Schedule J line 3 CAMT applies only to an applicable corporation.")
        line9 = ZERO
    line3 = line1 + line2
    line4 = _regular_tax(j)
    line5 = j["1f"]
    line6 = line4 + line5
    line7 = j["5a"] + j["5b"] + j["5c"]
    line8 = line6 - line7
    line10 = max(line8 - line9, ZERO)
    line11 = min(line10, line3)
    line12 = line3 - line11
    return {"1": line1, "2": line2, "3": line3, "4": line4, "5": line5, "6": line6, "7": line7,
            "8": line8, "9": line9, "10": line10, "11": line11, "12": line12}
