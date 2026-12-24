# card_ui: card filter deck builder + chip picker (V6.30)

A local web page on this computer with two tabs: **Cards** picks which card types (and
single cards) stay in the skill roll, then pushes the choice to the phone without a
restart or a hot reload; **Chips** lists every chip type in the game and builds one
order with the real game sprites and the game UI colors: press **Remove** on any slot to put
one chip of that item in the remove list, pick one exact chip item (a quality and a
slot) to add, then press **Send order** (or **Send to bag** when the remove list is
empty). The live V6.30 patch removes the listed chips first, then adds the pick, in one
step (one save, one clear) and logs the result.

## Run

```
bash wootdefender123/mod/flip-all/card_ui/start.sh
```

The browser opens `http://127.0.0.1:8765/`. The server uses Python standard library only
and binds to 127.0.0.1. `--port N` changes the port, `--no-browser` stops the auto-open.

On Windows, double-click the desktop shortcut **Card Filter & Chip Picker**. It runs
`open_ui.vbs` with `wscript.exe`: if the server is not running, the script starts
`server.py --port 8765 --no-browser` hidden with `pythonw`, waits for it, then opens
`http://127.0.0.1:8765/` in the default browser. The shortcut icon is `card_ui.ico`
(the game's real Q7 Ultimate chip cell: frame, chip art, Controller badge). To make the shortcut again (another computer or a
moved folder), run `powershell -NoProfile -ExecutionPolicy Bypass -File make_shortcut.ps1`
in the `card_ui` folder (or make it by hand: target `wscript.exe "<folder>\card_ui\open_ui.vbs"`,
icon `<folder>\card_ui\card_ui.ico`). `cscript //nologo open_ui.vbs --check` tests the server
start only and opens no browser. The script opens the page only when `GET /` on port
8765 answers 200 with the card_ui title, so another program on that port is not taken
for the UI.

## Use

- Each panel is one weapon type (Turret, Beam, Flame Missile, Thunder Core, Distortion
  Field, Mortar, Focus Laser, Firewheel, Phantom Dart, Lightning Bomb, Traction Field,
  Matrix Drone, Power Singularity) plus Special (tree 99).
- Turn a type off to ban the weapon card and all its upgrade cards. Untick single cards
  to ban only those cards (the type must stay on).
- **Deploy to phone** writes `mod/flip-all/cardfilter.cfg`, pushes it to
  `/storage/emulated/0/Android/data/com.cyberjoy.x3/files/cardfilter.cfg`, and checks the
  size and sha256. The live V6.28 patch reads the file on the next draw or panel hook
  (it logs `CF CFG` and `CF READY | where=cfg` in `cardfilter.log`).
- **Load from phone** reads the phone's `cardfilter.cfg` back into the page.
- **Reset** returns to the default: six types banned (Beam, Thunder Core, Phantom Dart,
  Traction Field, Matrix Drone, Power Singularity), 118 of 264 cards.
- Changes save to `mod/flip-all/cardfilter.cfg` right away; the badge shows
  `Saved locally (not deployed)` until the phone has the same file.

`cardfilter.cfg` format:

```
# comment
trees=2,4,9,11,12,13
cards=
```

`trees` holds banned tree ids (1..13, 99), `cards` holds banned single card ids. An
empty value is valid (for example `trees=` and `cards=` means every card stays in the
roll). If the file is missing on the phone, the patch uses its built-in default (the six
types above). If the file is unreadable, the patch also uses the default and logs
`src=bad`.

## Chips tab

Open the page and click the **Chips** tab. It shows all 133 chip types (1375 chip
items in 552 quality tiers), grouped by weapon: General first, then Turret to Power
Singularity. Each row is one chip type (one game effect id) and shows its chip cell.
The page uses the real Rogue Defender 8.2.0 sprites (folder `game_art/`) and the game
UI colors, so it matches what the game shows:

