"""Headless test of the V6.32 loadouts (chips, skills, rangers per loadout; no phone, no game files).

Run from the repo root with lupa:
    uv run --no-project --python 3.13 --with lupa python mod/flip-all/test_loadout.py

Loads the real mod chunk in a mock game environment (ports of the 8.2.0 PlayerRole /
PlayerSkin / PlayerRanger tables and methods the patch uses, real chip config rows from
kb/chips.json) and checks:
  - boot markers V6.32 in reveal.log; LD READY once per chunk with the live counts
  - no cfg: no LD SET, no save
  - Refresh: loadout.req token=<t> -> loadout_state.txt with token=<t>, LD STATE line,
    header counts, names, gear, every chip line (id + valid), skill lines, ranger lines,
    bag, askill, aranger, end=1; the req is cleared to token= and is not written again
  - state from openPanel trigger; gear line reads quality/grade/stars/level (+1) and name
  - chip order on the current loadout: equipGem(part slot) -> readback, LD SET ok=1
    before=0 after=id save=ok cleared=1, one save, cfg cleared to ops=0
  - chip remove: unequipGem(part, slot) -> 0, ok=1
  - other loadout (g=2): setGemGroup(2) + setSkillsGroup(2), name change (setGroupName),
    chip, skill (slot table = { id }, skin.skill.dirty), ranger dock (ranger.deploy),
    four LD SET lines with tk=, one save, cur stays 2; snapshot shows the new values
  - empty skill slot / empty ranger dock (id 0)
  - refusals, each with NO change, NO save, cfg cleared and ok=0 with err:
      chip part mismatch, chip id not in D._gemConfig, not enough copies (owned 1,
      2 slots), locked slot on the current group, locked slot on another loadout
      (switch put back: cur and skill group restored), locked loadout (g=6), skill not
      owned for the type, unknown skill type, skill already in another slot of the
      loadout, ranger not owned, ranger already in the other dock, name too long,
      name with |, part out of range, duplicate chip line, bad cfg line, no changes
  - malformed cfg (chip=x): refused, cleared, one order line ok=0
  - game not ready (P._playerRole nil): LD WAIT once per order, cfg kept, next hook after
    the game is ready applies it
  - save error: lines ok=0 save=err, in-memory change stays, cleared=1, no replay
  - equipGem throws: that line ok=0 save=-, the other change applied and saved
  - idempotence: no replay after the clear; a later real change runs again
  - boot markers V6.32; CG READY and RG READY still logged (shared hook)
"""
import json
import os
import tempfile
from pathlib import Path

from lupa import LuaRuntime

HERE = Path(__file__).resolve().parent
SRC = HERE / "patch_flipall_v5.lua"
CHIPS = HERE.parent.parent / "kb" / "chips.json"
TMP = os.environ.get("LD_TEST_DIR") or tempfile.mkdtemp(prefix="ld_test_")
os.makedirs(TMP, exist_ok=True)
for f in ("reveal.log", "elite_monitor.log", "ad_skip.log", "speedup.log", "cardfilter.log",
          "chipgrant.log", "hotreload.log", "resgrant.log", "resgrant.cfg", "chipfilter.cfg",
          "loadout.log", "loadout.cfg", "loadout.req", "loadout_state.txt", "reload.flag"):
    p = os.path.join(TMP, f)
    if os.path.exists(p):
        os.remove(p)

cat = json.loads(CHIPS.read_text(encoding="utf-8"))
by_part = {}
gem_rows = []
for w in cat["weapons"]:
    for e in w["effects"]:
        for t in e["tiers"]:
            for c in t["chips"]:
                by_part.setdefault(int(c["part"]), []).append((int(c["id"]), int(t["q"]), e["template"], w["name"]))
                gem_rows.append((int(c["id"]), int(c["part"]), int(t["q"])))
for p in by_part:
    by_part[p] = sorted(set(by_part[p]))
assert all(p in by_part and len(by_part[p]) >= 3 for p in range(1, 7)), sorted(by_part)
P1A, P1B, P1C, P1D = by_part[1][0][0], by_part[1][1][0], by_part[1][2][0], by_part[1][3][0]
P2A = by_part[2][0][0]
P3A = by_part[3][0][0]
P4A = by_part[4][0][0]
assert len({P1A, P1B, P1C, P1D, P2A, P3A, P4A}) == 7
GEMCFG = "{ " + ", ".join("[%d] = { _part = %d, _quality = %d }" % r for r in gem_rows) + " }"

CFG_PATH = os.path.join(TMP, "loadout.cfg")
REQ_PATH = os.path.join(TMP, "loadout.req")
STATE_PATH = os.path.join(TMP, "loadout_state.txt")
LOG_PATH = os.path.join(TMP, "loadout.log")

