// SPDX-License-Identifier: LicenseRef-Sluka
// Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
/*
 * The app's own buttons in each of its windows (shim.js brings them in where
 * the app has them): a side panel that slides in from the left edge of the
 * window, from a slim handle at the bottom of that edge (none where [bar]
 * button in config.ini says none).  At the panel's bottom, three long
 * buttons, room above them for what is to come:
 *
 *   Floating subtitles, which turns them on and off;
 *   Game text, which opens the game text menu in the panel: where the lines
 *   the floating subtitles show come from (a game, read by Sluka's own
 *   engine -- LunaHook, from LunaTranslator -- or a box of a game's window
 *   read off the screen, or the clipboard, or the game's sound), which game,
 *   and which of the game's text threads -- as LunaTranslator's text
 *   selection has it; and Sluka Vision, a game's whole window read and its
 *   words laid over it;
 *   Karaoke, on and off, its ⋯ opening karaoke's own menu in the panel.
 *   The floating subtitles' ⋯ (0.22.0): how many bars, 1 to 5 (bars.py); each bar past the first set under its tab
 *   in Game text.
 *
 * A menu takes the buttons' place, a back arrow at the top left returning to
 * them.  The handle, and the subtitles' and karaoke's buttons, are green
 * while those are on.  The work is the app's (gametext.py, texthook.py,
 * hookd.py; ocrtext.py, ocrd.py for the screen; vision.py; speech.py,
 * karaoke.py); this page only shows it and passes on what is clicked.  It
 * lives in a shadow root of its own, out of reach of the page's styles and
 * scripts.
 */
(() => {
  'use strict';
  if (globalThis.__slukaDock) return;
  globalThis.__slukaDock = true;

  const shim = globalThis.__slukaShim;
  const BOOT = globalThis.__SLUKA_BOOT__ || {};
  const where = String(BOOT.barButton || 'bottom-left');
  if (!shim || where === 'none') return;
  const GAMES = BOOT.games === true;
  /*
   * Sluka social's button (0.20.12): hidden until Sluka social is released (the app says so: social.py's BUTTON_SHOWN).
   * Hidden, Sluka social is as if off -- however it was left -- and the room above the buttons shows Sluka's own icon;
   * the panel's foot only Sluka's terms.
   */
  const SOCIAL_SHOWN = GAMES && BOOT.social === true;

  const CSS = `
    :host { all: initial; }
    [hidden] { display: none !important; }
    /* The handle on the window's left edge, and the side panel it slides out (0.17.3). */
    .edge {
      --w: min(400px, calc(100vw - 40px));
      position: fixed;
      top: 12px;
      bottom: 12px;
      left: 0;
      z-index: 2147483000;
      display: flex;
      align-items: flex-end;
      transform: translateX(calc(-1 * var(--w)));
      transition: transform .26s cubic-bezier(.2, .8, .2, 1);
      pointer-events: none;
      font: 13px/1.4 system-ui, 'Segoe UI', sans-serif;
      -webkit-tap-highlight-color: transparent;
    }
    .edge.open { transform: none; }
    /* Sluka social's pages -- a profile, the groups, the ranking: 90% of the window, to see them big. */
    .edge.wide { --w: calc(90vw); }
    .edge .side { transition: visibility 0s .26s, box-shadow .25s, width .3s cubic-bezier(.2, .8, .2, 1); }
    @media (prefers-reduced-motion: reduce) { .edge, .handle svg { transition: none !important; } }
    .handle {
      pointer-events: auto;
      align-self: flex-end;
      flex: none;
      margin-bottom: 4px;
      width: 16px;
      height: 58px;
      border: 0;
      padding: 0;
      border-radius: 0 10px 10px 0;
      display: grid;
      place-items: center;
      background: rgb(24 24 22 / .62);
      color: rgb(255 255 255 / .88);
      box-shadow: 0 0 0 1px rgb(255 255 255 / .1), 0 4px 14px rgb(0 0 0 / .22);
      opacity: .7;
      cursor: pointer;
      transition: opacity .15s, background-color .15s;
    }
    .handle:hover, .edge.open .handle { opacity: 1; }
    .handle:focus-visible { outline: 2px solid rgb(126 168 255); outline-offset: 2px; }
    .handle[data-on] { background: rgb(31 154 87 / .92); }
    .handle svg { width: 12px; height: 12px; display: block; transition: transform .26s; }
    .edge.open .handle svg { transform: rotate(180deg); }
    .side {
      pointer-events: auto;
      box-sizing: border-box;
      width: var(--w);
      height: 100%;
      display: flex;
      flex-direction: column;
      border-radius: 0 14px 14px 0;
      background: rgb(var(--bg));
      color: rgb(var(--ink));
      box-shadow: 0 0 0 1px rgb(var(--ring) / var(--ring-a)), 0 14px 36px rgb(var(--shade) / var(--shade-a));
      font: 13px/1.45 system-ui, 'Segoe UI', sans-serif;
      -webkit-font-smoothing: antialiased;
      overflow: hidden;
      visibility: hidden;
      transition: visibility 0s .26s, box-shadow .25s;
    }
    .edge.open .side { visibility: visible; transition-delay: 0s, 0s; }
    /* Green while something of its is on, as the handle: an outline, its shadow a slight green glow. */
    .side[data-on] {
      box-shadow: 0 0 0 1.5px rgb(var(--good) / .85), 0 0 22px 2px rgb(var(--good) / .32), 0 14px 36px rgb(var(--good) / .16);
    }
    .side * { box-sizing: border-box; }
    .side > .top { display: flex; align-items: center; gap: 6px; min-height: 48px; padding: 10px 12px 6px 12px; }
    /* Sluka's own type, as its pages write its name: an italic serif. */
    .side > .top h2 { margin: 0; flex: 1; font: italic 400 20px/1.15 "Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", Georgia,
      "Times New Roman", serif; letter-spacing: -.01em; }
    .prof .nm2 > span:first-child { font: italic 400 19px/1.15 "Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", Georgia,
      "Times New Roman", serif; }
    .edge.wide .soc-view { padding: 4px max(24px, calc((100% - 1100px) / 2)) 28px; }
    .edge.wide .soc-view .field select, .edge.wide .soc-view .field input, .edge.wide .soc-view textarea { max-width: 520px; }
    .memgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 8px; }
    /* The achievements' own page: the four, centred, two by two (one by one where too narrow). */
    .achgrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(380px, 460px)); justify-content: center; gap: 14px;
      margin: 0 auto; width: 100%; }
    .emblems.big { justify-content: center; gap: 22px; flex-wrap: wrap; }
    /* Milestones: done once, each a rosette with its title. */
    .milegrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 10px; }
    .mile { display: grid; grid-template-columns: auto 1fr; gap: 2px 12px; align-items: center; padding: 10px 12px; border-radius: 12px;
      background: rgb(var(--chip) / var(--chip-a)); }
    .mile .mt { font-weight: 700; font-size: 14.5px; }
    .mile .md { font-size: 12px; color: rgb(var(--ink3)); }
    .mile.no svg { opacity: .75; }
    .mile .mtier { font: 650 10.5px/1 system-ui, sans-serif; text-transform: uppercase; letter-spacing: .07em; color: rgb(var(--ink3)); margin-bottom: 1px; }
    .milegroups { display: flex; flex-direction: column; gap: 8px; }
    .mtierhead { margin: 8px 0 0; font: 700 12px/1.2 system-ui, sans-serif; text-transform: uppercase; letter-spacing: .07em; }
    .mile.no .mt { color: rgb(var(--ink3)); }
    .mile .use { grid-column: 2; justify-self: start; margin-top: 4px; font-size: 11.5px; padding: 3px 10px; }
    /* Secret milestones: below the rest, the same cards; their hints in italics. */
    .sechead { margin-top: 14px !important; }
    .mile.secret .md { font-style: italic; }
    .mile .use[aria-pressed='true'] { box-shadow: inset 0 0 0 1.5px rgb(var(--good)); color: rgb(var(--good)); }
    .soc-view h3.part { margin: 22px 0 2px; font: italic 400 20px/1.2 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; }
    .ttl { font-size: 12px; font-style: italic; color: var(--lv, rgb(var(--ink2))); margin-top: 1px; }
    .rank .ttl { display: inline; margin-left: 8px; color: rgb(var(--ink3)); }
    .emblems.big .emblem { flex: 0 0 172px; padding: 8px 4px; }
    .emblems.big .el { font-size: 13.5px; font-weight: 600; color: rgb(var(--ink2)); }
    .emblems.big .eg { font-size: 11.5px; color: rgb(var(--ink3)); }
    .edge.wide .prof .nums { grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); }
    .prof .who.clickable { cursor: pointer; border-radius: 12px; padding: 6px 4px 6px 7px; }
    .prof .who.clickable:hover { background: rgb(var(--chip) / var(--chip-a)); }
    .prof .who .more { margin-left: auto; color: rgb(var(--ink3)); font-size: 18px; padding-right: 6px; }
    .picwrap.big { transform: scale(1.65); margin: 30px 44px 30px 34px; }
    .picwrap.big.orbit-frame { margin: 33px 34px 52px; }
    .picwrap.big.orbit-frame.starred { margin: 49px 52px 52px; }
    .picwrap.big.orbit-frame.top { margin-top: 67px; }
    .pic.has-picture { color: transparent; text-shadow: none; overflow: hidden; }
    .pic.has-picture img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: block; border-radius: 50%;
      user-select: none; pointer-events: none; }
    .pic.movable { cursor: grab; touch-action: none; }
    .pic.movable.dragging { cursor: grabbing; }
    /* A profile's head: its banner (theirs, or one in their level's colour), their picture and name over its foot. */
    .phead { position: relative; margin-bottom: 50px; }
    .phead .bimg { position: relative; aspect-ratio: 4 / 1; min-height: 150px; border-radius: 14px; overflow: hidden;
      background: linear-gradient(160deg, rgb(255 255 255 / .2), transparent 45%),
        repeating-linear-gradient(115deg, rgb(255 255 255 / .07) 0 1.5px, transparent 1.5px 42px),
        repeating-linear-gradient(65deg, rgb(0 0 0 / .06) 0 1.5px, transparent 1.5px 58px),
        linear-gradient(135deg, color-mix(in srgb, var(--lv) 62%, #fff), var(--lv) 52%, color-mix(in srgb, var(--lv) 52%, #000)); }
    .phead .bimg img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: block; user-select: none; }
    .phead .bimg::after { content: ''; position: absolute; inset: 0; pointer-events: none;
      background: linear-gradient(to bottom, transparent 38%, rgb(0 0 0 / .5)); }
    .prof .phead .bwho { position: absolute; left: 22px; bottom: -70px; display: flex; align-items: flex-end; gap: 4px; z-index: 1; }
    .phead .bslot { position: relative; width: 196px; height: 196px; flex: none; }
    .phead .bslot .picwrap { position: absolute; left: 50%; top: 50%; margin: 0 !important; transform: translate(-50%, -50%) scale(1.65); }
    .phead .btext { padding-bottom: 84px; color: #fff; text-shadow: 0 1px 3px rgb(0 0 0 / .65), 0 0 12px rgb(0 0 0 / .35); }
    .prof .phead .nm2 > span:first-child { font-size: 30px; }
    .prof .phead .prestige { text-shadow: none; }
    .phead .btext .ttl { color: rgb(255 255 255 / .92); font-size: 13.5px; }
    .prof .phead .lv { color: #fff; background: var(--lv); padding: 3px 9px; border-radius: 999px; text-shadow: none; font-size: 12.5px;
      box-shadow: 0 1px 4px rgb(0 0 0 / .3); }
    .prof .phead .lv b { font-size: 14px; }
    .custbtn { align-self: flex-start; display: inline-flex; align-items: center; gap: 7px; height: 30px; padding: 0 14px; margin-top: -4px;
      border-radius: 999px; border: 1px solid rgb(var(--accent) / .55); background: rgb(var(--accent) / .09); color: rgb(var(--accent));
      font: 600 12.5px/1 system-ui, 'Segoe UI', sans-serif; cursor: pointer; }
    .custbtn:hover { background: rgb(var(--accent) / .17); }
    .custbtn:focus-visible { outline: 2px solid rgb(126 168 255); outline-offset: 2px; }
    .only { display: inline-flex; width: 15px; height: 15px; color: rgb(var(--ink3)); margin-left: 8px; vertical-align: middle; }
    .only svg { width: 100%; height: 100%; display: block; }
    .num .only { position: absolute; top: 8px; right: 8px; margin: 0; }
    /* Customize: switches. */
    .swgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 8px; }
    .swrow { display: flex; align-items: center; gap: 12px; padding: 10px 12px; border-radius: 10px; background: rgb(var(--chip) / var(--chip-a));
      cursor: pointer; }
    .swrow .swt { display: flex; flex-direction: column; gap: 1px; min-width: 0; }
    .swrow .sl { font-weight: 600; }
    .swrow .sv { margin-left: auto; color: rgb(var(--ink3)); font-variant-numeric: tabular-nums; }
    .swrow .switch { margin-left: auto; }
    .swrow .sv + .switch { margin-left: 0; }
    .switch { position: relative; width: 40px; height: 22px; border-radius: 999px; border: 0; padding: 0; flex: none; cursor: pointer;
      background: rgb(var(--ink3) / .38); transition: background .18s; }
    .switch::after { content: ''; position: absolute; top: 3px; left: 3px; width: 16px; height: 16px; border-radius: 50%; background: #fff;
      box-shadow: 0 1px 2px rgb(0 0 0 / .3); transition: transform .18s; }
    .switch[aria-checked='true'] { background: rgb(var(--good)); }
    .switch[aria-checked='true']::after { transform: translateX(18px); }
    .switch:focus-visible { outline: 2px solid rgb(126 168 255); outline-offset: 2px; }
    .cust .field select { max-width: 320px; }
    /* Suspended or banned: the lock in red. */
    .away { display: flex; flex-direction: column; gap: 9px; padding: 18px 16px 16px; border-radius: 14px; animation: prof-in .35s ease-out;
      background: rgb(var(--bad) / .07); box-shadow: inset 0 0 0 1px rgb(var(--bad) / .35); }
    .away .icon-lock { align-self: center; color: rgb(var(--bad)); }
    .away .icon-lock svg { width: 84px; height: 84px; display: block; }
    .away h3 { margin: 0; text-align: center; color: rgb(var(--bad)); font: italic 400 21px/1.25 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; }
    .away .until { margin: 0; text-align: center; font-weight: 650; }
    .away .why { font-size: 13px; padding: 8px 10px; border-radius: 8px; background: rgb(var(--bg)); }
    .away p { margin: 0; }
    .away h4 { margin: 6px 0 0; font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: rgb(var(--ink2)); }
    .away textarea { min-height: 80px; }
    /* Moderation. */
    .btn.mod { display: inline-flex; align-items: center; gap: 6px; }
    .modr .mcard { display: flex; flex-direction: column; gap: 8px; padding: 12px 14px; border-radius: 12px; background: rgb(var(--chip) / var(--chip-a)); }
    .modr .mcard.mrow { flex-direction: row; align-items: center; gap: 12px; flex-wrap: wrap; }
    .modr .mcard.mrow .btn { margin-left: auto; }
    .modr .mhead { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
    .modr .mname { font-size: 15px; padding: 0; }
    .modr blockquote { margin: 0; padding: 6px 12px; border-left: 3px solid rgb(var(--ink3) / .5); font-style: italic; color: rgb(var(--body)); }
    .modr textarea { min-height: 54px; max-width: 760px; }
    .modr .mact { flex-wrap: wrap; align-items: center; }
    .modr .susp { display: inline-flex; align-items: center; gap: 6px; font-size: 12.5px; color: rgb(var(--ink2)); }
    .modr .days { width: 64px; }
    .modr .mlog { display: flex; flex-direction: column; gap: 4px; }
    .modr .mle { display: grid; grid-template-columns: 150px 1fr; gap: 2px 12px; padding: 6px 10px; border-radius: 8px; background: rgb(var(--chip) / var(--chip-a)); }
    .modr .mle > .small:last-child:not(:first-child) { grid-column: 2; }
    .modkey input { max-width: 300px; padding: 6px 9px; border-radius: 8px; border: 1px solid rgb(var(--ring) / .35);
      background: rgb(var(--bg)); color: rgb(var(--ink)); font-family: ui-monospace, Consolas, monospace; letter-spacing: .04em; }
    /* Find groups: the bar, the tags beside, the cards. */
    .gfind { display: flex; flex-direction: column; gap: 14px; }
    .gfbar { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }
    .gsearch { flex: 1; min-width: 220px; height: 38px; padding: 0 14px; border-radius: 10px; font: inherit; font-size: 14px;
      border: 1px solid rgb(var(--ring) / .35); background: rgb(var(--bg)); color: rgb(var(--ink)); }
    .gsort { display: flex; align-items: center; gap: 8px; font-size: 12.5px; color: rgb(var(--ink2)); }
    .gsort select { height: 34px; border-radius: 8px; }
    .gfbody { display: grid; grid-template-columns: 230px 1fr; gap: 18px; align-items: start; }
    .gfside { display: flex; flex-direction: column; gap: 8px; padding: 12px; border-radius: 12px; background: rgb(var(--chip) / var(--chip-a)); }
    .gfside h4 { margin: 0; font: italic 400 18px/1.2 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; }
    .tagfind { height: 30px; padding: 0 10px; border-radius: 8px; font: inherit; font-size: 12.5px; border: 1px solid rgb(var(--ring) / .3);
      background: rgb(var(--bg)); color: rgb(var(--ink)); }
    .gtagpick { display: flex; flex-wrap: wrap; gap: 6px; }
    .gtagpick .tcount { margin-left: 5px; font-size: 10.5px; opacity: .6; }
    .gfmain { display: flex; flex-direction: column; gap: 10px; min-width: 0; }
    .gcards { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 14px; }
    .gcard { position: relative; display: flex; flex-direction: column; align-items: flex-start; gap: 4px; padding: 0 0 12px; border: 0;
      border-radius: 14px; overflow: hidden; text-align: left; cursor: pointer; color: inherit; font: inherit;
      background: rgb(var(--chip) / var(--chip-a)); box-shadow: 0 0 0 1px rgb(var(--ring) / var(--ring-a)); transition: transform .15s, box-shadow .15s; }
    .gcard:hover { transform: translateY(-2px); box-shadow: 0 0 0 1.5px rgb(var(--accent) / .5), 0 8px 20px rgb(var(--shade) / .12); }
    .gcard:focus-visible { outline: 2px solid rgb(126 168 255); outline-offset: 2px; }
    .gcard .gpic { margin: -30px 0 0 14px; width: 58px; height: 58px; border-radius: 16px; font-size: 24px; box-shadow: 0 0 0 3px rgb(var(--bg)); }
    .gcard .gcn { padding: 4px 14px 0; font: italic 400 19px/1.2 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; }
    .gcard .gcm { padding: 0 14px; font-size: 12px; color: rgb(var(--ink3)); }
    .gcard .gtags { padding: 2px 14px 0; }
    .gcard .gcw { align-self: flex-end; margin: 6px 12px 0 0; font-size: 11.5px; font-weight: 650; padding: 3px 10px; border-radius: 999px;
      background: rgb(var(--bg)); color: rgb(var(--ink2)); }
    .gcard .gcw.in { color: rgb(var(--good)); }
    /* A group's banner: its own, or one in a colour of its own. */
    .gban { position: relative; width: 100%; aspect-ratio: 5 / 1; min-height: 110px; border-radius: 14px; overflow: hidden;
      background: linear-gradient(160deg, rgb(255 255 255 / .18), transparent 50%),
        repeating-linear-gradient(115deg, rgb(255 255 255 / .07) 0 1.5px, transparent 1.5px 40px),
        linear-gradient(135deg, hsl(var(--gh) 55% 62%), hsl(calc(var(--gh) + 25) 50% 38%)); }
    .gban.small { aspect-ratio: auto; height: 92px; min-height: 0; border-radius: 0; }
    .gban img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: block; }
    .ghead.under { align-items: flex-end; margin-top: -40px; padding-left: 16px; }
    .ghead.under .gpic { box-shadow: 0 0 0 4px rgb(var(--bg)); }
    .gcard .gpic, .ghead.under .gpic { position: relative; z-index: 1; }
    @media (max-width: 760px) { .gfbody { grid-template-columns: 1fr; } }
    /* A sharing group's numbers: totals, its leaderboard, its days. */
    .gstats { display: flex; flex-direction: column; gap: 10px; }
    .gtotals { gap: 0; }
    .lbhead { display: flex; align-items: center; justify-content: flex-start; gap: 12px; margin: 4px 0 6px; }
    /* (in Sluka's own type, as the panel's title, but bold and larger) */
    .lbhead .lbtitle { font: italic 700 32px/1.1 "Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", Georgia,
      "Times New Roman", serif; letter-spacing: -.005em;
      color: rgb(var(--ink)); }
    .lbhead svg { width: 48px; height: 48px; flex: none; filter: drop-shadow(0 1px 2px rgba(0, 0, 0, .3)); }
    .gbhead { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-top: 6px; }
    .gbhead h4 { margin: 0; font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: rgb(var(--ink2)); }
    .gboard { display: flex; flex-direction: column; gap: 6px; }
    .gbrow { display: grid; grid-template-columns: 34px 52px 160px 1fr 130px; align-items: center; gap: 10px; padding: 6px 12px; border-radius: 12px;
      background: rgb(var(--chip) / var(--chip-a)); }
    .gbrow.you { box-shadow: inset 0 0 0 1.5px rgb(var(--good) / .6); }
    .gbrow .rk { font-weight: 700; color: rgb(var(--ink3)); }
    .gbrow .gbn { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .gbrow .gbbar { height: 8px; border-radius: 4px; background: rgb(var(--ink3) / .15); overflow: hidden; }
    .gbrow .gbbar i { display: block; height: 100%; border-radius: 4px; background: rgb(var(--accent)); }
    .gbrow .gbv { text-align: right; font-variant-numeric: tabular-nums; font-size: 12.5px; color: rgb(var(--ink2)); }
    .gbrow .rpic { width: 52px; height: 54px; position: relative; }
    .gbrow .rpic .picwrap { position: absolute; left: 50%; top: 50%; margin: 0 !important; transform: translate(-50%, -58%) scale(.54); }
    .gbrow .rpic .picwrap.top { transform: translate(-50%, -44%) scale(.5); }
    .gbrow .rpic .picwrap.simple { transform: translate(-50%, -50%) scale(.56); }
    .gcharts { display: grid; grid-template-columns: repeat(auto-fill, minmax(420px, 1fr)); gap: 18px; margin-top: 6px; }
    /* A profile's tabs (General, Milestones), above its numbers; a panel shown at a time. */
    .proftabs { align-self: flex-start; margin-top: 6px; }
    .proftabs .ptab { font-size: 13px; padding: 8px 18px; }
    .ptpanel:not([hidden]) { display: contents; }
    .mlock { display: flex; align-items: center; gap: 12px; padding: 14px 16px; border-radius: 12px; background: rgb(var(--chip) / var(--chip-a));
      color: rgb(var(--ink2)); font-size: 13.5px; }
    .mlock svg { width: 22px; height: 22px; flex: none; }
    .ptabs { display: inline-flex; padding: 3px; gap: 2px; border-radius: 999px; background: rgb(var(--chip) / var(--chip-a)); }
    .ptab { border: 0; background: transparent; color: rgb(var(--ink2)); font: 600 12px/1 system-ui, 'Segoe UI', sans-serif; padding: 7px 13px;
      border-radius: 999px; cursor: pointer; }
    .ptab[aria-selected='true'] { background: rgb(var(--bg)); color: rgb(var(--ink)); box-shadow: 0 1px 3px rgb(var(--shade) / .18); }
    .ptab:focus-visible { outline: 2px solid rgb(126 168 255); outline-offset: 1px; }
    .pchart { display: flex; flex-direction: column; gap: 6px; }

    .daychart h4 { margin: 0; font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: rgb(var(--ink2)); }
    /* Checks: waiting, let through, refused. */
    .review { font-size: 12px; padding: 6px 10px; border-radius: 8px; }
    .review.wait { background: rgb(var(--chip) / var(--chip-a)); color: rgb(var(--ink2)); }
    .review.yes { background: rgb(var(--good) / .12); color: rgb(var(--good)); }
    .review.no { background: rgb(var(--bad) / .09); color: rgb(var(--bad)); }
    .modr .qimg { width: 128px; height: 128px; object-fit: cover; border-radius: 50%; }
    .modr .qimg.wide { width: 100%; max-width: 640px; height: auto; aspect-ratio: 4 / 1; border-radius: 10px; }
    /* Are you sure? -- over the panel. */
    .veil { position: fixed; inset: 0; z-index: 30; display: grid; place-items: center; background: rgb(0 0 0 / .38);
      animation: veil-in .15s ease-out; }
    @keyframes veil-in { from { background: rgb(0 0 0 / 0); } }
    .veil .sure { animation: sure-in .16s ease-out; }
    @keyframes sure-in { from { transform: scale(.96); } }
    .sure { width: min(360px, calc(100% - 32px)); padding: 18px 18px 16px; border-radius: 14px; background: rgb(var(--bg)); color: rgb(var(--ink));
      box-shadow: 0 0 0 1px rgb(var(--ring) / var(--ring-a)), 0 18px 40px rgb(0 0 0 / .3); display: flex; flex-direction: column; gap: 8px; }
    .sure h3 { margin: 0; font: italic 400 20px/1.25 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; }
    .sure p { margin: 0; font-size: 13px; color: rgb(var(--body)); line-height: 1.5; }
    .sure .row { justify-content: flex-end; margin-top: 6px; }
    .btn.danger { background: rgb(var(--bad)); color: #fff; box-shadow: none; }
    .btn.danger:hover { filter: brightness(1.08); }
    /* Before Sluka social: its rules, to read and accept. */
    .consent { display: flex; flex-direction: column; gap: 10px; padding: 18px 16px 16px; border-radius: 14px;
      background: rgb(var(--chip) / var(--chip-a)); animation: prof-in .35s ease-out; }
    .consent .cmark { color: rgb(var(--good)); align-self: center; }
    .consent .cmark svg { display: block; }
    .consent h3 { margin: 0; text-align: center; font: italic 400 22px/1.2 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; }
    .consent p { margin: 0 0 4px; font-size: 13px; line-height: 1.5; color: rgb(var(--body)); }
    .consent .cdoc { display: flex; align-items: center; gap: 10px; width: 100%; padding: 10px 12px; border: 0; border-radius: 10px; cursor: pointer;
      background: rgb(var(--bg)); color: inherit; font: inherit; text-align: left; box-shadow: 0 0 0 1px rgb(var(--ring) / var(--ring-a)); }
    .consent .cdoc:hover { box-shadow: 0 0 0 1.5px rgb(var(--accent) / .6); }
    .consent .cdoc:focus-visible { outline: 2px solid rgb(126 168 255); outline-offset: 2px; }
    .consent .cdoc .ci { color: rgb(var(--accent)); display: grid; }
    .consent .cdoc .ct { display: flex; flex-direction: column; gap: 1px; min-width: 0; }
    .consent .cdoc small { color: rgb(var(--ink3)); font-size: 11.5px; }
    .consent .cdoc .more { margin-left: auto; color: rgb(var(--ink3)); font-size: 18px; }
    .consent .btn.primary:disabled { opacity: .45; cursor: default; filter: none; }
    .consent label.opt:has(input:disabled) { cursor: default; color: rgb(var(--ink3)); }
    .consent .cdoc.opened .ci::after { content: '✓'; font-size: 11px; font-weight: 700; color: rgb(var(--good)); margin-left: -3px; }
    /* Your frame: three, each as your picture would wear it. */
    .frames { display: flex; gap: 10px; flex-wrap: wrap; }
    .frameopt { display: flex; flex-direction: column; align-items: center; gap: 2px; width: 172px; padding: 10px 10px 12px; border: 0;
      border-radius: 12px; background: rgb(var(--chip) / var(--chip-a)); color: inherit; font: inherit; cursor: pointer; text-align: center; }
    .frameopt[aria-checked='true'] { box-shadow: inset 0 0 0 2px rgb(var(--good)); }
    .frameopt:disabled { opacity: .45; cursor: default; }
    .frameopt:focus-visible { outline: 2px solid rgb(126 168 255); outline-offset: 2px; }
    .frameopt .sl { font-weight: 650; margin-top: 4px; }
    .frameopt .fprev { position: relative; width: 110px; height: 104px; }
    .frameopt .fprev .picwrap { position: absolute; left: 50%; top: 50%; margin: 0 !important; transform: translate(-50%, -50%) scale(.95); }
    .frameopt .fprev .picwrap.top { transform: translate(-50%, -40%) scale(.82); }
    .framegems { margin-top: 8px; }
    /* Your colours: as it comes, the levels' ten, any other; and how it will look. */
    .colours { display: flex; flex-direction: column; gap: 8px; }
    .crow { display: grid; grid-template-columns: 150px 1fr auto; align-items: center; gap: 14px; padding: 10px 12px; border-radius: 10px;
      background: rgb(var(--chip) / var(--chip-a)); }
    .crow .ct { display: flex; flex-direction: column; gap: 1px; }
    .crow .ct .sl { font-weight: 600; }
    .swatches { display: flex; flex-wrap: wrap; gap: 7px; align-items: center; }
    .swatch { width: 24px; height: 24px; border-radius: 50%; border: 0; padding: 0; cursor: pointer; flex: none; position: relative;
      box-shadow: inset 0 0 0 1px rgb(0 0 0 / .15); }
    .swatch[aria-checked='true'] { box-shadow: 0 0 0 2px rgb(var(--bg)), 0 0 0 4px rgb(var(--ink)); }
    .swatch:focus-visible { outline: 2px solid rgb(126 168 255); outline-offset: 3px; }
    .swatch.auto::after { content: 'A'; position: absolute; inset: 0; display: grid; place-items: center; font: 700 10px/1 system-ui, sans-serif;
      color: #fff; text-shadow: 0 1px 2px rgb(0 0 0 / .5); }
    .swatch.many { background: conic-gradient(#2f6fdb, #9b59d0, #139e94, #1f9a57, #e8822a, #5b5fd6, #2f6fdb); }
    .swatch.custom { overflow: hidden; background: conic-gradient(#d8323c, #d4ac0d, #1f9a57, #12a5c0, #2f6fdb, #c63fb5, #d8323c); }
    .swatch.custom input { position: absolute; inset: 0; width: 100%; height: 100%; opacity: 0; cursor: pointer; border: 0; padding: 0; }
    .minichart { display: flex; align-items: flex-end; gap: 2px; width: 84px; height: 30px; border-bottom: 1px solid rgb(var(--ink3) / .35); }
    .minichart i { flex: 1; border-radius: 2px 2px 0 0; }
    .miniicons { display: flex; gap: 4px; }
    .miniicons .nic { width: 26px; height: 26px; border-radius: 8px; }
    .miniicons .nic svg { width: 15px; height: 15px; }
    .bannerctl { display: flex; flex-direction: column; gap: 8px; }
    .bimg.movable { cursor: grab; touch-action: none; }
    .bimg.movable.dragging { cursor: grabbing; }
    .bimg .bhint { position: absolute; right: 12px; top: 10px; z-index: 1; font-size: 11.5px; padding: 3px 8px; border-radius: 6px; color: #fff;
      background: rgb(0 0 0 / .45); pointer-events: none; }
    .bannerctl .zoom, .picctl .zoom { display: flex; align-items: center; gap: 10px; max-width: 360px; font-size: 12.5px; color: rgb(var(--ink2)); }
    .bannerctl .zoom input, .picctl .zoom input { flex: 1; accent-color: rgb(var(--pick)); }
    .xpchart { display: flex; flex-direction: column; gap: 4px; }
    .xpchart .cplot { position: relative; color: rgb(var(--ink)); }
    .xpchart .cplot svg { display: block; }
    .xpchart .cplot .hit { cursor: default; }
    .xpchart .cplot .hit:hover { fill: rgb(var(--chip) / var(--chip-a)); }
    .xpchart .cmeta, .xpchart .caxis { display: flex; justify-content: space-between; font-size: 11.5px; color: rgb(var(--ink3)); }
    .xpchart .cmeta { gap: 12px; }
    .xpchart .cmeta span:last-child { white-space: nowrap; }
    .xpchart .ctip { position: absolute; top: -6px; padding: 3px 8px; border-radius: 6px; font-size: 11.5px; white-space: nowrap; pointer-events: none;
      background: rgb(var(--ink)); color: rgb(var(--bg)); }
    .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
    .picctl { display: flex; flex-direction: column; gap: 8px; }
    /* The stones to set under your picture: the gems you have unlocked. */
    .stones { display: flex; gap: 8px; flex-wrap: wrap; }
    .stone { border: 0; border-radius: 10px; padding: 6px 8px 4px; background: rgb(var(--chip) / var(--chip-a)); color: inherit; font: inherit;
      cursor: pointer; display: flex; flex-direction: column; align-items: center; gap: 2px; min-width: 64px; }
    .stone:hover:not(:disabled) { background: rgb(var(--chip) / var(--chip-hover-a)); }
    .stone[aria-pressed='true'] { box-shadow: inset 0 0 0 2px rgb(var(--good)); }
    .stone:disabled { cursor: default; opacity: .4; }
    .stone:disabled svg { filter: grayscale(1); }
    .stone span { font-size: 11px; color: rgb(var(--ink3)); }
    /* The secret rival: a target round someone you will never see. */
    .rival { display: grid; grid-template-columns: auto 1fr; gap: 10px 12px; align-items: start; padding: 10px 12px; border-radius: 12px;
      background: rgb(var(--chip) / var(--chip-a)); box-shadow: inset 0 0 0 1px rgb(214 56 56 / .25); }
    .rival.won { box-shadow: inset 0 0 0 1.5px rgb(var(--good) / .7); }
    .rival .rv-t { font-weight: 700; display: flex; align-items: center; gap: 6px; }
    .rival .rv-t .tag.won { background: rgb(var(--good) / .16); color: rgb(var(--good)); }
    .rival .rv-l { font-size: 12px; color: rgb(var(--ink2)); margin-top: 3px; display: flex; gap: 6px; align-items: baseline; }
    .rival .rv-l svg { width: 13px; height: 13px; flex: none; transform: translateY(2px); }
    .rival .rv-l b.up { color: rgb(var(--good)); }
    .rival .rv-l b.down { color: rgb(214 56 56); }
    .rival .rv-bar { height: 5px; border-radius: 3px; background: rgb(var(--ink3) / .15); overflow: hidden; margin-top: 6px; }
    .rival .rv-bar i { display: block; height: 100%; background: rgb(214 56 56); border-radius: 3px; }
    .rival.won .rv-bar i { background: rgb(var(--good)); }
    .rival .boost { margin-top: 6px; display: inline-flex; gap: 6px; align-items: center; font-size: 11.5px; font-weight: 650; padding: 3px 8px;
      border-radius: 999px; background: rgb(var(--good) / .16); color: rgb(var(--good)); }
    .side[data-view='home'] .back { display: none; }
    .views { flex: 1; min-height: 0; display: flex; flex-direction: column; }
    .home { flex: 1; min-height: 0; display: flex; flex-direction: column; padding: 0 12px 12px; }
    .home .room { flex: 1; min-height: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; }
    .locked { display: flex; flex-direction: column; align-items: center; gap: 14px; padding: 0 28px 24px; text-align: center; color: rgb(var(--ink3)); }
    .locked svg { width: 92px; height: 92px; display: block; color: rgb(var(--ink3) / .75); }
    .locked p { margin: 0; max-width: 260px; font-size: 13.5px; line-height: 1.45; }
    .locked.open svg { color: rgb(var(--good)); }
    .locked { transition: opacity .35s; }
    .locked.fading { opacity: 0; }
    /* Sluka social hidden: Sluka's own icon where the lock was, as large. */
    .locked.hello .sluka-icon { width: 130px; height: 130px; display: block; }
    .locked.hello .sluka-icon svg { width: 100%; height: 100%; display: block; }
    .sluka-icon .tile { fill: #111110; stroke: #f2f0eb; stroke-opacity: .16; stroke-width: 5.2; }
    .theme[data-theme='dark'] .sluka-icon .tile { fill: rgb(var(--bg)); stroke: none; }
    .locked.hello p { font-size: 17px; font-weight: 600; color: rgb(var(--ink2)); }
    /* Sluka companion (0.23.0): a character of yours where Sluka's icon is, bottom-anchored, her bubble under her. */
    .home .room.has-comp { justify-content: flex-end; align-items: stretch; }
    .comp { position: relative; flex: 1; min-height: 0; width: 100%; }
    .comp canvas { position: absolute; left: 50%; bottom: 0; transform: translateX(-50%); display: block; }
    .comp canvas.at-her { cursor: pointer; }
    .comp.gone canvas { opacity: 0; }
    /* Her out-of-panel notification: her bubble out from the panel's edge, beside its handle. */
    .say.nudge { position: fixed; left: auto; bottom: auto; z-index: 2147483000; pointer-events: auto; cursor: pointer;
      transform: rotate(2deg); transform-origin: 0 50%; animation: say-left .32s cubic-bezier(.2, .9, .3, 1.3) both; }
    .say.nudge.from-right { transform: rotate(-2deg); transform-origin: 100% 50%; animation-name: say-right; }
    @keyframes say-right { from { opacity: 0; transform: translateX(40px) rotate(4deg) scale(.7); } }
    /* Sulking: Sluka's icon back in the room, where it is without her; her bubble over it. */
    .comp .comp-icon { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center;
      justify-content: center; z-index: 1; animation: comp-in .25s ease-out; }
    .comp .comp-icon.locked { padding: 0 28px 24px; }
    .comp.fade canvas { animation: comp-in .2s ease-out; }
    @keyframes comp-in { from { opacity: 0; } }
    .say { position: absolute; z-index: 2; width: max-content; max-width: min(300px, calc(100% - 44px)); left: 50%; bottom: 8px; pointer-events: none;
      --paper: #fff; --ink: #000; --edge: #000; --accent: #e60f23;
      transform: translateX(-50%) rotate(-2deg); animation: say-pop .28s cubic-bezier(.2, .9, .3, 1.3) both; }
    .say .flt { position: relative; animation: say-float 5s ease-in-out .3s infinite alternate; }
    .say .l1, .say .l2 { position: absolute; }
    .say .l1 { inset: -9px -14px -11px -20px; background: var(--accent); clip-path: polygon(6% 12%, 100% 0, 94% 88%, 30% 100%, 0 62%); }
    .say .l2 { inset: -5px -8px -6px -16px; background: var(--edge); clip-path: polygon(0 46%, 7% 6%, 97% 0, 100% 80%, 12% 100%, 9% 68%); }
    .say .plate { position: relative; background: var(--paper); color: var(--ink); padding: 10px 16px 11px;
      clip-path: polygon(3% 4%, 98% 0, 100% 86%, 6% 100%, 4% 62%, 0 50%); font: 800 14px/1.35 system-ui, 'Segoe UI', sans-serif;
      white-space: pre-wrap; overflow-wrap: anywhere; min-width: 60px; }
    .say .plate .ghost { visibility: hidden; }
    .say.out { animation: say-out .35s ease-in both; }
    /* She will not come out: her bubble alone, from the panel's left side, where her head would be. */
    .say.from-left { left: 22px; bottom: auto; transform: rotate(2deg); transform-origin: 0 50%; animation-name: say-left; }
    .say.from-left .l1 { clip-path: polygon(0 20%, 100% 0, 94% 88%, 30% 100%, 0 70%); }
    @keyframes say-pop { from { opacity: 0; transform: translateX(-50%) rotate(-9deg) scale(.6); } }
    @keyframes say-left { from { opacity: 0; transform: translateX(-40px) rotate(-4deg) scale(.7); } }
    @keyframes say-float { to { transform: translate(4px, -5px); } }
    @keyframes say-out { to { opacity: 0; } }
    @media (prefers-reduced-motion: reduce) { .say, .say .flt { animation: none !important; } }
    /* Sluka game & social: your profile, in the room above the buttons. */
    .home .room.profile { align-items: stretch; justify-content: flex-start; }
    /* Your profile up: the room grows to hold it, the buttons go below it, and the whole scrolls. */
    .home.social-open { overflow: auto; overflow-x: hidden; }
    .home.social-open .room { flex: none; padding-bottom: 14px; }
    .home.social-open .buttons { padding-top: 12px; border-top: 1px solid rgb(var(--ring) / var(--hair-a)); }
    /* A level's picture, and the orbit of its prestige around it. */
    .picwrap { position: relative; flex: none; width: 56px; height: 56px; }
    /* The orbit: its rings and glow 9 px round the picture, its stone 20 px under it; its stars (prestige) 20 px out at
       the sides; the star on top (VIII on) 30 px above. */
    .picwrap.orbit-frame { margin: 10px 10px 22px; }
    .picwrap.orbit-frame.starred { margin: 18px 21px 22px; }
    .picwrap.orbit-frame.top { margin-top: 32px; }
    .picwrap.orbit-frame::before { display: none; }
    .picwrap.orbit-frame .pic { box-shadow: none !important; }
    /* The other frames: a plain ring in a gem's gradient, or none at all. */
    .picwrap.simple { margin: 7px; }
    .picwrap.big.simple { margin: 34px 40px; }
    .picwrap.bare::before { display: none; }
    .prof .picwrap.bare .pic, .rank .picwrap.bare .pic, .mem .picwrap.bare .pic, .gbrow .picwrap.bare .pic { box-shadow: none; }
    .picwrap.gemring::before { inset: -6px; background: var(--fr); }
    .picwrap .orbit, .picwrap .orbit-top { position: absolute; left: -42px; top: -42px; width: 140px; height: 140px; pointer-events: none;
      overflow: visible; }
    /* The star on top: in front of the picture. */
    .picwrap .orbit-top { z-index: 1; }
    /* Achievements: each in a frame of its gem, its milestone's sign inside. */
    .emblems { display: flex; gap: 6px; justify-content: space-between; }
    .emblem { border: 0; background: transparent; padding: 0; cursor: pointer; display: flex; flex-direction: column; align-items: center; gap: 2px;
      color: inherit; font: inherit; flex: 1; border-radius: 10px; }
    .emblem:hover { background: rgb(var(--chip) / var(--chip-a)); }
    .emblem svg { display: block; }
    .emblem .el { font-size: 10.5px; color: rgb(var(--ink3)); text-align: center; line-height: 1.2; }
    .achcard { display: grid; grid-template-columns: auto 1fr; gap: 4px 12px; align-items: center; padding: 10px 12px; border-radius: 12px;
      background: rgb(var(--chip) / var(--chip-a)); }
    .achcard { padding: 16px 20px; gap: 6px 20px; }
    .achcard .at { font-weight: 700; font-size: 19px; }
    .achcard .av { font-size: 13px; color: rgb(var(--ink3)); }
    .achcard .bar { height: 8px; }
    .achcard .tiers span { font-size: 11px; }
    .achcard .bar { height: 6px; border-radius: 3px; background: rgb(var(--ink3) / .15); overflow: hidden; margin-top: 4px; }
    .achcard .bar i { display: block; height: 100%; border-radius: 3px; background: var(--gem, rgb(var(--ink3))); }
    /* (nine across, each as wide as the card allows: 58 px at most -- two cards a row on its own page) */
    .achcard .tiers { grid-column: 1 / -1; display: grid; grid-template-columns: repeat(9, minmax(0, 1fr)); gap: 2px; margin-top: 6px; }
    .achcard .tiers > span { min-width: 0; }
    .achcard .tiers > span > span:first-child { width: 100%; }
    .achcard .tiers svg { width: min(58px, 100%); height: auto; }
    .achcard .tiers span { display: flex; flex-direction: column; align-items: center; gap: 1px; font-size: 9.5px; color: rgb(var(--ink3)); }
    .achcard .tiers .no svg { filter: grayscale(1); opacity: .35; }
    .prof { display: flex; flex-direction: column; gap: 12px; animation: prof-in .35s ease-out; }
    @keyframes prof-in { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
    .prof .who { display: flex; align-items: center; gap: 12px; }
    /* The picture's frame: its level's colour, lighter towards the top, darker towards the foot, at 45 degrees -- the
       ring round it (the plain ones: the gem ring) the same. */
    .prof .pic, .rank .pic, .mem .pic, .gbrow .pic { position: relative; width: 56px; height: 56px; border-radius: 50%; flex: none; display: grid; place-items: center;
      font: 700 22px/1 system-ui, sans-serif; color: #fff; text-shadow: 0 1px 2px rgb(0 0 0 / .25);
      background: linear-gradient(135deg, color-mix(in srgb, var(--lv) 55%, #fff), var(--lv) 50%, color-mix(in srgb, var(--lv) 65%, #000));
      box-shadow: 0 0 0 3px rgb(var(--bg)); }
    .picwrap::before { content: ''; position: absolute; inset: -5px; border-radius: 50%;
      background: linear-gradient(135deg, color-mix(in srgb, var(--lv) 50%, #fff), var(--lv) 50%, color-mix(in srgb, var(--lv) 60%, #000)); }
    .prof .nm2 { font-size: 16px; font-weight: 700; display: flex; align-items: baseline; gap: 6px; flex-wrap: wrap; }
    .prof .prestige { font: 700 11.5px/1 system-ui, sans-serif; letter-spacing: .06em; padding: 3px 6px; border-radius: 6px; color: #fff; background: var(--lv); }
    .prof .lv { display: inline-flex; align-items: center; gap: 6px; margin-top: 4px; font-weight: 700; color: var(--lv); }
    .prof .lv b { font-size: 18px; }
    .prof .bar { height: 8px; border-radius: 4px; background: rgb(var(--chip) / var(--chip-a)); overflow: hidden; }
    .prof .bar i { display: block; height: 100%; border-radius: 4px; background: var(--barc, var(--lv)); }
    .prof .barnote { display: flex; justify-content: space-between; font-size: 11.5px; color: rgb(var(--ink3)); margin-top: 4px; }
    .prof .note { font-size: 11.5px; color: rgb(var(--ink3)); padding: 6px 9px; border-radius: 8px; background: rgb(var(--chip) / var(--chip-a)); }
    .prof h4 { margin: 2px 0 0; font-size: 12px; font-weight: 650; text-transform: uppercase; letter-spacing: .06em; color: rgb(var(--ink2));
      display: flex; align-items: center; justify-content: space-between; }
    .prof .nums { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
    .prof .num { position: relative; padding: 8px 10px; border-radius: 10px; background: rgb(var(--chip) / var(--chip-a)); }
    .prof .num .v { font-size: 16px; font-weight: 700; }
    /* A number's box: its icon in a tinted square, the number, what it is. */
    .prof .num { display: flex; align-items: center; gap: 12px; }
    .prof .num .nt { min-width: 0; }
    .prof .num .ns { font-size: 11px; color: rgb(var(--ink3)); margin-top: 1px; }
    .nic { width: 40px; height: 40px; border-radius: 12px; flex: none; display: grid; place-items: center; color: var(--ic);
      background: color-mix(in srgb, var(--ic) 15%, transparent); box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--ic) 22%, transparent); }
    .nic svg { width: 22px; height: 22px; display: block; }
    .prof .num[data-stat='ratio'] .v { font: italic 400 22px/1.1 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; }
    .prof .num .k { font-size: 11.5px; color: rgb(var(--ink3)); }
    .prof .eye { position: absolute; right: 4px; top: 4px; }
    .eye { width: 24px; height: 24px; border: 0; border-radius: 7px; padding: 0; display: grid; place-items: center; background: transparent;
      color: rgb(var(--ink3) / .8); cursor: pointer; }
    .eye:hover { background: rgb(var(--chip) / var(--chip-hover-a)); }
    .eye[aria-pressed='true'] { color: rgb(var(--good)); }
    .eye svg { width: 15px; height: 15px; display: block; }
    .prof h4 .eye { position: static; }
    .chips { display: flex; flex-wrap: wrap; gap: 6px; }
    .chips span { padding: 3px 9px; border-radius: 999px; background: rgb(var(--chip) / var(--chip-a)); font-size: 12px; }
    .prof .row2 { display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 12.5px; }
    .prof .err { color: rgb(var(--bad)); }
    /* Sluka social's own views in the side panel: a group, making one, joining one. */
    .soc-view { flex: 1; min-height: 0; overflow: auto; padding: 0 16px 16px; display: flex; flex-direction: column; gap: 10px; }
    .soc-view h4 { margin: 6px 0 0; font-size: 12px; font-weight: 650; text-transform: uppercase; letter-spacing: .06em; color: rgb(var(--ink2)); }
    .soc-view .note { font-size: 12px; color: rgb(var(--ink3)); padding: 7px 10px; border-radius: 8px; background: rgb(var(--chip) / var(--chip-a)); }
    .soc-view .err { color: rgb(var(--bad)); font-size: 12.5px; }
    .soc-view input[type=text], .soc-view select { font: inherit; padding: 6px 8px; border-radius: 8px; border: 1px solid rgb(var(--ring) / .35);
      background: rgb(var(--bg)); color: rgb(var(--ink)); }
    .soc-view input.code { font: 600 15px/1.2 ui-monospace, Consolas, monospace; letter-spacing: .08em; text-transform: uppercase; }
    .soc-view .field { display: flex; flex-direction: column; align-items: stretch; text-align: left; gap: 4px; margin: 0; }
    .soc-view .field select, .soc-view .field input { width: 100%; max-width: none; }
    .soc-view .field > span { font-weight: 600; }
    .soc-view .row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .soc-view .choice { display: flex; flex-direction: column; gap: 2px; }
    .grp { display: flex; align-items: center; gap: 10px; padding: 8px 10px; border-radius: 10px; border: 0; width: 100%; text-align: left;
      background: rgb(var(--chip) / var(--chip-a)); color: inherit; font: inherit; cursor: pointer; }
    .grp:hover { background: rgb(var(--chip) / var(--chip-hover-a)); }
    .grp .gn { flex: 1; font-weight: 600; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .grp .gc { font-size: 11.5px; color: rgb(var(--ink3)); white-space: nowrap; }
    .tag { font-size: 10.5px; font-weight: 650; padding: 2px 6px; border-radius: 6px; background: rgb(var(--ink3) / .14); color: rgb(var(--ink2)); white-space: nowrap; }
    .tag.wait { background: rgb(var(--warn) / .16); color: rgb(var(--warn)); }
    .tag.share { background: rgb(var(--accent) / .14); color: rgb(var(--accent)); }
    .lvb { display: inline-block; min-width: 34px; text-align: center; font: 700 11px/1 system-ui, sans-serif; padding: 3px 6px; border-radius: 6px;
      color: #fff; background: var(--lv); }
    .mem { display: grid; grid-template-columns: 52px auto 1fr auto; align-items: center; gap: 2px 10px; padding: 7px 10px; border-radius: 10px;
      background: rgb(var(--chip) / var(--chip-a)); }
    .mem .mn { font-weight: 600; }
    .mem .ms { grid-column: 2 / -1; font-size: 11.5px; color: rgb(var(--ink3)); }
    .mem .x { border: 0; background: transparent; color: rgb(var(--ink3)); font-size: 15px; cursor: pointer; border-radius: 6px; width: 24px; height: 24px; }
    .mem .x:hover { background: rgb(var(--chip) / var(--chip-hover-a)); color: rgb(var(--bad)); }
    /* A group's tags: Sluka's own, picked; your own words, held for a moderator's yes. */
    .tagpick { display: flex; flex-direction: column; gap: 8px; }
    .tagpick .ts { font-size: 11.5px; font-weight: 650; color: rgb(var(--ink3)); text-transform: uppercase; letter-spacing: .05em; }
    .tagpick .tchips { display: flex; flex-wrap: wrap; gap: 6px; }
    .tchip { border: 0; border-radius: 999px; padding: 4px 11px; font: inherit; font-size: 12px; background: rgb(var(--chip) / var(--chip-a));
      color: inherit; cursor: pointer; }
    .tchip:hover { background: rgb(var(--chip) / var(--chip-hover-a)); }
    .tchip[aria-pressed='true'] { background: rgb(var(--accent) / .16); color: rgb(var(--accent)); box-shadow: inset 0 0 0 1px rgb(var(--accent) / .45); }
    .tchip:disabled { opacity: .4; cursor: default; }
    .gtags { display: flex; flex-wrap: wrap; gap: 5px; }
    .gtag { font-size: 11px; padding: 2px 8px; border-radius: 999px; background: rgb(var(--accent) / .12); color: rgb(var(--accent)); white-space: nowrap; }
    .gtag.held { background: rgb(var(--warn) / .14); color: rgb(var(--warn)); }
    .gpic { width: 64px; height: 64px; border-radius: 16px; flex: none; display: grid; place-items: center; font: 700 26px/1 system-ui, sans-serif;
      color: #fff; background: linear-gradient(135deg, #5b8def, #2f5fd0 55%, #1f3f8f); background-size: cover; background-position: center; }
    .gpic.small { width: 30px; height: 30px; border-radius: 8px; font-size: 13px; }
    .gpic.has-picture { color: transparent; }
    .ghead { display: flex; gap: 14px; align-items: center; }
    /* Sluka social's texts: the guidelines, the privacy policy. */
    .doc { max-width: 760px; font-size: 13.5px; line-height: 1.6; }
    .doc h2 { margin: 6px 0 10px; font: italic 400 26px/1.2 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; }
    /* Their headings in Sluka's own type, as the panel's title. */
    .doc h3 { margin: 24px 0 6px; font: italic 400 20px/1.25 "Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", Georgia, serif; }
    .doc h4 { margin: 16px 0 4px; font: italic 400 16.5px/1.3 "Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", Georgia, serif;
      color: rgb(var(--ink2)); text-transform: none; letter-spacing: normal; }
    .doc p { margin: 6px 0; }
    .doc ul { margin: 4px 0 8px; padding-left: 20px; }
    .doc li { margin: 3px 0; }
    /* At the panel's foot, always to hand: the guidelines, the privacy policy, Sluka's terms -- plain words to click. */
    .side > .legal { display: flex; gap: 6px 16px; flex-wrap: wrap; justify-content: center; padding: 7px 12px 10px; font-size: 11.5px;
      border-top: 1px solid rgb(var(--ring) / var(--hair-a)); }
    .side > .legal button, .side > .legal a { border: 0; background: transparent; padding: 0; font: inherit; color: rgb(var(--ink3));
      text-decoration: none; cursor: pointer; }
    .side > .legal button:hover, .side > .legal a:hover { color: rgb(var(--accent)); text-decoration: underline; }
    .side > .legal :focus-visible { outline: 2px solid rgb(126 168 255); outline-offset: 2px; border-radius: 3px; }
    .side[data-view='game'] > .legal, .side[data-view='karaoke'] > .legal { display: none; }
    .doclinks { display: flex; gap: 14px; flex-wrap: wrap; font-size: 12px; }
    .doclinks button { border: 0; background: transparent; padding: 0; font: inherit; color: rgb(var(--accent)); cursor: pointer; }
    .doclinks button:hover { text-decoration: underline; }
    .codebox { display: flex; align-items: center; gap: 8px; padding: 8px 10px; border-radius: 10px; background: rgb(var(--chip) / var(--chip-a)); }
    .codebox b { flex: 1; font: 700 16px/1 ui-monospace, Consolas, monospace; letter-spacing: .1em; }
    .prof .gbtns { display: flex; gap: 8px; flex-wrap: wrap; }
    /* (0.20.8) The one big button to Groups & ranking, and its menu's big buttons. */
    .hubbtn { display: flex; align-items: center; gap: 14px; width: 100%; padding: 14px 16px; border: 0; border-radius: 16px; cursor: pointer;
      text-align: left; font: inherit; color: rgb(var(--ink)); background: linear-gradient(135deg, rgb(var(--chip) / calc(var(--chip-a) + .05)),
      rgb(var(--chip) / var(--chip-a))); box-shadow: 0 0 0 1px rgb(var(--ring) / var(--ring-a)), 0 2px 8px rgb(var(--shade) / .08);
      transition: transform .12s ease, box-shadow .12s ease; }
    .hubbtn:hover { transform: translateY(-1px); box-shadow: 0 0 0 1px rgb(var(--ring) / calc(var(--ring-a) + .1)), 0 6px 16px rgb(var(--shade) / .14); }
    .hubbtn .more { margin-left: auto; font-size: 22px; color: rgb(var(--ink3)); }
    .hubic { flex: none; width: 44px; height: 44px; border-radius: 12px; display: grid; place-items: center; color: #fff;
      background: linear-gradient(135deg, #5b5fd6, #8a4fd6); box-shadow: 0 3px 8px rgb(91 95 214 / .35); }
    .hubic svg { width: 24px; height: 24px; }
    .hubtx { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
    .hubt { font: italic 700 19px/1.2 "Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", Georgia, "Times New Roman", serif; }
    .hubs { font-size: 12.5px; color: rgb(var(--ink3)); }
    .hubtiles { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin-top: 10px; }
    .hub .groups { gap: 10px !important; }
    .hub .groups .grp { padding: 14px 18px; gap: 18px; border-radius: 18px; min-height: 88px; background: rgb(var(--chip) / var(--chip-a));
      box-shadow: 0 0 0 1px rgb(var(--ring) / var(--ring-a)); transition: transform .12s ease, box-shadow .12s ease; }
    .hub .groups .grp:hover { transform: translateY(-1px); box-shadow: 0 0 0 1px rgb(var(--ring) / calc(var(--ring-a) + .1)), 0 6px 16px rgb(var(--shade) / .12); }
    .hub .groups .gpic.small { width: 58px; height: 58px; border-radius: 15px; font-size: 25px; color: #fff; }
    .hub .groups .gn { font: italic 700 21px/1.2 "Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", Georgia, "Times New Roman", serif; }
    .hub .groups .gtag { font-size: 12.5px; padding: 3px 10px; }
    .hub .groups .tag { font-size: 12px; padding: 4px 9px; }
    .hub .groups .gc { font-size: 14px; }
    .hub .groups .note { padding: 14px 18px; font-size: 13px; }
    .hubtile { display: flex; flex-direction: column; align-items: flex-start; gap: 10px; padding: 20px 20px 18px; min-height: 150px; border: 0;
      border-radius: 18px; cursor: pointer; text-align: left; font: inherit; color: rgb(var(--ink)); background: rgb(var(--chip) / var(--chip-a));
      box-shadow: 0 0 0 1px rgb(var(--ring) / var(--ring-a)); transition: transform .12s ease, box-shadow .12s ease; }
    .hubtile:hover { transform: translateY(-2px); box-shadow: 0 0 0 1px rgb(var(--ring) / calc(var(--ring-a) + .1)), 0 8px 20px rgb(var(--shade) / .14); }
    .hubtile:focus-visible, .hubbtn:focus-visible { outline: 2px solid #5b5fd6; outline-offset: 2px; }
    .hubtile .hubic { width: 52px; height: 52px; border-radius: 14px; }
    .hubtile .hubic svg { width: 28px; height: 28px; }
    .hubtile[data-tile='make'] .hubic { background: linear-gradient(135deg, #1f9a57, #12a5c0); box-shadow: 0 3px 8px rgb(31 154 87 / .3); }
    .hubtile[data-tile='code'] .hubic { background: linear-gradient(135deg, #2f6fdb, #5b5fd6); box-shadow: 0 3px 8px rgb(47 111 219 / .3); }
    .hubtile[data-tile='find'] .hubic { background: linear-gradient(135deg, #c63fb5, #ec6fa5); box-shadow: 0 3px 8px rgb(198 63 181 / .3); }
    .hubtile[data-tile='rank'] .hubic { background: linear-gradient(135deg, #f5c233, #d4890d); box-shadow: 0 3px 8px rgb(212 137 13 / .35); }
    .hubtile .hubt { font-size: 21px; }
    .hubmod { display: flex; justify-content: center; margin-top: 18px; }
    .hubmod .linkish { display: inline-flex; align-items: center; gap: 6px; border: 0; background: none; cursor: pointer; font: inherit;
      font-size: 12.5px; color: rgb(var(--ink3)); padding: 4px 8px; border-radius: 8px; }
    .hubmod .linkish:hover { color: rgb(var(--ink2)); background: rgb(var(--chip) / var(--chip-a)); }
    /* Each one's picture in the ranking, in its frame: its orbit, stars and stone, smaller. */
    .rank .rpic { width: 64px; height: 66px; position: relative; flex: none; }
    .rank .rpic .picwrap { position: absolute; left: 50%; top: 50%; margin: 0 !important; transform: translate(-50%, -58%) scale(.66); }
    .rank .rpic .picwrap.top { transform: translate(-50%, -44%) scale(.6); }
    .rank .rpic .picwrap.simple { transform: translate(-50%, -50%) scale(.66); }
    /* A group's members: each with their picture in its frame, smaller. */
    .mem .rpic { width: 52px; height: 54px; position: relative; }
    .mem .rpic .picwrap { position: absolute; left: 50%; top: 50%; margin: 0 !important; transform: translate(-50%, -58%) scale(.54); }
    .mem .rpic .picwrap.top { transform: translate(-50%, -44%) scale(.5); }
    .mem .rpic .picwrap.simple { transform: translate(-50%, -50%) scale(.56); }
    .rank { display: grid; grid-template-columns: 34px 64px auto 1fr auto; align-items: center; gap: 10px; padding: 6px 12px; border-radius: 12px;
      border: 0; width: 100%; text-align: left; background: rgb(var(--chip) / var(--chip-a)); color: inherit; font: inherit; cursor: pointer; }
    .rank:hover { background: rgb(var(--chip) / var(--chip-hover-a)); }
    .rank.you { box-shadow: inset 0 0 0 1.5px rgb(var(--good) / .7); cursor: default; }
    .rank .rk { font-weight: 700; color: rgb(var(--ink3)); text-align: right; }
    .rank .rn { font-weight: 600; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .rank .rx { font-size: 11.5px; color: rgb(var(--ink3)); white-space: nowrap; }
    .rank .roman, .who .roman { font: 700 10.5px/1 system-ui, sans-serif; padding: 2px 5px; border-radius: 5px; color: #fff; background: var(--lv);
      margin-left: 6px; }
    .mem.clickable { cursor: pointer; }
    .mem.clickable:hover { background: rgb(var(--chip) / var(--chip-hover-a)); }
    .pic.blurred { filter: blur(6px); }
    .soc-view .prof { padding-top: 6px; }
    .soc-view textarea, .away textarea { font: inherit; padding: 7px 9px; border-radius: 8px; border: 1px solid rgb(var(--ring) / .35); min-height: 74px;
      resize: vertical; background: rgb(var(--bg)); color: rgb(var(--ink)); }
    .home .buttons { display: flex; flex-direction: column; gap: 8px; }
    .long {
      position: relative;
      display: flex;
      align-items: center;
      gap: 10px;
      width: 100%;
      min-height: 46px;
      margin: 0;
      padding: 0 12px;
      border: 0;
      border-radius: 12px;
      background: rgb(var(--chip) / var(--chip-a));
      box-shadow: inset 0 0 0 1px rgb(var(--ring) / var(--hair-a));
      color: rgb(var(--ink));
      font: inherit;
      font-size: 13.5px;
      text-align: left;
      cursor: pointer;
      transition: background-color .15s, box-shadow .15s, color .15s;
    }
    button.long:hover, .long.kara:hover { background: rgb(var(--chip) / var(--chip-hover-a)); }
    .long:focus-visible, .long button:focus-visible { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
    .long svg { width: 16px; height: 16px; flex: none; display: block; }
    .long .nm { flex: 1; font-weight: 600; }
    .long .st { font-size: 12px; color: rgb(var(--ink3)); white-space: nowrap; }
    .long[aria-pressed='true'], .long.kara.on, .long.social.on {
      background: rgb(var(--good) / .14);
      box-shadow: inset 0 0 0 1px rgb(var(--good) / .55);
      color: rgb(var(--good));
    }
    .long[aria-pressed='true'] .st, .long.kara.on .st { color: rgb(var(--good)); }
    .long.kara { padding: 0 6px 0 0; cursor: default; }
    .long.kara .kt {
      flex: 1; display: flex; align-items: center; gap: 10px; min-height: 46px; padding: 0 6px 0 12px; border: 0; margin: 0;
      background: transparent; color: inherit; font: inherit; text-align: left; cursor: pointer; border-radius: 12px;
    }
    .long.kara .more {
      flex: none; width: 32px; height: 32px; border: 0; border-radius: 9px; padding: 0; display: grid; place-items: center;
      background: transparent; color: inherit; font: 700 16px/1 system-ui, sans-serif; letter-spacing: .04em; cursor: pointer;
    }
    .long.kara .more:hover, .long.kara .more[aria-expanded='true'] { background: rgb(var(--chip) / var(--chip-hover-a)); }
    /* The floating subtitles' ⋯ (0.22.0), over its button's right end, and the menu it opens: how many bars. */
    .subwrap { position: relative; }
    .subwrap.with-more .long.sub { padding-right: 46px; }
    .subwrap .sub-more {
      position: absolute; right: 7px; top: 50%; margin-top: -16px; width: 32px; height: 32px; border: 0; border-radius: 9px;
      padding: 0; display: grid; place-items: center; background: transparent; color: rgb(var(--ink));
      font: 700 16px/1 system-ui, sans-serif; letter-spacing: .04em; cursor: pointer;
    }
    .subwrap .sub-more[hidden] { display: none; }
    .subwrap .long.sub[aria-pressed='true'] ~ .sub-more { color: rgb(var(--good)); }
    .subwrap .sub-more:hover, .subwrap .sub-more[aria-expanded='true'] { background: rgb(var(--chip) / var(--chip-hover-a)); }
    .subwrap .sub-more:focus-visible { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
    .barsmenu {
      position: absolute; right: 0; bottom: calc(100% + 8px); z-index: 3; width: 270px; padding: 12px 12px 10px; border-radius: 14px;
      background: rgb(var(--bg)); color: rgb(var(--ink));
      box-shadow: 0 0 0 1px rgb(var(--ring) / .18), 0 10px 28px rgb(var(--shade) / var(--shade-a));
    }
    .barsmenu[hidden] { display: none; }
    .barsmenu h4 { margin: 0 0 8px; font-size: 12px; letter-spacing: .06em; text-transform: uppercase; color: rgb(var(--ink2)); }
    .barsmenu .tabs { margin: 0 0 8px; }
    .barsmenu .tabs button[aria-checked='true'] { background: rgb(var(--on)); color: rgb(var(--on-ink)); }
    .barsmenu p { margin: 0; font-size: 12px; color: rgb(var(--ink3)); }
    /* A bar's mark, as on the bar: Bar 1's the origin's -- green, ringed and pinned in gold -- the others' their number. */
    .mk {
      position: relative; flex: none; width: 18px; height: 18px; border-radius: 50%; display: grid; place-items: center;
      font: 700 10.5px/1 system-ui, 'Segoe UI', sans-serif; background: #2b2d31; color: #fff;
    }
    .mk.origin { background: #3aa76d; box-shadow: 0 0 0 1.5px #f2c14e; }
    .mk.origin::after {
      content: ''; position: absolute; right: -3px; top: -3px; width: 6px; height: 6px; border-radius: 1px;
      background: #f2c14e; transform: rotate(45deg);
    }
    .bartabs { display: flex; gap: 6px; margin: 0 12px 8px; }
    .bartabs[hidden] { display: none; }
    .bartabs button {
      flex: 1; border: 0; border-radius: 10px; padding: 6px 4px; font: inherit; font-size: 12.5px; font-weight: 700; cursor: pointer;
      background: transparent; color: rgb(var(--ink2)); box-shadow: inset 0 0 0 1px rgb(var(--ring) / .22);
      display: flex; gap: 6px; align-items: center; justify-content: center; white-space: nowrap;
    }
    .bartabs button:hover { color: rgb(var(--ink)); }
    .bartabs button[aria-selected='true'] { box-shadow: inset 0 0 0 2px rgb(var(--good)); color: rgb(var(--good)); background: rgb(var(--good) / .08); }
    .bartabs button:focus-visible { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
    .tabs[hidden], .body[hidden] { display: none; }
    .barpane .opt { display: flex; gap: 8px; align-items: flex-start; margin: 8px 0 4px; cursor: pointer; }
    .barpane .opt input { margin-top: 3px; }
    .barpane .opt .s { display: block; font-size: 12px; color: rgb(var(--ink3)); }
    .barpane .keyrow { display: flex; gap: 6px; margin: 4px 0 4px 24px; }
    .barpane .keyrow .grow, .barpane .keyrow .region { flex: 1; min-width: 0; }
    .barpane input[type='password'], .barpane input.region {
      height: 30px; border-radius: 8px; border: 0; padding: 0 9px; font: inherit; color: rgb(var(--ink));
      background: rgb(var(--field)); box-shadow: inset 0 0 0 1px rgb(var(--ring) / .2);
    }
    .barpane .keynote { margin-left: 24px; }
    .barpane .keynote:empty { display: none; }
    .barpane .keynote[data-error='1'] { color: rgb(var(--bad)); }
    .barpane .lastline { margin-top: 12px; padding: 10px 12px; border-radius: 12px; background: rgb(var(--chip) / var(--chip-a)); font-size: 12.5px; overflow-wrap: anywhere; }
    .barpane .lastline .bad { color: rgb(var(--bad)); }
    .dot {
      position: absolute;
      right: 10px;
      top: 50%;
      margin-top: -4px;
      width: 8px;
      height: 8px;
      border-radius: 50%;
      display: none;
    }
    .long.game .st { margin-right: 14px; }
    .dot[data-tone] { display: block; }
    .dot[data-tone='live'] { background: rgb(92 201 138); }
    .dot[data-tone='wait'] { background: rgb(224 166 74); }
    .dot[data-tone='other'] { background: rgb(126 168 255); }
    .dot[data-tone='bad'] { background: rgb(230 98 84); }
    /* A menu shown in the side panel: the panel's own frame, its head the panel's. */
    .side .panel {
      position: static; width: auto; max-height: none; flex: 1; min-height: 0; border-radius: 0; box-shadow: none; background: transparent;
    }
    .side .panel > header { display: none; }
    .kara-view { flex: 1; min-height: 0; overflow: auto; padding: 0 16px 16px; }
    @media print { .edge, .panel { display: none !important; } }

    /* ---------------------------------------------------------- the menu, in Sluka's card palettes */

    .theme {
      --bg: 255 255 255; --ring: 33 32 28; --ring-a: .14; --shade: 33 32 28; --shade-a: .16;
      --ink: 33 32 28; --body: 52 51 46; --ink2: 83 82 76; --ink3: 120 118 112;
      --chip: 33 32 28; --chip-a: .06; --chip-hover-a: .1; --hair-a: .1; --field: 255 255 255;
      --on: 33 32 28; --on-ink: 255 255 255; --accent: 36 89 199; --good: 31 154 87; --warn: 176 110 20; --bad: 196 62 50;
      --pick: 36 89 199; --pick-a: .09;
    }
    .theme[data-theme='dark'] {
      --bg: 25 25 24; --ring: 255 255 255; --ring-a: .2; --shade: 0 0 0; --shade-a: .4;
      --ink: 242 240 235; --body: 222 219 212; --ink2: 181 179 173; --ink3: 146 144 137;
      --chip: 255 255 255; --chip-a: .07; --chip-hover-a: .12; --hair-a: .09; --field: 26 26 25;
      --on: 242 240 235; --on-ink: 26 24 21; --accent: 126 168 255; --good: 92 201 138; --warn: 232 178 92; --bad: 240 120 106;
      --pick: 126 168 255; --pick-a: .14;
    }
    .panel {
      position: fixed;
      z-index: 2147483001;
      box-sizing: border-box;
      width: min(400px, calc(100vw - 16px));
      max-height: min(620px, calc(100vh - 72px));
      display: flex;
      flex-direction: column;
      border-radius: 14px;
      background: rgb(var(--bg));
      color: rgb(var(--ink));
      box-shadow: 0 0 0 1px rgb(var(--ring) / var(--ring-a)), 0 14px 36px rgb(var(--shade) / var(--shade-a));
      font: 13px/1.45 system-ui, 'Segoe UI', sans-serif;
      -webkit-font-smoothing: antialiased;
      overflow: hidden;
    }
    .panel * { box-sizing: border-box; }
    header { display: flex; align-items: center; gap: 8px; padding: 12px 12px 8px 16px; }
    h2 { margin: 0; font-size: 15px; font-weight: 650; letter-spacing: -.005em; flex: 1; }
    .pill {
      display: inline-block; margin-left: 6px; padding: 1px 8px; border-radius: 999px; vertical-align: 1px;
      font-size: 11px; font-weight: 600; background: rgb(var(--chip) / var(--chip-a)); color: rgb(var(--ink2));
    }
    .pill[data-tone='live'] { color: rgb(var(--good)); }
    .pill[data-tone='wait'] { color: rgb(var(--warn)); }
    .pill[data-tone='bad'] { color: rgb(var(--bad)); }
    .pill[data-tone='other'] { color: rgb(var(--accent)); }
    .icon {
      width: 28px; height: 28px; border: 0; border-radius: 8px; padding: 0; display: grid; place-items: center;
      background: transparent; color: rgb(var(--ink2)); cursor: pointer; font: inherit;
    }
    .icon:hover { background: rgb(var(--chip) / var(--chip-hover-a)); color: rgb(var(--ink)); }
    .icon svg { width: 14px; height: 14px; }
    .tabs { display: flex; gap: 4px; margin: 0 12px 8px; padding: 3px; border-radius: 999px; background: rgb(var(--chip) / var(--chip-a)); }
    .tabs button {
      flex: 1; border: 0; border-radius: 999px; padding: 5px 6px; background: transparent; color: rgb(var(--ink2));
      font: inherit; font-size: 12.5px; font-weight: 600; cursor: pointer; white-space: nowrap;
    }
    .tabs button:hover { color: rgb(var(--ink)); }
    .tabs button[aria-selected='true'] { background: rgb(var(--on)); color: rgb(var(--on-ink)); }
    .body { overflow: auto; padding: 2px 16px 12px; flex: 1; min-height: 0; }
    p { margin: 6px 0 10px; color: rgb(var(--body)); }
    .small { font-size: 12px; color: rgb(var(--ink3)); }
    .row { display: flex; gap: 6px; align-items: center; margin: 8px 0; }
    .row > .grow { flex: 1; min-width: 0; }
    select, input[type='text'] {
      height: 30px; border-radius: 8px; border: 0; padding: 0 9px; font: inherit; color: rgb(var(--ink));
      background: rgb(var(--field)); box-shadow: inset 0 0 0 1px rgb(var(--ring) / .2); min-width: 0;
    }
    select:focus-visible, input[type='text']:focus-visible, .btn:focus-visible, .tabs button:focus-visible, .icon:focus-visible,
    summary:focus-visible, .t:focus-visible { outline: 2px solid rgb(var(--accent)); outline-offset: 1px; }
    input.code { font-family: ui-monospace, Consolas, monospace; font-size: 12px; }
    .btn {
      height: 30px; padding: 0 12px; border: 0; border-radius: 999px; font: inherit; font-weight: 600; cursor: pointer;
      background: rgb(var(--chip) / var(--chip-a)); color: rgb(var(--ink)); white-space: nowrap;
      box-shadow: inset 0 0 0 1px rgb(var(--ring) / .12);
    }
    .btn:hover { background: rgb(var(--chip) / var(--chip-hover-a)); }
    .btn.primary { background: rgb(var(--on)); color: rgb(var(--on-ink)); box-shadow: none; }
    .btn.primary:hover { filter: brightness(1.08); }
    .btn.quiet { background: transparent; box-shadow: none; color: rgb(var(--accent)); padding: 0 4px; height: 24px; font-weight: 600; }
    .btn[disabled] { opacity: .45; cursor: default; }
    .card { margin: 8px 0; padding: 10px 12px; border-radius: 10px; background: rgb(var(--chip) / var(--chip-a)); }
    .card b { font-weight: 650; }
    .state, .boxstate { display: flex; gap: 8px; align-items: center; }
    .state .what, .boxstate .what { flex: 1; min-width: 0; }
    .state .name, .boxstate .name { font-weight: 650; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .state .how, .boxstate .how { font-size: 12px; color: rgb(var(--ink2)); }
    .state .how[data-tone='bad'], .boxstate .how[data-tone='bad'] { color: rgb(var(--bad)); }
    .state .how[data-tone='live'], .boxstate .how[data-tone='live'] { color: rgb(var(--good)); }
    .bar { height: 4px; border-radius: 2px; background: rgb(var(--chip) / .12); overflow: hidden; margin-top: 8px; }
    .bar i { display: block; height: 100%; width: 0; background: rgb(var(--accent)); transition: width .2s; }
    .head { display: flex; align-items: baseline; gap: 8px; margin: 12px 0 4px; }
    .head h3 { margin: 0; font-size: 12px; font-weight: 650; text-transform: uppercase; letter-spacing: .06em; color: rgb(var(--ink2)); flex: 1; }
    ol.threads { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 4px; }
    .t {
      display: flex; gap: 8px; align-items: flex-start; padding: 7px 8px 7px 6px; border-radius: 10px; cursor: pointer;
      box-shadow: inset 0 0 0 1px rgb(var(--ring) / .1);
    }
    .t:hover { background: rgb(var(--chip) / var(--chip-a)); }
    .t[aria-selected='true'] { background: rgb(var(--pick) / var(--pick-a)); box-shadow: inset 0 0 0 1.5px rgb(var(--pick) / .7); }
    .t.fresh .line { animation: fresh .6s ease-out; }
    @keyframes fresh { from { background: rgb(var(--pick) / .22); } to { background: transparent; } }
    .t input { margin: 3px 2px 0; accent-color: rgb(var(--pick)); cursor: pointer; flex: none; }
    .t .tx { flex: 1; min-width: 0; }
    .t .line {
      color: rgb(var(--ink)); font-size: 14px; line-height: 1.45; overflow-wrap: anywhere; border-radius: 4px;
      display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; min-height: 1.45em;
    }
    .t .line.none { color: rgb(var(--ink3)); font-style: italic; font-size: 12.5px; }
    .t .meta { display: flex; gap: 6px; align-items: baseline; margin-top: 2px; font-size: 11px; color: rgb(var(--ink3)); min-width: 0; }
    .t .nm { font-weight: 600; color: rgb(var(--ink2)); white-space: nowrap; }
    .t .cd { font-family: ui-monospace, Consolas, monospace; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; min-width: 0; }
    .t .ct { white-space: nowrap; }
    .tag { padding: 0 6px; border-radius: 999px; font-size: 10.5px; font-weight: 650; white-space: nowrap; }
    .tag.sug { background: rgb(var(--good) / .14); color: rgb(var(--good)); }
    .tag.got { background: rgb(var(--pick) / .16); color: rgb(var(--pick)); }
    .hint { font-size: 12px; color: rgb(var(--ink3)); margin: 6px 2px; }
    details { margin: 10px 0 0; border-top: 1px solid rgb(var(--ring) / var(--hair-a)); padding-top: 8px; }
    summary { cursor: pointer; font-weight: 600; color: rgb(var(--ink2)); list-style: none; padding: 2px 0; border-radius: 6px; }
    summary::-webkit-details-marker { display: none; }
    summary::before { content: '▸'; display: inline-block; width: 1em; transition: transform .15s; }
    details[open] > summary::before { transform: rotate(90deg); }
    label.opt { display: flex; gap: 8px; align-items: flex-start; margin: 7px 0; cursor: pointer; color: rgb(var(--body)); }
    label.opt input { margin: 2px 0 0; accent-color: rgb(var(--pick)); }
    label.opt small { display: block; color: rgb(var(--ink3)); font-size: 11.5px; }
    .field { display: grid; grid-template-columns: 1fr auto; gap: 8px; align-items: center; margin: 7px 0; color: rgb(var(--body)); }
    .field small { display: block; color: rgb(var(--ink3)); font-size: 11.5px; }
    pre.log {
      margin: 6px 0 0; padding: 8px; border-radius: 8px; max-height: 160px; overflow: auto; white-space: pre-wrap; overflow-wrap: anywhere;
      font: 11px/1.45 ui-monospace, Consolas, monospace; background: rgb(var(--chip) / var(--chip-a)); color: rgb(var(--ink2));
    }
    .err { color: rgb(var(--bad)); font-size: 12px; margin: 6px 0; }
    footer {
      padding: 8px 16px 10px; border-top: 1px solid rgb(var(--ring) / var(--hair-a)); font-size: 12px; color: rgb(var(--ink3));
      display: flex; gap: 6px; min-width: 0;
    }
    footer .txt { color: rgb(var(--ink)); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; min-width: 0; }
    .presets { display: flex; gap: 6px; flex-wrap: wrap; margin: 6px 0; }
    .field select { max-width: 210px; }
    .field select.wide { max-width: 258px; }
    .read {
      margin: 8px 0 2px; color: rgb(var(--ink)); font-size: 14px; line-height: 1.45; overflow-wrap: anywhere; white-space: pre-line;
      display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden;
    }
    .read.none { color: rgb(var(--ink3)); font-style: italic; font-size: 12.5px; }
    .note { font-size: 12px; color: rgb(var(--ink3)); margin: -2px 0 8px; }
    .note[data-tone='bad'] { color: rgb(var(--bad)); }
    .card .row { margin: 8px 0 0; }
    .keys { margin: 8px 0 10px; padding: 9px 12px 7px; border-radius: 10px; background: rgb(var(--chip) / var(--chip-a)); }
    .keys .keyshead { font-weight: 650; margin-bottom: 3px; }
    .keys .keyshead small { display: block; font-weight: 400; font-size: 12px; color: rgb(var(--ink3)); }
    .keyrow { display: grid; grid-template-columns: 1fr auto 22px; gap: 6px; align-items: center; padding: 3px 0; }
    .keyrow .key {
      min-width: 132px; padding: 4px 9px; border-radius: 7px; border: 1px solid rgb(var(--ring) / var(--ring-a));
      background: rgb(var(--field)); color: rgb(var(--ink)); font: 600 12.5px/1.35 inherit; cursor: pointer; text-align: center;
    }
    .keyrow .key.none { color: rgb(var(--ink3)); font-weight: 400; }
    .keyrow .key.listening { border-color: rgb(var(--accent)); color: rgb(var(--accent)); font-weight: 600; }
    .keyrow .key:focus-visible { outline: 2px solid rgb(var(--accent)); outline-offset: 1px; }
    .keyrow .x { width: 22px; height: 22px; padding: 0; border: 0; background: none; color: rgb(var(--ink3)); cursor: pointer;
      border-radius: 6px; font-size: 15px; line-height: 22px; }
    .keyrow .x:hover { background: rgb(var(--chip) / var(--chip-hover-a)); color: rgb(var(--ink)); }
    .keys .note { margin: 4px 0 0; }
    .dl { margin: 8px 0; padding: 9px 12px; border-radius: 10px; background: rgb(var(--chip) / var(--chip-a)); }
    .dl .dlhead { display: flex; gap: 6px; align-items: baseline; flex-wrap: wrap; }
    .dl .dlhead b { font-weight: 650; }
    .dl .dlhead .size { margin-left: auto; font-size: 12px; color: rgb(var(--ink3)); white-space: nowrap; }
    .dl .model { font-size: 11.5px; color: rgb(var(--ink2)); }
    .dl .about { font-size: 12px; color: rgb(var(--body)); margin-top: 3px; }
    .dl .src { font-size: 11px; color: rgb(var(--ink3)); margin-top: 6px; overflow-wrap: anywhere; user-select: text; }
    .dl .row { margin: 7px 0 0; }
    .dl .bar { margin-top: 7px; }
    .dl .st { font-size: 12px; color: rgb(var(--ink2)); margin-top: 4px; }
    .dl .st[data-tone='bad'] { color: rgb(var(--bad)); }
    .dl .st[data-tone='live'] { color: rgb(var(--good)); }
    .tag.warn { background: rgb(var(--warn) / .16); color: rgb(var(--warn)); }
    .needs { margin: 10px 0; padding: 9px 12px; border-radius: 10px; box-shadow: inset 0 0 0 1px rgb(var(--warn) / .5); background: rgb(var(--warn) / .07); }
    .needs > b { font-weight: 650; }
    .needs ul { margin: 4px 0 2px; padding-left: 17px; }
    .needs li { margin: 4px 0; font-size: 12px; color: rgb(var(--body)); }
    .needs li b { font-weight: 650; }
    .needs .small { margin-top: 4px; }
    .xlate-status { color: rgb(var(--warn, 176 98 0)); margin-top: 4px; }
    .sec { margin: 14px 0 2px; font-size: 12px; font-weight: 650; text-transform: uppercase; letter-spacing: .06em; color: rgb(var(--ink2)); }
  `;

  const SUBTITLES = '<svg viewBox="0 0 16 16" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">'
    + '<rect x="1.4" y="4.6" width="13.2" height="8" rx="2.2" stroke-width="1.5"/>'
    + '<path d="M4.2 7.4h4.2M10.2 7.4h1.6M4.2 10h2.2M8.2 10h3.6" stroke-width="1.4"/>'
    + '<path d="M5.6 2.2h4.8" stroke-width="1.4" opacity=".6"/></g></svg>';
  const GAMEPAD = '<svg viewBox="0 0 16 16" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">'
    + '<path d="M5.2 4.6h5.6a3.4 3.4 0 0 1 3.3 4.2l-.55 2.3a1.5 1.5 0 0 1-2.6.65L9.8 10.4H6.2l-1.15 1.35a1.5 1.5 0 0 1-2.6-.65L1.9 8.8a3.4 3.4 0 0 1 3.3-4.2z" stroke-width="1.4"/>'
    + '<path d="M4.9 6.8v2.2M3.8 7.9H6" stroke-width="1.3"/></g>'
    + '<circle cx="10.7" cy="7.2" r=".85" fill="currentColor"/><circle cx="12.1" cy="8.7" r=".85" fill="currentColor"/></svg>';
  const CLOSE = '<svg viewBox="0 0 14 14" aria-hidden="true"><path d="M3.5 3.5l7 7M10.5 3.5l-7 7" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>';
  // The side panel's (0.17.3): back, the handle's arrow, karaoke's note.
  const BACK = '<svg viewBox="0 0 14 14" aria-hidden="true"><path d="M8.5 3L4.5 7l4 4" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const CHEVRON = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M4.5 2.5L8 6l-3.5 3.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const KARAOKE = '<svg viewBox="0 0 16 16" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.3">'
    + '<rect x="5.5" y="1.5" width="5" height="8" rx="2.5"/><path d="M3.5 7.5a4.5 4.5 0 0 0 9 0M8 12v2.5M5.5 14.5h5"/></g></svg>';
  // Sluka game & social's (0.17.5): its button, and the lock over its features while it is off.
  const SOCIAL = '<svg viewBox="0 0 16 16" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.3">'
    + '<circle cx="6" cy="5.2" r="2.3"/><path d="M1.8 13.5a4.2 4.2 0 0 1 8.4 0"/><path d="M10.4 3.1a2.3 2.3 0 0 1 0 4.3M12 9.6a4.2 4.2 0 0 1 2.2 3.9"/></g></svg>';
  const LOCK = '<svg viewBox="0 0 64 64" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">'
    + '<path d="M20 28v-8a12 12 0 0 1 24 0v8" stroke-width="4"/><rect x="12" y="28" width="40" height="28" rx="6" stroke-width="4"/>'
    + '<path d="M32 39v6" stroke-width="4.5"/></g><circle cx="32" cy="38.5" r="3.6" fill="currentColor"/></svg>';
  const UNLOCK = '<svg viewBox="0 0 64 64" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">'
    + '<path d="M20 28v-8a12 12 0 0 1 23.4-3.7" stroke-width="4"/><rect x="12" y="28" width="40" height="28" rx="6" stroke-width="4"/>'
    + '<path d="M32 39v6" stroke-width="4.5"/></g><circle cx="32" cy="38.5" r="3.6" fill="currentColor"/></svg>';
  const EYE = '<svg viewBox="0 0 16 16" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">'
    + '<path d="M1.5 8s2.4-4.5 6.5-4.5S14.5 8 14.5 8 12.1 12.5 8 12.5 1.5 8 1.5 8z"/><circle cx="8" cy="8" r="2"/></g></svg>';
  const SHIELD_SMALL = '<svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" '
    + 'stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l7.5 3v5.5c0 4.6-3.2 8.3-7.5 9.5-4.3-1.2-7.5-4.9-7.5-9.5V6z"/></svg>';
  const SHIELD = '<svg viewBox="0 0 24 24" width="40" height="40" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" '
    + 'stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l7.5 3v5.5c0 4.6-3.2 8.3-7.5 9.5-4.3-1.2-7.5-4.9-7.5-9.5V6z"/>'
    + '<path d="M8.6 12.2l2.4 2.4 4.6-4.8"/></svg>';
  const DOC_ICON = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" '
    + 'stroke-linecap="round" stroke-linejoin="round"><path d="M14 3.5H7a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8.5z"/>'
    + '<path d="M14 3.5v5h5M9 13h6M9 16.5h4"/></svg>';
  const SLIDERS = '<svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" '
    + 'stroke-linecap="round"><path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/>'
    + '<circle cx="17" cy="18" r="2"/></svg>';
  const EYE_OFF = '<svg viewBox="0 0 16 16" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">'
    + '<path d="M6.2 3.8A6.6 6.6 0 0 1 8 3.5c4.1 0 6.5 4.5 6.5 4.5a11 11 0 0 1-1.9 2.4M4.1 5.1A11.4 11.4 0 0 0 1.5 8S3.9 12.5 8 12.5a6.4 6.4 0 0 0 3-.8M2 2l12 12"/></g></svg>';
  /** A level's colours, by its tens (social.py TIERS); and the achievements' gems (social.py GEMS). */
  const TIER_COLOURS = { gray: '#8a8f98', green: '#1f9a57', cyan: '#12a5c0', blue: '#2f6fdb', purple: '#7b4fd6', magenta: '#c63fb5',
    pink: '#ec6fa5', yellow: '#d4ac0d', orange: '#e8822a', red: '#d8323c' };
  const GEM_COLOURS = { bronze: '#b0743c', silver: '#a9b3bd', gold: '#d9a82b', emerald: '#1fa36a', diamond: '#6fd0ee', amethyst: '#9b59d0',
    sapphire: '#2f5fd0', opal: '#c8a7e0', ruby: '#d0233c' };
  const GEM_NAMES = { bronze: 'Bronze', silver: 'Silver', gold: 'Gold', emerald: 'Emerald', diamond: 'Diamond', amethyst: 'Amethyst',
    sapphire: 'Sapphire', opal: 'Opal', ruby: 'Ruby' };
  /** How long the opened lock stays before your profile takes its place. */
  const UNLOCK_MS = 1500;
  /** The code pages a game's text that is not Unicode may be in: LunaTranslator's, in its order. */
  const CODEPAGES = [
    [932, 'Japanese (Shift-JIS, 932)'], [65001, 'UTF-8 (65001)'], [936, 'Chinese, simplified (GBK, 936)'],
    [950, 'Chinese, traditional (Big5, 950)'], [949, 'Korean (949)'], [1258, 'Vietnamese (1258)'], [874, 'Thai (874)'],
    [1256, 'Arabic (1256)'], [1255, 'Hebrew (1255)'], [1254, 'Turkish (1254)'], [1253, 'Greek (1253)'], [1257, 'Baltic (1257)'],
    [1250, 'Central European (1250)'], [1251, 'Cyrillic (1251)'], [1252, 'Western (1252)'], [437, 'English (437)'],
    [0, 'As each hook finds it'],
  ];
  const AGAIN = '<svg viewBox="0 0 14 14" aria-hidden="true"><path d="M11.6 7a4.6 4.6 0 1 1-1.35-3.25M11.6 2.2v2.6H9" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  /** The screen's readers (ocrd.py's): what the menu calls each, and "auto"'s order. */
  const READERS = [
    ['auto', 'Auto (the best one here)'], ['builtin', 'Sluka’s own — offline'],
    ['windows', 'Windows’ OCR — offline'], ['lens', 'Google Lens — online'],
  ];
  const READER_NAMES = { builtin: 'Sluka’s own OCR', windows: 'Windows’ OCR', lens: 'Google Lens' };
  /** The Screen tab's keys (hotkeys.py's actions), in the order shown. */
  const KEY_ACTIONS = [['read', 'Read the box now'], ['select', 'Select the text box'], ['once', 'Read a box once'],
    ['toggle', 'Start or stop reading'], ['pause', 'Pause the game: on or off'], ['freeze', 'Freeze the line: on or off']];
  /** Sluka Vision's readers, Google Lens first (the best at a whole window), and its keys (vision.py's). */
  const VISION_READERS = [
    ['lens', 'Google Lens — online (best)'], ['builtin', 'Sluka’s own — offline'],
    ['windows', 'Windows’ OCR — offline'],
  ];
  const VISION_KEYS = [['read', 'Read the window'], ['auto', 'Read by itself: on or off'], ['clear', 'Put the words away'],
    ['pause', 'Pause the game: on or off'], ['freeze', 'Freeze the picture: on or off']];
  const VISION_STATES = {
    reading: ['Reading the window…', 'live'], waiting: ['Watching the window', 'live'], idle: ['', ''],
    picking: ['Click on the game’s window now…', 'wait'], behind: ['Waiting: another program’s window is in front of the game', 'wait'],
    hidden: ['Waiting: the game’s window is minimized', 'wait'], nopicture: ['No picture of the window could be taken', 'bad'],
    failed: ['Could not be read', 'bad'],
  };
  /** Keys that are only a modifier (or a lock): waited past for the key pressed with them. */
  const MODIFIER_CODES = new Set([16, 17, 18, 20, 91, 92, 93, 144, 229]);
  const AUTO_ORDER = ['builtin', 'windows'];
  /** Said where Google Lens is chosen and has not had its yes yet (lensask.py: asked once, before it first reads). */
  const LENS_ASKS = 'Sluka asks first, before any picture goes to Google; until then an offline reader reads.';

  /* ------------------------------------------------------------------ small helpers */

  function el(tag, props = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props)) {
      if (value === undefined || value === null || value === false) continue;
      if (key === 'class') node.className = value;
      else if (key === 'text') node.textContent = value;
      else if (key === 'html') node.innerHTML = value; // only the app's own icons
      else if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
      else if (key === 'dataset') Object.assign(node.dataset, value);
      else node.setAttribute(key, value === true ? '' : String(value));
    }
    for (const child of children.flat()) if (child !== null && child !== undefined && child !== false) node.append(child);
    return node;
  }

  async function call(name, body = {}) {
    try {
      return await shim.api(name, body);
    } catch (err) {
      return { ok: false, error: String(err?.message || err) };
    }
  }

  function ago(at) {
    if (!at) return '';
    const s = Math.max(0, Math.round(Date.now() / 1000 - at));
    if (s < 5) return 'just now';
    if (s < 60) return `${s} s ago`;
    const m = Math.round(s / 60);
    return m < 60 ? `${m} min ago` : `${Math.round(m / 60)} h ago`;
  }

  /** Whether the page under the dock is dark: the menu takes Sluka's dark card there, else the light one. */
  function pageIsDark() {
    const seen = (node) => {
      if (!node) return null;
      const color = getComputedStyle(node).backgroundColor || '';
      const m = color.match(/rgba?\(([^)]+)\)/);
      if (!m) return null;
      const [r, g, b, a = 1] = m[1].split(/[ ,/]+/).filter(Boolean).map(Number);
      if (!(a > 0.5)) return null;
      return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255 < 0.45;
    };
    const found = seen(document.body) ?? seen(document.documentElement);
    if (found !== null) return found;
    return matchMedia('(prefers-color-scheme: dark)').matches;
  }

  /* ------------------------------------------------------------------ the dock */

  let host = null;
  let root = null;
  let edge = null;
  let side = null;
  let handle = null;
  let views = null;
  let home = null;
  let sideTitle = null;
  let subButton = null;
  let gameButton = null;
  let karaButton = null;
  let karaToggle = null;
  let karaMore = null;
  /** The floating subtitles' ⋯ and the small menu it opens (how many bars), where there may be more than one. */
  let subMore = null;
  let bubble = null;
  /** Bars 2 to 5 (bars.py), as the app last said: {count, shown, most, bars, langs, keys}; null where there is one. */
  let barsState = null;
  let dot = null;
  let barOn = false;
  let karaOn = false;
  let socialOn = false;
  let socialShown = false;   // whether the profile is in the room (or the lock)
  let unlockTimer = 0;
  let profileTimer = 0;
  let room = null;
  let buttonsBox = null;
  /** The buttons moved as `change` moves them -- below the profile, or back to the foot -- sliding there. */
  function slideButtons(change) {
    if (!buttonsBox) return change();
    const before = buttonsBox.getBoundingClientRect().top;
    change();
    const after = buttonsBox.getBoundingClientRect().top;
    if (Math.abs(before - after) > 2 && buttonsBox.animate) {
      buttonsBox.animate([{ transform: `translateY(${before - after}px)` }, { transform: 'none' }],
        { duration: 650, easing: 'cubic-bezier(.2, .8, .2, 1)' });
    }
  }
  let socView = null;      // Sluka social's own view in the side panel (a group, making one, joining one)
  let socTitle = '';
  let socialButton = null;
  let locked = null;
  let barBusy = false;
  let view = 'home';

  try {
    // 0.6.0 to 0.17.2 kept where their buttons were dragged to: the side panel's handle has its own place.
    localStorage.removeItem('sluka-desktop:bar-button');
    localStorage.removeItem('sluka-desktop:dock');
  } catch {
    /* nothing kept */
  }

  /** The handle, and the side panel's outline, green while the floating subtitles, karaoke or Sluka game & social are on. */
  function showHandle() {
    for (const node of [handle, side]) {
      if (!node) continue;
      if (barOn || karaOn || socialOn) node.dataset.on = '';
      else delete node.dataset.on;
    }
  }

  function showBar(state) {
    barOn = !!state;
    showHandle();
    if (!subButton) return;
    subButton.setAttribute('aria-pressed', String(barOn));
    subButton.querySelector('.st').textContent = barOn ? 'On' : 'Off';
    subButton.title = barOn
      ? 'Floating subtitles are on: click to put them away'
      : 'Floating subtitles: Sluka’s subtitle box over every window, for text from games and other programs';
  }

  function showKara(on) {
    karaOn = !!on;
    showHandle();
    if (!karaButton) return;
    karaButton.classList.toggle('on', karaOn);
    karaToggle.setAttribute('aria-pressed', String(karaOn));
    karaToggle.querySelector('.st').textContent = karaOn ? 'On' : 'Off';
  }
  /** Sluka game & social: its button, and its features behind a lock in the panel while it is off. */
  /**
   * Sluka game & social: its button, and the room above the buttons -- a lock while it is off; turned on, the lock
   * opens, and after a moment your profile takes its place (`unlocked`: just turned on here, so the lock is seen).
   */
  function showSocial(on, unlocked = false) {
    const was = socialOn;
    socialOn = SOCIAL_SHOWN && !!on;
    showHandle();
    if (!socialButton) return;
    socialButton.classList.toggle('on', socialOn);
    socialButton.setAttribute('aria-pressed', String(socialOn));
    socialButton.querySelector('.st').textContent = socialOn ? 'On' : 'Off';
    if (!socialOn) {
      clearTimeout(unlockTimer);
      unlockTimer = 0;
      showLock(false);
      return;
    }
    if (unlocked && !was) {
      showLock(true);
      unlockTimer = setTimeout(() => {
        unlockTimer = 0;
        locked.classList.add('fading');
        setTimeout(() => socialOn && showProfile(), 350);
      }, UNLOCK_MS);
    } else if (!socialShown && !unlockTimer) showProfile();
  }
  /**
   * Sluka's own icon, drawn (sharp at any size): its tile, and its mark as the extension's icons/sluka-mark.svg has it.
   * In the dark themes the tile takes the panel's colour, so the mark sits on the panel itself.
   */
  const SLUKA_MARK = 'M182.4 97.95 C185.06 84.63 198.23 73.83 211.82 73.83 L348.08 73.83 C400.63 73.83 434.87 115.6 424.56 167.13 L375.09 414.5 C372.07 429.59 357.14 441.83 341.75 441.83 L178.89 441.83 C142.84 441.83 119.35 413.18 126.42 377.83 L134.4 337.95 C137.06 324.63 150.23 313.83 163.82 313.83 L243.22 313.83 C270.84 313.83 293.22 291.44 293.22 263.83 L293.22 215.83 C293.22 188.21 270.84 165.83 243.22 165.83 L205.42 165.83 C185.21 165.83 172.04 149.76 176 129.95 Z';
  function slukaIcon() {
    return el('span', {
      class: 'sluka-icon', role: 'img', 'aria-label': 'Sluka',
      html: '<svg viewBox="0 0 512 512" aria-hidden="true"><rect class="tile" x="2.6" y="2.6" width="506.8" height="506.8" rx="108"/>'
        + `<path fill="#f2f0eb" d="${SLUKA_MARK}"/><rect fill="#3b82f6" x="53.22" y="191.83" width="214" height="90" rx="30"/></svg>`,
    });
  }
  function showLock(open) {
    socialShown = false;
    clearInterval(profileTimer);
    profileTimer = 0;
    if (home?.classList.contains('social-open')) {
      slideButtons(() => {
        home.classList.remove('social-open');
        room.classList.remove('profile');
        room.replaceChildren(locked);
        home.scrollTop = 0;
      });
    }
    room.classList.remove('profile');
    locked.classList.remove('fading');
    locked.classList.toggle('open', open);
    locked.querySelector('.icon-lock').innerHTML = open ? UNLOCK : LOCK;
    locked.querySelector('p').textContent = open ? 'Sluka game & social is on'
      : 'Extra features available only with Sluka game & social turned on';
    room.replaceChildren(locked);
  }
  async function toggleSocial() {
    const answer = await call('games/settings', { settings: { social: !socialOn } });
    if (answer && answer.settings) showSocial(answer.settings.social === true, true);
  }

  // ---- achievements' badges, and the profile's frame
  const GEM_ORDER = ['bronze', 'silver', 'gold', 'emerald', 'diamond', 'amethyst', 'sapphire', 'opal', 'ruby'];
  /** Each milestone's sign, drawn in a 24-wide box: a book, headphones, cards, a tick. */
  const ACH_ICONS = {
    read: '<path d="M4 6.5c2.6-1.1 5.3-1 8 1 2.7-2 5.4-2.1 8-1v11.5c-2.6-1.1-5.3-1-8 1-2.7-2-5.4-2.1-8-1z M12 7.5v11"/>',
    listen: '<path d="M5 15v-2.5a7 7 0 0 1 14 0V15"/><rect x="3.5" y="14" width="4" height="6" rx="1.5"/><rect x="16.5" y="14" width="4" height="6" rx="1.5"/>',
    anki: '<rect x="7" y="3.5" width="11" height="14.5" rx="2"/><path d="M5 7v11.5a2 2 0 0 0 2 2h8.5"/><path d="M10 9.5h5M10 12.5h3.5"/>',
    known: '<circle cx="12" cy="12" r="8.5"/><path d="M8 12.3l2.8 2.8L16.2 9.4"/>',
  };
  let emblemN = 0;
  /**
   * The achievements' badge (the cut gem) and the profile's frame (the orbit), as chosen (0.20.8): drawn into SVG by
   * the functions below, kept to themselves.  They use the app's GEM_ORDER, GEM_COLOURS, ACH_ICONS and tierOf.
   */
  const DRAW = (() => {
    let cid = 0;
    const uid = (p) => `${p}${++cid}`;
    const f = (n) => n.toFixed(2);

    function rgbOf(hex) {
      const n = parseInt(hex.slice(1), 16);
      return [n >> 16, (n >> 8) & 255, n & 255];
    }
    /** `hex` lighter (by > 0, towards white) or darker (by < 0, towards black). */
    function tone(hex, by) {
      const mix = (c) => Math.round(by > 0 ? c + (255 - c) * by : c * (1 + by));
      const [r, g, b] = rgbOf(hex).map(mix);
      return `#${((1 << 24) | (r << 16) | (g << 8) | b).toString(16).slice(1)}`;
    }
    /** Light from the top left: how lit a face is whose outward normal points at `deg` (0: right, 90: down). */
    const LIGHT = -128;
    function lit(deg) {
      return Math.cos(((deg - LIGHT) * Math.PI) / 180);  // (-1 away from the light .. 1 facing it)
    }
    /** A face of colour `hex`, turned `deg`: lit or shadowed as it faces the light. */
    function faceTone(hex, deg, depth = 1) {
      const l = lit(deg) * depth;
      return l >= 0 ? tone(hex, 0.62 * l) : tone(hex, 0.5 * l);
    }
    const P = (deg, r, cx = 50, cy = 50) => [cx + r * Math.cos((deg * Math.PI) / 180), cy + r * Math.sin((deg * Math.PI) / 180)];
    const pts = (list) => list.map(([x, y]) => `${f(x)},${f(y)}`).join(' ');

    /** A four-pointed sparkle at (x, y), `r` long. */
    function sparkle(x, y, r, colour = '#fff', opacity = 1) {
      const w = r * 0.22;
      return `<path d="M${f(x)},${f(y - r)} Q${f(x + w)},${f(y - w)} ${f(x + r)},${f(y)} Q${f(x + w)},${f(y + w)} ${f(x)},${f(y + r)} `
        + `Q${f(x - w)},${f(y + w)} ${f(x - r)},${f(y)} Q${f(x - w)},${f(y - w)} ${f(x)},${f(y - r)} Z" fill="${colour}" opacity="${opacity}"/>`;
    }

    const METAL = { bronze: '#b8783e', silver: '#b4bec8', gold: '#dcae32' };
    /** The gem's colour, and the metal it is set in (the three metals: themselves; the stones: gold). */
    function gemOf(gem) {
      if (!gem) return { hex: '#9aa0a8', metal: '#9aa0a8', opal: false };
      if (METAL[gem]) return { hex: METAL[gem], metal: METAL[gem], opal: false };
      return { hex: GEM_COLOURS[gem], metal: gem === 'diamond' || gem === 'opal' ? '#c9d2dc' : '#dcae32', opal: gem === 'opal' };
    }

    /**
     * The cut gem: only the stone and its setting, nothing round it.  Gold: a bevelled bezel.  Emerald: four claws.
     * Diamond: a second, fine rim outside the bezel.  Amethyst: a finer cut (a fourth step of facets).  Sapphire: the outer
     * rim reeded.  Opal: a line of the gem's own colour inlaid between the rims.  Ruby: a soft glow behind it and a glint
     * on the stone.
     */
    function cutGem(key, gem, size) {
      const t = GEM_ORDER.indexOf(gem);
      const { hex, metal, opal } = gemOf(gem);
      const W = 30;
      const H = 34;
      const C = 10;
      const oct = (w, h, c) => [[50 - w + c, 50 - h], [50 + w - c, 50 - h], [50 + w, 50 - h + c], [50 + w, 50 + h - c], [50 + w - c, 50 + h], [50 - w + c, 50 + h], [50 - w, 50 + h - c], [50 - w, 50 - h + c]];
      const grow = (d) => oct(W + d, H + d, C + d * 0.41);
      const sideDeg = [-90, -45, 0, 45, 90, 135, 180, 225];
      const band = (d0, d1, colour, depth) => {
        const a = grow(d0);
        const b = grow(d1);
        let s = '';
        for (let k = 0; k < 8; k++) s += `<polygon points="${pts([b[k], b[(k + 1) % 8], a[(k + 1) % 8], a[k]])}" fill="${faceTone(colour, sideDeg[k], depth)}"/>`;
        return s;
      };
      const id = uid('g3');
      const BEZ = 2.8;
      const GAP = 4.1;
      const RIM = 6.1;
      const edge = t >= 4 ? RIM : t >= 2 ? BEZ : 0;
      let out = '';
      if (t >= 8) out += `<ellipse cx="50" cy="50" rx="52" ry="55" fill="url(#${id}w)"/>`;
      out += `<polygon points="${pts(grow(edge + 0.5).map(([x, y]) => [x, y + 1.7]))}" fill="#000" opacity=".2"/>`;
      // The outer rim (diamond on), the line between it and the bezel, the bezel (gold on).
      if (t >= 4) {
        out += band(GAP, RIM, metal, 0.95) + `<polygon points="${pts(grow(RIM))}" fill="none" stroke="${tone(metal, -0.62)}" stroke-width=".7" stroke-linejoin="round"/>`;
        if (t >= 6) {
          const a = grow(GAP + 0.25);
          const b = grow(RIM - 0.25);
          for (let k = 0; k < 8; k++) {
            const len = Math.hypot(b[(k + 1) % 8][0] - b[k][0], b[(k + 1) % 8][1] - b[k][1]);
            const n = Math.max(2, Math.round(len / 2.6));
            for (let j = 1; j < n; j++) {
              const u = j / n;
              const at = (q) => [q[k][0] + (q[(k + 1) % 8][0] - q[k][0]) * u, q[k][1] + (q[(k + 1) % 8][1] - q[k][1]) * u];
              out += `<path d="M${pts([at(a)])} L${pts([at(b)])}" stroke="${tone(metal, -0.5)}" stroke-width=".45" opacity=".75"/>`;
            }
          }
        }
        const a = grow(BEZ);
        const b = grow(GAP);
        for (let k = 0; k < 8; k++) out += `<polygon points="${pts([b[k], b[(k + 1) % 8], a[(k + 1) % 8], a[k]])}" fill="${t >= 7 ? (opal ? ['#f29fd6', '#8fdcf5', '#9fe9c4', '#f3cf8a'][k % 4] : tone(hex, k < 2 || k > 5 ? 0.1 : -0.25)) : tone(metal, -0.6)}"/>`;
      }
      if (t >= 2) {
        out += band(0, BEZ, metal, 1) + `<polygon points="${pts(grow(BEZ))}" fill="none" stroke="${tone(metal, -0.62)}" stroke-width="${t >= 4 ? 0.5 : 0.7}" stroke-linejoin="round"/>`
          + `<polygon points="${pts(grow(BEZ / 2))}" fill="none" stroke="${tone(metal, 0.8)}" stroke-width=".35" opacity=".6"/>`;
      }
      // The stone: three steps of facets down to the table (four from amethyst).
      const rings = t >= 5
        ? [[W, H, C], [W - 3.8, H - 3.8, C - 1.5], [W - 7.2, H - 7.2, C - 2.9], [W - 10.3, H - 10.3, C - 4.1], [W - 13, H - 13, C - 4.9]]
        : [[W, H, C], [W - 5, H - 5, C - 2], [W - 9.5, H - 9.5, C - 3.6], [W - 13, H - 13, C - 4.8]];
      const steps = rings.length - 1;
      const body = opal ? '#cfd3ee' : hex;
      for (let r = 0; r < steps; r++) {
        const outer = oct(...rings[r]);
        const inner = oct(...rings[r + 1]);
        for (let s = 0; s < 8; s++) {
          out += `<polygon points="${pts([outer[s], outer[(s + 1) % 8], inner[(s + 1) % 8], inner[s]])}" fill="${faceTone(body, sideDeg[s], (opal ? 0.75 : 1.05) - r * (0.75 / steps))}"/>`;
        }
      }
      out += `<polygon points="${pts(oct(...rings[steps]))}" fill="url(#${id}t)"/>`;
      if (opal) {
        out += `<g clip-path="url(#${id}c)">` + [[36, 32, 18], [66, 40, 18], [40, 64, 17], [64, 70, 17], [50, 50, 14]]
          .map(([x, y, r], i) => `<circle cx="${x}" cy="${y}" r="${r}" fill="url(#${id}o${i})"/>`).join('') + '</g>';
      }
      for (const ring of rings.slice(1)) out += `<polygon points="${pts(oct(...ring))}" fill="none" stroke="${opal ? '#fff' : tone(hex, 0.55)}" stroke-width=".4" opacity=".6"/>`;
      for (let s = 0; s < 8; s++) out += `<path d="M${pts([oct(...rings[0])[s]])} L${pts([oct(...rings[steps])[s]])}" stroke="${opal ? '#fff' : tone(hex, 0.6)}" stroke-width=".3" opacity=".45"/>`;
      out += `<g clip-path="url(#${id}c)"><path d="M6,60 L62,4 L75,4 L6,73 Z" fill="#fff" opacity=".13"/><path d="M6,80 L82,4 L86,4 L6,84 Z" fill="#fff" opacity=".1"/></g>`;
      out += `<polygon points="${pts(oct(W, H, C))}" fill="none" stroke="${tone(opal ? '#8f84c4' : hex, -0.6)}" stroke-width=".8" stroke-linejoin="round"/>`;
      out += `<path d="M${f(50 - W + C + 1.5)},${f(50 - H + 2)} L${f(50 + W - C - 6)},${f(50 - H + 2)}" stroke="#fff" stroke-width="1.3" stroke-linecap="round" opacity=".6"/>`;
      const sc = 1.4;
      out += `<g transform="translate(${f(50 - 12 * sc)} ${f(50 - 12 * sc + 0.7)}) scale(${sc})" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" opacity=".55">${ACH_ICONS[key]}</g>`
        + `<g transform="translate(${f(50 - 12 * sc)} ${f(50 - 12 * sc)}) scale(${sc})" fill="none" stroke="${opal ? '#5d4c92' : tone(hex, -0.66)}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ACH_ICONS[key]}</g>`;
      if (t >= 3) {
        for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
          const x = 50 + sx * (W - C / 2 + 0.9);
          const y = 50 + sy * (H - C / 2 + 0.9);
          const deg = (Math.atan2(sy, sx) * 180) / Math.PI;
          out += `<g transform="translate(${f(x)} ${f(y)}) rotate(${f(deg)})"><rect x="-4.6" y="-2.5" width="${t >= 4 ? 10.6 : 8.4}" height="5" rx="2.5" fill="${faceTone(metal, -128, 0.75)}" stroke="${tone(metal, -0.62)}" stroke-width=".6"/>`
            + `<rect x="-3.3" y="-1.5" width="5" height="1.2" rx=".6" fill="#fff" opacity=".55"/></g>`;
        }
      }
      // Ruby: a glint on the stone.
      if (t >= 8) out += sparkle(50 - W + 8.5, 50 - H + 9, 6.2, '#fff', 0.95) + sparkle(50 + W - 7, 50 + H - 9.5, 3.2, '#fff', 0.8);
      const fires = ['#ff7fcf', '#4fdcff', '#7dffb4', '#ffb85a', '#a98bff'];
      const defs = `<defs><clipPath id="${id}c"><polygon points="${pts(oct(W, H, C))}"/></clipPath>`
        + `<linearGradient id="${id}t" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${opal ? '#f4f0ff' : tone(hex, 0.36)}"/><stop offset="1" stop-color="${opal ? '#cfc9ee' : tone(hex, -0.14)}"/></linearGradient>`
        + `<radialGradient id="${id}w"><stop offset=".55" stop-color="${hex}" stop-opacity=".5"/><stop offset="1" stop-color="${hex}" stop-opacity="0"/></radialGradient>`
        + (opal ? fires.map((c, i) => `<radialGradient id="${id}o${i}"><stop offset="0" stop-color="${c}" stop-opacity=".75"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></radialGradient>`).join('') : '')
        + '</defs>';
      return `<svg viewBox="-6 -8 112 112" width="${size}" height="${size}" aria-hidden="true">${defs}${out}</svg>`;
    }

    /**
     * A cut-metal ring: `n` facets round (cx, cy), each a bevel in two -- its outer half facing out, its inner half facing in
     * -- so that it catches the light like a polished, faceted band.
     */
    function facetRing(cx, cy, r1, r2, n, hex, { from = 0, to = 360, edge = true, depth = 1 } = {}) {
      const rm = (r1 + r2) / 2;
      const span = (to - from) / n;
      let out = '';
      for (let k = 0; k < n; k++) {
        const a0 = from + k * span;
        const a1 = a0 + span;
        const mid = (a0 + a1) / 2;
        out += `<polygon points="${pts([P(a0, r2, cx, cy), P(a1, r2, cx, cy), P(a1, rm, cx, cy), P(a0, rm, cx, cy)])}" fill="${faceTone(hex, mid, depth)}"/>`;
        out += `<polygon points="${pts([P(a0, rm, cx, cy), P(a1, rm, cx, cy), P(a1, r1, cx, cy), P(a0, r1, cx, cy)])}" fill="${faceTone(hex, mid + 180, depth * 0.85)}"/>`;
      }
      if (edge) {
        const full = to - from >= 360;
        const arc = (r) => (full ? `<circle cx="${cx}" cy="${cy}" r="${r}"` : `<path d="M${pts([P(from, r, cx, cy)])} A${r},${r} 0 ${to - from > 180 ? 1 : 0} 1 ${pts([P(to, r, cx, cy)])}"`);
        out += `${arc(r2)} fill="none" stroke="${tone(hex, -0.55)}" stroke-width=".7"/>`;
        out += `${arc(r1)} fill="none" stroke="${tone(hex, -0.45)}" stroke-width=".6"/>`;
        out += `${arc(rm)} fill="none" stroke="${tone(hex, 0.75)}" stroke-width=".35" opacity=".55"/>`;
      }
      return out;
    }

    /**
     * A brilliant-cut stone, round, `r` across its girdle: a table, eight star facets and sixteen girdle facets, each lit
     * as it faces the light, and a glint.  `opal`: a play of colours instead of one.
     */
    function brilliant(cx, cy, r, hex, { opal = false, ring = true } = {}) {
      const t = r * 0.5;
      let out = '';
      if (ring) out += `<circle cx="${f(cx)}" cy="${f(cy)}" r="${f(r + 0.9)}" fill="${tone(hex, -0.55)}"/>`;
      const opalAt = (deg) => ['#f9d7ee', '#c7ecfa', '#f8efbe', '#c9b4ef', '#bdf0dc'][Math.abs(Math.round(deg / 47)) % 5];
      for (let k = 0; k < 16; k++) {
        const a0 = k * 22.5 - 90;
        const a1 = a0 + 22.5;
        const mid = (a0 + a1) / 2;
        const c = opal ? opalAt(mid) : faceTone(hex, mid + (k % 2 ? 25 : -25), 1.1);
        out += `<polygon points="${pts([P(a0, r, cx, cy), P(a1, r, cx, cy), P(mid, t * 1.05, cx, cy)])}" fill="${c}"/>`;
      }
      for (let k = 0; k < 8; k++) {
        const a0 = k * 45 - 90;
        const a1 = a0 + 45;
        const mid = (a0 + a1) / 2;
        const c = opal ? opalAt(mid + 90) : faceTone(hex, mid + 180, 0.9);
        out += `<polygon points="${pts([P(a0, t, cx, cy), P(a1, t, cx, cy), P(mid, t * 1.05, cx, cy)])}" fill="${c}"/>`;
      }
      out += `<polygon points="${pts(Array.from({ length: 8 }, (_, k) => P(k * 45 - 90, t, cx, cy)))}" fill="${opal ? '#f3ecff' : tone(hex, 0.25)}"/>`;
      out += `<polygon points="${pts(Array.from({ length: 8 }, (_, k) => P(k * 45 - 90, t, cx, cy)))}" fill="none" stroke="${tone(hex, 0.7)}" stroke-width="${f(r * 0.05)}" opacity=".8"/>`;
      out += `<path d="M${f(cx - r * 0.45)},${f(cy - r * 0.2)} L${f(cx - r * 0.12)},${f(cy - r * 0.48)}" stroke="#fff" stroke-width="${f(r * 0.13)}" stroke-linecap="round" opacity=".85"/>`;
      out += `<circle cx="${f(cx + r * 0.32)}" cy="${f(cy + r * 0.3)}" r="${f(r * 0.07)}" fill="#fff" opacity=".7"/>`;
      return out;
    }

    /** A bezel: a little cup of metal holding a stone (or empty), at (x, y), `r` across. */
    function bezel(x, y, r, metal, stoneHex, opal = false) {
      return facetRing(x, y, r * 0.78, r, 12, metal, { depth: 0.9 })
        + (stoneHex ? brilliant(x, y, r * 0.8, stoneHex, { opal, ring: false })
          : `<circle cx="${f(x)}" cy="${f(y)}" r="${f(r * 0.78)}" fill="${tone(metal, -0.6)}"/><circle cx="${f(x - r * 0.15)}" cy="${f(y - r * 0.15)}" r="${f(r * 0.5)}" fill="#000" opacity=".25"/>`);
    }

    /** The outline of a four-pointed sparkle at (x, y), `r` long. */
    function sparklePath(x, y, r, waist = 0.24) {
      const w = r * waist;
      return `M${f(x)},${f(y - r)} Q${f(x + w)},${f(y - w)} ${f(x + r)},${f(y)} Q${f(x + w)},${f(y + w)} ${f(x)},${f(y + r)} `
        + `Q${f(x - w)},${f(y + w)} ${f(x - r)},${f(y)} Q${f(x - w)},${f(y - w)} ${f(x)},${f(y - r)} Z`;
    }

    /**
     * The orbit.  Nothing in it is white, so it is the same on light and on dark: a fine double ring in the level's colour,
     * a soft glow, and open stars (outlines only, the background showing through them) on an orbit round the picture.
     *
     * Prestige adds a pair of stars a time, from the foot up, each pair smaller than the last, and never past the
     * shoulders: the top stays clear.  From IV a second, wider orbit, a fine line that fades out towards the top and the foot (a small moon at each side of it from VI).  From
     * VIII one star at the top, alone: larger at IX with a cut centre, eight-pointed at X.  The orbits' lines stop at the
     * stars' edges.  The stone hangs below on a short bar.
     */
    function frameOrbit(level, stone) {
      const colour = tierOf(level);
      const prestige = Math.floor(level / 100);
      const id = uid('ob');
      const line = tone(colour, 0.12);
      const ORBIT = 41.5;
      const OUTER = 46.5;
      // The stars: [x, y, size].  Pairs from 36 degrees off the foot, 16.5 apart: the seventh ends 45 short of the top.
      const stars = [];
      for (let i = 0; i < Math.min(7, prestige); i++) for (const side of [1, -1]) stars.push([...P(90 + side * (36 + i * 16.5), ORBIT), 4.4 - i * 0.34]);
      // The one at the top: its lower point just clear of the outer ring.
      const topR = prestige >= 10 ? 10 : prestige >= 9 ? 8.8 : prestige >= 8 ? 7.4 : 0;
      const topY = 12.6 - topR;
      const holes = stars.map(([x, y, r]) => sparklePath(x, y, r + 0.9));
      if (topR) holes.push(sparklePath(50, topY, topR + 1.2));
      let back = `<defs><linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${tone(colour, 0.7)}"/>`
        + `<stop offset=".35" stop-color="${tone(colour, 0.25)}"/><stop offset=".7" stop-color="${colour}"/><stop offset="1" stop-color="${tone(colour, -0.5)}"/></linearGradient>`
        + `<radialGradient id="${id}g"><stop offset=".68" stop-color="${colour}" stop-opacity="0"/><stop offset=".8" stop-color="${colour}" stop-opacity=".2"/>`
        + `<stop offset=".88" stop-color="${colour}" stop-opacity=".24"/><stop offset="1" stop-color="${colour}" stop-opacity="0"/></radialGradient>`
        + `<linearGradient id="${id}e" x1="0" y1="0" x2="0" y2="1"><stop offset=".1" stop-color="${line}" stop-opacity="0"/><stop offset=".5" stop-color="${line}" stop-opacity=".9"/>`
        + `<stop offset=".9" stop-color="${line}" stop-opacity="0"/></linearGradient>`
        + `<linearGradient id="${id}h" gradientUnits="userSpaceOnUse" x1="20" y1="40" x2="62" y2="18"><stop offset="0" stop-color="${tone(colour, 0.8)}" stop-opacity="0"/>`
        + `<stop offset=".5" stop-color="${tone(colour, 0.8)}" stop-opacity=".9"/><stop offset="1" stop-color="${tone(colour, 0.8)}" stop-opacity="0"/></linearGradient>`
        + `<mask id="${id}m" maskUnits="userSpaceOnUse" x="-20" y="-20" width="140" height="140"><rect x="-20" y="-20" width="140" height="140" fill="#fff"/>`
        + holes.map((d) => `<path d="${d}" fill="#000"/>`).join('') + '</mask></defs>';
      back += `<circle cx="50" cy="50" r="${prestige >= 4 ? 50 : prestige ? 47 : 41}" fill="url(#${id}g)"/>`;
      // The double ring, and the light along its upper left (fading out at both ends).
      back += `<circle cx="50" cy="50" r="31.6" fill="none" stroke="url(#${id})" stroke-width="4.6"/>`;
      back += `<circle cx="50" cy="50" r="36.2" fill="none" stroke="url(#${id})" stroke-width="1.2"/>`;
      back += `<path d="M${pts([P(196, 31.6)])} A31.6,31.6 0 0 1 ${pts([P(294, 31.6)])}" fill="none" stroke="url(#${id}h)" stroke-width="1.3" stroke-linecap="round"/>`;
      // The orbits, stopping at the stars.
      back += `<g mask="url(#${id}m)">`;
      if (prestige >= 4) back += `<circle cx="50" cy="50" r="${OUTER}" fill="none" stroke="url(#${id}e)" stroke-width=".6"/>`;
      if (prestige) back += `<circle cx="50" cy="50" r="${ORBIT}" fill="none" stroke="${line}" stroke-width=".6" opacity=".75"/>`;
      back += '</g>';
      if (prestige >= 6) for (const x of [50 - OUTER, 50 + OUTER]) back += `<circle cx="${f(x)}" cy="50" r="1.9" fill="${tone(colour, 0.2)}" stroke="${tone(colour, -0.35)}" stroke-width=".4"/>`;
      for (const [x, y, r] of stars) back += `<path d="${sparklePath(x, y, r)}" fill="none" stroke="${line}" stroke-width="${f(0.55 + r * 0.08)}" stroke-linejoin="round"/>`;
      back += `<rect x="48.6" y="83.5" width="2.8" height="4.5" rx="1" fill="${tone(colour, -0.2)}"/>`;
      // (the stone's setting, named for the app: its stone in data-stone)
      back += `<g class="slot" data-stone="${GEM_COLOURS[stone] ? stone : ''}">${bezel(50, 92, 6.4, colour, GEM_COLOURS[stone], stone === 'opal')}</g>`;
      let front = '';
      if (topR) {
        if (prestige >= 10) {
          // Eight points: a smaller star behind, turned 45 degrees (only what shows between the main one's points).
          front += `<defs><mask id="${id}t" maskUnits="userSpaceOnUse" x="20" y="-20" width="60" height="60"><rect x="20" y="-20" width="60" height="60" fill="#fff"/>`
            + `<path d="${sparklePath(50, topY, topR + 0.5)}" fill="#000"/></mask></defs>`
            + `<g mask="url(#${id}t)"><path d="${sparklePath(50, topY, topR * 0.8, 0.26)}" transform="rotate(45 50 ${f(topY)})" fill="none" stroke="${line}" stroke-width=".8" stroke-linejoin="round"/></g>`;
        }
        front += `<path d="${sparklePath(50, topY, topR)}" fill="none" stroke="${line}" stroke-width="1.15" stroke-linejoin="round"/>`;
        if (prestige >= 9) front += `<path d="${sparklePath(50, topY, topR * 0.3, 0.5)}" fill="${tone(colour, 0.25)}" stroke="${tone(colour, -0.3)}" stroke-width=".35" stroke-linejoin="round"/>`;
      }
      return { back, front };
    }
    return { cutGem, frameOrbit };
  })();

  /** A light and a dark of a colour, for a frame's sheen. */
  function shade(hex, by) {
    const n = parseInt(hex.slice(1), 16);
    const mix = (c) => Math.round(by > 0 ? c + (255 - c) * by : c * (1 + by));
    return `rgb(${mix(n >> 16)}, ${mix((n >> 8) & 255)}, ${mix(n & 255)})`;
  }
  /** An achievement's badge, `size` px: the cut gem in its gem (none yet: gray), the sign engraved in it. */
  function emblem(key, gem, size = 64) {
    return DRAW.cutGem(key, gem || '', size);
  }

  /** Your achievements, small, in your profile: each its emblem; a click opens them all. */
  function emblemStrip(list, whose = '', size = 58, mine = null) {
    return el('div', { class: size > 80 ? 'emblems big' : 'emblems' }, ...(list || []).map((a) => el('button', { type: 'button', class: 'emblem',
      dataset: { key: a.key }, title: `${a.name}: ${a.gem ? GEM_NAMES[a.gem] : 'none yet'}`, onclick: () => openAchievements(list, whose, mine) },
    el('span', { html: emblem(a.key, a.gem, size) }), el('span', { class: 'el', text: a.name }),
    size > 80 ? el('span', { class: 'eg', text: a.gem ? GEM_NAMES[a.gem] : 'None yet' }) : null)));
  }
  /** The achievements' own page: each one framed, its gem, how far to the next, and all nine. */
  function openAchievements(list, whose = '', mine = null) {
    const cards = (list || []).map((a) => {
      const unit = a.unit === 'hours' ? ' h' : '';
      const card = el('div', { class: 'achcard', dataset: { key: a.key } });
      if (a.gem) card.style.setProperty('--gem', GEM_COLOURS[a.gem]);
      const from = a.reached ? a.marks[a.reached - 1] : 0;
      const pct = a.next != null ? Math.max(0, Math.min(100, ((a.value - from) / (a.next - from)) * 100)) : 100;
      card.append(el('span', { html: emblem(a.key, a.gem, 152) }),
        el('div', {},
          el('div', { class: 'at', text: a.name }),
          el('div', { class: 'av', text: a.gem ? `${GEM_NAMES[a.gem]} · ${nf(a.value)}${unit}` : `None yet · ${nf(a.value)}${unit}` }),
          el('div', { class: 'bar' }, el('i', { style: `width: ${pct.toFixed(1)}%` })),
          el('div', { class: 'av', text: a.next != null ? `${nf(a.next)}${unit} for ${GEM_NAMES[a.next_gem]}` : 'Every gem: ruby reached' })),
        el('div', { class: 'tiers' }, ...a.marks.map((m, i) => el('span', { class: i < a.reached ? 'got' : 'no',
          title: `${GEM_NAMES[GEM_ORDER[i]]}: ${nf(m)}${unit}` }, el('span', { html: emblem(a.key, GEM_ORDER[i], 58) }),
        el('span', { text: m >= 1e6 ? `${m / 1e6}M` : m >= 1e3 ? `${m / 1e3}k` : String(m) })))));
      return card;
    });
    // (0.20.6: the achievements alone -- the milestones have their tab on the profile)
    const page = el('div', { style: 'display: contents' }, el('div', { class: 'achgrid' }, ...cards));
    openSocial(whose ? `${whose}’s achievements` : 'Achievements', page, `ach:${whose}`);
  }
  /** The kinds of milestones: their colour, and the sign in their rosette's heart. */
  const MILE_KINDS = {
    streak: ['#e8822a', '<path d="M12 3c1 3 4.2 4.6 4.2 8.6A4.2 4.2 0 0 1 7.8 11.6c0-1.6.8-2.7 1.7-3.5.2 1.8 1.3 2.4 1.3 2.4C10.3 7.6 11 5 12 3z"/>'],
    read: ['#2f6fdb', ACH_ICONS.read],
    listen: ['#9b59d0', ACH_ICONS.listen],
    anki: ['#139e94', ACH_ICONS.anki],
    special: ['#d4a017', '<path d="M12 3.5l2.6 5.3 5.8.8-4.2 4.1 1 5.8L12 16.8l-5.2 2.7 1-5.8L3.6 9.6l5.8-.8z"/>'],
    play: ['#d6496b', '<path d="M7 8.5h10a4.5 4.5 0 0 1 4.5 4.5v.6a3 3 0 0 1-5.5 1.7L14.8 13.5H9.2L8 15.3a3 3 0 0 1-5.5-1.7V13A4.5 4.5 0 0 1 7 8.5z"/>'
      + '<path d="M7.5 10.6v3M6 12.1h3M15.4 11.3h.01M17.4 12.9h.01"/>'],
    balance: ['#5b5fd6', '<path d="M12 4.5v15M8 19.5h8M5 7.5h14"/><path d="M5 7.5l-2.7 5.8a2.8 2.8 0 0 0 5.4 0zM19 7.5l-2.7 5.8a2.8 2.8 0 0 0 5.4 0z"/>'],
    // (0.20.6) A place in a day's EXP ranking: a trophy.
    rank: ['#2f9e6a', '<path d="M8 4h8v5.5a4 4 0 0 1-8 0zM8 6H5.5v1.2a3.2 3.2 0 0 0 3 3.2M16 6h2.5v1.2a3.2 3.2 0 0 1-3 3.2M12 13.5v3.5M8.5 20h7M10 17h4"/>'],
  };
  /** Each number's icon, and its own colour (where you chose none for them all). */
  const NUM_ICONS = {
    read: ['#2f6fdb', ACH_ICONS.read],
    listen: ['#9b59d0', ACH_ICONS.listen],
    anki: ['#139e94', ACH_ICONS.anki],
    known: ['#1f9a57', ACH_ICONS.known],
    learn: ['#e8822a', '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3.2 2"/>'],
    ratio: ['#5b5fd6', MILE_KINDS.balance[1]],
  };
  function numIcon(stat, colour = '') {
    const [own, icon] = NUM_ICONS[stat] || NUM_ICONS.read;
    const ic = el('span', { class: 'nic', html: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" `
      + `stroke-linecap="round" stroke-linejoin="round">${icon}</svg>` });
    ic.style.setProperty('--ic', colour || own);
    return ic;
  }
  /** A number in its box: its icon (in `colour`, or its own), the number, what it is -- and below, `sub`. */
  function numBox(stat, value, label, colour = '', sub = '', extra = null) {
    return el('div', { class: 'num', dataset: { stat } }, numIcon(stat, colour),
      el('div', { class: 'nt' }, el('div', { class: 'v', text: value }), el('div', { class: 'k', text: label }),
        sub ? el('div', { class: 'ns', text: sub }) : null), extra);
  }
  /**
   * Reading against listening, by hours, as a small ratio: 4/1, 8/5, 2/3 -- the nearest with both sides 9 or less (or
   * n/1, 1/n past that).
   */
  function hoursRatio(read, listen) {
    read = Number(read) || 0;
    listen = Number(listen) || 0;
    if (read <= 0 && listen <= 0) return '–';
    if (listen <= 0) return '1/0';
    if (read <= 0) return '0/1';
    const x = read / listen;
    if (x >= 9) return `${Math.round(x)}/1`;
    if (x <= 1 / 9) return `1/${Math.round(1 / x)}`;
    let best = [1, 1];
    let off = Infinity;
    for (let d = 1; d <= 9; d++) {
      const n = Math.max(1, Math.round(x * d));
      if (n > 9) continue;
      const e = Math.abs(n / d - x);
      if (e < off - 1e-9) {
        off = e;
        best = [n, d];
      }
    }
    return `${best[0]}/${best[1]}`;
  }
  function ratioBox(r, colour = '', extra = null) {
    const read = r?.read_h || 0;
    const listen = r?.listen_h || 0;
    return numBox('ratio', hoursRatio(read, listen), 'Reading vs Listening Ratio', colour, `${nf(read)} h reading · ${nf(listen)} h listening`, extra);
  }
  /** The colours you may choose from, besides "as it comes": your level's ten, and any other. */
  const SWATCHES = Object.entries(TIER_COLOURS);
  /** A profile's own colours (bar, chart), set on its box: a level bar or chart inside takes them. */
  function paintColours(box, colours) {
    if (colours?.bar) box.style.setProperty('--barc', colours.bar);
    if (colours?.chart) box.style.setProperty('--chartc', colours.chart);
  }

  /**
   * Milestones' rosettes (0.20.10): satin petals in their difficulty's two colours (as the menu's icons: one to the
   * other), two layers of them, a soft glow of the colour beneath, ribbon tails; at the heart a ringed disc -- gold rimmed
   * for the legendary, silver for the secret -- and the sign in white lines.  Not yet earned: gray, no glow.
   */
  const DIFFICULTY = {
    1: { name: 'Common', grad: ['#22b26a', '#12a5c0'] },
    2: { name: 'Uncommon', grad: ['#3b82f6', '#5b5fd6'] },
    3: { name: 'Rare', grad: ['#9b5cf0', '#c63fb5'] },
    4: { name: 'Epic', grad: ['#f7b733', '#e8592a'] },
    5: { name: 'Legendary', grad: ['#ff5a6e', '#c81d4a'] },
    secret: { name: 'Secret', grad: ['#4a5064', '#15171d'] },
  };
  const UNEARNED = ['#c3c7ce', '#9aa0a8'];
  /** The signs at the hearts: the milestones' kinds', and the secret ones' (in white lines, as all of them). */
  const SECRET_SIGNS = {
    detective: '<path d="M3.4 10.6c3.2-1.6 14-1.6 17.2 0"/><path d="M7.1 10.2l.8-4.4c.2-1 1-1.4 1.9-1.1L12 5.4l2.2-.7c.9-.3 1.7.1 1.9 1.1l.8 4.4"/>'
      + '<path d="M7.5 8.2h9"/><path d="M9.2 12.2c.6 2.1 1.6 3 2.8 3s2.2-.9 2.8-3"/>'
      + '<path d="M4.4 21.2c.5-2.8 2.5-4.4 5.3-4.9l2.3 2.5 2.3-2.5c.4.1.8.2 1.1.3"/><circle cx="17.8" cy="18.2" r="2.5"/><path d="M19.6 20l1.6 1.6"/>',
    // (Sluka's own shape and bar: the clock's face round it is drawn by the rosette)
    old: '<path d="M10.6 5.6h6.3c.9 0 1.5.7 1.3 1.6l-2 10.2c-.2.8-.8 1.3-1.6 1.3H8.4"/><path d="M5 12h7.2"/>',
    // (0.20.11) A card with an eye on it, a spark beside.
    'card-whisperer': '<rect x="3.6" y="4.6" width="12.4" height="16.4" rx="2"/><path d="M5.6 12.8c1.3-2.4 2.8-3.6 4.2-3.6s2.9 1.2 4.2 3.6c-1.3 2.4-2.8 3.6-4.2 3.6s-2.9-1.2-4.2-3.6z"/>'
      + '<circle cx="9.8" cy="12.8" r="1.4"/><path d="M19.6 2.6v4.2M17.5 4.7h4.2"/><path d="M20.2 9.6v2.2M19.1 10.7h2.2"/>',
    // A film reel, its film running off it.
    projectionist: '<circle cx="10" cy="10" r="7.2"/><circle cx="10" cy="10" r=".8"/><circle cx="10" cy="6.1" r="1.5"/><circle cx="13.9" cy="10" r="1.5"/>'
      + '<circle cx="10" cy="13.9" r="1.5"/><circle cx="6.1" cy="10" r="1.5"/><path d="M10 17.2h8.6c1.3 0 2.3 1 2.3 2.3v1.4"/>',
    // A clapperboard, a crescent moon on it, a star out by it.
    'midnight-showing': '<rect x="2.8" y="10" width="14" height="11" rx="1.6"/><path d="M2.8 10l-.6-2.4 13.4-3.6.7 2.5L2.8 10"/><path d="M6.3 8.9l-1.1-2.3M10.2 7.9L9 5.6M14 6.9l-1.2-2.3"/>'
      + '<path d="M10.6 12.6a3 3 0 1 0 2.6 4.6 2.4 2.4 0 1 1-2.6-4.6z"/><path d="M20.3 9.4v3.4M18.6 11.1H22"/><circle cx="20.4" cy="17.4" r=".5"/>',
    // A crescent moon, two stars.
    'night-owl': '<path d="M13.6 3.4a8.8 8.8 0 1 0 7.2 12.3 7 7 0 0 1-7.2-12.3z"/><path d="M18.6 3v3M17.1 4.5h3"/><circle cx="21" cy="9.4" r=".5"/>',
    // A picture's frame, a brush across it.
    'interior-designer': '<rect x="2.6" y="2.6" width="12.4" height="12.4" rx="1.4"/><rect x="5.5" y="5.5" width="6.6" height="6.6" rx=".7"/>'
      + '<path d="M21.6 10.2l-4 4.8"/><path d="M17.6 15c-1.3-.3-2.7.5-2.9 1.9-.1 1.1-.5 1.9-1.4 2.6 2 .5 4 0 4.8-1.2.6-.9.6-2.3-.5-3.3z"/>',
  };
  function rosette(kind, size = 64, tier = 1, got = true) {
    const [a, b] = got ? (DIFFICULTY[tier] || DIFFICULTY[1]).grad : UNEARNED;
    const id = `ro${++emblemN}`;
    const f2 = (n) => n.toFixed(2);
    let out = `<defs><linearGradient id="${id}a" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient>`
      + `<linearGradient id="${id}b" x1="1" y1="1" x2="0" y2="0"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient>`
      + `<radialGradient id="${id}p" cx="50" cy="46" r="38" gradientUnits="userSpaceOnUse"><stop offset=".4" stop-color="${b}"/><stop offset="1" stop-color="${a}"/></radialGradient>`
      + `<filter id="${id}f" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.6"/></filter></defs>`;
    out += `<path d="M38.5 62L30 94l7.4-4.2 5 6.4 7-29.2z" fill="url(#${id}b)"/><path d="M61.5 62L70 94l-7.4-4.2-5 6.4-7-29.2z" fill="url(#${id}a)"/>`
      + '<path d="M38.5 62L30 94l7.4-4.2 5 6.4 7-29.2z" fill="#000" opacity=".18"/>';
    if (got) out += `<circle cx="50" cy="49" r="34" fill="${b}" opacity=".4" filter="url(#${id}f)"/>`;
    const petal = (rot, big) => (big
      ? `<path d="M50,46 C42,40 40.5,22 44.5,13.5 C46.5,9.6 53.5,9.6 55.5,13.5 C59.5,22 58,40 50,46 Z" transform="rotate(${rot} 50 46)" fill="url(#${id}p)" stroke="${b}" stroke-width=".5" stroke-opacity=".6"/>`
        + `<path d="M48,17 C47,24 47.6,32 49.4,38" transform="rotate(${rot} 50 46)" fill="none" stroke="#fff" stroke-width="1.6" stroke-linecap="round" opacity=".35"/>`
      : `<path d="M50,46 C43,41 41.5,26 45,18.5 C46.8,15 53.2,15 55,18.5 C58.5,26 57,41 50,46 Z" transform="rotate(${rot} 50 46)" fill="url(#${id}p)" stroke="${b}" stroke-width=".5" stroke-opacity=".7"/>`
        + `<path d="M48.2,21 C47.4,27 47.9,33 49.4,38" transform="rotate(${rot} 50 46)" fill="none" stroke="#fff" stroke-width="1.5" stroke-linecap="round" opacity=".45"/>`);
    for (let k = 0; k < 12; k++) out += petal(k * 30 + 15, true);
    for (let k = 0; k < 12; k++) out += petal(k * 30, false);
    out += `<circle cx="50" cy="46" r="20.5" fill="${got && tier === 5 ? '#ffd76a' : got && tier === 'secret' ? '#d6dae2' : '#ffffff'}"/>`;
    out += `<circle cx="50" cy="46" r="18" fill="url(#${id}b)"/>`;
    out += '<path d="M37,40 A14,14 0 0 1 50.5,32" fill="none" stroke="#fff" stroke-width="1.4" stroke-linecap="round" opacity=".4"/>';
    if (kind === 'old') {
      // A clock's face: twelve marks round the heart, the quarters longer; Sluka's icon at its middle.
      for (let k = 0; k < 12; k++) {
        const r = (k * 30 * Math.PI) / 180;
        const [r1, r2] = k % 3 === 0 ? [11.6, 15] : [13.2, 15];
        out += `<line x1="${f2(50 + r1 * Math.sin(r))}" y1="${f2(46 - r1 * Math.cos(r))}" x2="${f2(50 + r2 * Math.sin(r))}" y2="${f2(46 - r2 * Math.cos(r))}" `
          + `stroke="#fff" stroke-width="${k % 3 === 0 ? 1.6 : 1.1}" stroke-linecap="round"/>`;
      }
      out += `<g transform="translate(41.6 37.6) scale(.7)" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">${SECRET_SIGNS.old}</g>`;
    } else {
      const sign = SECRET_SIGNS[kind] || (MILE_KINDS[kind] || MILE_KINDS.special)[1];
      out += `<g transform="translate(37.4 33.4) scale(1.05)" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">${sign}</g>`;
    }
    return `<svg viewBox="0 0 100 100" width="${size}" height="${size}" aria-hidden="true">${out}</svg>`;
  }

  /** The milestones, below the achievements: each its rosette, its title and what it took; yours may be your title. */
  function mileCard(m, list, mine, after) {
    const tier = m.tier || 'secret';
    const secret = tier === 'secret';
    const card = el('div', { class: `mile${m.got ? '' : ' no'}${secret ? ' secret' : ''}`, dataset: { key: m.key, tier: String(tier) },
      title: m.got ? 'Earned' : 'Not yet' },
    el('span', { html: rosette(secret ? m.key : m.kind, 72, tier, m.got), style: 'grid-row: span 4' }),
    el('div', { class: 'mtier', text: DIFFICULTY[tier]?.name || '', style: m.got ? `color: ${DIFFICULTY[tier]?.grad[1]}` : '' }),
    el('div', { class: 'mt', text: m.title }), el('div', { class: 'md', text: m.what }));
    if (mine && m.got) {
      const pressed = mine.title === m.key;
      card.append(el('button', { type: 'button', class: 'btn use', 'aria-pressed': String(pressed),
        text: pressed ? 'Shown under your name' : 'Show under my name', onclick: async () => {
          const got = await call('social/title', { key: pressed ? '' : m.key });
          if (got?.ok) {
            mine.title = got.title;
            mine.title_text = (list.find((x) => x.key === got.title) || {}).title || '';
            if (after) after();
            loadProfile();
          }
        } }));
    }
    return card;
  }
  /**
   * The milestones (0.20.10): in groups by difficulty, Common to Legendary, each its heading and count, what you have
   * first in each; each its rosette, its difficulty, its title and what it took; yours may be your title.
   */
  function mileList(list, mine, after = null) {
    const box = el('div', { class: 'milegroups' });
    for (const tier of [1, 2, 3, 4, 5]) {
      const group = (list || []).filter((m) => (m.tier || 1) === tier);
      if (!group.length) continue;
      const got = group.filter((m) => m.got).length;
      box.append(el('h5', { class: 'mtierhead', dataset: { tier: String(tier) }, style: `color: ${DIFFICULTY[tier].grad[1]}`,
        text: `${DIFFICULTY[tier].name} · ${got} of ${group.length}` }),
      el('div', { class: 'milegrid', dataset: { tier: String(tier) } },
        ...[...group.filter((m) => m.got), ...group.filter((m) => !m.got)].map((m) => mileCard(m, list, mine, after))));
    }
    return box;
  }


  /** The secret milestones found: the same cards and rosettes as the others (charcoal, silver rimmed), their hints. */
  function secretList(list, mine, after = null) {
    return el('div', { class: 'milegrid secrets' }, ...(list || []).map((m) => mileCard({ ...m, tier: 'secret', got: true }, list, mine, after)));
  }


  /**
   * A profile's two tabs, above its numbers: General (as it opens) and Milestones -- each profile's remembered while
   * the panel is open.  [the tabs, General's panel, Milestones' panel].
   */
  const profileTabOf = new Map();
  function profileTabs(whose, general, milestones) {
    const panels = {
      general: el('div', { class: 'ptpanel', role: 'tabpanel', dataset: { tab: 'general' } }, ...general.filter(Boolean)),
      milestones: el('div', { class: 'ptpanel', role: 'tabpanel', dataset: { tab: 'milestones' } }, ...milestones.filter(Boolean)),
    };
    const buttons = [['general', 'General'], ['milestones', 'Milestones']].map(([key, label]) => el('button', {
      type: 'button', role: 'tab', class: 'ptab', dataset: { tab: key }, text: label, onclick: () => show(key) }));
    function show(key) {
      profileTabOf.set(whose, key);
      for (const b of buttons) b.setAttribute('aria-selected', String(b.dataset.tab === key));
      for (const [k, node] of Object.entries(panels)) node.hidden = k !== key;
    }
    show(profileTabOf.get(whose) || 'general');
    return [el('div', { class: 'ptabs proftabs', role: 'tablist', 'aria-label': 'Profile' }, ...buttons), panels.general, panels.milestones];
  }
  /** Something kept from others, where it would be: its lock, and why it is not there. */
  function lockNote(text) {
    return el('div', { class: 'mlock' }, el('span', { html: LOCK }), el('span', { text }));
  }
  /**
   * The Milestones tab: each milestone, its rosette.  Yours: all, marked where others do not see them; someone else's:
   * theirs, or a lock where they keep them to themselves.
   */
  function milestonesPanel({ name, milestones, secrets = [], hidden, own, mine = null, after = null }) {
    if (!own && hidden) return [lockNote(`${name} keeps their milestones private.`)];
    const got = (milestones || []).filter((m) => m.got).length;
    const out = [el('h4', {}, el('span', { text: `Milestones · ${got} of ${(milestones || []).length}` }), own ? onlyYou(hidden) : null),
      el('div', { class: 'small', text: own ? 'Done once, each with a title you may show under your name.' : 'Done once, each with its title.' }),
      mileList(milestones, mine, after)];
    // (0.20.9) The secret ones, below: only those found -- none found, nothing here at all.
    if (secrets?.length) {
      out.push(el('h4', { class: 'sechead' }, el('span', { text: `Secret milestones · ${secrets.length} found` })),
        el('div', { class: 'small', text: 'Found by doing, never told.' }), secretList(secrets, mine, after));
    }
    return out;
  }



  /**
   * A profile's picture (its initial, where there is none) in its frame, as its owner chose (`frame.style`): the
   * orbit of its prestige round a ring in its level's colour, its stone hung under it ("crystal", as it comes); a
   * plain ring in the gradient of a gem they have unlocked ("gem", `frame.gem`); or no frame at all ("none").
   */
  function picture(name, level, blurred = false, url = '', big = false, stone = '', frame = null, fit = null) {
    const shown = !!url && /^data:image\/(png|jpeg|webp);base64,/.test(url);
    const pic = el('div', { class: `pic${blurred ? ' blurred' : ''}${shown ? ' has-picture' : ''}`, text: shown ? '' : (name || '?').slice(0, 1).toUpperCase(),
      'aria-hidden': 'true', title: blurred ? 'Hidden for a while, after reports' : '' });
    // (In its circle as its owner placed it: the point kept in view, the zoom -- as a banner in its frame.)
    if (shown) pic.append(bannerImg(url, fit));
    const style = frame?.style === 'gem' && GEM_COLOURS[frame.gem] ? 'gem' : frame?.style === 'none' ? 'none' : 'crystal';
    if (style !== 'crystal') {
      const wrap = el('div', { class: `picwrap simple ${style === 'gem' ? 'gemring' : 'bare'}${big ? ' big' : ''}`,
        dataset: { frame: style, gem: style === 'gem' ? frame.gem : '' } }, pic);
      if (style === 'gem') {
        const gem = GEM_COLOURS[frame.gem];
        wrap.style.setProperty('--fr', frame.gem === 'opal'
          ? 'linear-gradient(135deg, #fbe3f6, #c4ecf8 40%, #f9efbd 72%, #b9a0e0)'
          : `linear-gradient(135deg, ${shade(gem, 0.55)}, ${gem} 50%, ${shade(gem, -0.4)})`);
      }
      return wrap;
    }
    // The orbit (0.20.8): behind the picture its rings, stars and stone; in front of it, from prestige VIII, the star on top.
    const prestige = Math.floor((Number(level) || 0) / 100);
    const { back, front } = DRAW.frameOrbit(Number(level) || 0, GEM_COLOURS[stone] ? stone : '');
    const layer = (inner, cls, data) => {
      const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      svg.setAttribute('class', cls);
      svg.setAttribute('viewBox', '-20 -20 140 140');
      svg.setAttribute('aria-hidden', 'true');
      Object.assign(svg.dataset, data);
      svg.innerHTML = inner;
      return svg;
    };
    const top = prestige >= 10 ? 'eight' : prestige >= 9 ? 'cut' : prestige >= 8 ? 'star' : '';
    const cls = ['picwrap', 'orbit-frame', prestige ? 'starred' : '', top ? 'top' : '', big ? 'big' : ''].filter(Boolean).join(' ');
    return el('div', { class: cls, dataset: { frame: 'crystal' } },
      layer(back, 'orbit', { stars: String(2 * Math.min(7, prestige)), stone: GEM_COLOURS[stone] ? stone : '', prestige: String(prestige) }),
      pic, front ? layer(front, 'orbit-top', { top }) : null);
  }

  // ---- groups (social.py, socialpreview.py)
  function levelBadge(level) {
    const b = el('span', { class: 'lvb', text: `Lv ${Number(level) || 0}` });
    b.style.setProperty('--lv', TIER_COLOURS[['gray', 'green', 'cyan', 'blue', 'purple', 'magenta', 'pink', 'yellow', 'orange', 'red'][
      Math.floor(((Number(level) || 0) % 100) / 10)]]);
    return b;
  }
  function groupTags(g) {
    const tags = [el('span', { class: 'tag', text: g.public ? 'Public' : 'Private' })];
    if (g.share) tags.push(el('span', { class: 'tag share', text: 'Numbers shared', title: 'Its members see one another’s numbers' }));
    if (g.pending) tags.push(el('span', { class: 'tag wait', text: 'Asked to join' }));
    if (g.owner) tags.push(el('span', { class: 'tag', text: 'Yours' }));
    return tags;
  }
  function groupPic(g, small = false) {
    const pic = el('span', { class: `gpic${small ? ' small' : ''}${g.picture ? ' has-picture' : ''}`, text: g.picture ? '' : (g.name || '?').slice(0, 1).toUpperCase(),
      'aria-hidden': 'true' });
    if (g.picture && /^data:image\/(png|jpeg|webp);base64,/.test(g.picture)) pic.style.backgroundImage = `url("${g.picture}")`;
    return pic;
  }
  function tagChips(tags, most = 99) {
    const shown = (tags || []).slice(0, most);
    if (!shown.length) return null;
    return el('span', { class: 'gtags' }, ...shown.map((t) => el('span', { class: t.ok ? 'gtag' : 'gtag held', text: t.text,
      title: t.ok ? '' : 'Your own tag: others see it once a moderator has said yes to it' })),
    (tags || []).length > most ? el('span', { class: 'gtag', text: `+${tags.length - most}` }) : null);
  }
  function groupRow(g) {
    return el('button', { type: 'button', class: 'grp', dataset: { id: g.id }, onclick: () => openGroup(g.id) },
      groupPic(g, true), el('span', { class: 'gn', text: g.name }), tagChips(g.tags, 2), ...groupTags(g),
      el('span', { class: 'gc', text: `${g.count}/${g.size}` }));
  }

  /**
   * Choosing a group's tags: Sluka's own, by kind (languages, media, level), or your own words -- five at most; your
   * own wait for a moderator's yes before others see them.  `picked`: the tags as they are ({text, preset, ok}).
   */
  async function tagPicker(picked = []) {
    const answer = await call('social/tag-presets', {});
    const presets = answer?.presets || {};
    const most = answer?.most || 5;
    let tags = picked.map((t) => ({ text: t.text, preset: !!t.preset, ok: !!t.ok }));
    const box = el('div', { class: 'tagpick' });
    const count = el('span', { class: 'small' });
    const own = el('input', { type: 'text', maxlength: String(answer?.longest || 20), placeholder: 'A tag of your own', 'aria-label': 'A tag of your own' });
    const ownChips = el('div', { class: 'tchips' });
    const err = errLine();
    let draw = () => {};
    const sections = Object.entries(presets).map(([kind, list]) => {
      const chips = list.map((text) => {
        const chip = el('button', { type: 'button', class: 'tchip', dataset: { tag: text }, text });
        chip.addEventListener('click', () => {
          const has = tags.some((t) => t.text === text);
          if (!has && tags.length >= most) return sayErr(err, `${most} tags at most.`);
          tags = has ? tags.filter((t) => t.text !== text) : [...tags, { text, preset: true, ok: true }];
          draw();
        });
        return chip;
      });
      return [el('div', { class: 'ts', text: kind }), el('div', { class: 'tchips' }, ...chips), chips];
    });
    draw = () => {
      sayErr(err, '');
      for (const [, , chips] of sections) {
        for (const chip of chips) {
          const on = tags.some((t) => t.text === chip.dataset.tag);
          chip.setAttribute('aria-pressed', String(on));
          chip.disabled = !on && tags.length >= most;
        }
      }
      ownChips.replaceChildren(...tags.filter((t) => !t.preset).map((t) => el('button', { type: 'button', class: 'tchip', 'aria-pressed': 'true',
        title: t.ok ? 'Remove it' : 'Waits for a moderator’s yes -- click to remove it', dataset: { tag: t.text },
        onclick: () => { tags = tags.filter((x) => x !== t); draw(); } }, `${t.text}${t.ok ? '' : ' · held'} ×`)));
      count.textContent = `${tags.length} of ${most}`;
    };
    const add = el('button', { type: 'button', class: 'btn', text: 'Add' });
    const addOwn = () => {
      const text = own.value.split(/\s+/).filter(Boolean).join(' ');
      if (!text) return;
      if (tags.length >= most) return sayErr(err, `${most} tags at most.`);
      if (text.length < 2) return sayErr(err, 'A tag of your own is 2 letters or more.');
      if (tags.some((t) => t.text.toLowerCase() === text.toLowerCase())) return;
      const preset = Object.values(presets).flat().find((x) => x.toLowerCase() === text.toLowerCase());
      tags = [...tags, preset ? { text: preset, preset: true, ok: true } : { text, preset: false, ok: false }];
      own.value = '';
      draw();
    };
    add.addEventListener('click', addOwn);
    own.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); addOwn(); } });
    box.append(...sections.flatMap(([title, row]) => [title, row]),
      el('div', { class: 'ts', text: 'Your own' }), el('div', { class: 'row' }, own, add), ownChips,
      el('div', { class: 'small', text: 'Your own words wait for a moderator’s yes before others see them.' }), count, err);
    draw();
    return { box, value: () => tags.map((t) => t.text) };
  }
  /** The groups menu's icons, drawn in a 24-wide box. */
  const HUB_ICONS = {
    groups: '<circle cx="9" cy="8.5" r="3.2"/><path d="M3 19c.6-3.4 3-5.3 6-5.3s5.4 1.9 6 5.3"/><circle cx="17" cy="9.5" r="2.5"/><path d="M15.6 14.1c2.6.1 4.6 1.8 5.1 4.6"/>',
    make: '<circle cx="9" cy="8.5" r="3.2"/><path d="M3 19c.6-3.4 3-5.3 6-5.3 1.4 0 2.7.4 3.7 1.2"/><path d="M18 13v7M14.5 16.5h7"/>',
    code: '<circle cx="8" cy="12" r="4.2"/><path d="M12.2 12H21M18 12v3M21 12v2.5"/><circle cx="8" cy="12" r="1.3"/>',
    find: '<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5.5 5.5"/><path d="M8 10.5h5M10.5 8v5"/>',
    rank: '<path d="M8 4h8v5.5a4 4 0 0 1-8 0zM8 6H5.5v1.2a3.2 3.2 0 0 0 3 3.2M16 6h2.5v1.2a3.2 3.2 0 0 1-3 3.2M12 13.5v3.5M8.5 20h7M10 17h4"/>',
  };
  const hubIcon = (name) => `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" `
    + `stroke-linejoin="round">${HUB_ICONS[name]}</svg>`;
  /**
   * Groups & ranking (0.20.8): the panel wide, four big buttons -- make a group, join one with its code, find public
   * ones, the level ranking -- your groups under them, and for moderators, small at the foot, their page.  Each opens on
   * from here; back comes back here; back from here, to the panel as it was.
   */
  function openGroupsHub(p) {
    const draw = () => {
      const tile = (icon, title, sub, open) => el('button', { type: 'button', class: 'hubtile', dataset: { tile: icon }, onclick: open },
        el('span', { class: 'hubic', html: hubIcon(icon) }), el('span', { class: 'hubt', text: title }), el('span', { class: 'hubs', text: sub }));
      const groups = el('div', { class: 'groups', style: 'display: flex; flex-direction: column; gap: 6px' }, el('div', { class: 'note', text: 'Your groups…' }));
      // (0.20.9) Your groups first, rows as big as the buttons below them; then the four big buttons.
      const box = el('div', { class: 'prof hub', style: 'animation: none' }, el('h4', { text: 'Your groups' }), groups,
        el('div', { class: 'hubtiles' },
          tile('make', 'Make a group', 'Public or private, its own name and tags', () => openMakeGroup()),
          tile('code', 'Join with a code', 'A group’s code, from one of its members', () => openJoinCode()),
          tile('find', 'Find groups', 'Public groups, by name or tag', () => openPublicGroups()),
          tile('rank', 'Level ranking', 'Everyone by EXP, or EXP gained lately', () => openRanking())));
      // For moderators, small at the foot: their page (asked each time it is drawn -- a key may just have made you one).
      const modLink = () => el('div', { class: 'hubmod' }, el('button', { type: 'button', class: 'linkish', html: `${SHIELD_SMALL}<span>Moderation</span>`,
        onclick: () => openModeration() }));
      if (p?.moderator) box.append(modLink());
      call('social/mod-state', {}).then((m) => {
        const has = box.querySelector('.hubmod');
        if (m?.moderator && !has) box.append(modLink());
        else if (m && !m.moderator && has) has.remove();
      });
      fillGroups(groups);
      return box;
    };
    openSocial('Groups & ranking', draw(), 'hub', draw);
  }
  /** Back to Groups & ranking, where it is on the trail (drawn again: your groups as they are now); else the panel. */
  function toHub() {
    const at = socTrail.findIndex((step) => step.key === 'hub');
    if (view !== 'social' || at < 0) {
      showView('home');
      return;
    }
    socTrail.length = at + 1;
    const step = socTrail[at];
    if (step.redraw) step.node = step.redraw();
    showSocialStep(step.title, step.node);
  }
  async function fillGroups(box) {
    const answer = await call('social/groups', {});
    if (!answer?.ok) {
      box.replaceChildren(el('div', { class: 'note err', text: answer?.error || 'Your groups could not be had.' }));
      return;
    }
    box.replaceChildren(...(answer.groups.length ? answer.groups.map(groupRow)
      : [el('div', { class: 'note', text: 'You are in no groups yet.' })]));
  }
  function errLine() {
    return el('div', { class: 'err', role: 'alert', hidden: true });
  }
  function sayErr(line, text) {
    line.textContent = text || '';
    line.hidden = !text;
  }
  /** Yes to a group's members seeing your numbers: asked on joining a group that shares them. */
  function shareConsent() {
    const box = el('input', { type: 'checkbox' });
    return { box, row: el('label', { class: 'opt' }, box, el('span', {}, 'Show my numbers to this group’s members',
      el('small', { text: 'This group’s members see one another’s words read, hours listened, Anki reviews and words known, '
        + 'whatever your profile hides. Leave the group to stop.' }))) };
  }

  async function openMakeGroup() {
    const name = el('input', { type: 'text', maxlength: '40', placeholder: 'Its name', 'aria-label': 'The group’s name' });
    const vis = el('select', { 'aria-label': 'Who sees it' },
      el('option', { value: 'public', text: 'Public: seen on its members’ profiles' }),
      el('option', { value: 'private', text: 'Private: joined with its code alone' }));
    const join = el('select', { 'aria-label': 'Who may join' },
      el('option', { value: 'request', text: 'Those I let in' }), el('option', { value: 'open', text: 'Anyone, at once' }));
    const joinField = el('label', { class: 'field' }, el('span', { text: 'Who may join' }), join);
    vis.addEventListener('change', () => { joinField.hidden = vis.value !== 'public'; });
    const size = el('select', { 'aria-label': 'Members at most' },
      ...Array.from({ length: 39 }, (_, i) => el('option', { value: String(i + 2), text: String(i + 2) })));
    size.value = '40';
    const share = el('input', { type: 'checkbox' });
    const err = errLine();
    const make = el('button', { type: 'button', class: 'btn primary', text: 'Make the group' });
    const tags = await tagPicker([]);
    make.addEventListener('click', async () => {
      make.disabled = true;
      const answer = await call('social/group-create', { name: name.value, public: vis.value === 'public', join: join.value,
        size: Number(size.value), share: share.checked, tags: tags.value() });
      make.disabled = false;
      if (!answer?.ok) return sayErr(err, `It could not be made: ${answer?.error || 'no answer'}.`);
      socTrail.pop();  // (the group in the form's place: back goes past it)
      openGroup(answer.group.id, answer.group);
    });
    openSocial('Make a group', el('div', { style: 'display: contents' },
      el('label', { class: 'field' }, el('span', { text: 'Name' }), name,
        el('small', { class: 'small', text: 'Others see it once a moderator has said yes to it.' })),
      el('label', { class: 'field' }, el('span', { text: 'Who sees it' }), vis), joinField,
      el('label', { class: 'field' }, el('span', { text: 'Members at most' }), size),
      el('label', { class: 'opt' }, share, el('span', {}, 'Members see one another’s numbers',
        el('small', { text: 'Each one says yes to it on joining. It cannot be changed afterwards.' }))),
      el('div', { class: 'field' }, el('span', { text: 'Tags' }), tags.box),
      el('div', { class: 'small', text: 'A picture can be added once it is made (with a Sluka licence).' }),
      err, el('div', { class: 'row' }, make)));
    setTimeout(() => name.focus({ preventScroll: true }), 0);
  }

  function openJoinCode() {
    const code = el('input', { type: 'text', class: 'code', maxlength: '12', placeholder: 'ABCD-EFGH', 'aria-label': 'The group’s code' });
    const err = errLine();
    const found = el('div', { style: 'display: contents' });
    const look = el('button', { type: 'button', class: 'btn', text: 'Look it up' });
    const lookUp = async () => {
      sayErr(err, '');
      found.replaceChildren();
      const answer = await call('social/group-lookup', { code: code.value });
      if (!answer?.ok) return sayErr(err, answer?.error ? `${answer.error[0].toUpperCase()}${answer.error.slice(1)}.` : 'No answer.');
      const g = answer.group;
      if (g.member) {
        socTrail.pop();
        return openGroup(g.id, g);
      }
      const consent = g.share ? shareConsent() : null;
      const join = el('button', { type: 'button', class: 'btn primary', text: 'Join it' });
      join.addEventListener('click', async () => {
        const got = await call('social/group-join', { code: code.value, shares: !!consent?.box.checked });
        if (!got?.ok) return sayErr(err, `${got?.error?.[0]?.toUpperCase() || ''}${got?.error?.slice(1) || 'No answer'}.`);
        socTrail.pop();
        openGroup(got.group.id, got.group);
      });
      found.replaceChildren(
        el('div', { class: 'grp', style: 'cursor: default' }, el('span', { class: 'gn', text: g.name }), ...groupTags(g),
          el('span', { class: 'gc', text: `${g.count}/${g.size}` })),
        consent ? consent.row : null, el('div', { class: 'row' }, join));
    };
    look.addEventListener('click', lookUp);
    code.addEventListener('keydown', (e) => { if (e.key === 'Enter') lookUp(); });
    openSocial('Join with a code', el('div', { style: 'display: contents' },
      el('p', { class: 'small', text: 'A group’s code, from one of its members: private groups are joined this way alone.' }),
      el('div', { class: 'row' }, code, look), err, found,
      el('div', { class: 'note', text: 'Preview: try STDY-BDDS (private, numbers shared) or KANJ-1DAY.' })));
    setTimeout(() => code.focus({ preventScroll: true }), 0);
  }

  /** A group's picture, for its maker: with a licence, from someone of 18 or more, made 256 pixels square. */
  function groupPictureControls(g, refresh) {
    const box = el('div', { class: 'picctl' }, el('span', { style: 'font-weight: 600', text: 'Its picture' }));
    const file = el('input', { type: 'file', accept: 'image/png,image/jpeg,image/webp', hidden: true });
    const adult = el('input', { type: 'checkbox' });
    const err = errLine();
    const pick = el('button', { type: 'button', class: 'btn', text: g.picture ? 'Change its picture' : 'Add a picture' , disabled: g.picture_next ? '' : null });
    pick.addEventListener('click', () => {
      if (!adult.checked) return sayErr(err, 'Say that you are 18 or older, and that it keeps to the rules.');
      sayErr(err, '');
      file.click();
    });
    file.addEventListener('change', async () => {
      const chosen = file.files?.[0];
      file.value = '';
      if (!chosen) return;
      try {
        const got = await call('social/group-picture', { id: g.id, data: await squarePicture(chosen), adult: true });
        if (!got?.ok) return sayErr(err, `It could not be kept: ${got?.error || 'no answer'}.`);
        refresh(got);
      } catch {
        sayErr(err, 'That file could not be read as a picture.');
      }
    });
    box.append(el('label', { class: 'opt' }, adult, el('span', {}, 'I am 18 or older, and the picture keeps to Sluka social’s rules',
      el('small', { text: 'It needs a Sluka licence. Others see it once a moderator has said yes to it.' }))),
    el('div', { class: 'row' }, pick, g.picture ? el('button', { type: 'button', class: 'btn quiet', text: 'Remove it',
      onclick: async () => refresh(await call('social/group-picture', { id: g.id, data: '' })) }) : null), err, file);
    if (g.picture && !g.picture_ok) box.append(el('div', { class: 'small', text: 'Waiting for a moderator’s yes: you alone see it for now.' }));
    box.append(...reviewNotes(null, g.picture_next, 'picture').slice(0, 2));
    const no = (g.refused || []).filter((r) => r.kind === 'group-picture').pop();
    if (no && !g.picture) box.append(el('div', { class: 'review no' }, el('b', { text: 'Not let through, and taken down: ' }), no.reason));
    return box;
  }

  /**
   * Find groups: the public ones only (a private group is never shown: joined with its code alone) -- looked for by
   * words in their name or tags, narrowed by tags (each one picked: all of them), sorted by members, newest or name;
   * each a card with its banner, its picture over it, its name, members, tags, and where you stand with it.
   */
  /**
   * A group that shares numbers, for its members: what they have done together (totals), its own leaderboard (by
   * the last 30 days' EXP, EXP in all, words read, hours listened, Anki reviews or words known), and its every
   * day's listening, reading and EXP, all its members together, over the last 30 days.
   */
  function groupStats(g) {
    const st = g.stats;
    const t = st.totals;
    const box = el('div', { class: 'gstats' }, el('h3', { class: 'part', text: 'The group’s numbers' }),
      el('div', { class: 'small', text: `All ${st.members.length} members together: each said yes to sharing their numbers on joining.` }),
      el('div', { class: 'prof gtotals' }, el('div', { class: 'nums' },
        numBox('read', nf(t.read), 'Words read'), numBox('listen', `${nf(t.listen_h)} h`, 'Listened'),
        numBox('anki', nf(t.anki), 'Anki reviews'), numBox('known', nf(t.known), 'Words known'),
        numBox('learn', nf(t.exp_30), 'EXP, last 30 days'))));
    // Its leaderboard.
    const metrics = [['exp_30', 'EXP, last 30 days', (v) => `${nf(v)} EXP`], ['exp', 'EXP in all', (v) => `${nf(v)} EXP`],
      ['read', 'Words read', (v) => `${nf(v)} words`], ['listen_h', 'Hours listened', (v) => `${nf(v)} h`],
      ['anki', 'Anki reviews', (v) => `${nf(v)} reviews`], ['known', 'Words known', (v) => `${nf(v)} known`]];
    const pick = el('select', { 'aria-label': 'Ranked by' }, ...metrics.map(([k, label]) => el('option', { value: k, text: label })));
    const list = el('div', { class: 'gboard' });
    const draw = () => {
      const [key, , fmt] = metrics.find(([k]) => k === pick.value);
      const rows = [...st.members].sort((a, b) => b[key] - a[key]);
      const most = Math.max(1, ...rows.map((r) => r[key]));
      list.replaceChildren(...rows.map((r, i) => el('div', { class: r.you ? 'gbrow you' : 'gbrow', dataset: { user: r.id } },
        el('span', { class: 'rk', text: `#${i + 1}` }),
        el('span', { class: 'rpic', style: `--lv: ${tierOf(r.level)}` }, picture(r.name, r.level, false, r.picture || '', false, r.stone || '',
          r.frame, r.picture_fit)),
        el('span', { class: 'gbn' }, el('b', { text: r.name }), r.you ? el('span', { class: 'tag', style: 'margin-left: 6px', text: 'You' }) : null),
        el('span', { class: 'gbbar' }, el('i', { style: `width: ${((r[key] / most) * 100).toFixed(1)}%` })),
        el('span', { class: 'gbv', text: fmt(r[key]) }))));
    };
    pick.addEventListener('change', draw);
    draw();
    box.append(el('div', { class: 'gbhead' }, el('h4', { text: 'Its leaderboard' }), el('label', { class: 'gsort' }, el('span', { text: 'By' }), pick)), list);
    // Day by day, week by week, month by month, since the beginning: all together -- one toggle above, for them all.
    const periods = {
      daily: { label: 'Daily', each: 'day', series: st.days || [], span: 'in 30 days', name: (k) => shortDay(k), first: (k) => shortDay(k) },
      weekly: { label: 'Weekly', each: 'week', series: st.weeks || [], span: `in ${(st.weeks || []).length} weeks`,
        name: (k) => `week of ${shortDay(k)}`, first: (k) => shortDay(k) },
      monthly: { label: 'Monthly', each: 'month', series: (st.months || []).slice(-12), span: `in ${Math.min(12, (st.months || []).length)} months`,
        name: (k) => monthName(k), first: (k) => monthName(k) },
      forever: { label: 'All Time', each: 'month', series: st.months || [], span: 'since the beginning', name: (k) => monthName(k),
        first: (k) => monthName(k) },
    };
    const hours = (v) => `${nf(Math.round(v * 10) / 10)} h`;
    const measures = [['learn_h', 'Time spent learning', hours, '#e8822a'], ['listen_h', 'Hours listened', hours, '#9b59d0'],
      ['read', 'Words read', (v) => `${nf(v)} words`, '#2f6fdb'], ['exp', 'EXP earned', (v) => `${nf(v)} EXP`, '#c8961a']];
    const toggle = (now, pick, cls) => {
      const bar = el('div', { class: `ptabs ${cls}`, role: 'tablist' });
      for (const [key, p] of Object.entries(periods)) {
        bar.append(el('button', { type: 'button', role: 'tab', class: 'ptab', dataset: { period: key }, 'aria-selected': String(key === now),
          text: p.label, onclick: () => pick(key) }));
      }
      return bar;
    };
    const charts = el('div', { class: 'gcharts' });
    const slots = measures.map(([key, title, fmt, colour]) => {
      const slot = el('div', { class: 'pchart', dataset: { measure: key } });
      slot.draw = (period) => {
        const p = periods[period];
        slot.dataset.period = period;
        slot.replaceChildren(dayChart(p.series, key, `${title}, each ${p.each}`, fmt, colour, p) || el('div', { class: 'note', text: 'Nothing yet.' }));
      };
      return slot;
    });
    const all = el('div', { class: 'pall' });
    const syncAll = () => {
      all.replaceChildren(toggle(slots[0].dataset.period, (k) => { slots.forEach((x) => x.draw(k)); syncAll(); }, 'global'));
    };
    charts.append(...slots);
    slots.forEach((x) => x.draw('daily'));
    syncAll();
    box.append(el('div', { class: 'gbhead' }, el('h4', { text: 'All together' }), all), charts);
    return box;
  }
  /**
   * One of a group's charts: a bar a day for the last 30 days, `key` of each, in `colour`, on a quiet baseline; the
   * 30 days' total and the best day above it, a day's own on hovering it (and a table read aloud).
   */
  const shortDay = (day) => new Date(`${day}T12:00:00`).toLocaleDateString(undefined, { day: 'numeric', month: 'short' });
  const monthName = (m) => new Date(`${m}-15T12:00:00`).toLocaleDateString(undefined, { month: 'short', year: 'numeric' });
  function dayChart(days, key, title, fmt, colour, period = null) {
    if (!days?.length) return null;
    const W = 600;
    const H = 120;
    const top = 12;
    const gap = 2;
    const bw = (W - gap * (days.length - 1)) / days.length;
    const most = Math.max(...days.map((d) => d[key] || 0), 0.0001);
    const step = 10 ** Math.floor(Math.log10(most));
    const ceil = Math.ceil(most / step) * step;
    const dayName = period?.name || shortDay;
    const span = period?.span || 'in 30 days';
    const total = days.reduce((a, d) => a + (d[key] || 0), 0);
    const best = days.reduce((a, d) => ((d[key] || 0) > (a[key] || 0) ? d : a), days[0]);
    let bars = '';
    days.forEach((d, i) => {
      const h = Math.round(((d[key] || 0) / ceil) * (H - top));
      const x = i * (bw + gap);
      const r = Math.min(4, h / 2, bw / 2);
      if (h > 0) {
        bars += `<path class="bar" d="M${x.toFixed(2)},${H} V${H - h + r} Q${x.toFixed(2)},${H - h} ${(x + r).toFixed(2)},${H - h}`
          + ` H${(x + bw - r).toFixed(2)} Q${(x + bw).toFixed(2)},${H - h} ${(x + bw).toFixed(2)},${H - h + r} V${H} Z" fill="${colour}"/>`;
      }
      bars += `<rect class="hit" data-i="${i}" x="${x.toFixed(2)}" y="0" width="${(bw + gap).toFixed(2)}" height="${H}" fill="transparent"/>`;
    });
    const svg = `<svg viewBox="0 0 ${W} ${H + 1}" preserveAspectRatio="none" width="100%" height="${H + 1}" role="img"`
      + ` aria-label="${title}: ${fmt(total)} ${span}, the most ${fmt(best[key] || 0)}, ${dayName(best.day)}">`
      + `<line x1="0" y1="${top}" x2="${W}" y2="${top}" stroke="currentColor" stroke-opacity=".12" stroke-dasharray="3 4"/>`
      + `${bars}<line x1="0" y1="${H + 0.5}" x2="${W}" y2="${H + 0.5}" stroke="currentColor" stroke-opacity=".3"/></svg>`;
    const tip = el('div', { class: 'ctip', hidden: true });
    const plot = el('div', { class: 'cplot', html: svg });
    plot.append(tip);
    plot.addEventListener('pointermove', (e) => {
      const hit = e.target.closest?.('.hit');
      if (!hit) { tip.hidden = true; return; }
      const d = days[Number(hit.dataset.i)];
      tip.textContent = `${dayName(d.day)}: ${fmt(d[key] || 0)}`;
      tip.hidden = false;
      const b = plot.getBoundingClientRect();
      tip.style.left = `${Math.min(b.width - 130, Math.max(0, e.clientX - b.left - 50))}px`;
    });
    plot.addEventListener('pointerleave', () => { tip.hidden = true; });
    const table = el('table', { class: 'sr' }, el('caption', { text: title }),
      ...days.map((d) => el('tr', {}, el('th', { text: dayName(d.day) }), el('td', { text: fmt(d[key] || 0) }))));
    return el('div', { class: 'xpchart daychart', dataset: { key } },
      el('h4', { text: title }),
      el('div', { class: 'cmeta' }, el('span', { text: `${fmt(total)} ${span} · best ${fmt(best[key] || 0)} (${dayName(best.day)})` }),
        el('span', { text: `${fmt(ceil)} ┐` })),
      plot,
      el('div', { class: 'caxis' }, el('span', { text: (period?.first || shortDay)(days[0].day) }),
        el('span', { text: period && period.each !== 'day' ? `this ${period.each}` : 'today' })),
      table);
  }

  /** A group's banner: its maker's, a licence's, 18 or older said; others see it once a moderator has said yes. */
  function groupBannerControls(g, refresh) {
    const box = el('div', { class: 'picctl' }, el('span', { style: 'font-weight: 600', text: 'Its banner' }));
    const file = el('input', { type: 'file', accept: 'image/png,image/jpeg,image/webp', hidden: true });
    const adult = el('input', { type: 'checkbox' });
    const err = errLine();
    const pick = el('button', { type: 'button', class: 'btn', text: g.banner ? 'Change its banner' : 'Add a banner' , disabled: g.banner_next ? '' : null });
    pick.addEventListener('click', () => {
      if (!adult.checked) return sayErr(err, 'Say that you are 18 or older, and that it keeps to the rules.');
      sayErr(err, '');
      file.click();
    });
    file.addEventListener('change', async () => {
      const chosen = file.files?.[0];
      file.value = '';
      if (!chosen) return;
      try {
        const got = await call('social/group-banner', { id: g.id, data: await widePicture(chosen), adult: true });
        if (!got?.ok) return sayErr(err, `It could not be kept: ${got?.error || 'no answer'}.`);
        refresh(got);
      } catch {
        sayErr(err, 'That file could not be read as a picture.');
      }
    });
    box.append(el('label', { class: 'opt' }, adult, el('span', {}, 'I am 18 or older, and the banner keeps to Sluka social’s rules',
      el('small', { text: 'It needs a Sluka licence. Others see it once a moderator has said yes to it.' }))),
    el('div', { class: 'row' }, pick, g.banner ? el('button', { type: 'button', class: 'btn quiet', text: 'Remove it',
      onclick: async () => refresh(await call('social/group-banner', { id: g.id, data: '' })) }) : null), err, file);
    if (g.banner && !g.banner_ok) box.append(el('div', { class: 'small', text: 'Waiting for a moderator’s yes: you alone see it for now.' }));
    box.append(...reviewNotes(null, g.banner_next, 'banner').slice(0, 2));
    const no = (g.refused || []).filter((r) => r.kind === 'group-banner').pop();
    if (no && !g.banner) box.append(el('div', { class: 'review no' }, el('b', { text: 'Not let through, and taken down: ' }), no.reason));
    return box;
  }

  async function openPublicGroups() {
    const state = { query: '', tags: new Set(), sort: 'members', tagFind: '' };
    const search = el('input', { type: 'search', class: 'gsearch', placeholder: 'Look for groups by name or tag…', 'aria-label': 'Look for groups' });
    const sort = el('select', { 'aria-label': 'Sort by' }, el('option', { value: 'members', text: 'Most members' }),
      el('option', { value: 'newest', text: 'Newest' }), el('option', { value: 'name', text: 'Name' }));
    const tagFind = el('input', { type: 'search', class: 'tagfind', placeholder: 'Find a tag…', 'aria-label': 'Find a tag' });
    const tagBox = el('div', { class: 'gtagpick' });
    const shown = el('div', { class: 'small gshown' });
    const grid = el('div', { class: 'gcards' });
    let lastTags = [];
    const drawTags = () => {
      const f = state.tagFind.trim().toLowerCase();
      tagBox.replaceChildren(...lastTags.filter((t) => !f || t.text.toLowerCase().includes(f) || state.tags.has(t.text)).map((t) => el('button', {
        type: 'button', class: 'tchip', 'aria-pressed': String(state.tags.has(t.text)), dataset: { tag: t.text },
        onclick: () => { state.tags.has(t.text) ? state.tags.delete(t.text) : state.tags.add(t.text); load(); } },
      t.text, el('span', { class: 'tcount', text: String(t.count) }))));
      if (!tagBox.childElementCount) tagBox.append(el('span', { class: 'small', text: 'No such tag.' }));
    };
    let n = 0;
    const load = async () => {
      const mine = ++n;
      const got = await call('social/find-groups', { query: state.query, tags: [...state.tags], sort: state.sort });
      if (mine !== n) return;
      if (!got?.ok) {
        grid.replaceChildren(el('div', { class: 'err', text: got?.error || 'No answer.' }));
        return;
      }
      lastTags = got.tags;
      drawTags();
      shown.textContent = `Showing ${got.groups.length} of ${got.of} public groups`;
      grid.replaceChildren(...(got.groups.length ? got.groups.map(groupCard)
        : [el('div', { class: 'note', text: 'No public group has that. Make one?' })]));
    };
    let wait = 0;
    search.addEventListener('input', () => {
      clearTimeout(wait);
      wait = setTimeout(() => { state.query = search.value; load(); }, 220);
    });
    sort.addEventListener('change', () => { state.sort = sort.value; load(); });
    tagFind.addEventListener('input', () => { state.tagFind = tagFind.value; drawTags(); });
    const page = el('div', { class: 'gfind' },
      el('div', { class: 'gfbar' }, search, el('label', { class: 'gsort' }, el('span', { text: 'Sort by' }), sort)),
      el('div', { class: 'gfbody' },
        el('aside', { class: 'gfside' }, el('h4', { text: 'Tags' }), tagFind, tagBox,
          el('div', { class: 'small', text: 'Each tag picked: groups with all of them.' })),
        el('div', { class: 'gfmain' }, shown, grid)),
      el('div', { class: 'note', text: 'Only public groups are shown here: a private group is joined with its code alone.' }),
      el('div', { class: 'row' }, el('button', { type: 'button', class: 'btn quiet', text: 'Start the preview over',
        title: 'Its made-up groups as they came, and none of yours',
        onclick: async () => { await call('social/preview-reset', {}); openPublicGroups(); } })));
    openSocial('Find groups', page, 'find-groups');
    await load();
    search.focus({ preventScroll: true });
  }
  /** A group's banner: its own, or one in a colour of its own (from its name), and its picture over its foot. */
  function groupBanner(g, cls = 'gban') {
    const ban = el('div', { class: cls });
    let h = 0;
    for (const c of g.id || g.name || '') h = (h * 31 + c.charCodeAt(0)) % 360;
    ban.style.setProperty('--gh', String(h));
    if (g.banner && /^data:image\/(png|jpeg|webp);base64,/.test(g.banner)) ban.append(el('img', { src: g.banner, alt: '', draggable: 'false' }));
    return ban;
  }
  function groupCard(g) {
    const where = g.member ? (g.owner ? 'Yours' : 'You’re a member') : g.pending ? 'Asked to join' : g.join === 'open' ? 'Open to join' : 'Joins on request';
    return el('button', { type: 'button', class: 'gcard', dataset: { id: g.id }, onclick: () => openGroup(g.id) },
      groupBanner(g, 'gban small'), groupPic(g),
      el('span', { class: 'gcn', text: g.name }),
      el('span', { class: 'gcm', text: `${g.count}/${g.size} members` }),
      tagChips(g.tags, 3) || el('span', {}),
      el('span', { class: `gcw${g.member ? ' in' : ''}`, text: where }));
  }

  async function openGroup(id, known = null) {
    let g = known;
    if (!g) {
      const answer = await call('social/group', { id });
      if (!answer?.ok) {
        openSocial('Group', el('div', { class: 'err', text: answer?.error || 'No answer.' }), `group:${id}`);
        return;
      }
      g = answer.group;
    }
    openSocial(g.name, drawGroup(g), `group:${g.id}`);
  }
  function drawGroup(g) {
    const box = el('div', { style: 'display: contents', dataset: { group: g.id } });
    const err = errLine();
    const refresh = (got) => {
      if (got?.ok && got.group) openGroup(g.id, got.group);
      else if (got?.ok) openGroup(g.id);
      else sayErr(err, `${got?.error?.[0]?.toUpperCase() || ''}${got?.error?.slice(1) || 'No answer'}.`);
    };
    box.append(groupBanner(g), el('div', { class: 'ghead under' }, groupPic(g),
      el('div', { style: 'display: flex; flex-direction: column; gap: 6px' },
        el('div', { class: 'row' }, ...groupTags(g), el('span', { class: 'gc', text: `${g.count} of ${g.size} members` })),
        tagChips(g.tags))));
    if (!g.name_ok) {
      const no = (g.refused || []).filter((r) => r.kind === 'group-name').pop();
      box.append(no ? el('div', { class: 'review no' }, el('b', { text: 'Its name was not let through: ' }), `${no.reason} Others see “New group”: `
        + 'give it another name in its settings.')
        : el('div', { class: 'note', text: 'Its name waits for a moderator’s yes: until then others see “New group”.' }));
    }
    for (const no of (g.refused || []).filter((r) => r.kind === 'tag').slice(-3)) {
      box.append(el('div', { class: 'review no' }, el('b', { text: `The tag “${no.text}” was not let through: ` }), no.reason));
    }
    if (g.share) box.append(el('div', { class: 'note', text: 'Its members see one another’s numbers: each said yes to it on joining.' }));
    if (g.pending) {
      box.append(el('div', { class: 'note', text: 'You asked to join: its maker lets you in.' }),
        el('div', { class: 'row' }, el('button', { type: 'button', class: 'btn', text: 'Take back my request',
          onclick: async () => refresh(await call('social/group-cancel', { id: g.id })) })));
    } else if (!g.member) {
      const consent = g.share ? shareConsent() : null;
      box.append(consent ? consent.row : null, el('div', { class: 'row' }, el('button', { type: 'button', class: 'btn primary',
        text: g.join === 'open' ? 'Join it' : 'Ask to join',
        onclick: async () => refresh(await call('social/group-join', { id: g.id, shares: !!consent?.box.checked })) })));
    }
    box.append(err);
    if (g.code) {
      const copy = el('button', { type: 'button', class: 'btn', text: 'Copy' });
      copy.addEventListener('click', async () => {
        try {
          await navigator.clipboard.writeText(g.code);
          copy.textContent = 'Copied';
        } catch {
          copy.textContent = 'Select it';
        }
      });
      box.append(el('h4', { text: 'Its code' }), el('div', { class: 'codebox' }, el('b', { text: g.code }), copy),
        el('div', { class: 'small', text: g.public ? 'Anyone with it may join, without asking.' : 'Give it to whoever you want in it.' }));
    }
    if (g.owner && g.requests?.length) {
      box.append(el('h4', { text: 'Asking to join' }), ...g.requests.map((r) => el('div', { class: 'mem', dataset: { user: r.id } },
        levelBadge(r.level), el('span', { class: 'mn', text: r.name }),
        el('span', { class: 'row' },
          el('button', { type: 'button', class: 'btn primary', text: 'Let in',
            onclick: async () => refresh(await call('social/group-answer', { id: g.id, user: r.id, yes: true })) }),
          el('button', { type: 'button', class: 'btn', text: 'Turn away',
            onclick: async () => refresh(await call('social/group-answer', { id: g.id, user: r.id, yes: false })) })))));
    }
    if (g.members) {
      box.append(el('h4', { text: 'Members' }), el('div', { class: 'memgrid' }, ...g.members.map((m) => {
        const row = el('div', { class: m.you ? 'mem' : 'mem clickable', dataset: { user: m.id },
          title: m.you ? '' : `${m.name}’s profile`, onclick: (e) => { if (!m.you && !e.target.closest('button')) openPerson(m.id); } },
          el('span', { class: 'rpic', style: `--lv: ${tierOf(m.level)}` }, picture(m.name, m.level, false, m.picture || '', false, m.stone || '',
            m.frame, m.picture_fit)),
          levelBadge(m.level),
          el('span', { class: 'mn' }, m.name, m.owner ? el('span', { class: 'tag', style: 'margin-left: 6px', text: 'Maker' }) : null,
            m.you ? el('span', { class: 'tag', style: 'margin-left: 6px', text: 'You' }) : null),
          g.owner && !m.you ? el('button', { type: 'button', class: 'x', text: '×', title: `Take ${m.name} out of the group`,
            'aria-label': `Take ${m.name} out of the group`,
            onclick: async () => {
              // Never at one click: asked first.
              if (!(await askSure(`Take ${m.name} out of the group?`, 'Take them out',
                `${m.name} will no longer be a member of “${g.name}”, nor see what its members share.`))) return;
              refresh(await call('social/group-remove', { id: g.id, user: m.id }));
            } }) : el('span', {}));
        const st = m.stats;
        if (st) row.append(el('span', { class: 'ms', text: `${nf(st.read)} words read · ${nf(st.listen_h)} h listened · `
          + `${nf(st.anki)} Anki reviews · ${nf(st.known)} known` }));
        return row;
      })));
    }
    if (g.owner) {
      const size = el('select', { 'aria-label': 'Members at most' },
        ...Array.from({ length: 41 - Math.max(2, g.count) }, (_, i) => {
          const n = Math.max(2, g.count) + i;
          return el('option', { value: String(n), text: String(n) });
        }));
      size.value = String(g.size);
      size.addEventListener('change', async () => refresh(await call('social/group-change', { id: g.id, size: Number(size.value) })));
      const settings = [el('h4', { text: 'Its settings' }), modWait('Its name, picture, banner and own tags'),
        el('label', { class: 'field' }, el('span', { text: 'Members at most' }), size)];
      if (g.public) {
        const join = el('select', { 'aria-label': 'Who may join' },
          el('option', { value: 'request', text: 'Those I let in' }), el('option', { value: 'open', text: 'Anyone, at once' }));
        join.value = g.join;
        join.addEventListener('change', async () => refresh(await call('social/group-change', { id: g.id, join: join.value })));
        settings.push(el('label', { class: 'field' }, el('span', { text: 'Who may join' }), join));
      }
      box.append(...settings);
      // Its tags, and its picture.
      const tagsWrap = el('div', { class: 'field' }, el('span', { text: 'Tags' }), el('div', { class: 'small', text: 'Tags…' }));
      box.append(tagsWrap);
      tagPicker(g.tags || []).then((tags) => {
        const save = el('button', { type: 'button', class: 'btn', text: 'Keep these tags',
          onclick: async () => refresh(await call('social/group-tags', { id: g.id, tags: tags.value() })) });
        tagsWrap.replaceChildren(el('span', { text: 'Tags' }), tags.box, el('div', { class: 'row' }, save));
      });
      box.append(groupPictureControls(g, refresh), groupBannerControls(g, refresh));
    }
    if (g.stats) box.append(groupStats(g));
    if (g.member) {
      const leave = el('button', { type: 'button', class: 'btn', text: 'Leave the group' });
      const sure = el('div', { class: 'row', hidden: true },
        el('span', { text: g.owner && g.count > 1 ? 'Leave it? It goes to the member who has been in it longest.'
          : g.count === 1 ? 'Leave it? It is no more once its last member leaves.' : 'Leave it?' }),
        el('button', { type: 'button', class: 'btn primary', text: 'Leave', onclick: async () => {
          const got = await call('social/group-leave', { id: g.id });
          if (got?.ok) toHub();
          else sayErr(err, got?.error || 'No answer.');
        } }),
        el('button', { type: 'button', class: 'btn', text: 'Stay', onclick: () => { sure.hidden = true; leave.hidden = false; } }));
      leave.addEventListener('click', () => { leave.hidden = true; sure.hidden = false; });
      box.append(el('div', { class: 'row', style: 'margin-top: 6px' }, leave), sure);
    }
    return box;
  }

  /**
   * Are you sure?  A small dialog over the panel: `title`, `detail` below it, and Cancel or `yes` (red: it takes
   * something away).  Escape, or a click beside it: Cancel.  Answers true for `yes`.
   */
  function askSure(title, yes, detail = '') {
    return new Promise((done) => {
      let veil = null;
      const close = (answer) => {
        veil.remove();
        done(answer);
      };
      const no = el('button', { type: 'button', class: 'btn', text: 'Cancel', onclick: () => close(false) });
      const ok = el('button', { type: 'button', class: 'btn danger', text: yes, onclick: () => close(true) });
      veil = el('div', { class: 'veil', onclick: (e) => { if (e.target === veil) close(false); } },
        el('div', { class: 'sure', role: 'alertdialog', 'aria-modal': 'true', 'aria-label': title },
          el('h3', { text: title }), detail ? el('p', { text: detail }) : null, el('div', { class: 'row' }, no, ok)));
      veil.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
          e.stopPropagation();
          close(false);
        }
      });
      side.append(veil);
      no.focus({ preventScroll: true });
    });
  }

  // ---- Sluka social's texts
  /**
   * One of Sluka social's texts (app/docs), read as plain text -- `#` headings, `-` lists, blank lines between
   * paragraphs -- and shown as such: nothing in it is taken as markup.
   */
  async function openDoc(name, title) {
    const got = await call('social/doc', { name });
    const box = el('div', { class: 'doc', dataset: { doc: name } });
    if (!got?.ok) {
      box.append(el('p', { class: 'err', text: got?.error || 'No answer.' }));
    } else {
      let list = null;
      let para = [];
      const flush = () => {
        if (para.length) box.append(el('p', { text: para.join(' ') }));
        para = [];
      };
      for (const raw of got.text.split(/\r?\n/)) {
        const line = raw.trim();
        const head = line.match(/^(#{1,3})\s+(.*)$/);
        if (!line) { flush(); list = null; continue; }
        if (head) { flush(); list = null; box.append(el(`h${head[1].length + 1}`, { text: head[2] })); continue; }
        if (line.startsWith('- ')) {
          flush();
          if (!list) { list = el('ul', {}); box.append(list); }
          list.append(el('li', { text: line.slice(2) }));
          continue;
        }
        if (list && raw.startsWith('  ')) { list.lastChild.append(` ${line}`); continue; }
        list = null;
        para.push(line);
      }
      flush();
    }
    openSocial(title, box, `doc:${name}`);
  }
  function docLinks() {
    return el('div', { class: 'doclinks' },
      el('button', { type: 'button', text: 'Community guidelines', onclick: () => openDoc('community-guidelines', 'Community guidelines') }),
      el('button', { type: 'button', text: 'Privacy policy', onclick: () => openDoc('privacy-policy', 'Privacy policy') }));
  }

  // ---- the level ranking, someone's profile, reporting one
  function tierOf(level) {
    return TIER_COLOURS[['gray', 'green', 'cyan', 'blue', 'purple', 'magenta', 'pink', 'yellow', 'orange', 'red'][Math.floor(((Number(level) || 0) % 100) / 10)]];
  }
  function romanOf(n) {
    let out = '';
    for (const [v, l] of [[1000, 'M'], [900, 'CM'], [500, 'D'], [400, 'CD'], [100, 'C'], [90, 'XC'], [50, 'L'], [40, 'XL'], [10, 'X'], [9, 'IX'],
      [5, 'V'], [4, 'IV'], [1, 'I']]) while (n >= v) { out += l; n -= v; }
    return out;
  }
  /**
   * The level ranking: everyone on it, by EXP in all (All Time) -- or by EXP gained in the last day, 7 days, 30 days,
   * 6 months or year; each with their picture in its frame, level and title.
   */
  const RANK_SPANS = [['1d', '1 Day'], ['7d', '7 Days'], ['30d', '30 Days'], ['6m', '6 Months'], ['1y', '1 Year'], ['all', 'All Time']];
  /** A gold trophy: the level ranking's, beside its "Leaderboard". */
  function trophySvg() {
    const id = `tr${++emblemN}`;
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'trophy');
    svg.setAttribute('viewBox', '0 0 32 32');
    svg.setAttribute('aria-hidden', 'true');
    svg.innerHTML = `<defs><linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1">`
      + '<stop offset="0" stop-color="#fff1a8"/><stop offset=".45" stop-color="#f5c233"/><stop offset="1" stop-color="#b37a00"/></linearGradient></defs>'
      // (the handles, the cup, its stem and foot; a glint on the cup)
      + `<path d="M8 6H4.5v3a5.5 5.5 0 0 0 5.2 5.5M24 6h3.5v3a5.5 5.5 0 0 1-5.2 5.5" fill="none" stroke="url(#${id})" stroke-width="2.2" stroke-linecap="round"/>`
      + `<path d="M8 3.5h16v7.5a8 8 0 0 1-16 0z" fill="url(#${id})" stroke="#8a5d00" stroke-width=".8"/>`
      + `<path d="M14.2 18.6h3.6l.7 5h-5z" fill="url(#${id})" stroke="#8a5d00" stroke-width=".6"/>`
      + `<rect x="9.5" y="23.5" width="13" height="4.5" rx="1.2" fill="url(#${id})" stroke="#8a5d00" stroke-width=".8"/>`
      + '<path d="M11.2 6v4.6a5 5 0 0 0 1.6 3.6" fill="none" stroke="#fffbe0" stroke-width="1.3" stroke-linecap="round" opacity=".8"/>';
    return svg;
  }

  async function openRanking(period = 'all') {
    const answer = await call('social/ranking', { period });
    const rows = answer?.ok ? answer.rows.map((r) => {
      const prestige = Math.floor(r.level / 100);
      const row = el('button', { type: 'button', class: r.you ? 'rank you' : 'rank', dataset: { user: r.id },
        onclick: () => { if (!r.you) openPerson(r.id); } },
        el('span', { class: 'rk', text: `#${r.rank}` }), el('span', { class: 'rpic' }, picture(r.name, r.level, false, r.picture || '', false, r.stone || '', r.frame, r.picture_fit)),
        levelBadge(r.level),
        el('span', { class: 'rn' }, r.name, prestige ? el('span', { class: 'roman', text: romanOf(prestige) }) : null,
          r.you ? el('span', { class: 'tag', style: 'margin-left: 6px', text: 'You' }) : null,
          r.title ? el('span', { class: 'ttl', text: r.title }) : null),
        el('span', { class: 'rx', text: period === 'all' ? `${nf(r.exp)} EXP` : `+${nf(r.gained)} EXP` }));
      row.style.setProperty('--lv', tierOf(r.level));
      return row;
    }) : [el('div', { class: 'err', text: answer?.error || 'No answer.' })];
    const tabs = el('div', { class: 'ptabs rspans', role: 'tablist', 'aria-label': 'EXP gained in' }, ...RANK_SPANS.map(([key, label]) => el('button', {
      type: 'button', role: 'tab', class: 'ptab', dataset: { period: key }, 'aria-selected': String(key === period), text: label,
      onclick: () => openRanking(key) })));
    openSocial('Level ranking', el('div', { style: 'display: contents' },
      el('div', { class: 'lbhead' }, trophySvg(), el('h3', { class: 'lbtitle', text: 'Leaderboard', style: 'margin: 0' })),
      el('div', { class: 'gbhead' }, el('h4', { text: { '1d': 'EXP gained in the last day', '7d': 'EXP gained in the last 7 days', '30d': 'EXP gained in the last 30 days',
        '6m': 'EXP gained in the last 6 months', '1y': 'EXP gained in the last year', all: 'EXP in all' }[period] }),
        tabs),
      answer?.ok && !answer.you_ranked ? el('div', { class: 'note', text: 'You are not on it: “On the level ranking”, in your profile, puts you on it.' }) : null,
      ...rows,
      el('div', { class: 'note', text: 'Preview: made-up people, and you. In Sluka social, everyone who has not left it, with a licence or not.' })),
    'ranking');
  }

  async function openPerson(id) {
    const p = await call('social/person', { id });
    if (!p?.ok) {
      openSocial('Profile', el('div', { class: 'err', text: p?.error || 'No answer.' }), `person:${id}`);
      return;
    }
    const box = el('div', { class: 'prof', style: 'animation: none' });
    box.style.setProperty('--lv', tierOf(p.level));
    const prestige = Math.floor(p.level / 100);
    box.append(bannerHead({ name: p.name, level: p.level, roman: prestige ? romanOf(prestige) : '', title: p.title, picture: p.picture || '',
      hidden: p.hidden_picture, stone: p.stone, banner: p.hidden_picture ? '' : (p.banner || ''), fit: p.banner_fit, frame: p.frame }));
    if (p.hidden_picture) box.append(el('div', { class: 'note', text: 'Its picture is hidden for a month: five people reported it.' }));
    const shown = p.numbers || {};
    paintColours(box, p.colours);
    const icons = p.colours?.icons || '';
    const labels = [['read', 'Words read', (v) => nf(v)], ['listen', 'Listened', (v) => `${nf(v)} h`], ['anki', 'Anki reviews', (v) => nf(v)],
      ['known', 'Words known', (v) => nf(v)], ['learn', 'Spent learning', (v) => `${nf(v)} h`]];
    const nums = labels.filter(([k]) => k in shown).map(([k, label, fmt]) => numBox(k, fmt(shown[k]), label, icons));
    if (shown.ratio) nums.push(ratioBox(shown.ratio, icons));
    // General: their numbers, EXP per day, achievements, languages -- what they show.  Milestones: their own tab.
    const general = [];
    if (p.private) general.push(el('div', { class: 'note', text: `${p.name} keeps their numbers private: only their level is shown.` }));
    if (nums.length) general.push(el('h4', { text: `${p.name}’s numbers` }), el('div', { class: 'nums' }, ...nums));
    if (p.daily_exp) general.push(expChart(p.daily_exp, `${p.name}’s`));
    if (p.achievements) general.push(el('h4', { text: 'Achievements' }), emblemStrip(p.achievements, p.name, 134));
    if (p.langs) general.push(el('h4', { text: 'Languages' }), el('div', { class: 'chips' }, ...p.langs.map((l) => el('span', { text: l }))));
    box.append(...profileTabs(`person:${p.id}`, general, milestonesPanel({ name: p.name, milestones: p.milestones, secrets: p.secrets, hidden: !p.milestones,
      own: false })));
    if (p.groups?.length) {
      box.append(el('h4', { text: 'Public groups' }), ...p.groups.map((g) => el('button', { type: 'button', class: 'grp', dataset: { id: g.id },
        onclick: () => openGroup(g.id) }, el('span', { class: 'gn', text: g.name }))));
    }
    const since = new Date(p.since * 1000).toLocaleDateString(undefined, { year: 'numeric', month: 'long', day: 'numeric' });
    box.append(el('div', { class: 'row2' }, el('span', { text: `Member since ${since}` })));
    box.append(reportBlock(p));
    openSocial(p.name, box, `person:${p.id}`);
  }

  /** Report: why, in a few words, to Sluka social's moderators; five people's reports hide the picture for a month. */
  function reportBlock(p) {
    const wrap = el('div', { class: 'report', style: 'display: flex; flex-direction: column; gap: 8px; margin-top: 6px' });
    if (p.reported) {
      wrap.append(el('div', { class: 'note', text: 'You reported this profile: a moderator reads it.' }));
      return wrap;
    }
    const open = el('button', { type: 'button', class: 'btn quiet', style: 'align-self: flex-start; color: rgb(var(--bad))', text: 'Report…' });
    const reason = el('textarea', { maxlength: '500', 'aria-label': 'Why you report it',
      placeholder: `Why are you reporting ${p.name}? Its picture, its name, a group…` });
    const err = errLine();
    const send = el('button', { type: 'button', class: 'btn primary', text: 'Send the report' });
    const form = el('div', { hidden: true, style: 'display: flex; flex-direction: column; gap: 8px' },
      el('div', { class: 'small', text: 'A moderator of Sluka social reads it, with the profile as it is now. Five people’s reports hide '
        + 'its picture for a month.' }), docLinks(), reason, err,
      el('div', { class: 'row' }, send, el('button', { type: 'button', class: 'btn', text: 'Cancel',
        onclick: () => { form.hidden = true; open.hidden = false; } })));
    open.addEventListener('click', () => { open.hidden = true; form.hidden = false; reason.focus({ preventScroll: true }); });
    send.addEventListener('click', async () => {
      const got = await call('social/report', { id: p.id, reason: reason.value });
      if (!got?.ok) return sayErr(err, `${got?.error?.[0]?.toUpperCase() || ''}${got?.error?.slice(1) || 'No answer'}.`);
      wrap.replaceChildren(el('div', { class: 'note', text: got.hidden_picture
        ? 'Reported. Its picture is hidden for a month now: five people reported it. A moderator reads it.'
        : 'Reported: a moderator reads it.' }));
    });
    wrap.append(open, form);
    return wrap;
  }

  // ---- your profile
  const nf = (n) => Number(n || 0).toLocaleString('en-US');
  function eyeButton(stat, pub) {
    const b = el('button', { type: 'button', class: 'eye', 'aria-pressed': String(!!pub), html: pub ? EYE : EYE_OFF,
      title: pub ? 'Shown to others: click to hide it' : 'Hidden from others: click to show it',
      'aria-label': pub ? 'Shown to others' : 'Hidden from others' });
    b.addEventListener('click', async (e) => {
      e.stopPropagation();
      const answer = await call('social/public', { stat, public: b.getAttribute('aria-pressed') !== 'true' });
      if (answer?.ok) {
        const now = !!answer.public[stat];
        b.setAttribute('aria-pressed', String(now));
        b.innerHTML = now ? EYE : EYE_OFF;
        b.title = now ? 'Shown to others: click to hide it' : 'Hidden from others: click to show it';
        b.setAttribute('aria-label', now ? 'Shown to others' : 'Hidden from others');
      }
    });
    return b;
  }
  async function showProfile() {
    socialShown = true;
    room.classList.add('profile');
    if (!room.querySelector('.prof')) room.replaceChildren(el('div', { class: 'prof' }, el('div', { class: 'note', text: 'Reading your numbers…' })));
    await loadProfile();
    clearInterval(profileTimer);
    profileTimer = setInterval(() => {
      if (socialShown && sideOpen() && view === 'home') loadProfile();
    }, 60000);
  }
  async function loadProfile() {
    const p = await call('social/profile', {});
    if (!socialOn || !socialShown) return;
    // Not accepted yet, and its card already up: left as it is (what you ticked kept).
    if (p?.accepted === false && room.querySelector('.consent')) return;
    // Suspended or banned: Sluka social locked, in red (its card, once up, left as it is: an appeal being written kept).
    const away = p?.accepted !== false && p?.standing?.state && p.standing.state !== 'ok';
    if (away && room.querySelector('.away')) return;
    const drawn = p?.accepted === false ? consentCard(p) : away ? awayCard(p) : drawProfile(p || {});
    if (home.classList.contains('social-open')) {
      const top = home.scrollTop;
      room.replaceChildren(drawn);
      home.scrollTop = top;
    } else {
      // The first time: the buttons slide down below it.
      slideButtons(() => {
        room.replaceChildren(drawn);
        home.classList.add('social-open');
        home.scrollTop = 0;
      });
    }
  }
  function profileHead(p, big = false) {
    const lv = p.level || {};
    const name = p.name || 'You';
    return [picture(name, lv.level, false, p.picture, big, p.stone, p.frame, p.picture_fit),
      el('div', {},
        el('div', { class: 'nm2' }, el('span', { text: name }),
          lv.roman ? el('span', { class: 'prestige', text: lv.roman, title: `Prestige ${lv.roman}` }) : null),
        p.title_text ? el('div', { class: 'ttl', text: p.title_text }) : null,
        el('div', { class: 'lv' }, 'Level ', el('b', { text: String(lv.level ?? 0) })))];
  }
  function expBar(p) {
    const lv = p.level || {};
    const pct = lv.need ? Math.max(0, Math.min(100, (lv.into / lv.need) * 100)) : 0;
    return el('div', {},
      el('div', { class: 'bar', role: 'progressbar', 'aria-valuemin': '0', 'aria-valuemax': String(lv.need || 0), 'aria-valuenow': String(lv.into || 0),
        'aria-label': 'Towards the next level' }, el('i', { style: `width: ${pct.toFixed(1)}%` })),
      el('div', { class: 'barnote' }, el('span', { text: `${nf(lv.into)} / ${nf(lv.need)} EXP` }),
        el('span', { text: `${nf(p.exp)} EXP in all` })));
  }
  /**
   * Before Sluka social: its rules.  To use it, you keep to the community guidelines and accept the privacy policy --
   * each a click away, read in the panel -- and say you are 16 or older; until then, nothing of it opens.  Asked again
   * when either text changes.
   */
  function consentCard(p) {
    const box = el('div', { class: 'consent' });
    // "I have read them": only once both have been opened.
    const read = el('input', { type: 'checkbox', 'aria-describedby': 'consent-what', disabled: '' });
    const opened = new Set();
    const readNote = el('small', { text: 'Open both texts above to tick this.' });
    const age = el('input', { type: 'checkbox' });
    const err = errLine();
    const go = el('button', { type: 'button', class: 'btn primary', text: 'Accept and continue', disabled: '' });
    const tick = () => { go.disabled = !(read.checked && age.checked); };
    read.addEventListener('change', tick);
    age.addEventListener('change', tick);
    go.addEventListener('click', async () => {
      go.disabled = true;
      const got = await call('social/accept', { accept: read.checked, age16: age.checked });
      if (!got?.ok) {
        tick();
        return sayErr(err, `${got?.error?.[0]?.toUpperCase() || ''}${got?.error?.slice(1) || 'No answer'}.`);
      }
      room.replaceChildren();
      loadProfile();
    });
    const doc = (name, title, what) => el('button', { type: 'button', class: 'cdoc', dataset: { doc: name }, onclick: (e) => {
      opened.add(name);
      e.currentTarget.classList.add('opened');
      if (opened.size === 2) {
        read.disabled = false;
        readNote.remove();
      }
      openDoc(name, title);
    } },
      el('span', { class: 'ci', html: DOC_ICON }), el('span', { class: 'ct' }, el('b', { text: title }), el('small', { text: what })),
      el('span', { class: 'more', text: '›', 'aria-hidden': 'true' }));
    box.append(
      el('span', { class: 'cmark', html: SHIELD }),
      el('h3', { text: p.terms_changed ? 'Sluka social’s rules have changed' : 'Before you start' }),
      el('p', { id: 'consent-what', text: p.terms_changed
        ? 'Its privacy policy or community guidelines have changed since you accepted them. To go on using Sluka social, read them '
          + 'and accept them again.'
        : 'Sluka social — your profile, levels and achievements, your secret rival, the level ranking and groups — is for people who '
          + 'keep to its rules. To use it, you must abide by the community guidelines and accept the privacy policy, which says what '
          + 'Sluka social receives about you and who sees it.' }),
      doc('community-guidelines', 'Community guidelines', 'How to treat others, and what may be public'),
      doc('privacy-policy', 'Privacy policy', 'What Sluka social receives, who sees it, your rights'),
      el('label', { class: 'opt' }, read, el('span', {}, 'I have read the privacy policy and the community guidelines, and I accept them', readNote)),
      el('label', { class: 'opt' }, age, el('span', { text: 'I am 16 or older' })),
      err,
      el('div', { class: 'row' }, go, el('button', { type: 'button', class: 'btn quiet', text: 'Not now', title: 'Turn Sluka game & social off',
        onclick: () => toggleSocial() })));
    return box;
  }

  const when = (at) => new Date(at * 1000).toLocaleString(undefined, { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit',
    minute: '2-digit' });
  /**
   * Suspended or banned: Sluka social locked for this account -- its lock in red -- with until when, and why; Sluka
   * itself goes on.  An appeal to the moderators from here, and their answer here.
   */
  function awayCard(p) {
    const st = p.standing || {};
    const banned = st.state === 'banned';
    const box = el('div', { class: 'away', dataset: { state: st.state } },
      el('span', { class: 'icon-lock', html: LOCK }),
      el('h3', { text: banned ? 'Sluka social is banned for this account' : 'Sluka social is suspended for this account' }),
      el('p', { class: 'until', text: banned ? 'For good, unless an appeal lets you back.' : `Until ${when(st.until)}.` }),
      el('div', { class: 'why' }, el('b', { text: 'Why: ' }), st.reason || ''),
      el('p', { class: 'small', text: 'Sluka itself, your learning and your data on this computer keep working: only Sluka social is locked.' }));
    const appeal = st.appeal;
    if (appeal?.status === 'open') {
      box.append(el('div', { class: 'note', text: 'Your appeal is with the moderators: their answer comes here.' }));
    } else {
      if (appeal?.status === 'kept') {
        box.append(el('div', { class: 'note' }, el('b', { text: 'Your appeal was answered: the decision stands. ' }), `“${appeal.answer}”`));
      }
      const text = el('textarea', { maxlength: '1000', 'aria-label': 'Your appeal',
        placeholder: banned ? 'Why should the ban be lifted? What happened, in your words…' : 'Why should the suspension be lifted? What happened, in your words…' });
      const err = errLine();
      const send = el('button', { type: 'button', class: 'btn primary', text: appeal ? 'Appeal again' : 'Send an appeal' });
      send.addEventListener('click', async () => {
        const got = await call('social/appeal', { text: text.value });
        if (!got?.ok) return sayErr(err, `${got?.error?.[0]?.toUpperCase() || ''}${got?.error?.slice(1) || 'No answer'}.`);
        room.replaceChildren();
        loadProfile();
      });
      box.append(el('h4', { text: 'Appeal' }), el('div', { class: 'small', text: 'A moderator reads it, and answers here.' }), text, err,
        el('div', { class: 'row' }, send));
    }
    box.append(docLinks(),
      el('div', { class: 'note' }, 'Preview: ', el('button', { type: 'button', class: 'btn quiet', text: 'Let me back', title: 'As a moderator would',
        onclick: async () => {
          await call('social/preview-standing', { kind: 'lift' });
          room.replaceChildren();
          loadProfile();
        } })));
    return box;
  }

  /**
   * Moderation, for Sluka social's moderators: the reports to settle (dismissed; the picture taken down; suspended for
   * so many days; banned -- each with why, which they are told), the appeals to answer, who is suspended or banned (to
   * let back), and the log of what was done.  In the preview, also: try it on yourself.
   */
  async function openModeration() {
    const q = await call('social/mod-queue', {});
    const page = el('div', { class: 'prof modr', style: 'animation: none' });
    if (!q?.ok) {
      page.append(el('div', { class: 'err', text: q?.error || 'No answer.' }));
      openSocial('Moderation', page, 'moderation');
      return;
    }
    const again = () => {
      const keep = socView?.scrollTop || 0;
      openModeration().then(() => { if (socView) socView.scrollTop = keep; });
    };
    const said = (got, err) => {
      if (got?.ok) return again();
      sayErr(err, `${got?.error?.[0]?.toUpperCase() || ''}${got?.error?.slice(1) || 'No answer'}.`);
    };
    // Reports.
    page.append(el('h3', { class: 'part', text: `Reports (${q.reports.length})` }));
    if (!q.reports.length) page.append(el('div', { class: 'note', text: 'No reports waiting.' }));
    for (const r of q.reports) {
      const why = el('textarea', { maxlength: '500', 'aria-label': 'Why (they are told)', placeholder: 'Why -- they are told (not for Dismiss)' });
      const days = el('input', { type: 'number', min: '1', max: '3650', value: '7', 'aria-label': 'Days', class: 'days' });
      const err = errLine();
      const act = async (action, sure) => {
        if (sure && !(await askSure(sure, action === 'ban' ? 'Ban' : action === 'suspend' ? 'Suspend' : 'Take it down',
          why.value.trim() ? `They are told why: “${why.value.trim()}”` : ''))) return;
        said(await call('social/mod-act', { target: r.target, action, reason: why.value, days: Number(days.value), report: r.id }), err);
      };
      page.append(el('div', { class: 'mcard', dataset: { report: r.id, target: r.target } },
        el('div', { class: 'mhead' }, el('button', { type: 'button', class: 'btn quiet mname', text: r.target_name, onclick: () => openPerson(r.target) }),
          el('span', { class: 'tag', text: r.what === 'picture' ? 'Picture' : 'Profile' }),
          el('span', { class: 'small', text: `Reported by ${r.by_name} · ${when(r.at)}` })),
        el('blockquote', { text: r.reason }), why,
        el('div', { class: 'row mact' },
          el('button', { type: 'button', class: 'btn', text: 'Dismiss', onclick: () => act('dismiss') }),
          el('button', { type: 'button', class: 'btn', text: 'Take the picture down', onclick: () => act('hide-picture', `Take ${r.target_name}’s picture down for a month?`) }),
          el('span', { class: 'susp' }, el('button', { type: 'button', class: 'btn danger', text: 'Suspend', onclick: () => act('suspend',
            `Suspend ${r.target_name} for ${Number(days.value) || 0} days?`) }), 'for', days, 'days'),
          el('button', { type: 'button', class: 'btn danger', text: 'Ban', onclick: () => act('ban', `Ban ${r.target_name} from Sluka social?`) })),
        err));
    }
    // What waits for a yes: pictures, banners, groups' names, their own tags.
    const items = q.items || [];
    const KIND = { picture: 'Profile picture', banner: 'Profile banner', 'group-picture': 'Group picture', 'group-banner': 'Group banner',
      'group-name': 'Group name', tag: 'Tag of its own' };
    page.append(el('h3', { class: 'part', text: `Waiting for a yes (${items.length})` }));
    if (!items.length) page.append(el('div', { class: 'note', text: 'Nothing waiting.' }));
    for (const i of items) {
      const why = el('textarea', { maxlength: '500', 'aria-label': 'Why not (they are told)', placeholder: 'Why not -- they are told (not for Let through)' });
      const err = errLine();
      const shown = i.data && /^data:image\/(png|jpeg|webp);base64,/.test(i.data)
        ? el('img', { class: i.kind.endsWith('banner') ? 'qimg wide' : 'qimg', src: i.data, alt: KIND[i.kind] })
        : el('blockquote', { class: 'qtext', text: i.text });
      page.append(el('div', { class: 'mcard', dataset: { item: i.id, kind: i.kind } },
        el('div', { class: 'mhead' }, el('span', { class: 'tag', text: KIND[i.kind] || i.kind }), el('b', { text: i.name }),
          i.group ? el('span', { class: 'small', text: `· ${i.group}` }) : null, el('span', { class: 'small', text: `· ${when(i.at)}` })),
        shown, why,
        el('div', { class: 'row' },
          el('button', { type: 'button', class: 'btn primary', text: 'Let through',
            onclick: async () => said(await call('social/mod-review', { id: i.id, ok: true }), err) }),
          el('button', { type: 'button', class: 'btn danger', text: 'Refuse', onclick: async () => {
            if (!(await askSure(`Refuse this ${(KIND[i.kind] || '').toLowerCase()}?`, 'Refuse', why.value.trim() ? `They are told why: “${why.value.trim()}”` : ''))) return;
            said(await call('social/mod-review', { id: i.id, ok: false, reason: why.value }), err);
          } })),
        err));
    }
    // Appeals.
    page.append(el('h3', { class: 'part', text: `Appeals (${q.appeals.length})` }));
    if (!q.appeals.length) page.append(el('div', { class: 'note', text: 'No appeals waiting.' }));
    for (const a of q.appeals) {
      const answer = el('textarea', { maxlength: '500', 'aria-label': 'Your answer (they read it)', placeholder: 'Your answer -- they read it' });
      const err = errLine();
      const st = a.standing;
      page.append(el('div', { class: 'mcard', dataset: { appeal: a.id } },
        el('div', { class: 'mhead' }, el('b', { text: a.name }),
          el('span', { class: 'small', text: st ? (st.kind === 'ban' ? 'Banned' : `Suspended until ${when(st.until)}`) + ` · ${st.reason}` : '' })),
        el('blockquote', { text: a.text }), answer,
        el('div', { class: 'row' },
          el('button', { type: 'button', class: 'btn primary', text: 'Let them back',
            onclick: async () => said(await call('social/mod-appeal', { id: a.id, lift: true, answer: answer.value }), err) }),
          el('button', { type: 'button', class: 'btn', text: 'Keep it',
            onclick: async () => said(await call('social/mod-appeal', { id: a.id, lift: false, answer: answer.value }), err) })),
        err));
    }
    // Suspended and banned.
    page.append(el('h3', { class: 'part', text: `Suspended and banned (${q.bans.length})` }));
    if (!q.bans.length) page.append(el('div', { class: 'note', text: 'Nobody.' }));
    for (const b of q.bans) {
      const err = errLine();
      page.append(el('div', { class: 'mcard mrow', dataset: { ban: b.id } },
        el('b', { text: b.name }), el('span', { class: 'small', text: `${b.kind === 'ban' ? 'Banned' : `Suspended until ${when(b.until)}`} · ${b.reason}` }),
        b.id === 'me' ? el('span', { class: 'small', text: '(you: the preview)' }) : el('button', { type: 'button', class: 'btn', text: 'Let back', onclick: async () => {
          if (!(await askSure(`Let ${b.name} back into Sluka social?`, 'Let back'))) return;
          said(await call('social/mod-act', { target: b.id, action: 'lift' }), err);
        } }), err));
    }
    // A lead's: keys for new moderators (who may not make keys themselves).
    if (q.lead) {
      const out = el('div', {});
      page.append(el('h3', { class: 'part', text: 'Moderator keys' }),
        el('div', { class: 'small', text: 'As a lead moderator you may make a key for a new moderator: it works once, and the moderator it makes '
          + 'cannot make keys. Give it privately.' }),
        el('div', { class: 'row' }, el('button', { type: 'button', class: 'btn', text: 'Make a moderator key', onclick: async () => {
          const got = await call('social/mod-make-key', {});
          if (!got?.ok) return out.replaceChildren(el('div', { class: 'err', text: got?.error || 'No answer.' }));
          const copy = el('button', { type: 'button', class: 'btn', text: 'Copy', onclick: async () => {
            try { await navigator.clipboard.writeText(got.key); copy.textContent = 'Copied'; } catch { copy.textContent = 'Select it and copy'; }
          } });
          out.replaceChildren(el('div', { class: 'codebox' }, el('b', { text: got.key }), copy),
            el('div', { class: 'small', text: 'Shown this once: it is kept only as a fingerprint.' }));
        } })), out);
    }
    // The preview: try it on yourself.
    page.append(el('h3', { class: 'part', text: 'Preview: try it on yourself' }),
      el('div', { class: 'small', text: 'To see what a suspended or banned account sees -- by no moderator, and lifted from there.' }),
      el('div', { class: 'row' },
        el('button', { type: 'button', class: 'btn', text: 'Suspend me for 3 days', onclick: async () => {
          await call('social/preview-standing', { kind: 'suspend', days: 3 });
          showView('home');
        } }),
        el('button', { type: 'button', class: 'btn', text: 'Ban me', onclick: async () => {
          await call('social/preview-standing', { kind: 'ban' });
          showView('home');
        } })));
    // The log.
    page.append(el('h3', { class: 'part', text: 'Log' }), el('div', { class: 'small', text: 'What was done, by whom, to whom, and why: kept a year.' }));
    page.append(el('div', { class: 'mlog' }, ...(q.log.length ? q.log.map((e) => el('div', { class: 'mle' },
      el('span', { class: 'small', text: when(e.at) }),
      el('span', { text: `${e.by_name}: ${e.action}${e.days ? ` (${e.days} days)` : ''} · ${e.target_name}` }),
      e.reason ? el('span', { class: 'small', text: e.reason }) : null)) : [el('div', { class: 'note', text: 'Nothing yet.' })])));
    openSocial('Moderation', page, 'moderation');
  }

  /** Your profile in the panel: who you are, your level, your groups -- the rest (numbers, achievements) a click away. */
  function drawProfile(p) {
    const box = el('div', { class: 'prof' });
    if (!p.ok) {
      box.append(el('div', { class: 'note err', text: `Your numbers could not be read: ${p.error || 'no answer'}.` }),
        el('button', { type: 'button', class: 'btn', text: 'Try again', onclick: () => loadProfile() }));
      return box;
    }
    box.style.setProperty('--lv', TIER_COLOURS[p.level?.tier] || TIER_COLOURS.gray);
    paintColours(box, p.colours);
    box.append(
      el('div', { class: 'who clickable', role: 'button', tabindex: '0', title: 'Your profile', 'aria-label': 'Open your profile',
        onclick: () => openMyProfile(p), onkeydown: (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openMyProfile(p); } } },
      ...profileHead(p), el('span', { class: 'more', text: '›', 'aria-hidden': 'true' })),
      expBar(p),
      rivalCard(p.rival));
    // (0.20.8) One big button: the groups and the ranking open in a menu of their own, the panel wide until you leave it.
    box.append(el('button', { type: 'button', class: 'hubbtn', onclick: () => openGroupsHub(p) },
      el('span', { class: 'hubic', html: hubIcon('groups') }),
      el('span', { class: 'hubtx' }, el('span', { class: 'hubt', text: 'Groups & ranking' }),
        el('span', { class: 'hubs', text: 'Your groups, making or finding one, and the level ranking' })),
      el('span', { class: 'more', text: '›', 'aria-hidden': 'true' })),
    el('div', { class: 'note', text: 'Preview: nothing leaves this PC yet -- your rival, the groups and the people are made up until Sluka '
      + 'social is online.' }),
    docLinks());
    return box;
  }

  /** A stone, on its own, `size` px: cut, in its gem's colours (none: an empty setting). */
  function stoneSvg(stone, size = 30) {
    const id = `st${++emblemN}`;
    const gem = GEM_COLOURS[stone] || '#8a8f98';
    const oct = (r) => Array.from({ length: 8 }, (_, i) => {
      const a = (Math.PI / 4) * i + Math.PI / 8;
      return `${(12 + r * Math.cos(a)).toFixed(2)},${(12 + r * Math.sin(a) * 0.86).toFixed(2)}`;
    }).join(' ');
    const stops = stone === 'opal'
      ? '<stop offset="0" stop-color="#fbe3f6"/><stop offset=".4" stop-color="#c4ecf8"/><stop offset=".75" stop-color="#f9efbd"/><stop offset="1" stop-color="#b9a0e0"/>'
      : `<stop offset="0" stop-color="${shade(gem, 0.6)}"/><stop offset=".5" stop-color="${gem}"/><stop offset="1" stop-color="${shade(gem, -0.4)}"/>`;
    return `<svg viewBox="0 0 24 24" width="${size}" height="${size}" aria-hidden="true"><defs><linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1">${stops}`
      + `</linearGradient></defs><polygon points="${oct(10)}" fill="url(#${id})" stroke="${shade(gem, -0.5)}" stroke-width=".8"/>`
      + `<polygon points="${oct(5.6)}" fill="${shade(gem, 0.35)}" opacity=".85"/><circle cx="9.4" cy="9" r="1.5" fill="#fff" opacity=".9"/></svg>`;
  }
  /** Your stone: any gem you have unlocked in any of your achievements, set under your picture. */
  function stonePicker(p, redraw) {
    const box = el('div', { class: 'stones', role: 'group', 'aria-label': 'Your stone' });
    const unlocked = new Set(p.stones || []);
    const choose = async (gem) => {
      const got = await call('social/stone', { gem });
      if (got?.ok) {
        p.stone = got.stone;
        redraw();
      }
    };
    box.append(el('button', { type: 'button', class: 'stone', 'aria-pressed': String(!p.stone), dataset: { gem: '' },
      onclick: () => choose('') }, el('span', { html: stoneSvg('', 30), style: 'opacity: .35' }), el('span', { text: 'None' })));
    for (const gem of GEM_ORDER) {
      box.append(el('button', { type: 'button', class: 'stone', 'aria-pressed': String(p.stone === gem), dataset: { gem },
        disabled: unlocked.has(gem) ? null : '', title: unlocked.has(gem) ? `Set ${GEM_NAMES[gem].toLowerCase()} under your picture`
          : `Reach ${GEM_NAMES[gem].toLowerCase()} in an achievement to unlock it`, onclick: () => choose(gem) },
      el('span', { html: stoneSvg(gem, 30) }), el('span', { text: GEM_NAMES[gem] })));
    }
    return box;
  }

  /** The secret rival's picture: someone unseen inside a red target -- a green one, and a tick, once caught. */
  function rivalMark(won) {
    const c = won ? 'rgb(31,154,87)' : 'rgb(214,56,56)';
    return `<svg viewBox="0 0 64 64" width="58" height="58" aria-hidden="true">`
      + `<circle cx="32" cy="32" r="29" fill="none" stroke="${c}" stroke-width="2.5"/>`
      + `<circle cx="32" cy="32" r="21" fill="none" stroke="${c}" stroke-width="2" opacity=".85"/>`
      + `<path d="M32 0v8M32 56v8M0 32h8M56 32h8" stroke="${c}" stroke-width="2.5" stroke-linecap="round"/>`
      + `<circle cx="32" cy="32" r="17" fill="#2b2b2e"/>`
      + `<circle cx="32" cy="27" r="6.2" fill="#55555b"/><path d="M20.5 44a11.5 9 0 0 1 23 0z" fill="#55555b"/>`
      + `<text x="32" y="31" text-anchor="middle" font-family="Georgia, serif" font-size="11" font-weight="700" fill="#e9e9ee">?</text>`
      + (won ? `<circle cx="51" cy="51" r="10" fill="rgb(31,154,87)" stroke="#fff" stroke-width="2"/>`
        + `<path d="M46 51.5l3.4 3.4 6.4-7" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>` : '')
      + '</svg>';
  }
  /** One of the rival's hints, in per cent only: who did more, and by how much. */
  function rivalLine(lead, verb, icon) {
    const said = {
      none: [`Neither of you has ${verb} today.`, ''],
      even: [`You and your secret rival ${verb} as much today.`, ''],
      rival: lead.pct != null ? ['Your secret rival ', 'down', `${lead.pct}% more`, ` than you today.`]
        : [`Your secret rival has ${verb} today; you have not yet.`, ''],
      you: lead.pct != null ? ['You ', 'up', `${lead.pct}% more`, ' than your secret rival today.']
        : [`You have ${verb} today; your secret rival has not yet.`, ''],
    }[lead.who] || ['', ''];
    const line = el('div', { class: 'rv-l', dataset: { what: verb } }, el('span', { html: icon }));
    if (said.length === 4) line.append(el('span', {}, said[0] + `${verb} `, el('b', { class: said[1], text: said[2] }), said[3]));
    else line.append(el('span', { text: said[0] }));
    return line;
  }
  function rivalCard(r) {
    if (!r) return null;
    const won = !!r.conquered;
    const lead = r.week_lead || {};
    const week = won ? 'You caught up with your secret rival this week.'
      : lead.who === 'rival' ? (lead.pct != null ? `This week your secret rival is ${lead.pct}% ahead of you.` : 'This week your secret rival has started; you have not yet.')
        : lead.who === 'you' ? (lead.pct != null ? `This week you are ${lead.pct}% ahead of your secret rival.` : 'This week you have started; your secret rival has not yet.')
          : lead.who === 'even' ? 'Neck and neck this week.' : 'Neither of you has started this week.';
    const card = el('div', { class: won ? 'rival won' : 'rival', dataset: { rival: String(r.rival) } },
      el('div', { html: rivalMark(won), title: won ? 'Conquered' : 'Your secret rival: who, you will never know' }),
      el('div', {},
        el('div', { class: 'rv-t' }, 'Secret rival', won ? el('span', { class: 'tag won', text: 'Conquered' }) : null),
        el('div', { class: 'rv-l rv-w', text: week }),
        el('div', { class: 'rv-bar', role: 'progressbar', 'aria-label': 'Your week against your rival’s', 'aria-valuenow': String(r.caught || 0),
          'aria-valuemin': '0', 'aria-valuemax': '100', title: `${r.caught || 0}% of your rival’s week` },
        el('i', { style: `width: ${Math.min(100, r.caught || 0)}%` })),
        rivalLine(r.read || {}, 'read', `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ACH_ICONS.read}</svg>`),
        rivalLine(r.listen || {}, 'listened', `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ACH_ICONS.listen}</svg>`),
        r.boost?.active ? el('div', { class: 'boost', title: 'For catching up with your secret rival: once a week' },
          `+20% EXP until ${new Date(r.boost.until * 1000).toLocaleTimeString(undefined, { weekday: 'short', hour: '2-digit', minute: '2-digit' })}`,
          r.boost.now ? ` · +${nf(r.boost.now)} so far` : '') : null));
    return card;
  }

  /**
   * A profile's head, as wide as its page: its banner across the top -- theirs, sitting in its frame as they chose, or
   * one in their level's colour -- and over its foot their picture in its frame, their name, prestige, title and level.
   */
  function bannerHead({ name, level, roman, title, picture: url, hidden = false, stone, banner, fit, frame = null, pictureFit = null }) {
    const ban = el('div', { class: 'bimg' });
    if (banner && /^data:image\/(png|jpeg|webp);base64,/.test(banner)) {
      ban.classList.add('has-banner');
      ban.append(bannerImg(banner, fit));
    }
    return el('div', { class: 'phead' }, ban,
      el('div', { class: 'who bwho' },
        el('div', { class: 'bslot' }, picture(name, level, hidden, url, true, stone, frame, pictureFit)),
        el('div', { class: 'btext' },
          el('div', { class: 'nm2' }, el('span', { text: name }),
            roman ? el('span', { class: 'prestige', text: roman, title: `Prestige ${roman}` }) : null),
          title ? el('div', { class: 'ttl', text: title }) : null,
          el('div', { class: 'lv' }, 'Level ', el('b', { text: String(level ?? 0) })))));
  }
  /** A banner's picture, as it sits in its frame: the point kept in view (`fit.x`, `fit.y`, per cent), zoomed `fit.zoom`. */
  function bannerImg(url, fit) {
    const img = el('img', { src: url, alt: '', draggable: 'false' });
    placeBanner(img, fit);
    return img;
  }
  function placeBanner(img, fit) {
    const f = { x: 50, y: 50, zoom: 1, ...(fit || {}) };
    img.style.objectPosition = `${f.x}% ${f.y}%`;
    img.style.transformOrigin = `${f.x}% ${f.y}%`;
    img.style.transform = `scale(${f.zoom})`;
  }
  /**
   * Under a picture's or banner's buttons: once every 24 hours (and when again, while waiting); its check -- waiting
   * for a moderator's yes, let through, or refused and taken down, with why.
   */
  function reviewNotes(review, next, what) {
    const out = [el('div', { class: 'small onceaday', text: `A new ${what} once every 24 hours (moving, zooming or removing it, any time).` })];
    if (next) {
      const left = Math.max(1, Math.ceil((next * 1000 - Date.now()) / 3600000));
      out.push(el('div', { class: 'small again', text: `You can add a new ${what} again in ${left === 1 ? 'an hour' : `${left} hours`}.` }));
    }
    if (review?.status === 'open') out.push(el('div', { class: 'review wait', text: 'Waiting for a moderator’s yes: you alone see it for now.' }));
    else if (review?.status === 'approved') out.push(el('div', { class: 'review yes', text: 'A moderator let it through: others see it.' }));
    else if (review?.status === 'refused') {
      out.push(el('div', { class: 'review no' }, el('b', { text: 'Not let through, and taken down: ' }), review.reason || ''));
    }
    return out;
  }
  /** Moderators' checks take their time: they do it for free. */
  function modWait(what) {
    return el('div', { class: 'small modwait', text: `${what} are checked by Sluka social’s moderators before others see them. They do it for free, `
      + 'so a check may take a long while.' });
  }
  /** Shown on your profile, hidden from others: only you see it (and Customize is where that changes). */
  function onlyYou(hidden) {
    return hidden ? el('span', { class: 'only', html: EYE_OFF, title: 'Hidden from others: only you see it', 'aria-label': 'Hidden from others' }) : null;
  }

  /**
   * Your whole profile, as others' are drawn: its banner and picture, your EXP, then your numbers, listening against
   * reading, your EXP per day, your achievements and languages -- each marked where others do not see it.  How it
   * looks, and what others see of it: Customize, under your EXP.  `asOthers`: only what others see.
   */
  function myProfileNode(p, asOthers = false) {
    const box = el('div', { class: 'prof', style: 'animation: none' });
    box.style.setProperty('--lv', TIER_COLOURS[p.level?.tier] || TIER_COLOURS.gray);
    const lv = p.level || {};
    const name = p.name || 'You';
    const pub = p.public || {};
    const sees = (stat) => !asOthers || pub[stat];
    paintColours(box, p.colours);
    const icons = p.colours?.icons || '';
    box.append(bannerHead({ name, level: lv.level, roman: lv.roman, title: p.title_text, picture: p.picture, stone: p.stone,
      banner: p.banner, fit: p.banner_fit, frame: p.frame, pictureFit: p.picture_fit }));
    if (asOthers) {
      box.append(el('div', { class: 'note', text: 'Your profile as others see it.' }));
    } else {
      box.append(expBar(p), el('button', { type: 'button', class: 'custbtn', onclick: () => openCustomize(p) },
        el('span', { html: SLIDERS }), el('span', { text: 'Customize profile' })));
    }
    const t = p.totals || {};
    const mark = (stat) => (asOthers ? null : onlyYou(!pub[stat]));
    const num = (stat, value, label) => (sees(stat) ? numBox(stat, value, label, icons, '', mark(stat)) : null);
    const nums = [num('read', nf(t.read), 'Words read'), num('listen', `${nf(t.listen_h)} h`, 'Listened'),
      num('anki', nf(t.anki), 'Anki reviews'), num('known', nf(t.known), 'Words known'),
      num('learn', `${nf(t.learn_h)} h`, 'Spent learning'), sees('ratio') ? ratioBox(p.ratio, icons, mark('ratio')) : null].filter(Boolean);
    const nothing = asOthers && !nums.length && !pub.achievements && !pub.milestones && !pub.languages;
    // General: your numbers, your EXP per day, your achievements, your languages.  Milestones: their own tab.
    const general = [];
    if (nothing) general.push(el('div', { class: 'note', text: 'Only your level is shown: everything else is hidden from others.' }));
    if (nums.length) general.push(el('h4', { text: `${name}’s numbers` }), el('div', { class: 'nums' }, ...nums));
    if (!asOthers || p.ranked !== false) {
      const chart = expChart(p.daily_exp, asOthers ? `${name}’s` : '');
      if (chart && !asOthers && p.ranked === false) chart.querySelector('h4')?.append(onlyYou(true));
      general.push(chart);
    }
    if (sees('achievements')) {
      general.push(el('h4', {}, el('span', { text: 'Achievements' }), asOthers ? null : onlyYou(!pub.achievements)),
        emblemStrip(p.achievements, asOthers ? name : '', 134));
    }
    if (sees('languages')) {
      general.push(el('h4', {}, el('span', { text: 'Languages' }), asOthers ? null : onlyYou(!pub.languages)),
        el('div', { class: 'chips' }, ...(p.langs || []).map((l) => el('span', { text: l.label }))));
    }
    const miles = milestonesPanel({ name, milestones: p.milestones, secrets: p.secrets, hidden: !pub.milestones, own: !asOthers, mine: asOthers ? null : p,
      after: asOthers ? null : () => openMyProfile(p) });
    box.append(...profileTabs(asOthers ? 'me:others' : 'me', general, miles));
    const since = p.since ? new Date(p.since * 1000).toLocaleDateString(undefined, { year: 'numeric', month: 'long', day: 'numeric' }) : '';
    box.append(el('div', { class: 'row2' }, el('span', { text: since ? `Member since ${since}` : '' })));
    return box;
  }
  function openMyProfile(p) {
    openSocial('Your profile', myProfileNode(p), 'me', () => myProfileNode(p));
  }

  /**
   * Customize: how your profile looks -- its picture, banner, stone and title -- and what of it others see, a switch
   * each.  Yours alone.
   */
  function customizeNode(p) {
    const box = el('div', { class: 'prof cust', style: 'animation: none' });
    box.style.setProperty('--lv', TIER_COLOURS[p.level?.tier] || TIER_COLOURS.gray);
    const redraw = () => {
      const keep = socView?.scrollTop || 0;
      openCustomize(p);
      if (socView) socView.scrollTop = keep;
      loadProfile();
    };
    // Your profile's head, as it is drawn there: each change below shown in it at once (its banner dragged into place here).
    const lv = p.level || {};
    const head = bannerHead({ name: p.name || 'You', level: lv.level, roman: lv.roman, title: p.title_text, picture: p.picture, stone: p.stone,
      banner: p.banner, fit: p.banner_fit, frame: p.frame, pictureFit: p.picture_fit });
    box.append(head, el('div', { class: 'row' }, el('button', { type: 'button', class: 'btn', text: 'See it as others do',
      onclick: () => openSocial('As others see it', myProfileNode(p, true), 'me-as-others') })));
    box.append(el('h4', { text: 'Picture' }), modWait('Pictures and banners'), pictureControls(p, redraw, head.querySelector('.bslot .pic')));
    box.append(el('h4', { text: 'Banner' }), bannerControls(p, redraw, head.querySelector('.bimg')));
    box.append(el('h4', { text: 'Your frame' }), framePicker(p, redraw));
    // (The stone hangs under the orbit: only with that frame.)
    if ((p.frame?.style || 'crystal') === 'crystal') box.append(el('h4', { text: 'Your stone' }), stonePicker(p, redraw));
    // Your colours: the level bar, the EXP per day chart, the numbers' icons.
    const lvColour = TIER_COLOURS[p.level?.tier] || TIER_COLOURS.gray;
    const c = p.colours || {};
    const barPreview = el('div', { class: 'bar', style: 'width: 160px' }, el('i', { style: `width: 62%; background: ${c.bar || lvColour}` }));
    const chartPreview = el('div', { class: 'minichart', 'aria-hidden': 'true' },
      ...[38, 64, 22, 80, 54, 96, 70].map((h) => el('i', { style: `height: ${h}%; background: ${c.chart || lvColour}` })));
    const iconPreview = el('div', { class: 'miniicons' }, ...Object.keys(NUM_ICONS).map((k) => numIcon(k, c.icons || '')));
    box.append(el('h4', { text: 'Your colours' }),
      el('div', { class: 'colours' },
        colourRow(p, 'bar', 'Level bar', 'Your level’s', lvColour, barPreview, redraw),
        colourRow(p, 'chart', 'EXP per day', 'Your level’s', lvColour, chartPreview, redraw),
        colourRow(p, 'icons', 'Number icons', 'Each its own', '', iconPreview, redraw)));
    // Your title: one of the milestones you have (the milestones' page has them too).
    const titles = (p.milestones || []).filter((m) => m.got);
    const pick = el('select', { 'aria-label': 'Your title' }, el('option', { value: '', text: 'None' }),
      ...titles.map((m) => el('option', { value: m.key, text: m.title })));
    pick.value = p.title || '';
    pick.addEventListener('change', async () => {
      const got = await call('social/title', { key: pick.value });
      if (got?.ok) {
        p.title = got.title;
        p.title_text = (titles.find((m) => m.key === got.title) || {}).title || '';
        loadProfile();
      } else pick.value = p.title || '';
    });
    box.append(el('h4', { text: 'Your title' }),
      el('div', { class: 'field' }, pick, el('div', { class: 'small', text: titles.length ? 'Shown under your name: one of your milestones.'
        : 'Your milestones’ titles, once you have one.' })));
    // What others see: a switch each.
    const pub = p.public || {};
    const t = p.totals || {};
    const flip = (stat) => async (want) => {
      const got = await call('social/public', { stat, public: want });
      if (!got?.ok) return undefined;
      p.public = { ...(p.public || {}), ...got.public };
      return !!got.public[stat];
    };
    const rows = [['read', 'Words read', nf(t.read)], ['listen', 'Listened', `${nf(t.listen_h)} h`], ['anki', 'Anki reviews', nf(t.anki)],
      ['known', 'Words known', nf(t.known)], ['learn', 'Spent learning', `${nf(t.learn_h)} h`],
      ['ratio', 'Reading vs Listening Ratio', hoursRatio(p.ratio?.read_h, p.ratio?.listen_h)],
      ['achievements', 'Achievements', ''],
      ['milestones', 'Milestones', `${(p.milestones || []).filter((m) => m.got).length} of ${(p.milestones || []).length}`],
      ['languages', 'Languages', '']];
    box.append(el('h4', { text: 'What others see' }),
      el('div', { class: 'small', text: 'Your milestones are shown until you hide them; everything else is hidden from others until you show it. '
        + 'Your level is always shown.' }),
      el('div', { class: 'swgrid' },
        ...rows.map(([stat, label, value]) => switchRow(label, value, !!pub[stat], flip(stat), { stat })),
        switchRow('On the level ranking', '', p.ranked !== false, async (want) => {
          const got = await call('social/ranked', { ranked: want });
          if (!got?.ok) return undefined;
          p.ranked = got.ranked !== false;
          return p.ranked;
        }, { stat: 'ranked' }, 'Your level, and your EXP per day on your profile')));
    // A moderator's key: given by Sluka's owner, once.
    box.append(el('h4', { text: 'Moderation' }));
    if (p.moderator) {
      box.append(el('div', { class: 'row' }, el('span', { class: 'small', text: 'You are one of Sluka social’s moderators.' }),
        el('button', { type: 'button', class: 'btn mod', html: `${SHIELD_SMALL}<span>Open moderation</span>`, onclick: () => openModeration() })));
    } else {
      const key = el('input', { type: 'text', class: 'code', 'aria-label': 'Moderator key', placeholder: 'XXXXX-XXXXX-XXXXX-XXXXX', autocomplete: 'off',
        spellcheck: 'false' });
      const err = errLine();
      const use = el('button', { type: 'button', class: 'btn', text: 'Use the key', onclick: async () => {
        const got = await call('social/mod-redeem', { key: key.value });
        if (!got?.ok) return sayErr(err, `${got?.error?.[0]?.toUpperCase() || ''}${got?.error?.slice(1) || 'No answer'}.`);
        p.moderator = true;
        redraw();
      } });
      box.append(el('div', { class: 'small', text: 'A moderator? Sluka’s owner gives each moderator a key, which works once.' }),
        el('div', { class: 'row modkey' }, key, use), err);
    }
    return box;
  }
  /**
   * Your picture's frame: the orbit of your prestige (with a stone under it), a plain ring in the gradient of a
   * gem you have unlocked (which one, below it), or none -- each shown as your picture would wear it.
   */
  function framePicker(p, redraw) {
    const now = p.frame?.style || 'crystal';
    const stones = p.stones || [];
    const lv = p.level || {};
    const gemNow = (now === 'gem' && p.frame.gem) || stones[stones.length - 1] || '';
    const set = async (style, gem = '') => {
      const got = await call('social/frame', { style, gem });
      if (got?.ok) {
        p.frame = got.frame;
        redraw();
      }
    };
    const option = (style, label, sub, locked = false) => el('button', { type: 'button', class: 'frameopt', role: 'radio',
      'aria-checked': String(now === style), disabled: locked ? '' : null, dataset: { style }, onclick: () => set(style, style === 'gem' ? gemNow : '') },
    el('span', { class: 'fprev' }, picture(p.name || 'You', lv.level, false, p.picture, false, p.stone, { style, gem: gemNow }, p.picture_fit)),
    el('span', { class: 'sl', text: label }), el('span', { class: 'small', text: sub }));
    const box = el('div', { class: 'framectl' }, el('div', { class: 'frames', role: 'radiogroup', 'aria-label': 'Your frame' },
      option('crystal', 'Orbit', 'Grows with your prestige, a stone hung under it'),
      option('gem', 'Gem', stones.length ? 'A plain ring in a gem you have unlocked' : 'Reach bronze in an achievement for it', !stones.length),
      option('none', 'None', 'Your picture alone')));
    if (now === 'gem') {
      const unlocked = new Set(stones);
      box.append(el('div', { class: 'stones framegems', role: 'group', 'aria-label': 'Your frame’s gem' }, ...GEM_ORDER.map((gem) => el('button', {
        type: 'button', class: 'stone', 'aria-pressed': String(p.frame.gem === gem), dataset: { gem }, disabled: unlocked.has(gem) ? null : '',
        title: unlocked.has(gem) ? `A ${GEM_NAMES[gem].toLowerCase()} ring` : `Reach ${GEM_NAMES[gem].toLowerCase()} in an achievement to unlock it`,
        onclick: () => set('gem', gem) }, el('span', { html: stoneSvg(gem, 30) }), el('span', { text: GEM_NAMES[gem] })))));
    }
    return box;
  }
  /**
   * One of your colours: as it comes (`autoLabel`: your level's, or each icon its own), one of the levels' ten, or
   * any other -- `preview` beside it, as it will look.
   */
  function colourRow(p, part, label, autoLabel, autoColour, preview, redraw) {
    const now = p.colours?.[part] || '';
    const choose = async (colour) => {
      const got = await call('social/colours', { part, colour });
      if (got?.ok) {
        p.colours = got.colours;
        redraw();
      }
    };
    const group = el('div', { class: 'swatches', role: 'radiogroup', 'aria-label': label });
    const auto = el('button', { type: 'button', class: autoColour ? 'swatch auto' : 'swatch auto many', role: 'radio', 'aria-checked': String(!now),
      title: autoLabel, 'aria-label': autoLabel, dataset: { colour: '' }, onclick: () => choose('') });
    if (autoColour) auto.style.background = autoColour;
    group.append(auto);
    for (const [name, hex] of SWATCHES) {
      group.append(el('button', { type: 'button', class: 'swatch', role: 'radio', 'aria-checked': String(now === hex), title: name[0].toUpperCase() + name.slice(1),
        'aria-label': name, dataset: { colour: hex }, style: `background: ${hex}`, onclick: () => choose(hex) }));
    }
    const any = el('input', { type: 'color', 'aria-label': `${label}: any colour`, value: now || autoColour || '#5b5fd6' });
    any.addEventListener('change', () => choose(any.value.toLowerCase()));
    const custom = el('label', { class: 'swatch custom', title: 'Any colour', 'aria-checked': String(!!now && !SWATCHES.some(([, h]) => h === now)) }, any);
    if (now && !SWATCHES.some(([, h]) => h === now)) custom.style.background = now;
    group.append(custom);
    return el('div', { class: 'crow', dataset: { part } }, el('div', { class: 'ct' }, el('span', { class: 'sl', text: label }),
      el('span', { class: 'small', text: now ? now : autoLabel })), group, preview);
  }
  function openCustomize(p) {
    openSocial('Customize your profile', customizeNode(p), 'customize', () => customizeNode(p));
  }
  /** A switch, with its label (and a number beside it): `change(want)` answers how it is now (undefined: as it was). */
  function switchRow(label, value, on, change, data = {}, detail = '') {
    const sw = el('button', { type: 'button', class: 'switch', role: 'switch', 'aria-checked': String(!!on), 'aria-label': label,
      title: on ? 'Shown: click to hide it' : 'Hidden: click to show it' });
    sw.addEventListener('click', async (e) => {
      e.preventDefault();
      if (sw.disabled) return;
      sw.disabled = true;
      const now = await change(sw.getAttribute('aria-checked') !== 'true');
      sw.disabled = false;
      if (now === undefined) return;
      sw.setAttribute('aria-checked', String(now));
      sw.title = now ? 'Shown: click to hide it' : 'Hidden: click to show it';
    });
    return el('label', { class: 'swrow', dataset: data },
      el('div', { class: 'swt' }, el('span', { class: 'sl', text: label }), detail ? el('span', { class: 'small', text: detail }) : null),
      value ? el('span', { class: 'sv', text: value }) : null, sw);
  }

  /**
   * Your banner: added (a licence's, 18 or older said), its point kept in view dragged into place, zoomed with a
   * slider; changed or taken away.  Seen by you alone for now, as your picture.
   */
  /**
   * A picture in its frame (a banner's, or a profile picture's circle), placed by hand: dragged, it moves with the
   * pointer (the point kept in view the other way), as far as there is more of it to show; zoomed with the slider
   * this gives back.  `save` once let go of.
   */
  function fitControls(frame, img, fit, save) {
    const zoom = el('input', { type: 'range', min: '1', max: '3', step: '0.01', 'aria-label': 'Zoom' });
    zoom.value = String(fit.zoom);
    frame.classList.add('movable');
    let from = null;
    frame.addEventListener('pointerdown', (e) => {
      from = { x: e.clientX, y: e.clientY, fx: fit.x, fy: fit.y };
      frame.setPointerCapture(e.pointerId);
      frame.classList.add('dragging');
    });
    frame.addEventListener('pointermove', (e) => {
      if (!from || !img.naturalWidth) return;
      const W = frame.clientWidth;
      const H = frame.clientHeight;
      // (Drawn bigger or smaller than its size -- the profile's head draws the picture 1.65 times as big -- the
      // pointer's way taken back to its own.)
      const k = frame.getBoundingClientRect().width / W || 1;
      const cover = Math.max(W / img.naturalWidth, H / img.naturalHeight);
      const spare = (size, natural) => natural * cover * fit.zoom - size;
      const sx = spare(W, img.naturalWidth);
      const sy = spare(H, img.naturalHeight);
      if (sx > 1) fit.x = Math.round(Math.min(100, Math.max(0, from.fx - ((e.clientX - from.x) / k / sx) * 100)) * 100) / 100;
      if (sy > 1) fit.y = Math.round(Math.min(100, Math.max(0, from.fy - ((e.clientY - from.y) / k / sy) * 100)) * 100) / 100;
      placeBanner(img, fit);
    });
    const drop = () => {
      if (!from) return;
      from = null;
      frame.classList.remove('dragging');
      save();
    };
    frame.addEventListener('pointerup', drop);
    frame.addEventListener('pointercancel', drop);
    zoom.addEventListener('input', () => {
      fit.zoom = Number(zoom.value);
      placeBanner(img, fit);
    });
    zoom.addEventListener('change', save);
    return el('label', { class: 'zoom' }, el('span', { text: 'Zoom' }), zoom);
  }
  function bannerControls(p, redraw, frame) {
    const box = el('div', { class: 'bannerctl' });
    if (!p.licensed) {
      box.append(el('div', { class: 'small', text: 'A banner comes with a Sluka licence. Without one, a banner in your level’s colour is shown.' }));
      return box;
    }
    const fit = { x: 50, y: 50, zoom: 1, ...(p.banner_fit || {}) };
    let img = frame.querySelector('img');
    let saveTimer = 0;
    const save = () => {
      clearTimeout(saveTimer);
      saveTimer = setTimeout(async () => {
        const got = await call('social/banner-fit', { fit });
        if (got?.ok) {
          p.banner_fit = got.banner_fit;
          loadProfile();
        }
      }, 350);
    };
    let zoom = null;
    if (img) {
      frame.append(el('div', { class: 'bhint', text: 'Drag to move it' }));
      zoom = fitControls(frame, img, fit, save);
    }
    const file = el('input', { type: 'file', accept: 'image/png,image/jpeg,image/webp', hidden: true });
    const adult = el('input', { type: 'checkbox' });
    const err = errLine();
    const pick = el('button', { type: 'button', class: 'btn', text: p.banner ? 'Change the banner' : 'Add a banner',
      disabled: p.banner_next ? '' : null });
    const remove = p.banner ? el('button', { type: 'button', class: 'btn quiet', text: 'Remove it', onclick: async () => {
      const got = await call('social/banner-remove', {});
      if (got?.ok) {
        p.banner = '';
        p.banner_fit = got.banner_fit;
        redraw();
      }
    } }) : null;
    pick.addEventListener('click', () => {
      if (!adult.checked) return sayErr(err, 'Say that you are 18 or older, and that it keeps to the rules.');
      sayErr(err, '');
      file.click();
    });
    file.addEventListener('change', async () => {
      const chosen = file.files?.[0];
      file.value = '';
      if (!chosen) return;
      try {
        const data = await widePicture(chosen);
        const got = await call('social/banner', { data, adult: true, fit: { x: 50, y: 50, zoom: 1 } });
        if (!got?.ok) return sayErr(err, `It could not be kept: ${got?.error || 'no answer'}.`);
        p.banner = got.banner;
        p.banner_fit = got.banner_fit;
        p.banner_next = got.banner_next;
        p.banner_review = { status: got.review, reason: '' };
        redraw();
      } catch {
        sayErr(err, 'That file could not be read as a picture.');
      }
    });
    box.append(...[
      el('div', { class: 'small', text: img ? 'Drag it, in your profile’s head above, to choose what shows; zoom in here.'
        : 'No banner yet: one in your level’s colour is shown.' }),
      zoom,
      el('label', { class: 'opt' }, adult, el('span', {}, 'I am 18 or older, and my banner keeps to Sluka social’s rules',
        el('small', { text: 'No nudity, violence, hate, or anyone else’s picture. Seen by you alone for now: in Sluka social a moderator '
          + 'says yes to it before others see it.' }))),
      el('div', { class: 'row' }, pick, remove), err, file, ...reviewNotes(p.banner_review, p.banner_next, 'banner')].filter(Boolean));
    return box;
  }
  /** A banner made 1600 pixels wide at most (as it is, if narrower), as WebP (or JPEG where WebP cannot be made). */
  async function widePicture(chosen) {
    const bitmap = await createImageBitmap(chosen);
    const scale = Math.min(1, 1600 / bitmap.width, 1200 / bitmap.height);
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(bitmap.width * scale));
    canvas.height = Math.max(1, Math.round(bitmap.height * scale));
    canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    bitmap.close?.();
    for (const q of [0.86, 0.72, 0.58]) {
      const webp = canvas.toDataURL('image/webp', q);
      const data = webp.startsWith('data:image/webp') ? webp : canvas.toDataURL('image/jpeg', q + 0.02);
      if (data.length * 0.75 < 490 * 1024) return data;  // (500 KB at most)
    }
    return canvas.toDataURL('image/jpeg', 0.5);
  }

  /**
   * The EXP of each of the last 30 days: one bar a day, in the level's colour, on a quiet baseline; a day's own
   * number on hovering it (or in the table read aloud).  Shown on a profile that is on the level ranking.
   */
  function expChart(days, whose = '') {
    if (!days?.length) return null;
    const W = 600;
    const H = 132;
    const top = 14;
    const gap = 2;
    const bw = (W - gap * (days.length - 1)) / days.length;
    const most = Math.max(...days.map((d) => d.exp), 1);
    const step = 10 ** Math.floor(Math.log10(most));
    const ceil = Math.ceil(most / step) * step;
    const when = (day) => new Date(`${day}T12:00:00`).toLocaleDateString(undefined, { day: 'numeric', month: 'short' });
    const total = days.reduce((a, d) => a + d.exp, 0);
    const best = days.reduce((a, d) => (d.exp > a.exp ? d : a), days[0]);
    let bars = '';
    days.forEach((d, i) => {
      const h = Math.round((d.exp / ceil) * (H - top));
      const x = i * (bw + gap);
      const r = Math.min(4, h / 2, bw / 2);
      if (h > 0) {
        bars += `<path class="bar" d="M${x.toFixed(2)},${H} V${H - h + r} Q${x.toFixed(2)},${H - h} ${(x + r).toFixed(2)},${H - h}`
          + ` H${(x + bw - r).toFixed(2)} Q${(x + bw).toFixed(2)},${H - h} ${(x + bw).toFixed(2)},${H - h + r} V${H} Z" fill="var(--chartc, var(--lv))"/>`;
      }
      bars += `<rect class="hit" data-i="${i}" x="${x.toFixed(2)}" y="0" width="${(bw + gap).toFixed(2)}" height="${H}" fill="transparent"/>`;
    });
    const svg = `<svg viewBox="0 0 ${W} ${H + 1}" preserveAspectRatio="none" width="100%" height="${H + 1}" role="img"`
      + ` aria-label="EXP each day for the last 30 days: ${nf(total)} in all, the most ${nf(best.exp)} on ${when(best.day)}">`
      + `<line x1="0" y1="${top}" x2="${W}" y2="${top}" stroke="currentColor" stroke-opacity=".12" stroke-dasharray="3 4"/>`
      + `${bars}<line x1="0" y1="${H + 0.5}" x2="${W}" y2="${H + 0.5}" stroke="currentColor" stroke-opacity=".3"/></svg>`;
    const tip = el('div', { class: 'ctip', hidden: true });
    const plot = el('div', { class: 'cplot', html: svg });
    plot.append(tip);
    plot.addEventListener('pointermove', (e) => {
      const hit = e.target.closest?.('.hit');
      if (!hit) { tip.hidden = true; return; }
      const d = days[Number(hit.dataset.i)];
      tip.textContent = `${when(d.day)}: ${nf(d.exp)} EXP`;
      tip.hidden = false;
      const box = plot.getBoundingClientRect();
      tip.style.left = `${Math.min(box.width - 120, Math.max(0, e.clientX - box.left - 50))}px`;
    });
    plot.addEventListener('pointerleave', () => { tip.hidden = true; });
    const table = el('table', { class: 'sr' }, el('caption', { text: `${whose || 'Your'} EXP each day` }),
      ...days.map((d) => el('tr', {}, el('th', { text: when(d.day) }), el('td', { text: nf(d.exp) }))));
    return el('div', { class: 'xpchart' },
      el('h4', { text: 'EXP per day' }),
      el('div', { class: 'cmeta' }, el('span', { text: `${nf(total)} EXP in the last 30 days · best ${nf(best.exp)} (${when(best.day)})` }),
        el('span', { text: `${nf(ceil)} ┐` })),
      plot,
      el('div', { class: 'caxis' }, el('span', { text: when(days[0].day) }), el('span', { text: when(days[Math.floor(days.length / 2)].day) }),
        el('span', { text: 'today' })),
      table);
  }

  /** Your picture: a licence's; from someone of 18 or more; kept on this PC, seen by you alone for now. */
  function pictureControls(p, redraw, frame = null) {
    const box = el('div', { class: 'picctl' });
    if (!p.licensed) {
      box.append(el('div', { class: 'small', text: 'A profile picture comes with a Sluka licence.' }));
      return box;
    }
    // Your picture, in its circle in the head above: dragged into place there, zoomed here.
    const img = frame?.querySelector('img');
    if (img) {
      const fit = { x: 50, y: 50, zoom: 1, ...(p.picture_fit || {}) };
      let saveTimer = 0;
      const save = () => {
        clearTimeout(saveTimer);
        saveTimer = setTimeout(async () => {
          const got = await call('social/picture-fit', { fit });
          if (got?.ok) {
            p.picture_fit = got.picture_fit;
            loadProfile();
          }
        }, 350);
      };
      box.append(el('div', { class: 'small', text: 'Drag it, in your profile’s head above, to choose what shows; zoom in here.' }),
        fitControls(frame, img, fit, save));
    }
    const file = el('input', { type: 'file', accept: 'image/png,image/jpeg,image/webp', hidden: true });
    const adult = el('input', { type: 'checkbox' });
    const err = errLine();
    const pick = el('button', { type: 'button', class: 'btn', text: p.picture ? 'Change the picture' : 'Add a picture',
      disabled: p.picture_next ? '' : null });
    const remove = p.picture ? el('button', { type: 'button', class: 'btn quiet', text: 'Remove it', onclick: async () => {
      const got = await call('social/picture-remove', {});
      if (got?.ok) { p.picture = ''; redraw(); }
    } }) : null;
    pick.addEventListener('click', () => {
      if (!adult.checked) return sayErr(err, 'Say that you are 18 or older, and that it keeps to the rules.');
      sayErr(err, '');
      file.click();
    });
    file.addEventListener('change', async () => {
      const chosen = file.files?.[0];
      file.value = '';
      if (!chosen) return;
      try {
        const data = await profilePicture(chosen);
        const got = await call('social/picture', { data, adult: true, fit: { x: 50, y: 50, zoom: 1 } });
        if (!got?.ok) return sayErr(err, `It could not be kept: ${got?.error || 'no answer'}.`);
        p.picture = got.picture;
        p.picture_fit = got.picture_fit;
        p.picture_next = got.picture_next;
        p.picture_review = { status: got.review, reason: '' };
        redraw();
      } catch {
        sayErr(err, 'That file could not be read as a picture.');
      }
    });
    box.append(
      el('label', { class: 'opt' }, adult, el('span', {}, 'I am 18 or older, and my picture keeps to Sluka social’s rules',
        el('small', { text: 'No nudity, violence, hate, or anyone else’s picture. Seen by you alone for now: in Sluka social a moderator '
          + 'says yes to it before others see it.' }))),
      el('div', { class: 'row' }, pick, remove), err, file,
      ...reviewNotes(p.picture_review, p.picture_next, 'picture'), docLinks());
    return box;
  }
  /** A picture made 256 pixels square, cut from its middle, as WebP (or JPEG where WebP cannot be made): a group's. */
  async function squarePicture(chosen) {
    const bitmap = await createImageBitmap(chosen);
    const side = Math.min(bitmap.width, bitmap.height);
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 256;
    canvas.getContext('2d').drawImage(bitmap, (bitmap.width - side) / 2, (bitmap.height - side) / 2, side, side, 0, 0, 256, 256);
    bitmap.close?.();
    const webp = canvas.toDataURL('image/webp', 0.86);
    return webp.startsWith('data:image/webp') ? webp : canvas.toDataURL('image/jpeg', 0.88);
  }
  /**
   * A profile picture, whole (placed in its circle by hand, after): its shorter side 512 pixels at most, its longer
   * 1024, as WebP (or JPEG where WebP cannot be made), under 200 KB.
   */
  async function profilePicture(chosen) {
    const bitmap = await createImageBitmap(chosen);
    const scale = Math.min(1, 512 / Math.min(bitmap.width, bitmap.height), 1024 / Math.max(bitmap.width, bitmap.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(bitmap.width * scale));
    canvas.height = Math.max(1, Math.round(bitmap.height * scale));
    canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    bitmap.close?.();
    for (const q of [0.86, 0.72, 0.58]) {
      const webp = canvas.toDataURL('image/webp', q);
      const data = webp.startsWith('data:image/webp') ? webp : canvas.toDataURL('image/jpeg', q + 0.02);
      if (data.length * 0.75 < 195 * 1024) return data;  // (200 KB at most)
    }
    return canvas.toDataURL('image/jpeg', 0.5);
  }
  async function toggleKara() {
    const answer = await call('games/settings', { settings: { karaoke: !karaOn } });
    if (answer && answer.settings) showKara(answer.settings.karaoke !== false);
  }
  async function refreshBar() {
    try {
      const status = await shim.api('bar/status', {});
      showBar(status && status.on);
    } catch {
      /* the app is not answering: left as it is */
    }
  }
  let channel = null;
  try {
    channel = new BroadcastChannel('sluka-desktop-bar');
    channel.onmessage = (e) => {
      if (e.data && typeof e.data.on === 'boolean') showBar(e.data.on);
    };
  } catch {
    /* each window asks for itself */
  }
  async function toggleBar() {
    if (barBusy) return;
    barBusy = true;
    try {
      const answer = await shim.api('bar/toggle', {});
      showBar(answer && answer.on);
      channel?.postMessage({ on: barOn });
    } catch (err) {
      console.error('[sluka-desktop] the floating subtitles could not be turned', barOn ? 'off' : 'on', err);
    } finally {
      barBusy = false;
    }
  }

  /* ------------------------------------------------------------------ the side panel */

  /** A colour as "r g b", as the panel's variables hold them; null where it is not one. */
  function rgbOf(value) {
    const v = String(value || '').trim();
    const hex = v.match(/^#([0-9a-f]{3}|[0-9a-f]{6})$/i);
    if (hex) {
      const h = hex[1].length === 3 ? [...hex[1]].map((c) => c + c).join('') : hex[1];
      return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16)).join(' ');
    }
    const rgb = v.match(/^rgba?\(([^)]+)\)$/);
    if (rgb) return rgb[1].split(/[ ,/]+/).slice(0, 3).join(' ');
    return null;
  }
  /**
   * The panel in the page's colours: dark or light as the page is, and -- on Sluka's own pages -- its ground the
   * extension's cards' (Dark, Pure black or Light, as Sluka's Settings, Appearance has it).
   */
  function paint(node) {
    if (!node) return;
    node.dataset.theme = side.dataset.theme;
    const page = getComputedStyle(document.documentElement);
    const card = rgbOf(page.getPropertyValue('--surface-1'));
    const field = rgbOf(page.getPropertyValue('--field'));
    if (card) node.style.setProperty('--bg', card);
    else node.style.removeProperty('--bg');
    if (field) node.style.setProperty('--field', field);
    else node.style.removeProperty('--field');
  }
  /* ------------------------------------------------------------ Sluka companion (0.23.0, Windows) */

  /*
   * A character of yours in the room above the buttons, in place of Sluka's icon: her panel pack (companions.py,
   * Settings → Appearance → Sluka companion).  She stands there while the panel is open (`idle`), says a line as it
   * opens, and plays `leave` as it closes, riding along as it slides away.  Clicked on her own pixels (not the space
   * round her), she plays `interact`, holds it (her `interactHold` looping, if she has one: talking in the pose), and
   * plays it back to where she was.
   *
   * Her moods, as the panel is opened and closed: closed quickly after opening (`rules.quick_s`) and opened again
   * soon after (`rules.fast_s`) -- toggled, not just closed and opened again -- she comes back angry (the "angry" mood's animations, and an angry line); once more, she won't come out -- only her bubble, from
   * the panel's left side, for `rules.cooldown_s` -- and opened after that, she is herself again, with a line of
   * forgiveness.  Opened again without a quick toggle -- you stopped -- she is calm again.  Kept in this browser's
   * storage, so a page changed in between counts the same.
   */
  const COMPANION = BOOT.companion === true;
  const COMP_KEY = 'sluka-desktop:companion';
  const comp = {
    state: null,      // the app's companion/state
    panel: null,      // her panel.json
    base: '',         // where her files are
    node: null,       // .comp in the room
    canvas: null,
    frames: new Map(),// path -> decoded Image
    clip: null,       // {frames: Image[], fps, loop, back, start, onend}
    raf: 0,
    shown: null,      // the Image drawn last
    mood: 'calm',     // 'calm' | 'angry' | 'sulk'
    busy: '',         // '' | 'leave' | 'interact'
    say: null,        // the bubble
    sayTimer: 0,
    typeTimer: 0,
    voice: null,
    holdTimer: 0,
    lastLine: {},
    slideTimer: 0,
    idleTimer: 0,     // her idle lines while you look at her
    nudgeTimer: 0,    // her out-of-panel notifications
  };

  function compMemory() {
    try {
      const got = JSON.parse(localStorage.getItem(COMP_KEY) || '{}');
      return got && typeof got === 'object' ? got : {};
    } catch {
      return {};
    }
  }
  function compRemember(memory) {
    try {
      localStorage.setItem(COMP_KEY, JSON.stringify(memory));
    } catch { /* this window alone, then */ }
  }
  function compUrl(rel) {
    return String(shim.base || '/').replace(/\/$/, '') + comp.base + rel.split('/').map(encodeURIComponent).join('/');
  }

  /** Her pack, as the app has it now: asked each time the panel opens (it may have been put in, or taken away). */
  async function compRefresh() {
    if (!COMPANION) return false;
    const state = await call('companion/state', {});
    const on = !!(state && state.on && state.shown);
    if (!on) {
      comp.state = state && typeof state.on === 'boolean' ? state : null;
      compTakeAway();
      return false;
    }
    const changed = comp.state?.rev !== state.rev || !comp.panel;
    comp.state = state;
    if (changed) {
      comp.base = state.base;
      comp.panel = null;
      comp.frames.clear();
      try {
        const answer = await fetch(compUrl('panel.json'), { cache: 'no-store' });
        comp.panel = answer.ok ? await answer.json() : null;
      } catch {
        comp.panel = null;
      }
      if (!comp.panel?.animations?.idle) {
        compTakeAway();
        return false;
      }
    }
    compPlace();
    return true;
  }

  /** Her animations for the mood she is in (the mood's own, else her calm ones). */
  function compAnim(name, mood = comp.mood) {
    const p = comp.panel;
    if (!p) return null;
    if (mood === 'angry') return p.moods?.angry?.animations?.[name] || (name === 'leave' || name === 'talk' ? null : p.animations[name]);
    return p.animations[name] || null;
  }

  function compLoad(anim) {
    if (!anim) return Promise.resolve([]);
    return Promise.all(anim.frames.map((rel) => {
      let got = comp.frames.get(rel);
      if (!got) {
        const img = new Image();
        img.decoding = 'async';
        img.src = compUrl(rel);
        // decoded; or, if decode() gives up, loaded at least
        got = img.decode().then(() => img, () => (img.complete ? img
          : new Promise((done) => { img.onload = img.onerror = () => done(img); })));
        comp.frames.set(rel, got);
      }
      return got;
    }));
  }
  /** Every frame of hers, fetched once the panel is open (her idle first: the rest after). */
  function compPreload() {
    const p = comp.panel;
    if (!p) return;
    const all = [...Object.values(p.animations), ...Object.values(p.moods || {}).flatMap((m) => Object.values(m.animations || {}))];
    for (const anim of all) compLoad(anim);
  }

  function compPlace() {
    if (!room || !comp.panel) return;
    if (!comp.node) {
      comp.canvas = el('canvas', { 'aria-hidden': 'true' });
      comp.node = el('div', { class: 'comp', role: 'img', 'aria-label': comp.panel.name || 'Your companion' });
      comp.node.append(comp.canvas);
      comp.canvas.addEventListener('click', (e) => {
        if (!compAt(e)) return;
        e.stopPropagation();
        compInteract();
      });
      let last = 0;
      comp.canvas.addEventListener('pointermove', (e) => {
        if (e.timeStamp - last < 60) return;
        last = e.timeStamp;
        comp.canvas.classList.toggle('at-her', compAt(e) && compCanInteract());
      });
      comp.canvas.addEventListener('pointerleave', () => comp.canvas.classList.remove('at-her'));
      // (the window resized: her height follows the room's)
      if (globalThis.ResizeObserver) new ResizeObserver(() => compSize()).observe(comp.node);
    }
    if (comp.node.parentElement !== room) {
      room.classList.add('has-comp');
      room.replaceChildren(comp.node);
    }
    comp.node.setAttribute('aria-label', comp.panel.name || 'Your companion');
    compSize();
  }

  /** Sluka's icon back where she was. */
  function compTakeAway() {
    compStop();
    compHush(true);
    if (comp.node?.parentElement === room) {
      room.classList.remove('has-comp');
      room.replaceChildren(GAMES ? locked : '');
    }
  }

  /** Her height: the room's, less 40 px, and at most 380 px; her width as her pictures have it. */
  function compSize() {
    if (!comp.canvas || !comp.node || !comp.panel) return;
    const fig = comp.panel.figure || {};
    const roomH = comp.node.clientHeight || room.clientHeight || 400;
    const h = Math.max(60, Math.min(roomH - 16, 380));
    const w = Math.min(Math.round(h * (fig.width || 900) / (fig.height || 1125)), 376);
    const hh = Math.round(w * (fig.height || 1125) / (fig.width || 900));
    const scale = Math.min(2, globalThis.devicePixelRatio || 1);
    const bw = Math.round(w * scale);
    const bh = Math.round(Math.min(h, hh) * scale);
    if (comp.canvas.width !== bw || comp.canvas.height !== bh) {
      comp.canvas.width = bw;
      comp.canvas.height = bh;
      comp.canvas.style.width = `${w}px`;
      comp.canvas.style.height = `${Math.min(h, hh)}px`;
      compDraw(comp.shown);
    }
  }

  function compDraw(img) {
    // (a picture not decoded yet: the one before stays until it is -- she never blinks out)
    if (img && !(img.complete && img.naturalWidth)) {
      comp.waiting = img;
      img.addEventListener('load', () => { if (comp.waiting === img) compDraw(img); }, { once: true });
      return;
    }
    comp.waiting = null;
    comp.shown = img || null;
    const c = comp.canvas;
    if (!c) return;
    const g = c.getContext('2d', { willReadFrequently: true });
    g.clearRect(0, 0, c.width, c.height);
    if (img && img.naturalWidth) {
      g.imageSmoothingQuality = 'high';
      g.drawImage(img, 0, 0, c.width, c.height);
    }
  }

  /** Whether the point is on her: the frame drawn now, opaque there (her hair's strands too, not the space round her). */
  function compAt(e) {
    const c = comp.canvas;
    if (!c || !comp.shown || comp.node.classList.contains('gone')) return false;
    const r = c.getBoundingClientRect();
    const x = Math.floor((e.clientX - r.left) * c.width / r.width);
    const y = Math.floor((e.clientY - r.top) * c.height / r.height);
    if (x < 0 || y < 0 || x >= c.width || y >= c.height) return false;
    try {
      return c.getContext('2d', { willReadFrequently: true }).getImageData(x, y, 1, 1).data[3] > 40;
    } catch {
      return false;
    }
  }

  /** Her pack fetched and her pictures decoded as the page loads, so the first time the panel opens she is there at once. */
  async function compEarly() {
    if (!COMPANION) return;
    try {
      if (await compRefresh()) compPreload();
    } catch { /* at the panel's opening, then */ }
  }

  /** Plays `anim` (from its first frame; `back`: from its last, to its first), then `onend`. */
  async function compPlay(anim, { loop = false, back = false, fps = 0, onend = null } = {}) {
    const frames = await compLoad(anim);
    if (!frames.length) {
      onend?.();
      return;
    }
    const clip = { frames: back ? [...frames].reverse() : frames, fps: fps || anim.fps || 24, loop, onend, start: performance.now() };
    comp.clip = clip;
    compDraw(clip.frames[0]);
    cancelAnimationFrame(comp.raf);
    const tick = (now) => {
      if (comp.clip !== clip) return;
      const n = Math.floor((now - clip.start) * clip.fps / 1000);
      if (n >= clip.frames.length && !clip.loop) {
        compDraw(clip.frames[clip.frames.length - 1]);
        comp.clip = null;
        clip.onend?.();
        return;
      }
      const img = clip.frames[clip.loop ? n % clip.frames.length : n];
      if (img !== comp.shown) compDraw(img);
      if (clip.frames.length > 1 || !clip.loop) comp.raf = requestAnimationFrame(tick);
    };
    comp.raf = requestAnimationFrame(tick);
  }
  function compStop() {
    comp.clip = null;
    cancelAnimationFrame(comp.raf);
    clearTimeout(comp.holdTimer);
    comp.busy = '';
  }
  /** Standing as her mood has her: `idle`, or `talk` while a line is being said. */
  function compIdle(talking = false) {
    comp.busy = '';
    const talk = talking && compAnim('talk');
    compPlay(talk || compAnim('idle'), { loop: true });
  }

  // ---- her lines

  /** Her lines' language, as Settings → Appearance → Sluka companion has it ("Her lines in"): any of her pack's. */
  function compLang() {
    return String(comp.state?.lang || comp.panel?.languages?.[0] || 'en');
  }
  /**
   * A line of hers in that language: its text there, and its voice there; where the line has none in it, in her pack's
   * own language ("text", "voice") -- never a voice in one language under a text in another.
   */
  function compWords(line) {
    const main = comp.panel?.languages?.[0] || 'en';
    const want = compLang();
    if (want !== main && line.texts?.[want]) {
      return { text: line.texts[want], file: line.voices?.[want] || '', lang: want };
    }
    if (line.text) return { text: line.text, file: line.voice || '', lang: main };
    // (no text in her own language: the first she has)
    const [code, text] = Object.entries(line.texts || {})[0] || [main, ''];
    return { text, file: line.voices?.[code] || '', lang: code };
  }
  /** One of her lines of `kind`, never the same twice in a row. */
  function compLine(kind, only = null) {
    const all = comp.panel?.lines?.[kind] || [];
    const list = only ? all.filter(only) : all;
    if (!list.length) return null;
    // (her idle lines in turn, one after another; the rest at random, never the same twice in a row)
    if (kind === 'idle' || kind === 'angryIdle') {
      const i = ((comp.lastLine[kind] ?? -1) + 1) % list.length;
      comp.lastLine[kind] = i;
      return list[i];
    }
    let i = Math.floor(Math.random() * list.length);
    if (list.length > 1 && i === comp.lastLine[kind]) i = (i + 1) % list.length;
    comp.lastLine[kind] = i;
    return list[i];
  }
  function compHush(now = false) {
    clearTimeout(comp.sayTimer);
    clearInterval(comp.typeTimer);
    comp.typeTimer = 0;
    try {
      comp.voice?.pause();
    } catch { /* gone */ }
    comp.voice = null;
    const say = comp.say;
    comp.say = null;
    if (!say) return;
    if (now) say.remove();
    else {
      say.classList.add('out');
      setTimeout(() => say.remove(), 360);
    }
  }
  /**
   * She says a line of `kind`: the bubble pops in under her (or, sulking, from the panel's left side), the text types
   * out at 34 ms a character with her voice, if it has one; `talk` while it does.  `stay`: the bubble kept up.
   */
  function compSay(kind, { fromLeft = false, stay = false, line: given = null } = {}) {
    compHush(true);
    const line = given || compLine(kind);
    if (!line || !comp.node) return;
    const { text, file, lang } = compWords(line);
    const look = comp.panel.look?.bubble || {};
    const typed = el('span', { class: 'tx' });
    const plate = el('div', { class: 'plate' }, typed, el('span', { class: 'ghost', text }));
    const say = el('div', { class: `say${fromLeft ? ' from-left' : ''}`, role: 'status' },
      el('div', { class: 'flt' }, el('div', { class: 'l1' }), el('div', { class: 'l2' }), plate));
    for (const key of ['paper', 'ink', 'edge', 'accent']) if (look[key]) say.style.setProperty(`--${key}`, look[key]);
    say.lang = lang;
    // Where: under her, overlapping her by 34 px; from the left, where her head would be.
    const c = comp.canvas;
    const figH = c ? parseFloat(c.style.height) || 300 : 300;
    // (under her, overlapping her: the bubble at the room's foot, over her where she meets the buttons; from the
    // left, at her head)
    if (fromLeft) say.style.top = `${Math.max(8, (comp.node.clientHeight - figH) + figH * 0.16)}px`;
    comp.node.append(say);
    comp.say = say;
    // The text, typed; the ghost keeps the bubble its whole size from the start.
    const chars = [...text];
    let n = 0;
    const talking = comp.mood !== 'sulk' && !comp.busy;
    if (talking && compAnim('talk')) compIdle(true);
    comp.typeTimer = setInterval(() => {
      n += 1;
      typed.textContent = chars.slice(0, n).join('');
      plate.lastChild.textContent = chars.slice(n).join('');
      if (n >= chars.length) {
        clearInterval(comp.typeTimer);
        comp.typeTimer = 0;
        compSaid(stay);
      }
    }, 34);
    if (file) {
      try {
        const audio = new Audio(compUrl(file));
        const vol = (Number(comp.panel.look?.volume ?? 100) / 100) * (Number(line.vol ?? 100) / 100);
        audio.volume = Math.max(0, Math.min(1, vol));
        audio.addEventListener('ended', () => {
          if (comp.voice === audio) {
            comp.voice = null;
            compSaid(stay);
          }
        });
        comp.voice = audio;
        audio.play().catch(() => { if (comp.voice === audio) comp.voice = null; });
      } catch { /* said without her voice */ }
    }
  }
  /** Her line said (typed, and her voice ended): `talk` finishes, `idle` again; the bubble goes after 4 s. */
  function compSaid(stay) {
    if (comp.typeTimer || comp.voice) return;
    if (comp.mood !== 'sulk' && !comp.busy && comp.clip?.loop && compAnim('talk')) {
      const clip = comp.clip;
      clip.loop = false;
      clip.start = performance.now() - ((performance.now() - clip.start) % (1000 * clip.frames.length / clip.fps));
      clip.onend = () => compIdle(false);
    }
    if (!stay) {
      const say = comp.say;
      comp.sayTimer = setTimeout(() => { if (comp.say === say) compHush(); }, 4000);
    }
  }

  // ---- opening and closing, her moods

  /** The panel opening: she is there at once, as her mood has her (or, sulking, only her bubble). */
  async function compOpened() {
    // (her pack already here: she is drawn at once, and the app asked after, in case it was changed or taken away)
    const known = !!(comp.panel && comp.node && comp.node.parentElement === room);
    if (!known && !(await compRefresh())) return;
    if (!sideOpen()) return;
    if (known) compRefresh();
    const rules = comp.panel.rules || {};
    const fast = 1000 * (rules.fast_s ?? 4);
    const quick = 1000 * (rules.quick_s ?? 3);
    const cool = 1000 * (rules.cooldown_s ?? 60);
    const now = Date.now();
    const m = compMemory();
    let line = 'greetings';
    if (m.sulkUntil && now < m.sulkUntil) {
      comp.mood = 'sulk';
      line = 'sulk';
    } else if (m.sulkUntil) {
      // the minute is over: herself again, and she says so
      comp.mood = 'calm';
      line = 'forgive';
      m.sulkUntil = 0;
      m.strikes = 0;
    } else if (m.lastClose && now - m.lastClose < fast && m.lastOpen && m.lastClose - m.lastOpen < quick) {
      // (closed quickly, and opened again at once: toggled -- one more step of her anger)
      m.strikes = (m.strikes || 0) + 1;
      if (m.strikes >= 2) {
        comp.mood = 'sulk';
        line = 'sulk';
        m.sulkUntil = now + cool;
        m.strikes = 0;
      } else {
        comp.mood = comp.panel.moods?.angry ? 'angry' : 'calm';
        line = 'angry';
      }
    } else {
      // (not toggled: you stopped -- she lets it go, calm again, however cross she was)
      m.strikes = 0;
      comp.mood = 'calm';
    }
    m.lastOpen = now;
    compRemember(m);
    comp.node.dataset.mood = comp.mood;
    compStop();
    compHush(true);
    try {
      comp.leaving?.pause();
    } catch { /* gone */ }
    comp.leaving = null;
    compSize();
    if (comp.mood === 'sulk') {
      comp.node.classList.add('gone');
      compDraw(null);
      compIcon(true);
      compSay(line, { fromLeft: true, stay: true });
    } else {
      compIcon(false);
      comp.node.classList.remove('gone');
      comp.node.classList.remove('fade');
      // (her first frame decoded before she shows: never a blank panel, never a flash)
      await compLoad(compAnim('idle'));
      if (!sideOpen()) return;
      compIdle(false);
      setTimeout(() => sideOpen() && comp.mood !== 'sulk' && compSay(line), 250);
      // her idle lines while you look at her: every idle_s, calm or angry, in turn -- not over another line or a click
      clearInterval(comp.idleTimer);
      comp.idleTimer = setInterval(() => {
        if (!sideOpen() || comp.busy || comp.say || comp.mood === 'sulk') return;
        compSay(comp.mood === 'angry' ? 'angryIdle' : 'idle');
      }, 1000 * (comp.panel.rules?.idle_s || 90));
    }
    compPreload();
  }

  /**
   * The panel closing: her `leave` from its first frame, riding along with the slide, which lasts as long as it
   * (0.26 s to 0.6 s); she is gone after its last frame.  How long the slide is, for dock's closeSide.
   */
  function compClosing() {
    clearInterval(comp.idleTimer);
    comp.idleTimer = 0;
    if (!comp.node || comp.node.parentElement !== room) return 0;
    const m = compMemory();
    m.lastClose = Date.now();
    compRemember(m);
    compHush();
    if (comp.mood === 'sulk' || comp.node.classList.contains('gone')) return 0;
    compLeaveVoice();
    const leave = compAnim('leave');
    compStop();
    if (!leave) return 0;
    comp.busy = 'leave';
    compPlay(leave, { onend: () => { comp.busy = ''; compDraw(null); } });
    return Math.max(0.26, Math.min(0.6, leave.frames.length / (leave.fps || 24)));
  }

  /**
   * Her voice as the panel closes ("leave" lines; angry, "angryLeave", else "leave"): whatever she was saying cut off
   * (compHush, just before), this alone -- no bubble, the panel going.
   */
  function compLeaveVoice() {
    const kind = comp.mood === 'angry' && comp.panel?.lines?.angryLeave?.length ? 'angryLeave' : 'leave';
    const line = compLine(kind);
    if (!line) return;
    const { file } = compWords(line);
    if (!file) return;
    try {
      const audio = new Audio(compUrl(file));
      const vol = (Number(comp.panel.look?.volume ?? 100) / 100) * (Number(line.vol ?? 100) / 100);
      audio.volume = Math.max(0, Math.min(1, vol));
      comp.leaving = audio;
      audio.play().catch(() => {});
    } catch { /* gone quietly */ }
  }

  // ---- her out-of-panel notifications

  /**
   * Today, as Sluka's Home has it, for her motivating lines' "when": whether anything was done yet (read, listened,
   * Anki), and whether the day's goal is reached (Sluka 0.7.7's goals and its own test of them).  null if unknown --
   * an older Sluka, say: then only her lines without a "when".
   */
  async function compToday() {
    try {
      const [{ KEY }, D, St, Sk] = await Promise.all([import('/lib/constants.js'), import('/dashboard/stats-data.js'),
        import('/lib/stats.js'), import('/lib/streak.js')]);
      const G = await import('/lib/goals.js').catch(() => null);
      const store = await chrome.storage.local.get(KEY.settings);
      const settings = store?.[KEY.settings] || {};
      const lang = settings.activeLang || settings.activeLanguages?.[0];
      if (!lang) return null;
      D.invalidate?.();
      const day = ((await D.dayMap(lang)) || {})[St.localDayKey()] || {};
      let goals = null;
      if (G?.goalsFrom) goals = G.goalsFrom(await chrome.storage.local.get(G.goalKeys(lang)), lang) || G.DEFAULT_GOALS;
      else goals = settings.statsGoals?.[lang] || null;
      const started = (Number(day.read) || 0) > 0 || (Number(day.listenedMs) || 0) > 0 || (Number(day.anki) || 0) > 0;
      const met = goals && Sk.daySatisfies ? !!Sk.daySatisfies(day, goals, goals.rule || 'either') : null;
      return { started, met };
    } catch {
      return null;
    }
  }

  /**
   * Every rules.nudge_s (5 minutes), while the side panel is closed and Sluka's window is in front: her bubble out
   * from the panel's edge, beside its handle -- a motivating line, then a taunting one, in turn (kept across pages).
   * Never while she sulks.  Clicked, it goes; it goes by itself after a while.
   */
  async function compNudgeTick() {
    // (the app asked again now and then: her switches may have changed in Settings)
    if (!sideOpen() && Date.now() - (comp.askedAt || 0) > 60000) {
      comp.askedAt = Date.now();
      await compRefresh();
    }
    const s = comp.state;
    if (!COMPANION || !s?.on || !s.shown || !s.notify || !comp.panel) return;
    if (sideOpen() || document.visibilityState !== 'visible' || comp.nudge) return;
    const m = compMemory();
    const now = Date.now();
    const every = 1000 * (comp.panel.rules?.nudge_s || 300);
    if (!m.nudgeAt) {
      m.nudgeAt = now;
      compRemember(m);
      return;
    }
    if (now - m.nudgeAt < every || (m.sulkUntil && now < m.sulkUntil)) return;
    const kind = m.nudgeKind === 'motivate' ? 'taunt' : 'motivate';
    let line = null;
    if (kind === 'motivate') {
      const today = await compToday();
      line = compLine('motivate', (l) => !l.when || (today && (
        (l.when === 'goalUnmet' && today.met === false)
        || (l.when === 'notStarted' && !today.started)
        || (l.when === 'started' && today.started))));
    } else line = compLine('taunt');
    m.nudgeAt = now;
    m.nudgeKind = kind;
    compRemember(m);
    if (line) compNudge(line, kind);
  }

  function compNudge(line, kind) {
    const { text, file, lang } = compWords(line);
    const look = comp.panel.look?.bubble || {};
    const typed = el('span', { class: 'tx' });
    const plate = el('div', { class: 'plate' }, typed, el('span', { class: 'ghost', text }));
    const say = el('div', { class: 'say nudge', role: 'status', 'data-kind': kind, title: 'Click to close' },
      el('div', { class: 'flt' }, el('div', { class: 'l1' }), el('div', { class: 'l2' }), plate));
    for (const key of ['paper', 'ink', 'edge', 'accent']) if (look[key]) say.style.setProperty(`--${key}`, look[key]);
    say.lang = lang;
    const r = handle.getBoundingClientRect();
    const fromRight = r.left > innerWidth / 2;
    say.classList.toggle('from-right', fromRight);
    say.style.top = `${Math.max(12, Math.min(innerHeight - 140, r.top + r.height / 2 - 40))}px`;
    if (fromRight) say.style.right = `${Math.max(8, innerWidth - r.left + 10)}px`;
    else say.style.left = `${Math.max(8, r.right + 10)}px`;
    const gone = () => {
      if (comp.nudge !== say) return;
      comp.nudge = null;
      say.classList.add('out');
      setTimeout(() => say.remove(), 360);
    };
    say.addEventListener('click', gone);
    root.append(say);
    comp.nudge = say;
    const chars = [...text];
    let n = 0;
    const timer = setInterval(() => {
      n += 1;
      typed.textContent = chars.slice(0, n).join('');
      plate.lastChild.textContent = chars.slice(n).join('');
      if (n >= chars.length) clearInterval(timer);
    }, 34);
    if (file) {
      try {
        const audio = new Audio(compUrl(file));
        audio.volume = Math.max(0, Math.min(1, (Number(comp.panel.look?.volume ?? 100) / 100) * (Number(line.vol ?? 100) / 100)));
        audio.play().catch(() => {});
      } catch { /* quietly */ }
    }
    setTimeout(gone, Math.max(7000, chars.length * 34 + 5000));
  }

  /** Sluka's icon in the room while she sulks (as the room has it without her), behind her bubble; or away again. */
  function compIcon(on) {
    comp.node.querySelector('.comp-icon')?.remove();
    if (!on) return;
    const icon = locked ? locked.cloneNode(true) : el('div', {}, slukaIcon());
    icon.classList.add('comp-icon');
    icon.classList.remove('fading');
    icon.removeAttribute('id');
    for (const n of icon.querySelectorAll('[id]')) n.removeAttribute('id');
    comp.node.prepend(icon);
  }

  function compCanInteract() {
    return comp.mood === 'calm' && !comp.busy && !!comp.panel?.animations?.interact && sideOpen();
  }
  /** Clicked on her: `interact`, held, and back again to where she was; a line, if she has any for it. */
  function compInteract() {
    if (!compCanInteract()) return;
    const anim = comp.panel.animations.interact;
    const hold = comp.panel.interact?.hold_ms ?? 2000;
    const backFps = comp.panel.interact?.back_fps || anim.fps;
    comp.busy = 'interact';
    comp.canvas.classList.remove('at-her');
    compHush();
    const held = comp.panel.animations.interactHold;
    compPlay(anim, {
      onend: () => {
        // (held: her "interactHold" looping -- talking in the pose -- if she has one; her last frame, else)
        if (held && comp.busy === 'interact') compPlay(held, { loop: true });
        comp.holdTimer = setTimeout(() => {
          if (comp.busy !== 'interact') return;
          compPlay(anim, { back: true, fps: backFps, onend: () => { if (comp.busy === 'interact') compIdle(false); } });
        }, hold);
      },
    });
    setTimeout(() => { if (comp.busy === 'interact') compSay('interact'); }, 200);
  }

  function openSide() {
    if (!edge) return;
    side.dataset.theme = pageIsDark() ? 'dark' : 'light';
    for (const node of [side, panel, ui?.karaView, socView]) paint(node);
    edge.style.transitionDuration = '';
    edge.style.transitionTimingFunction = '';
    side.style.transitionDelay = '';
    edge.classList.add('open');
    if (COMPANION) {
      comp.nudge?.click();
      compOpened();
    }
    handle.setAttribute('aria-expanded', 'true');
    handle.title = 'Close the side panel';
    if (view === 'home') setTimeout(() => (subButton || gameButton)?.focus({ preventScroll: true }), 0);
  }
  function closeSide() {
    if (!edge) return;
    hideBubble();
    if (view !== 'home') showView('home');
    // Her leave, and the slide as long as it (her pack's; 0.26 s without her)
    const slide = COMPANION && view === 'home' ? compClosing() : 0;
    if (slide) {
      // (slow at first, so her reaction is seen as the panel starts to go, then shoved off: faster and faster)
      edge.style.transitionDuration = `${slide}s`;
      edge.style.transitionTimingFunction = 'cubic-bezier(.45, .05, .75, .25)';
      side.style.transitionDelay = `${slide}s, 0s`;
      clearTimeout(comp.slideTimer);
      comp.slideTimer = setTimeout(() => {
        if (sideOpen()) return;
        edge.style.transitionDuration = '';
        edge.style.transitionTimingFunction = '';
        side.style.transitionDelay = '';
      }, slide * 1000 + 50);
    }
    edge.classList.remove('open');
    handle.setAttribute('aria-expanded', 'false');
    handle.title = 'Sluka Desktop: the floating subtitles, game text, karaoke';
  }
  const sideOpen = () => !!edge && edge.classList.contains('open');

  /** What the side panel shows: its buttons ("home"), or a menu -- the game text's, karaoke's -- in their place. */
  function showView(name) {
    hideBubble();
    if (name === view) return;
    const leaving = view;
    view = name;
    side.dataset.view = name;
    if (leaving === 'game' || leaving === 'karaoke') closePanel();
    if (leaving === 'social' && socView) socView.hidden = true;
    edge.classList.toggle('wide', name === 'social');
    home.hidden = name !== 'home';
    sideTitle.replaceChildren(name === 'game' ? 'Game text' : name === 'karaoke' ? 'Karaoke' : name === 'social' ? socTitle : 'Sluka Desktop');
    if (name === 'home' && leaving === 'social' && socialShown) loadProfile();
    if (name === 'game' || name === 'karaoke') {
      openPanel(name);
      if (name === 'game' && ui.pill) sideTitle.append(ui.pill);
    } else if (name !== 'social') {
      setTimeout(() => (name === 'home' && leaving === 'karaoke' ? karaMore : leaving === 'game' ? gameButton
        : leaving === 'social' ? socialButton : subButton)?.focus({ preventScroll: true }), 0);
    }
  }

  /**
   * One of Sluka social's views in the side panel, in the buttons' place: `title` above, `node` in it.  Each is a
   * step on a trail the back arrow goes back along (achievements, then whose profile, then the ranking...); `key`
   * names what it shows, so that the same thing drawn again replaces its step rather than adding one.
   */
  const socTrail = [];
  function openSocial(title, node, key = title, redraw = null) {
    if (!socView) socView = el('div', { class: 'soc-view' });
    if (view !== 'social') socTrail.length = 0;
    const top = socTrail[socTrail.length - 1];
    if (top && top.key === key) socTrail.pop();
    socTrail.push({ title, node, key, redraw });
    showSocialStep(title, node);
  }
  function showSocialStep(title, node) {
    paint(socView);
    if (socView.parentNode !== views) views.append(socView);
    socTitle = title;
    socView.replaceChildren(node);
    socView.hidden = false;
    socView.scrollTop = 0;
    if (view === 'social') sideTitle.replaceChildren(title);
    else showView('social');
  }
  /** Back: the step before on the trail, or the buttons. */
  function goBack() {
    if (view === 'social' && socTrail.length > 1) {
      socTrail.pop();
      const step = socTrail[socTrail.length - 1];
      // (Drawn again where it can be: what changed on the way -- your picture, your title -- shown.)
      if (step.redraw) step.node = step.redraw();
      showSocialStep(step.title, step.node);
    } else showView('home');
  }

  function hideBubble() {
    if (!bubble || bubble.hidden) return;
    bubble.hidden = true;
    subMore?.setAttribute('aria-expanded', 'false');
  }

  /* ------------------------------------------------------------------ more than one bar (0.22.0, bars.py) */

  /** A bar's mark, as on the bar itself: Bar 1's the origin's (the game's own line), the others' their number. */
  function barMark(n) {
    return el('span', { class: n === 1 ? 'mk origin' : 'mk', text: String(n), 'aria-hidden': 'true' });
  }

  /** The floating subtitles' ⋯ menu: how many bars, 1 to 5. */
  function barsMenu() {
    const seg = el('div', { class: 'tabs count', role: 'radiogroup', 'aria-label': 'Bars on the screen' });
    for (let n = 1; n <= 5; n += 1) {
      const b = el('button', { type: 'button', role: 'radio', 'aria-checked': 'false', text: String(n), dataset: { n: String(n) },
        title: n === 1 ? 'One bar: the game’s line' : `${n} bars: the game’s line, and ${n - 1} other language${n > 2 ? 's' : ''}` });
      b.addEventListener('click', async (e) => {
        e.stopPropagation();
        const got = await call('bars/count', { count: n });
        if (got && got.count) showBars(got);
      });
      seg.append(b);
    }
    return el('div', { class: 'barsmenu', role: 'dialog', 'aria-label': 'Bars on the screen', hidden: true },
      el('h4', { text: 'Bars on the screen' }), seg,
      el('p', { text: 'Bar 1 shows the game’s line; each other bar shows it put into another language you learn. '
        + 'Each is set under its tab in Game text.' }));
  }

  async function loadBars() {
    const got = await call('bars/state', {});
    showBars(got && Number.isInteger(got.count) ? got : null);
  }

  /** The bars as the app says they are: the ⋯ (where there may be more than one), its menu, Game text's tabs. */
  function showBars(got) {
    barsState = got && got.most > 1 ? got : null;
    if (subMore) {
      subMore.hidden = !barsState;
      subMore.parentElement?.classList.toggle('with-more', !!barsState);
      if (!barsState) hideBubble();
    }
    for (const b of bubble?.querySelectorAll('[data-n]') || []) {
      b.setAttribute('aria-checked', String(!!barsState && Number(b.dataset.n) === barsState.count));
    }
    if (ui && ui.barTabs) renderBars();
  }

  /** Game text's bar tabs (while there is more than one bar), and the pane of the one chosen past the first. */
  function renderBars() {
    const shown = barsState ? barsState.shown : 1;
    if (!(ui.barSel >= 1 && ui.barSel <= shown)) ui.barSel = 1;
    ui.barTabs.hidden = shown < 2;
    if (shown < 2) ui.barTabs.replaceChildren();
    else if (ui.barTabs.childElementCount !== shown) {
      ui.barTabs.replaceChildren(...Array.from({ length: shown }, (_, i) => {
        const n = i + 1;
        const tab = el('button', { type: 'button', role: 'tab', 'aria-selected': 'false', dataset: { bar: String(n) },
          title: n === 1 ? 'Bar 1: the game’s own line, from these tabs' : `Bar ${n}: Bar 1’s line in another language` },
        barMark(n), `Bar ${n}`);
        tab.addEventListener('click', () => {
          ui.barSel = n;
          ui.barBuilt = 0;
          renderBars();
        });
        return tab;
      }));
    }
    for (const tab of ui.barTabs.children) tab.setAttribute('aria-selected', String(Number(tab.dataset.bar) === ui.barSel));
    const other = shown >= 2 && ui.barSel > 1;
    ui.tabsRow.hidden = other;
    ui.bodyBox.hidden = other;
    ui.barPane.hidden = !other;
    if (other) renderBarPane(ui.barSel);
    clearInterval(ui.barTimer);
    ui.barTimer = other && panelOpen ? setInterval(() => { if (panelOpen) loadBars(); }, 2000) : 0;
  }

  const TRANSLATORS = [
    ['google', 'Google Translate', 'No key needed. As Sluka’s word panel translates; the language a line is in found by Google.'],
    ['deepl', 'DeepL', 'Your own free DeepL API key (500,000 characters a month), at deepl.com/pro-api.'],
    ['microsoft', 'Microsoft Translator', 'Bing’s translator: your own free Azure Translator key (2 million characters a month).'],
  ];

  function renderBarPane(n) {
    const bar = (barsState?.bars || []).find((b) => b.n === n);
    if (!bar) return;
    const keys = barsState.keys || {};
    if (ui.barBuilt !== n) {
      ui.barBuilt = n;
      const name = `bar-${n}-by`;
      ui.barLang = el('select', { class: 'wide', 'aria-label': `Bar ${n}’s language` });
      ui.barLang.addEventListener('change', async () => showBars(await call('bars/set', { n, lang: ui.barLang.value })));
      ui.barBy = {};
      const choices = TRANSLATORS.map(([key, label, about]) => {
        const radio = el('input', { type: 'radio', name, value: key });
        radio.addEventListener('change', async () => showBars(await call('bars/set', { n, translator: key })));
        ui.barBy[key] = radio;
        const row = el('label', { class: 'opt' }, radio, el('span', {}, label, el('span', { class: 's', text: about })));
        if (key === 'google') return row;
        const input = el('input', { type: 'password', class: 'grow', autocomplete: 'off', spellcheck: 'false',
          'aria-label': `${label} key`, placeholder: 'Paste your key' });
        const save = el('button', { type: 'button', class: 'btn', text: 'Save' });
        const forget = el('button', { type: 'button', class: 'btn', text: 'Remove' });
        const note = el('div', { class: 'small keynote' });
        const region = key === 'microsoft'
          ? el('input', { type: 'text', class: 'region', 'aria-label': 'Its region', placeholder: 'region (westeurope…); empty: global' }) : null;
        const send = async (value) => {
          const body = { [key]: value };
          if (region) body.microsoft_region = region.value.trim();
          const got = await call('bars/keys', body);
          input.value = '';
          note.dataset.error = got && got.ok === false ? '1' : '';
          note.textContent = got && got.ok === false ? (got.error || 'The key could not be kept.') : '';
          if (got && got.count) showBars(got);
        };
        save.addEventListener('click', () => send(input.value.trim()));
        input.addEventListener('keydown', (e) => { if (e.key === 'Enter') send(input.value.trim()); });
        forget.addEventListener('click', () => send(''));
        ui[`barKey_${key}`] = { input, note, forget, region };
        return el('div', { class: 'translator' }, row,
          el('div', { class: 'keyrow' }, input, save, forget), region ? el('div', { class: 'keyrow' }, region) : null, note);
      });
      ui.barLast = el('div', { class: 'card lastline' });
      ui.barPane.replaceChildren(
        el('p', { text: `Bar 1’s line, put into another language you learn: the game’s own text is Bar 1’s, as its sources, `
          + 'karaoke and the Anki clip are. Its words are read, coloured and carded in its own language.' }),
        el('div', { class: 'row' }, el('span', { class: 'grow', text: 'Language' }), ui.barLang),
        el('div', { class: 'sec', text: 'Translated by' }),
        ...choices,
        ui.barLast,
        el('p', { class: 'small', text: 'The lines are sent to the translator you choose, one at a time as they come. '
          + 'A key stays on this computer and goes to its own service alone.' }));
    }
    const langs = barsState.langs || [];
    const wanted = [['', 'Choose a language…'], ...langs.map((l) => [l.id, l.name + (l.sluka ? ' (Sluka’s)' : '')])];
    if (bar.lang && !langs.some((l) => l.id === bar.lang)) wanted.push([bar.lang, bar.lang]);
    const seen = [...ui.barLang.options].map((o) => o.value).join('|');
    if (seen !== wanted.map(([v]) => v).join('|')) ui.barLang.replaceChildren(...wanted.map(([value, text]) => el('option', { value, text })));
    if (root.activeElement !== ui.barLang) ui.barLang.value = bar.lang || '';
    for (const [key, radio] of Object.entries(ui.barBy)) radio.checked = bar.translator === key;
    for (const key of ['deepl', 'microsoft']) {
      const k = ui[`barKey_${key}`];
      const there = !!keys[key];
      k.forget.hidden = !there;
      k.input.placeholder = there ? `Key saved (…${keys[`${key}_end`] || ''})` : 'Paste your key';
      k.input.title = there ? 'Paste another key here to change it' : '';
      if (k.region && root.activeElement !== k.region) k.region.value = keys.microsoft_region || '';
      if (!k.note.dataset.error) k.note.textContent = bar.translator === key && !there ? 'No key yet: this bar shows Bar 1’s line as it is.' : '';
    }
    const last = bar.last || {};
    ui.barLast.replaceChildren(el('b', { text: 'Last line' }));
    if (!last.at) ui.barLast.append(el('div', { class: 'small', text: barOn ? 'None yet.' : 'None yet: the floating subtitles are off.' }));
    else if (last.ok) {
      ui.barLast.append(el('div', { text: `${last.from || ''} → ${last.text || ''}` }),
        el('div', { class: 'small', text: last.by ? `${(TRANSLATORS.find(([k]) => k === last.by) || [, last.by])[1]} · ${(last.ms / 1000).toFixed(1)} s · ${ago(last.at)}`
          : `Already in this language · ${ago(last.at)}` }));
    } else {
      ui.barLast.append(el('div', { class: 'bad', text: last.error || 'Not translated.' }),
        el('div', { class: 'small', text: `Shown as it came · ${ago(last.at)}` }));
    }
  }

  /* ------------------------------------------------------------------ the menu */

  let panel = null;
  let panelOpen = false;
  let state = null;
  let version = -1;
  let polling = false;
  let processes = null;
  let ui = {};
  const rows = new Map();

  function openPanel(which = 'game') {
    if (!panel) buildPanel();
    paint(panel);
    paint(ui.karaView);
    panel.hidden = which !== 'game';
    ui.karaView.hidden = which !== 'karaoke';
    if (which === 'game' && panel.parentNode !== views) views.append(panel);
    if (which === 'karaoke' && ui.karaView.parentNode !== views) views.append(ui.karaView);
    panelOpen = true;
    gameButton?.setAttribute('aria-expanded', String(which === 'game'));
    version = -1;
    poll();
    if (which !== 'game') return;
    loadBars();
    loadProcesses();
    // The engine's files, looked at again where something was wrong with them (put back since, say).
    if (!state || !state.engine || state.engine.error) call('games/rescan', {});
    else if (state.mode === 'screen') call('games/ocr-engines', {});
    setTimeout(() => panel.querySelector('.bartabs:not([hidden]) [aria-selected="true"], .tabs [aria-selected="true"]')?.focus({ preventScroll: true }), 0);
  }
  function closePanel() {
    stopListening(true);
    if (!panel) return;
    panel.hidden = true;
    ui.karaView.hidden = true;
    panelOpen = false;
    clearInterval(ui.barTimer);
    gameButton?.setAttribute('aria-expanded', 'false');
    if (ui.pill && ui.pill.parentNode !== ui.pillHome) ui.pillHome?.append(ui.pill);
  }

  async function poll() {
    if (polling) return;
    polling = true;
    try {
      while (panelOpen) {
        const answer = await call('games/state', { since: version, wait: version >= 0 });
        if (!panelOpen) break;
        if (answer && typeof answer.version === 'number') {
          version = answer.version;
          state = answer;
          render();
          showDot(answer);
        } else {
          await new Promise((done) => setTimeout(done, 1500));
        }
      }
    } finally {
      polling = false;
    }
  }

  /** While the menu is closed, the game button's dot says now and then how the game text is doing. */
  async function glance() {
    if (panelOpen || document.visibilityState !== 'visible') return;
    const brief = await call('games/state', { brief: true });
    if (brief && brief.mode) showDot(brief);
    if (brief && typeof brief.karaoke === 'boolean') showKara(brief.karaoke);
    if (brief && typeof brief.social === 'boolean') showSocial(brief.social);
  }

  function tone(s) {
    if (!s || s.mode === 'off') return '';
    if (s.mode === 'game') {
      const game = s.game;
      if (!game) return '';
      if (game.state === 'failed') return 'bad';
      if (game.state === 'attached' && (Array.isArray(s.selected) ? s.selected.length : s.selected)) return 'live';
      if (game.state === 'attaching' || game.state === 'attached') return 'wait';
      return '';
    }
    if (s.mode === 'screen') {
      const sc = s.screen || {};
      const what = sc.target ? sc.target.state : sc.state;
      const status = sc.target ? sc.target.status : sc.status;
      if (what === 'failed') return 'bad';
      if (what === 'watching') return ['behind', 'hidden', 'nopicture', 'loading'].includes(status) ? 'wait' : 'live';
      return what === 'starting' ? 'wait' : '';
    }
    if (s.mode === 'vision') {
      const v = s.vision || {};
      const status = typeof v.status === 'string' ? v.status : v.status?.state;
      if (v.error || status === 'failed' || status === 'nopicture') return 'bad';
      if (!(v.window || v.target)) return '';
      return ['behind', 'hidden', 'picking'].includes(status) ? 'wait' : 'live';
    }
    if (s.mode === 'audio') {
      const au = s.audio || {};
      const status = typeof au.status === 'string' ? au.status : au.status?.state;
      if (status === 'failed') return 'bad';
      if (!au.listening) return '';
      return status === 'starting' ? 'wait' : 'live';
    }
    return 'other';
  }
  function showDot(s) {
    if (!dot) return;
    const t = tone(s);
    if (t) dot.dataset.tone = t;
    else delete dot.dataset.tone;
    const label = { live: { screen: 'reading the screen', vision: 'Sluka Vision' }[s.mode] || 'reading a game', wait: 'waiting',
      bad: 'needs a look', other: 'from the clipboard' }[t];
    gameButton.title = `Game text${label ? `: ${label}` : ''}`;
    const st = gameButton.querySelector('.st');
    if (st) st.textContent = { live: 'reading', wait: 'waiting', bad: 'needs a look', other: 'clipboard' }[t]
      || (s.mode === 'off' ? 'off' : '');
  }

  async function loadProcesses() {
    if (!ui.procs) return;
    ui.procs.disabled = true;
    const answer = await call('games/processes', {});
    processes = answer && answer.processes ? answer.processes : [];
    const keep = ui.procs.value;
    ui.procs.replaceChildren(el('option', { value: '', text: processes.length ? 'Choose the game…' : 'No program with a window found' }));
    for (const p of processes) {
      const kind = p.bits ? ` · ${p.bits}-bit` : '';
      const mark = p.current ? '● ' : p.known ? '★ ' : '';
      const title = p.title && p.title !== p.exe ? `${p.title} — ${p.exe}` : p.exe;
      ui.procs.append(el('option', { value: String(p.pid), text: `${mark}${title}${kind}` }));
    }
    if (keep && processes.some((p) => String(p.pid) === keep)) ui.procs.value = keep;
    else {
      const first = processes.find((p) => p.current) || processes.find((p) => p.known);
      if (first) ui.procs.value = String(first.pid);
    }
    ui.procs.disabled = false;
    ui.hook.disabled = !ui.procs.value;
    audioProcesses();
  }

  /** The Audio tab's programs: the same list, the game listened to (or the game hooked) chosen. */
  function audioProcesses() {
    const A = ui.audio;
    if (!A) return;
    const keep = A.procs.value;
    const list = processes || [];
    A.procs.replaceChildren(el('option', { value: '', text: list.length ? 'Choose the game…' : 'No program with a window found' }));
    for (const p of list) {
      const title = p.title && p.title !== p.exe ? `${p.title} — ${p.exe}` : p.exe;
      A.procs.append(el('option', { value: String(p.pid), text: `${p.current ? '● ' : ''}${title}` }));
    }
    const wanted = String(state?.audio?.target?.pid || '');
    const has = (pid) => pid && list.some((p) => String(p.pid) === pid);
    if (has(keep)) A.procs.value = keep;
    else if (has(wanted)) A.procs.value = wanted;
    else {
      const first = list.find((p) => p.current) || list.find((p) => p.known);
      if (first) A.procs.value = String(first.pid);
    }
    A.listen.disabled = !A.procs.value;
  }

  function option(label, note, key) {
    const box = el('input', { type: 'checkbox' });
    box.addEventListener('change', () => call('games/settings', { settings: { [key]: box.checked } }));
    (ui.opts[key] ||= []).push(box);
    return el('label', { class: 'opt' }, box, el('span', {}, label, note ? el('small', { text: note }) : null));
  }
  const NUMBERS = new Set(['flush_ms', 'codepage', 'clip_most', 'ocr_interval_ms']);
  function chooser(label, note, key, choices, select = el('select', {})) {
    for (const [value, text] of choices) select.append(el('option', { value: String(value), text }));
    select.addEventListener('change', () => {
      const value = NUMBERS.has(key) ? Number(select.value) : select.value;
      call('games/settings', { settings: { [key]: value } });
    });
    (ui.opts[key] ||= []).push(select);
    return el('div', { class: 'field' }, el('span', {}, label, note ? el('small', { text: note }) : null), select);
  }

  /**
   * Line translation, in the Game, Screen and Clipboard tabs: the game's lines put into a language of Sluka's for the
   * floating subtitles, game by game (linetrans.py).  One of these in each of the three tabs.
   */
  function translateBlock() {
    const x = {};
    x.box = el('input', { type: 'checkbox' });
    x.name = el('span', {});
    x.lang = el('select', { 'aria-label': 'Translate into' });
    x.note = el('small', {});
    x.status = el('div', { class: 'small xlate-status', hidden: true });
    const chosen = () => x.lang.value || '';
    x.box.addEventListener('change', () => call('games/translate-game', { lang: x.box.checked ? chosen() : '' }));
    x.lang.addEventListener('change', () => {
      if (x.box.checked) call('games/translate-game', { lang: chosen() });
      else call('games/settings', { settings: { translate_lang: chosen() } });
    });
    x.root = el('div', { class: 'xlate' },
      el('div', { class: 'sec', text: 'Translate' }),
      el('label', { class: 'opt' }, x.box, el('span', {}, x.name, x.note)),
      el('div', { class: 'field' }, el('span', { text: 'Into' }), x.lang),
      x.status);
    (ui.xlate ||= []).push(x);
    return x.root;
  }

  function renderTranslate(s) {
    const t = s.translate || {};
    const langs = t.langs || [];
    const key = JSON.stringify(langs.map((l) => [l.id, l.name, l.sluka]));
    const wanted = t.chosen || s.settings?.translate_lang || (langs.find((l) => l.sluka) || langs[0] || {}).id || '';
    const none = { game: 'Hook a game first: each game is translated or not, as you choose.',
      screen: 'Select a game’s text box first: each game is translated or not, as you choose.',
      clipboard: 'With the game in front: each game is translated or not, as you choose.' }[s.mode] || '';
    for (const x of ui.xlate || []) {
      if (x.key !== key) {
        x.key = key;
        x.lang.replaceChildren(...langs.map((l) => el('option', { value: l.id, text: l.sluka ? `${l.name} (Sluka’s language)` : l.name })));
      }
      if (root.activeElement !== x.lang && langs.some((l) => l.id === wanted)) x.lang.value = wanted;
      const game = t.game || '';
      x.box.disabled = !game || !langs.length;
      x.lang.disabled = !langs.length;
      if (root.activeElement !== x.box) x.box.checked = !!game && !!t.lang;
      x.name.textContent = game ? `Translate ${game}’s lines` : 'Translate a game’s lines';
      x.note.textContent = !langs.length ? 'Sluka has no language set yet.'
        : !game ? none
          : 'Into the language you learn, by Google Translate: the floating subtitles show the translation alone. '
            + 'The lines are sent to Google.';
      const last = t.last || {};
      const failed = t.lang && last.at && !last.ok;
      x.status.hidden = !failed;
      x.status.textContent = failed ? `The last line could not be translated (${last.error || 'no translation'}): it was shown as it came.` : '';
    }
  }

  function buildPanel() {
    ui = { opts: {} };
    const tabs = el('div', { class: 'tabs', role: 'tablist', 'aria-label': 'Where the lines come from' });
    ui.tabs = {};
    for (const [mode, label] of [['game', 'Game'], ['screen', 'Screen'], ['clipboard', 'Clipboard'], ['audio', 'Audio'], ['vision', 'Sluka Vision'], ['off', 'Off']]) {
      const tab = el('button', { type: 'button', role: 'tab', 'aria-selected': 'false', text: label, dataset: { mode } });
      tab.addEventListener('click', async () => {
        if (state) {
          state.mode = mode;
          render();
        }
        await call('games/mode', { mode });
        if (mode === 'screen') call('games/ocr-engines', {});
        if (mode === 'vision') call('games/vision-engines', {});
        if (mode === 'audio') loadProcesses();
      });
      ui.tabs[mode] = tab;
      tabs.append(tab);
    }

    // ---- a game
    ui.engineError = el('div', { class: 'err' });
    ui.noEngine = el('div', {},
      el('p', {}, 'Sluka reads a game’s text with its own engine: ', el('b', { text: 'LunaHook' }),
        ', the open-source text hooker inside LunaTranslator (GPL-3.0, by HIllya51), which comes in Sluka Desktop’s engine folder.'),
      ui.engineError,
      el('div', { class: 'row' }, el('button', { type: 'button', class: 'btn', text: 'Look again', onclick: () => call('games/rescan', {}) })),
      el('p', { class: 'small', text: 'A text hooker reaches into games, so antivirus programs sometimes take it for a threat. If Windows '
        + 'Security removed or blocked one of the engine’s files, allow it in its Protection history (or add the engine folder to its '
        + 'exclusions) and unpack Sluka Desktop’s zip again. Meanwhile, the Clipboard tab takes the lines LunaTranslator or '
        + 'Textractor read (set them to copy each line).' }));

    ui.procs = el('select', { class: 'grow', 'aria-label': 'The game' });
    ui.procs.addEventListener('change', () => { ui.hook.disabled = !ui.procs.value; });
    const hook = async (pid, elevate = false) => {
      if (!pid) return;
      const answer = await call('games/attach', elevate ? { pid, elevate: true } : { pid });
      ui.attachError.hidden = !!answer.ok;
      ui.attachError.textContent = answer.ok ? '' : answer.error || 'The game could not be hooked.';
      ui.adminPid = !answer.ok && answer.admin ? pid : 0;
      ui.adminRow.hidden = !ui.adminPid;
    };
    ui.hook = el('button', { type: 'button', class: 'btn primary', text: 'Hook', disabled: true,
      onclick: () => hook(Number(ui.procs.value)) });
    ui.attachError = el('div', { class: 'err', hidden: true });
    ui.adminPid = 0;
    ui.adminRow = el('div', { class: 'row', hidden: true },
      el('button', { type: 'button', class: 'btn primary', text: 'Hook as administrator', title: 'Windows asks you first',
        onclick: () => hook(ui.adminPid || state?.game?.pid || 0, true) }));
    ui.pick = el('button', { type: 'button', class: 'btn quiet', text: 'Or click on the game’s window',
      onclick: () => (state?.picking ? call('games/cancel-pick', {}) : call('games/pick', { seconds: 10 })) });
    ui.chooser = el('div', {},
      el('div', { class: 'row' }, ui.procs,
        el('button', { type: 'button', class: 'icon', title: 'Look for programs again', 'aria-label': 'Look for programs again',
          html: AGAIN, onclick: loadProcesses }),
        ui.hook),
      el('div', { class: 'row' }, ui.pick),
      ui.attachError, ui.adminRow);

    ui.gameName = el('div', { class: 'name' });
    ui.gameHow = el('div', { class: 'how' });
    ui.autoBox = el('input', { type: 'checkbox' });
    ui.autoBox.addEventListener('change', () => call('games/auto', { on: ui.autoBox.checked }));
    ui.pcBox = el('input', { type: 'checkbox' });
    ui.pcBox.addEventListener('change', () => call('games/pchooks', { on: ui.pcBox.checked }));
    ui.gameCard = el('div', { class: 'card' },
      el('div', { class: 'state' },
        el('div', { class: 'what' }, ui.gameName, ui.gameHow),
        el('button', { type: 'button', class: 'btn', text: 'Let go', onclick: () => call('games/detach', {}) })),
      el('label', { class: 'opt' }, ui.autoBox, el('span', { text: 'Hook this game by itself when it starts' })),
      el('label', { class: 'opt' }, ui.pcBox, el('span', {}, 'Read Windows’ text functions too',
        el('small', { text: 'For a game whose engine is not found: more threads to choose from' }))));

    ui.threads = el('ol', { class: 'threads', role: 'listbox', 'aria-label': 'Text threads', 'aria-multiselectable': 'true' });
    ui.threadsHint = el('div', { class: 'hint' });
    ui.code = el('input', { type: 'text', class: 'grow code', placeholder: 'Hook code, e.g. HS-4@1234:game.exe', 'aria-label': 'Hook code',
      spellcheck: 'false', autocomplete: 'off' });
    ui.codeError = el('div', { class: 'err', hidden: true });
    const addCode = async () => {
      const answer = await call('games/hookcode', { code: ui.code.value });
      ui.codeError.hidden = !!answer.ok;
      ui.codeError.textContent = answer.ok ? '' : answer.error || 'The hook code was not taken.';
      if (answer.ok) ui.code.value = '';
    };
    ui.code.addEventListener('keydown', (e) => { if (e.key === 'Enter') addCode(); });
    ui.threadsBlock = el('div', {},
      el('div', { class: 'head' }, el('h3', { text: 'Text threads' }),
        ui.forget = el('button', { type: 'button', class: 'btn quiet', text: 'Forget this game', onclick: () => call('games/forget', {}) })),
      el('p', { class: 'small', text: 'Click the thread that shows the game’s lines: they go to the floating subtitles. Tick more than '
        + 'one to have them together (a name and its line).' }),
      ui.threads, ui.threadsHint,
      el('div', { class: 'row' }, ui.code, el('button', { type: 'button', class: 'btn', text: 'Add', onclick: addCode })),
      ui.codeError);
    // Where it can be seen: the lines read from the game, on the clipboard too, for any other program that reads it.
    ui.copyRow = option('Copy each line to the clipboard too', 'For other programs that read it (a dictionary, Anki…)', 'copy');

    ui.engineInfo = el('div', { class: 'small' });
    const settings = el('details', { class: 'more' }, el('summary', { text: 'Text settings' }),
      chooser('Wait for the rest of a line', 'A line is sent once the game is quiet this long', 'flush_ms',
        [[50, '0.05 s'], [100, '0.1 s'], [200, '0.2 s'], [300, '0.3 s'], [500, '0.5 s'], [800, '0.8 s'], [1200, '1.2 s'], [2000, '2 s']]),
      chooser('The game’s text is in', 'For a game whose text is not Unicode', 'codepage', CODEPAGES),
      chooser('Letters sent more than once', 'Some engines draw each letter 2–4 times', 'repeats',
        [['auto', 'Undo by itself'], ['off', 'Leave them'], ['2', 'Each sent twice'], ['3', 'Each sent 3 times'], ['4', 'Each sent 4 times']]),
      option('Join the lines the game breaks', 'Where the text box ends, as in SiglusEngine', 'join'),
      option('Take out the game’s layout codes', '[r], {w}, <color>, \\C[2] …', 'codes'),
      option('Pick the dialogue by itself', 'Where no thread is picked yet; a click changes it', 'auto_pick'),
      option('Hook games used before when they start', 'The games marked ★ in the list', 'auto_hook'),
      el('div', { class: 'head' }, el('h3', { text: 'Engine' })),
      ui.engineInfo);
    ui.logs = [el('pre', { class: 'log' }), el('pre', { class: 'log' })];
    const logBlock = el('details', { class: 'more' }, el('summary', { text: 'What the engine says' }), ui.logs[0]);

    ui.engineOk = el('div', {}, ui.chooser, ui.gameCard, ui.threadsBlock, ui.copyRow, translateBlock());
    const gamePane = el('div', { dataset: { pane: 'game' } }, ui.noEngine, ui.engineOk, settings, logBlock);

    // ---- the screen: a box of a game's window, read off the screen (OCR)
    ui.readers = el('select', { class: 'wide', 'aria-label': 'Read with' });
    const readerField = chooser('Read with', '', 'ocr_engine', READERS, ui.readers);
    ui.readerNote = el('div', { class: 'note' });
    ui.screenError = el('div', { class: 'err', hidden: true });
    ui.selectBox = el('button', { type: 'button', class: 'btn primary', text: 'Select the text box',
      onclick: async () => {
        if (state?.screen?.selecting) {
          call('games/ocr-cancel', {});
          return;
        }
        const answer = await call('games/ocr-select', {});
        ui.selectError = answer.ok ? '' : answer.error || 'The box could not be dragged.';
        render();
      } });
    ui.selectError = '';
    ui.boxName = el('div', { class: 'name' });
    ui.boxHow = el('div', { class: 'how' });
    ui.boxText = el('div', { class: 'read' });
    ui.boxWhen = el('div', { class: 'small' });
    ui.readNow = el('button', { type: 'button', class: 'btn', text: 'Read now', onclick: () => call('games/ocr-once', {}) });
    ui.stopStart = el('button', { type: 'button', class: 'btn', text: 'Stop',
      onclick: () => call(['starting', 'watching'].includes(state?.screen?.target?.state) ? 'games/ocr-stop' : 'games/ocr-start', {}) });
    ui.forgetBox = el('button', { type: 'button', class: 'btn quiet', text: 'Forget this box', onclick: () => call('games/ocr-forget', {}) });
    ui.boxCard = el('div', { class: 'card' },
      el('div', { class: 'boxstate' }, el('div', { class: 'what' }, ui.boxName, ui.boxHow)),
      ui.boxText, ui.boxWhen,
      el('div', { class: 'row' }, ui.readNow, ui.stopStart, el('span', { class: 'grow' }), ui.forgetBox));
    ui.screenHint = el('p', { class: 'small' });
    ui.intervalField = chooser('How often', 'Read where the text has changed', 'ocr_interval_ms',
      [[500, '0.5 s'], [1000, '1 s'], [1500, '1.5 s'], [2000, '2 s'], [3000, '3 s'], [5000, '5 s']]);
    ui.langs = el('select', {});
    ui.langField = chooser('Windows’ OCR reads', 'A language Windows has the OCR of', 'ocr_lang', [], ui.langs);
    const screenSettings = el('details', { class: 'more' }, el('summary', { text: 'Reading settings' }),
      chooser('When to read', '', 'ocr_mode',
        [['auto', 'As the text changes'], ['interval', 'Every few seconds'], ['trigger', 'After a click or a key']]),
      ui.intervalField,
      chooser('The text is written', 'Vertical text is read in columns, right to left', 'ocr_vertical',
        [['auto', 'Either way'], ['h', 'Across'], ['v', 'Down (vertical)']]),
      option('Leave out furigana', 'The small kana over a word that tell how it is read', 'ocr_furigana'),
      option('Read only while the game is in front', 'Not what another program shows over it', 'ocr_front'),
      chooser('What is read', 'The game’s own window: Sluka’s windows show in screenshots and recordings (not every game gives a '
        + 'picture of its own window)', 'ocr_capture',
        [['screen', 'What the screen shows'], ['window', 'The game’s own window']]),
      option('Show Sluka in screenshots and recordings', 'For a stream: Sluka’s windows stay in them while the screen is '
        + 'read too. Keep them off the box, or their words are read back', 'ocr_in_pictures'),
      ui.langField);
    const screenLog = el('details', { class: 'more' }, el('summary', { text: 'What the screen reader says' }), ui.logs[1]);
    // The keys: pressed in the game, they do what the buttons here do.
    ui.keyButtons = {};
    ui.keyClears = {};
    ui.keysNote = el('div', { class: 'note' });
    ui.keysError = '';
    ui.listeningFor = '';
    const keyRows = KEY_ACTIONS.map(([action, label]) => {
      const button = el('button', { type: 'button', class: 'key none', text: 'Set a key', 'aria-label': `Key: ${label}`,
        onclick: () => (ui.listeningFor === action ? stopListening(true) : startListening(action)) });
      const clear = el('button', { type: 'button', class: 'x', text: '×', title: 'No key', 'aria-label': `No key for ${label}`,
        onclick: async () => {
          stopListening(false);
          const answer = await call('games/ocr-key', { action, clear: true });
          ui.keysError = answer.ok ? '' : answer.error || '';
          render();
          button.focus();  // (this button is hidden now: the keyboard stays in the menu)
        } });
      ui.keyButtons[action] = button;
      ui.keyClears[action] = clear;
      return el('div', { class: 'keyrow' }, el('span', { text: label }), button, clear);
    });
    const keysBlock = el('div', { class: 'keys' },
      el('div', { class: 'keyshead', text: 'Keys' },
        el('small', { text: 'In any program — the game too — while this tab is chosen. Click a key’s box, then press the keys.' })),
      ...keyRows, ui.keysNote);
    const screenPane = el('div', { dataset: { pane: 'screen' } },
      el('p', { text: 'Sluka reads the text in a box of the game’s window off the screen (OCR): for a game whose text no hook '
        + 'reads — an emulator’s, a browser’s, a film’s subtitles.' }),
      readerField, ui.readerNote,
      el('div', { class: 'row' }, ui.selectBox),
      el('p', { class: 'small', text: 'Drag a box over where the game writes its text: the window under it is read, and the box is '
        + 'kept for that game. Right-click, or click without dragging, to stop.' }),
      ui.screenError, ui.boxCard, keysBlock,
      option('Copy each text read to the clipboard too', 'For other programs that read it', 'copy'),
      option('Join the box’s lines into one', '', 'join'),
      translateBlock(),
      screenSettings, ui.screenHint, screenLog);

    // ---- the clipboard
    ui.clipState = el('div', { class: 'how' });
    const clipPane = el('div', { dataset: { pane: 'clipboard' } },
      el('p', { text: 'Every text copied in another program goes to the floating subtitles: set LunaTranslator or Textractor to copy '
        + 'what it reads (or copy a line yourself).' }),
      el('div', { class: 'card' }, ui.clipState),
      option('Not what is copied in Sluka’s own windows', '', 'skip_own'),
      chooser('Longest text taken', 'Longer is a page, not a line', 'clip_most',
        [[300, '300 letters'], [1000, '1000 letters'], [4000, '4000 letters']]),
      translateBlock());

    // ---- Sluka Vision: the game's whole window read, its words laid over it where they sit (as YomiNinja does)
    ui.visionReaders = el('select', { class: 'wide', 'aria-label': 'Sluka Vision reads with' });
    const visionReaderField = chooser('Read with', '', 'vision_engine', VISION_READERS, ui.visionReaders);
    ui.visionReaderNote = el('div', { class: 'note' });
    ui.visionError = el('div', { class: 'err', hidden: true });
    ui.visionStart = el('p', { class: 'start' });
    ui.visionPick = el('button', { type: 'button', class: 'btn',
      onclick: async () => {
        const answer = await call('games/vision-pick', {});
        ui.visionPickError = answer.ok ? '' : answer.error || 'The window could not be chosen.';
        render();
      } });
    ui.visionPickError = '';
    ui.visionName = el('div', { class: 'name' });
    ui.visionHow = el('div', { class: 'how' });
    ui.visionText = el('div', { class: 'read' });
    ui.visionWhen = el('div', { class: 'small' });
    ui.visionRead = el('button', { type: 'button', class: 'btn primary', text: 'Read again', onclick: () => call('games/vision-read', {}) });
    ui.visionClear = el('button', { type: 'button', class: 'btn', text: 'Put away', title: 'Put the words away (they come back at the next read)',
      onclick: () => call('games/vision-clear', {}) });
    ui.visionForget = el('button', { type: 'button', class: 'btn quiet', text: 'Forget this window', onclick: () => call('games/vision-forget', {}) });
    // The game stopped where it is, to read it at leisure (as its keys do): paused, or only its picture kept.
    ui.visionPause = el('button', { type: 'button', class: 'btn', text: 'Pause the game',
      title: 'The game paused where it is, its picture kept over it; again: it goes on',
      onclick: async () => {
        const answer = await call('games/vision-freeze', { mode: 'pause' });
        if (answer && answer.ok === false) ui.visionPickError = answer.error || '';
        render();
      } });
    ui.visionFreeze = el('button', { type: 'button', class: 'btn', text: 'Freeze the picture',
      title: 'Only the game’s picture kept over it, the game going on behind it; again: let go',
      onclick: async () => {
        const answer = await call('games/vision-freeze', { mode: 'picture' });
        if (answer && answer.ok === false) ui.visionPickError = answer.error || '';
        render();
      } });
    ui.visionCard = el('div', { class: 'card' },
      el('div', { class: 'boxstate' }, el('div', { class: 'what' }, ui.visionName, ui.visionHow)),
      ui.visionText, ui.visionWhen,
      el('div', { class: 'row' }, ui.visionRead, ui.visionClear, el('span', { class: 'grow' }), ui.visionForget),
      el('div', { class: 'row' }, ui.visionPause, ui.visionFreeze));
    const visionKeyRows = VISION_KEYS.map(([action, label]) => {
      const id = `vision:${action}`;
      const button = el('button', { type: 'button', class: 'key none', text: 'Set a key', 'aria-label': `Key: ${label}`,
        onclick: () => (ui.listeningFor === id ? stopListening(true) : startListening(id)) });
      const clear = el('button', { type: 'button', class: 'x', text: '×', title: 'No key', 'aria-label': `No key for ${label}`,
        onclick: async () => {
          stopListening(false);
          const answer = await call('games/vision-key', { action, clear: true });
          ui.visionKeysError = answer.ok ? '' : answer.error || '';
          render();
          button.focus();
        } });
      ui.keyButtons[id] = button;
      ui.keyClears[id] = clear;
      return el('div', { class: 'keyrow' }, el('span', { text: label }), button, clear);
    });
    ui.visionKeysNote = el('div', { class: 'note' });
    ui.visionKeysError = '';
    const visionKeys = el('div', { class: 'keys' },
      el('div', { class: 'keyshead', text: 'Keys' },
        el('small', { text: 'In any program — the game too — while this tab is chosen. Click a key’s box, then press the keys.' })),
      ...visionKeyRows, ui.visionKeysNote);
    const visionSettings = el('details', { class: 'more' }, el('summary', { text: 'Sluka Vision settings' }),
      option('Leave the furigana out', 'The small kana over a word that tell how it is read', 'vision_furigana'),
      chooser('What Sluka Vision reads', 'The game’s own window: its words show in screenshots and recordings (not every game '
        + 'gives a picture of its own window)', 'vision_capture',
        [['screen', 'What the screen shows'], ['window', 'The game’s own window']]));
    ui.visionHint = el('p', { class: 'small' });
    const visionLog = el('details', { class: 'more' }, el('summary', { text: 'What the screen reader says' }), ui.logs[2] = el('pre', { class: 'log' }));
    const visionPane = el('div', { dataset: { pane: 'vision' } },
      el('p', { text: 'Sluka reads the game’s whole window and lays its words over the game where they sit, as YomiNinja does: each '
        + 'word you are learning is underlined in its level’s colour — point at one for its card, click it for its panel. The '
        + 'floating subtitles rest meanwhile.' }),
      visionReaderField, ui.visionReaderNote,
      ui.visionStart,
      el('div', { class: 'row' }, ui.visionPick),
      ui.visionError, ui.visionCard,
      option('Read again by itself as the window changes', 'Once what it shows has changed and settled; its key reads at once too', 'vision_auto'),
      visionKeys, visionSettings, ui.visionHint, visionLog);

    // ---- audio subtitles (speech.py): what the game's characters say, heard
    const A = ui.audio = { rows: {}, confirm: '', timer: 0, listenError: '', rowErrors: {}, langKey: '' };
    A.notHere = el('div', { class: 'card', hidden: true },
      el('b', { text: 'Audio subtitles need Windows' }),
      el('p', { class: 'small', text: 'Windows 10 (version 2004) or later hands a program the sound of one other program, which is what '
        + 'Sluka listens to. Here, the other tabs take a game’s lines.' }));
    A.procs = el('select', { class: 'grow', 'aria-label': 'The game to listen to' });
    A.procs.addEventListener('change', () => { A.listen.disabled = !A.procs.value; });
    const audioListen = async (pid) => {
      if (!pid) return;
      A.listenError = '';
      const answer = await call('games/audio-listen', { pid });
      A.listenError = answer.ok ? '' : answer.error || 'Sluka could not listen to it.';
      render();
    };
    A.listen = el('button', { type: 'button', class: 'btn primary', text: 'Listen', disabled: true,
      onclick: () => audioListen(Number(A.procs.value)) });
    A.pick = el('button', { type: 'button', class: 'btn quiet', text: 'Or click on the game’s window',
      onclick: () => call('games/audio-pick', { seconds: 10 }) });
    A.error = el('div', { class: 'err', hidden: true });
    A.chooser = el('div', {},
      el('div', { class: 'row' }, A.procs,
        el('button', { type: 'button', class: 'icon', title: 'Look for programs again', 'aria-label': 'Look for programs again',
          html: AGAIN, onclick: loadProcesses }),
        A.listen),
      el('div', { class: 'row' }, A.pick));
    A.name = el('div', { class: 'name' });
    A.how = el('div', { class: 'how' });
    A.stop = el('button', { type: 'button', class: 'btn', text: 'Stop', onclick: () => call('games/audio-stop', {}) });
    A.again = el('button', { type: 'button', class: 'btn primary', text: 'Listen again',
      onclick: () => audioListen(Number(state?.audio?.target?.pid || 0)) });
    A.heard = el('div', { class: 'read none' });
    A.when = el('div', { class: 'small' });
    A.card = el('div', { class: 'card', hidden: true },
      el('div', { class: 'boxstate' }, el('div', { class: 'what' }, A.name, A.how), A.stop, A.again),
      A.heard, A.when);
    A.setup = el('p', { class: 'note', hidden: true });
    A.cards = el('div', { class: 'small' });
    A.needs = el('div', { class: 'needs' },
      el('b', { text: 'Before you download: what audio subtitles need' }),
      el('ul', {},
        el('li', { text: 'Windows 10 (version 2004) or later, 64-bit, with the game’s sound coming out of Windows as usual.' }),
        el('li', {}, el('b', { text: 'With an NVIDIA graphics card' }), ' (GeForce GTX 10-series or newer — a GTX 1660 is plenty — '
          + 'and a driver from 2023 or later): the NVIDIA engine and the General model keep up with any game. They take about '
          + '1.5 GB of the card’s memory, which the game needs too: where a game fills it, choose Small.'),
        el('li', {}, el('b', { text: 'Without one' }), ', the processor engine: a recent processor with 4 cores or more and 8 GB '
          + 'of memory runs Small well, and the General model may fall seconds behind there. On an older or weaker PC, Base or Tiny.'),
        el('li', { text: 'Disk space: 4 MB for the processor engine or 460 MB for the NVIDIA one, and 32 to 574 MB for each model.' }),
        el('li', { text: 'A line shows about 1 to 3 seconds after it is said (more on the processor alone). Speech over loud music, '
          + 'shouting, or several voices at once is heard less well, and every model mishears at times: where a line looks '
          + 'wrong, trust your ears.' })),
      A.cards);
    A.testButton = el('button', { type: 'button', class: 'btn', text: 'Test my PC',
      onclick: async () => {
        const answer = await call('games/audio-test', {});
        A.testError = answer && answer.ok === false ? answer.error || 'It could not be tested.' : '';
        render();
      } });
    A.testText = el('div', { class: 'small' });
    A.testApply = el('button', { type: 'button', class: 'btn primary', text: 'Use what fits', hidden: true,
      onclick: () => call('games/settings', { settings: { audio_window: A.testApply.dataset.window } }) });
    A.test = el('div', { class: 'dl' },
      el('div', { class: 'dlhead' }, el('b', { text: 'How quick is this PC?' })),
      el('div', { class: 'about', text: 'Runs whisper.cpp’s own benchmark with the engine and model chosen (a minute on a '
        + 'graphics card, more on the processor), and says what keeps up here.' }),
      A.testText, el('div', { class: 'row' }, A.testButton, A.testApply));
    A.engines = el('div', {});
    A.models = el('div', {});
    A.modelNote = el('p', { class: 'note', hidden: true });
    A.used = el('div', { class: 'small grow' });
    A.removeAll = el('button', { type: 'button', class: 'btn', text: 'Remove everything',
      onclick: () => audioConfirm('all', () => call('games/audio-remove-all', {})) });
    A.lang = el('select', { class: 'wide', 'aria-label': 'Language listened for' });
    A.lang.addEventListener('change', () => call('games/settings', { settings: { audio_lang: A.lang.value } }));
    const audioSettings = el('details', { class: 'more' }, el('summary', { text: 'Audio settings' }),
      el('div', { class: 'field' }, el('span', {}, 'Language listened for',
        el('small', { text: 'Sluka’s language: the one you are reading in Sluka now' })), A.lang),
      chooser('Speech engine', 'Automatic: the NVIDIA one where there is an NVIDIA card', 'audio_engine',
        [['auto', 'Automatic'], ['nvidia', 'The NVIDIA graphics card'], ['cpu', 'The processor']]),
      el('div', { class: 'sec', text: 'Line timing' }),
      chooser('A line ends after a pause of', 'Longer keeps a sentence said with breaths in it together; shorter shows lines sooner',
        'audio_pause', [['0.45', '0.45 s (quickest)'], ['0.7', '0.7 s'], ['0.9', '0.9 s'], ['1.2', '1.2 s'], ['1.5', '1.5 s (slow speech)']]),
      chooser('Longest line', 'Speech that goes on without a pause is cut where it is quietest', 'audio_longest',
        [['6', '6 s'], ['10', '10 s'], ['15', '15 s']]),
      chooser('Window each line is heard in', '30 s: Whisper’s own, the most accurate. 15 or 5 s: quicker, for a slower PC, '
        + 'but a large model can miss words ("Test my PC" says which keeps up)', 'audio_window',
        [['30', '30 s (most accurate)'], ['15', '15 s'], ['5', '5 s (quickest)']]),
      option('Join the pieces of a sentence', 'A piece said right after a line that did not end a sentence (。！？) is added to it', 'audio_join'),
      chooser('Skip a line that comes later than', 'Where the engine cannot keep up', 'audio_behind',
        [['10', '10 s'], ['20', '20 s'], ['60', '60 s']]));
    A.licences = el('ul', { class: 'small' });
    const audioLegal = el('details', { class: 'more' }, el('summary', { text: 'Licences, and where each comes from' }),
      el('p', { class: 'small', text: 'None of these comes with Sluka Desktop. Each is downloaded only when you ask, from its '
        + 'publisher’s own page, and checked against the checksum its publisher gives before it is used. Remove takes one away '
        + 'again, Remove everything all of them — and uninstalling Sluka Desktop takes them away too.' }),
      A.licences,
      el('p', { class: 'small', text: 'The NVIDIA engine has NVIDIA’s CUDA libraries in it, as whisper.cpp releases it: NVIDIA’s '
        + 'CUDA licence lets them go with the programs that use them. Kotoba-Whisper was trained on ReazonSpeech, Japanese '
        + 'broadcast speech, whose own terms keep that data to information analysis (article 30-4 of Japan’s copyright law); '
        + 'Kotoba Technologies publish the model itself under the Apache 2.0 licence.' }),
      el('p', { class: 'small', text: 'The game’s sound is heard on this computer only: none of it is written to disk or sent '
        + 'anywhere. What is heard goes to the floating subtitles, as a game’s text does.' }));
    A.log = el('pre', { class: 'log' });
    ui.logs.push(A.log);
    const audioLog = el('details', { class: 'more' }, el('summary', { text: 'What Sluka says' }), A.log);
    A.main = el('div', {},
      A.setup, A.chooser, A.error, A.card,
      A.needs,
      el('div', { class: 'sec', text: 'Speech engine' }), A.engines,
      el('div', { class: 'sec', text: 'Models' }), A.modelNote, A.models,
      el('div', { class: 'sec', text: 'This PC' }), A.test,
      el('div', { class: 'row' }, A.used, A.removeAll),
      audioSettings, audioLegal, audioLog);
    const audioPane = el('div', { dataset: { pane: 'audio' } },
      el('p', { text: 'Sluka listens to the game’s own sound and writes down what its characters say, as lines for the floating '
        + 'subtitles — offline, on this computer. For games whose lines are spoken but not written, or written too quickly to read.' }),
      A.notHere, A.main);

    const offPane = el('div', { dataset: { pane: 'off' } },
      el('p', { text: 'Sluka takes no text from games or other programs. The floating subtitles still show what is sent to their '
        + 'address (see the README).' }));

    ui.panes = { game: gamePane, screen: screenPane, clipboard: clipPane, audio: audioPane, vision: visionPane, off: offPane };
    ui.pill = el('span', { class: 'pill' });
    ui.lastText = el('span', { class: 'txt' });
    ui.lastWhen = el('span', {});
    ui.footer = el('footer', {}, ui.lastWhen, ui.lastText);
    // ---- karaoke (karaoke.py): its own menu, in the side panel ("More karaoke options")
    ui.karaState = el('div', { class: 'how' });
    ui.karaLines = el('div', { class: 'small' });
    ui.karaModel = el('p', { class: 'note', hidden: true });
    ui.karaReset = el('button', { type: 'button', class: 'btn', text: 'Start the pace again',
      onclick: async () => {
        const answer = await call('games/karaoke-reset', {});
        ui.karaResetNote.textContent = answer && answer.ok
          ? (answer.game ? `${answer.game}’s pace starts again from its next line.` : 'Every game’s pace starts again.') : '';
      } });
    ui.karaResetNote = el('span', { class: 'small' });
    ui.karaView = el('section', { class: 'panel theme kara-view', role: 'region', 'aria-label': 'Karaoke', hidden: true },
      el('p', { text: 'The words of a line on the floating subtitles lit as the game’s voice says them, live: a line over the '
        + 'words said, a ring around the one being said. Nothing to download: each syllable the voice says is a beat Sluka '
        + 'hears in the game’s own sound.' }),
      option('Light the words as the voice says them', 'For the Game, Screen and Clipboard tabs of Game text', 'karaoke'),
      el('div', { class: 'card' }, ui.karaState, ui.karaLines),
      el('div', { class: 'sec', text: 'Pace' }),
      el('p', { class: 'small', text: 'How many beats a game’s lines take, against how many syllables they have, tunes the pace '
        + 'for its next lines; a pause after a phrase puts the light right where the speaker breathes.' }),
      el('div', { class: 'row' }, ui.karaReset, ui.karaResetNote),
      el('div', { class: 'sec', text: 'Speech model' }),
      option('Check the pace with the speech model', 'After each line, the model hears whether the voice said it, so that '
        + 'only lines said as shown tune the pace. It runs after the line, so it never slows the light', 'karaoke_check'),
      ui.karaModel);

    ui.pillHome = el('h2', {}, 'Game text', ui.pill);
    // (0.22.0) With more than one bar: a tab for each above the sources' tabs, Bar 1's being these; the others' a pane each.
    ui.barTabs = el('div', { class: 'bartabs', role: 'tablist', 'aria-label': 'Which bar', hidden: true });
    ui.barPane = el('div', { class: 'body barpane', role: 'tabpanel', hidden: true });
    ui.barSel = 1;
    ui.tabsRow = tabs;
    ui.bodyBox = el('div', { class: 'body' }, gamePane, screenPane, clipPane, audioPane, visionPane, offPane);
    panel = el('section', { class: 'panel theme', role: 'dialog', 'aria-label': 'Game text', hidden: true },
      el('header', {}, ui.pillHome,
        el('button', { type: 'button', class: 'icon', title: 'Back', 'aria-label': 'Back', html: CLOSE, onclick: () => showView('home') })),
      ui.barTabs,
      tabs,
      ui.bodyBox,
      ui.barPane,
      ui.footer);
    panel.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        e.stopPropagation();
        showView('home');
      }
    });
    // A key for an action: the next keys pressed (before the menu's own Escape).
    window.addEventListener('keydown', (e) => {
      if (!ui.listeningFor) return;
      e.preventDefault();
      e.stopPropagation();
      e.stopImmediatePropagation();
      if (MODIFIER_CODES.has(e.keyCode)) return;
      if (e.keyCode === 27 && !e.ctrlKey && !e.altKey && !e.shiftKey && !e.metaKey) {
        stopListening(true);
        return;
      }
      const id = ui.listeningFor;
      ui.listeningFor = '';
      const vision = id.startsWith('vision:');
      const action = vision ? id.slice('vision:'.length) : id;
      call(vision ? 'games/vision-key' : 'games/ocr-key', { action, vk: e.keyCode, ctrl: e.ctrlKey, alt: e.altKey, shift: e.shiftKey, win: e.metaKey })
        .then((answer) => {
          const error = answer.ok ? '' : answer.error || 'That key cannot be one.';
          if (vision) ui.visionKeysError = error;
          else ui.keysError = error;
          render();
        });
      render();
    }, true);
    root.append(panel);
  }

  /** The keys the page waits for: the Screen tab's (an action) or Sluka Vision's ("vision:" and an action). */
  const listenCall = (id) => (String(id).startsWith('vision:') ? 'games/vision-keys-listen' : 'games/ocr-keys-listen');

  function startListening(action) {
    if (ui.listeningFor && listenCall(ui.listeningFor) !== listenCall(action)) call(listenCall(ui.listeningFor), { on: false });
    ui.listeningFor = action;
    ui.keysError = '';
    ui.visionKeysError = '';
    call(listenCall(action), { on: true });  // (the keys held let go of: one of them reaches this page)
    render();
    ui.keyButtons[action].focus();
  }

  function stopListening(tell) {
    if (!ui.listeningFor) return;
    const was = ui.listeningFor;
    ui.listeningFor = '';
    if (tell) call(listenCall(was), { on: false });
    render();
  }

  /* ------------------------------------------------------------------ drawing what the app says */

  const STATES = {
    attaching: ['Hooking…', ''],
    attached: ['Hooked', 'live'],
    ended: ['The game has closed', ''],
    failed: ['Could not be hooked', 'bad'],
  };

  function render() {
    if (!panel || !state) return;
    const s = state;
    for (const [mode, tab] of Object.entries(ui.tabs)) tab.setAttribute('aria-selected', String(s.mode === mode));
    for (const [mode, pane] of Object.entries(ui.panes)) pane.hidden = s.mode !== mode;

    const t = tone(s);
    const box = s.screen?.target;
    const pillText = {
      off: 'off', clipboard: 'clipboard', socket: s.socket?.state === 'connected' ? 'connected' : 'waiting',
      game: s.game ? (STATES[s.game.state]?.[0] || '').toLowerCase() : 'no game',
      screen: s.screen?.selecting ? 'dragging' : box ? (SCREEN_STATES[box.state]?.[0] || '').replace(/…$/, '').toLowerCase() : 'no box',
      vision: s.vision?.picking ? 'choosing' : s.vision?.target ? (s.vision.status?.state === 'reading' ? 'reading' : 'watching') : 'no window',
      audio: s.audio?.picking ? 'choosing' : s.audio?.listening ? (s.audio.status?.state === 'starting' ? 'loading' : 'listening')
        : s.audio?.status?.state === 'failed' ? 'stopped' : 'not listening',
    }[s.mode];
    ui.pill.textContent = pillText || '';
    if (t) ui.pill.dataset.tone = t;
    else delete ui.pill.dataset.tone;

    // settings
    const set = s.settings || {};
    renderLanguages(s);
    for (const [key, inputs] of Object.entries(ui.opts)) {
      for (const input of inputs) {
        if (document.activeElement === host && root.activeElement === input) continue;
        if (input.type === 'checkbox') input.checked = !!set[key];
        else if (set[key] !== undefined) input.value = String(set[key]);
      }
    }

    // Sluka's engine
    const engine = s.engine;
    const broken = !engine || !!engine.error;
    ui.noEngine.hidden = !broken;
    ui.engineOk.hidden = broken;
    ui.engineError.textContent = engine?.error || 'Sluka’s engine was not found.';
    ui.engineInfo.textContent = engine
      ? `${engine.name}, from ${engine.version}, in ${engine.folder} — for ${engine.kinds.map((k) => `${k}-bit`).join(' and ')} games`
        + `${engine.running ? '; running' : ''}.`
      : '';

    // the game
    const game = s.game;
    ui.gameCard.hidden = !game;
    ui.threadsBlock.hidden = !game || game.state === 'ended' || game.state === 'failed';
    ui.pick.textContent = s.picking ? `Click on the game’s window now… (${Math.ceil(s.picking)} s, click here to stop)` : 'Or click on the game’s window';
    if (game) {
      ui.gameName.textContent = game.title && game.title !== game.exe ? `${game.title} — ${game.exe}` : game.exe || `program ${game.pid}`;
      const [label, gameTone] = STATES[game.state] || [game.state, ''];
      let how = `${label} · ${game.bits}-bit`;
      if (game.engine) how += ` · ${game.engine}`;
      if (game.elevated) how += ' · as administrator';
      if (game.state === 'attached' && !s.threads.length) how += ' · advance the game’s text once';
      if (game.error) how += ` · ${game.error}`;
      ui.gameHow.textContent = how;
      if (gameTone) ui.gameHow.dataset.tone = gameTone;
      else delete ui.gameHow.dataset.tone;
      if (root.activeElement !== ui.autoBox) ui.autoBox.checked = !!game.auto;
      if (root.activeElement !== ui.pcBox) ui.pcBox.checked = !!game.pchooks;
      ui.pcBox.disabled = game.state !== 'attached';
      ui.forget.hidden = !game.remembered && !(game.codes || []).length && !game.pchooks;
    }
    // Why the game could not be hooked; where it runs as administrator, the hook goes in as administrator
    // (Windows asks first).
    const failed = s.attach && !s.attach.ok ? s.attach : null;
    ui.attachError.hidden = !failed;
    ui.attachError.textContent = failed ? failed.error || 'The game could not be hooked.' : '';
    let adminPid = failed && failed.admin ? failed.pid : 0;
    if (game && game.state === 'failed' && game.admin && !game.elevated) adminPid = game.pid;
    ui.adminPid = adminPid;
    ui.adminRow.hidden = !adminPid;
    renderThreads(s);
    renderScreen(s);
    renderVision(s);
    renderAudio(s);
    renderKara(s);
    renderTranslate(s);

    // the clipboard
    const clip = s.clipboard || {};
    ui.clipState.textContent = clip.error ? `The clipboard cannot be watched: ${clip.error}` : clip.watching ? 'Watching the clipboard.' : 'Starting…';

    // what was said
    const lines = (s.log || []).map(([at, level, text]) => `${new Date(at * 1000).toLocaleTimeString()}  ${level === 'info' || level === 'engine' ? '' : `${level}: `}${text}`);
    for (const log of ui.logs) {
      const atEnd = log.scrollTop + log.clientHeight >= log.scrollHeight - 4;
      log.textContent = lines.join('\n') || 'Nothing yet.';
      if (atEnd) log.scrollTop = log.scrollHeight;
    }
    const last = s.last || {};
    ui.footer.hidden = !last.text;
    ui.lastWhen.textContent = last.at ? `Last line, ${ago(last.at)}:` : '';
    ui.lastText.textContent = last.text || '';
    ui.lastText.title = last.text || '';
  }

  const SCREEN_STATES = {
    starting: ['Starting…', 'wait'], watching: ['Reading', 'live'], stopped: ['Stopped', ''],
    ended: ['The window has closed', ''], failed: ['Could not be read', 'bad'],
  };
  const WAITING = {
    loading: 'Loading the reader…', behind: 'Waiting: another program’s window is in front of the game',
    hidden: 'Waiting: the game’s window is minimized', nopicture: 'No picture of the box could be taken',
  };

  /** The languages Windows' OCR has here, for its chooser (the one chosen kept among them). */
  function renderLanguages(s) {
    const found = s.screen?.engines?.windows?.languages || [];
    const chosen = s.settings?.ocr_lang || 'ja';
    const choices = found.map(([tag, name]) => [tag, name ? `${name} (${tag})` : tag]);
    if (!choices.some(([tag]) => tag === chosen)) choices.unshift([chosen, chosen]);
    const key = JSON.stringify(choices);
    if (ui.langs.dataset.key === key) return;
    ui.langs.dataset.key = key;
    ui.langs.replaceChildren(...choices.map(([value, text]) => el('option', { value, text })));
  }

  function renderScreen(s) {
    const sc = s.screen || {};
    const engines = sc.engines || {};
    const set = s.settings || {};
    const looked = Object.keys(engines).length > 0;
    for (const item of ui.readers.options) {
      const base = (READERS.find(([value]) => value === item.value) || [])[1] || item.value;
      const info = engines[item.value];
      item.textContent = item.value !== 'auto' && info && !info.ok ? `${base} (not here)` : base;
    }
    const chosen = set.ocr_engine || 'auto';
    let note = '';
    let bad = false;
    if (!looked) note = sc.error || 'Looking at what can read the screen here…';
    else if (chosen === 'auto') {
      if (sc.auto) note = `Here: ${READER_NAMES[sc.auto]}, ${engines[sc.auto]?.why || ''}.`;
      else {
        note = `None of the offline readers works here — ${AUTO_ORDER.map((name) => `${READER_NAMES[name]}: ${engines[name]?.why || '?'}`).join('; ')}.`;
        bad = true;
      }
    } else {
      const info = engines[chosen] || {};
      note = info.why ? `${info.why.charAt(0).toUpperCase()}${info.why.slice(1)}.` : '';
      bad = !info.ok;
      if (chosen === 'lens' && info.ok && !set.lens_ok) note = `${note} ${LENS_ASKS}`.trim();
    }
    ui.readerNote.textContent = note;
    if (bad || (sc.error && !looked)) ui.readerNote.dataset.tone = 'bad';
    else delete ui.readerNote.dataset.tone;
    const reader = chosen === 'auto' ? sc.auto : chosen;
    ui.langField.hidden = reader !== 'windows';
    ui.intervalField.hidden = set.ocr_mode !== 'interval';

    const box = sc.target;
    ui.selectBox.textContent = sc.selecting ? 'Dragging the box… (click here to stop)' : box ? 'Select another box' : 'Select the text box';
    if (box || sc.selecting) ui.selectError = '';
    const error = ui.selectError || (!box && sc.error) || '';
    ui.screenError.hidden = !error;
    ui.screenError.textContent = error;
    ui.boxCard.hidden = !box;
    if (box) {
      ui.boxName.textContent = !box.hwnd ? 'A box on the screen'
        : box.exe && box.title && box.title !== box.exe ? `${box.title} — ${box.exe}` : box.title || box.exe || 'the game';
      let [label, boxTone] = SCREEN_STATES[box.state] || [box.state, ''];
      if (box.state === 'watching' && WAITING[box.status]) {
        label = WAITING[box.status];
        boxTone = 'wait';
      }
      const parts = [label];
      if (box.engine) parts.push(READER_NAMES[box.engine] || box.engine);
      if (box.box) parts.push(`${box.box[2]}×${box.box[3]} px`);
      if (box.how === 'window') parts.push('the game’s own window');
      if (box.error) {
        parts.push(box.error);
        boxTone = 'bad';
      }
      ui.boxHow.textContent = parts.join(' · ');
      if (boxTone === 'live' || boxTone === 'bad') ui.boxHow.dataset.tone = boxTone;
      else delete ui.boxHow.dataset.tone;
      const last = sc.last || {};
      const reading = box.state === 'watching' || box.state === 'starting';
      ui.boxText.textContent = last.text || (reading ? 'Nothing read yet: advance the game’s text.' : '');
      ui.boxText.classList.toggle('none', !last.text);
      ui.boxText.hidden = !ui.boxText.textContent;
      ui.boxWhen.textContent = last.text && last.at
        ? `Read ${ago(last.at)}${last.ms ? ` in ${(last.ms / 1000).toFixed(1)} s` : ''}${last.engine ? ` by ${READER_NAMES[last.engine] || last.engine}` : ''}.`
        : '';
      ui.boxWhen.hidden = !ui.boxWhen.textContent;
      ui.readNow.disabled = !reading;
      ui.stopStart.textContent = reading ? 'Stop' : 'Read';
      ui.forgetBox.hidden = !box.kept;
    }
    const keys = sc.keys || {};
    const notes = [];
    for (const [action, label] of KEY_ACTIONS) {
      const found = keys[action] || {};
      const button = ui.keyButtons[action];
      const listening = ui.listeningFor === action;
      button.textContent = listening ? 'Press the keys… (Esc: none)' : found.key || 'Set a key';
      button.classList.toggle('none', !listening && !found.key);
      button.classList.toggle('listening', listening);
      ui.keyClears[action].hidden = !found.key || listening;
      if (found.error && found.key) notes.push([`${found.key} (${label}): ${found.error}.`, 'bad']);
      else if (found.note) notes.push([`${found.note}.`, '']);
    }
    if (ui.keysError) notes.unshift([ui.keysError.charAt(0).toUpperCase() + ui.keysError.slice(1) + (/[.!]$/.test(ui.keysError) ? '' : '.'), 'bad']);
    ui.keysNote.textContent = notes.map(([text]) => text).join(' ');
    ui.keysNote.hidden = !notes.length;
    if (notes.some(([, tone]) => tone === 'bad')) ui.keysNote.dataset.tone = 'bad';
    else delete ui.keysNote.dataset.tone;
    const ownWindow = (set.ocr_capture || 'screen') === 'window' && sc.target?.how !== 'screen';
    const paused = sc.paused ? 'The game is paused (the pause key again: it goes on). ' : '';
    const frozen = sc.frozen ? 'The line is frozen (the freeze key again: read on). ' : '';
    ui.screenHint.textContent = paused + frozen + (set.ocr_in_pictures
      ? 'Sluka’s windows show in screenshots and recordings, as asked: keep them off the box, or their words are read back.'
      : sc.excluded === false
      ? 'Windows here cannot leave Sluka’s windows out of the pictures of the screen (Windows 10 2004 or later can): keep them off '
        + 'the box, or read the game’s own window (Reading settings).'
      : ownWindow
        ? 'The game’s own window is read: Sluka’s windows, the floating subtitles too, show in screenshots and recordings.'
        : 'While a box is read off the screen, Sluka’s own windows are left out of screenshots and recordings, so that the floating '
          + 'subtitles are never read back. To have them in your recordings, read the game’s own window (Reading settings).');
  }

  /** The Sluka Vision tab: the reader, the window read and what was read, the keys. */
  function renderVision(s) {
    const v = s.vision || {};
    const engines = v.engines || {};
    const set = s.settings || {};
    const looked = Object.keys(engines).length > 0;
    for (const item of ui.visionReaders.options) {
      const base = (VISION_READERS.find(([value]) => value === item.value) || [])[1] || item.value;
      const info = engines[item.value];
      item.textContent = info && !info.ok ? `${base} (not here)` : base;
    }
    const chosen = set.vision_engine || 'lens';
    const info = engines[chosen] || {};
    let note = '';
    if (chosen === 'lens') {
      note = info.ok === false ? `${info.why ? `${info.why.charAt(0).toUpperCase()}${info.why.slice(1)}` : 'Google Lens cannot be used here'}.`
        : set.lens_ok ? 'Online: each read sends a picture of the game’s window to Google, whose terms apply.'
          : 'Online: Sluka asks first, before any picture of the game’s window goes to Google; until then Sluka’s own OCR reads.';
    } else if (!looked) note = v.error || 'Looking at what can read the screen here…';
    else note = info.why ? `${info.why.charAt(0).toUpperCase()}${info.why.slice(1)}.` : '';
    ui.visionReaderNote.textContent = note;
    if (info.ok === false) ui.visionReaderNote.dataset.tone = 'bad';
    else delete ui.visionReaderNote.dataset.tone;

    const keys = v.keys || {};
    const readKey = keys.read?.key || '';
    const target = v.target;
    const status = v.status || {};
    ui.visionStart.textContent = target ? ''
      : readKey ? `Press ${readKey} in the game: the window in front is read, and its words are laid over it. Or choose its window:`
        : 'Choose the game’s window (or give “Read the window” a key below, and press it in the game):';
    ui.visionStart.hidden = !!target;
    ui.visionPick.textContent = v.picking ? `Click on the game’s window now… (${Math.ceil(v.picking)} s, click here to stop)`
      : target ? 'Choose another window' : 'Choose the window';
    const error = ui.visionPickError || (!target && v.error) || '';
    ui.visionError.hidden = !error;
    ui.visionError.textContent = error;
    ui.visionCard.hidden = !target;
    if (target) {
      ui.visionName.textContent = target.exe && target.title && target.title !== target.exe ? `${target.title} — ${target.exe}`
        : target.title || target.exe || 'the game';
      let [label, how] = VISION_STATES[status.state] || ['', ''];
      const parts = [];
      if (label) parts.push(label);
      if (v.frozen === 'pause') parts.push('the game is paused');
      else if (v.frozen === 'picture') parts.push('its picture is frozen');
      else if (set.vision_auto) parts.push('reads by itself as it changes');
      else if (readKey) parts.push(`reads at ${readKey}`);
      if (v.error) {
        parts.push(v.error);
        how = 'bad';
      } else if (status.state === 'failed' && status.text) parts.push(status.text);
      ui.visionHow.textContent = parts.join(' · ');
      if (how === 'live' || how === 'bad') ui.visionHow.dataset.tone = how;
      else delete ui.visionHow.dataset.tone;
      const last = v.last || {};
      ui.visionText.textContent = last.at ? last.text || 'No text was found in the window.' : 'Nothing read yet.';
      ui.visionText.classList.toggle('none', !last.text);
      ui.visionWhen.textContent = last.at
        ? `${last.lines} line${last.lines === 1 ? '' : 's'} read ${ago(last.at)}${last.ms ? ` in ${(last.ms / 1000).toFixed(1)} s` : ''}`
          + `${last.engine ? ` by ${READER_NAMES[last.engine] || last.engine}` : ''}${last.why === 'auto' ? ', by itself' : ''}`
          + `${v.shown ? '' : ' — its words are put away'}.`
        : '';
      ui.visionWhen.hidden = !ui.visionWhen.textContent;
      ui.visionClear.disabled = !v.shown;
      const pauseKey = keys.pause?.key ? ` (${keys.pause.key})` : '';
      const freezeKey = keys.freeze?.key ? ` (${keys.freeze.key})` : '';
      ui.visionPause.textContent = v.frozen === 'pause' ? `Go on${pauseKey}` : `Pause the game${pauseKey}`;
      ui.visionFreeze.textContent = v.frozen === 'picture' ? `Let the picture go${freezeKey}` : `Freeze the picture${freezeKey}`;
      ui.visionPause.classList.toggle('primary', v.frozen === 'pause');
      ui.visionFreeze.classList.toggle('primary', v.frozen === 'picture');
    }
    const notes = [];
    for (const [action, label] of VISION_KEYS) {
      const id = `vision:${action}`;
      const found = keys[action] || {};
      const button = ui.keyButtons[id];
      const listening = ui.listeningFor === id;
      button.textContent = listening ? 'Press the keys… (Esc: none)' : found.key || 'Set a key';
      button.classList.toggle('none', !listening && !found.key);
      button.classList.toggle('listening', listening);
      ui.keyClears[id].hidden = !found.key || listening;
      if (found.error && found.key) notes.push([`${found.key} (${label}): ${found.error}.`, 'bad']);
      else if (found.note) notes.push([`${found.note}.`, '']);
    }
    if (ui.visionKeysError) {
      const e = ui.visionKeysError;
      notes.unshift([e.charAt(0).toUpperCase() + e.slice(1) + (/[.!]$/.test(e) ? '' : '.'), 'bad']);
    }
    ui.visionKeysNote.textContent = notes.map(([text]) => text).join(' ');
    ui.visionKeysNote.hidden = !notes.length;
    if (notes.some(([, tone]) => tone === 'bad')) ui.visionKeysNote.dataset.tone = 'bad';
    else delete ui.visionKeysNote.dataset.tone;
    const visionOwn = v.capture ? v.capture === 'window' : (set.vision_capture || 'screen') === 'window';
    ui.visionHint.textContent = 'Play in a window or a borderless window: nothing can be laid over a game in exclusive full screen. '
      + (v.excluded === false
        ? 'Windows here cannot leave Sluka’s windows out of the pictures of the screen (Windows 10 2004 or later can): read the '
          + 'game’s own window (Sluka Vision settings).'
        : visionOwn
          ? 'The game’s own window is read: Sluka Vision’s words show in screenshots and recordings.'
          : 'While the screen is read, Sluka’s words and windows are left out of screenshots and recordings, so that it never reads '
            + 'itself back. To have them in your recordings, read the game’s own window (Sluka Vision settings).');
  }

  /* ------------------------------------------------------------------ karaoke's menu */

  function renderKara(s) {
    if (!ui.karaView) return;
    const set = s.settings || {};
    const on = set.karaoke !== false;
    showKara(on);
    showSocial(set.social === true);
    const k = s.karaoke || {};
    const where = { game: 'the Game tab', screen: 'the Screen tab', clipboard: 'the Clipboard tab' }[s.mode];
    ui.karaState.textContent = !on ? 'Off: no words are lit.'
      : !where ? `Waiting: karaoke lights the Game, Screen and Clipboard tabs’ lines (Game text is ${
        { audio: 'on its Audio tab', vision: 'on Sluka Vision', off: 'off' }[s.mode] || 'elsewhere'} now).`
        : k.game ? `Listening for the voice of ${k.game} (${where}).`
          : `Waiting for a game: ${{ game: 'hook one in the Game tab', screen: 'choose its box in the Screen tab',
            clipboard: 'bring it to the front' }[s.mode]}.`;
    ui.karaState.dataset.tone = on && where && k.game ? 'live' : '';
    const last = k.last || {};
    ui.karaLines.textContent = !k.lines ? '' : `${k.lines} line${k.lines === 1 ? '' : 's'} voiced so far`
      + (Number.isFinite(last.beats) ? `; the last took ${last.beats} beat${last.beats === 1 ? '' : 's'}.` : '.');
    ui.karaLines.hidden = !ui.karaLines.textContent;
    const noModel = set.karaoke_check && !(s.audio && s.audio.ready);
    ui.karaModel.hidden = !noModel;
    ui.karaModel.textContent = noModel ? 'No speech engine and model are downloaded yet: Game text → Audio has them. Until then, '
      + 'every voiced line tunes the pace.' : '';
  }

  /* ------------------------------------------------------------------ the Audio tab */

  /** A size, as a person reads one. */
  function bytes(n) {
    n = Number(n) || 0;
    if (n >= 1e9) return `${(n / 1e9).toFixed(n >= 1e10 ? 0 : 1)} GB`;
    if (n >= 1e6) return `${(n / 1e6).toFixed(n >= 1e7 ? 0 : 1)} MB`;
    if (n >= 1e3) return `${Math.round(n / 1e3)} KB`;
    return `${Math.round(n)} bytes`;
  }

  /** Something that takes downloads away: done at a second click, within a few seconds of the first. */
  function audioConfirm(id, act) {
    const A = ui.audio;
    clearTimeout(A.timer);
    if (A.confirm === id) {
      A.confirm = '';
      act().then((answer) => {
        if (answer && answer.ok === false && answer.error) A.rowErrors[id] = answer.error;
        render();
      });
    } else {
      A.confirm = id;
      A.timer = setTimeout(() => { A.confirm = ''; render(); }, 4000);
    }
    render();
  }

  const AUDIO_GOING = ['queued', 'asking', 'downloading', 'checking', 'unpacking', 'removing'];
  const AUDIO_STATES = {
    starting: ['Loading the model…', 'wait'], listening: ['Listening', 'live'], hearing: ['Hearing a line…', 'live'],
    writing: ['Writing down what was said…', 'live'], stopped: ['Stopped', ''], ended: ['The game has closed', ''],
    failed: ['Stopped', 'bad'],
  };

  function audioRow(item) {
    const A = ui.audio;
    const r = {};
    r.name = el('b');
    r.tag = el('span', { class: 'tag sug', hidden: true });
    r.size = el('span', { class: 'size' });
    r.model = el('div', { class: 'model' });
    r.about = el('div', { class: 'about' });
    r.fill = el('i');
    r.bar = el('div', { class: 'bar', hidden: true }, r.fill);
    r.st = el('div', { class: 'st', hidden: true });
    r.get = el('button', { type: 'button', class: 'btn primary', text: 'Download', onclick: async () => {
      delete A.rowErrors[item.id];
      const answer = await call('games/audio-download', { id: item.id });
      if (answer && answer.ok === false) A.rowErrors[item.id] = answer.error || 'It could not be downloaded.';
      render();
    } });
    r.stop = el('button', { type: 'button', class: 'btn', text: 'Stop', title: 'What came is kept: Resume goes on from there',
      onclick: () => call('games/audio-stop-download', { id: item.id }) });
    r.use = el('button', { type: 'button', class: 'btn', text: 'Use',
      onclick: () => call('games/settings', { settings: { audio_model: item.id } }) });
    r.remove = el('button', { type: 'button', class: 'btn', text: 'Remove',
      onclick: () => { delete A.rowErrors[item.id]; audioConfirm(item.id, () => call('games/audio-remove', { id: item.id })); } });
    r.src = el('div', { class: 'src' });
    r.node = el('div', { class: 'dl', dataset: { id: item.id } },
      el('div', { class: 'dlhead' }, r.name, r.tag, r.size), r.model, r.about, r.bar, r.st,
      el('div', { class: 'row' }, r.get, r.stop, r.use, el('span', { class: 'grow' }), r.remove), r.src);
    return r;
  }

  function renderAudioRow(r, item, a) {
    const A = ui.audio;
    const job = item.job || null;
    const st = job ? job.state : '';
    const going = AUDIO_GOING.includes(st);
    const partial = !!(job && !going && job.got > 0);
    r.name.textContent = item.name;
    r.model.textContent = item.model || '';
    r.model.hidden = !item.model;
    r.about.textContent = item.note;
    r.size.textContent = bytes((job && job.total) || item.size);
    let tag = '';
    let tagClass = 'tag sug';
    if (item.installed && item.used && item.kind !== 'helper') [tag, tagClass] = ['In use', 'tag got'];
    else if (item.id === 'engine-nvidia' && a.nvidia) tag = 'For your card';
    else if (item.id === 'engine-cpu' && !a.nvidia) tag = 'For this PC';
    else if (item.default) tag = 'Default';
    else if (item.only === 'ja') tag = 'Japanese';
    r.tag.textContent = tag;
    r.tag.className = tagClass;
    r.tag.hidden = !tag;
    const total = job ? job.total || item.size : item.size;
    r.bar.hidden = !(going || partial) || st === 'queued' || st === 'asking';
    r.fill.style.width = `${total ? Math.min(100, Math.round(((job ? job.got : 0) / total) * 100)) : 0}%`;
    let text = '';
    let tone = '';
    if (st === 'queued') text = 'Waiting for the download before it…';
    else if (st === 'asking') text = 'Asking its publisher for its checksum…';
    else if (st === 'downloading') {
      const left = job.rate > 0 && job.total ? Math.max(0, (job.total - job.got) / job.rate) : 0;
      text = `${bytes(job.got)} of ${bytes(job.total || item.size)}${job.rate > 0 ? ` · ${bytes(job.rate)}/s` : ''}`
        + `${left > 0 ? ` · about ${left >= 90 ? `${Math.round(left / 60)} min` : `${Math.max(1, Math.round(left))} s`} left` : ''}`;
    } else if (st === 'checking') text = 'Checking that it is the very file its publisher gives…';
    else if (st === 'unpacking') text = 'Unpacking…';
    else if (st === 'removing') text = 'Removing…';
    else if (st === 'stopped') text = `Stopped at ${bytes(job.got)} of ${bytes(job.total || item.size)}: Resume goes on from there.`;
    else if (st === 'failed') [text, tone] = [job.error || 'It could not be downloaded.', 'bad'];
    else if (item.installed) [text, tone] = [item.kind === 'model' && item.chosen ? 'Downloaded · chosen' : 'Downloaded', 'live'];
    if (A.rowErrors[item.id]) [text, tone] = [A.rowErrors[item.id], 'bad'];
    r.st.textContent = text;
    r.st.hidden = !text;
    if (tone) r.st.dataset.tone = tone;
    else delete r.st.dataset.tone;
    r.get.hidden = item.installed || going;
    r.get.textContent = partial ? 'Resume' : st === 'failed' ? 'Try again' : `Download (${bytes(item.size)})`;
    r.stop.hidden = !going || st === 'removing';
    r.use.hidden = item.kind !== 'model' || !item.installed;
    r.use.disabled = !!item.chosen;
    r.use.textContent = item.chosen ? 'Chosen' : 'Use';
    r.remove.hidden = !(item.installed || partial);
    r.remove.textContent = A.confirm === item.id ? 'Click again to remove' : item.installed ? 'Remove' : 'Discard';
    r.src.textContent = `${item.kind === 'engine' ? 'whisper.cpp' : item.model || item.name} — by ${item.by} · ${item.licence} · ${item.page}`;
  }

  function renderAudio(s) {
    const A = ui.audio;
    if (!A) return;
    const a = s.audio;
    A.notHere.hidden = !!(a && a.here);
    A.main.hidden = !(a && a.here);
    if (!a || !a.here) return;
    const status = a.status || {};
    const target = a.target;
    const items = a.items || [];
    const byId = Object.fromEntries(items.map((i) => [i.id, i]));
    const engine = byId[a.engine?.id];
    const model = byId[a.model?.id];

    // what is listened to
    A.setup.hidden = !!a.ready;
    A.setup.textContent = !engine && !model ? 'Download a speech engine and a model (below), then choose the game.'
      : !engine ? 'Download a speech engine (below), then choose the game.' : 'Download a model (below), then choose the game.';
    A.chooser.hidden = !a.ready || !!a.listening;
    A.listen.disabled = !A.procs.value;
    A.pick.textContent = a.picking ? `Click on the game’s window now… (${Math.ceil(a.picking)} s, click here to stop)` : 'Or click on the game’s window';
    const error = A.listenError || (!a.listening && status.state !== 'failed' ? a.error : '') || '';
    A.error.hidden = !error;
    A.error.textContent = error;
    A.card.hidden = !target;
    if (target) {
      A.name.textContent = target.title && target.exe && target.title !== target.exe ? `${target.title} — ${target.exe}` : target.title || target.exe || 'the game';
      const [label, tone] = AUDIO_STATES[status.state] || ['', ''];
      const parts = [];
      if (status.state === 'failed' || status.state === 'stopped') parts.push(status.text || label);
      else if (label) parts.push(label);
      const info = a.engine_info || {};
      const where = !engine ? '—' : !engine.gpu ? 'the processor'
        : info.gpu === false ? 'the processor (the NVIDIA engine found no card it can use)'
          : `the NVIDIA card${info.card ? ` (${info.card.replace(/^NVIDIA /, '')})` : ''}`;
      if (a.listening && model) parts.push(`${model.name} model on ${where}`);
      if (a.listening && a.lang?.name) parts.push(a.lang.name);
      A.how.textContent = parts.filter(Boolean).join(' · ');
      if (tone) A.how.dataset.tone = tone;
      else delete A.how.dataset.tone;
      A.stop.hidden = !a.listening;
      A.again.hidden = !!a.listening || !a.ready || status.state === 'ended';
      const last = a.last || {};
      A.heard.textContent = last.text || (last.heard ? `Not taken as speech: “${last.heard}”` : a.listening ? 'Nothing heard yet.' : '');
      A.heard.classList.toggle('none', !last.text);
      A.heard.hidden = !A.heard.textContent;
      const when = last.at ? `Heard ${ago(last.at)}: ${last.seconds} s of sound, written down in ${(last.ms / 1000).toFixed(1)} s.` : '';
      A.when.textContent = when + (a.dropped ? ` ${a.dropped} line${a.dropped === 1 ? ' was' : 's were'} skipped: the model is too slow for this PC.` : '');
      A.when.hidden = !A.when.textContent;
    }

    // "Test my PC"
    const b = a.bench || {};
    const secs = (ms) => `${(ms / 1000).toFixed(ms < 10000 ? 1 : 0)} s`;
    A.testButton.disabled = b.state === 'running' || !a.ready || !!a.listening;
    A.testButton.textContent = b.state === 'running' ? 'Testing…' : b.state ? 'Test again' : 'Test my PC';
    A.testText.textContent = A.testError || (b.state === 'running' ? 'Testing — this takes a minute or so…'
      : b.state === 'failed' ? b.error
        : b.state === 'done' ? `A 3-second line takes about ${secs(b.full_ms)} in the 30-second window, ${secs(b.mid_ms)} in `
          + `the 15-second one, ${secs(b.line_ms)} in the 5-second one (${byId[b.model]?.name || b.model} model). ${b.text}`
          : a.listening ? 'Stop listening to test.' : '');
    A.testText.hidden = !A.testText.textContent;
    const fits = b.state === 'done' && ['30', '15', '5'].includes(b.advice) ? b.advice : '';
    A.testApply.hidden = !fits || String(s.settings?.audio_window || '30') === fits;
    A.testApply.dataset.window = fits;
    A.testApply.textContent = `Use the ${fits}-second window`;

    // this computer
    const nvidiaName = (a.cards || []).find((n) => /nvidia/i.test(n));
    A.cards.textContent = nvidiaName ? `Graphics card here: ${nvidiaName} — the NVIDIA engine is the one for it.`
      : a.nvidia ? 'An NVIDIA driver is installed here: the NVIDIA engine is the one for this PC.'
        : (a.cards || []).length ? `Graphics card here: ${a.cards.join(', ')} — not NVIDIA’s, so the processor engine is the one for this PC.`
          : 'No NVIDIA graphics card was found here: the processor engine is the one for this PC.';

    // what can be downloaded
    for (const item of items) {
      let r = A.rows[item.id];
      if (!r) {
        r = A.rows[item.id] = audioRow(item);
        (item.kind === 'model' ? A.models : A.engines).append(r.node);
      }
      r.node.hidden = !item.offered;
      renderAudioRow(r, item, a);
    }
    const why = [a.model?.why && model ? `Listening with the ${model.name} model: ${a.model.why}.` : '',
      a.engine?.why && engine ? `Listening on ${engine.gpu ? 'the NVIDIA card' : 'the processor'}: ${a.engine.why}.` : '',
      a.lang?.why ? `${a.lang.why}.` : ''].filter(Boolean).join(' ');
    A.modelNote.textContent = why;
    A.modelNote.hidden = !why;
    const anything = a.used > 0 || items.some((i) => i.installed || i.job);
    A.used.textContent = `${anything ? `${bytes(a.used)} downloaded, in ${a.folder}` : 'Nothing downloaded yet'}`
      + `${a.free >= 0 ? ` · ${bytes(a.free)} free on the disk` : ''}`;
    A.removeAll.hidden = !anything;
    A.removeAll.textContent = A.confirm === 'all' ? 'Click again to remove everything' : 'Remove everything';
    if (A.rowErrors.all) {
      A.used.textContent += ` — ${A.rowErrors.all}`;
    }

    // the language listened for
    const names = Object.fromEntries(a.langs || []);
    const studied = (a.lang?.studied || []).filter((l) => l.code);
    const slukaCode = (studied.find((l) => l.id === a.lang?.sluka) || {}).code || '';
    const key = JSON.stringify([slukaCode, studied.map((l) => l.code), (a.langs || []).length]);
    if (A.langKey !== key) {
      A.langKey = key;
      const mine = [...new Set(studied.map((l) => l.code))];
      A.lang.replaceChildren(
        el('option', { value: 'sluka', text: `Sluka’s language${slukaCode && names[slukaCode] ? ` (${names[slukaCode]})` : ''}` }),
        ...mine.map((code) => el('option', { value: code, text: names[code] || code })),
        el('option', { value: 'auto', text: 'Found from what is said' }),
        el('optgroup', { label: 'Other languages' },
          ...(a.langs || []).filter(([code]) => !mine.includes(code)).map(([code, name]) => el('option', { value: code, text: name }))));
    }
    const chosenLang = s.settings?.audio_lang || 'sluka';
    if (root.activeElement !== A.lang && A.lang.value !== chosenLang) A.lang.value = chosenLang;

    // the licences
    const legalKey = items.filter((i) => i.offered).map((i) => i.id).join(',');
    if (A.licences.dataset.key !== legalKey) {
      A.licences.dataset.key = legalKey;
      A.licences.replaceChildren(...items.filter((i) => i.offered && i.id !== 'engine-cpu').map((i) => el('li', {},
        el('b', { text: i.kind === 'engine' ? 'whisper.cpp' : i.model || i.name }), ` — ${i.by}. Licence: ${i.licence}. From ${i.page}`)));
    }
  }

  function renderThreads(s) {
    const threads = s.threads || [];
    const selected = new Set(s.selected || []);
    const seen = new Set();
    for (const t of threads) {
      seen.add(t.id);
      let row = rows.get(t.id);
      if (!row) {
        row = makeRow(t.id);
        rows.set(t.id, row);
      }
      const on = selected.has(t.id);
      row.node.setAttribute('aria-selected', String(on));
      row.box.checked = on;
      if (row.count !== t.count) {
        if (row.count !== undefined) {
          row.node.classList.remove('fresh');
          void row.node.offsetWidth; // the flash starts again
          row.node.classList.add('fresh');
        }
        row.count = t.count;
      }
      row.line.textContent = t.text || '(nothing readable yet)';
      row.line.classList.toggle('none', !t.text);
      row.line.title = (t.lines || []).join('\n');
      row.nm.textContent = t.name || '?';
      row.cd.textContent = t.code || '';
      row.cd.title = t.code || '';
      row.ct.textContent = `×${t.count}`;
      const suggested = s.suggested === t.id && !on;
      row.tag.hidden = !(suggested || (on && s.picked && s.picked !== 'you'));
      row.tag.className = `tag ${on ? 'got' : 'sug'}`;
      row.tag.textContent = on ? (s.picked === 'auto' ? 'picked by itself' : 'as last time') : 'looks like dialogue';
      if (row.node.parentNode !== ui.threads) ui.threads.append(row.node);
    }
    for (const [id, row] of rows) {
      if (!seen.has(id)) {
        row.node.remove();
        rows.delete(id);
      }
    }
    const game = s.game;
    let hint = '';
    if (game && game.state === 'attached' && !threads.length) {
      const waited = Date.now() / 1000 - (game.since || 0);
      hint = waited > 25
        ? 'Still nothing: tick “Read Windows’ text functions too” above, or give the game’s hook code (search for its name with “hook code” or “H-code”).'
        : 'Waiting for the game’s text: click in the game so that a new line shows.';
    } else if (game && game.state === 'attaching') {
      hint = 'Putting the hook into the game…';
    } else if (threads.length && !selected.size) {
      hint = 'No thread is picked yet: click the one with the game’s lines.';
    }
    ui.threadsHint.textContent = hint;
    ui.threadsHint.hidden = !hint;
  }

  function makeRow(id) {
    const box = el('input', { type: 'checkbox', 'aria-label': 'Show this thread too' });
    const line = el('div', { class: 'line' });
    const nm = el('span', { class: 'nm' });
    const cd = el('span', { class: 'cd' });
    const ct = el('span', { class: 'ct' });
    const tag = el('span', { class: 'tag', hidden: true });
    const node = el('li', { class: 't', role: 'option', tabindex: '0', dataset: { id: String(id) } },
      box, el('div', { class: 'tx' }, line, el('div', { class: 'meta' }, nm, tag, cd, ct)));
    box.addEventListener('click', (e) => {
      e.stopPropagation();
      call('games/select', { id, on: box.checked });
    });
    const pick = () => {
      const on = node.getAttribute('aria-selected') !== 'true' || (state?.selected || []).length > 1;
      call('games/select', { id, on, only: true });
    };
    node.addEventListener('click', pick);
    node.addEventListener('dblclick', () => call('games/send', { id }));
    node.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        pick();
      }
    });
    return { node, box, line, nm, cd, ct, tag, count: undefined };
  }

  /* ------------------------------------------------------------------ in the page */

  function place() {
    if (host) return;
    host = document.createElement('sluka-desktop-dock');
    // Closed to the page; the tests ask for it open (the app never does).
    root = host.attachShadow({ mode: BOOT.openShadow === true ? 'open' : 'closed' });
    try {
      const sheet = new CSSStyleSheet();
      sheet.replaceSync(CSS);
      root.adoptedStyleSheets = [sheet];
    } catch {
      const style = document.createElement('style');
      style.textContent = CSS;
      root.append(style);
    }
    const long = (cls, icon, name, extra = {}) => el('button', { type: 'button', class: `long ${cls}`, ...extra },
      el('span', { html: icon }), el('span', { class: 'nm', text: name }), el('span', { class: 'st' }));
    subButton = long('b sub', SUBTITLES, 'Floating subtitles', { 'aria-pressed': 'false' });
    subButton.addEventListener('click', toggleBar);
    // Its ⋯ (0.22.0, where the app can show more than one bar): how many bars, 1 to 5.
    subMore = el('button', { type: 'button', class: 'more sub-more', text: '⋯', title: 'How many bars', hidden: true,
      'aria-label': 'Floating subtitles: how many bars', 'aria-haspopup': 'true', 'aria-expanded': 'false' });
    bubble = barsMenu();
    subMore.addEventListener('click', (e) => {
      e.stopPropagation();
      bubble.hidden = !bubble.hidden;
      subMore.setAttribute('aria-expanded', String(!bubble.hidden));
      if (!bubble.hidden) {
        loadBars();
        bubble.querySelector('[aria-checked="true"]')?.focus({ preventScroll: true });
      }
    });
    const subWrap = el('div', { class: 'subwrap' }, subButton, subMore, bubble);
    const buttons = el('div', { class: 'buttons' });
    buttonsBox = buttons;
    if (GAMES) {
      gameButton = long('b game', GAMEPAD, 'Game text', { 'aria-haspopup': 'dialog', 'aria-expanded': 'false' });
      dot = el('i', { class: 'dot' });
      gameButton.append(dot);
      gameButton.title = 'Game text';
      gameButton.addEventListener('click', () => showView('game'));
      // Karaoke: the button turns it on and off; its ⋯, its menu ("More karaoke options").
      karaToggle = el('button', { type: 'button', class: 'kt', 'aria-pressed': 'false', title: 'Karaoke: light the words as the voice says them' },
        el('span', { html: KARAOKE }), el('span', { class: 'nm', text: 'Karaoke' }), el('span', { class: 'st' }));
      karaToggle.addEventListener('click', toggleKara);
      // (0.22.0: its settings at once, with no bubble to click on the way)
      karaMore = el('button', { type: 'button', class: 'more', text: '⋯', title: 'Karaoke settings', 'aria-label': 'Karaoke settings' });
      karaMore.addEventListener('click', (e) => {
        e.stopPropagation();
        showView('karaoke');
      });
      karaButton = el('div', { class: 'long kara', role: 'group', 'aria-label': 'Karaoke' }, karaToggle, karaMore);
      // Sluka game & social: on and off; its features, to come, in the panel above the buttons.
      socialButton = long('b social', SOCIAL, 'Sluka game & social', { 'aria-pressed': 'false',
        title: 'Sluka game & social: your gaming tracked, and Sluka’s social features' });
      socialButton.addEventListener('click', toggleSocial);
      buttons.append(gameButton, subWrap, karaButton);
      if (SOCIAL_SHOWN) buttons.append(socialButton);
      else socialButton = null;
    } else {
      buttons.append(subWrap);
    }
    locked = SOCIAL_SHOWN
      ? el('div', { class: 'locked' }, el('span', { class: 'icon-lock', html: LOCK }),
        el('p', { text: 'Extra features available only with Sluka game & social turned on' }))
      // (Sluka social hidden: Sluka's own icon, as the extension has it, where the lock would be)
      : el('div', { class: 'locked hello' }, slukaIcon(), el('p', { text: 'Learn while you play' }));
    room = el('div', { class: 'room' }, GAMES ? locked : null);
    home = el('div', { class: 'home' }, room, buttons);
    views = el('div', { class: 'views' }, home);
    sideTitle = el('h2', {}, 'Sluka Desktop');
    const back = el('button', { type: 'button', class: 'icon back', title: 'Back', 'aria-label': 'Back', html: BACK,
      onclick: () => goBack() });
    // The legal texts, at the panel's foot whatever it shows (but a menu of its own): read in the panel at 90%,
    // and Sluka's terms on sluka.app, in the web browser (as the setup links them).
    const legal = GAMES ? el('nav', { class: 'legal', 'aria-label': 'Legal' },
      // (Sluka social's own texts only while its button shows: they are in its welcome too)
      SOCIAL_SHOWN && el('button', { type: 'button', text: 'Community guidelines', onclick: () => openDoc('community-guidelines', 'Community guidelines') }),
      SOCIAL_SHOWN && el('button', { type: 'button', text: 'Privacy policy', onclick: () => openDoc('privacy-policy', 'Privacy policy') }),
      el('a', { href: 'https://sluka.app/terms', target: '_blank', rel: 'noopener noreferrer', text: 'Sluka’s terms ↗',
        title: 'sluka.app/terms, in your web browser' })) : null;
    side = el('section', { class: 'side theme', role: 'dialog', 'aria-label': 'Sluka Desktop', dataset: { view: 'home' } },
      el('div', { class: 'top' }, back, sideTitle), views, legal);
    side.addEventListener('keydown', (e) => {
      if (e.key !== 'Escape') return;
      e.stopPropagation();
      if (!bubble?.hidden) hideBubble();
      else if (view !== 'home') goBack();
      else {
        closeSide();
        handle.focus();
      }
    });
    side.addEventListener('click', (e) => {
      const path = e.composedPath();
      if (bubble && !bubble.hidden && !path.includes(subMore) && !path.includes(bubble)) hideBubble();
    });
    handle = el('button', { type: 'button', class: 'handle', 'aria-label': 'Sluka Desktop', 'aria-expanded': 'false', html: CHEVRON,
      title: 'Sluka Desktop: the floating subtitles, game text, karaoke' });
    handle.addEventListener('click', () => (sideOpen() ? closeSide() : openSide()));
    edge = el('div', { class: 'edge', role: 'toolbar', 'aria-label': 'Sluka Desktop' }, side, handle);
    root.append(edge);
    document.documentElement.append(host);
    showBar(barOn);
    showKara(karaOn);
    loadBars();
    // (her pictures ready before the panel first opens: a moment after the page, never in its way)
    if (COMPANION) {
      setTimeout(compEarly, 600);
      // (her out-of-panel notifications: looked at every few seconds, said every rules.nudge_s)
      comp.nudgeTimer = setInterval(() => { compNudgeTick().catch(() => {}); }, 3000);
    }
    showSocial(socialOn);
    refreshBar();
    if (GAMES) {
      glance();
      setInterval(glance, 4000);
    }
  }

  // A click elsewhere in the page closes the side panel.
  addEventListener('pointerdown', (e) => {
    if (sideOpen() && host && !e.composedPath().includes(host)) closeSide();
  }, true);
  // Out of the way of a film shown on the whole screen.
  document.addEventListener('fullscreenchange', () => {
    if (!host) return;
    host.hidden = !!document.fullscreenElement;
    if (document.fullscreenElement) closeSide();
  });
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') {
      refreshBar();
      glance();
    }
  });

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', place, { once: true });
  else place();
})();
