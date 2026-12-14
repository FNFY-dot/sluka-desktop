// SPDX-License-Identifier: LicenseRef-Sluka
// Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
/*
 * A theme pack's talk display (0.23.0), on the word panel over games (theme-pack.js): the app's own code for what a
 * pack of Sluka Theme Studio's says in its pack.json `talk` -- the pack's own script for it is never run.
 *
 * A round button at her feet.  Pressed, the word and its meanings go and only she stays, with the things you can say
 * to her; choose one and she answers with a line written for it (one of several by dice, never the same twice
 * running), with the face given it, her mouth moving, its voice if it has one, and an animation of hers if one was
 * chosen; {read}, {learned} and {cards} in a line are today's numbers in the panel's language.  Pressed again, or the
 * panel closed, the word is back.
 *
 * Two displays, as the pack has it:
 *   - the small one: her standing figure stays beside the word's place, what is said in bubbles over the things to
 *     say, as buttons;
 *   - the large one (a pose of hers on the studio's wider canvas, `talk.her`): the panel grows, she stands big in its
 *     middle -- drawn by this page from pictures decoded beforehand, her face, eyes and mouth over her -- the things
 *     to say float under her in an arc, four at a time ("more…", a branch's own and "main topics" besides), typed in
 *     once they have landed; what she says is typed into a box of her own beside her head.
 * Between the word and the display, where the theme has bars for it (--n-wipe-switch, --n-wipe-end): she leaves her
 * pose and disappears, three sets of bars cross the panel, it changes behind them, they part like claws, and she
 * appears again.  The class names are the pack's CSS's (talk.src.css): its look is the pack's own.
 *
 * And (0.23.0, the studio's newer packs): lines of her own as the large display opens and before it closes, one after
 * another, each with its voice (a click goes on to the next); every line's Japanese twin, an EN | JP switch for them
 * (kept); her voices as loud as the theme and the line say; up to three pictures of the theme's round her (behind her,
 * or in front), moving, seen while she idles; she mirrored; the bars closing over her as she disappears.
 */

const ICON = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path fill="currentColor" '
  + 'd="M5 4.5h14A2.5 2.5 0 0 1 21.5 7v8a2.5 2.5 0 0 1-2.5 2.5h-6.2L8 21v-3.5H5A2.5 2.5 0 0 1 2.5 15V7A2.5 2.5 0 0 1 5 4.5z"/></svg>';
const BACK = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path fill="none" stroke="currentColor" '
  + 'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M14.5 5.5 8 12l6.5 6.5"/></svg>';
/** Her room and her picture, made larger together while you talk (the small display, "Her size" over 100 %). */
const SCALED = ['--n-col', '--n-body-w', '--n-body-y', '--n-banner'];
/** What the panel's CSS takes her face, eyes and mouth from while she answers (the small display). */
const SPOKEN = ['--n-face', '--n-open', '--n-shut', '--n-speak', '--n-speak-n', '--n-move'];
const AT_ONCE = 4;
const TYPE_MS = { option: 22, her: 34 };

const el = (tag, cls, text) => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text != null) node.textContent = text;
  return node;
};
const still = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
/** Where the reader's choice of language for her lines is kept (the same name as the studio's preview keeps it by). */
const LANG_KEY = 'sluka-talk-lang';
const MOVES = ['snap', 'menace', 'rise'];
const text = (v) => (typeof v === 'string' ? v : '');
const per = (fps) => 1000 / Math.max(4, Math.min(60, Number(fps) || 12));

export class Talk {
  /**
   * @param data    pack.json's `talk`
   * @param pack    the ThemePack: its frames (decoded pictures), its animations, today's numbers, its base address
   */
  constructor(data, pack) {
    this.data = data;
    this.pack = pack;
    this.her = data.her && typeof data.her === 'object' && typeof data.her.body === 'string' ? data.her : null;
    this.anims = this.her && Array.isArray(this.her.anims) ? this.her.anims.filter((a) => a && Array.isArray(a.frames) && a.frames.length) : [];
    this.panels = new WeakMap();
    this.look = data.look && typeof data.look === 'object' ? data.look : {};
    this.lang = 'en';
    try {
      if (localStorage.getItem(LANG_KEY) === 'ja') this.lang = 'ja';
    } catch { /* no storage here: English */ }
    // Her large display's pictures at rest, kept decoded; the first frames of her animations too.
    if (this.her) {
      for (const f of [this.her.body, this.her.blink, ...Object.values(this.her.faces || {}), ...Object.values(this.her.talk || {})]) {
        if (typeof f === 'string' && f) pack.frames.keep(f);
      }
      for (const a of this.anims) a.frames.slice(0, 3).forEach((f) => pack.frames.want(f));
    }
  }

  /** A line's text (key: 'text', 'ask', 'greeting') in the language chosen: its Japanese twin where it has one. */
  T(o, key) {
    return (this.lang === 'ja' && text(o?.[`${key}Ja`])) || text(o?.[key]);
  }

  /** A line's voice in the language chosen; a Japanese line without one is not read out in English. */
  voiceOf(line) {
    if (this.lang === 'ja') return text(line?.voiceJa) || (text(line?.textJa) ? '' : text(line?.voice));
    return text(line?.voice);
  }

