#!/usr/bin/env python3
"""Card filter UI server for the flip-all mod (standard library only).

Run (Git Bash):
    python mod/flip-all/card_ui/server.py
Then open http://127.0.0.1:8765/ (the browser opens by itself).

Phone on the same Wi-Fi (LAN mode):
    python mod/flip-all/card_ui/server.py --lan
The server binds 0.0.0.0 and prints http://<lan-ip>:8765/?key=<key>. Other devices
need that 128-bit pairing key (cookie set by the link, or the X-Card-Key header) and
a private-network client address; the key is kept in card_ui/lan_key.txt (not in git).
Requests from this computer (loopback) need no key.

The page has five tabs.

Cards: toggle weapon types and single cards. Each change writes
mod/flip-all/cardfilter.cfg on this computer. Deploy pushes that file to the game's app
storage (cardfilter.cfg) and checks the size and sha256. The live V6.28+ patch reads the
file on the next draw or panel hook: no restart and no hot reload are needed.

Chips: review every chip (gem) type from kb/chips.json (made by recon/chipkb.py) and
pick one exact chip item (quality + slot) to add. Press Remove on any slot to put one
chip of that item in the order list. Send order pushes one chipfilter.cfg order to the
game's app storage: "del": [chip ids] to remove (in order) and "chip": id to add. The
live patch (V6.30+) reads it on the next game event or panel open, removes one chip of
each del id first (PlayerAsset:decreaseAssetNum -> changeGemNum(id, -1), one CHIP DEL
line per chip), then grants the picked chip (PlayerAsset:increaseAssetNum ->
PlayerRole:changeGemNum, one CHIP GRANT line), saves the game once, logs to
chipgrant.log and writes chip=0 back to the phone cfg (one save and one clear cover the
whole order). No chest, key or diamond is used, and the chest panel does not open. The
page clears its pick and remove list after a successful Send (a one-shot order). The
game look comes from the static files in this folder (game_theme.css,
game_card_art.css, game_chip_art.js, game_card_art.js, game_fx.js) and the real game
sprites in game_art/ (/game_art/<name>.png), served by this server (loopback only unless
--lan is used).

Resources: review every currency and resource item from kb/resources.json (made by
recon/reskb.py: 65 items in 5 groups, with the real game icons game_art/res_<id>.png)
and type a quantity next to each item to add. The page builds the order from the
quantities (max 32 items, no duplicate item). Send order pushes resgrant.cfg to the
game's app storage: add=<id>:<qty>[,<id>:<qty>...]. The live V6.32 patch reads it on
the next game event or panel open, checks every id against the live D._itemConfig
(currency items, plus 11001 Turret Amplifier) and checks that the new balance stays
below the item's game limit (_checkVal: Gold 500,000; Diamond 50,000; Stamina 5,000;
Chest Key 998; shapers 5; items without a limit stop at 9,999,999), then adds each
item through the game's own call (PlayerAsset:increaseAssetNum(id, qty,
LogWay.claim_mail)), checks the count with getAssetNum, saves the game once, logs one
RES ADD line per item to resgrant.log and writes add= back to the phone cfg. If one
item fails the checks, no item is added. Items with no game limit also use the
Resources tab. The page clears its quantities after a successful Send.

Role & Shields: read-only lists from kb/skills.json (made by recon/skillkb.py): every
Role skin card (generation 1..3, quality, weapon, needed base card, skill text with the
skill values per skin level) and every Shield (Dome) skin (skill text, shield HP bonus).
The owned marker comes from the loadout snapshot (loadout_state.txt askill= lines, the
skills the game reports as available for the account); Refresh pushes loadout.req and
reads the new snapshot, the same way as the Loadouts tab. No order is sent from this tab.

API:
    GET  /api/state           card catalog, saved card selection, phone status
    POST /api/selection       {"trees":[...],"cards":[...]} -> save locally
    POST /api/deploy          save + push to phone + verify
    POST /api/load_phone      read cardfilter.cfg from the phone into the selection
    GET  /api/chips           chip catalog (kb/chips.json) + saved chip pick + chip phone status
    POST /api/chip_selection  {"chip": 3731001} -> save locally (0 = clear)
    POST /api/chip_deploy     {"chip": 3440025, "del": [3710012, 3740025]} (del optional) ->
                              save + push chipfilter.cfg to phone + verify (remove del chips, add chip)
    GET  /api/resources       resource catalog (kb/resources.json) + resource phone status
                              (phone_ops = pending add= pairs, recent_log = last RES ADD lines)
    POST /api/res_deploy      {"add": [{"id": 10001, "qty": 50000}, ...]} ->
                              validate + push resgrant.cfg to phone + verify
    GET  /api/loadouts        live loadout snapshot (cached loadout_state.txt) + loadout phone status
                              (phone_ops = pending changes in loadout.cfg, recent_log = last LD SET lines)
    POST /api/loadout_refresh push loadout.req (token), wait for loadout_state.txt with that token
    POST /api/loadout_deploy  {"g": 2, "name": "Farm", "chips": [{"part": 1, "slot": 2, "id": 3231001}],
                              "skills": [{"type": "core", "slot": 1, "id": 120101}],
                              "rangers": [{"dock": 2, "id": 19}]} ->
                              validate + push loadout.cfg to phone + verify
    GET  /api/skills          role card + shield catalog (kb/skills.json), owned role/shield
                              skill ids from the loadout snapshot, loadout phone status

Phone status (adb) is cached for PHONE_TTL seconds (1.5 s) and runs outside LOCK, so
the five GET endpoints can run at the same time. PHONE_LOCK runs one phone order (or
refresh) at a time. A resource, chip or loadout order is refused (502) while the phone
cfg still holds a pending order, so a second order cannot overwrite the first.
The Handler socket timeout is 30 s. Local cfg writes use a temp file + os.replace.

cfg format (cardfilter.cfg, ASCII text; local file, not in git):
    # comment
    trees=2,4,9,11,12,13    banned weapon tree ids (1..13, 99)
    cards=104,201           banned single card ids

chipfilter.cfg (ASCII text):
    # comment
    chip=3731001            chosen chip item id (0 = none)
    del=3710012,3740025     optional: chip item ids to remove once, in order (one chip each,
                            max 16), before chip is added
                            id = 3QSEEEE: 3000000 + quality*100000 + slot*10000 + effect

resgrant.cfg (ASCII text):
    # comment
    add=10001:50000,10002:500   item id:count pairs to add once, in order (max 32, no
                            duplicate id, count 1..9999999); add= with no pairs = cleared

loadout.cfg (ASCII text, one-shot):
    # comment
    token=1a2b3c4d            order token (echoed as tk= in the LD SET lines of loadout.log)
    g=2                     loadout number 1..10 (it becomes the current loadout, as a tab click)
    name=Farm               optional: custom loadout name (empty = default name)
    ops=3                   number of change lines (name + chip + skill + ranger)
    chip=1|2|3231001        part|slot|chip id to embed (id 0 = empty slot)
    skill=core|1|120101     role|core|dome|slot|skill id (id 0 = empty slot)
    ranger=2|19             dock|ranger id (id 0 = empty dock)
    ops=0 with no g= line = cleared

loadout.req (ASCII text): token=<hex> asks the live patch for a fresh loadout_state.txt.
loadout_state.txt (written by the patch): LD STATE header, name/gear/chip/skill/ranger/
    bag/askill/aranger lines and end=1; read only snapshot, the server caches it.
"""
import argparse
import copy
import hashlib
import ipaddress
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
ROOT = MOD.parent.parent
KB_FILE = ROOT / "kb" / "upgrades.json"
CFG_FILE = MOD / "cardfilter.cfg"
CHIP_CFG_FILE = MOD / "chipfilter.cfg"
CHIPS_FILE = ROOT / "kb" / "chips.json"
RESOURCES_FILE = ROOT / "kb" / "resources.json"
SKILLS_FILE = ROOT / "kb" / "skills.json"
RES_CFG_NAME = "resgrant.cfg"
MAX_RES_OPS = 32          # matches RG_MAX_OPS in the payload
LOADOUT_CFG_NAME = "loadout.cfg"
LOADOUT_STATE_NAME = "loadout_state.txt"
LOADOUT_REQ_NAME = "loadout.req"
LOADOUT_LOG_NAME = "loadout.log"
MAX_LOADOUT = 10
MAX_LOADOUT_CHANGES = 96  # matches LD_MAX_CHANGES in the payload
LOADOUT_SKILL_TYPES = ("role", "core", "dome")
PATCH_VERSION = "V6.32"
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

