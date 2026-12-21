/* =====================================================
   HOVER PARALLAX — small, heavily damped drift on
   .parallax-el as the cursor moves.

   Perf: element centres are cached (re-measured only on
   resize/scroll), the rAF loop sleeps once everything has
   settled, and the offset is written to the independent
   `translate` property so it composes with GSAP/CSS
   `transform` animations instead of overwriting them.
===================================================== */

(function () {
  var els = document.querySelectorAll(".parallax-el");
  if (!els.length) return;

  if (
    window.matchMedia("(prefers-reduced-motion: reduce)").matches ||
    window.matchMedia("(pointer: coarse)").matches
  ) {
    return;
  }

  var MAX_OFFSET = 8; // px
  var EASE = 0.08;

  var items = Array.prototype.map.call(els, function (el) {
    return { el: el, cx: 0, cy: 0, x: 0, y: 0, tx: 0, ty: 0 };
  });

  var pointerX = window.innerWidth / 2;
  var pointerY = window.innerHeight / 2;
  var running = false;
  var dirty = true;

  function measure() {
    items.forEach(function (it) {
      var r = it.el.getBoundingClientRect();
      // subtract our own current offset so it doesn't feed back
      it.cx = r.left + r.width / 2 - it.x;
      it.cy = r.top + r.height / 2 - it.y;
    });
    dirty = false;
  }

  function tick() {
    if (dirty) measure();

    var hw = window.innerWidth / 2;
    var hh = window.innerHeight / 2;
    var moving = false;

    items.forEach(function (it) {
      var dx = Math.max(-1, Math.min(1, (pointerX - it.cx) / hw));
      var dy = Math.max(-1, Math.min(1, (pointerY - it.cy) / hh));
      it.tx = dx * MAX_OFFSET;
      it.ty = dy * MAX_OFFSET;
      it.x += (it.tx - it.x) * EASE;
      it.y += (it.ty - it.y) * EASE;
      if (Math.abs(it.tx - it.x) > 0.05 || Math.abs(it.ty - it.y) > 0.05) moving = true;
      it.el.style.translate = it.x.toFixed(2) + "px " + it.y.toFixed(2) + "px";
    });

    if (moving) {
      requestAnimationFrame(tick);
    } else {
      running = false;
    }
  }

  function wake() {
    if (!running) {
      running = true;
      requestAnimationFrame(tick);
    }
  }

  window.addEventListener(
    "pointermove",
    function (e) {
      pointerX = e.clientX;
      pointerY = e.clientY;
      wake();
    },
    { passive: true }
  );

  function invalidate() {
    dirty = true;
  }
  window.addEventListener("resize", invalidate, { passive: true });
  window.addEventListener("scroll", invalidate, { passive: true });
})();
