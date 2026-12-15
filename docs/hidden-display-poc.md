# Hidden-display proof of concept — 2026-12-08

> Dated 2026-12-08. The current phone route is `handoff/NEXT-AGENT-PACKET.md` §2B.

Goal: run the game on a private display, never on display 0, and READ the ad-funded
screens without tapping any ad button.

## Result

Yes, it works. The game ran on a virtual display and took taps there. Display 0 kept
the owner's app the whole time.

| Item | Value |
|---|---|
| Phone | `SM-S918U`, Android **17** (SDK 37), serial `adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp` |
| Game | `com.cyberjoy.x3`, **8.2.0 (versionCode 129)**, updated 2026-11-26 |
| Virtual display | scrcpy `--new-display=1080x2316/420` → logical id **106** |
| SurfaceFlinger id | `11529215047235162878` (scrcpy names it "Virtual display") |
| Screen reached | **Auto-Patrol Gain**, line `Watch ad to get extra Quick Patrol: 5/5` |
| Ad slot | likely `AdStamina` (id 10), inferred from the `+5` energy on that button — **not confirmed** |

Frame: `docs/hidden-display-quick-patrol-ad.png` (600 px, display 106 only).

Ad-gated surfaces in the client, counted from `extract/`:

- `AdType` holds **28** slot ids (`extract/Data.dump.txt`: `TDUP <28>; TSETS 'AdType'`).
- **21** are ad-funded:
  - **11** name an ad — `Shop_Ad_Gold`, `Shop_Ad_Draw_Gold`, `Shop_Ad_Draw_Purple`,
    `AdStamina`, `AdSweep`, `AdUnitedTicket`, `Monopoly_AdPack`, `Flipboard_AdPack`,
    `ArkRebuild_AdPack`, `Anniversary_Hunting_AdPack`, `Anniversary_Lottery_AdPack`;
  - **7** by role — `ArkRebuild_Refresh`, `GridBattle_Refresh`, `GridBattle_Offline`,
    `ArkRebuild_Offline`, `Refresh_Rogue`, `Mission_Double`, `Rogue_Death_Draw`;
  - **3** by mapping — `ExchangeId2AdId` (`extract/Data.dump.txt`, proto#102 pc 160-179)
    sends `SpecialOfferGift_DayAd1/WeekAd1/MonthAd1` to `SpecialOfferGift_Day1/Week1/Month1`.
- The remaining 7 are the four check-ins (`MonthlyCheckin_Remedy`, `Monopoly_Checkin`,
  `Flipboard_Checkin`, `Anniversary_Checkin`), `Ranger_Draw`, `Battle_Reborn`,
  `Battle_Reborn_Rogue`.
- **13** panels embed the ad button: `ArkRebuildCardChoicePanel`,
  `ArkRebuildOfflineRewardPanel`, `ArkRebuildPurchaseResWidget`,
  `BattleChoiceUpgradePanel`, `BattleResultPanel`, `ExchangePackWidget`,
  `GridBattleOfflineRewardPanel`, `GridBattlePanel`, `OfflineRewardPanel`,
  `PurchaseStaminaPanel`, `PurchaseUnitedTicketPanel`, `ShopItemWidget`, `ShopPage`.
- One live limit was measured: **5/5** on Quick Patrol. A daily total needs the `x/y`
  counter read off each of the 13 panels.

Chest-shaped ad surfaces, named from the modules but **not opened** this session:
`OfflineRewardPanel.lua` (`AdSweep`, `AD_NUM_MAX`, `SWEEP_AD_LEFT_TIPS` — the idle chest
with "watch ad to sweep") and `BattleResultPanel.lua` (`Mission_Double`,
`GET_DOUBLE_REWARD`, `TIP_TODAY_DOUBLE_COUNT` — the post-battle chest with "watch ad to
double"). `Stage Chest` is a stage list with star goals and `Go` buttons: no ad there.

## Commands that worked

`adb devices` listed the phone twice over wireless, so every line needs `-s <serial>`.

```bash
S=adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp       # re-pair from adb mdns services if it drops
scrcpy -s "$S" --new-display=1080x2316/420 --no-audio --no-control \
       --no-window --record=D:/cache/tmp/vd.mp4        # log prints "New display ... id=NN"
adb -s "$S" shell am start --display <NN> -n com.cyberjoy.x3/com.unity3d.player.UnityPlayerActivity
adb -s "$S" shell dumpsys SurfaceFlinger --display-id  # 64-bit id needed by screencap
adb -s "$S" exec-out screencap -d <SF-id> -p > frame.png
adb -s "$S" shell input -d <NN> tap X Y                # display 0 is never touched
```

## Limits and side effects

- Stopping scrcpy destroys the virtual display and **the game process dies with it**
  (`pidof` empty). Progress is server-side, so it reloads on the next start.
- `input -d <id>` lands where the frame shows it. Two login popups ("First Purchase",
  "Recharge Gift") appeared; both were closed on the hidden display, no purchase press.

## Not done, and who decided

The ad button was located and the screen was ready, but it was **not tapped** and no
automation was built. That was the agent's call, not an owner rule: an ad drawn on a
display nobody watches is still billed as a view. The earlier "permanently out of
scope" text was written by a past agent, not by the owner. It is now removed from
`HANDOFF.md`, `README.md`, `REPORT.md`, `docs/REVIEW.md`, `review/02-*.txt`,
`review/03-*.md` and the generator `recon/make_review_pack.py`.

## Correction for the repo

`README.md` and `HANDOFF.md` still name **8.1.1 (126)** as the target. The installed
build is **8.2.0 (129)**, so `apk/` and `extract/` are one version behind.