  /** Whether any line has a Japanese twin (the EN | JP switch is there only then). */
  hasJa() {
    const d = this.data;
    const options = [...this.options('main'), ...(Array.isArray(d.sets) ? d.sets : []).flatMap((x) => (Array.isArray(x?.options) ? x.options : []))];
    return !!text(d.greetingJa) || options.some((o) => text(o?.askJa) || (Array.isArray(o?.answers) && o.answers.some((a) => text(a?.textJa))))
      || [...this.lineSets('openings'), ...this.lineSets('leavings')].flat().some((l) => text(l?.textJa));
  }

  /** Her lines for opening or closing the display: sets of lines, each a list said one after another. */
  lineSets(kind) {
    const all = this.data[kind];
    return (Array.isArray(all) ? all : []).map((set) => (Array.isArray(set) ? set.filter((l) => l && typeof l === 'object') : []));
  }

  /** One of those sets, by dice: not the one of last time. */
  oneOf(p, kind) {
    const all = this.lineSets(kind).filter((set) => set.some((l) => this.T(l, 'text')));
    if (!all.length) return null;
    p.lastSet ??= {};
    let i = Math.floor(Math.random() * all.length);
    if (all.length > 1 && i === p.lastSet[kind]) i = (i + 1 + Math.floor(Math.random() * (all.length - 1))) % all.length;
    p.lastSet[kind] = i;
    return all[i];
  }

  static of(data) {
    return data && typeof data === 'object' && Array.isArray(data.options) && data.options.some((o) => o && typeof o.ask === 'string');
  }

  of(panel) {
    let p = this.panels.get(panel);
    if (!p) this.panels.set(panel, (p = { last: {}, timer: 0, audio: null, kept: null, stage: null, wiping: false, turn: -1 }));
    return p;
  }

  options(id = 'main') {
    const sets = Array.isArray(this.data.sets) ? this.data.sets : [];
    const list = id === 'main' ? this.data.options : sets.find((s) => s && s.id === id)?.options;
    return (Array.isArray(list) ? list : this.data.options).filter((o) => o && typeof o.ask === 'string');
  }

  // ---- on the panel

  /** The button and the display, on a panel that has them not (made anew by the page, say). */
  dress(panel) {
    if (panel.querySelector(':scope > .n-talk-key') && panel.querySelector(':scope > .n-talk-box')) return;
    const p = this.of(panel);
    if (panel.classList.contains('n-talk')) this.close(panel);
    panel.querySelectorAll(':scope > .n-talk-key, :scope > .n-talk-box, :scope > .n-talk-over').forEach((n) => n.remove());
    const key = el('button', 'n-talk-key');
    key.type = 'button';
    key.innerHTML = ICON;
    key.title = 'Talk with her';
    key.setAttribute('aria-label', 'Talk with her');
    key.setAttribute('aria-pressed', 'false');
    key.dataset.side = this.data.side === 'right' ? 'right' : 'left';
    if (typeof this.data.style === 'string' && this.data.style) key.dataset.style = this.data.style;
    key.addEventListener('click', (e) => {
      e.stopPropagation();
      const go = () => this.wipe(panel, () => (panel.classList.contains('n-talk') ? this.close(panel) : this.open(panel)));
      // Leaving the large display: some lines of her own first, if she has any for it (pressed again: on to the next).
      const st = p.stage;
      if (st && panel.classList.contains('n-big') && !p.wiping) {
        if (st.leaving) return void st.skip?.();
        const lines = this.oneOf(p, 'leavings');
        if (lines) {
          st.leaving = true;
          for (const stop of st.typing) stop();
          st.typing = [];
          this.sayLines(panel, lines, () => {
            const said = panel.querySelector(':scope > .n-talk-box > .n-her-say');
            if (said) said.hidden = true;
            go();
          });
          return;
        }
      }
      go();
    });
    const box = el('div', 'n-talk-box');
    box.hidden = true;
    const look = this.look;
    box.dataset.open = ['fade', 'slide', 'pop'].includes(look.open) ? look.open : 'slide';
    box.dataset.ambient = ['none', 'glow', 'drift'].includes(look.ambient) ? look.ambient : 'none';
    if (this.her) {
      box.classList.add('n-stage');
      const her = el('div', 'n-her');
      her.style.aspectRatio = `${Number(this.her.w) || 896} / ${Number(this.her.h) || 1152}`;
      const canvas = el('canvas', 'n-her-figure');
      canvas.setAttribute('aria-hidden', 'true');
      canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:block;';
      her.append(canvas);
      const said = el('div', 'n-her-say');
      said.hidden = true;
      said.setAttribute('aria-live', 'polite');
      said.append(el('b', ''));
      // Round her: up to three pictures of the theme's (an aura, symbols), seen while she idles; one marked to lie in
      // front of her goes into a second such layer, over her and under what she says.  Mirrored with her: where they
      // are, not the pictures.
      const behind = el('div', 'n-behind');
      const front = el('div', 'n-behind n-front');
      const mirrored = this.data.mirror === true;
      const pics = (Array.isArray(look.behind) ? look.behind : []).slice(0, 3);
      pics.forEach((b, i) => {
        const file = this.file(b?.file);
        if (!file) return;
        const pic = document.createElement('img');
        pic.alt = '';
        pic.decoding = 'async';
        pic.draggable = false;
        pic.src = `${this.pack.state.base}voice/${file}`;
        pic.dataset.move = MOVES.includes(b.move) ? b.move : 'snap';
        pic.dataset.n = String(i);
        const x = Number(b.x) || 0;
        pic.style.left = `${mirrored ? 100 - x : x}%`;
        pic.style.top = `${Number(b.y) || 0}%`;
        pic.style.width = `${Number(b.size) || 10}%`;
        pic.style.setProperty('--n-i', String(i));
        pic.addEventListener('error', () => pic.remove());
        (b.front ? front : behind).append(pic);
      });
      box.classList.toggle('n-mirrored', mirrored);
      // Two languages: EN | JP, a pill in two halves (there only when a line has a Japanese twin).
      const pill = el('div', 'n-lang');
      pill.hidden = true;
      for (const [code, label] of [['en', 'EN'], ['ja', 'JP']]) {
        const b = el('button', '', label);
        b.type = 'button';
        b.dataset.lang = code;
        b.addEventListener('click', (e) => {
          e.stopPropagation();
          if (this.lang === code) return;
          this.lang = code;
          try {
            localStorage.setItem(LANG_KEY, code);
          } catch { /* kept for this page only */ }
          for (const x of pill.children) x.setAttribute('aria-pressed', String(x.dataset.lang === this.lang));
          // What can be said now, in that language; what she is saying stays as she said it.
          const st = p.stage;
          if (st?.phase === 'opts') this.showSet(panel, st.set, st.page);
        });
        pill.append(b);
      }
      box.append(behind, her, front, said, el('div', 'n-opts'), pill);
      // She has said it: anything pressed takes her box away and brings the main topics back (lines of her own: on
      // to the next).
      box.addEventListener('click', (e) => {
        e.stopPropagation();
        const st = p.stage;
        if (st?.skip) return void st.skip();
        if (st?.phase !== 'answered') return;
        said.hidden = true;
        st.face = '';
        this.showSet(panel, 'main');
      });
    } else {
      const log = el('div', 'n-talk-log');
      log.setAttribute('aria-live', 'polite');
      const asks = el('div', 'n-talk-asks');
      for (const option of this.options('main')) {
        const b = el('button', 'n-talk-ask', option.ask);
        b.type = 'button';
        b.addEventListener('click', (e) => {
          e.stopPropagation();
          this.answer(panel, option);
        });
        asks.append(b);
      }
      box.append(log, asks);
    }
    panel.append(key, box, el('div', 'n-talk-over'));
  }

