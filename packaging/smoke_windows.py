"""Drives the built Windows exe the way a person does: real keys, real clicks, native file dialogs.

Usage (Windows only, on a machine with nothing in the user's Taxora folder):
    python packaging/smoke_windows.py .artifacts/release/Taxora-<version>.exe SHOTS_FOLDER

The exe is started exactly as a double-click starts it and contains no test hook. This script only sends input from
outside, looks at the windows, and then reads the files the exe wrote with the repository's own storage code.
Synthetic data only. Any failure raises, so the build stops before anything is released.
"""
import ctypes
import json
import os
import subprocess
import sys
import time
import traceback
from ctypes import wintypes
from pathlib import Path

from PIL import ImageGrab

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

NAME = "Synthetic Smoke Client"
HOME = Path.home() / "Taxora"            # the exe's own default folder
MAIN = "Taxora — "
user = ctypes.WinDLL("user32", use_last_error=True)
user.SetProcessDPIAware()
user.WindowFromPoint.argtypes = [wintypes.POINT]
ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
VK = {"ctrl": 0x11, "alt": 0x12, "shift": 0x10, "enter": 0x0D, "tab": 0x09, "esc": 0x1B, "home": 0x24, "space": 0x20,
      "f4": 0x73}


def text_of(hwnd):
    buffer = ctypes.create_unicode_buffer(512)
    user.GetWindowTextW(hwnd, buffer, 512)
    return buffer.value


def rect(hwnd):
    r = wintypes.RECT()
    user.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def windows():
    """Visible titled top-level windows as {handle: title}."""
    found = {}

    def visit(hwnd, _):
        if user.IsWindowVisible(hwnd) and text_of(hwnd):
            found[hwnd] = text_of(hwnd)
        return True
    user.EnumWindows(ENUM(visit), 0)
    return found


def widgets(hwnd):
    """Rectangles of every visible Tk widget in a window (each is a child window on Windows)."""
    found = []

    def visit(child, _):
        if user.IsWindowVisible(child):
            found.append(rect(child))
        return True
    user.EnumChildWindows(hwnd, ENUM(visit), 0)
    return found


def settle():
    """Wait until the window in front has dealt with the input so far (its message loop answers three times running)."""
    result = ctypes.c_size_t()
    for _ in range(3):
        time.sleep(0.1)
        user.SendMessageTimeoutW(user.GetForegroundWindow(), 0, 0, 0, 0, 20000, ctypes.byref(result))


def key(*names):
    """Press a chord such as key("ctrl", "s")."""
    codes = [VK.get(n) or user.VkKeyScanW(ord(n)) & 0xFF for n in names]
    for code in codes:
        user.keybd_event(code, 0, 0, 0)
    for code in reversed(codes):
        user.keybd_event(code, 0, 2, 0)
    settle()


def write(text):
    for char in text:
        scan = user.VkKeyScanW(ord(char))
        shift = scan & 0x100
        if shift:
            user.keybd_event(VK["shift"], 0, 0, 0)
        user.keybd_event(scan & 0xFF, 0, 0, 0)
        user.keybd_event(scan & 0xFF, 0, 2, 0)
        if shift:
            user.keybd_event(VK["shift"], 0, 2, 0)
        time.sleep(0.05)
    settle()


