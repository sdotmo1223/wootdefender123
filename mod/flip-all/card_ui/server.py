#!/usr/bin/env python3
"""Card filter UI server for the flip-all mod (standard library only).

Run (Git Bash):
    python mod/flip-all/card_ui/server.py
Then open http://127.0.0.1:8765/ (the browser opens by itself).

The page has two tabs.

Cards: toggle weapon types and single cards. Each change writes
mod/flip-all/cardfilter.cfg on this computer. Deploy pushes that file to the game's app
storage (cardfilter.cfg) and checks the size and sha256. The live V6.28+ patch reads the
file on the next draw or panel hook: no restart and no hot reload are needed.

Chips: review every chip (gem) type from kb/chips.json (made by recon/chipkb.py) and
pick one exact chip item (quality + slot) to add. Press Remove on any slot to put one
chip of that item in the order list. Send order pushes one chipfilter.cfg order to the
game's app storage: "del": [chip ids] to remove (in order) and "chip": id to add. The
live V6.30 patch reads it on the next game event or panel open, removes one chip of
each del id first (PlayerAsset:decreaseAssetNum -> changeGemNum(id, -1), one CHIP DEL
line per chip), then grants the picked chip (PlayerAsset:increaseAssetNum ->
PlayerRole:changeGemNum, one CHIP GRANT line), saves the game once, logs to
chipgrant.log and writes chip=0 back to the phone cfg (one save and one clear cover the
whole order). No chest, key or diamond is used, and the chest panel does not open. The
page clears its pick and remove list after a successful Send (a one-shot order). The
game look comes from the static files in this folder (game_theme.css,
game_card_art.css, game_chip_art.js, game_card_art.js, game_fx.js) and the real game
sprites in game_art/ (/game_art/<name>.png), served by this server from the loopback
address only.

API:
    GET  /api/state           card catalog, saved card selection, phone status
    POST /api/selection       {"trees":[...],"cards":[...]} -> save locally
    POST /api/deploy          save + push to phone + verify
    POST /api/load_phone      read cardfilter.cfg from the phone into the selection
    GET  /api/chips           chip catalog (kb/chips.json) + saved chip pick + chip phone status
    POST /api/chip_selection  {"chip": 3731001} -> save locally (0 = clear)
    POST /api/chip_deploy     {"chip": 3440025, "del": [3710012, 3740025]} (del optional) ->
                              save + push chipfilter.cfg to phone + verify (remove del chips, add chip)

cfg format (cardfilter.cfg, ASCII text):
    # comment
    trees=2,4,9,11,12,13    banned weapon tree ids (1..13, 99)
    cards=104,201           banned single card ids

chipfilter.cfg (ASCII text):
    # comment
    chip=3731001            chosen chip item id (0 = none)
    del=3710012,3740025     optional: chip item ids to remove once, in order (one chip each,
                            max 16), before chip is added
                            id = 3QSEEEE: 3000000 + quality*100000 + slot*10000 + effect
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
ROOT = MOD.parent.parent
KB_FILE = ROOT / "kb" / "upgrades.json"
CFG_FILE = MOD / "cardfilter.cfg"
CHIP_CFG_FILE = MOD / "chipfilter.cfg"
CHIPS_FILE = ROOT / "kb" / "chips.json"
INDEX_FILE = HERE / "index.html"
STATIC_FILES = {
    "/game_theme.css": ("game_theme.css", "text/css; charset=utf-8"),
    "/game_card_art.css": ("game_card_art.css", "text/css; charset=utf-8"),
    "/game_chip_art.js": ("game_chip_art.js", "text/javascript; charset=utf-8"),
    "/game_card_art.js": ("game_card_art.js", "text/javascript; charset=utf-8"),
    "/game_fx.js": ("game_fx.js", "text/javascript; charset=utf-8"),
    "/card_ui.ico": ("card_ui.ico", "image/x-icon"),
}
ART_DIR = HERE / "game_art"
ART_NAME = re.compile(r"^[A-Za-z0-9_]+\.png$")

FILES_DIR = "/storage/emulated/0/Android/data/com.cyberjoy.x3/files"
DEFAULT_TREES = [2, 4, 9, 11, 12, 13]
TREE_ORDER = list(range(1, 14)) + [99]
TREE_NAMES = {99: "Special"}
PAYLOAD_FILE = MOD / "patch_flipall_v5.lua"
MAX_BODY = 65536
LOCK = threading.Lock()
_CATALOG = None
_CHIP_CATALOG = None


# ---------------- catalog ----------------

def clean_name(card):
    name = card.get("name")
    gid = int(card["game_id"])
    if not name or str(name).startswith("SID_"):
        return "Card %d" % gid
    return str(name)


def load_catalog():
    data = json.loads(KB_FILE.read_text(encoding="utf-8"))
    by_tree = {}
    for c in data["upgrades"]:
        t = int(c["type"])
        gid = int(c["game_id"])
        by_tree.setdefault(t, []).append({
            "id": gid,
            "name": clean_name(c),
            "weight": c.get("weight") if c.get("weight") is not None else 1,
        })
    trees = []
    for t in TREE_ORDER:
        cards = sorted(by_tree.get(t, []), key=lambda c: c["id"])
        if not cards:
            continue
        if t in TREE_NAMES:
            name = TREE_NAMES[t]
        else:
            name = next((c["name"] for c in cards if c["id"] == t), "Type %d" % t)
        trees.append({"id": t, "name": name, "cards": cards})
    return trees


def get_catalog():
    global _CATALOG
    if _CATALOG is None:
        _CATALOG = load_catalog()
    return _CATALOG


def payload_info():
    data = PAYLOAD_FILE.read_bytes()
    return len(data), hashlib.sha256(data).hexdigest()


# ---------------- chip catalog ----------------

def load_chip_catalog():
    """Load kb/chips.json (made by recon/chipkb.py) and check its shape."""
    data = json.loads(CHIPS_FILE.read_text(encoding="utf-8"))
    weapons = data.get("weapons")
    if not isinstance(weapons, list) or not weapons:
        raise ValueError("chip catalog has no weapons: %s" % CHIPS_FILE)
    seen = set()
    chip_ids = set()
    for w in weapons:
        if not isinstance(w.get("effects"), list):
            raise ValueError("chip catalog weapon without effects: %r" % (w.get("id"),))
        for e in w["effects"]:
            eid = e.get("id")
            if isinstance(eid, bool) or not isinstance(eid, int) or eid in seen:
                raise ValueError("bad or duplicate chip effect id: %r" % (eid,))
            tiers = e.get("tiers")
            if not isinstance(tiers, list) or not tiers:
                raise ValueError("chip effect %r has no tiers" % (eid,))
            for t in tiers:
                chips = t.get("chips") if isinstance(t, dict) else None
                if not isinstance(chips, list) or not chips:
                    raise ValueError("chip effect %r has a tier without chips" % (eid,))
                for c in chips:
                    cid = c.get("id") if isinstance(c, dict) else None
                    if isinstance(cid, bool) or not isinstance(cid, int) or cid in chip_ids:
                        raise ValueError("bad or duplicate chip item id: %r" % (cid,))
                    chip_ids.add(cid)
            seen.add(eid)
    return data


def get_chip_catalog():
    global _CHIP_CATALOG
    if _CHIP_CATALOG is None:
        _CHIP_CATALOG = load_chip_catalog()
    return _CHIP_CATALOG


def chip_item_ids(chip_catalog):
    """Return the set of all chip item ids (checked when the catalog loads)."""
    return {c["id"] for w in chip_catalog["weapons"] for e in w["effects"]
            for t in e["tiers"] for c in t["chips"]}


def parse_chip_cfg(text):
    """Return (chip, dels) from chipfilter.cfg text, or None (no order / bad value).
    Same grammar as cgParseCfg in the payload: chip=<id> (0 = none; missing = 0 when
    del= is present), del=<id>[,<id>...] (repeatable, ids in order)."""
    chip, dels, saw = 0, [], False
    for raw in (text or "").splitlines():
        line = raw.replace("\r", "")
        if line.startswith("#"):
            continue
        m = re.match(r"^\s*([A-Za-z0-9_]+)\s*=\s*(.*?)\s*$", line)
        if not m:
            continue
        k, v = m.group(1), m.group(2)
        if k == "chip":
            saw = True
            n = lua_number(v.strip())
            if n is None or n < 0 or n != int(n):
                return None
            chip = int(n)
        elif k == "del":
            saw = True
            for tok in v.split(","):
                tok = tok.strip()
                if not tok:
                    continue
                n = lua_number(tok)
                if n is None or n < 1 or n != int(n):
                    return None
                dels.append(int(n))
    if not saw:
        return None
    return chip, dels


def parse_chip_cfg_text(text):
    """Return the chip item id from chipfilter.cfg text, or None if it is not valid."""
    parsed = parse_chip_cfg(text)
    return None if parsed is None else parsed[0]


def parse_chip_del_text(text):
    """Return the chip ids of the del= lines in chipfilter.cfg text ([] if none, None if bad)."""
    parsed = parse_chip_cfg(text)
    return None if parsed is None else parsed[1]


def normalize_chip_selection(raw, chip_catalog):
    if not isinstance(raw, dict):
        raise ValueError("selection must be an object")
    if "chip" not in raw:
        raise ValueError("selection needs a chip field (0 = none)")
    chip = raw.get("chip")
    if isinstance(chip, bool) or not isinstance(chip, int):
        raise ValueError("chip must be an integer chip item id (0 = none)")
    ids = chip_item_ids(chip_catalog)
    if chip != 0 and chip not in ids:
        raise ValueError("unknown chip item id: %s" % chip)
    return {"chip": chip}


def chip_cfg_text(chip, dels=()):
    """cfg text for the phone: optional one-shot del ids, then the chip (0 = none)."""
    text = ("# chipfilter.cfg - written by card_ui Chips tab (chip = exact chip item id, "
            "0 = none)\n")
    if dels:
        text += "# del = chip item ids to remove once, in order (one chip each), then chip is added\n"
    text += "# id = 3QSEEEE: 3000000 + quality*100000 + slot*10000 + effect id\n"
    if dels:
        text += "del=%s\n" % ",".join(str(d) for d in dels)
    text += "chip=%d\n" % chip
    return text


def parse_chip_dels(raw, chip_catalog):
    """Optional del list for /api/chip_deploy: chip ids to remove once, in order (one each).
    The 16 limit matches CG_MAX_OPS in the payload (a longer cfg is read as bad)."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError("del must be a list of chip item ids")
    if len(raw) > 16:
        raise ValueError("del holds too many chip ids (max 16)")
    ids = chip_item_ids(chip_catalog)
    out = []
    for x in raw:
        if isinstance(x, bool) or not isinstance(x, int):
            raise ValueError("del must hold integer chip item ids")
        if x not in ids:
            raise ValueError("unknown chip item id in del: %s" % x)
        out.append(x)
    return out