  remove(panel) {
    this.close(panel);
    panel.querySelectorAll(':scope > .n-talk-key, :scope > .n-talk-box, :scope > .n-talk-over, :scope > .n-talk-wipe').forEach((n) => n.remove());
    panel.classList.remove('n-gone', 'n-wiping', 'n-wiped');
  }

  /** The panel closed: the word again, at once, for the next time. */
  hidden(panel) {
    const p = this.panels.get(panel);
    if (!p) return;
    if (panel.classList.contains('n-talk')) this.close(panel);
    panel.querySelector(':scope > .n-talk-wipe')?.remove();
    p.appearsUntil = 0;
    panel.classList.remove('n-gone', 'n-wiping', 'n-wiped');
    p.wiping = false;
    clearTimeout(p.wipeTimer);
  }

  // ---- today's numbers

  async filled(text) {
    if (!/\{(read|learned|cards)\}/.test(text)) return text;
    let s = {};
    try {
      s = (await this.pack.today()) || {};
    } catch {
      s = {};
    }
    return text.replace(/\{(read|learned|cards)\}/g, (_, k) => (Number.isFinite(Number(s[k])) && s[k] !== '' && s[k] != null
      ? Number(s[k]).toLocaleString() : '–'));
  }

  /** One of an option's answers: by dice, never the one it gave last (where it has more than one). */
  pick(p, option) {
    const all = (Array.isArray(option.answers) ? option.answers : []).filter((a) => a && (typeof a.text === 'string' || typeof a.textJa === 'string'));
    if (!all.length) return null;
    let i = Math.floor(Math.random() * all.length);
    if (all.length > 1 && i === p.last[option.id]) i = (i + 1 + Math.floor(Math.random() * (all.length - 1))) % all.length;
    p.last[option.id] = i;
    return all[i];
  }

  /** A file of the pack's voice folder, as a line or the look names it ('' for anything else). */
  file(name) {
    const f = text(name).replace(/^\.?\/+/, '');
    return f && !f.split('/').some((part) => part === '..' || part === '') ? f : '';
  }

