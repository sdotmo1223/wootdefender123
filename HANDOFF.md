# HANDOFF — Rogue Defender Oracle

> **History only (8.1.1, 2026-12-08).** The current brief is `handoff/NEXT-AGENT-PACKET.md`.
> Keep this text for the record; its target version, paths and fences are out of date.

Paste the block below into a fresh session. It is self-contained.

```text
PROJECT: "Oracle" — decoded upgrade KB + scoring advisor for the Android game
com.cyberjoy.x3 ("Rogue Defender") v8.1.1. Work lives in D:\rogue-advisor.

TECHNICAL LIMITS (measured on this phone): US S918U, locked bootloader, no `su`, so
no root, no Frida, no Play Integrity spoofing, no signature patching of the Play build
(a guest repack with a new key is allowed since 2026-12-11). The tooling
reads extracted files and screen pixels. Display 0 belongs to the owner; an agent
taps only on a private display, and only when the owner asks.

ENVIRONMENT (verified)
- Target already resolved: com.cyberjoy.x3, versionCode 126, versionName 8.1.1,
  arm64-v8a, Unity IL2CPP + tolua Lua. Do NOT re-run recon.
- Python 3.15, stdlib only, no pip/venv. All work under D:\rogue-advisor.
- Disk: D: 1.72 TB free, C: 3.48 GB. Resident: apk/ 422.5 MB, extract/ 43.5 MB,
  kb/ 1.24 MB, recon/ 0.21 MB, engine/ 0.04 MB. Never install >~50 MB without
  asking; never evict without being asked.

READ FIRST (do not rewrite): D:\rogue-advisor\README.md — evidence chain, a
"Status" section that states exactly what is decoded, a CORRECTION block, and
"What is still open".

WHAT IS DONE AND VERIFIED (run each command before trusting any claim)
1. The payload is LuaJIT BCDUMP v2, NOT luac 5.x. 1562 records parse
   byte-exactly: python recon\ljparse.py --check -> 1562/1562, 0 failed.
   780 distinct modules x 2 ABI copies.
2. recon/ljparse.py is a stdlib LuaJIT parser + disassembler. Operand rules that
   were established and must not be re-litigated:
   - KGC operands index constants in REVERSE dump order: real = sizekgc-1-operand.
   - FNEW's D is a KGC index too (same reverse rule), so it resolves to a CHILD
     constant; a parent's first CHILD constant is the LAST-dumped child proto.
   - "ISxx A D ; JMP -> L" executes the JMP when xx(A,D) is TRUE (the opcode is
     emitted with the inverted condition). Getting this backwards inverts every
     branch in the file.
   - CALL is BCINS_ABC(BC_CALL, base, nres+1, nargs+1); in FR2 (flags & 0x08,
     arm64) arguments start at A+2.
   - KSHORT's operand is signed 16-bit; TGETS's string operand is the 8-bit C.
3. The config modules encrypt their field names: h = (h*131 + byte) % 16777213,
   prefixed "k". recon/kbextract.py cracks them against the game's own string
   vocabulary and extracts battle_rouge_card.lua (264 cards) and
   battle_rouge.lua (499 entries, 264 of which join the cards) with full
   register tracking. Do not replace it with recon/cardextract.py.
4. STAT NAMES ARE DECODED (this was the previous blocker, now closed).
   python recon\enums.py  -> kb/enums.json, and prints:
     BattlePropEnum 163 names; card _addProps uses 53 ids -> unmapped none
     BattleBuffEnum 9 + battle_buff.lua 61 entries; _attachBuffs 23 ids -> none
   The names were in _enums.lua all along (BattlePropEnum, BattleBuffEnum,
   BattleBuffTypeEnum, WeaponEnum, BattleTriggerEnum). A string search could
   never find them because they are table constants, not strings.
5. CARD NAMES AND TEXT ARE DECODED. python recon\l10n.py
   -> en_us.ab (LZ4HC) -> TextAsset m_Script at 2,768 (121,217 bytes) ->
   3,480 strings; SID table from StringEnums.lua verified as an exact
   bijection. 251/264 names, 262/264 descriptions, 26 short descriptions.
   13 card ids have NO SID entry in the shipped data (192, 371, 471, 571, 671,
   771, 823, 871, 971, 1071, 1171, 1271, 1371) — null, never id-as-name.
6. kb/upgrades.json is GENERATED: python recon\emit_kb.py
   264 cards, each with name/text/short_text, props (engine-native), ops (only
   what the model can price), buffs, and {field,source,confidence} evidence on
   every published field. kb/enums.json and kb/statmap.json are inputs;
   statmap.json is the schema-rule-2 human-decision file (status "proposed",
   decided_by null — the owner can veto any entry there and re-run emit_kb).
7. python engine\test_score.py -> 40 assertions (19 model + 21 real-card), exit 0.
   rank_offers() applies the GlobalDefense central-ban rule and breaks exact ties
   with the game's own draw weight.
8. The draw model is decoded end to end (README + the KB's "draw_model" block).
9. Effect semantics are EVIDENCED, not guessed: each card's English description
   is paired with the properties it carries; single-property cards state the
   meaning outright (DmgAddPer 25/25 "DMG +N%", DmgRangeAddPer "radius +N%",
   PenetrateNum "penetration +N", Salvo "Bullets +N"). BattleRouge.lua proto#23
   is the consumer: addProp / addAttachBuff on player, weapon or skill.

WHAT IS STILL OPEN (in cost-of-being-wrong order)
A. THE MODEL CANNOT PRICE 36 OF THE 53 PROPERTIES THE CARDS USE. statmap v2 now
   prices salvo (Salvo/RunningFire -> projectiles), penetration (PenetrateNum)
   and area (DmgRangeAddPer), with a labelled base of 1 projectile / 1 target /
   radius 1.0 in engine/score.py BASE_ASSUMPTION. Still unpriced: cooldown
   speed, duration, proc chance, element damage, the per-weapon escape hatches.
   72 cards have a priced effect today; 192 score 0 by construction. Next item:
   cooldown and duration, which need a per-skill clock the model does not have.
   kb/statmap.json already lists each unmapped property with its evidence and why
   it is unmapped — start from there, do not re-derive names.
B. max_stacks is null for all 264 cards, DELIBERATE. _selectMax (slot 12) and
   _id (slot 1) are absent from every card table constant, yet
   BattleRougePool.initOriginPool does _rogueCardsOriginPool[card._id] =
   card._selectMax. A nil key raises in LuaJIT. The likely explanation (not yet
   verified) is that _id is assigned at load time in code after the walker's
   FNEW stop — check battle_rouge_card.lua after the FNEW, do NOT invent a cap.
C. prev_rouge_card / unlock_weapon_cards ('ref', '_NNNN') point into
   duplicate_define.lua's dedup table; recorded as {ref: name}, unresolved.
D. DamageNum / DamageNumAddPer have consumer-defined units (attack count vs
   duration on different cards). Published, never modelled.
E. READING THE POOL IS SHIPPED: python engine\catalog.py -> kb\cards.html (264
   cards: name, weapon, weight, level, description, engine props, score, filter
   box). python engine\catalog.py "Name" "Name" ranks one real hand. Neither
   touches the phone or the game process.
F. LIVE LOOP IS SHIPPED (read-only, screencap only):
   python engine\live.py shot|rank|pick|panel|log|report
   python engine\collect.py --seconds 300        keep one frame per decision panel
   python engine\label.py --coverage|--page      frame corpus + evidence page
   Measured on a real 7-minute run: Level Up panels PRINT all 3 card names +
   descriptions (identifiable in advance); Elite Loot orbs print NOTHING, and a
   tapped orb reveals card ART ONLY - no name, ever. Panel detection = low-delta
   streak (64x36 luma; panel 0.02-0.90 vs battle 5.4-34.0).
   python engine\pool.py --weapons "Focus Laser,Mortar"   draw-model prior; it
   correctly contains the 3 cards the game offered in the reviewed hand.
   python engine\art.py add FRAME "Card Name" / match FRAME  icon lookup, starts
   EMPTY by design and refuses to identify under 3 templates.

RULES
- Verify before claiming: run the command and show the output. Never report
  success from a file's existence.
- kb/upgrades.json stays generated by recon\emit_kb.py; a hand edit will be lost.
  kb/enums.json stays generated by recon\enums.py.
- kb/statmap.json is the ONLY hand-edited KB input, by design (schema rule 2).
- Report disk cost as transient vs resident; ask before installing.
```
