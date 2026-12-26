# card_ui: card filter deck builder + chip picker + resources + loadouts + role cards & shields (V6.32)

A web page served on this computer (and, in `--lan` mode, on the same Wi-Fi for the phone
browser) with five tabs: **Cards** picks which card types (and
single cards) stay in the skill roll, then pushes the choice to the phone without a
restart or a hot reload; **Chips** lists every chip type in the game and builds one
order with the real game sprites and the game UI colors: press **Remove** on any slot to put
one chip of that item in the remove list, pick one exact chip item (a quality and a
slot) to add, then press **Send order** (or **Send to bag** when the remove list is
empty). The live V6.31 patch removes the listed chips first, then adds the pick, in one
step (one save, one clear) and logs the result. **Resources** lists 65 currencies, points,
keys, materials and shapers with a quantity box on each row: type how many to add, then
press **Send order** to push `resgrant.cfg`; the live patch checks every item,
adds them through the game's own calls, saves the game once and clears the phone order.
**Loadouts** shows each loadout on the phone in the game's loadout layout (gear and chip
slots, Role / Core / Dome skills, ranger docks, name), pulls a live snapshot with
**Refresh**, keeps a change list per loadout and sends it with **Submit loadout**; the
live V6.32 patch switches to that loadout and applies the changes as if done on the phone.
**Role & Shields** lists every Role skill card (29) and Shield (Dome) skin (13) in the
game with its skill text and values, and marks the ones the account owns from the loadout
snapshot; it is read-only and sends no order.

## Run

```
bash wootdefender123/mod/flip-all/card_ui/start.sh
```

The browser opens `http://127.0.0.1:8765/`. The server uses Python standard library only
and binds to 127.0.0.1 by default. `--port N` changes the port, `--no-browser` stops the
auto-open. `--lan` opens it to the same Wi-Fi for the phone browser with a pairing key
(see "Phone browser on Wi-Fi (LAN mode)" below).

On Windows, double-click the desktop shortcut **Card Filter & Chip Picker**. It runs
`open_ui.vbs` with `wscript.exe`: if the server is not running, the script starts
`server.py --port 8765 --no-browser --lan` hidden with `python.exe` (not `pythonw.exe`:
Windows Firewall blocks `pythonw.exe` on Public networks and allows `python.exe`), waits
for it, then opens `http://127.0.0.1:8765/` in the default browser. The shortcut icon is `card_ui.ico`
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

## Resources tab

Open the page and click the **Resources** tab. It shows 65 currencies and items from
`kb/resources.json` in five groups: **Currencies** (3: Gold, Diamond, Stamina), **Points &
extras** (12: points, wafers, dice, tickets), **Basic bag** (19: keys, materials, tickets),
**Event bag** (15: event tokens, keys, badges) and **Shapers (Skin bag)** (16: Turret,
Guardian, Core and Shield Shapers in four qualities). Each row shows the real game icon
(`game_art/res_<id>.png`), the item name, its quality tag (Q1 Common, Q2 Great, Q3 Rare,
Q4 Epic, Q5 Legendary, Q6 Mythic, Q7 Ultimate), `#id · key · limit`, the game
description, a quantity box and the largest add for that item. Shapers share one name
across qualities, so their row title adds the quality (for example `Turret Shaper · Epic`).

- Type a quantity (1 or more) in a box to put the item in the order. Empty or 0 takes it
  out. The **Order** box at the top is built from the boxes, in catalog order (group by
  group, as listed in `kb/resources.json`); each row has a `×` button that clears that box.
  One order holds up to 32 items. **Clear order** clears every box.
- The limit is the game's own `_checkVal` ceiling: the new total must stay **below** it
  (Gold below 500,000; Diamond below 50,000; Stamina below 5,000; Chest Key below 998;
  shapers below 5; for example). Items without a game limit stop at 9,999,999. A box
  value above the largest add is clamped to it with a warning. The server and the live
  patch check the same rule again on the phone (the patch also knows the current
  balance: if the balance plus the quantity reaches the limit, the whole order is
  refused).
- **Send order** posts the order (`POST /api/res_deploy` with
  `{"add":[{"id":10001,"qty":50000},…]}`). The server checks the order (1 to 32
  items, catalog ids, no duplicate, quantity 1..largest add), checks that the phone
  `src.lua` is the V6.31 patch, pushes `resgrant.cfg` to app storage (size and sha256
  checked) and returns the item summary and the phone state. A bad order gets a 400 with
  the reason and nothing is pushed. No local copy of the order is saved.
- After a good Send the page clears the order and all boxes, so a reload or a second
  click cannot repeat the add. It then polls `GET /api/resources` 24 times, 2 s apart
  (each poll also waits for the adb calls on the phone). The order is judged when the
  phone is connected, the phone copy has no pending `add=` pairs, and new `RES ADD`
  lines for it are in `recent_log` (the last 40 `RES ADD` lines). The page takes the
  last new line for each item id of the order and shows `Order done in the bag (50,000
  Gold, 500 Diamond): RES ADD | …` only when every item has `ok=1`. If an item shows
  `ok=0`, or an item has no line (a refused order logs `ok=0` only for the bad items),
  the status bar shows a warning `The game did not add the whole order (…): <line with
  err=…> ; no RES ADD line for #id (name)`. If no new line is in yet, it shows a note
  that the game has not run the order yet. The phone status line shows the phone state
  (including a pending `add=` order) and the last `RES ADD` / `RG READY` / `RG WAIT`
  line.
- The same order can be sent by the API alone: `POST /api/res_deploy` with
  `{"add": [{"id": 10001, "qty": 50000}, {"id": 10002, "qty": 500}]}`. `GET
  /api/resources` returns the catalog and the phone state (`connected`, `serial`,
  `src_sha`, `src_ok`, `phone_ops`, `recent_log`, `last_log`).
- The search box filters by item name, key, id, description or group name, and keeps
  the order.
