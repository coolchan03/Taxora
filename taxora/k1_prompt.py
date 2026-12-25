"""Read optional Schedule K-1 header items typed on the Print screen.

The loader asks one short answer per partner. Blank skips all optional items. Answers are
key=value pairs separated by commas or semicolons:

    J.profit=25/25, J.loss=10/10, J.capital=0/0,
    K.nonrecourse=0/0, K.qualified=0/0, K.recourse=1000/2000,
    N=0/0, D=yes, G=yes, H=yes, M=no, 16=yes, 22=yes, 23=yes, 20Z=yes

J and K pairs are begin/end percentages or dollars. N is beginning/ending portfolio income.
D, G and H are check boxes; M=yes checks M.yes and M=no checks M.no. Boxes 16, 22 and 23 are
check boxes. Explicit mapped lines such as H2.name=..., K2=yes, final=yes, D.begin=... and
G=40.0000 also pass through. For the 1065 K-1, 20Z=yes marks the box 20 code Z Section 199A
information statement (the K-1 prints code Z with STMT; attach the statement text) and is
not a dollar amount. Values are validated by taxora.k1_print when the K-1s load.
"""

from .diagnostics import refuse

TRUE = {"yes", "y", "true", "1", "x"}
FALSE = {"no", "n", "false", "0"}
PARTNER_PAIRS = {
    "j.profit": ("J.profit.begin", "J.profit.end"),
    "j.loss": ("J.loss.begin", "J.loss.end"),
    "j.capital": ("J.capital.begin", "J.capital.end"),
    "k.nonrecourse": ("K1.nonrecourse.begin", "K1.nonrecourse.end"),
    "k.qualified": ("K1.qualified.begin", "K1.qualified.end"),
    "k.recourse": ("K1.recourse.begin", "K1.recourse.end"),
    "n": ("N.beginning", "N.ending"),
    "n.portfolio": ("N.beginning", "N.ending"),
}
PARTNER_CHECKS = {"d": "D.ptp", "g": "G.general", "h": "H1.domestic"}
PARTNER_BOXES = ("16", "22", "23")


def _bool(text, key):
    value = text.strip().lower()
    if value in TRUE:
        return True
    if value in FALSE:
        return False
    raise refuse('K1 Prompt', 'n/a', f"K-1 item {key} takes yes or no.", f"K-1 item {key} takes yes or no.")


def _pair(text, key):
    parts = [p.strip() for p in text.split("/")]
    if len(parts) != 2 or not parts[0] or not parts[1]:
        raise refuse('K1 Prompt', 'n/a', f"K-1 item {key} takes two values as begin/end, for example 25/30.", f"K-1 item {key} takes two values as begin/end, for example 25/30.")
    return parts


def parse_header_answers(text, form="1065sk1"):
    """Turn one partner's answer into k1_print header keys. Blank returns {}."""
    if text is None or not str(text).strip():
        return {}
    if form not in ("1065sk1", "1120ssk"):
        raise refuse('K1 Prompt', 'n/a', "Unknown K-1 form.", "Unknown K-1 form.")
    tokens = [t.strip() for t in str(text).replace("\n", ",").replace(";", ",").split(",")]
    out = {}
    for token in tokens:
        if not token:
            continue
        if "=" not in token:
            raise refuse('K1 Prompt', 'n/a', f"K-1 item {token!r} must be written key=value.", f"K-1 item {token!r} must be written key=value.")
        key, value = (part.strip() for part in token.split("=", 1))
        low = key.lower()
        if not low or not value:
            raise refuse('K1 Prompt', 'n/a', "Give both a K-1 item name and a value.", "Give both a K-1 item name and a value.")
        if form == "1065sk1" and low in PARTNER_PAIRS:
            begin, end = PARTNER_PAIRS[low]
            out[begin], out[end] = _pair(value, key)
        elif form == "1065sk1" and low in PARTNER_CHECKS:
            if _bool(value, key):
                out[PARTNER_CHECKS[low]] = True
        elif form == "1065sk1" and low == "m":
            flag = _bool(value, key)
            out["M.yes" if flag else "M.no"] = True
        elif form == "1065sk1" and low in PARTNER_BOXES:
            if _bool(value, key):
                out[low] = True
        elif form == "1065sk1" and low in ("20z", "20.z"):
            if _bool(value, key):
                out["20Z"] = True
        elif form == "1120ssk" and low in ("20z", "20.z"):
            raise refuse('K1 Prompt', 'n/a', "K-1 item 20Z is a 1065 Schedule K-1 statement code; the 1120-S K-1 has no box 20.", "K-1 item 20Z is a 1065 Schedule K-1 statement code; the 1120-S K-1 has no box 20.")
        elif low in ("final", "14", "k2", "k3", "j.sale", "j.exchange"):
            if _bool(value, key):
                out[key] = True
        else:
            out[key] = value
    return out


def prompt_help(form="1065sk1"):
    if form == "1065sk1":
        return ("J.profit=25/30, J.loss=10/10, J.capital=0/0, "
                "K.recourse=1000/2000, K.nonrecourse=0/0, K.qualified=0/0, "
                "N=0/0, D=yes, G=yes, H=yes, M=no, 16=yes, 22=yes, 23=yes, 20Z=yes")
    return "D.begin=..., D.end=..., G=..., H.begin=..., H.end=..., I.begin=..., I.end=..., final=yes"
