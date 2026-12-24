"""Route Forms 6252 and 4797 into the 2025 Form 1040 Schedule D and Schedule 1.

Sources:
- 2025 Schedule D (Form 1040) line 4, "Short-term gain from Form 6252 and short-term gain or (loss)
  from Forms 4684, 6781, and 8824", and line 11, "Gain from Form 4797, Part I; long-term gain from
  Forms 2439 and 6252; and long-term gain or (loss) from Forms 4684, 6781, and 8824".
- 2025 Form 4797 (f4797--2025.pdf, sha256 e8ab787f...): line 4 takes Form 6252 section 1231 gain,
  line 9 goes to Schedule D as long-term gain, line 10 and line 15 take Form 6252 lines 26 and 25,
  line 18b goes to Schedule 1 line 4.
- 2025 Form 6252 page 4, line 26 and line 25 instructions (taxora/form6252.py).

Form 8824 Part III results (`form8824`, taxora/form8824_part3.py) and Form 4684 Section B Part II results (`form4684_b`,
taxora/form4684_section_b.py) now route themselves: 8824 line 21 to Form 4797 line 16 and a section 1231 line 22 gain to line 5;
4684 line 31 plus 38a to line 14 and line 39 to line 3 (the Schedule A line 16 amount is returned as `schedule_a_line16`).
A capital (not section 1231) line 22 gain stays a reviewed input (`line4_other`, `line11_other`); Forms 2439 and 6781 are
added to Schedule D in form1040_from_data (capital.form2439, capital.form6781). Int cents.
"""
from taxora.form4797 import form4797
from taxora.form6252 import route
from taxora.individual_payroll import WorkpaperError, cents, usd, guided


def capital_leaves(*, part1=(), form6252=(), form4797_inputs=None, line4_other="0",
                   line11_other="0", form8824=(), form4684_b=None):
    """form6252: form6252() results. form4797_inputs: the other form4797() keyword inputs
    (line6, line8, line10, line13-16, line18a) except part1 and line4, which come from here."""
    r6252 = route(form6252)
    extra = dict(form4797_inputs or {})
    for key in ("part1", "line4", "pass_through"):
        if key in extra:
            raise guided("Form 4797", key,
                f"{key} is set by capital_leaves, not form4797_inputs.",
                "Remove " + key + " from form4797_inputs; capital_leaves sets it.")
    line3 = cents(extra.pop("line3", "0"), True)
    line5 = cents(extra.pop("line5", "0"), True)
    line14 = cents(extra.pop("line14", "0"), True)
    line16 = cents(extra.pop("line16", "0"), True)
    for r in form8824:
        if "to_form_4797_line_5" not in r:
            raise guided("Form 8824", "Line 22",
                "A Form 8824 line 22 gain that is capital, not section 1231, stays a reviewed input "
                                 "(line4_other or line11_other); route it by hand.",
                "Route a capital Form 8824 line 22 gain by hand through line4_other or line11_other.")
        line16 += cents(r["to_form_4797_line_16"])
        line5 += cents(r["to_form_4797_line_5"])
    schedule_a16 = 0
    if form4684_b is not None:
        line14 += int(form4684_b["to_form_4797_line_14"] * 100)
        line3 += int(form4684_b["to_form_4797_line_3"] * 100)
        schedule_a16 = int(form4684_b["to_schedule_a_line_16"] * 100)
    line10 = cents(extra.pop("line10", "0"), True) + cents(r6252["form4797_line10"])
    line15 = cents(extra.pop("line15", "0"), True) + cents(r6252["form4797_line15"])
    f4797 = form4797(part1=list(part1), line4=r6252["form4797_line4"], line10=usd(line10),
                     line15=usd(line15), line3=usd(line3), line5=usd(line5), line14=usd(line14),
                     line16=usd(line16), **extra)
    line4 = cents(r6252["schedule_d_line4"]) + cents(line4_other, True)
    line11 = (cents(f4797["schedule_d_long_term_gain"]) + cents(r6252["schedule_d_line11"])
              + cents(line11_other, True))
    return {"form4797": f4797, "form6252_route": r6252,
            "schedule_d": {"line4": usd(line4), "line11": usd(line11)},
            "schedule1": {"4": f4797["lines"]["18b"]},
            "schedule_a_line16": usd(schedule_a16),
            "unrecaptured_1250_inputs": {"form4797_line7": f4797["lines"]["7"],
                                         "form4797_line8": f4797["lines"]["8"]}}
