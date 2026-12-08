"""Phase 0 fingerprint of an Android package.

Answers, from a file and without root:
  - which engine (Unity IL2CPP / Unity Mono / Construct 2-3 / Cocos / Godot / native)
  - ABIs present, and whether the IL2CPP pair is really there
  - how many dex files
  - which ad SDKs are linked
  - whether integrity protection (PairIP / Play Integrity) will block analysis

Usage:
  python probe.py <file.apk | file.apks | file.xapk | extracted-dir>

Stdlib + aapt2 (from the Android SDK build-tools) for the manifest.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

# substring -> label, matched against dex byte content and entry names
AD_SDKS = {
    "com/google/android/gms/ads": "AdMob / GMA",
    "com/unity3d/ads": "Unity Ads",
    "com/unity3d/services": "Unity Ads (services)",
    "com/ironsource": "IronSource / LevelPlay",
    "com/applovin": "AppLovin MAX",
    "com/facebook/ads": "Meta Audience Network",
    "com/bytedance/sdk": "Pangle",
    "com/vungle": "Vungle",
    "com/chartboost": "Chartboost",
    "com/adjust/sdk": "Adjust (attribution)",
    "com/appsflyer": "AppsFlyer (attribution)",
}

PROTECTION = {
    "libpairipcore.so": "PairIP (Google Play integrity wrapper)",
    "pairip": "PairIP marker",
    "com/google/android/play/core/integrity": "Play Integrity API",
    "com/google/android/vending/licensing": "LVL licensing",
    "frida": "Frida detection string",
    "magisk": "Magisk/root detection string",
    "supersu": "root detection string",
    "/system/bin/su": "root detection string",
    "test-keys": "rooted-build check",
}

ENGINE_MARKERS = [
    ("lib/arm64-v8a/libil2cpp.so", "Unity IL2CPP"),
    ("lib/arm64-v8a/libunity.so", "Unity"),
    ("lib/arm64-v8a/libmonobdwgc-2.0.so", "Unity Mono"),
    ("lib/arm64-v8a/libcocos2d.so", "Cocos2d-x"),
    ("lib/arm64-v8a/libgodot_android.so", "Godot"),
    ("assets/bin/Data/Managed/", "Unity Mono managed assemblies"),
    ("assets/data.unity3d", "Unity asset bundle"),
]


def find_aapt2() -> str | None:
    sdk = Path.home() / "AppData/Local/Android/Sdk/build-tools"
    if not sdk.is_dir():
        return shutil.which("aapt2")
    versions = sorted(sdk.iterdir(), reverse=True)
    for v in versions:
        exe = v / "aapt2.exe"
        if exe.exists():
            return str(exe)
    return None


def manifest_info(apk: Path) -> dict:
    out: dict = {}
    aapt2 = find_aapt2()
    if not aapt2:
        out["note"] = "aapt2 not found; manifest not parsed"
        return out
    try:
        badging = subprocess.run(
            [aapt2, "dump", "badging", str(apk)],
            capture_output=True, text=True, timeout=120, errors="replace",
        ).stdout
        for key, pat in (
            ("package", r"package: name='([^']+)'"),
            ("version", r"versionName='([^']+)'"),
            ("sdk", r"sdkVersion:'(\d+)'"),
            ("target_sdk", r"targetSdkVersion:'(\d+)'"),
        ):
            m = re.search(pat, badging)
            if m:
                out[key] = m.group(1)
        xmltree = subprocess.run(
            [aapt2, "dump", "xmltree", "--file", "AndroidManifest.xml", str(apk)],
            capture_output=True, text=True, timeout=120, errors="replace",
        ).stdout
        out["debuggable"] = bool(re.search(r"debuggable.*0xffffffff", xmltree))
        out["extractNativeLibs"] = bool(
            re.search(r"extractNativeLibs.*0xffffffff", xmltree)
        )
    except Exception as exc:  # noqa: BLE001 - probe must never crash
        out["error"] = f"{type(exc).__name__}: {exc}"
    return out


def scan_blob(data: bytes, table: dict[str, str]) -> list[str]:
    hits = []
    for needle, label in table.items():
        if needle.encode() in data:
            hits.append(f"{label}  [{needle}]")
    return hits


def probe_apk(apk: Path) -> dict:
    report: dict = {"file": str(apk), "size_mb": round(apk.stat().st_size / 1e6, 1)}
    with zipfile.ZipFile(apk) as zf:
        names = zf.namelist()
        dex = sorted(n for n in names if re.fullmatch(r"classes\d*\.dex", n))
        abis = sorted({n.split("/")[1] for n in names if n.startswith("lib/") and n.count("/") >= 2})

        report["dex_count"] = len(dex)
        report["abis"] = abis
        if not abis:
            report["note"] = (
                "no lib/ in this apk — native libs live in split_config.<abi>.apk; "
                "probe that split or the merged apk"
            )
        report["has_libil2cpp"] = any(n.endswith("libil2cpp.so") for n in names)
        report["has_metadata"] = any(n.endswith("global-metadata.dat") for n in names)
        report["metadata_size"] = next(
            (zf.getinfo(n).file_size for n in names if n.endswith("global-metadata.dat")),
            None,
        )

        engines = []
        for marker, label in ENGINE_MARKERS:
            if marker in names or any(n.startswith(marker) for n in names):
                engines.append(label)
        if report["has_libil2cpp"] and report["has_metadata"]:
            engines.append("Unity IL2CPP (complete pair)")
        report["engines"] = sorted(set(engines)) or ["unknown / native or hybrid"]

        blob = b""
        for n in dex:
            blob += zf.read(n)
        report["ad_sdks"] = scan_blob(blob, AD_SDKS)
        protection = scan_blob(blob, PROTECTION)
        protection += [f"{v}  [{k}]" for k, v in
                       ((n, "PairIP library") for n in names if "pairip" in n.lower())]
        report["protection"] = sorted(set(protection))

        report["asset_bundles"] = len(
            [n for n in names if n.endswith((".bundle", ".unity3d", ".assets", ".c3p"))]
        )

    report["manifest"] = manifest_info(apk)
    return report


def probe_dir(root: Path) -> dict:
    report: dict = {"dir": str(root), "engines": [], "notes": []}
    libs = list(root.rglob("*.so"))
    report["libs"] = sorted({p.name for p in libs})[:40]
    report["has_libil2cpp"] = any(p.name == "libil2cpp.so" for p in libs)
    report["has_metadata"] = any(p.name == "global-metadata.dat" for p in root.rglob("*"))
    for marker, label in ENGINE_MARKERS:
        if (root / marker).exists():
            report["engines"].append(label)
    report["dex_count"] = len(list(root.rglob("classes*.dex")))
    blob = b"".join(p.read_bytes() for p in root.rglob("*.dex"))
    report["ad_sdks"] = scan_blob(blob, AD_SDKS)
    report["protection"] = scan_blob(blob, PROTECTION)
    if not report["engines"]:
        report["engines"] = ["unknown"]
    return report


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    target = Path(argv[1])
    if not target.exists():
        print(f"not found: {target}")
        return 1

    if target.is_dir():
        report = probe_dir(target)
    elif target.suffix.lower() in (".apks", ".xapk", ".zip"):
        # bundle of splits: probe the base apk inside
        with zipfile.ZipFile(target) as zf:
            inner = [n for n in zf.namelist() if n.endswith(".apk")]
        base = next((n for n in inner if n.lower().endswith("base.apk")), None)
        if base:
            out = Path(target).with_suffix(".base.apk")
            with zipfile.ZipFile(target) as zf:
                out.write_bytes(zf.read(base))
            report = probe_apk(out)
            report["splits_in_bundle"] = len(inner)
        else:
            report = {"file": str(target), "note": "no base.apk in bundle", "entries": len(inner)}
    else:
        report = probe_apk(target)

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
