// SPDX-License-Identifier: LicenseRef-Sluka
// Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
/*
 * A theme pack on the word panels (0.23.0, themes.py): the floating
 * subtitles' (bar.js) and Sluka Vision's (vision.js).
 *
 * A pack -- the kind Sluka Theme Studio exports -- is a popup style with its
 * pictures as files beside it, and, in its pack.json, its character's
 * animations: for each pose she takes, the frames of her entering it and
 * leaving it and of what she does while she stays (now and then, without
 * pause, or when asked by name).  Its CSS says which pose she is to be in
 * (--n-pose, from what the panel shows and what the pointer is on); this
 * plays the frames in between: the pose she was in leaves, to its end, then
 * the pose asked for by then enters, then she rests in it, her state
 * animations when they are due.  While frames play her face layers wait
 * (.n-playing).  A pack's own scripts are never run: this is the app's own
 * code, reading what pack.json says.
 *
 * Nothing pauses and nothing blinks: every file of the pack is fetched once, as
 * soon as it is put in (the app serves them to be kept); her figure is drawn by
 * this page on a canvas of its own laid exactly where the theme's CSS puts it
 * (the panel's ::before: its box, its movements, its mask), each frame from a
 * picture decoded beforehand, a few ahead of the one shown -- never a picture
 * the web engine would still have to decode as it draws, which shows nothing
 * for a moment.  A frame not decoded yet is waited for (the one before it
 * stays), never skipped nor shown blank.  Her faces, blink and mouth stay the
 * CSS's, over her at rest.
 *
 * The page keeps the pack's CSS to its card and panel (@scope, as for a popup
 * style), and while a pack is on, Sluka's own popup style is not laid under
 * it: a pack is a whole theme.
 */

import { Talk } from './theme-talk.js';

const STATE = 'theme/state';
/** Frames decoded ahead of the one shown. */
const AHEAD = 6;
/** Frames of each animation decoded as soon as the pack is in, so that each starts at once. */
const PRIMED = 3;
/** Files fetched at once while the pack is first taken in. */
const FETCHING = 4;
/** A frame waited for longer than this is let go of (it will not come: a file missing from the pack). */
const GIVE_UP_MS = 1500;

const clampFps = (fps, fallback) => Math.max(4, Math.min(60, Number(fps) || Number(fallback) || 12));
/** The quickest a frame can follow another: the screen's own rate. */
const FASTEST_MS = 1000 / 60;
/** How much faster what is left of an animation goes when it is to end in a hurry (0.23.0): twice, three times when more
 * than a second and a half of it is left. */
const hurry = (n, ms) => Math.max(FASTEST_MS, ms / (n * ms > 1500 ? 3 : 2));

/**
 * Near her standing straight (where every pose's entering begins and its leaving ends) she passes quickly, as the
 * studio's packs have it (0.23.0): of an entering or leaving of 8 frames or more, the quarter nearest that point has
 * every other frame left out.  Done once, to the pack's own sequences.
 */
function quickened(seq) {
  if (!seq || seq.quickened) return seq;
  for (const pose of Object.values(seq.poses)) {
    if (!pose || typeof pose !== 'object') continue;
    if (Array.isArray(pose.enter) && pose.enter.length >= 8) {
      const n = pose.enter.length;
      pose.enter = pose.enter.filter((_, i) => i >= n / 4 || i % 2 === 0);
    }
    if (Array.isArray(pose.leave) && pose.leave.length >= 8) {
      const n = pose.leave.length;
      pose.leave = pose.leave.filter((_, i) => i < n - n / 4 || (n - 1 - i) % 2 === 0);
    }
  }
  seq.quickened = true;
  return seq;
}

/** The frames of a pack, decoded (into bitmaps, off the page's thread) when wanted and let go of when not. */
class Frames {
  constructor(base) {
    this.base = base;
    this.held = new Map();
    this.kept = new Set();
  }

  url(file) {
    return `${this.base}${file}`;
  }

