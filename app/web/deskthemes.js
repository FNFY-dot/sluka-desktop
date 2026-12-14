// SPDX-License-Identifier: LicenseRef-Sluka
// Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
/*
 * Settings → Appearance → Desktop themes, in the app (shim.js brings this into the dashboard): a theme pack of Sluka
 * Theme Studio's ("Export a pack") for the word panels over games -- the floating subtitles' and Sluka Vision's --
 * chosen here (its folder, or the folder zipped), copied into the app's data, and taken away again (themes.py).
 *
 * A card of the app's own, under Sluka's Popup style, in Sluka's own look (its .card, .field, .row and .note); Sluka's
 * own cards are not changed.  Nothing of a pack is in the app until one is chosen here.
 */
(() => {
  'use strict';
  if (globalThis.__slukaDeskThemes) return;
  globalThis.__slukaDeskThemes = true;
  const shim = globalThis.__slukaShim;
  if (!shim) return;

  const el = (tag, props = {}, ...children) => {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props)) {
      if (value === undefined || value === null || value === false) continue;
      if (key === 'class') node.className = value;
      else if (key === 'text') node.textContent = value;
      else if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? '' : String(value));
    }
    for (const child of children.flat()) if (child !== null && child !== undefined && child !== false) node.append(child);
    return node;
  };

  let state = { on: false };
  let note = '';
  let bad = false;
  let card = null;
  let body = null;

  async function call(name, args, raw) {
    try {
      return raw ? await shim.api(name, null, { raw }) : await shim.api(name, args || {});
    } catch (err) {
      return { ok: false, error: String(err?.message || err) };
    }
  }

  async function load() {
    const got = await call('theme/state', {});
    if (got && typeof got.on === 'boolean') state = got;
    draw();
  }

  async function put(how, file) {
    note = how === 'zip' ? `Putting ${file.name} in…` : 'Choose the pack’s folder…';
    bad = false;
    state = { ...state, busy: true };
    draw();
    const got = how === 'zip' ? await call('theme/zip', null, file) : await call('theme/pick', {});
    if (got && typeof got.on === 'boolean') state = got;
    else state = { ...state, busy: false };
    bad = !!(got && !got.ok && !got.cancelled);
    note = got?.ok ? `“${state.name}” is on the word panels over games now.` : got?.cancelled ? '' : String(got?.error || 'It could not be put in.');
    draw();
  }

  async function remove() {
    const got = await call('theme/remove', {});
    if (got && typeof got.on === 'boolean') state = got;
    bad = !!(got && !got.ok);
    note = got?.ok ? 'The word panels over games look as Sluka’s popup does again.' : String(got?.error || '');
    draw();
  }

  function draw() {
    if (!body) return;
    const focused = body.contains(document.activeElement);
    const s = state;
    const busy = !!s.busy;
    const count = (n, what) => `${Number(n) || 0} ${what}${Number(n) === 1 ? '' : 's'}`;
    const mb = (n) => `${(Number(n) / (1024 * 1024)).toFixed(n >= 10 * 1024 * 1024 ? 0 : 1)} MB`;
    const zip = el('input', { type: 'file', accept: '.zip,application/zip', hidden: true });
    zip.addEventListener('change', () => {
      const file = zip.files && zip.files[0];
      if (file) put('zip', file);
    });
    const what = s.on
      ? el('p', { class: 'desk-theme-on' }, el('strong', { text: String(s.name || 'Theme pack') }), ' — ',
        [count(s.pictures, 'picture'), s.animations ? 'her animations' : 'no animations',
          Number(s.voices) ? count(s.voices, 'voice') : '', mb(s.bytes || 0)].filter(Boolean).join(' · '))
      : el('p', { class: 'muted desk-theme-on', text: 'None: the word panels over games look as Sluka’s popup does, with your popup style above, if any.' });
    body.replaceChildren(
      el('span', { class: 'label', id: 'deskThemeLabel', text: 'Theme pack' }),
      what,
      el('div', { class: 'row' },
        el('button', { type: 'button', id: 'deskThemeFolder', text: s.on ? 'Another pack’s folder…' : 'Choose a pack’s folder…', disabled: busy,
          onclick: () => put('folder') }),
        el('button', { type: 'button', id: 'deskThemeZip', text: 'A zip…', disabled: busy, onclick: () => zip.click() }),
        s.on ? el('button', { type: 'button', id: 'deskThemeRemove', class: 'danger', text: 'Remove', disabled: busy, onclick: () => remove() }) : null,
        zip),
      el('p', { class: bad ? 'warn' : 'note', id: 'deskThemeNote', role: 'status', text: note, hidden: !note }));
    if (focused) body.querySelector('button:not([disabled])')?.focus({ preventScroll: true });
  }

  function place() {
    if (card?.isConnected) return true;
    const style = document.getElementById('popupStyleCard');
    if (!style) return false;
    // (Sluka 0.7.7 on: its Page style card follows Popup style; Sluka's two style cards kept together, this after them)
    const page = document.getElementById('pageStyleCard');
    const after = page && page.parentElement === style.parentElement
      && style.compareDocumentPosition(page) & Node.DOCUMENT_POSITION_FOLLOWING ? page : style;
    body = el('div', { class: 'field', 'data-find-key': 'deskTheme' });
    card = el('div', {
      class: 'card', id: 'desktopThemesCard', 'data-index-title': 'Desktop themes', 'data-find-title': 'Desktop themes',
      'data-find': 'desktop themes theme pack sluka theme studio character visual novel animations floating subtitles sluka vision games panel',
    },
    el('h2', { text: 'Desktop themes' }),
    el('p', { class: 'muted', text: 'Sluka Desktop’s own: a theme for the word panels over games — the floating subtitles’ '
      + 'and Sluka Vision’s, and Sluka’s popup in Anki — with a character and her animations, as Sluka Theme Studio exports it (“Export a pack”: its '
      + 'folder in out/packs, or that folder zipped). It is copied into Sluka Desktop’s data and is on only while you keep '
      + 'it; while it is on, it is those panels’ theme, in place of the popup style above. A pack’s own scripts are never '
      + 'run: Sluka Desktop plays her animations itself.' }),
    body);
    after.after(card);
    draw();
    load();
    return true;
  }

  if (!place()) {
    const watch = new MutationObserver(() => {
      if (place()) watch.disconnect();
    });
    watch.observe(document.documentElement, { childList: true, subtree: true });
    addEventListener('DOMContentLoaded', () => { if (place()) watch.disconnect(); }, { once: true });
  }
})();