LAN_KEY_FILE = HERE / "lan_key.txt"
LAN_COOKIE = "card_ui_key"

FILES_DIR = "/storage/emulated/0/Android/data/com.cyberjoy.x3/files"
DEFAULT_TREES = [2, 4, 9, 11, 12, 13]
TREE_ORDER = list(range(1, 14)) + [99]
TREE_NAMES = {99: "Special"}
PAYLOAD_FILE = MOD / "patch_flipall_v5.lua"
MAX_BODY = 65536
HTTP_TIMEOUT = 30         # seconds a client socket may sit idle (Handler.timeout)
PHONE_TTL = 1.5           # seconds a cached phone status may be reused
LOCK = threading.Lock()   # catalogs + local cfg files (never held across adb)
CFG_LOCK = threading.Lock()    # local cfg writes (one fixed .tmp name each)
PHONE_LOCK = threading.Lock()  # one phone order / refresh at a time (adb)
_CATALOG = None
_CHIP_CATALOG = None
_RES_CATALOG = None
_SKILL_CATALOG = None
_LOADOUT_STATE = None
_PHONE_CACHE = {}          # kind -> (monotonic time, value, generation)
_PHONE_CACHE_GEN = {}      # kind -> int, bumped by a fresh read or clear
_PHONE_CACHE_LOCKS = {}
_PHONE_CACHE_GUARD = threading.Lock()
NOFILE_MARK = "__CARD_UI_NOFILE__"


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
    with CFG_LOCK:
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


# ---------------- resource catalog (currencies and items) ----------------

def load_resource_catalog():
    """Load kb/resources.json (made by recon/reskb.py) and check its shape."""
    data = json.loads(RESOURCES_FILE.read_text(encoding="utf-8"))
    groups = data.get("groups")
    items = data.get("items")
    if not isinstance(groups, list) or not groups:
        raise ValueError("resource catalog has no groups: %s" % RESOURCES_FILE)
    if not isinstance(items, list) or not items:
        raise ValueError("resource catalog has no items: %s" % RESOURCES_FILE)
    max_qty = data.get("max_qty")
    if isinstance(max_qty, bool) or not isinstance(max_qty, int) or max_qty < 1:
        raise ValueError("resource catalog has a bad max_qty: %r" % (max_qty,))
    gids = set()
    for g in groups:
        gid = g.get("id") if isinstance(g, dict) else None
        if not isinstance(gid, str) or not gid or gid in gids or not g.get("name"):
            raise ValueError("bad or duplicate resource group: %r" % (gid,))
        gids.add(gid)
    seen = set()
    for it in items:
        if not isinstance(it, dict):
            raise ValueError("resource item is not an object: %r" % (it,))
        rid = it.get("id")
        if isinstance(rid, bool) or not isinstance(rid, int) or rid in seen:
            raise ValueError("bad or duplicate resource item id: %r" % (rid,))
        if not it.get("key") or not it.get("name"):
            raise ValueError("resource item %r has no key or name" % (rid,))
        if it.get("group") not in gids:
            raise ValueError("resource item %r has an unknown group: %r" % (rid, it.get("group")))
        q = it.get("q")
        if isinstance(q, bool) or not isinstance(q, int) or not (1 <= q <= 7):
            raise ValueError("resource item %r has a bad quality: %r" % (rid, q))
        cap = it.get("cap")
        if cap is not None and (isinstance(cap, bool) or not isinstance(cap, int) or cap < 2):
            raise ValueError("resource item %r has a bad cap: %r" % (rid, cap))
        icon = it.get("icon")
        if icon is not None and (not isinstance(icon, str) or not ART_NAME.match(icon)):
            raise ValueError("resource item %r has a bad icon: %r" % (rid, icon))
        seen.add(rid)
    return data


def get_resource_catalog():
    global _RES_CATALOG
    if _RES_CATALOG is None:
        _RES_CATALOG = load_resource_catalog()
    return _RES_CATALOG


def resource_item_map(res_catalog):
    return {it["id"]: it for it in res_catalog["items"]}


def parse_res_cfg(text, res_catalog):
    """Return the list of (id, qty) pairs in resgrant.cfg text, [] for a cleared add=,
    or None when the text is not a valid order (same grammar as rgParseCfg)."""
    max_qty = res_catalog["max_qty"]
    valid_ids = resource_item_map(res_catalog)
    ops, seen, saw = [], set(), False
    for raw in (text or "").splitlines():
        line = raw.replace("\r", "")
        if line.startswith("#"):
            continue
        m = re.match(r"^\s*([A-Za-z0-9_]+)\s*=\s*(.*?)\s*$", line)
        if not m or m.group(1) != "add":
            continue
        saw = True
        for tok in m.group(2).split(","):
            tok = tok.strip()
            if not tok:
                continue
            mm = re.fullmatch(r"(\d+)\s*:\s*(\d+)", tok)
            if not mm:
                return None
            rid, qty = int(mm.group(1)), int(mm.group(2))
            if (rid not in valid_ids or rid in seen or qty < 1 or qty > max_qty
                    or len(ops) >= MAX_RES_OPS):
                return None
            seen.add(rid)
            ops.append((rid, qty))
    if not saw:
        return None
    return ops


def res_ops_from_raw(raw, res_catalog):
    """Validate the add list of POST /api/res_deploy: [{"id": <item id>, "qty": <count>}, ...]."""
    if not isinstance(raw, list):
        raise ValueError("add must be a list of {id, qty} objects")
    if not raw:
        raise ValueError("no items in the order (type a quantity first)")
    if len(raw) > MAX_RES_OPS:
        raise ValueError("too many items in one order (max %d)" % MAX_RES_OPS)
    max_qty = res_catalog["max_qty"]
    by_id = resource_item_map(res_catalog)
    ops, seen = [], set()
    for x in raw:
        if not isinstance(x, dict):
            raise ValueError("add must be a list of {id, qty} objects")
        rid, qty = x.get("id"), x.get("qty")
        if isinstance(rid, bool) or not isinstance(rid, int):
            raise ValueError("item id must be an integer")
        if isinstance(qty, bool) or not isinstance(qty, int):
            raise ValueError("quantity for item %s must be an integer" % rid)
        it = by_id.get(rid)
        if it is None:
            raise ValueError("unknown resource item id: %s" % rid)
        if rid in seen:
            raise ValueError("item %s (%s) is in the order twice" % (rid, it["name"]))
        top = it["cap"] - 1 if it.get("cap") else max_qty
        if qty < 1 or qty > top:
            if it.get("cap"):
                raise ValueError("%s: quantity must be 1..%s (the game limit is to stay below %s)"
                                 % (it["name"], format(top, ","), format(it["cap"], ",")))
            raise ValueError("%s: quantity must be 1..%s" % (it["name"], format(top, ",")))
        seen.add(rid)
        ops.append({"id": rid, "qty": qty})
    return ops


def res_cfg_text(ops):
    """cfg text for the phone: one one-shot add= line with id:count pairs."""
    pairs = ",".join("%d:%d" % (op["id"], op["qty"]) for op in ops)
    return ("# resgrant.cfg - written by card_ui Resources tab (add = item id:count pairs, "
            "one order, added once)\n"
            "# a balance must stay below the item's game limit (_checkVal); no chest, key or draw is used\n"
            "add=%s\n" % pairs)


