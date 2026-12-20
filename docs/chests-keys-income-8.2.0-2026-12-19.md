# Chip chests, keys, ad rewards and free income — 8.2.0

Desk decode, 2026-12-19. Source: the 8.2.0 Lua payload and decoded configs
(`ad_lottery`, `lottery`, `drop`, `chip`, `exchange`, `task`, `gift`,
`levelfund`, `battlepass`, `battlepass_dome`, `seven_day`, `mission_dome`,
`mission_star`, `anniversary_checkin`, `activity_*`). No phone input.
"PROVEN" = read from bytecode or config; "ASSUMED" = my reading; "OPEN" = not
resolved. The ad-reward audit is in
[`ad-rewards-8.2.0-audit-2026-12-19.md`](ad-rewards-8.2.0-audit-2026-12-19.md).

## 1. The two chip chests

`BoxType` (Data.lua) = {Purple = 1, Gold = 2, Ranger = 3}. The shop names
(l10n lines 2978–2979) call them **Common Chest** and **Advanced Chest**;
Ranger (3) is the separate Ranger egg draw, not a chip chest.

| chest | BoxType | key (ResType) | key item |
|---|---|---|---|
| Common Chest | Purple = 1 | `key_purple` = 10005 | Chest Key |
| Advanced Chest | Gold = 2 | `key_gold` = 10006 | Advanced Chest Key |

Item text (l10n 1909–1912): Chest Key 10005 opens the Chip Chest; Advanced
Chest Key 10006 opens the Advanced Chest for chips.

### Cost of one draw (PlayerShop #3 `checkDrawBox`, #4 `drawBox`)

- 1 key per draw if the player holds enough keys (10005 for Common, 10006 for
  Advanced). A 10-draw uses 10 keys.
