"""Schedule D (Form 1120-S) 2025 Parts I and II: net short-term and long-term capital gain (loss).

Sources (pinned in references/federal/irs/2025): Schedule D (Form 1120-S) 2025 (f1120ssd--2025.pdf,
SHA-256 in data/irs-2025-pdf-sha256.json) and the Instructions for Schedule D (Form 1120-S) (2025)
(i1120ssd--2025.pdf):
  - lines 1a, 1b, 2, 3 and 8a, 8b, 9, 10: column (h) = column (d) less column (e), combined with
    column (g) (printed column (h) caption); lines 1a and 8a carry no column (g) (they are for
    transactions "for which you have no adjustments");
  - line 6 and line 14: the built-in gains tax attributable to short-term and long-term capital gain,
    entered in parentheses (i1120ssd, Line 23: "Short-term capital gain as short-term capital loss on
    Schedule D, line 6"; "Long-term capital gain as long-term capital loss on Schedule D, line 14");
  - line 7 combines lines 1a through 6 and goes to Schedule K line 7 or 10; line 15 combines lines 8a
    through 14 and goes to Schedule K line 8a or 10. Instructions for Form 1120-S (2025), Line 7 and
    Line 8a: enter the part "that is portfolio income (loss)"; gain or loss from the disposition of
    nondepreciable personal property used in a trade or business goes on line 10, which the
    Schedule K-1 code list names code S, "Non-portfolio capital gain (loss)".
Line 13 capital gain distributions and lines 4, 5, 11 and 12 are entered from Forms 1099-DIV, 6252
and 8824. Form 8949 detail is outside this module: give its box totals.

Tax year 2024 (added 2026-12-24): Schedule D (Form 1120-S) 2024 and its 2024 instructions
(irs.gov/pub/irs-prior/f1120ssd--2024.pdf and i1120ssd--2024.pdf, compared with 2025's) have the
same lines and arithmetic; only the Form 8949 boxes G through L and Form 1099-DA (digital assets)
are new for 2025, and this module takes line totals, not boxes.

Optional `collectibles` (added 2026-12-24) figures Schedule K line 8b: the 2025 i1120s line 8b says to
"Figure the amount attributable to collectibles from the amount reported on Schedule D (Form 1120-S),
line 15": long-term gain or deductible loss on collectibles that are capital assets, plus gain (not
loss) on the sale of a partnership or trust interest held more than 1 year that is attributable to
unrealized appreciation of collectibles (Regulations 1.1(h)-1, statement under 1.1(h)-1(e)). The
preparer lists the collectible transactions (inside rows 8b, 9 and 10) and the collectibles parts of
lines 8a and 13; line 8b is their sum.
"""
from decimal import Decimal

from taxora.individual_payroll import guided
from taxora.money import money

ZERO = Decimal("0.00")
ROWS_ST = ("1a", "1b", "2", "3")
ROWS_LT = ("8a", "8b", "9", "10")
SINGLE_ST = ("4", "5")
SINGLE_LT = ("11", "12", "13")
KEYS = set(ROWS_ST + ROWS_LT + SINGLE_ST + SINGLE_LT) | {"6", "14", "non_portfolio_7", "non_portfolio_15",
                                                          "collectibles"}
COLLECTIBLE_KEYS = {"transactions", "line_8a", "line_13", "lookthrough_gain"}


def _fail(line, message, fix):
    raise guided("Schedule D (Form 1120-S)", line, message, fix)


def _money(line, value):
    if isinstance(value, Decimal):
        value = str(value)
    try:
        return money(value)
    except Exception:
        _fail(line, f"Line {line} must be an amount in dollars and cents.", f"Enter line {line} as an amount.")


def _row(line, given):
    allowed = {"d", "e"} if line in ("1a", "8a") else {"d", "e", "g"}
    if type(given) is not dict or set(given) - allowed or not {"d", "e"} <= set(given):
        _fail(line, f"Line {line} needs columns {', '.join(sorted(allowed))}.",
              f"Give line {line} as {{{', '.join(sorted(allowed))}}}" + (" (no column (g) on this line)." if line in ("1a", "8a") else "."))
    d, e = _money(line, given["d"]), _money(line, given["e"])
    g = _money(line, given.get("g", "0.00"))
    if d < 0 or e < 0:
        _fail(line, f"Line {line} proceeds and cost can't be negative.", "Enter zero or more in columns (d) and (e).")
    return {"d": d, "e": e, "g": g, "h": d - e + g}


