"""Agent eyes and hands for the phone: capture, preview, settle, tap, swipe.

`live.py` stays read-only; this is the only place that injects input. It reuses
`live.grab` for display 0 and `screencap -d` for a private display, with
`collect.fingerprint` / `collect.deltas` for pixel comparison, so the frame,
hash and motion test code lives in one module.

Three guards stay in front of every tap:
  * display 0 is the owner's screen: input there needs --yes-display0;
  * --preview coordinates are refused when the last shot is older than
    --max-age (20 s), because the screen can change under an old image;
  * --preview coordinates must come from the same display, and the foreground
    app is read per display.

  python engine/agentplay.py doctor
  python engine/agentplay.py shot --name home
  python engine/agentplay.py shot --display 7 --name bg
  python engine/agentplay.py wait
  python engine/agentplay.py tap --preview 310 1030 --yes-display0
  python engine/agentplay.py tap --preview 100 1120 --display 7
  python engine/agentplay.py swipe 540 1881 300 900 --ms 400 --yes-display0
  python engine/agentplay.py key BACK --yes-display0

Every action goes to local-only/agent-play/actions.jsonl with the foreground
window, both frame hashes and the pixel delta.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import collect as C  # noqa: E402
import live as L  # noqa: E402

ROOT = L.ROOT
OUT = ROOT / "local-only" / "agent-play"
STATE = OUT / "state.json"
LEDGER = OUT / "actions.jsonl"
PREVIEW_W = 620
SERIAL = os.environ.get("ORACLE_SERIAL", "")


def stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def log(rec: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def adb(*args: str, timeout: float = 30.0) -> str:
    cmd = [str(L.ADB)] + (["-s", SERIAL] if SERIAL else []) + [str(a) for a in args]
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise SystemExit(f"adb timed out: {' '.join(map(str, args))}")
    if r.returncode != 0:
        raise SystemExit(f"adb failed ({r.returncode}): {' '.join(map(str, args))}\n"
                         + r.stderr.decode("utf-8", "replace").strip())
    return r.stdout.decode("utf-8", "replace")


def devices() -> list[str]:
    rows = []
    for line in adb("devices").splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            rows.append(parts[0])
    return rows


def set_serial(value: str) -> None:
    global SERIAL
    SERIAL = L.SERIAL = value


def resolve_serial() -> None:
    if SERIAL:
        set_serial(SERIAL)
        return
    rows = devices()
    if not rows:
        subprocess.run([str(L.ADB), "reconnect"], stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, timeout=20)
        rows = devices()
    if not rows:
        raise SystemExit("no adb device. Try:\n"
                         "  adb mdns services          # is the phone advertising?\n"
                         "  adb connect <ip>:<port>    # read the port from Wireless debugging\n"
                         "  or connect the phone by USB.")
    if len(rows) > 1:
        raise SystemExit("more than one device; set ORACLE_SERIAL to one of:\n  "
                         + "\n  ".join(rows))
    set_serial(rows[0])  # live.grab must use the same handle


def read_state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_state(data: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def preview(png: Path, native_w: int, native_h: int, width: int = PREVIEW_W) -> dict | None:
    ff = shutil.which("ffmpeg")
    if not ff:
        print("no preview: ffmpeg is not on PATH")
        return None
    png = png.resolve()
    jpg = png.with_suffix(".jpg")
    r = subprocess.run([ff, "-loglevel", "error", "-y", "-i", str(png),
                        "-vf", f"scale={width}:-1", "-q:v", "6", str(jpg)],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode != 0:
        print(f"no preview: ffmpeg failed: {r.stderr[:160].decode('utf-8', 'replace')}")
        return None
    return {"file": str(jpg.relative_to(ROOT)), "width": width,
            "height": max(1, round(native_h * width / native_w)),
            "bytes": jpg.stat().st_size}


def foreground(display: int = 0) -> str:
    """The focused window on one display. `dumpsys window` alone shows display 0."""
    out = adb("shell", "dumpsys", "window", "displays")
    blocks = re.split(r"(?:^|\n)\s*Display: mDisplayId=(\d+)", out)
    for i in range(1, len(blocks), 2):
        if int(blocks[i]) == display:
            hit = re.search(r"mCurrentFocus=Window\{[^ ]+ [^ ]+ ([^}]+)\}", blocks[i + 1])
            return hit.group(1).strip() if hit else "unknown"
    return "unknown"


def screen_size(display: int = 0) -> tuple[int, int]:
    if display:
        st = read_state()
        if st.get("display") == display and st.get("native_w"):
            return int(st["native_w"]), int(st["native_h"])
    sizes = re.findall(r"(\d+)x(\d+)", adb("shell", "wm", "size"))
    if not sizes:
        raise SystemExit("cannot read the screen size")
    w, h = sizes[-1]
    return int(w), int(h)


def display_exists(display: int) -> bool:
    if display == 0:
        return True
    return re.search(rf"mDisplayId={display}\b", adb("shell", "dumpsys", "display")) is not None


def check_display(display: int, yes_display0: bool) -> None:
    if display == 0:
        if not yes_display0:
            raise SystemExit(
                "refusing display 0: it is the owner's screen. Use a private display, "
                "or pass --yes-display0 only when the owner asked for front-screen play.")
        return
    if not display_exists(display):
        raise SystemExit(f"display {display} does not exist. Start a private display first.")


def coords(x: int, y: int, display: int, from_preview: bool,
           max_age: float = 20.0) -> tuple[int, int]:
    if from_preview:
        st = read_state()
        was_display = st.get("display", 0)
        if was_display != display:
            raise SystemExit(
                f"--preview comes from display {was_display}; refusing to send it to "
                f"display {display}. Take a shot with --display {display} first.")
        pw, ph = st.get("preview_w"), st.get("preview_h")
        if not pw or not ph:
            raise SystemExit("--preview needs a shot first: run shot --name ...")
        age = time.time() - st.get("epoch", 0)
        if age > max_age:
            raise SystemExit(
                f"the preview is {age:.0f}s old (limit {max_age:.0f}s). The screen may have "
                "changed. Run shot again and look at the new preview before tapping.")
        was = st.get("foreground")
        now_fg = foreground(display)
        if was and now_fg != was:
            raise SystemExit(
                f"the screen changed since the shot: {was} -> {now_fg}. "
                "Take a new shot and look at it before tapping.")
        nw, nh = st.get("native_w"), st.get("native_h")
        if not nw or not nh:
            nw, nh = screen_size(display)
        x, y = round(x * nw / pw), round(y * nh / ph)
    sw, sh = screen_size(display)
    if not (0 <= x < sw and 0 <= y < sh):
        raise SystemExit(f"point {x},{y} is outside {sw}x{sh}")
    return x, y


def sf_display(display: int) -> str:
    """The 64-bit SurfaceFlinger id that `screencap -d` needs for a private display."""
    out = adb("shell", "dumpsys", "SurfaceFlinger", "--display-id")
    rows = re.findall(r"Display (\d+) \(([^)]*)\): displayName=\"([^\"]*)\"", out)
    virt = [(sf, name) for sf, kind, name in rows if "Virtual" in kind]
    if len(virt) == 1:
        return virt[0][0]
    if not virt:
        raise SystemExit(f"display {display} has no virtual surface; start scrcpy --new-display")
    raise SystemExit("more than one virtual display; stop the extra scrcpy session")


def frame_rec(p: Path, display: int = 0) -> dict:
    data = p.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n") or len(data) < 33 or data[12:16] != b"IHDR":
        raise SystemExit("capture is not a PNG - the display may be secure")
    w, h = struct.unpack(">II", data[16:24])
    return {"type": "shot", "ts": L.now(), "file": str(p.relative_to(ROOT)),
            "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "width": w, "height": h, "display": display}


def capture_to(p: Path, display: int) -> dict:
    if display == 0:
        rec = L.grab(p, record=False)
        rec["display"] = 0
        return rec
    sf = sf_display(display)
    with p.open("wb") as fh:
        subprocess.run([str(L.ADB), "-s", SERIAL, "exec-out", "screencap", "-d", sf, "-p"],
                       stdout=fh, stderr=subprocess.PIPE, check=False)
    return frame_rec(p, display)


def grab(tag: str, display: int = 0) -> tuple[Path, dict, bytes]:
    """A frame in the play folder, not the kb session: scratch, not a ledger."""
    p = OUT / f"{stamp()}_{tag}.png"
    rec = capture_to(p, display)
    return p, rec, C.fingerprint(p)


def run_action(action: str, args: list[str], display: int, yes_display0: bool,
               fast: bool, dry: bool, label: str) -> int:
    check_display(display, yes_display0)
    fg = foreground(display)
    tag = f"-{label}" if label else ""
    before = before_rec = None
    if not fast and not dry:
        # A failed before-frame aborts: never send input blind.
        _, before_rec, before = grab(f"before{tag}", display)
    cmd = ["shell", "input"]
    if display:
        cmd += ["-d", str(display)]
    cmd += [action, *map(str, args)]
    print(f"{action} {' '.join(map(str, args))}  display {display}")
    if label:
        print(f"label {label}")
    print(f"foreground {fg}")
    if dry:
        print("dry run: not sent")
        log({"type": "dry", "ts": L.now(), "action": action, "args": args,
             "display": display, "foreground": fg, "label": label})
        return 0
    # Last-moment check: the before-frame takes about a second, and the owner
    # can switch apps in that time. Every input path passes through here.
    fg_now = foreground(display)
    if fg_now != fg:
        raise SystemExit(f"the screen changed before the action: {fg} -> {fg_now}. "
                         "Nothing was sent.")
    adb(*cmd)
    time.sleep(0.45)
    after_rec = None
    mean = mx = None
    try:
        if not fast:
            p, after_rec, after = grab(f"after{tag}", display)
            prev = preview(p, after_rec["width"], after_rec["height"])
            if prev:
                write_state({**read_state(), "last": after_rec["file"],
                             "preview": prev["file"],
                             "preview_w": prev["width"], "preview_h": prev["height"],
                             "native_w": after_rec["width"], "native_h": after_rec["height"],
                             "display": display, "foreground": foreground(display),
                             "epoch": time.time()})
            if before is not None:
                mean, mx = C.deltas(before, after)
            print(f"shot   {after_rec['file']}")
            print(f"preview {prev['file'] if prev else '(none)'}")
            if mean is not None:
                print(f"changed {'yes' if (mean > 1.5 or mx > 30) else 'no':3s}  "
                      f"mean {mean:6.2f}  max {mx:3d}")
                if mean <= 1.5 and mx <= 30:
                    print("  note: pixels barely moved; the tap may have missed. "
                          "Check the preview, then retry with a fresh shot.")
    finally:
        # The input is already sent. Keep the record even if the after-frame failed.
        log({"type": "action", "ts": L.now(), "action": action, "args": args,
             "display": display, "foreground": fg, "label": label,
             "before": before_rec["file"] if before_rec else None,
             "before_sha": before_rec["sha256"] if before_rec else None,
             "after": after_rec["file"] if after_rec else None,
             "after_sha": after_rec["sha256"] if after_rec else None,
             "mean": None if mean is None else round(mean, 3),
             "max": mx})
    return 0


def displays() -> list[int]:
    ids = {int(n) for n in re.findall(r"mDisplayId=(\d+)", adb("shell", "dumpsys", "display"))}
    return sorted(ids) or [0]


def cmd_doctor(_: argparse.Namespace) -> int:
    global SERIAL
    print(f"adb        {L.ADB}")
    print(f"out        {OUT.relative_to(ROOT)}")
    rows = devices()
    if not rows:
        print("device     FAIL no phone (USB or adb connect)")
        return 1
    set_serial(SERIAL or rows[0])
    print(f"device     {SERIAL}  ({len(rows)} attached)")
    model = adb("shell", "getprop", "ro.product.model").strip()
    sdk = adb("shell", "getprop", "ro.build.version.sdk").strip()
    print(f"model      {model}  android {sdk}")
    pkg = adb("shell", "dumpsys", "package", "com.cyberjoy.x3")
    ver = re.search(r"versionName=(\S+)", pkg)
    code = re.search(r"versionCode=(\d+)", pkg)
    print(f"game       {ver.group(1) if ver else '?'} ({code.group(1) if code else '?'})")
    ids = displays()
    fgs = {i: foreground(i) for i in ids}
    for i in ids:
        print(f"foreground {i}: {fgs[i]}")
    print(f"screen     {'awake' if 'mWakefulness=Awake' in adb('shell', 'dumpsys', 'power') else 'asleep'}")
    print(f"size       {'x'.join(map(str, screen_size()))}")
    if not shutil.which("ffmpeg"):
        print("ffmpeg     FAIL previews and frame deltas need it")
        return 1
    print(f"ffmpeg     {shutil.which('ffmpeg')}")
    front = any("com.cyberjoy.x3" in f for f in fgs.values())
    print("ok         " + ("ready" if front else "warnings: game is not in front of any display"))
    return 0


def cmd_shot(ns: argparse.Namespace) -> int:
    check_display(ns.display, True)
    p, rec, _ = grab(ns.name or "shot", ns.display)
    log(rec)
    prev = preview(p, rec["width"], rec["height"], ns.width)
    print(f"shot    {rec['file']}  {rec['width']}x{rec['height']}  {rec['bytes']:,}b")
    if prev:
        write_state({"last": rec["file"], "preview": prev["file"],
                     "preview_w": prev["width"], "preview_h": prev["height"],
                     "native_w": rec["width"], "native_h": rec["height"],
                     "display": ns.display, "foreground": foreground(ns.display),
                     "epoch": time.time()})
        print(f"preview {prev['file']}  {prev['width']}x{prev['height']}  {prev['bytes']:,}b")
        print(f"scale   x{rec['width'] / prev['width']:.4f}  (native = preview x this)")
    return 0


def cmd_wait(ns: argparse.Namespace) -> int:
    check_display(ns.display, True)
    t0 = time.time()
    tmp = OUT / "_wait.png"
    prev_fp = None
    streak = 0
    seen = 0
    last = last_rec = None
    while time.time() - t0 < ns.timeout:
        rec = capture_to(tmp, ns.display)
        fp = C.fingerprint(tmp)
        seen += 1
        if prev_fp is not None:
            mean, mx = C.deltas(prev_fp, fp)
            streak = streak + 1 if (mean <= ns.mean and mx <= ns.max) else 0
            print(f"  {seen:2d}  mean {mean:6.2f}  max {mx:3d}  streak {streak}")
            if streak >= ns.need:
                last = OUT / f"{stamp()}_settled.png"
                tmp.replace(last)
                last_rec = rec
                break
        else:
            print(f"  {seen:2d}  first frame")
        prev_fp = fp
        last_rec = rec
        time.sleep(ns.gap)
    if last is None:
        if not tmp.exists():
            raise SystemExit("wait: no frame captured (timeout too short?)")
        last = OUT / f"{stamp()}_unsettled.png"
        tmp.replace(last)
    last_rec["file"] = str(last.relative_to(ROOT))
    last_rec["display"] = ns.display
    log(last_rec)
    prev = preview(last, last_rec["width"], last_rec["height"])
    if prev:
        write_state({"last": last_rec["file"], "preview": prev["file"],
                     "preview_w": prev["width"], "preview_h": prev["height"],
                     "native_w": last_rec["width"], "native_h": last_rec["height"],
                     "display": ns.display, "foreground": foreground(ns.display),
                     "epoch": time.time()})
    print(f"{'settled' if last.name.endswith('_settled.png') else 'not settled'} "
          f"after {seen} frame(s) in {time.time() - t0:.1f}s")
    print(f"shot    {last_rec['file']}")
    if prev:
        print(f"preview {prev['file']}")
    return 0


def cmd_tap(ns: argparse.Namespace) -> int:
    x, y = coords(ns.x, ns.y, ns.display, ns.preview, ns.max_age)
    return run_action("tap", [x, y], ns.display, ns.yes_display0, ns.fast,
                      ns.dry_run, ns.label)


def cmd_swipe(ns: argparse.Namespace) -> int:
    x1, y1 = coords(ns.x1, ns.y1, ns.display, ns.preview, ns.max_age)
    x2, y2 = coords(ns.x2, ns.y2, ns.display, ns.preview, ns.max_age)
    return run_action("swipe", [x1, y1, x2, y2, ns.ms], ns.display, ns.yes_display0,
                      ns.fast, ns.dry_run, ns.label)


def cmd_key(ns: argparse.Namespace) -> int:
    return run_action("keyevent", [ns.name], ns.display, ns.yes_display0, ns.fast,
                      ns.dry_run, ns.label)


def add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--display", type=int, default=0,
                   help="display id for input (default 0 = the owner's screen; "
                        "a private display needs no flag)")
    p.add_argument("--yes-display0", action="store_true",
                   help="confirm the owner asked for input on display 0")
    p.add_argument("--fast", action="store_true", help="send without before/after frames")
    p.add_argument("--dry-run", action="store_true", help="print the command, send nothing")
    p.add_argument("--label", default="", help="name for the ledger")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(
        description="Agent eyes and hands. Refuses input on display 0 without --yes-display0.")
    sub = ap.add_subparsers(dest="cmd")
    sp = sub.add_parser("doctor", help="adb, device, game, screen, ffmpeg")
    sp.set_defaults(fn=cmd_doctor)
    sp = sub.add_parser("shot", help="capture a PNG and a small preview")
    sp.add_argument("--name", default="shot")
    sp.add_argument("--width", type=int, default=PREVIEW_W)
    sp.add_argument("--display", type=int, default=0,
                    help="display id to capture (default 0 = the owner's screen)")
    sp.set_defaults(fn=cmd_shot)
    sp = sub.add_parser("wait", help="capture until two frames agree")
    sp.add_argument("--display", type=int, default=0,
                    help="display id to watch (default 0 = the owner's screen)")
    sp.add_argument("--timeout", type=float, default=8.0)
    sp.add_argument("--need", type=int, default=2)
    sp.add_argument("--gap", type=float, default=0.4)
    sp.add_argument("--mean", type=float, default=1.5)
    sp.add_argument("--max", type=int, default=30)
    sp.set_defaults(fn=cmd_wait)
    sp = sub.add_parser("tap", help="tap at native X Y, or --preview coordinates")
    sp.add_argument("x", type=int)
    sp.add_argument("y", type=int)
    sp.add_argument("--preview", action="store_true",
                    help="X Y are from the last preview image, not native pixels")
    sp.add_argument("--max-age", type=float, default=20.0,
                    help="refuse --preview coordinates older than this many seconds")
    add_common(sp)
    sp.set_defaults(fn=cmd_tap)
    sp = sub.add_parser("swipe", help="swipe from A to B")
    for name in ("x1", "y1", "x2", "y2"):
        sp.add_argument(name, type=int)
    sp.add_argument("--ms", type=int, default=300)
    sp.add_argument("--preview", action="store_true")
    sp.add_argument("--max-age", type=float, default=20.0)
    add_common(sp)
    sp.set_defaults(fn=cmd_swipe)
    sp = sub.add_parser("key", help="send a key event, e.g. BACK")
    sp.add_argument("name")
    add_common(sp)
    sp.set_defaults(fn=cmd_key)

    ns = ap.parse_args(argv)
    if not getattr(ns, "fn", None):
        print(__doc__)
        return 2
    if not L.ADB.exists():
        raise SystemExit(f"adb not found at {L.ADB}; set ORACLE_ADB or put adb on PATH")
    if ns.cmd != "doctor":
        resolve_serial()
    return ns.fn(ns)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(130)
