/* =====================================================
   PARTICLE BACKGROUND — ambient drifting dots with soft
   cursor repulsion (vanilla Canvas2D).

   Performance rework:
   - The canvas is fixed to the viewport instead of being
     stretched over the full page height (a landing page
     could mean a 1920x6000 bitmap cleared every frame).
     Scrolling nudges particles with a gentle parallax so
     the field still feels attached to the page.
   - No layout reads inside the animation loop.
   - Device-pixel-ratio aware (capped at 1.5) for crisp dots.
   - Pauses while the tab is hidden.
   - Rebuilds on `wc:themechange` to pick up new colours.
   - <body data-particle-density="low"> keeps data-heavy
     app pages calmer.
===================================================== */

(function () {
  var canvas = document.getElementById("particleCanvas");
  if (!canvas || !canvas.getContext) return;

  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  var ctx = canvas.getContext("2d", { alpha: true });
  var isMobile = window.matchMedia("(max-width: 768px)").matches;
  var finePointer = window.matchMedia("(pointer: fine)").matches;
  var lowDensity = document.body.getAttribute("data-particle-density") === "low";

  var dpr = Math.min(window.devicePixelRatio || 1, 1.5);
  var width = 0;
  var height = 0;
  var particles = [];
  var colors = [];
  var mouse = { x: -9999, y: -9999, active: false };
  var RADIUS = 130;
  var RADIUS_SQ = RADIUS * RADIUS;
  var PARALLAX = 0.18;
  var lastScroll = window.scrollY;
  var rafId = null;

  function readPaletteColors() {
    var styles = getComputedStyle(document.documentElement);
    return ["--primary", "--secondary", "--primary-light"]
      .map(function (n) {
        return styles.getPropertyValue(n).trim();
      })
      .filter(Boolean);
  }

  function resize() {
    var rect = canvas.getBoundingClientRect();
    width = Math.max(1, Math.round(rect.width));
    height = Math.max(1, Math.round(rect.height));
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    createParticles();
  }

  function createParticles() {
    colors = readPaletteColors();
    if (!colors.length) colors = ["#1B7A8C"];

    var divisor = isMobile ? 16000 : 11000;
    var cap = isMobile ? 50 : 140;
    if (lowDensity) {
      divisor *= 3;
      cap = Math.round(cap * 0.3);
    }

    var count = Math.min(cap, Math.floor((width * height) / divisor));
    var isLight = document.documentElement.getAttribute("data-theme") === "light";
    var alphaScale = (isLight ? 0.55 : 1) * (lowDensity ? 0.5 : 1);

    particles = new Array(count);
    for (var i = 0; i < count; i++) {
      var x = Math.random() * width;
      var y = Math.random() * height;
      particles[i] = {
        x: x,
        y: y,
        bx: x,
        by: y,
        size: Math.random() * 2.5 + 2,
        color: colors[(Math.random() * colors.length) | 0],
        alpha: (Math.random() * 0.35 + 0.45) * alphaScale,
        vx: (Math.random() - 0.5) * 0.25,
        vy: (Math.random() - 0.5) * 0.25,
      };
    }
  }

  // Adaptive quality: if the device can't hold ~50fps, thin the field.
  var frameCount = 0;
  var frameStart = 0;
  var downgrades = 0;

  function watchFrameRate(now) {
    if (!frameStart) frameStart = now;
    frameCount++;
    if (frameCount === 90) {
      var avg = (now - frameStart) / frameCount;
      if (avg > 20 && downgrades < 2 && particles.length > 12) {
        particles = particles.filter(function (_, i) { return i % 2 === 0; });
        downgrades++;
      }
      frameCount = 0;
      frameStart = now;
    }
  }

  function step(now) {
    watchFrameRate(now);
    var scroll = window.scrollY;
    var shift = (scroll - lastScroll) * PARALLAX;
    lastScroll = scroll;

    ctx.clearRect(0, 0, width, height);

    for (var i = 0; i < particles.length; i++) {
      var p = particles[i];

      p.bx += p.vx;
      p.by += p.vy - shift;

      if (p.bx < 0 || p.bx > width) p.vx = -p.vx;
      // wrap vertically so scroll-parallax never empties the screen
      if (p.by < -10) {
        p.by += height + 20;
        p.y += height + 20;
      } else if (p.by > height + 10) {
        p.by -= height + 20;
        p.y -= height + 20;
      } else {
        p.y -= shift;
      }

      var tx = p.bx;
      var ty = p.by;

      if (mouse.active) {
        var dx = p.bx - mouse.x;
        var dy = p.by - mouse.y;
        var d2 = dx * dx + dy * dy;
        if (d2 < RADIUS_SQ && d2 > 0) {
          var dist = Math.sqrt(d2);
          var push = ((RADIUS - dist) / RADIUS) * 55;
          tx += (dx / dist) * push;
          ty += (dy / dist) * push;
        }
      }

      p.x += (tx - p.x) * 0.08;
      p.y += (ty - p.y) * 0.08;

      ctx.globalAlpha = p.alpha;
      ctx.fillStyle = p.color;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.size, 0, 6.2832);
      ctx.fill();
    }

    ctx.globalAlpha = 1;
    rafId = requestAnimationFrame(step);
  }

  function start() {
    if (rafId === null) {
      lastScroll = window.scrollY;
      frameStart = 0;
      frameCount = 0;
      rafId = requestAnimationFrame(step);
    }
  }

  function stop() {
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
  }

  if (finePointer && !isMobile) {
    window.addEventListener(
      "pointermove",
      function (e) {
        var r = canvas.getBoundingClientRect();
        mouse.x = e.clientX - r.left;
        mouse.y = e.clientY - r.top;
        mouse.active = true;
      },
      { passive: true }
    );
    document.addEventListener("pointerleave", function () {
      mouse.active = false;
    });
  }

  var resizeTimer = null;
  window.addEventListener(
    "resize",
    function () {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(resize, 150);
    },
    { passive: true }
  );

  document.addEventListener("visibilitychange", function () {
    if (document.hidden) stop();
    else start();
  });

  document.addEventListener("wc:themechange", createParticles);

  resize();
  start();
})();
