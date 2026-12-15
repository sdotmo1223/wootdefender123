"""Play the stage and stop on the first Elite panel the patch touches.

    py -3 mod/flip-all/autoplay.py --display 9 --sf 11529215047271794338

Taps card slot 1 on each level-up panel until `reveal.log` gains an `open five`
line, then saves the frame and stops WITHOUT a tap, so the five cards can be seen.
Needs the guest build and a private display (see README.md).
"""
import argparse
import hashlib
import subprocess
import sys
import time
from pathlib import Path

PKG = "com.cyberjoy.x3"
LOG = f"/sdcard/Android/data/{PKG}/files/reveal.log"


def run(args, out=None):
    if out is not None:
        with open(out, "wb") as f:
            return subprocess.run(args, stdout=f, stderr=subprocess.DEVNULL).returncode
    return subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--serial", default="adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp")
    ap.add_argument("--display", type=int, required=True, help="logical display id for input")
    ap.add_argument("--sf", required=True, help="SurfaceFlinger display id for screencap")
    ap.add_argument("--out", default="D:/cache/tmp/elite")
    ap.add_argument("--steps", type=int, default=20, help="panels to pass before giving up")
    ap.add_argument("--tap", default="543,860", help="card slot 1, below the skill tooltip")
    args = ap.parse_args()

    from PIL import Image  # noqa: PLC0415 - clear message if Pillow is missing

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    tx, ty = (int(v) for v in args.tap.split(","))

    def adb(*rest, target=None):
        cmd = ["adb", "-s", args.serial] + list(rest)
        return run(cmd, out=target)

    def shot(name):
        p = out / name
        adb("exec-out", "screencap", "-d", args.sf, "-p", target=p)
        return p

    def reveal_lines():
        r = subprocess.run(["adb", "-s", args.serial, "shell", "cat", LOG],
                           capture_output=True, text=True)
        return r.stdout.count("open five") + r.stdout.count("panel patched")

    def is_panel(p):
        im = Image.open(p).convert("RGB")
        im = im.resize((1080, 2316)) if im.size != (1080, 2316) else im
        px = list(im.crop((300, 500, 780, 560)).getdata())
        n = len(px)
        r, g, b = (sum(q[i] for q in px) // n for i in range(3))
        return r >= 10 and b >= 15

    before = reveal_lines()
    last_hash = hashlib.md5(shot("start.png").read_bytes()).hexdigest()
    stuck = 0
    print("hook lines before:", before)
    for step in range(1, args.steps + 1):
        for _ in range(45):
            p = shot("poll.png")
            try:
                if is_panel(p):
                    break
            except Exception:  # a cut frame can land here; try again
                time.sleep(2)
                continue
            time.sleep(2)
        else:
            shot("no_panel.png")
            print("no panel at step", step, "- the run stopped")
            return 1

        shot(f"panel_{step:02d}.png")
        now = reveal_lines()
        if now > before:
            print("PATCH FIRED at step", step, "- frame saved, no tap sent")
            return 0
        adb("shell", "input", "-d", str(args.display), "tap", str(tx), str(ty))
        time.sleep(2)
        after = shot("after_tap.png")
        here = hashlib.md5(after.read_bytes()).hexdigest()
        if here == last_hash:
            stuck += 1
            if stuck >= 2:
                shot(f"stuck_{step:02d}.png")
                print("the screen did not change after two taps - stop, check stuck_", step)
                return 3
        else:
            stuck = 0
        last_hash = here
        before = now
    print("used all steps without a patch line")
    return 1


if __name__ == "__main__":
    sys.exit(main())