- **Chip cell** (chip rows, slot options, picked box, order list): the same build as
the game `ItemWidget`: `item_bg_<quality>` frame, then `item_chip_<art>` chip art,
then the bare slot glyph `item_equip_icon_<slot>` in the lower-right corner (the game
prefab `ItemWidget_goPart` draws the glyph alone, with no badge behind it).
- **Weapon emblems** (panel headers, Cards tab cards): `weapon_icon_<weapon>_s`
round emblem of that weapon's skill card; the General panel and tree 99 Special use
`weapon_icon_empty_s`. The thin stripe on each panel head takes the emblem color.
- **Colors**: cyan titles and borders (`#5af0ff`), dark navy panels (`#0d1e2e`),
flat corners with thin borders, green outline primary button (`#96ffc8`), quality
colors Q1 grey `#a8a8a8`, Q2 `#14cfa8`, Q3 `#3cc4f8`, Q4 `#d078f8`, Q5 `#f8c860`,
Q6 `#f88080`, Q7 `#ffd85a`.

- The row title is the effect text with a value slot (for example
  `Lightning Bomb DMG +{0}%`).
- The tags show the value at each chip quality where the type drops (Q1 to Q7;
  some types start above Q1). For example `Q1 7%`.
- Click a row (or **Pick quality and slot**) to open its picker. Pick a quality
  button (`Q7 49%`), then pick a slot: Emitter, LiDAR, Processor, Controller,
  Database or Battery. Each slot option is one exact chip item and shows its chip
  art, slot name, chip id, drop weight and chance among all chips of that quality.
  A pick saves at once; there is no separate save button. Slot art is built only
  while the picker is open, to keep the page light.
- Every slot option has a **Remove** button. Press it to put one chip of that item
  in the remove list (the button changes to `Remove ✓`); press it again, or press
  the `×` on the order row, to take it out. One order holds up to 16 removed chips
  (the V6.30 patch limit). The remove list is one-shot page state: it is not saved
  in `chipfilter.cfg`, and a page reload starts with an empty list.
- Chips with weight 0 never drop in a normal chest. They stay pickable and are
  marked `never drops`. A type is marked `never drops (weight 0)` when all its chips
  have weight 0 (effects 15, 33, 302, 402, 702).
- The **Order** box at the top lists the whole order in the order the phone runs
  it: the remove list first (top to bottom), then the picked chip as the add row.
  Each row has a `×` button to take it out. The count tag reads for example
  `1 remove + 1 add · one save, one clear`.
- The picked box shows the exact chip: chip id, quality, slot, effect text, drop
  weight and chance. **Clear pick** removes the pick; when the remove list has items
  the button reads **Clear order** and clears both the list and the pick. If a save
  fails, pick the same slot again to retry. The page opens on the tab you used last
  in this browser session.
- The pick is saved at once to `mod/flip-all/chipfilter.cfg` on this computer and
  stays after a page reload. Picking a chip does not change the phone yet.
- **Send to bag** (the button reads **Send order** when the remove list has items)
  pushes the whole order to the phone in one POST (`/api/chip_deploy` with `chip` and
  `del`; `chipfilter.cfg` in app storage, size and sha256 checked; the phone must run
  the V6.30 patch and the page refuses with a message if `src.lua` is an older
  patch). The phone copy gets `del=<ids>` above `chip=<id>`. The live patch reads the
  file on the next game event or panel open: it removes one chip of each `del` id in
  order (`P._playerAsset:decreaseAssetNum` → `PlayerRole:changeGemNum(id, -1)`, one
  `CHIP DEL` line each), then adds the pick (`P._playerAsset:increaseAssetNum` →
  `PlayerRole:changeGemNum`, one `CHIP GRANT` line), saves the game once, and rewrites
  the phone copy of `chipfilter.cfg` to `chip=0` (one save and one clear for the whole
  order). A remove-only order is allowed: press **Remove** on one or more slots and
  pick no chip; the phone copy then gets `del=<ids>` and `chip=0`. No chest, key or
  diamond is used and the chest panel does not open.