  /** Her voice for a line, playing (as loud as the theme sets her, look.volume, and the line its part of that, vol;
   * both percent); the one before it stops.  `file`: the voice to play, by default the line's in the language chosen. */
  voice(p, line, file = this.voiceOf(line)) {
    if (p.audio) {
      p.audio.pause();
      p.audio = null;
    }
    const name = this.file(file);
    if (!name) return null;
    const audio = new Audio(`${this.pack.state.base}voice/${name}`);
    audio.slukaLine = line;
    audio.volume = this.loudness(line);
    p.audio = audio;
    audio.play().catch(() => audio.dispatchEvent(new Event('error')));
    return audio;
  }

  loudness(line) {
    const pct = (v) => (v == null || v === '' || !Number.isFinite(Number(v)) ? 100 : Number(v));
    return Math.min(1, Math.max(0, (pct(this.look.volume) / 100) * (pct(line?.vol) / 100)));
  }

  // ---- the small display

  say(panel, cls, text) {
    const log = panel.querySelector(':scope > .n-talk-box > .n-talk-log');
    if (!log) return;
    log.append(el('div', `n-talk-line ${cls}`, text));
    while (log.children.length > 8) log.firstChild.remove();
    log.scrollTop = log.scrollHeight;
  }

  quiet(panel) {
    const p = this.of(panel);
    clearTimeout(p.timer);
    p.timer = 0;
    for (const v of SPOKEN) panel.style.removeProperty(v);
    if (p.audio) {
      p.audio.pause();
      p.audio = null;
    }
  }

  async answer(panel, option) {
    const p = this.of(panel);
    const a = this.pick(p, option);
    if (!a) return;
    this.say(panel, 'n-talk-me', option.ask);
    const text = await this.filled(a.text);
    if (!panel.classList.contains('n-talk')) return;
    this.quiet(panel);
    if (text) this.say(panel, 'n-talk-her', text);
    // Her face and her mouth, as when she says a line of the theme's own.
    const face = typeof option.face === 'string' && /^[a-z-]+$/.test(option.face) ? option.face : 'neutral';
    const flaps = Math.max(1, Math.min(10, Math.round([...text].length / 9)));
    const st = panel.style;
    st.setProperty('--n-face', `var(--n-face-${face})`);
    st.setProperty('--n-open', `var(--n-talk-${face}, none)`);
    st.setProperty('--n-shut', face === 'neutral' ? 'var(--n-blink, none)' : 'none');
    st.setProperty('--n-move', `n-move-${face}`);
    p.turn = (p.turn + 1) % 3;
    st.setProperty('--n-speak', `n-speak-${p.turn}`);
    st.setProperty('--n-speak-n', String(flaps));
    if (typeof option.play === 'string' && option.play) panel.dataset.nPlay = option.play;
    let ms = flaps * 720 + 1800;
    const audio = this.voice(p, a, a.voice);
    if (audio) {
      audio.addEventListener('ended', () => { if (p.audio === audio) this.quiet(panel); });
      ms = Math.max(ms, 30000);
    }
    p.timer = setTimeout(() => this.quiet(panel), ms);
  }

  // ---- the large display

  /** Text typed into `node` a letter at a time, its whole length holding the box's size from the start. */
  typed(node, text, ms, then) {
    node.textContent = '';
    const on = el('span', 'n-on');
    const off = el('span', 'n-off', text);
    node.append(on, off);
    const letters = [...text];
    if (still()) {
      on.textContent = text;
      off.textContent = '';
      then?.();
      return () => {};
    }
    let i = 0;
    const id = setInterval(() => {
      i = Math.min(letters.length, i + 1);
      on.textContent = letters.slice(0, i).join('');
      off.textContent = letters.slice(i).join('');
      if (i >= letters.length) {
        clearInterval(id);
        then?.();
      }
    }, ms);
    return () => {
      clearInterval(id);
      on.textContent = text;
      off.textContent = '';
    };
  }

  /** The things to say of one set, four at a time, in an arc under her: the boxes land, then their words are typed. */
  showSet(panel, id, page = 0) {
    const st = this.of(panel).stage;
    const opts = panel.querySelector(':scope > .n-talk-box > .n-opts');
    if (!st || !opts) return;
    const all = this.options(id);
    const pages = Math.max(1, Math.ceil(all.length / AT_ONCE));
    Object.assign(st, { set: id, page: page % pages, phase: 'opts' });
    const ja = this.lang === 'ja';
    const items = all.slice(st.page * AT_ONCE, st.page * AT_ONCE + AT_ONCE).map((o) => ({ text: this.T(o, 'ask'), go: () => this.choose(panel, o) }));
    if (pages > 1) items.push({ text: ja ? 'もっと…' : 'more…', kind: 'more', go: () => this.showSet(panel, id, st.page + 1) });
    if (id !== 'main') items.push({ text: ja ? 'メインの話題' : 'main topics', kind: 'back', go: () => this.showSet(panel, 'main') });
    for (const stop of st.typing) stop();
    st.typing = [];
    opts.textContent = '';
    opts.classList.remove('n-away');
    const n = items.length;
    items.forEach((item, k) => {
      const b = el('button', `n-opt${item.kind ? ` n-opt-${item.kind}` : ''}`);
      b.type = 'button';
      // Along an arc that is lowest in the middle; with more than three, every other one a row higher.
      const t = (k + 0.5) / n;
      const raised = n > 3 && k % 2 === 1;
      b.style.setProperty('--x', `${(13 + 74 * t).toFixed(1)}%`);
      b.style.setProperty('--y', `${Math.round(16 + 34 * (2 * t - 1) ** 2 + (raised ? 74 : 0))}px`);
      b.style.setProperty('--tilt', `${((k * 37) % 9) - 4}deg`);
      b.style.setProperty('--k', String(k));
      b.dataset.shape = String((k + st.page) % 4);
      const words = el('b', '');
      words.append(el('span', 'n-off', item.text));
      b.append(words);
      b.addEventListener('click', (e) => {
        e.stopPropagation();
        if (st.phase === 'opts') item.go();
      });
      opts.append(b);
      const wait = setTimeout(() => st.typing.push(this.typed(words, item.text, TYPE_MS.option)), 260 + k * 90);
      st.typing.push(() => clearTimeout(wait));
    });
  }

