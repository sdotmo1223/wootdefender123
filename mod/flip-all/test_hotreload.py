"""Headless test of the V6.30 hot reload (V6.26 core; no phone, no game files).

Run from the repo root with lupa:
    uv run --no-project --python 3.13 --with lupa python mod/flip-all/test_hotreload.py

Loads the real mod chunk in a mock game environment and checks:
  - cold boot: generation 1, markers V6.30, "hook ready V6.30 src=N gen=1",
    "hr armed V6.30 gen=1"; the boot lever encodes src.lua and plants <owner>.bin
  - without reload.flag every openPanel / requireLua / save call passes once to the game
  - reload via openPanel: push a new src.lua (V6.31, same byte size) + reload.flag; the
    flag is removed, HR START + HR OK gen=1->2 are logged, the new chunk is active, the
    triggering openPanel call still opens the panel exactly once and gets the NEW wrapper
    (V6.31 markers), the old wrapper chain is a pass-through (no double open or require),
    and the same-size new craft is planted into <owner>.bin
  - reload via requireLua: HR OK gen=2->3, one stock require per call
  - syntax error: HR ERR where=parse, flag removed, old generation stays active
  - missing src.lua: HR ERR where=src, flag removed, old generation stays active
  - runtime error after the new chunk took a generation: HR ROLLBACK active=3
    failed_gen=4, the old generation acts again (openPanel still wraps), and the old
    craft is restored into <owner>.bin and self_craft.bin
  - retry after rollback: HR OK gen=3->5 (the failed generation number is never reused)
  - reload.flag that cannot be removed: HR ERR where=flag once, no reload, no loop; after
    os.remove works again the next hook call reloads (HR OK gen=5->6)
  - valid Lua source without the hot-reload core: HR ERR where=policy, old generation stays
  - reload triggered from inside BattleRougePool:randomCardsInPool (the live pool instance is
    wrapped again by the new chunk): HR OK gen=6->7, the triggering draw is delegated to the
    new wrapper and comes back filtered (no banned id 4, one CF ROLL with pool=4 cut=1 bad=0)
  - reload triggered by openPanel: the triggering call runs the NEW wrapper body (the probe
    source logs "openBody V6.33 | n=Probe1"), HR OK gen=7->8
  - final: the newest chunk's hooks run once per call; 7 HR START, 6 HR OK, 1 HR ROLLBACK, 4 HR ERR
"""
import os
import sys
import tempfile
from pathlib import Path

from lupa import LuaRuntime

HERE = Path(__file__).resolve().parent
SRC = HERE / "patch_flipall_v5.lua"
UID_NAME = "WdvH9kPI3chicIEScSYNIggWAGi2.bin"
TMP = os.environ.get("HR_TEST_DIR") or tempfile.mkdtemp(prefix="hr_test_")
os.makedirs(TMP, exist_ok=True)
for f in ("reveal.log", "elite_monitor.log", "ad_skip.log", "speedup.log",
          "cardfilter.log", "hotreload.log", "reload.flag", "src.lua", "self_craft.bin",
          UID_NAME):
    p = os.path.join(TMP, f)
    if os.path.exists(p):
        os.remove(p)

base = SRC.read_text(encoding="utf-8")
base_len = len(base.encode("utf-8"))
variant = base.replace("V6.30", "V6.31")
assert variant != base and len(variant.encode("utf-8")) == base_len, "variant must keep the byte size"
# runtime error variant: takes a generation, installs its hooks, plants its craft, then throws
# just before the final "hook ready" line (longer than base, so its craft differs in size)
err_marker = 'error("boom-hot") -- rollback test pad 0123456789\nlog("hook ready V6.32 src="'
runtime_err = variant.replace("V6.31", "V6.32").replace('log("hook ready V6.32 src="', err_marker)
assert 'error("boom-hot")' in runtime_err and len(runtime_err) > base_len
syntax_err = "local oops = ((((\n"

