# How the parts of Dark Seed II fit together

A plain-language map of what the game's program does and how its parts talk to each other.
It grows as we recover more of the original. It is written for people, not for the debugger:
no addresses and no jargon. The exact details live in `STRUCTS.md` and `contracts/`.

**How much do we trust each part?**
- ✅ Read in the program, checked against the real game files
- 🟡 Read in the program, but something named in the heading is not checked yet
- ❓ Seen from the outside only (the strings and the Windows calls it uses), not read yet

**Rule:** a function can only be marked done when its contract is complete and this file explains it.
`tools/mark.py` refuses otherwise, and `CHECKLIST.md` only ticks documented functions.

Last updated: 15 December 2026. Counts: see the table at the top of `CHECKLIST.md`.

## The game in one paragraph

Dark Seed II is a Windows 3.1 program, 184 KB, plus a large pile of data files. The program is small:
it knows how to open the data files, draw pictures on a Windows window, play sound and video by
asking Windows to do it, and run the game's own text scripts. Almost everything about the story, the
rooms and the conversations lives in the data files as plain text. That is why reimplementing the game
is mostly about reading the data correctly and running its scripts faithfully.

## The big picture

```mermaid
flowchart TD
    Start["Start-up ❓<br/>checks the CD, reads settings,<br/>makes the window"] --> Index["Resource index 🟡<br/>GFILE.HDR: where is every file?"]
    Index --> Glue["Glue files ✅<br/>108 big packages of game data"]
    Glue --> Scripts["Scripts and rooms ❓<br/>text files that say what happens"]
    Glue --> Pics["Pictures, palettes, sprites 🟡"]
    Glue --> Speech["Speech and sound ❓"]
    Scripts --> Game["Game loop ❓<br/>click, walk, talk, use things"]
    Pics --> Screen["Drawing and compositor 🟡<br/>WinG draws into a memory bitmap,<br/>then copies it to the window"]
    Speech --> Audio["Audio ❓<br/>WaveMix for speech and effects,<br/>MIDI for music"]
    Game --> Video["Cut-scenes ❓<br/>Windows plays the AVI files"]
    Game --> Saves["Save and load ❓"]
```

## Where the ScummVM engine stands (living table, updated 15 December 2026)

The engine is DrMcCoy's 2011 engine on current ScummVM (branch `darkseed2-work`, Windows PC only). This table compares
each part with what the original program does. Details per function: `ENGINE_MAP.md`; open work: `PORT_WORKLIST.md` (rows `P###`).
Engine markers: 🟢 same as the original (how it was checked is in the worklist), 🟠 differs or missing (a worklist row says how),
⚪ not compared line by line yet, ➖ done by a ScummVM service on purpose.

