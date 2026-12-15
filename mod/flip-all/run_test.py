"""Run the flip-all headless test with the host LuaJIT (lupa).

    py -3 mod/flip-all/run_test.py

Needs `lupa`. If it is missing:  py -3 -m pip install lupa
The test itself needs no game files and no phone.
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# A host LuaJIT lives here on this machine; use it when the main Python has no lupa.
FALLBACK = Path(os.environ.get("LUA_PY", "D:/cache/tmp/ljvenv/Scripts/python.exe"))


def main() -> int:
    try:
        import lupa  # noqa: F401
    except ImportError:
        if FALLBACK.is_file() and Path(sys.executable) != FALLBACK:
            print("using host LuaJIT:", FALLBACK, flush=True)
            return subprocess.run([str(FALLBACK), str(Path(__file__).resolve()), *sys.argv[1:]]).returncode
        print("lupa is missing. Run: py -3 -m pip install lupa")
        print("or set LUA_PY to a Python that has it.")
        return 2

    lua = None
    for name in ("luajit21", "lua51", "lua52"):
        mod = getattr(lupa, name, None)
        if mod is not None:
            lua = mod.LuaRuntime()
            print("host:", name)
            break
    if lua is None:
        print("no Lua runtime in lupa:", [n for n in dir(lupa) if n.startswith("lua")])
        return 2

    old = Path.cwd()
    try:
        os.chdir(HERE)  # test_patch.lua does dofile("patch.lua")
        lua.execute(HERE.joinpath("test_patch.lua").read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001 - report, do not hide
        msg = str(e)
        print(msg)
        return 1 if "ALL PASS" not in msg else 0
    finally:
        os.chdir(old)
    return 0


if __name__ == "__main__":
    sys.exit(main())
