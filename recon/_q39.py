import sys
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load
from kbextract import _copy

d = load("battle_rouge_card.lua")
p = d["protos"][4]
regs, cfg, cfg_reg = {}, {}, None
for pc, ins in enumerate(p["bc"], start=1):
    if pc > 26:
        break
    op, a, b, c, dd = L.ins_fields(ins)
    note = ""
    if op == "TNEW":
        regs[a] = {}
        if dd and cfg_reg is None:
            cfg_reg = a
            cfg = regs[a]
        note = f"cfg_reg={cfg_reg}"
    elif op == "TDUP":
        v = L.kgc_index(p, dd)
        t = p["kgc"][v]
        note = f"operand={dd} kgc[{v}] {type(t).__name__} {str(t)[:120]}"
        regs[a] = _copy(t["__table__"])
    elif op == "TSETB":
        key = c
        if b == cfg_reg:
            cfg[key] = regs[a]
        else:
            regs[b][key] = regs[a]
        note = f"cfg[{key}] = r{a} -> {str(cfg.get(key))[:100]}" if b == cfg_reg else f"r{b}[{key}] = r{a}"
    print(f"[{pc:04d}] {op:8s} a={a} b={b} c={c} d={dd}  {note}")
print()
print("cfg[1] =", cfg.get(1))
print("cfg[2] =", cfg.get(2))
