Sluka Desktop 0.23.0 for Windows
================================

Sluka, the language-learning browser extension, as a program of its own:
its dashboard, books, videos and audio in windows of their own, its
subtitles and word cards inside mpv, its words in Anki's review screen,
and its subtitle box floating over any other program -- with the text of
the game you are playing in it.
It is the app made for Tails, with Windows' ways in place of Linux's.

No browser is needed: the windows are the app's own -- its title, its
icon, its button in the taskbar -- with Windows' own web view inside them
(WebView2, the engine of Edge, which comes with Windows apart from the
Edge browser).  One more page that is never shown holds Sluka's
background worker.

New in 0.23.0 -- the custom themes update:

- Desktop themes: a theme pack of Sluka Theme Studio's ("Export a
  pack"), chosen in Sluka's own Settings → Appearance, under Popup
  style, as its folder or zipped.  Nothing of it is in the app until you
  choose one, and Remove takes it away.  (Section 7c.)
- On the floating subtitles' and Sluka Vision's word panels, and on
  Sluka's own popup in Anki's review screen: the pack's look, her
  pictures and every animation of hers -- entering and leaving each
  pose, what she does while she stays, her appearing as the panel
  opens, her animation when you click her -- drawn by the app from
  pictures decoded beforehand, so she never blinks or pauses.  The
  hover card of a word pointed at is the panel's preview in the pack's
  look, her animated in it.
- Her talk display: the round button at her feet.  Pressed, the word
  goes and she stays, with the things you can say to her; she answers
  with her face, her mouth and her voice, today's numbers in her
  answers.  The small display, or the large one with her big in the
  middle; her own lines as it opens and closes, with their voices;
  every line's Japanese twin, with an EN | JP switch; the theme's
  moving symbols round her; the bars crossing the panel on the way in
  and out, closing over her as she disappears.
- A pack's own scripts are never run: Sluka Desktop plays all of it
  itself.
- Settings -> Game controller, "mpv and the bar": Button names back
  with Sluka 0.7.7 (PlayStation's among them; Sluka's own choice has
  8BitDo and Xbox), and a row naming Sluka mode's pair -- View and Menu
  together, the floating subtitles taking the controller.
- Works with Sluka 0.7.7, as with 0.7.6 and the versions before it: its
  popup styles (its own and yours) on the panels over games, its page
  styles on its pages in the app, and Settings → Game controller's new
  look -- the app's "mpv and the bar" tab lists what Sluka's "With
  SlukaCC on" layout may do, and goes by the button names of the
  controller kind chosen there.  Desktop themes sits after Page style.
- The word panel over games and Sluka Vision as compact as Sluka's own
  popup: half the screen at most (its meanings scrolled within), and
  scaled by Settings -> Appearance -> Word panel -> Size as Sluka scales
  its popup (Petit x0.85 to Tres grand x1.3).  A controller's taller
  panel and a theme pack's large talk display keep all the room.
- Your page style (Sluka 0.7.7's Page style) where Sluka leaves it out:
  on the book, video and audio pages' shelves, and -- if you switch it
  on -- in Settings too.  Two switches under Desktop themes.  (7d.)
- Sluka companion (Windows): a character of yours in the side panel,
  above its buttons, in place of Sluka's icon -- her panel pack chosen
  in Settings -> Appearance -> Sluka companion.  She stands there while
  the panel is open, greets you, and is shoved off with it as it
  closes; click her and she reacts.  Open and close the panel too fast
  and she gets cross, then won't come out for a minute.  (7e.)

New in 0.22.0:

- More than one floating subtitle bar, up to five: Bar 1 the game's
  line as always, each other bar that line in another language you
  learn, its own words, colours, panel and cards.  How many: the ⋯ on
  the Floating subtitles button.  Each bar wears its number (Bar 1 an
  origin mark) and is moved and sized on its own.  Your numbers are
  as with one bar: Bars 2 to 5 add no words read and no listening.
- Each bar's tab in Game text: its language, and its translator --
  Google Translate, DeepL or Microsoft Translator (Bing's), the last
  two with your own free key.
- Karaoke's ⋯ opens karaoke's settings at once.

New in 0.21.1:

- Works with Sluka 0.7.6, as with 0.7.4 and the versions before it:
  Anki cards from games and mpv keep their audio clip, now in the
  format Settings → Anki → Audio clip format asks for.
- Popup styles (Sluka 0.7.6, Settings → Appearance → Popup style) dress
  the word panel over games, mpv's floating subtitles and Sluka Vision
  too, by the same names as Sluka's own popup.  Without one, the panel
  is as it was.

New in 0.21.0:

- The side panel holds Game text, Floating subtitles and Karaoke, with
  Sluka's own icon and "Learn while you play" above them, and Sluka's
  terms at its foot.
- Sluka game & social -- levels and prestige, achievements and
  milestones (secret ones too), profiles with frames and banners,
  groups, the level ranking, a secret rival, reports and moderation --
  is built, but hidden until Sluka social is released.  Nothing of it
  shows meanwhile, and nothing is sent (section 7b).
- 0.21.0 gathers everything since 0.20.0; earlier versions in short
  below.

Earlier versions, in short:

- 0.18-0.20: Sluka game & social's preview, kept on this PC.
- 0.17: audio subtitles (offline speech recognition of a game's
  voices); karaoke, lighting a line's words as they are said; the side
  panel in place of the round buttons; a game's lines translated into
  a language you learn.
- 0.16: your own dictionaries (Yomitan, StarDict, DSL, JMdict, ...) in
  the word panels; the AI check; syncing through any folder (Google
  Drive, OneDrive, ...); a game controller in mpv and over games, with
  Sluka mode; the Screen tab's pause and freeze keys.
- 0.15: Sluka Vision pauses (Alt+P) or freezes (Alt+F) a game to read
  it at leisure.
- 0.14: the word panels' Translate, Look up (dictionary sites, and
  offline dictionaries) and speaker; black title bars.
- 0.13: Anki cards from games and films, with their sound and picture.
- 0.12: Sluka Vision, a game's whole window read and its words laid
  over it; mpv, games and the floating subtitles counted on Sluka's
  Home page; Sluka in screenshots and recordings; Setup in Sluka's
  colours, with the licence agreement; Google Lens asks first.
- 0.11: a Windows Setup to install, update and uninstall.
- 0.10: the screen reader's keys, pressed in the game.
- 0.9: the Screen tab, a box of a game's window read off the screen.
- 0.8: Sluka's own game text engine (LunaHook, as LunaTranslator ships
  it).
- 0.7: Game text: a game's text hooked into the floating subtitles.
- 0.6: the floating subtitles over any program; mpv closer to Sluka.
- 0.5: the app's own windows, with no browser; mpv and Anki fixed.

Read this first: the Windows side was written and tested on Linux, against
stand-ins for Windows, its web view, mpv and Anki.  0.5.0's windows have
since run on a Windows PC; the fixes of 0.5.1 have been tried against the
stand-ins only.  "What was tested" below says which parts that leaves
untried, and "When something is wrong" says what to send back.


1. What you need
----------------

- Windows 10 or 11, with its web view (the "Microsoft Edge WebView2
  Runtime").  Windows 11 has it and keeps it up to date by itself; so do
  most Windows 10 by now.  `.\sluka doctor` says whether it is there.
  No browser is needed: Edge, Chrome or another may be there or not.
- Python 3.9 or newer.  Nothing else is installed: the app uses only what
  comes with Python.  For game text, the 64-bit Python (python.org's own
  download is): the engine's host is 64-bit, for 32-bit and 64-bit games
  alike.  `.\sluka doctor` says if yours is not.  For Sluka's own OCR (the
  Screen tab), a Python that came with Microsoft's C++ runtime 14.40 or
  later -- the newest from python.org does; with an older one the other
  readers still read the screen, and the menu and the doctor say so.
- Your own Sluka extension zip (the Chrome edition; this was made with
  sluka-extension 0.7.4, 0.7.6 and 0.7.7).  It is not included.
- If you want them: mpv, and Anki.


2. Installing
-------------

1. Python, if `py --version` or `python --version` in a terminal shows
   none: from https://www.python.org/downloads/windows/ .
   Not one of the "Python 3.x" apps of the Microsoft Store. Windows keeps
   what such an app writes under AppData in a folder of the app's own, so
   Sluka's script would not reach mpv, nor its add-on Anki. (The app says
   so if it finds itself run by one; its own windows work with it.)

2. Double-click Sluka-Desktop-Setup-0.23.0.exe.  Windows asks first, for a
   program from the internet that is not signed: "More info", then "Run
   anyway".  Setup's window has a page at a time:

     Licence agreement  Sluka Desktop's (LICENSE.txt; after it, the
                        notices it points to, NOTICES.txt, and Go's
                        licence, Setup being built with Go): read it, and
                        tick "I accept the licence agreement" for Next
                        (section 15)
     Welcome            and whether Python was found (Next waits for it;
                        "Get Python..." opens python.org's page for it)
     The folder         %LOCALAPPDATA%\Programs\Sluka Desktop, or another
                        (Browse...).  Not under "Program Files": it says
                        why.  A folder with other things in it gets a
                        "Sluka Desktop" folder of its own inside.
     Options            a shortcut on the desktop; Sluka in the Start menu
                        (with "Sluka Desktop Setup" beside it); Sluka's
                        add-on in Anki, where Anki is on this PC; your Sluka
                        extension's zip, the newest one in your Downloads
                        folder filled in (Browse... for another; left
                        empty, it is added later)
     Installing         a progress bar, and what Setup does, line by line
     Done               "Start Sluka Desktop now", then Finish

That is all: nothing to unpack, no files to drag, no terminal.  It
installs for you alone and asks for no administrator.  Sluka Desktop is
then in Windows' list of apps (Settings > Apps > Installed apps), and
Setup keeps a copy of itself in the app's folder, Sluka Desktop
Setup.exe.  Opened again -- "Sluka Desktop Setup" in the Start menu, or
Settings > Apps > Sluka Desktop > Modify, or a newer Setup -- it finds the
Sluka Desktop that is installed and offers, on one page:

     Update Sluka Desktop to <version>     (a newer Setup only)
     Update from a zip                     a newer Sluka extension
                                           (sluka-extension-....zip) or
                                           Sluka Desktop (a newer Setup, or
                                           sluka-desktop-...-windows.zip):
                                           the newest in your Downloads
                                           folder is filled in, with
                                           whether it is newer than yours;
                                           Browse... for another
     Shortcuts                             on the desktop, in the Start menu
     Uninstall Sluka Desktop               your words, books and settings
                                           kept, if you like (section 14)
     Another folder...                     another Sluka Desktop

Your data, config.ini and the extension stay as they are through an update
(the extension unless that is what is updated).  The app has to be
closed meanwhile: Setup says so if it is not.  An update changes all of
the app's files or none: where one is in use -- by a game that Sluka read
text from, say -- nothing is changed, and Setup says to close it and try
again.  A zip (or a newer Setup) dragged onto Sluka Desktop Setup.exe is
filled in.

Coming from 0.11.0 or later: the new Setup offers "Update
Sluka Desktop to 0.23.0" on its page after the licence agreement.  From
0.10.0, or an older one unpacked by hand: the new Setup finds it --
through Windows' list of apps, its shortcuts, or the running app -- and
offers the same there.  (Not found: Another folder....)
0.10.0's console setup goes, and its line in Windows' list of apps and its
shortcut in the Start menu become the new Setup's.  Restart Anki once,
after the app's first start.  Windows Security may take some files of the
engine folder away as they are written: Setup says so (section 7).

Without the setup, the zip as before:

1. Unpack sluka-desktop-0.10.0-windows.zip into a folder you may write to,
   for example C:\Users\<you>\sluka-desktop. Not under "Program Files".
   (Before unpacking: right-click the zip > Properties > Unblock, if that
   box is there. Otherwise Windows asks "are you sure" at the first start;
   "More info" > "Run anyway".)
2. Drag your sluka-extension zip onto Sluka.cmd.  Or, in a terminal opened
   in the app folder:

       .\sluka install-extension C:\path\to\sluka-extension-0_7_4.zip

3. To see what the app found on this PC (Python, Windows' web view, mpv,
   Anki) -- it also opens a page in the web view, out of sight, to see
   that it works:

       .\sluka doctor

4. Double-click Sluka.cmd. A console window shows for a moment, then
   Sluka's own window opens.
5. Recommended: shortcuts on the desktop and in the Start menu.  They start
   the app with no console window at all, with Sluka's icon, and pinned to
   the taskbar the shortcut and the open app are one button.

       .\sluka install-menu                  both
       .\sluka install-menu --no-desktop     the Start menu's only
       .\sluka install-menu --no-start-menu  the desktop's only

A newer Sluka later: step 2 again with the new zip, the app closed.  A newer
Sluka Desktop: unpack it over the folder (data, extension and config.ini
are not in the zip, so they stay).

Coming from 0.4.0: your config.ini is kept and gets an [app] section at the
first start.  Words, levels and settings are in data\storage.sqlite and
stay.  Books and dictionaries that were added in 0.4.0's browser are not in
the web view (they were kept by that browser); add them again, or restore a
backup made in Sluka's Settings.


3. Day to day
-------------

- The app runs for as long as one of its windows is open. Minimised is
  fine. With the last window closed the app ends, and mpv and Anki are
  plain mpv and Anki again until it is started.
- Started a second time, it opens one more window of the running app.
- The window menu -- Alt+Space, or a right click on the title bar -- has
  what the menu of the Tails windows has: Reload this page, Larger, Smaller,
  Normal size, Play a video in mpv with Sluka..., Open Sluka's data folder,
  and About; and the floating subtitles, on or off, and whether clicks go
  through them.  Ctrl+plus, Ctrl+minus, Ctrl+0 and F5 work as in a browser.
- A slim handle at the bottom of the left edge of every window slides in
  the side panel; the handle again, or a click outside it, slides it away.
  At its bottom: Game text, which opens the game text menu in the panel
  (section 7), its dot green while a game's text is coming in, amber while
  it waits for one, blue for the clipboard or another program; Floating
  subtitles, on and off, its ⋯ choosing how many bars (section 6);
  Karaoke, on and off, its ⋯ opening
  karaoke's menu (section 7); and Sluka game & social, on and off, its
  features (to come) behind a lock in the panel until it is on.  A menu
  takes the buttons' place; the arrow at its top left goes back to them
  (Esc too).  The handle is green while the floating subtitles, karaoke or
  Sluka game & social are on, as are their buttons, and the panel has a
  green outline and glow then.
  [bar] button = none in config.ini takes the handle away.
- A video in the app's own player can go full screen; Esc comes back.
- A link to a website opens in your own browser (whichever is your
  default); the app's windows show nothing but Sluka.
- What the web view keeps for the app (books, dictionaries, films) is in
  data\webview2, apart from anything else on the PC.
- The network is used directly ([network] mode = direct), so machine
  translation, online dictionaries, downloadable voices and packs, and the
  like work as in the extension.  For reading aloud, the voices Windows
  itself has are there (Settings > Time & language > Speech adds more).
- Settings → Sync & backup's backup folder is chosen in Windows' own
  folder window and stays chosen: in Google Drive (G:\My Drive\Sluka),
  OneDrive, or anywhere.  Only that folder is reached, nothing beside it.
  Exports that Sluka "downloads" are written to data\Downloads; so is
  anything a page downloads by itself.
- What you read and hear in mpv, the floating subtitles and Sluka Vision
  counts on Sluka's Home page as what you read and hear on its pages does:
  mpv's films as Listening (those Sluka can tell are in a language you
  learn), and their subtitle lines as subtitle words; the text of the
  floating subtitles and of Sluka Vision as Reading, at your own pace; and
  half the time a game is played as Listening.  See "New in 0.12.3" above
  for the rules.


4. mpv
------

At every start the app writes its script, sluka.lua, where mpv reads
scripts:

    %APPDATA%\mpv\scripts            mpv
    %APPDATA%\mpv.net\scripts        mpv.net, if that folder exists
    <mpv>\portable_config\scripts    an mpv that keeps its settings beside
                                     itself, where the app finds one
                                     (Scoop's mpv is such a one)

From then on, any video opened in mpv while the app runs has Sluka in it,
with Sluka's look, as on Tails: the subtitle line cut into words in their
colours, the card when you point at a word, the panel when you click one.
An mpv that was open before the script was first put there has to be
opened again.

- When a film will not play in the app's own player, the app offers to
  play it in mpv, as on Tails: say yes, and choose the film (and its
  subtitles) once more -- a web page is never told where its file is.
  The window menu's "Play a video in mpv with Sluka..." does the same.
- An mpv in a folder of its own that the app did not find (unpacked from a
  zip, with a portable_config folder): say once where it is.

      .\sluka install-mpv C:\path\to\mpv

- To start mpv with the script without relying on the scripts folder:

      .\sluka mpv C:\films\film.mkv [C:\films\film.srt]

- Everything Sluka draws in mpv larger or smaller: [mpv] scale in
  config.ini (1.3 = three tenths larger).  It follows Windows' display
  scale by itself; [mpv] scale is on top of that.
- Fonts: mpv draws only the thinnest of a "variable" font, the kind
  Windows 11's Noto Sans JP and Noto Serif JP are.  So where Sluka uses
  one, the app writes a plain copy of it at each weight Sluka draws it at
  into mpv's fonts folder (%APPDATA%\mpv\fonts, Sluka-....ttf), once, and
  mpv uses those.  mpv reads the folder as it starts: a player that was
  already open draws those letters a little bolder instead, until opened
  again.  Only a font whose own licence allows a changed copy gets one:
  the Open Font License of Noto's does; the fonts Microsoft supplies with
  Windows say "any other use is prohibited", and mpv draws them as they
  are.
- The script's own notes: %LOCALAPPDATA%\sluka-desktop\mpv\script.log.
  Neither it nor the app's log holds the names of your files.
- mpv has to be a build with Lua, which the Windows builds linked from
  https://mpv.io/installation/ are.

How the two meet: the script has mpv open a named pipe called
sluka-mpv-<process number>, and the app looks for pipes of that name. If
your mpv.conf already sets input-ipc-server, that pipe is left as it is
and used.

A game controller.  The app reads it (an Xbox pad, an 8BitDo in its
X-input mode -- on most, Start held with X as it is switched on, or the
switch on its back -- or anything Steam Input shows as an Xbox pad), and
the mpv player whose window is in front is told of each press.  ✅ Tested
with an 8BitDo Ultimate 2 in X-input mode.  The buttons do what Settings
→ Game controller's "mpv and the bar" tab says (Sluka Desktop's own
layout, kept by the app); as it comes, by Xbox's names (the button's
place, for any controller; with Sluka 0.7.7 on, the tab names them as
Sluka's own "Controller" choice does -- 8BitDo or Xbox -- unless Button
names, shown with the tab, says Xbox, Nintendo or PlayStation; the
tab's last row names Sluka mode's pair, View and Menu together, the
floating subtitles taking the controller, section 6):

    D-pad → ←            the next or the previous new or learning word of
                         the line, in its small card (the panel, where
                         SlukaCC's "Popup with the arrows" is Big); past
                         the last word, on into the next line, and back
                         into the one before.  The video waits, as for a
                         word pointed at.  A new word opened is level 1,
                         as a click makes it (Sluka's own setting)
    D-pad ↑              the open word known, and put away; with nothing
                         new left in the line, the video plays on
                         (SlukaCC's auto-resume)
    D-pad ↓              play on: the word put away, the video going on
    B (right)            the next line
    X (left)             the line before
    A (bottom)           play, pause
    Y (top)              the word's panel, or back to its small card
    LT                   the open word a level on: New, 1, 2, 3, 4,
                         Known, Ignored and round; the level shown is set
                         once the presses stop
    RT                   the open word into Anki
    View (Select)        the AI check of the word (✦)
    Menu (Start)         hear the open word
    LB tapped            pause at the end of each line, on and off
    RB tapped            nothing, to give it what you like
    Guide                Sluka's subtitles on and off
    RB held and the D-pad ← →   the known and ignored words; ↑ ↓ the
                         panel's meanings, further down and back up
    RB held and A        the word Ignored
    RB held and B        the panel taller
    RB held and X        the word in the first dictionary link
    RB held and Y        the AI check (✦)
    LB held and the D-pad   round the panel's buttons (a ring marks one);
                         LB held and B presses it; LB held and Y: the
                         word in Google Translate, in the panel

The stick does what the D-pad does.  Any button can be given another
action in that tab -- such as a level of its own, or the subtitles a
quarter of a second earlier or later -- and "Back to Sluka Desktop's
layout" puts it as it came.  An action mpv has no part in (SlukaCC's
lines with a frequent word, peeking, colouring by frequency, the video's
word list) is said so on the picture.  The hold buttons are Sluka's own
(its hold pickers, above the tabs), and its switch turns the controller
off for mpv too.

Which player is told: the one whose window is in front.  Nothing is,
while one of Sluka's own windows is in front (their pages read a
controller themselves), nor anything at all with [controller] enabled =
no.  On Tails, mpv says whether its window has the focus; Celluloid,
which does not, is told while it is the only player open and Sluka's own
window is not the one in use.


5. Anki
-------

    .\sluka install-anki

puts the app's add-on into %APPDATA%\Anki2\addons21\sluka_desktop. If your
Anki keeps its things elsewhere, name that folder (the one that holds
addons21):  .\sluka install-anki D:\Anki2 . Then restart Anki.

With the app running, the words of the card under review are Sluka's:
point at one for its card, click it for its panel. Without the app, Anki
is as it always is. The add-on's options are in Anki under Tools >
Add-ons > Sluka Desktop > Config.

The app keeps the add-on in step with itself: after an update of the app,
its first start brings the add-on up to date, and Anki wants a restart.

- Sluka's own files are not copied into Anki: the add-on folder gets a
  link ("junction") named ext to the app's extension folder. If you move
  the app folder, start the app once and restart Anki. To have real copies
  instead (about 200 MB):  .\sluka install-anki --copy
- How the two meet: the add-on listens on a port of this computer's own
  address (127.0.0.1) and writes the number, with a random word, into
  %LOCALAPPDATA%\sluka-desktop\anki. Only a program that says the word is
  answered.
- Sluka's own Settings > Anki (sending words to Anki through the
  AnkiConnect add-on) is a different thing and independent of this.