def res_phone_status():
    """Phone state for the Resources tab: src.lua, phone resgrant.cfg and resgrant.log."""
    st = {
        "connected": False, "serial": None, "src_sha": None, "src_ok": False,
        "phone_ops": None, "recent_log": [], "last_log": None, "message": "",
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
                         "cat %s/%s 2>/dev/null" % (FILES_DIR, RES_CFG_NAME))
    if rc == 0 and out.strip():
        try:
            ops = parse_res_cfg(out, get_resource_catalog())
            st["phone_ops"] = None if ops is None else [{"id": i, "qty": q} for i, q in ops]
        except Exception:
            st["phone_ops"] = None
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "tail -n 120 %s/resgrant.log 2>/dev/null" % FILES_DIR)
    lines = [l.strip() for l in out.splitlines() if l.strip()]
    for line in reversed(lines):
        if (line.startswith("RES ADD | ") or line.startswith("RG READY | ")
                or line.startswith("RG WAIT | ")):
            st["last_log"] = line
            break
    # The last RES ADD lines (oldest first): the page checks the result of every item
    # of an order against them, not only the last line.
    st["recent_log"] = [l for l in lines if l.startswith("RES ADD | ")][-40:]
    st["message"] = "phone connected"
    return st


def build_res_state(res_catalog, phone=None):
    psize, psha = payload_info()
    out = {
        "ok": True,
        "groups": res_catalog["groups"],
        "items": res_catalog["items"],
        "max_qty": res_catalog["max_qty"],
        "max_ops": MAX_RES_OPS,
        "cfg_name": RES_CFG_NAME,
        "payload_size": psize,
        "payload_sha": psha,
    }
    if phone is not None:
        out["phone"] = phone
    return out


def res_order_summary(ops, res_catalog):
    by_id = resource_item_map(res_catalog)
    counts = {}
    for it in res_catalog["items"]:
        counts[it["name"]] = counts.get(it["name"], 0) + 1
    parts = []
    for op in ops:
        it = by_id[op["id"]]
        # Shapers share one name across qualities: add Q<quality> to tell them apart.
        name = it["name"] + (" Q%d" % it["q"] if counts[it["name"]] > 1 else "")
        parts.append("%s %s" % (format(op["qty"], ","), name))
    return ", ".join(parts)


def _cfg_count(parsed):
    return None if parsed is None else len(parsed)


def phone_pending_res(adb, serial, res_catalog):
    """Pending pairs in the phone's resgrant.cfg: (count, unreadable)."""
    return phone_cfg_pending(adb, serial, RES_CFG_NAME,
                             lambda text: _cfg_count(parse_res_cfg(text, res_catalog)))


def deploy_res_to_phone(ops, res_catalog):
    """Push a resource order to the phone; the V6.32 patch checks every item and adds it
    once through the game's own calls (one save, one cfg clear)."""
    if not ops:
        return {"ok": False, "error": "no items in the order (type a quantity first)"}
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
                ("phone src.lua is not the %s patch (sha %s…, need %s…). Run "
                 "hot_reload.sh first, then send again.")
                % (PATCH_VERSION, (remote_sha or "missing")[:12], psha[:12])}
    pending, bad = phone_pending_res(adb, serial, res_catalog)
    err = pending_order_error(bad, pending, "resource", "item", RES_CFG_NAME,
                              "resgrant.log", "Send")
    if err:
        return {"ok": False, "error": err}
    order = res_cfg_text(ops)
    order_bytes = order.encode("utf-8")
    local_bytes = len(order_bytes)
    local_sha = hashlib.sha256(order_bytes).hexdigest()
    tmp = MOD / (RES_CFG_NAME + ".push.tmp")
    try:
        tmp.write_bytes(order_bytes)
        rc, out, err = adb_run(adb, "-s", serial, "push", str(tmp),
                               FILES_DIR + "/" + RES_CFG_NAME, timeout=30)
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass
    if rc != 0:
        return {"ok": False, "error": "adb push failed: " + (err or out)}
    remote_bytes, remote_sha = remote_size_sha(adb, serial, RES_CFG_NAME)
    if remote_bytes != str(local_bytes) or remote_sha != local_sha:
        return {"ok": False, "error": "push check failed (size %s/%d, sha %s/%s)" % (
            remote_bytes, local_bytes, remote_sha[:12], local_sha[:12])}
    st = build_res_state(res_catalog, cached_phone("res", res_phone_status, fresh=True))
    res = {
        "ok": True,
        "message": ("Sent resource order to the phone (%d bytes): %s. The %s patch adds it "
                    "through the game's own calls on the next game event or panel open, "
                    "saves the game once, and clears the phone cfg to add=. Check "
                    "resgrant.log for the RES ADD lines."
                    % (local_bytes, res_order_summary(ops, res_catalog), PATCH_VERSION)),
    }
    res.update(st)
    return res


# ---------------- loadouts ----------------

def parse_loadout_state(text):
    """Parse loadout_state.txt (written by the V6.32 patch). None when incomplete."""
    if not text:
        return None
    head = None
    names, gear, chips, skills, rangers, askills, arangers = {}, [], [], [], [], [], []
    bag = {}
    ended = False
    for raw in text.replace("\r", "").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("LD STATE | "):
            head = {}
            for part in line[len("LD STATE | "):].split(" | "):
                if "=" in part:
                    k, v = part.split("=", 1)
                    head[k.strip()] = v.strip()
            continue
        if line == "end=1":
            ended = True
            continue
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        f = val.split("|")
        try:
            if key == "name" and len(f) == 2:
                names[int(f[0])] = f[1]
            elif key == "gear" and len(f) >= 10:
                gear.append({"g": int(f[0]), "part": int(f[1]), "eid": int(f[2]), "cid": int(f[3]),
                             "q": int(f[4]), "grade": int(f[5]), "star": int(f[6]),
                             "maxstar": int(f[7]), "lvl": int(f[8]), "name": f[9]})
            elif key == "chip" and len(f) >= 5:
                chips.append({"g": int(f[0]), "part": int(f[1]), "slot": int(f[2]),
                              "id": int(f[3]), "valid": int(f[4])})
            elif key == "skill" and len(f) >= 4:
                ids = [int(x) for x in f[3].split(",") if x.strip().isdigit()]
                skills.append({"g": int(f[0]), "type": f[1], "slot": int(f[2]), "ids": ids})
            elif key == "ranger" and len(f) >= 6:
                rangers.append({"g": int(f[0]), "dock": int(f[1]), "id": int(f[2]),
                                "star": int(f[3]), "lvl": int(f[4]), "name": f[5]})
            elif key == "askill" and len(f) >= 6:
                askills.append({"type": f[0], "id": int(f[1]), "weapon": int(f[2]),
                                "q": int(f[3]), "name": f[4], "effect": int(f[5])})
            elif key == "aranger" and len(f) >= 4:
                arangers.append({"id": int(f[0]), "star": int(f[1]), "lvl": int(f[2]), "name": f[3]})
            elif key == "bag":
                for pair in val.split(","):
                    if ":" in pair:
                        a, b = pair.split(":", 1)
                        if a.strip().isdigit() and b.strip().isdigit():
                            bag[int(a)] = int(b)
        except (ValueError, IndexError):
            continue
    if not ended or not head:
        return None
    hi = lambda k, d: int(head[k]) if str(head.get(k, "")).isdigit() else d
    return {
        "header": head, "token": head.get("token", ""), "t": head.get("t", ""),
        "cur": hi("cur", 1), "unlocked": hi("unlocked", 1), "max": hi("max", MAX_LOADOUT),
        "parts": hi("parts", 6), "slots": hi("slots", 6), "skillmax": hi("skillmax", 3),
        "docks": hi("docks", 2), "name_len": hi("name_len", 16),
        "names": {str(k): v for k, v in names.items()}, "gear": gear, "chips": chips,
        "skills": skills, "rangers": rangers, "bag": {str(k): v for k, v in bag.items()},
        "askills": askills, "arangers": arangers,
    }


