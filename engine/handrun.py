"""Watch one battle on a private display and record every level-up hand.

This is the writer counterpart of `collect.py`. `collect.py` stays read-only;
this one taps, so it has its own file and its own strict rules:

  * it only ever taps inside the three card rows (x 540, y from --rows);
  * it taps only after two near-identical frames **and** a purple "Level Up"
    banner check, so a tap can never land on a purchase or ad button;
  * it stops when the frames go still without a banner (the result screen)
    or when the game is no longer the front window.

Every hand is saved as a full frame, a zoomed crop of the `Lv.N` corner, and a
line in `hands.jsonl` with the row that was taken.

  python engine/handrun.py --display 7 --out local-only/agent-play/panels/run1
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import agentplay as A  # noqa: E402
import collect as C  # noqa: E402

GAME = "com.cyberjoy.x3"
ROWS = (792, 1066, 1336)
TAP_X = 540
BANNER_CROP = "crop=380:46:350:492,scale=1:1"
LV_CROP = "crop=200:60:460:200,scale=600:-1"


def mean_rgb(png: Path, vf: str) -> tuple[int, int, int]:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png), "-vf", vf,
                        "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if r.returncode != 0 or len(r.stdout) < 3:
        return (0, 0, 0)
    return tuple(r.stdout[:3])  # type: ignore[return-value]


def is_panel(png: Path) -> bool:
    """The "Level Up" words are purple-white; the result screen is blue-white.

    Measured on four frames: panels give (82,50,131) and (119,84,164), the
    result screen (60,78,91). So the test is red and blue well above green,
    which is what makes the banner purple. It does not use brightness, because
    the panel is drawn over a dark battle field and its luma varies a lot.
    """
    r, g, b = mean_rgb(png, BANNER_CROP)
    return r >= 60 and (r - g) >= 25 and (b - g) >= 40


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tap(display: int, y: int) -> None:
    A.adb("shell", "input", "-d", str(display), "tap", str(TAP_X), str(y))


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--display", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--gap", type=float, default=0.6)
    ap.add_argument("--row", type=int, default=0, help="card row to take: 0 top, 1 middle, 2 bottom")
    ap.add_argument("--still-end", type=float, default=10.0,
                    help="stop after this many seconds of still frames with no banner")
    args = ap.parse_args(argv)

    A.resolve_serial()
    A.check_display(args.display, False)  # display 0 is the owner's screen, always
    out = Path(args.out)
    out = (out if out.is_absolute() else Path.cwd() / out).resolve()

    def rel(p: Path) -> str:
        try:
            return str(p.relative_to(A.ROOT))
        except ValueError:
            return str(p)
    out.mkdir(parents=True, exist_ok=True)
    log = (out / "hands.jsonl").open("a", encoding="utf-8")
    tmp = out / "_frame.png"
    ry = ROWS[args.row]
    end = time.time() + args.seconds
    prev = None
    streak = 0
    in_panel = False
    still_since = None
    hands = 0
    for line in (out / "hands.jsonl").read_text(encoding="utf-8").splitlines() if (out / "hands.jsonl").exists() else []:
        try:
            hands = max(hands, int(json.loads(line)["hand"]))
        except (ValueError, KeyError):
            pass
    print(f"resume at hand {hands + 1}", flush=True)
    last_sha = ""
    print(f"watch display {args.display} for {args.seconds:.0f}s, take row {args.row} "
          f"(y={ry}) -> {out}", flush=True)

    while time.time() < end:
        t0 = time.time()
        try:
            rec = A.capture_to(tmp, args.display)
        except SystemExit as e:
            print(f"capture stopped: {e}", flush=True)
            break
        data = tmp.read_bytes()
        if not data.startswith(b"\x89PNG"):
            print("  not a PNG - secure display? stop", flush=True)
            break
        fp = C.fingerprint(tmp)
        mean, mx = (999.0, 255) if prev is None else C.deltas(prev, fp)
        prev = fp
        still = mean <= 1.5 and mx <= 30
        streak = streak + 1 if still else 0
        still_since = (still_since or time.time()) if still else None

        if streak >= 2 and not in_panel:
            if is_panel(tmp):
                sha = hashlib.sha256(data).hexdigest()
                hands += 1
                full = out / f"hand_{hands:03d}.png"
                full.write_bytes(data)
                lv = out / f"hand_{hands:03d}_lv.png"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(full),
                                "-vf", LV_CROP, str(lv)], check=False)
                r, g, b = mean_rgb(full, BANNER_CROP)
                line = {"hand": hands, "ts": now_iso(), "level": hands + 1,
                        "file": rel(full), "lv_file": rel(lv), "row": args.row,
                        "tap_y": ry, "mean": round(mean, 3), "max": mx,
                        "banner_rgb": [r, g, b], "size": [rec["width"], rec["height"]]}
                log.write(json.dumps(line) + "\n")
                log.flush()
                print(f"  hand {hands:03d}  panel  mean {mean:5.2f}  banner {r},{g},{b}  take row {args.row}",
                      flush=True)
                fg = A.foreground(args.display)
                if GAME not in fg:
                    print(f"  front window is {fg}; stop without tapping", flush=True)
                    break
                tap(args.display, ry)
                last_sha = sha
                in_panel = True
                time.sleep(1.0)
            elif still_since and time.time() - still_since >= args.still_end:
                print(f"  still for {args.still_end:.0f}s with no Level Up banner: "
                      "result screen or menu. stop.", flush=True)
                break
        elif not still:
            if in_panel:
                print("  battle resumed", flush=True)
            in_panel = False

        time.sleep(max(0.0, args.gap - (time.time() - t0)))

    tmp.unlink(missing_ok=True)
    log.close()
    print(f"done: {hands} hand(s) recorded", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
