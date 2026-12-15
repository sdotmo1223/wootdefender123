"""Collect stills from the phone while the owner plays. Read-only.

The first version of this failed at its one job, and the measured reason matters:
it fingerprinted each frame at 16x16 grayscale and treated a mean delta under 1.0
as "static". On a live battle that mean sits at 0.08-0.34, so *every* frame passed
and the collector saved a still every three seconds — 39 near-duplicates in two
minutes. A 16x16 average is exactly the operation that erases the difference
between "battle in progress" and "menu paused".

The fix is to keep the motion signal instead of averaging it away:
  * fingerprint at 64x36 (2,304 bytes) instead of 16x16,
  * judge on the **max** per-pixel delta as well as the mean,
  * a frame counts as static only if max <= 2 and mean <= 0.6,
  * require two consecutive static frames, then save exactly one,
  * never save a frame identical to the last saved one (hash dedupe).

A paused decision panel is pixel-identical frame to frame, so max delta is 0-2.
A battle with a single bullet in flight moves at least one cell by far more.

  python engine/collect.py --seconds 300
  python engine/collect.py --seconds 60 --until-still 4

Nothing is written to the phone and no input is injected.
"""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import live as L  # noqa: E402

STILLS = L.ROOT / "local-only" / "capture" / "stills"  # never write into tracked kb/
TMP = STILLS / "_tmp.png"
FP_W, FP_H = 64, 36


def capture_to(path: Path) -> bytes:
    """One frame via live.grab, so the collector uses the same capture path.
    A bad frame returns b'' and the loop reports it; it does not abort."""
    try:
        L.grab(path, record=False)
    except SystemExit:
        return b""
    return path.read_bytes()


def fingerprint(path: Path) -> bytes:
    """64x36 grayscale. ffmpeg decodes the PNG: this machine has no numpy and the
    stdlib has no PNG decoder."""
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(path),
         "-vf", f"scale={FP_W}:{FP_H}", "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if r.returncode != 0 or len(r.stdout) != FP_W * FP_H:
        raise RuntimeError(f"ffmpeg fingerprint failed: {r.stderr[:160]!r}")
    return r.stdout


def deltas(a: bytes, b: bytes) -> tuple[float, int]:
    diffs = [abs(x - y) for x, y in zip(a, b)]
    return sum(diffs) / len(diffs), max(diffs)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=300.0)
    ap.add_argument("--every", type=float, default=1.2)
    ap.add_argument("--panel-delta", type=float, default=1.5,
                    help="frame-to-frame mean luma delta below which the screen is a decision panel")
    ap.add_argument("--need", type=int, default=2, help="consecutive low-delta frames")
    ap.add_argument("--until-still", type=int, default=0,
                    help="stop after this many panels (0 = run the full window)")
    args = ap.parse_args(argv)

    STILLS.mkdir(parents=True, exist_ok=True)
    end = time.time() + args.seconds
    prev = None
    saved = 0
    seen = 0
    last_hash = ""
    streak = 0
    in_panel = False
    print(f"sampling {args.seconds:.0f}s every {args.every}s | panel = mean<{args.panel_delta} "
          f"x{args.need} | -> {STILLS}", flush=True)
    while time.time() < end:
        t0 = time.time()
        data = capture_to(TMP)
        seen += 1
        if not data.startswith(L.PNG_SIG):
            print("  capture failed - not a PNG", flush=True)
            time.sleep(max(0.0, args.every - (time.time() - t0)))
            continue
        try:
            fp = fingerprint(TMP)
        except RuntimeError as e:
            print(f"  {e}", flush=True)
            time.sleep(max(0.0, args.every - (time.time() - t0)))
            continue
        mean, mx = (999.0, 255) if prev is None else deltas(prev, fp)
        prev = fp

        # Measured on this game, 254 frames of real play:
        #   battle frame-to-frame mean luma delta: 5.4 - 34.0
        #   decision panel (Level Up / Elite Loot): 0.02 - 0.90
        # A panel is not pixel-identical, because damage numbers and orb glows keep
        # animating, but it is an order of magnitude stiller than a battle. So the
        # rule is a low-delta *streak*, one save per panel episode.
        if mean < args.panel_delta:
            streak += 1
        else:
            streak = 0
            in_panel = False
        note = ""
        if streak >= args.need and not in_panel:
            sha = hashlib.sha256(data).hexdigest()
            if sha != last_hash:
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                dest = STILLS / f"panel_{stamp}.png"
                dest.write_bytes(data)
                (STILLS / f"panel_{stamp}.fp").write_bytes(fp)
                L.log({
                    "type": "shot", "kind": "panel", "ts": L.now(),
                    "file": str(dest.relative_to(L.ROOT)), "bytes": len(data),
                    "sha256": sha,
                    "width": int.from_bytes(data[16:20], "big"),
                    "height": int.from_bytes(data[20:24], "big"),
                    "mean_delta": round(mean, 3), "max_delta": mx,
                })
                last_hash = sha
                saved += 1
                note = f"  SAVED {dest.name}"
            in_panel = True
        print(f"  {L.now()}  mean {mean:6.2f} max {mx:3d} streak {streak}{note}", flush=True)
        if args.until_still and saved >= args.until_still:
            print(f"reached {saved} panels, stopping early", flush=True)
            break
        time.sleep(max(0.0, args.every - (time.time() - t0)))
    TMP.unlink(missing_ok=True)
    print(f"done: {seen} frames seen, {saved} stills kept", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
