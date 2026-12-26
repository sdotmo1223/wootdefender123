#!/usr/bin/env python3
"""Fake-phone checks for card_ui/server.py (no phone, no real cfg files, stdlib only).

Run from the repo root:
    python mod/flip-all/card_ui/test_server.py
Expected last line: RESULT PASS (NN checks)

Covers: cfg atomic writes, phone status cache (TTL, copy, single flight, fresh read
after an in-flight GET), pending-order guard for resource / chip / loadout orders
(pending, cleared, missing, bad text, adb error), one-call size+sha push check, card
deploy snapshot and src_ok, the role card / shield catalog (kb/skills.json) with owned
ids from the loadout snapshot, and HTTP parallelism (adb outside LOCK, cache hits,
a local POST not blocked by a slow adb GET, 502 on a pending order, GET /api/skills).
"""
import hashlib
import json
import re
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import server  # noqa: E402

passed = 0
failed = 0


def chk(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
        print("PASS", name)
    else:
        failed += 1
        print("FAIL", name, extra)


class FakePhone:
    def __init__(self, serial="fake-serial"):
        self.files = {}
        self.pushes = []
        self.calls = []
        self.serial = serial
        self.src_sha = server.payload_info()[1]
        self.delay = 0.0
        self.fail_cfg_read = False

    def sha(self, name):
        return hashlib.sha256(self.files[name].encode("utf-8")).hexdigest()

    def reset(self, files=None):
        self.files = dict(files or {})
        self.pushes = []
        self.calls = []
        self.delay = 0.0
        self.fail_cfg_read = False

    def shell(self, cmd):
        # Order guard read: missing file gives the marker, a failed read gives rc 1.
        m = re.match(r"^if \[ -f (\S+)/(\S+) \]; then cat (\S+)/(\S+); else echo (\S+); fi$", cmd)
        if m:
            assert m.group(2) == m.group(4), cmd
            name, mark = m.group(2), m.group(5)
            if self.fail_cfg_read:
                return 1, "", "adb: device offline"
            if name in self.files:
                return 0, self.files[name].strip(), ""
            return 0, mark, ""
        m = re.match(r"^cat (\S+)/(\S+) 2>/dev/null$", cmd)
        if m:
            name = m.group(2)
            if name in self.files:
                return 0, self.files[name].strip(), ""
            return 1, "", "No such file"
        m = re.match(r"^tail -n (\d+) (\S+)/(\S+) 2>/dev/null$", cmd)
        if m:
            n, name = int(m.group(1)), m.group(3)
            lines = self.files.get(name, "").splitlines()[-n:]
            return 0, "\n".join(lines), ""
        m = re.match(r"^sha256sum (\S+)/(\S+) 2>/dev/null$", cmd)
        if m:
            name = m.group(2)
            if name == "src.lua":
                return 0, "%s  %s/%s" % (self.src_sha, m.group(1), name), ""
            if name in self.files:
                return 0, "%s  %s/%s" % (self.sha(name), m.group(1), name), ""
            return 1, "", "No such file"
        m = re.match(r"^wc -c (\S+)/(\S+) 2>/dev/null; sha256sum (\S+)/(\S+) 2>/dev/null$", cmd)
        if m:
            d, name = m.group(1), m.group(2)
            assert m.group(4) == name, cmd
            if name == "src.lua":
                psize, psha = server.payload_info()
                return 0, "%d %s/%s\n%s  %s/%s" % (psize, d, name, psha, d, name), ""
            if name not in self.files:
                return 1, "", "No such file"
            data = self.files[name].encode("utf-8")
            return 0, "%d %s/%s\n%s  %s/%s" % (
                len(data), d, name, hashlib.sha256(data).hexdigest(), d, name), ""
        raise AssertionError("unexpected shell cmd: " + cmd)

    def adb_run(self, adb, *args, timeout=20):
        self.calls.append(args)
        if self.delay:
            time.sleep(self.delay)
        if args == ("devices",):
            return 0, "List of devices attached\n%s\tdevice\n" % self.serial, ""
        if len(args) < 3 or args[0] != "-s" or args[1] != self.serial:
            raise AssertionError("unexpected adb args: %r" % (args,))
        what = args[2]
        if what == "push":
            local, remote = args[3], args[4]
            name = remote.rsplit("/", 1)[1]
            data = Path(local).read_bytes()
            self.files[name] = data.decode("utf-8")
            self.pushes.append((name, self.files[name]))
            return 0, "1 file pushed", ""
        if what == "shell":
            return self.shell(args[3])
        raise AssertionError("unexpected adb args: %r" % (args,))

    def count_shell(self, needle):
        return sum(1 for a in self.calls if len(a) == 4 and a[2] == "shell" and needle in a[3])

    def count_wc_combined(self, name=None):
        return sum(1 for a in self.calls if len(a) == 4 and a[2] == "shell"
                   and "wc -c" in a[3] and "sha256sum" in a[3]
                   and (name is None or name in a[3]))


tmpdir = Path(tempfile.mkdtemp(prefix="card_ui_test_"))
phone = FakePhone()
server.find_adb = lambda: "adb-fake"
server.device_serial = lambda adb: (phone.serial, "")
server.adb_run = phone.adb_run
server.CFG_FILE = tmpdir / "cardfilter.cfg"
server.CHIP_CFG_FILE = tmpdir / "chipfilter.cfg"
res_cat = server.get_resource_catalog()
chip_cat = server.get_chip_catalog()
cat = server.get_catalog()
res_ops = [{"id": 10001, "qty": 1000}]
chip_sel = {"chip": 3440025}
loadout_order = server.loadout_ops_from_raw(
    {"g": 1, "chips": [{"part": 6, "slot": 5, "id": 3461101}]})

try:
    # ---------- server socket timeout ----------
    chk("Handler.timeout is 30 s", server.Handler.timeout == 30, server.Handler.timeout)

    # ---------- atomic cfg writes ----------
    text = server.write_cfg({"trees": [2, 4], "cards": [101]})
    chk("write_cfg content", "trees=2,4" in text and "cards=101" in text
        and server.CFG_FILE.read_text(encoding="utf-8") == text)
    chk("write_cfg leaves no .tmp", not (tmpdir / "cardfilter.cfg.tmp").exists())
    ctext = server.write_chip_cfg({"chip": 0})
    chk("write_chip_cfg content", "chip=0" in ctext
        and server.CHIP_CFG_FILE.read_text(encoding="utf-8") == ctext)
    chk("write_chip_cfg leaves no .tmp", not (tmpdir / "chipfilter.cfg.tmp").exists())

    # ---------- phone status cache ----------
    gets = {"n": 0}

    def counter_fetch():
        gets["n"] += 1
        return {"n": gets["n"], "nested": {"a": gets["n"]}}

    server.phone_cache_clear()
    a = server.cached_phone("t", counter_fetch)
    a["nested"]["a"] = 999
    b = server.cached_phone("t", counter_fetch)
    chk("cache hit within TTL", gets["n"] == 1 and b["n"] == 1)
    chk("cache returns a copy", b["nested"]["a"] == 1)
    c = server.cached_phone("t", counter_fetch, fresh=True)
    chk("fresh=True bypasses cache", gets["n"] == 2 and c["n"] == 2)
    old_ttl = server.PHONE_TTL
    server.PHONE_TTL = 0.05
    server.phone_cache_clear("t")
    server.cached_phone("t", counter_fetch)
    time.sleep(0.08)
    d = server.cached_phone("t", counter_fetch)
    chk("cache expires after TTL", gets["n"] == 4 and d["n"] == 4)
    server.PHONE_TTL = old_ttl

    sf = {"n": 0}
    sf_lock = threading.Lock()

    def slow_fetch():
        time.sleep(0.2)
        with sf_lock:
            sf["n"] += 1
            return {"v": sf["n"]}

    server.phone_cache_clear()
    got = []
    threads = [threading.Thread(target=lambda: got.append(server.cached_phone("sf", slow_fetch)))
               for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    chk("same-kind single flight", sf["n"] == 1 and len(got) == 3
        and all(g["v"] == 1 for g in got), sf)

    # A GET fetch that is already running must not make the next fresh read return old data.
    server.phone_cache_clear()
    old_state = {"connected": True, "v": "old"}

    def running_get():
        time.sleep(0.25)
        return dict(old_state)

    out = []
    t = threading.Thread(target=lambda: out.append(server.cached_phone("race", running_get)))
    t.start()
    time.sleep(0.05)
    fresh = server.cached_phone("race", lambda: {"connected": True, "v": "new"}, fresh=True)
    t.join()
    after = server.cached_phone("race", lambda: {"connected": True, "v": "unexpected"})
    chk("fresh read waits for in-flight fetch and refetches", fresh["v"] == "new" and out[0]["v"] == "old", fresh)
    chk("in-flight old fetch does not stay in the cache", after["v"] == "new", after)

    # ---------- resource pending guard ----------
    phone.reset({"resgrant.cfg": "add=10001:500\n"})
    r = server.deploy_res_to_phone(res_ops, res_cat)
    chk("res deploy refused while pending", r["ok"] is False and "already pending" in r["error"]
        and not phone.pushes, r)

    phone.reset({"resgrant.cfg": "not a cfg\n"})
    r = server.deploy_res_to_phone(res_ops, res_cat)
    chk("res deploy refused when text is bad", r["ok"] is False and "could not be read" in r["error"]
        and not phone.pushes, r)

    phone.reset({"resgrant.cfg": "add=10001:500\n"})
    phone.fail_cfg_read = True
    r = server.deploy_res_to_phone(res_ops, res_cat)
    chk("res deploy refused on adb read error", r["ok"] is False and "could not be read" in r["error"]
        and not phone.pushes, r)

    phone.reset({"resgrant.cfg": "# cleared\nadd=\n"})
    r = server.deploy_res_to_phone(res_ops, res_cat)
    chk("res deploy after cleared cfg ok", r["ok"] is True and phone.pushes
        and phone.pushes[0][0] == "resgrant.cfg", r)
    chk("res order text pushed", phone.pushes and "add=10001:1000" in phone.pushes[0][1])
    chk("res response phone_ops pending", r.get("phone", {}).get("phone_ops") == res_ops, r.get("phone"))
    chk("res size+sha in one adb call", phone.count_wc_combined("resgrant.cfg") == 1
        and not any(len(x) == 4 and x[2] == "shell" and x[3].startswith("sha256sum %s/resgrant.cfg" % server.FILES_DIR)
                    for x in phone.calls))
    cached = server.cached_phone("res", server.res_phone_status)
    chk("res status cached after deploy", cached.get("phone_ops") == res_ops)

    phone.reset()
    r = server.deploy_res_to_phone(res_ops, res_cat)
    chk("res deploy with no phone cfg ok", r["ok"] is True and phone.pushes, r)

    # ---------- chip pending guard ----------
    phone.reset({"chipfilter.cfg": "del=3710012\nchip=3440025\n"})
    before_pick = server.CHIP_CFG_FILE.read_text(encoding="utf-8")
    r = server.deploy_chip_to_phone(chip_sel, chip_cat, [])
    chk("chip deploy refused while pending", r["ok"] is False and "already pending" in r["error"]
        and not phone.pushes, r)
    chk("local chip pick unchanged after refusal",
        server.CHIP_CFG_FILE.read_text(encoding="utf-8") == before_pick)

    phone.reset({"chipfilter.cfg": "chip=abc\n"})
    r = server.deploy_chip_to_phone(chip_sel, chip_cat, [])
    chk("chip deploy refused when text is bad", r["ok"] is False and "could not be read" in r["error"]
        and not phone.pushes, r)

    phone.reset({"chipfilter.cfg": "chip=3440025\n"})
    phone.fail_cfg_read = True
    r = server.deploy_chip_to_phone(chip_sel, chip_cat, [])
    chk("chip deploy refused on adb read error", r["ok"] is False and "could not be read" in r["error"]
        and not phone.pushes, r)

    phone.reset({"chipfilter.cfg": "# cleared\nchip=0\n"})
    r = server.deploy_chip_to_phone(chip_sel, chip_cat, [3710012])
    chk("chip deploy after cleared cfg ok", r["ok"] is True and phone.pushes
        and "del=3710012" in phone.pushes[0][1] and "chip=3440025" in phone.pushes[0][1], r)
    chk("chip order text pushed", phone.pushes and phone.pushes[0][0] == "chipfilter.cfg")
    chk("chip local pick cleared after send",
        "chip=0" in server.CHIP_CFG_FILE.read_text(encoding="utf-8"))
    chk("chip response selection cleared", r.get("selection") == {"chip": 0}, r.get("selection"))
    chk("chip response phone pending",
        r.get("phone", {}).get("phone_del") == [3710012]
        and r.get("phone", {}).get("phone_chip") == 3440025, r.get("phone"))
    chk("chip size+sha in one adb call", phone.count_wc_combined("chipfilter.cfg") == 1)

    # ---------- loadout pending guard ----------
    phone.reset({"loadout.cfg": "g=2\nops=1\nchip=1|2|3231001\n"})
    r = server.deploy_loadout_to_phone(loadout_order)
    chk("loadout deploy refused while pending", r["ok"] is False and "already pending" in r["error"]
        and not phone.pushes, r)

    phone.reset({"loadout.cfg": "nothing useful\n"})
    r = server.deploy_loadout_to_phone(loadout_order)
    chk("loadout deploy refused when text is bad", r["ok"] is False and "could not be read" in r["error"]
        and not phone.pushes, r)

    phone.reset({"loadout.cfg": "g=2\nops=1\n"})
    phone.fail_cfg_read = True
    r = server.deploy_loadout_to_phone(loadout_order)
    chk("loadout deploy refused on adb read error", r["ok"] is False and "could not be read" in r["error"]
        and not phone.pushes, r)

    phone.reset({"loadout.cfg": "# cleared by patch V6.32 (done)\nops=0\n"})
    r = server.deploy_loadout_to_phone(loadout_order)
    chk("loadout deploy after cleared cfg ok", r["ok"] is True and phone.pushes
        and "g=1" in phone.pushes[0][1] and "chip=6|5|3461101" in phone.pushes[0][1], r)
    chk("loadout size+sha in one adb call", phone.count_wc_combined("loadout.cfg") == 1)
    chk("loadout response phone_ops pending", r.get("phone", {}).get("phone_ops") == 1, r.get("phone"))

    # ---------- card deploy + fresh response after an in-flight GET ----------
    phone.reset({"cardfilter.cfg": "trees=3\ncards=\n"})
    r = server.deploy_to_phone({"trees": [2], "cards": [101]}, cat)
    chk("card deploy ok", r["ok"] is True and phone.pushes
        and phone.pushes[0][0] == "cardfilter.cfg", r)
    chk("card deploy pushes snapshot",
        phone.pushes and phone.pushes[0][1] == server.CFG_FILE.read_text(encoding="utf-8"))
    chk("card deploy removes push tmp", not (tmpdir / "cardfilter.cfg.push.tmp").exists())
    chk("card deploy size+sha in one adb call", phone.count_wc_combined("cardfilter.cfg") == 1)
    chk("card response src_ok and matches", r.get("phone", {}).get("src_ok") is True
        and r.get("phone", {}).get("cfg_matches") is True
        and r.get("phone", {}).get("cfg_sel") == {"trees": [2], "cards": [101]}, r.get("phone"))

    phone.reset({"cardfilter.cfg": "trees=3\ncards=\n"})
    server.phone_cache_clear()
    slow_old = {"connected": True, "src": 207569, "src_sha": phone.src_sha, "src_ok": True,
                "cfg_sel": {"trees": [3], "cards": []}, "cfg_matches": False, "last_log": None}

    def old_get_fetch():
        time.sleep(0.3)
        return dict(slow_old)

    old_out = []
    t = threading.Thread(target=lambda: old_out.append(server.cached_phone("cards", old_get_fetch)))
    t.start()
    time.sleep(0.05)
    r = server.deploy_to_phone({"trees": [5], "cards": []}, cat)
    t.join()
    chk("card deploy response fresh while a GET is in flight",
        r["ok"] is True and r["phone"].get("cfg_sel") == {"trees": [5], "cards": []}
        and r["phone"].get("cfg_matches") is True, r.get("phone"))
    after = server.build_state(cat, {"trees": [5], "cards": []})["phone"]
    chk("card cache fresh after the in-flight GET",
        after.get("cfg_sel") == {"trees": [5], "cards": []}
        and after.get("cfg_matches") is True, after)

    phone.reset({"cardfilter.cfg": "trees=2,4\ncards=\n"})
    server.cached_phone("cards", lambda: dict(slow_old), fresh=True)
    r = server.load_from_phone(cat)
    chk("load_phone response fresh over a warm cache",
        r.get("phone", {}).get("cfg_sel") == {"trees": [2, 4], "cards": []}
        and r.get("phone", {}).get("cfg_matches") is True
        and r.get("selection") == {"trees": [2, 4], "cards": []}, r.get("phone"))

    # ---------- role cards & shields catalog ----------
    skill_cat = server.get_skill_catalog()
    sitems = skill_cat["items"]
    srole = [it for it in sitems if it["type"] == "role"]
    sdome = [it for it in sitems if it["type"] == "dome"]
    chk("skill catalog 29 role cards, 13 shields", len(srole) == 29 and len(sdome) == 13,
        (len(srole), len(sdome)))
    chk("skill catalog 26 role skill cards, 11 shield skills",
        sum(1 for it in srole if it["skill"]) == 26 and sum(1 for it in sdome if it["skill"]) == 11,
        (sum(1 for it in srole if it["skill"]), sum(1 for it in sdome if it["skill"])))
    noskill = sorted(it["id"] for it in sitems if not it["skill"])
    chk("skill catalog no-skill entries", noskill == [120001, 120002, 120101, 140101, 140102], noskill)
    defaults = sorted(it["id"] for it in sitems if it.get("default"))
    chk("skill catalog defaults X3 and Energy Shield", defaults == [120101, 140101], defaults)
    iron = next(it for it in sitems if it["id"] == 120201)
    chk("skill item Iron Mecha fields", iron["name"] == "Iron Mecha" and iron["weapon"] == 2
        and iron["weapon_name"] == "Beam" and iron["q"] == 5 and iron["gen"] == 1
        and iron["vals"] == [[1, 2, 3, 4, 5]] and "{0}" in iron["desc"], iron)
    overlord = next(it for it in sitems if it["id"] == 140701)
    chk("skill item Overlord Shield fields", overlord["type"] == "dome" and overlord["hp"] == 600
        and overlord["vals"] == [[20, 30, 40, 50, 60]], overlord)
    chk("skill items unique ids and req targets exist",
        len({it["id"] for it in sitems}) == len(sitems)
        and all(it["req"] == 0 or any(x["id"] == it["req"] for x in sitems) for it in sitems))
    chk("skill catalog text is clean and every placeholder has a value list",
        all("<" not in it["name"] and "<" not in it["desc"] for it in sitems)
        and all(sorted(set(int(n) for n in re.findall(r"\{(\d+)\}", it["desc"])))
                == list(range(len(it["vals"]))) for it in sitems),
        [it["id"] for it in sitems
         if sorted(set(int(n) for n in re.findall(r"\{(\d+)\}", it["desc"]))) != list(range(len(it["vals"])))])
    chk("skill catalog 5 level values, link text kept, shield bonus fields",
        all(len(lst) == 5 for it in sitems for lst in it["vals"])
        and "[Bond Effect]" in next(it for it in sitems if it["id"] == 120903)["desc"]
        and "[Paralyze]" in next(it for it in sitems if it["id"] == 141201)["desc"]
        and [(it["id"], it["hp_pct"]) for it in sdome if it["hp_pct"]] == [(140102, 10)]
        and all(it["hp"] > 0 and it["hp_pct"] == 0
                for it in sdome if it["id"] not in (140101, 140102)))

    lstate = server.parse_loadout_state(
        "LD STATE | v=1 | t=2026-12-26 10:00:00 | cur=1 | unlocked=1 | token=abc | askill=2\n"
        "askill=role|120201|2|5|Iron Mecha|202\n"
        "askill=dome|140701|100|6|Overlord Shield|0\n"
        "end=1\n")
    chk("loadout state sample parses askills", lstate is not None and len(lstate["askills"]) == 2, lstate)
    bs = server.build_skill_state(skill_cat, {"connected": True}, lstate)
    chk("skill state owned from askill lines", bs["owned"].get("role") == [120201]
        and bs["owned"].get("dome") == [140701] and bs["state"]["token"] == "abc", bs.get("owned"))
    bs0 = server.build_skill_state(skill_cat, {"connected": False}, None)
    chk("skill state with no snapshot has empty owned", bs0["owned"] == {"role": [], "dome": []}
        and bs0["state"] is None, bs0.get("owned"))
    bs_np = server.build_skill_state(skill_cat)
    chk("skill state without phone has no phone key",
        "phone" not in bs_np and bs_np["owned"] == {"role": [], "dome": []}
        and bs_np["state"] is None and bs_np["payload_size"] > 0 and len(bs_np["payload_sha"]) == 64
        and bs_np["state_name"] == "loadout_state.txt")
    lstate2 = server.parse_loadout_state(
        "LD STATE | v=1 | t=2026-12-26 10:00:00 | cur=1 | unlocked=1 | token=abc | askill=5\n"
        "askill=role|120201|2|5|Iron Mecha|202\n"
        "askill=role|120201|2|5|Iron Mecha|202\n"
        "askill=core|120101|2|4|Core X|0\n"
        "askill=ranger|19|0|0|Some Ranger|0\n"
        "askill=dome|140701|100|6|Overlord Shield|0\n"
        "end=1\n")
    bs2 = server.build_skill_state(skill_cat, {"connected": True}, lstate2)
    chk("skill state owned keeps only role and dome ids once",
        bs2["owned"] == {"role": [120201], "dome": [140701]}, bs2.get("owned"))

    orig_skills = server.SKILLS_FILE

    def skill_load_error(mutate):
        raw = json.loads(orig_skills.read_text(encoding="utf-8"))
        bad = json.loads(json.dumps(raw))
        mutate(bad)
        badf = tmpdir / "skills_bad.json"
        badf.write_text(json.dumps(bad), encoding="utf-8")
        server.SKILLS_FILE = badf
        try:
            server.load_skill_catalog()
        except ValueError as e:
            return str(e)
        return None

    try:
        def sitem(bad, sid):
            return next(it for it in bad["items"] if it["id"] == sid)

        bad_cases = [
            ("bad quality refused", lambda b: sitem(b, 120201).update(q=9), "quality"),
            ("missing base card refused",
             lambda b: b.update(items=[it for it in b["items"] if it["id"] != 120201]),
             "unknown card"),
            ("duplicate id refused",
             lambda b: b["items"].append(dict(sitem(b, 120201))), "duplicate skill item id"),
            ("unknown type refused",
             lambda b: sitem(b, 120201).update(type="core"), "unknown type"),
            ("skill card with no values refused",
             lambda b: sitem(b, 120201).update(vals=[]), "no text or values"),
            ("no-skill item with values refused",
             lambda b: sitem(b, 120101).update(vals=[[1, 2, 3, 4, 5]]), "not a skill card"),
            ("placeholder with no value list refused",
             lambda b: sitem(b, 120201).update(desc=sitem(b, 120201)["desc"] + " {1}"),
             "needs {1}"),
            ("bad generation refused", lambda b: sitem(b, 120201).update(gen=4), "generation"),
            ("dome bonus missing refused", lambda b: sitem(b, 140701).update(hp_pct=-1),
             "bad hp_pct"),
        ]
        for label, mutate, needle in bad_cases:
            err = skill_load_error(mutate)
            chk("skill catalog " + label, err is not None and needle in err, err)
    finally:
        server.SKILLS_FILE = orig_skills

    # ---------- HTTP: adb outside LOCK, cache, pending order 502 ----------
    phone.reset()
    phone.delay = 0.1
    server.phone_cache_clear()
    srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    srv.lan_enabled = False
    srv.lan_key = None
    srv.lan_names = {"127.0.0.1", "localhost"}
    orig_log = server.Handler.log_message
    server.Handler.log_message = lambda *a, **k: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    BASE = "http://127.0.0.1:%d" % srv.server_address[1]

    def get(path):
        t0 = time.monotonic()
        with urllib.request.urlopen(BASE + path, timeout=20) as resp:
            return resp.status, json.loads(resp.read()), time.monotonic() - t0

    def post(path, obj):
        t0 = time.monotonic()
        req = urllib.request.Request(BASE + path, data=json.dumps(obj).encode("utf-8"),
                                     headers={"Content-Type": "application/json", "Origin": BASE},
                                     method="POST")
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.status, json.loads(resp.read()), time.monotonic() - t0
        except urllib.error.HTTPError as e:
            body = e.read()
            return e.code, json.loads(body), time.monotonic() - t0

    try:
        wall = {}

        def timed_get(name, path):
            wall[name] = get(path)

        th1 = threading.Thread(target=timed_get, args=("chips", "/api/chips"))
        th2 = threading.Thread(target=timed_get, args=("res", "/api/resources"))
        t0 = time.monotonic()
        th1.start()
        th2.start()
        th1.join()
        th2.join()
        par = time.monotonic() - t0
        chk("parallel GET chips/res both 200", wall["chips"][0] == 200 and wall["res"][0] == 200, wall)
        chk("parallel GET faster than the serial sum",
            par < wall["chips"][2] + wall["res"][2] - 0.15,
            "par=%.2f chips=%.2f res=%.2f" % (par, wall["chips"][2], wall["res"][2]))

        st, d, dt = get("/api/chips")
        chk("repeat GET /api/chips served from cache",
            st == 200 and d["ok"] and dt < server.PHONE_TTL, "dt=%.3f" % dt)

        time.sleep(server.PHONE_TTL + 0.05)
        phone.delay = 0.5
        got = {}
        th3 = threading.Thread(target=lambda: got.setdefault("chips", get("/api/chips")))
        th3.start()
        time.sleep(0.1)
        st, d, dt = post("/api/selection", {"trees": [2, 4], "cards": []})
        chk("POST /api/selection not blocked by a slow adb GET",
            st == 200 and d["ok"] and dt < 0.4, "dt=%.3f" % dt)
        th3.join()
        chk("slow GET /api/chips completed",
            got["chips"][0] == 200 and got["chips"][2] >= 0.4, got["chips"][2])
        st, d, dt = post("/api/chip_selection", {"chip": 0})
        chk("POST /api/chip_selection ok", st == 200 and d["ok"] and dt < 0.4, "dt=%.3f" % dt)

        phone.delay = 0.0
        phone.reset({"resgrant.cfg": "add=10001:500\n"})
        st, d, dt = post("/api/res_deploy", {"add": [{"id": 10001, "qty": 1000}]})
        chk("HTTP res order refused 502 while pending",
            st == 502 and d["ok"] is False and "already pending" in d["error"] and not phone.pushes,
            (st, d))
        phone.reset({"chipfilter.cfg": "chip=3440025\n"})
        st, d, dt = post("/api/chip_deploy", {"chip": 3440025})
        chk("HTTP chip order refused 502 while pending",
            st == 502 and d["ok"] is False and "already pending" in d["error"] and not phone.pushes,
            (st, d))
        st, d, dt = post("/api/res_deploy", {"add": []})
        chk("HTTP bad order still 400", st == 400 and d["ok"] is False, (st, d))
        phone.delay = 0.0
        phone.reset({"loadout_state.txt": "LD STATE | v=1 | t=2026-12-26 10:00:00 | cur=1 | unlocked=1 "
                      "| token=abc | askill=1\naskill=role|120201|2|5|Iron Mecha|202\nend=1\n"})
        server._LOADOUT_STATE = None
        server.phone_cache_clear("loadouts")
        st, d, dt = get("/api/skills")
        chk("GET /api/skills 200 with owned role skill", st == 200 and d["ok"]
            and d["owned"]["role"] == [120201] and d["owned"]["dome"] == []
            and len(d["items"]) == 42 and d.get("phone", {}).get("connected") is True,
            (st, d.get("owned")))
        chk("GET /api/skills types role and dome",
            [t["id"] for t in d.get("types", [])] == ["role", "dome"])
        chk("GET /api/skills state header", (d.get("state") or {}).get("token") == "abc"
            and (d.get("state") or {}).get("t") == "2026-12-26 10:00:00", d.get("state"))
        phone.reset({})
        server._LOADOUT_STATE = None
        server.phone_cache_clear("loadouts")
        st, d, dt = get("/api/skills")
        chk("GET /api/skills with no snapshot: empty owned, null state", st == 200 and d["ok"]
            and d["owned"] == {"role": [], "dome": []} and d["state"] is None
            and d.get("phone", {}).get("connected") is True and len(d["items"]) == 42,
            (st, d.get("owned"), d.get("state")))
        st, d, dt = get("/api/state")
        chk("GET /api/state 200 ok", st == 200 and d["ok"] and "trees" in d, (st, d.get("ok")))
    finally:
        srv.shutdown()
        srv.server_close()
        server.Handler.log_message = orig_log
finally:
    shutil.rmtree(tmpdir, ignore_errors=True)

print("RESULT %s (%d checks, %d failed)" % ("PASS" if not failed else "FAIL", passed + failed, failed))
sys.exit(1 if failed else 0)