- After a successful Send the server clears the local saved pick to `chip=0` (after
  the push check passes) and the page clears the remove list and the pick, so a
  reload or a second click cannot repeat the order. The page then polls
  `GET /api/chips` 24 times, 2 s apart (each poll also waits for the adb calls on the
  phone, so the whole wait can take longer than 48 s). The order is done when the
  phone is connected, the phone copy has no pending order (`chip=0`, no `del=`), and
  a new `CHIP DEL` / `CHIP GRANT` line (not the last line seen before the Send)
  belongs to this order: the `CHIP GRANT` line for the added chip, or the `CHIP DEL`
  line of the last removed chip for a remove-only order. The status bar shows `Order
  done in the bag (...)`, a warning if a step logged `ok=0`, or a note that the game
  has not run the order yet. The phone status line under the status bar shows the
  phone state (including a pending `del=` order, `phone_del`) and the last
  `CG READY` / `CHIP DEL` / `CHIP GRANT` line.
- The same order can be sent by the API alone: `POST /api/chip_deploy` with
  `{"chip": 3440025, "del": [3710012, 3740025]}`. `del` is optional, holds 1 to 16
  catalog chip ids, and may be sent alone with `"chip": 0`. It is not stored in the
  saved pick: the local `chipfilter.cfg` keeps `chip=<id>` only (when `chip` is not
  0), and a Send from the page never repeats an old `del`.
- The search box filters by weapon name, chip text, effect id or chip id.

`chipfilter.cfg` format:

```
# chipfilter.cfg - written by card_ui Chips tab (chip = exact chip item id, 0 = none)
# id = 3QSEEEE: 3000000 + quality*100000 + slot*10000 + effect id
chip=3731001
```

`chip` is the exact chip item id; `0` means no pick. The id carries quality, slot
and effect id: `3731001` is quality 7, slot 3 (Processor), effect 1001
(`Lightning Bomb DMG +49%`). To decode an id: quality = `(id // 100000) % 10`,
slot = `(id // 10000) % 10`, effect = `id % 10000` (in Lua, use
`math.floor(id / 100000)` in place of `id // 100000`). The game's quality names are
Q1 Common, Q2 Great, Q3 Rare, Q4 Epic, Q5 Legendary, Q6 Mythic, Q7 Ultimate (Q2
Great is the green tier). On the phone this file is a one-shot order: the V6.30 patch
reads `chip=<id>` and the optional `del=<id>[,<id>…]` lines (dels first, in order,
one chip each), does the calls, then writes `chip=0` back (no `del=` left). The phone
file for a deploy with `del` ids carries one more comment line and `del=…` above
`chip=…`; the local saved pick never has `del=`. A file with only the
old `effect=` key is read as no pick. The local copy is written by the Chips tab and
set back to `chip=0` by the server after a good Send; the phone copy is written by
**Send order** / **Send to bag** and cleared by the patch. The chip catalog
comes from `kb/chips.json`, made by `python recon/chipkb.py --emit` from the 8.2.0
Lua payload (`chip.lua`, `gem_effect.lua`, `duplicate_define.lua`, `V.lua
getChipDescription`, en_us text).

## Files