  /** The frame, its decoding asked for if it was not. */
  want(file) {
    let got = this.held.get(file);
    if (!got) {
      got = { bitmap: null, failed: false, asked: performance.now(), used: performance.now() };
      this.held.set(file, got);
      fetch(this.url(file))
        .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status)))))
        .then((blob) => createImageBitmap(blob))
        .then((bitmap) => {
          if (this.held.get(file) === got) got.bitmap = bitmap;
          else bitmap.close();
        })
        .catch(() => { got.failed = true; });
    }
    got.used = performance.now();
    return got;
  }

  bitmap(file) {
    return this.want(file).bitmap;
  }

  /** Whether it can be shown now: decoded, or not to be had (the frame before stays), or waited for too long. */
  ready(file) {
    const got = this.want(file);
    return !!got.bitmap || got.failed || performance.now() - got.asked > GIVE_UP_MS;
  }

  keep(file) {
    this.kept.add(file);
    this.want(file);
  }

  /** Frames not shown for a while, and not kept, are let go of. */
  trim(now = performance.now()) {
    for (const [file, got] of this.held) {
      if (this.kept.has(file) || now - got.used <= 6000) continue;
      got.bitmap?.close();
      this.held.delete(file);
    }
  }

  close() {
    for (const got of this.held.values()) got.bitmap?.close();
    this.held.clear();
  }
}

/** A length of the CSS's, as computed ("50%", "12px", "calc(100% - 10px)"): its part of the room left, and its pixels. */
function lengthOf(text) {
  const out = { pct: 0, px: 0 };
  const t = String(text || '').trim();
  if (!t || t === 'auto') return null;
  const body = t.startsWith('calc(') ? t.slice(5, -1) : t;
  const terms = body.replace(/\s+([+-])\s+/g, ' $1').split(' ').filter(Boolean);
  for (const term of terms) {
    const m = term.match(/^([+-]?[\d.]+(?:e[+-]?\d+)?)(%|px)?$/i);
    if (!m) return null;
    if (m[2] === '%') out.pct += Number(m[1]) / 100;
    else out.px += Number(m[1]);
  }
  return out;
}

/** The first of a computed list (background-size, background-position): commas inside brackets kept. */
function firstOf(list) {
  let depth = 0;
  const text = String(list || '');
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (c === '(') depth++;
    else if (c === ')') depth--;
    else if (c === ',' && depth === 0) return text.slice(0, i).trim();
  }
  return text.trim();
}

function partsOf(value) {
  const parts = [];
  let depth = 0;
  let word = '';
  for (const c of String(value || '')) {
    if (c === '(') depth++;
    if (c === ')') depth--;
    if (c === ' ' && depth === 0) {
      if (word) parts.push(word);
      word = '';
    } else word += c;
  }
  if (word) parts.push(word);
  return parts;
}

/**
 * The pack, for one page.
 *   pack = new ThemePack({ api, elements: () => [panel, card], onChange })
 *   pack.refresh()            -- on start, and each time the app says the pack changed
 *   pack.active               -- a pack is on
 *   pack.overhang(node)       -- how far the theme draws past the node's box: [left, top, right, bottom]
 */
export class ThemePack {
  constructor({ api, elements, onChange, scope, today, sheetIn, origin, rebase, trouble }) {
    this.api = api;
    /** Where the pack's sheet goes: the page's head, or (Anki's review screen) Sluka's popup's own shadow root. */
    this.sheetIn = sheetIn || (() => document.head);
    /** The app's own address, where the page is not the app's (Anki's): the pack's files are fetched from it. */
    this.origin = origin || '';
    // (a page that reads the pack from somewhere else than the app's address -- Anki's, from its add-on: its CSS's
    // addresses turned to there; and what goes wrong on the way said, where the page has a log)
    this.rebase = typeof rebase === 'function' ? rebase : null;
    this.trouble = typeof trouble === 'function' ? trouble : () => {};
    /** Today's numbers in the panel's language, for her talk display's answers: { read, learned, cards }. */
    this.today = today || (async () => ({}));
    this.talk = null;
    this.elements = elements;
    this.onChange = onChange || (() => {});
    this.scope = scope || ((css) => css);
    this.state = { on: false };
    this.active = false;
    this.sheet = null;
    this.sequences = null;
    this.frames = null;
    this.looks = new WeakMap();
    this.running = false;
    this.asking = 0;
    this.tick = this.tick.bind(this);
    this.watch = new MutationObserver(() => this.wake());
    /** The panels whose clicks on her are listened to (she plays her animation for it, 0.23.0). */
    this.listened = new WeakSet();
  }