def write_chip_cfg(sel):
    text = chip_cfg_text(sel["chip"])
    tmp = CHIP_CFG_FILE.with_name(CHIP_CFG_FILE.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, CHIP_CFG_FILE)
    return text


def load_chip_selection(chip_catalog):
    default = {"chip": 0}
    if not CHIP_CFG_FILE.exists():
        return default
    try:
        chip = parse_chip_cfg_text(CHIP_CFG_FILE.read_text(encoding="utf-8"))
        if chip is None:
            return default
        return normalize_chip_selection({"chip": chip}, chip_catalog)
    except Exception:
        return default


def build_chip_state(chip_catalog, sel, phone=None):
    psize, psha = payload_info()
    out = {
        "ok": True,
        "weapons": chip_catalog["weapons"],
        "parts": chip_catalog.get("parts", {}),
        "selection": sel,
        "cfg_path": str(CHIP_CFG_FILE),
        "payload_size": psize,
        "payload_sha": psha,
    }
    if phone is not None:
        out["phone"] = phone
    return out


def chip_phone_status():
    """Phone state for the Chips tab: src.lua, phone chipfilter.cfg and chipgrant.log."""
    st = {
        "connected": False, "serial": None, "src_sha": None, "src_ok": False,
        "phone_chip": None, "phone_del": None, "last_log": None, "message": "",
    }
    adb = find_adb()
    if not adb:
        st["message"] = "adb not found on this computer"
        return st
    serial, msg = device_serial(adb)
    if not serial:
        st["message"] = msg
        return st
    st["connected"] = True
    st["serial"] = serial
    _, psha = payload_info()
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "sha256sum %s/src.lua 2>/dev/null" % FILES_DIR)
    parts = out.split()
    if parts and len(parts[0]) == 64:
        st["src_sha"] = parts[0]
        st["src_ok"] = parts[0] == psha
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "cat %s/chipfilter.cfg 2>/dev/null" % FILES_DIR)
    if rc == 0 and out.strip():
        try:
            st["phone_chip"] = parse_chip_cfg_text(out)
            st["phone_del"] = parse_chip_del_text(out)
        except Exception:
            st["phone_chip"], st["phone_del"] = None, None
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "tail -n 60 %s/chipgrant.log 2>/dev/null" % FILES_DIR)
    for line in reversed([l.strip() for l in out.splitlines() if l.strip()]):
        if (line.startswith("CHIP GRANT | ") or line.startswith("CHIP DEL | ")
                or line.startswith("CG READY | ")):
            st["last_log"] = line
            break
    st["message"] = "phone connected"
    return st


