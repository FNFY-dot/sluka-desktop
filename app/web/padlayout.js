// SPDX-License-Identifier: LicenseRef-Sluka
// Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
/*
 * Sluka Desktop's own controller layout, for mpv and the floating subtitles, and the names a controller's buttons
 * go by.  Kept by the app, apart from Sluka's settings: under its own key in the app's storage, which Sluka's sync
 * never carries -- so the layout is the app's alone, never the browser's, and an update of the extension leaves it
 * as it is.  The engine plays it (mpv-engine.js padPress); Settings → Game controller shows and changes it as a
 * layout of its own (paddesk.js).  The hold buttons themselves are Sluka's (its settings' hold1 and hold2).
 */

/** The app's storage key: { video, held1, held2 } as changed in Settings, and names. */
export const STORE_KEY = 'slukaDesktopPad';

/** As it comes: the extension's layout for videos, with what mpv and a game's subtitles have no part in put to use. */
export const DESKTOP_LAYOUT = {
  video: {
    up: 'videoKnown', down: 'videoExit', left: 'prev', right: 'next',
    east: 'ccNext', west: 'ccPrev', south: 'playPause', north: 'ccWordBig',
    l: 'ccAutoPause', r: '', select: 'askWord', start: 'say',
    zl: 'cycleGrade', zr: 'ankiPick', home: 'ccToggle',
  },
  // R held.
  held1: {
    up: 'panelScrollUp', down: 'panelScrollDown', left: 'prevKnown', right: 'nextKnown',
    east: 'panelTall', west: 'translate', south: 'ignore', north: 'askWord',
  },
  // L held.
  held2: {
    up: 'panelPrev', left: 'panelPrev', down: 'panelNext', right: 'panelNext',
    east: 'panelPress', north: 'translateWord',
  },
};

/** The names a button goes by, by where it is, as each kind of controller prints them. */
export const NAME_SETS = {
  xbox: {
    up: 'D-pad ↑', down: 'D-pad ↓', left: 'D-pad ←', right: 'D-pad →',
    east: 'B (right)', south: 'A (bottom)', north: 'Y (top)', west: 'X (left)',
    l: 'LB', r: 'RB', zl: 'LT', zr: 'RT', select: 'View', start: 'Menu', home: 'Guide',
  },
  nintendo: {
    up: 'D-pad ↑', down: 'D-pad ↓', left: 'D-pad ←', right: 'D-pad →',
    east: 'A (right)', south: 'B (bottom)', north: 'X (top)', west: 'Y (left)',
    l: 'L', r: 'R', zl: 'ZL', zr: 'ZR', select: 'Select (−)', start: 'Start (+)', home: 'Home',
  },
  playstation: {
    up: 'D-pad ↑', down: 'D-pad ↓', left: 'D-pad ←', right: 'D-pad →',
    east: '○ (right)', south: '✕ (bottom)', north: '△ (top)', west: '□ (left)',
    l: 'L1', r: 'R1', zl: 'L2', zr: 'R2', select: 'Create', start: 'Options', home: 'PS',
  },
};
export const NAME_KINDS = [['xbox', 'Xbox'], ['nintendo', 'Nintendo'], ['playstation', 'PlayStation']];
export const DEFAULT_NAMES = 'xbox';

const plain = (v) => (v && typeof v === 'object' && !Array.isArray(v) ? v : null);

/** One of the app's layouts as kept (`key`: video, held1, held2), else as it comes. */
export function desktopMap(stored, key) {
  return { ...(plain(plain(stored)?.[key]) || DESKTOP_LAYOUT[key]) };
}

/** Sluka's controller settings with the app's layout in place of its layout for videos. */
export function desktopPad(pad, stored) {
  const p = plain(pad) || {};
  return {
    ...p,
    video: desktopMap(stored, 'video'),
    held1: { ...(plain(p.held1) || {}), video: desktopMap(stored, 'held1') },
    held2: { ...(plain(p.held2) || {}), video: desktopMap(stored, 'held2') },
  };
}

/** The names picked, else Xbox's. */
export function namesOf(stored) {
  const kind = plain(stored)?.names;
  return NAME_SETS[kind] ? kind : DEFAULT_NAMES;
}
