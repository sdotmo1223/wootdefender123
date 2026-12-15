# When does the game pick the Elite Loot cards? (2026-12-11)

Question: on the Elite Loot screen, are the five cards picked when the panel opens, or one
at a time when you tap? Can their names be known before the flip?

Answer: **one at a time, at the moment you tap.** Nothing is drawn when the panel opens.
So no one can name the cards before the tap, not the game and not a tool.

Files only. Phone not used. Source: `extract/BattleChoiceTurnTablePanel.dump.txt`
(new dump, made by `recon/dumpmodule.py`).

## 1. Which module is the Elite Loot screen

The screen that shows "Elite Loot" and "Please select a skill card" is drawn by
`BattleChoiceTurnTablePanel.lua`. Only two modules carry the name `recordEliteDrawCard`:
this panel and `PlayerRecord.lua` (the recorder). It also has the face-down back icon
(`_imgIconBack`), the ad draw-again strings (`ROGUE_DRAW_AGAIN`, `ROGUE_DRAW_AGAIN_AD`),
and one draw per pick.

This is **not** `BattleChoiceUpgradePanel.lua`, the level-up panel. The draw table and the
56 hands do not describe this screen.

## 2. What happens at open

`initUI` (proto #4) does four things:

| code | what |
|---|---|
| `[0024]-[0025]` | `_rougeIds = {}` — the list of cards already drawn starts **empty** |
| `[0013]-[0016]` | `_maxDrawNum = 1`, `_currentDrawNum = 0` |
| `[0023]` | `_drawIdxType = _battleRouge:randomDeathDraw()` — the per-slot type order for this panel |
| `[0038]-[0040]` | `playShowCardsAnim()` |

`playShowCardsAnim` (proto #33) only moves the widgets into place with a small delay. It
reads no card and draws no card. So when the panel opens, the client holds no card
identities at all.

## 3. What happens when you tap

| step | proto | code |
|---|---|---|
| tap | #18 `dealAfterClickCard` | `_selectCardIdxs:insert(idx)`, `_rogueDrawType[_drawIdxType[#_selectCardIdxs]] = idx`, then `showCard(idx)` |
| show | #26 `showCard` | `card = self:randomCard()`, `_rogueWidgets[idx]:updateUI(card, true)`, `playDrawAnim(...)` |
| draw | #20 `randomCard` | `card = _battleRouge:randomCardsInPool(1, 1, true)[1]`; `_playerSelf:selectRogueCard(card)`; `P._playerRecord:recordEliteDrawCard(card)`; `_rougeIds[#_rougeIds + 1] = card` |

The order inside `showCard` is the key point: the card is drawn **first**, then the widget
is updated, then the flip animation runs. The draw and the flip are the same event.

The card is also drawn on the **client**: `randomCardsInPool` is a Lua function in
`BattleRougePool`. The server is told afterwards, through `recordEliteDrawCard`. This
matches the earlier finding that `_lastRougeSelectCardNum` is set on the client too.

The "draw all" path (`showAllCards`, proto #31) does the same thing in a loop: one
`self:randomCard()` for each card it reveals. There is no separate pre-filled list there
either.

## 4. So can the names be known before the flip?

| when | possible? | why |
|---|---|---|
| before the panel opens | no | the card is drawn by the panel |
| while the panel is open, before you tap | **no** | `_rougeIds` is empty; no card exists yet |
| between the tap and the end of the flip | **yes, by a runtime read** | the card is in memory as soon as `randomCard` returns, a few frames before the animation ends |

The last row needs a hook on `randomCard` or `randomCardsInPool` (Frida or a mod). That is
a runtime tool, outside the scope we agreed. It would also show the card only after you
tap, so it cannot tell you "which card is behind slot 3" before you choose.

Honest conclusion: **this question has no answer inside the files.** A face-down card has
no identity in the client until the tap. Only a runtime read at the moment of the draw can
see it, and that read comes too late to guide the choice.

## 5. Side findings

* `_drawIdxType = randomDeathDraw()` gives the per-slot type order. `randomDeathDraw`
  (proto #57 of `BattleRougePool`) is the function with the 7500/2000/500 weights that we
  earlier separated from the level-up hand. Its output here is a table, so it is not only
  the death draw.
* The third argument `true` in `randomCardsInPool(1, 1, true)` is not decoded.
* The ad refresh gives one more pick (`_adNum = min(getLeftAdDrawNum(), 1)`), which matches
  the "Remaining Refresh: 1/1" text on the screen.

## 6. Reproduce

```
py -3 recon/dumpmodule.py BattleChoiceTurnTablePanel.lua extract/BattleChoiceTurnTablePanel.dump.txt
grep -n "proto #20" extract/BattleChoiceTurnTablePanel.dump.txt
```

Data: `kb/elite-draw-2026-12-11.json`. The dump is committed next to the other
`extract/*.dump.txt` files, so a reader can check every line above without running
anything.
