# Ad rewards in 8.2.0 — every ad path, rate and watch-count threshold

Desk audit, 2026-12-19. Source: the 8.2.0 Lua payload
(`D:\rogue-advisor\extract\ab820\script.payload.bin`, `extract/lua/manifest-820.json`)
and the decoded config tables. No phone or live game was used for this page.
"PROVEN" = read from bytecode or config; "ASSUMED" = my reading of a name or
comment; "OPEN" = not resolved.

## The question

Do any ad-reward paths other than the ones already found (chip-chest ad box,
Ad Lottery, weekly/monthly key rows) use a different rate or watch-count
threshold?

## Short answer

1. **No other ad path pays chest keys by a random roll.** The only ad-driven
   chest-key roll is the Ad Lottery draw: a flat 10% per draw (10 equal slots,
   one slot = Chest Key 10005 ×1). Every other key from ads is fixed:
   Ad Lottery tier claims, weekly row 3298 (10006 ×1), monthly row 3398
   (10006 ×2).
2. **Watch-count thresholds exist in two places only:**
   - Ad Lottery tier claims: 3 / 6 / 9 / 12 / 15 ads in a 3-day period
     (row 1, the only live row);
   - 61 `WATCH_AD` task rows (`task._type == 12`): 3 ads (group 10, TaskClass Daily), 5–75
     (Monopoly, Flipboard), 5–120 (Anniversary), 20 and 50 (three WeekLottery
     task groups).
   Every finished ad of any type counts for `WATCH_AD`, even when an ad-free
   card skipped the video.
3. **Every other ad path pays a fixed reward, an event item, or one free draw
   of another system, with a cap** (daily, weekly, monthly, per run, or a
   stored charge with a timer). Full table below. No other path has a
   different chest-key rate.

## How an ad starts and pays (all paths)