def click(box):
    user.SetCursorPos((box[0] + box[2]) // 2, (box[1] + box[3]) // 2)
    time.sleep(0.1)
    user.mouse_event(2, 0, 0, 0, 0)
    user.mouse_event(4, 0, 0, 0, 0)
    settle()


class Smoke:
    def __init__(self, exe, shots):
        self.exe, self.shots, self.count, self.process = Path(exe).resolve(), Path(shots).resolve(), 0, None
        self.shots.mkdir(parents=True, exist_ok=True)
        self.errors = self.shots / "exe-stderr.txt"

    def shot(self, name):
        self.count += 1
        ImageGrab.grab().save(self.shots / f"{self.count:02d}-{name}.png")

    def wait(self, what, test, seconds=30):
        end = time.time() + seconds
        while time.time() < end:
            result = test()
            if result:
                return result
            if self.process is not None and self.process.poll() is not None:
                raise AssertionError(f"the exe ended (code {self.process.returncode}) while waiting for {what}")
            time.sleep(0.2)
        raise AssertionError(f"timed out waiting for {what}; windows: {sorted(windows().values())}")

    def window(self, title, seconds=30):
        return self.wait(f"window '{title}'",
                         lambda: next((h for h, t in windows().items() if t.startswith(title)), None), seconds)

    def gone(self, title):
        self.wait(f"window '{title}' to close", lambda: not any(t.startswith(title) for t in windows().values()))

    def start(self):
        # Nothing from the build machine's Python may help the exe: only the system folders are on PATH.
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "TAXORA", "TCL", "TK_"))}
        env["PATH"] = rf"{os.environ['SystemRoot']}\System32;{os.environ['SystemRoot']}"
        with self.errors.open("ab") as stream:
            self.process = subprocess.Popen([str(self.exe)], env=env, cwd=self.exe.parent, stdout=stream, stderr=stream)
        started = time.time()
        self.main = self.window(MAIN, 90)
        print(f"main window after {time.time() - started:.1f} s: {text_of(self.main)}")
        user.SetWindowPos(self.main, 0, 40, 40, 0, 0, 1)
        user.SetForegroundWindow(self.main)
        time.sleep(1)
        click((rect(self.main)[0] + 200, rect(self.main)[1] + 8, rect(self.main)[0] + 300, rect(self.main)[1] + 20))

    def close(self):
        key("alt", "f4")
        code = self.process.wait(30)
        assert code == 0, f"the exe closed with code {code}"

    def title(self, text, seconds=30):
        self.wait(f"title '{text}'", lambda: text_of(self.main) == text, seconds)

    def open_first(self):
        key("ctrl", "o")
        key("enter")
        self.title(f"{MAIN}{NAME} — 2025")

    def pick(self, search):
        """Forms screen: search, take the first match with the keyboard; the matching field gets the focus."""
        key("ctrl", "f")
        for char in search:                 # each letter filters the list again; keep pace with it
            write(char)
        key("tab")
        key("ctrl", "home")
        self.still()

    def still(self):
        """Wait until a rebuilt screen is laid out: the widgets stay where they are for over a second."""
        same, last = 0, None
        while same < 6:
            now = widgets(self.main)
            same, last = (same + 1 if now == last else 0), now
            settle()

    def enter(self, text):
        """Type into the field with the focus; the title's star shows that the app took it."""
        write(text)
        self.wait("the unsaved mark", lambda: text_of(self.main).endswith(" *"))

    def save(self):
        key("ctrl", "s")
        self.title(f"{MAIN}{NAME} — 2025")

    def file_dialog(self, title, path):
        self.window(title)
        time.sleep(1)
        write(str(path))
        self.shot("file-dialog")
        key("enter")
        self.gone(title)

    def body_button(self, choose):
        """Click a button found by its place among the button-sized widgets right of the sidebar and above the status bar."""
        left, top, right, bottom = rect(self.main)
        boxes = [b for b in widgets(self.main) if 22 <= b[3] - b[1] <= 48 and 60 <= b[2] - b[0] <= 520
                 and b[0] > left + 150 and b[1] > top + 80 and b[3] < bottom - 34]
        assert boxes, "no buttons found"
        click(choose(boxes))


def draft():
    """What the exe left on disk, read with the desktop storage code."""
    from taxora.storage import ClientStore
    files = list(HOME.glob("*.taxora"))
    assert len(files) == 1, files
    with ClientStore(files[0]) as store:
        assert store.client["display_name"] == NAME and store.client["synthetic"], store.client
        return store.get_draft(2025)["data"]["screens"], [e["action"] for e in store.audit_entries()]