SETUP = r"""
UnityEngine = { Application = { persistentDataPath = TMPDIR } }
G = { saveCalls = 0, remoteCalls = 0, localCalls = 0, gemSet = 0, skillSet = 0, opens = 0,
      emits = 0, events = {}, failSave = false, failEquip = false }

SimpleEvent = {}
function SimpleEvent.emit(name, ...)
  G.emits = G.emits + 1
  if name == "gems.dirty" or name == "atk.dirty" or name == "group.dirty" or name == "skin.skill.dirty"
    or name == "ranger.deploy" or name == "equips.dirty" then
    G.events[#G.events + 1] = name
  end
end

UIManager = { panels = {} }
function UIManager.openPanel(name, ...)
  local id = type(name) == "table" and name.id or tostring(name)
  G.opens = G.opens + 1
  return { id = id, __cname = id }
end

D = {
  PART_NUM = 6, CHIP_SLOT_NUM = 6, MAX_SKIN_SKILL = 3, MAX_LOADOUT = 10,
  SkinType = { Role = 1, Weapon = 2, Dome = 3, Turret = 4 },
  _globalConfig = { _loadout_name_len_limit = 16 },
  _equipConfig = { [31001] = { _part = 1, _nameSid = "SID_EQ_31001" }, [32001] = { _part = 3, _nameSid = "SID_EQ_32001" } },
  _rangerConfig = { [19] = { _nameSid = "SID_RANGER_19" }, [20] = { _nameSid = "SID_RANGER_20" } },
  _gemConfig = __GEMCFG__,
}
STR = {
  SID_EQ_31001 = "Emitter Core", SID_EQ_32001 = "Processor Core",
  SID_RANGER_19 = "Luna", SID_RANGER_20 = "Nova",
  SID_SKIN_ROLE_110101 = "Shield Boost", SID_SKIN_ROLE_110102 = "Damage Up",
  SID_SKIN_CORE_120101 = "Frost Core", SID_SKIN_CORE_120102 = "Flame Core",
  SID_SKIN_DOME_130101 = "Aegis Dome", SID_SKIN_DOME_130102 = "Storm Dome",
}

-- PlayerRole (8.2.0 PlayerRole proto #27..#40, #65..#69, #78), tables simplified
local role = {}
role._currentGemGroup = 1
role._meta = { currentGemGroup = 1 }
role._gemGroupNames = { [2] = "Farm" }
role._gemSlots = {}
for g = 1, 4 do
  role._gemSlots[g] = {}
  for p = 1, 6 do
    if g <= 2 then role._gemSlots[g][p] = { 0, 0, 0, 0, 0 } end
  end
end
role._gemSlotUnlocks = { 1 } -- real shape: flat list of parts with the diamond slot unlocked
role._gemSlots[1][1][1] = __P1A__
role._gemSlots[2][3][1] = __P3A__
role._gems = { [__P1A__] = 2, [__P1B__] = 1, [__P1C__] = 2, [__P1D__] = 1, [__P2A__] = 1, [__P3A__] = 1, [__P4A__] = 1 }
local function mkEquip(cid, q, grade, star, maxstar, lvl)
  return { cid = cid, _partLevel = lvl,
    quality = function() return q end, grade = function() return grade end,
    getRefineStar = function() return star end, getMaxStar = function() return maxstar end }
end
role._equipSlotsNew = { [1] = { [1] = 101, [3] = 0 }, [2] = { [3] = 102 } }
role._equips = { [101] = mkEquip(31001, 4, 2, 1, 3, 9), [102] = mkEquip(32001, 5, 1, 0, 3, 12) }
function role:getGemGroup() return self._currentGemGroup end
function role:setGemGroup(g)
  self._currentGemGroup = g
  self._meta.currentGemGroup = g
  G.gemSet = G.gemSet + 1
  SimpleEvent.emit("group.dirty", g)
end
function role:getGroupNum() return #self._gemSlots end
function role:getGroupName(g)
  if g == nil then g = self:getGemGroup() end
  return self._gemGroupNames[g]
end
function role:setGroupName(g, name) self._gemGroupNames[g] = name end
function role:getEquippedGems(part)
  local gs = self._gemSlots[self._currentGemGroup]
  if not gs then gs = {} self._gemSlots[self._currentGemGroup] = gs end
  local a = gs[part]
  if not a then a = {} gs[part] = a end
  return a
end
function role:equipGem(id, slot)
  if G.failEquip then error("equip boom", 0) end
  local part = D._gemConfig[id]._part
  self:getEquippedGems(part)[slot] = id
  SimpleEvent.emit("gems.dirty", id, slot)
end
function role:unequipGem(part, slot)
  self:getEquippedGems(part)[slot] = 0
  SimpleEvent.emit("gems.dirty", 0, slot)
end
function role:isGemSlotValid(part, slot)
  if slot == nil or slot >= D.CHIP_SLOT_NUM then
    for i = 1, #self._gemSlotUnlocks do if self._gemSlotUnlocks[i] == part then return true end end
    return false
  end
  local a = self:getEquippedGems(part)
  return a[slot] ~= nil
end
function role:getGemNum(id) return self._gems[id] or 0 end
function role:getEquipPartLevel(part) return 9 end

-- PlayerSkin (8.2.0 PlayerSkin proto #7..#9, #21, #23, #49, #53), tables simplified
local skin = {}
local skinCfg = {
  [110101] = { _type = 1, _effect = 11, _quality = 4, _weapon = 0, _nameSid = "SID_SKIN_ROLE_110101" },
  [110102] = { _type = 1, _effect = 12, _quality = 4, _weapon = 0, _nameSid = "SID_SKIN_ROLE_110102" },
  [120101] = { _type = 2, _effect = 21, _quality = 5, _weapon = 3, _nameSid = "SID_SKIN_CORE_120101" },
  [120102] = { _type = 2, _effect = 22, _quality = 4, _weapon = 3, _nameSid = "SID_SKIN_CORE_120102" },
  [130101] = { _type = 3, _effect = 31, _quality = 6, _weapon = 0, _nameSid = "SID_SKIN_DOME_130101" },
  [130102] = { _type = 3, _effect = 32, _quality = 5, _weapon = 0, _nameSid = "SID_SKIN_DOME_130102" },
}
skin._activeSkins = { [110101] = 1, [110102] = 1, [120101] = 1, [120102] = 1, [130101] = 1, [130102] = 1 }
skin._equippedTypeSkinSkillMaps = {
  [1] = { [1] = { {110101}, {110102}, {} }, [2] = { {}, {}, {} } },
  [2] = { [1] = { {120101}, {}, {} }, [2] = { {}, {}, {} } },
  [3] = { [1] = { {130101}, {}, {} }, [2] = { {}, {}, {} } },
}
skin._curRoleSkillGroup = 1
skin._curCoreSkillGroup = 1
skin._curDomeSkillGroup = 1
function skin:getCfg(id) return skinCfg[id] end
function skin:getAvailableSkills(stype)
  local out = {}
  for id, _ in pairs(self._activeSkins) do
    local c = skinCfg[id]
    if c and c._type == stype and c._effect ~= nil and c._effect ~= 0 then out[#out + 1] = id end
  end
  table.sort(out)
  return out
end
function skin:getSkinSkillGroup(stype)
  if stype == 1 then return self._curRoleSkillGroup end
  if stype == 2 then return self._curCoreSkillGroup end
  if stype == 3 then return self._curDomeSkillGroup end
end
function skin:setSkinSkillGroup(stype, g)
  if stype == 1 then self._curRoleSkillGroup = g
  elseif stype == 2 then self._curCoreSkillGroup = g
  elseif stype == 3 then self._curDomeSkillGroup = g end
end
function skin:setSkillsGroup(g)
  self._curRoleSkillGroup = g
  self._curCoreSkillGroup = g
  self._curDomeSkillGroup = g
  G.skillSet = G.skillSet + 1
end
function skin:getEquippedSkinSkills(stype, g)
  if g == nil then g = self:getSkinSkillGroup(stype) end
  local m = self._equippedTypeSkinSkillMaps[stype]
  local r = m[g]
  if not r then r = { {}, {}, {} } m[g] = r end
  return r
end
-- PlayerSkin proto #12 / #13: a slot holds a list of ids; remove erases one id, add appends
function skin:removeSkinSkill(stype, slot, id)
  local r = self:getEquippedSkinSkills(stype)
  local arr = r[slot]
  if type(arr) == "table" then
    for i = #arr, 1, -1 do if arr[i] == id then table.remove(arr, i) end end
  end
  SimpleEvent.emit("skin.skill.dirty", stype)
end
function skin:tryEquipSkinSkill(stype, slot, id)
  local cfg = skinCfg[id]
  if not cfg or cfg._type ~= stype then return false end
  local r = self:getEquippedSkinSkills(stype)
  local arr = r[slot]
  if type(arr) ~= "table" then arr = {} r[slot] = arr end
  local maxn = (stype == 3) and 1 or D.MAX_SKIN_SKILL
  if #arr >= maxn then return false end
  if #arr > 0 and skinCfg[arr[1]] and skinCfg[arr[1]]._weapon ~= cfg._weapon then return false end
  arr[#arr + 1] = id
  SimpleEvent.emit("skin.skill.dirty", stype)
  return true
end

-- PlayerRanger (8.2.0 PlayerRanger proto #52..#60, #69, #70, #75), tables simplified
local ranger = {}
ranger._docks = { [1] = { [1] = 19 }, [2] = { [1] = 19 } }
ranger._rangers = { [19] = { star = 3, level = 12 }, [20] = { star = 1, level = 5 } }
function ranger:getDockNum() return 2 end
function ranger:getRangerStar(id) local r = self._rangers[id] return r and r.star or 0 end
function ranger:getRangerLevel(id) local r = self._rangers[id] return r and r.level or 0 end

P = {
  _playerRole = role,
  _playerSkin = skin,
  _playerRanger = ranger,
  saveGameData = function(self, remote)
    G.saveCalls = G.saveCalls + 1
    if G.failSave then error("save boom", 0) end
    if remote then G.remoteCalls = G.remoteCalls + 1 end
    G.localCalls = G.localCalls + 1
  end,
}
lc = { encodeString = function(s) return "ENC[" .. #s .. "]" end }
""" .replace("__GEMCFG__", GEMCFG).replace("__P1A__", str(P1A)).replace("__P1B__", str(P1B)) \
    .replace("__P1C__", str(P1C)).replace("__P1D__", str(P1D)) \
    .replace("__P2A__", str(P2A)).replace("__P3A__", str(P3A)).replace("__P4A__", str(P4A))

