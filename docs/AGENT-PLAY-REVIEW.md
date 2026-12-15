# Playing the game through the phone — review, failure modes, fixes

Date: 2026-12-09. Device: SM-S918U, Android 17 (SDK 37), 1080×2316 @ 420.
Game: `com.cyberjoy.x3` **8.2.0 (129)**.

This page reviews the whole path an agent uses to see and play the game: the adb
link, the way frames are captured and viewed, the way input is sent, and the
knowledge base that decides what to pick. It records what worked, what failed on
this phone, the fixes that are now in the repo, and the next experiments.

The play exercise itself: read the player's weapon pool, review the guardian
loadouts, then clear the current Normal stage. The round was played on the front
screen (the owner asked for that). Result: **defeat on Normal Stage 25 at 02:49,
level 12 of 20**, against the boss `Plague Variant x10`.

---

## 1. The loop as it stands

| Layer | What it uses | State |
|---|---|---|
| Link | wireless adb, `adb -s <serial>` | works, but dropped without warning at 21:53 |
| View | `exec-out screencap -p`, PNG check, ffmpeg downscale | works; the raw PNG is too big to attach, the preview is not |
| Control | `input tap` / `swipe` / `keyevent`, display 0 or a private display | works, but only with a fresh frame and native coordinates |
| Knowledge | `kb/upgrades.json`, `engine/score.py`, `engine/pool.py` | solid, reproducible, 40 assertions pass |
| Evidence | `kb/session/session.jsonl`, `local-only/agent-play/actions.jsonl` | new ledger for input, hashes before and after |

Measured this session:

- `adb devices` → one device: `adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp`.
- `screencap` → 1080×2316, 500 KB to 1.37 MB PNG, no secure flag.
- Preview 620×1330 JPEG → 55–105 KB. Scale **×1.7419** (native = preview × 1.7419).
- A tap round trip with before and after frames: about 3–4 s over wireless.
- The game is a stationary turret defense: the guardian does not move; it aims
  and fires. Enemies that cross the blue dome damage the base. Base HP 3909,
  shield 7 charges.

## 1b. Project health (the whole repo, not only the play loop)

| Area | State on 2026-12-09 | Impact on play | Next action |
|---|---|---|---|
| Target data | `extract/` is 8.1.1 (126); the phone runs 8.2.0 (129) | `docs/VERSION-8.2.0.md` says the cards and economy are unchanged and one ad slot was added, so the card advice still holds. Anything outside cards is one version behind. | Re-pull the 8.2.0 script only if a card or number changes. |
| Model coverage | 44 of 264 cards priced; 220 unpriced | a choice on those 220 rests on the printed description, not on a score | add weapon-DPS terms; it is the top open item in the KB |
| Corpus | `local-only/` 294 MB, gitignored; `captures/` 842 KB indexed | the evidence is on disk, not in git | keep it; do not commit it |
| Binaries | the 5 APKs are excluded (422.5 MB) | the repo is code plus decoded data only | keep them out of git; do not redistribute |
| Tests | 30 model assertions; 27 offline checks for the tool | the device loop is still checked by hand | main-screen replay; the game ignores BACK |
| CI | none; Python 3.15 stdlib only | every check is a hand-run command | one `check` script for the model, the parser and the tool |
| Git | 12 modified files and several untracked ones; last commit `b65e7c6` | the recent pool page and engine work are not in a commit | commit when the owner asks; never push unasked |
| Docs | version drift plus this new page | an operator needs one state line per run | `doctor` prints the version and the foreground |

The play advice therefore has two levels of confidence. The card data is decoded
and reproducible. The in-run picks are partly judgement, because most cards have
no model price. Say which one you are using, every time.

---

## 2. Failures seen, with the fix

### F1. The adb link drops (seen live)
At 21:53 UTC `adb devices` returned an empty list and `adb mdns services` found
nothing. This ended the device checks for this review. The game kept running on
the phone; only the link was gone.