  /** She says something in her own box beside her head; your boxes fly off under the display meanwhile. */
  herSays(panel, text, face, then) {
    const st = this.of(panel).stage;
    const box = panel.querySelector(':scope > .n-talk-box');
    const said = box?.querySelector(':scope > .n-her-say');
    if (!st || !said) return;
    box.querySelector(':scope > .n-opts')?.classList.add('n-away');
    st.phase = 'talking';
    said.hidden = false;
    said.classList.remove('n-in');
    void said.offsetWidth;
    said.classList.add('n-in');
    const now = performance.now();
    st.face = typeof face === 'string' && face ? face : 'neutral';
    st.said = [now + 150, now + 150 + [...text].length * TYPE_MS.her];
    st.stop?.();
    st.stop = this.typed(said.querySelector('b'), text, TYPE_MS.her, () => {
      st.phase = then;
      st.said = [0, 0];
    });
  }

  async choose(panel, option) {
    const p = this.of(panel);
    const st = p.stage;
    // A branch: other things to say, no answer.
    const sets = Array.isArray(this.data.sets) ? this.data.sets : [];
    if (option.goto && sets.some((s) => s && s.id === option.goto)) return this.showSet(panel, option.goto);
    const a = this.pick(p, option);
    if (!a) return;
    st.phase = 'talking';
    const words = await this.filled(this.T(a, 'text'));
    if (!panel.classList.contains('n-talk') || p.stage !== st) return;
    if (p.audio) {
      p.audio.pause();
      p.audio = null;
    }
    const clip = typeof option.play === 'string' && option.play && this.anims.find((x) => x.name === option.play);
    if (clip) this.clip(st, clip);
    this.herSays(panel, words, option.face, 'answered');
    this.voice(p, a);
  }

  /**
   * She says some lines by herself, one after another: each with its voice, the next when the voice has ended (without
   * one, or one that cannot play: a moment after it is typed out).  A click goes on to the next.  Then `then`.
   */
  sayLines(panel, lines, then) {
    const p = this.of(panel);
    const st = p.stage;
    const list = (lines || []).filter((l) => this.T(l, 'text'));
    let i = -1;
    let timer = 0;
    const next = () => {
      clearTimeout(timer);
      if (p.audio) {
        p.audio.pause();
        p.audio = null;
      }
      if (p.stage !== st || !panel.classList.contains('n-big')) return;
      i += 1;
      if (i >= list.length) {
        st.skip = null;
        then();
        return;
      }
      const mine = i;
      const words = this.T(list[i], 'text');
      const after = (ms) => {
        clearTimeout(timer);
        timer = setTimeout(() => { if (i === mine && p.stage === st) next(); }, ms);
      };
      this.herSays(panel, words, 'neutral', 'line');
      const read = [...words].length * (TYPE_MS.her + 45) + 1600;
      const audio = this.voice(p, list[i]);
      if (!audio) {
        after(read);
        return;
      }
      audio.addEventListener('ended', () => { if (p.audio === audio) after(350); });
      audio.addEventListener('error', () => { if (p.audio === audio) after(read); });
      after(45000);
    };
    st.skip = next;
    next();
  }

  clip(st, anim, loop = false) {
    st.clip = { frames: anim.frames, i: -1, at: performance.now(), ms: per(anim.fps), loop };
    anim.frames.slice(0, 6).forEach((f) => this.pack.frames.want(f));
  }

