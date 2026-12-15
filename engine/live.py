"""Live card-pick advisor: read the screen, rank the hand, keep the evidence.

Read-only by construction. The only device command is `screencap`; nothing is
injected, patched, or written to the phone, and the game process is never
touched. So there is nothing for the game to detect.

The evidence chain for one pick is four records appended to
`kb/session/session.jsonl`:

  shot    the screenshot: file, UTC time, SHA-256, pixel geometry
  hand    the names read off that screenshot, resolved to KB rows
  rank    the score and the reason for each offer
  pick    which card was actually taken

That is what makes it checkable afterwards: the pixels are hashed, the names are
resolved against the generated KB, and the score is reproducible from
`kb/upgrades.json` alone.

Commands:
  python engine/live.py shot [label]        capture + validate + hash
  python engine/live.py rank "A" "B" "C"    resolve names, score, log the hand
  python engine/live.py pick "Name"         record what was taken
  python engine/live.py log                 print the session so far
  python engine/live.py show                print the KB row(s) for names, no scoring

A score of exactly 0 with `priced: false` means the advisor has no model term for
that card. It says so instead of inventing a number.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import catalog as C  # noqa: E402
import score as S  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SESSION = ROOT / "kb" / "session"
LOG = SESSION / "session.jsonl"
SERIAL = os.environ.get("ORACLE_SERIAL", "adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp")


def _find_adb() -> Path:
    """$ORACLE_ADB, then PATH, then the SDK default. The old fixed SDK path
    failed whenever adb came from PATH alone."""
    if os.environ.get("ORACLE_ADB"):
        return Path(os.environ["ORACLE_ADB"])
    found = shutil.which("adb")
    if found:
        return Path(found)
    return Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk" / "platform-tools" / "adb.exe"


ADB = _find_adb()

PNG_SIG = b"\x89PNG\r\n\x1a\n"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(record: dict) -> None:
    SESSION.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def grab(path: Path, record: bool = True) -> dict:
    """One screencap to an exact path. Validated by PNG signature + IHDR
    geometry, never by exit code: on this build a failed capture can still exit
    0. Silent; `capture()` adds the printout, `agentplay` adds its own ledger."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not ADB.exists():
        raise SystemExit(f"adb not found at {ADB}")
    # Capture to bytes through a pipe, not a shell redirect: PowerShell's `>`
    # re-encodes a PNG as text (measured on this phone), and Python writing the
    # raw bytes itself avoids the whole class of problem.
    with path.open("wb") as fh:
        subprocess.run([str(ADB), "-s", SERIAL, "exec-out", "screencap", "-p"],
                       stdout=fh, stderr=subprocess.PIPE, check=False)
    data = path.read_bytes()
    if not data.startswith(PNG_SIG) or len(data) < 33:
        raise SystemExit(f"capture is not a PNG ({len(data)} bytes) - screen may be secure")
    if data[12:16] != b"IHDR":
        raise SystemExit("PNG has no IHDR - capture corrupt")
    w, h = struct.unpack(">II", data[16:24])
    rec = {
        "type": "shot",
        "ts": now(),
        "file": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "width": w,
        "height": h,
    }
    if record:
        log(rec)
    return rec


