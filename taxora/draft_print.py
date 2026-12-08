"""DRAFT print of Form 1040 (2025) and attached forms, built from the existing printed line
summaries (taxora/form1040_print.py, taxora/form5329_print.py and
taxora/form8949_print.py). Not for filing.

Each page is printed in form order with the 2025 captions. Only supplied lines appear; nothing
is filled in or zeroed. Attachments include reviewed Form 5329, Form 8949, Form 706, Form 709,
Form 990-EZ, Form 990-N, Form 1120-H, and Form 1041 summaries;
Form 1040-NR income summaries;
Form 1120-S page-1 summaries;
Form 1120 page-1 summaries;
Form 1065 page-1 summaries;
Form 1120 Schedule J summaries;
Form 1065 Schedule K-1 summaries;
Form 1120-S Schedule K-1 summaries;
Reviewed Schedule 2 and Schedule 3 summaries;
an attachment without a printed caption table is refused rather than printed with guessed text.
Official page layout is not reproduced; this is a readable review copy.
"""
from taxora import (form1040_print, form5329_print, form8949_print, form706_print,
                    form709_print, form990ez_print, form990n_print, hoa_print, form1041_print,
                    form1040nr_print, form1120s_print_page1, form1120s_print, form1120_chain_print,
                    form1065_chain_print, individual_schedules_print)
from taxora.diagnostics import DiagnosticError, make

BANNER = "DRAFT - NOT FOR FILING. Review copy built from printed line summaries; official layout not reproduced."
ATTACHMENT_RENDERERS = {"Form 5329": form5329_print, "Form 8949": form8949_print,
                        "Form 706": form706_print, "Form 709": form709_print,
                        "Form 990-EZ": form990ez_print, "Form 990-N": form990n_print,
                        "Form 1120-H": hoa_print,
                        "Form 1041": form1041_print,
                        "Form 1040-NR": form1040nr_print,
                        "Form 1120-S": form1120s_print_page1,
                        "Form 1120": form1120_chain_print,
                        "Form 1120 Schedule J": form1120_chain_print,
                        "Form 1065": form1065_chain_print,
                        "Form 1065 Schedule K-1": form1065_chain_print,
                        "Form 1120-S Schedule K-1": form1120s_print,
                        "Schedule 2 (Form 1040)": individual_schedules_print,
                        "Schedule 3 (Form 1040)": individual_schedules_print}


class DraftPrintError(DiagnosticError):
    pass


def _refused(line, message, fix):
    raise DraftPrintError(make("blocker", "Form 1040", line, message, fix))


def _section(title, rows, width=78):
    out = [title, "-" * width]
    for line, caption, amount in rows:
        out.append(f"{line:>4}  {caption:<60} {amount:>14}")
    return out