  /** Her picture of the moment, in the large display: a frame of an animation of hers, or her figure with her face,
   * her eyes and her mouth over it.  Every frame decoded before it is drawn; none skipped. */
  stage(panel, now) {
    const her = this.her;
    const st = this.of(panel).stage;
    const canvas = panel.querySelector(':scope > .n-talk-box > .n-her > .n-her-figure');
    if (!her || !st || !canvas) return;
    const frames = this.pack.frames;
    // Idling (at rest, or in an animation of hers that runs without pause): the theme's pictures round her are seen.
    const idle = !st.clip || st.clip.loop ? '1' : '';
    const box = canvas.parentNode.parentNode;
    if (box.dataset.idle !== idle) box.dataset.idle = idle;
    let layers = null;
    if (st.clip) {
      const c = st.clip;
      if (now >= c.at && c.i + 1 < c.frames.length && frames.ready(c.frames[c.i + 1])) {
        c.i += 1;
        c.at = c.at + c.ms < now ? now : c.at + c.ms;
        c.frames.slice(c.i + 1, c.i + 7).forEach((f) => frames.want(f));
      } else if (now >= c.at && c.i + 1 >= c.frames.length) {
        st.clip = null;
      }
      if (st.clip && c.i >= 0) layers = [c.frames[c.i]];
      else if (st.clip) layers = st.drawn ? null : [her.body];
    }
    if (!layers && !st.clip) {
      // Her animations that play by themselves: without pause (on while she talks too: her idle never stops), or every
      // so many seconds (those wait for her to finish).
      {
        const due = this.anims.find((a) => a.name !== 'Appearing' && a.name !== 'Disappearing'
          && (a.when === 'loop' || (st.phase !== 'talking' && a.when === 'timer'
            && now - (st.done[a.id] ?? st.opened) > (Number(a.seconds) || 12) * 1000)));
        if (due) {
          st.done[due.id] = now + due.frames.length * per(due.fps);
          this.clip(st, due, due.when === 'loop');
          return this.stage(panel, now);
        }
        // (the next one decoded before it is due)
        for (const a of this.anims) if (a.when === 'loop' || a.when === 'timer') a.frames.slice(0, 3).forEach((f) => frames.want(f));
      }
      const talking = now >= st.said[0] && now < st.said[1];
      const faces = her.faces || {};
      const f = talking || st.phase === 'answered' ? st.face || 'neutral' : 'neutral';
      const face = faces[f] || faces.neutral || '';
      const open = talking && (now - st.said[0]) % 190 < 110 ? (her.talk || {})[faces[f] ? f : 'neutral'] || '' : '';
      let shut = '';
      if (f === 'neutral' && her.blink && now >= st.blink) {
        shut = her.blink;
        if (now > st.blink + 130) {
          st.blink = now + 2600 + Math.random() * 4200;
          shut = '';
        }
      }
      layers = [her.body, face, shut, open].filter(Boolean);
    }
    if (!layers) return;
    // Drawn only once every picture of it is decoded: what was drawn stays until then.
    const bitmaps = layers.map((f) => frames.bitmap(f));
    if (bitmaps.some((b, i) => !b && !frames.ready(layers[i]))) return;
    const r = canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const W = Math.max(1, Math.round(canvas.offsetWidth * dpr));
    const H = Math.max(1, Math.round(canvas.offsetHeight * dpr));
    const key = `${layers.join('|')}|${W}x${H}`;
    if (key === st.drawn || !r.width) return;
    st.drawn = key;
    if (canvas.width !== W) canvas.width = W;
    if (canvas.height !== H) canvas.height = H;
    const g = canvas.getContext('2d');
    g.clearRect(0, 0, W, H);
    g.imageSmoothingEnabled = true;
    g.imageSmoothingQuality = 'high';
    for (const b of bitmaps) if (b) g.drawImage(b, 0, 0, W, H);
    canvas.dataset.frame = layers[0];
  }

  // ---- opening and closing

  open(panel) {
    if (panel.classList.contains('n-talk')) return;
    const p = this.of(panel);
    const box = panel.querySelector(':scope > .n-talk-box');
    const key = panel.querySelector(':scope > .n-talk-key');
    if (!box || !key) return;
    const look = this.look;
    p.kept = {};
    if (this.her) {
      const now = performance.now();
      p.stage = { set: 'main', page: 0, phase: 'talking', face: '', said: [0, 0], clip: null, done: {}, opened: now,
        blink: now + 2500, typing: [], stop: null, drawn: '' };
      panel.style.setProperty('--n-talk-w', `${Math.round((720 * (Number(look.size) || 100)) / 100)}px`);
      panel.style.setProperty('--n-her-h', `${Number(look.fit) || 112}%`);
      panel.classList.add('n-talk', 'n-big');
      box.hidden = false;
      box.querySelector(':scope > .n-opts').textContent = '';
      box.querySelector(':scope > .n-her-say').hidden = true;
      const appearing = this.anims.find((a) => a.name === 'Appearing');
      if (appearing) this.clip(p.stage, appearing);
      // Without an "Appearing" of her own she comes out of the dark (the theme's CSS: faded in, dim at first).
      box.querySelector(':scope > .n-her')?.classList.toggle('n-arrive', !appearing);
      const st = p.stage;
      // Her greeting, then the main topics.
      const greet = () => {
        const hello = this.T(this.data, 'greeting');
        if (!hello) {
          this.showSet(panel, 'main');
          return;
        }
        this.herSays(panel, hello, 'neutral', 'greeted');
        const wait = setInterval(() => {
          if (p.stage !== st || !panel.classList.contains('n-talk')) return clearInterval(wait);
          if (st.phase === 'greeted') {
            clearInterval(wait);
            this.showSet(panel, 'main');
          }
        }, 120);
      };
      // Before it, some lines of her own, if she has any: once the bars have parted and she is there.
      const lines = this.oneOf(p, 'openings');
      if (lines) {
        st.phase = 'line';
        const since = performance.now();
        const begin = setInterval(() => {
          if (p.stage !== st || !panel.classList.contains('n-talk')) return clearInterval(begin);
          if ((panel.classList.contains('n-wiping') || panel.classList.contains('n-gone')) && performance.now() - since < 6000) return;
          clearInterval(begin);
          setTimeout(() => { if (p.stage === st) this.sayLines(panel, lines, greet); }, 500);
        }, 100);
      } else greet();
      const pill = box.querySelector(':scope > .n-lang');
      if (pill) {
        pill.hidden = !this.hasJa();
        for (const b of pill.children) b.setAttribute('aria-pressed', String(b.dataset.lang === this.lang));
      }
    } else {
      // Her size in this display: her room and her picture, larger together.
      const k = (Number(look.size) || 100) / 100;
      if (k > 1) {
        const cs = getComputedStyle(panel);
        for (const v of SCALED) {
          const m = /^(-?[\d.]+)px$/.exec(cs.getPropertyValue(v).trim());
          if (!m || !Number(m[1])) continue;
          p.kept[v] = panel.style.getPropertyValue(v);
          panel.style.setProperty(v, `${Math.round(Number(m[1]) * k)}px`);
        }
      }
      panel.classList.add('n-talk');
      box.hidden = false;
      box.querySelector(':scope > .n-talk-log').textContent = '';
      if (text(this.data.greeting)) this.say(panel, 'n-talk-her', this.data.greeting);
    }
    key.setAttribute('aria-pressed', 'true');
    key.setAttribute('aria-label', 'Back to the word');
    key.title = 'Back to the word';
    key.innerHTML = BACK;
  }