src = SRC.read_text(encoding="utf-8")
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute("TMPDIR = %r" % TMP.replace("\\", "/"))
lua.execute(SETUP)
lua.execute(src)
g = lua.globals()
G = g.G
ok = True


def check(label, cond, detail=""):
    global ok
    print(("PASS" if cond else "FAIL"), label, detail if not cond else "")
    ok = ok and cond


def read_log():
    if not os.path.exists(LOG_PATH):
        return []
    return Path(LOG_PATH).read_text(encoding="utf-8").splitlines()


def set_lines():
    return [l for l in read_log() if l.startswith("LD SET | ")]


def write_cfg(text):
    Path(CFG_PATH).write_text(text, encoding="utf-8", newline="\n")


def write_req(token):
    Path(REQ_PATH).write_text("# loadout.req - test\n# token\n" if token is None
                              else "# loadout.req - test\ntoken=%s\n" % token, encoding="utf-8", newline="\n")


def read_cfg():
    p = Path(CFG_PATH)
    return p.read_text(encoding="utf-8") if p.exists() else None


def read_req():
    p = Path(REQ_PATH)
    return p.read_text(encoding="utf-8") if p.exists() else None


def read_state():
    p = Path(STATE_PATH)
    return p.read_text(encoding="utf-8") if p.exists() else None


