# Lua: cards and economy

Target ships **781 LuaJIT BCDUMP v2 modules** (1562 records = 780 distinct
modules x 2 ABI copies). This repo holds:

- `extract/script.payload.bin` — the decrypted 11,388,528-byte payload (all modules)
- `extract/lua/manifest.json` — per-module index (name, offset, size, build path)
- `extract/lua/*.luac` — 40 modules extracted standalone for reading
- `extract/*.dump.txt` — 9 full disassemblies (register-tracked)
- `kb/upgrades.json` — the decoded result: **264 cards**, every field evidence-tagged

## Disassemblies committed (full text, not excerpts)
  extract/BattleChoiceUpgradePanel.dump.txt
  extract/BattlePlayer.dump.txt
  extract/BattleRouge.dump.txt
  extract/BattleRougePool.dump.txt
  extract/Data.dump.txt
  extract/battle_effect_enum.dump.txt
  extract/battle_rouge.dump.txt
  extract/battle_rouge_card.dump.txt

## Modules carrying card / economy logic
| module | role |
|---|---|
| `battle_rouge_card.lua` | **the card pool builder** — 264 card table constants, field names XOR-ish encrypted (`h = (h*131 + byte) % 16777213`) |
| `battle_rouge.lua` | 499 entries, 264 join the cards; `addRouge` (proto#23) is the consumer: `addProp(id,delta)` / `addAttachBuff` on player, weapon or skill |
| `BattleRougePool.lua` | the draw model: weighted groups, `getWeaponMultiply`, `originMax - taken`, cumulative-sum pick, 3 offers per hand |
| `BattleChoiceUpgradePanel.lua` | the in-battle offer UI (pc 76-79 fixes `_cardNum` = 3) |
| `BattlePlayer.lua` | stat container that receives `addProp` |
| `_enums.lua` | `BattlePropEnum` 163 names->ids, `BattleBuffEnum`, `BattleBuffTypeEnum` 23, `WeaponEnum` 14, `BattleTriggerEnum` 7 |
| `Data.lua` | the only module with reward-table shapes (`Data.dump.txt`) |
| `battle_effect_enum.lua` | battleEffect ids (e.g. `battleEffect37` = the `_type==2` draw bonus) |
| `PlayerStore.lua` / `ShopPanel`-class modules | store surface (module extracted, not yet decoded) |

### Module index sample (name / size / original build path)
  EmptyPanel.lua  459B  /Volumes/External/jenkins/workspace/X3/release/X3/Assets/FW/Lua/app/gameplay/ui/panel/EmptyPanel.lua
  tolua.lua  1250B  /Volumes/External/jenkins/workspace/X3/release/X3/Assets/Lua/3rd/tolua.lua
  ChipDropDetailPanel.lua  3831B  /Volumes/External/jenkins/workspace/X3/release/X3/Assets/FW/Lua/app/gameplay/ui/panel/common/ChipDropDetailPanel.lua
  WeaponTreePanel.lua  5178B  /Volumes/External/jenkins/workspace/X3/release/X3/Assets/FW/Lua/app/gameplay/ui/panel/weapon/WeaponTreePanel.lua
  ArkRebuildCardAvalibleWidget.lua  1246B  /Volumes/External/jenkins/workspace/X3/release/X3/Assets/FW/Lua/app/gameplay/ui/panel/widgets/ArkRebuildCardAvalibleWidget.lua
  AvatarChangePanel.lua  6982B  /Volumes/External/jenkins/workspace/X3/release/X3/Assets/FW/Lua/app/gameplay/ui/panel/common/AvatarChangePanel.lua
  ... 1562 records indexed, 336 matching card/economy/ad/store keywords

## Card schema as decoded (kb/upgrades.json, 264 entries)

```
id, game_id, name, text, short_text, rarity, tags, ops, props, buffs,
max_stacks, weight, type, stage, unlock_level, belong_weapon,
central_ban, prev_rouge_card, unlock_weapon_cards, weapon_tree_type,
name_key, desc_key, effects, unlock, evidence[]
```

`props` = the engine's own property id + name + delta. `ops` = only what the
advisor model can price (44 of 264 cards). `evidence[]` = {field, source,
confidence} per published field.

### Five real cards, verbatim from the KB
```json
{
 "id": "card_102",
 "game_id": 102,
 "name": "Bullets Boost",
 "text": "All Bullets DMG +50%",
 "short_text": null,
 "rarity": null,
 "tags": [],
 "ops": [
  {
   "stat": "damage",
   "mode": "mul",
   "value": 1.5
  }
 ],
 "props": [
  {
   "id": 220,
   "prop": "DmgAddPer",
   "value": 50
  }
 ],
 "buffs": [],
 "max_stacks": null,
 "weight": 3,
 "type": 1,
 "stage": 1,
 "unlock_level": 1,
 "belong_weapon": null,
 "central_ban": 10,
 "prev_rouge_card": null,
 "unlock_weapon_cards": null,
 "weapon_tree_type": null,
 "name_key": "SID_BATTLE_ROUGE_CARD_NAMESID_102",
 "desc_key": "SID_BATTLE_ROUGE_CARD_DESCSID_102",
 "effects": {
  "_parent": 102,
  "_belongWeapon": 102,
  "_addEffect": 1,
  "_attachBuffs": 1,
  "_addProps": {
   "220.0": 50
  },
  "_slot10": {
   "2": 10201
  }
 },
 "unlock": {
  "min_level": 1
 },
 "evidence": [
  {
   "field": "weight",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "type",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "stage",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "unlock_level",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "central_ban",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "prev_rouge_card",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "unlock_weapon_cards",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "name_key",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "desc_key",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "name",
   "source": "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)",
   "confidence": "observed"
  },
  {
   "field": "text",
   "source": "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)",
   "confidence": "observed"
  },
  {
   "field": "short_text",
   "source": "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)",
   "confidence": "observed"
  },
  {
   "field": "belong_weapon",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "effects",
   "source": "script.payload.bin:battle_rouge.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "props",
   "source": "battle_rouge._addProps keys are BattlePropEnum ids; each id is named by the game's own enum table, and every id used here is present in it",
   "confidence": "observed"
  },
  {
   "field": "ops",
   "source": "derived by joining props to kb/statmap.json (schema rule 2). Properties whose model mapping is null are published in props and dropped from ops: they are weapon mechanics the advisor model does not represent, not values it can price",
   "confidence": "derived"
  },
  {
   "field": "buffs",
   "source": "battle_rouge._attachBuffs is buffId -> params; ids join battle_buff.lua, whose _type indexes BattleBuffTypeEnum. Param sub-slot names are not established and are published raw",
   "confidence": "observed"
  },
  {
   "field": "max_stacks",
   "source": "_selectMax (slot 12) is absent on all 264 cards; BattleRougePool.initOriginPool reads it but the config never sets it, so no cap is published rather than a guessed one",
   "confidence": "observed"
  },
  {
   "field": "rarity",
   "source": "the card config has no quality field; _weight is the game's own scarcity number and is published separately",
   "confidence": "observed"
  }
 ]
}
{
 "id": "card_501",
 "game_id": 501,
 "name": "Field Amplification",
 "text": "Distortion Field DMG +50%",
 "short_text": null,
 "rarity": null,
 "tags": [],
 "ops": [
  {
   "stat": "damage",
   "mode": "mul",
   "value": 1.5
  }
 ],
 "props": [
  {
   "id": 220,
   "prop": "DmgAddPer",
   "value": 50
  }
 ],
 "buffs": [],
 "max_stacks": null,
 "weight": 3,
 "type": 5,
 "stage": 1,
 "unlock_level": 1,
 "belong_weapon": null,
 "central_ban": 10,
 "prev_rouge_card": null,
 "unlock_weapon_cards": null,
 "weapon_tree_type": null,
 "name_key": "SID_BATTLE_ROUGE_CARD_NAMESID_501",
 "desc_key": "SID_BATTLE_ROUGE_CARD_DESCSID_501",
 "effects": {
  "_parent": 501,
  "_belongWeapon": 501,
  "_addEffect": 5,
  "_attachBuffs": 5,
  "_addProps": {
   "220.0": 50
  }
 },
 "unlock": {
  "min_level": 1
 },
 "evidence": [
  {
   "field": "weight",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "type",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "stage",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "unlock_level",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "central_ban",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "prev_rouge_card",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "unlock_weapon_cards",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "name_key",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "desc_key",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "name",
   "source": "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)",
   "confidence": "observed"
  },
  {
   "field": "text",
   "source": "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)",
   "confidence": "observed"
  },
  {
   "field": "short_text",
   "source": "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)",
   "confidence": "observed"
  },
  {
   "field": "belong_weapon",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "effects",
   "source": "script.payload.bin:battle_rouge.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "props",
   "source": "battle_rouge._addProps keys are BattlePropEnum ids; each id is named by the game's own enum table, and every id used here is present in it",
   "confidence": "observed"
  },
  {
   "field": "ops",
   "source": "derived by joining props to kb/statmap.json (schema rule 2). Properties whose model mapping is null are published in props and dropped from ops: they are weapon mechanics the advisor model does not represent, not values it can price",
   "confidence": "derived"
  },
  {
   "field": "buffs",
   "source": "battle_rouge._attachBuffs is buffId -> params; ids join battle_buff.lua, whose _type indexes BattleBuffTypeEnum. Param sub-slot names are not established and are published raw",
   "confidence": "observed"
  },
  {
   "field": "max_stacks",
   "source": "_selectMax (slot 12) is absent on all 264 cards; BattleRougePool.initOriginPool reads it but the config never sets it, so no cap is published rather than a guessed one",
   "confidence": "observed"
  },
  {
   "field": "rarity",
   "source": "the card config has no quality field; _weight is the game's own scarcity number and is published separately",
   "confidence": "observed"
  }
 ]
}
{
 "id": "card_101",
 "game_id": 101,
 "name": "Volley Shot",
 "text": "Bullets +1, DMG -15%",
 "short_text": "Bullets +1",
 "rarity": null,
 "tags": [],
 "ops": [
  {
   "stat": "damage",
   "mode": "mul",
   "value": 0.85
  }
 ],
 "props": [
  {
   "id": 54,
   "prop": "Salvo",
   "value": 1
  },
  {
   "id": 220,
   "prop": "DmgAddPer",
   "value": -15
  }
 ],
 "buffs": [],
 "max_stacks": null,
 "weight": 2,
 "type": 1,
 "stage": 1,
 "unlock_level": 1,
 "belong_weapon": 101,
 "central_ban": 20,
 "prev_rouge_card": null,
 "unlock_weapon_cards": null,
 "weapon_tree_type": null,
 "name_key": "SID_BATTLE_ROUGE_CARD_NAMESID_101",
 "desc_key": "SID_BATTLE_ROUGE_CARD_DESCSID_101",
 "effects": {
  "_parent": 101,
  "_belongWeapon": 101,
  "_addEffect": 1,
  "_attachBuffs": 1,
  "_addProps": {
   "54.0": 1,
   "220.0": -15
  },
  "_slot10": {
   "2": 10101
  }
 },
 "unlock": {
  "min_level": 1
 },
 "evidence": [
  {
   "field": "weight",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "type",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "stage",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "unlock_level",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "central_ban",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "prev_rouge_card",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "unlock_weapon_cards",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "name_key",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "desc_key",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "name",
   "source": "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)",
   "confidence": "observed"
  },
  {
   "field": "text",
   "source": "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)",
   "confidence": "observed"
  },
  {
   "field": "short_text",
   "source": "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)",
   "confidence": "observed"
  },
  {
   "field": "belong_weapon",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "effects",
   "source": "script.payload.bin:battle_rouge.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "props",
   "source": "battle_rouge._addProps keys are BattlePropEnum ids; each id is named by the game's own enum table, and every id used here is present in it",
   "confidence": "observed"
  },
  {
   "field": "ops",
   "source": "derived by joining props to kb/statmap.json (schema rule 2). Properties whose model mapping is null are published in props and dropped from ops: they are weapon mechanics the advisor model does not represent, not values it can price",
   "confidence": "derived"
  },
  {
   "field": "buffs",
   "source": "battle_rouge._attachBuffs is buffId -> params; ids join battle_buff.lua, whose _type indexes BattleBuffTypeEnum. Param sub-slot names are not established and are published raw",
   "confidence": "observed"
  },
  {
   "field": "max_stacks",
   "source": "_selectMax (slot 12) is absent on all 264 cards; BattleRougePool.initOriginPool reads it but the config never sets it, so no cap is published rather than a guessed one",
   "confidence": "observed"
  },
  {
   "field": "rarity",
   "source": "the card config has no quality field; _weight is the game's own scarcity number and is published separately",
   "confidence": "observed"
  }
 ]
}
{
 "id": "card_109",
 "game_id": 109,
 "name": "Bullet Explosion",
 "text": "Has chance to explode on hit",
 "short_text": null,
 "rarity": null,
 "tags": [],
 "ops": [],
 "props": [],
 "buffs": [],
 "max_stacks": null,
 "weight": 1,
 "type": 1,
 "stage": 1,
 "unlock_level": 1,
 "belong_weapon": null,
 "central_ban": 10,
 "prev_rouge_card": null,
 "unlock_weapon_cards": [
  3
 ],
 "weapon_tree_type": null,
 "name_key": "SID_BATTLE_ROUGE_CARD_NAMESID_109",
 "desc_key": "SID_BATTLE_ROUGE_CARD_DESCSID_109",
 "effects": {
  "_parent": 109,
  "_belongWeapon": 109,
  "_addEffect": 1,
  "_belongSkill": 102
 },
 "unlock": {
  "min_level": 1
 },
 "evidence": [
  {
   "field": "weight",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "type",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "stage",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "unlock_level",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "central_ban",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "prev_rouge_card",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "unlock_weapon_cards",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "name_key",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "desc_key",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "name",
   "source": "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)",
   "confidence": "observed"
  },
  {
   "field": "text",
   "source": "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)",
   "confidence": "observed"
  },
  {
   "field": "short_text",
   "source": "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)",
   "confidence": "observed"
  },
  {
   "field": "belong_weapon",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "effects",
   "source": "script.payload.bin:battle_rouge.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "props",
   "source": "battle_rouge._addProps keys are BattlePropEnum ids; each id is named by the game's own enum table, and every id used here is present in it",
   "confidence": "observed"
  },
  {
   "field": "ops",
   "source": "derived by joining props to kb/statmap.json (schema rule 2). Properties whose model mapping is null are published in props and dropped from ops: they are weapon mechanics the advisor model does not represent, not values it can price",
   "confidence": "derived"
  },
  {
   "field": "buffs",
   "source": "battle_rouge._attachBuffs is buffId -> params; ids join battle_buff.lua, whose _type indexes BattleBuffTypeEnum. Param sub-slot names are not established and are published raw",
   "confidence": "observed"
  },
  {
   "field": "max_stacks",
   "source": "_selectMax (slot 12) is absent on all 264 cards; BattleRougePool.initOriginPool reads it but the config never sets it, so no cap is published rather than a guessed one",
   "confidence": "observed"
  },
  {
   "field": "rarity",
   "source": "the card config has no quality field; _weight is the game's own scarcity number and is published separately",
   "confidence": "observed"
  }
 ]
}
{
 "id": "card_1",
 "game_id": 1,
 "name": "Turret",
 "text": null,
 "short_text": null,
 "rarity": null,
 "tags": [],
 "ops": [],
 "props": [],
 "buffs": [],
 "max_stacks": null,
 "weight": 1,
 "type": 1,
 "stage": 1,
 "unlock_level": 1,
 "belong_weapon": null,
 "central_ban": 50,
 "prev_rouge_card": null,
 "unlock_weapon_cards": null,
 "weapon_tree_type": null,
 "name_key": "SID_BATTLE_ROUGE_CARD_NAMESID_1",
 "desc_key": "SID_BATTLE_ROUGE_CARD_DESCSID_1",
 "effects": {
  "_parent": 1,
  "_belongWeapon": 1,
  "_addEffect": 1,
  "_attachBuffs": 1
 },
 "unlock": {
  "min_level": 1
 },
 "evidence": [
  {
   "field": "weight",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "type",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "stage",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "unlock_level",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "central_ban",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "prev_rouge_card",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "unlock_weapon_cards",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "name_key",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "desc_key",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "name",
   "source": "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)",
   "confidence": "observed"
  },
  {
   "field": "text",
   "source": "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)",
   "confidence": "observed"
  },
  {
   "field": "short_text",
   "source": "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)",
   "confidence": "observed"
  },
  {
   "field": "belong_weapon",
   "source": "script.payload.bin:battle_rouge_card.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "effects",
   "source": "script.payload.bin:battle_rouge.lua proto#4",
   "confidence": "observed"
  },
  {
   "field": "props",
   "source": "battle_rouge._addProps keys are BattlePropEnum ids; each id is named by the game's own enum table, and every id used here is present in it",
   "confidence": "observed"
  },
  {
   "field": "ops",
   "source": "derived by joining props to kb/statmap.json (schema rule 2). Properties whose model mapping is null are published in props and dropped from ops: they are weapon mechanics the advisor model does not represent, not values it can price",
   "confidence": "derived"
  },
  {
   "field": "buffs",
   "source": "battle_rouge._attachBuffs is buffId -> params; ids join battle_buff.lua, whose _type indexes BattleBuffTypeEnum. Param sub-slot names are not established and are published raw",
   "confidence": "observed"
  },
  {
   "field": "max_stacks",
   "source": "_selectMax (slot 12) is absent on all 264 cards; BattleRougePool.initOriginPool reads it but the config never sets it, so no cap is published rather than a guessed one",
   "confidence": "observed"
  },
  {
   "field": "rarity",
   "source": "the card config has no quality field; _weight is the game's own scarcity number and is published separately",
   "confidence": "observed"
  }
 ]
}
```

## Economy greps (what the Lua actually names)
```
token      hits in extract/*.dump.txt
iap          4
ad           4
shop         3
gold         3
purchase     2
energy       2
diamond      2
currency     1
coin         1
reward     only in Data.dump.txt
```
Sources: `grep -ohiE '\b(currency|wallet|grant|reward|roll|inventory|unlock|energy|gold|gem|diamond|coin|shop|purchase|iap|receipt|entitlement|ad|revive)\b' extract/*.dump.txt`

## Where the economy is NOT
- No wallet/currency class in IL2CPP metadata (02).
- No purchase/verification logic in the 9 decoded modules: `IAP` appears as a
  button/panel label, not as receipt validation. Anything that *grants* a
  reward is server-side. `PlayerAd.lua` fires `onFinishRewardAd` and keeps a
  watch count; the repo holds no net code, so the transport is not shown.