Cards from games and films.  With Settings → Anki's word panel button on
(the extension's own, through AnkiConnect, as on a page), the panel of
the floating subtitles, of Sluka Vision and of mpv has the Anki key in its
head, left of the cross: a click on it, or its key -- P unless Settings →
Keys says otherwise, while the panel is open; over a game too, as Sluka
Vision's grading keys are -- puts the word on the list of picks with the
sentence it stands in, filed at level 1 if it was new, and the
extension's next round makes its card a moment later, with your note
type, into your deck for picked words, with what Settings → Anki puts on
cards.  Its mark says how the word stands: a plus, waiting, in Anki (a
tick: pressed again, it opens the card in Anki).

- A game's card (the floating subtitles with the game hooked in the Game
  tab, or Sluka Vision) gets the line's sound and a picture of the game,
  as Settings → Anki → Media asks.  The sound is the game's own: while
  the game is hooked, or its window is the one Sluka Vision reads, Sluka
  keeps the last minute of that program's sound (and its children's) --
  not your music, a call or Sluka's own voice -- in memory, nowhere else;
  it is let go of when the game is.  A clip runs from a little before its
  line came to where its voice stops (over the game's music too) or the
  next line came, twelve seconds at most; with "With the sentence before
  and after", from the line before to the end of the line after, and the
  card's sentence holds them.  The picture is the game's window as it is
  when the word is picked, without Sluka's words over it.  Where the
  video is chosen, the picture goes instead: a game's video cannot be
  made.  Windows older than 10 version 2004 cannot give Sluka one
  program's sound: the cards go without it, and the menu says so once.
- A film's card (mpv) gets its line's sound read out of the file itself,
  a quarter second before the line to a little after it, as Sluka's
  videos page reads a video file of yours (MP4, MKV, WebM; a sound track
  that cannot be read there -- AC-3, DTS -- gives no clip), the frame on
  screen without the subtitles, and the video of the line where it is
  chosen.  "With the sentence before and after" takes the line before.

The panel's speaker.  In the head's top left corner, as in the
extension's panel: a click, or V, says the word -- the voices of
Settings → Voice, Google Translate's standing in for a cloud voice where
none is set up, so every language is heard without a download.  Its
sound is Sluka's own, not the game's: it is not on a card's recording.

The panel's other keys.  Left of the Anki key, as in the extension's own
panel: Translate puts the word into Google Translate and shows its
translation in the panel; Look up opens the menu of the dictionary sites
Settings lists for the language, each in a small window of Sluka's own
(over the game too; it keeps its own web data, in
data\webview2-dictionaries, apart from the app's).  For the dictionaries
their makers publish for anyone to use, the menu has the same dictionary
offline as well, under the site:

     Wiktionary        every language     from kaikki.org
     JMdict            Japanese (Jisho)   from the EDRDG
     CC-CEDICT         Chinese (MDBG)     from MDBG
     CC-Canto          Cantonese          from Pleco Software
     Folkets lexikon   Swedish            from KTH

Its first click opens its window, which says how large it is and offers
Install: it is downloaded from its makers' own site, read into a file of
Sluka's (data\dictionaries), and the word shown, offline, from then on
-- and any other word typed into the window.  Its foot says whose it is,
under which licence, and has Remove.  The other sites (Weblio, Naver,
Larousse, Duden, ...) keep their dictionaries to themselves: online
only.  A download follows config.ini's [network] mode, as all of Sluka's
do: none offline (the window says so, and how to change it), through Tor
in tor mode, directly otherwise.

Your own dictionaries.  Those added to Sluka in Settings → Dictionary →
"Your own dictionaries" are in the panel as in the extension's own:
their meanings drawn as each dictionary lays them out, under its name,
and where Settings says there -- instead of Sluka's meanings (as it
comes), under them or above them.  A word none of yours has shows
Sluka's.  A link in them opens in a small window of Sluka's.  In mpv,
and in the small card of a word pointed at, they are plain text.

In the app, that card's "Add a dictionary…" takes more kinds of file
than the extension reads by itself.  A dictionary in any of these is
made into a Yomitan dictionary on this computer first, then handed to
the extension as if you had picked that -- it asks what it asks, and
keeps it as any other:

     StarDict          the .ifo with its .idx and .dict (or .dict.dz),
                       and its .syn: pick them together
     ABBYY Lingvo      .dsl or .dsl.dz
     JMdict            JMdict or JMdict_e, or gzipped
     CC-CEDICT         cedict_ts.u8 and the like, or gzipped
     CC-Canto          its .txt, or its zip
     Folkets lexikon   its .xml
     Wiktionary        kaikki.org's .jsonl, or gzipped

Any of them may come in a .zip or a .tar (.tar.gz, .tgz, .tar.bz2,
.tar.xz).  A Yomitan dictionary or a table goes to the extension as it
is, as before.  The card lists it under its own name (a StarDict's or a
Lingvo file's, or the kind's), and the same file added again is
"already added".  While it is made, the line under the button says how
far it has come: a large one (JMdict, a Wiktionary language) takes a
minute or two.  The files are read in data\dictionaries\files, and
taken away once the extension has the dictionary.  MDict (.mdx),
Babylon (.bgl) and Lingoes files are not read here: pyglossary, for
one, makes them into StarDict or Yomitan dictionaries.

The AI check's ✦.  As in the extension's panel, where Settings → AI
check is on: a key in the head, where the dictionary has the word and
this is a second opinion; for a word that no dictionary has, a button
in the meanings, "Ask AI if this is a real word", with what pressing it
sends.  Pressed, or F (Settings → Keyboard, "Check with AI"; in mpv
only while the panel is open, as F is full screen otherwise), the word
-- and its sentence, where Settings → AI check says so -- goes to the AI
that it sets up, with the key you gave it there, through the
extension's own worker.  What comes back is drawn under the meanings:
whether it is a real word and how sure, its meaning, an example, where
it is used, why -- and under "Your question", the answer to the request
written in Settings → AI check → Advanced → "Your own request" (what it
means here, how its sentence changes it, its background, ...), asked
with every word and nothing to type.  Each press is a request on your
own key: a word answered is not asked again while its panel is open.


6. The floating subtitles
-------------------------

Sluka's subtitle box, on its own, over every other window: what another
program puts into it is shown as Sluka shows a subtitle, with Sluka's own
word list, dictionary and look.  A word graded there is graded in your
books and films too.  It is for text that comes from elsewhere -- a game,
a visual novel, a text hooker, a script of your own -- in the way
LunaTranslator's floating window is.  It shows what it is given: a game's
text from the game text menu (section 7), or any line another program
puts into it.

On and off: the subtitles button at the bottom left of Sluka's window, the
window menu, or  .\sluka bar  (on, off, or the other of the two).  It is
on again at the next start if it was on when the app ended.  It goes with
the app: closing Sluka's last window puts it away too.

Putting text in, from any program on this PC:

    .\sluka bar-text "ある春の日"
    .\sluka bar-text -                  (the text from what is piped in)
    http://127.0.0.1:47821/__sluka__/api/bar/text?text=...
    POST to the same address: the text as it is, or JSON {"text": "..."}

Empty text clears it.  A line in another of the languages you learn than
the one Sluka is set to says so: --lang ja, &lang=ja, or "lang" in the
JSON.  Web pages cannot put text in (the browser says where a request
comes from, and the app refuses one from a website).

With the pointer on it, its width shows, with handles at its ends to make
it wider or narrower, and its buttons over its right end:

    the dots          move it (dragging the subtitle itself does too)
    A- A+             smaller, larger
    the lock          keep it where it is: dragging it does nothing then
    the arrow         let clicks go through it to what is under it, as
                      LunaTranslator's "click through" does; while they do,
                      hold Ctrl to use the bar, or click the small round
                      button at its left to take the clicks back
    the cross         put it away

Point at a word for its card, click it for its panel, as in Sluka; the
panel's buttons set its level.  A click on the bar does not take the
keyboard from the program under it, so the keys that grade work only
where the bar has the keyboard; the buttons work always.  Dragged to
another screen, it moves there.  Where it is, how wide and how large are
kept in data\bar.json.

A game controller works on it as in mpv (section 4), the buttons that
are about words and the panel: the D-pad through the line's words, Up
known, Down put away, R and L held as there -- while Sluka mode is on.
The game sees each press too, so the bar takes them only then: View and
Menu (Select and Start) pressed together switch Sluka mode on and off,
and a "🎮 Sluka mode" badge shows on the bar's edge while it is on.
Switch it on where the game waits for you (a dialogue box, its pause
menu), read, and switch it off to play.  It is told of presses while it
shows a line and a game -- or any program but mpv and Sluka's own
windows -- is in front, or its own window was clicked.  What only a
video has (the lines, play and pause) is said to be not here.  With a
second controller of Sluka's own ([controller] pad = 2), [controller]
bar = yes has the bar take its presses without Sluka mode;
[controller] bar = no leaves the bar out (section 8).

Its words are read by the same part of Sluka that reads mpv's subtitles,
which runs whether or not mpv does ([mpv] enabled).  If clicks going
through ever make it vanish on your PC, untick "Clicks go through the
floating subtitles" in the window menu.

More than one bar, for reading a game in two (or more) of the languages
you learn: the ⋯ on the Floating subtitles button in the side panel
chooses how many, 1 to 5.  Bar 1 is the bar above, the game's own line
(from the game text menu or another program), with karaoke and the
Anki clip.  Each other bar shows Bar 1's line put into another language
you learn, coloured, graded and carded in that language as any line is
(a card from it has its sentence, without the game's sound or picture:
those are Bar 1's line's).  Being a translation, a line on Bars 2 to 5
is not counted as read: it adds no words read and teaches no reading
pace, however long it is up.  What you do there counts as anywhere (a
word clicked, a level set, a card made).  Listening stays Bar 1's alone:
half of the time the game is played, whatever the number of bars.  While there is more than one, each
bar wears its number at its top left -- Bar 1's mark green, ringed and
pinned in gold, the origin -- and each is moved, sized, put on another
screen and set to let clicks through on its own (data\bar-2.json ...).
They come and go with Bar 1, and have no cross: fewer is chosen with the
⋯.

Each bar past the first is set under its tab in Game text (Bar 1,
Bar 2 ... above the Game, Screen tabs, which are Bar 1's): its language,
one of those you learn, and what translates into it:

    Google Translate      no key: as Sluka's word panel translates, the
                          language a line is in found by Google
    DeepL                 your own free DeepL API key (DeepL API Free,
                          500,000 characters a month: deepl.com/pro-api)
    Microsoft Translator  Bing's translator: your own free Azure
                          Translator key (free tier F0, 2 million
                          characters a month), and its region where the
                          key is a regional one (westeurope, ...)

Each service is used by its own official API, and only with your key;
a key is kept on this computer only (data\translators.json), sent to
its own service alone, never written to the log, and shown in the menu
only by its last four characters.  The lines are sent to the
translator chosen, one at a time as they come, each bar in turn on its
own: a line that comes while one is translated waits, and one no longer
the newest when its turn comes is left out.  A line not translated (no
key yet, the month's characters used up, no answer) is shown as it
came, and the bar's tab says why; its last line is shown there too.


7. Game text
------------

The game text menu -- Game text, in the side panel (the handle at the
bottom of the left edge of Sluka's window) -- says where the lines in the floating subtitles come
from, or lays a game's words over the game itself (Sluka Vision).  Its six
tabs: Game, Screen, Clipboard, Audio, Sluka Vision, Off.

Game.  Sluka reads the game's text itself, with its own engine: LunaHook,
the text hooker inside LunaTranslator, by HIllya51 (open source, GPL-3.0),
the successor of Textractor, which knows how hundreds of game engines hold
their text -- KiriKiri, SiglusEngine, RealLive, BGI, CatSystem2, YU-RIS,
Artemis, Ren'Py, Unity, RPG Maker, TyranoScript and many more.  It comes
with the app, in the engine folder: the very files of LunaTranslator
12.1.3.12, driven the way LunaTranslator drives them.  Nothing is
downloaded, and LunaTranslator is not needed.

1. Start the game, then in the menu choose it from the list (programs
   with a window; the ones used before marked with a star) and "Hook".
   Or "Or click on the game's window", then click the game within ten
   seconds.  The floating subtitles come on.
2. Advance the game's text once or twice.  Every place in the game that
   text comes through shows as a "text thread", with what it said last
   and its hook's name and code; the game's engine, as LunaHook found it,
   shows beside the game's name.  Click the thread with the game's lines:
   from then on each new line goes to the floating subtitles.  Tick a
   second one to have both together (a character's name and the line).
   Until you click one, the thread that most looks like dialogue is
   picked by itself (marked "picked by itself"); a click changes it.
3. That is kept for the game (by its program file): next time, the same
   thread is picked as soon as it shows, and with "Hook this game by
   itself when it starts" ticked, the game is hooked as soon as it runs,
   while the app does.  "Forget this game" forgets it.

"Copy each line to the clipboard too", under the threads, puts every line
the engine reads on the clipboard as well, for any other program that
reads it (a dictionary, a card maker); it is kept out of Windows'
clipboard history.

A game whose engine LunaHook does not know shows no thread with its lines.
Two things to try, as in LunaTranslator:

- "Read Windows' text functions too", in the game's card: the text that
  Windows itself draws for the game (GetGlyphOutline, TextOut, DrawText
  ...) shows as more threads.  Kept for the game.
- A "hook code" (an "H-code": HS-4@1234:game.exe) that others found --
  search for the game's name with "hook code".  Type it under the threads
  and "Add": the game gets it at once, and every time it is hooked again.

Text settings, as LunaTranslator has them:

    Wait for the rest of a line   LunaHook sends a thread's text as one
                                  line once the game has been quiet this
                                  long: 0.5 s, as in LunaTranslator.
                                  Longer for a game whose lines come in
                                  pieces, shorter to wait less.
    The game's text is in         for a game whose text is not Unicode:
                                  Japanese (Shift-JIS) unless you say
                                  another, or "As each hook finds it".
    Letters sent more than once   some engines draw each letter two to
                                  four times (KiriKiri: "ここんんににちちはは");
                                  undone by itself, or say how many times.
    Join the lines the game breaks   where its text box ends.
    Take out the game's layout codes   [r], {w}, <color=...>, \C[2], and
                                  readings written after a word.
    Pick the dialogue by itself, Hook games used before when they start.

"What the engine says" shows what LunaHook says as it works (in English):
send it along if something does not go as it should.

- A game run as administrator cannot be reached by a program that is not
  run as administrator: the menu says so and offers "Hook as
  administrator".  Windows asks you first; then the hook goes into the
  game as administrator and talks to Sluka as usual -- the way
  LunaTranslator does it.  (Or start Sluka itself as administrator.)
- One game at a time, 32-bit or 64-bit: the engine puts the hook of the
  game's own kind in.  A game that draws in programs of its own (NW.js,
  some CEF and Unity games) is hooked in all of them.
- The engine runs in a program of its own (Python with app\sluka_desktop\
  hookd.py, with no window), started by the app when a game is first
  hooked, and ended with the app or when another tab is chosen; as it
  ends, it lets go of the game.  If it stops, it is started again and the
  game hooked again.  Its notes: data\logs\hookd.log.
- A text hooker works by putting a small library into the game, which is
  what some viruses do too: Windows Security may take the engine's files
  away, or warn.  If it does, the menu says which file is missing: allow
  it in Windows Security > Virus & threat protection > Protection history
  (or add the engine folder to its exclusions), and unpack the zip again.
  engine\ENGINE.txt lists the files and their checksums.
- LunaTranslator, Textractor or another text hooker that is hooked into
  the same game keeps it from Sluka: close it first.  The menu says so
  when a game does not connect.
- A game in an emulator (yuzu, PPSSPP ...): hook the emulator before it
  loads the game.

Clipboard.  Every text copied in another program goes to the floating
subtitles: set LunaTranslator or Textractor to copy what it reads (or
copy a line yourself).  Text copied in Sluka's own windows is left alone,
and so is text longer than a line.

(The Other program tab, which took lines from LunaTranslator's network
service or Textractor's WebSocket extension, is gone since 0.12.0: set
them to copy each line, and use the Clipboard tab.)

Off.  Nothing is taken; the floating subtitles still show what is sent to
their address (section 6).

To try the engine on its own, in a terminal in the app folder (with the
game let go in the menu first):

    .\sluka hook-check               start the engine and say whether it runs
    .\sluka hook-check --list        the programs with a window, and their numbers
    .\sluka hook-check 4242          hook program 4242 for 40 s and print
                                     every text thread's lines as they come
    .\sluka hook-check 4242 --admin  the same, the hook put in as administrator

Screen.  The text in a box of the game's window, read off the screen
(OCR), for a game whose text no hook reads: a game in an emulator or a
browser, one whose engine LunaHook does not know, a film's subtitles in
another player.  Slower than a hook, and only as good as the picture: a
hook, where one works, gives the game's own text.

1. "Read with": "Auto" takes the first of the offline readers that works
   here, or choose one (each says whether it can be used here, and why
   not):

     Sluka's own          LunaTranslator's own OCR -- PaddleOCR's PP-OCRv5
                          model, run by ONNX Runtime -- in the engine
                          folder (engine\ocr, as LunaTranslator 12.1.3.12
                          ships it).  Offline; Japanese, Chinese, English.
     Windows'             Windows' OCR (Windows 10 and 11), for the
                          languages Windows has the OCR of: Japanese's
                          comes with the Japanese language (Settings > Time
                          & language > Language & region), or alone, in
                          PowerShell as administrator:
                            Add-WindowsCapability -Online -Name "Language.OCR~~~ja-JP~0.0.1.0"
     Google Lens          online, and good at text over pictures: each
                          picture of the box is sent to Google (through Tor
                          where [network] mode = tor; never where it is
                          offline).  "Auto" never takes it.

2. Have the game's window open, then "Select the text box": the screen
   darkens, and you drag a box over where the game writes its text (the
   name box too, if you want it).  Right-click, or click without dragging,
   to stop.  Sluka's own windows are not in the picture you drag on: a
   game behind Sluka's window shows as it is.
3. The window under the box is the one read, from then on: each new text
   in the box goes to the floating subtitles, its lines made one ("Join
   the box's lines into one"), and to the clipboard too if "Copy each text
   read to the clipboard too" is ticked.  The menu shows what was read
   last, when, and by which reader.  "Read now" reads it at once; "Stop"
   stops (and the game is not read again by itself while it runs).
4. The box is kept for the game (by its program file), where it is in the
   game's window -- a window made bigger takes the box with it.  When the
   game starts again, its box is read again by itself.  "Forget this box"
   forgets it.  A box over no window (the desktop) is read where it is on
   the screen, and is not kept.

Keys.  The buttons, as keys, pressed in the game -- or in any other
program -- while the Screen tab is the one chosen: no going out of the game
into Sluka.  They are under the box in the menu: click a key's box, then
press the keys (Esc alone: none; × takes the key away).  They are kept,
and held again whenever the Screen tab is chosen.

    Read the box now        the box read at once (where it is not being
                            read, reading starts)
    Select the text box     a new box dragged, as with the button (pressed
                            again while you drag: stopped)
    Read a box once         a box dragged over anything -- a word in a
                            menu, a sign -- read once into the floating
                            subtitles; the game's own box stays as it was
    Start or stop reading   as "Stop", and back
    Pause the game          (Alt+P, as it comes) the game held where it
                            is -- a cutscene's line too -- and its box read
                            as it stands; again: the game goes on.  A game
                            run as administrator, or guarded by an
                            anti-cheat, cannot be: use the freeze key
    Freeze the line         (Alt+F, as it comes) the box read now, and that
                            line kept on the floating subtitles, new ones
                            not taken, the game going on; again: read on

- A key is one with Ctrl, Alt or Win -- Ctrl+Shift+R, Alt+F2 -- or one of
  those that type nothing: F1 to F11, F13 to F24, Pause, Scroll Lock,
  Insert, Print Screen, alone (F12 alone is Windows' own, for debuggers).
- They are Windows' own hotkeys, as AutoHotkey's are: they work over a
  game in full screen, or one run as administrator, and while Sluka has a
  key, the program in front does not get it.  A key that another program
  (or Windows) has already cannot be had: the menu says so, and you choose
  another.
- Ctrl+Alt is AltGr on many keyboards (AltGr+S is "ș" on a Romanian one):
  Ctrl+Alt with a letter types nothing while Sluka has it.  The menu says
  so; Ctrl+Shift or Alt+Shift keep AltGr free.
- While you choose a key in the menu, Sluka lets go of all of them, so that
  what you press reaches the menu.

Reading settings:

    When to read          As the text changes: once the box has changed and
                          then stood still a moment (a line that comes a
                          letter at a time is read when it is all there).
                          Every few seconds (0.5 to 5 s): for a film's
                          subtitles, over a picture that never stands
                          still.  After a click or a key: once the game is
                          clicked, or Enter or Space pressed in it.
    The text is written   either way, across, or down (vertical text, read
                          in columns from the right).
    Leave out furigana    the small kana over a word, that tell how it is
                          read, are not part of the line.
    Read only while the game is in front
                          what another program shows over the game is not
                          read.  Sluka's own windows are never read.
    What is read          what the screen shows there; or the game's own
                          window, drawn by itself, where something covers
                          the box -- and then Sluka shows in screenshots
                          and recordings (not every game draws one: the
                          screen is read where it does not, and the menu
                          says so).
    Show Sluka in screenshots and recordings
                          for a stream: Sluka's windows stay in pictures of
                          the screen while it is read too.  Keep them off
                          the box (the floating subtitles above or below
                          it), or their words are read back.
    Windows' OCR reads    the language, among those Windows has the OCR of.

While a box is read off the screen, Sluka's own windows -- the floating
subtitles included -- are left out of every picture of the screen, so that
the subtitles are never read back, and a box behind Sluka's window is read
all the same: screenshots and recordings made meanwhile do not show them
either (they still show on the screen).  To have them in your recordings,
tick "Show Sluka in screenshots and recordings", or read the game's own
window ("What is read"): nothing of Sluka's is in that
picture, so nothing needs leaving out (only while a box is dragged).
Windows before Windows 10 2004 cannot leave windows out: there Sluka's
windows step aside while the box is dragged, and reading waits while Sluka
is in front.

The screen is read by a program of its own (Python with app\sluka_desktop\
ocrd.py, with no window), started when the Screen tab is chosen and ended
with the app or when another tab is; if it stops, it is started again.
Its notes: data\logs\ocrd.log ("What the screen reader says", in the
menu).

Karaoke (the Game, Screen and Clipboard tabs; Karaoke in the side panel).  Where the game's voice says
the line shown, its words are lit as they are said, live, on the floating
subtitles: a line over the words said, a ring around the one being said.
Nothing is downloaded for it, and no model runs: each syllable said (each
mora, in Japanese: か, き, ん, っ) is a rise and fall of the voice's
loudness, a beat Sluka hears in the game's own sound -- that program's
alone, as its Anki cards take it: the game hooked (Game), the one whose
box is read (Screen), the one in front (Clipboard) -- from just before the
line came.  Each beat lights the next of the line's words, by how each is
read (the engine's readings); the voice pausing holds the light, and at
the pause after a phrase (、。) it is set on the next phrase, so that a beat
missed or one too many is put right where the speaker breathes.  As a line
ends, how many beats it took against how many syllables it has tunes the
pace for that game's next lines (kept by the floating subtitles' page).
A line not voiced lights nothing.  Karaoke's button in the side panel
turns it on and off (on by default); its ⋯ opens its menu: the same switch, what it is listening to and how many lines it
has lit, and "Start the pace again", which forgets the pace tuned for the
game (the one karaoke listens to, or every game's where there is none).

Where you ask for it -- karaoke's menu, "Check the pace with the speech
model" -- and a speech engine and model are downloaded (the Audio
tab), the model hears each line after it is said, on the graphics card,
and only a line it hears said as shown tunes the pace (a grunt, a line
said otherwise, does not).  It is never what lights the words: it comes
after them.  Speech over loud music, or several voices at once, is lit
less surely; music with singing can light words now and then.

Translation (the Game, Screen and Clipboard tabs).  A game whose text is
in a language you do not learn -- English, say -- can have its lines put
into one you do, for the floating subtitles: "Translate <game>'s lines",
and "Into" one of the languages Sluka is set to learn (Settings,
Languages I'm learning; the floating subtitles read a line in those
alone).  Each game is translated or not, into its own language, as you
set it: the game hooked (Game), the one whose box is read (Screen), the
one hooked or in front (Clipboard).  The translation is Google
Translate's, asked as Sluka's word panel asks it (from the language
Google finds the line in), and only the translation is shown: the game's
own text is on the screen.  The line's Anki card, and the clipboard where
lines are copied to it, have the translation too; karaoke lights nothing
in a translated line (the voice says the original).  The lines are sent
to Google, one at a time, as they come; a line that comes while one is
translated waits its turn, and one no longer the newest by then is left
out, so a game is never held up.  A line Google does not translate (it
asked for a pause, or did not answer in 12 seconds) is shown as it came,
and the tab says why.  The floating subtitles have to be on.

Audio.  What the game's characters say, heard in the game's own sound and
written down as lines for the floating subtitles -- for a game whose
lines are spoken but not written, or written too quickly to read.  It
runs offline, on this computer, with whisper.cpp (by Georgi Gerganov and
its contributors, MIT) and one of the speech models it reads: nothing of
the game's sound is written to disk or sent anywhere.

What it needs (the tab says it too, before anything is downloaded):

- Windows 10 (version 2004) or later, 64-bit: Windows hands Sluka the
  sound of the game alone ("process loopback"), not your music or a call.
- With an NVIDIA graphics card -- GeForce GTX 10-series or newer (a GTX
  1660 with 6 GB is plenty) and a driver from 2023 or later -- the NVIDIA
  engine and the General model keep up with any game: a line shows about
  1 to 3 seconds after it is said.  They take about 1.5 GB of the card's
  memory, which the game needs too: where a game fills it (a large 3D
  game on a 6 GB card), choose Small, or the processor engine.
- Without one, the processor engine: a recent processor with 4 cores or
  more and 8 GB of memory runs Small well; the General model may fall
  seconds behind there (lines it cannot keep up with are skipped, and the
  tab says so).  On an older or weaker PC, Base or Tiny.
- Disk space: 4 MB for the processor engine or 460 MB for the NVIDIA one
  (NVIDIA's CUDA libraries come in it), and 32 to 574 MB for each model.

1. In the Audio tab, download a speech engine -- the one for this PC is
   marked -- and a model; the speech detector (Silero VAD, 0.9 MB, MIT)
   comes with the engine.  A download shows how far it is; Stop keeps
   what came, and Resume goes on from there, as a download whose
   connection broke does by itself, in this start of the app or the next.
2. Choose the game from the list and Listen (or "Or click on the game's
   window").  The engine starts with the model, in a few seconds; then
   each line said goes to the floating subtitles a moment after.
3. Stop, another tab, or the game closing ends it: the engine ends, and
   the game's sound is let go of.

The models:

    General    Whisper large-v3-turbo (q5_0), 574 MB: every language
               Sluka has, and the most accurate.  The default.
    Japanese   Kotoba-Whisper v2.0 (q5_0), 538 MB: Japanese only; about
               as accurate there as the full Whisper large-v3, and
               quicker.  Offered only where Japanese is one of your
               languages in Sluka (Settings, Languages I'm learning).
    Small      Whisper small (q5_1), 190 MB: for a PC without an NVIDIA
               card.
    Base       Whisper base (q5_1), 60 MB: for an older PC.
    Tiny       Whisper tiny (q5_1), 32 MB: for the weakest; it mishears
               the most.

Line timing (Audio settings): a line ends after a pause of 0.9 seconds
(0.45 to 1.5: longer keeps a sentence said with breaths in it together,
shorter shows lines sooner), and is 10 seconds long at most (6 or 15).
It is heard in Whisper's own 30-second window, its most accurate, or a
15- or 5-second one: quicker, for a slower PC, but a large model can
miss words in a short one (a line comes as "!").  The pieces of a
sentence are joined on the bar, and a line more than 20 seconds late (10
or 60) is skipped, the tab saying so.  "Test my PC" runs whisper.cpp's
own benchmark with the engine and model chosen (stop listening first),
says how long a 3-second line takes here in each window, and sets the
longest that keeps up at a click.

"Use" chooses one of those downloaded (the first downloaded is chosen by
itself).  The language listened for is Sluka's own -- the one you are
reading in Sluka -- or another, or "Found from what is said" (Audio
settings); the Japanese model listens for Japanese alone, and for another
language another model downloaded is used, as the tab says.  The engine:
Automatic takes the NVIDIA one where there is an NVIDIA card, and the
processor one, if it is downloaded, where the NVIDIA one cannot start (an
old driver, say).

What is heard: Sluka cuts the game's sound where it goes quiet -- each
stretch of speech, over music too where the voice is louder than the
music under it -- and the speech detector leaves out what is music or
noise.  Over music or silence, Whisper sometimes writes what video
subtitles end with ("Thank you for watching", "ご視聴ありがとうございました",
"Sous-titres réalisés par la communauté d'Amara.org" ...): those lines
are left out (the tab shows them as "Not taken as speech").  Speech over
loud music, shouting, or several voices at once is heard less well, and
every model mishears at times: where a line looks wrong, trust your ears.

Each line goes onto its Anki card with its very sound (the time it was
said is kept with it) and the picture of the game's window, as a hooked
game's lines do (section 5).

Where it all is: data\speech\ -- engines\ (the engines' programs),
models\ (the models and the speech detector), parts\ (a download not yet
finished), installed.json (what was installed, with its checksum).  The
engine is a program apart (whisper-server.exe), reached by Sluka at
127.0.0.1 only, started while the tab listens and ended with it.

Licences: none of these comes with Sluka Desktop.  Each is downloaded,
when you ask, from its publisher, under its own licence: whisper.cpp,
MIT (its NVIDIA engine has NVIDIA's CUDA libraries in it, as whisper.cpp
releases it, under NVIDIA's CUDA licence, which lets them go with the
programs that use them); OpenAI's Whisper models, MIT; Kotoba-Whisper,
Apache 2.0 (it was trained on ReazonSpeech, Japanese broadcast speech,
whose own terms keep that data to information analysis under Japan's
copyright law, article 30-4; Kotoba Technologies publish the model itself
under Apache 2.0); Silero VAD, MIT.  The tab shows each one's maker,
licence and page.

Sluka Vision.  The words of a game's whole window, read off the screen and
laid over the game where they sit, as YomiNinja lays them: for a game whose
text is all over its window -- Persona's slanted replies, the names on its
signs and shops, menus, maps -- rather than in one box.  Nothing is written
over the game's own letters: each word you are learning is underlined in
the colour its level has on Sluka's pages (new words blue, levels 1 to 4
amber), left of it in a column of vertical text; words you know have no
line.  Point at a word: its card.  Click it: its panel, with the levels to
file it at (a new word clicked is filed at level 1, as on Sluka's pages;
its own level, clicked again, puts it back to New); click the word again,
or the panel's x, to close the panel.  While a panel is open, Sluka's keys
grade it in the game -- 1 to 4, K, X, 0 back to New, as Sluka is set -- and
Esc closes it: the game has those keys back the moment the panel closes.
Its 👀 says how many times you looked the word up, from the third time, as
Sluka's own panel does (a click is a lookup, here as on Sluka's pages).  The floating
subtitles rest while this tab is chosen (they come back after it, if they
were on).

1. Play the game in a window, or a borderless window: nothing can be laid
   over a game in exclusive full screen (YomiNinja can't either).
2. In the game, press Alt+S: the window in front is read whole, and its
   words are laid over it within a second or two ("Sluka Vision ·
   reading..." at the game's top right meanwhile).  Or, in the tab, "Choose
   the window", then click on the game.  The tab shows the window read,
   what was read last, when, and how long it took.
3. "Read again by itself as the window changes" (ticked as it comes):
   from then on the window is read again each time what it shows has
   changed and then stood still a moment -- the next line of dialogue, a
   new menu, the camera turned.  Whatever the game moves by itself all the
   time (a character breathing, rain, a video) is not waited for.  Untick
   it to read only when Alt+S is pressed.
4. Whichever way it was read, the words of a line go as soon as what
   changed under them stands still (the dialogue moved on: within half a
   second), so that no word is left under text that is no longer there;
   the window made larger, all of them at once.  Not while it moves, nor
   where it keeps moving: text on a button that bobs or glows keeps its
   words and its card.  What is under them again as it was read (the
   button the pointer lit, dark again): they are back.  The word you point
   at keeps its card while the pointer is on it.  Alt+V puts them all
   away; Alt+S, or the next change, brings the new ones.
5. Another program in front: the words are out of sight until the game is
   in front again.  The game's window moved: they move with it.

Read with:

    Google Lens          (as it comes) the most accurate at a whole
                         window: Japanese, Chinese, Korean, English and
                         more, slanted lines and columns of vertical text,
                         each word where it is.  Online: each read sends a
                         picture of the game's window to Google (a window
                         larger than full HD is sent smaller).  Through Tor
                         where [network] mode = tor; never where it is
                         offline.  A read takes about a second.  Sluka
                         asks before Google Lens first reads (section 15);
                         until a yes, Sluka's own OCR reads.
    Sluka's own, Windows' OCR
                         offline, as in the Screen tab: each line where it
                         is, its letters spread over it (no word places).

Keys, in the tab (as in the Screen tab: click a key's box, then press the
keys; x for none), held while the Sluka Vision tab is chosen:

    Read the window             Alt+S as it comes (YomiNinja's): the window
                                in front -- the game, pressed in the game;
                                pressed in Sluka's window, the one read before
    Read by itself: on or off   none as it comes
    Put the words away          Alt+V as it comes (YomiNinja's)
    Pause the game: on or off   Alt+P as it comes (below)
    Freeze the picture: on/off  Alt+F as it comes (below)

The game stopped where it is.  To read a line at leisure -- a cutscene's
subtitle, dialogue that moves on by itself, a voice line -- either of
two keys stops the game where it is, each its own way: try the one, and
keep to the one that suits each game.

Pause the game (Alt+P): its picture is taken at once, then the game
itself is paused -- every one of its threads held, as Resource Monitor's
"Suspend process" holds a program: its picture, its sound, its cutscene,
its timers stop where they are.  The picture taken is laid over its
window meanwhile, with the words read on it (a line not read yet is read
off it), and takes the clicks: Windows fades the window of a program
that does not answer, and would offer to close it on a click.  "Game
paused · Alt+P to go on" at its top left.  Alt+P again: the game goes on
where it was, and the picture is taken away a moment later, once the
game has drawn itself again.  What you typed into the game meanwhile
reaches it then.  A game run as administrator, or one an anti-cheat
guards, is not Sluka's to pause: its picture is frozen instead, and a
message says so.  Leave online games alone: one paused for long may lose
its connection.

Freeze the picture (Alt+F): only the picture is kept over the window,
the words on it; the game goes on behind it, its sound too -- for a game
that should not be paused.  Clicks on the picture are not the game's;
its keys still are.  Alt+F again: the game's own picture again, read as
it is.

The other key while one is on switches to it, the same picture kept.
The tab's "Pause the game" and "Freeze the picture" buttons do the same.
Meanwhile a word's card has the picture kept, and the window itself is
not looked at: its key reads the picture again.  Another tab chosen,
another window read, the game closed: the game goes on.  Where Sluka is
ended by force while a game is paused, the game goes on when Sluka
starts again (or in Resource Monitor: right click it, Resume process).


Sluka Vision settings: "Leave the furigana out" (the small kana over a
word, ticked as it comes); "What Sluka Vision reads": what the screen shows
there, or the game's own window, drawn by itself, where something covers
it -- and then its words show in screenshots and recordings.  The language
Windows' OCR reads is the Screen tab's.

The words' window is Sluka's own, laid over the game's: over every other
window, see-through, taking the pointer only where there is a word, a card
or a panel -- everywhere else the game is clicked as if Sluka were not
there -- and never the keyboard (the game keeps it: Sluka's grading keys
are held for an open panel, and given back as it closes).  While what the
screen shows is read, it is left out of every picture of the screen
(Windows 10 2004 and later), so that it is never read back -- and so are
Sluka's other windows: screenshots and recordings do not show them.  While
the game's own window is read, they all show in screenshots and
recordings: nothing of Sluka's is in the game's own picture.  Where that
picture cannot be had (the game gives none, or Windows enlarges its window
for a 125 % or 150 % screen), the screen is read there, and Sluka is left
out of pictures for that game meanwhile; the menu says so.  A game drawn
with the graphics card past Windows may leave an old picture in its window
(Ace Attorney: its title menu): Sluka then takes the window as Windows
itself draws it, which follows the game, and its words still show in
recordings.  Where that picture too stands still while the screen shows
the game going on -- looked at only while the game is in front -- the
screen is read there instead, and a message says so, once a game: Sluka
needs the switch to read the game right, and its words are left out of
screenshots and recordings of that game meanwhile (the tab chosen again,
or what it reads set otherwise and back, tries the game's own window
afresh).  The Screen tab does the same for its box.  Windows before
Windows 10 2004 cannot leave windows out: read the game's own window there.

Sluka Vision reads with a program of its own, as the Screen tab does
(Python with app\sluka_desktop\ocrd.py, with no window), started when
the tab is chosen and ended with the app or when another tab is.  Its
notes: data\logs\ocrd-vision.log ("What the screen reader says", in the
tab).

To try the readers on their own, in a terminal in the app folder:

    .\sluka ocr-check                which readers can be used here, and why not
    .\sluka ocr-check --read         drag a box over some text: each offline
                                     reader reads it, and says how long it took
    .\sluka ocr-check --reader lens  the same with one reader (Google Lens only
                                     this way: it sends the picture to Google)


7b. Sluka game & social
-----------------------

Hidden in 0.21.0, until Sluka social is released: its button is not in
the side panel, and Sluka game & social stays off.  What follows is how
it works once it is shown.

The fourth button of the side panel.  Off, a lock says what it holds;
on, the lock opens and your profile takes its place (a preview, in
this version: nothing leaves this PC) -- the first time, once you have
accepted Sluka social's rules: its community guidelines and privacy
policy (each a click away), and that you are 16 or older.  Either text
changed since: asked again.

Your numbers are Sluka's, as Progress counts them: every language ticked
under Languages I'm learning, every device's days put together, with
what you added by hand; the words you know now; the time spent learning
as Progress's Total time adds it up (listening, reading in books and
Sluka's reader, and Anki).  Sluka's own code works them out, in the
app's hidden page, every half a minute at most while the profile is up.

The level, one for all your languages, is EXP:

    each word read               25 EXP
    each second listened          1 EXP  (60 a minute)
    each Anki review             50 EXP  (as Sluka's goals count them)
    each word known             100 EXP

Level 1 is 1000 EXP; each level costs 13.8% more than the one before,
until one costs 480 000 EXP (about level 48), and from there 200 EXP
more each -- and from level 100, only 40 EXP more each.  As a guide: a casual learner's year (150 000 words read,
100 hours listened, 5000 reviews, 3000 words known) is about level 50; a
dedicated one's (a million words, 500 hours, 20 000 reviews, 10 000
words) about 100; level 1000 (486 million EXP), some five years of
hours a day in several languages.  There is no top.  A level's colour goes by its tens -- gray
(0-9), green, cyan, blue, purple, magenta, pink, yellow, orange, red
(90-99) -- and round again from 100, with a prestige beside the name in
Roman numerals: I from 100, II from 200, X from 1000 -- and a wreath of
crystal shards of the level's colour round the profile's picture: two
at its foot for prestige I, one more up each side for each prestige
after, to seven a side at VII; and from VIII a crown worn on the
picture, in front of it (three points; five from IX; jewelled from X).
The picture's frame is in a gradient of the level's colour, lighter at
the top, darker at the foot.

Achievements, each in nine gems -- bronze, silver, gold, emerald,
diamond, amethyst, sapphire, opal, ruby -- each shown in a six-sided
frame of its gem with its milestone's sign inside (a book, headphones,
cards, a tick); from silver the frame has a ring; from gold a wreath of
crystal shards, one more up each side with each gem to sapphire; from
diamond facets; from opal a crown, jewelled at ruby.  A click on them in a profile opens
their page:

    Words read       10 000, 50 000, 100 000, 250 000, 500 000,
                     1 million, 2.5 million, 5 million, 10 million
    Hours listened   10, 50, 100, 250, 500, 1000, 2500, 5000, 10 000
    Anki reviews     500, 2500, 5000, 12 500, 25 000, 50 000,
                     125 000, 250 000, 500 000
    Words known      500, 1000, 2500, 5000, 10 000, 20 000, 35 000,
                     50 000, 75 000

Your profile, in the panel, is your picture, name, level and EXP and
your groups; a click on you opens the whole of it, at 90% of the window,
drawn as others' profiles are: its banner (yours, or one in your level's
colour) with your picture in its frame and your name, prestige, title
and level over its foot; your EXP; your numbers, each in a box with its
icon -- words read, hours listened, Anki reviews, words known, time
spent learning, and reading against listening as a ratio of the hours
spent on each (Sluka's reading clock: its books and reader), the nearest
with both sides 9 or less, such as 8/5; your EXP per day; your
achievements; your languages; since when.  What others do not see is
marked with a closed eye.

Customize profile, under your EXP bar, opens its own page: your
profile's head as it is drawn, changes shown in it at once; "See it as
others do"; with a licence, your picture -- after saying you are 18 or
older and that it keeps to the rules, a PNG, JPEG or WebP picture, its
shorter side made 512 pixels at most (data\social-picture.*), dragged in
the head to choose what shows in its circle and zoomed with a slider --
and your
banner, the same way, made 1600 pixels wide at most (data\social-
banner.*), dragged in the head to choose what shows and zoomed with a
slider (both seen by you alone until Sluka social is online, where a
moderator says yes to them first); your frame -- Crystal (your
prestige's crystals round a ring in your level's colour, as it comes),
Gem (a plain ring in the gradient of a gem you have unlocked) or None;
with Crystal, your stone; your colours -- the level
bar, the EXP per day chart and the numbers' icons, each as it comes
(your level's colour; the icons each their own), one of the ten level
colours or any other; your title; and what others see, a switch each.

Milestones, below the four achievements on their page: done once and
kept, each a rosette in its kind's colour (streaks orange, reading
blue, listening purple, Anki teal, games played rose, all four
achievements together indigo, the rest gold) and a title.  Games
played: the time the game text menu counts a game as played (as on
Sluka's Home page) while Sluka reads its text, in all, from 0.18.9 on
(data\social.json).  All four achievements together: the lowest gem of
the four -- bronze, gold, diamond, ruby.  The
streak is Progress's -- your goals, your rule (either or all), your "day
ends at" -- the longest you have had in any one language; a day's bests
are any one day's, every device's put together.  "Show under my name"
puts a milestone's title under your name, for others to see too.

Under your picture, a band round its foot joins the two sides of the
wreath, its ends under the lowest shards, with a setting in its middle
for a stone: Your stone, in Customize (with the Crystal frame), sets any
gem you have unlocked in any achievement there (gold in one: bronze,
silver or gold).

Your secret rival, under your name and level.  Time is the week's time
spent learning, as Progress adds it up, Monday to Sunday.  A first rival
is 12% above your last two weeks (two hours a week at least).  The hints
are in per cent only: who read more today, who listened more today (Anki
is left out: not everybody uses it), and who is ahead this week, with a
bar of how much of their week you have.  Your week as long as their
whole week: conquered -- a green tick, and for 24 hours 20% more EXP on
everything you do (kept for good once the day is over; once a week at
most, never two at once).  The next week: a stronger rival, 15% above
the stronger of you two.  Not caught up but as busy as the week before:
the same rival.  Less than 85% of the week before: a weaker one, 12%
above your week.  Who they are is never said.  In the preview the rival
is made up from what you do (their week as said, spread over its days,
read and listened in your proportions); in Sluka social, a real learner
picked the same way.

What others will see: your level always, your banner, picture, frame,
stone, title and colours; each number, the ratio, the achievements and your
languages only where its switch in Customize is on (all off as they
come); and you on the level ranking unless you turn it off.  Kept in
data\social.json, with since when you are a member (the first time you
turned it on), how your banner sits and your colours.

Moderation.  Sluka social's moderators are made by Sluka's owner, with
a one-time key each: in a terminal in the app's folder, .\sluka
moderator-key prints a new key (kept only as its fingerprint, in
data\social-moderator-keys.json; once Sluka social is online, its
server's own tool does this); .\sluka moderator-key --lead makes a
lead moderator's, who may make keys too -- from Moderation, for
moderators who may not.  The moderator types it in Customize profile,
under Moderation; it works once.  A moderator's Moderation
page: the reports waiting (dismissed; the picture taken down for a
month; suspended for any number of days; banned -- each but Dismiss
with why, which the person is told, and "are you sure?" first); the
appeals (let back, or kept, with an answer the person reads); who is
suspended or banned (let back); and the log, kept a year.  A suspended
or banned account finds Sluka social locked, its lock red, with until
when and why, and appeals from there; meanwhile nobody sees it -- not on
the ranking, its profile not available, not among a group's members.
Only seeing why, appealing and reading the two texts answer it; Sluka
itself is untouched.  In the preview, Moderation also lets you try it on
yourself, and the red lock has "Let me back".

Groups, under Groups in your profile:

  Make a group     its name (3 to 40 letters; others see it once a
                   moderator has said yes to it), public or private,
                   who may join a public one (anyone at once, or those
                   you let in), members at most (2 to 40), and whether
                   its members see one another's numbers (words read,
                   hours listened, Anki reviews, words known), whatever
                   their profiles hide -- each says yes to it on joining,
                   and it cannot be changed afterwards.
  Join with a code a group's code, from one of its members (ABCD-EFGH):
                   the one way into a private group, and straight into
                   a public one.
  A group          its members, with their levels (and their numbers,
                   where it shares them), its code; for its maker, who is
                   asking to join (Let in, Turn away), taking a member
                   out (×), its size (never below its members) and who
                   may join; Leave the group.  Leaving, its maker's group
                   goes to the member who has been in it longest; a group
                   left empty is no more.  20 groups at most each.

A group's tags, five at most, picked when it is made or by its maker
after: Sluka's own -- languages (the 24 Sluka teaches: Chinese,
Cantonese, Japanese, Korean, Thai, Italian, French, Spanish, Portuguese,
German, Dutch, Swedish, Danish, Norwegian, Polish, Turkish, Indonesian,
Finnish, Greek, Russian, Ukrainian, English, Vietnamese, Arabic), media (Books,
Manga, Light novels, Visual novels, Anime, Games, Movies, TV & drama,
YouTube, Podcasts, Music, News), level (Beginners, Intermediate,
Advanced) -- or words of your own (2 to 20 letters), which others see
once a moderator has said yes to them.  Its picture: for its maker with
a licence, aged 18 or older, made 256 pixels square; others see it once
a moderator has said yes.

Sluka's community guidelines (app\docs\community-guidelines.txt) and
the Sluka social privacy policy (app\docs\privacy-policy.txt) are read
in the panel, at 90% of the window: the links at the panel's foot
(there whatever it shows, but the game text and karaoke menus, with
Sluka's terms on sluka.app beside them), under your profile, and where
you report someone or add a picture.

In this version the groups are a preview, kept on this PC alone
(data\social-preview.json), with three made-up groups to try: Kanji a
day (public, anyone may join; code KANJ-1DAY), Late-night readers
(public, on request, numbers shared: its maker lets you in after a
moment) and Study buddies (private, numbers shared; code STDY-BDDS).
Under Find groups, "Start the preview over" puts it back as it came.

People.  Level ranking, in your profile: everyone on it, by EXP -- with
a licence or without -- and you, unless you untick "On the level
ranking" -- each with their picture in its frame, crystals, crown and
stone.  A name there, or a group's member, opens that person's
profile: their level always; their numbers, achievements and languages
only where they show them; the public groups they are in; and, as they
are on the ranking, their EXP per day: a bar for each of the last 30
days in the level's colour, the 30 days' total and the best day above
it, a day's EXP on hovering it.  Yours is on your profile, and seen by
others only while you are on the ranking.  Report...,
at its foot, sends it to Sluka social's moderators with why, in your
words (5 to 500 letters): once each, and only with a licence.  Five
people's reports hide the profile's picture for a month, until a
moderator has looked; a moderator decides more than that.  In the
preview the people are made up (Sora, reported by four already, shows a
fifth report hiding the picture; Hana has every prestige and ruby in
everything).


7c. Theme packs
---------------

A theme for the word panels over games -- the floating subtitles' (every
bar's) and Sluka Vision's -- with a character in it: a pack exported by
Sluka Theme Studio ("Export a pack", its folder in out/packs/<theme>),
or that folder zipped.  The small card of a word pointed at is the
panel's preview while a pack is on, as Sluka's popup previews a word on
a page: the pack's look, her in it, the word, its standing and its
meanings (no keys, no talk button: nothing is pressed there).

In Sluka's own Settings → Appearance, under Popup style, Desktop themes
(the app's own card there): "Choose a pack's folder..." (Windows' own
folder window) or "A zip...".  A newer export of the same pack is put
in the same way, and replaces it.  The pack is copied into the app's data
(data\theme); nothing of it is in the app until you choose one, and
Remove takes it away.  One pack at a time: another replaces it.

What it does on the panels, all of it the pack's own:

- its look: colours, her portrait or her whole figure beside the word,
  her faces, her blinking and her mouth as she says something, what she
  says about what the pointer is on, and the word in her speech bubble;
- her poses: each change of pose -- a level pointed at, the word known,
  the meanings read -- played as the studio made it, the pose she was in
  leaving to its end, then the new one entering; at rest, her state
  animations (now and then, once, or without pause); her "Appearing" as
  the panel opens, where the pack has it so; mirrored on the right side
  where it says so;
- its moving bars, sweeping in as the panel opens and drifting, and its
  floating bars over three corners and the one that comes and goes
  (from another place in its round each time the panel opens): the
  window's room for them is kept, and they never cover the line.

Every frame is shown, in its order, none skipped and none blank: the
pack's files are fetched once as soon as it is put in, an animation's
frames are decoded a few ahead of the one shown, and her figure is drawn
by the app on a canvas of its own exactly where the pack's CSS lays her
(her box, her breathing, her side, her fading edge) -- never a picture
the web engine would still have to decode as it draws, which would show
nothing for a moment.

A pack's own scripts (player.js, talk.js) and pages are never copied nor
run: Sluka Desktop plays her animations itself, from what pack.json says.
Only pack.json, its CSS, pictures (AVIF, PNG, WebP, JPEG, GIF) and voices
are taken, and its CSS may name only the pack's own files: an address
anywhere else in it is taken out as it is copied, so a pack cannot reach
out of this computer.

While a pack is on, it is the panels' theme here: a popup style of
Sluka's (Settings → Appearance → Load a CSS file...) is not laid under
it.  A popup style -- one CSS file, a community theme -- needs no pack:
it dresses these panels, Sluka's own popup on pages and in Anki's review
screen alike.  Her talk display, where the pack has one: a round button at her feet.
Pressed, the word and its meanings go and only she stays, with the
things you can say to her; choose one and she answers with a line
written for it (one of several by dice, never the same twice running),
with the face given it, her mouth moving, its voice if it has one, and
an animation of hers if one was chosen.  In her answers {read},
{learned} and {cards} are today's words read, words learned and Anki
cards in the panel's language, as Sluka's Progress counts them.
Pressed again, or the panel closed, the word is back.

- The small display: her standing figure beside it, what is said in
  bubbles, the things to say as buttons.
- The large display (a pose of hers on the studio's wider canvas): the
  panel grows to 720 pixels across, she stands big in its middle, her
  face, eyes and mouth over her and her animations played, drawn as
  her figure is, never blank; the things to say float under her in an
  arc, four at a time ("more..."), typed in once they have landed; a
  branch has its own, and "main topics" back; what she says is typed
  into a box beside her head; once said, anything pressed brings the
  main topics back.
- On the way in and out, where the theme has its bars for it: she
  leaves her pose and disappears, three sets of bars cross the panel,
  it changes behind them, they part like claws, and she appears again.
  Going in, her pose leaves at twice its speed (three times when it
  lasts over a second and a half) and the bars wait for the last frame
  of her disappearing; leaving the large display, they start while she
  still plays hers, as long before its end as the theme says, counted
  in her frames as they really play.
- Her own lines (a pack of the studio's newer versions): some as the
  large display opens, before her greeting, and some before it closes,
  one after another, each with its voice; a click goes on to the next,
  and pressing the button again while she says her last ones goes on
  too.  Her voices are as loud as the theme sets her and each line its
  share of that.
- EN | JP: where her lines have Japanese twins, a switch in two halves
  on the large display; the things to say change at once, what she is
  saying stays; the choice is kept for next time.  A Japanese line with
  no voice of its own is not read out in English.
- The theme's pictures round her (the symbols the studio places): up
  to three, behind her or in front of her, each moving as the theme
  says, seen while she idles; mirrored with her where she is.

Clicked on herself (the panel where nothing of the word's is), she
plays her pose's animation for a click, the next one each time where
it has several; after one set to leave her in another pose, she stays
as its last frame shows her until another pose is due.  Her own
animations wait while her mouth moves, and her way into a pose passes
quickly near its start, as the studio plays them.

In Anki's review screen (section 5): the same pack on Sluka's own popup
there -- its CSS in the popup after Sluka's own sheets (your popup style
off under it while the pack is on), her figure, her poses and her talk
display, today's numbers in the language read.  The popup opened on a
word and its hover preview both have her played (the talk button only
on the opened one).  Anki reads the pack from its own address, as it
reads Sluka's files: the app links its packs into the add-on's folder
(its theme folder; a copy, kept in step, where Anki cannot follow a
link), since Anki's review screen may read nothing from another
address.  Only where that is not there yet is it read from the app's
own address.  The app's log says when a pack comes on in Anki and where
from ("from the add-on"), and why, if it cannot.  A pack put in or
taken away shows on the next card.  After updating Sluka Desktop: start
it, then restart Anki once -- the add-on carries the scripts that play
the pack, and lets Anki read its theme folder.



7d. Your page style on more of Sluka's pages
--------------------------------------------

Sluka 0.7.7 has page styles (Settings -> Appearance -> Page style): a
CSS file for its main page.  Sluka keeps Settings in its own look while
one is on -- on purpose, so that a style that went wrong can never hide
what takes it off -- and puts none on its book, video and audio pages.
In the app, two switches under Settings -> Appearance -> Desktop themes,
"Your page style in Sluka Desktop", put it there too:

- In Settings too (off as it comes).  Even then, Sluka's Page style card
  and the Desktop themes card cannot be hidden by a style: they stay
  shown and clickable.  Hold Shift while you open Settings, and it is
  plain for that visit.
- On the book, video and audio pages (on as it comes): Read a book,
  Watch a video and Listen to audio, their shelves and their start.  A
  book you read stays as Book style has it; a film or song playing as it
  is.

Sluka's own copy of your style is used, cleaned as Sluka cleans it;
nothing of Sluka's changes, and the extension in a browser is as it was.
Sluka Bars (sluka-bars-page.css) has a look of its own for Settings and
for those pages.

7e. Sluka companion (Windows)
----------------------------

A character of yours in the side panel, in the room above its buttons
where Sluka's icon is.  Settings -> Appearance -> Sluka companion, after
Desktop themes: choose her panel pack's folder, or the folder zipped
(panel.json and her pictures, voices if she has any).  It is checked as
a theme pack is -- names, sizes, pictures and sounds only, no scripts --
copied into the app's data, and kept until you remove it.  "Show her in
the side panel" switches her off and on; off, or without a pack, the
panel has Sluka's icon as before.

- Opened: she is there at once, standing, and says a greeting in her
  bubble under her, typed out, with her voice if the line has one, in the language "Her lines in"
  says (same card): any of the languages her pack has lines in -- not
  only English and Japanese; a line without that language is said in
  her pack's own.
- Closed: her leave animation, and the panel's slide lasts as long as
  it (0.26 to 0.6 s), slow at first and then faster: she reacts as the
  panel starts to go, and is shoved off with it.  Her "leave" line's
  voice (angry, "angryLeave"), if she has one, plays as she goes, and
  cuts off whatever she was still saying.
- While she types out a line: her talk animation, if she has one; her
  idle animation the rest of the time (her blinks, in the pack Sluka
  Desktop ships for her).
- Clicked on her own pixels -- not the space round her: her interact
  animation, held a moment (her "interactHold" looping, if she has one:
  talking in the pose), then played back, and she stands as before;
  a line of hers for it, if she has any.  Only while she is calm.
- Her moods.  Toggled -- closed within a few seconds of opening (3 as
  her pack comes) and opened again within a few seconds of closing (4)
  -- she is back angry, her angry face and an angry line, and her own
  angry leave.  An ordinary close, after the panel was open a while,
  never crosses her.  Once more: she won't come out -- only her
  bubble, from the panel's left side where her head would be, over
  Sluka's icon, back in the room while she won't come out -- for a
  minute, however often you look.  Opened after that minute, she is
  herself again, with a line of forgiveness.  Opened again without a
  quick toggle -- you stopped -- she is calm again, however cross she
  was.  The seconds are her pack's ("rules").
- Looked at in the open panel: every 90 seconds a line of hers, in turn
  ("idle" lines; angry, "angryIdle").
- Out-of-panel notifications (a second switch, under "Show her in the
  side panel"; off at first): while the side panel is closed and Sluka's
  window is in front, every 5 minutes her bubble comes out from the
  panel's edge beside its handle -- a motivating line, then a taunting
  one, in turn ("motivate", "taunt").  A motivating line may be kept for
  when today's goal is not reached yet ("when": "goalUnmet"), when
  nothing was done today ("notStarted") or once you have started
  ("started"), as Sluka's own Home judges the day.  Clicked, it goes;
  never while she sulks.

Her pack: panel.json ("kind": "sluka-panel", "format": 1) -- her
animations (idle; leave, talk, interact, interactHold as she has them), the angry
mood's (idle, talk, leave), her lines (greetings, angry, sulk, forgive,
interact, leave, angryLeave, idle, angryIdle, motivate, taunt; each
in her pack's own language, with "texts" and "voices" for any others,
by language code: "languages": ["en", "ja", "es"], the first her
own; "textJa"/"voiceJa" of older packs are read as Japanese), the seconds of her
moods, her bubble's colours -- and the pictures and sounds it names.
Fields the app does not know are left out of the copy it keeps.

8. Settings
-----------

config.ini in the app folder, written at the first start, with a comment
on every line. The ones Windows adds:

    [app] shell = auto               webview2 (the app's own windows), or
                                     browser; auto = webview2 where Windows
                                     has its web view, else a browser
    [app] port = 47821               the address of the app's pages on this PC
    [app] web_security = off         see "Security notes"
    [app] pickers = no               yes: Sluka may use the engine's folder pickers
    [network] mode = direct          or offline, or tor (with socks = host:port)
    [window] devtools = no           yes: F12 and the window menu open the
                                     web view's developer tools
    [webview2] runtime =             a fixed-version WebView2 Runtime's folder,
                                     instead of the one Windows has
    [webview2] args =                more switches for the web view's engine
    [browser] ...                    only for shell = browser: as in 0.4.0
    [mpv] scripts = , player =       written by  .\sluka install-mpv
    [links] external = open          or ask, or ignore
    [bar] enabled = yes              the floating subtitles (section 6)
    [bar] button = bottom-left       where their button and the game text
                                     button are in the app's windows:
                                     bottom-right, top-left, top-right,
                                     or none
    [games] enabled = yes            the game text menu (section 7)
    [games] engine =                 another folder with the engine's
                                     files (empty: the engine folder)
    [controller] enabled = yes       a game controller for mpv and the
                                     floating subtitles (section 4); no:
                                     the app does not read one
    [controller] pad = any           or 1 to 4: only that controller
                                     (Windows' numbering, the light on an
                                     Xbox pad; on Tails /dev/input/js0 is 1),
                                     so that another plays the game
    [controller] bar = toggle        the floating subtitles take presses
                                     while Sluka mode is on (View and Menu
                                     together); yes: always; no: never
    (The [controller] lines are not written into config.ini: add them
    under a [controller] line of their own where one is wanted.)

Change the port only if another program has it: the web view files your
books and dictionaries under the address, and a changed port hides them
until it is changed back.  (A config.ini of 0.4.0 has the port and
web_security under [browser]; they go on being read there.)


9. Your data
------------

Everything is in the app folder, under data\ :

    data\storage.sqlite   your words, their levels, Sluka's settings
    data\webview2\        what the web view keeps: books and dictionaries
    data\Downloads\       exports (and backups set up before 0.16.1)
    data\folders.json     the folders chosen for Sluka (its backup folder)
    data\logs\            sluka-desktop.log, crash.log, and the game
                          text engine's notes, hookd.log, and the screen
                          reader's, ocrd.log
    data\sluka.ico        Sluka's icon, made from the extension's
    data\bar.json         where the floating subtitles are, and how set
    data\gametext.json    the game text settings, and for each game its
                          text thread, hook codes and "hook by itself"
    data\screentext.json  for each game, the box read on the screen
    data\mpv-fonts.json   which fonts were copied for mpv (section 4)
    data\theme\          the theme pack put in, if any (section 7c)
    data\speech\         audio subtitles' engine and models, where you
                          downloaded them (section 7): not yours, so
                          uninstalling takes them away with the app

Sluka's engine for game text, and the screen's readers (engine\ocr), are in
the engine folder, beside app: they are part of the app, not of your data.

To keep a copy, close the app and copy the data folder. Nothing of the app
is written elsewhere, except the mpv script and the fonts copied for mpv,
the Anki add-on, the shortcuts, and the small folders under
%LOCALAPPDATA%\sluka-desktop.

From Tails to Windows: the way Sluka itself offers is a backup made in its
Settings on Tails and restored here. Failing that, with both apps closed,
copy data/storage.sqlite from the Tails folder to data\ here before the
first start: that brings the words and settings. Books and dictionaries
have to be added again either way; the two systems' web engines keep them
in forms the other cannot read.


10. What is different from Tails
--------------------------------

- The web engine is Windows' WebView2 (Chromium, as in Edge), not
  WebKitGTK.  Video in the app's own player is whatever it plays, which
  is more than WebKitGTK does: H.264 and AAC included.
- Online by default; on Tails, offline by default.
- The app's pages are served to its web view at http://127.0.0.1:<port>,
  where on Tails they come through the web view directly, with no network
  socket.
- The floating subtitles, game text and the screen read are Windows' only.
- Tails itself stays on version 0.3.0. Nothing in it changes.


11. What was tested, and what was not
-------------------------------------

Tested on Linux, with the same code that runs on Windows:

- Sluka companion (test_companion_page.py, test_companions.py,
  test_deskcompanion_page.py): the side panel with a pack of coloured
  frames, so what is drawn tells which animation plays -- an ordinary
  close and open leaving her calm, a quick toggle crossing her; her in place
  of Sluka's icon, her greeting typed, a click beside her doing nothing
  and on her playing interact, held and back; closed, her leave with the
  slide as long as it; opened again at once, angry, no click then, her
  angry leave; once more, her bubble alone from the left, the same
  within the cooldown, then forgiving; her lines in Japanese, or Spanish (any language of her pack), a line
  without it in her own; calm again
  after a while; her leave line's voice cutting off her greeting's, an
  angry one when angry, stopped when the panel opens again; Sluka's icon
  with her off or without a pack.  Her pack
  put in from a folder and a zip, its panel.json kept with known fields
  only, frames and voices that are not the pack's refused, a theme pack
  told apart; her files served and nothing else; the card after Desktop
  themes in the real Settings, its switch kept; no card but on Windows.

- A pack in Anki's review screen (test_anki_theme_page.py, test_themes.py):
  a stand-in review screen served as Anki serves the add-on's folder,
  its bridge answered as the app answers, a popup made as Sluka's is (an
  open shadow root, its four sheets): the pack asked for through the
  add-on, its CSS in the popup's root after Sluka's sheets, the popup
  style off under it; the popup opened on a word with her figure drawn
  and a pose played frame by frame, from the app's own address; her talk
  display with today's numbers from Sluka's day records; what the pack's
  code put in the popup back after Sluka makes it anew; the hover preview
  hers by the CSS; the pack taken away, all as it was.  Read from Anki's own
  address, the add-on's theme folder, with nothing to be had from the
  app's: its CSS's pictures there, her figure drawn, the talk button,
  the log saying "from the add-on" and no trouble; the app's packs
  linked into the add-on (copied, and kept in step, for a Flatpak), a
  pack put in there at once.  The pictures
  readable by a page of this computer's own, no other site's.  Not
  tried: a real Anki.

- A pack's talk display (test_theme_pack_page.py, test_engine_progress.py):
  in a real Chromium, on the floating subtitles and Sluka Vision: the
  button, the bars crossing the panel both ways, her greeting, an answer
  with today's numbers (the engine's, from Sluka's own day records, read
  only) and its voice, her face and mouth while she speaks, never the
  same answer twice running; the large display: 720 pixels across, her
  figure drawn with her face over it and her idle animation played, the
  things to say four at a time with "more...", a branch and "main
  topics", an answer typed, the main topics back once it is said, the
  window's shape taking the larger panel in; the word back when it is
  closed, and next time the panel opens.  The pack's talk.js never run.
  With Utaha (breathing): filmed through, both ways.
  Newer packs: her opening lines one after another, each voice where it
  is and as loud as the theme and line say (50 % of 30 %), a voice's end
  or a click the next, then her greeting; the pictures round her where
  the theme puts them, mirrored, one in front, shown while she idles;
  EN | JP, the things to say and her answer in Japanese, kept for next
  time, an English voice not read for a Japanese line; her leaving lines
  before the bars, pressed again on; her clicked: her animation for it,
  its last frame held, then that pose's way out and the next pose's way
  in.  With Utaha (still), the user's pack: her voices played (001.wav
  at 30 %, 006.mp3), the three symbols moving, the bars closing over her
  disappearing, her "interact" on a click; going in, her book pose's
  leaving at double speed, all 48 frames of her disappearing, the bars
  on its last frame.

- Theme packs (test_themes.py, test_theme_pack_page.py, test_deskthemes_page.py):
  Settings → Appearance → Desktop themes in Sluka 0.7.6's real dashboard,
  served by the app's host: the card under Popup style, a pack chosen
  from its folder or as a zip, said what it is, taken away, a zip that
  is not one said why; the floating subtitles told each time.
  a pack put in from its folder (or the folder above it) and from a zip
  with its folder or without, through the app's host; only its pack.json,
  CSS, pictures and voices taken, never its scripts or pages; its CSS's
  own files named at their address here, every other address (another
  site, the app's calls, a path out of the pack, an @import) taken out;
  zip paths out of the pack, links and what is too large refused; its
  files served under its own address, kept by the browser, nothing else
  of the folder; the pages told when it changes.  In a real Chromium, on
  the floating subtitles and Sluka Vision: its CSS kept to the panel,
  Sluka's popup style not under it, both back as they were once it is
  taken away; the card the panel's preview, her played in it; her appearing, then entering her pose,
  each change of pose leaving and entering, her state animation when due
  -- every frame in its order, none skipped -- drawn on her canvas where
  the CSS's ::before is, to the pixel; her face away while frames play;
  the level row kept as a level is clicked; the window's room for the
  corner bars, kept off the line.  The pack of Sluka Theme Studio this
  was made for, Utaha (breathing): every frame of its leaving and
  entering shown, and, filmed in a real Chromium over six changes of
  pose, not one frame without her (the first build's way of swapping pictures
  in the CSS: ten).  Not tried: WebView2 itself with a pack.

- More than one bar (test_bars.py, test_bar_page.py, test_dock_page.py):
  through the app, as many bar windows as bars chosen while the floating
  subtitles are on, each its own page, shape, clicks, screen and player
  of the engine's, Bar 1 as before, all back at the next start; each
  bar's line put into its language in turn (already in it: as it is; not
  translated: as it came, and why); Bars 2 to 5 adding no words read,
  no pace and no listening, Bar 1 counting as before; DeepL's and Microsoft's own APIs
  asked as they document, keys checked, kept, never told back; in a real
  Chromium, each bar's mark in its window's shape, the ⋯ menu, the bar
  tabs and each bar's pane; karaoke's ⋯ straight to its settings.

- Sluka 0.7.7: the whole suite with it, as with 0.7.6 -- every part of
  the extension the app borrows still there (its code shipped minified
  now: each name the app imports looked for, forty modules), its
  manifest as 0.7.6's but for the version; Settings → Game controller
  in its real dashboard through the app's host: the app's tab beside
  its twelve layouts, its rows listing Sluka's "With SlukaCC on"
  actions in Sluka's groups and words, the app's choices kept and
  saved apart, the buttons named as Sluka's controller kind names them
  (its notes, "Micro", not taken along), Sluka's reset and note for its
  own layouts away while the app's is shown; Desktop themes after Page
  style.  Your page style elsewhere: Settings plain as it comes, styled
  with its switch on, Sluka's Page style card and Desktop themes shown
  and clickable under a style that hides them, Shift and Settings plain
  in the same window, the rest of the dashboard as Sluka has it; the
  book page's shelf styled as it comes, not while a book is open, off
  with its switch.

- Sluka 0.7.4 and 0.7.6, each: every part of the extension the app
  borrows found in both; Anki cards with their audio clip (0.7.6: in the
  Audio clip format chosen); a popup style on the floating subtitles' and
  Sluka Vision's panel, kept to the panel, its @font-face kept; without
  one, both panels the same to the pixel as 0.21.0's, light and dark,
  with your own meaning, your own dictionaries and the AI check.

- The app's whole Windows shell -- its windows, the never-shown page of the
  worker, the window menu, full screen, downloads, permissions, a page
  that crashed, closing by the page, by window.close() and by the user, the
  end when the last window closes, a second start opening a window --
  against a stand-in WebView2 whose objects are real COM objects reached
  through their tables with ctypes, as the real one's are, and a stand-in
  Windows.  The stand-in's tables were written out, method by method, from
  two independent translations of Microsoft's WebView2.h, and every place
  in a table the app calls was checked against both.
- The same with the app's real HTTP front, its pages and the page script's
  calls naming their window.
- mpv: the real script and the real app over stand-in pipes; and (new in
  0.5.1) the real script run in a stand-in mpv whose functions answer as
  mpv 0.36's do, through a whole conversation with the app: hello, its
  look, a line, its words drawn, a word pointed at, clicked, graded, a
  Japanese line, a long one broken into rows, the player closing.
- Anki: the real add-on in a stand-in Anki, met by the app's real code over
  the port as on Windows; (new in 0.5.1) its Qt refuses to make a web
  profile off Anki's own thread, as the real one cannot -- the add-on of
  0.5.0 falls into exactly that, the one of 0.5.1 does not.
- The floating subtitles: their page in a real Chromium
  (Chrome, which is what Windows' web view is) with a stand-in for Sluka's
  engine -- a line, its words in their colours, a card, a panel, grading
  by button and by key, moving, sizing, the bar's buttons -- and
  photographed beside your screenshots of Sluka's own subtitles, card and
  panel; their window and the app's side end to end, against the stand-in
  Windows: made, shaped to what the page draws, clicks through and back,
  Ctrl, another screen, the window menu, the command line, the address
  for other programs, the bar back at the next start.
- The copies of variable fonts, against FreeType and
  fontTools: the same letters as the font at that weight.
- Game text: Sluka's engine (hookd.py) loading a stand-in
  for LunaHost64.dll -- a library of the same functions, built for the
  tests -- by the same declarations LunaTranslator uses, through the whole
  conversation: LunaHook's messages asked for in English (each one's
  placeholders checked against LunaHook's own), LunaTranslator's settings,
  a game hooked (by a stand-in for LunaSubprocess's dllinject), connected,
  its threads and lines, its engine, threads synced, hook codes, Windows'
  text functions, let go and hooked again, a game hooked already, one
  that cannot be opened, one that never connects, a library that cannot
  be loaded, an engine that stops (started again) and one that keeps
  stopping (left).  The app's side end to end against it: the dialogue
  picked by itself, picking by hand, two threads together in the order
  picked, what is kept for a game, the game hooked again when it starts
  again, programs of the same file, the settings passed on, the clicked
  window, administrator.  The engine folder's files against ENGINE.txt
  (their kinds, the functions called, their checksums).  The text filters
  on the cases LunaTranslator and Textractor fix; the clipboard and the
  programs and windows, against stand-ins for Windows' functions; the
  WebSocket client against a WebSocket server; the menu in a real
  Chromium, light and dark.
- The screen read: Sluka's screen reader (ocrd.py) loading
  stand-ins for LunaTranslator's CVUtils.dll and NativeUtils.dll --
  libraries of the same functions, built for the tests -- by the same
  declarations LunaTranslator's own Python uses (until 0.12.4, a stand-in
  for LunaSubprocess64.exe's SnippingTool mode too); Google Lens against a
  stand-in web server,
  directly and through a SOCKS5 proxy (Tor's way); on a pretend screen.
  Each reader's settings as LunaTranslator gives them (4 threads on the
  CPU; either way of writing, or the one asked; pictures made bigger for
  Windows' OCR, which reads no smaller); the lines
  put in order, vertical text, furigana left out, Windows' spaces between
  Japanese words taken out; when to read (as the text changes and stands
  still, a line that comes a letter at a time, a picture read before not
  read again, every few seconds, after a click), the game behind another
  program, minimized, closed, its window made bigger; the box dragged;
  a reader that cannot start ("auto" goes to the next).  The app's side
  end to end: the Screen tab, Sluka's windows left out of the pictures
  (or stepping aside where Windows cannot), the box kept for the game and
  read again when it starts again, stopping, another reader, the
  clipboard, a screen reader that stops (started again).  The menu in a
  real Chromium, light and dark.  The doctor's lines and ocr-check.
- The Screen tab's keys: written and read as people write
  them, the ones that would be taken from typing refused, against a
  stand-in for Windows' hotkeys -- held while the Screen tab is chosen and
  let go when another is, a key another program has refused and said, all
  let go while one is chosen in the menu, each of the four pressed (a box
  dragged, read at once, read once, stopped and started).  The menu's key
  boxes in a real Chromium, light and dark.
- remove-from-pc: this copy's shortcuts, add-on and mpv
  script taken away, another copy's left.
- Setup's work, against a stand-in Windows (its folders,
  its list of apps, shortcuts, the app running) and the app's commands:
  installing where asked ("Program Files" refused, a folder that cannot be
  written to, a copy unpacked by hand updated where it is, which folder
  holds one); the newest extension zip in Downloads; the shortcuts as
  chosen, another copy's left alone; updating from zips -- the
  extension's, Sluka Desktop's, a setup's, neither, Linux's edition --
  with your data, the extension and config.ini kept, and 0.10.0's console
  setup taken away; all or nothing where a file is in use (each of the
  moves made to fail in turn: the folder exactly as it was); a zip that
  would write outside its folder; uninstalling, keeping your data or not,
  without Python, an older app's; the running app seen on its address.
  Then the same program built for Linux (its work without its window),
  given the real Setup: it installed the real app, whose own commands put
  the extension in and made its menu entry; updated the extension from a
  zip and itself from the Setup (your data kept, its own program put
  beside the app, byte for byte); uninstalled, kept your data, installed
  again there, uninstalled for good.  The Setup itself: a 64-bit Windows
  program with a window and no console, its icon (all nine sizes), its
  manifest (no administrator, Windows' own controls, sharp on a high-DPI
  screen) and version, and the app's files after it, exactly the zip's.
- The worker page's window, asked to show itself, stays
  hidden (the stand-in Windows asks a window first, as Windows does).
- Sluka Vision, end to end on a pretend screen: Google Lens'
  request and answer written and read by their field numbers (Chromium's
  lens_overlay protos), against a stand-in Google that reads the request
  as protocol buffers and answers a layout of paragraphs, lines and words;
  furigana left out (over a line, beside a column, tilted with its line),
  columns read right to left; the window in front read at its key, chosen
  by a click, or read again by itself once a change has settled -- not
  read again when nothing changed, nor while the change goes on, nor when
  it is turned off; the words of a changed line put away at once, all of
  them for a window made larger; the game behind another window,
  minimized, moved, closed; Google refusing, Sluka offline; another reader
  (a line each, no words).  The app's side: the tab's state, keys and
  calls, the overlay's page fed and its engine player, the floating
  subtitles put away and back.  Its window, in the stand-in Windows:
  topmost, no taskbar button, never the keyboard, kept out of pictures of
  the screen, laid over the game's inside (all but a row where that is a
  whole screen), shaped to its words, hidden and shown as the game goes
  behind and comes back, moved with it, gone with the tab.  The page in a
  real Chromium: each word's place along its line (Lens' words, or the
  letters spread), tilted lines, columns, a word over two lines, the
  underline colours by level, the card, the panel, a grade, lines put
  away, the parts of the window drawn on, a screen at 125 %.  The Game
  text menu's new tab, and the Other program tab gone.
- A button's animation over a line, frame after frame:
  its words stay, and go only once it stands still otherwise than it was
  read; a line lit and kept lit goes within a second and comes back dark
  again; the lines of the word pointed at do not have the window read
  again by themselves (other lines do, and so does letting go); the
  taskbar in front is never the game, nor the window chosen.  Each fails
  with 0.12.0.  Sluka's grading keys held for an open panel only while the
  game itself is in front, pressed into the page, given back as the panel
  closes; the lit level back to New and a double-click that does not undo
  itself, in Sluka Vision's page and the floating subtitles'; a line
  under the pointer kept until it leaves; the 👀 in both panels (not in
  the card).  The engine's count of a click, with Sluka 0.7.4's own
  counter (lib/lookups.js) in a real Chromium: a hover is not a lookup, a
  click is, once a minute at most, written under this device's name
  beside the others', shown from the third.  The never-shown window:
  shown without being asked, or by its style, it is hidden again; its X
  only hides it; Sluka's windows that do not show are never told to stay
  out of pictures (each fails with 0.12.0).
- Sluka in screenshots and recordings: the reader says
  whether it reads the game's own window or the screen -- at once when it
  has to read the screen, and only after a moment of the game's own
  picture again (each fails with 0.12.1); with the game's own window read,
  nothing of Sluka's is left out of pictures, its words' window included
  (told only while it shows); where the game's own window gives no
  picture, the screen is read, Sluka left out meanwhile, and the menu says
  why once; in again when it gives one; in the Screen tab the same for the
  floating subtitles; another tab puts every window of Sluka's back in
  pictures, whatever was left out before.
- What counts on Sluka's Home page.  The mpv script's
  looks at the player, in the stand-in for mpv: once a second while a file
  plays and at once at each pause, seek, end, change of sound or of file,
  none while it stays paused, a last one before it closes, and each line
  with when it starts and ends (that test fails with 0.12.2's script).
  The counting itself (web/progress.js) in Chromium, against Sluka 0.7.4's
  own lib/stats.js, lib/reading.js, lib/listening.js and
  lib/languages.js, with a stand-in for Sluka's worker that writes as its
  worker does, read back from the day records as the Home page reads
  them: a line paid for at the reader's pace and written as words read;
  the same line again the same day, in the same run or the next, counting
  nothing more; lines skipped through counting next to nothing; only the
  language's own writing counted, and nothing with "Count words read" on
  Sluka's own; the pace learned from the lines (400 a minute measured,
  460 used, with Sluka's margin) and the pages' own left alone; a line
  typed out, or read again a letter differently, being one line; Sluka
  Vision's paragraphs each once, and only while shown; a film counted by
  the Your videos rule (a seek: no more than the second it took; muted:
  nothing), its row in the Listening tab, and nothing for a film in a
  language you do not learn, or that nothing names (held time counted
  once its subtitles turn out to be Japanese); a subtitle line counted as
  subtitle words once half of it has played, and once in a file; two films
  at once counted once; half a game's time as listening, and none once
  its text is half an hour old; a write that fails offered again and
  never counted twice; a Sluka whose worker does not know the messages
  written to directly; what is owed sent as the page goes.  The engine
  whole, with Sluka's own modules and data (Spanish): answering as before,
  counting the floating subtitles', mpv's and a game's, and a worker that
  takes eight seconds a write never holding a line up.  The play
  clock: with stand-ins for the menu's state (the game in front, Sluka's
  own window, another program, not hooked, the Clipboard tab, five idle
  minutes, a key, new text, a controller -- a stick trembling at rest is
  no use of it -- the computer asleep, a box in no window), and through
  the Sluka Vision tab on its pretend screen.
- The law's side (test_legal.py): LICENSE.txt and its
  notices (NOTICES.txt, from 0.12.5) say what they must (Microsoft's terms
  for its runtime files, the GPL's parts needing no acceptance, Google
  Lens, the games), and every licence file they name is there, every
  program file of the engine named; each of Sluka's own files says its
  licence at its top; hookd.py and ocrd.py import nothing of the app's,
  and nothing of the app's imports them or loads LunaTranslator's
  libraries; the Snipping Tool's reader gone, a choice of it becoming an
  offline reader, and only its three copied files taken away; Google Lens'
  question put once, nothing sent to Google before the yes (Sluka Vision
  end to end, on its pretend screen), the yes kept, a no choosing an
  offline reader; ONNX Runtime's trace events turned off through its own C
  API, against the real ONNX Runtime (Linux's); a font that says
  "Microsoft supplied font ...  Any other use is prohibited", or whose
  embedding is "restricted", refused a copy, an Open Font License one
  copied as before; the add-on's licence going into Anki with it.  Setup:
  its licence agreement written from LICENSE.txt and Go's own LICENSE,
  shown by --headless license, and needed (--accept-license) to install,
  update or put in a zip; built for Windows and vetted (go vet) with its
  dark look.
- A game's own window that keeps an old picture
  (test_frozen_window.py), on the pretend screen: a device context that
  keeps the title menu given up at once for Windows' own drawing of the
  window, Sluka Vision then reading the game as it is, its words still in
  recordings (that test fails with 0.12.4); a window whose every picture
  is frozen read off the screen once the game has gone on a few seconds,
  said once in a message of its own and in the menu, and tried afresh
  when what is read is set again; never taken for frozen behind another
  window, in a scene that stands still, or where only Sluka's own words,
  card or panel change the screen -- a panel left open over two fifths of
  the window included; the Screen tab the same.  Setup's size: a quarter
  larger, less where that would not fit on the screen, never smaller than
  Windows' own (Go's test).  The agreement and its notices: what each
  says (the law and ARN included), the notices shown after the agreement
  by --headless license, and the old notices file taken away by an update
  from 0.12.4.
- Anki cards from games and films (test_cards.py,
  test_engine_anki.py, and the pages' and mpv script's own tests): the
  game's sound kept by when each piece was played, silence where nothing
  came, the last minute only; a line's clip from before it came to where
  its voice stops, over music too, or to the next line, waiting for the
  rest of the voice when picked at once; with the lines either side; the
  picture of the game's window; a hooked game's lines and Sluka Vision's
  reads kept with their game, its sound followed and let go of.  In a
  real Chromium against the extension's own modules: the panel's Anki key
  as a page has it, the sentence cut as a page cuts it, the pick with its
  form and source, the clip made by the extension's own encoder (WAV here,
  where Linux's Chromium has no AAC encoder; AAC where it has) and the
  picture its JPEG, a video chosen giving the picture; a film's clip read
  out of its file by the extension's own reader, padded as a subtitle's.
  The bar's and Sluka Vision's Anki key, by a click and by its key; mpv's,
  drawn, pressed, with the file, its sound track and the frame.
- Sluka social hidden until released (test_dock_page.py):
  in a real Chromium, three buttons, Sluka social as if off though on,
  the extension's own icon at 168 pixels with "Learn while you play", only
  Sluka's terms at the foot; shown, all as before.
- Five more secret milestones (test_social.py,
  test_secret_moments.py, test_dock_page.py): Detective five days in a row,
  a day missed starting again; Card Whisperer, Projectionist, Midnight
  Showing and Night Owl from the moments the pages tell, at the app's own
  hours, nothing kept before Sluka social is turned on; Interior Designer
  at three frame styles; the engine's and the shim's parts run as they
  are, each moment at most once in five minutes and never the word; Anki
  allowed only its own; in a real Chromium, all seven with their own
  signs.
- Milestones by difficulty (test_social.py,
  test_dock_page.py): each its difficulty, 1 to 5, the secret ones apart;
  in a real Chromium, a heading and count for each difficulty, what you have
  first in each, its name above each title, the secret ones last in the same
  rosettes.
- Secret milestones and your groups above
  (test_social.py, test_socialpreview.py, test_dock_page.py): only those
  found sent, never the rest; Detective on the seventh different day, the
  same day counted once, only the days kept; one as your title.  In a real
  Chromium: below the milestones, in colour, their hint in italics; none
  found, nothing; Lena's two, Kenji's locked with his milestones; your
  groups above the big buttons, their rows as wide, their pictures as big.
- The cut gem, the orbit and Groups & ranking
  (test_dock_page.py): in a real Chromium, a pair of stars more with each
  prestige, the star on top from VIII (in front of the picture, above it),
  the stone hung under it; the badges at every size; one big button, its
  menu wide on every step from it and back, its four big buttons, your
  groups under them, Moderation small at its foot for moderators only.
- The achievements back in General, their page alone
  (test_dock_page.py): in a real Chromium, the four between EXP per day
  and the languages; their page centred, two by two, each card's nine
  gems side by side, no milestones; no favourite anywhere.
- Profile tabs and milestones (test_social.py,
  test_socialpreview.py, test_engine_social.py, test_dock_page.py):
  milestones shown as they come, hidden by hand and kept so; the new
  milestones' rules; coming back and a day of both records from every
  language's days, only after 30 days learned; your best place in a
  day's ranking.  In a real Chromium: General (the achievements in it)
  and Milestones; the achievements' page centred, two by two, its gems
  side by side; Kenji's milestones behind a lock.
- The privacy policy's fingerprint (test_social.py): a
  changed text asks for acceptance again, as before.
- The level ranking's heading (test_dock_page.py): in
  a real Chromium, "Leaderboard" bold, italic and large above the list,
  with its trophy, both on the list's left edge.
- Checks, limits, the ranking by EXP gained
  (test_socialpreview.py, test_social.py, test_dock_page.py): a group's
  name, its own tag, a picture let through or refused (why needed,
  never one's own, logged); a name unseen and unfound until let
  through; 200 KB and 500 KB; once every 24 hours, each its own,
  removing not starting it again; the ranking by each span, sorted.  In
  a real Chromium: "Waiting for a yes", a name let through, a tag
  refused; your picture waiting, its button off for 24 hours; the
  ranking's six spans.
- A sharing group's numbers (test_socialpreview.py,
  test_social.py, test_engine_social.py, test_dock_page.py): its totals
  the sum of its members', its days the sum of theirs, only for its
  members; the engine's weeks and months from Sluka's own records, all
  languages together.  In a real Chromium: its leaderboard re-sorted by
  each measure, you marked, each with their frame; its four charts by
  day (30), week (26), month (12) and All Time, all at once from the one
  toggle above them, a bar's own on hovering it.
- Finding groups, banners, members' frames, leads
  (test_socialpreview.py, test_dock_page.py): never a private group nor
  its tags; by words in a name or a tag; by tags, all of them; sorted;
  a group's banner a licence's, 18 or older, its maker's only, unseen by
  others until a moderator's yes; members with their stone and frame; a
  lead's key makes a moderator who cannot make keys.  In a real
  Chromium: the cards, a search, tags found and picked, a group's
  banner and its members' framed pictures, your own group's banner, a
  lead's key shown once.
- Moderation (test_socialpreview.py, test_dock_page.py):
  a key works once, typed any way, kept as its fingerprint; reports from
  the seed and your own; why needed but to dismiss or let back; never
  on yourself; 1 to 3650 days; suspended or banned out of the ranking,
  profiles and groups; a suspension over by itself, a ban not; let
  back; a picture taken down for a month; appeals -- one at a time, 10
  to 1000 letters, never answered by yourself, kept or let back with an
  answer; the log a year; a suspended account's calls refused but its
  standing, appeal and the texts.  In a real Chromium: a wrong key, the
  right one; the reports, a suspension without why refused, with why
  asked first then done, a picture taken down, let back; yourself
  suspended -- the red lock, until when, why, an appeal sent -- banned,
  and let back.
- Anki's goals (test_social.py, test_dock_page.py):
  its gems and its day's milestones at half (49 a day: none, 50, 250,
  500), the other three's as they were.  In a real Chromium: "I have
  read" off until both texts are opened, each marked once opened.
- Accepting Sluka social's rules (test_social.py,
  test_dock_page.py): refused without the acceptance or without 16 or
  older said; kept with its time and the texts' fingerprint, over a
  restart and with the engine not answering; a text changed: not
  accepted until accepted again.  In a real Chromium: the card before
  anything of Sluka social, Accept and continue off until both are
  ticked, each text read at 90% and the card as it was left on coming
  back, accepted: your profile; Not now turns it off; the texts changed:
  asked again.  The picture: its fit kept within bounds, reset when it
  is taken away, in the ranking with you; in a real Chromium, kept whole
  (600 by 300), dragged in the head (the head's 1.65 times taken back)
  and zoomed, shown so on your profile and in the panel.  Taking a
  member out: asked first; Cancel and Escape leave them in, nothing
  sent; sure, taken out.
- Banners, Customize, colours, the ratio (test_social.py,
  test_socialpreview.py, test_dock_page.py): a banner only a licence's,
  18 or older said, an image, 1 MB at most, its fit kept within bounds
  (0-100%, zoom 1-3) and over a restart, taken away; colours #rrggbb or
  as they come, anything else refused or read as as-it-comes; the ratio
  hidden as it comes; Lena's ratio; the frame crystal as it comes, a gem
  ring only in a gem unlocked (the highest where none is named), kept,
  in the ranking.  In a real Chromium: your profile
  drawn as others' (banner in your level's colour, name over it, six
  boxes with icons, 8/5, closed eyes where hidden, no switches there);
  Customize's switches sent and your profile drawn again after; a wide
  picture made 1600 by 320, dragged sideways and zoomed, shown so on
  your profile; the bar, chart and icons in the colours chosen; as
  others see it; the banner taken away; your frame -- crystal as it
  comes, the stone only with it, a gem ring (the highest unlocked, then
  one picked, locked ones not), none (no ring) -- on your profile, in
  the panel, and others' on the ranking; Hana's crown after her picture
  and above it, its band across the circle's top, the band under her
  picture out past her lowest shards; her achievements centred, 134
  pixels.
- The ranking's pictures, the chart, the new milestones
  (test_social.py, test_socialpreview.py, test_playclock.py,
  test_engine_social.py, test_dock_page.py): the curve's landmarks
  kept (a casual year about 50, a dedicated one about 100) with each
  level still costlier than the last and level 1000 between 470 and
  500 million EXP; level, EXP, games-played and all-four milestones
  reached as said; time played kept by Sluka game & social only when
  Sluka's engine was told it, ten minutes at most at once, kept over a
  restart, a failure there never stopping the clock; each day's EXP
  from every language's days, older three-value days still read, Anki
  reviews and new known words per day from the extension's own records;
  Hana first on the ranking, everyone's stone and picture there; the 24
  language tags.  In a real Chromium: no initial over a picture; the
  ranking's framed pictures with their stones; the chart's 30 days,
  total, best day, hover and table; Hana's profile; the new rosettes;
  the legal links at the panel's foot -- there with Sluka game & social
  off, plain text, Sluka's terms to sluka.app/terms in a new window,
  the texts at 90% with their headings in Sluka's serif, hidden in the
  game text menu.
- Tags, group pictures, the guidelines and the policy
  (test_socialpreview.py, test_social.py, test_dock_page.py): tags
  Sluka's own as they are spelt, your own held for a moderator and
  shown to the maker alone, five at most, kept let through when changed;
  a group's picture only its maker's, with a licence, 18 or older, a
  picture, held for a moderator; the texts shipped with the app and no
  other file to be had.  In a real Chromium: picking tags, a sixth not
  to be had, your own held; a group made with them, a tag taken off; its
  picture added and shown in the list; none without a licence; the
  guidelines and the privacy policy read in the panel.
- Milestones and titles (test_social.py,
  test_engine_social.py, test_dock_page.py): each earned from a day's
  bests, the longest streak, the days learned, the languages, rivals
  conquered and the level; a title only one earned, shown in the
  ranking; the engine's day bests and streaks as Progress counts them.
  In a real Chromium: the milestones below the four, earned and not, a
  title chosen and shown under your name; titles in the ranking and on
  people's profiles.
- The secret rival and the stone (test_rival.py,
  test_social.py, test_engine_social.py, test_dock_page.py): a first
  rival above your last two weeks, two hours at least; caught up,
  conquered, 20% for 24 hours counted as it goes and kept after, never a
  second the same week; stronger after a conquest, the same when as
  busy, weaker when less; the hints in per cent alone, nothing telling
  who; kept between starts.  The stone: only one unlocked, kept.  The
  engine's last ten weeks of days.  In a real Chromium: the rival's card
  under your name and level, its hints and colours, conquered with its
  boost; the band and its empty setting; a stone chosen, locked ones
  not to be chosen, set under the picture.
- Your profile (test_social.py, test_engine_social.py,
  test_dock_page.py): a picture only with a licence and an 18-or-older
  yes, only a PNG, JPEG or WebP that is one, 400 KB at most, removed; the
  licence and the reading time as Sluka's own code tells them; listening
  against reading.  In a real Chromium: the panel's title and your name
  in Sluka's serif; your numbers in your profile, not the panel; the
  profile at 90% of the window and back; a picture cut 256 pixels square
  and shown; the panel's ground the extension's cards' (Pure black,
  Dark).
- The frames (test_dock_page.py): the picture's frame
  in its gradient; the side shards and the crown's points (none, three,
  five) at each prestige.
- The profile's look (test_dock_page.py), in a real
  Chromium: the buttons below the profile once it is up, out of sight
  until scrolled to, and back at the foot with it off; the achievements'
  emblems and their page (each framed, its gem, the way to the next, all
  nine with their marks), someone else's too; no crystals below level
  100, two at prestige I, six at III, fourteen at VII, the crown's one,
  three and five at VIII, IX and X on; back a step at a time.
- People (test_socialpreview.py, test_dock_page.py): a
  profile showing only what its owner shows, the level always, public
  groups alone; reports needing a reason, once each, a licence, five
  people hiding a picture for a month and its coming back after; the
  ranking by EXP, you on it or not.  In a real Chromium: the ranking, a
  profile that shows everything and one that shows nothing, reporting
  (a too-short reason said), the picture blurred after, a group's member
  opening their profile.
- Groups (test_socialpreview.py, test_social.py,
  test_dock_page.py): made, their names and sizes kept to their rules,
  private ones joined by code alone; joining by code, a group that shares
  numbers not without a yes to it, and its members' numbers shown only to
  its members; asking to join, taking it back, being let in; the maker
  letting in, turning away, taking out, and no one else; its size never
  below its members, full is full; leaving passing it on, an empty one
  gone; 20 groups at most; kept between starts; the app passing each call
  on.  In a real Chromium, against the preview itself: making one (a
  wrong name said), its code, letting someone in, its size, leaving;
  joining by code a group that shares numbers; asking to join a public
  one.
- Sluka game & social's profile (test_social.py,
  test_engine_social.py, test_dock_page.py): the level curve landing
  where it was meant to (a casual year about 50, a dedicated one about
  100, level 1000 reachable), always a little dearer, its colours and
  prestiges, Roman numerals; the achievements' gems; the profile from
  Sluka's numbers, asked of the engine as the app's own question and kept
  half a minute, each number hidden as it comes, the ranking switch,
  kept between starts; no engine, no answer, or a wrong one, said.  With
  the real extension's own modules: every device's days put together,
  only the languages ticked, the known words, the time as Progress adds
  it (a book's time cut to its words, Anki's guessed at the timed pace),
  and nothing written.  In a real Chromium: the lock opening, then the
  profile; its level's colour, the numbers and their eyes, the gems, the
  languages, the ranking switch; on already, straight to it; a prestige;
  numbers that cannot be read.
- Words read (test_speech.py, test_bar_page.py,
  test_progress.py): the Audio tab's lines told to the floating subtitles
  as heard, and so to Sluka's engine, which counts no reading for them;
  the pace learned before forgotten, learned anew.
- The side panel (test_dock_page.py), in a real
  Chromium: its four buttons in their order, the last at its foot; the
  lock and its words, opened while Sluka game & social is on; that switch
  asked of the app, green while on, the handle too; the panel's green
  outline and glow while anything is on, its own shadow while nothing is.
- Translation (test_linetrans.py, test_engine_anki.py,
  test_dock_page.py): a game's lines put into the language chosen for
  it, the floating subtitles told the language, not translated for a
  game not asked for nor once turned off, Sluka's own language told again
  after; the lines in turn without holding the game's text up, one no
  longer the newest left out; one Google does not translate shown as it
  came, and why said; karaoke not following a translated line; the
  languages offered (a custom one only where Sluka is set to it) and the
  settings kept.  The engine: Google Translate asked as the word panel
  asks it, from the language Google finds, a long line in pieces of its
  sentences, the answer to the app and never the page, none waited for
  past its time.  The menu in a real Chromium: the switch and the
  language in the three tabs (not Audio or Sluka Vision), what to do
  where there is no game, a failed line said.
- The side panel (test_dock_page.py, test_audio_page.py,
  test_doctor_rows.py), in a real Chromium: its handle at the bottom of
  the left edge, whatever corner [bar] button names, sliding the 400-pixel
  panel in and out, the handle and a click outside closing it; its three
  long buttons at the bottom (the subtitles' alone where there is no game
  text); the subtitles and karaoke turned on and off, green while on, the
  handle too; karaoke's ⋯ and its menu, "Start the pace again"
  asked of the app and the floating subtitles' page forgetting that game's
  pace (or all); the game text menu in the panel, its tabs as before and no
  karaoke switch in them; the back arrow and Esc returning to the buttons;
  the old dock's saved place forgotten.
- Karaoke (test_karaoke.py, test_bar_page.py,
  test_audio_page.py): a voice's syllables, one beat each, at 5, 7.5 and
  10 a second, over the game's music, none in music alone or silence; a
  breath between phrases a pause, the line's end a rest.  End to end: a
  line shown (Clipboard tab), the game's voice played into the app as
  Windows hands it over, each beat told to the floating subtitles' page
  in turn, the voice begun before the line came heard from just before
  it; the game in front, the one whose box is read, never Sluka's own
  window; no karaoke in the Audio tab or with it off; the speech model's
  check after a line, where asked, of the line's own sound, and its speech
  engine stopped as the tabs are left.  The page in a real Chromium: words
  lit beat by beat, by their readings (or counted without them), the
  light set on the next phrase at a pause, all of the line at its end,
  another line's beats lighting nothing; the pace tuned by a line, and,
  where the model checks, only by one it heard said as shown.  The menu's
  switches.  Audio subtitles' windows of 5, 15 and 30 seconds (30 by
  default) and "Test my PC" among them.
- Line timing (test_speech.py, test_audio_page.py): a
  longer pause keeping a sentence said with breaths in it together, the
  longest line cut at its quietest; each line sent with a window of its
  own length (audio_ctx), or none for the whole 30 seconds; the pieces of
  a sentence joined on the bar (its card from the first piece's time),
  and not where joining is off; pieces waiting for a slow engine heard
  together; the settings' choices; "Test my PC" on the timings a GTX 1660
  gave with whisper.cpp's own NVIDIA build (its older build said), on a
  quick card's, a slow one's, and a test that does not finish; the card
  the engine says it uses, or that it found none.  The sound coming again
  after a silence heard from just before it comes, wherever that is.
- Audio subtitles (test_speech.py, test_audio_page.py):
  the downloads against sites standing in for GitHub and Hugging Face --
  each file checked against the SHA-256 its publisher gives (pinned, or
  asked of Hugging Face's and GitHub's own listings), a file that is not
  the one expected deleted and never used, a download that broke off
  (twice) or was stopped going on from where it was (in the same start of
  the app and the next), a site that sends the whole file again, one that
  refuses, a full disk, Sluka set to work offline; an engine's archive
  unpacked without its folder, and one with a file outside it, none of
  its server, or damaged, refused; Remove, Discard, a removal while it
  downloads, Remove everything (and nothing else of the data folder),
  what Windows held on to taken away at the next start; Setup's uninstall
  taking data\speech away with your data kept (Go's test).  The game's
  sound cut where it goes quiet, over music too, a click and music alone
  left out, speech with no pause cut at its quietest; made 16 kHz; what
  Whisper writes over music left out.  End to end, against a stand-in for
  whisper.cpp's server (run as the real one is, with its arguments, and
  answering in its JSON): a game's sound played into the app, each line
  cut, sent as a 16 kHz WAV with its language, shown on the floating
  subtitles and kept for its Anki card with its game and time; a
  video-credits line left out; the NVIDIA engine that cannot start giving
  way to the processor one; an engine with no speech detector; a model
  that cannot be read; the game chosen by clicking its window, the game
  closing, another tab; settings changed while listening; lines too late
  skipped and said once.  The tab in a real Chromium: what it needs, the
  Japanese model offered to a learner of Japanese alone, progress, Stop
  and Resume, Remove and Remove everything at a second click.
- The hook clean-up's new cases, and lines as written
  that must not be touched by them.
- Sluka mode: switched by View and Menu together (and
  neither sent on), View or Menu alone still sent on, the bar taking
  presses only while it is on, mpv whatever it is; the badge on the bar's
  page; each press's way written in the log.
- The Screen tab's pause and freeze keys and its "Show
  Sluka in screenshots and recordings", against the stand-in screen
  reader: the game paused and let go of (by the key, the tab left, an app
  that ended), the line kept and let go of, Sluka's windows in and out of
  the pictures.  Not tried on a real game here.
- The game controller: the engine against the
  extension's own layouts and hold buttons (lib/pad.js, Settings' own
  defaults and changes to them, its switch), each press named as SlukaCC
  names it and sent on; the mpv script in its stand-in mpv (the words
  stepped through, opened small and big, known, played on, on into the
  next line and back, a line right to left, the panel's buttons gone
  round and pressed, its meanings scrolled, a level at a time, the
  video's own buttons, the subtitles earlier and later); the floating
  subtitles' page in a real Chromium; and the app's side (test_pad.py):
  XInput's buttons and stick, the kernel's joystick devices of an Xbox
  pad, a PlayStation pad and an 8BitDo in D-input mode, who is told of
  a press for each window in front, a held D-pad repeating as Sluka's
  does, two controllers, one gone, one chosen.  And Settings → Game
  controller's own tab for the app, over Sluka's real controller
  settings: its layout kept apart from Sluka's settings, changed, put
  back; the button names, Xbox's by default.
- A restore's write of more than 8 MB from a real page
  through the app's real server, and read back whole; failing, as users
  saw it, without the fix.
- The backup folder, end to end: the extension's real
  dashboard and worker served by the app's real host, its folder window
  answered with a folder standing in for G:\My Drive\Sluka -- chosen
  from Settings → Sync & backup, the phone's backup there merged in
  through the Google Drive steps, this computer's written beside it with
  the phone's words, and after a start again the folder still chosen and
  written to.  The folder's calls (test_folders.py): kept across starts,
  read and written in pieces and put in place whole, folders made and
  removed, a folder gone said to be; nothing outside it reachable (..,
  a full path, a link out of it, a folder never chosen, another site).
- Your own dictionaries in the panel: in the engine
  against the extension's own modules (Sluka's worker asked as a page
  asks it, Settings' place for them, its renderer's markup and each
  dictionary's own sheet, plain text for mpv, a word none has as
  before); in the bar's and Sluka Vision's pages (instead of Sluka's
  meanings, under and above them, a link opened by the engine); in mpv
  (the three places).  The kinds of file made into Yomitan dictionaries
  (test_dictfiles.py): each kind as its makers write it -- StarDict with
  and without its type sequence, 64-bit offsets, synonyms, HTML; a
  UTF-16 Lingvo file with its markup, stress marks, optional parts and
  links; JMdict, CC-CEDICT, CC-Canto, Folkets and kaikki plain and
  gzipped -- in a zip, a tar and compressed; names in an archive kept
  inside it, an archive that would fill the disk stopped, what is no
  dictionary said to be so; the dashboard's calls.  End to end, in the
  dashboard's card with the app's real converter behind it: a StarDict
  set, a Lingvo file and a gzipped CC-CEDICT each read by the
  extension's own Yomitan reader, a table and a Yomitan dictionary
  passed on as they are.
- The AI check: in the engine against the extension's
  own settings and providers (offered only where it is on, a key or a
  button as a page offers it, its title naming the company, F unless a
  grading key has it; the word, its sentence and its language asked of
  the worker; its answer, and what went wrong, told to the panel); in
  the bar's and Sluka Vision's pages (the key, the button, F, held in a
  game, asked once, the answer under the meanings with "Your
  question"); in mpv (the key drawn, F only while the panel is open,
  the answer, the button and a click on it).  Sluka Vision's keys
  pressed quickly: a word about a picture let go of is not taken for
  one asked for since.
- The game stopped where it is: the screen reader
  keeping a picture, written as it was taken, looked at in place of the
  window (the game going on behind it unread), read where its words are
  not those shown, its key reading it again, and once let go of, the
  window compared with what was read off it; in the app, both keys and
  the menu's buttons, the game paused only after its picture is kept,
  the one and then the other, Windows' stand-in for a window that does
  not answer taken for the game, a game that may not be paused frozen
  instead, every way of letting go (its key, another tab, another
  window, the game gone, the reader stopped), a card's picture, a game
  left paused let go of at the next start; on the page, the picture
  under the words at 100 % and 150 %, the window taking the pointer all
  over, the pill, a click off the words.
- The speaker: in the engine against the extension's own
  speaker (lib/speech.js), Google Translate's voice asked for the word
  where no cloud voice is set up, and after a cloud voice that fails,
  the panel told when it plays and when it stops; in the bar's and Sluka
  Vision's pages (where it stands, level with the word; a click and V;
  its key held in a game); in mpv (drawn with the extension's mark, lit,
  V, a word said by itself only while the video is paused).
- The panel's Translate and Look up keys: in the bar's
  and Sluka Vision's pages (their order, the translation shown, the menu
  with each site and its dictionary offline, what each asks the engine);
  in the engine against the extension's own modules (Translate asked as
  a page asks it, the sites as Settings lists them, the window asked for
  each); in mpv (the keys drawn with the extension's marks, the
  translation).  The windows, against the stand-in for Windows' web
  view: a site's from an engine of its own (its own data folder, a
  browser's web security, no way into the app, kept off the app's
  pages), the offline page's from the app's, each reused for the next
  word.  The offline dictionaries (test_dictionaries.py): each read from
  a file as its makers publish it, looked up, installed from a stand-in
  for its site (Wiktionary's file found on its language's page), a
  failed download leaving nothing; nothing downloaded offline; in tor
  mode, the download through a stand-in for Tor's proxy, which is given
  the site's name; the calls taking only a site or a page of the app's
  for a window.