def count_loadout_cfg(text):
    """Pending changes in a phone loadout.cfg: 0 when cleared (no g= line), None when unreadable."""
    g_line = False
    ops = None
    cnt = 0
    saw = False
    for raw in (text or "").replace("\r", "").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^([A-Za-z0-9_]+)\s*=\s*(.*?)\s*$", line)
        if not m:
            continue
        saw = True
        k, v = m.group(1), m.group(2)
        if k == "g":
            g_line = True
        elif k == "ops":
            ops = int(v) if v.isdigit() else None
        elif k in ("chip", "skill", "ranger", "name"):
            cnt += 1
    if not saw:
        return None
    if not g_line:
        return 0
    return ops if ops is not None else cnt


def loadout_cfg_token(text):
    m = re.search(r"^token=([0-9a-f]+)\s*$", (text or "").replace("\r", ""), re.M)
    return m.group(1) if m else None


def loadout_log_tail(adb, serial):
    """Last 160 lines of loadout.log on the phone."""
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "tail -n 160 %s/%s 2>/dev/null" % (FILES_DIR, LOADOUT_LOG_NAME))
    return [l.strip() for l in (out or "").splitlines() if l.strip()]


def loadout_log_token_lines(lines, token):
    """LD SET lines for one order token."""
    needle = " | tk=" + token + " |"
    return [l for l in lines if l.startswith("LD SET | ") and needle in l]


def loadout_phone_status():
    """Phone state for the Loadouts tab: src.lua, phone loadout.cfg and loadout.log."""
    st = {
        "connected": False, "serial": None, "src_sha": None, "src_ok": False,
        "phone_ops": None, "phone_token": None, "recent_log": [], "last_log": None, "message": "",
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
                         "cat %s/%s 2>/dev/null" % (FILES_DIR, LOADOUT_CFG_NAME))
    if rc == 0 and out.strip():
        try:
            st["phone_ops"] = count_loadout_cfg(out)
            st["phone_token"] = loadout_cfg_token(out)
        except Exception:
            st["phone_ops"] = None
    lines = loadout_log_tail(adb, serial)
    for line in reversed(lines):
        if line.startswith(("LD SET | ", "LD STATE | ", "LD READY | ", "LD WAIT | ")):
            st["last_log"] = line
            break
    st["recent_log"] = [l for l in lines if l.startswith("LD SET | ")][-60:]
    st["message"] = "phone connected"
    return st


def loadout_state_from_phone(adb, serial):
    """Pull loadout_state.txt from the phone and cache it. Returns the parsed state or None."""
    global _LOADOUT_STATE
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "cat %s/%s 2>/dev/null" % (FILES_DIR, LOADOUT_STATE_NAME), timeout=30)
    if rc == 0:
        st = parse_loadout_state(out)
        if st is not None:
            _LOADOUT_STATE = st
            return st
    return None


def loadout_state_current(phone=None):
    """Cached state; when there is none yet, pull it once from a connected phone."""
    if _LOADOUT_STATE is None and phone and phone.get("connected"):
        adb = find_adb()
        if adb:
            loadout_state_from_phone(adb, phone["serial"])
    return _LOADOUT_STATE


def loadout_patch_check(adb, serial, action):
    """Phone src.lua must be the current payload (V6.32)."""
    _, psha = payload_info()
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "sha256sum %s/src.lua 2>/dev/null" % FILES_DIR)
    remote_sha = out.split()[0] if out.split() else ""
    if remote_sha == psha:
        return None
    return ("phone src.lua is not the %s patch (sha %s…, need %s…). Run hot_reload.sh first, then %s again."
            % (PATCH_VERSION, (remote_sha or "missing")[:12], psha[:12], action))


def build_loadout_state(phone=None, state=None):
    psize, psha = payload_info()
    return {
        "ok": True,
        "cfg_name": LOADOUT_CFG_NAME, "state_name": LOADOUT_STATE_NAME, "req_name": LOADOUT_REQ_NAME,
        "max_changes": MAX_LOADOUT_CHANGES, "payload_size": psize, "payload_sha": psha,
        "phone": phone, "state": state,
    }


def loadout_refresh():
    """Push loadout.req (token=<hex>) and wait for loadout_state.txt with that token."""
    global _LOADOUT_STATE
    adb = find_adb()
    if not adb:
        return {"ok": False, "error": "adb not found on this computer"}
    serial, msg = device_serial(adb)
    if not serial:
        return {"ok": False, "error": msg}
    err = loadout_patch_check(adb, serial, "refresh")
    if err:
        return {"ok": False, "error": err}
    token = secrets.token_hex(4)
    req = ("# loadout.req - written by card_ui Loadouts tab (refresh request, read by the %s patch)\n"
           "token=%s\n" % (PATCH_VERSION, token))
    tmp = MOD / (LOADOUT_REQ_NAME + ".push.tmp")
    try:
        tmp.write_bytes(req.encode("utf-8"))
        rc, out, err2 = adb_run(adb, "-s", serial, "push", str(tmp),
                                FILES_DIR + "/" + LOADOUT_REQ_NAME, timeout=30)
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass
    if rc != 0:
        return {"ok": False, "error": "adb push failed: " + (err2 or out)}
    deadline = time.time() + 9.0
    while True:
        rc, out, _ = adb_run(adb, "-s", serial, "shell",
                             "cat %s/%s 2>/dev/null" % (FILES_DIR, LOADOUT_STATE_NAME), timeout=30)
        st = parse_loadout_state(out) if rc == 0 else None
        if st is not None and st["token"] == token:
            _LOADOUT_STATE = st
            res = build_loadout_state(
                cached_phone("loadouts", loadout_phone_status, fresh=True), st)
            res["token"] = token
            res["message"] = ("Loaded the live loadouts from the phone (state written %s): current loadout %d, "
                              "%d unlocked." % (st["t"], st["cur"], st["unlocked"]))
            return res
        if time.time() >= deadline:
            break
        time.sleep(0.6)
    return {"ok": False, "error": (
        "The phone has the refresh request, but the %s patch has not written the state yet. The patch runs "
        "on the next game event or panel open: open or close a panel in the game, then press Refresh again."
        % PATCH_VERSION)}


def loadout_ops_from_raw(body, state=None):
    """Validate a Loadouts tab order; returns {g, name, chips, skills, rangers, total}."""
    if not isinstance(body, dict):
        raise ValueError("order must be an object")

    def as_int(v, what):
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValueError("%s must be an integer" % what)
        return v

    g = as_int(body.get("g"), "loadout number")
    if g < 1 or g > MAX_LOADOUT:
        raise ValueError("loadout number must be 1..%d" % MAX_LOADOUT)
    if state is not None and g > state["unlocked"]:
        raise ValueError("loadout %d is locked in the game (unlocked: %d); refresh first"
                         % (g, state["unlocked"]))
    name = body.get("name")
    if name is not None:
        if not isinstance(name, str):
            raise ValueError("name must be text")
        name = name.strip()
        if len(name) > 64:
            raise ValueError("name is too long")
        if any(ord(ch) < 32 or ch == "|" for ch in name):
            raise ValueError("name has a control character or |")
        if state is not None and len(name) > state["name_len"]:
            raise ValueError("name is too long for the game (limit %d characters)" % state["name_len"])
    raw_chips = body.get("chips") or []
    raw_skills = body.get("skills") or []
    raw_rangers = body.get("rangers") or []
    if not all(isinstance(x, list) for x in (raw_chips, raw_skills, raw_rangers)):
        raise ValueError("chips, skills and rangers must be lists")
    chips, skills, rangers = [], [], []
    seen = set()
    for c in raw_chips:
        if not isinstance(c, dict):
            raise ValueError("chip change must be an object")
        part = as_int(c.get("part"), "chip part")
        slot = as_int(c.get("slot"), "chip slot")
        cid = as_int(c.get("id"), "chip id")
        if not (1 <= part <= 6) or not (1 <= slot <= 6):
            raise ValueError("chip part must be 1..6 and slot 1..6")
        if not (0 <= cid <= 99999999):
            raise ValueError("bad chip id")
        key = ("chip", part, slot)
        if key in seen:
            raise ValueError("chip %d:%d is in the order twice" % (part, slot))
        seen.add(key)
        chips.append({"part": part, "slot": slot, "id": cid})
    for c in raw_skills:
        if not isinstance(c, dict):
            raise ValueError("skill change must be an object")
        t = c.get("type")
        if t not in LOADOUT_SKILL_TYPES:
            raise ValueError("skill type must be role, core or dome")
        slot = as_int(c.get("slot"), "skill slot")
        sid = as_int(c.get("id"), "skill id")
        if not (1 <= slot <= 3) or not (0 <= sid <= 99999999):
            raise ValueError("skill slot must be 1..3")
        key = ("skill", t, slot)
        if key in seen:
            raise ValueError("skill %s:%d is in the order twice" % (t, slot))
        seen.add(key)
        skills.append({"type": t, "slot": slot, "id": sid})
    for c in raw_rangers:
        if not isinstance(c, dict):
            raise ValueError("ranger change must be an object")
        dock = as_int(c.get("dock"), "ranger dock")
        rid = as_int(c.get("id"), "ranger id")
        if not (1 <= dock <= 2) or not (0 <= rid <= 99999999):
            raise ValueError("ranger dock must be 1..2")
        key = ("ranger", dock)
        if key in seen:
            raise ValueError("ranger dock %d is in the order twice" % dock)
        seen.add(key)
        rangers.append({"dock": dock, "id": rid})
    total = len(chips) + len(skills) + len(rangers) + (1 if name is not None else 0)
    if len(chips) + len(skills) + len(rangers) > MAX_LOADOUT_CHANGES:
        raise ValueError("too many changes in one order (max %d)" % MAX_LOADOUT_CHANGES)
    if total == 0:
        raise ValueError("no changes in the order (pick a chip, skill, ranger or name first)")
    return {"g": g, "name": name, "chips": chips, "skills": skills, "rangers": rangers, "total": total}