# ---------------- config file ----------------

def lua_number(tok):
    """Parse a token like Lua tonumber (decimal, exponent, hex, sign); None if not a number."""
    if re.fullmatch(r"[+-]?0[xX][0-9a-fA-F]+", tok):
        try:
            return int(tok, 0)
        except ValueError:
            return None
    if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", tok):
        return None
    try:
        return float(tok)
    except ValueError:
        return None


def parse_ids(value, is_tree, valid_trees):
    out = []
    for tok in re.split(r"[,;\s]+", value or ""):
        if not tok:
            continue
        n = lua_number(tok)
        if n is None or n < 1 or n != int(n):
            return None
        n = int(n)
        if is_tree and n not in valid_trees:
            return None
        out.append(n)
    return out


def parse_cfg_text(text, valid_trees):
    """Return (trees set, cards set) or None; same grammar as cfReadConfig in the payload."""
    trees_line = None
    cards_line = None
    for raw in (text or "").splitlines():
        line = raw.replace("\r", "")
        if line.startswith("#"):
            continue
        m = re.match(r"^\s*([A-Za-z0-9_]+)\s*=\s*(.*?)\s*$", line)
        if m:
            k, v = m.group(1), m.group(2)
            if k == "trees":
                trees_line = v
            elif k == "cards":
                cards_line = v
    if trees_line is None and cards_line is None:
        return None
    trees = parse_ids(trees_line, True, valid_trees)
    cards = parse_ids(cards_line, False, valid_trees)
    if trees is None or cards is None:
        return None
    return set(trees), set(cards)


