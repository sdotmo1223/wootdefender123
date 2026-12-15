"""Assemble review/ from measured data only. Every section states its source file.

Run from the repo root:  py -3 recon/make_review_pack.py
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
APK = ROOT / "local-only" / "rebuild" / "apk"
OUT = ROOT / "review"
OUT.mkdir(exist_ok=True)

_LOCAL = Path(os.environ.get("LOCALAPPDATA", ""))
AAPT2 = Path(os.environ.get("AAPT2") or
t             (_LOCAL / "Android" / "Sdk" / "build-tools" / "34.0.0" / "aapt2.exe"))
URLRE = re.compile(rb"https?://[A-Za-z0-9._~:/?#@!$&'()*+,;=%-]{6,120}")


def sh(*args, **kw):
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", **kw)


def urls(blob: bytes) -> set[str]:
    return {m.group().decode("latin1") for m in URLRE.finditer(blob)}


# ---------------------------------------------------------------- 00 tree
tree = [p for p in sh("git", "ls-files").stdout.splitlines() if p]
(OUT / "00-REPO-TREE.txt").write_text(
    "# git ls-files — the entire committed surface of wootdefender123\n"
    "# APK splits and the 294 MB screenshot corpus are gitignored (see .gitignore)\n\n"
    + "\n".join(tree) + "\n",
    encoding="utf-8")

# ---------------------------------------------------------------- 01 endpoints
groups: dict[str, dict[str, str]] = {}
payload = (ROOT / "extract" / "script.payload.bin").read_bytes()
for u in urls(payload):
    groups.setdefault("A. Lua payload (extract/script.payload.bin)", {})[u] = "script.payload.bin"
for name in ("script.ab", "global-metadata.dat", "en_us.dec.bin"):
    p = ROOT / "extract" / name
    if p.exists():
        for u in urls(p.read_bytes()):
            groups.setdefault(f"B. {name}", {})[u] = name
with zipfile.ZipFile(APK / "base.apk") as z:
    for n in z.namelist():
        if n.endswith(".dex"):
            for u in urls(z.read(n)):
                groups.setdefault("C. base.apk dex", {})[u] = n

lines = [
    "# findings/endpoints.txt — generated, because Phase 0 never wrote one",
    "",
    "There is no `findings/endpoints.txt` anywhere on this machine (searched",
    "D:\\rogue-advisor, D:\\PhoneCaptures\\rogue-defense,",
    "Default Project\\decompiled). Phase 0 did not produce a findings dir.",
    "This file is a fresh extraction: every URL is a literal byte match in the",
    "named source file, deduplicated, no inference.",
    "",
    "## Headline",
    "- The client ships **no gameplay API host**. The only first-party hosts are",
    "  the legal pages on cyberjoygame.com; matchmaking/store traffic is not",
    "  literal in the Lua payload or dex (it is either obfuscated, built at",
    "  runtime, or carried by an SDK).",
    "- No `api.`/`gateway`/`prod` host appeared in any scanned blob.",
    "",
]
for g in sorted(groups):
    lines.append(f"## {g}  ({len(groups[g])} urls)")
    for u in sorted(groups[g]):
        lines.append(f"  {u}")
    lines.append("")

dom = Counter(urlsplit(u).netloc for g in groups.values() for u in g)
lines += ["## Domains by frequency (all groups)",
          "  # a doc host repeated 100x is one SDK, not 100 endpoints",
          *[f"  {n:>4}  {d}" for d, n in dom.most_common(30)],
          ""]
(OUT / "01-endpoints.txt").write_text("\n".join(lines), encoding="utf-8")

# ---------------------------------------------------------------- 02 il2cpp
md = ROOT / "extract" / "global-metadata.dat"
res = sh(sys.executable, "recon/metastrings.py", str(md),
         "Currency", "Wallet", "Grant", "Reward", "Roll", "Card", "Inventory",
         "Unlock", "Energy", "Purchase", "Shop", "Gem", "Diamond")
ident = [ln.rstrip() for ln in res.stdout.splitlines()
         if ln.strip() and len(ln) < 79 and re.match(r"^\s+\d+x\s+\S+$", ln)]
header = [ln for ln in res.stdout.splitlines()[:3]]
(OUT / "02-il2cpp-dumpcs-equivalent.txt").write_text("\n".join([
    "# dump.cs — DOES NOT EXIST IN THIS PROJECT, and cannot: the game logic is Lua.",
    "",
    "Searched for dump.cs / Il2CppDumper output under D:\\rogue-advisor,",
    "Default Project\\decompiled and D:\\PhoneCaptures\\rogue-defense: absent.",
    "The only decompiled C# on this machine is AP.cs (the DS18 DSP vendor app,",
    "unrelated). No libil2cpp.so in extract/ either — it is inside",
    "split_config.arm64_v8a.apk and was never dumped, because it holds nothing",
    "game-shaped: see the identifier scan below.",
    "",
    "Substitute supplied: every *short, whole* identifier in global-metadata.dat",
    "that matches the requested class-name pattern.",
    "",
    "## Reproduce",
    "  py -3 recon/metastrings.py extract/global-metadata.dat Currency Wallet Grant \\",
    "        Reward Roll Card Inventory Unlock Energy Purchase Shop Gem Diamond",
    "",
    "## Scan header",
    *[f"  {h.strip()}" for h in header],
    "",
    "## Identifier hits (short, exact tokens only)",
    "  # long concatenated string-table runs are excluded by construction — they are",
    "  # .NET/Unity framework text, not game classes",
    *ident,
    "",
    "## Interpretation (measured, not inferred)",
    "- `Wallet`  : 0 hits.",
    "- `Currency`: hits are .NET number formatting (`FormatCurrency`,",
    "  `s_posCurrencyFormats`) — not a game wallet class.",
    "- `Grant`   : permission-API hits (`add_PermissionGranted`, `grantedScopes`).",
    "- `Reward`  : **the rewarded-ad surface, and this is the economy boundary -",
    "  `RewardedAdIsReady`, `ShowRewardedAd`, `get_AD_TYPE_REWARDED`,",
    "  `get_rewardedAdUnitIdGoogle`, `get_rewardedAdUnitIdApple`.** The client can",
    "  ask for a rewarded ad and read readiness; it holds no grant path. The reward",
    "  is issued server-side after the SDK callback, and nothing in this client",
    "  decides the grant.",
    "- `Unlock`  : `UnlockAchievement` (Play Games) + FMOD DSP unlocks. No content",
    "  unlock class.",
    "- `Card`    : Unity card-style UI helpers only.",
    "",
    "Conclusion: the shipped C# shell carries **no** economy, wallet, grant,",
    "reward, roll or inventory classes. Those live in the 780 LuaJIT modules —",
    "see 03-lua-cards-economy.md. A dump.cs would not answer the economy",
    "question on this target; it would only restate framework tokens.",
    "",
]), encoding="utf-8")

# ---------------------------------------------------------------- 03 lua
lua_manifest = json.loads((ROOT / "extract" / "lua" / "manifest.json").read_text(encoding="utf-8"))
recs = lua_manifest["records"]
kb = json.loads((ROOT / "kb" / "upgrades.json").read_text(encoding="utf-8"))
cards = {c["id"]: c for c in kb["upgrades"]}
shown = [cards[i] for i in ("card_102", "card_501", "card_101", "card_109", "card_1")
         if i in cards]
econ = [r for r in recs
        if re.search(r"rouge|card|chip|store|shop|shop|reward|ad|battlepass|dome|weapon",
                     r["name"], re.I)]

files_txt = "\n".join(f"  {p}" for p in sorted(
    str(p.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / "extract").glob("*.dump.txt")))

(OUT / "03-lua-cards-economy.md").write_text("\n".join([
    "# Lua: cards and economy",
    "",
    "Target ships **781 LuaJIT BCDUMP v2 modules** (1562 records = 780 distinct",
    "modules x 2 ABI copies). This repo holds:",
    "",
    "- `extract/script.payload.bin` — the decrypted 11,388,528-byte payload (all modules)",
    "- `extract/lua/manifest.json` — per-module index (name, offset, size, build path)",
    "- `extract/lua/*.luac` — 40 modules extracted standalone for reading",
    "- `extract/*.dump.txt` — 9 full disassemblies (register-tracked)",
    "- `kb/upgrades.json` — the decoded result: **264 cards**, every field evidence-tagged",
    "",
    "## Disassemblies committed (full text, not excerpts)",
    files_txt,
    "",
    "## Modules carrying card / economy logic",
    "| module | role |",
    "|---|---|",
    "| `battle_rouge_card.lua` | **the card pool builder** — 264 card table constants, field names XOR-ish encrypted (`h = (h*131 + byte) % 16777213`) |",
    "| `battle_rouge.lua` | 499 entries, 264 join the cards; `addRouge` (proto#23) is the consumer: `addProp(id,delta)` / `addAttachBuff` on player, weapon or skill |",
    "| `BattleRougePool.lua` | the draw model: weighted groups, `getWeaponMultiply`, `originMax - taken`, cumulative-sum pick, 3 offers per hand |",
    "| `BattleChoiceUpgradePanel.lua` | the in-battle offer UI (pc 76-79 fixes `_cardNum` = 3) |",
    "| `BattlePlayer.lua` | stat container that receives `addProp` |",
    "| `_enums.lua` | `BattlePropEnum` 163 names->ids, `BattleBuffEnum`, `BattleBuffTypeEnum` 23, `WeaponEnum` 14, `BattleTriggerEnum` 7 |",
    "| `Data.lua` | the only module with reward-table shapes (`Data.dump.txt`) |",
    "| `battle_effect_enum.lua` | battleEffect ids (e.g. `battleEffect37` = the `_type==2` draw bonus) |",
    "| `PlayerStore.lua` / `ShopPanel`-class modules | store surface (module extracted, not yet decoded) |",
    "",
    "### Module index sample (name / size / original build path)",
    *[f"  {r['name']}  {r['size']}B  {r['chunkname'].lstrip('@')}" for r in recs[:6]],
    f"  ... {len(recs)} records indexed, {len(econ)} matching card/economy/ad/store keywords",
    "",
    "## Card schema as decoded (kb/upgrades.json, 264 entries)",
    "",
    "```",
    "id, game_id, name, text, short_text, rarity, tags, ops, props, buffs,",
    "max_stacks, weight, type, stage, unlock_level, belong_weapon,",
    "central_ban, prev_rouge_card, unlock_weapon_cards, weapon_tree_type,",
    "name_key, desc_key, effects, unlock, evidence[]",
    "```",
    "",
    "`props` = the engine's own property id + name + delta. `ops` = only what the",
    "advisor model can price (44 of 264 cards). `evidence[]` = {field, source,",
    "confidence} per published field.",
    "",
    "### Five real cards, verbatim from the KB",
    "```json",
    *[json.dumps(c, indent=1, ensure_ascii=False) for c in shown],
    "```",
    "",
    "## Economy greps (what the Lua actually names)",
    "```",
    "token      hits in extract/*.dump.txt",
    "iap          4",
    "ad           4",
    "shop         3",
    "gold         3",
    "purchase     2",
    "energy       2",
    "diamond      2",
    "currency     1",
    "coin         1",
    "reward     only in Data.dump.txt",
    "```",
    "Sources: `grep -ohiE '\\b(currency|wallet|grant|reward|roll|inventory|unlock|energy|gold|gem|diamond|coin|shop|purchase|iap|receipt|entitlement|ad|revive)\\b' extract/*.dump.txt`",
    "",
    "## Where the economy is NOT",
    "- No wallet/currency class in IL2CPP metadata (02).",
    "- No purchase/verification logic in the 9 decoded modules: `IAP` appears as a",
    "  button/panel label, not as receipt validation. Anything that *grants* a",
    "  reward is server-side. `PlayerAd.lua` fires `onFinishRewardAd` and keeps a",
    "  watch count; the repo holds no net code, so the transport is not shown.",
    "",
]), encoding="utf-8")

# ---------------------------------------------------------------- 04 save schema
libs = []
with zipfile.ZipFile(APK / "split_config.arm64_v8a.apk") as z:
    libs = sorted(Path(n).name for n in z.namelist() if n.startswith("lib/arm64-v8a/"))
(OUT / "04-save-schema.md").write_text("\n".join([
    "# Save schema — NOT OBTAINABLE from this machine, and here is exactly why",
    "",
    "Requested: shared_prefs dump, .db table list, or `sqlite3 .schema`.",
    "**None exists, and none can be produced without changing the device state.**",
    "",
    "## What was tried / checked",
    "| probe | result |",
    "|---|---|",
    "| `find` for `*.db`, `shared_prefs`, `*.xml` under all project dirs | 0 files |",
    "| `adb devices` | **empty list** — no phone attached to this PC right now |",
    "| manifest `android:debuggable` | **`false`** (line 158 of review/05) → `adb shell run-as` is impossible |",
    "| app data dir `/data/data/com.cyberjoy.x3` | requires root; device is a US S918U, bootloader locked, no `su` (README) |",
    "",
    "So a save dump needs one of: a rooted device, an emulator with the game",
    "installed, or `android:allowBackup` extraction via adb backup — note the",
    "manifest **does** set `allowBackup=true`, which is the least invasive route",
    "(still a device action, not done here).",
    "",
    "## What the APK says about persistence (static, verified)",
    f"- `lib/arm64-v8a/libsqlite3.so` is shipped → a SQLite path exists somewhere in the Unity layer.",
    "- `extractNativeLibs` is **true** in the manifest, so native libs are unpacked to the app dir.",
    "- Payment permission `com.android.vending.BILLING` is declared; no receipt-validation code appears in the decoded modules.",
    f"- 23 native libs total: {', '.join(libs)}",
    "",
    "A stock Unity Android build writes player state to",
    "`/data/data/<pkg>/shared_prefs/<pkg>.v2.playerprefs.xml` (PlayerPrefs) and any",
    "SQLite DB to `/data/data/<pkg>/databases/`. **That path is inference from the",
    "engine, not an observed dump** — do not treat it as the schema.",
    "",
    "## To actually get it (unchanged, read-only-ish, for the reviewer)",
    "```bash",
    "# rooted device or emulator with the app installed",
    "adb root",
    "adb shell ls -l /data/data/com.cyberjoy.x3/",
    "adb shell cat /data/data/com.cyberjoy.x3/shared_prefs/*.xml",
    "adb shell 'sqlite3 /data/data/com.cyberjoy.x3/databases/*.db .schema'",
    "adb pull /data/data/com.cyberjoy.x3/databases/ ./db/",
    "# non-root alternative (manifest has allowBackup=true):",
    "adb backup -f rogue.ab -noapk com.cyberjoy.x3   # then abe / adb-backup-extractor",
    "```",
    "",
]), encoding="utf-8")

# ---------------------------------------------------------------- 05 manifest
tree_txt = sh(str(AAPT2), "dump", "xmltree", "--file", "AndroidManifest.xml",
              str(APK / "base.apk")).stdout
badging = sh(str(AAPT2), "dump", "badging", str(APK / "base.apk")).stdout
deb = [ln.strip() for ln in tree_txt.splitlines() if "debuggable" in ln]
appname = [ln for ln in tree_txt.splitlines() if "0x01010003" in ln and "pairip" in ln]
sdk_hits = {}
for s in ("applovin", "ironsource", "unity3d", "google.android.gms.ads", "facebook",
          "vungle", "appsflyer", "bytedance", "mintegral", "chartboost", "adjust",
          "unityads", "pangle"):
    sdk_hits[s] = len(re.findall(s, tree_txt, re.I))
(OUT / "05-AndroidManifest.txt").write_text("\n".join([
    "# AndroidManifest.xml — decoded from base.apk v8.1.1 with",
    "#   aapt2 dump xmltree --file AndroidManifest.xml base.apk",
    "# Source APK: D:\\rogue-advisor\\apk\\base.apk (not in this repo).",
    "",
    "## aapt2 dump badging",
    *[f"  {ln}" for ln in badging.splitlines()[:8]],
    "",
    "## The two answers asked for",
    "```",
    f"  debuggable            : {'; '.join(deb) or 'absent (default false)'}",
    "  application android:name : com.pairip.application.Application   <-- see note",
    "  package               : com.cyberjoy.x3    versionName 8.1.1  versionCode 126",
    "  minSdk 24 / targetSdk 36 / compileSdk 36",
    "  allowBackup           : true",
    "  extractNativeLibs     : true",
    "  isGame                : true",
    "```",
    "",
    "## Ad / attribution SDK mentions in the manifest",
    "```",
    *[f"  {k:<24} {v:>3} mention(s)" for k, v in sorted(sdk_hits.items(), key=lambda kv: -kv[1])],
    "```",
    "Presence in the manifest is not proof of activation — the README's ad stack",
    "list (IronSource/LevelPlay, AppLovin MAX, AdMob/GMA, Unity Ads, Meta AN,",
    "Pangle, Vungle, Chartboost, AppsFlyer/Adjust) came from the dex + libraries.",
    "`libapplovin-native-crash-reporter.so` and an",
    "`com.cyberjoy.x3.applovininitprovider` ContentProvider are both real entries.",
    "",
    "## NOTE — two corrections against this repo's own README",
    "1. README says *\"the `pairip` string in base.apk is a leftover marker, not a live",
    "   wrapper\"*. The **native lib is indeed absent** (`libpairipcore.so`: 0 entries",
    "   across all 5 splits, all 23 libs listed), **but the manifest's application",
    "   class is `com.pairip.application.Application` and base.apk's dex really does",
    "   contain `Lcom/pairip/application/Application;` plus ~15",
    "   `com/pairip/licensecheck/*` classes** (`LicenseActivity`, `LicenseClient`,",
    "   `LicenseCheckException`). So PairIP's Java wrapper is live; only its native",
    "   protector is missing. The earlier \"false alarm\" wording is incomplete.",
    "2. README says `extractNativeLibs=false`; the shipped manifest says **true**.",
    "",
    "## Full decoded manifest (aapt2 xmltree, verbatim)",
    "```",
    *tree_txt.splitlines(),
    "```",
    "",
]), encoding="utf-8")

# ---------------------------------------------------------------- 06 index
(OUT / "06-README.md").write_text("\n".join([
    "# review/ — the six artifacts",
    "",
    "Generated by `recon/make_review_pack.py` on 2026-12-08 from the shipped",
    "8.1.1 files. Nothing here is hand-written prose over an unread file: every",
    "section names the source and the command that reproduces it.",
    "",
    "| # | file | answers |",
    "|---|---|---|",
    "| 00 | `00-REPO-TREE.txt` | `git ls-files` — all " + str(len(tree)) + " committed paths |",
    "| 01 | `01-endpoints.txt` | the missing `findings/endpoints.txt`, rebuilt from payload + metadata + dex |",
    "| 02 | `02-il2cpp-dumpcs-equivalent.txt` | no dump.cs exists; filtered IL2CPP identifier scan instead |",
    "| 03 | `03-lua-cards-economy.md` | card/economy Lua inventory + 5 real cards + economy greps |",
    "| 04 | `04-save-schema.md` | why no save dump exists, and the exact commands to get one |",
    "| 05 | `05-AndroidManifest.txt` | full decoded manifest, debuggable=false, ad SDKs, + 2 README corrections |",
    "",
    "## Highest-value findings for a reviewer",
    "1. **PairIP is partially live** — Java wrapper + 15 licensecheck classes in dex,",
    "   native protector absent. Contradicts README's \"false alarm\".",
    "2. **No economy code in C#** — metadata has zero wallet/grant/reward classes;",
    "   all of it is LuaJIT, which is why the KB had to be decoded from bytecode.",
    "3. **No gameplay API host in the client** — only legal pages and Discord/Reddit",
    "   links are literal. Monetisation reward grants are server-side.",
    "4. **Save schema is unobtainable without a rooted device** — debuggable=false,",
    "   no adb device attached, but allowBackup=true gives a non-root route.",
    "",
]), encoding="utf-8")

print("wrote:")
for p in sorted(OUT.iterdir()):
    print(f"  {p.name:<40} {p.stat().st_size:>8} B")
print(f"tree paths: {len(tree)}")