def run(s):
    from pypdf import PdfReader
    out = s.shots.parent / "smoke-output"
    out.mkdir(exist_ok=True)

    # A window callback that fails writes to the error stream and shows nothing. Prove that stream can be read first.
    probe = subprocess.run([str(s.exe), "--no-such-option"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    assert b"unrecognized arguments" in probe.stderr, f"the exe's error stream cannot be read: {probe}"

    # 1. First start: the main window opens and stays open.
    s.start()
    s.title(f"{MAIN}Tax Preparation")
    time.sleep(8)
    assert s.process.poll() is None and user.IsWindowVisible(s.main), "the main window did not stay up"
    s.shot("first-start")

    # 2. Create a client, open it with the keyboard, enter an amount, save.
    key("ctrl", "n")
    s.window("New client")
    write("S-100")
    key("tab")
    write("SMOKE")
    key("tab")
    write(NAME)
    s.shot("new-client")
    key("enter")
    s.gone("New client")
    s.open_first()
    s.pick("wages")
    # The first match is the W-2 spreadsheet: employer, then box 1. Ctrl+S must take the cell still being typed in.
    write("Example Employer")
    key("tab")
    s.wait("the unsaved mark", lambda: text_of(s.main).endswith(" *"))
    write("51234.00")
    s.shot("entry-w2-grid")
    s.save()
    s.shot("saved")
    s.close()
    screens, _ = draft()
    assert screens["1040"]["1040:p1:1a"] == "51234.00", screens
    print("ok: started, client created, entry saved, closed")

    # 3. Second start (dark theme, backup key from Settings): the client and the entry are still there; calculate.
    (out / "smoke.key").write_bytes(b"synthetic-smoke-key-32-bytes-ok!")
    (HOME / "workspace-settings.json").write_text(json.dumps(
        {"theme": "Dark", "backup_key_path": str(out / "smoke.key")}), encoding="utf-8")
    s.start()
    s.shot("second-start-dark")
    s.open_first()
    s.pick("wages")
    s.shot("reopened")
    s.pick("investment interest expense paid")
    s.enter("1000.00")
    key("tab")
    write("250.00")
    s.save()
    s.body_button(lambda boxes: max(boxes, key=lambda b: (b[3] // 12, b[2])))
    s.window("Calculate ")
    key("tab")
    key("tab")
    key("space")
    s.shot("calculate")
    key("enter")
    s.gone("Calculate ")
    s.still()
    s.shot("calculated")
    s.save()

    # 4. Print, back up, look at every screen.
    key("ctrl", "4")
    s.still()
    s.shot("print")
    s.body_button(lambda boxes: max(boxes, key=lambda b: b[3]))
    s.file_dialog("Save As", out / "smoke.pdf")
    s.wait("the PDF", lambda: (out / "smoke.pdf").is_file(), 60)
    time.sleep(2)
    s.shot("printed")
    key("ctrl", "5")
    s.still()
    s.body_button(lambda boxes: min(boxes, key=lambda b: b[1]))
    s.file_dialog("Save As", out / "smoke.bak")
    s.wait("the backup", lambda: (out / "smoke.bak").is_file(), 60)
    for number, name in ((1, "clients"), (2, "forms"), (3, "problems"), (5, "backup"), (6, "audit"), (7, "settings"),
                         (8, "approvals")):
        key("ctrl", str(number))
        s.still()
        s.shot(f"screen-{name}")
        extra = [t for h, t in windows().items() if h != s.main and t in ("Taxora", "Saved elsewhere", "Not calculated")]
        assert not extra, f"an error box is open on {name}: {extra}"
    s.close()

    screens, actions = draft()
    assert screens["1040"]["1040:p1:1a"] == "51234.00", screens
    assert screens["4952"]["4952:p1:3"] == "1250.00", screens["4952"]
    assert "print" in actions and "backup" in actions, actions
    pages = [page.extract_text() for page in PdfReader(out / "smoke.pdf").pages]
    assert any("51234.00" in p for p in pages) and any("1250.00" in p for p in pages), "amounts missing from the PDF"
    from taxora import backup
    from taxora.storage import ClientStore
    backup.restore_store(out / "smoke.bak", out / "restored.taxora", (out / "smoke.key").read_bytes(), actor="smoke")
    with ClientStore(out / "restored.taxora") as store:
        assert store.get_draft(2025)["data"]["screens"]["4952"]["4952:p1:3"] == "1250.00"
    print(f"ok: reopened, calculated, printed {len(pages)} pages, backed up, every screen shown")

    errors = s.errors.read_text(encoding="utf-8", errors="replace")
    assert "Traceback" not in errors and "Error" not in errors, errors
    print("ok: nothing on the exe's error stream")


def screen_size():
    """The runner starts at 1024x768, smaller than the app's window. Take the first ordinary size it offers."""
    mode = ctypes.create_string_buffer(220)                  # DEVMODEW; only the fields below are used
    ctypes.memmove(ctypes.addressof(mode) + 68, ctypes.byref(ctypes.c_ushort(220)), 2)          # dmSize
    ctypes.memmove(ctypes.addressof(mode) + 72, ctypes.byref(ctypes.c_ulong(0x180000)), 4)      # width and height set
    for size in ((1920, 1080), (1600, 900), (1680, 1050), (1440, 900), (1366, 768), (1280, 1024)):
        ctypes.memmove(ctypes.addressof(mode) + 172, (ctypes.c_ulong * 2)(*size), 8)
        if user.ChangeDisplaySettingsW(mode, 0) == 0:
            break
    time.sleep(2)
    print("screen:", user.GetSystemMetrics(0), "x", user.GetSystemMetrics(1))


if __name__ == "__main__":
    if HOME.exists():
        raise SystemExit(f"{HOME} exists; this test only runs on a machine without Taxora data.")
    screen_size()
    smoke = Smoke(sys.argv[1], sys.argv[2])
    try:
        run(smoke)
    except BaseException:
        traceback.print_exc()
        smoke.shot("FAILED")
        print("windows:", windows())
        print("widgets:", widgets(getattr(smoke, "main", 0)))
        print("exe stderr:", smoke.errors.read_text(encoding="utf-8", errors="replace") if smoke.errors.exists() else "")
        if smoke.process is not None and smoke.process.poll() is None:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(smoke.process.pid)], check=False)
        raise SystemExit(1)
