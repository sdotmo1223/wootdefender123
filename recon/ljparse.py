"""LuaJIT BCDUMP v2 reader + disassembler (pure stdlib, no deps).

Format taken from the LuaJIT 2.1 sources (`lj_bcdump.h`, `lj_bcread.c`,
`lj_bc.h`) — not guessed:

    dump   = header proto+ 0U
    header = ESC 'L' 'J' versionB flagsU [namelenU nameB*]
    proto  = lengthU pdata
    pdata  = phead bcinsW* uvdataH* kgc* knum* [debugB*]
    phead  = flagsB numparamsB framesizeB numuvB numkgcU numknU numbcU
             [debuglenU [firstlineU numlineU]]
    kgc    = kgctypeU { ktab | (loU hiU) | (rloU rhiU iloU ihiU) | strB* }
    knum   = intU0 | (loU1 hiU)
    ktab   = narrayU nhashU karray* khash*
    ktabk  = ktabtypeU { intU | (loU hiU) | strB* }

Notes that cost time to learn:
  * `numbcU` is stored as (real instruction count - 1); bc[0] is synthesized by
    the loader (BC_FUNCF/FUNCV) and is NOT in the dump.
  * protos are dumped children-first and a parent refers to a child through a
    KGC_CHILD constant, which pops the most recently dumped proto. So a single
    .luac file holds a flat list of protos, not a nested tree.
  * sizekgc / sizekn / sizebc are ULEB128, not single bytes.

Validation: every proto's consumed length must equal its declared lengthU, and
the dump must end exactly at the record's declared blob length. `--check`
asserts that for all 1562 records in the archive.
"""

from __future__ import annotations

import json
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAYLOAD = os.path.join(ROOT, "extract", "script.payload.bin")
MANIFEST = os.path.join(ROOT, "extract", "lua", "manifest.json")

KGC_CHILD, KGC_TAB, KGC_I64, KGC_U64, KGC_COMPLEX, KGC_STR = range(6)
KTAB_NIL, KTAB_FALSE, KTAB_TRUE, KTAB_INT, KTAB_NUM, KTAB_STR = range(6)

PROTO_CHILD, PROTO_VARARG, PROTO_FFI, PROTO_NOJIT, PROTO_ILOOP = 1, 2, 4, 8, 16

# lj_bc.h BCDEF order, verbatim.
OPS = """
ISLT ISGE ISLE ISGT ISEQV ISNEV ISEQS ISNES ISEQN ISNEN ISEQP ISNEP
ISTC ISFC IST ISF ISTYPE ISNUM
MOV NOT UNM LEN
ADDVN SUBVN MULVN DIVVN MODVN ADDNV SUBNV MULNV DIVNV MODNV
ADDVV SUBVV MULVV DIVVV MODVV POW CAT
KSTR KCDATA KSHORT KNUM KPRI KNIL
UGET USETV USETS USETN USETP UCLO FNEW
TNEW TDUP GGET GSET TGETV TGETS TGETB TGETR TSETV TSETS TSETB TSETM TSETR
CALLM CALL CALLMT CALLT ITERC ITERN VARG ISNEXT
RETM RET RET0 RET1
FORI JFORI FORL IFORL JFORL ITERL IITERL JITERL LOOP ILOOP JLOOP JMP
BNOT BAND BOR BXOR BSHL BSHR BSAR
FUNCF IFUNCF JFUNCF FUNCV IFUNCV JFUNCV FUNCC FUNCCW
""".split()
OPNUM = {n: i for i, n in enumerate(OPS)}