- Everything the Tails version was tested with, again, unchanged.

Not run anywhere, because it needs Windows itself:

- whisper.cpp itself, the real downloads, real speech:
  nothing here can reach GitHub or Hugging Face, run a Windows program,
  or play a game's sound.  The addresses, sizes and checksums are the
  publishers' own, read off their pages, and whisper.cpp's server is
  started and asked as its own documentation says.  How well a model
  hears a given game, and how quickly on a given PC, can only be tried
  there: where a line never comes, "What Sluka says" in the tab, and
  data\logs\sluka-desktop.log, say where it stops.

- Windows' web view itself: finding it, starting it, its windows.  The
  doctor tries exactly this, step by step, and says where it stops.
- Sluka.cmd, and the app carrying on without its console (pythonw).
- The window menu's text, the icon, the dark title bar, the shortcuts made
  by install-menu.
- Real named pipes; the mpv script under LuaJIT (the stand-in runs it in
  Lua 5.3).
- Reading the fonts folder and the registry; junctions for Anki; the add-on
  inside a real Anki on Windows; the font copies inside a real mpv.
- The real LunaHost64.dll and LunaHook in a real game.
  hookd.py calls them exactly as LunaTranslator 12.1.3.12's own Python
  does (its declarations were copied, and checked against LunaHook's C
  source), but they were never run here.  If the engine does not start,
  or a game does not connect, the menu,  .\sluka hook-check  (section 7)
  and data\logs\hookd.log say where it stops.  The real clipboard and
  Windows' list of programs.