def normalize_selection(raw, catalog):
    valid_trees = {t["id"] for t in catalog}
    card_tree = {c["id"]: t["id"] for t in catalog for c in t["cards"]}
    if not isinstance(raw, dict):
        raise ValueError("selection must be an object")

    def int_list(v, name):
        if not isinstance(v, list):
            raise ValueError("%s must be a list" % name)
        out = []
        for x in v:
            if isinstance(x, bool) or not isinstance(x, int):
                raise ValueError("%s must hold integer ids" % name)
            out.append(x)
        return out

    trees = sorted(set(int_list(raw.get("trees", []), "trees")))
    cards = sorted(set(int_list(raw.get("cards", []), "cards")))
    bad_t = [t for t in trees if t not in valid_trees]
    if bad_t:
        raise ValueError("unknown tree ids: %s" % bad_t)
    bad_c = [c for c in cards if c not in card_tree]
    if bad_c:
        raise ValueError("unknown card ids: %s" % bad_c)
    tset = set(trees)
    cards = [c for c in cards if card_tree[c] not in tset]
    return {"trees": trees, "cards": cards}


def write_cfg(sel):
    text = ("# cardfilter.cfg - written by card_ui (trees = banned weapon types, "
            "cards = banned card ids)\n")
    text += "trees=" + ",".join(str(x) for x in sel["trees"]) + "\n"
    text += "cards=" + ",".join(str(x) for x in sel["cards"]) + "\n"
    CFG_FILE.write_text(text, encoding="utf-8", newline="\n")
    return text