# Operand modes, transcribed from the same BCDEF table.
_ABC = {  # name -> (a, b, c) modes; None means "unused"
    "ISLT": ("var", None, "var"), "ISGE": ("var", None, "var"),
    "ISLE": ("var", None, "var"), "ISGT": ("var", None, "var"),
    "ISEQV": ("var", None, "var"), "ISNEV": ("var", None, "var"),
    "ISEQS": ("var", None, "str"), "ISNES": ("var", None, "str"),
    "ISEQN": ("var", None, "num"), "ISNEN": ("var", None, "num"),
    "ISEQP": ("var", None, "pri"), "ISNEP": ("var", None, "pri"),
    "ISTC": ("dst", None, "var"), "ISFC": ("dst", None, "var"),
    "IST": (None, None, "var"), "ISF": (None, None, "var"),
    "ISTYPE": ("var", None, "lit"), "ISNUM": ("var", None, "lit"),
    "MOV": ("dst", None, "var"), "NOT": ("dst", None, "var"),
    "UNM": ("dst", None, "var"), "LEN": ("dst", None, "var"),
    "ADDVN": ("dst", "var", "num"), "SUBVN": ("dst", "var", "num"),
    "MULVN": ("dst", "var", "num"), "DIVVN": ("dst", "var", "num"),
    "MODVN": ("dst", "var", "num"),
    "ADDNV": ("dst", "var", "num"), "SUBNV": ("dst", "var", "num"),
    "MULNV": ("dst", "var", "num"), "DIVNV": ("dst", "var", "num"),
    "MODNV": ("dst", "var", "num"),
    "ADDVV": ("dst", "var", "var"), "SUBVV": ("dst", "var", "var"),
    "MULVV": ("dst", "var", "var"), "DIVVV": ("dst", "var", "var"),
    "MODVV": ("dst", "var", "var"), "POW": ("dst", "var", "var"),
    "CAT": ("dst", "rbase", "rbase"),
    "KSTR": ("dst", None, "str"), "KCDATA": ("dst", None, "cdata"),
    "KSHORT": ("dst", None, "lits"), "KNUM": ("dst", None, "num"),
    "KPRI": ("dst", None, "pri"), "KNIL": ("base", None, "base"),
    "UGET": ("dst", None, "uv"), "USETV": ("uv", None, "var"),
    "USETS": ("uv", None, "str"), "USETN": ("uv", None, "num"),
    "USETP": ("uv", None, "pri"), "UCLO": ("rbase", None, "jump"),
    "FNEW": ("dst", None, "func"),
    "TNEW": ("dst", None, "lit"), "TDUP": ("dst", None, "tab"),
    "GGET": ("dst", None, "str"), "GSET": ("var", None, "str"),
    "TGETV": ("dst", "var", "var"), "TGETS": ("dst", "var", "str"),
    "TGETB": ("dst", "var", "lit"), "TGETR": ("dst", "var", "var"),
    "TSETV": ("var", "var", "var"), "TSETS": ("var", "var", "str"),
    "TSETB": ("var", "var", "lit"), "TSETM": ("base", None, "num"),
    "TSETR": ("var", "var", "var"),
    "CALLM": ("base", "lit", "lit"), "CALL": ("base", "lit", "lit"),
    "CALLMT": ("base", None, "lit"), "CALLT": ("base", None, "lit"),
    "ITERC": ("base", "lit", "lit"), "ITERN": ("base", "lit", "lit"),
    "VARG": ("base", "lit", "lit"), "ISNEXT": ("base", None, "jump"),
    "RETM": ("base", None, "lit"), "RET": ("rbase", None, "lit"),
    "RET0": ("rbase", None, "lit"), "RET1": ("rbase", None, "lit"),
    "FORI": ("base", None, "jump"), "JFORI": ("base", None, "jump"),
    "FORL": ("base", None, "jump"), "IFORL": ("base", None, "jump"),
    "JFORL": ("base", None, "lit"), "ITERL": ("base", None, "jump"),
    "IITERL": ("base", None, "jump"), "JITERL": ("base", None, "lit"),
    "LOOP": ("rbase", None, "jump"), "ILOOP": ("rbase", None, "jump"),
    "JLOOP": ("rbase", None, "lit"), "JMP": ("rbase", None, "jump"),
    "BNOT": ("dst", None, "var"), "BAND": ("dst", "var", "var"),
    "BOR": ("dst", "var", "var"), "BXOR": ("dst", "var", "var"),
    "BSHL": ("dst", "var", "var"), "BSHR": ("dst", "var", "var"),
    "BSAR": ("dst", "var", "var"),
    "FUNCF": ("rbase", None, None), "IFUNCF": ("rbase", None, None),
    "JFUNCF": ("rbase", None, "lit"), "FUNCV": ("rbase", None, None),
    "IFUNCV": ("rbase", None, None), "JFUNCV": ("rbase", None, "lit"),
    "FUNCC": ("rbase", None, None), "FUNCCW": ("rbase", None, None),
}
PRI = {0: "nil", 1: "false", 2: "true"}
BCBIAS_J = 0x8000


