"""Form 990 (2025) core tie-outs: Part I summary lines 8-22, Part X balance sheet (both columns)
and Part XI reconciliation of net assets lines 1-10.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f990--2025.pdf
  Part I lines 8-22 (line 12 = Part VIII line 12; line 18 = Part IX line 25; 19 = 12 - 18;
    20 = Part X line 16; 21 = Part X line 26; 22 = 20 - 21).
  Part X lines 1-33: 10c = 10a - 10b; 16 = lines 1-15 (must equal 33); 26 = lines 17-25;
    32 = 27 + 28 (FASB ASC 958 path) or 29 + 30 + 31 (other path); 33 = 26 + 32.
  Part XI lines 1-10: 1 = Part I line 12; 2 = Part I line 18; 3 = 1 - 2; 4 = Part X line 32
    column (A); 10 = lines 3-9 (must equal Part X line 32 column (B)).

Parts VIII, IX and XI-line-5-9 detail are not built here: their column totals are entered and
checked. A broken tie is a blocker and raises ValueError; nothing is adjusted to force a tie.
Refused: negative entries (other than Part XI lines 5-9), a missing entry, an unknown line, an
unreviewed input set, and a balance sheet that doesn't balance.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
ASSET_LINES = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10a", "10b", "11", "12", "13", "14", "15")
LIABILITY_LINES = ("17", "18", "19", "20", "21", "22", "23", "24", "25")
NET_ASSET_958 = ("27", "28")
NET_ASSET_OTHER = ("29", "30", "31")
SIGNED_XI = ("5", "6", "7", "8", "9")


def _amt(label, value, *, signed=False):
    if value is None:
        raise refuse('Form 990', 'n/a', f"Missing Form 990 entry: {label}.", f"Missing Form 990 entry: {label}.")
    amount = money(value if isinstance(value, str) else str(value))
    if not signed and amount < 0:
        raise refuse('Form 990', 'n/a', f"Form 990 {label} can't be negative.", f"Form 990 {label} can't be negative.")
    return amount


def _sum(values):
    return sum(values, ZERO)


def part1_summary(*, part8_line12, part9_line25, part8_lines, part9_lines_13_17, part10_16,
                  part10_26):
    """Part I lines 8-22 from entered Part VIII and Part IX column totals.

    part8_lines: Part I lines 8-11 (entries). part8_line12 must equal their sum. part9_lines_13_17
    are Part I lines 13-17. Refuses a Part I line 12 or 18 that doesn't tie to Part VIII/IX.
    """
    lines = {k: _amt(f"Part I line {k}", v) for k, v in part8_lines.items()}
    if set(lines) != {"8", "9", "10", "11"}:
        raise refuse('Form 990', '8', "Part I lines 8-11 are required.", "Part I lines 8-11 are required.")
    l12 = _sum(lines.values())
    if _amt("Part VIII line 12", part8_line12) != l12:
        raise refuse('Form 990', '12', "Part I line 12 must equal Part VIII, column (A), line 12.", "Part I line 12 must equal Part VIII, column (A), line 12.")
    exp = {k: _amt(f"Part I line {k}", v) for k, v in part9_lines_13_17.items()}
    if set(exp) != {"13", "14", "15", "16a", "17"}:
        raise refuse('Form 990', '13', "Part I lines 13, 14, 15, 16a and 17 are required.", "Part I lines 13, 14, 15, 16a and 17 are required.")
    l18 = _sum(exp.values())
    if _amt("Part IX line 25", part9_line25) != l18:
        raise refuse('Form 990', '18', "Part I line 18 must equal Part IX, column (A), line 25.", "Part I line 18 must equal Part IX, column (A), line 25.")
    l19 = l12 - l18
    l20 = _amt("Part X line 16", part10_16)
    l21 = _amt("Part X line 26", part10_26)
    return {"12": l12, "18": l18, "19": l19, "20": l20, "21": l21, "22": l20 - l21}


def balance_sheet(*, column, asc958):
    """Part X for one column (A beginning, B end). column: dict of line -> amount.

    asc958: True uses lines 27-28 (FASB ASC 958); False uses lines 29-31. Lines on the other
    path must be left out.
    """
    net_keys = NET_ASSET_958 if asc958 else NET_ASSET_OTHER
    other_keys = NET_ASSET_OTHER if asc958 else NET_ASSET_958
    if any(k in column for k in other_keys):
        raise refuse('Form 990', 'see message', f"Part X lines {list(other_keys)} don't apply to this net asset path.", f"Part X lines {list(other_keys)} don't apply to this net asset path.")
    required = [k for k in ASSET_LINES + LIABILITY_LINES + net_keys if k not in ("10c",)]
    missing = [k for k in required if column.get(k) is None]
    if missing:
        raise refuse('Form 990', 'see message', f"Missing Part X lines {missing}; enter 0 if none.", f"Missing Part X lines {missing}; enter 0 if none.")
    v = {}
    for k in ASSET_LINES + LIABILITY_LINES:
        v[k] = _amt(f"Part X line {k}", column[k])
    for k in net_keys:
        v[k] = _amt(f"Part X line {k}", column[k], signed=(k in NET_ASSET_OTHER))
    if v["10b"] > v["10a"]:
        raise refuse('Form 990', '10b', "Part X line 10b (accumulated depreciation) can't exceed line 10a.", "Part X line 10b (accumulated depreciation) can't exceed line 10a.")
    l10c = v["10a"] - v["10b"]
    l16 = _sum(v[k] for k in ASSET_LINES if k not in ("10a", "10b")) + l10c
    l26 = _sum(v[k] for k in LIABILITY_LINES)
    l32 = _sum(v[k] for k in net_keys)
    l33 = l26 + l32
    if l16 != l33:
        raise refuse('Form 990', '16', f"Part X line 16 ({l16}) must equal line 33 ({l33}).", f"Part X line 16 ({l16}) must equal line 33 ({l33}).")
    return {"10c": l10c, "16": l16, "26": l26, "32": l32, "33": l33}


def reconciliation(*, revenue_part1_12, expenses_part1_18, beginning_net_assets_A,
                   end_balance_B, lines_5_9):
    """Part XI lines 1-10 for the year. beginning_net_assets_A: Part X line 32, column (A);
    end_balance_B: Part X line 32, column (B); lines_5_9: signed entries 5-9 (0 when none)."""
    l1 = _amt("Part XI line 1", revenue_part1_12)
    l2 = _amt("Part XI line 2", expenses_part1_18)
    l3 = l1 - l2
    l4 = _amt("Part XI line 4", beginning_net_assets_A, signed=True)
    adj = {k: _amt(f"Part XI line {k}", lines_5_9.get(k), signed=True) for k in SIGNED_XI}
    l10 = l3 + l4 + _sum(adj.values())
    if l10 != _amt("Part X line 32 column (B)", end_balance_B, signed=True):
        raise refuse('Form 990', '10', "Part XI line 10 must equal Part X line 32, column (B).", "Part XI line 10 must equal Part X line 32, column (B).")
    return {"1": l1, "2": l2, "3": l3, "4": l4, **adj, "10": l10}