- The real readers: CVUtils.dll with ONNX Runtime and the
  PP-OCRv5 model, Windows' OCR, Google Lens; the box-dragging window;
  pictures of the real screen and of a real game's window; leaving
  Sluka's windows out of them.  ocrd.py calls the libraries as
  LunaTranslator 12.1.3.12's own Python does (its declarations, checked
  against the libraries' C++ source), but they were never run here.  If
  the screen is not read: the menu (each reader says why it cannot be
  used),  .\sluka ocr-check --read  and data\logs\ocrd.log say where it
  stops.
- Windows' hotkeys themselves (RegisterHotKey), in a real
  game.  If a key does nothing, see "When something is wrong".
- Windows' own word on the last key or mouse movement
  (GetLastInputInfo) and on game controllers (XInput), in a real game; the
  numbers on the Home page in the app's own window (the day records it
  reads them from are what was checked).  If a game's minutes do not come:
  the game has to be the window in front, and its text in the language.
- Setup's dark look itself: its black title bar (Windows
  11 colours it as asked; Windows 10 makes it dark), its buttons, tick
  boxes and round buttons drawn in Sluka's colours, the licence page and
  its link, the progress bar; and the message box that asks about Google
  Lens, and ONNX Runtime's trace events turned off in Windows' own
  onnxruntime.dll (the same C API, by the same function's place, as was
  checked on Linux's).  If Setup looks wrong, send a screenshot.
- Ace Attorney itself, and Windows' own pictures of a
  real game's window (its device context, and Windows' drawing of it):
  what was checked is how Sluka chooses between them and the screen, on
  pictures made to be like theirs.  Setup at its larger size: if anything
  in it is cut off, or too large for your screen, send a screenshot.
