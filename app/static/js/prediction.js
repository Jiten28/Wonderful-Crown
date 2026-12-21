/* =====================================================
   PREDICTION PAGE — symptom picker, live suggestions,
   browse-all panel, progress meter and result reveal.
===================================================== */

(function () {
  var form = document.getElementById("predictForm");
  if (!form || !window.jQuery) return;

  var $select = jQuery("#symptomSelect");
  var MIN = parseInt(form.getAttribute("data-min"), 10) || 3;
  var SUGGEST_URL = form.getAttribute("data-suggest-url");
  var motion = document.documentElement.classList.contains("wc-motion");

  var chipsBox = document.getElementById("suggestChips");
  var suggestTitle = document.getElementById("suggestTitle");
  var urgentBox = document.getElementById("liveUrgency");
  var meterFill = document.getElementById("pfMeterFill");
  var meterText = document.getElementById("pfMeterText");
  var browsePanel = document.getElementById("browsePanel");
  var browseToggle = document.getElementById("browseToggle");
  var browseFilter = document.getElementById("browseFilter");
  var browseGrid = document.getElementById("browseGrid");
  var clearBtn = document.getElementById("clearSymptoms");

  $select.select2({
    placeholder: "Search symptoms — e.g. headache, cough, fever",
    allowClear: false,
    width: "100%",
    closeOnSelect: false,
  });

  function selected() {
    return $select.val() || [];
  }

  function add(value) {
    var v = selected();
    if (v.indexOf(value) === -1) {
      v.push(value);
      $select.val(v).trigger("change");
    }
  }

  function remove(value) {
    $select.val(selected().filter(function (x) { return x !== value; })).trigger("change");
  }

  /* ---------- progress meter ---------- */

  function updateMeter(count) {
    var pct = Math.min(100, (count / MIN) * 100);
    meterFill.style.width = pct + "%";
    meterFill.classList.toggle("is-ready", count >= MIN);
    if (count === 0) meterText.textContent = "Add at least " + MIN + " symptoms";
    else if (count < MIN) meterText.textContent = "Add " + (MIN - count) + " more for a reliable result";
    else meterText.textContent = count + " symptoms · ready to predict";
  }

  /* ---------- browse panel ---------- */

  function syncBrowse(values) {
    var set = {};
    values.forEach(function (v) { set[v] = true; });
    Array.prototype.forEach.call(browseGrid.children, function (chip) {
      chip.setAttribute("aria-pressed", set[chip.getAttribute("data-value")] ? "true" : "false");
    });
  }

  browseToggle.addEventListener("click", function () {
    var open = !browsePanel.classList.contains("is-open");
    browsePanel.classList.toggle("is-open", open);
    browsePanel.setAttribute("aria-hidden", open ? "false" : "true");
    browseToggle.setAttribute("aria-expanded", open ? "true" : "false");
    if (open) setTimeout(function () { browseFilter.focus({ preventScroll: true }); }, 250);
  });

  browseGrid.addEventListener("click", function (e) {
    var chip = e.target.closest(".pf-chip");
    if (!chip) return;
    var v = chip.getAttribute("data-value");
    if (chip.getAttribute("aria-pressed") === "true") remove(v);
    else add(v);
  });

  browseFilter.addEventListener("input", function () {
    var q = browseFilter.value.trim().toLowerCase();
    Array.prototype.forEach.call(browseGrid.children, function (chip) {
      chip.hidden = q !== "" && chip.textContent.toLowerCase().indexOf(q) === -1;
    });
  });

  clearBtn.addEventListener("click", function () {
    $select.val([]).trigger("change");
  });

  /* ---------- suggestions ---------- */

  function renderChips(items) {
    chipsBox.innerHTML = "";
    items.forEach(function (item, i) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "pf-chip" + (motion ? " pf-chip--enter" : "");
      b.setAttribute("data-value", item.value);
      b.style.setProperty("--i", i);
      b.innerHTML = '<i class="bi bi-plus"></i>';
      b.appendChild(document.createTextNode(item.label));
      chipsBox.appendChild(b);
    });
    if (!items.length) {
      chipsBox.innerHTML = '<span class="pf-suggest__empty">No further suggestions — you can predict now.</span>';
    }
  }

  function renderUrgency(u) {
    if (!u) {
      urgentBox.hidden = true;
      return;
    }
    urgentBox.hidden = false;
    urgentBox.className = "pf-urgent pf-urgent--" + u.level;
    urgentBox.innerHTML =
      '<i class="bi ' + (u.level === "emergency" ? "bi-exclamation-octagon-fill" : "bi-exclamation-triangle-fill") + '"></i>';
    urgentBox.appendChild(document.createTextNode(" " + u.message));
  }

  chipsBox.addEventListener("click", function (e) {
    var chip = e.target.closest(".pf-chip");
    if (!chip) return;
    chip.classList.add("is-picked");
    add(chip.getAttribute("data-value"));
  });

  var timer = null;
  var controller = null;

  function refreshSuggestions(values) {
    clearTimeout(timer);
    timer = setTimeout(function () {
      if (controller) controller.abort();
      controller = "AbortController" in window ? new AbortController() : null;
      var qs = values.map(function (v) { return "s=" + encodeURIComponent(v); }).join("&");
      chipsBox.classList.add("is-loading");
      fetch(SUGGEST_URL + (qs ? "?" + qs : ""), {
        headers: { Accept: "application/json" },
        credentials: "same-origin",
        signal: controller ? controller.signal : undefined,
      })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (data) {
          chipsBox.classList.remove("is-loading");
          if (!data) return;
          suggestTitle.textContent = values.length ? "You may also have" : "Common symptoms";
          renderChips(data.suggestions || []);
          renderUrgency(data.urgency);
        })
        .catch(function () { chipsBox.classList.remove("is-loading"); });
    }, 160);
  }

  $select.on("change", function () {
    var v = selected();
    updateMeter(v.length);
    syncBrowse(v);
    refreshSuggestions(v);
  });

  updateMeter(selected().length);

  /* ---------- result: scroll into view + ring sweep ---------- */

  var result = document.getElementById("predictionResult");
  if (result) {
    window.addEventListener("load", function () {
      result.scrollIntoView({ behavior: motion ? "smooth" : "auto", block: "start" });
      result.focus({ preventScroll: true });
    });
  }

  var ring = document.getElementById("confidenceRing");
  if (ring && motion) {
    var target = ring.getAttribute("data-pct");
    ring.style.setProperty("--pct", 0);
    requestAnimationFrame(function () {
      requestAnimationFrame(function () { ring.style.setProperty("--pct", target); });
    });
  }

  if (motion) {
    Array.prototype.forEach.call(document.querySelectorAll(".pf-match__bar span"), function (bar, i) {
      bar.style.transitionDelay = 300 + i * 120 + "ms";
    });
    requestAnimationFrame(function () {
      document.documentElement.classList.add("pf-bars-in");
    });
  } else {
    document.documentElement.classList.add("pf-bars-in");
  }
})();