- Limits: "all or nothing" covers the checks. The patch adds the items one by one and
  saves once at the end; if a game call throws in the middle, the items added before it
  stay in the bag and are saved, and the page shows a warning (not done).
- The live patch (`RG READY` line: `item_cfg=`, `src=`, `ops=`, `add=`) checks every id
  against the live `D._itemConfig` (a real `_props` currency/resource item, `_type == 1`
  or 11001 Turret Amplifier), refuses 10004 exp and 10040 lottery ticket, checks the
  total limit for every item first (all or nothing), then adds each item with
  `P._playerAsset:increaseAssetNum(id, qty, D.LogWay.claim_mail)`, reads the count back
  with `getAssetNum`, saves once with `P:saveGameData(true)`, logs one `RES ADD` line per
  item and writes the phone copy to `add=`. No chest, key or draw is used.

`resgrant.cfg` format:

```
# resgrant.cfg - written by card_ui Resources tab (add = item id:count pairs, one order, added once)
# a balance must stay below the item's game limit (_checkVal); no chest, key or draw is used
add=10001:50000,10002:500
```

`add=` holds `id:count` pairs separated by commas (item id, then count), max 32 pairs,
no duplicate id, count 1..9,999,999. `add=` with no pairs is a cleared file. On the phone
this file is a one-shot order: the V6.31 patch reads it, runs the checks and the adds,
then writes `# resgrant.cfg - cleared by patch V6.31 (…)` / `add=` back. The catalog comes
from `kb/resources.json`, made by `python recon/reskb.py --emit` from the 8.2.0 Lua
payload (`item.lua`, the `ResType` table, en_us text) plus `card_ui/game_art/res_<id>.png`.

## Loadouts tab

Open the page and click the **Loadouts** tab. It mirrors the game's loadout page:

- **Loadout tabs**: one button per loadout (base name or `Loadout<N>`, `current` marked,
  the next tab is the game's unlock tab, shown as a disabled `+`; later tabs are hidden).
  Click one to view it; the change list is
  kept per loadout, so you can prepare changes for more than one.
- **Header**: the loadout name (or `Loadout<N>`), a `Current in game` badge, a `Unsent
  changes` badge when the loadout has edits, and the **Name** box (empty = default name,
  limit from the snapshot `name_len`, usually 16 characters).
- **Gear & Chips**: the 6 gear parts (Emitter, LiDAR, Processor, Controller, Database,
  Battery) with the equipped gear (quality, grade, level, star, name) and 6 chip slots
  each (5 normal + the diamond slot). A slot shows the real chip art, the chip text, the
  chip id and quality. Locked slots say `Locked`; clicking one tells you to unlock it in
  the game first. Click any other slot to open the picker.
- **Skills**: 3 slots for Role, Core and Dome skills. Click a slot to pick one owned skill
  of that type (one skill per slot) or **Empty this slot**. In the game a slot holds a
  list of ids (main skill + sub-skills); the slot shows the main skill and `+N more in
  this slot`, and picking a skill or emptying the slot replaces the whole list through
  the game's `removeSkinSkill` / `tryEquipSkinSkill` calls.
- **Rangers**: 2 ranger docks. Click a dock to pick an owned ranger or empty it.
- **Picker modal**: lists only what the snapshot says the account owns: chips of that
  part (with quality, owned count, `in this loadout ×N`, `also in Loadout N`, weapon) or
  skills of that type or owned rangers. A chip with no free copy (all owned copies already
  embedded in this loadout), a skill already in another slot of the same type, and a
  ranger already in the other dock are shown disabled with the reason. The search box
  filters the rows; **×**, Escape or a click outside closes the modal. **Empty this slot**
  clears the slot.
- **Changes box**: one row per change (Name, Chip, Skill, Ranger) with a `×` to take it
  out, the `target Loadout N` and the exact `loadout.cfg` line, a count
  (`N changes · one save, one clear`) and **Revert all**. Nothing is sent until you press
  **Submit loadout**.
- **Refresh** (`POST /api/loadout_refresh`) pushes `loadout.req` (`token=<hex>`) to app
  storage and waits up to 9 s for `loadout_state.txt` with that token. The live V6.32
  patch answers it on the next game event or panel open (if the game is idle, open or
  close a panel once), writes the snapshot and clears `loadout.req` to `token=`. The page
  keeps the snapshot from `GET /api/loadouts` (cached by the server; a fresh server pulls
  `loadout_state.txt` from the phone once on the first request).
- **Submit loadout** (`POST /api/loadout_deploy`) posts
  `{"g":2,"name":"Farm","chips":[{"part":1,"slot":2,"id":3231001}],"skills":[{"type":"core","slot":1,"id":120101}],"rangers":[{"dock":2,"id":19}]}`
  (only the changed entries). A bad order gets a 400 and nothing is pushed. If a loadout order is still pending on
  the phone (`phone_ops > 0`), Submit fails with a message and nothing is pushed. A good
  order pushes `loadout.cfg` (size + sha256 checked; if the V6.32 patch already read and
  cleared the cfg before the check, the server accepts the push only when the phone cfg
  is the patch's cleared text and `loadout.log` has a `LD SET` line with the order token,
  and the response says the patch already read the order), clears the edits of that loadout and
  polls `GET /api/loadouts` 24 times, 2 s apart until the phone cfg is cleared (`ops=0`,
  no `g=`) and every expected change has a `LD SET` line with the order token: all
  `ok=1` gives `Loadout N done on the phone (…): LD SET | …`, any `ok=0` or missing line
  gives a warning with the failed line(s). After a done order the page asks for a fresh
  snapshot (Refresh).
- The live patch (`ldRun`, `loadout.log`: `LD READY`, `LD STATE`, `LD WAIT`, `LD SET`)
  checks the whole order against the live tables before it changes anything (loadout
  unlocked, chip id in `D._gemConfig` for that part, enough owned copies in
  `_playerRole._gems` for the final layout, slot validity after the loadout switch,
  skill in `ps:getAvailableSkills(type)` with no duplicate id in one type, ranger owned
  and not in both docks, name characters / UTF-8 length). A refused order changes nothing,
  puts the loadout switch back, clears `loadout.cfg` with `ok=0` lines and cannot replay.
  A good order switches to the loadout like the game's loadout tab (`setGemGroup` +
  `setSkillsGroup`), applies each change with the game's own calls (`equipGem` /
  `unequipGem`, the skill slots through `removeSkinSkill` + `tryEquipSkinSkill`, the
  ranger dock table +
  `ranger.deploy`, `setGroupName`), reads each change back, saves once
  (`P:saveGameData(true)`), logs one `LD SET` line per change and clears the cfg to
  `ops=0`. Gear is read only on this tab. No chest, key or diamond is used; chips are
  never added or removed from the bag, only moved inside the loadout from the copies the
  account already owns.
