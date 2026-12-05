(function () {
  try {
    var doc = window.parent && window.parent.document;
    if (!doc) return;

    var reduced = window.parent.matchMedia &&
      window.parent.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) return;

    function easeOutCubic(t) {
      return 1 - Math.pow(1 - t, 3);
    }

    // 1. Count-up KPI numbers
    var kpis = doc.querySelectorAll(".kpi-value");
    kpis.forEach(function (el) {
      try {
        if (el.dataset.dtCounted === "1") return;
        var raw = (el.textContent || "").trim();
        var match = raw.match(/^([^0-9+\-]*?)([+\-]?\d[\d,]*\.?\d*)(.*)$/);
        if (!match) return;
        var prefix = match[1];
        var numStr = match[2].replace(/,/g, "");
        var suffix = match[3];
        var target = parseFloat(numStr);
        if (isNaN(target)) return;
        var decimals = (numStr.split(".")[1] || "").length;
        el.dataset.dtCounted = "1";

        var start = null;
        var dur = 420;
        function step(ts) {
          if (!start) start = ts;
          var p = Math.min((ts - start) / dur, 1);
          var val = target * easeOutCubic(p);
          var formatted = val.toLocaleString(undefined, {
            minimumFractionDigits: decimals,
            maximumFractionDigits: decimals,
          });
          if (numStr.startsWith("+") && val > 0) formatted = "+" + formatted;
          el.textContent = prefix + formatted + suffix;
          if (p < 1) {
            window.parent.requestAnimationFrame(step);
          } else {
            el.textContent = raw;
          }
        }
        window.parent.requestAnimationFrame(step);
      } catch (e) {}
    });

    // 4. Scroll-triggered card entrance (IntersectionObserver)
    if ("IntersectionObserver" in window.parent) {
      var io = new window.parent.IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) {
              entry.target.classList.add("dt-in-view");
              io.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.08 }
      );
      doc.querySelectorAll('[class*="st-key-card_"]').forEach(function (card) {
        io.observe(card);
      });
    }

    // 5. Subtle parallax on launch background
    var launchBg = doc.querySelector(".launch-bg");
    if (launchBg && !launchBg.dataset.dtParallax) {
      launchBg.dataset.dtParallax = "1";
      doc.addEventListener("mousemove", function (ev) {
        try {
          var dx = (ev.clientX / window.parent.innerWidth - 0.5) * 10;
          var dy = (ev.clientY / window.parent.innerHeight - 0.5) * 10;
          launchBg.style.transform = "translate3d(" + (-dx).toFixed(1) + "px," + (-dy).toFixed(1) + "px,0) scale(1.02)";
        } catch (e) {}
      });
    }

    // 6. Keyboard shortcuts: 1-5 for tabs, / to focus search
    if (!doc.documentElement.dataset.dtKeys) {
      doc.documentElement.dataset.dtKeys = "1";
      doc.addEventListener("keydown", function (ev) {
        try {
          var tag = (ev.target && ev.target.tagName) || "";
          if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
          if (ev.key >= "1" && ev.key <= "5") {
            var tabs = doc.querySelectorAll('.stTabs [data-baseweb="tab"]');
            var idx = parseInt(ev.key, 10) - 1;
            if (tabs[idx]) {
              tabs[idx].click();
            }
          } else if (ev.key === "/") {
            var inp = doc.querySelector('[class*="st-key-topbar"] input');
            if (inp) {
              ev.preventDefault();
              inp.focus();
            }
          }
        } catch (e) {}
      });
    }
  } catch (e) {}
})();
