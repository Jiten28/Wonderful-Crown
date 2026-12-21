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

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && shell.classList.contains("drawer-open")) {
      setOpen(false);
      if (openBtn) openBtn.focus();
    }
  });
})();