- The same order can be sent by the API alone: `POST /api/loadout_deploy` with the JSON
  shown above; `GET /api/loadouts` returns the snapshot + phone state (`connected`,
  `serial`, `src_sha`, `src_ok`, `phone_ops`, `phone_token`, `recent_log`, `last_log`).
- Unlocked loadouts: `unlocked` is `pr:getGroupNum()` = `#pr._gemSlots`; the next tab in
  the game is its unlock tab and is not shown as a loadout here.
- Live test, API only (2026-12-24, hidden display 36, real server on 8765, phone on
  V6.32 after a hot reload): Refresh gave `cur=1 | unlocked=3 | max=10 | parts=6 |
  slots=6 | skillmax=3 | docks=2 | name_len=22 | bag=214 | askill=2 | aranger=0` (a
  live-created snapshot of 3 loadouts: names `1=''`, `2=''`, `3='fire'`); one Submit
  (loadout 1, part 6 slot 5: 3461001 → 3461101) applied on the next emit and logged
  `LD SET | … | tk=3325e072 | g=1 | kind=chip | at=6:5 | before=3461001 | after=3461101
  | save=ok | cleared=1 | ok=1`, cleared `loadout.cfg` to `ops=0`, and a second Refresh
  showed the new chip (valid=1). That Submit ran on the pre-fix server and got `push
  check failed` although the order had applied; the race fix was then checked with a
  fake adb (3 cases) and the 65-check browser test.
- Live page test (2026-12-24, hidden display 38, phone 37.5–37.9 °C; the owner said to
  go on and not wait for cool-down): real page on `http://127.0.0.1:8765/` in headless
  Chrome (CDP), real button clicks, hidden-display taps only after the new
  `loadout.req` token was on the phone or the deploy response had arrived. Pass A:
  Refresh `ok=true token=8dd1d64c` (state `17:20:35`), chip slot 6:5 picker row
  `#3461101` enabled, change box `chip=6|5|3461101 (target Loadout 1)`, Submit →
  deploy `{"status":200,"ok":true,"token":"d10dc043", … "phone_ops":0}` (the fixed
  already-read path), page status `Loadout 1 done on the phone (1 chip): LD SET | t=
  2026-12-24 17:21:19 | where=emit | tk=d10dc043 | g=1 | kind=chip | at=6:5 |
  before=3461001 | after=3461101 | save=ok | cleared=1 | ok=1`, page then showed
  `LD STATE … 17:21:47 | token=afd6cb02` and chip 3461101 in slot 6:5, `GET
  /api/loadouts` chip 3461101, `phone_ops=0`. Pass B: Refresh `ok=true token=a86d2f8d`
  (`17:26:38`), picker row `#3461001 … owned 1 · also in Loadout 2`, change box
  `chip=6|5|3461001`, Submit → deploy `{"status":200,"ok":true,"token":"673bf3ea", …
  "phone_ops":0}`, page status `Loadout 1 done on the phone (1 chip): LD SET | t=
  2026-12-24 17:27:32 | where=emit | tk=673bf3ea | g=1 | kind=chip | at=6:5 |
  before=3461101 | after=3461001 | save=ok | cleared=1 | ok=1`, `LD STATE … 17:28:22 |
  token=77ebce39 … ok=1`, phone `loadout.cfg` = `# loadout.cfg - cleared by patch
  V6.32 (done)` / `ops=0`, `loadout.req` = `token=`, `GET /api/loadouts`: state
  17:28:22 token 77ebce39, chip 3461001, `phone_ops=0`. Timing lesson: over wireless
  adb in this run `GET /api/loadouts` took 9.3 s and the deploy response 49–63 s, so
  the page test script waits 40–120 s (an earlier 25 s wait missed the deploy JSON).
  After the run the game and scrcpy were stopped; the phone read 42.6 °C after
  `dumpsys battery reset` (it was charging).
- Limits: skill / ranger / name orders were not tested on the phone (headless patch
  test + 65-check fake-phone browser test only); the live page ran in headless Chrome,
  not in a visible window. The patch guards every read with `pcall` and keeps the order
  with `LD WAIT` if a table or method is missing.

`loadout.cfg` format:

```
# loadout.cfg - written by card_ui Loadouts tab (one-shot order: set loadout g and replace the listed entries)
# the V6.32 patch checks every line against the live game tables, applies it, saves once and clears the cfg
token=8ff785e5
g=1
name=Farm2
ops=5
chip=1|2|3710001
skill=dome|1|0
skill=dome|2|130101
ranger=2|20
```

`g=` is the loadout (1..10), `name=` is optional (empty = default name), `ops=` counts the
lines, `chip=part|slot|gid` sets a chip slot (gid 0 = empty), `skill=role|core|dome|slot|id`
sets a skill slot (id 0 = empty; the whole slot list is replaced with this one skill), `ranger=dock|id` sets a ranger dock
(id 0 = empty). A cleared file has no `g=` and `ops=0`. On the phone this file is a
one-shot order: the V6.32 patch reads it, runs the checks and the changes, then writes
`# loadout.cfg - cleared by patch V6.32 (…)` / `ops=0` back and one `LD SET` line per
change to `loadout.log`. `loadout_state.txt` is the snapshot written for Refresh and
`loadout.req` carries its token.

