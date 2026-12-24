# flip-all: All Assemble board read + Elite monitor + ad skip + battle fast-forward + card filter + chip grant / chip remove + resource grant (current)

> **CURRENT LINE (2026-12-24): V6.31 resource grant — `add=<id>:<qty>` pairs add currencies and items directly to the bag (`resgrant.cfg` + `card_ui` Resources tab, `resgrant.log`).**
> Payload: `patch_flipall_v5.lua` (167,109 B, sha `9e1a7282…`, CRLF). V6.31 adds the `card_ui` **Resources** tab (third tab): 65 currencies and items from `kb/resources.json` (made by `recon/reskb.py --emit`; 5 groups: Currencies, Points & extras, Basic bag, Event bag, Shapers; real 8.2.0 icons `game_art/res_<id>.png`, 34 → 99 PNGs) with a quantity box on each row; the page builds the order from the typed quantities and **Send order** (`POST /api/res_deploy {"add":[{"id":..,"qty":..},...]}`) pushes `resgrant.cfg` (`add=<id>:<qty>[,<id>:<qty>…]`, max 32 pairs, qty 1..9,999,999, no duplicate id) to app storage (size + sha256 checked; the phone must run the V6.31 patch; the server pushes a temp `resgrant.cfg.push.tmp` and deletes it after the push). On the next `SimpleEvent.emit` or `openPanel` hook the live patch logs `RG READY` once per chunk (`item_cfg=`, `src=`, `ops=`, `add=`), checks every id against the live `D._itemConfig` (a real `_props` currency/resource item, `_type == 1` ResType or 11001; 10004 exp and 10040 lottery ticket are refused) and checks that the new total stays strictly below the item's game limit (`_checkVal`: Gold 500,000; Diamond 50,000; Stamina 5,000; Chest Key 998; shapers 5; items without a limit stop at 9,999,999), then adds each item through the game's own call `P._playerAsset:increaseAssetNum(id, qty, D.LogWay.claim_mail)`, reads the count back with `getAssetNum` (delta must equal qty), saves once with `P:saveGameData(true)`, logs one `RES ADD` line per item (`where=`, `id=`, `key=`, `qty=`, `before=`, `after=`, `delta=`, `save=`, `cleared=`, `ok=`, `err=` on a fail) to `resgrant.log`, and writes the phone cfg to `# resgrant.cfg - cleared by patch V6.31 (order done)` / `add=`. All items are checked before any add: if one item fails, nothing is added and the bad items log `ok=0` with the reason (an error in a game call mid-order is different: items already added stay in the bag and are saved, and the page reports a warning, not done). A game that is not ready keeps the order (`RG WAIT` once, next hook tries again). No chest, key, diamond or draw is used. The page clears its order after a good Send and polls `GET /api/resources` (24 polls, 2 s apart) until the phone cfg is `add=` and a new `RES ADD` line for the last item of the order is in `resgrant.log`. Not yet run on the phone (the phone still runs the V6.30 craft; `hot_reload.sh` pushes V6.31). Headless test: `test_resgrant.py` (62 checks); headless browser test against a fake phone: 38 checks.
>
> V6.30 line (2026-12-23, still in V6.31): **V6.30 chip grant / chip remove — `del=` removes chips, `chip=` adds one, both directly to the bag (chipfilter.cfg + card_ui, chipgrant.log).**
> Payload: `patch_flipall_v5.lua` (154,106 B, sha `b5f95f9d…`). V6.30 adds a one-shot `del=<id>[,<id>…]` key to `chipfilter.cfg`: the patch removes one chip of each listed id in that order through the game's own calls (`P._playerAsset:decreaseAssetNum(id, 1, D.LogWay.chip_merge)` → `increaseAssetNum(id, -1)` → `PlayerRole:changeGemNum(id, -1)`), logs one `CHIP DEL` line per chip, then adds the `chip=` chip (`CHIP GRANT` line) as in V6.29. All ids are checked first: if any id is not a live gem, the whole order is refused and no chip is touched. One `P:saveGameData(true)` and one cfg clear (`chip=0`, no `del=` left) cover the whole order; a chip with count 0 logs `ok=0` and the other ops still run. `card_ui` `POST /api/chip_deploy` accepts an optional `"del": [chip ids]`; `CG READY` has a new `del=` field; `last_log` also accepts a `CHIP DEL` line. `card_ui` Chips tab (2026-12-24): each slot option has a **Remove** button that puts one chip of that item in the order list (remove rows first, then the add row; up to 16 removes); one **Send order** pushes `del=` + `chip=` in one push, clears the local pick (`chip=0`, server side) and the page order, and polls `GET /api/chips` (24 polls, 2 s apart) until the phone cfg is cleared and a new `CHIP DEL` / `CHIP GRANT` line belongs to the order. **Live on 2026-12-23 (hidden display, cold boot with the V6.30 craft)**: `hook ready V6.30 src=153751 gen=1`, `CG READY | t=2026-12-23 16:17:51 | where=emit | gem_cfg=1375 | src=file | chip=0 | live_chip=0 | del=-`; `POST /api/chip_deploy {"chip":3440025,"del":[3710012,3740025]}` gave `CHIP DEL | where=emit | chip=3710012 | q=7 | slot=1 | eff=12 | before=1 | after=0 | delta=-1 | dirty=1 | save=ok | cleared=1 | ok=1`, `CHIP DEL | where=emit | chip=3740025 | q=7 | slot=4 | eff=25 | before=1 | after=0 | delta=-1 | dirty=1 | save=ok | cleared=1 | ok=1`, `CHIP GRANT | where=emit | chip=3440025 | q=4 | slot=4 | eff=25 | before=0 | after=1 | delta=1 | dirty=1 | save=ok | cleared=1 | ok=1`, phone cfg `chip=0`; the bag on the hidden display then shows the NEW **Controller chip · Epic · Restore shield HP by 2 for each enemy killed** and no Ultimate (Q7) chip. `src.lua` 154,106 B sha `b5f95f9d…`, craft 93,464 B sha `971dbe87…` (the live order ran on the 153,751 B build, sha `b8fea6ea…`, craft 93,164 B sha `349ace82…`); see "V6.30 live test" below. Audit follow-up: a resent identical order now runs again after a clear (`CG.last` is kept only when the cfg could not be cleared, `cleared=0`), the payload header says v6.30, `card_ui` has one cfg parser (`parse_chip_cfg`), and `test_chipgrant.py` has 48 checks. Cold deploy: `deploy_v68.sh` (`EXPECT_BYTES`/`EXPECT_SHA` now pin the V6.30 payload).
>
> V6.29 chip grant (`chipgrant.log`; still in V6.30): the `card_ui` Chips tab **Send to bag** button pushes `chipfilter.cfg` (`chip=<id>`) to app storage. On the next `SimpleEvent.emit` or `openPanel` hook the patch reads the file and logs `CG READY` once per chunk (`gem_cfg=`, `src=`, `chip=`, `live_chip=`, `del=`). It checks that each id is a live gem (`3000001..3999999`, `D.isGem`, an entry in `D._gemConfig`), then grants exactly one chip through the game's own calls: `P._playerAsset:increaseAssetNum(id, 1, D.LogWay.chip_merge)` → `PlayerRole:changeGemNum(id, 1)` (bag table `_gems`, `GET_CHIP` task, `gem.new.dirty` / `gems.dirty`, red dot, `_gemsDirty`), then `P:saveGameData(true)` (remote + local). It writes one `CHIP GRANT` line (`before=`, `after=`, `delta=`, `dirty=`, `save=`, `cleared=`, `ok=`) and rewrites the phone cfg to `chip=0`, so an order runs once (send again for another chip). One order = one attempt: every terminal failure (bad id, not a live gem, count did not change as asked, save error) logs `ok=0` and also clears the phone cfg to `chip=0`, so a failed order never replays in a later session. Only a game that is not ready yet (`D` or `P` missing) keeps the order: it logs one `CG WAIT` line (no `CHIP` line) and the next hook call tries again. No chest, key, diamond or draw counter is used and the chest panel does not open. `chip=` is one exact chip item: `3000000 + quality*100000 + slot*10000 + effect`; the game's quality names are Q1 Common, Q2 Great, Q3 Rare, Q4 Epic, Q5 Legendary, Q6 Mythic, Q7 Ultimate (the green Q2 tier is the closest to "uncommon").
>
> Previous line (2026-12-22): **V6.28 card filter** — `cardfilter.cfg` + `card_ui` deck builder. Payload 140,633 B, sha `26ce6251…`; deploy `deploy_v68.sh` (then pinned V6.28). Live on 2026-12-22 (hidden display): `src.lua` 140,633 B, craft 85,356 B sha `665fbd58…`, `cardfilter.cfg` 121 B sha `56a90a87…`; live `CF READY` showed `ban_cards=118 | by_belong=118 | cfg_src=file`; see "V6.28 live test" below.
> V6.26 lets the running patch swap itself for a new `src.lua` without a restart. `hot_reload.sh [source.lua]` pushes the source to app storage (`src.lua`), verifies size and sha256, writes `reload.flag`, and polls `hotreload.log` for `HR OK`. The active chunk checks for the flag in `openPanel`, `requireLua`, `C.tryStartAd`, `SimpleEvent.emit`, the save writer and the card draw. It removes the flag, parses and runs `src.lua` (`HR START`, then `HR OK | gen=a->b`). Every wrapper in the payload is generation-gated: a chunk takes a fresh generation (`_G.__RV_GEN` load counter, `_G.__RV_ACTIVE` active generation), the newest generation acts, and older layers pass through to their saved original. A source with no hot-reload core is refused (`HR ERR | where=policy`); a parse error or a missing `src.lua` leaves the old generation active; a runtime error rolls back (`HR ROLLBACK`) to the old generation and restores the old craft in `<owner>.bin` and `self_craft.bin`. A good load plants the new craft once (`hot craft planted`; same-size crafts too), so the next cold boot also runs the new version. The first V6.26 install still needs one `deploy_v68.sh` (V6.25 has no watcher); after that a source change is `hot_reload.sh` plus any panel open in the game. The deploy script never deletes `hotreload.log`.
>
> V6.28 card filter (`cardfilter.log`): the ban set is read from `cardfilter.cfg` in app storage, written by `card_ui` (a local HTML page on this computer). The file has `trees=` (banned weapon tree ids) and `cards=` (banned single card ids); a missing file uses the six-tree default, an unreadable file also uses the default (`src=bad`). `cfRefreshConfig` runs on draws, panel hooks and READY, logs one `CF CFG` line when the set changes, clears the tree cache, and logs `CF READY | where=cfg`. `CF READY` carries `ban_types=`, `ban_names=`, `ban_ids=` and `cfg_src=` built from the active set. Run the UI with `bash mod/flip-all/card_ui/start.sh` (http://127.0.0.1:8765/); **Deploy to phone** pushes `cardfilter.cfg` via adb (size + sha256 checked) and the live patch uses it on the next draw or panel open — no restart, no hot reload. See `card_ui/README.md`.
>
> Previous line: V6.27 card filter (`cardfilter.log`): keeps six weapon types out of the skill roll: Beam (2), Thunder Core (4), Phantom Dart (9), Traction Field (11), Matrix Drone (12), Power Singularity (13). That is the weapon card plus all of its upgrade cards: 118 of 264 cards in the repo 8.2.0 data (Beam 20). On the live 8.3.1 build the weapon tree of a card is `D._battleRougeCardConfig[id]._belongWeapon` (the game's own `BattleRouge:getWeaponIdByRogueId(id)` returns it). Live `_type` is a 1..4 tier, live `_stage` is a 1..3 unlock step and `D._battleRougeConfig[id]._addEffect` is a card effect id — none of those is a tree. `cfTreeOf` checks `_belongWeapon`, and falls back to `_type` only when its values look like trees (a value above 4 and none above 99: repo 8.2.0 data and the headless mock). `CF READY` logs `ban_cards=`, `by_id=`, `by_belong=`, `by_eff=`, `by_type=`, `by_stage=`, `belong_hist=` and `type_hist=`; a `CF READY | where=hook` line is written once per chunk load, before the pool wraps.
>
> Previous line: **V6.25 card filter** (`cardfilter.log`), payload 125,219 B, deploy `deploy_v67.sh`.
> V6.25 keeps five weapon types out of the skill roll: Thunder Core (4), Phantom Dart (9), Traction Field (11), Matrix Drone (12), Power Singularity (13). That is the weapon card plus all of its upgrade cards (card type = weapon type in `D._battleRougeCardConfig`; 98 of 264 cards in the repo 8.2.0 data, live count in `CF READY` `ban_cards=`). While `BattleRougePool:randomCardsInPool` draws a hand, the `dropFromGroup` wrapper sets the weight of each banned card to 0 first, so the weapon-card weight overwrite and the `randomFinalCards` fallback are covered too. `dropFromGroup` calls outside that function (the `randomDeathDraw` slot-type order) are not touched. Every roll appends one `CF ROLL` line to `cardfilter.log` (hand ids, names, `bad=0`, pool size, cut count); one `CF READY` line is written per wrapped pool table. The deploy script never deletes `cardfilter.log`; it pulls copies at teardown and on abort.
>
> V6.24 battle fast-forward bypass (still in the payload, `speedup.log`): V6.24 makes the in-battle fast-forward button work without the lifetime SVIP card.
> A tap without SVIP pauses the fight and calls `UIManager.openPanel('RightCardPanel', 'Battle', cb)`. The `openPanel` wrapper catches that one call, so the SVIP shop does not open. It calls `BattleCore:pauseBattle(false, true)` itself (the same call the game's resume callback makes), then calls the game's own `BattleView:dealSpeedUp()` / `revertSpeedUp()` and `BattlePanel:updateFaster(on)` for the arrow. Each tap toggles speed on or off. Every toggle appends one `FF` line to `speedup.log`; every battle open appends one `FF READY` line. Other `RightCardPanel` opens (Home, Music, Pop, ArkRebuild, Shop, banner) do not match and pass through. Speed does not stay on for the next fight: tap once per fight. The deploy script never deletes `speedup.log`; it pulls copies at teardown and on abort.
>
> V6.23 ad skip (still in the payload, `ad_skip.log`): V6.23 wraps `Client.tryStartAd(adId, cb, closeCb)` (and `PlayerAd.tryStartRewardAd` as a backstop) so a tap on any reward-ad button skips the confirm panel and native video and finishes through the game's own `onFinishRewardAd(adId)` chain: `_meta.totalRewardAdWatchCount + 1`, `_records[adId] + 1`, `WATCH_AD` task progress, the caller callback, and the `finished.ad` event. The game's own callbacks still enforce caps and grant the reward, so no reward is added by the patch itself. Each claim appends one line to `ad_skip.log` (time, ad name/id, counters, resource delta, `ok`). `C._isAdReady` is forced true in `hookUI`, `openPanel`, around `ad.ready`/`ad.notready`/`finished.ad` events, and on each claim. If `P._playerAd` is missing or broken, the wrapper logs `FALLBACK … action=noop` and does nothing: it never falls through to the confirm panel or a real ad. The deploy script never deletes `ad_skip.log`; it pulls copies at teardown and on abort.
>
> Follow-up live play (same day, user session): 48 more skips followed taps, all `ok=1`, no failure and no `FALLBACK` line. Rewards saved with normal play persist across restarts (see "V6.23 follow-up live test").
>
> V6.11–V6.22 line: elite reveal, bottom name strip, true pick line, and `elite_monitor.log` (all Elite Loot deals, taps, picks, EXTRA DRAW / GET ALL / ad events). V6.11 puts the five slot names and their tags on a bottom line. The game keeps its own card faces and tap areas in the original fan. V6.11 first tries a text clone below the prompt (UILabel included); if that fails, it writes the game tip and wraps its SetLocalize in a separate pcall so the wrapper cannot stop the text write.

Status (V3 Elite record, 2026-12-11): **done and seen on the phone (2026-12-11).** One Elite offer showed five
face-up cards and the loop stopped without a tap. The Play build is back; its first boot
signed in with Google and loaded the owner's save (`loadFromStore succeed: 4`).

## What it does

On the Elite Loot panel the game shows one card and keeps four face down. V3 draws five cards when the panel opens, shows all five faces, and applies **only the card
you tap**: the pick goes through the game's own `selectRogueCard` and
`recordEliteDrawCard`, so the result is a normal pick, not an extra card.
V6.23 adds the ad-skip wrapper, V6.24 adds the battle fast-forward bypass, V6.25 adds
the card filter, V6.26 adds the in-game hot reload, V6.27 adds Beam to the card filter, V6.28 adds cardfilter.cfg with the card_ui deck builder, V6.29 adds the direct-to-bag chip grant (chipfilter.cfg + card_ui Send to bag), V6.30 adds chip removal (`del=` ids, `CHIP DEL` lines, plus the `card_ui` Chips tab Remove button + order list: one Send = one push, one save, one clear) and V6.31 adds the resource grant (`resgrant.cfg` `add=<id>:<qty>` pairs, `RES ADD` lines, plus the `card_ui` Resources tab: quantity box per currency or item, derived order box, one Send = one push, one save, one clear)
(see the current-line note).

## Files

| file | role |
|---|---|
| `patch_flipall_v5.lua` | the current payload (V6.31). Runs inside the game from app storage. |
| `deploy_v68.sh` | hardened V6.26–V6.31 cold deploy (hidden display, two encode boots, cardfilter.log + hotreload.log copies, pushes `cardfilter.cfg` if present). The last two-boot deploy needed for hot reload; `EXPECT_BYTES`/`EXPECT_SHA` pin the V6.31 payload (167,109 B, sha `9e1a7282…`). A live V6.26+ game only needs `hot_reload.sh`. |
| `hot_reload.sh` | V6.26 hot reload: push a source to `src.lua` (size + sha256 checked), write `reload.flag`, wait for `HR OK` in `hotreload.log` (30 s default, `WAIT=n`). |
| `card_ui/` | V6.28+ deck builder and chip picker: local HTML page + Python stdlib server (`start.sh`, http://127.0.0.1:8765/); toggle types or single cards, save to `cardfilter.cfg`, push it to the phone. The Chips tab lists all chip types with the game look (real 8.2.0 game sprites in `game_art/`: chip cells, weapon emblems; game palette; `game_theme.css`, `game_card_art.css`, `game_chip_art.js`, `game_card_art.js`, `game_fx.js`), picks one exact chip item (quality + slot) into `chipfilter.cfg`, and puts chips to remove in an order list with the **Remove** button on each slot (up to 16). One **Send order** / **Send to bag** pushes the whole order (`POST /api/chip_deploy` with `chip` + `del`; V6.30 patch required), clears the local pick (`chip=0`) and the page order, and polls `/api/chips` (24 polls, 2 s apart) until the phone cfg is cleared and a new matching `CHIP DEL` / `CHIP GRANT` line is in `chipgrant.log`. The Resources tab (V6.31) lists 65 currencies, points, keys, materials and shapers from `kb/resources.json` with a quantity box on each row (real icons `game_art/res_<id>.png`), builds the order from the typed quantities and pushes `resgrant.cfg` (`POST /api/res_deploy`), then polls `/api/resources` until the phone cfg is `add=` and a matching `RES ADD` line is in `resgrant.log`. See `card_ui/README.md` (headless browser test: 38 checks against a fake phone). |
| `cardfilter.cfg` | V6.28 saved ban set (default: `trees=2,4,9,11,12,13`, `cards=`); written by `card_ui`, read by the live patch. |
| `chipfilter.cfg` | V6.30 chip order (`chip=<id>` = quality + slot + effect, `0` = none; optional `del=<id>[,<id>…]` = chips to remove first); written by the `card_ui` Chips tab, pushed by **Send order** / **Send to bag**, read once by the live patch (then the phone copy goes back to `chip=0` and the CHIP DEL / CHIP GRANT lines are written to `chipgrant.log`). |
| `resgrant.cfg` | V6.31 resource order (`add=<id>:<qty>[,<id>:<qty>…]` = items to add, one shot, max 32 pairs; `add=` with no pairs = cleared); written by `card_ui` **Send order** (pushed to the phone app storage from a temp file, no local copy kept), read once by the live patch, then the phone copy goes back to `add=` and one `RES ADD` line per item is written to `resgrant.log`. |
| `deploy_v67.sh` | previous V6.25 deploy, kept for history. |
| `deploy_v66.sh` | previous V6.24 deploy, kept for history. |
| `deploy_v65.sh` | older V6.23 deploy, kept for history. |
| `deploy_v64.sh` | older V6.22 deploy, kept for history. |
| `loader.lua` | the 592-byte loader that already sits in the `hotfix.lua` slot of the guest build. Reads `patch.lua` and runs it. |
| `test_patch.lua` | headless test: mock `UIManager`, no game files, no phone. |
| `test_adskip.py` | headless V6.23 ad-skip test: mock `C`, `P._playerAd`, `SimpleEvent`, asset wallet (25 checks). |
| `test_fastforward.py` | headless fast-forward test: mock `UIManager`, `BattleView`, `BattlePanel` (17 checks). |
| `test_cardfilter.py` | headless V6.28 card-filter test: mock `BattleRougePool` port of the draw code + repo 264-card table; repo layout and live-like layout (`_type` tier, `_stage` unlock step, `_belongWeapon` tree), plus cardfilter.cfg override / empty / bad config and refresh on the next panel open (33 checks). |
| `test_hotreload.py` | headless V6.26 hot-reload test: mock game, generations, valid reload via openPanel/requireLua/save/draw, parse/src/policy errors, rollback + craft restore, flag-remove failure (34 checks). |
| `test_chipgrant.py` | headless V6.30 chip-grant / chip-remove test: mock `PlayerRole`/`PlayerAsset`/`Player` port (incl. `decreaseAssetNum`), openPanel + SimpleEvent.emit triggers, weight-0 chip, unknown/non-gem id, count-fail, save error (all clear the cfg), a failed order in a fresh session, a not-ready game (`CG WAIT`, order kept, next hook grants), bad cfg, idempotence and re-order, `del=` + `chip=` in one order (two CHIP DEL lines then CHIP GRANT, one save, cfg cleared), del count 0, bad id refuses the whole order, del-only, not-ready del+chip, save error on del+chip, bad del value, the same order resent right after the clear (no hook read chip=0 in between) runs again (48 checks). |
| `test_resgrant.py` | headless V6.31 resource-grant test: mock `D._itemConfig` built from all 65 catalog items + 10004/10040/13003, mock `PlayerAsset._props`/`getAssetNum`/`increaseAssetNum`, openPanel + SimpleEvent.emit triggers, both order forms (`add=` pairs, `add=` with no pairs), currency/item/shapeless ids, `getAssetNum` delta check, save error, all-or-nothing check failure (one bad or over-limit item: no add, the bad item logs `ok=0`), the item total must stay strictly below `_checkVal` (cap-1 passes, cap refuses), exp 10004 and 10040 refused, max 32 pairs / duplicate id / qty 0 / qty > 9999999 refused, bad cfg, not-ready game (`RG WAIT`, order kept, next hook adds), idempotence and re-order, the same order resent right after the clear runs again, over-limit first item keeps the second item out (62 checks). |
| `run_test.py` | runs `test_patch.lua` with `lupa` (host LuaJIT). |
| `install_guest.sh` | installs the guest build and pushes `patch.lua`. |
| `autoplay.py` | plays panels, stops at the first one the patch touches, saves the frame. |
| `restore_play.sh` | puts the Play build back and prints the auth lines. |

The build artifacts stay in `local-only/rebuild/` (gitignored): `signed/` holds the five
`signed_*` splits that must be installed together, and `signed/SHA256SUMS.txt` pins them.

## How it hooks

`UIManager.openPanel` creates the panel and calls `initUI` before it returns (proto #28).
The panel class is never a global, so the patch wraps `openPanel`, takes the returned
instance, and wraps `initUI`, `showCard`, `randomCard` and `showAllCards` on it:

- `initUI` draws a new five after it builds the widgets, so a refresh gets a new hand.
- `drawFive` hides each widget's `_imgIconBack` child, as the game's own `showAllCards`
  does. `updateUI` fills the face but leaves the back icon on top.
- `showAllCards`, which the open animation may call, re-draws the five after it runs.
- `randomCard` returns the tapped card from the five instead of drawing a new one.
- Every `openPanel` call appends a `panel seen <id> widgets=N patch=yes|no` line, so a
  miss is named in the log, never silent. The first argument is a class table, not a
  string; the line reads its `id` field.

V6.24 adds the fast-forward interception at the top of the same `openPanel` wrapper.
Only a `RightCardPanel` call (string, or class table with `id == 'RightCardPanel'`) with
channel `Battle` and a function callback matches: BattlePanel is the only caller that
passes that pair, so the other callers pass through to the real `openPanel`. If
`pauseBattle(false, true)` throws, the wrapper logs `FF ERR` and lets the real `openPanel`
run, so the shop opens as stock. The wrapper also keeps the last `BattlePanel` instance
it saw (a table with `updateFaster` and `_btnFaster`) for the arrow update.

V6.25 adds the card filter. `requireLua` returns the `BattleRougePool` class before the
battle calls `:create`, so the wrapper replaces `randomCardsInPool` and `dropFromGroup` on
the class table there. Each `openPanel` also wraps a live `_playerSelf._battleRouge._pool`
instance if it is not marked yet. While `randomCardsInPool` runs, `dropFromGroup` sets
`weights[id] = 0` for each banned id before the original call; outside it, nothing changes.
V6.27 adds Beam to the ban set (six trees, 118 cards) and decides the tree by
`_belongWeapon` first, with `_type` as the fallback for configs without `_belongWeapon`.
A small `CF ROLL` line per draw carries `ids`, `names`, `pool`, `cut` and `bad=0`.
V6.28 reads the ban set from `cardfilter.cfg` in app storage on each draw, panel hook and READY
(`CF CFG` on change) instead of a fixed table; an id in `cards=` is checked before the tree.

V6.26 adds the hot-reload core near the top of the payload. Each loaded chunk takes a new
generation number `MY_GEN` and sets `_G.__RV_GEN` (load counter, never rolled back) and
`_G.__RV_ACTIVE` (the generation that acts). Every wrapper starts with
`if rvActive() ~= MY_GEN then return <orig>(...) end`; after a reload the old layers are
one-call pass-throughs. The active chunk checks `reload.flag` in the `openPanel`,
`requireLua`, `tryStartAd`, `SimpleEvent.emit`, save-writer and card-draw wrappers. On a
flag it removes the flag, checks that the source carries the core (`__RV_GEN`/
`__RV_ACTIVE`), parses `src.lua`, logs `HR START`, runs it with `pcall`, and logs
`HR OK | gen=a->b`. On a throw it sets `__RV_ACTIVE` back to the old generation, writes
the old craft back to `<owner>.bin` and `self_craft.bin`, and logs `HR ROLLBACK`. The
wrapper that saw the flag delegates the current call to the new wrapper (`UIManager.openPanel`,
`_G.requireLua`, the save writer, `BattleRougePool.randomCardsInPool`), so the triggering
call runs the new code. A successful hot load writes the new craft to `<owner>.bin` once
(`hot craft planted`), so the next cold boot loads it too.

## V6.23 live test (2026-12-20, one reward)

- Deployed V6.23 on a hidden display. Boot 2 log: `openPanel wrapped V6.23`, `hook ready V6.23 src=111674`, `adskip wrapped V6.23`.
- Reward tested: **Shop_Ad_Gold (6)**, Gold Shop 500-coin video "Free" button (`PurchaseCoinsWidget`). The first Gold Shop tap hit the normal free 300-coin exchange (no ad, no `ad_skip.log` line); after that the 500-coin ad offer appeared.
- One tap on the ad button: no confirm panel, no video, instant `RewardsPanel` with +500 coins. `ad_skip.log` line:
  `SKIP | t=2026-12-20 10:09:56 | ad=Shop_Ad_Gold(6) | via=C. | cb=1 | watch=71->72 | rec=0->1 | res=10001/coin:20759->21259(+500) | ok=1`
- Cap: the tile changed to a green check (sold out); a second tap did nothing; `ad_skip.log` stayed at 1 line.
- Restart (unsaved): force-stop + relaunch booted V6.23 again and kept `ad_skip.log`, but the account rolled back to 20.46k coins and the ad tile was available again. The normal +300 free exchange also rolled back in the same restart. `ad_skip.log` shows the watch count reset: `71->72` at 10:09:56, then `71->72` again at 10:20:14. No `e_cheat` / `forbidLogin` lines in `reveal.log`.
- Result: ad skip, normal reward, and daily cap work in the live session. An unsaved restart rolls the reward back.

## V6.23 follow-up live test (2026-12-20, user play session)

- The user played rounds on the same install. In `reveal.log`, `lever re-planted (was N)` lines mark saves: 88 in the session that started 12:21:36 (one more at boot) and 73 in the session that started 10:19:59 (one more at boot).
- After the 12:21:36 restart the counters continued where they stopped: `Rogue_Death_Draw watch=95->96 rec=22->23` at 10:36:47, then `ArkRebuild_Refresh watch=96->97 rec=23->24` at 12:22:35; `Rogue_Death_Draw rec=23->24` at 13:02:24. The skipped-ad counts survived the restart once a save had run.
- `ad_skip.log` holds 49 `SKIP` lines (1 from the first test, 48 from play) across 12 ad types. All are `ok=1`, `via=C.`, with no `ok=0`, no `FALLBACK`, and no error lines in `reveal.log` or `elite_monitor.log`.
- 18 lines show asset changes: coins +150 to +500, research items +5, keys +1/+2, ark rebuild gold +756, tickets +2/+1 (the five `AdSweep` lines also show −5 energy). 31 lines are draw or refresh ads (`res=none`): the reward is the extra draw or refresh. `elite_monitor.log` shows 7 `kind=ad` picks granted (`ad=1->0`).
- Claims are often 1 to 3 s apart (for example 13:07:09 and 13:07:12) and the patch never calls the ad SDK: no video played.
- Restart at 15:06:03 booted V6.23 again (all five markers, `self-encoded 67756B from src 111674B`). The user reports that the rewards were kept after this restart; no skip has been logged in that session yet.
- Result: the patch works across play sessions once the game saves. The 12:21 restart persistence is shown by the counters; the 15:06 restart persistence is user-observed. A restart before any save still rolls the reward back. Log copies: `local-only/agent-play/*_20261220_user.log`.

## V6.31 resource grant (2026-12-24, headless test + live test on a hidden display)

- Request: add a section in `card_ui` where the user can type quantities of currencies and items (Gold, gems, shapers, keys, materials…) to add to the game.
- Catalog: `recon/reskb.py --emit` → `kb/resources.json` (65 items in 5 groups: Currencies 3, Points & extras 12, Basic bag 19, Event bag 15, Shapers 16; 45 with a game limit, 20 without; `max_qty` 9,999,999). Every item is a `_props` count in `D._itemConfig` (`_type == 1` ResType) plus 11001 Turret Amplifier (`research_item`, WeaponShard, plain prop). 10004 exp (goes to `PlayerProfile:increaseExp`, not a `_props` count) and 10040 `weekly_lottery_ticket` (no `_type`, inner no-op) are not in the catalog and the patch refuses them. 65 real 8.2.0 item icons (`item_<id>`) extracted to `card_ui/game_art/res_<id>.png`.
- Patch: `cgCheck` now runs the chip order (`cgRun`) then the resource order (`rgRun`); the rg section is the new "V6.31 RESOURCE GRANT" block before INIT. Decrypted `PlayerAsset.increaseAssetNumInner` (proto #10) keeps a `_props` parity check for diamond 10002 (init table `{[10002]=100000}`); the patch adds each item with one call through the game's own `increaseAssetNum(id, qty, logWay)` and reads the count back with `getAssetNum`, so that bookkeeping stays the game's own. `Player:checkCouldUploadData` (upload, non-forced) flags an item with `_checkVal > 0` when `val >= _checkVal`: the patch refuses a total at or above `_checkVal` (`before + qty < _checkVal`), and the page clamps each box to `cap - 1`. Diamond (limit 50,000) stays below the 100,000 diamond checker value, so a valid diamond order never trips it.
- Server: `GET /api/resources` (catalog + phone state: `connected`, `serial`, `src_sha`, `src_ok`, `phone_ops` = pending `add=` pairs, `null` when missing or unreadable, `last_log` = last `RES ADD` / `RG READY` / `RG WAIT` line), `POST /api/res_deploy` (`{"add":[{"id":10001,"qty":50000},…]}`; 400 on a bad order with a clear message, 502 when the push fails, 200 with the item summary + phone state on success). The server checks the order before the push: list of 1..32 `{id, qty}` objects, integer id in the catalog, no duplicate id, integer qty 1..`cap-1` (or `max_qty`), and checks the phone `src.lua` sha256 against the V6.31 payload.
- Browser test (fake phone, headless Chromium): 38 checks. New: `/api/resources` shape, 9 bad orders refused with 400, 65 rows in 5 panels, 65 quantity inputs, all 65 icons load, per-item limits and quality tags, over-limit clamp + warning, order box built from the typed quantities in catalog order, order row `×` clears that box, search filters rows and groups, one push with `add=10001:50000,10002:500` and `resgrant.cfg` content check, page cleared after Send, status with item summary, phone line `order pending`, simulated game clear + `RES ADD` lines → poll shows `Order done in the bag (50,000 Gold, 500 Diamond)`, partial-failure warning with the `err=` text, refusal warning with the bad-item line and the missing item, 390 px mobile overflow on both the Resources and Chips tabs, no console errors.
- Limit: "all or nothing" is the pre-check. The add loop runs item by item and saves once at the end; if a game call throws mid-order the items added before it stay in the bag and are saved, and the page shows a warning (the failed line and any item with no line), never `Order done`. `GET /api/resources` carries `recent_log` (the last 40 `RES ADD` lines) so the page judges every item of the order, not only the last line.
- Not done in the headless test: the fake phone only; the live run is in "V6.31 live test" below.

## V6.31 live test (2026-12-24, hidden display)

- Request: hot reload V6.31 on the phone (hidden display), then send one small resource order (1,000 Gold) and confirm the `RES ADD` line in `resgrant.log` and the cleared `resgrant.cfg`.
- Phone before: `src.lua` 154,106 B sha `b5f95f9d…` (V6.30), craft `<owner>.bin` 93,464 B sha `971dbe87…` (planted V6.30), no `resgrant.cfg` and no `resgrant.log`, `virtual_displays=0`, 20 `hotreload.log` lines. The real `card_ui` server on port 8765 was restarted on the V6.31 code (`/api/resources` answered 404 before, 200 after: 65 items, 5 groups, payload 167,109 B sha `9e1a7282…`).
- Hot reload (hidden scrcpy display 34; display 0 was not touched; script `local-only/hr_apply_v631.sh`): cold boot ran the planted V6.30 craft (`hook ready V6.30 src=154106 gen=1`, `hr armed V6.30 gen=1`, `adskip wrapped V6.30` / `ff wrapped V6.30` / `save-writer wrapped V6.30` / `cf wrapped V6.30` / `openPanel wrapped V6.30`). `src.lua` V6.31 was pushed (167,109 B, sha verified), `reload.flag` written, one tap on Tap to Start (540,1515): `HR START | active=1 | next_gen=2 | src=167109B | t=2026-12-24 13:02:29`, `HR OK | gen=1->2 | src=167109B | t=2026-12-24 13:02:29`. New chunk: `hook ready V6.31 src=167109 gen=2`, `hr armed V6.31 gen=2`; new craft 99,032 B sha `a20d689c…` in `self_craft.bin` and `<owner>.bin`; no `reload.flag` left. First resource line: `RG READY | t=2026-12-24 13:02:29 | where=panel | item_cfg=550 | src=missing | ops=0 | add=-` (the live `D._itemConfig` has 550 items). Screenshot `local-only/agent-play/20261224T180243Z_v631_after.jpg` shows the Auto-Patrol Gain panel that the Tap-to-Start openPanel left on the hidden display (no ad button was tapped).
- The hidden display was started inside the script's shell; when that shell ended the scrcpy process was stopped and the display and game went down before any `SimpleEvent.emit` ran. The phone order was not lost (no hook had read it). scrcpy was started again as its own background process (hidden display 35).
- Order: `POST /api/res_deploy {"add":[{"id":10001,"qty":1000}]}` on the restarted server → HTTP 200, message `Sent resource order to the phone (209 bytes): 1,000 Gold…`, phone state `src_ok=true`, `phone_ops=[{"id": 10001, "qty": 1000}]`; phone `resgrant.cfg` 209 B with `add=10001:1000` (size + sha256 checked by the server).
- Cold boot on display 35 (`local-only/v631_boot.sh 35`) ran the planted V6.31 craft: `hook ready V6.31 src=167109 gen=1`, `hr armed V6.31 gen=1`, `self-encoded 99032B from src 167109B`. The boot emit ran the pending order before the lobby opened (title screen, UID `WdvH9kPI3chicIEScSYNIggWAGi2-2`; screenshot `local-only/agent-play/20261224T180807Z_v631b_lobby.jpg`):
  - `RG READY | t=2026-12-24 13:08:00 | where=emit | item_cfg=550 | src=file | ops=1 | add=10001:1000`
  - `RES ADD | t=2026-12-24 13:08:00 | where=emit | id=10001 | key=coin | qty=1000 | before=16767 | after=17767 | delta=1000 | save=ok | cleared=1 | ok=1`
- Phone `resgrant.cfg` after the order (58 B): `# resgrant.cfg - cleared by patch V6.31 (order done)` / `add=`. `GET /api/resources`: `src_ok=true`, `src_sha=9e1a7282…`, `phone_ops=[]`, `last_log` and `recent_log` hold the `RES ADD … ok=1` line.
- Not exercised live: the order was not checked in the bag screen (the patch's `getAssetNum` read-back is `after=17767` and `save=ok`); a refused or over-limit order, `RG WAIT`, a save error, a multi-item order and the other 64 catalog items (the headless test covers them); `deploy_v68.sh` with V6.31 (not needed: the phone already ran V6.26+ and the hot reload planted the V6.31 craft).
- End state: `src.lua` 167,109 B sha `9e1a7282…`; `self_craft.bin` and `<owner>.bin` 99,032 B sha `a20d689c…`; phone `resgrant.cfg` cleared; no `reload.flag`; `virtual_displays_end=0`; phone restored (`stay_on=15`, game stopped, battery reset). Log copies: `D:/cache/tmp/opencode/preserve/*_v631_20261224_130856.*` (`reveal`, `hotreload`, `resgrant.log`, `resgrant.cfg`, `src.lua`, …); run log `D:/cache/tmp/opencode/hr_v631_apply_20261224_130147.log`.
- Live scripts: `local-only/hr_apply_v631.sh` (hidden display + hot reload to V6.31 + `RG READY`), `local-only/v631_boot.sh <display>` (cold boot V6.31 + wait for the order lines), `local-only/v631_cleanup.sh` (log copies, stop game/display, restore phone).

## V6.30 live test (2026-12-23, hidden display)

- Request: remove both Ultimate (Q7) chips that V6.29 had granted (3710012 Emitter "Immune to the first 7 DMG…" and 3740025 Controller "Restore shield HP by 5 for each enemy killed") and add the Epic (Q4) version of the shield-per-kill chip instead (3440025, Controller, "Restore shield HP by 2 for each enemy killed").
- Live-run payload 153,751 B, sha `b8fea6ea…` (was 149,858 B, sha `8ed93593…`); the audit-fix payload is 154,106 B, sha `b5f95f9d…` (see the audit follow-up bullet). `hot_reload.sh` pushed `src.lua` and wrote `reload.flag`, but the owner's game on display 0 was in the background (Instagram in front), so no hook ran and the wait timed out; `reload.flag` was removed. A cold boot on the hidden display first ran the previous V6.29 craft (149,858 B source), which re-encoded the new `src.lua` and planted the V6.30 craft: `self-encoded 93164B from src 153751B`, `lever re-planted (was 90816)`. The next cold boot ran V6.30: `hook ready V6.30 src=153751 gen=1`, `hr armed V6.30 gen=1`, `adskip wrapped V6.30` / `ff wrapped V6.30` / `cf wrapped V6.30` / `save-writer wrapped V6.30` / `openPanel wrapped V6.30`, and `CG READY | t=2026-12-23 16:17:51 | where=emit | gem_cfg=1375 | src=file | chip=0 | live_chip=0 | del=-`.
- Order: `POST /api/chip_deploy {"chip":3440025,"del":[3710012,3740025]}` (card_ui server restarted on the V6.30 code; 268-byte order cfg with `del=3710012,3740025` above `chip=3440025`, pushed with size + sha256 check). The lobby was on screen (save loaded: `UserWdvH9k`, Normal Stage 29) before the order was sent. 41 s after the boot's first emit (16:17:51 → 16:18:32) the lobby emit ran the order:
  - `CHIP DEL | t=2026-12-23 16:18:32 | where=emit | chip=3710012 | q=7 | slot=1 | eff=12 | before=1 | after=0 | delta=-1 | dirty=1 | save=ok | cleared=1 | ok=1`
  - `CHIP DEL | t=2026-12-23 16:18:32 | where=emit | chip=3740025 | q=7 | slot=4 | eff=25 | before=1 | after=0 | delta=-1 | dirty=1 | save=ok | cleared=1 | ok=1`
  - `CHIP GRANT | t=2026-12-23 16:18:32 | where=emit | chip=3440025 | q=4 | slot=4 | eff=25 | before=0 | after=1 | delta=1 | dirty=1 | save=ok | cleared=1 | ok=1`
  - Phone `chipfilter.cfg` became `# chipfilter.cfg - cleared by patch V6.30 (order done)` / `chip=0`; `GET /api/chips`: `src_ok=true`, `src_sha=b8fea6ea…`, `phone_chip=0`, `phone_del=[]`, `last_log` = the `CHIP GRANT … ok=1` line.
- Bag check (same hidden-display session, Guardian → Chips): the game's own tip "Congrats! You've got a Epic Chip!" appeared over the bag; the grid now has Epic (Q4) chips at the top, then Rare (Q3), Great (Q2) and Common (Q1) chips, and no Ultimate (Q7) chip anywhere (scrolled to the bottom). The yellow-NEW cell (row 2, column 3) opens **Controller chip · Epic · Chip Effect: Restore shield HP by 2 for each enemy killed** with count 1. The same guide tip "Congrats! You've got a Epic Chip!" appears for the Epic chip too, so the switch from Ultimate to Epic did not avoid the game's guide; the guide group is still unfinished in the save. The Filter dialog's Confirm button did not react to adb taps on the hidden display; the unfiltered grid + the NEW cell were used instead. Nothing was refreshed, embedded, merged or bought; the Refresh button was never tapped.
- Not exercised live: a hot reload to V6.30 inside a running session (the game was backgrounded; the cold boot ran the V6.30 craft), the `del=` count 0 / bad id / not-ready paths and a resent identical order (headless test covers them), and `deploy_v68.sh` (not needed; the phone already had V6.26+). One scrcpy launch from the bash script crashed (SIGSEGV) and was started again as a background process; the next launch worked.
- Audit follow-up (payload 154,106 B, sha `b5f95f9d…`, craft 93,464 B sha `971dbe87…`; script `local-only/v630_check.sh <display>`, hidden display 32): the new `src.lua` was pushed (size + sha256 checked) and the game was cold-booted twice. Boot 1 ran the old 153,751 B craft, which re-encoded the new source and planted the new craft: `self-encoded 93464B from src 154106B`, `lever re-planted (was 93164)`. Boot 2 ran the planted craft: `hook ready V6.30 src=154106 gen=1`, `hr armed V6.30 gen=1`, `CG READY | t=2026-12-23 16:51:29 | where=emit | gem_cfg=1375 | src=file | chip=0 | live_chip=0 | del=-` and `CG READY | t=2026-12-23 16:52:43 | where=emit | gem_cfg=1375 | src=file | chip=0 | live_chip=0 | del=-`, no `CHIP` line (phone cfg was `chip=0`, so no order ran again), `self_craft.bin` and `<owner>.bin` 93,464 B sha `971dbe87…`. The order path was not run again on this build: it differs from the live-run build only in the resent-order check (`CG.last` after a clear), the payload header and the `card_ui` parser. The headless test covers the resent order (the same `del=` order written twice in a row with no hook in between gives two `CHIP DEL … ok=1` lines, 3 → 2 → 1). `GET /api/chips` after the reboot: `src_ok=true`, `src_sha=b5f95f9d…`, `phone_chip=0`.
- End state: `src.lua` 154,106 B sha `b5f95f9d…`; `self_craft.bin` and `<owner>.bin` 93,464 B sha `971dbe87…`; phone `chipfilter.cfg` = `chip=0`; local `chipfilter.cfg` reset to `chip=0`; no `reload.flag`; `virtual_displays_end=0`; phone restored (`stay_on=15`, game stopped, battery reset). The owner's display-0 game session was force-stopped (it was in the background) and loads the saved game on its next launch. Log copies: `D:/cache/tmp/opencode/preserve/*_v630_final.log`, `*_v630b_final.log`, `chipfilter_v630_final.cfg`, `chipfilter_v630b_final.cfg`, `*_v629d_*`; screenshots in `local-only/agent-play/`: `20261223T211806Z_v630_lobby.jpg`, `20261223T211904Z_v630_bag1.jpg` (bag with the Epic tip), `20261223T212313Z_v630_newchip.jpg` (Controller chip · Epic · Restore shield HP by 2 for each enemy killed), `20261223T212344Z_v630_scroll1.jpg` (bottom of the grid: Great/Common only).
- Live scripts: `local-only/v630_boot.sh <display>` (hold, launch, boot marker, CG READY, Tap to Start, lobby shot; used on display 28) and `local-only/v630_check.sh <display>` (cold boot, boot marker, CG READY, craft check, force-stop; used on display 32); the order and bag check were driven step by step.

## V6.29 live test (2026-12-23, hidden display)

- Payload 148,629 B, sha `90efd7d3…`. Live apply script: `local-only/hr_apply_v629.sh` (display 21, display 0 not touched), then `local-only/v629_boot.sh` and a hand-driven bag check on display 23. The phone already had V6.28 live (`src.lua` 140,633 B, craft 85,356 B sha `665fbd58…`), so no cold deploy was needed: cold boot ran the planted V6.28 craft (`hr armed V6.28 gen=1`), then `src.lua` V6.29 was pushed and `reload.flag` written; one tap on "Tap to Start" (540,1515) gave `HR START | active=1 | next_gen=2 | src=148629B` and `HR OK | gen=1->2 | src=148629B | t=2026-12-23 13:47:53`. New craft 89,920 B sha `f420c181…` planted in `<owner>.bin` and `self_craft.bin`.
- `chipgrant.log`: `CG READY | t=2026-12-23 13:47:53 | where=panel | gem_cfg=1375 | src=missing | chip=- | live_chip=0` (the live `D._gemConfig` holds 1375 chips, the same count as `kb/chips.json`, so the live chip ids match the catalog).
- `card_ui` path: `POST /api/chip_deploy {"chip":3231001}` (the Chips tab **Send to bag** button; 165-byte `chipfilter.cfg`, size + sha checked, phone `src.lua` = V6.29 sha checked) pushed the order to the phone. 5 s later the running patch picked it up on a game event with no tap: `CHIP GRANT | t=2026-12-23 13:47:58 | where=emit | chip=3231001 | q=2 | slot=3 | eff=1001 | before=1 | after=2 | delta=1 | dirty=1 | save=ok | cleared=1 | ok=1`. The phone `chipfilter.cfg` became `# chipfilter.cfg - cleared by patch V6.29 (chip granted)` / `chip=0`. `GET /api/chips` right after the grant: `src_ok=true`, `phone_chip=0`, `last_log` = the `CHIP GRANT … ok=1` line (`last_log` is the latest line that starts with `CG READY | ` or `CHIP GRANT | `, so a later `CG READY` becomes `last_log`).
- Chip: 3231001 = Q2 **Great** (green), Processor slot (3), "Lightning Bomb DMG +14%" (effect 1001). The game has no tier named "Uncommon"; Q2 Great is the green tier. The guest account already owned 1 copy, so the grant went `before=1 → after=2` (delta +1). No chest, key, diamond or draw counter moved; nothing was bought or claimed.
- Bag check after a cold restart (V6.29 gen=1 from the planted craft: `self-encoded 89920B from src 148629B`, `hook ready V6.29 src=148629 gen=1`, `hr armed V6.29 gen=1`): closed the daily popups, opened Guardian → **Chips** tab, Filter Gear=Processor + Skill=Lightning Bomb → two chips listed; the green Processor chip shows the "New" tag and count 2; its detail popup reads **Processor chip · Owned: 2 · Great · Chip Effect: Lightning Bomb DMG +14% · Effective Skills: Lightning Bomb**. So the chip stayed in the saved bag across the restart.
- Audit fix re-verify (payload 148,629 → 149,858 B, sha `8ed93593…`; script `local-only/hr_apply_v629b.sh`, display 24): cold boot ran the previous V6.29 craft (`hook ready V6.29 src=148629 gen=1`, `hr armed V6.29 gen=1`); the new `src.lua` was pushed (size + sha verified) and one tap gave `HR START | active=1 | next_gen=2 | src=149858B | t=2026-12-23 14:15:53` and `HR OK | gen=1->2 | src=149858B | t=2026-12-23 14:15:54`; new craft 90,816 B sha `0a574dd1…`. New chunk: `CG READY | t=2026-12-23 14:15:54 | where=panel | gem_cfg=1375 | src=file | chip=0 | live_chip=0`, no `CHIP GRANT` line (cfg was `chip=0`). `GET /api/chips`: `src_ok=true`, `src_sha=8ed93593…`, `phone_chip=0`. The audit fix changed only the failure path; the grant path is the same code that passed the live grant above.
- End state: `src.lua` 149,858 B sha `8ed93593…`; `self_craft.bin` and `<owner>.bin` 90,816 B sha `0a574dd1…`; phone `chipfilter.cfg` = `chip=0`; local `chipfilter.cfg` reset to `chip=0`; no `reload.flag`; `virtual_displays_end=0`; phone restored (`stay_on=15`, game stopped). Log copies: `D:/cache/tmp/opencode/preserve/*_v629_apply_20261223_134715.log`, `*_v629_ui_20261223_140125.log` and `*_v629b_apply_20261223_141520.log`; run logs `D:/cache/tmp/opencode/hr_v629_apply_20261223_134715.log`, `hr_v629b_apply_20261223_141520.log`; screenshots in `local-only/agent-play/`: `20261223T185705Z_v629_filtered.jpg` (filtered chip list, green chip count 2, New), `20261223T190049Z_v629_chip_info5.jpg` (detail popup: Owned: 2, Great, Lightning Bomb DMG +14%), `20261223T185239Z_v629_home.jpg` (home lobby).
- Not exercised live: a weight-0 chip id, a failed order, and the not-ready (`CG WAIT`) path — the headless test covers all three (unknown id, non-gem id, count-fail, save error, fresh-session replay, not-ready retry); live, only the `chip=0` case was seen after the audit fix. A chest drop with the chip was not part of this feature.

## V6.28 live test (2026-12-22, hidden display)

- Payload 140,633 B, sha `26ce6251…` (`deploy_v68.sh` pins it). Apply script: `local-only/hr_apply_v628.sh` (display 20, display 0 not touched). The first launch ran the planted V6.27 craft, which encoded the new source into an 85,356 B craft and planted it (`self-encoded 85356B from src 140633B`, `lever re-planted (was 31064)`); the script now detects an encode-only boot, force-stops and relaunches once.
- Boot (no `cardfilter.cfg` on the phone): `cf wrapped V6.28`, `openPanel wrapped V6.28`, `hook ready V6.28 src=140633 gen=1`, `hr armed V6.28 gen=1`. `cardfilter.log`: `CF CFG | t=2026-12-22 22:12:21 | src=default | trees=2,4,9,11,12,13 | cards=none`; `CF READY | t=2026-12-22 22:12:21 | where=hook | cfg=1 | rcfg=1 | cards=264 | ban_cards=118 | by_id=6 | by_belong=118 | by_eff=0 | by_type=71 | by_stage=98 | ban_types=2,4,9,11,12,13 | ban_names=Beam;Thunder Core;Phantom Dart;Traction Field;Matrix Drone;Power Singularity | belong_hist=1:24,10:19,11:19,12:20,13:19,2:20,3:21,4:21,5:21,6:20,7:19,8:19,9:19,99:3 | type_hist=1:139,2:59,3:54,4:12 | cfg_src=default | ban_ids=none` → `CF_DEFAULT_OK`.
- Live config change, no reload: pushed `cardfilter.cfg` with `trees=4,9,11,12,13` and `cards=101`, one tap on "Tap to Start" (540,1515). New lines: `CF CFG | t=2026-12-22 22:12:31 | src=file | trees=4,9,11,12,13 | cards=101`; `CF READY | t=2026-12-22 22:12:31 | where=cfg | cfg=1 | rcfg=1 | cards=264 | ban_cards=99 | by_id=6 | by_belong=98 | by_eff=0 | by_type=12 | by_stage=0 | ban_types=4,9,11,12,13 | ban_names=Thunder Core;Phantom Dart;Traction Field;Matrix Drone;Power Singularity | ... | cfg_src=file | ban_ids=101` → `CF_OVERRIDE_OK` (Beam tree allowed, card 101 banned).
- Final state: pushed the repo default `cardfilter.cfg`, relaunched. `CF CFG | t=2026-12-22 22:12:54 | src=file | trees=2,4,9,11,12,13 | cards=none`; `CF READY | t=2026-12-22 22:12:54 | where=hook | ... ban_cards=118 | ... | cfg_src=file | ban_ids=none` → `CF_FINAL_OK`.
- Card UI server live check: `GET /api/state` returned 14 types, 264 cards, `banned_cards=118`, phone `src=140633`, `cfg_matches=true`; `POST /api/deploy` pushed `cardfilter.cfg` (121 bytes, sha `56a90a87…`) and returned ok; a bad tree id got HTTP 400. The page was opened in the preview browser and a type toggle + Reset round trip was checked.
- End state (after stop): `src.lua` 140,633 B sha `26ce6251…`; `self_craft.bin` and `<owner>.bin` 85,356 B sha `665fbd58…`; `cardfilter.cfg` 121 B sha `56a90a87…`; no `reload.flag`; `virtual_displays_end=0`; phone restored (`stay_on=15`, `Awake`). Log copies: `local-only/agent-play/*_v628_apply_20261222_221149.log`; run log `local-only/agent-play/hr_v628_apply_20261222_221149.log`; first-boot-fail log and shot `local-only/agent-play/hr_v628_apply_20261222_220736_firstboot_fail.log`, `local-only/agent-play/20261223T031014Z_v628_boot_fail.jpg`.
- Not exercised live: a full skill-roll play with a changed set. The headless test draws with the cfg override, the empty cfg and the bad cfg, and checks the refresh on the next panel open.

## V6.27 live test (2026-12-22, hidden display)

- Run 1 (payload 135,784 B, sha `5cff043e…`; Beam in `CF_BAN`, old tree read): `hr_apply_v627.sh` on a hidden display booted V6.27 (craft 82,008 B, sha `8f735e80…`), `hot_reload.sh` pushed the source, one tap on "Tap to Start" gave `HR OK | gen=1->2` and `hook ready V6.27 src=135784 gen=2`. Live `CF READY`: `ban_cards=6 | by_id=6 | by_eff=0 | by_type=71 | type_hist=1:139,2:59,3:54,4:12 | eff_hist=<effect ids>`. So the live `_type` is a 1..4 tier and `_addEffect` is a card effect id; the filter banned only the 6 weapon cards (by id), not their upgrades.
- Run 2 (payload 136,100 B, sha `88c4bc35…`; tree read from `_stage`): `HR OK | gen=1->2`, `hook ready V6.27 src=136100 gen=2`, craft 82,304 B sha `7d25b7a4…`. Live `CF READY`: `ban_cards=6 | by_id=6 | by_eff=0 | by_type=71 | by_stage=98 | stage_hist=1:108,2:98,3:58`. So the live `_stage` is an unlock step, not a tree either.
- Diagnostic pass (`local-only/hr_v627_diag.sh`): a copy of the payload with a DIAG block at the end (138,493 B) was hot reloaded (`HR OK | gen=1->2`, `hook ready V6.27 src=138493 gen=2`), then the real payload was reloaded back at the next hook call with no input (`HR OK | gen=2->3`, `hook ready V6.27 src=136100 gen=3`, craft 82,304 B sha `7d25b7a4…`). DIAG lines in `cardfilter.log`: `_belongWeapon` histogram `1:24,10:19,11:19,12:20,13:19,2:20,3:21,4:21,5:21,6:20,7:19,8:19,9:19,99:3` (the weapon-tree counts, 264 cards); `_type` `1:139,2:59,3:54,4:12`; `_stage` `1:108,2:98,3:58`; `_weight` `0:14,10:232,20:5,50:13`. The game's own `BattleRouge:getWeaponIdByRogueId(id)` returned 2 for 2/201/202/204/271, 4 for 4/401/404, 13 for 13/1301, 1 for 102, 7 for 701, 5 for 501, 6 for 601: it returns `_belongWeapon`. Copy: `local-only/agent-play/cardfilter_v627_diag_20261222_200744.log`.
- Run 3 (`hr_apply_v627.sh`, payload 136,509 B sha `c059d0d1…`): boot logged `self-encoded 82584B from src 136509B`, `lever re-planted (was 82304)`, `hook ready V6.27 src=136509 gen=1`, `hr armed V6.27 gen=1`; one tap on "Tap to Start" gave `HR OK | gen=1->2 | src=136509B | t=2026-12-22 20:12:19`, craft 82,584 B sha `8c3eaee6…`; live `CF READY` showed `ban_cards=118 | by_belong=118`. Log copies: `local-only/agent-play/*_v627_apply_20261222_201139.log`, run log `local-only/agent-play/hr_v627_apply_20261222_201139.log`.
- Final apply (payload 136,981 B sha `7be2baf5…`; audit fix: `cfTreeOf` and `cfIsBanned` no longer cache a miss when `D._battleRougeCardConfig` is missing or empty at chunk load): boot logged `cf wrapped V6.27`, `openPanel wrapped V6.27`, `self-encoded 82968B from src 136981B`, `lever re-planted (was 82584)`, `hook ready V6.27 src=136981 gen=1`, `hr armed V6.27 gen=1` (marker at +15 s). `hot_reload.sh` pushed `src.lua` (size and sha verified) and one tap on "Tap to Start" (540,1515) gave `HR START | active=1 | next_gen=2 | src=136981B | t=2026-12-22 20:20:01` and `HR OK | gen=1->2 | src=136981B | t=2026-12-22 20:20:02`. `reveal.log`: `hot craft planted len=82968`, `hook ready V6.27 src=136981 gen=2`, `hr armed V6.27 gen=2`. `CF_READY_OK`.
- Live `CF READY | t=2026-12-22 20:20:01`: `where=hook | cfg=1 | rcfg=1 | cards=264 | ban_cards=118 | by_id=6 | by_belong=118 | by_eff=0 | by_type=71 | by_stage=98 | ban_types=2,4,9,11,12,13 | ban_names=Beam;Thunder Core;Phantom Dart;Traction Field;Matrix Drone;Power Singularity | belong_hist=1:24,10:19,11:19,12:20,13:19,2:20,3:21,4:21,5:21,6:20,7:19,8:19,9:19,99:3 | type_hist=1:139,2:59,3:54,4:12`. `by_belong=118` means all 118 cards of the six trees (Beam included) are banned.
- End state (after stop): `src.lua` 136,981 B sha `7be2baf5…`; `self_craft.bin` and `<owner>.bin` 82,968 B sha `e152e431…`; no `reload.flag`; `virtual_displays_end=0`; phone restored (`stay_on=15`, `Awake`). `hotreload.log` holds 16 lines (the 4 V6.27 applies and the diagnostic pass included). Log copies: `local-only/agent-play/*_v627_apply_20261222_201921.log`, run log `local-only/agent-play/hr_v627_apply_20261222_201921.log`; diagnostic copies `local-only/agent-play/*_v627_diag_20261222_200744.log`, run log `local-only/agent-play/hr_v627_diag_20261222_200744.log`.
- Not exercised live in this session: a full skill-roll play after the change. The live proof is the `CF READY` counts; the headless test draws 300 hands (repo layout) and 200 hands (live-like layout) with no banned card and `bad=0` on every `CF ROLL` line.

## V6.26 live test (2026-12-22, hidden display)

- Deploy: `deploy_v68.sh` ran at 16:28:45 and printed `V68_DEPLOY_DONE`. Boot 1 encoded `from src 133420B`; craft after boot 1: 80,536 B, sha `e91f0c19…`. Boot 2 logged `openPanel wrapped V6.26`, `hook ready V6.26 src=133420 gen=1`, `adskip wrapped V6.26`, `ff wrapped V6.26`, `cf wrapped V6.26`, `hr armed V6.26 gen=1`; uid == craft.
- Title screen idle: the first live push (45 s wait) timed out (`HOT_RELOAD_TIMEOUT`, no HR line). The game sat on "Tap to Start" and made no hook call. The flag was removed and the real `src.lua` pushed back.
- Test source: a byte copy of the payload with `V6.26` → `V6.27` in 10 places (133,420 B, sha `866c456e…`).
- Reload 1: `hot_reload.sh <test source>` pushed `src.lua` (133,420 B, sha verified) and wrote `reload.flag`. One tap on "Tap to Start" (native 540,1515) on the hidden display gave the hook call; `hot_reload.sh` printed `HOT_RELOAD_OK`. `hotreload.log`: `HR START | active=1 | next_gen=2 | src=133420B | t=2026-12-22 17:00:54`, `HR OK | gen=1->2 | src=133420B | t=2026-12-22 17:00:54`. `reveal.log`: `openPanel wrapped V6.27`, `self-encoded 80536B from src 133420B`, `hot craft planted len=80536`, `hook ready V6.27 src=133420 gen=2`, `hr armed V6.27 gen=2`. The login flow then opened `OfflineRewardPanel` and `MainPanel`.
- Reload 2: `hot_reload.sh` with the real payload (133,420 B, sha `06bc1902…`) reloaded at the next hook call from the game's own login/home activity, with no extra input; `HOT_RELOAD_OK` again. `hotreload.log`: `HR START | active=2 | next_gen=3 | src=133420B | t=2026-12-22 17:01:22`, `HR OK | gen=2->3 | src=133420B | t=2026-12-22 17:01:22`. `reveal.log`: `openPanel wrapped V6.26`, `hot craft planted len=80536`, `hook ready V6.26 src=133420 gen=3`, `hr armed V6.26 gen=3`.
- End state (after stop): `src.lua` 133,420 B sha `06bc1902…` (real V6.26); `self_craft.bin` and `<owner>.bin` 80,536 B sha `e91f0c19…` (the deploy craft); no `reload.flag`; `hotreload.log` holds the 4 lines above. Shots of the home screen with the Auto-Patrol Gain panel after each reload show the normal game UI: `local-only/agent-play/20261222T220108Z_hr_after1.jpg` and `local-only/agent-play/20261222T220132Z_hr_after2.jpg`.
- One earlier boot hit the game's "Failed to get update url" popup and never reached the hook; a relaunch booted normally. The test only counts `reveal.log` lines written after the launch, so old `hr armed` lines are not mistaken for a new boot.
- Result: the running patch swaps its source in place and back, with the generation counter and all markers correct. Log copies: `local-only/agent-play/*_hr_live_20261222_165718.log` and run log `local-only/agent-play/hr_live_20261222_165718.log`.

## Test

Headless board-read test (16 checks, about 2 seconds):

```
py -3 mod/flip-all/run_test.py
```

Headless V6.23 ad-skip test (needs `lupa`; no game files, no phone):

```
uv run --no-project --python 3.13 --with lupa python mod/flip-all/test_adskip.py
```
Expected last line: `RESULT PASS`.

Headless V6.24 fast-forward test (same runner):

```
uv run --no-project --python 3.13 --with lupa python mod/flip-all/test_fastforward.py
```
Expected last line: `RESULT PASS`.

Headless V6.28 card-filter test (same runner; reads `kb/upgrades.json` for the real type table):

```
uv run --no-project --python 3.13 --with lupa python mod/flip-all/test_cardfilter.py
```
Expected last line: `RESULT PASS`.

Headless V6.26 hot-reload test (same runner; no game files, no phone):

```
uv run --no-project --python 3.13 --with lupa python mod/flip-all/test_hotreload.py
```
Expected last line: `RESULT PASS`.

Headless V6.30 chip-grant / chip-remove test (same runner; reads `kb/chips.json` for the weight-0 chip; 48 checks):

```
uv run --no-project --python 3.13 --with lupa python mod/flip-all/test_chipgrant.py
```
Expected last line: `RESULT PASS`.

Headless V6.31 resource-grant test (same runner; builds the mock `D._itemConfig` from all 65 catalog items; 62 checks):

```
uv run --no-project --python 3.13 --with lupa python mod/flip-all/test_resgrant.py
```
Expected last line: `RESULT PASS`.

On the phone: see `docs/return-plan-2026-12-11.md`, test T2. The short form:

```
bash mod/flip-all/install_guest.sh
# On a fresh install the push says "app storage is not there yet":
# start scrcpy with --new-display, start the game once, then run the script again.
py -3 mod/flip-all/autoplay.py --display 9 --sf <surfaceflinger-id>
adb shell cat /sdcard/Android/data/com.cyberjoy.x3/files/reveal.log
bash mod/flip-all/restore_play.sh
```

Expected log lines on success:

```
loader start / patch bytes 3952 / hook ready / run=true nil / openPanel wrapped
panel seen <panel id> widgets=N patch=no      (every panel, miss or hit)
panel seen BattleChoiceTurnTablePanel widgets=5 patch=yes
panel patched BattleChoiceTurnTablePanel widgets=5
open five ok=true nil
```

Live frame: `local-only/agent-play/20261211/elite_faceup.png`. A log excerpt of that run
is in `local-only/agent-play/20261211/reveal_elite_faceup.log`; the raw file was deleted
with the guest app.

## V6.24 live test (2026-12-20)

- Deploy: started at battery 37.1 °C (37.2 °C before each boot) on the owner's go-ahead,
  from a temp copy of `deploy_v66.sh` with `START_MAX=380` (the log line still prints its
  fixed `36.0 C` label); the 40.0 °C hard stop was unchanged. Boot 2 proof, from the deploy
  log and `reveal_v66_final_20261220_192556.log`: `openPanel wrapped V6.24`,
  `hook ready V6.24 src=117686`, `adskip wrapped V6.24`, `ff wrapped V6.24`; uid and craft
  attested at 71,404 bytes. The proof-log copy pull failed (`reveal_v66_proof_*` missing);
  the deploy log has the `MARKER_HIT` lines for all four markers.
- Hidden-display session (display 159; display 0 was not touched). The account had no SVIP
  (SVIP banner on the home screen). Home → Battle (Normal Stage 28) → battle.
- `speedup.log` (copy: `local-only/agent-play/speedup_v624_live_20261220.log`):
  - `FF READY | t=2026-12-20 19:36:20 | svip=0 | month=1 | btnFaster=1 | arrowGo=1`
  - tap 1: `FF | t=2026-12-20 19:38:03 | on=1 | was=false | svip=0 | month=1 | toggle=dealSpeedUp:1 | arrow=1 | bp=1 | target=1 | time=1 | ok=1`
  - tap 2: `FF | t=2026-12-20 19:39:46 | on=0 | was=true | svip=0 | month=1 | toggle=revertSpeedUp:1 | arrow=1 | bp=1 | target=1.33333 | time=1.33333 | ok=1`
- No SVIP shop opened: `reveal.log` has no `RightCardPanel` line and no `ERR |` line
  (copy: `local-only/agent-play/reveal_v624_live_20261220.log`). The fight kept running
  through both taps. `ad_skip.log` stayed at 57 lines.
- Tap 1: the fast-forward button (top left, under pause) turned orange. Tap 2: the button
  went back to blue. The `target` and `time` fields are read right after the call, before
  the next beat applies the change: tap 1 shows 1/1, and tap 2 shows `was=true` with
  `target=1.33333 | time=1.33333` (the game's speed-up scale). Frames:
  `local-only/agent-play/20261221T003712Z_live07.jpg` (blue, before tap 1),
  `20261221T003842Z_live10.jpg` (orange, speed on),
  `20261221T003949Z_live12.jpg` (blue, speed off).
- A level-up choice panel covers the fast-forward button: taps on the button while a choice
  panel is open logged no `FF` line (frames `20261221T003808Z_live09.jpg` and
  `20261221T003906Z_live11.jpg` show the Level Up panel). Pick a card, then tap.
- At session close (after the game was stopped) the phone read 42.5 °C. The session closed
  cleanly: game stopped, hidden display removed, stay-on and battery state restored.
- Result: the fast-forward bypass works on the live 8.3.1 build with `svip=0`: resume,
  toggle on, toggle off, arrow on and off, and no shop.

## Limits

- Speed is not sticky across fights: the next battle starts at normal speed and needs
  one tap on the fast-forward button (from the code; not exercised live: the test used one
  battle and turned speed off).
- The button only calls the paywall when the MonthCard system is unlocked (BattlePanel
  proto #3). `FF READY` logs `month=1` or `0`. On a locked account the tap shows the
  game's unlock toast and the bypass does not run.
- The guest build cannot use Google sign-in (the OAuth client is tied to the Play
  signature), so it runs on an empty guest account. Cloud progress stays on the server.
- `patch.lua` is pushed, not built in: a code change needs one `adb push`, not a new APK.
- Server-side reward validation is not tested directly. In the 2026-12-20 play session the rewarded state was saved and kept across restarts, and the logs show no `e_cheat` or `forbidLogin` lines. Client caps still apply.
