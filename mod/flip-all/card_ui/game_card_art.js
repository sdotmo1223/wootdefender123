/* game_card_art.js - game-style card art and weapon medallions for card_ui.
 *
 * Self-contained browser script (no network, no external images, no build step).
 * Adds to window.GameArt:
 *   GameArt.weaponIcon(weaponId, size)      -> inline SVG string (round skill medallion)
 *   GameArt.cardArt(card, weaponId, opts)   -> inline SVG string (mini game card)
 *   GameArt.weaponName(weaponId)            -> display name
 *   GameArt.weaponHue(weaponId)             -> main hex color
 *
 * Weapon ids match kb/upgrades.json "type": 0 General, 1..13 weapon trees (Turret ..
 * Power Singularity), 99 Special. Every call uses fresh gradient ids, so any number of
 * icons can sit in one page without id clashes.
 */
(function () {
  "use strict";
  var G = (window.GameArt = window.GameArt || {});
  var seq = 0;

  function nextUid() {
    seq += 1;
    return "gc" + seq.toString(36);
  }

  function clampNum(v, lo, hi, dflt) {
    var n = Number(v);
    if (!Number.isFinite(n)) return dflt;
    return Math.min(hi, Math.max(lo, n));
  }

  function hexToRgb(hex) {
    var h = String(hex || "").replace("#", "");
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    if (!/^[0-9a-fA-F]{6}$/.test(h)) return [128, 200, 255];
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
  }

  function rgbToHex(rgb) {
    return "#" + rgb.map(function (v) {
      var c = Math.round(Math.min(255, Math.max(0, v)));
      return (c < 16 ? "0" : "") + c.toString(16);
    }).join("");
  }

  function mix(hex, other, t) {
    var a = hexToRgb(hex);
    var b = hexToRgb(other);
    var k = clampNum(t, 0, 1, 0.5);
    return rgbToHex([a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k]);
  }

  /* Weapon hues follow the skill icons in the game (see docs/pool-skill-list.jpg). */
  var WEAPONS = {
    0: { name: "General", hue: "#7fc8ff" },
    1: { name: "Turret", hue: "#ff9a3d" },
    2: { name: "Beam", hue: "#ff4fb0" },
    3: { name: "Flame Missile", hue: "#ff6136" },
    4: { name: "Thunder Core", hue: "#ffb52e" },
    5: { name: "Distortion Field", hue: "#2fd68a" },
    6: { name: "Mortar", hue: "#3fa2ff" },
    7: { name: "Focus Laser", hue: "#b06cff" },
    8: { name: "Firewheel", hue: "#ff7a2f" },
    9: { name: "Phantom Dart", hue: "#8b7bff" },
    10: { name: "Lightning Bomb", hue: "#ffd23e", deep: "#4a1408" },
    11: { name: "Traction Field", hue: "#5fd4ee" },
    12: { name: "Matrix Drone", hue: "#2fd6c8" },
    13: { name: "Power Singularity", hue: "#c05cff" },
    99: { name: "Special", hue: "#ffd166" }
  };

  /* Glyph paint: bright fill over a thin dark outline (paint-order) for contrast on any field. */
  var GF = 'fill="#ffffff" fill-opacity="0.96" stroke="#06101f" stroke-opacity="0.5" ' +
    'stroke-width="2" stroke-linejoin="round" paint-order="stroke fill"';

  /* Stroke pair: dark halo path under a white stroke path. */
  function sp(d, w, extra) {
    var e = extra || "";
    var halo = (Number(w) + 1.8).toFixed(2);
    return '<path d="' + d + '" fill="none" stroke="#06101f" stroke-opacity=".5" stroke-width="' +
      halo + '" stroke-linecap="round" stroke-linejoin="round"' + e + '/>' +
      '<path d="' + d + '" fill="none" stroke="#ffffff" stroke-opacity=".96" stroke-width="' +
      w + '" stroke-linecap="round" stroke-linejoin="round"' + e + '/>';
  }

  function starPath(outer, inner, points) {
    var pts = [];
    for (var i = 0; i < points * 2; i++) {
      var r = i % 2 === 0 ? outer : inner;
      var a = -Math.PI / 2 + (i * Math.PI) / points;
      pts.push((Math.cos(a) * r).toFixed(2) + " " + (Math.sin(a) * r).toFixed(2));
    }
    return "M" + pts.join(" L") + " Z";
  }

  /* Each glyph is drawn around (0,0), inside a radius of about 13. */
  var GLYPHS = {
    0: function () {
      return '<path d="' + starPath(12.5, 5.4, 5) + '" ' + GF + '/>' +
        '<circle cx="0" cy="0" r="1.9" fill="#06101f" fill-opacity=".45"/>';
    },
    1: function () { // Turret: cannon on a mount
      return '<path d="M-11 10.5 L-7.2 3.2 L7.2 3.2 L11 10.5 Z" ' + GF + '/>' +
        '<rect x="-3.2" y="-12.5" width="6.4" height="16" rx="1.8" ' + GF + '/>' +
        '<path d="M-5.4 -13.5 L5.4 -13.5 L3.2 -9.6 L-3.2 -9.6 Z" ' + GF + '/>' +
        '<circle cx="-7.6" cy="7.4" r="1.5" fill="#06101f" fill-opacity=".5"/>' +
        '<circle cx="7.6" cy="7.4" r="1.5" fill="#06101f" fill-opacity=".5"/>';
    },
    2: function () { // Beam: burst of rays from a bright orb
      return '<path d="M-5 3.5 L11.4 -12.8 L13.6 -9.4 L-1.4 4.8 Z" ' + GF + '/>' +
        '<path d="M-1.2 6.8 L12.6 -5.2 L13.6 -2 L1.2 8.8 Z" ' + GF + '/>' +
        '<circle cx="-8.2" cy="8" r="3.3" ' + GF + '/>' +
        '<circle cx="8.6" cy="-8.4" r="1.5" fill="#fff" fill-opacity=".92"/>' +
        '<circle cx="-9.6" cy="-6" r="1.3" fill="#fff" fill-opacity=".8"/>' +
        '<circle cx="5.4" cy="7.6" r="1.3" fill="#fff" fill-opacity=".85"/>';
    },
    3: function () { // Flame Missile: two darts with embers
      return '<path d="M-3.4 0.6 L12.4 -12.4 L6 4.2 L0.6 5.2 Z" ' + GF + '/>' +
        '<path d="M-10.4 -2.4 L1.2 -12 L-2.2 -3.4 L-5.8 0.2 Z" ' + GF + '/>' +
        '<circle cx="-6.4" cy="7.6" r="1.7" fill="#fff" fill-opacity=".9"/>' +
        '<circle cx="-1.2" cy="10.2" r="1.3" fill="#fff" fill-opacity=".78"/>' +
        '<circle cx="-10.8" cy="11" r="1.1" fill="#fff" fill-opacity=".7"/>';
    },
    4: function () { // Thunder Core: lightning bolt
      return '<path d="M3.6 -13.5 L-7.4 1.4 L-1.2 1.4 L-4.2 13.5 L8.2 -2.6 L1.8 -2.6 Z" ' + GF + '/>' +
        '<circle cx="-9.6" cy="-7.6" r="1.4" fill="#fff" fill-opacity=".8"/>' +
        '<circle cx="9.8" cy="6.4" r="1.5" fill="#fff" fill-opacity=".85"/>';
    },
    5: function () { // Distortion Field: swirl
      return sp("M-10.6 3.4 A10.8 10.8 0 1 1 5.4 11.2", 2.8) +
        sp("M-5.2 1.2 A5.6 5.6 0 1 1 2.8 5.8", 2.4) +
        '<circle cx="0.4" cy="0.6" r="2.2" fill="#fff" fill-opacity=".95"/>';
    },
    6: function () { // Mortar: shell with an arc
      return '<path d="M0 -12.4 C4 -8.4 6.2 -4.2 6.2 1.8 L6.2 8 A6.2 6.2 0 0 1 -6.2 8 L-6.2 1.8 C-6.2 -4.2 -4 -8.4 0 -12.4 Z" ' + GF + '/>' +
        '<circle cx="0" cy="6.6" r="2.2" fill="#06101f" fill-opacity=".55"/>' +
        sp("M-13.2 0.2 Q-11.6 -8.6 -3.6 -11.8", 1.8) +
        '<circle cx="10.6" cy="-8.6" r="1.4" fill="#fff" fill-opacity=".8"/>';
    },
    7: function () { // Focus Laser: crosshair ring with a beam
      return sp("M-10.6 0 A10.6 10.6 0 0 1 10.6 0 M-10.6 0 A10.6 10.6 0 0 0 10.6 0", 2.2) +
        sp("M0 -13.6 L0 -10.6 M13.6 0 L10.6 0 M0 13.6 L0 10.6 M-13.6 0 L-10.6 0", 2) +
        '<circle cx="0" cy="0" r="3.8" fill="#fff" fill-opacity=".96" stroke="#06101f" stroke-opacity=".45" stroke-width="1.4"/>' +
        '<path d="M2.4 1.2 L10.8 7.4 L8.8 10.2 L0.8 3.6 Z" ' + GF + '/>';
    },
    8: function () { // Firewheel: spoked wheel
      return sp("M-11 0 A11 11 0 0 1 11 0 M-11 0 A11 11 0 0 0 11 0", 2.6) +
        sp("M0 -11 L0 -3.2 M9.5 -5.5 L2.8 -1.6 M9.5 5.5 L2.8 1.6 M0 11 L0 3.2 M-9.5 5.5 L-2.8 1.6 M-9.5 -5.5 L-2.8 -1.6", 2.2) +
        '<circle cx="0" cy="0" r="3" fill="#fff" fill-opacity=".96" stroke="#06101f" stroke-opacity=".45" stroke-width="1.2"/>';
    },
    9: function () { // Phantom Dart: dart with speed lines
      return '<path d="M12.6 -12.6 L-10.4 -3.2 L-2.2 0.2 L1 8.2 Z" ' + GF + '/>' +
        '<path d="M12.6 -12.6 L-2.2 0.2" fill="none" stroke="#06101f" stroke-opacity=".5" stroke-width="1.4" stroke-linecap="round"/>' +
        sp("M-11.4 7.4 L-6.4 5.6 M-8.4 11.4 L-4.2 9.8", 1.8);
    },
    10: function () { // Lightning Bomb: orb with a bolt and sparks
      return sp("M-10 0 A10 10 0 0 1 10 0 M-10 0 A10 10 0 0 0 10 0", 2.4) +
        '<path d="M2 -7 L-4.2 0.8 L-0.8 0.8 L-2.2 7 L4.6 -1.2 L1 -1.2 Z" ' + GF + '/>' +
        '<circle cx="11.6" cy="-8.6" r="1.5" fill="#fff" fill-opacity=".9"/>' +
        '<circle cx="-11.4" cy="-6.6" r="1.3" fill="#fff" fill-opacity=".8"/>' +
        '<circle cx="9.8" cy="10.2" r="1.3" fill="#fff" fill-opacity=".8"/>';
    },
    11: function () { // Traction Field: magnet pulling
      return sp("M-7 -8.6 L-7 1.6 A7 7 0 0 0 7 1.6 L7 -8.6", 4) +
        '<rect x="-9.6" y="-13" width="5.2" height="4.2" rx="1.2" ' + GF + '/>' +
        '<rect x="4.4" y="-13" width="5.2" height="4.2" rx="1.2" ' + GF + '/>' +
        '<circle cx="11.4" cy="7.6" r="1.5" fill="#fff" fill-opacity=".85"/>' +
        '<circle cx="12.4" cy="2.2" r="1.2" fill="#fff" fill-opacity=".7"/>';
    },
    12: function () { // Matrix Drone: hex frame with a core diamond
      return sp("M0 -12 L10.4 -6 L10.4 6 L0 12 L-10.4 6 L-10.4 -6 Z", 2.4) +
        '<path d="M0 -5.4 L5.4 0 L0 5.4 L-5.4 0 Z" ' + GF + '/>' +
        '<circle cx="-10.4" cy="-6" r="1.9" fill="#fff" fill-opacity=".9"/>' +
        '<circle cx="10.4" cy="-6" r="1.9" fill="#fff" fill-opacity=".9"/>' +
        '<circle cx="-10.4" cy="6" r="1.9" fill="#fff" fill-opacity=".9"/>' +
        '<circle cx="10.4" cy="6" r="1.9" fill="#fff" fill-opacity=".9"/>';
    },
    13: function () { // Power Singularity: ring with a dark core
      return sp("M-10.4 0 A10.4 10.4 0 0 1 10.4 0 M-10.4 0 A10.4 10.4 0 0 0 10.4 0", 2.6) +
        '<circle cx="0" cy="0" r="4.4" fill="#fff" fill-opacity=".96"/>' +
        '<circle cx="0" cy="0" r="2.1" fill="#06101f" fill-opacity=".8"/>' +
        sp("M-13.6 -3.2 A14 14 0 0 1 -6.4 -12.6", 1.4) +
        '<circle cx="12.2" cy="-7.4" r="1.4" fill="#fff" fill-opacity=".85"/>' +
        '<circle cx="-11.4" cy="8.2" r="1.3" fill="#fff" fill-opacity=".8"/>';
    },
    99: function () { // Special: four-point sparkle
      return '<path d="M0 -13.2 C1.6 -4.4 4.4 -1.6 13.2 0 C4.4 1.6 1.6 4.4 0 13.2 C-1.6 4.4 -4.4 1.6 -13.2 0 C-4.4 -1.6 -1.6 -4.4 0 -13.2 Z" ' + GF + '/>' +
        '<circle cx="8.6" cy="-8.4" r="1.6" fill="#fff" fill-opacity=".85"/>' +
        '<circle cx="-8.4" cy="8.6" r="1.4" fill="#fff" fill-opacity=".8"/>';
    }
  };

  function weaponEntry(weaponId) {
    var raw = Number(weaponId);
    if (WEAPONS[raw]) return { id: raw, entry: WEAPONS[raw] };
    return { id: 0, entry: WEAPONS[0] };
  }

  /* Inner markup of a 64x64 medallion (center 32,32). */
  function medallionInner(weaponId, uid) {
    var w = weaponEntry(weaponId);
    var hue = w.entry.hue;
    var light = mix(hue, "#ffffff", 0.52);
    var deep = w.entry.deep || mix(hue, "#050b18", 0.74);
    var ringA = mix(hue, "#bff3ff", 0.7);
    var glyph = (GLYPHS[w.id] || GLYPHS[0])();
    return '<defs>' +
      '<linearGradient id="gcRing-' + uid + '" x1="0" y1="0" x2="1" y2="1">' +
        '<stop offset="0" stop-color="#d6f7ff"/>' +
        '<stop offset=".35" stop-color="' + ringA + '"/>' +
        '<stop offset=".7" stop-color="#2b8fe0"/>' +
        '<stop offset="1" stop-color="#0d3c78"/>' +
      '</linearGradient>' +
      '<radialGradient id="gcField-' + uid + '" cx=".38" cy=".3" r=".82">' +
        '<stop offset="0" stop-color="' + light + '"/>' +
        '<stop offset=".48" stop-color="' + hue + '"/>' +
        '<stop offset="1" stop-color="' + deep + '"/>' +
      '</radialGradient>' +
      '</defs>' +
      '<circle cx="32" cy="32" r="30" fill="url(#gcRing-' + uid + ')"/>' +
      '<circle cx="32" cy="32" r="25.4" fill="url(#gcField-' + uid + ')"/>' +
      '<circle cx="32" cy="32" r="25.4" fill="none" stroke="#04101f" stroke-opacity=".55" stroke-width="1.6"/>' +
      '<circle cx="32" cy="32" r="28.2" fill="none" stroke="#ffffff" stroke-opacity=".28" stroke-width=".9"/>' +
      '<ellipse cx="24" cy="16.5" rx="11" ry="5.2" fill="#ffffff" fill-opacity=".14" transform="rotate(-24 24 16.5)"/>' +
      '<g transform="translate(32 32)">' + glyph + '</g>' +
      '<circle cx="32" cy="32" r="29" fill="none" stroke="' + light + '" stroke-opacity=".55" stroke-width="1.2"/>';
  }

  G.weaponIcon = function (weaponId, size) {
    var id = weaponEntry(weaponId).id;
    var s = Math.round(clampNum(size, 12, 512, 48));
    var uid = nextUid();
    return '<svg class="gc-weapon-art" aria-hidden="true" focusable="false" width="' + s +
      '" height="' + s + '" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">' +
      medallionInner(id, uid) + '</svg>';
  };

  G.cardArt = function (card, weaponId, opts) {
    var o = opts && typeof opts === "object" ? opts : {};
    var c = card && typeof card === "object" ? card : {};
    var w = weaponEntry(weaponId);
    var uid = nextUid();
    var width = Math.round(clampNum(o.size != null ? o.size : o.width, 24, 240, 46));
    var height = Math.round((width * 58) / 46);
    var cnum = Number(c.id);
    var cid = Number.isFinite(cnum) ? Math.max(0, Math.round(cnum)) : 0;
    var wnum = Number(c.weight);
    var weight = Number.isFinite(wnum) ? Math.max(1, Math.round(wnum)) : 1;
    var filled = Math.min(5, weight);
    var edge = mix(w.entry.hue, "#bfeaff", 0.45);
    var pips = "";
    var y = 44.2;
    var gap = 5.2;
    var x0 = 23 - (gap * 4) / 2;
    for (var i = 0; i < 5; i++) {
      var x = x0 + i * gap;
      var on = i < filled;
      pips += '<path d="M' + x.toFixed(2) + ' ' + (y - 2.2).toFixed(2) +
        ' L' + (x + 2.2).toFixed(2) + ' ' + y.toFixed(2) +
        ' L' + x.toFixed(2) + ' ' + (y + 2.2).toFixed(2) +
        ' L' + (x - 2.2).toFixed(2) + ' ' + y.toFixed(2) + ' Z" fill="' +
        (on ? "#ffd166" : "#071a38") + '" fill-opacity="' + (on ? "1" : ".85") +
        '" stroke="' + (on ? "#ffe9a8" : "#5fb6ff") + '" stroke-opacity="' +
        (on ? ".9" : ".5") + '" stroke-width=".6"/>';
    }
    var idTxt = cid > 0
      ? '<text x="23" y="54.2" text-anchor="middle" font-family="ui-monospace,Consolas,monospace" ' +
        'font-size="6.8" font-weight="700" fill="#a8e0ff" letter-spacing=".2">#' + cid + '</text>'
      : "";
    return '<svg class="gc-card-art" aria-hidden="true" focusable="false" width="' + width +
      '" height="' + height + '" viewBox="0 0 46 58" xmlns="http://www.w3.org/2000/svg">' +
      '<defs>' +
        '<linearGradient id="gcCard-' + uid + '" x1="0" y1="0" x2="0" y2="1">' +
          '<stop offset="0" stop-color="#1b4a96"/>' +
          '<stop offset=".5" stop-color="#0d2454"/>' +
          '<stop offset="1" stop-color="#07142e"/>' +
        '</linearGradient>' +
        '<linearGradient id="gcEdge-' + uid + '" x1="0" y1="0" x2="1" y2="1">' +
          '<stop offset="0" stop-color="#9feeff"/>' +
          '<stop offset=".5" stop-color="#2aa8ff"/>' +
          '<stop offset="1" stop-color="#1658c8"/>' +
        '</linearGradient>' +
      '</defs>' +
      '<rect x="1" y="1" width="44" height="56" rx="7" fill="url(#gcCard-' + uid +
        ')" stroke="url(#gcEdge-' + uid + ')" stroke-width="1.6"/>' +
      '<path d="M5.6 6.6 Q5.6 5.2 7 5.2 H39 Q40.4 5.2 40.4 6.6 V13.2 Q23 17.4 5.6 13.2 Z" fill="#9fdcff" fill-opacity=".1"/>' +
      '<rect x="3.4" y="3.4" width="39.2" height="51.2" rx="5.2" fill="none" stroke="' +
        edge + '" stroke-opacity=".35" stroke-width=".8"/>' +
      '<path d="M4.4 9.6 V6 Q4.4 4.4 6 4.4 H9.6 M41.6 9.6 V6 Q41.6 4.4 40 4.4 H36.4" fill="none" ' +
        'stroke="#d4f6ff" stroke-opacity=".6" stroke-width=".9" stroke-linecap="round"/>' +
      '<g transform="translate(7 5.6) scale(0.5)">' + medallionInner(w.id, uid) + '</g>' +
      pips + idTxt + '</svg>';
  };

  G.weaponName = function (weaponId) {
    return weaponEntry(weaponId).entry.name;
  };

  G.weaponHue = function (weaponId) {
    return weaponEntry(weaponId).entry.hue;
  };
})();
