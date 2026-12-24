"""Schedule D (Form 1065), 2025: capital gains and losses of a partnership.

Sources (read 2026-12-14):
- Schedule D (Form 1065) 2024, irs.gov/pub/irs-prior/f1065sd--2024.pdf, for the QOF question,
  the column headings (d), (e), (g), (h) and lines 4-7 and 11-15.
- 2025 Instructions for Schedule D (Form 1065), irs.gov/instructions/i1065sd: What's New adds
  digital asset codes G through L to lines 1b, 2, 3, 8b, 9 and 10; lines 1a and 8a are for Form
  1099-B or 1099-DA totals with basis reported to the IRS, no adjustments, and neither the
  "Ordinary" nor the "QOF" box checked; line 14 is "the total capital gain distributions paid to
  the partnership during the year".
- The captions of lines 1a-3 and 8a-10 with "Form 1099-DA" and "Box A or Box G" are from the IRS
  2026 draft (irs.gov/pub/irs-dft/f1065sd--dft.pdf, created 4/27/26), which matches the 2025
  instructions' change; confirm them against the printed 2025 form.

Tax year 2024 (added 2026-12-24): Schedule D (Form 1065) 2024 and its 2024 instructions
(irs.gov/pub/irs-prior/i1065sd--2024.pdf, compared with 2025's): the same lines and arithmetic, with
Form 8949 boxes A through F only (the digital asset boxes G through L and Form 1099-DA are new for 2025).

Column (h) = (d) - (e) + (g). Line 7 combines lines 1a through 6 and goes to Schedule K line 8
(or 11); line 15 combines lines 8a through 14 and goes to Schedule K line 9a (or 11). The
condition for line 11 was not read here, so routing to line 11 takes a reviewed reason.
Unrecaptured section 1250 gain is not computed here. There is no capital loss limit at the
partnership level: both nets pass through.

Collectibles (28%) gain for Schedule K line 9b (optional `collectibles`, added 2026-12-24): the
2025 i1065 line 9b says to "Figure the amount attributable to collectibles from the amount
reported on Schedule D (Form 1065), line 15": long-term gain or deductible loss from collectibles
that are capital assets, plus gain (not loss) on the sale of a partnership or trust interest held
more than 1 year that is attributable to unrealized appreciation of collectibles (Regulations
1.1(h)-1, with its statement under 1.1(h)-1(e)). The preparer lists the collectible transactions
(inside the long-term Form 8949 box totals) and the collectibles parts of lines 8a, 13 and 14;
line 9b is their sum. Each part is checked against the line it comes from.
"""
import re

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided

SOURCE = "Schedule D (Form 1065) 2024 form and 2025 instructions; 2026 draft captions for lines 1a-3 and 8a-10"
ROOT = ("tax_year", "qof_disposed", "line_1a", "line_8a", "form_8949_boxes", "amounts", "short_term_route",
        "long_term_route", "route_reason", "source_id", "reviewed")
BOX_LINE = {"A": "1b", "G": "1b", "B": "2", "H": "2", "C": "3", "I": "3",
            "D": "8b", "J": "8b", "E": "9", "K": "9", "F": "10", "L": "10"}
