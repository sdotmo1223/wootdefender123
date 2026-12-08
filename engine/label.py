"""Attach confirmed card identities to captured frames — the corpus index.

The collector saves stills; this records *what is in them* after a human confirms
it. Each record ties an image (by path and SHA-256) to the card rows the advisor
resolved, so a later claim like "card 501 was offered here" always points at a
specific, hashed frame instead of at memory.

  python engine/label.py STILL "Name A" "Name B" "Name C"
  python engine/label.py --list
  python engine/label.py --coverage

Coverage is the honest progress bar for "can we tell every round": how many of the
264 cards have ever been seen and labelled at least once.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import catalog as C  # noqa: E402
import live as L  # noqa: E402

CORPUS = L.SESSION.parent / "cardart"
FRAMES = CORPUS / "frames"
INDEX = CORPUS / "index.jsonl"
UNLABELLED = CORPUS / "unlabelled.jsonl"


def index_records() -> list[dict]:
    if not INDEX.exists():
        return []
    return [json.loads(x) for x in INDEX.read_text(encoding="utf-8").splitlines() if x.strip()]


def label(frame: str, names: list[str], note: str = "") -> int:
    src = Path(frame)
    if not src.is_absolute():
        for base in (Path.cwd(), L.ROOT, L.SESSION, L.SESSION / "stills"):
            if (base / frame).exists():
                src = base / frame
                break
    if not src.exists():
        print(f"no such frame: {frame}")
        return 2
    data = src.read_bytes()
    if not data.startswith(L.PNG_SIG):
        print("not a PNG")
        return 2
    sha = hashlib.sha256(data).hexdigest()

    rows = C.build_rows()
    resolved, unknown = [], []
    for n in names:
        r = L.resolve(n, rows)
        if r is None:
            unknown.append(n)
        else:
            resolved.append({
                "query": n, "game_id": r["game_id"],
                "name": r.get("name") or r["name_key"], "priced": bool(r["ops"]),
                "props": [C.prop_text(p) for p in r.get("props") or ()],
            })
    if unknown:
        print(f"could not resolve: {unknown}  (recorded as unknown, not guessed)")

    FRAMES.mkdir(parents=True, exist_ok=True)
    dest = FRAMES / f"{sha[:12]}_{src.name}"
    if not dest.exists():
        shutil.copyfile(src, dest)
    rec = {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "frame": str(dest.relative_to(L.ROOT)),
        "sha256": sha,
        "source": str(src),
        "note": note,
        "cards": resolved,
        "unresolved": unknown,
    }
    CORPUS.mkdir(parents=True, exist_ok=True)
    with INDEX.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"labelled {len(resolved)} card(s) on {dest.name}")
    for c in resolved:
        print(f"  #{c['game_id']:<5}{c['name']:<26}{', '.join(c['props']) or '-'}")
    return 0


def list_records() -> None:
    recs = index_records()
    if not recs:
        print("corpus is empty")
        return
    for r in recs:
        names = ", ".join(c["name"] or f"#{c['game_id']}" for c in r["cards"])
        print(f"{r['ts']}  {Path(r['frame']).name}  {names or '(nothing)'}")
    print(f"\n{len(recs)} labelled frame(s) in {INDEX}")


def coverage() -> None:
    rows = C.build_rows()
    seen = {c["game_id"] for r in index_records() for c in r["cards"]}
    total = len(rows)
    print(f"cards ever seen+labelled: {len(seen)}/{total}")
    by_weapon: dict[str, list[int]] = {}
    for r in rows:
        by_weapon.setdefault(r["_weapon"], []).append(r["game_id"])
    for w, ids in sorted(by_weapon.items(), key=lambda kv: -len(kv[1])):
        got = sum(1 for i in ids if i in seen)
        print(f"  {w:<34}{got:>3}/{len(ids):<3}")
    missing = [r for r in rows if r["game_id"] not in seen]
    print(f"\nnot yet seen: {len(missing)}")
    print("  " + ", ".join((r.get("name") or r["id"]) for r in missing[:14])
          + (" ..." if len(missing) > 14 else ""))


def page() -> Path:
    """Contact sheet of everything collected so far: each frame, what was read
    off it, and the card rows it resolved to."""
    recs = index_records()
    out = [
        "<!doctype html><meta charset='utf-8'><title>Card corpus</title>",
        "<style>body{font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif;background:#14161a;"
        "color:#e6e6e6;margin:0;padding:20px}h1{font-size:18px;margin:0 0 6px}"
        ".f{display:flex;gap:14px;flex-wrap:wrap;margin:18px 0;padding-bottom:14px;"
        "border-bottom:1px solid #232a33}.f img{width:240px;border:1px solid #2c333d;border-radius:8px}"
        "table{border-collapse:collapse}td,th{padding:3px 10px;border-bottom:1px solid #232a33;"
        "text-align:left;font-size:13px}th{color:#9fb0c6}code{color:#9ad2ff}"
        ".w{color:#8b95a3;font-size:12px}</style>",
        f"<h1>Card corpus — {len(recs)} labelled frame(s)</h1>",
        "<p class='w'>Every frame is stored under kb/cardart/frames and indexed by SHA-256, "
        "so any claim about a card points at a specific image.</p>",
    ]
    for r in recs:
        out.append("<div class='f'>")
        out.append(f"<img src='{Path(r['frame']).name}'>")
        out.append("<div><table><tr><th>card</th><th>engine props</th><th>priced</th></tr>")
        for c in r["cards"]:
            out.append(f"<tr><td>{c['name']}<span class='w'> #{c['game_id']}</span></td>"
                       f"<td><code>{', '.join(c['props']) or '-'}</code></td>"
                       f"<td>{'yes' if c['priced'] else 'no'}</td></tr>")
        for u in r.get("unresolved") or ():
            out.append(f"<tr><td>{u}<span class='w'> (unresolved)</span></td><td>-</td><td>-</td></tr>")
        out.append("</table>")
        if r.get("note"):
            out.append(f"<p class='w'>{r['note']}</p>")
        out.append(f"<p class='w'>{r['ts']} · <code>{r['sha256'][:20]}…</code></p></div></div>")
    CORPUS.mkdir(parents=True, exist_ok=True)
    path = CORPUS / "index.html"
    path.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {path} ({path.stat().st_size:,} bytes)")
    return path


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "--list":
        list_records()
        return 0
    if argv[0] == "--coverage":
        coverage()
        return 0
    if argv[0] == "--page":
        page()
        return 0
    note = ""
    if "--note" in argv:
        i = argv.index("--note")
        note = argv[i + 1] if i + 1 < len(argv) else ""
        argv = argv[:i] + argv[i + 2:]
    if len(argv) < 2 and not note:
        print("give at least one card name, or --note \"what this frame shows\"")
        return 2
    return label(argv[0], argv[1:], note)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