def n(call):
    return int(lua.eval(call))


def hook_panel():
    lua.execute("UIManager.openPanel('Home')")


def hook_emit():
    lua.execute("SimpleEvent.emit('probe')")


def ev(expr):
    return lua.eval(expr)


def state_val(prefix):
    """Value part of the first state line that starts with prefix (or None)."""
    for ln in (read_state() or "").splitlines():
        if ln.startswith(prefix):
            return ln[len(prefix):]
    return None


def set_field(line, name):
    for part in line.split(" | "):
        if part.startswith(name + "="):
            return part[len(name) + 1:]
    return None


# ---- boot, no cfg ----
hook_panel()
rev = Path(os.path.join(TMP, "reveal.log")).read_text(encoding="utf-8").splitlines()
check("boot markers V6.32 in reveal.log",
      any("hook ready V6.32 src=" in l for l in rev) and any("hr armed V6.32 gen=1" in l for l in rev),
      str(rev[:8]))
cglog = Path(os.path.join(TMP, "chipgrant.log")).read_text(encoding="utf-8").splitlines()
rglog = Path(os.path.join(TMP, "resgrant.log")).read_text(encoding="utf-8").splitlines()
check("shared hook: CG READY and RG READY still logged",
      any(l.startswith("CG READY | ") for l in cglog) and any(l.startswith("RG READY | ") for l in rglog),
      str(cglog[:2]) + str(rglog[:2]))
ready = [l for l in read_log() if l.startswith("LD READY | ")]
check("LD READY once: src=missing ops=- groups=4 cur=1 bag=7 askill=6 aranger=2 name_len=16",
      len(ready) == 1
      and " | where=panel | src=missing | ops=- | groups=4 | cur=1 | bag=7 | askill=6 | aranger=2 | name_len=16" in ready[0],
      str(ready))
check("no cfg: no LD SET, no save, no state", len(set_lines()) == 0 and n("G.saveCalls") == 0 and read_state() is None)

# ---- refresh request: loadout.req -> loadout_state.txt ----
write_req("a1b2c3d4")
hook_emit()
st = read_state()
slog = [l for l in read_log() if l.startswith("LD STATE | ")]
check("LD STATE logged ok=1 with the token", len(slog) == 1 and " | token=a1b2c3d4 |" in slog[0] and " | ok=1" in slog[0], str(slog))
check("state header: cur=1 unlocked=4 max=10 parts=6 slots=6 skillmax=3 docks=2 name_len=16 bag=7 askill=6 aranger=2",
      st is not None and " | token=a1b2c3d4 | cur=1 | unlocked=4 | max=10 | parts=6 | slots=6 | skillmax=3 | docks=2 | name_len=16 | bag=7 | askill=6 | aranger=2" in st.splitlines()[1],
      (st or "").splitlines()[:2])
check("state ends with end=1", st is not None and st.rstrip().endswith("end=1"))
check("req cleared to token=", "token=\n" in (read_req() or "") and "a1b2c3d4" not in (read_req() or ""), read_req())
check("names: Loadout1 default (empty), Loadout2 = Farm", state_val("name=1|") == "" and state_val("name=2|") == "Farm",
      (state_val("name=1|"), state_val("name=2|")))
check("gear group1 part1: eid 101 cid 31001 Q4 grade 2 star 1/3 Lv.10 name Emitter Core",
      state_val("gear=1|1|") == "101|31001|4|2|1|3|10|Emitter Core", state_val("gear=1|1|"))
check("gear group1 part2: no gear", state_val("gear=1|2|") == "0|0|0|0|0|0|0|", state_val("gear=1|2|"))
check("gear group2 part3: eid 102 cid 32001 Q5 grade 1 Lv.13 Processor Core",
      state_val("gear=2|3|") == "102|32001|5|1|0|3|13|Processor Core", state_val("gear=2|3|"))
check("chip group1 part1 slot1 = P1A valid, slot2 empty valid, slot6 empty + valid (diamond unlocked)",
      state_val("chip=1|1|1|") == "%d|1" % P1A and state_val("chip=1|1|2|") == "0|1"
      and state_val("chip=1|1|6|") == "0|1",
      (state_val("chip=1|1|1|"), state_val("chip=1|1|2|"), state_val("chip=1|1|6|")))
check("chip group1 part2 slot6 locked (valid=0), group2 part3 slot1 = P3A",
      state_val("chip=1|2|6|") == "0|0" and state_val("chip=2|3|1|") == "%d|1" % P3A,
      (state_val("chip=1|2|6|"), state_val("chip=2|3|1|")))
check("skills group1: role 1=110101, role 2=110102, core 1=120101, dome 1=130101",
      state_val("skill=1|role|1|") == "110101" and state_val("skill=1|role|2|") == "110102"
      and state_val("skill=1|core|1|") == "120101" and state_val("skill=1|dome|1|") == "130101"
      and state_val("skill=1|core|3|") == "",
      (state_val("skill=1|role|1|"), state_val("skill=1|role|2|"), state_val("skill=1|core|1|")))