def loadout_cfg_text(order, token):
    """cfg text for the phone: token, loadout number, optional name, ops and one line per change."""
    lines = [
        "# loadout.cfg - written by card_ui Loadouts tab (one-shot order: set loadout g and replace the listed entries)",
        "# the %s patch checks every line against the live game tables, applies it, saves once and clears the cfg" % PATCH_VERSION,
        "token=%s" % token,
        "g=%d" % order["g"],
    ]
    if order["name"] is not None:
        lines.append("name=%s" % order["name"])
    lines.append("ops=%d" % order["total"])
    for c in order["chips"]:
        lines.append("chip=%d|%d|%d" % (c["part"], c["slot"], c["id"]))
    for c in order["skills"]:
        lines.append("skill=%s|%d|%d" % (c["type"], c["slot"], c["id"]))
    for c in order["rangers"]:
        lines.append("ranger=%d|%d" % (c["dock"], c["id"]))
    return "\n".join(lines) + "\n"


def loadout_order_summary(order):
    bits = []
    if order["name"] is not None:
        bits.append("name -> %s" % (order["name"] or "(default)"))
    if order["chips"]:
        bits.append("%d chip%s" % (len(order["chips"]), "" if len(order["chips"]) == 1 else "s"))
    if order["skills"]:
        bits.append("%d skill%s" % (len(order["skills"]), "" if len(order["skills"]) == 1 else "s"))
    if order["rangers"]:
        bits.append("%d ranger%s" % (len(order["rangers"]), "" if len(order["rangers"]) == 1 else "s"))
    return ", ".join(bits)


def phone_pending_loadout(adb, serial):
    """Pending changes in the phone's loadout.cfg: (count, unreadable)."""
    return phone_cfg_pending(adb, serial, LOADOUT_CFG_NAME, count_loadout_cfg)


def deploy_loadout_to_phone(order):
    """Push a loadout order to the phone; the V6.32 patch checks it, applies it once, saves once."""
    adb = find_adb()
    if not adb:
        return {"ok": False, "error": "adb not found on this computer"}
    serial, msg = device_serial(adb)
    if not serial:
        return {"ok": False, "error": msg}
    err = loadout_patch_check(adb, serial, "submit")
    if err:
        return {"ok": False, "error": err}
    pending, bad = phone_pending_loadout(adb, serial)
    err = pending_order_error(bad, pending, "loadout", "change", LOADOUT_CFG_NAME,
                              LOADOUT_LOG_NAME, "Submit")
    if err:
        return {"ok": False, "error": err}
    token = secrets.token_hex(4)
    cfg_bytes = loadout_cfg_text(order, token).encode("utf-8")
    local_sha = hashlib.sha256(cfg_bytes).hexdigest()
    tmp = MOD / (LOADOUT_CFG_NAME + ".push.tmp")
    try:
        tmp.write_bytes(cfg_bytes)
        rc, out, err2 = adb_run(adb, "-s", serial, "push", str(tmp),
                                FILES_DIR + "/" + LOADOUT_CFG_NAME, timeout=30)
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass
    if rc != 0:
        return {"ok": False, "error": "adb push failed: " + (err2 or out)}
    remote_bytes, remote_sha = remote_size_sha(adb, serial, LOADOUT_CFG_NAME)
    consumed = False
    consumed_ok = False
    if remote_bytes != str(len(cfg_bytes)) or remote_sha != local_sha:
        # The V6.32 patch runs on every game event, so it can read and clear loadout.cfg
        # between the push and this check (seen in the live test 2026-12-24: an emit ran
        # in the gap). Accept that only when the phone cfg is the patch's cleared text
        # (no pending order) and loadout.log has a LD SET line with this order's token;
        # the line can land just after the clear, so wait up to 3 s for it. Anything else
        # is a failed push.
        rc, out, _ = adb_run(adb, "-s", serial, "shell",
                             "cat %s/%s 2>/dev/null" % (FILES_DIR, LOADOUT_CFG_NAME))
        cleared_text = (out or "").replace("\r", "")
        if (rc == 0 and ("cleared by patch " + PATCH_VERSION) in cleared_text
                and count_loadout_cfg(cleared_text) == 0):
            for _ in range(10):
                tok_lines = loadout_log_token_lines(loadout_log_tail(adb, serial), token)
                if tok_lines:
                    consumed = True
                    consumed_ok = all(re.search(r" \| ok=1(?: \||$)", l) for l in tok_lines)
                    break
                time.sleep(0.3)
        if not consumed:
            return {"ok": False, "error": "push check failed (size %s/%d, sha %s/%s)" % (
                remote_bytes, len(cfg_bytes), remote_sha[:12], local_sha[:12])}
    phone = cached_phone("loadouts", loadout_phone_status, fresh=True)
    if consumed and consumed_ok:
        msg = ("The %s patch already read the loadout %d order (%d bytes: %s) and cleared the phone cfg "
               "before the push check ran. The order ran on a game event; check loadout.log for the LD SET lines."
               % (PATCH_VERSION, order["g"], len(cfg_bytes), loadout_order_summary(order)))
    elif consumed:
        msg = ("The %s patch already read the loadout %d order (%d bytes: %s) and cleared the phone cfg "
               "before the push check ran; the order was refused or failed (see the ok=0 LD SET lines in loadout.log)."
               % (PATCH_VERSION, order["g"], len(cfg_bytes), loadout_order_summary(order)))
    else:
        msg = ("Sent loadout %d to the phone (%d bytes): %s. The %s patch checks every line against the "
               "live game tables, applies it with the game's own calls, saves the game once and clears "
               "the phone cfg. Check loadout.log for the LD SET lines."
               % (order["g"], len(cfg_bytes), loadout_order_summary(order), PATCH_VERSION))
    res = {"ok": True, "token": token, "message": msg}
    res.update(build_loadout_state(phone, loadout_state_current(phone)))
    return res


# ---------------- role cards and shields (kb/skills.json) ----------------

