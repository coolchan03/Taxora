"""Small, file-free toolbar icons drawn with Tk canvas primitives.

Every icon is a tuple of drawing operations in normalized 0..1 coordinates.  Keeping the
specification pure means it can be tested without a display; ``draw_icon`` only needs any
object with the Tk canvas methods it calls (a real ``tk.Canvas`` in the app).

Icons are line drawings, never emoji.  Names:

- ``save``       neutral floppy disk (no client open yet)
- ``unsaved``    floppy disk with a filled badge dot (edits not saved yet)
- ``saving``     floppy disk with an open ring (autosave waiting or running)
- ``saved``      floppy disk with a filled check badge (saved with Ctrl+S)
- ``autosaved``  floppy disk with an outlined check badge (autosave wrote a revision)
"""
from __future__ import annotations

ICON_NAMES = ("save", "unsaved", "saving", "saved", "autosaved")

_RECT = ("rect", 0.125, 0.125, 0.875, 0.875)          # disk body
_SHUTTER = ("frect", 0.25, 0.125, 0.75, 0.42)          # top shutter
_SHUTTER_SLOT = ("rect", 0.36, 0.185, 0.64, 0.34)      # slot inside the shutter
_LABEL = ("rect", 0.25, 0.57, 0.75, 0.875)             # bottom label
_DISK = (_RECT, _SHUTTER, _SHUTTER_SLOT, _LABEL)

_CHECK = ((0.64, 0.78), (0.72, 0.86), (0.90, 0.64))
_BADGE_BOX = (0.55, 0.55, 0.99, 0.99)

_SPECS = {
    "save": _DISK,
    "unsaved": _DISK + (("foval", *_BADGE_BOX),),
    "saving": _DISK + (("arc", *_BADGE_BOX, 35.0, 280.0),),
    "saved": _DISK + (("foval", *_BADGE_BOX), ("poly", _CHECK)),
    "autosaved": _DISK + (("oval", *_BADGE_BOX), ("poly", _CHECK)),
}


def icon_spec(name: str):
    """Return the drawing operations for an icon name. Unknown names raise ValueError."""
    try:
        return _SPECS[name]
    except KeyError:
        raise ValueError(f"Unknown icon {name!r}; expected one of {', '.join(ICON_NAMES)}.") from None


def save_icon_state(*, dirty: bool = False, pending: bool = False, last: str | None = None) -> str:
    """Pick the save/autosave icon name from the current save state.

    ``pending`` means an autosave timer is waiting or running, ``dirty`` means the client has
    unsaved edits, and ``last`` is the last completed save kind (``"saved"`` or ``"autosaved"``).
    """
    if pending:
        return "saving"
    if dirty:
        return "unsaved"
    if last in ("saved", "autosaved"):
        return last
    return "save"


def draw_icon(canvas, name: str, size: int = 18, color: str = "#475569", background: str | None = None):
    """Draw the icon on a Tk canvas and return the created item ids.

    ``canvas`` is cleared first so the icon can be redrawn when the save state or theme changes.
    """
    spec = icon_spec(name)
    canvas.delete("all")
    stroke = max(1.5, size / 10.0)
    ids = []
    for op in spec:
        kind = op[0]
        if kind in ("rect", "frect"):
            _, x1, y1, x2, y2 = op
            options = {"outline": color, "width": stroke}
            options["fill"] = color if kind == "frect" else (background or "")
            ids.append(canvas.create_rectangle(x1 * size, y1 * size, x2 * size, y2 * size, **options))
        elif kind in ("oval", "foval"):
            _, x1, y1, x2, y2 = op
            options = {"outline": color, "width": stroke}
            options["fill"] = color if kind == "foval" else (background or "")
            ids.append(canvas.create_oval(x1 * size, y1 * size, x2 * size, y2 * size, **options))
        elif kind == "arc":
            _, x1, y1, x2, y2, start, extent = op
            ids.append(canvas.create_arc(x1 * size, y1 * size, x2 * size, y2 * size, start=start,
                                         extent=extent, style="arc", outline=color, width=stroke))
        elif kind == "poly":
            points = [coord * size for point in op[1] for coord in point]
            ids.append(canvas.create_line(*points, fill=color, width=stroke, capstyle="round", joinstyle="round"))
        else:  # pragma: no cover - guards a bad spec added later
            raise ValueError(f"Unknown icon operation {kind!r}.")
    return ids
