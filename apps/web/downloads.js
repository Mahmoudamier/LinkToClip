/* Device-aware download chooser.
   Puts the right build first for whoever opens the page, and expands the
   step-by-step instructions for their device. No frameworks, no tracking. */

(() => {
  "use strict";

  const ua = navigator.userAgent || "";
  const platform = navigator.platform || "";
  const touchMac = platform === "MacIntel" && (navigator.maxTouchPoints || 0) > 1;

  const isIOS = /iPad|iPhone|iPod/i.test(ua) || touchMac;
  const isAndroid = !isIOS && /Android/i.test(ua);
  const isWindows = /Windows/i.test(ua);
  const isMac = !isIOS && /Macintosh|Mac OS X/i.test(ua);
  const isLinux = !isAndroid && !isMac && /Linux|X11|CrOS/i.test(ua);

  const device = isIOS
    ? "ios"
    : isAndroid
      ? "android"
      : isWindows
        ? "windows"
        : isMac
          ? "macos"
          : isLinux
            ? "linux"
            : "";

  const LABELS = {
    ios: "آيفون / آيباد",
    android: "أندرويد",
    windows: "ويندوز",
    macos: "ماك",
    linux: "لينكس",
  };

  const grid = document.getElementById("dlGrid");
  const hint = document.getElementById("deviceHint");
  const installed =
    window.matchMedia("(display-mode: standalone)").matches ||
    window.navigator.standalone === true;

  function mark(card) {
    if (!card) return;
    card.classList.add("recommended");
    if (!card.querySelector(".dl-badge")) {
      const badge = document.createElement("span");
      badge.className = "dl-badge";
      badge.textContent = "الأنسب لجهازك";
      card.appendChild(badge);
    }
    const details = card.querySelector("details");
    if (details) details.open = true;
  }

  if (hint) {
    if (installed) {
      hint.textContent = "التطبيق مثبّت على جهازك بالفعل";
      hint.classList.add("ok");
    } else if (device) {
      hint.textContent = `جهازك: ${LABELS[device]}`;
    } else {
      hint.textContent = "اختر جهازك من القائمة";
    }
  }

  const card = device && grid ? grid.querySelector(`[data-device="${device}"]`) : null;
  if (card) {
    grid.insertBefore(card, grid.firstElementChild);
    mark(card);
  }

  // Open a <details> section that a button/link points at (downloads is one).
  function reveal(id) {
    const target = document.getElementById(id);
    if (!target) return null;
    if (target.tagName === "DETAILS") target.open = true;
    return target;
  }

  document.querySelectorAll("[data-scroll]").forEach((trigger) => {
    trigger.addEventListener("click", (event) => {
      event.preventDefault();
      const target = reveal(trigger.dataset.scroll);
      if (!target) return;
      target.scrollIntoView({ behavior: "smooth", block: "start" });
      const focusable = target.querySelector("input, button, a");
      if (focusable) focusable.focus({ preventScroll: true });
    });
  });

  if (location.hash === "#downloads") reveal("downloads");

  // iOS installs through Safari's "Add to Home Screen"; make that the only
  // obvious action instead of a file that does not exist.
  document.querySelectorAll('[data-action="ios-help"]').forEach((button) => {
    button.addEventListener("click", () => {
      const details = button.closest(".dl-card")?.querySelector("details");
      if (details) details.open = true;
      button.textContent = "اتبع الخطوات بالأعلى ☝";
      button.disabled = true;
    });
  });

  // Linux: let people pick the format they know (AppImage / deb / tar.gz).
  document.querySelectorAll('[data-action="linux-more"]').forEach((button) => {
    button.addEventListener("click", () => {
      const more = document.getElementById("linuxFormats");
      if (!more) return;
      more.hidden = false;
      button.hidden = true;
    });
  });

  // Remember an explicit choice so the page respects it on the next visit.
  document.querySelectorAll(".dl-card a[href]").forEach((link) => {
    link.addEventListener("click", () => {
      try {
        localStorage.setItem("ltc.chosenDevice", link.closest(".dl-card").dataset.device);
      } catch {
        /* ignore */
      }
    });
  });
})();
