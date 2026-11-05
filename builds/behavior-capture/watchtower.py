#!/usr/bin/env python3
"""watchtower.py - phase-1 behavior capture agent for Praper Media.

Zero-dependency (stdlib only) foreground-activity logger. Records which
application the editor is using and the window title (which for browsers
carries the page/site, e.g. "city timelapse 4k - Storyblocks - Google Chrome").

It NEVER records keystrokes, screen pixels or file contents. Output is a
local JSONL file per day: data/<EDITOR>/watchtower/YYYY-MM-DD.jsonl

Each line: {"ts": <epoch>, "iso": "...", "src": "watchtower", "app": "...", "title": "..."}

Deployment: run on the editor's workstation under their own user account,
one instance per editor:
    python watchtower.py --editor E001 --data-root data --interval 5

Other modes:
    --once     take a single sample and exit (for Task Scheduler / cron)
    --selftest replay a scripted sequence without touching the OS (CI)

Cross-platform: Windows (ctypes user32), macOS (osascript), Linux (xdotool).
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import time

BROWSERS = {"chrome", "msedge", "firefox", "opera", "brave", "safari", "arc", "edge", "browser"}


# ---------------------------------------------------------------- snapshot
def _snapshot():
    """Return {'app': str, 'title': str} for the current foreground window."""
    try:
        if sys.platform == "win32":
            return _win_snapshot()
        if sys.platform == "darwin":
            return _mac_snapshot()
        return _linux_snapshot()
    except Exception as exc:  # never crash the loop
        return {"app": "unknown", "title": "watchtower error: %s" % exc}


def _win_snapshot():
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, wintypes.INT]

    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return {"app": "unknown", "title": ""}
    buf = ctypes.create_unicode_buffer(1024)
    n = user32.GetWindowTextW(hwnd, buf, 1024)
    title = buf.value[:n] if n > 0 else ""

    pid = wintypes.DWORD(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    exe = ""
    if pid.value:
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
        if h:
            size = wintypes.DWORD(1024)
            path = ctypes.create_unicode_buffer(1024)
            if kernel32.QueryFullProcessImageNameW(h, 0, path, ctypes.byref(size)):
                exe = path.value
            kernel32.CloseHandle(h)
    app = os.path.basename(exe).replace(".exe", "") if exe else "unknown"
    return {"app": app.lower(), "title": title.strip()}


def _mac_snapshot():
    def ask(script):
        r = subprocess.run(["osascript", "-e", script],
                           capture_output=True, text=True, timeout=5)
        return r.stdout.strip() if r.returncode == 0 else ""
    app = ask('tell application "System Events" to get name of first application process whose frontmost is true')
    title = ask('tell (first application process whose frontmost is true) to get name of front window')
    return {"app": (app or "unknown").lower(), "title": title.strip()}


def _linux_snapshot():
    def run(args):
        return subprocess.run(args, capture_output=True, text=True, timeout=5).stdout.strip()
    if shutil_which("xdotool"):
        title = run(["xdotool", "getactivewindow", "getwindowname"])
        pid = run(["xdotool", "getactivewindow", "getwindowpid"])
        app = "unknown"
        if pid.isdigit():
            try:
                app = open("/proc/%s/comm" % pid).read().strip()
            except OSError:
                pass
        return {"app": app.lower(), "title": title.strip()}
    return {"app": "unknown", "title": ""}


def shutil_which(name):
    for p in os.environ.get("PATH", "").split(os.pathsep):
        cand = os.path.join(p, name)
        if os.access(cand, os.X_OK):
            return cand
    return None


# ---------------------------------------------------------------- writer
class JsonlWriter:
    def __init__(self, root):
        self.root = pathlib.Path(root)
        self._day = None
        self._fh = None

    def _file(self, day):
        if self._fh is not None and self._day == day:
            return self._fh
        if self._fh is not None:
            self._fh.close()
        path = self.root / ("watchtower/%s.jsonl" % day)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = open(path, "a", encoding="utf-8")
        self._day = day
        return self._fh

    def write(self, snap, src="watchtower"):
        now = dt.datetime.now()
        rec = {
            "ts": time.time(),
            "iso": now.isoformat(timespec="seconds"),
            "src": src,
            "app": snap.get("app", "unknown"),
            "title": snap.get("title", ""),
        }
        if snap.get("url"):
            rec["url"] = snap["url"]
        fh = self._file(now.strftime("%Y-%m-%d"))
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        fh.flush()
        return rec


# ---------------------------------------------------------------- loop
def run_loop(writer, interval, heartbeat, stop_after=None):
    """Poll the foreground window; emit on change + heartbeat for duration accounting."""
    last_key, last_write = None, 0.0
    n = 0
    deadline = time.time() + stop_after if stop_after else None
    while True:
        snap = _snapshot()
        key = (snap["app"], snap["title"])
        now = time.time()
        if key != last_key or (now - last_write) >= heartbeat:
            writer.write(snap)
            n += 1
            last_write = now
        last_key = key
        if deadline and now >= deadline:
            return n
        if key == last_key and (now - last_write) < heartbeat:
            time.sleep(interval)
        else:
            time.sleep(min(interval, 0.5))


SELFTEST_SCRIPT = [
    (0.0, {"app": "premiere pro", "title": "EP_12_raw_react - Sequence 01 - Adobe Premiere Pro"}),
    (18.0, {"app": "chrome", "title": "city timelapse 4k footage - Storyblocks - Google Chrome"}),
    (95.0, {"app": "chrome", "title": "neon overlay pack - MotionArray - Google Chrome"}),
    (40.0, {"app": "premiere pro", "title": "EP_12_raw_react - Sequence 01 - Adobe Premiere Pro"}),
    (25.0, {"app": "whatsapp", "title": "WhatsApp"}),
    (8.0, {"app": "premiere pro", "title": "EP_12_raw_react - Sequence 01 - Adobe Premiere Pro"}),
]


def run_selftest(writer):
    """Replay a scripted sequence through the exact same writer path."""
    t0 = time.time()
    base = dt.datetime.now()
    for delay, snap in SELFTEST_SCRIPT:
        shifted = base + dt.timedelta(seconds=round(delay))
        rec = {
            "ts": t0 + delay,
            "iso": shifted.isoformat(timespec="seconds"),
            "src": "watchtower",
            "app": snap["app"],
            "title": snap["title"],
        }
        shifted_day = shifted.strftime("%Y-%m-%d")
        path = writer.root / ("watchtower/%s.jsonl" % shifted_day)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return len(SELFTEST_SCRIPT)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--editor", required=True, help="editor id, e.g. E001")
    ap.add_argument("--data-root", default="data", help="root dir (default: data)")
    ap.add_argument("--interval", type=float, default=5, help="poll seconds (default 5)")
    ap.add_argument("--heartbeat", type=float, default=60, help="repeat-write seconds (default 60)")
    ap.add_argument("--once", action="store_true", help="single sample then exit")
    ap.add_argument("--selftest", action="store_true", help="scripted replay, no OS access")
    ap.add_argument("--seconds", type=float, default=None, help="run for N seconds then exit")
    args = ap.parse_args()

    root = os.path.join(args.data_root, args.editor)
    writer = JsonlWriter(root)

    if args.selftest:
        n = run_selftest(writer)
        print("selftest: wrote %d events under %s" % (n, root))
        return 0

    snap = _snapshot()
    rec = writer.write(snap)
    if args.once:
        print(json.dumps(rec, ensure_ascii=False))
        return 0

    print("watchtower: logging %s -> %s (Ctrl+C to stop)" % (args.editor, root))
    print("first sample: app=%r title=%r" % (rec["app"], rec["title"][:80]))
    n = run_loop(writer, args.interval, args.heartbeat, stop_after=args.seconds)
    print("watchtower: stopped after %d events" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
