/* game_card_art.js - game weapon emblems and card art for card_ui (loaded by index.html).
 *
 * Uses the real Rogue Defender 8.2.0 sprites in folder game_art/ (extracted from the
 * Unity asset pack tpatlas/weapon.ab):
 *   weapon_<id>.png (1..13) = weapon/weapon_icon_<id>_s  round skill icon with its ring
 *   weapon_0.png            = weapon/weapon_icon_empty_s  "no weapon" emblem
 *
 * In the game a skill card shows its weapon's round skill emblem (the card choice
 * screen and the skill list use weapon_icon_<id>_s; see RogueCardInfoWidget.lua and
 * RangerEquipPage.lua). General (0) and Special (99) cards use the empty emblem.
 *
 * API (window.GameArt):
 *   GameArt.weaponIcon(weaponId, size)      -> inline HTML string (round skill emblem <img>)
 *   GameArt.cardArt(card, weaponId, opts)   -> inline HTML string (the card's weapon emblem)
 *   GameArt.weaponHue(weaponId)             -> panel stripe hex color taken from the emblem art
 */
(function () {
  "use strict";
  var G = (window.GameArt = window.GameArt || {});
  var ART = "game_art/";

  /* Panel stripe color: the main paint color of the game's weapon_icon_<id>_s sprite,
   * brightened for use as a UI accent. Weapon names come from the catalog. */
  var HUE = {
    0: "#5af0ff", 1: "#6f7bff", 2: "#ff5cc4", 3: "#ff6a4a", 4: "#ffc24a",
    5: "#45e0a0", 6: "#3f8cff", 7: "#b45cff", 8: "#ff8a3a", 9: "#6670ff",
    10: "#ffd24a", 11: "#3fe0d0", 12: "#4fe6d0", 13: "#c95cff", 99: "#5af0ff"
  };

  function clampNum(v, lo, hi, dflt) {
    var n = Number(v);
    if (!Number.isFinite(n)) return dflt;
    return Math.min(hi, Math.max(lo, n));
  }

  function spriteName(weaponId) {
    var n = Number(weaponId);
    return (n >= 1 && n <= 13) ? String(n) : "0";
  }

  G.weaponIcon = function (weaponId, size) {
    var s = Math.round(clampNum(size, 12, 512, 48));
    return '<img class="gc-weapon-art" src="' + ART + "weapon_" + spriteName(weaponId) +
      '.png" width="' + s + '" height="' + s +
      '" alt="" draggable="false" aria-hidden="true">';
  };

  G.cardArt = function (card, weaponId, opts) {
    var o = opts && typeof opts === "object" ? opts : {};
    var s = Math.round(clampNum(o.size != null ? o.size : 36, 16, 240, 36));
    return '<img class="gc-card-art" src="' + ART + "weapon_" + spriteName(weaponId) +
      '.png" width="' + s + '" height="' + s +
      '" alt="" draggable="false" aria-hidden="true">';
  };

  G.weaponHue = function (weaponId) {
    var n = Number(weaponId);
    return HUE[n] || HUE[0];
  };
})();