COLUMN_LINES = ("1a", "1b", "2", "3", "8a", "8b", "9", "10")
H_ONLY = ("4", "5", "6", "11", "12", "13", "14")
GAIN_ONLY = ("4", "11", "14")
CAPTIONS = {
    "1a": "Totals for all short-term transactions reported on Form 1099-B or Form 1099-DA for which basis was "
          "reported to the IRS and for which you have no adjustments (see instructions)",
    "1b": "Totals for all transactions reported on Form(s) 8949 with Box A or Box G checked",
    "2": "Totals for all transactions reported on Form(s) 8949 with Box B or Box H checked",
    "3": "Totals for all transactions reported on Form(s) 8949 with Box C or Box I checked",
    "4": "Short-term capital gain from installment sales from Form 6252, line 26 or 37",
    "5": "Short-term capital gain or (loss) from like-kind exchanges from Form 8824",
    "6": "Partnership's share of net short-term capital gain (loss), including specially allocated short-term "
         "capital gains (losses), from other partnerships, estates, and trusts",
    "7": "Net short-term capital gain or (loss). Combine lines 1a through 6 in column (h)",
    "8a": "Totals for all long-term transactions reported on Form 1099-B or Form 1099-DA for which basis was "
          "reported to the IRS and for which you have no adjustments (see instructions)",
    "8b": "Totals for all transactions reported on Form(s) 8949 with Box D or Box J checked",
    "9": "Totals for all transactions reported on Form(s) 8949 with Box E or Box K checked",
    "10": "Totals for all transactions reported on Form(s) 8949 with Box F or Box L checked",
    "11": "Long-term capital gain from installment sales from Form 6252, line 26 or 37",
    "12": "Long-term capital gain or (loss) from like-kind exchanges from Form 8824",
    "13": "Partnership's share of net long-term capital gain (loss), including specially allocated long-term "
          "capital gains (losses), from other partnerships, estates, and trusts",
    "14": "Capital gain distributions (see instructions)",
    "15": "Net long-term capital gain or (loss). Combine lines 8a through 14 in column (h)"}


def _columns(r, label, adjustments_allowed=True):
    shape(r, ("proceeds", "cost", "adjustments"))
    d, e, g = cents(r["proceeds"]), cents(r["cost"]), cents(r["adjustments"], signed=True)
    if g and not adjustments_allowed:
        raise guided("Schedule D (Form 1065)", label,
            f"Schedule D line {label} is only for transactions with no adjustments; "
            "report adjusted ones on Form 8949.",
            f"Set adjustments to 0 on line {label}, and put adjusted transactions in form_8949_boxes.")
    return {"d": d, "e": e, "g": g, "h": d - e + g}


COLLECTIBLE_KEYS = ("transactions", "line_8a", "line_13", "line_14", "lookthrough_gain")
LONG_BOXES = ("D", "E", "F", "J", "K", "L")


def _collectibles(c, cols, h):
    """Schedule K line 9b from the listed collectibles (2025 i1065, line 9b)."""
    where = "9b"
    shape(c, COLLECTIBLE_KEYS)
    per_box = {}
    for t in rows(c["transactions"], 1000):
        shape(t, ("box", "description", "proceeds", "cost", "adjustments"))
        if t["box"] not in LONG_BOXES:
            raise guided("Schedule K (Form 1065)", where,
                "Collectibles (28%) gain comes from long-term transactions (Form 8949 boxes D, E, F, J, K and L).",
                "Move the transaction to a long-term box, or leave it out of collectibles.")
        if type(t["description"]) is not str or not t["description"].strip():
            raise guided("Schedule K (Form 1065)", where,
                "Each collectible transaction needs its description.",
                "Describe the collectible (for example, the coin or work of art) in description.")
        col = _columns({k: t[k] for k in ("proceeds", "cost", "adjustments")}, where)
        box = per_box.setdefault(t["box"], {"d": 0, "e": 0, "g": 0, "h": 0})
        for k in "degh":
            box[k] += col[k]
    for b, tot in per_box.items():
        line = cols[BOX_LINE[b]]
        if tot["d"] > line["d"] or tot["e"] > line["e"]:
            raise guided("Schedule K (Form 1065)", where,
                f"Collectible transactions in box {b} exceed that box's proceeds or cost on line {BOX_LINE[b]}.",
                "List only collectibles that are inside the Form 8949 box totals.")
    parts = {"transactions": sum((t["h"] for t in per_box.values()), 0)}
    for key, line, source in (("line_8a", "8a", cols["8a"]["h"]), ("line_13", "13", h["13"]),
                              ("line_14", "14", h["14"]), ):
        v = cents(c[key], signed=key != "line_14")
        if v and (v > 0) != (source > 0) or abs(v) > abs(source):
            raise guided("Schedule K (Form 1065)", where,
                f"The collectibles part of Schedule D line {line} is more than line {line} itself.",
                f"Enter at most line {line}'s amount, with the same sign, as its collectibles part.")
        parts[key] = v
    parts["lookthrough_gain"] = cents(c["lookthrough_gain"])
    total = sum(parts.values(), 0)
    return {"parts": {k: usd(v) for k, v in parts.items()}, "line_9b": usd(total)}