## Role & Shields tab

Open the page and click the **Role & Shields** tab. It is read-only: it sends no order
and changes nothing on the phone. It lists every skill card and shield skin in the game
from `kb/skills.json`, in two panels:

- **Role Cards** (29 entries): every Role skin in game order (generation 1, 2, 3). 26
  have a skill card; 3 have none (X3, the default role, and Party Vanguard, Child of
  Celebration). Each row shows the weapon emblem (`weapon_icon_<weapon>_s`, or
  `weapon_0` when no weapon or General), the name, the quality tag (Q4 Epic to Q7
  Ultimate), the tags **Owned** / **Not owned**, **Default** (X3) and **No skill card**,
  then `#id · Gen N · Weapon: <name>` (or `Weapon: all weapons` / `Weapon: none`) and
  `Needs <base card>` for a generation 2 or 3 card that needs its base card.
- **Shields** (13 entries): every Shield (Dome) skin in game order. 11 have a shield
  skill; 2 have none (Energy Shield, the default shield, and Jubilee Aegis). Each row
  shows the shield icon (`game_art/res_10023.png`), the same tags, and
  `#id · Gen N · Shield HP +N · Shield HP +N%` when the skin gives a shield bonus
  (Jubilee Aegis: `Shield HP +10%`).
- The skill text is the game text with the value slots filled by the smallest to the
  largest skin level value (for example `… releases the skill 1 to 5 additional times`),
  and the line below gives the values for skin levels 1 to 5 (`Skill values (Lv 1–5):
  {0} = 1 / 2 / 3 / 4 / 5`). Entries with no skill card show their lore text (X3, Energy
  Shield) or `No skill card in the game's Skill Card list.` (Party Vanguard, Child of
  Celebration, Jubilee Aegis — its game text is `None`).
- **Owned** comes from the loadout snapshot on the phone (`loadout_state.txt`, the
  `askill=type|id|…` lines: the skills the game lists as available for this account),
  the same data the Loadouts tab uses. Role ids go to Role Cards and dome ids to Shields.
  Entries without a skill card have no Owned tag (the game never lists them).
- The line under the search box counts `29 role cards · 13 shields · N owned` and shows
  the snapshot time (`Snapshot 2026-12-26 09:00:00`) or `No loadout snapshot yet`.
  **Refresh** reuses the Loadouts tab refresh (`POST /api/loadout_refresh` → pushes
  `loadout.req`, waits for `loadout_state.txt` with that token) and then reloads
  `GET /api/skills`. The status bar shows the refresh result; the phone line shows the
  phone state and the last `loadout.log` line.
- The search box filters by name, id, weapon, base card, skill text, quality, generation
  and panel name (`role`, `shield`, `dome`).
- `GET /api/skills` returns the catalog and the phone state: `types`, `items`, `owned`
  (`{role: [ids], dome: [ids]}` from the snapshot `askill` lines), `state` (`t`, `token`,
  `cur`, `unlocked`, or `null` without a snapshot), `state_name`, `cfg_name`,
  `payload_size`, `payload_sha` and `phone`. The server checks the catalog on load
  (`load_skill_catalog`: types, item ids, quality, generation, `vals` shape, the `{0}` /
  `{1}` slots in the skill text, no `vals` on entries without a skill card, required
  card ids exist) and returns 500 if `kb/skills.json` is bad.
- `kb/skills.json` comes from `python recon/skillkb.py --emit`: the 8.2.0 Lua payload
  (`skin_role.lua`, `skin_dome.lua`, `duplicate_define.lua` with the duplicate-define
  emulation for `_NNN` refs), the `en_us` text (tags such as `<link=…>`, `<u>` and
  color tags are removed; the link text stays, for example `[Bond Effect]` and
  `[Paralyze]`) and the weapon names from `kb/chips.json`. Skill values come from the
  skin level params (`_skillLevelParamShow` / `_skillLevelParam` / `_skillLevelParam2`
  for Role; `_effect` and `_skillLevelParam` for Dome); refs such as `_1232` expand to
  five values. Defaults come from the game constants (`DEFAULT_ROLE_SKIN` 120101,
  `DEFAULT_DOME_SKIN` 140101).
- Checks: `test_server.py` has 27 new checks (catalog counts, fields and text
  invariants, owned mapping from a snapshot sample, non-role/dome `askill` lines ignored
  and duplicate ids collapsed, 9 bad catalog files refused, `GET /api/skills` over HTTP
  with and without a snapshot); 82/82 PASS. `recon/skillkb.py --emit` writes the same
  `kb/skills.json` bytes (no git diff). A headless Chrome test against the server with a
  fake phone (25 checks) passed:
  tab hidden until clicked, panels 29 + 13 entries, quality names, owned marks for role
  120201, 120903 and dome 140701, no-skill entries, value lines for 120502 and 120903,
  link text kept (`[Bond Effect]`, `[Paralyze]`), range fill `10 to 20` / `1 to 5`,
  search, 42 sprites loaded, 390 px width, no console errors. **Refresh** was not
  clicked in the browser test (the reload after Refresh is covered by the server test
  only); no phone test was done (the page reads the snapshot from `loadout_state.txt`,
  the patch is unchanged).

## Phone browser on Wi-Fi (LAN mode, 2026-12-24)

- Server: `python server.py --lan` (or `start.sh --lan`) binds `0.0.0.0:8765` and prints
  `card_ui: phone/lan link: http://<lan-ip>:8765/?key=<32 hex>` (here
  `http://192.168.1.83:8765/?key=…`). The key is in `lan_key.txt` (32 hex chars, made on the
  first `--lan` start, gitignored; delete it with the server stopped to make a new one).
  Without `--lan` the server stays loopback-only.
