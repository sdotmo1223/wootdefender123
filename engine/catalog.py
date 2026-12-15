"""Card catalog + hand advisor. Reads the generated KB, writes a readable page.

Two jobs, one file, no device contact:
  python engine/catalog.py                 -> kb/cards.html + a terminal summary
  python engine/catalog.py NAME [NAME...]  -> rank a hand you read off the screen

The page is a plain local HTML file: no network, no script from anywhere else,
one inline filter box. It never touches the phone or the game process, so there
is nothing for the game to detect.

Every effect shown is the one the KB holds: the game's own description text, the
engine's property names and raw values, and the model ops the advisor can price.
A card with no model ops shows "unpriced" — that is the truth, not a gap.
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import kb as KB  # noqa: E402
import score as S  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "kb" / "cards.html"
ENUMS = json.loads((ROOT / "kb" / "enums.json").read_text(encoding="utf-8"))["enums"]

WEAPON = {v: k for k, v in ENUMS["WeaponEnum"].items()}


def prop_text(p: dict) -> str:
    v = p["value"]
    sign = "+" if isinstance(v, (int, float)) and v >= 0 else ""
    return f"{p['prop']} {sign}{v}"


def op_text(ops: list[dict]) -> str:
    out = []
    for o in ops:
        if o["mode"] == "mul":
            out.append(f"{o['stat']} x{o['value']:.2f}")
        else:
            out.append(f"{o['stat']} {o['value']:+.2f}")
    return ", ".join(out)


def groups(rows: list[dict]) -> dict[int, list[dict]]:
    """Weapon group per card. card _type is the WeaponEnum id; the weapon's own
    display name is the name of the card whose id equals that type."""
    by_id = {r["game_id"]: r for r in rows}
    out: dict[int, list[dict]] = {}
    for r in rows:
        out.setdefault(r["type"] or 0, []).append(r)
    return out


def weapon_label(type_id: int | None, rows: list[dict]) -> str:
    if not type_id:
        return "—"
    enum = WEAPON.get(type_id)
    display = next((r["name"] for r in rows if r["game_id"] == type_id and r.get("name")), None)
    if display and enum:
        return f"{display} ({enum})"
    if display:
        return display
    if enum:
        return enum
    return f"type {type_id}"


def build_rows() -> list[dict]:
    rows = KB.rows()
    b = S.Build()
    for r in rows:
        r["_score"] = S.score(b, S.Upgrade(
            id=r["id"],
            name=r.get("name") or r["id"],
            ops=tuple(S.Op(o["stat"], o["mode"], float(o["value"])) for o in r.get("ops") or ()),
        ))
        r["_weapon"] = weapon_label(r.get("type"), rows)
        # the raw enum key, so callers can join on data instead of parsing the label
        r["_weapon_key"] = WEAPON.get(r.get("type")) or r["_weapon"]
    return rows


CSS = """
:root{color-scheme:dark}
body{margin:0;font:14px/1.45 -apple-system,Segoe UI,Roboto,sans-serif;background:#14161a;color:#e6e6e6}
header{position:sticky;top:0;background:#1b1f25;padding:12px 16px;border-bottom:1px solid #2c333d;z-index:2}
h1{font-size:16px;margin:0 0 8px}
input{width:min(520px,100%);padding:8px 10px;border-radius:6px;border:1px solid #39414d;background:#0f1114;color:#fff}
small{color:#8b95a3}
table{border-collapse:collapse;width:100%}
th,td{padding:6px 10px;border-bottom:1px solid #232a33;vertical-align:top;text-align:left}
th{background:#1b1f25;position:sticky;top:70px;font-size:12px;letter-spacing:.03em;color:#9fb0c6;text-transform:uppercase}
tr:hover{background:#191d23}
td.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.name{font-weight:600;white-space:nowrap}
.props{font-family:ui-monospace,Consolas,monospace;font-size:12px;color:#9ad2ff}
.ops{font-family:ui-monospace,Consolas,monospace;font-size:12px;color:#8ce99a}
.desc{max-width:640px;color:#c8cfd8}
.w{color:#8b95a3}
.pos{color:#8ce99a}.neg{color:#ff8787}.zero{color:#6b7280}
.ban{color:#ffc078;font-size:11px;margin-left:6px}
"""

JS = """
const q=document.getElementById('q'), rows=[...document.querySelectorAll('tbody tr')];
q.addEventListener('input',()=>{const v=q.value.toLowerCase();
 rows.forEach(r=>{r.style.display = r.dataset.s.includes(v) ? '' : 'none'});});
"""


def write_html(rows: list[dict]) -> Path:
    priced = [r for r in rows if r["ops"]]
    parts = [
        "<!doctype html><meta charset='utf-8'><title>Rogue Defender — card catalog</title>",
        f"<style>{CSS}</style>",
        "<header><h1>Rogue Defender 8.1.1 — card catalog</h1>",
        f"<input id='q' placeholder='filter: name, weapon, effect…' autofocus> "
        f"<small>{len(rows)} cards · {len(priced)} priced by the advisor model · "
        f"score is marginal value at the default build</small></header>",
        "<table><thead><tr><th>Card</th><th>Weapon</th><th class='num'>Weight</th>"
        "<th class='num'>Lvl</th><th>Description</th><th>Engine properties</th>"
        "<th>Model ops</th><th class='num'>Score</th></tr></thead><tbody>",
    ]
    for r in sorted(rows, key=lambda x: (-(x["_score"] or 0), x["_weapon"], x["game_id"])):
        name = html.escape(r.get("name") or r.get("name_key") or r["id"])
        desc = html.escape(r.get("text") or "")
        props = ", ".join(prop_text(p) for p in r.get("props") or ()) or "<span class='w'>—</span>"
        ops = ", ".join(op_text(r["ops"]).split(", ")) if r["ops"] else "<span class='w'>unpriced</span>"
        sc = r["_score"]
        klass = "pos" if sc > 1e-9 else ("neg" if sc < -1e-9 else "zero")
        ban = "<span class='ban'>banned in GlobalDefense</span>" if (r.get("central_ban") or 0) > 0 else ""
        search = " ".join([name, r["_weapon"], desc, props]).lower()
        parts.append(
            f"<tr data-s=\"{html.escape(search, quote=True)}\">"
            f"<td class='name'>{name}<span class='w'> #{r['game_id']}</span>{ban}</td>"
            f"<td>{html.escape(r['_weapon'])}</td>"
            f"<td class='num'>{r['weight']}</td>"
            f"<td class='num'>{r.get('unlock_level') or ''}</td>"
            f"<td class='desc'>{desc}</td>"
            f"<td class='props'>{props}</td>"
            f"<td class='ops'>{ops}</td>"
            f"<td class='num {klass}'>{sc:+.3f}</td></tr>"
        )
    parts.append(f"</tbody></table><script>{JS}</script>")
    OUT.write_text("\n".join(parts), encoding="utf-8")
    return OUT


def rank_hand(queries: list[str], rows: list[dict]) -> None:
    b = S.Build()
    picked, missing = [], []
    for q in queries:
        needle = q.lower()
        hits = [r for r in rows if needle in (r.get("name") or "").lower()]
        if not hits:
            missing.append(q)
            continue
        best = min(hits, key=lambda r: (len(r["name"]), r["game_id"]))
        picked.append(best)
    if missing:
        print(f"not found: {missing}")
    if not picked:
        return
    print(f"{'rank':<5}{'card':<26}{'props':<38}{'score':>8}   verdict")
    scored = []
    for r in picked:
        up = S.Upgrade(r["id"], r.get("name") or r["id"],
                       tuple(S.Op(o["stat"], o["mode"], float(o["value"])) for o in r["ops"]))
        scored.append((r, up, S.score(b, up)))
    scored.sort(key=lambda t: -t[2])
    for i, (r, up, sc) in enumerate(scored, 1):
        props = ", ".join(prop_text(p) for p in r.get("props") or ()) or "—"
        verdict = S.explain(b, up) if up.ops else "unpriced by the model — decide on the description"
        print(f"{i:<5}{(r.get('name') or r['id'])[:24]:<26}{props[:36]:<38}{sc:>+8.3f}   {verdict}")


def main(argv: list[str]) -> int:
    rows = build_rows()
    if argv:
        rank_hand(argv, rows)
        return 0
    out = write_html(rows)
    priced = [r for r in rows if r["ops"]]
    print(f"wrote {out} ({out.stat().st_size:,} bytes)")
    print(f"cards: {len(rows)}  priced: {len(priced)}  unpriced: {len(rows) - len(priced)}")
    top = sorted(priced, key=lambda r: -r["_score"])[:8]
    print("\nbest at the default build:")
    for r in top:
        print(f"  {r['_score']:+.3f}  {(r.get('name') or r['id'])[:26]:<28}{op_text(r['ops'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