LUA_SETUP = r"""
UnityEngine = { Application = { persistentDataPath = TMPDIR } }
G = { opens = 0, req = 0, saves = 0, lastOpen = nil, lastReq = nil }
UIManager = { panels = {} }
function UIManager.openPanel(name, ...)
  local id = type(name) == "table" and name.id or tostring(name)
  G.opens = G.opens + 1
  G.lastOpen = id
  return { id = id, __cname = id }
end
function requireLua(name, ...)
  G.req = G.req + 1
  G.lastReq = tostring(name)
  if name == "BattleRougePool" then return PoolClass end
  return { name = name }
end
C = {}
function C:saveGameDataToLocal(...)
  G.saves = G.saves + 1
  return "saved"
end
-- card draw mock (T9): ids 1, 3, 4, 5; id 4 is banned (Thunder Core) and id 2 (Beam)
-- is left out so the mock can fill a 3-card hand; G.rnd makes the pick vary
PoolClass = {}
PoolClass.__index = PoolClass
function PoolClass:randomCardsInPool(n)
  local ids, weights = { 1, 3, 4, 5 }, { [1] = 1, [3] = 1, [4] = 1, [5] = 1 }
  local out = {}
  for i = 1, n do out[i] = self:dropFromGroup(ids, weights) end
  return out
end
function PoolClass:dropFromGroup(ids, weights)
  local total = 0
  for i = 1, #ids do total = total + (weights[ids[i]] or 0) end
  if total <= 0 then return nil end
  local r = (G.rnd or 0) % total + 1
  G.rnd = (G.rnd or 0) + 1
  local acc = 0
  for i = 1, #ids do
    acc = acc + (weights[ids[i]] or 0)
    if r <= acc then return ids[i] end
  end
end
PoolInst = setmetatable({}, PoolClass)
BattleCore = { _msId = 10001, _lastRougeSelectType = 1, _lv = function() return 7 end,
  _playerSelf = { _battleRouge = { _pool = PoolInst } } }
lc = { encodeString = function(s) return "ENC[" .. #s .. "]" end }
SAVED_REMOVE = nil
"""

lua = LuaRuntime(unpack_returned_tuples=True)


def write(name, text):
    Path(TMP, name).write_text(text, encoding="utf-8", newline="")


def read_log(name):
    p = os.path.join(TMP, name)
    if not os.path.exists(p):
        return []
    return Path(p).read_text(encoding="utf-8").splitlines()


def flag_path():
    return os.path.join(TMP, "reload.flag")


def craft(name):
    p = os.path.join(TMP, name)
    return Path(p).read_text(encoding="utf-8") if os.path.exists(p) else None


def n(call):
    return int(lua.eval(call))


write(UID_NAME, "OLD")
write("src.lua", base)
lua.execute("TMPDIR = %r" % TMP.replace("\\", "/"))
lua.execute(LUA_SETUP)
lua.execute(base)

g = lua.globals()
G = g.G
ok = True


def check(label, cond, detail=""):
    global ok
    print(("PASS" if cond else "FAIL"), label, detail if not cond else "")
    ok = ok and cond


def has(lines, needle):
    return any(needle in l for l in lines)


ENC_BASE = "ENC[%d]" % base_len
ENC_VAR = "ENC[%d]" % len(variant.encode("utf-8"))

rev = read_log("reveal.log")
hrl = read_log("hotreload.log")

# ---------------- cold boot (generation 1) ----------------
check("boot markers V6.30: openPanel/hook ready/hr armed/save-writer",
      has(rev, "openPanel wrapped V6.30") and has(rev, "save-writer wrapped V6.30")
      and ("hook ready V6.30 src=%d gen=1" % base_len) in rev
      and ("hr armed V6.30 gen=1") in rev, str(rev[:12]))
check("boot generation state: __RV_GEN=1 __RV_ACTIVE=1",
      n("_G.__RV_GEN") == 1 and n("_G.__RV_ACTIVE") == 1,
      "%r/%r" % (n("_G.__RV_GEN"), n("_G.__RV_ACTIVE")))
check("boot lever: self_craft.bin and uid hold ENC[len(src)], re-planted (was 3)",
      craft("self_craft.bin") == ENC_BASE and craft(UID_NAME) == ENC_BASE
      and has(rev, "lever re-planted (was 3)"), "%r %r" % (craft("self_craft.bin"), craft(UID_NAME)))
