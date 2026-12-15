"""Replace one entry inside an APK (zip) without touching the other entries.

Used by the flip-all build to swap `assets/android/script/script.ab` for a
rebuilt bundle. Every other entry keeps its order, name, method and date. A deflated
entry is unpacked and packed again, so its bytes in the file can differ; its content
does not. Entry names keep the exact bytes and flag bits of the source zip.

  py -3 recon/apkpatch.py in.apk assets/android/script/script.ab new.ab -o out.apk
  py -3 recon/apkpatch.py in.apk --list script
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Entries whose names are not ASCII (a_抽卡界面特效/box_a.ab) are stored as raw UTF-8
# bytes without the UTF-8 flag. Python decodes those as cp437 and would re-encode
# them as UTF-8 with flag 0x800, which changes the name and makes the game's
# jar:file:// lookup fail. Keep the original bytes and flags.
_ORIG_ENCODE = zipfile.ZipInfo._encodeFilenameFlags
_RAW: dict[int, tuple[bytes, int]] = {}


def _name_bytes(info: zipfile.ZipInfo) -> bytes:
    if info.flag_bits & 0x800:
        return info.filename.encode("utf-8")
    # No UTF-8 flag: Python decoded the raw bytes as cp437, and cp437 maps all
    # 256 byte values, so this gives the source bytes back.
    return info.filename.encode("cp437")


def _encoded(self):
    hit = _RAW.get(id(self))
    if hit is None:
        return _ORIG_ENCODE(self)
    return hit


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("apk")
    ap.add_argument("entry", nargs="?")
    ap.add_argument("replacement", nargs="?")
    ap.add_argument("-o", "--out")
    ap.add_argument("--list", default=None, help="print entries that contain this text")
    a = ap.parse_args(argv)

    src = Path(a.apk)
    with zipfile.ZipFile(src) as z:
        names = z.namelist()
        if a.list is not None:
            for n in names:
                if a.list.lower() in n.lower():
                    i = z.getinfo(n)
                    print(f"{i.file_size:>12,} {i.compress_size:>12,} type={i.compress_type} {n}")
            return 0
        if not a.entry or not a.replacement:
            print(__doc__)
            return 2
        if a.entry not in names:
            raise SystemExit(f"entry not found: {a.entry}")
        if not a.out:
            raise SystemExit("-o is required")
        repl = Path(a.replacement).read_bytes()
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        zipfile.ZipInfo._encodeFilenameFlags = _encoded
        try:
            with zipfile.ZipFile(out, "w") as zo:
                for info in z.infolist():
                    data = repl if info.filename == a.entry else z.read(info.filename)
                    _RAW[id(info)] = (_name_bytes(info), info.flag_bits)
                    zo.writestr(info, data)
        finally:
            zipfile.ZipInfo._encodeFilenameFlags = _ORIG_ENCODE
            _RAW.clear()
        print(f"replaced {a.entry}: {len(repl):,} bytes")
        print(f"wrote {out} ({out.stat().st_size:,} bytes, {len(names)} entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
