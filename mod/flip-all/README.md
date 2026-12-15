# flip-all: All Assemble board read (current) — V3 Elite record below

> **CURRENT LINE (2026-12-13): V6.11 Elite bottom name strip (clone or game tip) + regular card faces restored.**
> Payload: `patch_flipall_v5.lua` (78,638 B, sha `91b596fc…`). Deploy: `deploy_v58.sh` (hardened; battery ≤ 36.0 C).
> V6.11 puts the five slot names and their tags on a bottom line, so the owner can see which offers have an extra draw (AD-REDRAW) or a free extra. The game keeps its own card faces and tap areas in the original fan. It does not write card titles or effect text, does not open the detail faces, and does not move or scale the cards. V6.9 hides the square back overlay that updateUI leaves on top of the face, so the regular face symbols show after every update; the detail face stays off until the pick. V6.11 first tries a text clone below the prompt (UILabel included); if that fails, it writes the game tip and wraps its SetLocalize in a separate pcall so the wrapper cannot stop the text write (live V6.10: paint=0 write-failed).

Status (V3 Elite record, 2026-12-11): **done and seen on the phone (2026-12-11).** One Elite offer showed five
face-up cards and the loop stopped without a tap. The Play build is back; its first boot
signed in with Google and loaded the owner's save (`loadFromStore succeed: 4`).

## What it does

On the Elite Loot panel the game shows one card and keeps four face down. This patch
draws five cards when the panel opens, shows all five faces, and applies **only the card
you tap**: the pick goes through the game's own `selectRogueCard` and
`recordEliteDrawCard`, so the result is a normal pick, not an extra card.

## Files

| file | role |
|---|---|
| `patch.lua` | the patch. Runs inside the game from app storage. |
| `loader.lua` | the 592-byte loader that already sits in the `hotfix.lua` slot of the guest build. Reads `patch.lua` and runs it. |
| `test_patch.lua` | headless test: mock `UIManager`, no game files, no phone. |
| `run_test.py` | runs the test with `lupa` (host LuaJIT). |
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

## Test

Headless (16 checks, about 2 seconds):

```
py -3 mod/flip-all/run_test.py
```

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
- Do not tap the ad button on any panel; the script never does.
