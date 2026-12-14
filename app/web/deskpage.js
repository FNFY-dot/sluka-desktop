// SPDX-License-Identifier: LicenseRef-Sluka
// Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
/*
 * Your page style (Sluka 0.7.7 on: Settings → Appearance → Page style) where Sluka leaves it out, in the app only, as
 * chosen under Settings → Appearance → Desktop themes (deskthemes.js draws the two switches; shim.js brings this in):
 *
 * - Settings.  Sluka keeps it plain on purpose, so that a style that went wrong can never hide what takes it off.
 *   Here it is on there only when its switch is (off as it comes), and with two ways out kept: Sluka's Page style card
 *   and the app's Desktop themes card cannot be hidden by a style (shown, readable, clickable), and Settings opened
 *   with Shift held shows it plain for that visit.
 * - The book, video and audio pages (Read a book, Watch a video, Listen to audio): only their shelves and the start,
 *   never a book being read (Book style's) nor a film playing; on as it comes.
 *
 * Sluka's own sheet is used as it is (its <style id="slukaPageStyle">, and on the other pages the copy Sluka keeps for
 * its pages, cleaned as Sluka cleans it): nothing of Sluka's is changed, and the web version is not touched.
 */
(() => {
  'use strict';
  if (globalThis.__slukaDeskPage) return;
  globalThis.__slukaDeskPage = true;

  const KEY = 'slukaDesktopPageStyle';
  // (the copy of the page style Sluka keeps for its pages, and the id of its sheet: lib/page-styles.js, page-sheet.js)
  const COPY = 'sluka.pageCss';
  const SHEET = 'slukaPageStyle';
  const GUARD = 'slukaDeskPageGuard';
  const DEFAULTS = { settings: false, libraries: true };

  let wants = { ...DEFAULTS };
  const inDashboard = location.pathname.startsWith('/dashboard/');
  const settingsShown = () => /^#settings(?:[/?]|$)/i.test(location.hash);

  async function load() {
    try {
      const got = (await chrome.storage.local.get(KEY))[KEY];
      wants = { ...DEFAULTS, ...(got && typeof got === 'object' ? got : {}) };
    } catch {
      wants = { ...DEFAULTS };
    }
    apply();
  }

  chrome.storage?.onChanged?.addListener?.((changes, area) => {
    if (area === 'local' && changes[KEY]) load();
  });

  /* ---- Settings, in the dashboard ---- */

  // Held while Settings was opened: plain for that visit.
  let shift = false;
  let plain = false;
  let wasSettings = settingsShown();
  addEventListener('keydown', (e) => { if (e.key === 'Shift') shift = true; }, true);
  addEventListener('keyup', (e) => { if (e.key === 'Shift') shift = false; }, true);
  addEventListener('blur', () => { shift = false; });
  // (Shift and a click on a link opens a window of its own: a link to Settings is followed here instead)
  addEventListener('click', (e) => {
    shift = e.shiftKey;
    const a = e.shiftKey && inDashboard ? e.target.closest?.('a[href]') : null;
    const to = a ? new URL(a.getAttribute('href'), location.href) : null;
    if (to && to.pathname === location.pathname && /^#settings(?:[/?]|$)/i.test(to.hash)) {
      e.preventDefault();
      plain = true;
      location.hash = to.hash;
    }
  }, true);
  if (inDashboard) {
    addEventListener('hashchange', () => {
      const now = settingsShown();
      if (now && !wasSettings) plain = plain || shift;
      if (!now) plain = false;
      wasSettings = now;
      apply();
    });
  }

  // What cannot be hidden while the style is on in Settings: the two ways to take it off.
  const GUARD_CSS = `
#pageStyleCard, #desktopThemesCard {
  display: block !important; visibility: visible !important; opacity: 1 !important; pointer-events: auto !important;
  transform: none !important; clip-path: none !important; filter: none !important; animation: none !important;
  position: relative !important; z-index: 5 !important;
}
#pageStyleCard :is(button, textarea, input, label, select, a, p, span, strong, em, h2),
#desktopThemesCard :is(button, textarea, input, label, select, a, p, span, strong, em, h2) {
  visibility: visible !important; opacity: 1 !important; pointer-events: auto !important; clip-path: none !important;
}
#pageStyleCard :is(button, textarea, input, select), #desktopThemesCard :is(button, input, select) {
  filter: none !important; transform: none !important;
}`;

  function guard(on) {
    let g = document.getElementById(GUARD);
    if (!on) {
      g?.remove();
      return;
    }
    if (!g) {
      g = document.createElement('style');
      g.id = GUARD;
      g.textContent = GUARD_CSS;
    }
    if (g !== document.head.lastElementChild) document.head.append(g);
  }

  function applySettings() {
    const sheet = document.getElementById(SHEET);
    if (!sheet || !settingsShown()) {
      guard(false);
      return;
    }
    const on = wants.settings && !plain && !!sheet.textContent.trim();
    const media = on ? 'all' : 'not all';
    if (sheet.media !== media) sheet.media = media;
    guard(on);
  }

  /* ---- The book, video and audio pages ---- */

  function copied() {
    try {
      return localStorage.getItem(COPY) || '';
    } catch {
      return '';
    }
  }

  // The shelves and the start are shown (not a book being read, a film or a song playing).
  function libraryShown() {
    const start = document.getElementById('start');
    return !!start && !start.hidden && getComputedStyle(start).display !== 'none';
  }

  function applyLibrary() {
    const css = copied();
    let sheet = document.getElementById(SHEET);
    if (!css.trim()) {
      sheet?.remove();
      return;
    }
    if (!sheet) {
      sheet = document.createElement('style');
      sheet.id = SHEET;
    }
    if (sheet.textContent !== css) sheet.textContent = css;
    if (sheet !== document.head.lastElementChild) document.head.append(sheet);
    const media = wants.libraries && libraryShown() ? 'all' : 'not all';
    if (sheet.media !== media) sheet.media = media;
  }

  /* ---- Kept so ---- */

  let busy = false;
  function apply() {
    if (busy || !document.head) return;
    busy = true;
    try {
      if (inDashboard) applySettings();
      else applyLibrary();
    } finally {
      busy = false;
    }
  }

  // Sluka sets its sheet again when you go elsewhere or change the style: put back what was chosen, at once.
  const watch = new MutationObserver(() => apply());
  function observe() {
    if (!document.head) return;
    watch.observe(document.head, { childList: true, subtree: true, attributes: true, attributeFilter: ['media'], characterData: true });
    const start = document.getElementById('start');
    if (start) watch.observe(start, { attributes: true, attributeFilter: ['hidden', 'class', 'style'] });
    else if (!inDashboard) {
      // (the start is written in a moment)
      const wait = new MutationObserver(() => {
        const s = document.getElementById('start');
        if (!s) return;
        wait.disconnect();
        watch.observe(s, { attributes: true, attributeFilter: ['hidden', 'class', 'style'] });
        apply();
      });
      wait.observe(document.documentElement, { childList: true, subtree: true });
    }
  }
  // The style changed in another of the app's windows: its copy here too.
  addEventListener('storage', (e) => { if (e.key === COPY) apply(); });

  const go = () => {
    observe();
    load();
  };
  if (document.head) go();
  else addEventListener('DOMContentLoaded', go, { once: true });
})();
