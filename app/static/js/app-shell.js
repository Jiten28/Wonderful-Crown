/* =====================================================
   APP-SHELL — mobile off-canvas drawer (<=992px).
   On desktop the rail is always visible (pure CSS).
===================================================== */

(function () {
  var shell = document.getElementById("appShell");
  if (!shell) return;

  var openBtn = document.getElementById("appHamburger");
  var closeBtn = document.getElementById("appDrawerClose");
  var backdrop = document.getElementById("appDrawerBackdrop");

  function setOpen(open) {
    shell.classList.toggle("drawer-open", open);
    document.body.classList.toggle("wc-scroll-lock", open);
    if (openBtn) openBtn.setAttribute("aria-expanded", open ? "true" : "false");
    if (open && closeBtn) closeBtn.focus({ preventScroll: true });
  }

  if (openBtn) openBtn.addEventListener("click", function () { setOpen(true); });
  if (closeBtn) closeBtn.addEventListener("click", function () { setOpen(false); });
  if (backdrop) backdrop.addEventListener("click", function () { setOpen(false); });

  shell.addEventListener("click", function (e) {
    if (e.target.closest(".app-nav__link, .app-usercard")) setOpen(false);
  });

  /* ---------- Collapsible rail (desktop) ---------- */

  var railBtn = document.getElementById("appRailToggle");
  var root = document.documentElement;

  function syncRailButton() {
    var collapsed = root.classList.contains("wc-rail");
    if (!railBtn) return;
    railBtn.setAttribute("aria-pressed", collapsed ? "true" : "false");
    railBtn.setAttribute("aria-label", collapsed ? "Expand sidebar" : "Collapse sidebar");
    var label = railBtn.querySelector("span");
    if (label) label.textContent = collapsed ? "Expand sidebar" : "Collapse sidebar";
  }

  if (railBtn) {
    syncRailButton();
    railBtn.addEventListener("click", function () {
      var collapsed = !root.classList.contains("wc-rail");
      root.classList.toggle("wc-rail", collapsed);
      try {
        localStorage.setItem("wc-rail", collapsed ? "1" : "0");
      } catch (err) {}
      syncRailButton();
      // let charts / particles re-measure once the width has settled
      setTimeout(function () {
        window.dispatchEvent(new Event("resize"));
      }, 450);
    });
  }

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && shell.classList.contains("drawer-open")) {
      setOpen(false);
      if (openBtn) openBtn.focus();
    }
  });
})();