  async refresh() {
    const mine = ++this.asking;
    let state;
    try {
      state = await this.api(STATE, {});
    } catch (err) {
      this.trouble(`the app was not asked which pack is on: ${err && err.message ? err.message : err}`);
      return;
    }
    if (mine !== this.asking) return;
    if (!state || !state.on || typeof state.base !== 'string') {
      if (this.active || this.sheet) this.off();
      return;
    }
    if (this.active && this.state.rev === state.rev) return;
    let css = '';
    let pack = {};
    try {
      const [c, p] = await Promise.all([
        fetch(`${state.base}theme.css`).then((r) => {
          if (!r.ok) throw new Error(`its CSS: ${r.status}`);
          return r.text();
        }),
        fetch(`${state.base}pack.json`).then((r) => (r.ok ? r.json() : {})).catch(() => ({})),
      ]);
      css = c;
      pack = p && typeof p === 'object' ? p : {};
    } catch (err) {
      this.trouble(`the pack's files were not read from ${state.base}: ${err && err.message ? err.message : err}`);
      return;
    }
    if (mine !== this.asking) return;
    this.on(state, css, pack);
  }

  on(state, css, pack) {
    this.stop();
    this.state = state;
    this.active = true;
    if (!this.sheet) {
      this.sheet = document.createElement('style');
      this.sheet.id = 'pack-style';
    }
    // The pack's CSS kept to the card and the panel; with it, the one rule a pack's player stands for.
    if (this.rebase) css = this.rebase(css, state);
    else if (this.origin) css = css.split('url("/__sluka__/theme/').join(`url("${this.origin}/__sluka__/theme/`);
    const own = '.panel.n-playing::after { background-image: none !important; }\n'
      // (her figure drawn by this page, theme-pack.js: the CSS's own picture of her is not drawn under it)
      + '.panel.n-drawn { --n-body: none !important; }\n'
      + '.panel > .n-figure { position: absolute; display: block; margin: 0; padding: 0; border: 0; pointer-events: none; }\n'
      // (her standing figure stays beside the small talk display, as the CSS's own picture of her would)
      + '.panel.n-talk:not(.n-big) > .n-figure.n-figure.n-figure.n-figure.n-figure.n-figure { display: block !important; }';
    this.sheet.textContent = this.scope(`${css}\n${own}`);
    this.place();
    const seq = pack.sequences;
    this.sequences = seq && typeof seq === 'object' && seq.poses && typeof seq.poses === 'object' ? quickened(seq) : null;
    this.frames?.close();
    this.frames = new Frames(state.base);
    this.fetchAll(state.base, pack);
    if (this.sequences) this.prime();
    // Her talk display (theme-talk.js), where the pack has one: the app's own code for what pack.json says.
    for (const node of this.elements()) if (node && this.talk) this.talk.remove(node);
    this.talk = Talk.of(pack.talk) ? new Talk(pack.talk, this) : null;
    this.observe();
    this.onChange(true);
    this.wake();
  }

  /** The sheet where it goes, last there (so that its rules win, as a popup style's do). */
  place() {
    const where = this.active && this.sheet ? this.sheetIn() : null;
    if (where && where.lastElementChild !== this.sheet) where.append(this.sheet);
  }

  observe() {
    this.watch.disconnect();
    for (const node of this.elements()) {
      if (node) this.watch.observe(node, { attributes: true, attributeFilter: ['hidden', 'class', 'data-show', 'data-preview', 'data-small'] });
    }
  }

  /** The panel is there now (Sluka's popup, made when a word is first pointed at): the pack on it. */
  attach() {
    if (!this.active) return;
    this.place();
    this.observe();
    this.wake();
  }

  off() {
    this.stop();
    this.watch.disconnect();
    this.active = false;
    this.state = { on: false };
    this.sequences = null;
    const talk = this.talk;
    this.talk = null;
    this.frames?.close();
    this.frames = null;
    this.sheet?.remove();
    for (const node of this.elements()) {
      if (!node) continue;
      talk?.remove(node);
      this.rest(node);
      node.classList.remove('n-drawn');
      node.querySelector(':scope > .n-figure')?.remove();
      this.looks.delete(node);
    }
    this.onChange(false);
  }