- A real controller, here: XInput and the kernel's
  joystick devices were stand-ins in these tests.  ✅ It was tried by
  hand with an 8BitDo Ultimate 2 in X-input mode, in mpv and over a
  Steam game, on Windows.  Not tried: Tails' joystick devices, a
  PlayStation pad.  The Guide button: Windows may keep it for its Game
  Bar (which can be told not to, in Windows' Settings → Gaming).
- Windows' own folder window, and the GTK one on Tails:
  the tests answer it themselves.  Nor Google Drive for desktop itself:
  a folder of it is an ordinary folder to the app, and was one here.
- A real AI provider (nothing went over the network
  here: the answers were the worker's as Sluka's own tests have them),
  and real dictionaries of each kind: the converter was tried on small
  ones written as their formats are documented.  A StarDict or Lingvo
  dictionary that comes out wrong: send its .ifo (or the .dsl's first
  lines) and the log's lines about "a dictionary of yours".
- A game paused for real (Windows' own pausing of a
  program, and what a game does when it goes on -- its sound, a moment
  of it may repeat; one with an anti-cheat may refuse, or notice), the
  picture laid over a real game, and Windows' stand-in for a window that
  does not answer.
- The sound itself, on Windows: it plays from the app's
  hidden page (Sluka's engine).  Google Translate's voice is an address
  Google keeps for its own site, not a service it offers: it may refuse
  for a while after many words (the toast says so, and the next voice
  answers) or go away one day, as the extension's translation box's
  would.  On Tails, it needs [network] mode = tor, and the sound plays
  through WebKit.
- The small windows themselves (in WebView2), a real
  download from each dictionary's site (their addresses as they publish
  them today), and the sizes of Wiktionary's files: some languages' run
  to hundreds of MB (Japanese's, about 370 MB; English's, gigabytes),
  which the window says before it installs one.  kaikki.org marks those
  files as to be removed one day: when they are, Wiktionary's install
  says its site has no file, and the site itself stays in the menu,
  online.  On Tails, a site opens in Tor Browser (asked first, as any
  link is), and a dictionary is downloaded only with [network] mode =
  tor in config.ini (Tails' Sluka is offline unless told otherwise):
  then through Tor.
- A game's own sound from Windows (process loopback, in
  gamesound.py), and the picture of a real game's window (gamepicture.py):
  what was checked is everything they are put to.  And the extension's
  round making the card in a real Anki through AnkiConnect, which is the
  extension's own and unchanged.  If a game's card has no sound, see "When
  something is wrong".
- Setup's window itself: its pages, buttons and tick
  boxes, its look at your screen's scale, the windows to choose a folder
  or a file in; Windows' list of apps (the registry), Setup's own
  shortcut, finding Python as Sluka.cmd does (the py launcher, then
  Windows' list of Pythons, then the PATH), starting Sluka at the end,
  and uninstalling from a copy of itself out of the folder it takes away.
  Each is Windows' own way of doing it, called as Windows documents it,
  but none of it ran here.  If Setup's window does something wrong, a
  terminal says what its work would be:
      .\Sluka-Desktop-Setup-0.23.0.exe --headless find
- Sluka Vision against Google itself (its request is the
  one LunaTranslator's NativeUtils sends, and its answer was read as
  Chromium's protos define it, but neither went over the network here),
  and its window over a real game: the see-through window shaped to the
  words, the pointer over it, kept out of pictures of the screen (Windows'
  SetWindowDisplayAffinity).  If the words do not appear, or sit beside
  their text, see "When something is wrong".
- Every online feature of Sluka: where this was built there is no network.


12. Security notes
------------------

The Tails version was built around Tails' rules. This one is not, and
these are the differences that matter:

- web_security = off. An extension may read any website; a page served
  from this computer may not. So the app's web view is started with that
  rule off (--disable-web-security). It applies to the app's own web view
  only, which shows only Sluka's pages; websites you click open in your
  own browser (the Look up key's sites: below). With "on", what Sluka
  fetches from other sites fails.
- The app's pages are served at http://127.0.0.1:47821, to this computer
  only. Requests coming from a website are refused, but any program
  running on this PC as you can reach that address -- which is how other
  programs put text into the floating subtitles.
- Sluka Vision's "Pause the game" pauses one program only -- the one
  whose window it reads -- only when its key (or the tab's button) is
  pressed, with no more of a right over it than pausing and letting go
  takes, and lets it go as said above.  Pausing puts nothing into the
  game and changes nothing in it: its threads are only held, and let go
  of.
- The Look up key's dictionary sites: in a small window of Sluka's, from
  a web view of their own, which is a browser's -- web security on,
  their cookies and the like in data\webview2-dictionaries, none of the
  app's tokens (the app refuses whatever a site asks of it, as above,
  and the window will not go to the app's pages), [network] mode as the
  app's.  An offline dictionary is downloaded only when you press
  Install, from its makers' own site (JMdict's has plain http only), and
  read as data: what you look up in it stays on this PC.
- The backup folder: the app reaches only the folder chosen in the
  folder window (data\folders.json keeps which, by a random number), and
  only the files and folders inside it; a path out of it, a link out of
  it, or another site's page is refused.  What Sluka writes there is
  what it writes in Chrome: its backup, and the books and films Settings
  → Sync & backup says may travel.
- The AI check sends the word, and its sentence where Settings → AI
  check says so, to the company that Settings names -- only when its key
  or button is pressed -- from the extension's own worker, with the key
  you gave it there; the app neither sees nor keeps the key.
- A dictionary file of yours is read on this PC as data only: names in
  an archive are not followed out of it, nothing in one is run, its
  definitions keep only what the extension's panel draws (links only to
  the web), and what is unpacked is held to 6 GB.  Nothing of it is
  sent anywhere.
- No debugging port is opened any more: the page of Sluka's worker is one
  of the app's own, out of sight, as on Tails.
- Game text: Sluka's engine puts a library into the game you choose, and
  reads the text that goes through it; that is all it does, and only to
  the game you hook (it is let go when you say so, or when the app ends).
  It is LunaHook, open source: the files of LunaTranslator 12.1.3.12 as
  their author signed them.  engine\ENGINE.txt lists them with their
  checksums, and engine\source holds their source code.  Only the app's
  own pages can tell it what to hook: neither a website nor another
  program can.
- The screen read: only the box you dragged is looked at, and only while
  the Screen tab is chosen; its pictures stay on this PC, unless you
  choose Google Lens, which sends each of them to Google.  While the
  screen is read, Sluka's own windows are left out of every picture of
  the screen -- screenshots and recordings included; while the game's own
  window is read, they are not.
- Sluka Vision: only the window you chose (or the one in front when you
  press its key) is looked at, and only while the Sluka Vision tab is
  chosen.  With Google Lens -- as it comes -- each read sends a picture of
  that whole window to Google; choose an offline reader in the tab to keep
  them on this PC.  Its own window, and Sluka's others meanwhile, are left
  out of every picture of the screen.
- Two tests in Sluka's code that ask "am I running as an extension?" by
  looking at the page's address are answered "yes" as the files are sent
  to the web view (http is accepted where chrome-extension is).
  Nothing in the extension folder is changed, and nothing about Sluka's
  licence or its free allowance is touched.


13. When something is wrong
---------------------------

    .\sluka doctor            what is there and what is missing; it also
                              tries Windows' web view with a page of its own
    .\sluka webview-check     that try, step by step
    .\sluka --foreground -v   the app in the terminal, saying what it does
    data\logs\sluka-desktop.log
    data\logs\crash.log       if the app vanished: where it happened

- "Python was not found": step 1 of Installing.
- "Windows' own web view was not found": Windows Update puts it in; its
  installer (the "Evergreen Bootstrapper") is also at
  https://developer.microsoft.com/microsoft-edge/webview2/ .  Meanwhile a
  browser can show the windows: [app] shell = browser in config.ini.
- No window: the log's last lines say why. If another program has port
  47821, the app says so; see Settings.
- mpv shows no Sluka: is the app running? Was mpv opened after it? With
  the video open, .\sluka doctor says whether the player answers the app;
  one that does not has an older script in it: close it, open the video
  again. If mpv is a portable one: .\sluka install-mpv FOLDER. Then
  script.log (section 4).
- A controller does nothing on the floating subtitles: is Sluka mode on
  (View and Menu together; the badge on the bar)?  The log says, press by
  press, where each went and why not ("controller: right -> nowhere
  (...)").
- A controller does nothing in mpv: is mpv's window the one in front
  (clicked once)?  Was the player opened after the update to 0.16.3 (an
  older script ignores the presses: open the video again)?  Is the
  controller one Windows sees as an Xbox pad (an 8BitDo in X-input mode,
  not D-input or Switch mode)?  Is Settings → Game controller's switch on?
  The log says at the start how controllers are read ("game controllers
  are read through xinput1_4"); on Tails, whether /dev/input/js0 could be
  read.  A press the layout has nothing for in mpv is said so on the
  picture.
- No Anki key in a panel: Settings → Anki's word panel button is off
  for that language (it shows only on a panel opened with a click).  A
  card that never comes: Anki and AnkiConnect have to be open, as for the
  extension's own cards.
- A game's card without its sound: Windows older than 10 version 2004
  gives no program's sound alone (the game text menu says so once); or
  the word was picked on a line that came before the game was hooked, or
  before Sluka Vision read its window.  data\logs\sluka-desktop.log says
  "the sound of process ... is being kept" while it is.
- A game that stays paused: press Sluka Vision's pause key again
  (Alt+P), or choose another tab.  Sluka gone meanwhile: start it again,
  and the game goes on; or in Resource Monitor (resmon), on the CPU tab,
  right click the game, Resume process.
- "Windows does not let Sluka pause" a game: it runs as administrator
  (run Sluka as administrator too), or an anti-cheat guards it -- use
  Freeze the picture (Alt+F) for it.
- The backup folder asks to be reconnected: the folder chosen is not
  there now -- Google Drive for desktop not running or signed out, or
  the drive under another letter.  Start Drive (or put the drive back)
  and press Reconnect; or choose the folder again.  No other device's
  words in it: Drive keeps files online until they are needed, so this
  computer has to be online to fetch them.
- No ✦ in a panel: Settings → AI check is off (it is off as it comes).
  A key or a button that answers with an error: the error is the
  extension's, as its own panel would say it (a key missing, a quota).
  F does nothing in mpv: it is the panel's only while it is open.
- Your own dictionaries not in a panel: they are the language's that
  Settings → Languages had chosen when you added them; a word none of
  them has shows Sluka's meanings.  A file that "Sluka Desktop does not
  know": see the list in section 5; a StarDict dictionary needs its
  .ifo, .idx and .dict picked together (or the archive they came in).
- No Look up key in a panel: Settings → Dictionary links has no site on
  for that language (the extension's own list, as its panel shows it).
- A dictionary that will not install: its window says why.  "Set to work
  offline": config.ini's [network] mode (section 8).  "Its site did not
  answer" or a failed download: the site is down or has moved its file;
  try again later (the site stays in the menu, online, meanwhile).
  data\logs\sluka-desktop.log names the address it tried.  A dictionary
  installed is a file in data\dictionaries; Remove, in its window, takes
  it away.
- A film's card without its sound: its sound track is one Sluka cannot
  read in a file (AC-3, DTS), or the file is not on this computer (a
  stream): the card has the frame and the sentence.
- Anki shows no Sluka: restart Anki after install-anki (and after an
  update of the app); app running? Tools > Add-ons must list "Sluka
  Desktop". With both open, .\sluka doctor says whether Anki answers the
  app. The add-on's own notes: user_files\log.txt in its folder
  (%APPDATA%\Anki2\addons21\sluka_desktop).
- A Windows user name with letters outside English: mpv is still found
  (by its pipe), but the script may be unable to write script.log.
- The floating subtitles show a black ground round the box, or nothing:
  say which, with the log's lines about "floating subtitles" and your
  Windows version.  Meanwhile: the window menu takes the clicks back, the
  button puts them away.
- The screen: each reader says in the menu why it cannot be used here, and
  so does  .\sluka doctor.  Sluka's own: "Microsoft's C++ runtime 14.40 or
  later" -- a newer Python (python.org's newest) has it; meanwhile another
  reader reads.  Windows': "no OCR for ja" -- add the language's OCR (the
  Screen part of section 7).  Nothing read: "Read now", then "What the
  screen reader says"; a box tight round the text reads best.  Send what
  .\sluka ocr-check --read  prints, with data\logs\ocrd.log.
- The screen's keys: they work while the Screen tab is the one chosen.  A
  key the menu shows in red could not be had (another program has it):
  choose another.  One that shows as held but does nothing in the game:
  say which key, which game, and whether the game runs as administrator,
  with the lines of data\logs\sluka-desktop.log that say "key:".
- Sluka Vision: no words over the game -- play it in a window or a
  borderless window (nothing can be laid over exclusive full screen), and
  see that "Sluka Vision · reading..." shows at its top right when you
  press Alt+S.  Alt+S does nothing: YomiNinja (or another program) may
  have it -- the tab shows the key in red; close it, or choose another
  key.  "Google Lens answered 429": Google asks for fewer reads; wait a
  minute, or untick "Read again by itself".  Words beside their text, or
  in another place: say which game, its window's size and your screen's
  scale (125 %, 150 %), with a screenshot, and data\logs\ocrd-vision.log.
  Sluka's words missing from your screenshots and recordings: choose "The
  game's own window" in Sluka Vision settings (and in the Screen tab's
  Reading settings, for the floating subtitles) -- the menu says when a
  game's own window cannot be read as it shows.  The same old words over
  the game however often it is read again (its title menu, long after):
  until 0.12.5, some games' own windows gave Sluka an old picture.  Where
  0.12.5 still reads one wrong, read the screen ("What Sluka Vision
  reads"), and say which game, with data\logs\ocrd-vision.log (its lines
  "window:" say how the window was taken).  The message "reading the
  screen" (once a game): Sluka had to read the screen for it, as it says;
  the tab chosen again tries the game's own window afresh.  Read back, or
  underlines in screenshots while the screen is read: your Windows is
  older than Windows 10 2004 -- choose "The game's own window" there too.
  A game that stutters, or reads worse, from its own window: read the
  screen.
- Setup: Windows will not start it ("Windows protected your PC"): "More
  info", then "Run anyway" -- it is not signed.  Windows Security takes it
  away: the zip still installs as before (section 2, without the setup).
  Setup says it stopped on an error: send what it says.  It does not find
  your Sluka Desktop: "Another folder...".  In a terminal,
      .\Sluka-Desktop-Setup-0.23.0.exe --headless find
  says which Python and which Sluka Desktops it finds.
- Reading or Listening on the Home page does not go up: an mpv opened
  before the update counts nothing (open the video again); for a film,
  data\logs\sluka-desktop.log has a line saying how many minutes counted,
  or why they did not ("mpv: ... not counted: ...") -- a film whose
  tracks are not marked with a language, whose subtitles are off or in
  another language and whose title says nothing counts nothing: turn on
  subtitles in your language.  Game text: it counts at your own pace, so a
  line skipped through counts next to nothing; nothing counts with
  Settings > Reading > "Count words read" set to Sluka's own reader and
  books.  A game's listening: the game has to be in front, its text in
  your language, and the floating subtitles on (or Sluka Vision's words
  over it).  Words are written every half minute, minutes every minute.
- Game text: the menu says what keeps the engine from starting or a game
  from being hooked (a file missing, administrator, a game that does not
  connect), and so does  .\sluka doctor.  A game that shows no thread with
  its lines: advance its text, then look under "What the engine says";
  tick "Read Windows' text functions too"; try a hook code.  Send what
  .\sluka hook-check PID  prints while you advance the game's text, with
  data\logs\hookd.log and the game's name.

If a part fails, the lines to send back are the output of .\sluka doctor,
the end of data\logs\sluka-desktop.log, data\logs\crash.log if it has
more than its first line (and script.log for mpv, hookd.log or ocrd.log for
game text).


14. Removing
------------

Settings > Apps > Installed apps > Sluka Desktop > Uninstall -- or "Sluka
Desktop Setup" in the Start menu, "Uninstall Sluka Desktop".  It asks
whether to keep your words, books and settings (the data folder and
config.ini stay in the app's folder), then takes away
the app's folder, its shortcuts, its add-on in Anki, its script for mpv
and the font copies beside it, %LOCALAPPDATA%\sluka-desktop, and its line
in Windows' list of apps.  What another copy of the app put there is left
to that copy.

By hand, or for a copy the setup never saw: in a terminal in its folder,

    .\sluka remove-from-pc

then delete the folder (Sluka's engine, in its engine folder, goes with
it), and %LOCALAPPDATA%\sluka-desktop.  remove-from-pc takes away what the
uninstall does outside the folder: the shortcuts, the add-on in Anki
(%APPDATA%\Anki2\addons21\sluka_desktop, and wherever install-anki put
it), sluka.lua in the scripts folders of section 4 and the Sluka-*.ttf
files in the fonts folders beside them.


15. Licences and the law
------------------------

Sluka Desktop is part of Sluka, and is used under Sluka's terms
(https://sluka.app/terms), as the extension is: LICENSE.txt, in the app's
folder, is its licence agreement -- the one Setup shows first.  In short:

- Parts of it are free software, under the GNU General Public License:
  app\sluka_desktop\hookd.py and ocrd.py (version 3, as LunaTranslator,
  whose code they use, is), mpv\sluka.lua and the Anki add-on (version 3
  or later).  Each says so at its top; LICENSES\GPL-3.0.txt is the
  licence.  They are programs and scripts of their own: Sluka's own
  program runs them and speaks with them in lines of JSON, and never
  loads them, nor LunaTranslator's libraries, into itself.
- The engine folder is LunaTranslator 12.1.3.12's, unchanged, under the
  GNU GPL version 3, with its complete source code in engine\source and
  at https://github.com/HIllya51/LunaTranslator/tree/v12.1.3.12 .
- NOTICES.txt, beside it, has the rest, which the agreement points to:
  what Sluka Desktop does and sends; its free parts; Microsoft's terms
  for its C++ runtime files in the engine folders (3: part of the
  agreement); and file by file whose software is in it, under which
  licence, and where its source code is.  The licences are in LICENSES
  and engine\LICENSES.  Nothing in Sluka's terms limits what those
  licences let you do with those parts.
- The law: Swedish, as for the extension (Sluka is made in Gothenburg,
  Sweden).  A consumer keeps the protection of the mandatory rules of the
  country where they live, and may take a dispute to Allmänna
  reklamationsnämnden (ARN), Sweden's National Board for Consumer
  Disputes.
- What leaves your PC: nothing by Sluka Desktop itself.  Google Lens
  sends Google each picture it reads, once you have said yes to it;
  Sluka's own OCR has ONNX Runtime's trace events for Microsoft turned
  off; the extension's online features are the extension's.
- Game text puts a hook into a game: some games forbid that in their own
  terms (online games, anti-cheat software above all).  Use it only with
  games that allow it.
- Left out, for the law's sake: the Snipping Tool's OCR (Microsoft's, in
  its Snipping Tool app); changed copies of fonts whose licence forbids
  them (section 4).

"Licences and notices", in each window's menu (the icon at the top left,
or Alt+Space), opens LICENSE.txt; About says what the app is used under,
and whether Google Lens has had its yes (and can have the question put
again).  Setup in a terminal shows its agreement, and the notices after
it, with

    .\Sluka-Desktop-Setup-0.23.0.exe --headless license

and installs or updates only when told it was accepted:

    .\Sluka-Desktop-Setup-0.23.0.exe --headless install --accept-license