- Gate for requests from other devices (`Handler._lan_gate`): the client IP must be a
  private network address; the Host header must be this computer's name or one of its IPv4
  addresses (stops DNS rebinding); the pairing key must be present in the HttpOnly cookie
  `card_ui_key` (set by `GET /?key=<key>`, which answers 302 to `/`) or in the `X-Card-Key`
  header (constant-time compare). Missing or wrong key = 401 (API JSON or a small page with
  no app data); unknown Host = 421. POST also needs `Content-Type: application/json`, a
  body of at most 64 KB, and Origin equal to the page's own host and port (loopback
  origin or no Origin for the API with the key). Loopback (this computer) still needs no
  key. The Host allowlist is checked for loopback requests too (a spoofed Host gets 421,
  so a DNS-rebinding page cannot read the API). Responses add `X-Content-Type-Options:
  nosniff`, `Referrer-Policy: no-referrer` and `X-Card-UI-Mode: lan|local`; the request
  log includes the client IP and redacts `key=` in request lines.
- Cookie: Chrome on Android did not send a `SameSite=Strict` cookie on the top-level
  redirect back to `/` (the `?key=` link set the cookie, then `/` got 401 while
  `fetch('/api/state')` got 200). The cookie is `SameSite=Lax` now: `?key=` → 302 → `/`
  200. Lax is not sent on cross-site POSTs, and `do_POST` also checks Origin.
- Access checks (local script `local-only/lan_gate_test.sh`, real server,
  `http://192.168.1.83:8765` from the laptop so the client is non-loopback): 33/33 PASS.
  Loopback 200 with no key; loopback with `Host: evil.example` 421; `X-Card-UI-Mode: lan`
  header; LAN no key 401 (page, API, static files, POST); wrong key 401; unknown Host 421;
  pairing 302 + `Set-Cookie: card_ui_key=…; HttpOnly; SameSite=Lax` + `Location: /`; page,
  static file, sprite, `/api/state` 200 with the cookie or `X-Card-Key`; wrong cookie 401;
  POST with cookie and same-origin Origin passes auth (empty order `{"add":[]}` → 400,
  nothing pushed); evil Origin, wrong port, `Origin: null` or `text/plain` → 403; `--host
  192.168.1.83` without `--lan` → exit 2; `--lan --host 8.8.8.8` → exit 2. Request log:
  the pairing line reads `GET /?key=<redacted>`, never the raw key.
- Launcher: `open_ui.vbs` counts the server as up only when `GET /` on 8765 has the
  card_ui title and `X-Card-UI-Mode: lan`; if a card_ui server already runs on 8765
  without `--lan`, it tells the user and stops (the phone link would be off). Checked
  with `cscript //nologo open_ui.vbs --check` (exit 0, `0.0.0.0:8765` listener as
  `python.exe … --port 8765 --no-browser --lan`).
- Phone (Wi-Fi IP 192.168.1.33, laptop 192.168.1.83, same /24): `pythonw.exe` was
  blocked by Windows Firewall (phone `curl` timed out, rc=28; Public **Block** rule for
  `pythonw.exe`, Public **Allow** rule for `python.exe`). The server now runs as
  `python.exe` (hidden via `open_ui.vbs`); the phone reached it at once. Phone `curl` via
  adb: no key 401; pairing link 302; page 200 (103,373 B, 0.07 s); `/api/state` 200. No new
  firewall rule was added (the elevation prompt timed out twice); the existing
  `python.exe` rule is used and the pairing-key gate is the protection.
- Phone browser (private scrcpy display 40; display 0 stayed on the owner's app the whole
  time): the default Samsung Internet on display 40 showed a black window; Chrome
  `com.android.chrome/com.google.android.apps.chrome.Main` opened there and worked. Chrome
  first showed `ERR_LOCAL_NETWORK_PERMISSION_MISSING`; Android 17 needs the nearby-devices
  / local network permission, so `adb shell pm grant com.android.chrome
  android.permission.ACCESS_LOCAL_NETWORK` was run (the prompt was "Allow Chrome to find,
  connect to, and determine the relative position of nearby devices?"). The page was
  driven in that real phone Chrome tab through its DevTools socket (`adb forward tcp:9336
  localabstract:chrome_devtools_remote`); only the card_ui tab was used.
- **1,000 Gold from the phone browser**: Resources tab → Gold box `1000` → order box `Gold
  +1,000 · #10001 coin`, count `1 in order (1,000 total)`, Send order enabled → Send order
  → `POST /api/res_deploy` from 192.168.1.33 → 200; page status `Sent resource order to
  the phone (209 bytes): 1,000 Gold. The V6.32 patch adds it …`; phone `resgrant.cfg` =
  `add=10001:1000`; page phone line showed `#10001 ×1000 (order pending)`. The V6.32 game
  was already running in the background; it was brought to display 40 with `am start
  --display 40 -n com.cyberjoy.x3/com.unity3d.player.UnityPlayerActivity` (delivered to
  the running instance) and the patch ran the order on the next emit: `RES ADD |
  t=2026-12-24 21:24:54 | where=emit | id=10001 | key=coin | qty=1000 | before=40711 |
  after=41711 | delta=1000 | save=ok | cleared=1 | ok=1`; phone `resgrant.cfg` =
  `# resgrant.cfg - cleared by patch V6.32 (order done)` / `add=`. The page showed the
  green sent status; its final poll did not refresh after the game took the display.
  Cleanup (`v632_cleanup.sh 40`): game and scrcpy stopped, virtual display gone, Samsung
  Internet stopped, `stay_on` 15, battery reset, display 0 not touched; phone 32.4 °C
  before, 39.3 °C after. The server left running is the `open_ui.vbs --check` one
  (`python.exe … --port 8765 --no-browser --lan`), `http://127.0.0.1:8765/` 200.
- Limits: only the single-item Gold order was sent from the phone browser; the other tabs
  were not exercised in phone Chrome. Chrome keeps the `ACCESS_LOCAL_NETWORK` grant.
  The two card_ui tabs opened in the phone's Chrome could not be closed at cleanup (the
  DevTools socket stopped answering after the game took display 40); close them on the
  phone if they are still in Chrome's tab list. The LAN link is plain HTTP (no TLS): the
  key and cookie travel in clear text on the local network. The moved game session was stopped in cleanup (its saved game data
  stays; the order saved with `save=ok`).