  /** Every file the pack has, fetched once (kept by the browser: the app serves them to be kept), a few at a time. */
  fetchAll(base, pack) {
    const files = new Set();
    const poses = this.sequences?.poses || {};
    for (const pose of Object.values(poses)) {
      if (!pose || typeof pose !== 'object') continue;
      if (typeof pose.rest === 'string') files.add(pose.rest);
      for (const list of [pose.enter, pose.leave]) if (Array.isArray(list)) list.forEach((f) => typeof f === 'string' && files.add(f));
      for (const s of Array.isArray(pose.states) ? pose.states : []) (Array.isArray(s?.frames) ? s.frames : []).forEach((f) => typeof f === 'string' && files.add(f));
    }
    const queue = [...files];
    const rev = this.state.rev;
    const next = () => {
      if (this.state.rev !== rev) return;
      const file = queue.shift();
      if (!file) return;
      fetch(`${base}${file}`, { priority: 'low' }).then((r) => r.blob()).catch(() => {}).finally(next);
    };
    for (let i = 0; i < FETCHING; i++) next();
  }

  /** The first frames of every animation, and every pose at rest, decoded now: each starts at once. */
  prime() {
    for (const pose of Object.values(this.sequences.poses)) {
      if (!pose || typeof pose !== 'object') continue;
      if (typeof pose.rest === 'string') this.frames.keep(pose.rest);
      const lists = [pose.enter, pose.leave, ...(Array.isArray(pose.states) ? pose.states.map((s) => s?.frames) : [])];
      for (const list of lists) if (Array.isArray(list)) list.slice(0, PRIMED).forEach((f) => typeof f === 'string' && this.frames.keep(f));
    }
  }

  // ---- the player

  wake() {
    if (this.running || !(this.sequences || this.talk)) return;
    this.running = true;
    requestAnimationFrame(this.tick);
  }

  stop() {
    this.running = false;
  }

  tick(now) {
    if (!this.running || !(this.sequences || this.talk)) return;
    let busy = false;
    for (const node of this.elements()) if (node && this.step(node, now)) busy = true;
    if (now - (this.trimmed || 0) > 2000) {
      this.trimmed = now;
      this.frames?.trim();
    }
    if (busy) requestAnimationFrame(this.tick);
    else this.running = false;
  }

  /** Whether the theme's player works on the node now: a panel, shown -- the app's, its card as the panel's preview, or
   * Sluka's popup, opened on a word, as its hover preview (0.23.0) or small (0.23.0: the pack's CSS says whether she is
   * drawn there). */
  shown(node) {
    return !node.hidden && node.isConnected && node.classList.contains('panel')
      && (node.hasAttribute('data-show') || !!node.querySelector(':scope > .ph'));
  }

  asked(node) {
    const name = getComputedStyle(node).getPropertyValue('--n-pose').trim().replace(/^n-pose-/, '');
    return this.sequences?.poses[name] ? name : 'main';
  }

  /** The pose the panel's CSS asks her to be in. */
  posed(node) {
    return this.asked(node);
  }

  per(fps) {
    return 1000 / clampFps(fps, this.sequences.fps);
  }

  /** One frame of one panel's player, and her figure drawn as it is now; whether the panel is shown (and so looked at
   * again next frame: what the pointer is on can change the pose asked for at any moment). */
  step(node, now) {
    let p = this.looks.get(node);
    if (!this.shown(node)) {
      if (p && !p.away) {
        p.away = true;
        p.clip = null;
        p.queue = [];
        this.rest(node);
        this.talk?.hidden(node);
        // (shown as a preview: her figure the CSS's own again)
        node.classList.remove('n-drawn');
        if (p.canvas) p.canvas.hidden = true;
        p.drawn = '';
      }
      return false;
    }
    if (!p) this.looks.set(node, (p = { away: true }));
    // Her talk display on the panel opened on a word; not on a preview (nothing can be pressed there), nor a small popup.
    if (node.hasAttribute('data-preview') || node.hasAttribute('data-small')) {
      if (this.talk && node.querySelector(':scope > .n-talk-key')) this.talk.remove(node);
    } else {
      this.talk?.dress(node);
    }
    if (this.sequences) {
      if (!this.listened.has(node)) {
        this.listened.add(node);
        node.addEventListener('click', (e) => this.touched(node, e));
      }
      this.move(node, p, now);
      this.draw(node, p);
    } else if (p.away) {
      p.away = false;
      node.style.setProperty('--n-seed', String(Math.floor(Math.random() * 36)));
    }
    if (node.classList.contains('n-big')) this.talk?.stage(node, now);
    return true;
  }

