"""Prediction ledger: prove what the advisor said BEFORE the confirm, then score it.

The test protocol this exists for: reveal a card, get its name recorded as a
prediction, then confirm it, then record the truth. Because the prediction is
written first and both frames are hashed, a hit cannot be retconned into one.

One line per event in kb/session/ledger.jsonl:

  predict  frame + sha256 + the card the advisor claims it is + the basis
  confirm  frame + sha256 + the card that was actually granted
  status   pairs them in order and reports hits, misses, unresolved

  python engine/verify.py predict - "Laser Boost" --basis "art match d=7.2"
  python engine/verify.py confirm - "Laser Boost"
  python engine/verify.py status
  python engine/verify.py report          -> kb/session/ledger.html

"-" means "use the newest screenshot in kb/session". Nothing here touches the
phone: capture is a separate step (live.py shot / live.py panel / collect.py).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import catalog as C  # noqa: E402
import live as L  # noqa: E402

LEDGER = L.SESSION / "ledger.jsonl"


def newest_frame() -> Path:
    shots = sorted(L.SESSION.glob("*.png"), key=lambda p: p.stat().st_mtime)
    if not shots:
        raise SystemExit("no screenshots in kb/session yet - run live.py shot first")
    return shots[-1]


def pick_frame(arg: str) -> Path:
    p = newest_frame() if arg == "-" else Path(arg)
    if not p.exists():
        raise SystemExit(f"no such frame: {p}")
    return p


def append(rec: dict) -> None:
    L.SESSION.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def records() -> list[dict]:
    if not LEDGER.exists():
        return []
    return [json.loads(x) for x in LEDGER.read_text(encoding="utf-8").splitlines() if x.strip()]


def resolve_or_die(name: str) -> dict:
    row = L.resolve(name, C.build_rows())
    if row is None:
        raise SystemExit(f"no card matches {name!r} - refusing to record an unmatched claim")
    return row


def predict(frame: str, name: str, basis: str) -> int:
    p = pick_frame(frame)
    data = p.read_bytes()
    row = resolve_or_die(name)
    rec = {
        "type": "predict", "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "frame": str(p.relative_to(L.ROOT)), "sha256": hashlib.sha256(data).hexdigest(),
        "claimed": row.get("name") or row["name_key"], "game_id": row["game_id"],
        "basis": basis, "priced": bool(row["ops"]),
        "props": [C.prop_text(x) for x in row.get("props") or ()],
    }
    append(rec)
    print(f"PREDICTION recorded: {rec['claimed']} (#{rec['game_id']})")
    print(f"  basis     {basis}")
    print(f"  props     {', '.join(rec['props']) or '-'}   priced: {'yes' if rec['priced'] else 'no'}")
    print(f"  frame     {rec['frame']}  sha {rec['sha256'][:16]}...")
    print("  next: the tap that commits it, then  verify.py truth - \"<card granted>\"")
    print("  (this game has no confirm step: one tap takes the card, so on an orb")
    print("   grid the claim is necessarily made from the post-tap frame)")
    return 0


def confirm(frame: str, name: str) -> int:
    p = pick_frame(frame)
    data = p.read_bytes()
    row = resolve_or_die(name)
    prev = [r for r in records() if r["type"] == "predict"]
    pend = [r for r in records() if r["type"] == "confirm"]
    open_prediction = prev[len(pend)] if len(prev) > len(pend) else None
    hit = bool(open_prediction and open_prediction["game_id"] == row["game_id"])
    rec = {
        "type": "confirm", "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "frame": str(p.relative_to(L.ROOT)), "sha256": hashlib.sha256(data).hexdigest(),
        "truth": row.get("name") or row["name_key"], "game_id": row["game_id"],
        "hit": hit,
    }
    append(rec)
    if open_prediction is None:
        print(f"CONFIRMED {rec['truth']} (#{rec['game_id']}) - no open prediction to score")
    else:
        print(f"{'HIT ' if hit else 'MISS'}  predicted {open_prediction['claimed']} "
              f"(#{open_prediction['game_id']}) / actual {rec['truth']} (#{rec['game_id']})")
    return 0


def status() -> int:
    recs = records()
    preds = [r for r in recs if r["type"] == "predict"]
    cons = [r for r in recs if r["type"] == "confirm"]
    if not preds:
        print("ledger empty - record a prediction first")
        return 0
    print(f"{'#':<3}{'predicted':<26}{'actual':<26}{'result':<8}basis")
    for i, p in enumerate(preds):
        c = cons[i] if i < len(cons) else None
        actual = c["truth"] if c else "(not confirmed yet)"
        result = ("HIT" if c and c["hit"] else "MISS" if c else "-")
        print(f"{i + 1:<3}{p['claimed'][:24]:<26}{actual[:24]:<26}{result:<8}{p['basis'][:34]}")
    hits = sum(1 for c in cons if c["hit"])
    print(f"\n{len(preds)} prediction(s), {len(cons)} confirmed, "
          f"{hits} hit / {len(cons) - hits} miss"
          + (f" = {hits / len(cons):.0%}" if cons else ""))
    if len(preds) > len(cons):
        print(f"{len(preds) - len(cons)} open prediction(s) awaiting confirm")
    return 0


def report() -> int:
    recs = records()
    preds = [r for r in recs if r["type"] == "predict"]
    cons = [r for r in recs if r["type"] == "confirm"]
    rows = []
    for i, p in enumerate(preds):
        c = cons[i] if i < len(cons) else None
        rows.append((p, c))
    out = [
        "<!doctype html><meta charset='utf-8'><title>Oracle ledger</title>",
        "<style>body{font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif;background:#14161a;"
        "color:#e6e6e6;margin:0;padding:20px}h1{font-size:18px}"
        ".row{display:flex;gap:16px;align-items:flex-start;border-bottom:1px solid #232a33;"
        "padding:14px 0}img{width:210px;border:1px solid #2c333d;border-radius:8px}"
        ".hit{color:#8ce99a}.miss{color:#ff8787}.w{color:#8b95a3;font-size:12px}"
        "code{color:#9ad2ff}table{border-collapse:collapse}td{padding:2px 10px 2px 0}</style>",
        f"<h1>Prediction ledger — {len(cons)} confirmed / {len(preds)} predicted</h1>",
    ]
    for n, (p, c) in enumerate(rows, 1):
        verdict = ("<span class='hit'>HIT</span>" if c and c["hit"]
                   else "<span class='miss'>MISS</span>" if c else "<span class='w'>open</span>")
        out.append("<div class='row'>")
        out.append(f"<img src='{Path(p['frame']).name}'>")
        out.append("<div><table>")
        out.append(f"<tr><td>#{n}</td><td>{verdict}</td></tr>")
        out.append(f"<tr><td>predicted</td><td><b>{p['claimed']}</b> "
                   f"<span class='w'>#{p['game_id']}</span></td></tr>")
        out.append(f"<tr><td>basis</td><td>{p['basis']}</td></tr>")
        out.append(f"<tr><td>props</td><td><code>{', '.join(p['props']) or '-'}</code></td></tr>")
        out.append(f"<tr><td>actual</td><td><b>{c['truth'] if c else '—'}</b> "
                   f"<span class='w'>{('#%d' % c['game_id']) if c else ''}</span></td></tr>")
        out.append(f"<tr><td>pre-frame</td><td><code>{p['sha256'][:20]}…</code></td></tr>")
        if c:
            out.append(f"<tr><td>post-frame</td><td><code>{c['sha256'][:20]}…</code></td></tr>")
        out.append("</table></div></div>")
    path = L.SESSION / "ledger.html"
    path.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {path} ({path.stat().st_size:,} bytes)")
    return 0


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "status":
        return status()
    if cmd == "report":
        return report()
    if cmd in ("predict", "confirm"):
        ap = argparse.ArgumentParser()
        ap.add_argument("frame")
        ap.add_argument("name")
        ap.add_argument("--basis", default="human read off the screen")
        a = ap.parse_args(rest)
        return predict(a.frame, a.name, a.basis) if cmd == "predict" else confirm(a.frame, a.name)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
