/* =====================================================
   MOTION — site-wide premium micro-interactions.

   1. Staggered reveal of cards as they enter the viewport
   2. Count-up for numeric KPI values
   3. Cursor "spotlight" glow on glass cards
   4. Toast notifications (auto-dismiss, pause on hover)
   5. Loading state on submit buttons (no double submits)

   Everything respects prefers-reduced-motion: the inline
   head script only adds `html.wc-motion` when motion is
   allowed, and all hidden-until-revealed CSS is scoped
   to that class.
===================================================== */

(function () {
  var root = document.documentElement;
  var reduce = !root.classList.contains("wc-motion");
  window.__wcMotion = true;

  // Bootstrap modals must live at <body> level: the page wrapper is a
  // stacking context (view transitions / app shell), which would
  // otherwise trap the modal *under* its own backdrop.
  Array.prototype.forEach.call(document.querySelectorAll(".modal"), function (m) {
    if (m.parentNode !== document.body) document.body.appendChild(m);
  });

  /* ---------- 1. Reveal ---------- */

  var REVEAL =
    ".page-header, .dashboard-stat, .chart-card, .analytics-card, .result-card," +
    " .disease-result-card, .doctor-result-card, .dashboard-card, .doctor-card," +
    " .admin-table, .dashboard-hero .container, .pf-inconclusive, .pf-alert, [data-reveal]";

  var revealEls = Array.prototype.slice.call(document.querySelectorAll(REVEAL)).filter(
    function (el) {
      // landing page sections are orchestrated by GSAP in app.js
      return !el.closest(".hero-section, .features-section, .workflow-section, .modules-section, .modal");
    }
  );

  function show(el) {
    el.classList.add("is-in");
    countUpWithin(el);
  }

  if (reduce || !("IntersectionObserver" in window)) {
    revealEls.forEach(function (el) {
      el.classList.add("is-in");
    });
  } else {
    revealEls.forEach(function (el) {
      el.classList.add("wc-reveal");
    });

    var io = new IntersectionObserver(
      function (entries) {
        var batch = entries
          .filter(function (e) {
            return e.isIntersecting;
          })
          .map(function (e) {
            return e.target;
          })
          .sort(function (a, b) {
            var ra = a.getBoundingClientRect();
            var rb = b.getBoundingClientRect();
            return ra.top - rb.top || ra.left - rb.left;
          });

        batch.forEach(function (el, i) {
          el.style.setProperty("--wc-delay", Math.min(i * 70, 420) + "ms");
          show(el);
          io.unobserve(el);
        });
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.08 }
    );

    revealEls.forEach(function (el) {
      io.observe(el);
    });
  }

  /* ---------- 2. Count-up ---------- */

  var NUM_RE = /^(\D*?)(\d{1,3}(?:,\d{3})*|\d+)(\.\d+)?(\D*)$/;

  function countUpWithin(scope) {
    if (reduce) return;
    var targets = scope.matches && scope.matches(".dashboard-stat, .analytics-card")
      ? scope.querySelectorAll("h2")
      : [];

    Array.prototype.forEach.call(targets, function (el) {
      if (el.dataset.counted) return;
      var text = el.textContent.trim();
      var m = text.match(NUM_RE);
      if (!m || text.indexOf("/") !== -1) return;

      el.dataset.counted = "1";
      var prefix = m[1];
      var whole = m[2].replace(/,/g, "");
      var decimals = m[3] ? m[3].length - 1 : 0;
      var suffix = m[4];
      var end = parseFloat(whole + (m[3] || ""));
      if (!isFinite(end) || end === 0) return;

      var duration = 1100;
      var startTime = null;
      el.style.fontVariantNumeric = "tabular-nums";

      function frame(t) {
        if (startTime === null) startTime = t;
        var p = Math.min(1, (t - startTime) / duration);
        var eased = 1 - Math.pow(1 - p, 4);
        el.textContent = prefix + (end * eased).toFixed(decimals) + suffix;
        if (p < 1) requestAnimationFrame(frame);
        else el.textContent = text;
      }
      requestAnimationFrame(frame);
    });
  }

  /* ---------- 3. Spotlight ---------- */

  var SPOT =
    ".dashboard-stat, .chart-card, .analytics-card, .result-card, .doctor-card," +
    " .dashboard-card, .module-card, .auth-card, .wc-error__card";

  if (!reduce && window.matchMedia("(pointer: fine)").matches) {
    var spotEl = null;
    var spotX = 0;
    var spotY = 0;
    var spotQueued = false;

    function paintSpot() {
      spotQueued = false;
      if (!spotEl) return;
      var r = spotEl.getBoundingClientRect();
      spotEl.style.setProperty("--mx", spotX - r.left + "px");
      spotEl.style.setProperty("--my", spotY - r.top + "px");
    }

    document.addEventListener(
      "pointermove",
      function (e) {
        var card = e.target.closest ? e.target.closest(SPOT) : null;
        if (card !== spotEl) {
          if (spotEl) spotEl.classList.remove("wc-spot-on");
          spotEl = card;
          if (card) card.classList.add("wc-spot", "wc-spot-on");
        }
        if (!card) return;
        spotX = e.clientX;
        spotY = e.clientY;
        if (!spotQueued) {
          spotQueued = true;
          requestAnimationFrame(paintSpot);
        }
      },
      { passive: true }
    );
  }

  /* ---------- 4. Toasts ---------- */

  function dismiss(toast) {
    if (!toast || toast.classList.contains("is-leaving")) return;
    toast.classList.add("is-leaving");
    var done = function () {
      toast.remove();
    };
    if (reduce) done();
    else {
      toast.addEventListener("animationend", done, { once: true });
      setTimeout(done, 600);
    }
  }

  Array.prototype.forEach.call(document.querySelectorAll(".wc-toast"), function (toast, i) {
    toast.style.setProperty("--wc-delay", i * 90 + "ms");
    var timeout = parseInt(toast.getAttribute("data-timeout"), 10) || 5000;
    toast.style.setProperty("--wc-timeout", timeout + "ms");

    var close = toast.querySelector(".btn-close");
    if (close) close.addEventListener("click", function () { dismiss(toast); });

    var timer = toast.querySelector(".wc-toast__timer");
    if (timer && !reduce) {
      timer.addEventListener("animationend", function () { dismiss(toast); });
    } else {
      setTimeout(function () { dismiss(toast); }, timeout);
    }
  });

  /* ---------- 5. Navigation progress bar ---------- */

  var bar = document.createElement("div");
  bar.className = "wc-progress";
  bar.setAttribute("aria-hidden", "true");
  document.body.appendChild(bar);

  var navTimer = null;

  function startProgress() {
    clearTimeout(navTimer);
    // short delay: instant (cached) navigations never flash the bar
    navTimer = setTimeout(function () {
      root.classList.add("wc-navigating");
      navTimer = setTimeout(stopProgress, 12000);
    }, 120);
  }

  function stopProgress() {
    clearTimeout(navTimer);
    root.classList.remove("wc-navigating");
  }

  document.addEventListener("click", function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target.closest ? e.target.closest("a[href]") : null;
    if (!a || a.target === "_blank" || a.hasAttribute("download") || a.hasAttribute("data-bs-toggle")) return;
    var href = a.getAttribute("href");
    if (!href || href.charAt(0) === "#" || /^(mailto|tel|javascript):/i.test(href)) return;
    var url = new URL(a.href, location.href);
    if (url.origin !== location.origin || url.pathname.indexOf("/export/") === 0) return;
    if (url.pathname === location.pathname && url.search === location.search && url.hash) return;
    startProgress();
  });

  window.addEventListener("pageshow", stopProgress);

  /* ---------- 6. Confirm dialog for destructive forms ---------- */
  // <form data-confirm="Question?" data-confirm-title="Title" data-confirm-action="Delete">

  var dialog = null;

  function buildDialog() {
    dialog = document.createElement("dialog");
    dialog.className = "wc-dialog";
    dialog.setAttribute("aria-labelledby", "wcDialogTitle");
    dialog.innerHTML =
      '<form method="dialog">' +
      '<div class="wc-dialog__body">' +
      '<div class="wc-dialog__icon"><i class="bi bi-exclamation-triangle"></i></div>' +
      '<div><h3 id="wcDialogTitle"></h3><p></p></div>' +
      "</div>" +
      '<div class="wc-dialog__actions">' +
      '<button value="cancel" class="wc-btn-ghost">Keep it</button>' +
      '<button value="ok" class="wc-dialog__confirm"></button>' +
      "</div></form>";
    document.body.appendChild(dialog);
    // click on the backdrop closes it
    dialog.addEventListener("click", function (e) {
      if (e.target === dialog) dialog.close("cancel");
    });
  }

  document.addEventListener(
    "submit",
    function (e) {
      var form = e.target;
      if (!form.hasAttribute("data-confirm") || form.dataset.confirmed === "1") return;
      if (typeof HTMLDialogElement === "undefined") {
        if (!window.confirm(form.getAttribute("data-confirm"))) e.preventDefault();
        return;
      }
      e.preventDefault();
      e.stopImmediatePropagation();
      if (!dialog) buildDialog();
      dialog.querySelector("h3").textContent = form.getAttribute("data-confirm-title") || "Are you sure?";
      dialog.querySelector("p").textContent = form.getAttribute("data-confirm");
      dialog.querySelector(".wc-dialog__confirm").textContent =
        form.getAttribute("data-confirm-action") || "Confirm";
      dialog.onclose = function () {
        if (dialog.returnValue !== "ok") return;
        form.dataset.confirmed = "1";
        var row = form.closest("tr");
        if (row) row.classList.add("is-removing");
        if (form.requestSubmit) form.requestSubmit();
        else form.submit();
      };
      dialog.returnValue = "";
      dialog.showModal();
      dialog.querySelector(".wc-btn-ghost").focus();
    },
    true
  );

  /* ---------- 7. Submit loading state ---------- */

  document.addEventListener("submit", function (e) {
    var form = e.target;
    if (e.defaultPrevented || form.hasAttribute("data-no-loading")) return;
    if ((form.getAttribute("method") || "").toLowerCase() === "dialog") return;
    var btn = form.querySelector(".wc-submit, button[type=submit], input[type=submit]");
    if (!btn || btn.classList.contains("is-loading")) return;
    startProgress();

    // Let the browser finish validation/submission, then lock the button
    setTimeout(function () {
      btn.classList.add("is-loading");
      btn.setAttribute("aria-busy", "true");
      var text = btn.getAttribute("data-loading-text") || "Please wait…";
      if (btn.tagName === "INPUT") {
        btn.value = text;
      } else {
        btn.dataset.wcLabel = btn.innerHTML;
        btn.innerHTML = '<span class="wc-spinner" aria-hidden="true"></span><span>' + text + "</span>";
      }
      btn.disabled = true;
    }, 0);
  });

  // Back/forward cache: restore buttons if the user navigates back
  window.addEventListener("pageshow", function (e) {
    if (!e.persisted) return;
    Array.prototype.forEach.call(document.querySelectorAll(".is-loading"), function (btn) {
      btn.classList.remove("is-loading");
      btn.removeAttribute("aria-busy");
      btn.disabled = false;
      if (btn.dataset.wcLabel) btn.innerHTML = btn.dataset.wcLabel;
    });
  });
})();