def calculate(q, expected_digest):
    """Return lines 1a-15 with columns (d), (e), (g), (h) and the Schedule K entries."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Schedule D (Form 1065)", "review digest",
            "Schedule D (Form 1065) input changed after review.",
            "Review the Schedule D input again and pass the digest of the reviewed version.")
    shape(q, ROOT + (("collectibles",) if type(q) is dict and "collectibles" in q else ()))
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["tax_year"]) is not int or q["tax_year"] not in (2024, 2025):
        raise guided("Schedule D (Form 1065)", "tax year",
            "Schedule D (Form 1065) is supported for tax years 2024 and 2025.",
            "Set tax_year to 2024 or 2025.")
    if type(q["qof_disposed"]) is not bool:
        raise guided("Schedule D (Form 1065)", "qualified opportunity fund question",
            "Answer the qualified opportunity fund question Yes or No.",
            "Set qof_disposed to true or false.")
    cols = {k: {"d": 0, "e": 0, "g": 0, "h": 0} for k in COLUMN_LINES}
    for k, line in (("line_1a", "1a"), ("line_8a", "8a")):
        if q[k] is not None:
            cols[line] = _columns(q[k], line, adjustments_allowed=False)
    seen = set()
    for b in rows(q["form_8949_boxes"], 12):
        shape(b, ("box", "proceeds", "cost", "adjustments"))
        if b["box"] not in BOX_LINE:
            raise guided("Schedule D (Form 1065)", "1b, 2, 3, 8b, 9 and 10",
                "Form 8949 box is A through L.",
                "Set each form_8949_boxes row's box to one letter from A through L.")
        if q["tax_year"] == 2024 and b["box"] in "GHIJKL":
            raise guided("Schedule D (Form 1065)", "1b, 2, 3, 8b, 9 and 10",
                "The 2024 Form 8949 has boxes A through F; boxes G through L (digital assets) are new for 2025.",
                "Use box A, B, C, D, E or F for a 2024 return.")
        if b["box"] in seen:
            raise guided("Schedule D (Form 1065)", "1b, 2, 3, 8b, 9 and 10",
                "Enter each Form 8949 box's totals once.",
                "Combine that box's totals into one form_8949_boxes row.")
        seen.add(b["box"])
        c = _columns({k: b[k] for k in ("proceeds", "cost", "adjustments")}, BOX_LINE[b["box"]])
        line = cols[BOX_LINE[b["box"]]]
        for k in "degh":
            line[k] += c[k]
    if q["qof_disposed"] and not seen:
        raise guided("Schedule D (Form 1065)", "qualified opportunity fund question",
            "A qualified opportunity fund disposal is reported on Form 8949; attach its totals.",
            "Add the Form 8949 box totals for the disposal, or set qof_disposed to false if there was none.")
    a = q["amounts"]
    shape(a, H_ONLY)
    h = {}
    for k in H_ONLY:
        h[k] = cents(a[k], signed=k not in GAIN_ONLY)
    line7 = sum(cols[k]["h"] for k in ("1a", "1b", "2", "3")) + h["4"] + h["5"] + h["6"]
    line15 = sum(cols[k]["h"] for k in ("8a", "8b", "9", "10")) + h["11"] + h["12"] + h["13"] + h["14"]
    routes = {"short_term_route": ("8", "11"), "long_term_route": ("9a", "11")}
    for key, allowed in routes.items():
        if q[key] not in allowed:
            raise guided("Schedule D (Form 1065)", key.replace('_', ' '),
                f"Schedule D {key.replace('_', ' ')} is Schedule K line {' or '.join(allowed)}.",
                f"Set {key} to one of: {', '.join(allowed)}.")
    eleven = q["short_term_route"] == "11" or q["long_term_route"] == "11"
    if eleven:
        if type(q["route_reason"]) is not str or not q["route_reason"].strip():
            raise guided("Schedule D (Form 1065)", "7 and 15",
                "Routing a Schedule D net to Schedule K line 11 needs the reviewed reason.",
                "Enter route_reason with the reviewed reason for sending the net to Schedule K line 11.")
    elif q["route_reason"] is not None:
        raise guided("Schedule D (Form 1065)", "7 and 15",
            "A route reason is entered only when a net goes to Schedule K line 11.",
            "Set route_reason to null, or route a net to line 11 if that is what was reviewed.")
    # Each net keeps its character; on line 11 they are two separately described items.
    k = {("8" if q["short_term_route"] == "8" else "11 short-term capital gain (loss)"): line7,
         ("9a" if q["long_term_route"] == "9a" else "11 long-term capital gain (loss)"): line15}
    review = []
    if q["qof_disposed"]:
        review.append("Qualified opportunity fund disposal: see Form 8949 instructions for the added reporting.")
    if eleven:
        review.append("A net goes to Schedule K line 11; attach the statement the instructions call for.")
    collectibles = _collectibles(q["collectibles"], cols, h) if "collectibles" in q else None
    if collectibles is not None:
        review.append("Schedule K line 9b (collectibles (28%) gain) is figured from the collectibles the "
                      "preparer listed; attach the Regulations 1.1(h)-1(e) statement for any look-through gain.")
    lines = {key: {c: usd(v) for c, v in val.items()} for key, val in cols.items()}
    lines.update({key: usd(v) for key, v in h.items()})
    lines["7"], lines["15"] = usd(line7), usd(line15)
    return {"qof_disposed": q["qof_disposed"], "lines": lines,
            "schedule_k": {key: usd(v) for key, v in k.items()}, "form_8949_attached": bool(seen),
            "collectibles": collectibles,
            "review": review, "source": SOURCE, "tax_year": q["tax_year"]}


def render_text(m):
    """Plain-text preview of Schedule D (Form 1065)."""
    year = m.get("tax_year", 2025)
    captions = CAPTIONS if year == 2025 else {
        k: re.sub(r" or Box [G-L]", "", v.replace("Form 1099-B or Form 1099-DA", "Form 1099-B"))
        for k, v in CAPTIONS.items()}
    out = [f"Schedule D (Form 1065) {year}  Capital Gains and Losses - preview, not a filing copy",
           "Did the partnership dispose of any investment(s) in a qualified opportunity fund during the tax year?  "
           + ("Yes" if m["qof_disposed"] else "No"),
           "Part I  Short-Term Capital Gains and Losses - Generally Assets Held One Year or Less",
           "      (d) Proceeds | (e) Cost (or other basis) | (g) Adjustments | (h) Gain or (loss)"]
    for k in ("1a", "1b", "2", "3", "4", "5", "6", "7", None, "8a", "8b", "9", "10", "11", "12", "13", "14", "15"):
        if k is None:
            out.append("Part II  Long-Term Capital Gains and Losses - Generally Assets Held More Than One Year")
            continue
        v = m["lines"][k]
        shown = f"{v['d']} | {v['e']} | {v['g']} | {v['h']}" if isinstance(v, dict) else v
        out.append(f"{k:>4}  {captions[k]}  {shown}")
    out.append("Schedule K: " + "; ".join(f"line {k} {v}" for k, v in m["schedule_k"].items()))
    return "\n".join(out)
