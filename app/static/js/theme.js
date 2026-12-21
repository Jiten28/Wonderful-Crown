/* =====================================================
   THEME TOGGLE — light/dark with a circular "ink" reveal
   that grows out of the toggle button (View Transitions
   API). Falls back to an instant swap where unsupported
   or when reduced motion is requested.

   Other scripts (charts, particles) listen for the
   `wc:themechange` event instead of the button click.
===================================================== */

(function () {
  var toggle = document.getElementById("themeToggle");
  if (!toggle) return;

  var root = document.documentElement;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");

  function apply(next) {
    root.setAttribute("data-theme", next);
    try {
      localStorage.setItem("wc-theme", next);
    } catch (e) {}
    toggle.setAttribute("aria-pressed", next === "dark" ? "true" : "false");
    document.dispatchEvent(new CustomEvent("wc:themechange", { detail: { theme: next } }));
  }

  toggle.setAttribute("aria-pressed", root.getAttribute("data-theme") === "dark" ? "true" : "false");

  toggle.addEventListener("click", function (event) {
    var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";

    if (!document.startViewTransition || reduce.matches) {
      apply(next);
      return;
    }

    var rect = toggle.getBoundingClientRect();
    var x = event.clientX || rect.left + rect.width / 2;
    var y = event.clientY || rect.top + rect.height / 2;
    var radius = Math.hypot(
      Math.max(x, window.innerWidth - x),
      Math.max(y, window.innerHeight - y)
    );

    // Flatten the page into one snapshot so the reveal covers everything.
    root.classList.add("wc-theme-switching");

    var transition = document.startViewTransition(function () {
      apply(next);
    });

    transition.ready
      .then(function () {
        root.animate(
          {
            clipPath: [
              "circle(0px at " + x + "px " + y + "px)",
              "circle(" + radius + "px at " + x + "px " + y + "px)",
            ],
          },
          {
            duration: 650,
            easing: "cubic-bezier(.16,1,.3,1)",
            pseudoElement: "::view-transition-new(root)",
          }
        );
      })
      .catch(function () {});

    transition.finished.finally(function () {
      root.classList.remove("wc-theme-switching");
    });
  });
})();