  move(node, p, now) {
    const poses = this.sequences.poses;
    if (p.away) {
      // Opened: in the pose she is to take, at rest; her "Appearing" first where the pack says so (not in a preview).
      Object.assign(p, { away: false, shown: this.asked(node), since: now, clip: null, then: null, done: {}, body: '',
        drawn: '', held: null, clicked: null, say: '', quiet: 0, moved: false, chain: null });
      node.style.setProperty('--n-seed', String(Math.floor(Math.random() * 36)));
      const intro = (poses.main?.states || []).find((s) => s?.name === 'Appearing' && s.when === 'open' && s.frames?.length);
      if (intro && !node.hasAttribute('data-preview')) node.dataset.nPlay = 'Appearing>@enter';
    }
    const want = this.asked(node);
    // Held in another pose after an animation she was clicked for (0.23.0): its last frame stays until a pose of
    // another kind is due or something is asked for; then that pose's way out, and what is due.
    if (p.held && !p.clip) {
      if (want === p.shown && !node.dataset.nPlay) {
        p.body = p.held.frame;
        node.classList.add('n-playing');
        return true;
      }
      const out = this.wayOut(poses[p.held.pose]);
      p.held = null;
      if (node.dataset.nPlay) this.start(p, out.frames, out.fps, now, null);
      else this.start(p, out.frames, out.fps, now, (t) => this.enter(node, p, t));
    }
    // She has something to say (the theme's CSS starts her mouth: --n-say): her own animations wait while her mouth
    // moves, three seconds at most.
    const say = this.saying(node);
    if (say !== p.say) {
      p.say = say;
      if (say) p.quiet = now + this.talkMs(node);
    }
    const asked = node.dataset.nPlay || '';
    if (p.clip) {
      // Asked to finish what she is doing first ("@finish", on the way to the talk display): an animation of her own
      // that plays runs to its end in a hurry, then what was asked for.
      if (p.clip.state && asked.startsWith('@finish')) {
        const c = p.clip;
        const rest = c.frames.slice(c.i + 1);
        p.clip = rest.length ? { frames: rest, i: -1, at: now, ms: hurry(rest.length, c.ms), state: false } : null;
        p.then = null;
      }
      // One of her own gives way to a change of pose, to what is asked for, and (not one she was clicked for) to her
      // talking; anything asked for with "!" before it, at once.
      if (p.clip?.state && (want !== p.shown || asked || (p.clip.state === true && (p.clicked || now < p.quiet)))) this.drop(p);
      if (p.clip && asked.startsWith('!')) this.drop(p);
    }
    if (p.clip) {
      if (this.play(node, p, now)) {
        if (!p.clip.state) p.moved = true;
        return true;
      }
      p.clip = null;
      const then = p.then;
      p.then = null;
      then?.(now);
      if (p.clip || p.held) return this.move(node, p, now);
    }
    if (want !== p.shown) {
      // The pose she is in leaves, to its end; then the pose asked for by then enters.
      const from = poses[p.shown];
      this.start(p, from?.leave, from?.speeds?.leave, now, (t) => this.enter(node, p, t));
      if (p.clip) return this.play(node, p, now) || true;
    }
    // At rest: the theme's own picture and faces again (arrived while she has something to say: her mouth first).
    if (p.moved) {
      p.moved = false;
      if (p.say) p.quiet = now + this.talkMs(node);
    }
    this.rest(node, p);
    if (node.dataset.nPlay) {
      // Asked for by name ("Nod"), or several in a row ("@leave>Disappearing"): @leave and @enter are the pose's own,
      // @leave-fast its leaving in a hurry; "!" before it: at once (above).  Names it does not know are passed over.
      const here = poses[p.shown];
      const clips = node.dataset.nPlay.replace(/^!/, '').split('>').map((name) => {
        if (name === '@leave' || name === '@enter') return { frames: here?.[name.slice(1)], fps: here?.speeds?.[name.slice(1)] };
        if (name === '@leave-fast') {
          const frames = Array.isArray(here?.leave) ? here.leave : [];
          const fps = clampFps(here?.speeds?.leave, this.sequences.fps);
          return { frames, fps: fps * (frames.length / fps > 1.5 ? 3 : 2) };
        }
        const s = (here?.states || []).find((x) => x?.name === name) || (poses.main?.states || []).find((x) => x?.name === name);
        if (s) p.done[s.id] = now + (s.frames?.length || 0) * this.per(s.fps);
        return { frames: s?.frames, fps: s?.fps };
      }).filter((c) => Array.isArray(c.frames) && c.frames.length);
      delete node.dataset.nPlay;
      p.chain = clips;
      const next = (t) => {
        const c = clips.shift();
        if (c) this.start(p, c.frames, c.fps, t, next);
      };
      next(now);
      if (p.clip) return this.play(node, p, now) || true;
    }
    if (p.clicked) {
      // Clicked: the animation of hers for it (after which she may stay in another pose: its last frame held).
      const s = p.clicked;
      p.clicked = null;
      this.start(p, s.frames, s.fps, now, () => {
        if (typeof s.then === 'string' && poses[s.then]) p.held = { frame: s.frames[s.frames.length - 1], pose: s.then };
      }, 'click');
      if (p.clip) return this.play(node, p, now) || true;
    }
    // Her state animations, when they are due (only when asked for, or when she is clicked: not these).
    for (const s of poses[p.shown]?.states || []) {
      if (!s || !Array.isArray(s.frames) || !s.frames.length || s.when === 'ask' || s.when === 'open' || s.when === 'click') continue;
      if (now < p.quiet) break;
      const last = p.done[s.id];
      const due = s.when === 'loop'
        || (s.when === 'once' ? last == null && now - p.since > 400 : now - (last ?? p.since) > (Number(s.seconds) || 12) * 1000);
      if (due) {
        p.done[s.id] = now + s.frames.length * this.per(s.fps);
        this.start(p, s.frames, s.fps, now, null, true);
        return this.play(node, p, now) || true;
      }
      // (decoded a little before it is due, so that it starts at once)
      s.frames.slice(0, PRIMED).forEach((f) => this.frames.want(f));
    }
    return true;
  }

