"""Summarise what the collector caught: cluster panel frames into distinct screens.

The sampler saves a frame per panel *episode*, but an animated panel can dip below
the delta threshold more than once, so the same screen can be saved several times.
Each saved frame also stores its 64x36 fingerprint (`.fp`), so de-duplication is a
distance computation, not a guess.

  python engine/panels.py             cluster every panel_*.png in kb/session/stills
  python engine/panels.py --sheet      also write a contact sheet of representatives
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import live as L  # noqa: E402

STILLS = L.SESSION / "stills"
SAME = 6.0          # mean abs delta under which two frames are the same screen


def dist(a: bytes, b: bytes) -> float:
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--same", type=float, default=SAME)
    a = ap.parse_args(argv)

    frames = sorted(STILLS.glob("panel_*.png"))
    if not frames:
        print(f"no panel frames in {STILLS}")
        return 1

    reps: list[tuple[Path, bytes, list[Path]]] = []
    for f in frames:
        fp_file = f.with_suffix(".fp")
        if not fp_file.exists():
            continue
        fp = fp_file.read_bytes()
        for i, (rep, rfp, members) in enumerate(reps):
            if dist(fp, rfp) < a.same:
                members.append(f)
                break
        else:
            reps.append((f, fp, [f]))

    print(f"{len(frames)} panel frame(s) -> {len(reps)} distinct screen(s) "
          f"(same-screen threshold {a.same})")
    for n, (rep, _, members) in enumerate(reps, 1):
        print(f"  {n:2d}  {rep.name}   saved {len(members)}x"
              f"{'  (first ' + members[0].name + ')' if len(members) > 1 else ''}")

    if a.sheet:
        lst = STILLS.parent / "_sheet.txt"
        lines = []
        for rep, _, _ in reps:
            lines.append(f"file '{rep.as_posix()}'")
            lines.append("duration 1")
        lst.write_text("\n".join(lines), encoding="utf-8")
        cols = 6
        rows = (len(reps) + cols - 1) // cols
        out = STILLS.parent / "panels.png"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                        "-i", str(lst), "-vf", f"scale=380:-1,tile={cols}x{rows}",
                        "-frames:v", "1", str(out)], check=False)
        print(f"\nwrote {out} ({out.stat().st_size:,} bytes)  {cols}x{rows} grid, "
              f"row-major in the order listed above")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
