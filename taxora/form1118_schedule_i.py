"""Schedule I (Form 1118) (Rev. December 2021), Reduction of Foreign Oil and Gas Taxes, the current revision
for 2025 (i1118 Rev. December 2025: "Use with ... the December 2021 revision of separate Schedule I").

Source: irs.gov/pub/irs-pdf/f1118s1.pdf (sha256 336da539163b0e26991f51704c8f86ba66bb125b928213cd33d0005bb41b383a),
whose instructions are printed on the schedule:
  Part I, per country row: column 6 = columns 2 through 5; column 9 = 7 + 8; column 10 = 6 - 9 (a loss from one
    country offsets income from others in the total); column 13 = 11 + 12.
  Part II (section 907(a)): line 1 = Part I column 10 total less any section 907(c)(4) recapture; line 2 = line 1
    x 21% ("the highest rate of tax under section 11(b) was 21%"); line 3 = Part I column 13 total; line 4 =
    line 3 - line 2, not below zero, to Schedule G line B.
  Part III: line 1 = line 2 - Part II line 3, not below zero; line 2 = carryover of foreign oil and gas tax
    (entered with its attached computation); line 3 = the smaller, to Schedule B Part II line 5.
A combined loss on line 1 leaves line 2 at zero here (a negative limit would reduce more than the taxes on line 3);
that reading is noted in KNOWN_ISSUES.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

ZERO = Decimal("0.00")
RATE = Decimal("0.21")
SOURCE_SHA256 = "336da539163b0e26991f51704c8f86ba66bb125b928213cd33d0005bb41b383a"
ROW_KEYS = {"id", "country", "2", "3", "4", "5", "7", "8", "11", "12"}


def _amt(label, value):
    try:
        v = money(value if isinstance(value, str) else str(value))
    except (ValueError, TypeError):
        raise ValueError(f"Form 1118 Schedule I {label} must be a dollar amount.")
    if v < ZERO:
        raise ValueError(f"Form 1118 Schedule I {label} can't be negative.")
    return v


def schedule_i(*, rows, recapture_907c4="0", carryover="0", reviewed):
    """rows: [{"id", "country", "2", "3", "4", "5", "7", "8", "11", "12"}], one per country (or 863(b))."""
    if reviewed is not True:
        raise ValueError("Form 1118 Schedule I requires an explicitly reviewed input set.")
    if type(rows) is not list or not rows:
        raise ValueError("Form 1118 Schedule I Part I needs at least one country row.")
    out_rows, totals = [], {k: ZERO for k in ("2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13")}
    for n, r in enumerate(rows, 1):
        if type(r) is not dict or set(r) != ROW_KEYS or not str(r["country"]).strip():
            raise ValueError(f"Form 1118 Schedule I row {n} needs " + ", ".join(sorted(ROW_KEYS)) + ".")
        v = {k: _amt(f"row {n} column {k}", r[k]) for k in ("2", "3", "4", "5", "7", "8", "11", "12")}
        v["6"] = v["2"] + v["3"] + v["4"] + v["5"]
        v["9"] = v["7"] + v["8"]
        v["10"] = v["6"] - v["9"]
        v["13"] = v["11"] + v["12"]
        for k in totals:
            totals[k] += v[k]
        out_rows.append({"id": r["id"], "country": r["country"], **v})
    l1 = totals["10"] - _amt("Part II line 1 section 907(c)(4) recapture", recapture_907c4)
    l2 = (max(l1, ZERO) * RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    l3 = totals["13"]
    l4 = max(l3 - l2, ZERO)
    p3_1 = max(l2 - l3, ZERO)
    p3_2 = _amt("Part III line 2 carryover", carryover)
    p3_3 = min(p3_1, p3_2)
    return {"rows": out_rows, "totals": totals,
            "part2": {"1": l1, "2": l2, "3": l3, "4": l4},
            "part3": {"1": p3_1, "2": p3_2, "3": p3_3},
            "to_schedule_g_line_b": l4, "to_schedule_b_line5": p3_3,
            "source": {"f1118s1.pdf": SOURCE_SHA256}}