def load_saved_selection(catalog):
    default = {"trees": list(DEFAULT_TREES), "cards": []}
    if not CFG_FILE.exists():
        return default
    try:
        valid_trees = {t["id"] for t in catalog}
        parsed = parse_cfg_text(CFG_FILE.read_text(encoding="utf-8"), valid_trees)
        if parsed is None:
            return default
        return normalize_selection(
            {"trees": sorted(parsed[0]), "cards": sorted(parsed[1])}, catalog)
    except Exception:
        return default


def count_banned(catalog, sel):
    tset = set(sel["trees"])
    cset = set(sel["cards"])
    n = 0
    for t in catalog:
        for c in t["cards"]:
            if t["id"] in tset or c["id"] in cset:
                n += 1
    return n


def cfg_sig(sel):
    return ("trees=" + ",".join(str(x) for x in sel["trees"])
            + ";cards=" + ",".join(str(x) for x in sel["cards"]))


# ---------------- adb / phone ----------------

def find_adb():
    cands = [
        os.environ.get("ADB"),
        shutil.which("adb"),
        r"C:\Users\sdotm\AppData\Local\Android\Sdk\platform-tools\adb.exe",
    ]
    for c in cands:
        if c and Path(c).exists():
            return str(c)
    return None


def adb_run(adb, *args, timeout=20):
    try:
        p = subprocess.run(
            [adb, *args], capture_output=True, text=True, timeout=timeout,
            encoding="utf-8", errors="replace")
        return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()
    except Exception as e:
        return 1, "", str(e)


def device_serial(adb):
    rc, out, err = adb_run(adb, "devices")
    if rc != 0:
        return None, err or out or "adb devices failed"
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            return parts[0], ""
    return None, "no adb device (connect the phone / start adb)"


def phone_status():
    st = {
        "adb": False, "connected": False, "serial": None, "src": None,
        "src_sha": None, "src_ok": False, "patch_size": None, "patch_sha": None,
        "cfg": None, "cfg_sel": None, "cfg_matches": False, "last_log": None,
        "message": "",
    }
    adb = find_adb()
    if not adb:
        st["message"] = "adb not found on this computer"
        return st
    st["adb"] = True
    serial, msg = device_serial(adb)
    if not serial:
        st["message"] = msg
        return st
    st["connected"] = True
    st["serial"] = serial
    rc, out, _ = adb_run(
        adb, "-s", serial, "shell",
        "wc -c %s/src.lua 2>/dev/null; sha256sum %s/src.lua 2>/dev/null" % (FILES_DIR, FILES_DIR))
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].endswith("/src.lua"):
            if len(parts[0]) == 64:
                st["src_sha"] = parts[0]
            elif parts[0].isdigit():
                st["src"] = int(parts[0])
    psize, psha = payload_info()
    st["patch_size"] = psize
    st["patch_sha"] = psha
    st["src_ok"] = bool(st["src"] == psize and st["src_sha"] == psha)
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "cat %s/cardfilter.cfg 2>/dev/null" % FILES_DIR)
    if rc == 0 and out.strip():
        st["cfg"] = out.strip()
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "tail -n 80 %s/cardfilter.log 2>/dev/null" % FILES_DIR)
    for line in reversed([l.strip() for l in out.splitlines() if l.strip()]):
        if line.startswith("CF CFG |") or line.startswith("CF READY |") or line.startswith("CF ROLL |"):
            st["last_log"] = line
            break
    st["message"] = "phone connected"
    return st