check("rangers group1: dock1=19 star3 lvl12 Luna, dock2 empty; group2 dock1=19",
      state_val("ranger=1|1|") == "19|3|12|Luna" and state_val("ranger=1|2|") == "0|0|0|"
      and state_val("ranger=2|1|") == "19|3|12|Luna",
      (state_val("ranger=1|1|"), state_val("ranger=1|2|")))
bag = state_val("bag=") or ""
check("bag lists the 7 owned chip types", bag == ",".join("%d:%d" % x for x in sorted(
    [(P1A, 2), (P1B, 1), (P1C, 2), (P1D, 1), (P2A, 1), (P3A, 1), (P4A, 1)])), bag)
check("askill role 110101 with STR name Shield Boost, effect 11; core 120101 weapon 3; dome 130101",
      state_val("askill=role|110101|") == "0|4|Shield Boost|11"
      and state_val("askill=core|120101|") == "3|5|Frost Core|21"
      and state_val("askill=dome|130101|") == "0|6|Aegis Dome|31",
      (state_val("askill=role|110101|"), state_val("askill=core|120101|"), state_val("askill=dome|130101|")))
check("aranger 19 (star 3, lvl 12, Luna) and 20 (star 1, lvl 5, Nova)",
      state_val("aranger=19|") == "3|12|Luna" and state_val("aranger=20|") == "1|5|Nova",
      (state_val("aranger=19|"), state_val("aranger=20|")))
# a second hook does not write the state again (req cleared, token remembered)
before = len([l for l in read_log() if l.startswith("LD STATE | ")])
hook_panel()
check("cleared req: no second LD STATE write", len([l for l in read_log() if l.startswith("LD STATE | ")]) == before)
check("refresh caused no game change and no save", n("G.saveCalls") == 0 and n("G.gemSet") == 0)

# ---- chip change on the current loadout (part 1 slot 2 <- P1B) ----
write_cfg("# test\n"
          "token=tk100001\ng=1\nops=1\nchip=1|2|%d\n" % P1B)
hook_emit()
sl = set_lines()
save0 = n("G.saveCalls")
check("chip order: one LD SET chip line ok=1", len(sl) == 1
      and " | tk=tk100001 | g=1 | kind=chip | at=1:2 | before=0 | after=%d | save=ok | cleared=1 | ok=1" % P1B in sl[0], str(sl))
check("equipGem wrote the slot through the current group", ev("P._playerRole._gemSlots[1][1][2]") == P1B)
check("one save for the order", save0 == 1 and n("G.remoteCalls") == 1)
check("cfg cleared to ops=0 (no g=)", read_cfg().rstrip().endswith("ops=0") and "cleared by patch V6.32 (done)" in read_cfg()
      and "\ng=" not in read_cfg(), read_cfg())
check("gems.dirty emitted by the game call", "gems.dirty" in list(g.G.events.values()))
# idempotence: next hook does nothing
hook_panel()
hook_emit()
check("order ran once: no more LD SET, no more save", len(set_lines()) == 1 and n("G.saveCalls") == save0)
# refresh snapshot shows the new chip
write_req("a1b2c3d5")
hook_panel()
check("snapshot after the chip order: group1 part1 slot2 = P1B", state_val("chip=1|1|2|") == "%d|1" % P1B,
      state_val("chip=1|1|2|"))

# ---- chip remove (part 1 slot 1 <- 0) ----
write_cfg("token=tk100002\ng=1\nops=1\nchip=1|1|0\n")
hook_emit()
sl = set_lines()[-1:]
check("chip remove: before=P1A after=0 ok=1", " | tk=tk100002 | g=1 | kind=chip | at=1:1 | before=%d | after=0 | save=ok | cleared=1 | ok=1" % P1A in sl[0], str(sl))
check("slot is 0 after unequipGem", ev("P._playerRole._gemSlots[1][1][1]") == 0)

# ---- other loadout (g=2): name + chip + skill + ranger in one order ----
save0 = n("G.saveCalls")
gem0 = n("G.gemSet")
sk0 = n("G.skillSet")
write_cfg("token=tk200001\ng=2\nname=Boss\nops=4\nchip=2|1|%d\nskill=core|2|120102\nranger=2|20\n" % P2A)
hook_emit()
sl = [l for l in set_lines() if " | tk=tk200001 |" in l]
kinds = sorted(set_field(l, "kind") for l in sl)
check("other loadout: 4 LD SET lines (chip, name, ranger, skill) all ok=1 save=ok cleared=1",
      len(sl) == 4 and kinds == ["chip", "name", "ranger", "skill"]
      and all(set_field(l, "ok") == "1" and set_field(l, "save") == "ok" and set_field(l, "cleared") == "1"
              and set_field(l, "g") == "2" for l in sl), str(sl))
check("LD SET details: chip 2:1 -> P2A, name Farm -> Boss, ranger dock 2 -> 20, skill core:2 -> 120102",
      any(" | kind=chip | at=2:1 | before=0 | after=%d |" % P2A in l for l in sl)
      and any(" | kind=name | at=name | before=Farm | after=Boss |" in l for l in sl)
      and any(" | kind=ranger | at=dock 2 | before=0 | after=20 |" in l for l in sl)
      and any(" | kind=skill | at=core:2 | before=0 | after=120102 |" in l for l in sl), str(sl))
