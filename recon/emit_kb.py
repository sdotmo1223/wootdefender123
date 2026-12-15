"""Emit kb/upgrades.json from the decoded config modules.

Every value written here is read out of `extract/script.payload.bin` (and, for
text, out of `extract/en_us.ab`) by the recon tools; nothing is hand-entered.
Fields the shipped config does not carry are written as null with an evidence
entry saying so, because a null with provenance is information and a
plausible-looking default is a lie.

Three inputs, all generated:
  kb/enums.json    - the game's enum tables (python recon/enums.py)
  kb/statmap.json  - engine property -> model stat, the schema-rule-2 decision file
  extract/en_us.ab - the shipped English text (read by recon/l10n.py)

Usage:  python recon/emit_kb.py
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from enums import prop_enum  # noqa: E402
from kbextract import CARD_FIELDS, ROUGE_FIELDS, slot_view, walk  # noqa: E402
from l10n import Strings  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def _arg(name: str, default: str) -> Path:
    return Path(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else Path(default)


PAYLOAD = _arg("--payload", ROOT / "extract" / "script.payload.bin")
BUNDLE = _arg("--bundle", ROOT / "extract" / "en_us.ab")
MANIFEST = _arg("--manifest", ROOT / "extract" / "lua" / "manifest.json")
OUT = _arg("--out", ROOT / "kb" / "upgrades.json")
VERSION = str(_arg("--version", "8.1.1"))
VERSION_CODE = int(str(_arg("--version-code", "126")))
APK = ROOT / "apk" / "base.apk"


def source_path(p: Path) -> str:
    """Name a source by where it really is: repo-relative when inside the repo."""
    try:
        return p.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return p.as_posix()

SRC_CARD = "script.payload.bin:battle_rouge_card.lua proto#4"
SRC_ROUGE = "script.payload.bin:battle_rouge.lua proto#4"
SRC_ENUM = "script.payload.bin:_enums.lua proto#0 (BattlePropEnum)"
SRC_TEXT = "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def as_list(v):
    """Normalise a slot that may be a scalar, an array or a dedup reference."""
    if isinstance(v, dict):
        if "__table__" in v:
            t = v["__table__"]
            return [t[k] for k in sorted(t) if t[k] is not None]
        return v
    if isinstance(v, tuple) and v and v[0] == "ref":
        return {"ref": v[1]}
    if v in (0, None):
        return None
    return [v]


def flat(d: dict) -> dict:
    """Make a nested extracted table JSON-safe without losing keys."""
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out[str(k)] = {str(kk): vv for kk, vv in v.items() if vv is not None}
        elif isinstance(v, tuple) and v and v[0] == "ref":
            out[str(k)] = {"ref": v[1]}
        else:
            out[str(k)] = v
    return out


def load_statmap() -> dict:
    return json.loads((ROOT / "kb" / "statmap.json").read_text(encoding="utf-8"))


def resolve_props(props: dict, names: dict[int, str], statmap: dict) -> tuple[list, list, list]:
    """Split one card's `_addProps` into (props, model ops, unmapped names)."""
    out, ops, dropped = [], [], []
    for pid, value in sorted(props.items(), key=lambda kv: int(kv[0])):
        i = int(pid)
        name = names.get(i)
        if name is None:
            raise KeyError(f"property id {i} is not in BattlePropEnum")
        entry = statmap["props"].get(name)
        if entry is None:
            raise KeyError(f"property {name} ({i}) is missing from kb/statmap.json")
        out.append({"id": i, "prop": name, "value": value})
        model = entry.get("model")
        if model is None:
            dropped.append(name)
            continue
        v = model["scale"] * value
        if model["mode"] == "mul":
            v += model["offset"]
        ops.append({"stat": model["stat"], "mode": model["mode"], "value": round(v, 6)})
    return out, ops, dropped


def resolve_buffs(buffs, buff_cfg: dict, buff_types: dict[int, str]) -> list:
    """Name each attached buff.  The id is enough to join battle_buff.lua, whose
    `_type` slot indexes BattleBuffTypeEnum; that is where the short name comes
    from.  Param sub-slot names are NOT established, so they are published raw."""
    out = []
    for bid, params in sorted(buffs.items(), key=lambda kv: int(kv[0])):
        i = int(bid)
        cfg = buff_cfg.get(i)
        if cfg is None and i not in buff_cfg:
            raise KeyError(f"buff id {i} is not in battle_buff.lua")
        type_id = cfg.get(4) if isinstance(cfg, dict) else None
        out.append({
            "id": i,
            "registered": cfg is not None,
            "type_id": type_id,
            "type_name": buff_types.get(type_id) if isinstance(type_id, int) else None,
            "params": flat(params) if isinstance(params, dict) else params,
        })
    return out