- `Client.tryStartAd(adId, cb)` (Client proto #21): if `_isShowAdConfirmPanel`
  is false, or `P:isSkipAd(adId)` is true, it calls
  `P._playerAd:tryStartRewardAd(adId, cb)` directly. Otherwise it opens
  `AdConfirmPanel` first.
- `PlayerAd.tryStartRewardAd(adType, cb)` (#7): if `P:isSkipAd(adType)` or
  `skipAdVideo()` is true, it calls `onFinishAd(adType)` at once (one
  argument; no video) and returns true. Otherwise it checks
  `ADManager.RewardedAdIsReady()` (emits `ad.notready` if not), sets
  `C._watchingAd = true`, mutes audio on iOS, and calls
  `ADManager.ShowRewardedAd`; its finish callback goes to `onFinishRewardAd`.
- `PlayerAd.onFinishRewardAd` (#9) adds 1 to `_meta.totalRewardAdWatchCount`
  (nil → 0, then +1; only `Trace.lua` telemetry reads it), then calls
  `onFinishAd(adType)`.
- `PlayerAd.onFinishInterstitialAd` (#8) adds 1 to
  `_meta.totalInterstitialAdWatchCount` (nil → 0, then +1), then calls
  `onFinishAd(adType)`. Its starter `tryShowInterstitialAd` (#6) and #8 are
  referenced only inside PlayerAd.lua; no caller of either was found in the
  8.2.0 dumps (see Open items).
- `PlayerAd.onFinishAd(adType, skipped)` (#10): if the second argument is
  falsy, it adds 1 to `_records[adType]` (nil → 1, else +1). Then always:
  `TaskHelper.increaseTaskValue(TaskType.WATCH_AD)` (WATCH_AD = 12), the
  caller's finish callback, then emits `finished.ad`. No caller passes a
  second argument (all three call sites use two registers: self + adType), so
  `_records[adType]` is incremented on every finish, including skipped ads
  and interstitial finishes. `_records` is never read anywhere else.
- `Player:isSkipAd(adType)` (#7) is true when `_playerRight:isSVIP()` is true,
  or when `Data.isArkAd(adType)` is true and `isArkRebuildVIP()` is true.
  So the SVIP card skips every ad; the Ark Rebuild VIP card skips Ark-only ads.
- `skipAdVideo()` reads the config flags `lookAdVideo` / `skipAdVideo` and the
  build type (mobile / Release).

Consequence: the task counter counts every finished ad, skipped or not, and
so does the per-type `_records` counter. (PROVEN.)

## Watch-count thresholds

### 1. Ad Lottery tier claims (the only in-event ad-count claim)

Config `ad_lottery.lua`, rows 1–6. Each row: `_dailyTimes` = 5, `_days` = 3,
`_drop` = 104..109, `_claimCond` = {3, 6, 9, 12, 15}, `_unlockStage` =
10005 / 10011 / 10031 / 10051 / 10071 / 10101.

- **Only row 1 is live.** `PlayerAdLottery._isCfgEnabled(cfg)` (#24) returns
  true if `cfg._id == 1`, else the result of `C.isTestB()`. `_selectCfg` (#23)
  also requires `_unlockStage` to be reached (`isMissionReach`) and picks the
  enabled row with the highest reached `_unlockStage`.
- **Per-draw reward** (random): one draw = `dropOne` on drop group 104..109.
  Every group has 10 rows with `_weight` 1, so each slot is 10%. Row `xx01`
  of all six groups is **Chest Key 10005 ×1** → flat 10% Chest Key per ad
  draw. The other 9 slots:

| group (ad_lottery row) | other 9 slots (all weight 1) |
|---|---|
| 104 (row 1, live) | 10003 ×5, 11103 ×50, 12000 ×5, 11001 ×10, 10001 ×500, 10003 ×5, 11103 ×50, 12000 ×5, 11001 ×10 |
| 105 (row 2, test) | 10003 ×5, 11103 ×50, 12000 ×5, 11001 ×10, 10001 ×500, 10003 ×5, 10011 ×2, 10010 ×1, 10009 ×3 |
| 106–109 (rows 3–6, test) | 10003 ×5, 11103 ×50, 10008 ×2, 10049 ×10, 10001 ×500, 10009 ×3, 10011 ×2, 10010 ×1, 10007 ×10 |

- **Fixed tier claims** (not random), by ads watched in the period:

| claims | ads | row 1 (live) | rows 2–3 (test) | rows 4–6 (test) |
|---|---|---|---|---|
| 1 | 3 | 10005 ×2 | 10005 ×2 | 10008 ×6 |
| 2 | 6 | 10001 ×1000 | 10001 ×1500 / 2000 | 10001 ×2500 / 3500 / 5000 |
| 3 | 9 | 10005 ×2 | 10005 ×2 | 10006 ×1 |
| 4 | 12 | 10001 ×2000 | 10001 ×3000 / 4000 | 10001 ×5000 / 7000 / 10000 |
| 5 | 15 | 10006 ×1 | 10006 ×1 | 10008 ×12 |

  Row 1 totals per 3-day period if all 15 ads are watched: fixed 4 × 10005 +
  1 × 10006, plus the 10% roll on each of the 15 draws (expected 1.5 × 10005).
  Caps: 5 draws per day, 15 per period → all five tiers are reachable.

### 2. `WATCH_AD` tasks (`task.lua`, `_type == 12`)

61 rows, `_descSid` 101003 ("Claim {0} ad rewards"), `_go` 9.
Counted by `PlayerAd.onFinishAd` for every finished ad, any AdType. `_reset`
is null on all 716 task rows, so `task.lua` holds no reset flag; `Data.TaskClass`
names group 10 Daily, 11 Monopoly, 12 Flipboard, 13 Anniversary, 21/22/23
WeekLottery1/2/3. How often the client resets group 10 was not traced in
code.

| group | rows | ads needed | reward per row |
|---|---|---|---|
| 10 (daily-type) | 101003 | 3 | Diamond 10002 ×50 |
| 11 Monopoly | 111201–111215 | 5, 10, … 75 (15 rows) | Dice 10027 ×3 |
| 12 Flipboard | 121201–121215 | 5, 10, … 75 (15 rows) | Matrix Coin 10107 ×2 |
| 13 Anniversary | 131201–131224 | 5, 10, … 120 (24 rows) | Assembly Order 10066 ×1 + Legacy Points 10065 ×10 |
| 21 WeekLottery1 | 211201, 211202 | 20, 50 | Lucky Beacon 10041 ×1 |
| 22 WeekLottery2 | 221201, 221202 | 20, 50 | Smart Beacon 10042 ×1 |
| 23 WeekLottery3 | 231201, 231202 | 20, 50 | Glorious Beacon 10043 ×1 |

The same three WeekLottery task groups also hold key tasks of another type
(`_type == 13`, progress 2000 and 5000): 211301/211302, 221301/221302,
231301/231302 each give Chest Key 10005 ×1 (fixed, not ad-gated).

## All 29 AdType entries and every ad-reward path

`AdType` (Data.lua) has 29 entries. "Random" means the reward is a draw from
a pool; "fixed" means the configured amount.

| AdType (id) | Where it starts | Reward | Random? | Limit / cooldown | Evidence |
|---|---|---|---|---|---|
| Refresh_Rogue (1) | Battle choice panel (rogue runs) | re-roll the 3 card choices from the same pool | random cards | per run `_adRefreshNum = 1 + effect33 + (VIP ? 1 : 0)` (see Decode note); `dealAdRefresh` subtracts 1 | BattleRouge #1; BattleChoiceUpgradePanel #12 (ad click), #16 (tryStartAd), #17 (dealAdRefresh) |
| Rogue_Death_Draw (2) | turn-table panel (rogue run) | one extra card draw | random (weighted, `BattleRougePool.randomDeathDraw`) | per run `_adDrawNum = 1`; `dealAdDraw` subtracts 1; ads add the draw + countdown | BattleChoiceTurnTablePanel #8 (click wiring), #9 (dealAdDraw + ad path) |
| Mission_Double (3) | battle result panel | the mission's reward list granted a second time; counts GET_DOUBLE_REWARD task | fixed (same list) | 3/day (`_mission_ad_double_limit` = 3; meta `dailyAdDoubleNum`; `getDailyAdDoubleNum`) | BattleResultPanel #15/#17/#24 |
| Battle_Reborn (4) | — | no Lua start call found in 8.2.0 | — | counters exist: `_battle_daily_ad_reborn_num` = 3, meta `dailyAdRebornNum` | OPEN (see below) |
| Battle_Reborn_Rogue (5) | — | no Lua start call found in 8.2.0 | — | `_battle_daily_diamond_reborn_num` = 3, meta `dailyDiamondRebornNum` | OPEN (see below) |
| Shop_Ad_Gold (6) | gold shop (`PurchaseCoinsWidget`) | Coin 10001 ×500. Row 2001 is the only ad-priced coin row (limit 1, daily); the widget reads its row id from the prefab, so 6 → 2001 is an inference (ASSUMED) | fixed | 1/day (exchange row 2001: limit 1, refresh daily) | exchange 2001; PurchaseCoinsWidget |
| Shop_Ad_Draw_Purple (7) | Common chip chest ad button | one free Common chest draw (same drop tables and counter as key draws) | random (chest drop) | 1/day (`_dailyAdDrawBoxNum[Purple]` defaults to 1) | ShopPage #0; PlayerShop #1/#4 |
| Shop_Ad_Draw_Gold (8) | Advanced chip chest ad button | one free Advanced chest draw (same drop tables and counter) | random (chest drop) | 1/day (`_dailyAdDrawBoxNum[Gold]` defaults to 1) | ShopPage #0; PlayerShop #1/#4 |
| AdSweep (9) | offline / quick-patrol panel | one extra sweep of the last cleared mission: `readMissionRewardsByWave(type,20)` + `dropMissionChip` (mission chip drops), exp, SWEEP_COUNT task | random chip drops | +5/day on top of 3 free sweeps (`_player_energy_sweep_num` = 3, `_player_energy_ad_sweep_num` = 5); **still costs energy** (`_mission_cost_energy` = 5 per type) | OfflineRewardPanel #13/#25/#27 |
| AdStamina (10) | stamina buy panel / stamina widget | Stamina 10003 ×5 | fixed | 3/day (exchange row 2201: limit 3, daily) and ≥120 s between ads (`_player_energy_ad_cd_time` = 120; `getLastAdTime(Energy1)`) | exchange 2201; PurchaseStaminaPanel #16/#19, PlayerInfoWidget, ResWidget |
| SpecialOfferGift_Day1 (11) | day gift pack | Stamina 10003 ×10 | fixed | 1/day (exchange row 3101) | exchange 3101 |
| SpecialOfferGift_Week1 (12) | weekly pack | Advanced Chest Key 10006 ×1 | fixed | 1/week (exchange row 3298, refresh 2) | exchange 3298 |
| SpecialOfferGift_Month1 (13) | monthly pack | Advanced Chest Key 10006 ×2 | fixed | 1/month (exchange row 3398, refresh 3) | exchange 3398 |
| AdUnitedTicket (14) | united-ticket panel | United Contract 10012 ×1 | fixed | 2/day (exchange row 2304: limit 2, daily) | exchange 2304 |
| AdLottery (15) | Ad Lottery panel | one lottery draw (flat 10% 10005 ×1, else one of 9 slots) + tier claims at 3/6/9/12/15 | random + fixed tiers | 5 draws/day; 3-day period; row 1 live, rows 2–6 need `C.isTestB()` | ad_lottery 1–6; PlayerAdLottery #23/#24; drop 104–109 |
| ArkRebuild_Offline (101) | Ark Rebuild offline ("Quick Patrol") | 2 h of Ark Rebuild offline rewards per ad: Basic Wafer 10028 per hour (200 at mission row 40001 up to 798 at 40300) + Common Ticket 10029 ×1 per hour. The random list is weight 0 in all 300 rows → never rolls | fixed | 4 stored charges, 1 per 6 h (`_quickPatrolAdNum` {4, 6}; `_quickPatrolHour` = 2) | activity_ark_rebuild; mission_ark_rebuild 40001–40300; PlayerArkRebuildOffline #22 |
| ArkRebuild_AdPack (102) | Ark Rebuild shop ad pack | Premium Ticket 10030 ×1 | fixed | 4 stored charges, 1 per 6 h (`_shopAdPackParams` {4, 6}; `_shopAdPackRewards` {10030, 1}) | activity_ark_rebuild; PlayerActivityArkRebuild #115–119, #129–132 |
| ArkRebuild_Refresh (103) | Ark Rebuild card-choice panel (also the choice-reroll button in that mode) | re-roll the card offer from the same pool | random cards | 1 per offer: `remainAdRefreshCount` = `_data.remainAdRefreshCount or 1`, set to 1 by `dropSelectCards`, set to 0 by `refreshCards` | PlayerActivityArkRebuild #80 (dropSelectCards), #82, #93 (refreshCards); ArkRebuildCardChoicePanel #1/#8/#12 |
| Monopoly_AdPack (201) | Monopoly event ad pack | Dice 10027 ×2 | fixed | 1/day (exchange row 9001) | exchange 9001; activity_monopoly group 9000 |
| MonthlyCheckin_Remedy (202) | monthly check-in | makes up one missed day: the fixed `monthly_checkin` row reward | fixed | one ad per missed day; no daily cap found | MonthlyCheckinPanel #14 |
| Flipboard_AdPack (203) | Flipboard event ad pack | Matrix Coin 10107 ×2 | fixed | 1/day (exchange row 11001) | exchange 11001; activity_flipboard group 11000 |
| GridBattle_Offline (204) | Grid Battle offline panel | 6 h of Grid Battle offline rewards per ad: Party Point 10026 = hours × per-hour value of the highest cleared mission_grid row (28/h on day 1 → 50/h on day 12) = 168–300 per ad | fixed | 4 stored charges, 1 per 6 h (`_adSweepRecovery` 21600, `_adSweepMax` 4, `_adSweepSec` 21600); normal offline cap 12 h (`_offlineMaxSec` 43200) | activity_grid_battle row 1; mission_grid; GridBattleOfflineRewardPanel; PlayerActivityGridBattle |
| Flipboard_Checkin (205) | Flipboard check-in | makes up one past unclaimed day: fixed `activity_flipboard_dailysign` reward (e.g. day 1: 10107 ×3; day 2: 10107 ×6) | fixed | one ad per missed day; status 3 only; no daily cap found | EventCheckinWidget #8; activity_flipboard_dailysign |
| GridBattle_Refresh (206) | Grid Battle enhance panel | free enhance re-roll (`tryEnhance(true)`) | random (enhance roll) | no daily counter found in GridBattlePanel | GridBattlePanel #9 |
| Monopoly_Checkin (207) | Monopoly check-in | makes up one past unclaimed day: fixed `activity_monopoly_dailysign` reward (e.g. day 1: 10027 ×3; day 2: 10036 ×1) | fixed | one ad per missed day; status 3 only; no daily cap found | EventCheckinWidget #8; activity_monopoly_dailysign |
| Anniversary_Checkin (208) | Anniversary check-in | makes up one past unclaimed day: fixed `anniversary_checkin` reward (e.g. day 1: 10002 ×500) | fixed | one ad per missed day; no daily cap found | EventCheckinWidget #8; anniversary_checkin |
| Anniversary_Hunting_AdPack (209) | Anniversary Hunting event ad pack | Decoder 10064 ×2 | fixed | 1/day (exchange row 17001) | exchange 17001 |
| Anniversary_Lottery_AdPack (210) | Anniversary Lottery event ad pack | Assembly Order 10066 ×2 | fixed | 1/day (exchange row 17011) | exchange 17011 |
| Ranger_Draw (301) | Ranger egg draw in the shop | one free Ranger egg draw, using the Ranger box table (`_lotteryConfig[BoxType.Ranger]`: drop 401, loop 402, fix {1: 405, 2: 404}) | random (Ranger egg table) | 1/day: `PlayerRanger.dailyAdDrawNum` reset to 1 by `dailyReset`, default 1 in `init`; `recordAdDraw` subtracts 1. Normal cost 250 diamonds (`_ranger_egg_diamond_cost`) or a token | PlayerRanger #1/#3/#7/#8/#9/#10; ShopPage #15 |

### Ad exchange rows that are not in the AdType list

14 rows in `exchange.lua` have `_consumeId == -1` (an ad price). The rows in
the table above: 2001, 2201, 2304, 3101, 3298, 3398, 9001, 11001, 12001,
14001, 15001, 16001, 17001, 17011.

- 12001, 14001: Dice 10027 ×2, 1/day each; 15001: Matrix Coin 10107 ×2,
  1/day; 16001: Dice 10027 ×2, 1/day. They are the ad-pack rows of other
  event groups (exchange group = row id // 1000): activity_monopoly rows
  point at groups 9000 and 12000; activity_flipboard at 11000 and 15000.
- Refresh type: 1 = daily, 2 = weekly, 3 = monthly (`PlayerExchange` #2/#3/#4
  `resetExchanges(1/2/3)`; #11 resets `_exchangeCounts[id]` for the matching
  type).
- Widgets: event ad-pack widgets hold the exchange row `_id`. If the row is
  sold out → `ResultCode.DAILY_NUM_MAX`; else `C:tryStartAd(adType, cb)` and
  the callback calls `P._playerExchange:tryExchange(id, 1, cb)`. The generic
  `ExchangePackWidget` uses `D.ExchangeId2AdId[exchangeId]` then
  `checkExchange`. `ExchangeId2AdId` = {2001 → AdStamina 10, 3101 → Day1 11,
  3298 → Week1 12, 3398 → Month1 13}. (The 2001 → AdStamina 10 pair is odd:
  row 2001 is the coin row, which the dedicated PurchaseCoinsWidget starts as
  AdType 6; the map is only what the generic widget would send.)
- Last-ad time per exchange row is stored in `_lastAdTimes` (`getLastAdTime`
  getter = PlayerExchange #42; setter = #25). In the dumped Lua, only row
  2201 (AdStamina / Energy1) is checked against the 120 s cooldown
  (PurchaseStaminaPanel #16/#19, PlayerInfoWidget, ResWidget).

## Cross-check against the rates already known

| thing | already found | this audit |
|---|---|---|
| chest-key rate on ad chest draws | shared lifetime 10-box counter (chest drop tables) | same: `drawBox(..., isAd=true)` runs the same `getDrawDropId` / `recordDrawBox` loop (PlayerShop #4) |
| Ad Lottery per-draw | flat 10% Chest Key | same, all six rows (10 slots, weight 1 each) |
| Ad Lottery tiers | 3/6/9/12/15 ads, fixed keys | same; only row 1 live (`_id == 1 or C.isTestB()`) |
| weekly 3298 / monthly 3398 | 10006 ×1 / ×2 | same |
| any other ad giving keys | — | none. Exchange gives no 10005 at all; only event-currency rows and the six diamond rows (3105/3106/3203/3204/3303/3304) sell 10006, no ad price |
| any other ad-count threshold | — | only the 61 `WATCH_AD` task rows and the Ad Lottery tiers |

## Decode note: the leading `1 -> None` in global array tables

In `global.lua` dumps, array-part tables print a leading `1 -> None` entry:
the real element k is the printed entry k+1. Proof: `_lottery_diamond_F10`
prints 11 entries (1 → None, 2..11 → the 10 values) for the list read by a
1..10 loop in PlayerShop #4; `_init_items` prints 3 entries (1 → None, then a
cid/num pair) for the flat pair list read with `LEN/2` (Player.lua #2);
`_player_energy_recover_speed` prints `{1: None, 2: 600, 3: 1}` while its two
getters read `[1]` and `[2]` (PlayerRecord #19/#21).

Values after that correction:

- `_rightcard_vip_params` = `{20, 0, 25, 1}` and `_rightcard_svip_params` =
  `{20, 30, 50}`. BattleRouge #1 reads `_rightcard_vip_params[4]` for the
  RightCard VIP rogue ad refresh bonus, so the bonus is **+1 per run**. (The
  raw dump line `4 -> 25` is real element 3, which the code does not read.)
  `[1]` = 20 is the energy-cap bonus (PlayerAsset #19).
- `_draw_box_cost_diamonds` = `{50, 250}`: Common (Purple) 50 diamonds,
  Advanced (Gold) 250 (chests doc §1).
- `_lottery_diamond_F10` = `{2, 2, 20, 2, 2, 2, 20, 2, 2, 20}`.
- `_mission_cost_energy` = `{5, 5}`; `_fast_sweep_num_list` = `{1, 5, 10}`.

## Open items

- **Interstitial ads**: `PlayerAd.tryShowInterstitialAd` (#6) and
  `onFinishInterstitialAd` (#8) exist and #8 calls `onFinishAd(adType)`, so an
  interstitial finish would add to `WATCH_AD` and `_records[adType]`; no Lua
  caller of #6 or #8 was found in the 8.2.0 dumps.
- **Battle_Reborn (4) and Battle_Reborn_Rogue (5)**: both are in `AdType`,
  and PlayerRecord has the 3/day counters (`dailyAdRebornNum`,
  `dailyDiamondRebornNum`, `getDailyAdRebornNum`), but no Lua caller in the
  8.2.0 payload starts these ads or reads the getter. `battle_reborn.lua`
  did not decode with the config tool (`rs[0]` list index error; not a
  top-level manifest name), so its table is not read.
- **Ad Lottery rows 2–6** are test-gated in code (`C.isTestB()`); whether a
  test branch turns them on in production was not checked.
- **Ark Rebuild offline random reward**: the random list is weight 0 in all
  300 mission rows as shipped, so it never rolls. A server-side change would
  alter this.
- **GridBattle_Refresh**: no daily counter was found in the client panel;
  the cap may be server side.
- No live game check was made for this audit; everything here is config and
  bytecode.
