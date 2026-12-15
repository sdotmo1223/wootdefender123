"""Build contact sheets from `engine/handrun.py` hands, so one look covers six hands.

Each cell is the card rows of one level-up panel, scaled to 620 px wide, with the
hand number burned into the corner. The sheets are a reading aid: they go to the
temp folder, not the repo.

  python recon/handsheet.py --dirs local-only/agent-play/panels/run1 --out D:/cache/tmp/sheets/run1
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

CELL_W = 620
CELL_H = 494
CROP = "crop=1080:860:0:640"


def crop(src: Path, dst: Path, label: str) -> None:
    """No drawn label: the cells fill the grid in hand order, so a sheet of six
    is hands 1-6 read left to right, top to bottom."""
    vf = f"{CROP},scale={CELL_W}:-1"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", vf, "-q:v", "3", str(dst)],
                   check=True)


def sheet(cells: list[Path], out: Path, cols: int) -> None:
    inputs: list[str] = []
    for c in cells:
        inputs += ["-i", str(c)]
    layout = [f"{(i % cols) * CELL_W}_{(i // cols) * CELL_H}" for i in range(len(cells))]
    filt = "".join(f"[{i}:v]" for i in range(len(cells))) + f"xstack=inputs={len(cells)}:layout=" + "|".join(layout)
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", filt,
                    "-frames:v", "1", "-q:v", "3", str(out)], check=True)
    print(f"{out}  {len(cells)} hand(s)")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dirs", nargs="+", required=True)
    ap.add_argument("--out", required=True, help="path prefix, .jpg is added")
    ap.add_argument("--per-sheet", type=int, default=6)
    args = ap.parse_args(argv)

    hands: list[Path] = []
    for d in args.dirs:
        hands += sorted(p for p in Path(d).glob("hand_*.png") if not p.stem.endswith("_lv"))
    if not hands:
        print("no hands found", file=sys.stderr)
        return 1
    tmp = Path(args.out).parent
    tmp.mkdir(parents=True, exist_ok=True)
    cells: list[Path] = []
    for h in hands:
        label = f"{h.parent.name[-4:]}-{h.stem[-3:]}"
        c = tmp / f"cell_{h.parent.name}_{h.stem}.jpg"
        crop(h, c, label)
        cells.append(c)
    n = 0
    for i in range(0, len(cells), args.per_sheet):
        group = cells[i:i + args.per_sheet]
        n += 1
        sheet(group, Path(f"{args.out}_{n}.jpg"), 2 if len(group) > 3 else 1)
    print(f"{len(hands)} hands -> {n} sheet(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