def _collectibles(c, lines, amounts):
    """Schedule K line 8b (collectibles (28%) gain (loss)) from the listed collectibles."""
    if type(c) is not dict or set(c) != COLLECTIBLE_KEYS:
        _fail("8b", "collectibles needs transactions, line_8a, line_13 and lookthrough_gain.",
              "Give collectibles with exactly those four entries.")
    if type(c["transactions"]) is not list:
        _fail("8b", "Collectible transactions must be a list.", "Give transactions as a list, empty if none.")
    per_row = {}
    for t in c["transactions"]:
        if type(t) is not dict or set(t) != {"line", "description", "d", "e", "g"}:
            _fail("8b", "Each collectible transaction needs line, description, d, e and g.",
                  "Give each transaction exactly those entries.")
        if t["line"] not in ("8b", "9", "10"):
            _fail("8b", "Collectibles (28%) gain comes from long-term Form 8949 transactions (lines 8b, 9 and 10).",
                  "Set line to 8b, 9 or 10, or leave the transaction out of collectibles.")
        if type(t["description"]) is not str or not t["description"].strip():
            _fail("8b", "Each collectible transaction needs its description.",
                  "Describe the collectible (for example, the coin or work of art).")
        r = _row(t["line"], {k: t[k] for k in "deg"})
        tot = per_row.setdefault(t["line"], {"d": ZERO, "e": ZERO, "h": ZERO})
        for k in "deh":
            tot[k] += r[k]
    for line, tot in per_row.items():
        if line not in lines or tot["d"] > lines[line]["d"] or tot["e"] > lines[line]["e"]:
            _fail("8b", f"Collectible transactions on line {line} exceed that line's proceeds or cost.",
                  "List only collectibles that are inside the Form 8949 totals on lines 8b, 9 and 10.")
    parts = {"transactions": sum((t["h"] for t in per_row.values()), ZERO)}
    for key, line, source in (("line_8a", "8a", lines["8a"]["h"] if "8a" in lines else ZERO),
                              ("line_13", "13", amounts["13"])):
        v = _money(line, c[key])
        if abs(v) > abs(source) or (v != 0 and (v > 0) != (source > 0)):
            _fail("8b", f"The collectibles part of line {line} ({v}) can't be more than line {line} ({source}) "
                  "or have the other sign.", f"Enter only the collectibles part of line {line}.")
        parts[key] = v
    parts["lookthrough_gain"] = _money("8b", c["lookthrough_gain"])
    if parts["lookthrough_gain"] < 0:
        _fail("8b", "Look-through collectibles gain is a gain only (Regulations 1.1(h)-1).",
              "Enter zero or more as lookthrough_gain.")
    return {"parts": parts, "line_8b": sum(parts.values(), ZERO)}


def calculate(raw, *, line23b=None, tax_year=2025):
    """raw: rows 1a/1b/2/3/8a/8b/9/10 as {d, e, g}; lines 4, 5, 6, 11-14 as amounts; non_portfolio_7 and
    non_portfolio_15, the parts of lines 7 and 15 that aren't portfolio income. line23b: page 1 line 23b
    built-in gains tax, which lines 6 and 14 can't exceed together."""
    if type(raw) is not dict or set(raw) - KEYS:
        _fail("Parts I and II", "Schedule D input has unknown keys: " + ", ".join(sorted(set(raw) - KEYS if type(raw) is dict else [])) + ".",
              "Use the line numbers " + ", ".join(sorted(KEYS)) + ".")
    lines = {}
    for line in ROWS_ST + ROWS_LT:
        if line in raw:
            lines[line] = _row(line, raw[line])
    amounts = {line: _money(line, raw.get(line, "0.00")) for line in SINGLE_ST + SINGLE_LT + ("6", "14")}
    if amounts["13"] < 0:
        _fail("13", "Capital gain distributions can't be negative.", "Enter zero or more on line 13.")
    if amounts["4"] < 0 or amounts["11"] < 0:
        _fail("4", "Installment sale gain from Form 6252 can't be negative.", "Enter zero or more on lines 4 and 11.")
    for line in ("6", "14"):
        if amounts[line] < 0:
            _fail(line, f"Enter the line {line} tax as a positive amount; it is subtracted.", f"Enter line {line} as zero or more.")
    tax = amounts["6"] + amounts["14"]
    if tax and line23b is None:
        _fail("6", "Lines 6 and 14 come from the built-in gains tax on page 1 line 23b.",
              "Give the built-in gains inputs on page 1, or enter zero on lines 6 and 14.")
    if line23b is not None and tax > money(str(line23b)):
        _fail("6", f"Lines 6 and 14 ({tax}) are more than the built-in gains tax on line 23b ({line23b}).",
              "Enter only the part of the line 23b tax that is attributable to capital gains.")
    line7 = sum((lines[l]["h"] for l in ROWS_ST if l in lines), ZERO) + amounts["4"] + amounts["5"] - amounts["6"]
    line15 = (sum((lines[l]["h"] for l in ROWS_LT if l in lines), ZERO) + amounts["11"] + amounts["12"]
              + amounts["13"] - amounts["14"])
    np7 = _money("7", raw.get("non_portfolio_7", "0.00"))
    np15 = _money("15", raw.get("non_portfolio_15", "0.00"))
    for total, part, line in ((line7, np7, "7"), (line15, np15, "15")):
        if abs(part) > abs(total) or (part != 0 and (part > 0) != (total > 0)):
            _fail(line, f"The non-portfolio part of line {line} ({part}) can't be more than line {line} ({total}) "
                  "or have the other sign.", "Enter only the part of the line that isn't portfolio income.")
    collectibles = _collectibles(raw["collectibles"], lines, amounts) if "collectibles" in raw else None
    return {"lines": lines, "amounts": amounts, "7": line7, "15": line15, "collectibles": collectibles,
            "schedule_k": {"7": line7 - np7, "8a": line15 - np15, "10_code_S": np7 + np15},
            "tax_year": tax_year,
            "source": f"{tax_year} Schedule D (Form 1120-S) Parts I-II; i1120ssd ({tax_year}); i1120s (2025) lines 7, 8a, 10"}