def load_skill_catalog():
    """Load kb/skills.json (made by recon/skillkb.py) and check its shape."""
    data = json.loads(SKILLS_FILE.read_text(encoding="utf-8"))
    types = data.get("types")
    items = data.get("items")
    if not isinstance(types, list) or not types:
        raise ValueError("skill catalog has no types: %s" % SKILLS_FILE)
    if not isinstance(items, list) or not items:
        raise ValueError("skill catalog has no items: %s" % SKILLS_FILE)
    tids = set()
    for t in types:
        tid = t.get("id") if isinstance(t, dict) else None
        if not isinstance(tid, str) or not tid or tid in tids or not t.get("name"):
            raise ValueError("bad or duplicate skill type: %r" % (tid,))
        tids.add(tid)
    seen = set()
    for it in items:
        if not isinstance(it, dict):
            raise ValueError("skill item is not an object: %r" % (it,))
        sid = it.get("id")
        if isinstance(sid, bool) or not isinstance(sid, int) or sid in seen:
            raise ValueError("bad or duplicate skill item id: %r" % (sid,))
        if it.get("type") not in tids:
            raise ValueError("skill item %r has an unknown type: %r" % (sid, it.get("type")))
        if not isinstance(it.get("name"), str) or not it["name"]:
            raise ValueError("skill item %r has no name" % (sid,))
        q = it.get("q")
        if isinstance(q, bool) or not isinstance(q, int) or not (1 <= q <= 7):
            raise ValueError("skill item %r has a bad quality: %r" % (sid, q))
        gen = it.get("gen")
        if isinstance(gen, bool) or not isinstance(gen, int) or not (1 <= gen <= 3):
            raise ValueError("skill item %r has a bad generation: %r" % (sid, gen))
        if not isinstance(it.get("skill"), bool) or not isinstance(it.get("desc"), str):
            raise ValueError("skill item %r has no skill flag or desc" % (sid,))
        vals = it.get("vals")
        if not isinstance(vals, list) or len(vals) > 2:
            raise ValueError("skill item %r has bad vals" % (sid,))
        for lst in vals:
            if (not isinstance(lst, list) or len(lst) != 5
                    or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in lst)):
                raise ValueError("skill item %r has bad level values: %r" % (sid, lst))
        if it["skill"] and (not vals or not it["desc"]):
            raise ValueError("skill item %r is a skill card with no text or values" % (sid,))
        if not it["skill"] and vals:
            raise ValueError("skill item %r has skill values but is not a skill card" % (sid,))
        for n in re.findall(r"\{(\d+)\}", it["desc"]):
            if int(n) >= len(vals):
                raise ValueError("skill item %r text needs {%s} but has %d value list(s)"
                                 % (sid, n, len(vals)))
        for k in ("weapon", "req"):
            v = it.get(k)
            if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                raise ValueError("skill item %r has a bad %s: %r" % (sid, k, v))
        if it["type"] == "dome":
            for k in ("hp", "hp_pct"):
                v = it.get(k)
                if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                    raise ValueError("skill item %r has a bad %s: %r" % (sid, k, v))
        seen.add(sid)
    for it in items:
        if it["req"] and it["req"] not in seen:
            raise ValueError("skill item %r needs an unknown card %r" % (it["id"], it["req"]))
    return data


def get_skill_catalog():
    global _SKILL_CATALOG
    if _SKILL_CATALOG is None:
        _SKILL_CATALOG = load_skill_catalog()
    return _SKILL_CATALOG


def build_skill_state(skill_catalog, phone=None, state=None):
    """Role card + shield catalog, with owned ids from the loadout snapshot (askill lines)."""
    psize, psha = payload_info()
    owned = {t["id"]: [] for t in skill_catalog["types"]}
    if state:
        for x in state.get("askills") or []:
            t = x.get("type")
            if t in owned and isinstance(x.get("id"), int) and x["id"] not in owned[t]:
                owned[t].append(x["id"])
    out = {
        "ok": True,
        "types": skill_catalog["types"],
        "items": skill_catalog["items"],
        "owned": owned,
        "state": None,
        "state_name": LOADOUT_STATE_NAME,
        "cfg_name": LOADOUT_CFG_NAME,
        "payload_size": psize,
        "payload_sha": psha,
    }
    if state is not None:
        out["state"] = {"t": state.get("t", ""), "token": state.get("token", ""),
                        "cur": state.get("cur"), "unlocked": state.get("unlocked")}
    if phone is not None:
        out["phone"] = phone
    return out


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
    tmp = CFG_FILE.with_name(CFG_FILE.name + ".tmp")
    with CFG_LOCK:
        tmp.write_text(text, encoding="utf-8", newline="\n")
        os.replace(tmp, CFG_FILE)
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


def remote_size_sha(adb, serial, name):
    """Size and sha256 of a file in the phone's app storage (one adb call)."""
    rc, out, _ = adb_run(adb, "-s", serial, "shell",
                         "wc -c %s/%s 2>/dev/null; sha256sum %s/%s 2>/dev/null"
                         % (FILES_DIR, name, FILES_DIR, name))
    size, sha = "", ""
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].endswith("/" + name):
            if len(parts[0]) == 64:
                sha = parts[0]
            elif parts[0].isdigit():
                size = parts[0]
    return size, sha


def _phone_kind_lock(kind):
    with _PHONE_CACHE_GUARD:
        return _PHONE_CACHE_LOCKS.setdefault(kind, threading.Lock())


def cached_phone(kind, fetch, fresh=False):
    """Phone status from the short cache (PHONE_TTL seconds), or fetch() when it is
    old or fresh=True. One fetch per kind runs at a time; adb runs outside LOCK, so
    the four tabs do not wait for each other. A fresh read waits for a fetch that is
    already running and then refetches, so a deploy response never gets the old state.
    The caller gets a copy it may change."""
    if not fresh:
        with _PHONE_CACHE_GUARD:
            hit = _PHONE_CACHE.get(kind)
        if hit and time.monotonic() - hit[0] < PHONE_TTL:
            return copy.deepcopy(hit[1])
    with _phone_kind_lock(kind):
        with _PHONE_CACHE_GUARD:
            if fresh:
                _PHONE_CACHE_GEN[kind] = _PHONE_CACHE_GEN.get(kind, 0) + 1
                _PHONE_CACHE.pop(kind, None)
                gen = _PHONE_CACHE_GEN[kind]
            else:
                hit = _PHONE_CACHE.get(kind)
                if hit and time.monotonic() - hit[0] < PHONE_TTL:
                    return copy.deepcopy(hit[1])
                gen = _PHONE_CACHE_GEN.get(kind, 0)
        value = fetch()
        stored = copy.deepcopy(value)
        with _PHONE_CACHE_GUARD:
            if _PHONE_CACHE_GEN.get(kind, 0) == gen:
                _PHONE_CACHE[kind] = (time.monotonic(), stored, gen)
                return copy.deepcopy(stored)
        return stored


def phone_cache_clear(kind=None):
    """Drop cached phone status and bump the generation, so a fetch that is already
    running cannot put its older result back into the cache."""
    with _PHONE_CACHE_GUARD:
        kinds = set(_PHONE_CACHE) | set(_PHONE_CACHE_GEN)
        if kind is not None:
            kinds.add(kind)
            _PHONE_CACHE.pop(kind, None)
        else:
            _PHONE_CACHE.clear()
        for k in kinds:
            _PHONE_CACHE_GEN[k] = _PHONE_CACHE_GEN.get(k, 0) + 1


def read_phone_cfg(adb, serial, name):
    """Text of a cfg file in the phone's app storage. "" when the file is missing,
    None when adb could not read it. The marker in the shell command keeps a missing
    file apart from an adb error, so an order guard never passes on an adb failure."""
    rc, out, _ = adb_run(
        adb, "-s", serial, "shell",
        "if [ -f %s/%s ]; then cat %s/%s; else echo %s; fi"
        % (FILES_DIR, name, FILES_DIR, name, NOFILE_MARK))
    if rc != 0:
        return None
    text = (out or "").strip()
    return "" if text == NOFILE_MARK else text


def phone_cfg_pending(adb, serial, name, count):
    """(pending, unreadable) for a one-shot order cfg on the phone. count(text) gives
    the number of pending steps, or None when text is not a valid cfg."""
    text = read_phone_cfg(adb, serial, name)
    if text is None:
        return 0, True
    if not text:
        return 0, False
    try:
        n = count(text)
    except Exception:
        n = None
    if n is None:
        return 0, True
    return n, False


