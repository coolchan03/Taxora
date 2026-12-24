"""Schedule K-2 (Form 1065) 2025, Part IV (FDII information, Form 8993), partnership level, with each
domestic corporate partner's Schedule K-3 Part IV share.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f1065sk2--2025.pdf page 9 (same line and
column layout as f1065sk3--2025.pdf page 10, rendered and compared) and i1065s23--2025.pdf, "Schedule K-2,
Part IV ... and Schedule K-3, Part IV" (Partnership Instructions, pages 20-23).

Rules from the pinned instructions:
  - "Schedule K-2 includes the total of all partners' amounts and Schedule K-3 includes each partner's
    share." Example 13: the K-2 amounts are the partnership's own amounts, the 50% corporate partner's K-3
    has 50% of them (line 8 too).
  - Part IV is reported to a direct domestic corporate partner (other than REITs, RICs and S corporations)
    or a partnership with such a partner. A partner whose kind the partnership doesn't have enough
    information about is presumed a domestic corporate partner.
  - Sections 1 and 3 must be completed even when there are no FDDEI amounts (Section 2 entered as zero).
The K-2 amounts are validated by the same functions as Schedule K-3 (k3_part4_section1/2/3) and every
K-3 is figured from the K-2 result by k3_part4_partner_share, so the two cannot disagree.

Refused (ValueError/WorkpaperError): everything the section modules and the partner share refuse; shares that
don't add to 1 or don't list the same partners as the kinds; an unknown partner kind; a partnership with a
corporate partner behind it (partner_kind "partnership_with_corporate_partner": the pinned text gives no rule
for that K-3's lines 8 and 14, so it is not built); no domestic corporate or unknown-kind partner (Part IV is
not required, so none is built); a nonzero partner-specific QBAI basis, because the pinned text doesn't say
whether it is part of the Schedule K-2 line 8 total.
"""
from .individual_payroll import WorkpaperError, guided
from .k2_part2 import ZERO, _fractions
from .k3_part4_partner_share import part4_partner_share
from .k3_part4_section1 import part4_section1
from .k3_part4_section2 import part4_section2
from .k3_part4_section3 import part4_section3
from .money import money

SOURCE = "2025 Schedule K-2 (Form 1065) Part IV; i1065s23 (2025) pages 20-23"
CORPORATE_KINDS = frozenset({"domestic_corporation", "unknown"})
# Kinds the instructions leave out of Part IV: no Schedule K-3 Part IV is made for them.
OTHER_KINDS = frozenset({"individual", "estate", "trust", "foreign", "reit", "ric", "s_corporation",
                         "partnership_without_corporate_partner"})
UNBUILT_KINDS = frozenset({"partnership_with_corporate_partner"})


def build(*, section1, section2, section3, reviewed):
    """Schedule K-2 Part IV. The inputs are the partnership's lines, in the shapes part4_section1/2/3 take."""
    return {
        "section1": part4_section1(lines=section1, reviewed=reviewed),
        "section2": part4_section2(lines=section2, reviewed=reviewed),
        "section3": part4_section3(lines=section3, reviewed=reviewed),
        "review": [
            "K-2/K-3 Part IV: the DEI/FDDEI classification, QBAI and the interest and R&E factors are reviewed "
            "entries; they are not figured from the books.",
            "K-2/K-3 Part IV line 14: a 10%-or-more partner's K-3 repeats the partnership's inside basis "
            "(i1065s23); confirm against Regulations 1.861-9(e) before relying on it.",
        ],
        "source": SOURCE,
    }


def schedules_k3(*, section1, section2, section3, shares, partner_kinds, partner_qbai_specific, reviewed,
                 partner_qbai_assets=None):
    """Schedule K-2 Part IV and each domestic corporate partner's Schedule K-3 Part IV.

    shares: {partner: {numerator, denominator}}, adding up to 1 (all partners).
    partner_kinds: {partner: kind}; "domestic_corporation", "unknown" (presumed corporate) or an OTHER_KINDS value.
    partner_qbai_specific: {corporate partner: "0.00"}; required for each partner that gets a K-3.
    partner_qbai_assets: optional {corporate partner: [property, ...]}; that partner's K-3 line 8 is then its
      partnership QBAI figured by property under Regulations 1.250(b)-2(g) (taxora/partnership_qbai.py), with any
      section 743(b) amounts inside the property entries, in place of the pro rata line 8.
    """
    fractions = _fractions(shares)
    if type(partner_kinds) is not dict or set(partner_kinds) != set(fractions):
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Part IV",
                "K-2 Part IV needs a partner kind for every partner in the shares.",
                'Give partner_kinds an entry for every partner id in the shares.')
    for pid, kind in partner_kinds.items():
        if kind in UNBUILT_KINDS:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Part IV",
                f"Partner {pid} is a partnership with a corporate partner; its Schedule K-3 "
                                 "Part IV is not built.",
                'Taxora does not figure a tiered corporate partner; prepare Part IV outside Taxora.')
        if kind not in CORPORATE_KINDS | OTHER_KINDS:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Part IV",
                f"Partner {pid} has an unknown partner kind; use 'unknown' if it isn't known.",
                "Use one of the listed partner kinds, or 'unknown' if it isn't known.")
    corporate = sorted(p for p, kind in partner_kinds.items() if kind in CORPORATE_KINDS)
    if not corporate:
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Part IV",
                "No partner is a domestic corporation (or unknown): Schedule K-2/K-3 Part IV "
                             "is not required, so leave part4 out.",
                'Leave out k2 part4 when no partner is a domestic corporation or unknown.')
    if type(partner_qbai_specific) is not dict or set(partner_qbai_specific) != set(corporate):
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Part IV",
                "K-2 Part IV needs the partner-specific QBAI basis for each domestic corporate "
                             "partner (and no one else).",
                'Enter partner_qbai_specific for each domestic corporate partner.')
    for pid, value in partner_qbai_specific.items():
        if value is None or money(str(value)) != ZERO:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Part IV",
                f"Partner {pid}'s partner-specific QBAI basis must be entered as 0.00: a "
                                 "nonzero amount is not built (the instructions don't say whether Schedule K-2 "
                                 "line 8 includes it).",
                'Enter 0.00; a nonzero partner-specific QBAI basis is not supported.')
    k2 = build(section1=section1, section2=section2, section3=section3, reviewed=reviewed)
    k3 = {
        pid: part4_partner_share(
            partner_kind="domestic_corporation",
            share={"numerator": fractions[pid].numerator, "denominator": fractions[pid].denominator},
            section1=k2["section1"], section2=k2["section2"], section3=k2["section3"],
            partner_qbai_specific=partner_qbai_specific[pid], reviewed=reviewed)
        for pid in corporate
    }
    if partner_qbai_assets is not None:
        from .partnership_qbai import partner_qbai
        if type(partner_qbai_assets) is not dict or not set(partner_qbai_assets) <= set(corporate) \
                or not partner_qbai_assets:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Part IV",
                "partner_qbai_assets is keyed by domestic corporate partners only.",
                "Give partner_qbai_assets only for partners that get Schedule K-3 Part IV.")
        detail = {}
        for pid, assets in partner_qbai_assets.items():
            detail[pid] = partner_qbai(assets)
            k3[pid]["8"] = detail[pid]["total"]
        return {"k2": k2, "k3": k3, "qbai_detail": detail}
    return {"k2": k2, "k3": k3}