def capture(label: str = "shot") -> dict:
    """One frame into kb/session, logged. Kept for the live loop."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    rec = grab(SESSION / f"{stamp}_{label}.png")
    print(f"shot  {rec['file']}")
    print(f"      {rec['width']}x{rec['height']}, {rec['bytes']:,} bytes")
    print(f"      sha256 {rec['sha256']}")
    return rec


def resolve(query: str, rows: list[dict]) -> dict | None:
    """Name first, then description text (the 13 cards with no localization key
    can still be identified by their on-screen wording)."""
    q = query.strip().lower()
    if not q:
        return None
    exact = [r for r in rows if (r.get("name") or "").lower() == q]
    if exact:
        return exact[0]
    part = [r for r in rows if q in (r.get("name") or "").lower()]
    if len(part) == 1:
        return part[0]
    if part:  # prefer the shortest name, then the lowest id
        return min(part, key=lambda r: (len(r["name"]), r["game_id"]))
    bytext = [r for r in rows if q in (r.get("text") or "").lower()]
    if len(bytext) == 1:
        return bytext[0]
    if bytext:
        return min(bytext, key=lambda r: (len(r.get("text") or ""), r["game_id"]))
    return None


def rank(queries: list[str]) -> list[dict]:
    rows = C.build_rows()
    b = S.Build()
    hand, missing = [], []
    for q in queries:
        r = resolve(q, rows)
        if r is None:
            missing.append(q)
            continue
        up = S.Upgrade(r["id"], r.get("name") or r["id"],
                       tuple(S.Op(o["stat"], o["mode"], float(o["value"])) for o in r["ops"]))
        hand.append({
            "query": q,
            "game_id": r["game_id"],
            "name": r.get("name") or r["name_key"] or r["id"],
            "weapon": r["_weapon"],
            "weight": r["weight"],
            "props": [C.prop_text(p) for p in r.get("props") or ()],
            "ops": r["ops"],
            "priced": bool(r["ops"]),
            "score": round(S.score(b, up), 6),
            "why": S.explain(b, up) if up.ops else "unpriced by the model - decide on the description",
        })
    if missing:
        print(f"not resolved: {missing}")
    if not hand:
        return hand
    hand.sort(key=lambda h: -h["score"])
    print(f"{'#':<3}{'card':<26}{'props':<34}{'score':>8}  priced  reason")
    for i, h in enumerate(hand, 1):
        props = ", ".join(h["props"])[:32] or "-"
        print(f"{i:<3}{h['name'][:24]:<26}{props:<34}{h['score']:>+8.3f}  "
              f"{'yes' if h['priced'] else 'no ':<6}  {h['why']}")
    priced = sum(1 for h in hand if h["priced"])
    log({"type": "hand", "ts": now(), "offers": hand, "priced": priced, "total": len(hand)})
    print(f"\n{priced}/{len(hand)} offers priced by the model"
          + ("" if priced else " - the advisor abstains on this hand"))
    return hand


def show(queries: list[str]) -> None:
    rows = C.build_rows()
    for q in queries:
        r = resolve(q, rows)
        if r is None:
            print(f"{q!r}: no card matches")
            continue
        print(f"#{r['game_id']}  {r.get('name') or r['name_key']}")
        print(f"  weapon {r['_weapon']}  weight {r['weight']}  unlock lvl {r.get('unlock_level')}")
        print(f"  text   {r.get('text')}")
        print(f"  props  {', '.join(C.prop_text(p) for p in r.get('props') or ()) or '-'}")
        print(f"  ops    {C.op_text(r['ops']) or 'unpriced'}")
        if (r.get("central_ban") or 0) > 0:
            print("  banned in GlobalDefense")


def pick(name: str) -> None:
    rows = C.build_rows()
    r = resolve(name, rows)
    rec = {"type": "pick", "ts": now(), "query": name,
           "game_id": r["game_id"] if r else None,
           "name": (r.get("name") if r else None), "resolved": bool(r)}
    log(rec)
    print(f"recorded pick: {rec['name'] or name} (card {rec['game_id']})")


def report() -> Path:
    """One self-contained page: every screenshot, what was read off it, the
    scores, and what was taken. This is the visible proof artefact."""
    if not LOG.exists():
        raise SystemExit("no session log yet")
    recs = [json.loads(line) for line in LOG.read_text(encoding="utf-8").splitlines()]
    shots = [r for r in recs if r["type"] == "shot"]
    hands = [r for r in recs if r["type"] == "hand"]
    picks = [r for r in recs if r["type"] == "pick"]

    out = [
        "<!doctype html><meta charset='utf-8'><title>Oracle session</title>",
        "<style>body{font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif;background:#14161a;"
        "color:#e6e6e6;margin:0;padding:20px}h1{font-size:18px}h2{font-size:14px;color:#9fb0c6;"
        "text-transform:uppercase;letter-spacing:.04em;margin:24px 0 8px}"
        "table{border-collapse:collapse}td,th{padding:4px 10px;border-bottom:1px solid #232a33;"
        "text-align:left}th{color:#9fb0c6;font-size:12px}.pos{color:#8ce99a}.neg{color:#ff8787}"
        ".zero{color:#6b7280}code{color:#9ad2ff}img{max-width:340px;border:1px solid #2c333d;"
        "border-radius:8px}</style>",
        "<h1>Rogue Defender — live advisor session</h1>",
        f"<p>{len(shots)} screenshots · {len(hands)} hands read · {len(picks)} picks recorded. "
        f"Scores come from <code>kb/upgrades.json</code> only; a card with no model op is "
        f"reported as unpriced rather than given a made-up number.</p>",
    ]
    for i, s in enumerate(shots):
        hands_after = [h for h in hands if h["ts"] >= s["ts"]]
        out.append(f"<h2>shot {i + 1} — {s['ts']}</h2>")
        out.append(f"<img src='{Path(s['file']).name}'>")
        out.append(f"<p><code>{s['file']}</code> · {s['width']}x{s['height']} · "
                   f"sha256 <code>{s['sha256'][:24]}…</code></p>")
        if hands_after:
            h = hands_after[0]
            out.append("<table><tr><th>#</th><th>card read</th><th>engine props</th>"
                       "<th>score</th><th>model ops</th></tr>")
            for j, o in enumerate(h["offers"], 1):
                cls = "pos" if o["score"] > 1e-9 else ("neg" if o["score"] < -1e-9 else "zero")
                ops = ", ".join(f"{x['stat']} x{x['value']:.2f}" if x["mode"] == "mul"
                                else f"{x['stat']} {x['value']:+.2f}" for x in o["ops"]) or "unpriced"
                out.append(f"<tr><td>{j}</td><td>{o['name']}</td>"
                           f"<td><code>{', '.join(o['props']) or '-'}</code></td>"
                           f"<td class='{cls}'>{o['score']:+.3f}</td><td><code>{ops}</code></td></tr>")
            out.append("</table>")
    if picks:
        out.append("<h2>what was taken</h2><table><tr><th>time</th><th>card</th></tr>")
        for p in picks:
            out.append(f"<tr><td>{p['ts']}</td><td>{p['name'] or p['query']}</td></tr>")
        out.append("</table>")
    path = SESSION / "report.html"
    path.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {path} ({path.stat().st_size:,} bytes)")
    return path


def dump_log() -> None:
    if not LOG.exists():
        print("no session log yet")
        return
    width = 0
    for line in LOG.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        t = rec["type"]
        if t == "shot":
            print(f"{rec['ts']}  shot  {rec['file']}  {rec['sha256'][:16]}...  {rec['width']}x{rec['height']}")
        elif t == "hand":
            print(f"{rec['ts']}  hand  {rec['priced']}/{rec['total']} priced")
            for h in rec["offers"]:
                print(f"            {h['score']:+.3f}  {h['name']}  ({', '.join(h['props']) or '-'})")
        elif t == "pick":
            print(f"{rec['ts']}  pick  {rec['name'] or rec['query']}")
    print(f"\nlog: {LOG}")


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "shot":
        capture(rest[0] if rest else "shot")
    elif cmd == "rank":
        if not rest:
            raise SystemExit('usage: live.py rank "Card A" "Card B" "Card C"')
        rank(rest)
    elif cmd == "show":
        show(rest)
    elif cmd == "pick":
        if not rest:
            raise SystemExit('usage: live.py pick "Card Name"')
        pick(" ".join(rest))
    elif cmd == "log":
        dump_log()
    elif cmd == "report":
        report()
    elif cmd == "panel":
        # one command for a decision screen: capture, look for orb art, then the
        # weighted prior.  Imports are local: art.py and pool.py import live.
        import art as A  # noqa: PLC0415
        import pool as P  # noqa: PLC0415
        rec = capture("panel")
        frame = str(ROOT / rec["file"])
        A.match(frame)
        if rest:
            print()
            P.main(rest)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