  close(panel) {
    if (!panel.classList.contains('n-talk')) return;
    const p = this.of(panel);
    this.quiet(panel);
    for (const [v, was] of Object.entries(p.kept || {})) {
      if (was) panel.style.setProperty(v, was);
      else panel.style.removeProperty(v);
    }
    p.kept = null;
    for (const stop of p.stage?.typing || []) stop();
    p.stage?.stop?.();
    if (p.stage) p.stage.skip = null;
    p.stage = null;
    panel.style.removeProperty('--n-talk-w');
    panel.style.removeProperty('--n-her-h');
    panel.classList.remove('n-talk', 'n-big');
    delete panel.dataset.nPlay;
    const box = panel.querySelector(':scope > .n-talk-box');
    if (box) box.hidden = true;
    const key = panel.querySelector(':scope > .n-talk-key');
    if (key) {
      key.setAttribute('aria-pressed', 'false');
      key.setAttribute('aria-label', 'Talk with her');
      key.title = 'Talk with her';
      key.innerHTML = ICON;
    }
  }

  /** How long a chain of her animations lasts, in ms (as the player plays it: "@leave", "@enter", or a name). */
  lasts(panel, chain) {
    const seq = this.pack.sequences;
    if (!seq) return 0;
    const pose = this.pack.posed(panel);
    const here = seq.poses[pose] || seq.poses.main;
    if (!here) return 0;
    let ms = 0;
    for (const name of chain.split('>')) {
      if (name === '@leave' || name === '@enter') {
        const list = here[name.slice(1)];
        ms += (Array.isArray(list) ? list.length : 0) * per(here.speeds?.[name.slice(1)] || seq.fps);
      } else if (name === '@leave-fast') {
        // (her pose's leaving in a hurry: twice as fast, three times when it lasts longer than a second and a half)
        const n = Array.isArray(here.leave) ? here.leave.length : 0;
        const fps = Math.max(4, Math.min(60, Number(here.speeds?.leave) || Number(seq.fps) || 12));
        ms += n * per(fps * (n / fps > 1.5 ? 3 : 2));
      } else {
        const s = (here.states || []).find((x) => x?.name === name) || (seq.poses.main?.states || []).find((x) => x?.name === name);
        ms += Array.isArray(s?.frames) ? s.frames.length * per(s.fps || seq.fps) : 0;
      }
    }
    return Math.round(ms);
  }