class Reader:
    __slots__ = ("b", "o", "be")

    def __init__(self, b: bytes, o: int = 0, be: bool = False) -> None:
        self.b, self.o, self.be = b, o, be

    def u8(self) -> int:
        v = self.b[self.o]
        self.o += 1
        return v

    def u16(self) -> int:
        v = int.from_bytes(self.b[self.o:self.o + 2], "big" if self.be else "little")
        self.o += 2
        return v

    def u32(self) -> int:
        v = int.from_bytes(self.b[self.o:self.o + 4], "big" if self.be else "little")
        self.o += 4
        return v

    def uleb(self) -> int:
        val = 0
        shift = 0
        while True:
            byte = self.b[self.o]
            self.o += 1
            val |= (byte & 0x7F) << shift
            if byte < 0x80:
                return val
            shift += 7

    def mem(self, n: int) -> bytes:
        v = self.b[self.o:self.o + n]
        if len(v) != n:
            raise EOFError(f"short read {n} at {self.o}")
        self.o += n
        return v

    def text(self, n: int) -> str:
        return self.mem(n).decode("utf-8", "replace")


def _dbl(lo: int, hi: int) -> float:
    return struct.unpack("<d", struct.pack("<Q", ((hi & 0xFFFFFFFF) << 32) | lo))[0]


def read_ktabk(rd: Reader):
    tp = rd.uleb()
    if tp >= KTAB_STR:
        return rd.text(tp - KTAB_STR)
    if tp == KTAB_INT:
        v = rd.uleb()
        return v - (1 << 32) if v & 0x80000000 else v
    if tp == KTAB_NUM:
        lo, hi = rd.uleb(), rd.uleb()
        return _dbl(lo, hi)
    if tp == KTAB_TRUE:
        return True
    if tp == KTAB_FALSE:
        return False
    return None


def read_ktab(rd: Reader) -> dict:
    narray, nhash = rd.uleb(), rd.uleb()
    t: dict = {}
    for i in range(narray):
        t[i + 1] = read_ktabk(rd)
    for _ in range(nhash):
        k = read_ktabk(rd)
        t[k] = read_ktabk(rd)
    return t


def read_kgc(rd: Reader, stack: list):
    tp = rd.uleb()
    if tp >= KGC_STR:
        return rd.text(tp - KGC_STR)
    if tp == KGC_TAB:
        return {"__table__": read_ktab(rd)}
    if tp == KGC_I64:
        lo, hi = rd.uleb(), rd.uleb()
        v = ((hi & 0xFFFFFFFF) << 32) | lo
        return v - (1 << 64) if v & (1 << 63) else v
    if tp == KGC_U64:
        lo, hi = rd.uleb(), rd.uleb()
        return ((hi & 0xFFFFFFFF) << 32) | lo
    if tp == KGC_COMPLEX:
        rlo, rhi, ilo, ihi = rd.uleb(), rd.uleb(), rd.uleb(), rd.uleb()
        return complex(_dbl(rlo, rhi), _dbl(ilo, ihi))
    if tp == KGC_CHILD:
        if not stack:
            raise ValueError("child constant with empty proto stack")
        return {"__child__": stack.pop()}
    raise ValueError(f"bad kgc type {tp}")


def read_knum(rd: Reader):
    isnum = rd.b[rd.o] & 1
    v = rd.uleb()
    if isnum:
        hi = rd.uleb()
        return _dbl(v >> 1, hi)
    val = v >> 1
    return val - (1 << 32) if val & 0x80000000 else val


def read_proto(rd: Reader, stripped: bool, stack: list) -> dict:
    start = rd.o
    p: dict = {}
    p["flags"] = rd.u8()
    p["numparams"] = rd.u8()
    p["framesize"] = rd.u8()
    p["sizeuv"] = rd.u8()
    sizekgc = rd.uleb()
    sizekn = rd.uleb()
    sizebc = rd.uleb() + 1
    sizedbg = 0
    if not stripped:
        sizedbg = rd.uleb()
        if sizedbg:
            p["firstline"] = rd.uleb()
            p["numline"] = rd.uleb()
    p["sizebc"] = sizebc
    p["bc"] = [rd.u32() for _ in range(sizebc - 1)]
    p["uv"] = [rd.u16() for _ in range(p["sizeuv"])]
    p["kgc"] = [read_kgc(rd, stack) for _ in range(sizekgc)]
    p["kn"] = [read_knum(rd) for _ in range(sizekn)]
    if sizedbg:
        p["dbg"] = rd.mem(sizedbg)
    p["nbytes"] = rd.o - start
    return p