| file | role |
|---|---|
| `server.py` | local HTTP server + JSON API + adb push/pull + the five game-look static files (`/game_theme.css`, `/game_card_art.css`, `/game_chip_art.js`, `/game_card_art.js`, `/game_fx.js`) + the page icon (`/card_ui.ico`) + the game sprites (`/game_art/<name>.png`, name check `^[A-Za-z0-9_]+\.png$`, other paths 404) (`/api/state`, `/api/selection`, `/api/deploy`, `/api/load_phone`, `/api/chips`, `/api/chip_selection`, `/api/chip_deploy` with optional `del` ids) |
| `index.html` | the page: Cards tab (type toggles, card toggles, search, deploy, phone status) and Chips tab (chip type list, tier tags, quality and slot picker, Remove buttons, order list, picked chip box, Clear / Send buttons, chip phone status) |
| `game_theme.css` | game look for the whole page from the game palette (`ColorDefine.lua`): panels, tabs, quality colors, order list, Remove button, picked box, FX canvas |
| `game_card_art.css` | styles for the sprite cells: weapon emblem (`.gc-weapon-art`, `.gc-card-art`) and chip cell (`.gc-chip`, frame, chip art, slot glyph) |
| `game_chip_art.js` | `GameArt.chipIcon({part, q, id})` → HTML of the game chip cell (`<span class="gc-chip">` with frame, chip art and slot glyph `<img>`); `GameArt.qualityName(q)` (quality colors are the `--q1..--q7` tokens in `game_theme.css`; slot names come from the catalog in the page) |
| `game_card_art.js` | `GameArt.weaponIcon(weaponId, size)` → game weapon emblem `<img>` (`weapon_0` = no weapon); `GameArt.cardArt(card, weaponId, opts)` → the same emblem, as the game skill card does; `GameArt.weaponHue(weaponId)` → panel stripe color (weapon names come from the catalog) |
| `game_art/` | 34 real game PNGs from the Rogue Defender 8.2.0 APK (Unity `weapon.ab`, `item.ab`): `weapon_0..13.png` (weapon emblems), `chip_1..7.png` (chip art), `chip_frame_1..7.png` (quality frames, `item_bg_*`), `slot_1..6.png` (slot glyphs, `item_equip_icon_*`) |
| `game_fx.js` | `GameFX` canvas backdrop (`#fx`) behind the page content; small burst effect on button taps |
| `start.sh` | launcher (adds the Android SDK platform-tools folder to PATH, starts `server.py`) |
| `open_ui.vbs` | desktop launcher: starts the server hidden when it is not up, then opens http://127.0.0.1:8765/ (`--check` = start/test only, no browser) |
| `make_shortcut.ps1` | puts the **Card Filter & Chip Picker** shortcut on this Windows desktop (runs `open_ui.vbs`, icon `card_ui.ico`) |
| `card_ui.ico` | shortcut icon (256 px icon of the game's real Q7 Ultimate chip cell: frame, chip art, Controller badge) |
| `../cardfilter.cfg` | the saved card selection (written on each change, pushed on deploy) |
| `../chipfilter.cfg` | the saved chip pick: one exact chip item id (`chip=`, 0 = none; written by the Chips tab, pushed by **Send order** / **Send to bag**; the phone copy of a deploy may also hold one-shot `del=` ids) |
| `../../../kb/chips.json` | the chip catalog (133 types, 1375 chip items, 552 tiers) |
| `../../../recon/chipkb.py` | builds `kb/chips.json` from the Lua payload (`--emit` writes it) |

## Notes

- Open the page through the server (`http://127.0.0.1:8765/`), not from the file
  system: the five game-look CSS/JS files and the `game_art/` sprites are served by
  `server.py` from the `card_ui` folder on the loopback address only.
- The catalog comes from `kb/upgrades.json` (264 cards, `type` is the weapon tree; on
  live 8.3.1 this is `_belongWeapon`). The counts match the live `CF READY`
  `belong_hist`.
- A phone running the V6.30 patch is needed for chip grants, chip removals (`del`) and
  **Send order** / **Send to bag**, and V6.28+ for card filter deploys. Both deploys check the phone's `src.lua` sha256 against
  `patch_flipall_v5.lua` and refuse with a message if the phone is on an older patch; run
  `hot_reload.sh` first. A V6.27 patch still applies its hard-coded six-type ban.
- The server binds to loopback only, accepts JSON POSTs from loopback origins only, and caps
the request body at 64 KB. Do not expose it on the network.