  /** The pose asked for by now enters; she arrives in it at its end. */
  enter(node, p, now) {
    const to = this.asked(node);
    const pose = this.sequences.poses[to];
    this.start(p, pose?.enter, pose?.speeds?.enter, now, (t) => this.arrive(p, to, t));
  }

  drop(p) {
    p.clip = null;
    p.then = null;
    p.chain = null;
  }

  /** What she says now, as the theme's CSS has it ('' when nothing): a change starts her mouth. */
  saying(node) {
    const cs = getComputedStyle(node);
    const say = cs.getPropertyValue('--n-say').trim();
    return say && say !== 'none' ? `${say}|${cs.getPropertyValue('--n-speak').trim()}` : '';
  }

  /** How long her mouth moves for what she says now: three seconds at most. */
  talkMs(node) {
    return Math.min(3000, 250 + 720 * (Number(getComputedStyle(node).getPropertyValue('--n-speak-n')) || 1));
  }

  /** A pose's way out: its leaving; without one, its animation named exit… or leav…, or its first. */
  wayOut(pose) {
    if (Array.isArray(pose?.leave) && pose.leave.length) return { frames: pose.leave, fps: pose.speeds?.leave };
    const states = Array.isArray(pose?.states) ? pose.states : [];
    const s = states.find((x) => /^(exit|leav)/i.test(x?.name || '')) || states[0];
    return { frames: Array.isArray(s?.frames) ? s.frames : [], fps: s?.fps };
  }

  /** Held in another pose after she was clicked: how long its way out lasts, ms (0: she is not).  The talk display asks. */
  holds(node) {
    const p = this.looks.get(node);
    if (!this.sequences || !p?.held) return 0;
    const out = this.wayOut(this.sequences.poses[p.held.pose]);
    return Math.round(out.frames.length * this.per(out.fps));
  }

