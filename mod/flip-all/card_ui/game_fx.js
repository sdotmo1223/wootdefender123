/* game_fx.js - animated Rogue Defender backdrop for card_ui (part of mod/flip-all/card_ui).
   Loaded by index.html before the page script. Adds one fixed full-screen <canvas id="fx">
   as the first child of <body> (z-index 0; the theme CSS puts header/main at z-index 1).
   Draws a slow starfield, a faint drifting tech grid with a scan band, and soft
   cyan/blue/gold embers. Pointer clicks on buttons, chip options, quality buttons
   and tabs emit a few sparks. The loop pauses while the tab is hidden; with
   prefers-reduced-motion it draws one static frame and emits no sparks.
   API: window.GameFX = { start, stop, burst(x, y) } */
(function () {
  "use strict";
  if (window.GameFX) return;

  var PALETTE = [
    [90, 240, 255],   // cyan_1 #5af0ff
    [120, 200, 255],  // blue_1 #78c8ff
    [40, 140, 220],   // game deep blue
    [255, 216, 90]    // gold #ffd85a
  ];
  var STAR_COUNT = 70;
  var EMBER_COUNT = 36;
  var MAX_SPARKS = 96;
  var GRID_STEP = 64;
  var TWO_PI = Math.PI * 2;

  var canvas = null, ctx = null;
  var W = 0, H = 0, DPR = 1;
  var stars = [], embers = [], sparks = [], sprites = [];
  var raf = 0, running = false, lastT = 0, gridPhase = 0, scanY = 0;
  var reduced = false, initialized = false, resizeTimer = 0, userStopped = false;

  function rand(a, b) { return a + Math.random() * (b - a); }
  function rgba(c, a) { return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")"; }
  function pickColor() { return PALETTE[(Math.random() * PALETTE.length) | 0]; }
  function nowS() { return (window.performance && performance.now ? performance.now() : Date.now()) / 1000; }

  function makeSprite(c) {
    var s = document.createElement("canvas");
    s.width = 64;
    s.height = 64;
    var g = s.getContext && s.getContext("2d");
    if (!g) return null;
    var grad = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    grad.addColorStop(0, rgba(c, 0.95));
    grad.addColorStop(0.35, rgba(c, 0.45));
    grad.addColorStop(1, rgba(c, 0));
    g.fillStyle = grad;
    g.fillRect(0, 0, 64, 64);
    return s;
  }

  function seed() {
    var i;
    stars = [];
    for (i = 0; i < STAR_COUNT; i++) {
      stars.push({
        x: Math.random() * W, y: Math.random() * H, r: rand(0.4, 1.4),
        a: rand(0.2, 0.65), ph: rand(0, TWO_PI), sp: rand(0.4, 1.3)
      });
    }
    embers = [];
    for (i = 0; i < EMBER_COUNT; i++) {
      embers.push({
        x: Math.random() * W, y: Math.random() * H, r: rand(9, 26),
        vy: rand(5, 16), wob: rand(0.3, 1.1), ph: rand(0, TWO_PI),
        c: (Math.random() * PALETTE.length) | 0, a: rand(0.10, 0.30)
      });
    }
    gridPhase = rand(0, GRID_STEP);
    scanY = H * rand(0.15, 0.75);
  }

  function resize() {
    W = Math.max(1, window.innerWidth || 1);
    H = Math.max(1, window.innerHeight || 1);
    DPR = Math.min(Math.max(window.devicePixelRatio || 1, 1), 2);
    canvas.width = Math.round(W * DPR);
    canvas.height = Math.round(H * DPR);
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
    if (!stars.length) {
      seed();
      return;
    }
    var i;
    for (i = 0; i < stars.length; i++) {
      stars[i].x = Math.min(stars[i].x, W);
      stars[i].y = Math.min(stars[i].y, H);
    }
    for (i = 0; i < embers.length; i++) {
      embers[i].x = Math.min(embers[i].x, W);
      embers[i].y = Math.min(embers[i].y, H);
    }
    if (scanY <= 0 || scanY > H + 90) scanY = H * rand(0.15, 0.75);
  }

  function advance(dt, t) {
    var i, e, s;
    gridPhase += dt * 6;
    scanY += dt * 26;
    if (scanY > H + 90) scanY = -90;
    for (i = 0; i < embers.length; i++) {
      e = embers[i];
      e.y -= e.vy * dt;
      e.x += Math.sin(t * e.wob + e.ph) * 14 * dt;
      if (e.y < -30) { e.y = H + 30; e.x = Math.random() * W; }
      if (e.x < -30) e.x = W + 30;
      else if (e.x > W + 30) e.x = -30;
    }
    for (i = sparks.length - 1; i >= 0; i--) {
      s = sparks[i];
      s.life -= dt;
      if (s.life <= 0) { sparks.splice(i, 1); continue; }
      s.x += s.vx * dt;
      s.y += s.vy * dt;
      s.vy += 60 * dt;
    }
  }

  function drawBackdrop() {
    var span = Math.max(W, H);
    var g1 = ctx.createRadialGradient(W * 0.15, H * 0.1, 0, W * 0.15, H * 0.1, span * 0.55);
    g1.addColorStop(0, "rgba(0,70,180,0.12)");
    g1.addColorStop(1, "rgba(0,70,180,0)");
    ctx.fillStyle = g1;
    ctx.fillRect(0, 0, W, H);
    var g2 = ctx.createRadialGradient(W * 0.88, H * 0.85, 0, W * 0.88, H * 0.85, span * 0.5);
    g2.addColorStop(0, "rgba(80,40,170,0.07)");
    g2.addColorStop(1, "rgba(80,40,170,0)");
    ctx.fillStyle = g2;
    ctx.fillRect(0, 0, W, H);
  }

  function drawGrid() {
    var x, y, px, py, sy, g;
    ctx.lineWidth = 1;
    ctx.strokeStyle = "rgba(90,170,255,0.035)";
    ctx.beginPath();
    var offX = gridPhase % GRID_STEP;
    for (x = -offX; x < W; x += GRID_STEP) {
      px = Math.round(x) + 0.5;
      ctx.moveTo(px, 0);
      ctx.lineTo(px, H);
    }
    var offY = (gridPhase * 0.35) % GRID_STEP;
    for (y = -offY; y < H; y += GRID_STEP) {
      py = Math.round(y) + 0.5;
      ctx.moveTo(0, py);
      ctx.lineTo(W, py);
    }
    ctx.stroke();
    // soft scan band moving down the page
    sy = scanY - 80;
    g = ctx.createLinearGradient(0, sy - 80, 0, sy + 80);
    g.addColorStop(0, "rgba(90,240,255,0)");
    g.addColorStop(0.5, "rgba(90,240,255,0.045)");
    g.addColorStop(1, "rgba(90,240,255,0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, sy - 80, W, 160);
  }

  function drawStars(t) {
    var i, s, tw;
    for (i = 0; i < stars.length; i++) {
      s = stars[i];
      tw = 0.65 + 0.35 * Math.sin(t * s.sp + s.ph);
      ctx.fillStyle = "rgba(200,224,255," + (s.a * tw).toFixed(3) + ")";
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.r, 0, TWO_PI);
      ctx.fill();
    }
  }

  function drawEmbers(t) {
    var i, e, a, sp;
    for (i = 0; i < embers.length; i++) {
      e = embers[i];
      a = e.a * (0.72 + 0.28 * Math.sin(t * e.wob + e.ph));
      a = Math.max(0, Math.min(1, a));
      sp = sprites[e.c];
      if (sp) {
        ctx.globalAlpha = a;
        ctx.drawImage(sp, e.x - e.r, e.y - e.r, e.r * 2, e.r * 2);
      } else {
        ctx.fillStyle = rgba(PALETTE[e.c], a.toFixed(3));
        ctx.beginPath();
        ctx.arc(e.x, e.y, e.r * 0.35, 0, TWO_PI);
        ctx.fill();
      }
    }
    ctx.globalAlpha = 1;
  }

  function drawSparks() {
    var i, s, k;
    for (i = 0; i < sparks.length; i++) {
      s = sparks[i];
      k = Math.max(0, s.life / s.max);
      ctx.fillStyle = rgba(s.c, (0.85 * k).toFixed(3));
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.r * (0.5 + 0.5 * k), 0, TWO_PI);
      ctx.fill();
    }
  }

  function draw(t) {
    ctx.clearRect(0, 0, W, H);
    drawBackdrop();
    drawGrid();
    drawStars(t);
    drawEmbers(t);
    drawSparks();
  }

  function drawStatic() {
    advance(0, 1.5);
    draw(1.5);
  }

  function cancel() {
    if (raf) {
      window.cancelAnimationFrame(raf);
      raf = 0;
    }
  }

  function frame(now) {
    raf = 0;
    if (!running || document.hidden) return;
    var t = now / 1000;
    var dt = lastT ? Math.min(t - lastT, 0.05) : 0;
    lastT = t;
    advance(dt, t);
    draw(t);
    raf = window.requestAnimationFrame(frame);
  }

  function schedule() {
    if (raf || !running || reduced || document.hidden) return;
    lastT = 0;
    raf = window.requestAnimationFrame(frame);
  }

  function burst(x, y) {
    if (reduced || !ctx) return;
    var n = 6 + ((Math.random() * 4) | 0);
    var i, ang, sp, life;
    for (i = 0; i < n; i++) {
      if (sparks.length >= MAX_SPARKS) sparks.shift();
      ang = Math.random() * TWO_PI;
      sp = rand(40, 150);
      life = rand(0.35, 0.8);
      sparks.push({
        x: x, y: y, vx: Math.cos(ang) * sp, vy: Math.sin(ang) * sp - 30,
        life: life, max: life, c: pickColor(), r: rand(1.2, 2.6)
      });
    }
  }

  function onPointerDown(ev) {
    var t = ev.target;
    if (!t || !t.closest) return;
    if (t.closest("button, .chip-opt, .qbtn, .tab")) burst(ev.clientX, ev.clientY);
  }

  function onResize() {
    if (resizeTimer) clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () {
      resizeTimer = 0;
      if (!ctx) return;
      resize();
      if (reduced) drawStatic();
    }, 150);
  }

  function onVisibility() {
    if (document.hidden) {
      cancel();
      return;
    }
    if (running && !reduced) {
      lastT = 0;
      schedule();
    }
  }

  function onMotionChange() {
    var mq = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
    reduced = !!(mq && mq.matches);
    cancel();
    if (!ctx) return;
    if (reduced) {
      drawStatic();
    } else if (running && !document.hidden) {
      lastT = 0;
      schedule();
    }
  }

  function init() {
    if (initialized) return;
    if (!document.body) return;
    initialized = true;
    canvas = document.getElementById ? document.getElementById("fx") : null;
    if (!canvas) {
      canvas = document.createElement("canvas");
      canvas.id = "fx";
      canvas.setAttribute("aria-hidden", "true");
      if (document.body.firstChild) document.body.insertBefore(canvas, document.body.firstChild);
      else document.body.appendChild(canvas);
    }
    canvas.style.cssText =
      "position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:0;display:block";
    try {
      ctx = canvas.getContext("2d");
    } catch (e) {
      ctx = null;
    }
    if (!ctx) return;
    var mq = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
    reduced = !!(mq && mq.matches);
    if (mq && mq.addEventListener) mq.addEventListener("change", onMotionChange);
    sprites = [];
    for (var i = 0; i < PALETTE.length; i++) sprites.push(makeSprite(PALETTE[i]));
    resize();
    window.addEventListener("resize", onResize);
    document.addEventListener("visibilitychange", onVisibility);
    document.addEventListener("pointerdown", onPointerDown, { passive: true });
  }

  function autoStart() {
    init();
    if (!ctx || userStopped) return;
    running = true;
    if (reduced) drawStatic();
    else schedule();
  }

  window.GameFX = {
    start: function () {
      userStopped = false;
      init();
      if (!ctx) return;
      running = true;
      if (reduced) drawStatic();
      else schedule();
    },
    stop: function () {
      userStopped = true;
      running = false;
      cancel();
    },
    burst: burst
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", autoStart);
  } else {
    autoStart();
  }
})();