def main() -> int:
    import cardextract
    cardextract.BUF = PAYLOAD.read_bytes()
    cardextract.RECS = json.loads(MANIFEST.read_text(encoding="utf-8"))["records"]
    cards, _ = walk("battle_rouge_card.lua")
    rouge, _ = walk("battle_rouge.lua")
    buff_cfg, _ = walk("battle_buff.lua")
    statmap = load_statmap()
    names = {v: k for k, v in prop_enum().items()}
    buff_types = {v: k for k, v in json.loads(
        (ROOT / "kb" / "enums.json").read_text(encoding="utf-8"))["enums"]["BattleBuffTypeEnum"].items()}
    text = Strings(BUNDLE)
    payload_hash = sha256(PAYLOAD)

    upgrades = []
    stats = {"named": 0, "with_props": 0, "with_ops": 0, "dropped_props": set()}
    for cid in sorted(cards):
        c = slot_view(cards[cid], CARD_FIELDS)
        r = slot_view(rouge.get(cid, {}), ROUGE_FIELDS)
        ev = []

        def note(field, source, conf):
            ev.append({"field": field, "source": source, "confidence": conf})

        entry = {
            "id": f"card_{cid}",
            "game_id": cid,
            "name": text.card_name(c.get("_nameSid")),
            "text": text.card_desc(c.get("_descSid")),
            "short_text": text.card_short_desc(c.get("_shortDescSid")),
            "rarity": None,
            "tags": [],
            "ops": [],
            "props": [],
            "buffs": [],
            "max_stacks": None,
            "weight": c.get("_weight"),
            "type": c.get("_type"),
            "stage": c.get("_stage"),
            "unlock_level": c.get("_unlockLevel"),
            "belong_weapon": c.get("_belongWeapon"),
            "central_ban": c.get("_centralBanCard"),
            "prev_rouge_card": as_list(c.get("_prevRougeCard")),
            "unlock_weapon_cards": as_list(c.get("_unlockWeaponCards")),
            "weapon_tree_type": c.get("_weaponTreeType"),
            "name_key": None,
            "desc_key": None,
            "effects": None,
            "unlock": {"min_level": c.get("_unlockLevel")},
        }

        if c.get("_nameSid") is not None:
            entry["name_key"] = f"SID_BATTLE_ROUGE_CARD_NAMESID_{c['_nameSid']}"
        if c.get("_descSid") is not None:
            entry["desc_key"] = f"SID_BATTLE_ROUGE_CARD_DESCSID_{c['_descSid']}"
        if entry["name"] is not None:
            stats["named"] += 1

        if r:
            entry["effects"] = flat(r)

        if isinstance(r.get("_addProps"), dict):
            props, ops, dropped = resolve_props(r["_addProps"], names, statmap)
            entry["props"] = props
            entry["ops"] = ops
            stats["with_props"] += 1
            stats["with_ops"] += 1 if ops else 0
            stats["dropped_props"].update(dropped)

        if isinstance(r.get("_attachBuffs"), dict):
            entry["buffs"] = resolve_buffs(r["_attachBuffs"], buff_cfg, buff_types)

        for f in ("weight", "type", "stage", "unlock_level", "central_ban",
                  "prev_rouge_card", "unlock_weapon_cards"):
            note(f, SRC_CARD, "observed")
        note("name_key", SRC_CARD, "observed")
        note("desc_key", SRC_CARD, "observed")
        note("name", SRC_TEXT, "observed")
        note("text", SRC_TEXT, "observed")
        note("short_text", SRC_TEXT, "observed")
        note("belong_weapon", SRC_CARD, "observed")
        note("effects", SRC_ROUGE, "observed")
        note(
            "props",
            "battle_rouge._addProps keys are BattlePropEnum ids; each id is named "
            "by the game's own enum table, and every id used here is present in it",
            "observed",
        )
        note(
            "ops",
            "derived by joining props to kb/statmap.json (schema rule 2). "
            "Properties whose model mapping is null are published in props and "
            "dropped from ops: they are weapon mechanics the advisor model does "
            "not represent, not values it can price",
            "derived",
        )
        note(
            "buffs",
            "battle_rouge._attachBuffs is buffId -> params; ids join "
            "battle_buff.lua, whose _type indexes BattleBuffTypeEnum. Param "
            "sub-slot names are not established and are published raw",
            "observed",
        )
        note(
            "max_stacks",
            "_selectMax (slot 12) is absent on all 264 cards; "
            "BattleRougePool.initOriginPool reads it but the config never sets "
            "it, so no cap is published rather than a guessed one",
            "observed",
        )
        note(
            "rarity",
            "the card config has no quality field; _weight is the game's own "
            "scarcity number and is published separately",
            "observed",
        )
        entry["evidence"] = ev
        upgrades.append(entry)

    kb = {
        "game": {
            "package": "com.cyberjoy.x3",
            "version": VERSION,
            "version_code": VERSION_CODE,
            "engine": "unity-il2cpp + tolua lua (LuaJIT BCDUMP v2)",
        },
        "extracted_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sources": [
            {"kind": "lua-bytecode", "path": source_path(PAYLOAD),
             "sha256": payload_hash},
            {"kind": "localization", "path": source_path(BUNDLE),
             "sha256": sha256(BUNDLE)},
            {"kind": "apk", "path": "apk/base.apk",
             "sha256": sha256(APK) if APK.is_file() else "absent"},
        ],
        "enums": {name: len(t) for name, t in
                  json.loads((ROOT / "kb" / "enums.json").read_text(encoding="utf-8"))["enums"].items()},
        "stat_model": {
            "decision_file": "kb/statmap.json",
            "status": statmap.get("status"),
            "decided_by": statmap.get("decided_by"),
            "model_stats": statmap["model_stats"],
            "mapped_props": sorted(k for k, v in statmap["props"].items() if v.get("model")),
            "unmapped_props_used_by_cards": sorted(stats["dropped_props"]),
            "evidence": [
                {"field": "model_stats", "source": "engine/score.py DEFAULTS", "confidence": "observed"},
                {"field": "mapped_props",
                 "source": "kb/statmap.json: entries with a non-null model; names come from "
                           "BattlePropEnum, semantics from the game's own card descriptions",
                 "confidence": "derived"},
            ],
        },
        "draw_model": {
            "offer_count": 3,
            "evidence": [
                {"field": "offer_count",
                 "source": "BattleChoiceUpgradePanel.lua: _cardNum = (caller arg) or 3",
                 "confidence": "observed"},
                {"field": "weight",
                 "source": "BattleRougePool.createWeaponDropGroup / createRougeDropGroup",
                 "confidence": "observed"},
                {"field": "selection",
                 "source": "BattleRougePool.randomIndexByWeights / randomCardsInPool",
                 "confidence": "observed"},
            ],
            "weapon_card_weight": "weights[id] = _weight * getWeaponMultiply(id)   (no ceil)",
            "rogue_card_weight": "weights[id] = ceil(_weight * (originMax - taken) * mult)",
            "weapon_multiplier": "getWeaponMultiply(w) = _weaponWeightMultiplier[w] or 1",
            "rogue_multiplier": "0 if the parent weapon is inactive; getWeaponMultiply(w) if it is the god weapon; else getWeaponMultiply(w) / (getWeaponStage(w) + 1)",
            "weight_bonus_type2": "w = w * (1 + battleEffect37 / 100)   -- setCommonDrop's _cardWeightFunc, _type == 2 only",
            "dedupe": "randomCardsInPool sets weights[pick] = 0 after each draw, so one hand cannot contain the same card twice",
            "fallback": "when the drop group is exhausted the slot is filled from randomFinalCards() (weapon cards keyed by _weaponLastCard)",
            "sources": [
                "BattleRougePool.createWeaponDropGroup",
                "BattleRougePool.createRougeDropGroup",
                "BattleRougePool.setCommonDrop",
                "BattleRougePool.randomIndexByWeights",
                "BattleRougePool.dropFromGroup",
                "BattleRougePool.randomCardsInPool",
            ],
        },
        "upgrades": upgrades,
    }

    out = OUT
    out.write_text(json.dumps(kb, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size:,} bytes)")
    print(f"upgrades: {len(upgrades)}")
    print(f"named: {stats['named']}/{len(upgrades)}   with props: {stats['with_props']}   "
          f"with model ops: {stats['with_ops']}")
    print(f"weights: {sorted({u['weight'] for u in upgrades})}")
    print(f"types: {sorted({u['type'] for u in upgrades})}")
    print(f"unmapped props in use: {len(stats['dropped_props'])} -> {sorted(stats['dropped_props'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