check("no hotreload.log lines without a reload", len(hrl) == 0, str(hrl))

# ---------------- no flag: one stock call per hook ----------------
lua.execute("UIManager.openPanel('Home'); requireLua('ModA'); C:saveGameDataToLocal()")
check("no flag: openPanel x1, requireLua x1, save x1 (no double)",
      int(G.opens) == 1 and int(G.req) == 1 and G.saves == 1 and G.lastOpen == "Home",
      "opens=%r req=%r saves=%r" % (int(G.opens), int(G.req), G.saves))
check("no flag: still generation 1 and no HR lines", n("_G.__RV_ACTIVE") == 1
      and len(read_log("hotreload.log")) == 0)

# ---------------- T1: valid reload (V6.31) triggered by openPanel ----------------
write("src.lua", variant)
write("reload.flag", "go")
lua.execute("G.opens0 = G.opens; UIManager.openPanel('Shop2')")
rev = read_log("reveal.log")
hrl = read_log("hotreload.log")
start2 = [l for l in hrl if l.startswith("HR START | active=1 | next_gen=2 | ")]
ok2 = [l for l in hrl if l.startswith("HR OK | gen=1->2 | ")]
check("T1 openPanel trigger: flag removed, HR START next_gen=2 and HR OK gen=1->2",
      not os.path.exists(flag_path()) and len(start2) == 1 and len(ok2) == 1
      and ("src=%dB" % base_len) in start2[0],
      "flag=%r hr=%r" % (os.path.exists(flag_path()), hrl))
check("T1 generation state: __RV_GEN=2 __RV_ACTIVE=2",
      n("_G.__RV_GEN") == 2 and n("_G.__RV_ACTIVE") == 2,
      "%r/%r" % (n("_G.__RV_GEN"), n("_G.__RV_ACTIVE")))
check("T1 triggering openPanel still opened the panel exactly once (Shop2)",
      int(G.opens) - int(lua.eval("G.opens0")) == 1 and G.lastOpen == "Shop2",
      "delta=%r last=%r" % (int(G.opens) - int(lua.eval("G.opens0")), G.lastOpen))
check("T1 new chunk markers: hook ready V6.31 gen=2, hr armed gen=2, openPanel wrapped V6.31",
      ("hook ready V6.31 src=%d gen=2" % base_len) in rev
      and "hr armed V6.31 gen=2" in rev and has(rev, "openPanel wrapped V6.31"),
      str(rev[-12:]))
check("T1 same-size new craft planted once: hot craft planted len=%d" % len(ENC_VAR),
      has(rev, "hot craft planted len=%d" % len(ENC_VAR))
      and craft(UID_NAME) == ENC_VAR and craft("self_craft.bin") == ENC_VAR,
      "%r %r" % (craft(UID_NAME), craft("self_craft.bin")))
check("T1 HR OK also copied to reveal.log", has(rev, "HR OK | gen=1->2 | "))

# ---------------- after reload: old wrappers are pass-throughs ----------------
lua.execute("G.opens0 = G.opens; G.req0 = G.req; G.saves0 = G.saves;"
            " UIManager.openPanel('Home2'); requireLua('ModB'); C:saveGameDataToLocal()")
check("after reload: openPanel x1, requireLua x1, save x1 (old layers do not double-run)",
      int(G.opens) - int(lua.eval("G.opens0")) == 1
      and int(G.req) - int(lua.eval("G.req0")) == 1
      and G.saves - int(lua.eval("G.saves0")) == 1 and G.lastReq == "ModB",
      "opens=%r req=%r saves=%r" % (int(G.opens) - int(lua.eval("G.opens0")),
                                    int(G.req) - int(lua.eval("G.req0")),
                                    G.saves - int(lua.eval("G.saves0"))))
check("after reload: no extra HR lines", len(read_log("hotreload.log")) == len(hrl))