def pending_order_error(bad, pending, what, unit, cfg_name, log_name, action):
    """Error text for a refused order; None when the order may go ahead."""
    if bad:
        return ("the phone's %s could not be read as a valid %s order, so an older order may still be "
                "pending. Open or close a panel in the game, check %s, then %s again."
                % (cfg_name, what, log_name, action.lower()))
    if pending:
        return ("a %s order is already pending on the phone (%d %s%s in %s). Let the %s patch apply it "
                "(open or close a panel in the game) before the next %s."
                % (what, pending, unit, "" if pending == 1 else "s", cfg_name, PATCH_VERSION, action))
    return None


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


def build_state(catalog, sel, fresh=False):
    phone = cached_phone("cards", phone_status, fresh=fresh)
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
                ("phone src.lua is not the %s patch (sha %s…, need %s…). Run "
                 "hot_reload.sh or deploy_v68.sh first, then deploy again.")
                % (PATCH_VERSION, (remote_sha or "missing")[:12], psha[:12])}
    text = write_cfg(sel)
    cfg_bytes = text.encode("utf-8")
    local_bytes = len(cfg_bytes)
    local_sha = hashlib.sha256(cfg_bytes).hexdigest()
    tmp = CFG_FILE.with_name(CFG_FILE.name + ".push.tmp")
    try:
        tmp.write_bytes(cfg_bytes)
        rc, out, err = adb_run(adb, "-s", serial, "push", str(tmp),
                               FILES_DIR + "/cardfilter.cfg", timeout=30)
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass
    if rc != 0:
        return {"ok": False, "error": "adb push failed: " + (err or out)}
    remote_bytes, remote_sha = remote_size_sha(adb, serial, "cardfilter.cfg")
    if remote_bytes != str(local_bytes) or remote_sha != local_sha:
        return {"ok": False, "error": "push check failed (size %s/%d, sha %s/%s)" % (
            remote_bytes, local_bytes, remote_sha[:12], local_sha[:12])}
    st = build_state(catalog, sel, fresh=True)
    res = {
        "ok": True,
        "message": ("Deployed cardfilter.cfg to the phone (%d bytes): %d of %d cards "
                    "banned. No restart needed; the game reads it on the next draw or panel."
                    % (local_bytes, st["banned_cards"], st["total_cards"])),
    }
    res.update(st)
    return res


def _chip_pending_count(text):
    parsed = parse_chip_cfg(text)
    if parsed is None:
        return None
    chip, dels = parsed
    return (1 if chip else 0) + len(dels)


def phone_pending_chip(adb, serial):
    """Pending steps in the phone's chipfilter.cfg: (count, unreadable)."""
    return phone_cfg_pending(adb, serial, "chipfilter.cfg", _chip_pending_count)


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
                ("phone src.lua is not the %s patch (sha %s…, need %s…). Run "
                 "hot_reload.sh first, then send again.")
                % (PATCH_VERSION, (remote_sha or "missing")[:12], psha[:12])}
    pending, bad = phone_pending_chip(adb, serial)
    err = pending_order_error(bad, pending, "chip", "step", "chipfilter.cfg",
                              "chipgrant.log", "Send")
    if err:
        return {"ok": False, "error": err}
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
    remote_bytes, remote_sha = remote_size_sha(adb, serial, "chipfilter.cfg")
    if remote_bytes != str(local_bytes) or remote_sha != local_sha:
        return {"ok": False, "error": "push check failed (size %s/%d, sha %s/%s)" % (
            remote_bytes, local_bytes, remote_sha[:12], local_sha[:12])}
    # One-shot order: the phone has the order now, so the local saved pick is cleared
    # too (a page reload or a second Send cannot repeat the add).
    if chip:
        sel = {"chip": 0}
        write_chip_cfg(sel)
    st = build_chip_state(chip_catalog, sel,
                          cached_phone("chips", chip_phone_status, fresh=True))
    parts = []
    if dels:
        parts.append("remove " + ", ".join("#%d" % d for d in dels))
    if chip:
        parts.append("add chip #%d" % chip)
    res = {
        "ok": True,
        "message": ("Sent chip order to the phone (%d bytes): %s. The %s patch does it "
                    "through the game's own bag calls on the next game event or panel open, "
                    "saves the game once, and clears the phone cfg to chip=0. Check "
                    "chipgrant.log for the CHIP DEL / CHIP GRANT lines."
                    % (local_bytes, " then ".join(parts), PATCH_VERSION)),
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
    st = build_state(catalog, sel, fresh=True)
    st["message"] = "Loaded cardfilter.cfg from the phone."
    return st


# ---------------- LAN access ----------------

def load_or_create_lan_key():
    """Read the LAN pairing key (32 hex chars) or make a new one in lan_key.txt."""
    try:
        key = LAN_KEY_FILE.read_text(encoding="utf-8").strip().lower()
    except OSError:
        key = ""
    if re.fullmatch(r"[0-9a-f]{32}", key):
        return key
    key = secrets.token_hex(16)
    LAN_KEY_FILE.write_text(key + "\n", encoding="utf-8")
    return key


def local_ipv4_addresses():
    """Private IPv4 addresses of this computer (for the LAN links)."""
    addrs = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("192.0.2.1", 9))  # UDP connect: no packet leaves the computer
            addrs.add(s.getsockname()[0])
        finally:
            s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            addrs.add(info[4][0])
    except OSError:
        pass
    out = []
    for a in addrs:
        try:
            ip = ipaddress.IPv4Address(a)
        except ValueError:
            continue
        if ip.is_private and not ip.is_loopback and not ip.is_link_local:
            out.append(str(ip))
    return sorted(set(out), key=lambda a: tuple(int(x) for x in a.split(".")))


def lan_allowed_names(bind_host):
    """Host header names a LAN request may use: this computer's IPs and names."""
    names = {"127.0.0.1", "localhost", "::1"}
    try:
        names.add(socket.gethostname().lower())
        names.add(socket.getfqdn().lower())
    except OSError:
        pass
    for ip in local_ipv4_addresses():
        names.add(ip)
    if bind_host not in ("0.0.0.0", "::"):
        names.add(bind_host.lower())
    return names


# ---------------- HTTP ----------------

