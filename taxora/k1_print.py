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


def _header_lines(headers):
    mapped = {k.split(":", 1)[1] for k in form_screens._map("1065sk1")["mapped"]}
    out = {}
    for line, value in (headers or {}).items():
        if line not in mapped or line.endswith((".amount", ".code")) or line.startswith(("L.", "N.", "K1.")):
            raise ValueError(f"Header line {line!r} is not a text or check box on Schedule K-1 (Form 1065).")
        if form_screens.is_check_line("1065sk1", line):
            if value not in (True, "X"):
                raise ValueError(f"Header check box {line!r} takes True or 'X'.")
            out[(1, line)] = "X"
        elif form_screens.is_text_line("1065sk1", line):
            out[(1, line)] = str(value)
        else:
            raise ValueError(f"Header line {line!r} is not a text or check box on Schedule K-1 (Form 1065).")
    return out


def k1_instance(amounts, *, header=None, item_l=None):
    rows = validate_k1(dict(amounts), item_l=item_l).rows
    out = _header_lines(header)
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