Fix (routine):
```bash
adb devices
adb mdns services                 # is the phone advertising?
adb connect <ip>:<port>           # port changes; read it from the phone
adb kill-server && adb start-server
```
Use USB when a round matters. Wireless debugging turns off after a reboot, and
the mDNS port is not stable.

### F2. A stale preview sends a tap into a changed screen (seen live)
At 21:50 a tap used preview coordinates from a shot 26 s old. In those 26 s a
**live battle** had started on the phone. The tap landed inside that battle at
native (77, 2213), on the HP strip. It did not change the HP, and the run went on
from 00:28 to 01:04. It was still input the owner did not ask for.

Fix shipped: `--preview` now refuses coordinates older than `--max-age` (20 s by
default). The error tells the agent to take a new shot and look at it.

A second case, 22:20: the shot was 5 s old, but the foreground changed from the
game to `com.facebook.katana/LoginActivity` in those 5 s. The tap's own before
frame was already Facebook, and the tap landed there. The tool now stores the
foreground with the shot, refuses a preview tap when it differs, and re-checks
the foreground immediately before every send (tap, swipe, key). The two hashes
from that attempt are real frames, but they prove a Facebook feed-to-login
change, not a menu hit.

Lesson: "the tap changed pixels" is not proof that it hit the right control.
Look at the frame immediately before the tap, and check which app is in front.

### F3. The screen moves between the shot and the tap
The stage page shifted when the system bars appeared: the Battle button moved
from preview y 1030 to y 1114 (84 preview pixels = 146 native pixels). Two taps
at the old native y 1796 did nothing; the tap at the new y 1941 started the run.
The page also has a scrollbar and idle animation.

Fix shipped: `shot` then tap within seconds; `wait` reports whether two frames
agree; the preview scale is printed and `--preview` converts for you.

### F4. The loadout tabs never answered
On the Loadout panel, taps at Loadout2 / "fire" (native y 2139 and 2172) did
nothing, at several x positions and two press lengths. A manual tap on the back
arrow at native (75, 2219) did work. So the bottom strip is not dead as a whole.
The loadout row itself is the suspect.

The link dropped before this test could run, so the cause is not fixed. Fallback
for the next run: leave the tabs alone and fill Loadout1's empty Role 2/3 and
Core 2/3 slots with Edit → Go.

This is unresolved. The run used **Loadout1** because it was active: 6 gear/chips
at Lv.21–24, power 657, but only **1 of 3 role skills** and **1 of 3 core
skills** filled.

Next experiment (5 minutes):
1. Tap the tab's diamond (native about 313, 2089), not the label.
2. Send `input motionevent DOWN/UP` on the label.
3. Check the hitbox by tapping 4 points inside the tab and logging the delta.
4. Ask the owner to force-stop `com.wispr.flowapp` and repeat (see F5).

### F5. A transparent overlay sits over the bottom of the screen
`dumpsys window` shows two `com.wispr.flowapp` windows with `ty=APPLICATION_OVERLAY`,
`alpha=0.0`, one of them **1080×354 at the bottom** (native y 1962–2316). That is
the same strip as the loadout tabs. The back arrow at y 2213 still worked, so the
overlay is probably `FLAG_NOT_TOUCHABLE`. It stays a suspect until F4 is tested
with the overlay stopped.

### F6. Display 0 had no gate in code
Before this review, only the written rule stopped input on the owner's screen.

Fix shipped: `agentplay.py` refuses `tap`, `swipe` and `key` on display 0 unless
`--yes-display0` is passed. A private display needs no flag.

### F7. Every mistake costs real account data
One run costs 5 energy. An earlier accidental tap started a run and spent 5
energy. This run: energy 75 → 70; gold 13.11k → 13.26k (+145 from the defeat
rewards); gems 4525 unchanged. There is no undo.

Rules that follow:
- Agree the stage, the energy budget and the retry policy before the first tap.
- Never press Retry (+5 energy) or Rewards ×2 (ad) without a new yes.
- Read the screen state (stage mode, energy) before Battle, not after.