class Handler(BaseHTTPRequestHandler):
    server_version = "CardUI/1.0"
    timeout = HTTP_TIMEOUT  # close a socket that sits idle (slow or dropped clients)

    def log_message(self, fmt, *args):
        # Never write the pairing key to the log (GET /?key=<key> would leak it).
        msg = re.sub(r"([?&]key=)[^&\s\"]*", r"\1<redacted>", fmt % args)
        sys.stderr.write("[card_ui] %s %s\n" % (self.client_address[0], msg))

    def _send(self, code, body, ctype="application/json; charset=utf-8", headers=None):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Card-UI-Mode",
                         "lan" if getattr(self.server, "lan_enabled", False) else "local")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(data)
        except BrokenPipeError:
            pass

    def _json(self, code, obj):
        self._send(code, json.dumps(obj))

    # ---- LAN access: non-loopback clients need the pairing key ----

    def _client_ip(self):
        host = self.client_address[0]
        if host.startswith("::ffff:"):
            host = host[7:]
        return host

    def _is_loopback_client(self):
        try:
            return ipaddress.ip_address(self._client_ip()).is_loopback
        except ValueError:
            return False

    def _key_matches(self, value):
        key = getattr(self.server, "lan_key", None)
        if not key or not isinstance(value, str):
            return False
        return secrets.compare_digest(value.encode("utf-8", "ignore"), key.encode("utf-8"))

    def _lan_key_ok(self):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie") or "")
        except Exception:
            cookie = None
        if cookie is not None and LAN_COOKIE in cookie:
            if self._key_matches(cookie[LAN_COOKIE].value):
                return True
        return self._key_matches((self.headers.get("X-Card-Key") or "").strip())

    def _host_name(self):
        host = (self.headers.get("Host") or "").strip().lower()
        return host[1:].split("]", 1)[0] if host.startswith("[") else host.split(":", 1)[0]

    def _host_ok(self):
        # The Host header must be a name or address of this computer. This also
        # applies to loopback clients (stops DNS rebinding reads).
        names = getattr(self.server, "lan_names", None) or {"127.0.0.1", "localhost", "::1"}
        return self._host_name() in names

    def _lan_gate(self):
        """Check the Host header, and for a request from outside this computer the
        pairing key. True = it may run; else this sends the error (or the pairing
        redirect) and returns False."""
        if not self._host_ok():
            self._send(421, "card_ui: unknown host name\n", "text/plain; charset=utf-8")
            return False
        if self._is_loopback_client():
            return True
        if not getattr(self.server, "lan_enabled", False):
            self._send(403, "card_ui: LAN access is off\n", "text/plain; charset=utf-8")
            return False
        try:
            ip = ipaddress.ip_address(self._client_ip())
        except ValueError:
            ip = None
        if ip is None or not ip.is_private or ip.is_loopback:
            self._send(403, "card_ui: only the local network may connect\n",
                       "text/plain; charset=utf-8")
            return False
        url = urlparse(self.path)
        if self.command == "GET" and url.path in ("/", "/index.html"):
            for k in parse_qs(url.query).get("key") or []:
                if self._key_matches(k):
                    self._send(302, b"", "text/plain; charset=utf-8", {
                        # Lax: Chrome on Android does not send a Strict cookie on the
                        # top-level redirect back to /; Lax is still not sent on
                        # cross-site POSTs, and do_POST also checks Origin.
                        "Set-Cookie": "%s=%s; Path=/; HttpOnly; SameSite=Lax; Max-Age=31536000"
                                      % (LAN_COOKIE, self.server.lan_key),
                        "Location": "/",
                    })
                    return False
        if not self._lan_key_ok():
            if url.path.startswith("/api/"):
                self._json(401, {"ok": False, "error":
                                 "pairing key needed: open the LAN link with ?key= from the computer first"})
            else:
                self._send(401, "<!doctype html><meta charset='utf-8'><title>card_ui</title>"
                                "<p>card_ui needs the pairing link. Open the address with the key "
                                "shown on the computer that runs card_ui.</p>",
                           "text/html; charset=utf-8")
            return False
        return True

    def do_GET(self):
        if not self._lan_gate():
            return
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
            try:
                with LOCK:
                    catalog = get_catalog()
                    sel = load_saved_selection(catalog)
                self._json(200, build_state(catalog, sel))
            except Exception as e:
                self._json(500, {"ok": False, "error": "server error: %s" % e})
        elif path == "/api/chips":
            try:
                with LOCK:
                    chip_catalog = get_chip_catalog()
                    sel = load_chip_selection(chip_catalog)
                phone = cached_phone("chips", chip_phone_status)
                self._json(200, build_chip_state(chip_catalog, sel, phone))
            except Exception as e:
                self._json(500, {"ok": False, "error": "server error: %s" % e})
        elif path == "/api/resources":
            try:
                with LOCK:
                    res_catalog = get_resource_catalog()
                phone = cached_phone("res", res_phone_status)
                self._json(200, build_res_state(res_catalog, phone))
            except Exception as e:
                self._json(500, {"ok": False, "error": "server error: %s" % e})
        elif path == "/api/loadouts":
            try:
                phone = cached_phone("loadouts", loadout_phone_status)
                self._json(200, build_loadout_state(phone, loadout_state_current(phone)))
            except Exception as e:
                self._json(500, {"ok": False, "error": "server error: %s" % e})
        elif path == "/api/skills":
            try:
                with LOCK:
                    skill_catalog = get_skill_catalog()
                phone = cached_phone("loadouts", loadout_phone_status)
                self._json(200, build_skill_state(skill_catalog, phone, loadout_state_current(phone)))
            except Exception as e:
                self._json(500, {"ok": False, "error": "server error: %s" % e})
        else:
            self._json(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        if not self._lan_gate():
            return
        path = urlparse(self.path).path
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype != "application/json":
            self._json(403, {"ok": False, "error": "Content-Type must be application/json"})
            return
        origin = self.headers.get("Origin")
        if origin is not None:
            if self._is_loopback_client():
                oh = urlparse(origin).hostname
                if oh not in ("127.0.0.1", "localhost", "::1"):
                    self._json(403, {"ok": False, "error": "cross-origin request refused"})
                    return
            else:
                # LAN page: the Origin must be this same page (same host and port).
                host = (self.headers.get("Host") or "").strip().lower()
                if urlparse(origin).netloc.lower() != host:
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
                    with LOCK:
                        write_cfg(sel)
                    self._json(200, {
                        "ok": True,
                        "selection": sel,
                        "saved": cfg_sig(sel),
                        "banned_cards": count_banned(catalog, sel),
                        "total_cards": sum(len(t["cards"]) for t in catalog),
                    })
                else:
                    with PHONE_LOCK:
                        res = deploy_to_phone(sel, catalog)
                    self._json(200 if res.get("ok") else 502, res)
            elif path == "/api/load_phone":
                with LOCK:
                    catalog = get_catalog()
                with PHONE_LOCK:
                    res = load_from_phone(catalog)
                self._json(200, res)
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
                with PHONE_LOCK:
                    res = deploy_chip_to_phone(sel, chip_catalog, dels)
                self._json(200 if res.get("ok") else 502, res)
            elif path == "/api/res_deploy":
                with LOCK:
                    res_catalog = get_resource_catalog()
                    ops = res_ops_from_raw(body.get("add"), res_catalog)
                with PHONE_LOCK:
                    res = deploy_res_to_phone(ops, res_catalog)
                self._json(200 if res.get("ok") else 502, res)
            elif path == "/api/loadout_refresh":
                with PHONE_LOCK:
                    res = loadout_refresh()
                self._json(200 if res.get("ok") else 502, res)
            elif path == "/api/loadout_deploy":
                order = loadout_ops_from_raw(body, loadout_state_current(None))
                with PHONE_LOCK:
                    res = deploy_loadout_to_phone(order)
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
    ap.add_argument("--lan", action="store_true",
                    help="allow other devices on this Wi-Fi network (pairing key required)")
    args = ap.parse_args()
    # Under pythonw (no console) sys.stdout and sys.stderr are None: give them a sink.
    # (The desktop shortcut runs python.exe hidden with --lan, not pythonw.)
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
    if args.lan:
        if args.host in ("127.0.0.1", "localhost", "::1"):
            args.host = "0.0.0.0"
        elif args.host != "0.0.0.0":
            try:
                hip = ipaddress.ip_address(args.host)
            except ValueError:
                hip = None
            if hip is None or hip.version != 4 or not hip.is_private or hip.is_loopback:
                print("card_ui: --lan needs --host 0.0.0.0 or a private IPv4 address",
                      file=sys.stderr)
                return 2
    elif args.host not in ("127.0.0.1", "localhost", "::1"):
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
    if not RESOURCES_FILE.exists():
        print("card_ui: missing resource catalog: %s (run: python recon/reskb.py --emit)" % RESOURCES_FILE,
              file=sys.stderr)
        return 1
    get_catalog()
    get_chip_catalog()
    get_resource_catalog()
    lan_key = load_or_create_lan_key() if args.lan else None
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    srv.lan_enabled = bool(args.lan)
    srv.lan_key = lan_key
    srv.lan_names = lan_allowed_names(args.host)
    local_url = "http://127.0.0.1:%d/" % args.port
    print("card_ui: serving %s (this computer, Ctrl+C to stop)" % local_url)
    if args.lan:
        ips = local_ipv4_addresses() if args.host == "0.0.0.0" else [args.host]
        if not ips:
            print("card_ui: LAN is on but no private IPv4 address was found", file=sys.stderr)
        for ip in ips:
            print("card_ui: phone/lan link: http://%s:%d/?key=%s" % (ip, args.port, lan_key))
        print("card_ui: pairing key file: %s" % LAN_KEY_FILE)
    if not args.no_browser:
        try:
            webbrowser.open(local_url)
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
