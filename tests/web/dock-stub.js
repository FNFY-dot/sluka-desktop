/*
 * A stand-in for the app, for dock.js in a plain page: shim.api answered here, the game text's state kept
 * here as gametext.py keeps it, and changed by the test through __S / __bump.
 *
 *   ?engine=broken   Sluka's engine with a file missing (an antivirus took it); "Look again" puts it back
 *   ?ocr=old         Sluka's own OCR cannot start here (an old C++ runtime): "auto" takes Windows' OCR
 *   ?audio=ja|en     audio subtitles: Japanese among Sluka's languages (the Japanese model offered), or not
 *   ?audio=nowin     audio subtitles where they cannot be (not Windows)
 *   ?card=nvidia     an NVIDIA graphics card here
 */
(() => {
  const query = new URLSearchParams(location.search);
  globalThis.__SLUKA_BOOT__ = {
    bar: true,
    games: query.get('games') !== 'no',
    // Sluka social's button: shown here unless ?socialbtn=no (the app hides it until Sluka social is released).
    social: query.get('socialbtn') !== 'no',
    barButton: query.get('corner') || 'bottom-left',
    // Sluka companion (Windows in the app): ?companion=on (her pack in, shown) or =hidden (in, switched off)
    companion: !!query.get('companion'),
    openShadow: true,
  };
  globalThis.__calls = [];
  let barOn = false;
  const ENGINE = {
    name: 'LunaHook', version: 'LunaTranslator 12.1.3.12', folder: 'C:\\Sluka\\engine',
    source: 'https://github.com/HIllya51/LunaTranslator/tree/v12.1.3.12', missing: [], error: '', kinds: [32, 64], running: false,
  };
  const broken = query.get('engine') === 'broken';
  const audioLang = query.get('audio') || 'ja';
  const nvidia = query.get('card') === 'nvidia';
  const LANGS = [['ja', 'Japanese'], ['en', 'English'], ['zh', 'Chinese'], ['fr', 'French'], ['de', 'German'], ['ko', 'Korean'], ['es', 'Spanish']];
  const S = {
    version: 1,
    mode: query.get('mode') || 'game',
    settings: {
      mode: query.get('mode') || 'game', flush_ms: 500, codepage: 932, repeats: 'auto', join: true, codes: true, copy: false,
      auto_pick: true, auto_hook: true, skip_own: true, clip_most: 1000,
      ocr_engine: 'auto', ocr_mode: 'auto', ocr_interval_ms: 1500, ocr_lang: 'ja', ocr_vertical: 'auto', ocr_furigana: true,
      ocr_capture: 'screen', ocr_front: true,
      vision_engine: 'lens', vision_auto: true, vision_furigana: true, vision_capture: 'screen',
      vision_key_read: 'Alt+S', vision_key_auto: '', vision_key_clear: 'Alt+V', vision_key_pause: 'Alt+P', vision_key_freeze: 'Alt+F',
      lens_ok: false,
      audio_model: 'general', audio_engine: 'auto', audio_lang: 'sluka',
      audio_pause: '0.9', audio_longest: '10', audio_window: '30', audio_join: true, audio_behind: '20',
      karaoke: true, karaoke_check: false,
      translate_games: {}, translate_lang: '',
      social: query.get('social') === 'on',
    },
    engine: broken
      ? { ...ENGINE, missing: ['LunaHook32.dll'], error: 'Some of the engine’s files are missing from C:\\Sluka\\engine: LunaHook32.dll. An antivirus (Windows Security) may have taken them away.' }
      : { ...ENGINE },
    game: null,
    threads: [],
    selected: [],
    picked: '',
    picking: 0,
    attach: null,
    clipboard: { watching: false, error: '' },
    last: { text: '', at: 0, from: '' },
    log: [],
    bar: { on: false, here: true },
    admin: false,
    choices: { flush: [50, 100, 200, 300, 500, 800, 1200, 2000], codepages: [932, 65001, 936, 950, 949, 0], intervals: [500, 1000, 1500] },
    suggested: null,
    screen: { active: false, running: false, error: '', engines: {}, auto: '', target: null, selecting: false,
      last: { text: '', engine: '', ms: 0, at: 0, lines: 0 }, excluded: null, kept: 0, listening: false,
      keys: { read: { key: '', error: '', held: false, note: '' }, select: { key: '', error: '', held: false, note: '' },
        once: { key: '', error: '', held: false, note: '' }, toggle: { key: '', error: '', held: false, note: '' } } },
    vision: { active: false, running: false, error: '', engines: {}, target: null, status: { state: '', text: '' }, picking: 0,
      shown: false, front: true, last: { at: 0, ms: 0, lines: 0, engine: '', why: '', text: '' }, page: false, excluded: null,
      keys: { read: { key: 'Alt+S', error: '', held: true, note: '' }, auto: { key: '', error: '', held: false, note: '' },
        clear: { key: 'Alt+V', error: '', held: true, note: '' }, pause: { key: 'Alt+P', error: '', held: true, note: '' },
        freeze: { key: 'Alt+F', error: '', held: true, note: '' } }, listening: false, frozen: '' },
    audio: {
      here: query.get('audio') !== 'nowin', cards: nvidia ? ['NVIDIA GeForce GTX 1660'] : ['Intel(R) UHD Graphics 630'], nvidia,
      items: [], engine: { id: '', why: '' }, model: { id: '', why: '' },
      lang: { code: audioLang, name: audioLang === 'ja' ? 'Japanese' : 'English', why: '', sluka: audioLang,
        studied: audioLang === 'ja' ? [{ id: 'ja', code: 'ja' }, { id: 'en', code: 'en' }] : [{ id: 'en', code: 'en' }, { id: 'fr', code: 'fr' }] },
      japanese: audioLang === 'ja', ready: false, target: null, listening: false, picking: 0, status: { state: '', text: '' },
      error: '', note: '', last: { text: '', at: 0, ms: 0, seconds: 0, heard: '' }, heard: 0, dropped: 0, busy: '',
      folder: 'C:\\Users\\you\\Sluka Desktop\\data\\speech', used: 0, free: 120e9, vad: null, langs: LANGS,
      engine_info: {}, bench: {}, older: false,
    },
  };
  // ---- audio subtitles (speech.py's state)
  const MB = 1e6;
  const BY_OPENAI = 'OpenAI (Whisper); made into whisper.cpp’s format by Georgi Gerganov';
  const AUDIO_ITEMS = [
    { id: 'engine-cpu', kind: 'engine', name: 'Speech engine for any PC', model: '', size: 3.8 * MB, gpu: false,
      note: 'whisper.cpp 1.8.2, run on the processor: works on every PC.', licence: 'MIT', by: 'Georgi Gerganov and the whisper.cpp contributors (ggml-org)',
      page: 'https://github.com/ggml-org/whisper.cpp/releases/tag/v1.8.2' },
    { id: 'engine-nvidia', kind: 'engine', name: 'Speech engine for NVIDIA graphics cards', model: '', size: 457.3 * MB, gpu: true,
      note: 'whisper.cpp 1.8.2, run on an NVIDIA card (CUDA 12.4): many times quicker.  It is large because NVIDIA’s CUDA libraries come in it.',
      licence: 'MIT; NVIDIA’s CUDA libraries in it under NVIDIA’s CUDA licence (EULA)', by: 'Georgi Gerganov and the whisper.cpp contributors (ggml-org)',
      page: 'https://github.com/ggml-org/whisper.cpp/releases/tag/v1.8.2' },
    { id: 'vad', kind: 'helper', name: 'Speech detector', model: '', size: 0.885 * MB,
      note: 'Silero VAD 5.1.2: tells the engine what is speech and what is music or noise.  Downloaded with an engine.', licence: 'MIT',
      by: 'the Silero team (silero-vad); made into whisper.cpp’s format by ggml-org', page: 'https://huggingface.co/ggml-org/whisper-vad' },
    { id: 'general', kind: 'model', name: 'General', model: 'Whisper large-v3-turbo (q5_0)', size: 574 * MB, default: true,
      note: 'Every language Sluka has, and the most accurate.  With an NVIDIA card it keeps up with any game; on the processor alone it may fall seconds behind.',
      licence: 'MIT', by: BY_OPENAI, page: 'https://huggingface.co/ggerganov/whisper.cpp' },
    { id: 'kotoba', kind: 'model', name: 'Japanese', model: 'Kotoba-Whisper v2.0 (q5_0)', size: 538 * MB, only: 'ja',
      note: 'Japanese only: Whisper large-v3 made smaller on Japanese speech; on Japanese about as accurate as the full large-v3, and quicker.',
      licence: 'Apache-2.0', by: 'Kotoba Technologies and Asahi Ushio', page: 'https://huggingface.co/kotoba-tech/kotoba-whisper-v2.0-ggml' },
    { id: 'small', kind: 'model', name: 'Small', model: 'Whisper small (q5_1)', size: 190 * MB,
      note: 'For a PC without an NVIDIA card: most languages, less accurately than the general model.', licence: 'MIT', by: BY_OPENAI,
      page: 'https://huggingface.co/ggerganov/whisper.cpp' },
    { id: 'base', kind: 'model', name: 'Base', model: 'Whisper base (q5_1)', size: 59.7 * MB,
      note: 'For an older PC: quick, but it mishears more.', licence: 'MIT', by: BY_OPENAI, page: 'https://huggingface.co/ggerganov/whisper.cpp' },
    { id: 'tiny', kind: 'model', name: 'Tiny', model: 'Whisper tiny (q5_1)', size: 32.2 * MB,
      note: 'For the weakest PCs: the quickest, and it mishears the most; best with clear speech.', licence: 'MIT', by: BY_OPENAI,
      page: 'https://huggingface.co/ggerganov/whisper.cpp' },
  ];
  const AU = { installed: new Set(), jobs: {}, timers: {} };
  function audioState() {
    const a = S.audio;
    const has = (id) => AU.installed.has(id);
    const engine = ['engine-nvidia', 'engine-cpu'].find((id) => has(id) && (id === 'engine-cpu' || nvidia || !has('engine-cpu'))) || '';
    const chosen = S.settings.audio_model;
    const model = has(chosen) ? chosen : ['general', 'kotoba', 'small', 'base', 'tiny'].find(has) || '';
    a.items = AUDIO_ITEMS.map((i) => ({
      ...i, source: `${i.page}/resolve/main/x.bin`, only: i.only || '', default: !!i.default, gpu: !!i.gpu,
      offered: !i.only || audioLang === 'ja' || has(i.id) || !!AU.jobs[i.id], installed: has(i.id), job: AU.jobs[i.id] || null,
      chosen: i.id === chosen, used: i.id === engine || i.id === model || (i.id === 'vad' && has('vad')),
    }));
    a.engine = { id: engine, why: '' };
    a.model = { id: model, why: model && model !== chosen ? `the ${AUDIO_ITEMS.find((i) => i.id === chosen).name} model is not downloaded` : '' };
    a.ready = !!(engine && model);
    a.used = AUDIO_ITEMS.filter((i) => has(i.id)).reduce((n, i) => n + i.size, 0)
      + Object.values(AU.jobs).reduce((n, j) => n + (j.got || 0), 0);
  }
  function audioTick(id) {
    const item = AUDIO_ITEMS.find((i) => i.id === id);
    const job = AU.jobs[id];
    if (!job || job.state !== 'downloading') return;
    job.got = Math.min(item.size, job.got + item.size / 8);
    job.rate = 12.5 * MB;
    if (job.got >= item.size) {
      clearInterval(AU.timers[id]);
      job.state = 'checking';
      setTimeout(() => {
        delete AU.jobs[id];
        AU.installed.add(id);
        if (item.kind === 'model' && !AU.installed.has(S.settings.audio_model)) S.settings.audio_model = id;
        audioState();
        bump();
      }, 150);
    }
    audioState();
    bump();
  }
  function audioDownload(id) {
    AU.jobs[id] = { state: 'downloading', got: (AU.jobs[id] && AU.jobs[id].got) || 0, total: AUDIO_ITEMS.find((i) => i.id === id).size, rate: 0, error: '' };
    clearInterval(AU.timers[id]);
    AU.timers[id] = setInterval(() => audioTick(id), globalThis.__audioStep || 120);
  }
  // As hotkeys.py writes a key (a few of them).
  function keyName(vk) {
    if (vk >= 65 && vk <= 90) return String.fromCharCode(vk);
    if (vk >= 48 && vk <= 57) return String.fromCharCode(vk);
    if (vk >= 112 && vk <= 135) return `F${vk - 111}`;
    return { 32: 'Space', 19: 'Pause', 45: 'Insert' }[vk] || '';
  }
  const old = query.get('ocr') === 'old';
  const ENGINES = {
    builtin: old
      ? { ok: false, why: 'its ONNX Runtime needs Microsoft’s C++ runtime 14.40 or later, and this Python came with an older one (vcruntime140.dll 14.38.33135.0)' }
      : { ok: true, why: 'offline, in the engine folder: Japanese, Chinese and English (PP-OCRv5)' },
    windows: { ok: true, why: 'offline, Windows’ own; its languages here: 日本語, English (United States)', languages: [['ja', '日本語'], ['en-US', 'English (United States)']] },
    lens: { ok: true, why: 'online: each picture of the box is sent to Google' },
  };
  function lookAtReaders() {
    setTimeout(() => {
      S.screen.engines = JSON.parse(JSON.stringify(ENGINES));
      S.screen.auto = old ? 'windows' : 'builtin';
      bump();
    }, 80);
  }
  // As the app does: the Screen tab chosen before, the screen reader is running, and has looked.
  if (S.mode === 'screen') {
    S.screen.active = true;
    S.screen.running = true;
    lookAtReaders();
  }
  let waiting = [];
  const copy = () => JSON.parse(JSON.stringify(S));
  function bump() {
    S.version += 1;
    S.settings.mode = S.mode;
    const now = waiting;
    waiting = [];
    for (const answer of now) answer(copy());
  }
  // Line translation (linetrans.py): the game in front of the tab, and Sluka's languages.
  S.translate = { game: 'sakura.exe', key: 'sakura.exe', lang: '', chosen: '', last: {},
    langs: [{ id: 'ja', name: 'Japanese', sluka: true }, { id: 'ko', name: 'Korean', sluka: false }] };
  if (query.get('xlate') === 'failed') Object.assign(S.translate, { lang: 'ja', chosen: 'ja',
    last: { ok: false, error: 'Google Translate did not answer in time', at: 1, ms: 12000 } });
  S.karaoke = { on: !!S.settings.karaoke, pid: 4242, game: 'sakura.exe', lines: 3, last: { beats: 21, pauses: 2, voiced: 2.4, game: 'sakura.exe' }, now: null };
  const MILES = [['streak-7', 'Steady Learner', 'A 7-day streak', 'streak', true], ['streak-100', 'Sluka Enthusiast', 'A 100-day streak', 'streak', false],
    ['read-1k', 'Book Club Member', '1,000 words read in a day', 'read', true], ['read-5k', 'Bookworm', '5,000 words read in a day', 'read', true],
    ['listen-1h', 'Good Listener', 'An hour listened in a day', 'listen', true], ['anki-100', 'Anki Enjoyer', '50 Anki reviews in a day', 'anki', true],
    ['anki-500', 'Card Shark', '250 Anki reviews in a day', 'anki', false], ['level-10', 'Rising Star', 'Reached level 10', 'special', true],
    ['play-1h', 'Press Start', 'An hour of games played with Sluka', 'play', true], ['play-5h', 'Side Quester', '5 hours of games played with Sluka', 'play', false],
    ['balance-bronze', 'All-Rounder', 'Bronze or better in all four achievements', 'balance', true],
    ['balance-gold', 'Well Balanced', 'Gold or better in all four achievements', 'balance', false],
    ['rival-1', 'Rival Hunter', 'Conquered a secret rival', 'special', false],
    ['top-25', 'Contender', 'In the top 25 of a day’s EXP ranking', 'rank', true], ['top-1', 'Champion of the Day', 'First in a day’s EXP ranking', 'rank', false]];
  // (each one's difficulty, as social.py's DIFFICULTY)
  const MILE_TIERS = { 'streak-7': 1, 'streak-100': 4, 'read-1k': 1, 'read-5k': 2, 'listen-1h': 1, 'anki-100': 1, 'anki-500': 2, 'level-10': 1,
    'play-1h': 1, 'play-5h': 2, 'balance-bronze': 2, 'balance-gold': 3, 'rival-1': 2, 'top-25': 2, 'top-1': 5 };
  const SECRETS = [['detective', 'Detective', 'Kept an eye on others...'], ['old', 'As old as Time', 'Was there when it all began.'],
    ['card-whisperer', 'Card Whisperer', 'Heard what the cards were whispering.'], ['projectionist', 'Projectionist', 'Stopped the film for a single word.'],
    ['midnight-showing', 'Midnight Showing', 'Caught the late show.'], ['night-owl', 'Night Owl', 'Studied while the world was asleep...'],
    ['interior-designer', 'Interior Designer', 'Could not settle on just one look.']];
  // Your last 30 days of EXP (a fixed made-up month: the chart's own test).
  const DAILY = Array.from({ length: 30 }, (_, i) => ({ day: new Date(Date.UTC(2026, 10, 6 + i)).toISOString().slice(0, 10),
    exp: [0, 1, 2].includes(i % 9) && i % 4 === 0 ? 0 : 12000 + ((i * 7919) % 31) * 1500 + (i === 21 ? 60000 : 0) }));
  const SOCIAL = { stone: query.get('stone') || '', title: '', public: { read: false, listen: false, anki: false, known: false, learn: false, ratio: false, achievements: false, milestones: true, languages: false }, ranked: true,
    banner: '', fit: { x: 50, y: 50, zoom: 1 }, pictureFit: { x: 50, y: 50, zoom: 1 }, colours: { bar: '', chart: '', icons: '' }, frame: { style: 'crystal', gem: '' },
    // (accepted as it comes, but where a test asks: ?accepted=0 not yet, ?accepted=changed the texts changed since)
    accepted: !['0', 'changed'].includes(query.get('accepted')) };
  globalThis.__social = SOCIAL;
  globalThis.__S = S;
  globalThis.__bump = bump;
  audioState();
  globalThis.__audio = { AU, audioState };
  const PROCESSES = [
    { pid: 4242, title: '桜の詩', exe: 'sakura.exe', path: 'C:\\Games\\Sakura\\sakura.exe', bits: 32, known: true, current: false },
    { pid: 77, title: 'Admin game', exe: 'admingame.exe', path: 'C:\\Games\\Admin\\admingame.exe', bits: 64, known: false, current: false },
  ];

  // Bars 2 to 5 (0.22.0, bars.py): as the app tells them -- ?bars=no where it can show only one, ?bars=3 three.
  const BARS = {
    count: Number(query.get('bars')) || 1, most: query.get('bars') === 'no' ? 1 : 5,
    bars: [2, 3, 4, 5].map((n) => ({ n, lang: n === 2 ? 'es' : '', translator: 'google', on: false, last: {} })),
    langs: [{ id: 'ja', name: 'Japanese', sluka: true }, { id: 'es', name: 'Spanish', sluka: false }, { id: 'fr', name: 'French', sluka: false }],
    keys: { deepl: false, deepl_end: '', microsoft: false, microsoft_end: '', microsoft_region: '' },
  };
  const barsState = () => ({ ...JSON.parse(JSON.stringify(BARS)), shown: BARS.most > 1 ? BARS.count : 1, on: barOn });
  globalThis.__bars = BARS;

  globalThis.__slukaShim = {
    api: async (name, body = {}) => {
      __calls.push([name, JSON.parse(JSON.stringify(body))]);
      switch (name) {
        case 'companion/state':
          return query.get('companion') === 'none' ? { on: false, shown: true }
            : { on: true, shown: query.get('companion') !== 'hidden', notify: query.get('notify') === '1', lang: query.get('lang') || 'en', languages: ['en', 'ja', 'es'],
              name: 'Test companion', rev: 'abcdef123456',
              base: '/__sluka__/companion/abcdef123456/' };
        case 'bars/state':
          if (query.get('bars') === 'none') throw new Error('404');
          return barsState();
        case 'bars/count':
          BARS.count = Math.max(1, Math.min(5, body.count));
          return barsState();
        case 'bars/set': {
          const bar = BARS.bars.find((b) => b.n === body.n);
          if (body.lang !== undefined) bar.lang = body.lang;
          if (body.translator !== undefined) bar.translator = body.translator;
          return { ok: true, ...barsState() };
        }
        case 'bars/keys': {
          for (const k of ['deepl', 'microsoft']) {
            if (body[k] === undefined) continue;
            if (body[k] && body[k].length < 8) return { ok: false, error: `That does not look like a ${k === 'deepl' ? 'DeepL' : 'Microsoft Translator'} key.`, ...barsState() };
            BARS.keys[k] = !!body[k];
            BARS.keys[`${k}_end`] = body[k] ? body[k].slice(-4) : '';
          }
          if (body.microsoft_region !== undefined) BARS.keys.microsoft_region = body.microsoft_region;
          return { ok: true, ...barsState() };
        }
        case 'bar/status':
          return { on: barOn };
        case 'bar/toggle':
          barOn = !barOn;
          return { on: barOn };
        case 'games/state':
          if (body.brief) {
            return { version: S.version, mode: S.mode, game: S.game && { exe: S.game.exe, state: S.game.state }, selected: S.selected.length,
              engine: !S.engine.error, vision: { window: S.vision.target ? S.vision.target.title : '', status: S.vision.status.state }, karaoke: !!S.settings.karaoke, social: !!S.settings.social };
          }
          if (body.wait && body.since === S.version) return new Promise((answer) => waiting.push(answer));
          return copy();
        case 'games/mode':
          S.mode = body.mode;
          if (body.mode === 'clipboard') S.clipboard.watching = true;
          S.screen.active = body.mode === 'screen';
          S.screen.running = S.screen.active;
          if (S.screen.active) lookAtReaders();
          else S.screen.target = null;
          S.vision.active = body.mode === 'vision';
          S.vision.running = S.vision.active;
          bump();
          return { ok: true, mode: body.mode };
        case 'games/vision-engines':
          S.vision.engines = {
            lens: { ok: true, why: 'online: each picture of the box is sent to Google' },
            builtin: { ok: true, why: 'offline, in the engine folder' },
            windows: { ok: false, why: 'Windows has no OCR for ja here' },
          };
          bump();
          return { ok: true };
        case 'games/vision-pick':
          S.vision.picking = 10;
          bump();
          return { ok: true, picking: true };
        case 'games/vision-read':
        case 'games/vision-clear':
        case 'games/vision-forget':
          return { ok: true };
        case 'games/ocr-engines':
          lookAtReaders();
          return { ok: true };
        case 'games/ocr-keys-listen':
          S.screen.listening = !!body.on;
          bump();
          return { ok: true };
        case 'games/ocr-key': {
          S.screen.listening = false;
          const slot = S.screen.keys[body.action];
          if (body.clear) {
            Object.assign(slot, { key: '', error: '', held: false, note: '' });
            bump();
            return { ok: true, key: '' };
          }
          const name = keyName(body.vk);
          const mods = [['Ctrl', body.ctrl], ['Alt', body.alt], ['Shift', body.shift], ['Win', body.win]].filter(([, on]) => on).map(([m]) => m);
          const printable = !/^F\d+$|^Pause$|^Insert$/.test(name);
          if (!name) return { ok: false, error: 'that key cannot be one' };
          if (printable && !(body.ctrl || body.alt || body.win)) return { ok: false, error: `${name} alone types: take it with Ctrl or Alt` };
          const key = [...mods, name].join('+');
          const note = body.ctrl && body.alt && printable
            ? `${key}: Ctrl+Alt is AltGr on many keyboards, so AltGr+${name} types nothing while Sluka has it (Ctrl+Shift or Alt+Shift keep AltGr free)` : '';
          Object.assign(slot, { key, error: '', held: true, note });
          bump();
          return { ok: true, key };
        }
        case 'games/ocr-select':
          S.screen.selecting = true;
          bump();
          setTimeout(() => {
            S.screen.selecting = false;
            S.screen.target = { hwnd: 42420, pid: 4242, title: '桜の詩', class: 'GameWindow', exe: 'sakura.exe', box: [50, 350, 600, 110],
              client: [700, 500], state: 'watching', status: 'waiting', status_text: '', engine: S.settings.ocr_engine === 'auto' ? S.screen.auto : S.settings.ocr_engine,
              how: 'screen', since: Date.now() / 1000, error: '', kept: true };
            S.screen.last = { text: '今日はいい天気ですね\n散歩に行こうか', engine: S.screen.target.engine, ms: 140, at: Date.now() / 1000, lines: 2 };
            S.screen.excluded = true;
            S.screen.kept = 1;
            S.last = { text: '今日はいい天気ですね散歩に行こうか', at: Date.now() / 1000, from: 'screen' };
            bump();
          }, 400);
          return { ok: true };
        case 'games/ocr-cancel':
          S.screen.selecting = false;
          bump();
          return { ok: true };
        case 'games/ocr-once':
          S.screen.last = { ...S.screen.last, text: '空がとても青い', at: Date.now() / 1000 };
          bump();
          return { ok: true };
        case 'games/ocr-stop':
          S.screen.target.state = 'stopped';
          bump();
          return { ok: true };
        case 'games/ocr-start':
          S.screen.target.state = 'watching';
          bump();
          return { ok: true };
        case 'games/ocr-forget':
          S.screen.target.kept = false;
          S.screen.kept = 0;
          bump();
          return { ok: true };
        case 'games/processes':
          return { ok: true, processes: PROCESSES, admin: false };
        case 'games/rescan':
          if (S.mode === 'screen') lookAtReaders();
          if (S.engine.error && globalThis.__fixed) S.engine = { ...ENGINE };
          bump();
          return { ok: !S.engine.error, engine: S.engine };
        case 'games/attach': {
          const p = PROCESSES.find((x) => x.pid === body.pid);
          if (p.pid === 77 && !body.elevate) {
            const answer = { ok: false, admin: true, error: 'admingame.exe runs as administrator. Sluka can put its hook in as administrator: Windows asks you first.' };
            S.attach = { ...answer, pid: 77, at: Date.now() / 1000 };
            bump();
            return answer;
          }
          S.attach = null;
          S.mode = 'game';
          S.game = { pid: body.pid, pids: [body.pid], connected: [], exe: p.exe, title: p.title, path: p.path, bits: p.bits, state: 'attaching',
            since: Date.now() / 1000, error: '', engine: '', codes: [], remembered: false, auto: true, pchooks: false, elevated: !!body.elevate };
          S.engine.running = true;
          bump();
          return { ok: true };
        }
        case 'games/detach':
          S.game = null;
          S.threads = [];
          S.selected = [];
          bump();
          return { ok: true };
        case 'games/select': {
          if (body.only) S.selected = body.on ? [body.id] : [];
          else if (body.on && !S.selected.includes(body.id)) S.selected.push(body.id);
          else if (!body.on) S.selected = S.selected.filter((id) => id !== body.id);
          S.picked = S.selected.length ? 'you' : '';
          bump();
          return { ok: true, selected: S.selected };
        }
        case 'games/hookcode':
          if (!/@/.test(body.code || '') || /\s/.test(body.code.trim())) return { ok: false, error: 'That is not a hook code.' };
          S.game.codes.push(body.code.trim());
          bump();
          return { ok: true, code: body.code.trim() };
        case 'games/pchooks':
          S.game.pchooks = !!body.on;
          bump();
          return { ok: true };
        // Sluka game & social (social.py): a profile, as the app makes one from Sluka's numbers.
        case 'social/profile': {
          if (query.get('profile') === 'error') return { ok: false, preview: true, error: 'Sluka’s engine did not answer: it may still be starting', public: SOCIAL.public, ranked: SOCIAL.ranked, accepted: SOCIAL.accepted };
          const level = Number(query.get('level') || 57);
          // Your standing and whether you are a moderator: the preview server's (socialpreview.py), as social.py asks it.
          const room = query.get('room') || (globalThis.__room ||= Math.random().toString(36).slice(2));
          const mod = await (await fetch(`/social/mod-state?room=${room}`, { method: 'POST', body: '{}' })).json();
          const tiers = ['gray', 'green', 'cyan', 'blue', 'purple', 'magenta', 'pink', 'yellow', 'orange', 'red'];
          const roman = { 1: 'I', 2: 'II', 3: 'III', 7: 'VII', 8: 'VIII', 9: 'IX', 10: 'X', 21: 'XXI' }[Math.floor(level / 100)] || '';
          return {
            ok: true, preview: true, name: query.get('name') ?? 'Akira', exp: 6_123_456, since: 1764892800,
            level: { level, into: 213_400, need: 481_800, total: 5_910_056, tier: tiers[Math.floor((level % 100) / 10)], prestige: Math.floor(level / 100), roman },
            totals: { read: 182_340, listen_h: 140.5, anki: 6210, known: 3480, learn_h: 301.2 },
            langs: [{ id: 'ja', label: 'Japanese' }, { id: 'ko', label: 'Korean' }], first: '2026-01-15',
            achievements: [
              { key: 'read', name: 'Words read', unit: 'words', value: 182_340, gem: 'gold', reached: 3, marks: [10000, 50000, 100000, 250000, 500000, 1000000, 2500000, 5000000, 10000000], next: 250000, next_gem: 'emerald' },
              { key: 'listen', name: 'Hours listened', unit: 'hours', value: 140.5, gem: 'gold', reached: 3, marks: [10, 50, 100, 250, 500, 1000, 2500, 5000, 10000], next: 250, next_gem: 'emerald' },
              { key: 'anki', name: 'Anki reviews', unit: 'reviews', value: 6210, gem: 'gold', reached: 3, marks: [500, 2500, 5000, 12500, 25000, 50000, 125000, 250000, 500000], next: 12500, next_gem: 'emerald' },
              { key: 'known', name: 'Words known', unit: 'words', value: 3480, gem: 'emerald', reached: 4, marks: [500, 1000, 2500, 5000, 10000, 20000, 35000, 50000, 75000], next: 5000, next_gem: 'diamond' },
            ],
            public: SOCIAL.public, ranked: SOCIAL.ranked,
            ratio: { listen_h: 140.5, read_h: 229.2, listen_exp: 505800, read_exp: 4558500 },
            licensed: query.get('licensed') === '1', picture: SOCIAL.picture || '', picture_fit: { ...SOCIAL.pictureFit },
            picture_next: SOCIAL.pictureNext || 0, picture_review: { status: SOCIAL.picture ? 'open' : '', reason: '' }, banner: SOCIAL.banner, banner_fit: { ...SOCIAL.fit }, colours: { ...SOCIAL.colours }, frame: { ...SOCIAL.frame },
            accepted: SOCIAL.accepted, terms_changed: !SOCIAL.accepted && query.get('accepted') === 'changed',
            standing: mod.standing, moderator: mod.moderator,
            stone: SOCIAL.stone, stones: ['bronze', 'silver', 'gold', 'emerald'],
            milestones: MILES.map(([key, title, what, kind, got]) => ({ key, title, what, kind, got, tier: MILE_TIERS[key] || 1 })), streak: 39,
            played_h: 3.2, daily_exp: DAILY,
            // The secret milestones found (social.py's secrets): As old as Time, as everyone trying the preview has it;
            // Detective too with ?secrets=all.
            secrets: SECRETS.filter(([key]) => (key === 'old' && query.get('secrets') !== 'none') || query.get('secrets') === 'all').map(([key, title, what]) => ({ key, title, what, kind: 'secret', tier: 'secret', got: true })),
            title: SOCIAL.title, title_text: ([...MILES, ...SECRETS].find((m) => m[0] === SOCIAL.title) || [])[1] || '',
            rival: query.get('rival') === 'won'
              ? { week: '2026-W49', rival: 3, conquered: true, conquered_at: 1764900000, week_lead: { who: 'you', pct: 4 }, caught: 100,
                read: { who: 'you', pct: 12 }, listen: { who: 'rival', pct: null }, boost: { active: true, until: 1764986400, now: 2400 }, bonus_exp: 0 }
              : { week: '2026-W49', rival: 2, conquered: false, conquered_at: 0, week_lead: { who: 'rival', pct: 18 }, caught: 64,
                read: { who: 'rival', pct: 15 }, listen: { who: 'you', pct: 28 }, boost: { active: false, until: 0, now: 0 }, bonus_exp: 0 },
          };
        }
        case 'social/groups': case 'social/group': case 'social/public-groups': case 'social/group-lookup':
        case 'social/group-create': case 'social/group-join': case 'social/group-cancel': case 'social/group-leave':
        case 'social/group-answer': case 'social/group-remove': case 'social/group-change': case 'social/preview-reset':
        case 'social/person': case 'social/ranking': case 'social/report': case 'social/tag-presets': case 'social/group-tags':
        case 'social/group-picture': case 'social/doc':
        case 'social/standing': case 'social/mod-state': case 'social/appeal': case 'social/mod-redeem': case 'social/mod-queue':
        case 'social/mod-act': case 'social/mod-appeal': case 'social/preview-standing':
        case 'social/find-groups': case 'social/group-banner': case 'social/mod-make-key': case 'social/mod-review': {
          // The groups: the real preview server, run by the test's site (socialpreview.py).
          const room = query.get('room') || (globalThis.__room ||= Math.random().toString(36).slice(2));
          const got = await fetch(`/social/${name.slice(7)}?room=${room}&licensed=${query.get('licensed') === '1' ? 1 : 0}`,
            { method: 'POST', body: JSON.stringify(body) });
          return got.json();
        }
        case 'social/title':
          if (body.key && !MILES.some((m) => m[0] === body.key && m[4]) && !(body.key === 'old' || (body.key === 'detective' && query.get('secrets') === 'all'))) {
            return { ok: false, error: 'a title you have earned' };
          }
          SOCIAL.title = body.key;
          return { ok: true, title: body.key };
        case 'social/stone':
          if (body.gem && !['bronze', 'silver', 'gold', 'emerald'].includes(body.gem)) return { ok: false, error: 'a stone you have unlocked' };
          SOCIAL.stone = body.gem;
          return { ok: true, stone: body.gem };
        case 'social/picture':
          if (query.get('licensed') !== '1') return { ok: false, error: 'a profile picture is for licence holders' };
          if (SOCIAL.pictureNext > Date.now() / 1000) return { ok: false, error: 'a new picture once every 24 hours: again in 24 hours' };
          SOCIAL.picture = body.data;
          SOCIAL.pictureFit = { x: 50, y: 50, zoom: 1, ...(body.fit || {}) };
          SOCIAL.pictureNext = Date.now() / 1000 + 86400;
          return { ok: true, picture: body.data, picture_fit: { ...SOCIAL.pictureFit }, picture_next: SOCIAL.pictureNext, review: 'open' };
        case 'social/picture-fit':
          if (!SOCIAL.picture) return { ok: false, error: 'there is no picture' };
          SOCIAL.pictureFit = { x: 50, y: 50, zoom: 1, ...(body.fit || {}) };
          return { ok: true, picture_fit: { ...SOCIAL.pictureFit } };
        case 'social/picture-remove':
          SOCIAL.picture = '';
          return { ok: true, picture: '' };
        case 'social/banner':
          if (query.get('licensed') !== '1') return { ok: false, error: 'a banner is for licence holders' };
          if (body.adult !== true) return { ok: false, error: 'say that you are 18 or older' };
          SOCIAL.banner = body.data;
          SOCIAL.fit = { x: 50, y: 50, zoom: 1, ...(body.fit || {}) };
          return { ok: true, banner: body.data, banner_fit: { ...SOCIAL.fit } };
        case 'social/banner-fit':
          if (!SOCIAL.banner) return { ok: false, error: 'there is no banner' };
          SOCIAL.fit = { x: 50, y: 50, zoom: 1, ...(body.fit || {}) };
          return { ok: true, banner_fit: { ...SOCIAL.fit } };
        case 'social/accept':
          if (body.accept !== true) return { ok: false, error: 'accept the privacy policy and the community guidelines to use Sluka social' };
          if (body.age16 !== true) return { ok: false, error: 'Sluka social is for people aged 16 or older' };
          SOCIAL.accepted = true;
          return { ok: true, accepted: true };
        case 'social/frame': {
          const stones = ['bronze', 'silver', 'gold', 'emerald'];
          if (!['crystal', 'gem', 'none'].includes(body.style)) return { ok: false, error: 'no such frame' };
          if (body.style === 'gem' && !stones.includes(body.gem || 'emerald')) return { ok: false, error: 'a gem you have unlocked' };
          SOCIAL.frame = { style: body.style, gem: body.style === 'gem' ? body.gem || 'emerald' : SOCIAL.frame.gem };
          return { ok: true, frame: { ...SOCIAL.frame } };
        }
        case 'social/colours':
          if (!['bar', 'chart', 'icons'].includes(body.part)) return { ok: false, error: 'no such part' };
          if (body.colour && !/^#[0-9a-f]{6}$/i.test(body.colour)) return { ok: false, error: 'a colour as #rrggbb' };
          SOCIAL.colours[body.part] = (body.colour || '').toLowerCase();
          return { ok: true, colours: { ...SOCIAL.colours } };
        case 'social/banner-remove':
          SOCIAL.banner = '';
          SOCIAL.fit = { x: 50, y: 50, zoom: 1 };
          return { ok: true, banner: '', banner_fit: { ...SOCIAL.fit } };
        case 'social/public':
          SOCIAL.public[body.stat] = !!body.public;
          return { ok: true, public: { ...SOCIAL.public } };
        case 'social/ranked':
          SOCIAL.ranked = !!body.ranked;
          return { ok: true, ranked: SOCIAL.ranked };
        case 'games/translate-game':
          S.translate.lang = S.translate.chosen = body.lang || '';
          if (body.lang) S.settings.translate_lang = body.lang;
          bump();
          return { ok: true, game: 'sakura.exe', lang: body.lang || '' };
        case 'games/karaoke-reset':
          return { ok: true, game: 'sakura.exe' };
        case 'games/settings':
          Object.assign(S.settings, body.settings || {});
          S.karaoke.on = !!S.settings.karaoke;
          audioState();
          bump();
          return { ok: true, settings: S.settings };
        case 'games/pick':
          S.picking = 10;
          bump();
          return { ok: true };
        case 'games/cancel-pick':
          S.picking = 0;
          bump();
          return { ok: true };
        case 'games/audio-download': {
          const item = AUDIO_ITEMS.find((i) => i.id === body.id);
          if (item.only === 'ja' && audioLang !== 'ja') return { ok: false, error: 'The Japanese model is offered when Japanese is one of your languages in Sluka.' };
          if (globalThis.__audioFail) {
            AU.jobs[body.id] = { state: 'failed', got: 0, total: item.size, rate: 0, error: globalThis.__audioFail };
          } else {
            audioDownload(body.id);
            if (item.kind === 'engine' && !AU.installed.has('vad')) audioDownload('vad');
          }
          audioState();
          bump();
          return { ok: true, queued: true };
        }
        case 'games/audio-stop-download':
          clearInterval(AU.timers[body.id]);
          if (AU.jobs[body.id]) Object.assign(AU.jobs[body.id], { state: 'stopped', rate: 0 });
          audioState();
          bump();
          return { ok: true };
        case 'games/audio-remove':
          clearInterval(AU.timers[body.id]);
          delete AU.jobs[body.id];
          AU.installed.delete(body.id);
          audioState();
          bump();
          return { ok: true };
        case 'games/audio-remove-all':
          for (const t of Object.values(AU.timers)) clearInterval(t);
          AU.jobs = {};
          AU.installed.clear();
          Object.assign(S.audio, { listening: false, status: { state: 'stopped', text: 'Stopped: everything audio subtitles had downloaded was removed.' } });
          audioState();
          bump();
          return { ok: true };
        case 'games/audio-listen': {
          const p = PROCESSES.find((x) => x.pid === body.pid);
          Object.assign(S.audio, { listening: true, target: { pid: p.pid, pids: [p.pid], exe: p.exe, title: p.title },
            status: { state: 'starting', text: '' } });
          bump();
          setTimeout(() => {
            S.audio.status = { state: 'listening', text: '' };
            S.audio.vad = true;
            S.audio.engine_info = nvidia ? { card: 'NVIDIA GeForce GTX 1660', cc: '7.5', gpu: true, archs: '', engine: 'engine-nvidia' } : { gpu: false };
            bump();
          }, 300);
          setTimeout(() => {
            S.audio.last = { text: '今日はいい天気ですね', at: Date.now() / 1000, ms: 820, seconds: 1.6, heard: '' };
            S.audio.heard = 1;
            S.last = { text: '今日はいい天気ですね', at: Date.now() / 1000, from: 'audio' };
            bump();
          }, 700);
          return { ok: true };
        }
        case 'games/audio-stop':
          Object.assign(S.audio, { listening: false, status: { state: 'stopped', text: '' } });
          bump();
          return { ok: true };
        case 'games/audio-test': {
          if (S.audio.listening) return { ok: false, error: 'Stop listening first: the test needs the graphics card (or processor) to itself.' };
          const engine = S.audio.engine.id;
          const model = S.audio.model.id;
          S.audio.bench = { state: 'running', engine, model };
          bump();
          setTimeout(() => {
            const quick = globalThis.__benchQuick;
            S.audio.bench = quick
              ? { state: 'done', engine, model, advice: '30', full_ms: 1180, mid_ms: 620, line_ms: 260, card: 'NVIDIA GeForce RTX 4070', cc: '8.9', archs: '520',
                text: 'This PC keeps up in Whisper’s own 30-second window, its most accurate: keep it.' }
              : { state: 'done', engine, model, advice: '5', full_ms: 4239, mid_ms: 2189, line_ms: 756, card: 'NVIDIA GeForce GTX 1660', cc: '7.5', archs: '520',
                text: 'Only the 5-second window keeps up here with this model; it is the quickest, but a large model can miss words in it.  A smaller model in a longer window is worth a try.  whisper.cpp built this NVIDIA engine for older cards (architecture 520); your NVIDIA GeForce GTX 1660 (7.5) runs it more slowly than a build for it would.' };
            bump();
          }, 300);
          return { ok: true, running: true };
        }
        case 'games/audio-pick':
          S.audio.picking = 10;
          bump();
          return { ok: true, picking: true };
        default:
          return { ok: true };
      }
    },
  };
})();