### F8. Purchase and ad surfaces are everywhere
The stage page has VIP Card, First Purchase, Starter Pack, Special Offer and the
Anniversary banner. The defeat screen has `Rewards x2` (ad) and `Retry`.
The tool cannot tell a Buy button from a Play button. Use a hard allowlist: the
stage card, Normal/Elite, Battle, the loadout tabs, level-up cards, Confirm, Back.
Nothing in the shop column, nothing labelled Join/Buy/Recharge/Watch.

### F9. A phone call arrived mid-run
The call banner `Unk Jeffery` appeared at 02:37. The game did not pause. Do Not
Disturb should be on for a run the agent plays on the front screen.

### F10. The docs and the device disagree
`README.md` and `HANDOFF.md` still name **8.1.1 (126)**. The installed build is
**8.2.0 (129)**, and `extract/` is one version behind. `docs/hidden-display-poc.md`
already records this. A single state line (version, stage, energy) at the start
of a run would stop the confusion.

### F11. The repo has uncommitted work
`wootdefender123` is its own git repo. At review time: 12 modified files and
several untracked docs, last commit `b65e7c6`. The new pool page and engine work
are not in a commit. Commit when the owner asks; do not push.

### F12. Two small tool assumptions
`engine/live.py` used a fixed adb path under `LOCALAPPDATA` and a fixed wireless
serial. The path now resolves as `$ORACLE_ADB` → PATH → SDK. The serial default
stays in `live.py` for the read-only loop; `agentplay.py` resolves
`$ORACLE_SERIAL` → the only attached device, then syncs `live.SERIAL` so the
frames come from the same phone. `engine/collect.py` needs ffmpeg on PATH.

### F13. No tests for the device layer
The model has 40 assertions. The phone path now has an offline test with 27
assertions (`engine/test_agentplay.py`): display-0 refusal, stale-preview refusal,
display-mismatch refusal, foreground-change refusal, a change during the
before-frame, a missing display, the 620→1080 mapping, one tap at the mapped
point, a private-display shot/tap/swipe/key with `-d N`, the ledger display,
`wait` keeping the display, both frames written, both hashes logged, and the
preview size. A recorded replay
now exists on a private display through the tool (section 7b). The main-screen
attempt hit Facebook (F2).

### F14. Screenshot size blocked viewing
A battle PNG is 1.37 MB. The viewer rejects images over 768 KB, so the first
frames could not be looked at. The preview pipeline (620 px JPEG, quality 6)
fixes it: 55–105 KB, readable, same aspect.

### F15. The run had no plan for the boss
The build reached level 12 of 20. `Plague Variant x10` appeared at 02:37, the
base HP fell from 1255 to 0 by 02:49 — about 12 s — and no heal or revive was
used. Loadout1 had two empty skill slots. Normal 25 already has a **03:58 clear record**, so the stage is
beatable; the attempt was not prepared.

---

## 3. Fixes shipped in this review

### `engine/agentplay.py`
Eyes and hands, standard library only. `live.py` stays read-only. The tool reuses
`live.grab` for display 0 and `screencap -d <SurfaceFlinger id>` for a private
display, with `collect.fingerprint` / `collect.deltas` for the pixel test, so
the frame, hash and delta code lives in one module and the motion test is
shared. The file is 511 lines
(was 525) and no longer carries hash, PNG or ffmpeg-parse code.

```bash
python engine/agentplay.py doctor           # adb, device, game, foreground, screen, ffmpeg
python engine/agentplay.py shot --name x    # PNG + preview + scale + state
python engine/agentplay.py shot --display 7 --name bg   # a private display
python engine/agentplay.py wait             # two frames agree? settled or not
python engine/agentplay.py wait --display 7
python engine/agentplay.py tap --preview 310 1030 --yes-display0
python engine/agentplay.py tap --preview 100 1120 --display 7
python engine/agentplay.py swipe 540 1881 300 900 --ms 400 --yes-display0
python engine/agentplay.py swipe 958 1219 174 1219 --ms 800 --display 7
python engine/agentplay.py key BACK --yes-display0
python engine/agentplay.py key BACK --display 7
```

