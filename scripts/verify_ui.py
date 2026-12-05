"""Show and exercise Taxora's own synthetic test window, then close it cleanly.

All fixtures, screenshots, and the JSON verification report are written beneath
the explicit --output path. Use --core to read calculation modules from another
worktree without copying or committing them.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from decimal import Decimal
import importlib
import hashlib
import json
import os
import re
from pathlib import Path
import sys
import time

REPOSITORY = Path(__file__).resolve().parents[1]



def capture_own_window(root, path):
    """Capture only this process\'s own Tk window with PrintWindow."""
    import ctypes
    import struct
    import zlib
    user32, gdi = ctypes.windll.user32, ctypes.windll.gdi32
    pointer, integer = ctypes.c_void_p, ctypes.c_int
    user32.GetAncestor.argtypes, user32.GetAncestor.restype = [pointer, ctypes.c_uint], pointer
    user32.GetWindowRect.argtypes = [pointer, pointer]
    user32.GetWindowThreadProcessId.argtypes = [pointer, pointer]
    user32.PrintWindow.argtypes = [pointer, pointer, ctypes.c_uint]
    hwnd = user32.GetAncestor(root.winfo_id(), 2) or root.winfo_id()
    owner = ctypes.c_ulong()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
    if owner.value != os.getpid():
        raise RuntimeError("Refusing to capture a window not owned by this verification process.")
    rectangle = (ctypes.c_long * 4)()
    if not user32.GetWindowRect(hwnd, rectangle):
        raise OSError("The test window rectangle is unavailable.")
    width, height = rectangle[2] - rectangle[0], rectangle[3] - rectangle[1]
    user32.GetDC.argtypes, user32.GetDC.restype = [pointer], pointer
    user32.ReleaseDC.argtypes = [pointer, pointer]
    gdi.CreateCompatibleDC.argtypes, gdi.CreateCompatibleDC.restype = [pointer], pointer
    gdi.CreateCompatibleBitmap.argtypes, gdi.CreateCompatibleBitmap.restype = [pointer, integer, integer], pointer
    gdi.SelectObject.argtypes, gdi.SelectObject.restype = [pointer, pointer], pointer
    gdi.DeleteObject.argtypes = [pointer]
    gdi.DeleteDC.argtypes = [pointer]
    gdi.BitBlt.argtypes = [pointer, integer, integer, integer, integer,
                          pointer, integer, integer, ctypes.c_ulong]
    gdi.GetDIBits.argtypes = [pointer, pointer, ctypes.c_uint, ctypes.c_uint,
                             pointer, pointer, ctypes.c_uint]
    screen = user32.GetDC(hwnd)
    memory = gdi.CreateCompatibleDC(screen)
    bitmap = gdi.CreateCompatibleBitmap(screen, width, height)
    previous = None
    try:
        if not screen or not memory or not bitmap:
            raise OSError("Windows could not allocate the screenshot surface.")
        previous = gdi.SelectObject(memory, bitmap)
        if not user32.PrintWindow(hwnd, memory, 0):
            raise OSError("PrintWindow could not capture the owned test window.")
        gdi.SelectObject(memory, previous)
        previous = None
        header = ctypes.create_string_buffer(struct.pack(
            "<IiiHHIIiiII", 40, width, -height, 1, 32, 0, width * height * 4, 0, 0, 0, 0))
        pixels = ctypes.create_string_buffer(width * height * 4)
        if gdi.GetDIBits(screen, bitmap, 0, height, pixels, header, 0) != height:
            raise OSError("Windows did not return every screenshot row.")
        raw = pixels.raw
        rows = bytearray()
        for row in range(height):
            source = raw[row * width * 4:(row + 1) * width * 4]
            rgb = bytearray(width * 3)
            rgb[0::3], rgb[1::3], rgb[2::3] = source[2::4], source[1::4], source[0::4]
            rows.append(0)
            rows.extend(rgb)

        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(
                ">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

        png = (bytes((137, 80, 78, 71, 13, 10, 26, 10))
               + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(rows), 6)) + chunk(b"IEND", b""))
        path.write_bytes(png)
    finally:
        if previous:
            gdi.SelectObject(memory, previous)
        if bitmap:
            gdi.DeleteObject(bitmap)
        if memory:
            gdi.DeleteDC(memory)
        if screen:
            user32.ReleaseDC(hwnd, screen)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--core", type=Path)
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--visual-only", action="store_true",
                        help="Open an existing synthetic fixture without changing draft inputs")
    args = parser.parse_args()
    output = args.output.absolute()
    output.mkdir(parents=True, exist_ok=True)
    workspace = args.workspace or output / "synthetic-clients"
    if args.visual_only and not args.workspace:
        parser.error("--visual-only requires an existing --workspace")
    if args.core:
        sys.path.insert(0, str(args.core))
        package = importlib.import_module("taxora")
        package.__path__.insert(0, str(REPOSITORY / "taxora"))
    else:
        sys.path.insert(0, str(REPOSITORY))
    from taxora.ui import TaxoraApp
    import taxora.ui as ui
    import tkinter as tk
    errors = []
    ui.messagebox.showerror = lambda title, message, **kwargs: errors.append(
        {"title": title, "message": str(message)})
    root = tk.Tk()
    app = TaxoraApp(root, workspace, demo=not args.visual_only)
    report = {"started_at": datetime.now(timezone.utc).isoformat(),
              "workspace": str(workspace), "checks": [], "screenshots": [],
              "errors": errors, "bounds": {}, "mode": "visual-only" if args.visual_only else "workflow",
              "source_sha256": {str(path.relative_to(REPOSITORY)): hashlib.sha256(path.read_bytes()).hexdigest()
                                for path in (REPOSITORY / "taxora/ui/app.py",
                                             REPOSITORY / "taxora/ui_session.py",
                                             REPOSITORY / "taxora/ui_theme.py",
                                             REPOSITORY / "taxora/storage.py")}}
    passed = False

    def check(condition, description):
        if not condition:
            raise AssertionError(description)
        report["checks"].append(description)
        print("PASS", description, flush=True)

    def pump_until(predicate, description, timeout=None):
        deadline = time.monotonic() + (args.timeout if timeout is None else timeout)
        last_status = None
        while not predicate():
            root.update()
            if errors:
                raise RuntimeError(json.dumps(errors))
            current = app.status.get()
            if current != last_status:
                print("UI", current, flush=True)
                last_status = current
            if time.monotonic() >= deadline:
                raise TimeoutError(description + "; " + current + "; " + app.review_summary.get())
            time.sleep(0.04)
        root.update_idletasks()

    def request(operation, payload):
        result = {}
        app._job(operation, payload,
                 lambda value: result.update(ok=True, value=value),
                 lambda error: result.update(ok=False, value=error))
        pump_until(lambda: "ok" in result, operation)
        return result

    def bounds(mode):
        root.update_idletasks()
        left, top = root.winfo_rootx(), root.winfo_rooty()
        width, height = root.winfo_width(), root.winfo_height()
        names = ("toolbar", "navigation", "main", "input_panel", "input_canvas", "notebook",
                 "status_label", "context_actions")
        measured = {}
        for name in names:
            widget = getattr(app, name)
            x, y = widget.winfo_rootx() - left, widget.winfo_rooty() - top
            w, h = widget.winfo_width(), widget.winfo_height()
            measured[name] = {"x": x, "y": y, "width": w, "height": h}
            check(widget.winfo_ismapped() and w > 10 and h > 10,
                  mode + ": " + name + " is visible")
            check(x >= 0 and y >= 0 and x + w <= width + 2 and y + h <= height + 2,
                  mode + ": " + name + " stays inside the window")
        canvas_left = app.input_canvas.winfo_rootx()
        canvas_right = canvas_left + app.input_canvas.winfo_width()
        for name, widget in app.field_widgets.items():
            check(widget.winfo_rootx() >= canvas_left
                  and widget.winfo_rootx() + widget.winfo_width() <= canvas_right + 2,
                  mode + ": input " + name + " fits its scroll pane")
        report["bounds"][mode] = {"window": {"width": width, "height": height},
                                  "sashes": {"navigation": app.workspace_panes.sashpos(0),
                                             "input": app.content_panes.sashpos(0)},
                                  "widgets": measured}
        return left, top, left + width, top + height

    def capture(mode):
        path = output / ("taxora-" + mode.lower() + ".png")
        capture_own_window(root, path)
        report["screenshots"].append(
            {"mode": mode, "path": str(path), "backend": "Own-HWND PrintWindow"})
        print("SCREENSHOT", path, flush=True)

    def wait_for_layout():
        pump_until(lambda: app.workspace_panes.winfo_ismapped()
                   and app.navigation.winfo_width() >= 200
                   and app.input_canvas.winfo_viewable()
                   and app.input_canvas.winfo_width() >= 270
                   and app.input_canvas.winfo_height() >= 120
                   and app.notebook.winfo_width() >= 300,
                   "Mapped navigation, input, and result panes", timeout=15)


    try:
        pump_until(lambda: app.session.context is not None
                   and app._result.get("package_version") is not None,
                   "Synthetic demonstration ready")
        check(app.session.context.tax_year == 2024 and app.session.context.form == "1120-H",
              "The real window opens the supported synthetic return")
        check(app.session.data.get("_fixture") == "Taxora synthetic demonstration v1",
              "The demonstration is explicitly marked synthetic")
        check(not app._result["can_file"], "Partial coverage remains filing-blocked")
        starting_revision = app.session.revision
        starting_data = app.session.data
        if not args.visual_only:
            if app.session.revision == 1:
                expected = {"line8": "1000.10", "line16": "90.25", "line19": "809.85",
                            "line20": "242.96", "line22": "242.96", "line23g": "200.00", "line24": "42.96"}
                check(all(app._result["lines"].get(key) == value for key, value in expected.items()),
                      "The initial worksheet displays the independently specified synthetic amounts")
            start_revision = app.session.revision
            initial_data = app.session.data
            target = format(Decimal(app.session.inputs["interest"]) + Decimal("1.00"), ".2f")
            app.field_vars["interest"].set(target)
            check("Source: Manual entry" in app.detail_text.get("1.0", "end"),
                  "The source inspector immediately identifies a manual edit")
            check("Inputs SHA-256:" not in app.detail_text.get("1.0", "end"),
                  "Pending calculations do not present an old input digest as current")
            pump_until(lambda: app.session.revision > start_revision and app.session.can_navigate
                       and app._result.get("input_digest")
                       == app.session.data.get("_calculation", {}).get("input_digest"),
                       "Background autosave and live calculation")
            check(app._result["input_digest"] in app.detail_text.get("1.0", "end"),
                  "The source inspector refreshes its evidence after recalculation")
            check(app.session.inputs["interest"] == target,
                  "A real entry edit survives its background save acknowledgement")
            check(app.session.input_sources["interest"] == "Manual entry",
                  "A manual edit no longer carries an imported source label")
            check(app.session.data.get("identity") == initial_data.get("identity"),
                  "Input editing preserves identification and unrelated draft content")
            check(len(app.session.data.get("_source_overrides", []))
                  >= len(initial_data.get("_source_overrides", [])),
                  "Prior source override history is retained")
            stored = request("read", {"path": app.current_path, "year": 2024})
            check(stored["ok"] and stored["value"]["snapshot"]["data"]["inputs"]["interest"] == target,
                  "The worker reads the saved entry back from the client file")
            saved_calculation = stored["value"]["snapshot"]["data"]["_calculation"]
            check(all(type(item.get("fields")) is list
                      for item in saved_calculation["diagnostics"]),
                  "Actual core results round-trip through strict storage with JSON-native diagnostic fields")
            duplicate = request("new_client", {"values": {
                "client_number": app.current_client["client_number"].lower(),
                "client_code": "DUPLICATE", "display_name": "Synthetic duplicate attempt",
                "entity_type": "Homeowners association"}})
            check(not duplicate["ok"] and isinstance(duplicate["value"], ValueError)
                  and "already exists" in str(duplicate["value"]),
                  "Workspace client-number duplicates are refused without case sensitivity")
            scanned = request("scan", {"demo": True})
            check(scanned["ok"], "Reopening demonstration mode scans the existing client")
            reopened = request("read", {"path": app.current_path, "year": 2024})
            check(reopened["ok"] and reopened["value"]["snapshot"]["data"]["inputs"]["interest"] == target,
                  "Demonstration mode does not reset an existing edited draft")
            app._context_loaded(reopened["value"])
            check("Select a worksheet line" in app.detail_text.get("1.0", "end"),
                  "Loading a return clears the previous source inspector selection")
            pump_until(lambda: app._result.get("package_version") is not None,
                       "Reloaded return calculation")
        expected_order = ["line8", "line16", "line17", "line18", "line19", "line20",
                          "tax_after_credits", "line22", "line23g", "line24", "line25"]
        shown_order = [node.removeprefix("line:") for node in app.worksheet.get_children()]
        check(shown_order == [key for key in expected_order if key in app._result["lines"]],
              "The worksheet follows the return's reading order")
        check(re.match(r"^(?:Line\s*)?8\b", app.worksheet.item("line:line8", "values")[1],
                       flags=re.IGNORECASE) is None,
              "The line column does not duplicate its matching description prefix")
        root.geometry("1280x820")
        root.update()
        wait_for_layout()
        app.notebook.select(0)
        root.lift()
        root.focus_force()
        root.update()
        last_field = next(reversed(app.field_widgets))
        last_widget = app.field_widgets[last_field]
        app.input_canvas.yview_moveto(0)
        last_widget.focus_set()
        pump_until(lambda: root.focus_get() is last_widget,
                   "Keyboard focus reaches the last real input", timeout=10)
        root.update()
        canvas_top = app.input_canvas.winfo_rooty()
        check(last_widget.winfo_rooty() >= canvas_top
              and last_widget.winfo_rooty() + last_widget.winfo_height()
              <= canvas_top + app.input_canvas.winfo_height(),
              "Keyboard focus reveals an input below the visible scroll region")
        last_widget.event_generate("<F6>")
        root.update()
        check(root.focus_get() is app.worksheet,
              "F6 moves from any input to the worksheet panel")
        for tab, target in ((app.detail_tab, app.detail_text),
                            (app.review_tree.master, app.review_tree)):
            app.notebook.select(tab)
            last_widget.focus_set()
            root.update()
            last_widget.event_generate("<F6>")
            root.update()
            check(root.focus_get() is target,
                  "F6 focuses the visible " + app.notebook.tab(tab, "text") + " panel")
        app.notebook.select(0)
        app.field_widgets["interest"].focus_set()
        root.update()
        for mode in ("Light", "Dark"):
            app.set_theme(mode)
            root.update()
            wait_for_layout()
            bounds(mode)
            capture(mode)
        root.geometry("1000x680")
        root.update()
        wait_for_layout()
        app.set_theme("Light")
        root.update()
        bounds("Compact")
        capture("Compact")
        root.geometry("1280x820")
        root.update()
        wait_for_layout()
        if args.visual_only:
            check(app.session.revision == starting_revision and app.session.data == starting_data
                  and app.session.can_navigate,
                  "Visual verification leaves every saved input, metadata value, and revision unchanged")
        check(not errors, "The window completed its workflow without an error dialog")
        passed = True
    except Exception as exc:
        report["failure"] = type(exc).__name__ + ": " + str(exc)
        print("FAIL", report["failure"], flush=True)
        try:
            capture("Failure")
        except Exception as capture_error:
            report["capture_error"] = str(capture_error)
    finally:
        report["passed"] = passed
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        report_path = output / "ui-verification.json"
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print("REPORT", report_path, flush=True)
        if app.session.can_navigate and not app._busy_context:
            app.request_close()
            deadline = time.monotonic() + args.timeout
            while not getattr(app, "_closed", False) and time.monotonic() < deadline:
                root.update()
                time.sleep(0.04)
            if not getattr(app, "_closed", False):
                print("The test window is still awaiting its own normal close acknowledgement.", flush=True)
        else:
            print("The test window remains open because it still owns unsaved edits or a pending operation.",
                  flush=True)
            root.mainloop()
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