def build_state(catalog, sel):
    phone = phone_status()
    valid_trees = {t["id"] for t in catalog}
    if phone.get("cfg"):
        parsed = parse_cfg_text(phone["cfg"], valid_trees)
        if parsed is not None:
            try:
                phone["cfg_sel"] = normalize_selection(
                    {"trees": sorted(parsed[0]), "cards": sorted(parsed[1])}, catalog)
            except ValueError:
                phone["cfg_sel"] = None
    phone["cfg_matches"] = bool(
        phone["cfg_sel"] is not None and cfg_sig(phone["cfg_sel"]) == cfg_sig(sel))
    phone.pop("cfg", None)
    return {
        "ok": True,
        "trees": catalog,
        "selection": sel,
        "defaults": {"trees": list(DEFAULT_TREES), "cards": []},
        "total_cards": sum(len(t["cards"]) for t in catalog),
        "banned_cards": count_banned(catalog, sel),
        "cfg_path": str(CFG_FILE),
        "phone": phone,
    }


def deploy_to_phone(sel, catalog):
    adb = find_adb()
    if not adb:
        return {"ok": False, "error": "adb not found on this computer"}
    serial, msg = device_serial(adb)
    if not serial:
        return {"ok": False, "error": msg}
    psize, psha = payload_info()
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "sha256sum %s/src.lua 2>/dev/null" % FILES_DIR)
    remote_sha = out.split()[0] if out.split() else ""
    if remote_sha != psha:
        return {"ok": False, "error":
                ("phone src.lua is not the V6.28 patch (sha %s…, need %s…). Run "
                 "hot_reload.sh or deploy_v68.sh first, then deploy again.")
                % ((remote_sha or "missing")[:12], psha[:12])}
    write_cfg(sel)
    local_bytes = CFG_FILE.stat().st_size
    local_sha = hashlib.sha256(CFG_FILE.read_bytes()).hexdigest()
    rc, out, err = adb_run(adb, "-s", serial, "push", str(CFG_FILE),
                           FILES_DIR + "/cardfilter.cfg", timeout=30)
    if rc != 0:
        return {"ok": False, "error": "adb push failed: " + (err or out)}
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "wc -c %s/cardfilter.cfg" % FILES_DIR)
    remote_bytes = out.split()[0] if out else ""
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "sha256sum %s/cardfilter.cfg" % FILES_DIR)
    remote_sha = out.split()[0] if out else ""
    if remote_bytes != str(local_bytes) or remote_sha != local_sha:
        return {"ok": False, "error": "push check failed (size %s/%d, sha %s/%s)" % (
            remote_bytes, local_bytes, remote_sha[:12], local_sha[:12])}
    st = build_state(catalog, sel)
    res = {
        "ok": True,
        "message": ("Deployed cardfilter.cfg to the phone (%d bytes): %d of %d cards "
                    "banned. No restart needed; the game reads it on the next draw or panel."
                    % (local_bytes, st["banned_cards"], st["total_cards"])),
    }
    res.update(st)
    return res


