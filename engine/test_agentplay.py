"""Offline checks for engine/agentplay.py. No phone, no input.

The device is replaced by two fakes: `grab` copies one generated PNG, and `adb`
records its arguments and returns canned dumpsys output. So the guards, the
coordinate math and the whole tap path run for real, and nothing is sent.

  python engine/test_agentplay.py
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import agentplay as A  # noqa: E402

FAILS: list[str] = []
CALLS: list[tuple] = []
GAME = "com.cyberjoy.x3/com.unity3d.player.UnityPlayerActivity"
FG = GAME
FG7 = GAME
SRC = A.ROOT / "local-only" / "agent-play-test" / "src.png"
TEST_OUT = A.ROOT / "local-only" / "agent-play-test"


def check(name: str, cond: bool, detail: str = "") -> None:
    print(f"  {'ok  ' if cond else 'FAIL'} {name} {detail if not cond else ''}")
    if not cond:
        FAILS.append(name)


def fake_grab(path: Path, record: bool = True) -> dict:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SRC, path)
    data = path.read_bytes()
    w, h = struct.unpack(">II", data[16:24])
    return {"type": "shot", "ts": A.L.now(), "bytes": len(data),
            "file": str(path.relative_to(A.ROOT)), "width": w, "height": h,
            "sha256": hashlib.sha256(data).hexdigest()}


def fake_adb(*args, timeout: float = 30.0):
    CALLS.append(args)
    if args[:2] == ("shell", "wm"):
        return "Physical size: 1080x2316"
    if args[:3] == ("shell", "dumpsys", "window") and len(args) > 3:
        return (f"Display: mDisplayId=0\n mCurrentFocus=Window{{1 2 {FG}}}\n"
                f"Display: mDisplayId=7\n mCurrentFocus=Window{{3 4 {FG7}}}")
    if args[:2] == ("shell", "dumpsys") and args[2] == "window":
        return f"mCurrentFocus=Window{{1 2 {FG}}}"
    if args[:3] == ("shell", "dumpsys", "display"):
        return "mDisplayId=0\nmDisplayId=7"
    if args[:3] == ("shell", "dumpsys", "SurfaceFlinger"):
        return ('Display 111 (HWC display 0): displayName=""\n'
                'Display 222 (Virtual display): displayName="scrcpy"')
    return ""


def fake_capture(path: Path, display: int) -> dict:
    return fake_grab(path)


def run(argv: list[str]) -> str:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        A.main(argv)
    return out.getvalue()


def fresh_state() -> None:
    A.write_state({"preview_w": 620, "preview_h": 1330,
                   "native_w": 1080, "native_h": 2316,
                   "foreground": GAME, "epoch": time.time()})


def main() -> int:
    global FG
    if TEST_OUT.exists():
        shutil.rmtree(TEST_OUT)
    TEST_OUT.mkdir(parents=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi",
                    "-i", "color=c=black:s=1080x2316:d=1", "-frames:v", "1", str(SRC)],
                   check=True)

    A.OUT = TEST_OUT
    A.STATE = TEST_OUT / "state.json"
    A.LEDGER = TEST_OUT / "actions.jsonl"
    A.SERIAL = "fake-device"
    A.L.SERIAL = "fake-device"
    A.L.grab = fake_grab
    A.capture_to = fake_capture
    A.adb = fake_adb

    print("1. display-0 and stale-preview guards")
    try:
        A.main(["tap", "1", "2"])
        check("display 0 without the flag is refused", False)
    except SystemExit as e:
        check("display 0 without the flag is refused", "owner" in str(e))
    fresh_state()
    out = run(["tap", "310", "1030", "--preview", "--yes-display0", "--dry-run"])
    check("fresh preview maps 310,1030 -> 540,1794", "tap 540 1794" in out)
    A.STATE.write_text(json.dumps({"preview_w": 620, "preview_h": 1330,
                                   "epoch": time.time() - 60}))
    try:
        A.main(["tap", "310", "1030", "--preview", "--yes-display0"])
        check("stale preview is refused", False)
    except SystemExit as e:
        check("stale preview is refused", "60s old" in str(e))
    fresh_state()
    try:
        A.main(["tap", "310", "1030", "--preview", "--display", "7"])
        check("display mismatch is refused", False)
    except SystemExit as e:
        check("display mismatch is refused", "comes from display 0" in str(e))
    fresh_state()
    FG = "com.facebook.katana/com.facebook.katana.LoginActivity"
    try:
        A.main(["tap", "310", "1030", "--preview", "--yes-display0"])
        check("a foreground change is refused", False)
    except SystemExit as e:
        check("a foreground change is refused", "screen changed" in str(e))
    FG = GAME

    print("1b. last-moment check (change during the before-frame)")
    fresh_state()
    CALLS.clear()
    real_capture = A.capture_to

    def flip_capture(path, display):
        global FG
        rec = real_capture(path, display)
        FG = "com.facebook.katana/com.facebook.katana.LoginActivity"
        return rec

    A.capture_to = flip_capture
    try:
        A.main(["key", "BACK", "--yes-display0"])
        check("a change during the before-frame is refused", False)
    except SystemExit as e:
        check("a change during the before-frame is refused", "screen changed before" in str(e))
    A.capture_to = real_capture
    FG = GAME
    check("nothing was sent", not [c for c in CALLS if c[:3] == ("shell", "input", "keyevent")])

    print("2. tap path (fake device)")
    CALLS.clear()
    fresh_state()
    out = run(["tap", "310", "1030", "--preview", "--yes-display0", "--label", "unit"])
    sent = [c for c in CALLS if c[:3] == ("shell", "input", "tap")]
    check("one tap is sent at the mapped point",
          sent == [("shell", "input", "tap", "540", "1794")])
    check("a before frame and an after frame are written",
          len(list(TEST_OUT.glob("*_before-unit.png"))) == 1
          and len(list(TEST_OUT.glob("*_after-unit.png"))) == 1)
    last = json.loads(A.LEDGER.read_text(encoding="utf-8").splitlines()[-1])
    check("the action is logged with both hashes",
          last["type"] == "action" and bool(last["before_sha"]) and bool(last["after_sha"]))
    check("identical frames report no change", last["mean"] == 0.0 and last["max"] == 0)

    print("3. shot, preview and state")
    out = run(["shot", "--name", "unit"])
    check("preview is 620x1330", "620x1330" in out)
    st = json.loads(A.STATE.read_text(encoding="utf-8"))
    check("state points at the new preview", st["preview_w"] == 620 and st["preview_h"] == 1330)
    check("a JPEG exists", (A.ROOT / st["preview"]).exists())

    print("4. key needs the display-0 flag too")
    try:
        A.main(["key", "BACK"])
        check("key without the flag is refused", False)
    except SystemExit as e:
        check("key without the flag is refused", "owner" in str(e))

    print("5. swipe and key send the expected input")
    CALLS.clear()
    run(["swipe", "10", "20", "30", "40", "--yes-display0"])
    check("swipe sends the four points and the duration",
          ("shell", "input", "swipe", "10", "20", "30", "40", "300") in CALLS)
    CALLS.clear()
    run(["key", "BACK", "--yes-display0"])
    check("key sends keyevent BACK",
          ("shell", "input", "keyevent", "BACK") in CALLS)

    print("6. private display")
    CALLS.clear()
    out = run(["shot", "--display", "7", "--name", "bg"])
    st = json.loads(A.STATE.read_text(encoding="utf-8"))
    check("shot stores the display", st.get("display") == 7)
    check("the private preview is 620x1330", "620x1330" in out)
    out = run(["tap", "310", "1030", "--preview", "--display", "7", "--label", "bg"])
    check("a private-display tap is sent with -d 7",
          ("shell", "input", "-d", "7", "tap", "540", "1794") in CALLS)
    last = json.loads(A.LEDGER.read_text(encoding="utf-8").splitlines()[-1])
    check("the ledger records display 7", last["display"] == 7)
    check("the ledger has both hashes", bool(last["before_sha"]) and bool(last["after_sha"]))
    out = run(["wait", "--display", "7", "--timeout", "3"])
    st = json.loads(A.STATE.read_text(encoding="utf-8"))
    check("wait keeps display 7", st.get("display") == 7)
    out = run(["tap", "310", "1030", "--preview", "--display", "7", "--dry-run"])
    check("a preview tap after wait works", "tap 540 1794" in out)
    CALLS.clear()
    run(["key", "BACK", "--display", "7"])
    check("key on display 7 sends -d 7",
          ("shell", "input", "-d", "7", "keyevent", "BACK") in CALLS)
    CALLS.clear()
    run(["swipe", "10", "20", "30", "40", "--display", "7"])
    check("swipe on display 7 sends -d 7",
          ("shell", "input", "-d", "7", "swipe", "10", "20", "30", "40", "300") in CALLS)
    try:
        A.main(["tap", "1", "2", "--display", "9"])
        check("a missing display is refused", False)
    except SystemExit as e:
        check("a missing display is refused", "does not exist" in str(e))

    if FAILS:
        print(f"\n{len(FAILS)} failed: {', '.join(FAILS)}")
        return 1
    print("\nall assertions passed")
    shutil.rmtree(TEST_OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
