/* game_chip_art.js - game chip (gem) icons for card_ui (loaded by index.html).
 *
 * Uses the real Rogue Defender 8.2.0 sprites in folder game_art/ (extracted from the
 * Unity asset pack tpatlas/item.ab):
 *   chip_frame_<q>.png  = item/item_bg_%02d          quality frame (the item cell)
 *   chip_<q>.png        = item/item_chip_%d          chip art, one per quality (1..7)
 *   slot_<p>.png        = item/item_equip_icon_%d    white slot glyph (p 1..6)
 *
 * As in the game's item cell (ItemWidget.lua, ItemWidget_goPart prefab): the quality
 * frame is the cell, the chip art sits in the middle, and the slot glyph sits bare in
 * the lower-right corner. The cell is sized by its parent (.chip-art, .picked-art,
 * .order-art).
 *
 * API (window.GameArt):
 *   GameArt.chipIcon({part, q, id}) -> inline HTML string (not SVG)
 *   GameArt.qualityName(q) -> Common | Great | Rare | Epic | Legendary | Mythic | Ultimate
 *   (quality colors are the --q1..--q7 CSS variables in game_theme.css)
 */
(function (root) {
  "use strict";
  var GameArt = root.GameArt = root.GameArt || {};
  var ART = "game_art/";

  // Quality colors taken from the game's own assets: item/item_filter_quality_<q>
  // and the border of item/item_bg_0<q> (Q7 is the rainbow frame, item_bg_07).
  var QUALITY = [
    null,
    { name: "Common", color: "#a8a8a8" },
    { name: "Great", color: "#14cfa8" },
    { name: "Rare", color: "#3cc4f8" },
    { name: "Epic", color: "#d078f8" },
    { name: "Legendary", color: "#f8c860" },
    { name: "Mythic", color: "#f88080" },
    { name: "Ultimate", color: "#ffd85a" }
  ];

  function clampInt(v, lo, hi, dflt) {
    var n = typeof v === "number" ? v : Number(v);
    if (!isFinite(n)) return dflt;
    n = Math.round(n);
    return n < lo || n > hi ? dflt : n;
  }

  function chipIcon(opts) {
    opts = opts || {};
    var part = clampInt(opts.part, 1, 6, 0);
    var q = clampInt(opts.q, 1, 7, 1);
    var idTxt = String(opts.id == null ? "" : opts.id).replace(/[^0-9]/g, "");
    var slot = part
      ? '<span class="gc-chip-slot"><img src="' + ART + "slot_" + part +
        '.png" alt="" draggable="false"></span>'
      : "";
    return '<span class="gc-chip gc-chip-q' + q + '"' + (idTxt ? ' data-chip="' + idTxt + '"' : "") +
      ' aria-hidden="true">' +
      '<img class="gc-chip-frame" src="' + ART + "chip_frame_" + q + '.png" alt="" draggable="false">' +
      '<img class="gc-chip-gem" src="' + ART + "chip_" + q + '.png" alt="" draggable="false">' +
      slot +
      "</span>";
  }

  function qualityName(q) {
    q = clampInt(q, 1, 7, 1);
    return QUALITY[q].name;
  }

  GameArt.chipIcon = chipIcon;
  GameArt.qualityName = qualityName;
})(typeof window !== "undefined" ? window : globalThis);