# ---------------- T2: valid reload triggered by requireLua ----------------
before = len(read_log("hotreload.log"))
write("src.lua", variant)
write("reload.flag", "go")
lua.execute("G.req0 = G.req; requireLua('ModC')")
hrl = read_log("hotreload.log")
check("T2 requireLua trigger: HR OK gen=2->3, flag removed, one stock require",
      len(hrl) == before + 2 and hrl[-1].startswith("HR OK | gen=2->3 | ")
      and not os.path.exists(flag_path()) and int(G.req) - int(lua.eval("G.req0")) == 1
      and n("_G.__RV_ACTIVE") == 3,
      "%r reqDelta=%r" % (hrl[before:], int(G.req) - int(lua.eval("G.req0"))))
rev = read_log("reveal.log")
check("T2 new chunk active: hook ready V6.31 gen=3",
      ("hook ready V6.31 src=%d gen=3" % base_len) in rev, str(rev[-8:]))

# ---------------- T3: syntax error -> old generation stays ----------------
before = len(read_log("hotreload.log"))
write("src.lua", syntax_err)
write("reload.flag", "go")
lua.execute("G.opens0 = G.opens; G.saves0 = G.saves; UIManager.openPanel('Home3'); C:saveGameDataToLocal()")
hrl = read_log("hotreload.log")
errs3 = [l for l in hrl[before:] if l.startswith("HR ERR | where=parse | ")]
check("T3 syntax error: one HR ERR where=parse active=3, flag removed, no HR OK",
      len(errs3) == 1 and " | active=3 | " in errs3[0] and not os.path.exists(flag_path())
      and not any(l.startswith("HR OK") for l in hrl[before:]),
      str(hrl[before:]))
check("T3 old generation still active (3) and openPanel still runs once",
      n("_G.__RV_ACTIVE") == 3 and int(G.opens) - int(lua.eval("G.opens0")) == 1
      and G.lastOpen == "Home3" and G.saves - int(lua.eval("G.saves0")) == 1)

# ---------------- T4: missing src.lua -> old generation stays ----------------
before = len(read_log("hotreload.log"))
os.remove(os.path.join(TMP, "src.lua"))
write("reload.flag", "go")
lua.execute("G.opens0 = G.opens; UIManager.openPanel('Home4')")
hrl = read_log("hotreload.log")
errs4 = [l for l in hrl[before:] if l.startswith("HR ERR | where=src | ")]
check("T4 missing src.lua: one HR ERR where=src, flag removed, active still 3, panel opens",
      len(errs4) == 1 and not os.path.exists(flag_path()) and n("_G.__RV_ACTIVE") == 3
      and int(G.opens) - int(lua.eval("G.opens0")) == 1 and G.lastOpen == "Home4",
      str(hrl[before:]))

# ---------------- T5: runtime error -> rollback to generation 3 ----------------
write("src.lua", runtime_err)
write("reload.flag", "go")
lua.execute("G.saves0 = G.saves; C:saveGameDataToLocal()")
hrl = read_log("hotreload.log")
rev = read_log("reveal.log")
rb = [l for l in hrl if l.startswith("HR ROLLBACK | active=3 | failed_gen=4 | ")]
check("T5 runtime error: HR ROLLBACK active=3 failed_gen=4 with boom-hot, flag removed",
      len(rb) == 1 and "boom-hot" in rb[0] and not os.path.exists(flag_path()),
      str(hrl[-4:]))
check("T5 old generation acts again (__RV_ACTIVE=3, __RV_GEN=4), the save ran once",
      n("_G.__RV_ACTIVE") == 3 and n("_G.__RV_GEN") == 4
      and G.saves - int(lua.eval("G.saves0")) == 1,
      "%r/%r saves=%r" % (n("_G.__RV_ACTIVE"), n("_G.__RV_GEN"), G.saves - int(lua.eval("G.saves0"))))
check("T5 old craft restored into uid and self_craft.bin (partial chunk had planted its own)",
      craft(UID_NAME) == ENC_VAR and craft("self_craft.bin") == ENC_VAR,
      "%r %r" % (craft(UID_NAME), craft("self_craft.bin")))
lua.execute("G.opens0 = G.opens; UIManager.openPanel('Home5')")
check("T5 after rollback: partial gen-4 openPanel layer is a pass-through, panel opens once",
      int(G.opens) - int(lua.eval("G.opens0")) == 1 and G.lastOpen == "Home5"
      and n("_G.__RV_ACTIVE") == 3)