## Server reliability fixes (2026-12-25, fake-phone test + live server check)

- Local live state: `cardfilter.cfg` and `chipfilter.cfg` are removed from git (`git rm
  --cached`) and added to `.gitignore` with `*.cfg.tmp` and `*.push.tmp`; the files stay
  on disk. Page use no longer makes the worktree dirty.
- Pending-order guard: `POST /api/res_deploy`, `POST /api/chip_deploy` and
  `POST /api/loadout_deploy` read the phone cfg before the push (`read_phone_cfg`: `if
  [ -f ... ]; then cat ...; else echo __CARD_UI_NOFILE__; fi`, so a missing file is not
  confused with an adb error). A non-empty order (non-empty `add=`, `chip=` / `del=`,
  `g=` / `ops=`), bad cfg text, or a failed adb read returns 502 with a message and
  nothing is pushed. A cleared cfg (`add=`, `chip=0`, `ops=0`) or a missing file lets
  the order through. A second Send cannot overwrite an order that the patch has not run
  yet; the refused chip Send also keeps the local pick.
- `write_cfg` is atomic (temp file + `os.replace`, under `CFG_LOCK`), like
  `write_chip_cfg`. Card deploy pushes its own `.push.tmp` snapshot. Every push check
  reads size and sha in one adb shell call (`remote_size_sha`).
- Phone status cache: `cached_phone(kind, fetch)` keeps each tab's phone status
  (`cards`, `chips`, `res`, `loadouts`) for `PHONE_TTL = 1.5 s`, runs one fetch per kind
  at a time, and returns a copy. `fresh=True` waits for a fetch that is already running,
  bumps the kind's generation and refetches; a fetch that started earlier cannot put its
  older result back. Card deploy and Load from phone call `build_state(..., fresh=True)`;
  chip, resource and loadout deploys and Refresh use `fresh=True` too, so no response
  carries the old phone state while a GET is in flight. adb no longer runs under `LOCK`:
  `LOCK` covers catalogs and local cfg files only; `PHONE_LOCK` runs one phone order or
  refresh at a time; `CFG_LOCK` guards the fixed `.tmp` names. `/api/state` has the same
  500 JSON guard as the other GETs.
- Socket timeout: `Handler.timeout = HTTP_TIMEOUT` (30 s). An idle client socket was
  closed after 30.0 s (raw socket, partial request).
- Page (`index.html`): `apiFetch` wraps every call (20 s for GET and local saves, 60 s
  for deploys, Load from phone and Refresh) with `AbortController` and reads the body
  inside the timeout (a stalled body also stops); a timeout shows `request timed out
  after N s (check the computer server and Wi-Fi)`. On `visibilitychange` back to
  visible (and `pageshow` from the back/forward cache) the page refreshes the phone
  status of the current tab, reloads that tab if its first load failed, and wakes the
  2 s order polls (`pollWait` / `wakePollWaiters`) so a hidden-tab throttled poll checks
  at once.
- Checks: `python mod/flip-all/card_ui/test_server.py` (fake phone, no real cfg, stdlib
  only) 55/55 PASS: atomic cfg writes, cache TTL / copy / single flight / fresh read
  over an in-flight fetch, pending guard for res, chip and loadout (pending, cleared,
  missing, bad text, adb error), no push on refusal, local pick kept, one-shot clear
  after success, one-call size+sha, card deploy snapshot and `src_ok`, card deploy and
  Load from phone fresh over a warm cache, and in-process HTTP: parallel `/api/chips` +
  `/api/resources` faster than the serial sum, repeat GET from the cache,
  `POST /api/selection` and `/api/chip_selection` under 0.4 s while a 0.5 s-per-call adb
  GET runs, 502 on a pending res or chip order, 400 on a bad order. Inline page script:
  `node --check` exit 0; 0 raw `fetch(` calls outside `apiFetch`; 19 `apiFetch(` call
  sites; `apiFetch` behavior in Node (`api_fetch_timeout_test.mjs`): 3/3 PASS (JSON,
  stalled headers, stalled body). Live server on 8765 (`open_ui.vbs --check`, `--lan`,
  `0.0.0.0:8765`): LAN gate test 33/33 PASS; read-only GETs with the real phone: warm
  `/api/state` 0.78 s, `/api/chips` 1.05 s, `/api/resources` 0.67 s, `/api/loadouts`
  0.85 s; 4 parallel cold GETs 1.62–1.76 s each, wall 2.17 s (2.20 s on an earlier run;
  was 8.5–10.5 s wall); 4 parallel GETs again within the TTL 0.59 s wall; all four
  `ok=true`, connected, `src_ok=true`. On the earlier run the request log showed
  `GET /?key=<redacted>` and 0 raw-key lines.
- Audit follow-up (same day, one auditor pass): fixed the reproduced stale-status race
  (card deploy / Load from phone now `fresh=True`, with the cache generation guard) and
  the fail-open guard on adb errors (marker read, refuses on rc != 0); added the
  committed test `test_server.py`.
- Not checked live before the phone run: the page changes were checked by syntax and
  an API-level Node test only; the chip and loadout second-Send refusals are covered by
  `test_server.py`, not by a live phone order.
