// SPDX-License-Identifier: LicenseRef-Sluka
// Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
/*
 * Settings → Game controller, in the app (shim.js brings this into the dashboard):
 *
 *   - "mpv and the bar", a layout of its own beside Sluka's three: what the buttons do in mpv and on the floating
 *     subtitles over a game (padlayout.js), kept by the app apart from Sluka's settings, so that an update of the
 *     extension, or Sluka's sync, never changes it -- and the browser's Sluka never sees it.
 *   - "Button names": Xbox's (the app's own default), Nintendo's (Sluka's own) or PlayStation's, for every row.
 *
 * Sluka's own tab is not changed: its rows stay its own, hidden while the app's layout is shown, and theirs come
 * back as soon as one of Sluka's layouts is picked.
 *
 * Sluka 0.7.7 on: its rows choose an action in a picker of their own (no list to copy), so the app's rows list what
 * Sluka's "With SlukaCC on" layout may do, from Sluka's own modules, in its words; and Sluka names the buttons itself
 * (Settings → Game controller → Controller), so the app's "Button names" step back and its rows go by Sluka's names.
 */
(() => {
  'use strict';
  if (globalThis.__slukaPadDesk) return;
  globalThis.__slukaPadDesk = true;
  const here = document.currentScript?.src || `${location.origin}/__sluka__/paddesk.js`;
  const BUTTONS = ['up', 'down', 'left', 'right', 'east', 'south', 'north', 'west', 'l', 'r', 'select', 'start', 'zl', 'zr', 'home'];
  const DESK = 'slukaDesktop';

  async function start() {
    const L = await import(new URL('padlayout.js', here).href);
    const rows = document.getElementById('padRows');
    const layouts = document.getElementById('padLayouts');
    const holdTabs = document.getElementById('padHoldTabs');
    const status = document.getElementById('padStatus');
    const reset = document.getElementById('padReset');
    if (!rows || !layouts || !holdTabs || !status || !chrome?.storage?.local) return;

    let stored = (await chrome.storage.local.get(L.STORE_KEY))[L.STORE_KEY] || {};
    // (Sluka 0.7.7 on names the buttons as the controller kind chosen in its settings: those names, read off its rows)
    const slukaNames = !!document.querySelector('input[name="padProfile"]');
    const rowName = (b) => {
      const span = rows.querySelector(`[data-button="${b}"] .pad-row-name`) || rows.querySelector(`[data-button="${b}"] span`);
      // (its name alone: not the notes Sluka puts beside it, "hold button, pressed alone", "Micro")
      const text = span ? [...span.childNodes].filter((n) => n.nodeType === 3).map((n) => n.data).join('') : '';
      return text.trim();
    };
    // (with Sluka 0.7.7 on, "sluka" -- as its own Controller choice names them, its two kinds -- unless a kind of
    // the app's own is chosen here: Xbox, Nintendo or PlayStation, which Sluka's choice does not have)
    const SLUKA_KIND = 'sluka';
    const namesKind = () => (slukaNames && (!stored.names || stored.names === SLUKA_KIND) ? SLUKA_KIND : L.namesOf(stored));
    const names = () => (namesKind() === SLUKA_KIND
      ? Object.fromEntries(BUTTONS.map((b) => [b, rowName(b) || L.NAME_SETS[L.DEFAULT_NAMES][b]]))
      : L.NAME_SETS[L.namesOf(stored)]);
    // The actions a row may have, where Sluka's rows have no list of them to copy (0.7.7 on): its "With SlukaCC on"
    // layout's, grouped and named as Sluka shows them.
    let picks = null;
    let nothing = 'Nothing';
    const choices = async () => {
      if (picks) return picks;
      try {
        const [C, A, I] = await Promise.all([import('/lib/pad-config.js'), import('/lib/actions.js'), import('/lib/i18n.js')]);
        const T = typeof I.T === 'function' ? I.T : (x) => x;
        nothing = T('Nothing') || nothing;
        const groups = typeof C.picksFor === 'function' ? C.picksFor('video') : [];
        picks = groups.map(([label, ids]) => [T(label), ids.map((id) => [id, T(typeof A.padLabel === 'function' ? A.padLabel(id, 'video') : id)])]);
      } catch {
        picks = [];
      }
      return picks;
    };
    const save = (patch) => {
      stored = { ...stored, ...patch };
      return chrome.storage.local.set({ [L.STORE_KEY]: stored });
    };

    // ---- the app's layout, a tab beside Sluka's
    const group = layouts.querySelector('input')?.name || 'padLayout';
    const seg = document.createElement('label');
    seg.className = 'seg';
    seg.innerHTML = `<input type="radio" name="${group}" value="${DESK}" />mpv and the bar`;
    layouts.append(seg);
    const mine = seg.querySelector('input');

    const own = document.createElement('div');
    own.className = 'keys pad-rows';
    own.id = 'slukaPadRows';
    own.hidden = true;
    rows.after(own);
    const hint = document.createElement('p');
    hint.className = 'hint sluka-pad-hint';
    hint.hidden = true;
    hint.textContent = 'Sluka Desktop\'s own: what the buttons do in mpv and on the floating subtitles over a game. ' +
      'Kept by the app, so an update of Sluka leaves it as it is; Sluka\'s other layouts are for its own pages.';
    own.before(hint);
    const back = document.createElement('button');
    back.type = 'button';
    back.className = 'pad-reset';
    back.id = 'slukaPadReset';
    back.textContent = 'Back to Sluka Desktop\'s layout';
    back.hidden = true;
    (reset || own).after(back);
    back.addEventListener('click', () => {
      const { names: kept } = stored;
      stored = kept ? { names: kept } : {};
      chrome.storage.local.set({ [L.STORE_KEY]: stored }).then(drawOwn);
    });

    const showing = () => mine.checked;
    let namesField = null;
    // (Sluka 0.7.7 on: its reset of the layout shown and its note on it are for its own layouts)
    const theirs = ['padResetLayout', 'padLayoutNote'].map((id) => document.getElementById(id)).filter(Boolean);
    function show() {
      const on = showing();
      rows.hidden = on;
      if (reset) reset.hidden = on;
      for (const node of theirs) {
        if (on) node.dataset.slukaHidden = node.hidden ? '1' : '0';
        node.hidden = on || node.dataset.slukaHidden === '1';
        if (!on) delete node.dataset.slukaHidden;
      }
      own.hidden = !on;
      hint.hidden = !on;
      back.hidden = !on;
      // (with Sluka 0.7.7 on, the names picker is for the app's tab: shown with it)
      if (namesField && slukaNames) namesField.hidden = !on;
      if (on) drawOwn();
    }
    // (on the group, not each choice: Sluka 0.7.7 may draw its choices after this, a moment later)
    layouts.addEventListener('change', (e) => { if (e.target?.name === mine.name) show(); });

    const holdTab = () => Number(holdTabs.querySelector('input:checked')?.value || 0);
    const holdOf = (slot) => document.getElementById(`padHold${slot}`)?.value || '';

    /** The app's rows: Sluka's own action lists, the app's choices. */
    function drawOwn() {
      if (!showing()) return;
      const template = rows.querySelector('select');
      if (!template && !picks) {
        choices().then(() => { if (picks) drawOwn(); });
        return;
      }
      const tab = holdTab();
      const key = tab ? `held${tab}` : 'video';
      const map = L.desktopMap(stored, key);
      const holder = tab ? holdOf(tab) : '';
      const holders = [holdOf(1), holdOf(2)].filter(Boolean);
      own.replaceChildren(...BUTTONS.map((button) => {
        const row = document.createElement('label');
        row.className = 'keyrow pad-row';
        row.dataset.button = button;
        if (rows.querySelector(`[data-button="${button}"][data-lit]`)) row.toggleAttribute('data-lit', true);
        const name = document.createElement('span');
        name.append(document.createTextNode(names()[button]));
        if (button === holder || (!tab && holders.includes(button))) {
          const note = document.createElement('em');
          note.className = 'pad-only';
          note.textContent = button === holder ? 'held' : 'hold button, pressed alone';
          name.append(' ', note);
        }
        const select = document.createElement('select');
        if (template) select.innerHTML = template.innerHTML;
        else {
          select.append(new Option(nothing, ''));
          for (const [label, ids] of picks || []) {
            const group = document.createElement('optgroup');
            group.label = label;
            for (const [id, text] of ids) group.append(new Option(text, id));
            select.append(group);
          }
        }
        // (an action the list does not have -- one of an older or newer Sluka's -- kept as it is, not lost)
        const value = button === holder ? '' : map[button] ?? '';
        if (value && ![...select.options].some((o) => o.value === value)) select.append(new Option(value, value));
        if (button === holder) {
          row.toggleAttribute('data-holder', true);
          select.disabled = true;
          select.value = '';
        } else select.value = map[button] ?? '';
        select.addEventListener('change', () => {
          const now = L.desktopMap(stored, key);
          now[button] = select.value;
          save({ [key]: now });
        });
        row.append(name, select);
        return row;
      }));
      // Sluka mode, the app's own (pad.py): View and Menu pressed together hand the controller to the floating
      // subtitles, and back to the game.  Not in any layout -- it is always there -- so named here, as a row of its own.
      if (!tab) {
        const n = names();
        const row = document.createElement('div');
        row.className = 'keyrow pad-row sluka-pad-chord';
        row.id = 'slukaPadChord';
        const name = document.createElement('span');
        name.textContent = `${n.select} + ${n.start}`;
        const note = document.createElement('em');
        note.className = 'pad-only';
        note.textContent = 'together';
        name.append(' ', note);
        const what = document.createElement('span');
        what.className = 'sluka-pad-chord-what';
        what.textContent = 'Sluka mode: the floating subtitles take the controller, or give it back to the game';
        what.title = 'Always this pair, pressed together (neither is sent on). The bar shows “🎮 Sluka mode” while it is on.';
        // (as wide as the rows' lists, and wrapping: Sluka's look, muted)
        Object.assign(what.style, { flex: '0 1 360px', maxWidth: '360px', whiteSpace: 'normal', textAlign: 'left',
          fontSize: '13px', lineHeight: '1.35', opacity: '.8', marginLeft: 'auto' });
        Object.assign(row.style, { display: 'flex', alignItems: 'center', gap: '12px' });
        row.append(name, what);
        own.append(row);
      }
    }

    // ---- the names the buttons go by
    const field = document.createElement('div');
    namesField = field;
    field.className = 'field sluka-pad-names';
    field.innerHTML = '<span class="label" id="slukaPadNamesLabel">Button names</span>' +
      '<div class="segmented" id="slukaPadNames" role="radiogroup" aria-labelledby="slukaPadNamesLabel">' +
      (slukaNames ? [[SLUKA_KIND, 'As Sluka’s Controller choice']] : []).concat(L.NAME_KINDS).map(([v, label]) => `<label class="seg"><input type="radio" name="slukaPadNames" value="${v}" />${label}</label>`).join('') +
      '</div>';
    // Tried by hand, on Windows: said where the controller is set up.
    const tested = document.createElement('p');
    tested.className = 'hint sluka-pad-tested';
    tested.id = 'slukaPadTested';
    tested.textContent = '✅ Tested with an 8BitDo Ultimate 2 (X-input mode), in mpv and over a Steam game.';
    field.append(tested);
    status.before(field);
    // (with Sluka 0.7.7 on: for the app's tab alone -- Sluka's own tabs keep its own Controller choice's names)
    if (slukaNames) {
      const hint = document.createElement('p');
      hint.className = 'hint';
      hint.id = 'slukaPadNamesHint';
      hint.textContent = 'For the “mpv and the bar” tab. Sluka’s own Controller choice has 8BitDo and Xbox; '
        + 'PlayStation and Nintendo names are here.';
      field.querySelector('.segmented').after(hint);
      field.hidden = !showing();
    }
    const pickNames = () => {
      for (const input of field.querySelectorAll('input')) input.checked = input.value === namesKind();
    };
    pickNames();
    for (const input of field.querySelectorAll('input')) {
      input.addEventListener('change', () => {
        if (!input.checked) return;
        save({ names: input.value }).then(() => {
          relabel();
          drawOwn();
        });
      });
    }

    /** Sluka's own labels (lib/pad.js BUTTON_LABELS), as English has them, for its status line. */
    const SLUKA = L.NAME_SETS.nintendo;
    const SLUKA_OWN = { zl: 'L2', zr: 'R2', l: 'L', r: 'R', home: 'Home' };
    const slukaName = (b) => SLUKA_OWN[b] || SLUKA[b];
    let busy = false;
    function relabel() {
      if (busy || slukaNames) return;
      busy = true;
      try {
        const n = names();
        for (const row of rows.querySelectorAll('[data-button]')) {
          const text = row.querySelector('span')?.firstChild;
          if (text?.nodeType === 3 && text.data !== n[row.dataset.button]) text.data = n[row.dataset.button];
        }
        for (const slot of [1, 2]) {
          const select = document.getElementById(`padHold${slot}`);
          for (const option of select?.options || []) if (n[option.value] && option.text !== n[option.value]) option.text = n[option.value];
          const button = holdOf(slot);
          const label = holdTabs.querySelector(`[data-hold-tab="${slot}"] [data-hold-name]`);
          if (label && button && label.textContent !== `Holding ${n[button]}`) label.textContent = `Holding ${n[button]}`;
        }
        // "R held: press another…", "B (bottom): Sluka hears it." -- in English; another language's are left as they are.
        let line = status.textContent;
        for (const b of BUTTONS) {
          const was = slukaName(b);
          if (was !== n[b] && (line.startsWith(`${was}:`) || line.startsWith(`${was} held`))) line = n[b] + line.slice(was.length);
        }
        if (line !== status.textContent) status.textContent = line;
      } finally {
        busy = false;
      }
    }

    // Sluka's tab drawn again (a hold pressed on the controller, a hold button changed, a row lit): the names, and
    // the app's rows with it.
    new MutationObserver(() => {
      relabel();
      if (showing()) drawOwn();
    }).observe(rows, { childList: true, subtree: true, attributes: true, attributeFilter: ['data-lit'] });
    new MutationObserver(relabel).observe(status, { childList: true, characterData: true, subtree: true });
    new MutationObserver(() => {
      relabel();
      if (showing()) drawOwn();
    }).observe(holdTabs, { subtree: true, childList: true, characterData: true, attributes: true });
    for (const input of holdTabs.querySelectorAll('input')) input.addEventListener('change', () => setTimeout(drawOwn));
    for (const slot of [1, 2]) document.getElementById(`padHold${slot}`)?.addEventListener('change', () => setTimeout(drawOwn, 50));

    chrome.storage.onChanged?.addListener?.((changes, area) => {
      if (area && area !== 'local') return;
      if (!(L.STORE_KEY in changes)) return;
      stored = changes[L.STORE_KEY].newValue || {};
      pickNames();
      relabel();
      drawOwn();
    });
    relabel();
    globalThis.__slukaPadDeskReady = true;
  }

  const go = () => start().catch((e) => console.error('Sluka Desktop: the controller tab', e));
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', go, { once: true });
  else go();
})();