  /** How long an animation of her own that plays now would take to finish in a hurry, ms.  The talk display asks. */
  left(node) {
    const p = this.looks.get(node);
    if (!p?.clip?.state) return 0;
    const n = p.clip.frames.length - Math.max(0, p.clip.i + 1);
    return Math.round(n * hurry(n, p.clip.ms));
  }

  /** Whether what she was asked to play is at its end: its last frame shown (or nothing playing, nothing asked for).
   * The talk display waits for this before its bars cover her, so that none of her disappearing is cut short. */
  ending(node) {
    const p = this.looks.get(node);
    if (!this.sequences || !p || p.away || node.dataset.nPlay) return !this.sequences || !p || p.away;
    if (!p.clip) return true;
    return p.clip.i >= p.clip.frames.length - 1 && !(p.chain && p.chain.length);
  }

  /** Clicked on herself (the panel where nothing else is: her figure is drawn under clicks): the animation of the pose
   * she is in that is set to play then, the next one each time if it has several.  Not while she changes pose or plays
   * what was asked for, nor in the talk display. */
  touched(node, e) {
    const p = this.looks.get(node);
    if (!this.sequences || !p || p.away || p.held || e.target !== node || node.classList.contains('n-talk')) return;
    if (p.clip && p.clip.state !== true) return;
    const mine = (this.sequences.poses[p.shown]?.states || []).filter((s) => s?.when === 'click' && Array.isArray(s.frames) && s.frames.length);
    if (!mine.length) return;
    p.turn = ((p.turn ?? -1) + 1) % mine.length;
    p.clicked = mine[p.turn];
    mine[p.turn].frames.slice(0, AHEAD).forEach((f) => this.frames.want(f));
    this.wake();
  }

  /** A clip to play from now (an animation of her own: `state`, true; one she was clicked for: 'click'); without
   * frames, what follows it at once. */
  start(p, frames, fps, now, then, state = false) {
    if (!Array.isArray(frames) || !frames.length) {
      p.clip = null;
      p.then = null;
      then?.(now);
      return;
    }
    p.clip = { frames, i: -1, at: now, ms: this.per(fps), state };
    p.then = then;
    for (const f of frames.slice(0, AHEAD)) this.frames.want(f);
  }

  /** The clip's frame for now, shown; false once it is over.  Never a frame skipped (one frame at most each time the
   * screen is drawn, a clip behind its time catching up a frame a draw) nor shown before it is decoded. */
  play(node, p, now) {
    const c = p.clip;
    const frames = c.frames;
    if (now >= c.at) {
      const next = c.i + 1;
      if (next >= frames.length) {
        // The last frame stayed its time: the clip is over.
        return false;
      }
      if (this.frames.ready(frames[next])) {
        c.i = next;
        // (late by more than a frame: the next one on the next draw, not all at once)
        c.at = c.at + c.ms < now ? now : c.at + c.ms;
        for (const f of frames.slice(next + 1, next + 1 + AHEAD)) this.frames.want(f);
      }
      // (not decoded yet: the frame before stays, and this one is asked for again on the next draw)
    }
    if (c.i >= 0) {
      p.body = frames[c.i];
      node.classList.add('n-playing');
    }
    return true;
  }

  // ---- her figure