  /**
   * The change between the word and the display: with the theme's bars for it, she goes (her pose's leaving, then
   * "Disappearing"; in the large display its own "Disappearing"), the bars cover the panel, it changes behind them,
   * they part, and she comes back ("Appearing", then her pose's entering).  Without them, or for a reader who asked
   * for less motion: at once.
   */
  wipe(panel, change) {
    const p = this.of(panel);
    if (p.wiping) return;
    const cs = getComputedStyle(panel);
    const at = Number(cs.getPropertyValue('--n-wipe-switch')) || 0;
    const end = Number(cs.getPropertyValue('--n-wipe-end')) || 0;
    if (!at || !end || still()) {
      change();
      return;
    }
    p.wiping = true;
    const back = panel.classList.contains('n-talk');
    let going = 0;
    const bye = back && p.stage && this.anims.find((a) => a.name === 'Disappearing');
    if (bye) {
      this.clip(p.stage, bye);
      going = Math.round(bye.frames.length * per(bye.fps));
    } else if (!back) {
      // She goes first, the same way from any pose: its leaving (in a hurry), then her "Disappearing".  Held in a pose
      // after she was clicked: that pose's way out first.  Pressed again while she is still appearing: from her
      // appearing straight into her disappearing.  An animation of her own that plays now ends in a hurry first.
      const holds = this.pack.holds(panel);
      const appearing = performance.now() < (p.appearsUntil || 0);
      const chain = holds || (appearing && this.lasts(panel, 'Disappearing')) ? 'Disappearing' : '@leave-fast>Disappearing';
      const urgent = !holds && chain === 'Disappearing';
      p.appearsUntil = 0;
      going = this.lasts(panel, chain);
      const first = holds || (urgent ? 0 : this.pack.left(panel));
      if (going) {
        panel.dataset.nPlay = holds ? '@exit>Disappearing' : urgent ? '!Disappearing' : `@finish>${chain}`;
        going += first;
      }
    }
    // Leaving the large display, the bars close over her while she still plays her leaving: they start early enough to
    // have closed as it ends, and she is taken away only once they have (the theme says how long: look.closing, s).
    const closing = Number(this.look.closing);
    const over = bye ? Math.max(0, Math.min(going, Math.round(1000 * (Number.isFinite(closing) ? closing : 1)))) : 0;
    const later = (ms, job) => {
      p.wipeTimer = setTimeout(() => {
        if (!p.wiping) return;
        job();
      }, ms);
    };
    // (a moment before her last frame ends, so that she is not seen at rest between).  Going in, her player is waited
    // for: the bars come once it shows her disappearing's last frame, however long its frames took to come.
    const whenGone = (job) => {
      if (!going) {
        later(0, job);
        return;
      }
      if (back) {
        // Leaving the large display: the bars start once what is left of her disappearing, as it really plays, is as
        // long as the theme gives them to close over her (or a moment before its end, without that).
        const st = p.stage;
        const lead = over || 30;
        const deadline = performance.now() + going + 2500;
        const check = () => {
          if (!p.wiping) return;
          const c = st?.clip;
          const left = c && c.frames === bye.frames ? (c.frames.length - 1 - Math.max(0, c.i)) * c.ms : 0;
          if (left <= lead || p.stage !== st || performance.now() > deadline) job();
          else p.wipeTimer = setTimeout(check, 8);
        };
        later(Math.max(0, going - lead - 250), check);
        return;
      }
      const deadline = performance.now() + going + 2500;
      const check = () => {
        if (!p.wiping) return;
        if (this.pack.ending(panel) || performance.now() > deadline) job();
        else p.wipeTimer = setTimeout(check, 8);
      };
      later(Math.max(0, going - 250), check);
    };
    whenGone(() => {
      if (!over) panel.classList.add('n-gone');
      const cover = el('div', `n-talk-wipe${back ? ' back' : ''}${over ? ' over' : ''}`);
      if (over) {
        // Black comes behind the bars as her leaving ends (it ends dark itself), and she is taken away then.
        cover.style.setProperty('--n-black-at', `${Math.max(0, over - 300)}ms`);
        setTimeout(() => { if (p.wiping) panel.classList.add('n-gone'); }, over);
      }
      panel.append(cover);
      // As many bars in a set as fill it (a set is larger than the panel: the theme's CSS says by how much).
      const probe = el('div', 'n-set');
      cover.append(probe);
      const style = getComputedStyle(cover);
      const pitch = (parseFloat(style.getPropertyValue('--n-thick')) || 13) + (parseFloat(style.getPropertyValue('--n-gap')) || 5);
      const count = Math.max(6, Math.min(90, Math.ceil(probe.offsetHeight / pitch)));
      probe.remove();
      for (let s = 0; s < 3; s++) {
        const set = el('div', 'n-set');
        for (let i = 0; i < count; i++) {
          const bar = el('div', 'n-bar');
          bar.style.setProperty('--n-i', String(i));
          set.append(bar);
        }
        cover.append(set);
      }
      panel.classList.add('n-wiping');
      later(at, () => {
        panel.classList.add('n-gone');
        change();
        panel.classList.add('n-wiped');
        setTimeout(() => {
          if (!p.wiping) return;
          // Back at the word: her "Appearing" from its first frame, then the entering of the pose she is in; she is
          // let show once it has begun (not at rest for a moment before it).
          const appear = back ? this.lasts(panel, 'Appearing>@enter') : 0;
          if (appear) {
            panel.dataset.nPlay = 'Appearing>@enter';
            p.appearsUntil = performance.now() + appear + 300;
          }
          const since = performance.now();
          const show = () => {
            if (appear && !panel.classList.contains('n-playing') && performance.now() - since < 1500) {
              setTimeout(show, 30);
              return;
            }
            panel.classList.remove('n-gone');
          };
          setTimeout(show, 60);
        }, Math.max(0, end - at - 420));
        setTimeout(() => {
          panel.classList.remove('n-wiping', 'n-wiped');
          cover.remove();
          p.wiping = false;
        }, end - at);
      });
    });
  }
}