def deploy_chip_to_phone(sel, chip_catalog, dels=()):
    """Push a chip order to the phone; the V6.30 patch removes the del chips, then adds
    the chip pick once in the bag (one save, one cfg clear)."""
    dels = list(dels or [])
    chip = (sel or {}).get("chip") or 0
    if not chip and not dels:
        return {"ok": False, "error": "no chip picked (pick one chip item first)"}
    adb = find_adb()
    if not adb:
        return {"ok": False, "error": "adb not found on this computer"}
    serial, msg = device_serial(adb)
    if not serial:
        return {"ok": False, "error": msg}
    _, psha = payload_info()
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "sha256sum %s/src.lua 2>/dev/null" % FILES_DIR)
    remote_sha = out.split()[0] if out.split() else ""
    if remote_sha != psha:
        return {"ok": False, "error":
                ("phone src.lua is not the V6.30 patch (sha %s…, need %s…). Run "
                 "hot_reload.sh first, then send again.")
                % ((remote_sha or "missing")[:12], psha[:12])}
    if chip:
        write_chip_cfg(sel)  # the saved pick is the chip that goes to the bag
    order = chip_cfg_text(chip, dels)
    order_bytes = order.encode("utf-8")
    local_bytes = len(order_bytes)
    local_sha = hashlib.sha256(order_bytes).hexdigest()
    tmp = CHIP_CFG_FILE.with_name(CHIP_CFG_FILE.name + ".push.tmp")
    try:
        tmp.write_bytes(order_bytes)
        rc, out, err = adb_run(adb, "-s", serial, "push", str(tmp),
                               FILES_DIR + "/chipfilter.cfg", timeout=30)
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass
    if rc != 0:
        return {"ok": False, "error": "adb push failed: " + (err or out)}
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "wc -c %s/chipfilter.cfg" % FILES_DIR)
    remote_bytes = out.split()[0] if out else ""
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "sha256sum %s/chipfilter.cfg" % FILES_DIR)
    remote_sha = out.split()[0] if out else ""
    if remote_bytes != str(local_bytes) or remote_sha != local_sha:
        return {"ok": False, "error": "push check failed (size %s/%d, sha %s/%s)" % (
            remote_bytes, local_bytes, remote_sha[:12], local_sha[:12])}
    # One-shot order: the phone has the order now, so the local saved pick is cleared
    # too (a page reload or a second Send cannot repeat the add).
    if chip:
        sel = {"chip": 0}
        write_chip_cfg(sel)
    st = build_chip_state(chip_catalog, sel, chip_phone_status())
    parts = []
    if dels:
        parts.append("remove " + ", ".join("#%d" % d for d in dels))
    if chip:
        parts.append("add chip #%d" % chip)
    res = {
        "ok": True,
        "message": ("Sent chip order to the phone (%d bytes): %s. The V6.30 patch does it "
                    "through the game's own bag calls on the next game event or panel open, "
                    "saves the game once, and clears the phone cfg to chip=0. Check "
                    "chipgrant.log for the CHIP DEL / CHIP GRANT lines."
                    % (local_bytes, " then ".join(parts))),
    }
    res.update(st)
    return res


def load_from_phone(catalog):
    adb = find_adb()
    if not adb:
        raise ValueError("adb not found on this computer")
    serial, msg = device_serial(adb)
    if not serial:
        raise ValueError(msg)
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "cat %s/cardfilter.cfg 2>/dev/null" % FILES_DIR)
    valid_trees = {t["id"] for t in catalog}
    parsed = parse_cfg_text(out, valid_trees)
    if parsed is None:
        raise ValueError("no valid cardfilter.cfg on the phone (the patch may be on its default set)")
    sel = normalize_selection(
        {"trees": sorted(parsed[0]), "cards": sorted(parsed[1])}, catalog)
    write_cfg(sel)
    st = build_state(catalog, sel)
    st["message"] = "Loaded cardfilter.cfg from the phone."
    return st


# ---------------- HTTP ----------------