def parse_dump(blob: bytes) -> dict:
    rd = Reader(blob)
    if blob[:3] != b"\x1bLJ":
        raise ValueError("not LuaJIT bytecode")
    rd.o = 3  # skip ESC 'L' 'J'
    version = rd.u8()
    flags = rd.uleb()
    rd.be = bool(flags & 0x01)
    stripped = bool(flags & 0x02)
    chunkname = ""
    if not stripped:
        chunkname = rd.text(rd.uleb())
    protos: list = []
    stack: list = []
    while True:
        if rd.o < len(blob) and blob[rd.o] == 0:
            rd.o += 1
            break
        plen = rd.uleb()
        if not plen:
            break
        p0 = rd.o
        p = read_proto(rd, stripped, stack)
        if rd.o - p0 != plen:
            raise ValueError(f"proto length {rd.o - p0} != declared {plen} at {p0}")
        p["idx"] = len(protos)
        protos.append(p)
        stack.append(p)
    if rd.o != len(blob):
        raise ValueError(f"trailing {len(blob) - rd.o} bytes")
    return {
        "version": version,
        "flags": flags,
        "chunkname": chunkname,
        "protos": protos,
        "main": protos[-1] if protos else None,
        "consumed": rd.o,
        "total": len(blob),
    }


# --- disassembly ------------------------------------------------------------

def ins_fields(ins: int) -> tuple[str, int, int, int, int]:
    """Split a BCIns exactly as lj_bc.h does.

        bc_op(i) = i & 0xff
        bc_a(i)  = (i >> 8) & 0xff
        bc_c(i)  = (i >> 16) & 0xff
        bc_b(i)  = (i >> 24)
        bc_d(i)  = (i >> 16)

    A/D-format instructions put a single 16-bit D in the B|C slots, so
    anything that reads `c` for a D operand silently truncates to 8 bits.
    """
    op = OPS[ins & 0xFF]
    a = (ins >> 8) & 0xFF
    c = (ins >> 16) & 0xFF
    b = (ins >> 24) & 0xFF
    d = (ins >> 16) & 0xFFFF
    return op, a, b, c, d


def kgc_index(p: dict, operand: int) -> int:
    """Bytecode operands reference kgc in REVERSE dump order.

    lj_bcread writes constant i to `pt->k[i - sizekgc]` while the operand
    encodes `~i`; net effect for a reader holding the dump order:
    real = sizekgc - 1 - operand. Verified against TDUP/GGET operands in
    battle_rouge_card.lua (operand 7 -> kgc[376], a table; operand 0 ->
    kgc[383], 'requireLua').
    """
    return len(p["kgc"]) - 1 - operand


def const_str(p: dict, operand: int) -> str:
    """Resolve a KGC operand to a printable constant."""
    idx = kgc_index(p, operand)
    kgc = p["kgc"]
    if 0 <= idx < len(kgc):
        v = kgc[idx]
        if isinstance(v, dict):
            if "__table__" in v:
                return f"<table {len(v['__table__'])} entries>"
            ch = v["__child__"]
            return f"<child proto #{ch.get('idx')}>"
        return repr(v)
    return f"<kgc?{idx}>"