check("setGemGroup(2) and setSkillsGroup(2) called, loadout 2 is now current",
      n("G.gemSet") == gem0 + 1 and n("G.skillSet") == sk0 + 1 and ev("P._playerRole:getGemGroup()") == 2
      and ev("P._playerSkin._curRoleSkillGroup") == 2 and ev("P._playerSkin._curCoreSkillGroup") == 2
      and ev("P._playerSkin._curDomeSkillGroup") == 2)
check("chip written in group 2, name set, skill slot table = {120102}, ranger dock 2 = 20",
      ev("P._playerRole._gemSlots[2][2][1]") == P2A
      and ev("P._playerRole._gemGroupNames[2]") == "Boss"
      and ev("P._playerSkin._equippedTypeSkinSkillMaps[2][2][2][1]") == 120102
      and ev("#P._playerSkin._equippedTypeSkinSkillMaps[2][2][2]") == 1
      and ev("P._playerRanger._docks[2][2]") == 20)
check("skin.skill.dirty and ranger.deploy emitted", "skin.skill.dirty" in list(g.G.events.values())
      and "ranger.deploy" in list(g.G.events.values()))
check("one save for the 4 changes", n("G.saveCalls") == save0 + 1)
check("cfg cleared after the order", read_cfg().rstrip().endswith("ops=0"))
write_req("a1b2c3d6")
hook_panel()
check("snapshot: cur=2, name=2 Boss, chip 2|1 = P2A, skill core 2 = 120102, ranger 2|2 = 20",
      " | cur=2 |" in read_state().splitlines()[1] and state_val("name=2|") == "Boss"
      and state_val("chip=2|2|1|") == "%d|1" % P2A and state_val("skill=2|core|2|") == "120102"
      and state_val("ranger=2|2|") == "20|1|5|Nova",
      (read_state().splitlines()[1], state_val("name=2|"), state_val("chip=2|2|1|"), state_val("skill=2|core|2|"), state_val("ranger=2|2|")))

# ---- empty a skill slot and a ranger dock (id 0) ----
write_cfg("token=tk200002\ng=2\nops=2\nskill=core|2|0\nranger=2|0\n")
hook_emit()
sl = [l for l in set_lines() if " | tk=tk200002 |" in l]
check("empty skill + ranger dock: 2 lines ok=1", len(sl) == 2 and all(set_field(l, "ok") == "1" for l in sl)
      and any(" | kind=skill | at=core:2 | before=120102 | after=0 |" in l for l in sl)
      and any(" | kind=ranger | at=dock 2 | before=20 | after=0 |" in l for l in sl), str(sl))
check("skill slot table empty and dock nil", ev("#P._playerSkin._equippedTypeSkinSkillMaps[2][2][2]") == 0
      and ev("P._playerRanger._docks[2][2] == nil"))

# ---- helper for one-order checks: count changes + save calls before/after ----


def run_order(cfg, tag):
    """Write a cfg, run one hook, return (new LD SET lines with the tag, save calls added)."""
    s0 = n("G.saveCalls")
    g0 = n("G.gemSet")
    k0 = n("G.skillSet")
    write_cfg(cfg)
    hook_emit()
    lines = [l for l in set_lines() if (" | tk=%s |" % tag) in l]
    return lines, n("G.saveCalls") - s0, n("G.gemSet") - g0, n("G.skillSet") - k0


def refused(label, cfg, tag, err_part, expect_lines=None, dg_ok=0, dk_ok=0):
    lines, ds, dg, dk = run_order(cfg, tag)
    good = (len(lines) >= 1 and (expect_lines is None or len(lines) == expect_lines)
            and all(set_field(l, "ok") == "0" and set_field(l, "cleared") == "1" and set_field(l, "save") == "-"
                    for l in lines)
            and all(err_part in (set_field(l, "err") or "") for l in lines)
            and ds == 0 and dg == dg_ok and dk == dk_ok
            and "cleared by patch V6.32 (refused" in (read_cfg() or ""))
    check("refused: " + label, good, str(lines) + " ds=%d dg=%d dk=%d cfg=%r" % (ds, dg, dk, read_cfg()))
    return lines


# switch back to loadout 1 for the next checks (a real order)
write_cfg("token=tk300000\ng=1\nops=1\nchip=1|1|%d\n" % P1A)
hook_emit()
check("back on loadout 1 via an order (chip 1:1 = P1A)", ev("P._playerRole._gemSlots[1][1][1]") == P1A
      and ev("P._playerRole:getGemGroup()") == 1)

# ---- skill slots are lists in the game: snapshot sends every id, an edit replaces the list ----
lua.execute("P._playerSkin._equippedTypeSkinSkillMaps[1][1][3] = {110101, 110102}")
write_req("a1b2c3e1")
hook_panel()
check("snapshot lists every id of a skill slot (role slot 3 = 110101,110102)",
      state_val("skill=1|role|3|") == "110101,110102", state_val("skill=1|role|3|"))
lines, ds, dg, dk = run_order("token=tk250001\ng=1\nops=1\nskill=role|3|0\n", "tk250001")
check("empty a 2-id skill slot: ok=1, both ids removed through removeSkinSkill, table empty, one save",
      len(lines) == 1 and " | kind=skill | at=role:3 | before=110101 | after=0 | save=ok | cleared=1 | ok=1" in lines[0]
      and ev("#P._playerSkin._equippedTypeSkinSkillMaps[1][1][3]") == 0 and ds == 1, str(lines))