class Handler(BaseHTTPRequestHandler):
    server_version = "CardUI/1.0"

    def log_message(self, fmt, *args):
        sys.stderr.write("[card_ui] " + (fmt % args) + "\n")

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(data)
        except BrokenPipeError:
            pass

    def _json(self, code, obj):
        self._send(code, json.dumps(obj))

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._send(200, INDEX_FILE.read_bytes(), "text/html; charset=utf-8")
        elif path in STATIC_FILES:
            name, ctype = STATIC_FILES[path]
            f = HERE / name
            if not f.is_file():
                self._json(404, {"ok": False, "error": "not found"})
            else:
                self._send(200, f.read_bytes(), ctype)
        elif path.startswith("/game_art/"):
            name = path[len("/game_art/"):]
            f = ART_DIR / name
            if not ART_NAME.match(name) or not f.is_file():
                self._json(404, {"ok": False, "error": "not found"})
            else:
                self._send(200, f.read_bytes(), "image/png")
        elif path == "/api/state":
            with LOCK:
                catalog = get_catalog()
                sel = load_saved_selection(catalog)
                self._json(200, build_state(catalog, sel))
        elif path == "/api/chips":
            try:
                with LOCK:
                    chip_catalog = get_chip_catalog()
                    sel = load_chip_selection(chip_catalog)
                    self._json(200, build_chip_state(chip_catalog, sel, chip_phone_status()))
            except Exception as e:
                self._json(500, {"ok": False, "error": "server error: %s" % e})
        else:
            self._json(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype != "application/json":
            self._json(403, {"ok": False, "error": "Content-Type must be application/json"})
            return
        origin = self.headers.get("Origin")
        if origin is not None:
            oh = urlparse(origin).hostname
            if oh not in ("127.0.0.1", "localhost", "::1"):
                self._json(403, {"ok": False, "error": "cross-origin request refused"})
                return
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        if n > MAX_BODY:
            self.close_connection = True
            self._json(413, {"ok": False, "error": "request body too large"})
            return
        raw = self.rfile.read(n) if n > 0 else b"{}"
        try:
            body = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            self._json(400, {"ok": False, "error": "bad JSON"})
            return
        try:
            if path in ("/api/selection", "/api/deploy"):
                with LOCK:
                    catalog = get_catalog()
                    sel = normalize_selection(body, catalog)
                    if path == "/api/selection":
                        write_cfg(sel)
                        self._json(200, {
                            "ok": True,
                            "selection": sel,
                            "saved": cfg_sig(sel),
                            "banned_cards": count_banned(catalog, sel),
                            "total_cards": sum(len(t["cards"]) for t in catalog),
                        })
                    else:
                        res = deploy_to_phone(sel, catalog)
                        self._json(200 if res.get("ok") else 502, res)
            elif path == "/api/load_phone":
                with LOCK:
                    self._json(200, load_from_phone(get_catalog()))
            elif path == "/api/chip_selection":
                with LOCK:
                    chip_catalog = get_chip_catalog()
                    sel = normalize_chip_selection(body, chip_catalog)
                    write_chip_cfg(sel)
                    self._json(200, {
                        "ok": True,
                        "selection": sel,
                        "saved": "chip=%d" % sel["chip"],
                        "cfg_path": str(CHIP_CFG_FILE),
                    })
            elif path == "/api/chip_deploy":
                with LOCK:
                    chip_catalog = get_chip_catalog()
                    sel = normalize_chip_selection(body, chip_catalog)
                    dels = parse_chip_dels(body.get("del"), chip_catalog)
                    if sel["chip"] == 0 and not dels:
                        raise ValueError("no chip picked (pick one chip item first)")
                    res = deploy_chip_to_phone(sel, chip_catalog, dels)
                    self._json(200 if res.get("ok") else 502, res)
            else:
                self._json(404, {"ok": False, "error": "not found"})
        except ValueError as e:
            self._json(400, {"ok": False, "error": str(e)})
        except Exception as e:
            self._json(500, {"ok": False, "error": "server error: %s" % e})


def main():
    ap = argparse.ArgumentParser(description="Card filter UI for the flip-all mod")
    ap.add_argument("--port", type=int, default=int(os.environ.get("CARD_UI_PORT", "8765")))
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    # pythonw (the desktop shortcut runs the server hidden with pythonw) has no console:
    # sys.stdout and sys.stderr are None there, so give them a sink to write to.
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
    if args.host not in ("127.0.0.1", "localhost", "::1"):
        print("card_ui: --host must be a loopback address (127.0.0.1, localhost or ::1)",
              file=sys.stderr)
        return 2
    if not KB_FILE.exists():
        print("card_ui: missing catalog: %s" % KB_FILE, file=sys.stderr)
        return 1
    if not CHIPS_FILE.exists():
        print("card_ui: missing chip catalog: %s (run: python recon/chipkb.py --emit)" % CHIPS_FILE,
              file=sys.stderr)
        return 1
    get_catalog()
    get_chip_catalog()
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    url = "http://%s:%d/" % (args.host, args.port)
    print("card_ui: serving %s (Ctrl+C to stop)" % url)
    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\ncard_ui: stopped")
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