def disasm(p: dict, base_pc: int = 0, fr2: bool = True) -> list[str]:
    """One line per instruction, LuaJIT register/constant notation.

    Operand source depends on the instruction format:
      * Bmode is unused  -> AD format, the operand is the 16-bit `d`
      * otherwise        -> ABC format, operands are `a` / `b` / `c`

    In FR2 mode (the arm64 build this game ships) the function slot occupies
    two registers, so a call's arguments start at A+2 instead of A+1.
    """
    out = []
    nchild = sum(1 for k in p["kgc"] if isinstance(k, dict) and "__child__" in k)
    out.append(f"; framesize={p['framesize']} params={p['numparams']} "
               f"uv={p['sizeuv']} kgc={len(p['kgc'])} kn={len(p['kn'])} "
               f"bc={p['sizebc']} children={nchild}")
    for pc, ins in enumerate(p["bc"], start=1):
        op, a, b, c, d = ins_fields(ins)
        am, bm, cm = _ABC.get(op, ("?", "?", "?"))
        ad = bm is None  # no B operand -> the third field is really D
        opnd = d if ad else c
        args = []
        if am not in (None, "___"):
            args.append(f"r{a}")
        if not ad and bm not in (None, "___"):
            args.append(f"r{b}")
        if cm == "str":
            args.append(const_str(p, opnd))
        elif cm == "num":
            args.append(f"kn[{opnd}]={p['kn'][opnd]!r}" if opnd < len(p["kn"]) else f"kn?{opnd}")
        elif cm in ("tab", "func", "cdata"):
            args.append(f"{const_str(p, opnd)} [{cm} {opnd}]")
        elif cm == "uv":
            args.append(f"uv{opnd}")
        elif cm == "pri":
            args.append(PRI.get(opnd, str(opnd)))
        elif cm == "jump":
            args.append(f"-> {base_pc + pc + 1 + (opnd - BCBIAS_J)}")
        elif cm == "lits":
            args.append(str(opnd - 0x10000 if opnd & 0x8000 else opnd))
        elif cm == "lit":
            args.append(str(opnd))
        elif cm in ("var", "base", "rbase", "dst"):
            args.append(f"r{opnd}")
        line = f"  [{pc:04d}] {op:8s} {' '.join(args)}"
        if op in ("CALL", "CALLM", "ITERC", "ITERN", "CALLT", "CALLMT"):
            # lj_parse.c emits BCINS_ABC(BC_CALL, base, 2, nargs+1): B is the
            # result count + 1, C is the argument count + 1.
            first = a + (2 if fr2 else 1)
            line += (f"   ; nargs={c - 1} nres={b - 1} args=r{first}..r{first + c - 2}"
                     if c > 1 else f"   ; nargs=0 nres={b - 1}")
        out.append(line)
    return out


def main(argv: list[str]) -> int:
    buf = open(PAYLOAD, "rb").read()
    manifest = json.load(open(MANIFEST))
    records = manifest["records"]

    mode = argv[0] if argv else "--check"

    if mode == "--check":
        ok = bad = 0
        bads = []
        for r in records:
            blob = buf[r["blob_off"]:r["blob_off"] + r["size"]]
            try:
                d = parse_dump(blob)
                if d["consumed"] == d["total"]:
                    ok += 1
                else:
                    bad += 1
                    bads.append((r["name"], "len", d["consumed"], d["total"]))
            except Exception as e:  # noqa: BLE001
                bad += 1
                bads.append((r["name"], repr(e)))
        print(f"exact-parse: {ok}/{len(records)}   failed: {bad}")
        for b in bads[:5]:
            print("  ", b)
        return 0 if bad == 0 else 1

    if mode == "--dump":
        name = argv[1]
        for r in records:
            if r["name"] != name:
                continue
            blob = buf[r["blob_off"]:r["blob_off"] + r["size"]]
            d = parse_dump(blob)
            print(f"== {name}  flags={d['flags']:#x}  version={d['version']}  "
                  f"protos={len(d['protos'])}  {d['consumed']}/{d['total']} bytes")
            print(f"   chunkname: {d['chunkname']}")
            for i, p in enumerate(d["protos"]):
                print(f"\n-- proto #{i}  ({p['nbytes']} bytes)")
                for i2, k in enumerate(p["kgc"]):
                    if isinstance(k, dict) and "__table__" in k:
                        print(f"   kgc[{i2}] = TABLE ({len(k['__table__'])} entries)")
                        for kk, vv in list(k["__table__"].items())[:400]:
                            print(f"       {kk!r}: {vv!r}")
                    else:
                        print(f"   kgc[{i2}] = {k!r}"[:400])
                for i2, k in enumerate(p["kn"]):
                    print(f"   kn[{i2}] = {k!r}")
                for line in disasm(p):
                    print(line)
            return 0
        print(f"{name} not found")
        return 1

    print("usage: ljparse.py [--check|--dump NAME]")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