- Refuses input on display 0 without `--yes-display0`.
- Refuses preview coordinates older than 20 s (F2).
- Refuses a preview tap when the foreground app changed since the shot (F2).
- Re-checks the foreground immediately before every send (tap, swipe, key), so a
  change during the before-frame also stops the action.
- Validates the PNG and the frame size (a failed capture can exit 0).
- `--dry-run` prints the resolved native point and sends nothing.
- Before/after frames, SHA-256, foreground window and pixel delta go to
  `local-only/agent-play/actions.jsonl` (gitignored).
- `--fast` skips the frames for battle actions; do not use it for menus.
- `--display N` works on shot, tap, swipe and key. A private display needs no
  `--yes-display0`; the display must exist; `shot` finds its SurfaceFlinger id.
  `--preview` refuses coordinates from another display, and the foreground and
  stale-preview guards follow the named display.
- A failed before-frame aborts the action; the ledger record is written in a
  `finally` block, so a failed after-frame still leaves the action on record.
- `wait` logs one final frame, not one record per poll (the first version wrote
  records that pointed at a file that no longer existed). `wait --display N`
  keeps that display in the state for the next preview tap.
- `doctor` sets the detected serial for its own adb calls; with two devices the
  old code would have used an empty `-s`.
- Preview height comes from the native aspect, not a second image parser.
- The guards and the whole tap path have an offline test: `engine/test_agentplay.py`
  (27 assertions, fake device, no input).

Measured checks for the tool: compile OK; `doctor` reported the phone, game
8.2.0 (129), foreground, 1080×2316, ffmpeg; `shot` gave 620×1330 at 55 KB with
scale ×1.7419; preview (310, 1228) → native (540, 2138); a real tap produced
`changed yes mean 6.03 max 155` (it landed in the live battle, so it proves input
and pixels, not that the target was right); the stale guard refused a 60 s old
preview and accepted a fresh one (540, 1794 as expected); the display guard
refused preview coordinates for display 107; the foreground guard refused a tap
when the fake app changed to Facebook; a change during the before-frame was
refused and nothing was sent; the preview math gives 620×1330; the no-device
path prints the three recovery commands. On display 7 (the scrcpy virtual
display) `shot --display 7` gave 620×1330 at 57 KB; `tap --preview 100 1120
--display 7` sent native (174,1950) and opened Stage Chest (`changed yes mean
37.87 max 204`); a 90 s preview was refused; the shop swipe scrolled the page;
the game ignored `BACK` on the home screen, the panel and the shop. `doctor`
lists both displays and reports ready.

### This page
The checklist, the failure table and the next experiments.

---

## 4. Recommendations

### P0 — before the next round
1. Run `doctor`. Confirm the game version, foreground, awake screen, ffmpeg.
2. Ask for the stage and the budget. One run = 5 energy. Agree on Retry.
3. Turn on Do Not Disturb. Raise the screen timeout. Charge above 30%.
4. Warm the game on the stage page. Close First Purchase / Recharge Gift with
   their X, never their button.
5. Fix the loadout **before** Battle. Loadout1 has 2 of 6 skill slots empty.

### P0 — see, then act
1. `shot`, look at the preview, decide the point.
2. Tap within 20 s, with `--preview` and `--yes-display0`.
3. Check the delta and the new preview. If pixels barely moved, do not repeat
   blindly: take a new shot and look.
4. Never use a point from a frame you have not looked at.

### P1 — reliability
1. Use USB for a scored run: lower latency, no mDNS port.
2. Prefer the loadout screen's own controls; if the tabs stay dead, fill
   Loadout1 by editing it (Edit → Go on Role/Core slots) instead of switching.
3. Keep a stop switch: any unexpected call, popup or purchase screen ends input.
4. Log every action with hashes (done). A missed tap becomes evidence, not a guess.
5. Re-check the bottom overlay with the owner's permission before blaming the UI.

### P1 — success in the run
1. Card order that fits the decoded data: `Multiple Blast` (Mortar +1 bullet),
   `Powerful Blast` (Mortar +50%), `Bullets Boost` (+50% all bullets),
   `Drone Assault` / `Dense Matrix` (Matrix Drone), field damage or radius.
   Avoid new low-DPS weapons (Thunder Core, Beam) unless the slot is empty.