- Live phone-browser check (2026-12-25, private scrcpy hidden display 42, display 0 not
  touched, phone 35.6–37.7 °C): real server on 8765 (`--lan`), phone Chrome on
  `http://192.168.1.83:8765/` (pairing link), driven through its DevTools socket (`adb
  forward tcp:9336 localabstract:chrome_devtools_remote`); real touches by CDP
  `Input.dispatchTouchEvent`; Home and app switches only with `input -d 42 keyevent
  KEYCODE_HOME` / `am start --display 42`. Wireless adb dropped twice before the run: it
  was connected again by hand with `adb connect 192.168.1.33:39445` the first time, and
  came back by mDNS (`adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp`) the second time.
  - Phone status refresh on return, 3 cycles (times count from the `am start` command):
    (1) Resources tab visible → Home (`visibilityState` hidden) → Chrome back: visible at
    +0.30 s, one `GET /api/resources` at +446 ms, no other request and no reload; (2)
    hide, laptop API pushed a 1 Gold pending order (`add=10001:1`, 206 B), hidden page
    still showed `add= (no pending order)` → Chrome back: `GET /api/resources` at
    +428 ms, `renderResPhone()` at +311 ms, phone line became `phone cfg: #10001 ×1
    (order pending)`; (3) hide, restored the pre-test cleared `resgrant.cfg` (58 B, sha
    `32472c16…`), hidden page still showed `order pending` → Chrome back: GET at
    +370 ms, line `add= (no pending order)`. (The 1 Gold probe was never run; the
    cleared cfg was put back.) The first hide of cycle (2) went long (~9.3 min): the
    main test script's done check missed the trailing `| ok=1` in the `RES ADD` line, so
    its loop ran its full 110 s and the tool call hit its 300 s timeout before Chrome
    was brought back; follow-up scripts finished the return. During that long hide
    Chrome reloaded the tab once (fresh init GETs of `/api/chips`, `/api/resources`,
    `/api/loadouts`, `/api/state`; the render counter was gone; likely tab discard).
    Cycles (2) and (3) are the repeat run with short hides on that fresh page; it did
    not reload there.
  - **1,000 Gold from the phone browser**: typed `1000` in the Gold box with a real
    touch (order box `Gold +1,000 · #10001 coin`), real touch on **Send order** →
    `POST /api/res_deploy` 200 (response 1.25 s after the touch, page status at 1.3 s),
    page status `Sent resource order to the phone (209 bytes): 1,000 Gold. …`, phone
    line `phone cfg: #10001 ×1000 (order pending)`;
    phone `resgrant.cfg` 209 B sha `aee7943c…` (`add=10001:1000`). A second touch 150 ms
    later (POST in flight, button disabled) gave no second POST. The game (running in
    the background on display 0) was moved to display 42 and ran the order on the next
    emit: `RES ADD | t=2026-12-25 14:16:36 | where=emit | id=10001 | key=coin |
    qty=1000 | before=43517 | after=44517 | delta=1000 | save=ok | cleared=1 | ok=1`;
    phone cfg cleared (`add=`).
  - **Second Send at once refused**: typed `1000` again and touched **Send order** right
    away while the first order was pending (game paused in the background) → `POST
    /api/res_deploy` 502 (response 0.44 s after the touch, page status at 0.7 s), page
    status `Send failed: a resource order is already pending on the phone (1 item in
    resgrant.cfg). Let the V6.32 patch apply it (open or
    close a panel in the game) before the next Send.`; the typed `1000` stayed in the
    box, phone line still `order pending`, phone `resgrant.cfg` unchanged (209 B, same
    sha `aee7943c…`), nothing pushed.
  - Cleanup: CDP tab close was sent to the two card_ui tabs (the second answered
    `Target is closing`); Chrome, the game and scrcpy were force-stopped (0 virtual
    displays, no Chrome or game process after), the adb forward was removed,
    `stay_on_while_plugged_in` is 15 again and the battery is reset; phone `resgrant.cfg`
    58 B sha `32472c16…` (same as before), `resgrant.log` 29 → 30 lines (only the new
    `RES ADD` line), phone `cardfilter.cfg` / `chipfilter.cfg` / `loadout.cfg` /
    `loadout.req` and local `cardfilter.cfg` / `chipfilter.cfg` unchanged, no extra
    files. No command targeted display 0 (the owner switched apps there during the run:
    Twitter, WhatsApp, then Instagram). The background game session moved to display 42
    ran the order and stayed in front there for ~9 min until cleanup: it wrote 2 extra
    autosave markers in `reveal.log` (`lever re-planted (was 33068)` / `(was 33048)`;
    3731 → 3733 lines) and was stopped in cleanup (the order saved with `save=ok`).
    33 MB hidden-display recording in temp (`D:/cache/tmp/opencode/scrcpy_ui_20261225.mkv`).
    Limits: only the Resources tab was exercised in phone Chrome.

## Files

