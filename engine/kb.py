"""Load kb/upgrades.json and turn rows into model objects.

Two deliberate behaviours:

* `ops` comes from the KB, and the KB only carries the properties that
  `kb/statmap.json` maps onto one of the model's eleven stats. Properties the
  model cannot represent (cooldown, duration, proc chance, element damage, the
  per-weapon escape hatches) are published on the row as `props` and
  deliberately left out of `ops`, so a card whose effect is not priceable scores
  exactly 0 instead of a made-up number.
* `max_stacks` is None. The config never sets `_selectMax`, so the advisor must
  treat the cap as *unknown*, not as unlimited.

The point of this module is that the KB stays the single input: a game patch
breaks extraction, not the model.
"""
from __future__ import annotations

import json
from pathlib import Path

from score import Op, Upgrade

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "kb" / "upgrades.json"
ENUMS_PATH = Path(__file__).resolve().parent.parent / "kb" / "enums.json"

VALID_CONFIDENCE = ("observed", "derived", "inferred")

_CACHE: dict[str, set[str]] = {}


def score_defaults() -> set[str]:
    if "stats" not in _CACHE:
        _CACHE["stats"] = set(__import__("score").DEFAULTS)
    return _CACHE["stats"]


def prop_names() -> set[str]:
    """The game's own property vocabulary, from the generated enum table."""
    if "props" not in _CACHE:
        enums = json.loads(ENUMS_PATH.read_text(encoding="utf-8"))
        _CACHE["props"] = set(enums["enums"]["BattlePropEnum"])
    return _CACHE["props"]


def load(path: Path | str | None = None) -> dict:
    p = Path(path) if path is not None else DEFAULT_PATH
    return json.loads(p.read_text(encoding="utf-8"))


def rows(path: Path | str | None = None) -> list[dict]:
    return load(path)["upgrades"]


def upgrades(path: Path | str | None = None) -> list[Upgrade]:
    out = []
    for r in rows(path):
        ops = tuple(Op(o["stat"], o["mode"], float(o["value"])) for o in r.get("ops") or ())
        tags = []
        if r.get("type") is not None:
            tags.append(f"type:{r['type']}")
        tags.extend(p["prop"] for p in r.get("props") or ())
        out.append(
            Upgrade(
                id=r["id"],
                name=r.get("name") or r.get("name_key") or r["id"],
                ops=ops,
                rarity=r.get("rarity") or "",
                tags=tuple(tags),
                weight=float(r["weight"]) if r.get("weight") is not None else 1.0,
                central_ban=int(r.get("central_ban") or 0),
            )
        )
    return out


def evidence_fields(row: dict) -> set[str]:
    return {e["field"] for e in row.get("evidence", [])}


def validate(path: Path | str | None = None) -> list[str]:
    """Return a list of schema violations; empty means the KB is well formed."""
    problems: list[str] = []
    kb = load(path)
    for key in ("game", "extracted_at", "sources", "upgrades"):
        if key not in kb:
            problems.append(f"missing top-level key {key!r}")
    if not kb.get("sources"):
        problems.append("no sources")
    for r in kb.get("upgrades", []):
        rid = r.get("id", "?")
        if not r.get("evidence"):
            problems.append(f"{rid}: no evidence")
            continue
        for e in r["evidence"]:
            if e.get("confidence") not in VALID_CONFIDENCE:
                problems.append(f"{rid}: bad confidence {e.get('confidence')!r}")
        covered = evidence_fields(r)
        for field in ("weight", "type", "stage", "unlock_level", "central_ban",
                      "name_key", "desc_key", "ops", "props", "max_stacks"):
            if field not in covered:
                problems.append(f"{rid}: field {field!r} has no evidence")
        if not isinstance(r.get("ops"), list):
            problems.append(f"{rid}: ops must be a list")
        for op in r.get("ops") or ():
            if op.get("stat") not in score_defaults():
                problems.append(f"{rid}: op stat {op.get('stat')!r} is not a model stat")
            if op.get("mode") not in ("add", "mul"):
                problems.append(f"{rid}: op mode {op.get('mode')!r} is not add/mul")
        for p in r.get("props") or ():
            if p.get("prop") not in prop_names():
                problems.append(f"{rid}: property {p.get('prop')!r} is not in BattlePropEnum")
        w = r.get("weight")
        if w is not None and not (isinstance(w, int) and w >= 1):
            problems.append(f"{rid}: weight must be a positive int, got {w!r}")
    return problems


__all__ = ["DEFAULT_PATH", "VALID_CONFIDENCE", "load", "rows", "upgrades",
           "evidence_fields", "validate", "prop_names", "score_defaults"]
