// SPDX-License-Identifier: LicenseRef-Sluka
// Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
/*
 * Settings → Appearance → Sluka companion, in the app (shim.js brings this into the dashboard; Windows for now): a
 * character of your own in Sluka Desktop's side panel, above its buttons, in place of Sluka's icon.  Her panel pack
 * (its folder, or the folder zipped) is chosen here, copied into the app's data (companions.py), shown or hidden with
 * one switch, and taken away again.  The side panel plays her (dock.js).
 *
 * A card of the app's own, after Desktop themes, in Sluka's own look (its .card, .field, .row, .note and switch).
 */
(() => {
  'use strict';
  if (globalThis.__slukaDeskCompanion) return;
  globalThis.__slukaDeskCompanion = true;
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

  let state = { on: false, shown: true };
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
    const got = await call('companion/state', {});
    if (got && typeof got.on === 'boolean') state = got;
    draw();
  }

  async function put(how, file) {
    note = how === 'zip' ? `Putting ${file.name} in…` : 'Choose her pack’s folder…';
    bad = false;
    state = { ...state, busy: true };
    draw();
    const got = how === 'zip' ? await call('companion/zip', null, file) : await call('companion/pick', {});
    if (got && typeof got.on === 'boolean') state = got;
    else state = { ...state, busy: false };
    bad = !!(got && !got.ok && !got.cancelled);
    note = got?.ok ? `“${state.name}” is in the side panel now: open it to meet her.`
      : got?.cancelled ? '' : String(got?.error || 'It could not be put in.');
    draw();
  }

  async function remove() {
    const got = await call('companion/remove', {});
    if (got && typeof got.on === 'boolean') state = got;
    bad = !!(got && !got.ok);
    note = got?.ok ? 'The side panel has Sluka’s icon again.' : String(got?.error || '');
    draw();
  }

  async function shown(on) {
    const got = await call('companion/show', { shown: on });
    if (got && typeof got.on === 'boolean') state = got;
    draw();
  }

  async function speaking(lang) {
    const got = await call('companion/show', { shown: !!state.shown, lang });
    if (got && typeof got.on === 'boolean') state = got;
    draw();
  }

  async function notifying(on) {
    const got = await call('companion/show', { shown: !!state.shown, notify: on });
    if (got && typeof got.on === 'boolean') state = got;
    draw();
  }

  /** A language's name: in itself ("日本語"), and in the page's language where that differs ("日本語 Japanese"). */
  function langName(code) {
    try {
      const own = new Intl.DisplayNames([code], { type: 'language' }).of(code);
      const here = new Intl.DisplayNames([document.documentElement.lang || navigator.language || 'en'], { type: 'language' }).of(code);
      const cap = (t) => (t ? t.charAt(0).toLocaleUpperCase(code) + t.slice(1) : code);
      return cap(own) === cap(here) ? cap(own) : `${cap(own)} ${cap(here)}`;
    } catch {
      return code;
    }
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
    const box = el('input', { type: 'checkbox', id: 'deskCompanionShown', disabled: !s.on || busy });
    box.checked = !!(s.on && s.shown);
    box.addEventListener('change', () => shown(box.checked));
    const nudge = el('input', { type: 'checkbox', id: 'deskCompanionNotify', disabled: !s.on || !s.shown || busy });
    nudge.checked = !!(s.on && s.shown && s.notify);
    nudge.addEventListener('change', () => notifying(nudge.checked));
    // her lines' language: her pack's own languages, whichever they are, named in their own language and in yours;
    // Sluka's segmented look for up to three, a list beyond that (so it never runs out of the card)
    const codes = s.on && Array.isArray(s.languages) && s.languages.length ? s.languages : ['en'];
    const current = codes.includes(s.lang) ? s.lang : codes[0];
    let langs;
    if (codes.length > 3) {
      langs = el('select', { id: 'deskCompanionLang', 'aria-labelledby': 'deskCompanionLangLabel', disabled: !s.on || busy },
        codes.map((value) => el('option', { value, text: langName(value) })));
      langs.value = current;
      langs.addEventListener('change', () => speaking(langs.value));
    } else {
      langs = el('div', { class: 'segmented', id: 'deskCompanionLang', role: 'radiogroup', 'aria-labelledby': 'deskCompanionLangLabel' },
        codes.map((value) => [value, langName(value)]).map(([value, label]) => {
          const radio = el('input', { type: 'radio', name: 'deskCompanionLang', value, disabled: !s.on || busy });
          radio.checked = current === value;
          radio.addEventListener('change', () => { if (radio.checked) speaking(value); });
          return el('label', { class: 'seg' }, radio, label);
        }));
    }
    const what = s.on
      ? el('p', { class: 'desk-theme-on' }, el('strong', { text: String(s.name || 'Companion') }), ' — ',
        [count(s.pictures, 'picture'), Number(s.voices) ? count(s.voices, 'voice') : '',
          (s.moods || []).length ? `moods: ${s.moods.join(', ')}` : '', mb(s.bytes || 0)].filter(Boolean).join(' · '))
      : el('p', { class: 'muted desk-theme-on', text: 'None: the side panel has Sluka’s icon above its buttons.' });
    body.replaceChildren(
      el('label', { class: 'field toggle', for: 'deskCompanionShown' }, box,
        el('span', {}, el('strong', { text: 'Show her in the side panel' }),
          el('em', { class: 'hint-short', text: 'In place of Sluka’s icon, above the buttons. Click her to see what she does.' }))),
      el('label', { class: 'field toggle', for: 'deskCompanionNotify' }, nudge,
        el('span', {}, el('strong', { text: 'Out-of-panel notifications' }),
          el('em', { class: 'hint-short', text: 'While the side panel is closed, her bubble comes out from its edge every 5 minutes — '
            + 'cheering you on, then teasing you, in turn.' }))),
      el('div', { class: 'field', id: 'deskCompanionLangField' },
        el('span', { class: 'label', id: 'deskCompanionLangLabel', text: 'Her lines in' }),
        langs,
        el('p', { class: 'hint', text: 'Her bubble’s text and voice, in the panel and in her notifications: the languages '
          + 'her pack has. A line with none in the one chosen is said in her pack’s own language.' })),
      el('div', { class: 'field', id: 'deskCompanionPackField' },
      el('span', { class: 'label', id: 'deskCompanionLabel', text: 'Her panel pack' }),
      what,
      el('div', { class: 'row' },
        el('button', { type: 'button', id: 'deskCompanionFolder', text: s.on ? 'Another pack’s folder…' : 'Choose a pack’s folder…',
          disabled: busy, onclick: () => put('folder') }),
        el('button', { type: 'button', id: 'deskCompanionZip', text: 'A zip…', disabled: busy, onclick: () => zip.click() }),
        s.on ? el('button', { type: 'button', id: 'deskCompanionRemove', class: 'danger', text: 'Remove', disabled: busy, onclick: () => remove() }) : null,
        zip),
      el('p', { class: bad ? 'warn' : 'note', id: 'deskCompanionNote', role: 'status', text: note, hidden: !note })));
    if (focused) body.querySelector('button:not([disabled])')?.focus({ preventScroll: true });
  }

  function place() {
    if (card?.isConnected) return true;
    const after = document.getElementById('desktopThemesCard') || document.getElementById('pageStyleCard')
      || document.getElementById('popupStyleCard');
    if (!after) return false;
    body = el('div', { class: 'desk-companion-body', 'data-find-key': 'deskCompanion' });
    card = el('div', {
      class: 'card', id: 'deskCompanionCard', 'data-index-title': 'Sluka companion', 'data-find-title': 'Sluka companion',
      'data-find': 'sluka companion character side panel panel pack animations mood idle sluka theme studio',
    },
    el('h2', { text: 'Sluka companion' }),
    el('p', { class: 'muted', text: 'Sluka Desktop’s own: a character of yours in the side panel, above its buttons, '
      + 'with her animations and lines — a panel pack (panel.json and her pictures; its folder, or that folder zipped). '
      + 'It is copied into Sluka Desktop’s data and kept until you remove it. Her pack’s own scripts are never run: '
      + 'Sluka Desktop plays her itself.' }),
    body);
    after.after(card);
    draw();
    load();
    return true;
  }

  // After Desktop themes, which may come in a moment later than Sluka's own cards: kept there for a while.
  function start() {
    const keep = () => {
      if (!place()) return false;
      const themes = document.getElementById('desktopThemesCard');
      if (themes && themes.parentElement === card.parentElement && card.previousElementSibling !== themes) themes.after(card);
      return !!themes;
    };
    const watch = new MutationObserver(() => { if (keep()) watch.disconnect(); });
    if (!keep()) {
      watch.observe(document.documentElement, { childList: true, subtree: true });
      setTimeout(() => watch.disconnect(), 20000);
    }
  }
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', start, { once: true });
  else start();
})();
