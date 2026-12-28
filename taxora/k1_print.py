"""Per-partner Schedule K-1 (Form 1065) print instances from a reviewed partnership allocation workpaper (2025).

k1_instances(result, partners=None, headers=None, item_l=None) returns one {(page, line): text} dictionary per partner, ready for
Workspace.set_print_instances("1065sk1", ...). Boxes come only from the allocation's normalized box candidates ("1", "4a", "13A", "19D");
nothing is inferred. Plain boxes print on their own line; coded boxes ("13A") fill that box's code/amount rows in code order.
headers maps a partner id to the Part I/II text boxes and check boxes to print (partnership EIN "A", partnership name and address "B",
IRS center "C", partner TIN "E", partner name and address "F", "I1" entity type, and the check boxes such as "final" or "amended").
Refused (ValueError): a result that is not a partnership allocation workpaper; an unknown partner; a header key that is not a mapped text
or check line on the K-1 map (so an amount cannot be typed through a header); a coded box with more entries than the printed rows hold
(11: 2, 13: 3, 14: 2, 15: 2, 17: 3, 18: 3, 19: 2, 20: 4); a box that form1065_schedules does not build.
Statement-only code 20Z (Section 199A information per the 2025 Partner's Instructions for Schedule K-1, Box 20,
Code Z) is entered through `statements=("20Z",)` or a header entry `"20Z": True`; it fills the next box 20 code row
with code Z and amount "STMT" and counts toward the four printed box 20 code rows. An amount keyed 20Z is refused
because the code carries information on an attached statement, not a dollar amount. The statement page itself is
not printed by this module (the official K-1 only shows STMT); the caller renders the Section 199A statement text.
Item L, when given, must reconcile exactly as build_k1_print requires.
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
from .diagnostics import refuse

SLOTS = {"11": 2, "13": 3, "14": 2, "15": 2, "17": 3, "18": 3, "19": 2, "20": 4}
# Schedule K-1 codes reported only on an attached statement (2025 i1065sk1, Box 20, Code Z).
STATEMENT_CODES = ("20Z",)
STATEMENT_MARK = "STMT"
ITEM_L = {"beginning": "L.beginning", "contributions": "L.contributed", "current_year_income_loss": "L.net_income",
          "other_increase_decrease": "L.other", "withdrawals_distributions": "L.withdrawals", "ending": "L.ending"}


def _text(amount):
    return format(Decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), ".2f")


def _percent(value, line):
    try:
        d = Decimal(str(value).rstrip("%").strip())
    except Exception:
        raise refuse('K1 Print', 'n/a', f"Item J {line!r} must be a percentage from 0 to 100.", f"Item J {line!r} must be a percentage from 0 to 100.") from None
    if not d.is_finite() or d < 0 or d > 100:
        raise refuse('K1 Print', 'n/a', f"Item J {line!r} must be a percentage from 0 to 100.", f"Item J {line!r} must be a percentage from 0 to 100.")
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
            raise refuse('K1 Print', 'see message', f"Header line {line!r} is not a text or check box on {label}.", f"Header line {line!r} is not a text or check box on {label}.")
        if line.startswith("J.") and line.rsplit(".", 1)[-1] in ("begin", "end"):
            out[(1, line)] = _percent(value, line)
        elif line in amount_lines:
            out[(1, line)] = _text(value)
        elif form_screens.is_check_line(form, line):
            if value not in (True, "X"):
                raise refuse('K1 Print', 'n/a', f"Header check box {line!r} takes True or 'X'.", f"Header check box {line!r} takes True or 'X'.")
            out[(1, line)] = "X"
        elif form_screens.is_text_line(form, line):
            out[(1, line)] = str(value)
        else:
            raise refuse('K1 Print', 'see message', f"Header line {line!r} is not a text or check box on {label}.", f"Header line {line!r} is not a text or check box on {label}.")
    return out


def _statement_keys(statements):
    """Validate a statement-only code collection such as ("20Z",)."""
    if statements is None:
        return ()
    if isinstance(statements, str):
        raise refuse('K1 Print', 'n/a', "Schedule K-1 statements must be a collection of codes such as ('20Z',), not text.", "Schedule K-1 statements must be a collection of codes such as ('20Z',), not text.")
    try:
        keys = tuple(statements)
    except TypeError:
        raise refuse('K1 Print', 'n/a', "Schedule K-1 statements must be a collection of codes such as ('20Z',).", "Schedule K-1 statements must be a collection of codes such as ('20Z',).") from None
    if len(set(keys)) != len(keys):
        raise refuse('K1 Print', 'n/a', "Schedule K-1 statement codes must not repeat.", "Schedule K-1 statement codes must not repeat.")
    for key in keys:
        if key not in STATEMENT_CODES:
            raise refuse('K1 Print', 'n/a', f"Schedule K-1 {key} is not a supported statement-only code.", f"Schedule K-1 {key} is not a supported statement-only code.")
    return keys


def k1_instance(amounts, *, header=None, item_l=None, statements=()):
    head = dict(header or {})
    keys = list(_statement_keys(statements))
    if "20Z" in head:
        flag = head.pop("20Z")
        if flag not in (True, "X"):
            raise refuse('K1 Print', 'n/a', "K-1 statement flag 20Z takes True or 'X'.", "K-1 statement flag 20Z takes True or 'X'.")
        if "20Z" not in keys:
            keys.append("20Z")
    if isinstance(amounts, dict):
        for key in STATEMENT_CODES:
            if key in amounts:
                raise refuse('K1 Print', 'n/a', f"Schedule K-1 {key} is statement-only; list it in statements and attach the statement.", f"Schedule K-1 {key} is statement-only; list it in statements and attach the statement.")
    rows = validate_k1(dict(amounts), item_l=item_l).rows
    out = _header_lines(head, amount_lines=PARTNER_AMOUNT_LINES)
    coded = []
    for row in rows:
        if row.box.startswith("L."):
            out[(1, ITEM_L[row.box[2:]])] = _text(row.amount)
        elif codes.is_coded(row.box):
            coded.append((row.box, _text(row.amount)))
        else:
            out[(1, row.box)] = _text(row.amount)
    coded.extend((key, STATEMENT_MARK) for key in keys)
    used = {}
    for key, amount_text in sorted(coded, key=lambda item: codes.order_key(item[0])):
        box, code = codes.split_key(key)
        used[box] = used.get(box, 0) + 1
        if used[box] > SLOTS[box]:
            raise refuse('K1 Print', 'n/a', f"Schedule K-1 box {box} holds {SLOTS[box]} code rows; attach a statement for the rest.", f"Schedule K-1 box {box} holds {SLOTS[box]} code rows; attach a statement for the rest.")
        out[(1, f"{box}.{used[box]}.code")] = code
        out[(1, f"{box}.{used[box]}.amount")] = amount_text
    return out


def k1_instances(result, partners=None, headers=None, item_l=None, statements=None):
    if not isinstance(result, dict) or not str(result.get("schema", "")).startswith("taxora/partnership-allocation"):
        raise refuse('K1 Print', 'n/a', "K-1 printing needs a partnership allocation workpaper result.", "K-1 printing needs a partnership allocation workpaper result.")
    owners = result.get("owners")
    if not isinstance(owners, dict) or not owners:
        raise refuse('K1 Print', 'n/a', "The allocation workpaper has no partners.", "The allocation workpaper has no partners.")
    chosen = list(partners) if partners is not None else sorted(owners)
    unknown = [p for p in chosen if p not in owners]
    if unknown:
        raise refuse('K1 Print', 'n/a', "Partner not in this allocation workpaper: " + ", ".join(map(str, unknown)), "Partner not in this allocation workpaper: " + ", ".join(map(str, unknown)))
    headers, item_l = headers or {}, item_l or {}
    statement_map = statements or {}
    if not isinstance(statement_map, dict):
        raise refuse('K1 Print', 'n/a', "Schedule K-1 statements must map a partner id to statement codes such as ('20Z',).", "Schedule K-1 statements must map a partner id to statement codes such as ('20Z',).")
    unknown_statements = [p for p in statement_map if p not in owners]
    if unknown_statements:
        raise refuse('K1 Print', 'n/a', "Statement entries given for a partner not in this allocation workpaper: "
                         + ", ".join(map(str, unknown_statements)), "Statement entries given for a partner not in this allocation workpaper: "
                         + ", ".join(map(str, unknown_statements)))
    unselected = [p for p in statement_map if p not in chosen]
    if unselected:
        raise refuse('K1 Print', 'n/a', "Statement entries given for a partner not selected: " + ", ".join(map(str, unselected)), "Statement entries given for a partner not selected: " + ", ".join(map(str, unselected)))
    return [k1_instance(owners[p]["box_candidates"], header=headers.get(p), item_l=item_l.get(p),
                        statements=statement_map.get(p, ())) for p in chosen]


SCORP_PLAIN = ("1", "2", "3", "4", "5a", "5b", "6", "7", "8a", "9", "11")
SCORP_BOX16 = (("16a", "A"), ("16b", "B"), ("16c", "C"), ("16d", "D"), ("16e", "E"))
SCORP_LOAN_LINES = ("I.begin", "I.end")


def scorp_k1_instance(amounts, *, header=None):
    from .scorp_allocation import ALL_LINES
    # An allocation emits the full schedule, including unused coded rows.
    unknown = sorted(set(amounts) - set(SCORP_PLAIN) - {line for line, _ in SCORP_BOX16})
    unknown = [k for k in unknown if k not in ALL_LINES or Decimal(str(amounts[k])) != 0]
    if unknown:
        raise refuse('K1 Print', 'n/a', "Schedule K-1 (Form 1120-S) does not build these lines: " + ", ".join(unknown), "Schedule K-1 (Form 1120-S) does not build these lines: " + ", ".join(unknown))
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
                raise refuse('K1 Print', 'n/a', "Schedule K-1 box 16 holds 5 code rows.", "Schedule K-1 box 16 holds 5 code rows.")
            out[(1, f"16.{row}.code")] = code
            out[(1, f"16.{row}.amount")] = _text(value)
    return out


def scorp_k1_instances(result, shareholders=None, headers=None):
    if not isinstance(result, dict) or not str(result.get("schema", "")).startswith("taxora/scorp-allocation"):
        raise refuse('K1 Print', 'n/a', "1120-S K-1 printing needs an S-corporation allocation workpaper result.", "1120-S K-1 printing needs an S-corporation allocation workpaper result.")
    if result.get("component_reconciled") is not True:
        raise refuse('K1 Print', 'n/a', "The S-corporation allocation controls did not reconcile; resolve the differences before printing K-1s.", "The S-corporation allocation controls did not reconcile; resolve the differences before printing K-1s.")
    if result.get("unhandled_items"):
        raise refuse('K1 Print', 'n/a', "The allocation workpaper lists Schedule K items that are not allocated; a K-1 built without them would mislead.", "The allocation workpaper lists Schedule K items that are not allocated; a K-1 built without them would mislead.")
    owners = result.get("owners")
    if not isinstance(owners, dict) or not owners:
        raise refuse('K1 Print', 'n/a', "The allocation workpaper has no shareholders.", "The allocation workpaper has no shareholders.")
    chosen = list(shareholders) if shareholders is not None else sorted(owners)
    unknown = [o for o in chosen if o not in owners]
    if unknown:
        raise refuse('K1 Print', 'n/a', "Shareholder not in this allocation workpaper: " + ", ".join(map(str, unknown)), "Shareholder not in this allocation workpaper: " + ", ".join(map(str, unknown)))
    headers = headers or {}
    return [scorp_k1_instance(owners[o]["box_candidates"], header=headers.get(o)) for o in chosen]
