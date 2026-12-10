/* LinkToClip — web app logic.
   Plain JavaScript, no build step. Talks to the FastAPI service in
   services/api (same origin by default; override in config.js). */

(() => {
  "use strict";

  const API_BASE = (typeof window.LTC_API_BASE === "string" ? window.LTC_API_BASE : "")
    .trim()
    .replace(/\/+$/, "");

  const $ = (id) => document.getElementById(id);
  const LS = {
    theme: "ltc.theme",
    history: "ltc.history",
    jobs: "ltc.jobs",
    mode: "ltc.mode",
  };

  const LOCAL_PLATFORMS = [
    { name: "YouTube", re: /(?:youtube\.com|youtu\.be|youtube-nocookie\.com)/i },
    { name: "SoundCloud", re: /soundcloud\.com/i },
    { name: "Facebook", re: /(?:facebook\.com|fb\.watch)/i },
    { name: "Instagram", re: /instagram\.com/i },
    { name: "TikTok", re: /tiktok\.com/i },
    { name: "X", re: /(?:twitter\.com|x\.com)/i },
  ];

  const state = {
    analysis: null,
    mode: "video",
    key: null,
    items: new Set(),
    polls: new Map(),
    jobs: new Map(),
  };

  /* ------------------------------------------------------------- helpers */
  const api = (path) => `${API_BASE}${path}`;

  async function request(path, options = {}) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), options.timeout || 45000);
    try {
      const response = await fetch(api(path), {
        ...options,
        signal: controller.signal,
        headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      });
      const text = await response.text();
      let data = null;
      if (text) {
        try {
          data = JSON.parse(text);
        } catch {
          data = { detail: text };
        }
      }
      if (!response.ok) {
        const detail =
          (data && (data.detail || data.message)) || `تعذّر إتمام الطلب (${response.status}).`;
        throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
      }
      return data;
    } catch (error) {
      if (error.name === "AbortError") {
        throw new Error("انتهت مدة الانتظار. جرّب مرة أخرى.");
      }
      if (error instanceof TypeError) {
        throw new Error(
          "تعذّر الاتصال بالخادم. تأكد أن خدمة LinkToClip تعمل ثم أعد المحاولة."
        );
      }
      throw error;
    } finally {
      clearTimeout(timeout);
    }
  }

  function formatBytes(bytes) {
    const value = Number(bytes) || 0;
    if (value <= 0) return "";
    const units = ["بايت", "كيلوبايت", "ميجابايت", "جيجابايت"];
    let index = 0;
    let size = value;
    while (size >= 1024 && index < units.length - 1) {
      size /= 1024;
      index += 1;
    }
    return `${size >= 10 || index === 0 ? Math.round(size) : size.toFixed(1)} ${units[index]}`;
  }

  function formatSpeed(bytesPerSecond) {
    const bytes = formatBytes(bytesPerSecond);
    return bytes ? `${bytes}/ث` : "";
  }

  function formatEta(seconds) {
    const total = Number(seconds);
    if (!total || total < 0 || total === Infinity) return "";
    const minutes = Math.floor(total / 60);
    const rest = Math.round(total % 60);
    return minutes > 0 ? `${minutes} د ${rest} ث` : `${rest} ث`;
  }

  function toast(message, duration = 3200) {
    const node = $("toast");
    if (!node) return;
    node.textContent = message;
    node.classList.add("show");
    clearTimeout(toast._timer);
    toast._timer = setTimeout(() => node.classList.remove("show"), duration);
  }

  function setBusy(button, busy) {
    if (!button) return;
    button.disabled = busy;
    button.classList.toggle("loading", busy);
  }

  function showError(message) {
    const node = $("analyzeError");
    if (!node) return;
    node.textContent = message || "";
    node.hidden = !message;
  }

  /* ------------------------------------------------------------- theme */
  function applyTheme(theme) {
    const resolved =
      theme ||
      (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    document.documentElement.dataset.theme = resolved;
    const meta = document.querySelector('meta[name="theme-color"]:not([media])');
    document.querySelectorAll('meta[name="theme-color"]').forEach((tag) => {
      tag.setAttribute("content", resolved === "dark" ? "#0b1416" : "#eef3f2");
    });
    if (meta) meta.setAttribute("content", resolved === "dark" ? "#0b1416" : "#eef3f2");
    try {
      localStorage.setItem(LS.theme, resolved);
    } catch {
      /* private mode */
    }
  }

  function initTheme() {
    let saved = null;
    try {
      saved = localStorage.getItem(LS.theme);
    } catch {
      saved = null;
    }
    applyTheme(saved);
    $("themeBtn")?.addEventListener("click", () => {
      const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      applyTheme(next);
    });
  }

  /* ------------------------------------------------------------- history */
  function readHistory() {
    try {
      const raw = JSON.parse(localStorage.getItem(LS.history) || "[]");
      return Array.isArray(raw) ? raw.slice(0, 12) : [];
    } catch {
      return [];
    }
  }

  function saveHistory(url, title, platform) {
    if (!url) return;
    const entries = readHistory().filter((item) => item.url !== url);
    entries.unshift({ url, title: title || url, platform: platform || "", at: Date.now() });
    try {
      localStorage.setItem(LS.history, JSON.stringify(entries.slice(0, 12)));
    } catch {
      /* ignore */
    }
    renderHistory();
  }

  function renderHistory() {
    const entries = readHistory();
    const section = $("historySection");
    const list = $("historyList");
    if (!section || !list) return;
    section.hidden = entries.length === 0;
    list.innerHTML = "";
    entries.forEach((entry) => {
      const li = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      button.innerHTML =
        '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 12a9 9 0 1 0 3-6.7M3 4v4h4"/><path d="M12 8v4l3 2"/></svg>' +
        `<span class="h-title"></span><span class="h-plat"></span>`;
      button.querySelector(".h-title").textContent = entry.title || entry.url;
      button.querySelector(".h-plat").textContent = entry.platform || "";
      button.addEventListener("click", () => {
        $("urlInput").value = entry.url;
        updateDetected();
        analyze();
      });
      li.appendChild(button);
      list.appendChild(li);
    });
  }

  /* ------------------------------------------------------------- detection pill */
  function localPlatform(url) {
    const value = String(url || "").trim();
    if (!value) return "";
    const match = LOCAL_PLATFORMS.find((item) => item.re.test(value));
    return match ? match.name : "";
  }

  function updateDetected() {
    const node = $("detected");
    if (!node) return;
    const value = $("urlInput").value;
    const name = localPlatform(value);
    node.innerHTML = "";
    if (name) {
      const pill = document.createElement("span");
      pill.className = "pill";
      pill.textContent = name;
      node.appendChild(pill);
    } else if (value.trim()) {
      node.textContent = "سيتم التحقق من الرابط عند التحليل.";
    } else {
      node.textContent = "";
    }
  }

  /* ------------------------------------------------------------- analysis UI */
  function renderAnalysis(data) {
    state.analysis = data;
    state.items = new Set((data.playlist?.items || []).map((item) => item.index));

    $("result").hidden = false;
    $("mediaTitle").textContent = data.title || "بدون عنوان";

    const meta = [];
    if (data.platform_name) meta.push(data.platform_name);
    if (data.duration_label) meta.push(data.duration_label);
    if (data.playlist) meta.push(`${data.playlist.count} عنصر`);
    $("mediaMeta").textContent = meta.join(" · ");

    const thumb = $("thumb");
    if (data.thumbnail) {
      thumb.src = data.thumbnail;
      thumb.alt = data.title || "";
      thumb.hidden = false;
    } else {
      thumb.removeAttribute("src");
      thumb.hidden = true;
    }

    $("platformBadge").textContent = data.platform_name || "";
    $("duration").textContent = data.duration_label || "";

    const notes = $("notes");
    notes.innerHTML = "";
    (data.notes || []).forEach((note) => {
      const li = document.createElement("li");
      li.textContent = note;
      notes.appendChild(li);
    });

    renderPlaylist(data.playlist);
    const modes = [];
    if ((data.video || []).length) modes.push("video");
    if ((data.audio || []).length) modes.push("audio");
    let preferred = "video";
    try {
      preferred = localStorage.getItem(LS.mode) || "video";
    } catch {
      preferred = "video";
    }
    state.mode = modes.includes(preferred) ? preferred : modes[0] || "video";
    state.key = null;
    renderTabs(modes);
    renderQualities();

    saveHistory(data.url, data.title, data.platform_name);
    $("result").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function renderPlaylist(playlist) {
    const box = $("playlistBox");
    if (!box) return;
    box.hidden = !playlist;
    if (!playlist) return;
    $("playlistTitle").textContent = `${playlist.title} — ${playlist.count} عنصر`;
    const list = $("playlistItems");
    list.innerHTML = "";
    playlist.items.forEach((item) => {
      const li = document.createElement("li");
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = true;
      checkbox.dataset.index = String(item.index);
      checkbox.setAttribute("aria-label", item.title);
      const index = document.createElement("span");
      index.className = "idx";
      index.textContent = String(item.index);
      const title = document.createElement("span");
      title.className = "title";
      title.textContent = item.title;
      const length = document.createElement("span");
      length.className = "len";
      length.textContent = item.duration_label || "";
      li.append(checkbox, index, title, length);
      li.addEventListener("click", (event) => {
        if (event.target !== checkbox) checkbox.checked = !checkbox.checked;
        syncItems();
      });
      list.appendChild(li);
    });
  }

  function syncItems() {
    state.items = new Set(
      [...document.querySelectorAll("#playlistItems input:checked")].map((input) =>
        Number(input.dataset.index)
      )
    );
    updateDownloadState();
  }

  function optionsFor(mode) {
    const data = state.analysis;
    if (!data) return [];
    return (mode === "video" ? data.video : data.audio) || [];
  }

  function renderTabs(modes) {
    const tabs = $("modeTabs");
    tabs.innerHTML = "";
    tabs.hidden = modes.length < 2;
    modes.forEach((mode) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "tab";
      button.role = "tab";
      button.textContent = mode === "video" ? "فيديو" : "صوت";
      button.setAttribute("aria-selected", String(mode === state.mode));
      button.addEventListener("click", () => {
        if (state.mode === mode) return;
        state.mode = mode;
        state.key = null;
        try {
          localStorage.setItem(LS.mode, mode);
        } catch {
          /* ignore */
        }
        renderTabs(modes);
        renderQualities();
      });
      tabs.appendChild(button);
    });
  }

  function renderQualities() {
    const grid = $("qualityGrid");
    const options = optionsFor(state.mode);
    grid.innerHTML = "";
    const best = options.find((option) => option.best) || options[options.length - 1];
    if (best && state.key === null) state.key = best.key;

    options.forEach((option) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "quality";
      button.setAttribute("role", "radio");
      button.setAttribute("aria-checked", String(String(option.key) === String(state.key)));

      const label = document.createElement("span");
      label.className = "q-label";
      label.innerHTML = '<svg class="tick" viewBox="0 0 24 24" aria-hidden="true"><path d="m4 12 5 5L20 6"/></svg>';
      const text = document.createElement("span");
      text.textContent = option.label;
      label.appendChild(text);
      button.appendChild(label);

      if (option.best) {
        const badge = document.createElement("span");
        badge.className = "best";
        badge.textContent = "الأفضل";
        button.appendChild(badge);
      }
      if (option.detail) {
        const detail = document.createElement("span");
        detail.className = "q-detail";
        detail.textContent = option.detail;
        button.appendChild(detail);
      }
      const size = option.size_label || formatBytes(option.size);
      if (size) {
        const sizeNode = document.createElement("span");
        sizeNode.className = "q-size";
        sizeNode.textContent = size;
        button.appendChild(sizeNode);
      }

      button.addEventListener("click", () => {
        state.key = option.key;
        renderQualities();
      });
      grid.appendChild(button);
    });

    updateDownloadState();
  }

  function currentOption() {
    return optionsFor(state.mode).find((option) => String(option.key) === String(state.key)) || null;
  }

  function updateDownloadState() {
    const option = currentOption();
    const button = $("downloadBtn");
    const label = $("chosenLabel");
    const detail = $("chosenDetail");
    if (!button || !label) return;

    if (!option) {
      label.textContent = "لم تختر جودة بعد";
      detail.textContent = "";
      button.disabled = true;
      return;
    }
    label.textContent = `${state.mode === "video" ? "فيديو" : "صوت"} · ${option.label}`;
    const parts = [];
    if (option.detail) parts.push(option.detail);
    const size = option.size_label || formatBytes(option.size);
    if (size) parts.push(size);
    if (state.analysis?.playlist) parts.push(`${state.items.size} عنصر مختار`);
    detail.textContent = parts.join(" · ");

    const hasItems = !state.analysis?.playlist || state.items.size > 0;
    button.disabled = !hasItems;
  }

  /* ------------------------------------------------------------- analyze */
  async function analyze() {
    const input = $("urlInput");
    const value = (input.value || "").trim();
    showError("");
    if (!value) {
      showError("الصق رابطًا أولًا.");
      input.focus();
      return;
    }
    const button = $("analyzeBtn");
    setBusy(button, true);
    $("result").hidden = true;
    try {
      const data = await request("/api/analyze", {
        method: "POST",
        body: JSON.stringify({ url: value }),
      });
      renderAnalysis(data);
    } catch (error) {
      showError(error.message);
      $("result").hidden = true;
    } finally {
      setBusy(button, false);
    }
  }

  /* ------------------------------------------------------------- downloads */
  async function startDownload() {
    const data = state.analysis;
    const option = currentOption();
    if (!data || !option) return;

    const button = $("downloadBtn");
    setBusy(button, true);
    try {
      const body = {
        url: data.url,
        mode: state.mode,
        quality: String(option.key),
      };
      if (data.playlist) {
        body.items = [...state.items].sort((a, b) => a - b);
      }
      const job = await request("/api/download", {
        method: "POST",
        body: JSON.stringify(body),
      });
      rememberJob(job.id, data.title);
      renderJob(job);
      $("jobsSection").hidden = false;
      pollJob(job.id);
      toast("بدأ التحميل على الخادم…");
    } catch (error) {
      toast(error.message, 5200);
    } finally {
      setBusy(button, false);
    }
  }

  function rememberJob(id, title) {
    try {
      const raw = JSON.parse(localStorage.getItem(LS.jobs) || "[]");
      const entries = Array.isArray(raw) ? raw.filter((item) => item && item.id !== id) : [];
      entries.unshift({ id, title: title || "", at: Date.now() });
      localStorage.setItem(LS.jobs, JSON.stringify(entries.slice(0, 8)));
    } catch {
      /* ignore */
    }
  }

  function forgetJob(id) {
    try {
      const raw = JSON.parse(localStorage.getItem(LS.jobs) || "[]");
      const entries = (Array.isArray(raw) ? raw : []).filter((item) => item && item.id !== id);
      localStorage.setItem(LS.jobs, JSON.stringify(entries));
    } catch {
      /* ignore */
    }
  }

  const JOB_STATES = {
    queued: "في الانتظار",
    analyzing: "جارٍ التحليل",
    downloading: "جارٍ التحميل",
    packaging: "جارٍ التجهيز",
    done: "جاهز",
    failed: "فشل",
    cancelled: "ملغى",
  };

  function renderJob(job) {
    const list = $("jobsList");
    if (!list) return;
    let item = document.getElementById(`job-${job.id}`);
    if (!item) {
      item = document.createElement("li");
      item.id = `job-${job.id}`;
      item.className = "job";
      item.innerHTML =
        '<div class="job-top"><span class="job-title"></span><span class="job-state"></span></div>' +
        '<div class="bar"><span></span></div>' +
        '<div class="job-meta"><span class="mono pct"></span><span class="mono speed"></span><span class="mono eta"></span></div>' +
        '<div class="job-actions"></div>';
      list.prepend(item);
    }
    state.jobs.set(job.id, job);

    item.querySelector(".job-title").textContent = job.title || job.filename || "تحميل";
    const stateNode = item.querySelector(".job-state");
    stateNode.className = `job-state ${job.status}`;
    stateNode.textContent = job.stage || JOB_STATES[job.status] || job.status;

    const percent = Math.max(0, Math.min(1, Number(job.progress) || 0));
    item.querySelector(".bar span").style.width = `${(percent * 100).toFixed(1)}%`;
    item.querySelector(".pct").textContent = `${Math.round(percent * 100)}%`;
    item.querySelector(".speed").textContent =
      job.status === "downloading" ? formatSpeed(job.speed) : "";
    item.querySelector(".eta").textContent =
      job.status === "downloading" && job.eta ? `متبقي ${formatEta(job.eta)}` : "";

    const actions = item.querySelector(".job-actions");
    actions.innerHTML = "";
    if (job.status === "done" && job.file_url) {
      const link = document.createElement("a");
      link.className = "btn primary small";
      link.href = api(job.file_url);
      link.setAttribute("download", job.filename || "");
      link.textContent = job.size ? `تحميل الملف (${formatBytes(job.size)})` : "تحميل الملف";
      actions.appendChild(link);
    }
    if (job.status === "failed") {
      const note = document.createElement("span");
      note.className = "job-error";
      note.textContent = job.error || "تعذّر التحميل.";
      actions.appendChild(note);
    }
    if (["queued", "analyzing", "downloading", "packaging"].includes(job.status)) {
      const cancel = document.createElement("button");
      cancel.type = "button";
      cancel.className = "btn ghost small";
      cancel.textContent = "إلغاء";
      cancel.addEventListener("click", async () => {
        cancel.disabled = true;
        try {
          await request(`/api/jobs/${job.id}/cancel`, { method: "POST", timeout: 15000 });
        } catch (error) {
          toast(error.message);
        }
      });
      actions.appendChild(cancel);
    }
    if (["done", "failed", "cancelled"].includes(job.status)) {
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "btn subtle small";
      remove.textContent = "إزالة";
      remove.addEventListener("click", () => {
        clearTimeout(state.polls.get(job.id));
        state.polls.delete(job.id);
        forgetJob(job.id);
        item.remove();
        if (!list.children.length) $("jobsSection").hidden = true;
      });
      actions.appendChild(remove);
    }
  }

  function pollJob(id) {
    if (state.polls.has(id)) return;
    const tick = async () => {
      try {
        const job = await request(`/api/jobs/${id}`, { timeout: 20000 });
        renderJob(job);
        if (["done", "failed", "cancelled"].includes(job.status)) {
          state.polls.delete(id);
          if (job.status === "done") toast("الملف جاهز — اضغط تحميل الملف.");
          if (job.status === "failed") toast(job.error || "تعذّر إتمام التحميل.", 5000);
          return;
        }
      } catch (error) {
        if (/غير موجودة|404/.test(error.message)) {
          state.polls.delete(id);
          forgetJob(id);
          document.getElementById(`job-${id}`)?.remove();
          return;
        }
        toast(error.message, 4000);
      }
      state.polls.set(id, setTimeout(tick, 1200));
    };
    state.polls.set(id, setTimeout(tick, 400));
  }

  function resumeJobs() {
    let entries = [];
    try {
      entries = JSON.parse(localStorage.getItem(LS.jobs) || "[]");
    } catch {
      entries = [];
    }
    if (!Array.isArray(entries) || !entries.length) return;
    $("jobsSection").hidden = false;
    entries.forEach((entry) => {
      if (!entry || !entry.id) return;
      request(`/api/jobs/${entry.id}`, { timeout: 15000 })
        .then((job) => {
          renderJob(job);
          if (!["done", "failed", "cancelled"].includes(job.status)) pollJob(entry.id);
        })
        .catch(() => {
          forgetJob(entry.id);
        });
    });
  }

  /* ------------------------------------------------------------- install prompt */
  let deferredPrompt = null;
  function initInstall() {
    const button = $("installBtn");
    if (!button) return;
    window.addEventListener("beforeinstallprompt", (event) => {
      event.preventDefault();
      deferredPrompt = event;
      button.hidden = false;
    });
    button.addEventListener("click", async () => {
      if (!deferredPrompt) return;
      deferredPrompt.prompt();
      try {
        await deferredPrompt.userChoice;
      } catch {
        /* ignore */
      }
      deferredPrompt = null;
      button.hidden = true;
    });
    window.addEventListener("appinstalled", () => {
      button.hidden = true;
      toast("تم تثبيت التطبيق على جهازك.");
    });
  }

  /* ------------------------------------------------------------- wire up */
  function init() {
    initTheme();
    initInstall();
    renderHistory();
    resumeJobs();
    updateDetected();

    $("analyzeForm")?.addEventListener("submit", (event) => {
      event.preventDefault();
      analyze();
    });
    $("urlInput")?.addEventListener("input", updateDetected);
    $("urlInput")?.addEventListener("paste", () => setTimeout(updateDetected, 0));

    $("pasteBtn")?.addEventListener("click", async () => {
      try {
        const text = await navigator.clipboard.readText();
        if (text) {
          $("urlInput").value = text.trim();
          updateDetected();
          analyze();
        }
      } catch {
        $("urlInput").focus();
        toast("افتح الصلاحية أو الصق الرابط يدويًا.");
      }
    });

    $("downloadBtn")?.addEventListener("click", startDownload);

    $("selectAll")?.addEventListener("click", () => {
      document.querySelectorAll("#playlistItems input").forEach((input) => {
        input.checked = true;
      });
      syncItems();
    });
    $("selectNone")?.addEventListener("click", () => {
      document.querySelectorAll("#playlistItems input").forEach((input) => {
        input.checked = false;
      });
      syncItems();
    });

    if ("serviceWorker" in navigator && window.isSecureContext) {
      window.addEventListener("load", () => {
        navigator.serviceWorker.register("sw.js").catch(() => {
          /* offline caching is a bonus, never a blocker */
        });
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