| file | role |
|---|---|
| `server.py` | local HTTP server + JSON API + adb push/pull + the five game-look static files (`/game_theme.css`, `/game_card_art.css`, `/game_chip_art.js`, `/game_card_art.js`, `/game_fx.js`) + the page icon (`/card_ui.ico`) + the game sprites (`/game_art/<name>.png`, name check `^[A-Za-z0-9_]+\.png$`, other paths 404) (`/api/state`, `/api/selection`, `/api/deploy`, `/api/load_phone`, `/api/chips`, `/api/chip_selection`, `/api/chip_deploy` with optional `del` ids, `/api/resources`, `/api/res_deploy`, `/api/loadouts`, `/api/loadout_refresh`, `/api/loadout_deploy`, `/api/skills`); `--lan` = Wi-Fi mode (binds `0.0.0.0`, pairing-key gate, `lan_key.txt`) |
| `index.html` | the page: Cards tab (type toggles, card toggles, search, deploy, phone status), Chips tab (chip type list, tier tags, quality and slot picker, Remove buttons, order list, picked chip box, Clear / Send buttons, chip phone status) Resources tab (5 group panels, quantity box per item, derived order box, Clear / Send buttons, resource phone status) and Loadouts tab (loadout tabs, header with name box, gear and chip slots with real chip art, Role / Core / Dome skill slots, ranger docks, change list box, chip / skill / ranger picker modal, Refresh / Submit buttons, phone status), Role & Shields tab (Role Cards and Shields panels, skill text and Lv 1–5 values, Owned / Not owned / Default / No skill card tags, search, Refresh, phone status) |
| `game_theme.css` | game look for the whole page from the game palette (`ColorDefine.lua`): panels, tabs, quality colors, order list, Remove button, picked box, Resources rows and quantity boxes, Loadouts view, change list and picker modal, Role & Shields rows and tags, FX canvas |
| `game_card_art.css` | styles for the sprite cells: weapon emblem (`.gc-weapon-art`, `.gc-card-art`) and chip cell (`.gc-chip`, frame, chip art, slot glyph) |
| `game_chip_art.js` | `GameArt.chipIcon({part, q, id})` → HTML of the game chip cell (`<span class="gc-chip">` with frame, chip art and slot glyph `<img>`); `GameArt.qualityName(q)` (quality colors are the `--q1..--q7` tokens in `game_theme.css`; slot names come from the catalog in the page) |
| `game_card_art.js` | `GameArt.weaponIcon(weaponId, size)` → game weapon emblem `<img>` (`weapon_0` = no weapon); `GameArt.cardArt(card, weaponId, opts)` → the same emblem, as the game skill card does; `GameArt.weaponHue(weaponId)` → panel stripe color (weapon names come from the catalog) |
| `game_art/` | 99 real game PNGs from the Rogue Defender 8.2.0 APK (Unity `weapon.ab`, `item.ab`): `weapon_0..13.png` (weapon emblems), `chip_1..7.png` (chip art), `chip_frame_1..7.png` (quality frames, `item_bg_*`), `slot_1..6.png` (slot glyphs, `item_equip_icon_*`), `res_<id>.png` (65 resource icons, `item_<id>`: Gold, Diamond, shapers, keys, materials…) |
| `game_fx.js` | `GameFX` canvas backdrop (`#fx`) behind the page content; small burst effect on button taps |
| `start.sh` | launcher (adds the Android SDK platform-tools folder to PATH, starts `server.py`; passes `--lan`, `--port`, `--no-browser`) |
| `open_ui.vbs` | desktop launcher: starts the server hidden (`python.exe`, `--port 8765 --no-browser --lan`) when it is not up, then opens http://127.0.0.1:8765/ (`--check` = start/test only, no browser) |
| `lan_key.txt` | local LAN pairing key (32 hex chars, made on the first `--lan` start; gitignored; delete it with the server stopped to make a new key) |
| `test_server.py` | fake-phone test of the server and HTTP API (stdlib only, no phone, no real cfg files): `python mod/flip-all/card_ui/test_server.py` → `RESULT PASS (82 checks, 0 failed)` |
| `make_shortcut.ps1` | puts the **Card Filter & Chip Picker** shortcut on this Windows desktop (runs `open_ui.vbs`, icon `card_ui.ico`) |
| `card_ui.ico` | shortcut icon (256 px icon of the game's real Q7 Ultimate chip cell: frame, chip art, Controller badge) |
| `../cardfilter.cfg` | the saved card selection (local file, gitignored; written on each change, pushed on deploy) |
| `../chipfilter.cfg` | the saved chip pick: one exact chip item id (`chip=`, 0 = none; local file, gitignored; written by the Chips tab, pushed by **Send order** / **Send to bag**; the phone copy of a deploy may also hold one-shot `del=` ids) |
| `../loadout.cfg.push.tmp`, `../loadout.req.push.tmp` | temporary local copies of a loadout order (`loadout.cfg`) and a refresh request (`loadout.req`), written by the Loadouts tab, pushed to the phone, then deleted; the patch clears the phone copies (`ops=0`, `token=`) |
| `../resgrant.cfg.push.tmp` | temporary local copy of a resource order (`add=<id>:<qty>[,<id>:<qty>…]`), written by the Resources tab **Send order**, pushed to the phone `resgrant.cfg`, then deleted; the patch clears the phone copy |
| `../../../kb/chips.json` | the chip catalog (133 types, 1375 chip items, 552 tiers) |
| `../../../recon/chipkb.py` | builds `kb/chips.json` from the Lua payload (`--emit` writes it) |
| `../../../kb/resources.json` | the resource catalog (65 items in 5 groups: id, key, name, desc, quality, group, bag, cap, type, icon; `max_qty` 9,999,999) |
| `../../../recon/reskb.py` | builds `kb/resources.json` from the Lua payload (`--emit` writes it; also checks the 65 `res_<id>.png` icons) |
| `../../../kb/skills.json` | the role card and shield catalog (29 Role skins, 13 Shield skins; quality, generation, weapon, base card, skill text, per-level values, shield HP bonus; `default` and `skill` flags) |
| `../../../recon/skillkb.py` | builds `kb/skills.json` from the Lua payload (`--emit` writes it) |

## Notes

- Open the page through the server (`http://127.0.0.1:8765/`, or the `--lan` link on the
  phone), not from the file system: the five game-look CSS/JS files and the `game_art/`
  sprites are served by `server.py` from the `card_ui` folder.
- The catalog comes from `kb/upgrades.json` (264 cards, `type` is the weapon tree; on
  live 8.3.1 this is `_belongWeapon`). The counts match the live `CF READY`
  `belong_hist`.
- A phone running the V6.32 patch is needed for loadout orders, V6.31+ for resource orders
  and chip grants / chip removals (`del`) / **Send order** / **Send to bag**, and V6.28+ for
  card filter deploys.
  All deploys check the phone's `src.lua` sha256 against `patch_flipall_v5.lua` and refuse
  with a message if the phone is on an older patch; run `hot_reload.sh` first. A V6.27
  patch still applies its hard-coded six-type ban.
- Default (no `--lan`): the server binds to loopback only, accepts JSON POSTs from loopback
  origins only, and caps the request body at 64 KB. With `--lan` it listens on the Wi-Fi
  (`0.0.0.0`) but other devices need the `lan_key.txt` pairing key, a private client IP, a
  known Host header and (POST) a same-host Origin; see "Phone browser on Wi-Fi (LAN mode)".
