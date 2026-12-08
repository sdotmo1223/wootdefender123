"""Orb art matcher: identify a revealed Elite Loot card before you Confirm.

The situation this exists for, measured from the footage: the five loot orbs all
render an identical placeholder glyph, and the *only* thing a tap reveals is the
card's art — no name is ever printed on that screen. So the only pre-Confirm
signal is the icon, and this tool is the icon lookup.

How it works, and why it is shaped this way:
  * find bright round blobs on a downscaled frame (pure Python, no numpy here),
  * crop each blob from the full-resolution frame and reduce it to a
    24x24 grayscale + 6x6 RGB signature,
  * compare against the labelled library in kb/cardart/art/sigs.json.

It refuses to guess when it cannot know:
  * fewer than 3 templates in the library -> every match is reported as
    UNRELIABLE, because a 1-template library "matches" everything,
  * best-vs-second gap below --margin -> reported as AMBIGUOUS,
  * no template within --max-dist -> reported as UNKNOWN.

Commands
  python engine/art.py scan FRAME                  list orbs + their signatures
  python engine/art.py add FRAME "Card Name"       label the strongest orb
  python engine/art.py add FRAME "Card Name" --x 190 --y 700
  python engine/art.py match FRAME                 identify every orb on screen
  python engine/art.py library                     what is known so far

Every answer is an evidence record: the frame SHA-256, the orb position, the
distance, and the margin. Nothing here touches the phone.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import catalog as C  # noqa: E402
import live as L  # noqa: E402

ART = L.SESSION.parent / "cardart" / "art"
SIGS = ART / "sigs.json"
CROP = 168      # full-res square around an orb centre
GRID = 24       # grayscale grid inside the crop
CGRID = 6       # colour grid inside the crop
DOWN_W, DOWN_H = 135, 290   # 1/8 of 1080x2316


def _ff(path: Path, vf: str, pix: str, expect: int) -> bytes:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-vf", vf,
                        "-f", "rawvideo", "-pix_fmt", pix, "pipe:1"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if r.returncode != 0 or len(r.stdout) != expect:
        raise RuntimeError(f"ffmpeg {vf} -> {len(r.stdout)} bytes, expected {expect}: "
                           f"{r.stderr[:160]!r}")
    return r.stdout


def scan_orbs(path: Path) -> list[tuple[int, int, int]]:
    """Bright round blobs -> full-resolution (x, y, size). Flood fill on a 1/8
    downscale; no numpy on this machine, so this is plain Python over 39K cells."""
    rgb = _ff(path, f"scale={DOWN_W}:{DOWN_H}", "rgb24", DOWN_W * DOWN_H * 3)
    lum = [0.299 * rgb[i] + 0.587 * rgb[i + 1] + 0.114 * rgb[i + 2]
           for i in range(0, len(rgb), 3)]
    seen = [False] * (DOWN_W * DOWN_H)
    blobs = []
    for start in range(DOWN_W * DOWN_H):
        if seen[start] or lum[start] < 120:
            continue
        stack = [start]
        seen[start] = True
        cells = []
        while stack:
            i = stack.pop()
            cells.append(i)
            x, y = i % DOWN_W, i // DOWN_W
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < DOWN_W and 0 <= ny < DOWN_H:
                    j = ny * DOWN_W + nx
                    if not seen[j] and lum[j] >= 120:
                        seen[j] = True
                        stack.append(j)
        if len(cells) < 40:          # too small to be an orb ring
            continue
        xs = [i % DOWN_W for i in cells]
        ys = [i // DOWN_W for i in cells]
        bw = max(xs) - min(xs) + 1
        bh = max(ys) - min(ys) + 1
        if not (0.72 <= bw / bh <= 1.38):
            continue                 # bullets and UI slivers are elongated, orbs are round
        if len(cells) / (bw * bh) < 0.30:
            continue                 # hollow ring, not a sparLK or a straight beam
        cx = int(sum(xs) / len(xs)) * (1080 // DOWN_W)
        cy = int(sum(ys) / len(ys)) * (2316 // DOWN_H)
        if cx > 1000 and 900 < cy < 1050:
            continue                 # the fixed record/assist button on the right edge,
                                     # present in every frame (measured constant)
        blobs.append((cx, cy, len(cells)))
    blobs.sort(key=lambda b: -b[2])
    return blobs


def signature(path: Path, cx: int, cy: int) -> list[int]:
    x = max(0, min(1080 - CROP, cx - CROP // 2))
    y = max(0, min(2316 - CROP, cy - CROP // 2))
    gray = _ff(path, f"crop={CROP}:{CROP}:{x}:{y},scale={GRID}:{GRID}", "gray", GRID * GRID)
    col = _ff(path, f"crop={CROP}:{CROP}:{x}:{y},scale={CGRID}:{CGRID}", "rgb24", CGRID * CGRID * 3)
    return list(gray) + list(col)


def save_crop(path: Path, cx: int, cy: int, dest: Path) -> None:
    x = max(0, min(1080 - CROP, cx - CROP // 2))
    y = max(0, min(2316 - CROP, cy - CROP // 2))
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path),
                    "-vf", f"crop={CROP}:{CROP}:{x}:{y},scale=96:96",
                    "-frames:v", "1", str(dest)], check=False)


def dist(a: list[int], b: list[int]) -> float:
    # gray dominates, colour disambiguates cards that differ only in hue
    g = sum(abs(x - y) for x, y in zip(a[:GRID * GRID], b[:GRID * GRID])) / (GRID * GRID)
    c = sum(abs(x - y) for x, y in zip(a[GRID * GRID:], b[GRID * GRID:])) / (len(a) - GRID * GRID)
    return round(g + c * 0.5, 3)


def load_lib() -> dict:
    if not SIGS.exists():
        return {}
    return json.loads(SIGS.read_text(encoding="utf-8"))


def save_lib(lib: dict) -> None:
    ART.mkdir(parents=True, exist_ok=True)
    SIGS.write_text(json.dumps(lib, indent=1), encoding="utf-8")


def add(frame: str, name: str, cx: int | None, cy: int | None) -> int:
    path = Path(frame)
    rows = C.build_rows()
    row = L.resolve(name, rows)
    if row is None:
        print(f"no card matches {name!r} - refusing to store an unlabelled template")
        return 2
    if cx is None or cy is None:
        blobs = scan_orbs(path)
        if not blobs:
            print("no bright orb found; pass --x/--y")
            return 2
        cx, cy, _ = blobs[0]
        print(f"using strongest orb at ({cx},{cy})")
    sig = signature(path, cx, cy)
    lib = load_lib()
    key = str(row["game_id"])
    slug = "".join(ch if ch.isalnum() else "_" for ch in (row.get("name") or key))[:40]
    crop = ART / f"{key}_{slug}.png"
    save_crop(path, cx, cy, crop)
    lib[key] = {
        "game_id": row["game_id"], "name": row.get("name"), "crop": str(crop.relative_to(L.ROOT)),
        "sig": sig, "source": path.name,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "xy": [cx, cy],
    }
    save_lib(lib)
    L.log({"type": "art-add", "ts": L.now(), "game_id": row["game_id"],
           "name": row.get("name"), "frame": path.name, "xy": [cx, cy]})
    print(f"stored template for #{row['game_id']} {row.get('name')} -> {crop.name}")
    print(f"library now holds {len(lib)} template(s)")
    return 0


def match(frame: str) -> int:
    path = Path(frame)
    lib = load_lib()
    blobs = scan_orbs(path)
    if not blobs:
        print("no orbs detected")
        return 1
    print(f"orbs detected: {len(blobs)} | library: {len(lib)} template(s)")
    reliable = len(lib) >= 3
    if not reliable:
        print(f"  LIBRARY TOO SMALL to identify (need >=3, have {len(lib)}) - "
              f"every distance below is a comparison, not an identification")
    print(f"{'orb':<4}{'x':>6}{'y':>6}  {'best':<26}{'dist':>7}{'margin':>8}  verdict")
    for n, (cx, cy, size) in enumerate(blobs[:8], 1):
        sig = signature(path, cx, cy)
        scored = sorted(((dist(sig, t["sig"]), t) for t in lib.values()), key=lambda t: t[0])
        if not scored:
            print(f"{n:<4}{cx:>6}{cy:>6}  {'-':<26}{0:>7}{0:>8}  UNKNOWN (no templates)")
            continue
        best_d, best = scored[0]
        margin = (scored[1][0] - best_d) if len(scored) > 1 else 999.0
        if best_d > 26:
            verdict = "UNKNOWN (nothing close)"
        elif not reliable:
            verdict = "comparison only"
        elif margin < 6:
            verdict = "AMBIGUOUS (two templates tie)"
        else:
            verdict = "MATCH"
        print(f"{n:<4}{cx:>6}{cy:>6}  {str(best['name'])[:24]:<26}"
              f"{best_d:>7.1f}{margin:>8.1f}  {verdict}")
    L.log({"type": "art-match", "ts": L.now(), "frame": path.name,
           "orbs": len(blobs), "templates": len(lib)})
    return 0


def library() -> int:
    lib = load_lib()
    if not lib:
        print(f"art library is empty ({SIGS})")
        print("label one with: python engine/art.py add FRAME \"Card Name\"")
        return 0
    print(f"{len(lib)} template(s) in {SIGS}")
    for key, t in sorted(lib.items(), key=lambda kv: int(kv[0])):
        print(f"  #{key:<6}{str(t['name'])[:28]:<30}{t['crop']}")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["scan", "add", "match", "library"])
    ap.add_argument("frame", nargs="?")
    ap.add_argument("name", nargs="?")
    ap.add_argument("--x", type=int)
    ap.add_argument("--y", type=int)
    a = ap.parse_args(argv)
    if a.cmd == "library":
        return library()
    if not a.frame:
        raise SystemExit("need a frame path")
    if a.cmd == "scan":
        blobs = scan_orbs(Path(a.frame))
        print(f"{len(blobs)} orb(s)")
        for n, (x, y, size) in enumerate(blobs, 1):
            print(f"  {n}: ({x},{y}) blob {size} cells")
        return 0
    if a.cmd == "match":
        return match(a.frame)
    if a.cmd == "add":
        if not a.name:
            raise SystemExit('usage: art.py add FRAME "Card Name"')
        return add(a.frame, a.name, a.x, a.y)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
