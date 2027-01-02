"""Income from partnerships, S corporations, estates and trusts on a 2026 Form 1040 filing copy: Schedule E Parts II and III,
and Form 7203 for S corporation distributions.

Sources: f1040se--2026.pdf, f1040sse--2026.pdf and f8995--2026.pdf, pinned. `individual_k1` has the steps the two years share.

Form 7203 isn't revised each year: December 2022 was still the current revision when last checked ("current_revisions" in
data/irs-2026-pdf-sha256.json). Capital gains on a Schedule K-1 are refused, because a 2026 copy has no place to enter them yet.

For the minimum business deduction (26 USC 199A(i)) a Schedule K-1 counts when its owner takes part in the business. One with
both business and rental income doesn't say how much of its qualified income is which, so it is refused when that could decide.
"""
from decimal import Decimal

from . import individual_k1 as shared
from .individual_schedules import _no, _whole_amount

CARRIED = "qbi_loss_from_2025"
ZERO = Decimal("0.00")


def figure(q, income):
    """What `individual_k1.figure` returns, with "half" (of the self-employment tax) and "carried", or None without the entry."""
    if "k1_income" not in q:
        return None
    given = q["k1_income"]
    if type(given) is not dict or (CARRIED in given) == ("business" in q):
        raise _no(f"k1_income needs {CARRIED}, the business loss carried from the 2025 Form 8995, line 16, unless the business section has it.",
                  "Enter it once, as a positive amount, or 0 if there is none.")
    for n, row in enumerate(given["schedules"] if type(given.get("schedules")) is list else (), 1):
        if type(row) is dict and str(row.get("capital_gains", "0")) not in ("0", "0.00"):
            raise _no(f"k1_income {n}: capital_gains on a 2026 Schedule K-1 are not figured here.", "Enter 0 if there are none. Otherwise prepare Schedule D by hand.")
    done = shared.figure({**q, "k1_income": {k: v for k, v in given.items() if k != CARRIED}}, income, year=2026)
    carried = _whole_amount(given.get(CARRIED, "0"), f"k1_income {CARRIED}")
    if carried and not done["qbi"]:
        raise _no("A business loss carried over without qualified business income this year still goes on Form 8995, which is not figured here.",
                  "Prepare Form 8995 by hand.")
    return {**done, "carried": carried, "half": done["work"]["half"] if done["work"] else ZERO}


def trades(done):
    """The Schedules K-1 with qualified business income, for `form1040_from_data`. Participation is left out where it isn't known."""
    out = []
    for row in done["rows"]:
        if row["qbi"]:
            takes_part = row["row"]["takes_part"]
            known = not takes_part or not row["passive"]
            out.append({"qbi": f"{row['qbi']:.2f}", **({"materially_participates": takes_part} if known else {})})
    return out


def schedule_e(done, rental):
    """{(page, 2026 map key): text} for Parts II and III and line 41. `rental` is line 26, zero without rentals."""
    money = lambda value: f"{value:.2f}"
    out = {(3, "41"): money(done["net"] + rental)}
    business, trusts = ([row for row in done["rows"] if row["part"] == part] for part in ("business", "trust"))
    if business:
        out[2, "27.no"] = "X"
        for letter, row in zip("ABCD", business):
            given = row["row"]
            out.update({(2, f"28.{letter}.name"): given["name"].strip(), (2, f"28.{letter}.kind"): shared.KINDS[given["kind"]],
                        (2, f"28.{letter}.ein"): given["ein"]})
            if row["basis"]:
                out[2, f"28.{letter}.basis"] = "X"           # the basis computation is attached
            out.update({(2, f"28.{letter}.{column}"): money(row[name]) for column, name in (("h", "passive"), ("k", "active")) if row[name]})
        passive, active = (sum((row[name] for row in business), ZERO) for name in ("passive", "active"))
        out.update({(2, "29a.h"): money(passive), (2, "29a.k"): money(active), (2, "30"): money(passive + active), (2, "32"): money(passive + active)})
    if trusts:
        for letter, row in zip("AB", trusts):
            out.update({(2, f"33.{letter}.name"): row["row"]["name"].strip(), (2, f"33.{letter}.ein"): row["row"]["ein"],
                        (2, f"33.{letter}.d"): money(row["passive"])})
        total = money(sum((row["passive"] for row in trusts), ZERO))
        out.update({(2, "34a.d"): total, (2, "35"): total, (2, "37"): total})
    return out