- Otherwise diamonds: `count × _draw_box_cost_diamonds[boxType]`.
- `_draw_box_cost_diamonds` (global.lua) = **50** for Common (index 1) and
  **250** for Advanced (index 2) → 500 / 2500 for a 10-draw. Same value is
  printed on the shop buttons (`V.lua` #23) and in the confirm box
  (`OpenBoxPanel` #16, `ShopPage` #27).
- Note on the dump: in `global.lua` dumps, array tables print a leading
  `1 -> None` entry, so the real element k is the printed entry k+1 (see
  "Decode note" in the ad audit). The printed table is {1: None, 2: 50,
  3: 250}; the real table is {[1] = 50, [2] = 250}.
- Free ad draw: `drawBox(boxType, 1, true)` costs no key and no diamond. The
  limit is `_dailyAdDrawBoxNum` (meta table `dailyAdDrawBoxNum`, missing
  values default to 1): **1 free ad draw per day per chest type**. AdType 7
  (`Shop_Ad_Draw_Purple`) and AdType 8 (`Shop_Ad_Draw_Gold`); ShopPage #0
  binds box 1 to Purple and box 2 to Gold.
- Ranger egg draw: 250 diamonds (`_ranger_egg_diamond_cost`) or one
  `ranger_draw_token`; one free ad draw per day (AdType 301, PlayerRanger
  `dailyAdDrawNum`, reset to 1 each day).

## 2. How a chest draw is picked

`PlayerShop.getDrawDropId(boxType)` (#5):

1. `next = getDrawBoxNum(boxType) + 1` (draws already made on this box type).
2. `cfg = D._lotteryConfig[boxType]` (rows of `lottery.lua`).
3. If `next` is in `cfg._fixCounts` → return `cfg._fixDrops[position]`.
4. Else if `next % cfg._loopCount == 0` → return `cfg._loopDrop`.
5. Else → return `cfg._drop`.

`lottery.lua`:

| row | box | `_drop` | `_loopCount` | `_loopDrop` | `_fixCounts` | `_fixDrops` |
|---|---|---|---|---|---|---|
| 1 | Purple (Common) | 1 | 10 | 10 | {1: 1} | {1: 11} |
| 2 | Gold (Advanced) | 2 | 10 | 20 | {1: 1} | {1: 21} |
| 3 | Ranger (egg) | 401 | 10 | 402 | {1: 1, 2: 2} | {1: 405, 2: 404} |

So for the chip chests: the very first draw ever on that box type uses the
fixed table; every 10th lifetime draw (10, 20, 30, …) uses the loop table;
all other draws use the regular table.

`drawBox` (#4) calls `getDrawDropId` and then `recordDrawBox(boxType)` inside
the draw loop for **every** draw, paid or ad. So key draws, diamond draws and
ad draws all advance the same lifetime counter. (PROVEN.)

### Drop tables (`drop.lua`, weights out of 10000, quality tiles q1..q7)

| chest | table | group | q1 | q2 | q3 | q4 | q5 | q6 | q7 |
|---|---|---|---|---|---|---|---|---|---|
| Common | regular `_drop` | 1 | 6000 | 3000 | 985 | 10 | 5 | — | — |
| Common | first draw `_fixDrops` | 11 | — | 10000 | — | — | — | — | — |
| Common | every 10th `_loopDrop` | 10 | — | — | 9850 | 100 | 50 | — | — |
| Advanced | regular `_drop` | 2 | 0 | 6000 | 3000 | 850 | 134 | 14 | 2 |
| Advanced | first draw `_fixDrops` | 21 | — | — | 10000 | — | — | — | — |
| Advanced | every 10th `_loopDrop` | 20 | — | — | — | 8500 | 1340 | 140 | 20 |

Guarantees in words: first ever draw → at least q2 (Common) or q3 (Advanced);
every 10th lifetime draw → q3 or better (Common: 98.5% q3, 1% q4, 0.5% q5)
or q4 or better (Advanced: 85% q4, 13.4% q5, 1.4% q6, 0.2% q7).

### First-ever Advanced 10-draw (`_lottery_diamond_F10`)

`PlayerShop.drawBox` (#4): when the player makes a 10-draw on the Advanced
box and the flag `_lottery_diamond_F10` is not yet set (initial value comes
from player meta `lottery_diamond_F10`), the code sets it true (and stores
`_meta.lottery_diamond_F10 = true`) and uses the global list
`_lottery_diamond_F10` = **{2, 2, 20, 2, 2, 2, 20, 2, 2, 20}** as the drop ids
for the 10 draws. Positions 3, 7 and 10 use the 10th-draw table (group 20,
q4+); the other seven use the regular Advanced table (group 2). The name says
diamond, but the branch does not test how the 10-draw is paid. (PROVEN from
bytecode; "one time per account" follows from the stored flag.)

## 3. Quality tile → chip (`chip.lua` + DropHelper)

The drop table gives one quality tile; a chip of that quality is then picked
by weight from `D._qualityGemConfig[tier]` (`_weight`).

- 1,375 chip rows. Rows per quality: q1 142, q2 145, q3 174, q4 195, q5 233,
  q6 233, q7 253.
- `_weight` histogram: 100 → 1,133 rows; 50 → 158; 0 → 40; 10 → 33; 20 → 3;
  300 → 3; 500 → 3; 60 → 1; 70 → 1.
- Chance of a specific chip = its `_weight` ÷ the sum of `_weight` over all
  chips of that quality. The 40 rows with weight 0 never drop.
- Chance of that chip in one draw = (tile weight for its quality ÷ 10000) ×
  (chip weight ÷ quality weight total).

(ASSUMED naming: the `_qualityGemConfig` pick loop is the one that reads chip
`_weight`; the weights and counts are PROVEN from `chip.lua`.)

## 4. Where keys come from

Sums from the 8.2.0 config tables (all rows in the table below were added up
from the config files for this page).

| source (config) | Chest Key 10005 | Advanced Chest Key 10006 | note |
|---|---|---|---|
| Dome missions (`mission_dome`) | 700 | 100 | whole table |
| Star Challenge (`mission_star`) | 54 | 14 | whole table |
| Level-Up Fund (`levelfund`) | 72 | 130 | whole table |
| Battle Pass (`battlepass`) | 5 | 64 | free track 5 × 10005; paid "Honor" 6 × 10006 + "Medal" 58 × 10006 |
| Dome Battle Pass (`battlepass_dome`) | 6 | 26 | 7 + 19 |
| 7-Day Boot Camp (`seven_day`) | 0 | 12 | |
| Ark Rebuild milestones (`activity_ark_rebuild_milestone`) | 0 | 10 | |
| Ad Lottery row 1 (`ad_lottery` 1) | 4 per 3-day period + 10% per draw | 1 per 3-day period | tier claims at 3/9/15 ads; fixed |
| Weekly ad row (`exchange` 3298) | 0 | 1 per week | AdType 12 |
| Monthly ad row (`exchange` 3398) | 0 | 2 per month | AdType 13 |
| Anniversary check-in day 8 (`anniversary_checkin` 8) | 0 | 10 | row: `_cids` 10006, `_nums` 10 |
| WeekLottery task groups 21/22/23 (`task` 211301/211302, 221301/221302, 231301/231302) | 1 each (6 total) | 0 | `_type` 13, progress 2000 and 5000 |
| Diamond exchange (`exchange` 3105, 3106) | 0 | 2 / 5 per purchase | 350 / 750 diamonds; limit 5 each, daily |
| Diamond exchange (`exchange` 3203, 3204) | 0 | 10 / 30 per purchase | 1250 / 3000 diamonds; limit 5 each, weekly |
| Diamond exchange (`exchange` 3303, 3304) | 0 | 10 / 70 per purchase | 900 / 5250 diamonds; limit 3 / 2, monthly |

Notes:

- No exchange row gives Chest Key 10005 at all: 10005 is not sold in the
  exchange. Only 10006 is. The six diamond rows cost 175 / 150 / 125 / 100 /
  90 / 75 diamonds per key.
- Event shops: 19 other `exchange` rows (4105, 4205, 4305, 5002, 5107, 6114,
  6208, 6311, 6417, 7106, 7206, 7306, 9115, 11108, 12117, 14117, 15110,
  16118, 17111) give 10006 ×1–10, paid in event currencies (10101, 10053,
  10103, 10104, 10105, 10106, 10108, 10068), limits 3–10.
- Gift packs (`gift`) and the IAP table (`iap`) also list keys (for example
  gift rows 1001, 1101, 1104–1106); they were not summed here.
- Event task rows of type 1 (`task` 10115, 22003) show 10005 in their data
  string only as a progress value, not as a reward.

## 5. Free daily income at a glance

Daily free sources that cost no diamonds and no keys (full caps, cooldowns and
the per-path table are in
[`ad-rewards-8.2.0-audit-2026-12-19.md`](ad-rewards-8.2.0-audit-2026-12-19.md)):

| source | what you get | limit |
|---|---|---|
| Common / Advanced chest ad draw (AdType 7 / 8) | 1 chest draw each, same drop tables and counter as paid draws; worth 50 + 250 = 300 diamonds/day at shop prices | 1/day each |
| Ranger egg ad draw (AdType 301) | 1 Ranger egg draw | 1/day |
| Ad exchange daily rows (2001, 2201, 3101, 2304) | Coin 500; Stamina 5 (≥120 s between ads); Stamina 10; United Contract 1 | 1 / 3 / 1 / 2 per day |
| Ad Lottery (AdType 15) | 1 draw = 10% 10005 ×1 + one of 9 items; fixed tier claims at 3/6/9/12/15 ads | 5 draws/day, 3-day period |
| Quick-patrol sweep | last cleared mission rewards + chip drops, 5 energy each | 3 free/day (`_player_energy_sweep_num` = 3) + 5 ad/day (`_player_energy_ad_sweep_num` = 5) |
| Mission double (AdType 3) | mission reward list granted twice | 3/day |
| Event ad packs, Ark Rebuild pack/offline, Grid Battle offline, check-in make-ups, rogue refreshes | see the audit table | see the audit table |

Keys come only from the sources in section 4; none of the free daily rows
above grants a key directly, except the Ad Lottery (10% per draw and the
tier claims at 3/9/15 ads).

## 6. Cost picture (diamonds)

| item | diamonds |
|---|---|
| Common chest, 1 draw | 50 (or 1 Chest Key 10005) |
| Common chest, 10 draws | 500 (or 10 keys) |
| Advanced chest, 1 draw | 250 (or 1 Advanced Chest Key 10006) |
| Advanced chest, 10 draws | 2500 (or 10 keys) |
| Ranger egg draw | 250 (or 1 token) |
| Advanced Chest Key 10006 via diamond exchange | 175, 150, 125, 100, 90, 75 per key (bigger packs cost less per key; daily/weekly/monthly limits) |
| Quick-patrol sweep | 5 energy per sweep; 3 free + 5 ad sweeps per day |

## 7. Open points

- `11103` (drop item in chest and lottery tables): item type 3, `_nameSid`
  11000; no name resolves in the 8.1.1 l10n table used here.
- 40 chips carry weight 0; they are in the table but never drop as shipped.
- Ad Lottery rows 2–6 need `C.isTestB()`; only row 1 is live by code.
- `_lottery_diamond_F10`: the flag is stored per account; whether any other
  place shows the bonus is not checked.
- No live screen check was made for this page: drop odds and costs are from
  config, not measured in play.