  /** Her figure as it is now -- the clip's frame, or her pose at rest -- on the canvas laid where the CSS draws her. */
  draw(node, p) {
    let canvas = p.canvas;
    if (!canvas) {
      canvas = p.canvas = document.createElement('canvas');
      canvas.className = 'n-figure';
      canvas.setAttribute('aria-hidden', 'true');
      p.geometry = '';
    }
    if (canvas.parentNode !== node) node.prepend(canvas);
    if (!node.classList.contains('n-drawn')) node.classList.add('n-drawn');
    const file = p.body || this.sequences.poses[p.shown]?.rest || this.sequences.poses.main?.rest;
    const s = getComputedStyle(node, '::before');
    if (s.content === 'none' || s.content === 'normal' || s.display === 'none' || typeof file !== 'string') {
      canvas.hidden = true;
      return;
    }
    canvas.hidden = false;
    // Her box, and what moves it (her breathing, her start, her side), as the CSS has them now.
    const look = [s.left, s.top, s.width, s.height, s.transform, s.transformOrigin, s.translate, s.rotate, s.scale,
      s.opacity, s.filter, s.maskImage || s.webkitMaskImage, s.visibility].join('|');
    const box = { w: parseFloat(s.width) || 0, h: parseFloat(s.height) || 0 };
    if (look !== p.look) {
      p.look = look;
      const c = canvas.style;
      c.left = s.left;
      c.top = s.top;
      c.width = s.width;
      c.height = s.height;
      c.transform = s.transform;
      c.transformOrigin = s.transformOrigin;
      c.translate = s.translate;
      c.rotate = s.rotate;
      c.scale = s.scale;
      c.opacity = s.opacity;
      c.filter = s.filter;
      c.visibility = s.visibility;
      const mask = s.maskImage && s.maskImage !== 'none' ? s.maskImage : s.webkitMaskImage;
      c.maskImage = mask || 'none';
      c.webkitMaskImage = mask || 'none';
    }
    const bitmap = this.frames.bitmap(file);
    if (!bitmap) return;  // (not decoded yet: what is drawn stays)
    const dpr = window.devicePixelRatio || 1;
    const place = [file, box.w, box.h, dpr, firstOf(s.backgroundSize), firstOf(s.backgroundPosition)].join('|');
    if (place === p.drawn) return;
    p.drawn = place;
    const W = Math.max(1, Math.round(box.w * dpr));
    const H = Math.max(1, Math.round(box.h * dpr));
    if (canvas.width !== W) canvas.width = W;
    if (canvas.height !== H) canvas.height = H;
    const g = canvas.getContext('2d');
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, W, H);
    // background-size and -position of her layer (the first): as the CSS would lay the picture in the box.
    const iw = bitmap.width;
    const ih = bitmap.height;
    const [sw, sh] = partsOf(firstOf(s.backgroundSize));
    let dw;
    let dh;
    if (sw === 'contain' || sw === 'cover') {
      const k = (sw === 'contain' ? Math.min : Math.max)(box.w / iw, box.h / ih);
      dw = iw * k;
      dh = ih * k;
    } else {
      const lw = lengthOf(sw);
      const lh = lengthOf(sh);
      dw = lw ? lw.pct * box.w + lw.px : null;
      dh = lh ? lh.pct * box.h + lh.px : null;
      if (dw == null && dh == null) {
        dw = iw;
        dh = ih;
      } else if (dw == null) dw = (dh * iw) / ih;
      else if (dh == null) dh = (dw * ih) / iw;
    }
    const [px, py] = partsOf(firstOf(s.backgroundPosition));
    const lx = lengthOf(px) || { pct: 0.5, px: 0 };
    const ly = lengthOf(py) || { pct: 0.5, px: 0 };
    const x = lx.pct * (box.w - dw) + lx.px;
    const y = ly.pct * (box.h - dh) + ly.px;
    g.imageSmoothingEnabled = true;
    g.imageSmoothingQuality = 'high';
    g.drawImage(bitmap, x * dpr, y * dpr, dw * dpr, dh * dpr);
    canvas.dataset.frame = file;
  }

  arrive(p, pose, now) {
    p.shown = pose;
    p.since = now;
    p.done = {};
  }

  rest(node, p) {
    if (!node) return;
    if (p) p.body = '';
    if (node.classList.contains('n-playing')) node.classList.remove('n-playing');
  }

  // ---- room for what the theme draws past the panel

  /** How far the theme draws past the node's box: its own and its children's ::before and ::after laid out of it
   * (corner bars hanging past its edges), and a little more for their shadows. [left, top, right, bottom], px. */
  overhang(node) {
    const out = [0, 0, 0, 0];
    if (!this.active || !node || node.hidden) return out;
    const looked = (el, pseudo) => {
      const s = getComputedStyle(el, pseudo);
      if (pseudo && (s.content === 'none' || s.content === 'normal' || s.display === 'none')) return;
      if (s.position !== 'absolute' && s.position !== 'fixed') return;
      const sides = [s.left, s.top, s.right, s.bottom].map((v) => (v.endsWith('px') ? parseFloat(v) : 0));
      sides.forEach((v, i) => {
        if (v < 0) out[i] = Math.max(out[i], -v);
      });
    };
    for (const el of [node, ...node.children]) {
      looked(el, '::before');
      looked(el, '::after');
    }
    return out.map((v) => (v > 0 ? Math.ceil(v + 10) : 0));
  }
}
