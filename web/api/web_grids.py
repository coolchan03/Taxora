"""Spreadsheet entry and the live preview for the web app: the desktop's taxora.entry_grids and taxora.preview, unchanged."""
import base64
import secrets

from taxora import entry_grids, form_library, form_screens, preview
from taxora.diagnostics import refuse
from taxora_web import method
from web_clients import _current, ws

# One open grid per (client file, grid key): a fresh open_id starts a new revision line, and a write from an older
# revision of the same open grid is refused, so out-of-order replies cannot overwrite newer rows.
_OPEN = {}


def _accept_rev(key, open_id, rev):
    """Record revision `rev` of the open grid; refuse a write older than one already accepted, or from a closed open."""
    if rev is None:
        return
    if not isinstance(rev, int) or isinstance(rev, bool) or rev < 0:
        raise refuse("Spreadsheet entry", "Revision", "A grid revision must be a whole number of zero or more.",
                     "Reload the form, then save it again.")
    scope = (str(ws().store.path), key)
    current = _OPEN.get(scope)
    if open_id is not None and current is not None and current[0] != open_id:
        raise refuse("Spreadsheet entry", "Revision", "This grid was reopened. Reload the form before saving it again.",
                     "Reload the form before saving it again.")
    if current is not None and rev < current[1]:
        raise refuse("Spreadsheet entry", "Revision",
                     "This grid was changed by a newer edit. Reopen the form before saving it again.",
                     "Reopen the form before saving it again.")
    _OPEN[scope] = (open_id if open_id is not None else (current[0] if current else None), rev)


def _part(p):
    if isinstance(p, entry_grids.Repeat):
        return {"id": p.id, "label": p.label, "kind": "list", "col": p.col, "add": p.add, "fields": [_part(f) for f in p.fields]}
    return {"id": p.id, "label": p.label, "kind": p.kind, "col": p.col, "choices": [list(c) for c in p.choices]}


def _state(key, result):
    grid, rows = entry_grids.GRIDS[key], ws().grid_rows(key)
    made = [p for p in grid.parts if getattr(p, "kind", "") == "computed"]
    return {"rows": rows, "totals": entry_grids.totals(key, rows),
            "computed": [{p.id: entry_grids.cell(p, r) for p in made} for r in rows] if made else [],
            "notes": [[n.row, n.field, n.text, n.kind] for n in result.notes[key]],
            "routed": [[form, line, text, ws()._grid_field(form, line)] for (form, line), text in result.routed.get(key, {}).items()]}


@method
def grid_list():
    _current()
    if not ws().grids_available():
        return []
    return [{"key": k, "title": g.title, "rows": len(ws().grid_rows(k))} for k, g in entry_grids.GRIDS.items()]


@method
def grid_open(key):
    _current()
    grid = entry_grids.GRIDS[key]
    result = ws().set_grid(key, ws().grid_rows(key))
    open_id = secrets.token_hex(12)
    _OPEN[(str(ws().store.path), key)] = (open_id, 0)
    return {"key": key, "title": grid.title, "item": grid.item, "items": grid.plural(2), "max": entry_grids.MAX_ROWS,
            "open_id": open_id,
            "sections": [{"title": t, "parts": [_part(p) for p in parts]} for t, parts in grid.sections], **_state(key, result)}


@method
def grid_put(key, rows, save=False, rev=None, open_id=None):
    """Take the rows into the open client and figure the return's lines; save=True also writes the encrypted file."""
    _current()
    _accept_rev(key, open_id, rev)
    result = ws().set_grid(key, rows)
    if save:
        ws().save()
    return _state(key, result)


@method
def grid_paste(key, text, start=None):
    _current()
    return entry_grids.parse_paste(key, text, start)


@method
def put_screen(form, values):
    """Take typed values into the open client without writing the file, so the preview can show them."""
    _current()
    for name, text in values.items():
        ws().set_value(form, name, text)


@method
def find_lines(text):
    return [{"form": f, "title": t, "field": name, "label": label} for f, t, name, label in form_screens.find_fields(text, limit=40)]


@method
def preview_forms():
    _current()
    required = form_library.required(2025)
    return [{"form": f, "title": t, "file": required[f]["file"]} for f, t in preview.forms(ws()) if f in required]


@method
def preview_page(form, sheet=0):
    """The filled PDF of one sheet, base64, in memory only. A refusal carries its reason."""
    _current()
    job = preview.job(ws(), form, sheet)
    return {"pdf": base64.b64encode(preview.fill(job)).decode(), "sheet": job.sheet, "sheets": job.sheets}


@method
def preview_line(form=None, name=None, key=None, row=0, part=None):
    """Where an entry prints: from a field name such as 1040:p1:1a, or from a grid's row and column. None when no map says."""
    _current()
    sheet, page, line = 0, None, None
    if name:
        _form, page, line = name.split(":", 2)
        page = int(page[1:])
    elif key:
        found = preview.entry_target(key, row, entry_grids.GRIDS[key].part(part), ws().apply_grids())
        if not found:
            return None
        form, sheet, page, line = found
    for number in ([page] if page else range(1, 9)):
        box = preview.line_box(ws().library_dir, form, 2025, number, line)
        if box:
            return {"form": form, "sheet": sheet, "page": box[0], "box": list(box[1:])}
    return {"form": form, "sheet": sheet, "page": 0, "box": None}