lua.execute("P._playerSkin._equippedTypeSkinSkillMaps[2][1][3] = {120101, 120102}")
refused("skill id that is a sub-skill in another slot (core slot 3 holds 120101,120102)",
        "token=tk250002\ng=1\nops=1\nskill=core|1|120102\n", "tk250002",
        "skill #120102 is already in core slot 3 of this loadout")
lines, ds, dg, dk = run_order("token=tk250003\ng=1\nops=1\nskill=core|3|120101\n", "tk250003")
check("pick the main skill of a 2-id slot or same id: before=120101 -> no change is refused as no changes",
      len(lines) >= 1 and all(set_field(l, "ok") == "0" and "no changes to apply" in (set_field(l, "err") or "") for l in lines)
      and ev("#P._playerSkin._equippedTypeSkinSkillMaps[2][1][3]") == 2, str(lines))
lines, ds, dg, dk = run_order("token=tk250004\ng=1\nops=1\nskill=core|3|0\n", "tk250004")
check("empty core slot 3 (2 ids): ok=1, table empty", len(lines) == 1 and set_field(lines[0], "ok") == "1"
      and ev("#P._playerSkin._equippedTypeSkinSkillMaps[2][1][3]") == 0, str(lines))
# back on loadout 1 for the refusal block
write_cfg("token=tk250005\ng=1\nops=1\nchip=1|2|0\n")
hook_emit()


# ---- refusals: nothing changes, no save, no switch, cfg cleared ok=0 ----
slots_before = ev("tostring(P._playerRole._gemSlots[1][1][1]) .. ',' .. tostring(P._playerRole._gemSlots[1][1][2]) .. ',' .. tostring(P._playerRole._gemSlots[1][2][1])")
refused("chip part mismatch", "token=tk400001\ng=1\nops=1\nchip=2|1|%d\n" % P1A, "tk400001", "is a part 1 chip, not part 2")
refused("chip id not in D._gemConfig", "token=tk400002\ng=1\nops=1\nchip=1|2|3999999\n", "tk400002", "not in the live chip config")
refused("not enough copies (owned 1, 2 slots)", "token=tk400003\ng=1\nops=2\nchip=1|2|%d\nchip=1|3|%d\n" % (P1B, P1B),
        "tk400003", "not enough copies of chip #%d: own 1, loadout would use 2" % P1B, expect_lines=2)
refused("locked slot on the current group (part 2 slot 6, diamond)", "token=tk400004\ng=1\nops=1\nchip=2|6|%d\n" % P2A,
        "tk400004", "chip slot 2:6 is locked in this loadout")
refused("locked slot on loadout 3 (switch put back)",
        "token=tk400005\ng=3\nops=1\nchip=4|6|%d\n" % P4A, "tk400005", "chip slot 4:6 is locked in this loadout",
        dg_ok=2, dk_ok=1)
check("loadout 3 refusal put the loadout and skill group back (cur=1, gemSet unchanged by the refusal)",
      ev("P._playerRole:getGemGroup()") == 1 and ev("P._playerSkin._curRoleSkillGroup") == 1
      and ev("P._playerSkin._curCoreSkillGroup") == 1 and ev("P._playerSkin._curDomeSkillGroup") == 1)
refused("locked loadout (g=6 > 4 unlocked)", "token=tk400006\ng=6\nops=1\nchip=1|2|%d\n" % P1B,
        "tk400006", "loadout 6 is locked in the game (unlocked: 4)")
refused("the game's unlock tab (g=5 = getGroupNum()+1) is refused", "token=tk400018\ng=5\nops=1\nchip=1|2|%d\n" % P1B,
        "tk400018", "loadout 5 is locked in the game (unlocked: 4)")
refused("skill not owned for the type", "token=tk400007\ng=1\nops=1\nskill=role|3|120101\n",
        "tk400007", "skill #120101 is not an owned role skill")
refused("unknown skill type", "token=tk400008\ng=1\nops=1\nskill=heal|1|110101\n", "tk400008", "unknown skill type: heal")
refused("skill already in another slot of the loadout", "token=tk400009\ng=1\nops=1\nskill=role|1|110102\n",
        "tk400009", "skill #110102 is already in role slot 2 of this loadout")
refused("ranger not owned", "token=tk400010\ng=1\nops=1\nranger=2|99\n", "tk400010", "ranger #99 is not owned")
refused("ranger already in the other dock", "token=tk400011\ng=1\nops=1\nranger=2|19\n",
        "tk400011", "ranger #19 is already in dock 1 of this loadout")
refused("name too long (17 > 16)", "token=tk400012\ng=1\nname=ABCDEFGHIJKLMNOPQ\nops=1\nranger=2|20\n",
        "tk400012", "loadout name is too long (17 > 16 characters)")
refused("name with |", "token=tk400013\ng=1\nname=A|B\nops=1\nranger=2|20\n", "tk400013", "control character or")
refused("chip part out of range", "token=tk400014\ng=1\nops=1\nchip=9|1|%d\n" % P1B, "tk400014", "chip part out of range: 9")
refused("duplicate chip line", "token=tk400015\ng=1\nops=2\nchip=1|2|%d\nchip=1|2|0\n" % P1B,
        "tk400015", "chip 1:2 is in the order twice", expect_lines=2)