| Part | Engine | What is known | Rows |
|---|---|---|---|
| Resource index and glue files | 🟢 | Index, name lookup and unsqueezing match; the engine's unsqueezing code was run against the original routine on all 85 squeezed files and agrees on every byte inside the resources. Loading differs only in timing and in what happens when a resource is missing (the original shows a box and carries on; the engine carries on without a missing sound, with a warning, and ends the game for anything else). | P001-P005 |
| Pictures and palettes | 🟠 | Picture and palette formats match. The two placement numbers of every sprite are read differently (the engine treats them as the feet position, the original as an offset to the top-left). | P015, P027 |
| Palette effects (fade, pause dim, colour cycling) | 🟠 | Colour cycling, the three fades and the pause dimming are in. The fade speed is not measured, and the fades and dimming have not been seen on screen. | P023, P024 |
| Mirror (Mike's reflection) | ✅ | Drawn since 18 Dec; the picture in room 601 is the same as the original's. The other five rooms with a mirror are not compared. | P026 |
| Scene drawing and order | 🟠 | The engine draws with its own dirty-rectangle compositor (on purpose). Sprites are ordered by the feet height in both, and the original's second list, which is always drawn on top (75 sprites use it, for example the chair in room 101), is now done in the engine too (checked on screen in room 101 against the original). Equal heights are ordered as the original orders them (🟡 by reading). Since 22 Dec the engine also redraws as the original does, one changed sprite at a time, so that some props further away than the thing that moved are left out of that repaint (checked on screen in rooms 601, 603 and 309). Objects that use the same pictures are now placed independently (checked on screen in room 307). | P018, P046 |
| Scaling | ✅ | Run against the original: the new size is source times scale over 128 (never below 5 by 5), and each new column and row takes a source column or row by the source-size to new-size ratio (rows with their own error rule, from the bottom up). The engine does the same since 18 Dec: equal to the original in all 405 plain test cases (before: 7), the scaled placement offsets are the same in 480 cases (19 Dec, P017), and Mike is identical on screen in eight rooms and sessions. Open: the original's mirrored rightmost column in some cases. The player's constants are 134 and 10 to 180 (P016). Room objects change size only when their status line asks for it (16), by the same rule with 128 or by a size listed for the frame; the engine does the same since 22 Dec (🟡 by reading; P086). | P016, P017, P042 |
| Walking and the path finder | 🟡 | The path search is the original's (checked against the original on 10 walks); the walkable threshold variable, step length and facing still differ. | P020-P022 |
| Game variables and conditions | 🟠 | Confirmed by running the original's own routines (351 cases, `emu_variables.py`): the engine's guessed numbers for `*`, `+`, `@` are wrong, plain names are tested differently, three prefixes are missing, values are 8-bit instead of signed 16-bit, and the ten-term and empty-list rules are absent. The original's rules are now known exactly and are written in the contract model. | P006-P009 |
| Script and room files | 🟠 | Unknown keys make the engine fail instead of being ignored; one workaround hides the player where the original does not; the default animation frame numbering is off by one. | P010-P014 |
| Entering rooms and videos | 🟠 | Placement and colours agree since 22 Dec. The two mirror videos of room 315 no longer crash (22 Dec; checked in the engine, the cut checked in Windows' own player). The skip and centered-video options are ScummVM game options since 23 Dec (🟡 run in the test harness, not compared on screen); the missing-video case is not compared. | P033, P101 |
| Clicks and verbs | 🟡 | The click rules agree since 22 Dec: the first true block, the next object when none is, the two rooms that use the use list, walking to the spot first and the cursor a block hands over. Partly checked against the original. The hover cursor and the cursors over the inventory bar agree too. | |
| Conversations | 🟠 | Checked against all 51 conversation files: the engine's simple conditions are enough (all are one variable name, no arithmetic). Differences: one reply in CONV0032 (the weapons maker on the missing Sword) is switched off in the original and spoken by the engine, by choice. | P028-P030, P058 |
| Speech, effects and music | 🟠 | Music agrees. The speech queue, its variable (1, 2, 0) and the subtitle hold agree since 22 Dec (line timing 🟡: checked on the opening talk). Subtitles show when speech is muted (22 Dec). The random ambient effects in the later rooms and the three-at-a-time limit on effects agree too (22 Dec); subtitles have the one-pixel black shadow and use the Windows System font when the player supplies it (22 Dec), ScummVM's font otherwise. | P031, P032, P048, P087 |
| Footsteps | 🟡 | In a dozen or so places, and the whole last two chapters, Mike's steps make a sound as he walks. The engine does the same since 23 Dec: the same sequence as the original on walks in four rooms, and silence in one that has none. The sounds are very quiet and have not been listened to in play. | P109 |
| Inventory bar | 🟡 | Ten items, the same order and starting point as the original since 22 Dec; putting an item away agrees too (checked in the engine only). The arrow's pressed picture is not shown. | P037, P099 |
| Cursors | 🟠 | `Cursor=` from scripts is not implemented. | P034 |
| Credits (room 999) | 🟡 | The picture scrolls up and the game quits when it has gone by, since 22 Dec. Checked against the picture file and the original's step count; not seen on real Windows, where it is unknown whether the Spanish picture appears at all. | P035 |
| Saves, options, dialogs, keys | ➖ | ScummVM's own saves, options and menus by design; all original keys except F1 are to be added (decided 15 Dec); original saves are not imported (decided 22 Dec). | P039-P041 |
| Game timing | 🟠 | Decided 15 Dec 2026: 12 game steps per second, the original's default setting (the engine now steps every 100 ms). The original's timer only caps the rate, so on Windows 95 it may have run nearer 9 per second (not measured). F11 in the original cycles 5, 24 and 15 per second. | D-TIMING, P022 |

## Resources: the index and the glue files 🟡

**What it does.** The game's data is stored in 108 large "glue" files (`gl00_*.000`), a bit like zip
files without the zip. A small separate file, `GFILE.HDR`, is the phone book: for each of the 9291
resources (pictures, scripts, speech clips, text) it says which glue file holds it, how big it is
and where it starts.

**How it works.**
1. At start-up the game reads `GFILE.HDR` once. It keeps the list of glue file names and the full
   list of 9291 entries in memory. The list is sorted by name, so finding a resource is a quick search.
2. Each glue file starts with its own small table of contents (a copy of the phone-book lines for its
   files) followed by the data.
3. Most glue files (85 of 108) are **squeezed**. Squeezed files are split into 2 KB blocks. Each block
   is a series of short packets: either "copy these two bytes" or "repeat something that appeared a
   little earlier". The game unsqueezes a whole glue file into memory when a room needs it.
   The remaining 23 files (the always-needed ones and the big speech files) are stored plainly and
   read straight from disk when needed.
4. A request for a resource looks it up in the phone book, then either copies it out of the unsqueezed
   memory copy or reads it from the file.

**Asking for a resource by name.**
1. The name is copied, turned into capitals and padded with zeros to 12 characters, so `room0001.dat`
   and `ROOM0001.DAT` are the same request.
2. The phone book is searched like a dictionary: look at the middle line, go up or down, repeat. If
   the name is not there the game normally shows an error box (a few names are allowed to be missing
   quietly) and gives back nothing.
3. The phone-book line also says which glue file to use. Each glue file has a "where does it live" marker,
   set when the index is loaded: if the file can be found in the folder the game was started from it
   is used from there, otherwise from the folder named in the game's own settings file
   (`DARKSEED.INI`, section `DIRECTORY`, entry `CD`, normally the CD drive).
4. If that glue file is already unsqueezed in memory, the game does not copy anything. It creates a
   new "window" onto the right spot inside the memory copy and hands that out. Handing it back
   later removes only the window.
5. If it is not in memory, the game opens the plain glue file, jumps to the right spot, reserves memory and
   reads the bytes. Big reads happen in slices of about 64 KB, and between slices the game gives the
   sound mixer a nudge so speech does not stutter during a long read.
6. A squeezed file can only be used through its memory copy. The game loads and unsqueezes a whole
   squeezed glue file in one go, block by block. The size of the memory copy is stored in the file's first
   block, plus a little spare room. If the glue file is missing, the game writes a debug note and quits.

**What is loaded when.**
- At start-up, after the index: the walk-map package (`GL00_WLK`) and the text package (`GL00_TXT`,
  all conversations) are unsqueezed whole, then the variable list (`GameVar.IDX`), the object file
  `OBJ_9999.dat` and the fixed palette `fix.pal`.
- Whenever a room is entered: the room number is split into hundreds and the rest, so room 101 uses
  the package `GL00_101` and room 592 uses `GL00_592`; that package is unsqueezed whole (the previous
  room's memory is released first), then the room's object file is loaded and read.

**Errors.** Problems are shown in a Windows message box titled "Dark Seed II", in the form
"where: what" (for example the name of the routine and "Unable to find file").

**Checked against the real files.** The phone book, the table of contents inside each glue file and
the unsqueezing were checked against all 108 files: every resource lands on valid data (for example,
every picture starts with the picture marker). ✅ for the layout, the lookup rules, the unsqueezing and
the loading steps above (all read instruction by instruction).
🟡 because the start-up and room-entry routines that call these loaders are only partly read (what they
do besides loading), the parser of the object files is not read, and the two multiply/divide helpers of the
C library used for the block sizes (`10d0:055c`, `10d0:052a`) are not read.

**Our copy is Spanish.** The text and speech in these files are Spanish.

**For the ScummVM engine.** The 2011 engine unsqueezes the same way, which matches. It builds its
own index from the glue tables instead of reading `GFILE.HDR`; the result is the same, but the original
way is faster to start. The windows-onto-memory trick is not needed: ScummVM can hand out a slice of the
memory copy instead.

**When something is missing.** By Gabriel's choice the engine only forgives sounds: a missing speech
clip or effect puts a warning in the log and the game goes on, with the text still shown. Any other
missing resource that is actually asked for ends the game with an error naming it. ✅ for the sounds
(run with every sound taken out of a copy of the index).

## Memory 🟡

**What it does.** The game asks Windows for blocks of memory through two tiny helpers: one to get a
block of a given size, one to give it back (the same helper also removes a "window" made by the
resource loader). It keeps count of how many blocks it has taken and given
back. If Windows cannot give memory, the game shows an error and stops.

**For ScummVM.** This becomes ordinary allocation; no behaviour to copy except the error on failure.
Marked 🟡 only because the exact error and exit path has not been read.

## Pictures and palettes 🟡

**What it does.** Everything you see is drawn from small pictures (`.BMP`) kept in the glue files. They are
ordinary Windows picture files with 256 colours. The game shares one set of 256 colours at a time (the
"palette"), taken from a `.pal` file (for example `fix.pal` at start-up) or from the colour table inside a
full-screen picture.

**How it works.**
1. A picture is looked up by name like any other resource and kept in memory exactly as stored. A small
   record keeps track of it: the Windows bitmap made from it (if any), where its file data is, its width
   and height, and four extra numbers.
2. **The four extra numbers are a trick.** Each sprite picture hides four small numbers (they can be
   negative) in header fields that Windows normally uses for printing size. The game copies them into the
   record and wipes them from the picture, so Windows never sees them. The first two say where the
   sprite's top-left corner is **relative to the point the character or object stands on** (so a sprite
   is drawn with its feet point at the object's position, even when that point lies outside the picture).
   The last two are not used by any code read so far.
3. **Two kinds of picture.** Full pictures (backgrounds) are stored as normal rows of pixels. Characters and
   objects are stored in the game's own compact form: for each row, "how many empty pixels, how many
   drawn pixels, then those pixels". Empty space is not stored. Windows cannot draw that form, so the game
   draws it with its own routine.
4. **Drawing.** Pictures are shared: asking for a name again returns the same loaded picture and counts one more
   user; it is freed when the last user lets go. To draw, the game cuts the wanted rectangle down to the
   off-screen picture it is painting (anything outside is dropped), works out where in the picture's rows
   to start (pictures are stored bottom row first), and then uses one of three small drawing routines.
   The colour with number 0 is see-through. The game repaints only the rectangles that changed: it draws
   the background part, then the objects over it, then copies that rectangle to the window.
   There are three small drawing routines: copy a block of pixels, copy a block while skipping one
   "see-through" colour, and draw the compact row form (also skipping the see-through colour). They work on
   the game's off-screen picture in memory, which is later shown on the window. They live in a part of the
   program that switches itself into 32-bit mode the first time it runs.
5. **Colours.** Setting a palette means building a Windows palette, making it current and telling Windows to
   use it. For the start-up picture the first and last colours are fixed to black and white (like Windows
   itself does) and the rest can be animated; an option can brighten all colours a little.

**Checked against the real files.** The picture header layout, the compact row form and the palette entry
order were checked on real files (✅ for those formats). The clipping and the choice between the three
drawing routines are read in full. 🟡 because the code that decides *which* objects are drawn in which order
and moves them (the rest of segment `1078`) is only partly read, the last two placement numbers have no known
use, and the picture from `DS2RUN.HDR` and the `.BMM` files are not understood.

**In the engine (16 Dec).** The engine now works the same way: a 256-colour screen, each picture copied as colour numbers, the shared colours laid over each room picture's own, and a small table that says which colour is the darker version of each colour, used behind the conversation and inventory boxes. In three test sessions the room backgrounds came out identical to the original's, pixel for pixel. Fades, pause dimming and colour cycling are there too.

**For the ScummVM engine.** ScummVM draws straight into an 8-bit or true-colour surface, so none of the Windows
palette or bitmap handling is needed. What must be reproduced is how the four numbers place a sprite, the
see-through colour, and the exact brightening rule.

## The scene compositor 🟡

**What it does.** It keeps the picture you see up to date. The room is a backdrop picture with sprites (the
characters and things you can see) drawn on top. The game does not redraw the whole window each frame. It
repaints only the rectangles that changed.

**How it works.**
1. **Sprites.** Each sprite has a picture to show now, the picture it showed last time, and an "anchor" point
   (where the thing stands). The sprite's top-left corner is the anchor plus the two offsets hidden in its
   picture. A sprite with no picture is invisible.
2. **Two lists.** The scene keeps two lists of sprites. Before drawing, each list is tidied (empty slots
   dropped) and sorted by the anchor's vertical position, smallest first, so things further up the screen
   (further away) are drawn first and nearer things cover them. The second list is drawn after the first, so it
   always ends up on top. When two sprites have the same height their order is not guaranteed: the sort swaps the
   first smallest sprite to the front, so equal ones can change places. The engine does the same (🟡 by reading only);
   a sprite that changes picture keeps its place in the list.
3. **Changes.** When a sprite appears, disappears or moves, the game adds its old and new rectangles to one "dirty"
   rectangle for the scene (the union of everything that changed).
4. **Repainting.** For the dirty rectangle the game makes a small temporary picture of exactly that size, paints
   the backdrop part (or black if there is no backdrop), draws every sprite that touches it (cut to the play-area
   rectangle), and copies the result to the window in one step. Then it throws the temporary picture away.
5. **Window repaints.** When Windows asks the game to repaint a rectangle, the parts outside the play area show only
   the backdrop; the part inside gets the full composition.
6. **Single-sprite shortcuts.** There are also versions that update one sprite at once (erase, first draw, or move),
   repainting just the area it covered. The game step uses these.
7. **Props left out.** Some room objects (mostly the foreground masks that hide Mike behind things) carry a flag. In a
   single-sprite repaint such an object is drawn only if it stands at least as near as the sprite that changed; when a
   sprite is erased none of them are. Where its picture differs from the backdrop, the backdrop shows there until
   something else repaints the spot. In the bedroom with the alien bed, walking past the bed leaves part of it missing
   around Mike (✅ seen in the original's code running headless; the engine shows the same).
8. A developer flag can draw a small text in each repainted rectangle. Normal play does not use it.

**Checked.** The drawing order rule, the lists, the dirty rectangle and the repaint steps were read instruction by
instruction (🟡; the depth rule and the second list are also compared on screen in a few rooms). The flag and the second list
are both set by numbers on the object's status line in the room file.

**For ScummVM.** ScummVM can draw into one surface and use dirty rectangles, or just redraw each frame. What
must match is the draw order (sort by anchor y, list 2 on top), the depth rule above, the top-left = anchor + offsets rule, the
transparent colour 0, and the play-area clipping.

## Room loading and local variables 🟡

**What it does.** Entering a room builds everything for it from its text file, and leaving a room throws it away again.

**How it works.**
1. The game loads the room's text file and creates one big "room record". It then reads the file line by line. Header lines fill the
   record: the backdrop picture name, the walkable map name (and two optional numbers), how big characters should look at the far and near
   ends (two numbers; a third is ignored), and the room's clip rectangle.
2. Each section start hands the following lines to a section reader: entry, music, sprites, mirrors, palette.
3. The sprite section creates one record per animated thing: its picture name, a few numbers (flags, which of the two draw lists it goes
   to, how many frames), the frame order (frames 1 to N unless the file lists them), effects and speech to play, and the conditions that switch it on.
4. **Room-local variables.** The game variable list reserves 20 spare slots. A room's own variables (named with the room number in front, such as
   `101OpenDoor`) are written into those slots in alphabetical order with value 0 when the room is loaded, and the slots are reset when the room is
   left. The room files must list their names in alphabetical order, with at most 20, or the name lookup would break (all shipped rooms comply).
5. When the player leaves, the game frees the entry list, every sprite and its pictures, the room record and the room's whole package of data.

**Entry section.** When the room is entered, the game reads a list of entry records. Each says under which condition it applies, where the player appears (`From=` and `XYRoom=`), what to show or play, and which variables to change. A `WaitUntil=` starts a new record. A script can also set `LastAction`: when the player is free the game takes it as the new cursor mode and clicks again by itself: in the top left corner after entering a room, which is how rooms start their automatic scripts, and otherwise where the last object was clicked. The click is tried again and again until a block's conditions
hold, so a script can ask for it while a line is still being spoken and it happens when the line is over. Our engine now does the same ✅ (opening talk and the talk with Mike's mother; the wheel of fortune, one turn against the original). In an entry record the player normally walks to the given spot; an extra last number puts them there at once. A video line (`Anim=` with a window rectangle and a file name) starts a video.

**Checked.** The header keys, the section dispatch, the local-variable slots and the room limits were read in the code and checked against all 83
room files. 🟡 because the section readers for entry, music, mirrors and palette are only partly read and the sprite section's last fields are open.

**For ScummVM.** Keep room-local variables separate from the global list (or reproduce the 20-slot scheme); reset them to 0 on room load; draw
list is chosen by the fourth `Status=` number; default frame sequence is 1..N.

## Room and object text files 🟡

**What it does.** Everything that happens in a room is written in plain text files that the game reads when you enter: one file per
room (`ROOMnnnn.DAT`: the backdrop, the walkable map, how big characters are, what plays when you enter, music, animated things, mirrors)
and one file per room's objects (`OBJ_nnnn.DAT`: for each thing you can click, what happens when you walk to, look at, or use it). A
separate file (`OBJ_9999.DAT`) describes the inventory items. There are 167 such files (84 object files, 83 room files).

**How it works.**
1. Each line is `Key=value` and a `;` starts a comment. The game reads a line, cuts the comment, finds the key in a fixed list of
   keywords (not case sensitive) and hands the value to the part that knows what to do. A line with an unknown key, or no `=`, is
   ignored without any message.
2. Blocks start with a condition (`Cond=`, optionally more than one list; either list may be true). The lines that follow are the actions: move to
   a place, show a text, play an effect, run a conversation, play music, start an animation, change variables, wait until something is true.
3. A condition that has no action after it is reported ("No Info for this Condition!") when reading object files.
4. The full list of keys, with how often the real files use them, is in `SCRIPT_LANGUAGE.md`.

**Checked.** The line rules and both keyword tables were read in the code, and every key used in the 167 files was found in the tables
(except one misspelling, `Chnage=`, which the game ignores). 🟡 because the code that gives each key its effect (the section readers and the
script runner) is only partly read.

**For ScummVM.** Treat an unknown key as "ignore the line" (do not abort), and do not accept misspelled keys in general; the one exception, chosen by Gabriel, is the `Chnage=` in `OBJ_0307.DAT`, which the engine reads as `Change=`
without effect to match the original.

## Game variables and conditions 🟡

**What it does.** The whole game state lives in about 330 named variables (little numbers, mostly 0, 1 or 2). They record
whether you talked to someone, hold a door open or closed, say whether the player's character is shown, and so on. Scripts
decide what to run by testing variables, and change them as they play.

**How it works.**
1. At start-up the game reads the list of names and starting values from a text file, `GameVar.IDX`. The names are kept in
   alphabetical order (ignoring capitals) so a name can be found quickly by halving the list. The game checks the order and
   reports an error if the file is not sorted. The first entry is a "dummy": any name the game cannot find ends up there.
2. A condition in a script is a short list of tests, such as "this variable is 1" or "that variable is 0". It is turned
   into compact numbers once, when the script is read. A prefix character on a name chooses the test: nothing means "is 1",
   `!` "is 0", `*` "is 2", `+` "is 1 or more", `-` "is 1 or less", `^` "is 2 or more", `@` "is 2 or less", and `=NAME,n` "is n".
3. A list of tests is true when every test is true. A script block can have several such lists and runs when any one of
   them is true.
4. A change in a script uses the same notation: nothing sets the variable to 1, `!` to 0, `*` to 2, `+` adds 1, `-` takes 1 away,
   `^` adds 2, `@` takes 2 away, `/` flips between 0 and 1, and `=NAME,n` sets it to n (0 to 31).
5. Tests are written apart with spaces or commas, any number of them. A tab is different: the original stops reading
   the line there. The ScummVM engine reads past it, on purpose; no test line in the game data has one. ✅ (run on the
   original, and the data searched)

**Checked.** The file format, the name search, the test and change rules and the prefix characters were read in the code and
checked against the real `GameVar.IDX`. 🟡 because the code that uses these tests in the script blocks (the game tick) is not
read yet, and the per-room local variables are not known.

**For ScummVM.** Variables are signed 16-bit values; do not clamp them to 0..2. The prefix rules above replace the guesses
made in the 2011 engine.

## Sprite scaling and the player's sprites 🟡

**What it does.** Characters and objects get smaller the further up the screen they stand, so the room looks deep. The
game does this by making a scaled copy of the picture each time it changes.

**How it works.**
1. Every room has two numbers: where the "far" line is (a screen height) and how many pixels deep the scaling range is.
2. A thing standing at height `y` gets the scale `(y - far line) * 128 / depth`, as a number where 128 means normal size.
   The player's character uses 134 instead of 128 (about 5% bigger at the front). The result is kept between 10 and 180
   (about 8% to 140%).
3. The scaled picture is a new copy: its width and height are the original's times the scale (never below 5 pixels), the
   small placement offsets in the picture header are scaled the same way, and the pixels are resampled by a general
   picture-stretching routine that the game includes (the WinG sample code).
4. The scaled copy replaces the thing's picture. If its size or anchor changed, the compositor repaints the changed rectangle.
5. Each tick, the game goes through every object in the room, picks its current animation frame, scales it if needed and hands
   it to the compositor. Then the player's character. A variable says whether the player is shown or hidden.

**Checked.** The scale rule and the size and offset rules were read from the code (the player's second sprite is only partly
read). 🟡 because the stretch routine that does the actual pixel resampling and mirroring is unread, so the exact pixels of a scaled
sprite are not known yet.

**For ScummVM.** Use the same formula, clamp and 5-pixel minimum; scale the placement offsets too. Which source pixel each new pixel takes
is still to be recovered.

## Changing room 🟡

**What it does.** Going through a door runs one fixed sequence.

**When it happens.** Not at once: Mike finishes walking, no video plays, no cut scene is on, a click the game owes itself has been made, and a script
block that is ready to run has run (one still waiting for something is dropped with the room) 🟡. The flag that says a script has Mike busy
(`SysCall`) does **not** hold the change: several doors set it as they are used, so that the next room can tell how it was entered (the Hall of
Mirrors, the grid rooms) ✅ (compared). The engine does the same since 22 Dec.

1. The game remembers where you came from (the variable `FromRoom`) and the room number to go to. Before leaving, the item held in the cursor is put back, and the sound effects are stopped;
   a spoken line carries on into the next room. (The engine does the same since 22 Dec.)
2. It frees the old room, loads the new room's data package and the room and object text files, builds the sprite records and the walk grid.
   **The walk map** is a tiny 64 by 48 picture named in the room file; each pixel is one cell of the grid the character walks on (cells 10 pixels
   wide). The game copies it into a grid with 8 extra columns on each side so a path search can never run off the edge.
3. It sets `SysMapBlock` to 0, applies the entry record that matches where you came from (palette and, if the entry names a video, starts it;
   a video given as half size at the top left fills the screen, any other stays at its place), and raises the "room changed" flag.
   A video is as large as the header of its file says. The two mirror videos of room 315 hold taller pictures than that,
   and Windows leaves the bottom rows out ✅ (seen in its Media Player, not in the game itself).
4. On the next tick the game runs the entry list: the first record whose `From=` room matches (or is 0) and whose condition is true plays its
   sound, shows the subtitle text, and changes variables. Then the mouse hover state is refreshed.

**Checked.** The sequence and the walk-map format were read in the code and the map checked on two real files. 🟡 because the room loader
`1048:2b8e` is only partly read (the sprite-image loading helpers) and the walk-map values 0 and 1 are not decoded.

**For ScummVM.** Do the entry list after the room is built and in the same order; use `FromRoom` to pick the entry; keep the 8-cell border.

## Conversations 🟡

**What it does.** Talking to someone is a small menu game driven by a text script, one file per person or situation (51 files).

**How it works (from the script files and the line reader; the part that runs it is not read yet).**
1. A script lists the speakers (0 is Mike) and then *nodes*. A node is a state of the conversation, for example "questions" or "greeting".
2. A node holds *entries*. Each entry is one thing Mike can say: the name of his line and the name of the reply, a few lists of other entries to show or hide,
   and the node to go to next. Entries marked `initial` are visible at the start; the others appear when an earlier entry shows them.
3. The first node of a file often only decides where to start, by testing game variables (`goto = (Var) Node`).
4. When no choice is left, the node's `fallthrough` says where to go. `goto = exit, Greeting` just leaves the conversation: the whole text is read as one node name, which no node has, and the next talk starts from the first node as usual.
   `destroy` removes an entry for good when a variable condition holds. `assign` changes game variables.
5. The words are not in the script: each line is a named text resource (and a named speech clip), looked up like any other resource.

**The list of choices (✅ read in the original's window code, 17 Dec; engine done, only checked in the test harness).** The list is a 480 by 50 pixel area in the 70-pixel strip at the bottom of the screen. It is made of *choices*, not text lines: a long choice is word-wrapped to 464 pixels and takes as many lines as it needs. One choice is always selected (the first at the start; after a reply the same position). The mouse selects the choice under it; the arrows move the selection up or down by one choice; a click in the list says that choice. Selecting a choice scrolls the list just enough to show all of it (🟡 assumed from how Windows lists work). A choice is drawn only if at least 8 pixels of it fit above the bottom, so a long last choice shows its first line and a sliver of the next until it is selected. The arrows show when there are more choices above or below. While a choice is spoken the list is empty (the arrows stay as they were) and the next choices appear when the replies are done. Not done yet: the up and down keys.

**The letters (22 Dec, 🟡).** The original draws subtitles and choices with the Windows System font. The engine does the same when the player copies that font file (`VGASYS.FON`) into the game folder, and uses ScummVM's own font when it is missing. The selected choice has a dash in front of it and the others a dot. With the System font every speech text in the Spanish game wraps the way Windows would wrap it (checked against a model of the Windows rule, not against a picture of the original).

**How it runs.** The conversation opens as a modal window with a list of choices. The first node picks its start by testing the `goto` conditions in order; conditions are small
formulas (variables, numbers, `+ - * / & | ^ < = >`) turned into a stack form once and evaluated when needed. The choices shown are the entries that are visible and not hidden.
If at most `n` choices are left, `fallthrough = n, Node` moves on to another node.

**Choosing.** When you pick a choice: it disappears (unless marked `persist`), variables are assigned, other choices are hidden, shown or removed for good (`destroy`),
your line and then the replies are spoken with subtitles, and the first `goto` whose condition holds gives the next node. A `goto` to a name that is not a node ends
the conversation (that is what `goto = exit, ...` does). ✅ The engine does the same: checked with Goth in room 706, whose conversation it used to reject whole.

**Saved state.** When a conversation ends, the visible/hidden state of all its entries is saved in a small block kept for that conversation number, and put back when it is opened again.
These blocks are exactly the 50 "per-room blocks" of a save file.

**The window.** The conversation window is a strip at the bottom of the screen, like the inventory bar: a dimmed copy of the room behind a list of choices (480 by 50 pixels), with arrows to scroll when there are more.
The list is an ordinary owner-drawn Windows list box. Pointing at a choice highlights it, a click or Enter chooses it, the up and down keys and the number pad move the highlight, and while a line is spoken a right click on the window, or a left click on it outside the list, ends that line. When a reply has finished the list is refilled for the next node; with no node left the window closes.

**Checked.** The line reader, the loading passes, the condition compiler and evaluator, the list building, the window messages and the whole choice sequence were read in the code. 🟡 only for the exact pixel layout of the arrows and the marker.

**For ScummVM.** Parse the file with the same cleaning (spaces removed from values), skip unknown keys, and resolve `text` and `message` as resource names.
One exception, chosen on purpose: a reply line that starts with a stray full stop is skipped by the original, so the weapons maker does not answer the question about the missing Sword. The engine speaks that reply.

## Clicking things 🟡

**What it does.** A click on the room is turned into one of three verbs: go (0), use (1) or look (2). The game finds the object under the pointer
and runs what the object's file says for that verb.

**How it works.**
1. The game goes through the room's objects, the last one in the file first, so a small thing listed after a big one lies on top of it (the magnet on the kitchen fridge) ✅ (rooms 101, 102, 402 and 506 compared). An object counts when the pointer is inside its hot-spot rectangle, edges included ✅ (rooms 102 and 314 compared), and it is not switched off. Each
   object has three lists of action blocks (go, use, look); the verb chooses the list. In the first block whose condition is true the action starts. If no
   block is true, the next object under the pointer gets the click. In two rooms (314 and 811) a go click on an object without a go list uses its use list.
2. **Walk to the spot first.** A block names a place and a facing (`XYRoom=`). If the player is not within 10 pixels of that place and facing that way, the
   game starts the walk and remembers the block. When the player arrives, the window procedure runs the block again and it now goes ahead. Until the block is through,
   and until the room has changed when it leads elsewhere, the player's clicks in the room do nothing ✅ (compared in room 101); only the game's own
   repeated click can replace the remembered block. Clicks on the room also do nothing while a script holds the second lock (`SysCall2`, used by a few scenes) ✅ (compared in
   room 101). If the player is hidden and not at the place, the block does nothing. A block that names a room leaves for it after its
   variable changes (not for "look").
3. **The action itself.** Start the music, start the conversation, change the cursor, play the video if there is one (skipped under some options), show the picture
   if there is one, play the effect and the speech sound (with the subtitle text when there is text), and change the variables. If the block
   has a "wait until" part, it is kept as the next step.
4. If nothing is hit, or no object under the pointer has anything true for that verb, a go click walks to the spot if the path search finds a way there ✅ (rooms 102 and 314 compared); otherwise Mike stays where he is (the game itself does walk to floor that is not joined to where he stands, onto a rock face in room 604; the engine deliberately does not) ✅, and for "use" the held inventory item goes back to the ordinary hand cursor.

**Checked.** The hit test, the verb lists, the walk-first rule and the order of the action steps were read in the code. 🟡 because the three
conversation helpers, a few variable names and the MCI video details are not read.

**For ScummVM.** Keep the three verbs and the walk-first rule (10 pixels, facing); the first true block per object wins.

**Cut scenes.** One game variable says that a cut scene is running (`SysCutScene`). The new game sets it, the scripts of two rooms set it around their videos, and an
action that shows a full-screen close-up (the shoe box, the power generator, the plans on the desk) sets it too. While it is set the room stands still: no
animation, no walking, no repeated click, no leaving the room, no clicks in the room, no inventory bar and no saving; the script itself carries on. It ends
when the script says so, or when the line spoken over a close-up ends or is clicked away: the screen fades to black and the room comes back. ✅ for the click
rules (compared in rooms 101 and 1002); 🟡 for the rest (read in the code; how the close-ups look in the original has not been compared).

## Walking and the walk map 🟡

**What it does.** Clicking on the floor makes the player walk there (unless an action is under way: then the click does nothing, so walking out of a room cannot be called off). The floor is described by a small grid picture per room.

**How it works.**
1. The room's walk map is a 64 by 48 picture; each pixel is a floor cell 10 pixels wide and a few pixels tall (the two numbers on the `WalkMap=` line
   give the top of the grid and the cell height). The game copies it into a wider grid with 8 repeated cells on each side.
2. A cell is **walkable when its number is bigger than the game variable `SysMapBlock`**. The variable is 0 when a room is entered, so
   any number above 0 is floor and 0 is wall. Scripts can raise the variable to close off the areas whose cells have the number 1 (25 of the 84 rooms have such cells).
3. When you click, the click is turned into a grid cell. If the start or the target cell is a wall, the game first finds the nearest floor cell with a small
   fill that spreads left, right, up and down. Then a second fill spreads from the start over the floor until it reaches the target; every cell
   remembers which cell it came from. The route is read back from the target to the start. Cells are kept only where the route has to turn
   (the game checks with a straight-line test whether it can skip ahead), so the player walks in a few straight runs. The player then follows
   this short list point by point (see the game tick). Searches give up after 400 rounds.
4. A straight-line test between two cells checks that every cell between them is floor.

**Checked.** The grid layout, the walkable rule (read in the assembly and consistent with the real maps) and the click conversion are read. ✅ for the click conversion, the walkable rule, the search and the route building (all read instruction by instruction), and ✅ for the search itself: 10 walks in room 101 gave the same route in the original and in the engine,
including a start on a 239 floor cell that is moved one cell left (the signed-compare quirk). 🟡 because the tick's use of the list is only skimmed, and a goal the start can't reach is not compared (the original reads outside its tables).

**Where a walk ends.** The route runs from the middle of the start cell to the middle of the target cell. A walk started by clicking bare floor stops there. A walk to an object's spot (look, use, go) then steps on to the exact spot of the block, so those walks end on the exact pixel (✅ in both sessions).

**For ScummVM.** Use `cell > SysMapBlock` as the walkable test and re-evaluate it whenever the variable changes (not done yet, P020). The engine's `Pathfinder` keeps the original's 80 by 48 grid and its search. **How Mike walks along the route (✅ read in the game tick and checked step by step against the original, 17 Dec):** each tick Mike takes one step. The step length is his distance from the room's far line times 14 divided by the room's depth, kept between 6 and 14 pixels, so he walks faster near the screen. When he is within one step of the point he is heading for, he takes the next point of the route; otherwise he moves one step along the straight line to it (the angle comes from a small arctangent table, the move from a sine table). His facing is chosen at once from the direction to the point, with no turning animation: sideways when the way is much wider than tall, diagonal in between, up or down otherwise. The walking picture goes 1 to 8 and round; when the route is used up Mike is put exactly on the end of the walk, the standing picture comes back and he takes the facing the action asked for. The ScummVM engine does all of this in `Mike::advanceWalk` (committed).

## How a room's animated pictures move ✅

**What it does (read in the game tick, 18 Dec; the engine does it the same way and its picture cycles were compared with the original's).** A room file lists *sprites*: pictures that animate or appear when a condition holds. Each one has a line of six numbers (flags, a random window low and high, a draw list, a frame count and a hold). Every step of the game (12 a second, in the original and in the engine since 18 Dec) all sprites are looked at once, in the order of the file, with **one random number** for the step:
1. If the sprite's condition is false and it has a picture of its own, it goes back to its first frame. If it uses a shared picture (see below) it stays on the frame it had and goes on from there when the condition holds again. Either way its hold counter stays. ✅ compared with the original (rooms 302 and 101).
2. Otherwise it only acts if the random number is between its window numbers (always, on the first step after entering a room). A narrow window means it acts rarely, like the bird at the kitchen window.
3. If it is at the start of a frame, it plays its sound effect for that frame.
4. It shows the picture of the current frame, and counts one step. When the count is more than its hold number it moves to the next frame: a frame stays for the hold number plus one steps.
5. Past its last frame it starts again if the loop flag (bit 2 of the flags) is set, otherwise it stays on the last frame. Either way the variable changes listed with the sprite (`Change=`) are applied then, which is how an animation ending can start a story event.
The last frame is the frame count of the line minus one, unless a `LoopPoint=` line says otherwise. A sprite can also make a variable change at a given frame (`ChangeAt=6 HaveCrossBow`: at frame 6), and an entry record can make one at once when the room is entered (`ChangeAt=` there). A sprite can name two sounds, each at its own frame (`Effect=` and `Speech=`; on a sprite both are simply sound effects). A sprite can also have a condition that counts only on entering the room (`LoadCond=`): if it is false then, the sprite is left out until the next visit, whatever happens meanwhile. In the game this empties part of the shooting gallery room once it has been won, and keeps two characters out of one other room until the story calls for them. `LoopCond=` looks like a similar condition but the original never looks at it. ✅ the sprites present were compared with the original in both rooms. 🟡 after loading a save the original decides again (with stale values), the engine does not.

In an object's action, `Speech=` names the voice clip. It shares its place with `Text=`, so when both are there (as in every case in the game) the line is heard once, with its subtitle. ✅ compared with the original's choice of sound files.

## The game tick 🟡

**What it does.** About 12 times a second (the timer interval is `1000 / frames per second`; the setting comes from the options) Windows
calls one big routine that moves the whole game forward one step. Nothing else runs between steps.

**What one step does, in order** (read from the code; ✅ for the parts marked, the rest is only skimmed):
1. Ignore the call unless it comes from the game's own timer. A flag stops it running twice at once.
2. Keep the sound going (the audio helpers are called every step).
3. While a video plays, only watch it: when Windows says it has stopped, the game closes the video and goes on. In the intro room, a video that stopped before its end (a key or left click) also leaves out the videos after it; entering a room or loading a game forgets this ✅ (run on the original's code with a stand-in for Windows' player, and in our engine, where a game option can turn it off). Nothing else moves during a video.
4. In rooms above 600 (the intro movie room 1501 and the dark-world rooms), while no video plays, when a timer has run out the game plays a random sound effect named `SEnnn` and sets the timer 12 to 14 seconds ahead (the timer starts at zero, so the first one comes at once). Most rooms pick from `SE130` to `SE132`; a few pick from `SE133` to `SE135`, room 809 from `SE136` to `SE138`, and room 1005 plays none. ✅ read in the assembly; the intro's sound effects are exactly this, seen by comparing the original's and the engine's sounds. The engine does the same since 17 Dec (`Events::playAmbientSound`, committed).
5. **Animated things.** For every sprite of the room (the 0x685-byte nodes): if its condition is true and a random number falls
   inside its `Status=` window (second and third numbers, `0 32767` means always), it shows the current frame, plays the effect or speech sound
   when that frame number is reached, then counts: each frame is held for the sixth `Status=` number of steps, then the frame number goes up.
   Reaching the `ChangeAt=` frame applies that list of variable changes. Reaching the last frame applies the `Change=` list and either
   starts again from the start index (flag bit 2) or stays on the last frame. If the picture or position changed, the compositor repaints that
   sprite (`inferred_update_sprite_now`). Sprites flagged for scaling get a fresh scaled copy first.
   **Shared pictures (✅ read, and seen in room 101 on 17 Dec).** A sprite can name one of a few shared sprite records (`SpriteIDX=`, any number below 100; 0 and 1
   are the player's two). Several sprites that name the same record all draw into the same one. Because such a sprite also keeps its place when it stops, a one-time animation on a shared picture (the closet door in the bedroom) does not play a second time during the same visit: it shows its last picture at once. The engine followed both since 22 Dec; since 23 Dec it
   replays a finished one-time animation instead (our choice, see above). When a sprite's condition is false the game
   clears its picture only if it has no shared record; a sprite with a shared record just stops writing, so the record keeps the last picture any
   sprite put there. That is why, in the opening talk, Mike and the sheriff both stay on screen while only one of them talks: the one who is quiet
   is frozen on its last frame. (The reference engine does this since 17 Dec: worklist P068; checked by filming the opening talk and comparing with the original, both people stay on screen.)
6. **The player's movement.** The character moves toward the next point of its path, a few pixels per step: the step length depends on how
   far down the screen it stands (clamped to 6..14 pixels) and the direction comes from a small table of angles (a sine table and an
   arctangent table, both read and checked). The facing (0 to 7, in `DS:8e3c`) is chosen from the sign and size of the x and y difference.
   The path is a list of grid cells: cell `c` of a row of N columns is at x = (c mod N) * 10 - 75 and y = (c div N) * H + H/2 + Y0, where
   Y0 and H are the two optional numbers of the room's `WalkMap=` line (the shipped files use for example 200 and 5, so cells are 10 by 5 pixels).
   Every few steps the walking picture advances one frame (a counter from 1 to 8).
7. When the player has arrived and nothing else is going on, the game checks `GoingOut` and `SysReadyExit` to leave the room (calls the room
   change routine) and keeps the standing picture otherwise.
8. **Room 999** is the end credits (✅ picture looked at; 🟡 behavior, read and run in our stand-in). Only the game-over scene of room 1001 leads there.
   The screen goes black and a tall picture (`DS2RUN.HDR`) comes up from the bottom, in the middle of the screen, two pixels a game step; when it has
   all but gone by, the game quits without asking. Clicks do nothing you can see. About two minutes at 12 steps a second. ❓ The game reads the number
   of picture bytes from the file's header, and the Spanish file leaves it at zero: whether real Windows fills it in, and so shows the picture, is not known.

**Two places where the engine knowingly differs** (our choice, 23 Dec): a finished one-time animation plays again from the start
when asked a second time (the original shows only its last picture), and an action of Mike's that ends by showing him again
hides him while it runs (room 805 forgets to).

**Showing and hiding the player (✅ read, and seen in the opening talk, 17 Dec).** The variable `ShowMike` does not hide the player: when it is 0 the game just stops updating his picture, so the last one stays on screen (that is how Mike stands next to the sheriff while the dialog options are shown). Only `EraseMike`, when non-zero, takes the picture off the screen. The sprite that shows Mike is shared with the room's own animations that follow the player (such as his talking animation). While `ShowMike` is 0 such an animation replaces his picture. While `ShowMike` is set, the game writes Mike's picture after the room's sprites in the same step, so the animation is not seen: in room 805, using an item on the creature shows Mike just standing there (✅ compared with the original in rooms 805 and 816, with the animation switched on by hand; 🟡 that Mike is rewritten on every such step was read, and depends on the room having another, inactive sprite of this shared kind, or on Mike walking). The engine does this since 17 and 22 Dec (`Mike::updateShown`, `Mike::takeSprite`).

**The player and the mirror.** The player is drawn from a set of pictures for each of the 8 facings (0 up, 1 up-right, 2 right, 3 down-right, 4 down, 5 down-left, 6 left, 7 up-left); a facing of 1 to 3 is the left-facing set mirrored. Standing uses the first picture of the facing,
walking uses 1 to 8. Some rooms have a mirror: a second sprite shows the player's reflection at a position worked out from the player's with a small linear formula given by the room, facing the opposite way, and clipped to the mirror's rectangle. The engine does this since 18 Dec (✅ room 601): the reflection is redrawn when the player's picture changes and at room entry, so a mirror whose condition turns on while the player stands still shows up only when he moves, as in the original. Its size is not limited the way the player's is.
A room change, loading a game or the end of a cut-scene wait redraws everything at once. The step length is `|y - far line| * 14 / depth` clamped to 6..14 pixels.

**Checked.** The animation counting, the walk-grid mapping, the trig tables, the facing choice, the step length, the mirror and the credit scroll were read in the code (disassembly, not only the decompiler).
🟡 because some variable checks lost their names in the decompiler, and a few conditions (which room uses which random sound, what two flags mean) are unconfirmed.

**For ScummVM.** Keep one fixed step rate; step the player along grid cells of 10 by H pixels with the scale-dependent step length; hold each
animation frame for its sixth `Status=` number of steps.

## The pop-up strip and keyboard pointer 🟡

**What it does.** When the mouse reaches the very top of the screen and nothing else is going on (no video, no cut-scene, no walk
waiting to finish, and the game's "last action" variable has the right value), the game opens a strip of buttons, 640 by 40 pixels,
across the top. It is a Windows dialog; pressing one of its buttons closes it and the game reads which button it was.

**How it works.**
1. The strip is created from a dialog template called `ds2POPUP`. When it opens it takes no focus, and the system warning beep is switched off.
2. A click on one of its seven buttons closes the dialog and returns the button's number. Cancel and a private "close" message return 0.
3. The mouse can be driven from the keyboard, both inside the strip and in the main window: the cursor keys, the number pad (8, 2, 4, 6)
   and the letters I, K, J, L move the pointer, and each repeated press makes the step bigger, from 2 up to 10 pixels. The pointer stays inside the 640 by 480 screen.
4. The letters F, H and O act as shortcut keys for the strip. A key pressed just before the strip opens is remembered and replayed into it once it is up.
5. After the strip closes, the game marks the top strip (or the bottom one, 380 to 480) of the screen as needing a redraw using a shared rectangle.

**Dimmed backdrop (used by the inventory and conversation windows).** Before these windows open, the game builds a small lookup table
that says, for each of the 256 colours of the picture, which colour of the same palette is the closest darker and shifted one, and then copies the
picture behind the window through the table. Our reading of the purpose comes from how the table is used; it has not been seen running.

**What is not covered.** Which button does what, what the three colour bytes are in the palette, and what the other keys do.

## Start-up options and sound switches 🟡

**What it does.** The command line may carry short options (`/st`, `/sc`, `/sw`, `/da`, `/dm`, `/p` plus a digit). The program reads them once at start-up,
sets a flag for each and passes the remaining words on. What the flags change later is not read yet.
Two helpers switch the music or the digital sound off and on (from the options dialog or a key): they stop or resume the MIDI player, or flush the sound channels and
set the volume, and can show a short message such as "Sin Música" or "Con Sonido Digital" (this build is Spanish).

**Messages in the engine.** The few texts that live in the program and not in the data files (pause, the two sound messages, the new game and quit
questions, the name shown for an unnamed speaker) are in one table, worded as each version has them. ✅ Spanish, English, French and Italian are filled in, read from
each program. The French and Italian programs report music and sound as on when you switch them off; the engine does the same. ❓ German is
not known and shows the English texts. 🟡 Our Italian disc has one damaged video, which stops the engine in one room.

**Sound and subtitles.** With digital sound off, the original never shows nothing: a player who had speech only is moved to text only.
Switching sound back on picks speech and text, whatever was chosen before.
In the engine (✅ checked in the harness, 22 Dec), muted speech shows subtitles even if they are switched off; the player's setting is kept,
so unmuting goes back to it. Whether to copy the original's switch to speech and text is not decided.

## The inventory bar 🟡

**What it does.** The inventory is a strip 640 by 70 pixels. It shows up to 10 items side by side, 50 pixels apart, starting from the item the player scrolled to,
with a frame on top and an arrow at each end. The left arrow shows when the player has scrolled past the first item, the right one when more than 10 items remain from
the scroll position on. A pressed arrow has its own picture.
The items stand in the reverse of the order the item file lists them, so an item's place does not depend on when it was picked up. Every time
the bar opens it starts at the first item again, however far it was scrolled before; nothing about order or scrolling is kept in a saved game.
The engine does the same since 22 Dec ✅ (list of all 28 items and the reset on reopening compared with the game's own code; the picture of the bar was not).

**How it works.**
1. The strip is drawn in a private bitmap: first the saved background, then the item pictures, then the frame and arrows. The finished strip is copied to the window.
2. When only an arrow changes, only the 80 by 70 pixels at that end are redrawn and copied.
3. When the inventory closes, the item pictures, the frame and arrow pictures and the strip's memory are all released.

**Cursor and items.** While the pointer is over the bar the cursor depends on the last action and on whether the pointer is on an item or an arrow. The
items themselves are game variables whose names start "Have" (the first is the bio gun); two helpers move their value from 2 to 1 or from 0 to 1 when the game is idle,
and set the "using nothing" variable. Opening the bar loads the frame and arrow pictures, darkens the picture behind it with the colour table, and collects the items the player has from the item list. A separate helper clears the screen and shows one picture centred on black.

**Using the bar.** The bar is a small window of its own. Pressing an arrow lights it, releasing it moves the row by one item. Releasing on an item runs
that item's actions for the current verb (the right mouse button or Space cycles the three verbs): the first action whose conditions hold is carried out, and when nothing fits
the held item goes back. The bar shows ten items under its frame; the strips at both ends scroll, and an arrow appears there only when there is
more to see. Over the arrows at the ends the pointer is the plain arrow; over the items it is the arrow for go, the hand for use when nothing
is held (the item's cursor when something is), and the look cursor, lit over an item. The bar also takes the keyboard pointer keys, and Enter acts as a click. Closing it frees everything it loaded.

**What is not covered.** Which of the item's two action lists is "look" and which is "use", and what the pointer looks like just above the open bar.

## Start-up and keyboard shortcuts 🟡

**Start-up.** The program first reads its command-line options and settings, then checks that the game's own program file can be opened from the CD folder (it asks the
player to restart with the CD in the drive if not). If the screen is not 640 by 480 with 256 colours it warns that problems may appear and asks whether to go on. It then
blacks out the screen, sets the digital-sound buffer size in a small settings file, runs the main set-up and starts the usual Windows message loop.

**Keyboard.** The game is made for a mouse but every key has a use: the pointer can be driven from the keyboard (arrows, number pad, I/K/J/L, with a step that grows while the key
is held), Space cycles through the three verbs (cursor modes), M and D switch music and digital sound, P pauses, A shows the about box, F1 opens the help file, and the other
function keys open the options, save and load windows.

Read in the key handler (✅ for these, 18 Dec): Enter is a left click at the pointer (while a subtitle is up it only ends it, once it has been up for 5 game steps); Space steps the cursor mode 0, 1, 2; the pointer keys
move by a step that starts at 2, grows by 2 per key press up to 10 and starts over when any key is let go; F7 loads (ignored while the room changes); F8 saves only when no video plays,
`SysCutScene`, `SysCall` and `SysCall2` are 0 and `LastAction` is 4; F9 shows the boss-key picture; F11 steps the game speed through 5, 24, 15; Esc is handled by a dialog not yet read.
A conversation is a dialog of its own: there only up, down and Enter do something (choose a line, pick it, or end the one being spoken). While a video plays any key ends it.
The engine has these as keymap actions since 18 Dec: the pointer keys, Enter, Space, D, M, P, F7 and F8 (D and M mute through ScummVM's settings and, ✅ checked in the harness in Spanish, English, French and Italian, say so in a box with OK;
Enter on subtitles and in conversations, up and down in conversations, any key ending a video, and saving being refused during a conversation or a pending action were added on 22 Dec; the other keys do nothing during a conversation, as in the original). Since 19 Dec also F2 (ScummVM's options), A (its About window), Esc (asks whether to quit: when idle, whether to save first, with Yes, No and Cancel), F9 (the boss-key picture, `BOSSKEY.BMP`, centred on black with the music stopped) and F11 (speed 5, 24, 15; the game starts at 12): 🟡, the windows were not seen. F6 starts a new game (20 Dec; 🟡): after a question it resets Mike and all variables, reloads the variable file and runs the intro movie room and the first room as the title's New button does; checked by replaying the opening talk and getting the same state.

## The main window 🟡

**What it does.** One window procedure receives everything: the timer, the mouse, the keyboard, the menu commands and the shutdown.

**How it works.**
1. A timer fires many times a second. Each time the game checks the pointer, closes the pop-up strip or the inventory bar if the pointer has left them,
   and, when the next tick is due (5, 15 or 24 times a second, F11 changes it), runs one step of the game.
2. When the pointer reaches the top edge, the button strip opens; when it reaches the bottom edge, the inventory bar opens. Both only when the game is idle: no video, no cut scene, no script
   holding either lock, no walk waiting to finish and no repeated click due. Our engine does the same for the bar since 22 Dec ✅ (lock and waiting walk compared in room 101).
   The bar opens only when the pointer is in the bottom few rows (below line 470 of 480) and closes only once the pointer is well above it (above line 380), so there is a strip over the bar
   where it stays open and the room ignores clicks. A resting pointer is looked at again when a spoken line ends and after a use or right click, so the bar can come back without the mouse moving.
   Our engine does the same ✅ (heights and the return after a line compared in room 101).
   While the bar is up the game stands still: nobody walks or moves and no script goes on. A spoken line does not run out either; it ends as soon as the bar closes if its time is up. Speech, music and color cycling
   go on. Our engine does the same since 22 Dec (walking and a spoken line ✅ compared in room 101; the rest 🟡 by reading).
3. A left click runs the action for the current verb (the cursor mode); a right click cycles the verb, but only when nothing is going on. A left click ends a video; a right click does not.
   While a subtitle is up the pointer is hidden and the inventory bar stays shut; either button only ends the subtitle, and only once it has been up for 5 game steps. This holds even with subtitles switched off.
   In the inventory bar, if it was already open when a line started, a left click ends the line at once and still does what it was aimed at.
   The pointer comes back when the line ends. In a conversation it is gone while lines are spoken and returns with the list of choices. In the open inventory bar it stays.
   The ScummVM engine does all of this since 22 Dec (✅ checked in the test harness, not by hand); only a line that starts by itself while the bar is open differs (the engine keeps the pointer).
4. The strip's seven buttons send command numbers: four open the options-type windows, one the help file and one the about box. In the title menu the same windows are opened by clicking four coloured bands.
5. When the window is closed the game frees all its sound, picture, cursor and room data, then quits.

**What is not covered.** The exact rules of the three click handlers and what the options, save and load windows do.

## Options, settings and the About window 🟡

**What it does.** Seven choices live in a small settings file next to the game (`DARKSEED.INI`, section "Options"): sound on, music on, skip transitions, video size,
read speed, MIDI type and the dialog option (speech and subtitles). They are read at start-up and written back when the window closes.

**The video choices.** "Skip transition animations" leaves out the videos whose name starts with T (the ways between places). A command line switch (`/sc`) leaves
out cut scenes (names starting `cut` or `abh`, which takes the opening logos too). The video size is one of: full screen (the default), 320 by 240 in the middle,
or doubled; the first and last look alike. A skipped video is simply not opened: everything else the room or action says still happens. 🟡 (read from the program)

**How it works.**
1. The play-settings window shows the seven choices as check boxes and radio buttons, plus two sliders for the digital-sound volume and the music volume (0 to 255).
   Moving a slider changes the volume at once; Cancel puts back the volumes the window opened with, OK keeps all changes.
2. Switching music or sound off through the window uses the same switch as the M and D keys. If digital sound is off, the dialog option that needs speech is changed to the text-only one.
3. "New game" asks for confirmation (not from the title menu), forgets the saved room data, reads the variable file again and starts the first room.
4. "Quit" asks "are you sure" when the game is busy, or offers to save first when it is idle, then closes the window. The About box only has an OK button.

**What is not covered.** What each radio option changes in play, and a few leftover test dialogs that nothing seems to open.

## Save and load files 🟡 (file format ✅ checked against a real save)

**What it does.** There are ten save slots. Each has a title kept in the settings file (section "SAVEGAME": `TitleNN` and `SavedNN`) and a file `DS2SGnn.SAV`.

**The save file.** The whole file is scrambled by a running XOR (each group of four bytes is XORed with a key that changes after every group; the key starts at a fixed number),
so the same routine scrambles and unscrambles. Unscrambled it is a list of 16-bit words: which part of the game is running (room number, or 2 for the title menu), where Mike stands
and which way he faces, the cursor mode, the game speed, a marker (hex FADA), the value of every game variable (330 in our copy), 50 yes/no words saying whether each of 50 stored
per-conversation blocks exists (which lines of each conversation are still offered), the blocks themselves (a length and that many words), and the marker again. A save without the marker triggers a "saved game from another version" message.

**How it works.** The save window lists the ten slots with their titles ("--- vacio ---" when empty); the player picks a slot, may edit the title, and confirms an overwrite.
The load window is the same without editing, and refuses an empty slot. Loading switches the game off, unloads the room, sets all the values back, enters the saved room, rebuilds the conversation blocks and switches the game on.

**What the room shows after loading.** ❓ read in the code, not watched. The original builds the saved room from its files while the old variable values are still in place, then puts the saved values back and runs one step of the world. So its sprites, colour cycling and mirror follow the saved values at once, while the choice of music and of sprites with a load condition was made with the old ones. The ScummVM engine saves the room's sprites, music and pictures instead; since 22 Dec it tests their conditions again on the saved values (✅ checked in the test harness on a kitchen sprite and a mirror).

**What is not covered.** The four unused words in the header.

## Start-up and the resource layer 🟡

**What it does.** Before the first room can appear, the program prepares the machine, the data and the window.

**How it works.**
1. **Folders and settings.** It reads where the game's CD folder is from the settings file (default: the current folder), remembers the music folder `sndtrack`, loads the file index
   (`gfile.hdr`) and the player's options, and starts the sound. If no sound driver is found it says so and plays without sound.
2. **Windows settings.** The original changes the user's own Windows files: it tells the media player to play videos in a window, skip frames and not zoom, and it silences a MIDI driver warning.
   A port must not copy this.
3. **Window and palette.** It creates the 640 by 480 window, takes over the 256-colour palette from Windows (saving the system colours) and clears it to black.
   Part of every room's palette is replaced by a fixed one from `fix.pal` (the first 100 colours and two more).
4. **Data.** The walking-map and text glue files are loaded whole, then the variable list, the item list (`OBJ_9999`), the player's eight sprite sets
   (three of them are mirrored copies of others) and the six mouse cursors. The first room is started.
5. **Clock.** On Windows 3.x the original reprograms the PC's timer chip to tick twice as fast and asks for a 1 ms timer; on Windows 95 it asks for a timer every 83 ms.
   The game's own speed is then kept by checking the clock on each tick.
6. **Helpers for files.** Small routines tell whether a file exists, check whether a video file is present, forget one glue file, free the file index at the end,
   write a number as text, and draw text with a one-pixel shadow.

**What is not covered.** The picture names of the player's sprites and the exact meaning of the sound that starts at the beginning.

## Sound, speech and music 🟡

**What it does.** Digital sound (speech and effects) goes through the WaveMix mixer, music goes through the Windows MIDI player. Videos are played by the Windows media player (see "Clicking things").

**Speech and subtitles.**
1. A line of speech is put on a queue of up to 20 entries: the sound name, the subtitle text, where to show it, and which game variable tracks the line.
2. When nothing is playing the next entry starts: its sound plays on the speech channel, its text is shown, the tracking variable goes to 1, and a deadline for the subtitle is worked out from the sound's size and the player's reading-speed choice.
3. When the mixer says the sound has finished, the variable goes to 2 and the subtitle stays at least a second more. The next entry starts only when the subtitle is gone, whether its time ran out or the player clicked it away. If the queue runs dry while a script waits for the speech, the main window is told to carry on.
4. A sound effect that a variable follows waits in the queue like a line with no text (so it, too, holds for the reading time). Other sound effects skip the queue and use three effect channels in turn. Effects whose names start with `SE` are kept in a cache of up to 20 so they are not read again.
5. If digital sound is off, or the dialog option is text only, no sound is loaded and only the text shows.

**Music.** A music name picks a MIDI file in the `sndtrack` folder, in a general-MIDI or an FM version according to the player's choice. The same name twice in a row changes nothing; when the piece ends the game restarts it, so music loops.

**What is not covered.** The mixer's exact settings, the units of the subtitle timing, and the helper that runs at the start of each speech line.

**Room music (✅ read in the room loader and checked against the original, 17 Dec).** A room file has a list of music entries, each with conditions. When a room is loaded the game goes through the list once and plays the first entry whose conditions are true. It does not look again while the player is in the room, so music started by a script later (for example after a talk) stays. Asking for the music that is already playing does nothing (the names are compared without regard to case). The engine does the same since 17 Dec (committed). A music entry can only hold conditions and a music name: a line that changes variables is ignored there (✅ tried on the original, 23 Dec; no room file has one). The engine ignores it too since 23 Dec.

## Stretching and the 32-bit helpers ❓

**What it does.** Pictures can be copied to the screen scaled to another size by a small stretch library that was written separately (its source name is `stretch.c`) and
runs as 32-bit code inside the 16-bit program. It only handles 8, 16, 24 and 32-bit pictures, checks that source and destination have the same depth, works out how
much larger or smaller the picture becomes (exact halves and doubles get fast paths), and then runs one of two row routines. A helper does 16.16 fixed-point multiply and divide for it.
The 32-bit segments also contain the pixel copy routines used by the compositor and a start-up stub that switches the segment to 32-bit mode.

**What is not covered.** The two row routines themselves and the format of the compressed rows they read.

## Palette effects and the scene lists 🟡

**Palette effects.** The game never repaints to fade: it changes the palette. A fade to black lowers every colour by one step 256 times; the pause screen halves all colours and keeps the real palette
so that resuming puts it back; and colour cycling rotates ranges of the palette when a room says so. Colours 0 and 255 are kept as they are.
Only one room cycles colours: two ranges of three, once per game step, while a door condition holds.

**Scene lists.** The scene has two lists of up to 100 sprites (drawn in depth order, the second list on top), a clip rectangle and a "dirty" rectangle. Entering a room empties the lists and sets the clip rectangle,
and each sprite is reset with its backdrop picture and offset. Pictures are turned into Windows bitmaps with `CreateDIBitmap`; a few helpers do this and report errors by name.

## Room files: how they are read 🟡

**What it does.** A room is described by a text file and an object file. The program reads each line as `Key=value`, picks the section the key belongs to, and builds lists in memory. The same lists are what the game later walks.

**Sections of a room file.**
1. **Sprites** (up to many per room): each starts with `Cond=` (when it exists), then name, frame list, positions, scales, the sound to play at a given frame, variable changes at a given frame and at the end, and a status line (flags, a random window, which draw list, number of frames, how long to hold each).
2. **Mirror** (6 rooms): where the player's reflection is drawn, as a small linear map of the player's position, which way it faces and where it is clipped.
3. **Palette** (1 room): which range of palette colours cycles.
4. **Music**: which piece plays under which condition.
5. **Entry**: what happens when the player arrives (the video, the starting position, variable changes).
Every list of conditions can have alternatives (`Cond2=`).

**Object files.** Each object has a hot-spot rectangle and up to three sections (go, look, use). A section is a chain of records, each with a condition, an optional position to walk to, text, effect, speech, picture, animation or video, dialog, cursor and variable changes; a `WaitUntil=` record continues after a condition becomes true.

**Entering a room.** The glue file and the room's text are loaded, music starts, the backdrop and palette are made, the sprites are created (those whose load condition fails are dropped), and the walk map is copied into a grid with a border. The entry section then runs, playing its video if any.

**What is not covered.** The exact palette flags of an entry, and what the end of the object file looks like to the loader.

## Leftovers and debugging tools ❓

The program still contains code the shipped game never calls: a "variable checker" window (a list of every game variable with its value, where a developer could change, add or remove them),
a function that dumps the variable table in message boxes and checks it is sorted, an older and simpler picture-resampling routine (with mirrored and sheared variants), a pixel-dissolve effect driven by a shift register,
an object-removal routine and a few small helpers. Nothing reaches them from the game, so a port does not need them.

**Hover cursor.** Over the room, the game asks which verbs the object under the pointer offers (go, use, look: a bit each) and picks the four-way, use or look cursor from that.

## The C runtime ❓

About a fifth of the program's functions (84) are the compiler's standard library: program start-up and exit, the formatter behind `sprintf`, a random number generator, 32-bit multiply and divide helpers,
low-level file reads and writes through DOS, a small memory allocator, string helpers and fatal-error messages. They carry no game logic and are replaced by ScummVM's own services
(string formatting, random numbers, file streams, `new` and `delete`, `error()`). Two details matter for a port: the random generator is the usual linear congruential one (so the original's random numbers
cannot be reproduced and need not be), and the 32-bit helpers are ordinary arithmetic.

## Windows services the game relies on ❓

Seen from the list of Windows calls the game makes. None of this is read yet.

| Job | What the game uses | What ScummVM replaces it with |
|---|---|---|
| Window, mouse, keyboard, timers | Windows window procedures and timers | ScummVM's event loop |
| Drawing | WinG (a Windows 3.1 fast-drawing add-on) and palette calls | ScummVM graphics surface and palette |
| Video | The Windows media player (MCI) opens each `.avi` and plays it in a rectangle | ScummVM's AVI decoder |
| Music | The Windows MIDI sequencer, playing `.mid` files from `sndtrack` | ScummVM's MIDI driver |
| Speech and effects | WaveMix (a mixing library): open a wave, play it on a channel | ScummVM's mixer |
| Options and saves | Windows `.INI` files and dialog boxes | ScummVM options and save screens |
| Files and memory | Windows file and memory calls | ScummVM streams and plain allocation |

## Scripts, rooms and conversations ❓

The program's text strings show what the game's scripts look like. Nothing is read yet, but it tells
us the vocabulary.

- **Room files** (`ROOMnnnn.DAT`) have sections for the backdrop, the walkable area, the scale of
  characters, sprites, music, mirrors, palettes, and what happens when you look at, use or walk to
  things.
- **Actions** inside them include changing something, waiting for a condition, playing an effect,
  speaking a line, starting a dialogue, changing the cursor or palette, and destroying an object.
- **Conversation files** have speakers, messages, entries the player can choose, conditions,
  assignments and "fall through" links between entries.
- **Game variables** are kept in a sorted list from `GameVar.IDX`. Some have fixed names the program
  itself uses, such as the last action, where Mike came from, whether Mike is shown, and whether a
  cut-scene is running.

## What is not covered yet

Almost everything in the program. The next clusters to read, in order: the rest of the resource layer,
then the pictures and palette, then the script interpreter (see `clusters.md`).