2. Fill the role and core slots. One role skill at 1/3 is a large loss.
3. Plan for the boss at level 12: hold the field and Mortar burst, aim at the
   boss, and take HP/armor or clear cards before it spawns.
4. Accept that 192 of 264 cards are unpriced. Use the description and the
   weapon ranking; do not invent a score.

### P2 — speed
1. One command that does shot → preview → delta, instead of three.
2. A persistent adb shell, or `scrcpy --no-window --record` for a video loop.
3. Template matching for the four recurring buttons (Battle, Normal, Confirm,
   Play). The repo already has `engine/art.py` for card orbs; the same idea works.
4. Batch the menu steps (close popups, pick mode, loadout) into one logged run.

### P2 — automation
1. A level-up picker that reads the three printed names, calls `engine/live.py
   rank`, and taps the best card. The panel prints all three names (measured).
2. A stop file and a time limit; no unattended run without both.
3. Keep the owner's screen out of automated play unless asked. Use the private
   display for reads and routine checks.

---

## 5. Runbook — front-screen round (owner asked)

```bash
cd wootdefender123

python engine/agentplay.py doctor
python engine/agentplay.py shot --name prep
# read local-only/agent-play/<stamp>_prep.jpg, then tap within 20 s:
python engine/agentplay.py tap --preview 310 1030 --yes-display0

# choose Normal, confirm the stage title, then Battle:
python engine/agentplay.py shot --name stage
python engine/agentplay.py tap --preview 245 479 --yes-display0      # Normal tab
python engine/agentplay.py shot --name stage-normal
python engine/agentplay.py tap --preview 310 1114 --yes-display0    # Battle

# in the run: look, pick a card, look, aim
python engine/agentplay.py shot --name run
python engine/agentplay.py tap --preview 310 460 --yes-display0      # top card
```

Every command prints a preview path. Read that file before the next tap. Do not
reuse an old point.

## 6. Runbook — private display (read-only or owner-approved)

```bash
scrcpy -s "$SERIAL" --new-display=1080x2316/420 --no-audio --no-control \
      --no-window --record=NUL --record-format=mkv   # NUL: no file grows
# read the printed display id, then:
adb -s "$SERIAL" shell am start --display "$ID" \
    -n com.cyberjoy.x3/com.unity3d.player.UnityPlayerActivity
python engine/agentplay.py shot --display "$ID" --name bg
python engine/agentplay.py tap --preview 100 1120 --display "$ID"
python engine/agentplay.py swipe --preview 310 1000 310 500 --ms 500 --display "$ID"
python engine/agentplay.py key BACK --display "$ID"
```
`shot` finds the SurfaceFlinger id; `tap`/`swipe`/`key` send `input -d "$ID"`.
The ledger records the display, the foreground and both hashes.
Stopping scrcpy destroys the display and the game process. That is expected.

---

## 7. Open questions

1. **Loadout tabs**: hitbox or overlay? Test the diamond, the label, `motionevent`,
   then with `com.wispr.flowapp` stopped.
2. **Aim**: does the turret follow the last touch, or auto-target the nearest?
   Fix one point, take three frames, and compare the projectile line.
3. **Boss timing**: does `Plague Variant` always spawn at level 12? Check a
   second stage.
4. **Calls**: does the game pause on an answered call? The banner alone did not.
5. **Best loadout**: fill 3 role + 3 core skills, then compare the same stage.
6. **Stage 25**: the record is 03:58, so a clear exists. What build produced it?

---

## 7b. Known design debt (next pass)

