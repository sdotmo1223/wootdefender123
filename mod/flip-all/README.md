# flip-all: All Assemble board read + Elite monitor + ad skip (current)

> **CURRENT LINE (2026-12-20): V6.23 ad skip (normal reward, no video, `ad_skip.log`).**
> Payload: `patch_flipall_v5.lua` (111,674 B, sha `d76c921b…`). Deploy: `deploy_v65.sh` (hardened; battery ≤ 36.0 C).
> V6.23 wraps `Client.tryStartAd(adId, cb, closeCb)` (and `PlayerAd.tryStartRewardAd` as a backstop) so a tap on any reward-ad button skips the confirm panel and native video and finishes through the game's own `onFinishRewardAd(adId)` chain: `_meta.totalRewardAdWatchCount + 1`, `_records[adId] + 1`, `WATCH_AD` task progress, the caller callback, and the `finished.ad` event. The game's own callbacks still enforce caps and grant the reward, so no reward is added by the patch itself. Each claim appends one line to `ad_skip.log` (time, ad name/id, counters, resource delta, `ok`). `C._isAdReady` is forced true in `hookUI`, `openPanel`, around `ad.ready`/`ad.notready`/`finished.ad` events, and on each claim. If `P._playerAd` is missing or broken, the wrapper logs `FALLBACK … action=noop` and does nothing: it never falls through to the confirm panel or a real ad. The deploy script never deletes `ad_skip.log`; it pulls copies at teardown and on abort.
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
V6.23 adds the ad-skip wrapper described in the current-line note.

## Files

| file | role |
|---|---|
| `patch_flipall_v5.lua` | the current payload (V6.23). Runs inside the game from app storage. |
| `deploy_v65.sh` | hardened V6.23 deploy (battery gate, hidden display, two encode boots, ad_skip.log copies). |
| `deploy_v64.sh` | previous V6.22 deploy, kept for history. |
| `loader.lua` | the 592-byte loader that already sits in the `hotfix.lua` slot of the guest build. Reads `patch.lua` and runs it. |
| `test_patch.lua` | headless test: mock `UIManager`, no game files, no phone. |
| `test_adskip.py` | headless V6.23 ad-skip test: mock `C`, `P._playerAd`, `SimpleEvent`, asset wallet (23 checks). |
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

## Test

Headless board-read test (16 checks, about 2 seconds):

```
py -3 mod/flip-all/run_test.py
```

Headless V6.23 ad-skip test (needs `lupa`; no game files, no phone):

```
uv run --no-project --python 3.13 --with lupa python wootdefender123/mod/flip-all/test_adskip.py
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

## Limits

- The guest build cannot use Google sign-in (the OAuth client is tied to the Play
  signature), so it runs on an empty guest account. Cloud progress stays on the server.
- `patch.lua` is pushed, not built in: a code change needs one `adb push`, not a new APK.
- Server-side reward validation is not tested directly. In the 2026-12-20 play session the rewarded state was saved and kept across restarts, and the logs show no `e_cheat` or `forbidLogin` lines. Client caps still apply.