refused("bad cfg line (chip=x)", "token=tk400016\ng=1\nops=1\nchip=x\n", "tk400016", "bad cfg: bad chip line: x", expect_lines=1)
refused("no changes to apply (g only)", "token=tk400017\ng=1\nops=0\n", "tk400017", "no changes to apply", expect_lines=1)
slots_after = ev("tostring(P._playerRole._gemSlots[1][1][1]) .. ',' .. tostring(P._playerRole._gemSlots[1][1][2]) .. ',' .. tostring(P._playerRole._gemSlots[1][2][1])")
check("no refusal changed any chip slot", slots_before == slots_after, (slots_before, slots_after))
check("refusals left the real skill and ranger tables alone",
      ev("P._playerSkin._equippedTypeSkinSkillMaps[1][1][1][1]") == 110101
      and ev("P._playerRanger._docks[1][2] == nil"))

# ---- name clear (name= empty -> default name, nil in _gemGroupNames) ----
lines, ds, dg, dk = run_order("token=tk500001\ng=2\nname=\nops=1\n", "tk500001")
check("name cleared to the default name: ok=1 before=Boss after=", len(lines) == 1
      and " | kind=name | at=name | before=Boss | after= | save=ok | cleared=1 | ok=1" in lines[0]
      and ev("P._playerRole._gemGroupNames[2]") is None and ds == 1, str(lines))

# ---- not ready: P._playerRole nil -> LD WAIT once, order kept, next hook applies ----
lua.execute("local pr = P._playerRole P._playerRole = nil G.savedRole = pr")
s0 = n("G.saveCalls")
wait_before = len([l for l in read_log() if l.startswith("LD WAIT | ")])
write_cfg("token=tk600001\ng=1\nops=1\nchip=1|3|%d\n" % P1C)
hook_emit()
waits = [l for l in read_log() if l.startswith("LD WAIT | ")][wait_before:]
check("not ready: LD WAIT once with the token and reason", len(waits) == 1
      and " | token=tk600001 | reason=player role/skin not ready" in waits[0], str(waits))
check("not ready: cfg kept (g=1 still in loadout.cfg), no LD SET, no save",
      "g=1" in (read_cfg() or "") and not any(" | tk=tk600001 |" in l for l in set_lines())
      and n("G.saveCalls") == s0)
hook_panel()
check("not ready: still one LD WAIT (no repeat), still kept, no save",
      len([l for l in read_log() if l.startswith("LD WAIT | ")][wait_before:]) == 1 and "g=1" in (read_cfg() or "")
      and n("G.saveCalls") == s0)
lua.execute("P._playerRole = G.savedRole G.savedRole = nil")
hook_emit()
sl = [l for l in set_lines() if " | tk=tk600001 |" in l]
check("ready again: the kept order runs (chip 1:3 = P1C, ok=1, save=ok)", len(sl) == 1
      and " | kind=chip | at=1:3 | before=0 | after=%d | save=ok | cleared=1 | ok=1" % P1C in sl[0]
      and ev("P._playerRole._gemSlots[1][1][3]") == P1C
      and n("G.saveCalls") == s0 + 1 and read_cfg().rstrip().endswith("ops=0"), str(sl))

# ---- save error ----
lua.execute("G.failSave = true")
s0 = n("G.saveCalls")
lines, ds, dg, dk = run_order("token=tk700001\ng=1\nops=1\nchip=1|4|%d\n" % P1A, "tk700001")
lua.execute("G.failSave = false")
check("save error: line ok=0 save=err err=saveGameData, cleared=1", len(lines) == 1
      and " | kind=chip | at=1:4 | before=0 | after=%d | save=err | cleared=1 | ok=0 | err=saveGameData: save boom" % P1A in lines[0], str(lines))
check("save error: in-memory change stays and the order is not replayed",
      ev("P._playerRole._gemSlots[1][1][4]") == P1A and read_cfg().rstrip().endswith("ops=0"))
nset = len(set_lines())
hook_emit()
check("save error: no replay on the next hook", len(set_lines()) == nset and n("G.saveCalls") == s0 + 1)

# ---- equipGem throws on one change: that line fails, the other is applied and saved ----
lua.execute("G.failEquip = true")
lines, ds, dg, dk = run_order("token=tk800001\ng=1\nops=2\nchip=1|5|%d\nskill=core|3|120102\n" % P1C, "tk800001")
lua.execute("G.failEquip = false")
chip_line = [l for l in lines if " | kind=chip |" in l]
skill_line = [l for l in lines if " | kind=skill |" in l]
check("equipGem throws: chip line ok=0 save=- err=game call, skill line ok=1 save=ok, both cleared=1",
      len(chip_line) == 1 and " | ok=0 | err=game call: equip boom" in chip_line[0] and " | save=- " in chip_line[0]
      and len(skill_line) == 1 and " | at=core:3 | before=0 | after=120102 | save=ok | cleared=1 | ok=1" in skill_line[0],
      str(lines))
check("equipGem throws: skill applied, chip slot still empty, one save", ev("P._playerRole._gemSlots[1][1][5]") == 0
      and ev("P._playerSkin._equippedTypeSkinSkillMaps[2][1][3][1]") == 120102 and ds == 1)
lines, ds, dg, dk = run_order("token=tk800002\ng=1\nops=1\nchip=1|5|%d\n" % P1C, "tk800002")
check("later order with a real change runs again (chip 1:5 = P1C, ok=1)", len(lines) == 1 and set_field(lines[0], "ok") == "1"
      and ev("P._playerRole._gemSlots[1][1][5]") == P1C and ds == 1, str(lines))

print("RESULT", "PASS" if ok else "FAIL")
raise SystemExit(0 if ok else 1)