The duplication is gone: `agentplay` calls `live.grab`, `collect.capture_to` now
uses `live.grab` too, and the pixel test is `collect.fingerprint` / `deltas`.
`agentplay` carries only the input layer, the guards and the preview. `doctor`
and `wait` are pre-flight and settle steps; `--fast` is the in-run mode. The
offline test covers the guards, the mapping, tap, swipe and key with a fake
device. The recorded replay now exists on a private display: on 22:27 the game
ran on display 6 (scrcpy virtual display), the Stage Chest button was tapped at
native (174,1950), and the frames hashed `300d3b8d…` → `463a4185…` (mean 37.46,
max 206). The tool now takes `--display N` on shot, tap, swipe and key, so the
same path runs through the guards and the ledger. On 22:37 it ran on display 7:
`shot --display 7` (1080×2316, preview 620×1330), `tap --preview 100 1120
--display 7` → native (174,1950), Stage Chest opened, hashes `06848c8b…` →
`0c970101…` (mean 37.87, max 204). A 90 s preview was refused; the shop swipe
scrolled the page; the game ignored `BACK` on the home screen, the panel and the
shop. `wait --display 7` keeps the display, so the next preview tap works. The
display records to `NUL`, so no file grows. Next: a main-screen replay still
needs the owner's yes; the stage carousel does not rotate on a swipe.

## 8. Evidence

| Time (UTC) | Item | Value |
|---|---|---|
| 21:49:56 | shot | 1080×2316, 500,385 B; preview 620×1330, 55,556 B, ×1.7419 |
| 21:50:19 | dry tap | preview (310,1228) → native (540,2138), not sent |
| 21:50:20 | before frame | live battle at 00:28, Lv.3/20 (not the loadout panel) |
| 21:50:22 | tap | native (77,2213), delta 6.03 / 155 |
| 21:50:39 | wait | 4 frames, mean 5.9–9.7, not settled (live battle) |
| 21:53 | link | `adb devices` empty, mDNS empty |
| 21:54 | guard | 60 s preview refused; fresh preview → (540,1794) |
| 22:19:56 | shot | 1080×2316, 1,134,519 B; preview 620×1330, 143,509 B |
| 22:20:01 | tap | native (77,197); the before frame was already Facebook; after is the Facebook login; foreground at tap `com.facebook.katana/LoginActivity`; before `a2bea39a…`, after `21fa2aca…`; mean 26.09, max 218 |
| 22:21 | guard | foreground stored with the shot; a change is refused, and re-checked before every send (offline test) |
| 22:27:10 | background shot | display 6, 1080×2316, `300d3b8d…` |
| 22:27:12 | background tap | native (174,1950), Stage Chest, `463a4185…`, mean 37.46, max 206 |
| 22:27:12 | display 0 | still Instagram; no input on display 0 |
| 22:37:29 | tool shot, display 7 | 1080×2316, preview 620×1330, 57,947 B |
| 22:37:49 | tool tap, display 7 | "Tap to Start", mean 25.35, max 246 |
| 22:39:22 | tool tap, display 7 | Stage Chest at native (174,1950), `06848c8b…` → `0c970101…`, mean 37.87, max 204 |
| 22:39:44 | tool key BACK, display 7 | sent; the panel ignored it, mean 0.11, max 19 |
| 22:40:29 | tool swipe, display 7 | native (697,1219)→(348,1219), 300 ms; the Stage Chest panel opened, mean 37.84, max 204 |
| 22:42:02 | stale guard, display 7 | 90 s preview refused |
| 22:42:41 | tool swipe, display 7 | native (958,1219)→(174,1219), 800 ms, mean 1.55, max 100; stage unchanged |
| 22:50:18 | doctor, both displays | 0: Facebook; 7: game; ready |
| 22:50:34 | tool key BACK, display 7 | sent on the home screen; the game ignored it, mean 1.66, max 121 |
| 22:50:57 | tool tap, display 7 | Shop at native (70,2238), mean 33.29, max 188 |
| 22:51:24 | tool swipe, display 7 | shop scroll, native (540,1741)→(540,871), 500 ms, mean 24.38, max 191 |
| 22:51:36 | tool key BACK, display 7 | sent on the shop; the game ignored it, mean 0.15, max 15 |
| 16:31–16:41 | run | Normal 25, defeat 02:49, Lv.12/20, boss Plague Variant x10 |

Privacy: the Instagram and Facebook frames from the failed 22:20 attempt were
deleted. The hashes above stay in `local-only/agent-play/actions.jsonl`; the
pixels do not.
