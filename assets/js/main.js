document.addEventListener("DOMContentLoaded", () => {
  // Mobile navigation toggle (with aria-controls, Esc, and outside-click close)
  const toggleBtn = document.querySelector(".nav-toggle");
  const navWrapper = document.querySelector(".nav-wrapper");

  if (toggleBtn && navWrapper) {
    const setMenuOpen = (open) => {
      navWrapper.classList.toggle("open", open);
      toggleBtn.setAttribute("aria-expanded", String(open));
      toggleBtn.textContent = open ? "Close" : "Menu";
    };

    toggleBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      setMenuOpen(!navWrapper.classList.contains("open"));
    });

    navWrapper.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => setMenuOpen(false));
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && navWrapper.classList.contains("open")) {
        setMenuOpen(false);
        toggleBtn.focus();
      }
    });

    document.addEventListener("click", (e) => {
      if (
        navWrapper.classList.contains("open") &&
        !navWrapper.contains(e.target) &&
        !toggleBtn.contains(e.target)
      ) {
        setMenuOpen(false);
      }
    });
  }

  // Obfuscated email assembly
  document.querySelectorAll(".obf-email").forEach((el) => {
    const user = el.getAttribute("data-u");
    const domain = el.getAttribute("data-d");
    if (!user || !domain) return;
    const addr = `${user}@${domain}`;
    const link = document.createElement("a");
    link.href = `mailto:${addr}`;
    link.textContent = el.getAttribute("data-label") || addr;
    el.replaceWith(link);
  });

  // Copy-link affordance on case study anchor links
  document.querySelectorAll(".anchor-link").forEach((anchor) => {
    anchor.addEventListener("click", () => {
      if (navigator.clipboard && anchor.href) {
        navigator.clipboard.writeText(anchor.href).catch(() => {});
      }
    });
  });
});

/* === Theme Toggle (Auto -> Light -> Dark) === */
(function () {
  var STORAGE_KEY = "theme";
  var ORDER = ["auto", "light", "dark"];
  var ICONS = {
    auto: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 0 0 18z" fill="currentColor"/></svg>',
    light: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>',
    dark: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>'
  };
  var LABELS = {
    auto: { aria: "Theme: auto", short: "Auto" },
    light: { aria: "Theme: light", short: "Light" },
    dark: { aria: "Theme: dark", short: "Dark" }
  };

  function currentMode() {
    try {
      var saved = localStorage.getItem(STORAGE_KEY);
      if (saved === "light" || saved === "dark") return saved;
    } catch (e) {}
    return "auto";
  }

  function applyMode(mode) {
    var root = document.documentElement;
    if (mode === "light" || mode === "dark") {
      root.setAttribute("data-theme", mode);
      try { localStorage.setItem(STORAGE_KEY, mode); } catch (e) {}
    } else {
      root.removeAttribute("data-theme");
      try { localStorage.removeItem(STORAGE_KEY); } catch (e) {}
    }
    updateButtons(mode);
  }

  function updateButtons(mode) {
    var label = LABELS[mode];
    var buttons = document.querySelectorAll(".theme-toggle");
    for (var i = 0; i < buttons.length; i++) {
      var btn = buttons[i];
      btn.setAttribute("aria-label", label.aria);
      btn.setAttribute("title", label.aria);
      btn.setAttribute("data-mode", mode);
      btn.innerHTML = ICONS[mode] + '<span class="theme-toggle-label">' + label.short + "</span>";
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    var buttons = document.querySelectorAll(".theme-toggle");
    if (!buttons.length) return;
    updateButtons(currentMode());
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].addEventListener("click", function () {
        var idx = ORDER.indexOf(currentMode());
        var next = ORDER[(idx + 1) % ORDER.length];
        applyMode(next);
      });
    }
  });
})();