# ---------------- T6: retry after rollback -> gen 3->5 (4 never reused) ----------------
before = len(read_log("hotreload.log"))
write("src.lua", variant)
write("reload.flag", "go")
lua.execute("G.opens0 = G.opens; UIManager.openPanel('Home6')")
hrl = read_log("hotreload.log")
ok6 = [l for l in hrl[before:] if l.startswith("HR OK | gen=3->5 | ")]
check("T6 retry after rollback: HR OK gen=3->5, active=5, panel opens once",
      len(ok6) == 1 and n("_G.__RV_ACTIVE") == 5 and n("_G.__RV_GEN") == 5
      and not os.path.exists(flag_path())
      and int(G.opens) - int(lua.eval("G.opens0")) == 1 and G.lastOpen == "Home6",
      "%r act=%r gen=%r" % (hrl[before:], n("_G.__RV_ACTIVE"), n("_G.__RV_GEN")))

# ---------------- T7: reload.flag cannot be removed -> one error, no loop ----------------
before = len(read_log("hotreload.log"))
write("src.lua", variant)
write("reload.flag", "go")
lua.execute("SAVED_REMOVE = os.remove; os.remove = function(p) return nil, 'mock fail' end")
lua.execute("G.opens0 = G.opens; UIManager.openPanel('Home7'); UIManager.openPanel('Home8')")
hrl = read_log("hotreload.log")
errs7 = [l for l in hrl[before:] if l.startswith("HR ERR | where=flag | ")]
check("T7 flag remove fails: one HR ERR where=flag, no HR START, flag stays, active still 5",
      len(errs7) == 1 and not any(l.startswith("HR START") for l in hrl[before:])
      and os.path.exists(flag_path()) and n("_G.__RV_ACTIVE") == 5
      and int(G.opens) - int(lua.eval("G.opens0")) == 2,
      str(hrl[before:]))
lua.execute("os.remove = SAVED_REMOVE")
lua.execute("G.opens0 = G.opens; UIManager.openPanel('Home9')")
hrl = read_log("hotreload.log")
check("T7 after os.remove works: HR OK gen=5->6, flag removed, active=6, panel opens once",
      any(l.startswith("HR OK | gen=5->6 | ") for l in hrl[before:])
      and not os.path.exists(flag_path()) and n("_G.__RV_ACTIVE") == 6
      and int(G.opens) - int(lua.eval("G.opens0")) == 1 and G.lastOpen == "Home9",
      str(hrl[before:]))

# ---------------- T8: valid Lua source without the hot-reload core -> policy error ----------------
before = len(read_log("hotreload.log"))
write("src.lua", 'log("plain source without the hot core")\n')
write("reload.flag", "go")
lua.execute("G.opens0 = G.opens; UIManager.openPanel('Home10')")
hrl = read_log("hotreload.log")
pol = [l for l in hrl[before:] if l.startswith("HR ERR | where=policy | ")]
check("T8 source without hot core: one HR ERR where=policy, no HR START, flag removed, active 6",
      len(pol) == 1 and not any(l.startswith("HR START") for l in hrl[before:])
      and not os.path.exists(flag_path()) and n("_G.__RV_ACTIVE") == 6
      and int(G.opens) - int(lua.eval("G.opens0")) == 1 and G.lastOpen == "Home10",
      str(hrl[before:]))

# ---------------- T9: reload triggered from inside a card draw ----------------
write("src.lua", variant)
write("reload.flag", "go")
before = len(read_log("hotreload.log"))
lua.execute("G.draw = PoolInst:randomCardsInPool(3, 1, false, false, 0)")
hrl = read_log("hotreload.log")
ok9 = [l for l in hrl[before:] if l.startswith("HR OK | gen=6->7 | ")]
cff = read_log("cardfilter.log")
rolls = [l for l in cff if l.startswith("CF ROLL | ")]
draw = [int(x) for x in str(lua.eval("table.concat(G.draw, ',')")).split(",")]
check("T9 draw trigger: HR OK gen=6->7, active=7, flag removed",
      len(ok9) == 1 and n("_G.__RV_ACTIVE") == 7 and not os.path.exists(flag_path()),
      str(hrl[before:]))
