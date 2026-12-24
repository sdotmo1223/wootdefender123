/* game_chip_art.js - game-style chip (gem) icons for card_ui (loaded by index.html).
 *
 * Self-contained browser script: no network, no images, no build step. Each icon is
 * one small inline SVG in the look of Rogue Defender's gem chips: a faceted
 * hexagon stone, bright beveled rim, inner glow and the slot glyph in the center
 * (Emitter, LiDAR, Processor, Controller, Database, Battery). Quality shows in the
 * stone, rim and glow color; Q7 adds a multi-color rainbow rim. A small Q badge
 * sits in the lower-right corner on icons 32 px and larger.
 *
 * API (window.GameArt):
 *   GameArt.chipIcon({part, q, id, size}) -> inline <svg> string (size defaults to 44)
 *   GameArt.qualityName(q)  -> Common | Great | Rare | Epic | Legendary | Mythic | Ultimate
 *   GameArt.qualityColor(q) -> hex color string
 *   GameArt.partName(part)  -> Emitter | LiDAR | Processor | Controller | Database | Battery
 */
(function (root) {
  "use strict";
  var GameArt = root.GameArt = root.GameArt || {};
  var uid = 0;

  var QUALITY = [
    null,
    { name: "Common", color: "#b9c4d0" },
    { name: "Great", color: "#4fd66b" },
    { name: "Rare", color: "#3aa6ff" },
    { name: "Epic", color: "#b26bff" },
    { name: "Legendary", color: "#ffb020" },
    { name: "Mythic", color: "#ff4d5e" },
    { name: "Ultimate", color: "#ffd166" }
  ];

  var PARTS = { 1: "Emitter", 2: "LiDAR", 3: "Processor", 4: "Controller", 5: "Database", 6: "Battery" };

  // Slot glyphs, drawn in a 64x64 box around (30, 30) with x 16..44 and y 16..42.
  // All are white strokes on the dark gem center so they stay readable at 28 px.
  var GLYPHS = {
    1: // Emitter: upward beam arrow over a base bar with side rays
      '<path d="M19 42 H41"/><path d="M30 41 V22"/><path d="M22 30 L30 20 L38 30"/>' +
      '<path d="M21 35 L17 30"/><path d="M39 35 L43 30"/>',
    2: // LiDAR: radar arcs over a ping dot
      '<path d="M16 34 Q30 12 44 34"/><path d="M21 37 Q30 22 39 37"/>' +
      '<circle cx="30" cy="40" r="2.4" fill="#ffffff" stroke="none"/>',
    3: // Processor: chip die with pins on all four sides
      '<rect x="21" y="20" width="18" height="18" rx="3"/>' +
      '<rect x="26" y="25" width="8" height="8" rx="1.5" fill="#ffffff" stroke="none"/>' +
      '<path d="M26 20 V16 M31 20 V16 M36 20 V16 M26 38 V42 M31 38 V42 M36 38 V42" stroke-width="2.3"/>' +
      '<path d="M21 25 H17 M21 30 H17 M21 35 H17 M39 25 H43 M39 30 H43 M39 35 H43" stroke-width="2.3"/>',
    4: // Controller: game pad with a D-pad and two buttons
      '<path d="M22 24 H38 Q43 24 43 30 Q43 40 39 40 Q36 40 34 36 H26 Q24 40 21 40 Q17 40 17 30 Q17 24 22 24 Z" fill="rgba(255,255,255,0.16)"/>' +
      '<path d="M21.5 30 H27.5 M24.5 27 V33" stroke-width="2.4"/>' +
      '<circle cx="35" cy="29" r="1.7" fill="#ffffff" stroke="none"/>' +
      '<circle cx="38.5" cy="32.5" r="1.7" fill="#ffffff" stroke="none"/>',
    5: // Database: stacked data disks
      '<ellipse cx="30" cy="21" rx="12" ry="4.4"/>' +
      '<path d="M18 21 V38 A12 4.4 0 0 0 42 38 V21"/>' +
      '<path d="M18 27.7 A12 4.4 0 0 0 42 27.7"/>' +
      '<path d="M18 32.9 A12 4.4 0 0 0 42 32.9"/>',
    6: // Battery: cell with a bolt
      '<rect x="18" y="22" width="22" height="19" rx="3"/>' +
      '<rect x="40.5" y="27.5" width="4" height="8" rx="1.5" fill="#ffffff" stroke="none"/>' +
      '<path d="M32 23 L24 32.5 H29.8 L27 40.5 L36 30 H30.2 Z" fill="#ffffff" stroke="none"/>'
  };
  var GLYPH_DEFAULT =
    '<path d="M30 17 L43 30 L30 43 L17 30 Z"/><circle cx="30" cy="30" r="4" fill="#ffffff" stroke="none"/>';

  // Pointy-top hexagon around (32, 32), radius 24.5, rounded corners.
  function hexPoints() {
    var pts = [];
    for (var i = 0; i < 6; i++) {
      var a = (-90 + i * 60) * Math.PI / 180;
      pts.push([32 + 24.5 * Math.cos(a), 32 + 24.5 * Math.sin(a)]);
    }
    return pts;
  }

  function roundedPoly(pts, r) {
    var n = pts.length, d = "";
    for (var i = 0; i < n; i++) {
      var p0 = pts[(i + n - 1) % n], p1 = pts[i], p2 = pts[(i + 1) % n];
      var v1x = p0[0] - p1[0], v1y = p0[1] - p1[1];
      var v2x = p2[0] - p1[0], v2y = p2[1] - p1[1];
      var l1 = Math.hypot(v1x, v1y), l2 = Math.hypot(v2x, v2y);
      var ax = p1[0] + v1x / l1 * r, ay = p1[1] + v1y / l1 * r;
      var bx = p1[0] + v2x / l2 * r, by = p1[1] + v2y / l2 * r;
      d += (i === 0 ? "M" : " L") + f(ax) + " " + f(ay) + " Q" + f(p1[0]) + " " + f(p1[1]) + " " + f(bx) + " " + f(by);
    }
    return d + " Z";
  }

  function f(n) { return (Math.round(n * 100) / 100).toString(); }

  function clampInt(v, lo, hi, dflt) {
    var n = typeof v === "number" ? v : Number(v);
    if (!isFinite(n)) return dflt;
    n = Math.round(n);
    return n < lo || n > hi ? dflt : n;
  }

  function hexToRgb(hex) {
    var h = hex.replace("#", "");
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    var n = parseInt(h, 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }

  function mix(hex, hex2, t) {
    var a = hexToRgb(hex), b = hexToRgb(hex2), out = "#";
    for (var i = 0; i < 3; i++) {
      var v = Math.round(a[i] + (b[i] - a[i]) * t);
      out += (v < 16 ? "0" : "") + v.toString(16);
    }
    return out;
  }

  function chipIcon(opts) {
    opts = opts || {};
    var part = clampInt(opts.part, 1, 6, 0);
    var q = clampInt(opts.q, 1, 7, 1);
    var size = Number(opts.size);
    size = isFinite(size) && opts.size !== null && opts.size !== ""
      ? Math.max(16, Math.min(256, Math.round(size))) : 44;
    var qual = QUALITY[q];
    var base = qual.color;
    var id = ++uid;
    var hex = roundedPoly(hexPoints(), 4.2);
    var innerHex = roundedPoly(hexPoints().map(function (p) {
      return [32 + (p[0] - 32) * 0.62, 32 + (p[1] - 32) * 0.62];
    }), 2.5);
    var light = mix(base, "#ffffff", 0.52);
    var deep = mix(base, "#050b16", 0.72);
    var mid = mix(base, "#050b16", 0.34);

    var rim = q === 7
      ? '<linearGradient id="gca-r-' + id + '" x1="0" y1="0" x2="1" y2="1">' +
        '<stop offset="0" stop-color="#ffd166"/><stop offset="0.22" stop-color="#ff7ad9"/>' +
        '<stop offset="0.44" stop-color="#7c5cff"/><stop offset="0.64" stop-color="#33d6ff"/>' +
        '<stop offset="0.82" stop-color="#4fe07a"/><stop offset="1" stop-color="#ffd166"/></linearGradient>'
      : '<linearGradient id="gca-r-' + id + '" x1="0" y1="0" x2="1" y2="1">' +
        '<stop offset="0" stop-color="' + light + '"/><stop offset="0.5" stop-color="' + base + '"/>' +
        '<stop offset="1" stop-color="' + light + '"/></linearGradient>';

    var glyph = GLYPHS[part] || GLYPH_DEFAULT;
    var badge = size >= 32
      ? '<circle cx="51" cy="51" r="9" fill="#081221" fill-opacity="0.92" stroke="' + base + '" stroke-width="2"/>' +
        '<text x="51" y="51" dy="0.36em" text-anchor="middle" font-family="Segoe UI,Arial,sans-serif" ' +
        'font-size="11.5" font-weight="700" fill="#ffffff">' + q + "</text>"
      : "";

    return '<svg xmlns="http://www.w3.org/2000/svg" class="chip-art-svg" aria-hidden="true" focusable="false"' +
      (opts.id ? ' data-chip="' + String(opts.id).replace(/[^0-9]/g, "") + '"' : "") +
      ' width="' + size + '" height="' + size + '" viewBox="0 0 64 64">' +
      "<defs>" +
      '<radialGradient id="gca-h-' + id + '" cx="0.5" cy="0.5" r="0.5">' +
      '<stop offset="0" stop-color="' + base + '" stop-opacity="0.55"/>' +
      '<stop offset="0.62" stop-color="' + base + '" stop-opacity="0.22"/>' +
      '<stop offset="1" stop-color="' + base + '" stop-opacity="0"/></radialGradient>' +
      '<radialGradient id="gca-f-' + id + '" cx="0.44" cy="0.4" r="0.72">' +
      '<stop offset="0" stop-color="' + deep + '"/><stop offset="0.58" stop-color="' + mid + '"/>' +
      '<stop offset="1" stop-color="' + base + '"/></radialGradient>' +
      rim +
      "</defs>" +
      '<circle cx="32" cy="32" r="31" fill="url(#gca-h-' + id + ')"/>' +
      '<path d="' + hex + '" fill="url(#gca-f-' + id + ')" stroke="url(#gca-r-' + id + ')" stroke-width="2.6"/>' +
      // top-left gloss facet and inner gem line
      '<path d="M30.5 10.6 L14.4 20.2 L17.6 26.2 L29.4 16.3 Z" fill="#ffffff" opacity="0.2"/>' +
      '<path d="' + innerHex + '" fill="none" stroke="#ffffff" stroke-opacity="0.14" stroke-width="1"/>' +
      '<g fill="none" stroke="#ffffff" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round">' +
      glyph + "</g>" +
      badge +
      "</svg>";
  }

  function qualityName(q) {
    q = clampInt(q, 1, 7, 1);
    return QUALITY[q].name;
  }

  function qualityColor(q) {
    q = clampInt(q, 1, 7, 1);
    return QUALITY[q].color;
  }

  function partName(part) {
    var n = typeof part === "number" ? part : Number(part);
    if (PARTS[n]) return PARTS[n];
    return isFinite(n) && n !== 0 ? "Slot " + n : "Slot";
  }

  GameArt.chipIcon = chipIcon;
  GameArt.qualityName = qualityName;
  GameArt.qualityColor = qualityColor;
  GameArt.partName = partName;
})(typeof window !== "undefined" ? window : globalThis);
