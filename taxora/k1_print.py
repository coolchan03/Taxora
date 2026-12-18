"""Per-partner Schedule K-1 (Form 1065) print instances from a reviewed partnership allocation workpaper (2025).

k1_instances(result, partners=None, headers=None, item_l=None) returns one {(page, line): text} dictionary per partner, ready for
Workspace.set_print_instances("1065sk1", ...). Boxes come only from the allocation's normalized box candidates ("1", "4a", "13A", "19D");
nothing is inferred. Plain boxes print on their own line; coded boxes ("13A") fill that box's code/amount rows in code order.
headers maps a partner id to the Part I/II text boxes and check boxes to print (partnership EIN "A", partnership name and address "B",
IRS center "C", partner TIN "E", partner name and address "F", "I1" entity type, and the check boxes such as "final" or "amended").
Refused (ValueError): a result that is not a partnership allocation workpaper; an unknown partner; a header key that is not a mapped text
or check line on the K-1 map (so an amount cannot be typed through a header); a coded box with more entries than the printed rows hold
(11: 2, 13: 3, 14: 2, 15: 2, 17: 3, 18: 3, 19: 2, 20: 4); a box that form1065_schedules does not build (including 20Z statement-only
entries, which the caller must attach as a statement). Item L, when given, must reconcile exactly as build_k1_print requires.
Not built: boxes 16, 22 and 23 and Items D, G, H, J, K, M and N (enter those on the K-1 screen).

scorp_k1_instances(result, shareholders=None, headers=None) does the same for Schedule K-1 (Form 1120-S) from a reviewed S-corporation
allocation workpaper (taxora/scorp-allocation-workpaper/1, scorp_allocation.py). Boxes 1-4, 5a, 5b, 6, 7, 8a, 9 and 11 print on their own
line; Schedule K lines 16a-16e print as box 16 code rows A-E (tax-exempt interest income, other tax-exempt income, nondeductible expenses,
distributions, repayment of loans from shareholders), skipping zero amounts, in code order. Refused (ValueError): a result that is not an
S-corporation allocation workpaper; one whose controls did not reconcile (component_reconciled is not True) or that lists unhandled
Schedule K items (those need separate treatment, so a K-1 built without them would mislead); an unknown shareholder; a header line that is
not a mapped text, check or loan-amount line on the 1120-S K-1 map; a line outside the supported set; more than five box 16 rows.
Not built for the 1120-S K-1: boxes 8b, 8c, 10, 12, 13, 15 and 17 (the allocation workpaper does not allocate them; enter on the K-1 screen),
and Items G, H and I are taken from the headers you pass, not computed.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora import form_screens
from taxora import form1065_k1_codes as codes
from taxora.form1065_schedules import build_k1_print as validate_k1

SLOTS = {"11": 2, "13": 3, "14": 2, "15": 2, "17": 3, "18": 3, "19": 2, "20": 4}
ITEM_L = {"beginning": "L.beginning", "contributions": "L.contributed", "current_year_income_loss": "L.net_income",
          "other_increase_decrease": "L.other", "withdrawals_distributions": "L.withdrawals", "ending": "L.ending"}


def _text(amount):
    return format(Decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), ".2f")


def _percent(value, line):
    try:
        d = Decimal(str(value).rstrip("%").strip())
    except Exception:
        raise ValueError(f"Item J {line!r} must be a percentage from 0 to 100.") from None
    if not d.is_finite() or d < 0 or d > 100:
        raise ValueError(f"Item J {line!r} must be a percentage from 0 to 100.")
    return format(d.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP), "f")


# Partner-level amounts entered on the K-1 header (not allocated from the workpaper): Item K liabilities, Item N.
PARTNER_AMOUNT_LINES = ("K1.nonrecourse.begin", "K1.nonrecourse.end", "K1.qualified.begin", "K1.qualified.end",
                        "K1.recourse.begin", "K1.recourse.end", "N.beginning", "N.ending")


def _header_lines(headers, form="1065sk1", amount_lines=()):
    label = "Schedule K-1 (Form 1065)" if form == "1065sk1" else "Schedule K-1 (Form 1120-S)"
    mapped = {k.split(":", 1)[1] for k in form_screens._map(form)["mapped"]}
    out = {}
    for line, value in (headers or {}).items():
        if line not in mapped or line.endswith((".amount", ".code")) or line.startswith("L.") or (
                line.startswith(("N.", "K1.")) and line not in amount_lines):
            raise ValueError(f"Header line {line!r} is not a text or check box on {label}.")
        if line.startswith("J.") and line.rsplit(".", 1)[-1] in ("begin", "end"):
            out[(1, line)] = _percent(value, line)
        elif line in amount_lines:
            out[(1, line)] = _text(value)
        elif form_screens.is_check_line(form, line):
            if value not in (True, "X"):
                raise ValueError(f"Header check box {line!r} takes True or 'X'.")
            out[(1, line)] = "X"
        elif form_screens.is_text_line(form, line):
            out[(1, line)] = str(value)
        else:
            raise ValueError(f"Header line {line!r} is not a text or check box on {label}.")
    return out


def k1_instance(amounts, *, header=None, item_l=None):
    rows = validate_k1(dict(amounts), item_l=item_l).rows
    out = _header_lines(header, amount_lines=PARTNER_AMOUNT_LINES)
    used = {}
    for row in rows:
        if row.box.startswith("L."):
            out[(1, ITEM_L[row.box[2:]])] = _text(row.amount)
        elif codes.is_coded(row.box):
            box, code = codes.split_key(row.box)
            used[box] = used.get(box, 0) + 1
            if used[box] > SLOTS[box]:
                raise ValueError(f"Schedule K-1 box {box} holds {SLOTS[box]} code rows; attach a statement for the rest.")
            out[(1, f"{box}.{used[box]}.code")] = code
            out[(1, f"{box}.{used[box]}.amount")] = _text(row.amount)
        else:
            out[(1, row.box)] = _text(row.amount)
    return out


def k1_instances(result, partners=None, headers=None, item_l=None):
    if not isinstance(result, dict) or not str(result.get("schema", "")).startswith("taxora/partnership-allocation"):
        raise ValueError("K-1 printing needs a partnership allocation workpaper result.")
    owners = result.get("owners")
    if not isinstance(owners, dict) or not owners:
        raise ValueError("The allocation workpaper has no partners.")
    chosen = list(partners) if partners is not None else sorted(owners)
    unknown = [p for p in chosen if p not in owners]
    if unknown:
        raise ValueError("Partner not in this allocation workpaper: " + ", ".join(map(str, unknown)))
    headers, item_l = headers or {}, item_l or {}
    return [k1_instance(owners[p]["box_candidates"], header=headers.get(p), item_l=item_l.get(p)) for p in chosen]


SCORP_PLAIN = ("1", "2", "3", "4", "5a", "5b", "6", "7", "8a", "9", "11")
SCORP_BOX16 = (("16a", "A"), ("16b", "B"), ("16c", "C"), ("16d", "D"), ("16e", "E"))
SCORP_LOAN_LINES = ("I.begin", "I.end")


def scorp_k1_instance(amounts, *, header=None):
    unknown = sorted(set(amounts) - set(SCORP_PLAIN) - {line for line, _ in SCORP_BOX16})
    if unknown:
        raise ValueError("Schedule K-1 (Form 1120-S) does not build these lines: " + ", ".join(unknown))
    out = _header_lines(header, "1120ssk", SCORP_LOAN_LINES)
    for line in SCORP_PLAIN:
        value = Decimal(str(amounts.get(line, "0")))
        if value:
            out[(1, line)] = _text(value)
    row = 0
    for line, code in SCORP_BOX16:
        value = Decimal(str(amounts.get(line, "0")))
        if value:
            row += 1
            if row > 5:
                raise ValueError("Schedule K-1 box 16 holds 5 code rows.")
            out[(1, f"16.{row}.code")] = code
            out[(1, f"16.{row}.amount")] = _text(value)
    return out


def scorp_k1_instances(result, shareholders=None, headers=None):
    if not isinstance(result, dict) or not str(result.get("schema", "")).startswith("taxora/scorp-allocation"):
        raise ValueError("1120-S K-1 printing needs an S-corporation allocation workpaper result.")
    if result.get("component_reconciled") is not True:
        raise ValueError("The S-corporation allocation controls did not reconcile; resolve the differences before printing K-1s.")
    if result.get("unhandled_items"):
        raise ValueError("The allocation workpaper lists Schedule K items that are not allocated; a K-1 built without them would mislead.")
    owners = result.get("owners")
    if not isinstance(owners, dict) or not owners:
        raise ValueError("The allocation workpaper has no shareholders.")
    chosen = list(shareholders) if shareholders is not None else sorted(owners)
    unknown = [o for o in chosen if o not in owners]
    if unknown:
        raise ValueError("Shareholder not in this allocation workpaper: " + ", ".join(map(str, unknown)))
    headers = headers or {}
    return [scorp_k1_instance(owners[o]["box_candidates"], header=headers.get(o)) for o in chosen]