ids9 = (rolls[-1].split(" | ids=")[1].split(" | ")[0].split(",") if rolls else [])
check("T9 triggering draw ran the new wrapper and was filtered: ids in {1,3,5}, one CF ROLL pool=4 cut=1 bad=0",
      len(draw) == 3 and all(v in (1, 3, 5) for v in draw) and len(rolls) == 1
      and " | pool=4 | cut=1 | " in rolls[0] and " | bad=0" in rolls[0] and "badids=" not in rolls[0]
      and sorted(ids9) == sorted(set(ids9)) and "2" not in ids9 and "4" not in ids9,
      "draw=%r rolls=%r" % (draw, rolls))

# ---------------- T10: the triggering openPanel call runs the NEW wrapper body ----------------
probe = variant.replace("V6.31", "V6.33").replace(
    "    pcall(hookAdSkip)\n    pcall(forceAdReady)\n    pcall(hookCardFilter)\n    -- V6.24:",
    "    log(\"openBody V6.33 | n=\" .. tostring(name))\n    pcall(hookAdSkip)\n"
    "    pcall(forceAdReady)\n    pcall(hookCardFilter)\n    -- V6.24:")
assert "openBody V6.33" in probe and "__RV_ACTIVE" in probe
before = len(read_log("hotreload.log"))
write("src.lua", probe)
write("reload.flag", "go")
lua.execute("G.opens0 = G.opens; UIManager.openPanel('Probe1')")
hrl = read_log("hotreload.log")
rev = read_log("reveal.log")
ok10 = [l for l in hrl[before:] if l.startswith("HR OK | gen=7->8 | ")]
check("T10 probe trigger: HR OK gen=7->8, active=8, panel opened once",
      len(ok10) == 1 and n("_G.__RV_ACTIVE") == 8 and not os.path.exists(flag_path())
      and int(G.opens) - int(lua.eval("G.opens0")) == 1 and G.lastOpen == "Probe1",
      str(hrl[before:]))
check("T10 the triggering openPanel call ran the NEW wrapper body (openBody V6.33 | n=Probe1)",
      "openBody V6.33 | n=Probe1" in rev and not has(rev, "openBody V6.33 | n=Shop2")
      and len([l for l in rev if l.startswith("openBody V6.33 | ")]) == 1,
      str([l for l in rev if "openBody" in l]))

# ---------------- final sanity ----------------
lua.execute("G.opens0 = G.opens; G.req0 = G.req; G.saves0 = G.saves;"
            " UIManager.openPanel('Last'); requireLua('LastMod'); C:saveGameDataToLocal()")
check("final: newest chunk runs each hook once",
      int(G.opens) - int(lua.eval("G.opens0")) == 1
      and int(G.req) - int(lua.eval("G.req0")) == 1
      and G.saves - int(lua.eval("G.saves0")) == 1 and G.lastReq == "LastMod")
hrl = read_log("hotreload.log")
n_start = sum(1 for l in hrl if l.startswith("HR START | "))
n_ok = sum(1 for l in hrl if l.startswith("HR OK | "))
n_rb = sum(1 for l in hrl if l.startswith("HR ROLLBACK | "))
n_err = sum(1 for l in hrl if l.startswith("HR ERR | "))
check("hotreload.log: 7 HR START (6 OK + 1 rollback), 6 HR OK, 1 HR ROLLBACK, 4 HR ERR",
      n_start == 7 and n_ok == 6 and n_rb == 1 and n_err == 4,
      "start=%d ok=%d rollback=%d err=%d" % (n_start, n_ok, n_rb, n_err))
rev = read_log("reveal.log")
check("reveal.log: newest markers (V6.33 gen=8), no V6.30 hook ready after the first",
      ("hook ready V6.33 src=%d gen=8" % len(probe.encode("utf-8"))) in rev
      and sum(1 for l in rev if l.startswith("hook ready V6.30 ")) == 1
      and has(rev, "hr armed V6.33 gen=8"), str(rev[-10:]))

print("--- hotreload.log ---")
for l in hrl:
    print(l)
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