def render_draft(form1040_values, attachments=None, extra_attachments=()):
    """Return a DRAFT text print.

    form1040_values: lines for Form 1040 (see form1040_print.LINE_CAPTIONS).
    attachments: {"Form 5329": {line: amount}, ...}; keys must have a caption table here.
    """
    attachments = dict(attachments or {})
    for name in attachments:
        if name not in ATTACHMENT_RENDERERS:
            _refused("attachments", f"{name!r} has no printed caption table in this draft.",
                     "Choose a supported attachment or add a verified caption table before printing.")
    out = [BANNER, ""]
    out.extend(_section("Form 1040 (2025)", [(r.line, r.caption, r.amount)
                                              for r in form1040_print.render_lines(form1040_values)]))
    out.append("")
    for name, values in attachments.items():
        mod = ATTACHMENT_RENDERERS[name]
        if name == "Form 8949":
            out.append(f"{name} (2025) - attached")
            out.extend(mod.render(values, fileable=False).splitlines()[1:])
        elif name == "Form 5329":
            out.append(f"{name} (2025) - attached")
            out.extend(mod.render(values).splitlines())
        elif name in ("Form 706", "Form 709", "Form 990-EZ", "Form 990-N", "Form 1040-NR"):
            out.append(f"{name} (2025) - attached")
            out.extend(mod.render(values, fileable=False).splitlines()[1:])
        elif name == "Form 1120-H":
            out.append(f"{name} (2025) - attached")
            out.extend(mod.render(values, tax_year=2025, entity_name="Review worksheet",
                                  ein="Not supplied", fileable=False).splitlines()[1:])
        elif name == "Form 1041":
            out.append(f"{name} (2025) - attached")
            entity_type = values.get("entity_type", "estate or trust") if isinstance(values, dict) else None
            out.extend(mod.render(values, entity_type=entity_type,
                                  fileable=False).splitlines()[1:])
        elif name == "Form 1120-S":
            out.append(f"{name} (2025) - attached")
            out.extend(mod.render(values, entity_name="Review worksheet", ein="Not supplied",
                                  fileable=False).splitlines()[1:])
        elif name == "Form 1120":
            out.append(f"{name} (2025) - attached")
            out.extend(mod.render_page1(values, entity_name="Review worksheet", ein="Not supplied",
                                        fileable=False).splitlines()[1:])
        elif name == "Form 1120 Schedule J":
            out.append(f"{name} (2025) - attached")
            out.extend(mod.render_schedule_j(values, entity_name="Review worksheet", ein="Not supplied",
                                             fileable=False).splitlines()[1:])
        elif name == "Form 1065":
            out.append(f"{name} (2025) - attached")
            out.extend(mod.render_page1(values, fileable=False).splitlines()[1:])
        elif name == "Form 1065 Schedule K-1":
            if not isinstance(values, dict):
                _refused("attachments", "Form 1065 Schedule K-1 attachment must be an object.",
                         "Provide partner_name and the reviewed K-1 amounts.")
            out.append(f"{name} (2025) - attached")
            out.extend(mod.render_k1(values.get("amounts"),
                                     partner_name=values.get("partner_name"),
                                     fileable=False).splitlines()[1:])
        elif name == "Form 1120-S Schedule K-1":
            if not isinstance(values, dict):
                _refused("attachments", "Form 1120-S Schedule K-1 attachment must be an object.",
                         "Provide shareholder and reviewed K-1 lines.")
            out.append(f"{name} (2025) - attached")
            out.extend(mod.render_k1(values.get("lines", {}),
                                     shareholder=values.get("shareholder", "Review shareholder"),
                                     tax_year=2025,
                                     entity_name=values.get("entity_name", "Review worksheet"),
                                     ein=values.get("ein", "Not supplied"),
                                     checkboxes=values.get("checkboxes"),
                                     attachments=values.get("attachments")).splitlines())
        elif name in ("Schedule 2 (Form 1040)", "Schedule 3 (Form 1040)"):
            if not isinstance(values, dict):
                _refused("attachments", f"{name} attachment must be an object.",
                         "Provide values, verified captions, and line_order.")
            out.append(f"{name} (2025) - attached")
            try:
                rendered = mod.render_schedule(
                    name, values.get("values", {}), captions=values.get("captions", {}),
                    entity_name=values.get("entity_name", "Review worksheet"),
                    line_order=values.get("line_order", ()), fileable=False)
            except (TypeError, ValueError) as exc:
                _refused("attachments", f"{name} attachment is invalid: {exc}",
                         "Provide reviewed values with verified captions and line order.")
            out.extend(rendered.splitlines()[1:])
        else:
            rows = [(r.line, r.caption, r.amount) for r in mod.render_lines(values)]
            out.extend(_section(f"{name} (2025) - attached", rows))
        out.append("")
    attached = form1040_print.required_attachments(form1040_values, extra=tuple(extra_attachments))
    out.append("Attachments listed on Form 1040")
    for name in attached:
        seq, title = form1040_print.ATTACHMENT_TITLES[name]
        out.append(f"  {name} (Sequence No. {seq}) - {title}")
    return "\n".join(out) + "\n"
