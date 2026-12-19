// GitGo site: picks the visitor's platform, switches download tabs, copies commands.
(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

  // --- Which platform is this? --------------------------------------------
  function detectPlatform() {
    const ua = navigator.userAgent || "";
    const hint = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || "";
    if (/android/i.test(ua)) return "termux";
    if (/win/i.test(hint) || /windows/i.test(ua)) return "windows";
    if (/mac|iphone|ipad/i.test(hint) || /mac os/i.test(ua)) return "macos";
    if (/linux|x11|cros/i.test(hint + ua)) return "linux";
    return "windows";
  }

  // --- Tabs ---------------------------------------------------------------
  const tabs = $$('[role="tab"]');

  function selectTab(name, focus = false) {
    tabs.forEach((tab) => {
      const on = tab.id === `tab-${name}`;
      tab.setAttribute("aria-selected", String(on));
      tab.tabIndex = on ? 0 : -1;
      $(`#${tab.getAttribute("aria-controls")}`).hidden = !on;
      if (on && focus) tab.focus();
    });
  }

  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => selectTab(tab.id.slice(4)));
    tab.addEventListener("keydown", (e) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (!step) return;
      e.preventDefault();
      const next = tabs[(i + step + tabs.length) % tabs.length];
      selectTab(next.id.slice(4), true);
    });
  });

  // --- Hero call to action, per platform -----------------------------------
  const platform = detectPlatform();
  selectTab(platform);

  const label = { macos: "macOS", linux: "Linux", termux: "Android" }[platform];
  if (label) {
    const cmd = $(`#cmd-${platform === "macos" ? "mac" : platform}`);
    const btn = $("#hero-btn");
    btn.href = "#download";
    btn.removeAttribute("data-download-win");
    $("#hero-btn-text").textContent = `Get GitGo for ${label}`;
    $("#hero-meta").textContent = "One line in your terminal. Needs Python 3.8 or newer.";
    $("#hero-cmd").textContent = cmd ? cmd.textContent : "pipx install pygitgo";
  }

  // --- After the Windows download starts ------------------------------------
  $$("[data-download-win]").forEach((a) =>
    a.addEventListener("click", () => {
      selectTab("windows");
      const after = $("#after-win");
      after.hidden = false;
      // From the hero, bring the next steps into view once the download begins.
      if (!a.closest("#panel-windows")) {
        setTimeout(() => after.scrollIntoView({ behavior: "smooth", block: "center" }), 250);
      }
    })
  );

  // --- Copy -----------------------------------------------------------------
  const toast = $("#toast");
  let toastTimer;
  function say(text) {
    toast.textContent = text;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("show"), 1600);
  }

  async function copy(text, button) {
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const area = Object.assign(document.createElement("textarea"), { value: text });
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.append(area);
      area.select();
      document.execCommand("copy");
      area.remove();
    }
    if (button.classList.contains("copy")) {
      const was = button.textContent;
      button.textContent = "Copied";
      button.classList.add("done");
      setTimeout(() => { button.textContent = was; button.classList.remove("done"); }, 1400);
    } else {
      say("SHA-256 copied");
    }
  }

  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-copy-from], [data-copy]");
    if (!b) return;
    const text = b.dataset.copy ?? $(`#${b.dataset.copyFrom}`).textContent;
    copy(text.trim(), b);
  });
})();
