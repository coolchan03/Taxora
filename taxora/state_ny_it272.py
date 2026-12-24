"""New York 2025 Form IT-272, Claim for College Tuition Credit or Itemized Deduction (full-year residents).

Sources (pinned in data/ny-2025-sources-sha256.json, read 2026-12-24): it272_2025_fill_in.pdf (sha256 df8241fb...)
and the instructions it272i_2025.pdf (sha256 81ee44a6...):
  Questions 1-2: a filer claimed as a dependent, or not a full-year resident, gets no credit.
  Part 1, each eligible student: only undergraduate tuition qualifies (G), net of scholarships, financial aid
    and refunds (entered net); I = the lesser of H and $10,000; 3 = the I amounts of all students.
  Part 2 (line 3 under $5,000): 5 = the lesser of line 3 and $200. Part 3 ($5,000 or more): 7 = 4% of line 3.
  The credit goes to Form IT-201 line 68 unless line 8 (the itemized deduction election) is marked.
  Worksheet 1 lines 1-5 (the itemized deduction, for Form IT-196 line 48): line 5 = line 1 when IT-201 line 33 is
    at most $100,000 (single or married filing separately), $150,000 (head of household) or $200,000 (joint or
    surviving spouse); otherwise line 5 = line 1 x (IT-196 line 47 / line 45, to four decimals). The filing status
    marks in the worksheet print as symbols; the pairs above are read from the IT-196 limit they match.
Whole dollars, 50 cents up. Refused: an unreviewed input, a student who is neither the filer, the spouse nor a
dependent claimed on this return, the Worksheet 1 note path (IT-196 line 47 zero above the limits; entered).
Not built: Worksheet 2 (which choice gives more benefit; the election on line 8 is entered).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.release_scope import require_state_package

_P = "New York IT-272"
ZERO = Decimal("0")
_LIMIT = {"single": 100000, "mfs": 100000, "hoh": 150000, "mfj": 200000, "widowed": 200000}


def _whole(x):
    return Decimal(x).quantize(Decimal("1"), ROUND_HALF_UP)


def _amount(label, v):
    try:
        x = Decimal(str(v if v not in (None, "") else "0").replace(",", ""))
    except Exception:
        raise ValueError(f"{_P} {label}: enter an amount.") from None
    if not x.is_finite() or x < 0:
        raise ValueError(f"{_P} {label}: enter an amount of zero or more.")
    return _whole(x)


def compute_it272(*, students, claimed_as_dependent=False, full_year_resident=True, elect_itemized=False,
                  filing_status=None, ny_agi=None, it196_line45=None, it196_line47=None, reviewed=False):
    require_state_package("NY")
    if reviewed is not True:
        raise ValueError(f"{_P} requires a reviewed input set.")
    if not isinstance(students, (list, tuple)) or not students:
        raise ValueError(f"{_P} Part 1 takes a list of eligible students.")
    l = {"1": bool(claimed_as_dependent), "2": bool(full_year_resident), "students": []}
    total = ZERO
    for n, st in enumerate(students, 1):
        st = dict(st)
        unknown = set(st) - {"expenses", "undergraduate", "filer_or_spouse", "dependent_on_this_return"}
        if unknown:
            raise ValueError(f"{_P} student {n}: unknown entries " + ", ".join(sorted(unknown)) + ".")
        if not (st.get("filer_or_spouse") or st.get("dependent_on_this_return")):
            raise ValueError(f"{_P} student {n}: the student must be you, your spouse, or a dependent claimed "
                             "on this return (line D).")
        h = _amount(f"student {n} line H", st.get("expenses"))
        i = min(h, Decimal(10000)) if st.get("undergraduate") is True else ZERO
        l["students"].append({"G": st.get("undergraduate") is True, "H": h, "I": i})
        total += i
    l["3"] = total
    if l["3"] < 5000:
        l["4"] = Decimal(200)
        l["5"] = min(l["3"], l["4"])
        credit = l["5"]
    else:
        l["6"] = l["3"]
        l["7"] = _whole(l["6"] * Decimal("0.04"))
        credit = l["7"]
    if claimed_as_dependent or not full_year_resident:
        credit = ZERO
    l["8"] = bool(elect_itemized)
    l["credit"] = ZERO if elect_itemized else credit
    if elect_itemized:
        if claimed_as_dependent:
            raise ValueError(f"{_P}: a filer claimed as a dependent gets neither the credit nor the deduction.")
        if filing_status not in _LIMIT or ny_agi in (None, ""):
            raise ValueError(f"{_P} Worksheet 1 needs the filing status and Form IT-201 line 33.")
        w = {"1": l["3"]}
        agi = Decimal(str(ny_agi))
        if agi <= _LIMIT[filing_status]:
            w["5"] = w["1"]
        else:
            w["2"] = _amount("IT-196 line 47", it196_line47)
            if not w["2"]:
                raise ValueError(f"{_P} Worksheet 1: with IT-196 line 47 zero above the limit, the note's "
                                 "IT-196 worksheet figure is not built; enter the deduction on IT-196.")
            w["3"] = _amount("IT-196 line 45", it196_line45)
            if not w["3"]:
                raise ValueError(f"{_P} Worksheet 1 line 3: IT-196 line 45 must be more than zero.")
            w["4"] = (w["2"] / w["3"]).quantize(Decimal("0.0001"), ROUND_HALF_UP)
            w["5"] = _whole(w["1"] * w["4"])
        l["worksheet1"] = w
    return l
