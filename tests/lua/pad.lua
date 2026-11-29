--[[
A game controller in mpv, as the engine sends its presses (app/web/mpv-engine.js
padRun): the line's words stepped through and opened, known, played on, on into
the next line; the panel opened, gone round and pressed, scrolled; a level a
press at a time; the video's own buttons; and whether the window has the focus.

    texlua pad.lua /path/to/sluka.lua [windows|linux]
]]

local here = arg[0]:match('^(.*)[/\\]') or '.'
local H = dofile(here .. '/fake_mpv.lua')
local script = assert(arg[1], 'the script to run')
local platform = arg[2] or 'windows'

local failures = 0
local function check(ok, what)
    if ok then
        print('  ok   ' .. what)
    else
        failures = failures + 1
        print('  FAIL ' .. what)
    end
end

local function only(list, t)
    local out = {}
    for _, m in ipairs(list) do if m.t == t then out[#out + 1] = m end end
    return out
end

local function osd() local o = H.osd[#H.osd] return o and o.text or '' end
local function ran(name, arg1)
    for i = #H.commands, 1, -1 do
        local c = H.commands[i]
        if c[1] == name and (arg1 == nil or c[2] == arg1) then return true end
    end
    return false
end

local tmp = os.getenv('SLUKA_TEST_TMP') or '/tmp'
H.config_dir = tmp .. '/mpv'
H.listing = { [tmp .. '/mpv/fonts'] = {} }
H.props['platform'] = platform
H.props['mpv-version'] = 'mpv 0.38.0'
H.props['options/input-ipc-server'] = ''
H.props['input-ipc-server'] = ''
H.props['sub-visibility'] = true
H.props['pause'] = false
H.props['sub-text'] = ''
H.props['sub-delay'] = 0
H.props['current-tracks/sub/lang'] = 'eng'
H.props['current-tracks/sub/codec'] = 'ass'
H.props['display-hidpi-scale'] = 1
H.props['osd-dimensions'] = { w = 1920, h = 1080 }
H.props['path'] = 'F:\\videos\\episode.mkv'
H.props['focused'] = true
H.env.LOCALAPPDATA = tmp
if platform == 'windows' then H.dirs[tmp .. '\\sluka-desktop\\mpv'] = true end

local function face(name, wa, wd) return { name = name, wa = wa, wd = wd, ha = wa, hd = wd } end
local LOOK = {
    cjk = false, size = 1, pos = 8, bg = 0.84, light = false, line_height = 1.34, spacing = 0.01, spaced = true,
    anki_key = 'p', say_key = 'v', ask_key = 'f',
    fonts = { cc = { 'Segoe UI', 'sans-serif' }, ui = { 'Segoe UI', 'sans-serif' }, word = { 'Georgia', 'serif' } },
    font_lang = '', ui_font = 'Segoe UI', scale = 1, theme = 'dark', hover_delay = 0.12,
    words = { ['0'] = { fill = { '3b82f6', 0.4 } }, ['1'] = { fill = { 'f7a800', 0.522 } }, ['2'] = { fill = { 'f7a800', 0.348 } },
        ['3'] = { fill = { 'f7a800', 0.209 }, line = 'f7a800' }, ['4'] = { line = 'f7a800' } },
    panel = { new = 'a7c7fb', levels = { 'facb66', 'fcdc99', 'fdeac2', 'fef5e0' }, lines = { 'a87200', 'a87200' }, fade = false },
    keys = { ['0'] = '0', ['1'] = '1', ['2'] = '2', ['3'] = '3', ['4'] = '4', ['5'] = 'k', ['6'] = 'x' },
    text = { known = 'Known', ignore = 'Ignore', also = 'Also',
        labels = { ['0'] = 'New', ['1'] = 'Level 1', ['2'] = 'Level 2', ['3'] = 'Level 3', ['4'] = 'Level 4', ['5'] = 'Known', ['6'] = 'Ignored' } },
    faces = {
        cc = { P = face('Segoe UI', 1.0723, 0.2654), G = face('Segoe UI', 1.0723, 0.2654) },
        ui = { P = face('Segoe UI', 1.0723, 0.2654), G = face('Segoe UI', 1.0723, 0.2654) },
        word = { P = face('Georgia', 0.9171, 0.2192), G = face('Georgia', 0.9171, 0.2192) },
    },
}

print('the script, and whether its window has the focus')
H.load(script)
check(#H.errors == 0, 'it loads without an error')
H.app_says({ t = 'hello', app = '0.16.3' })
local hello = only(H.said(), 'hello')[1]
check(hello and hello.focused == true, 'its hello says the window has the focus')
H.set_prop('focused', false)
local focus = only(H.said(), 'focus')[1]
check(focus and focus.on == false, 'and the app is told when it no longer has')
H.set_prop('focused', true)
H.said()

H.app_says({ t = 'ready', v = 2, lang = 'en', lang_name = 'English', quiet = true, look = LOOK })
H.said()
local ov_card = H.overlays[2]

local function a_line(text, toks)
    H.set_prop('sub-text', text)
    local lines = only(H.said(), 'line')
    local line = lines[#lines]
    H.app_says({ t = 'tokens', id = line and line.id or 0, toks = toks })
    return line and line.id or 0
end
local function entry_for(id, tok, key, extra)
    local e = { t = 'entry', id = id, tok = tok, key = key, st = 0, label = 'New', head = { { t = key } }, reading = {},
        lead = 'a meaning', more = {}, senses = { 'a meaning' }, also = {}, rank = '', none = '' }
    for k, v in pairs(extra or {}) do e[k] = v end
    H.app_says(e)
    return e
end
local function press(act, extra)
    local m = { t = 'pad', act = act, button = 'right' }
    for k, v in pairs(extra or {}) do m[k] = v end
    H.app_says(m)
    return H.said()
end

print('the D-pad along a line')
local id1 = a_line('Hello brave new world', {
    { s = 0, e = 5, key = 'hello', st = 0 }, { s = 6, e = 11, key = 'brave', st = 1 },
    { s = 12, e = 15, key = 'new', st = 5 }, { s = 16, e = 21, key = 'world', st = 0 } })
local said = press('next')
local ask = only(said, 'lookup')[1]
check(ask and ask.tok == 1 and ask.key == 'hello' and ask.step == true and not ask.pin, 'Right opens the first new word, in its small card, as a step')
check(H.props['pause'] == true, 'and the video waits, as it does for a word pointed at')
entry_for(id1, 1, 'hello')
check((ov_card.shown or '') ~= '' and (ov_card.shown or ''):find('{=panel-', 1, true) == nil, 'its small card is drawn')
said = press('next')
ask = only(said, 'lookup')[1]
check(ask and ask.tok == 2, 'Right again: the next word that is not known')
said = press('next')
ask = only(said, 'lookup')[1]
check(ask and ask.tok == 4, 'past a known one')
said = press('prev', { button = 'left' })
ask = only(said, 'lookup')[1]
check(ask and ask.tok == 2, 'Left: back')
said = press('nextKnown')
ask = only(said, 'lookup')[1]
check(ask and ask.tok == 3, 'R held and Right: the known word')
press('next', { button = 'right' })
said = press('next', { ['repeat'] = true })
check(not ran('sub-seek', '1'), 'held at the line\'s end, it goes no further')

print('on into the next line')
said = press('next')
check(ran('sub-seek', '1'), 'Right at the end goes on to the next line')
local id2 = a_line('Second line here', {
    { s = 0, e = 6, key = 'second', st = 5 }, { s = 7, e = 11, key = 'line', st = 3 }, { s = 12, e = 16, key = 'here', st = 0 } })
local landed = only(H.said(), 'lookup')[1]
check(landed and landed.tok == 2 and landed.step == true, 'its first new or learning word opens as its words come')

print('back past the first word, with no line before')
H.commands = {}
press('prev', { button = 'left' })
check(ran('sub-seek', '-1'), 'Left before the first goes back into the line before')
H.advance(1)
check(osd():find('no previous line', 1, true) ~= nil, 'none there: said so (' .. osd() .. ')')

print('Up: known; Down: play on')
id2 = a_line('Third line now', {
    { s = 0, e = 5, key = 'third', st = 0 }, { s = 6, e = 10, key = 'line', st = 3 }, { s = 11, e = 14, key = 'now', st = 5 } })
H.props['pause'] = false
said = press('next')
check(only(said, 'lookup')[1] and only(said, 'lookup')[1].tok == 1, 'the first word of the new line opened')
entry_for(id2, 1, 'third')
said = press('videoKnown', { resume = false })
local g = only(said, 'grade')[1]
check(g and g.key == 'third' and g.status == 5, 'Up files the open word known')
check(ov_card.shown == nil, 'and puts it away')
check(H.props['pause'] == true, 'the video held for it stays held')
press('videoExit')
check(H.props['pause'] == false, 'Down plays on')

print('auto-resume: the last new word known plays on')
H.app_says({ t = 'status', key = 'third', st = 5, label = 'Known' })
said = press('next')
local tok = only(said, 'lookup')[1]
check(tok and tok.tok == 2, 'the learning word opened')
check(H.props['pause'] == true, 'held for it')
said = press('videoKnown', { resume = true })
check(only(said, 'grade')[1] and only(said, 'grade')[1].key == 'line', 'known')
check(H.props['pause'] == false, 'nothing new left in the line: it plays on')

print('the word\'s panel: R held and X')
said = press('next')
press('ccWordBig')
said = H.said()
local pin = only(said, 'lookup')
local many = {}
for i = 1, 20 do many[i] = string.format('s-%02d a meaning long enough to take a row of its own', i) end
local e = entry_for(id2, 2, 'line', { senses = many })
check(H.bindings['sluka-unpin'] ~= nil, 'the panel is open, Esc puts it away')
check((ov_card.shown or ''):find('{=levels}', 1, true) ~= nil, 'its levels drawn')

print('round its buttons: L held and the D-pad')
press('panelNext')
check((ov_card.shown or ''):find('{=pad-mark}', 1, true) ~= nil, 'a button is marked')
press('panelNext')
said = press('panelPress')
local graded = only(said, 'grade')[1]
check(graded and graded.status == 1 and graded.key == 'line', 'L and A press the one marked: the first level')
H.app_says({ t = 'status', key = 'line', st = 1, label = 'Level 1' })

print('its meanings scrolled: R held and the D-pad')
H.app_says(e)
local drawn = ov_card.shown or ''
check(drawn:find('s-01', 1, true) ~= nil and drawn:find('s-20', 1, true) == nil, 'the first meanings shown, not all')
press('panelScrollDown', { share = 0.5 })
drawn = ov_card.shown or ''
check(drawn:find('s-01', 1, true) == nil and drawn:find('s-0[2-9]') ~= nil, 'scrolled down: the meanings further on')
press('panelScrollUp', { share = 0.5 })
check((ov_card.shown or ''):find('s-01', 1, true) ~= nil, 'and back up')
press('panelTall')
check(#H.errors == 0, 'the panel taller, without an error')

print('a level at a time: R held and B')
H.said()
press('cycleGrade')
check(osd():find('Level 2', 1, true) ~= nil, 'from 1, Level 2 is shown (' .. osd() .. ')')
press('cycleGrade')
check(osd():find('Level 3', 1, true) ~= nil, 'then Level 3')
check(#only(H.said(), 'grade') == 0, 'nothing set while the presses go on')
H.advance(1.3)
said = H.said()
local cycled = only(said, 'grade')
check(#cycled == 1 and cycled[1].status == 3 and cycled[1].key == 'line', 'the level stopped on is set once they stop')

print('X with R held again: back to the small card')
press('ccWordBig')
check(H.bindings['sluka-unpin'] == nil, 'the panel is put away')
check((ov_card.shown or '') ~= '', 'the word stays open in its card')

print('the video\'s own buttons')
press('videoExit')
H.props['pause'] = false
press('playPause')
check(H.props['pause'] == true, 'B pauses')
press('playPause')
check(H.props['pause'] == false, 'and plays')
H.commands = {}
press('ccNext')
check(ran('sub-seek', '1'), 'A: the next line')
press('ccPrev')
check(ran('sub-seek', '-1'), 'Y: the line before')
press('ccReplay')
check(ran('sub-seek', '0'), 'X: the line again')
press('ccEarlier', { step = 0.25 })
check(H.props['sub-delay'] == -0.25 and osd():find('0.25 s earlier', 1, true) ~= nil, 'subtitles earlier (' .. osd() .. ')')
press('ccLater', { step = 0.25 })
check(H.props['sub-delay'] == 0 and osd():find('on time', 1, true) ~= nil, 'and later again: on time')
press('ccSnapNext')
check(ran('sub-step', '1'), 'the next line starts now')
press('ccAutoPause')
check(osd():find('pause at the end of each line on', 1, true) ~= nil, 'L2: pause at each line\'s end')
press('ccAutoPause')
press('level3')
check(#H.errors == 0, 'a level\'s own action, with nothing open: no error')

print('what mpv has nothing for')
press('ccPeek')
check(osd():find('not in mpv', 1, true) ~= nil, 'said so')

print('Home: Sluka\'s subtitles off, and nothing stepped to then')
press('ccToggle')
check(osd():find('Sluka subtitles: off', 1, true) ~= nil, 'off')
said = press('next')
check(#only(said, 'lookup') == 0, 'no word opened while they are off')
press('ccToggle')
check(osd():find('Sluka subtitles: on', 1, true) ~= nil, 'and on again')

print('a line written right to left')
H.said()
local id3 = a_line('abc def ghi', { { s = 0, e = 3, key = 'abc', st = 0 }, { s = 4, e = 7, key = 'def', st = 0 }, { s = 8, e = 11, key = 'ghi', st = 0 } })
H.app_says({ t = 'tokens', id = id3, toks = { { s = 0, e = 3, key = 'abc', st = 0 }, { s = 4, e = 7, key = 'def', st = 0 }, { s = 8, e = 11, key = 'ghi', st = 0 } }, rtl = true })
H.said()
said = press('prev', { button = 'left' })
ask = only(said, 'lookup')[1]
check(ask and ask.tok == 1, 'Left opens its first word')

if #H.errors > 0 then
    print('errors inside the script:')
    for _, err in ipairs(H.errors) do print('  ' .. err) end
end
print(failures == 0 and #H.errors == 0 and 'ALL GOOD' or (failures .. ' failed'))
os.exit((failures == 0 and #H.errors == 0) and 0 or 1)
