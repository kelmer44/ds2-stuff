# Dark Seed II engine: overview

How the ScummVM engine in `../scummvm-darkseed2/engines/darkseed2/` works, in broad strokes. Written 16 Dec 2026,
from reading the code. It is DrMcCoy's 2011 engine brought up to current ScummVM, plus our fixes. It describes
what the engine **does**, which is not always what the original game does: for the differences see
[re/PORT_WORKLIST.md](re/PORT_WORKLIST.md) and [DEVIATIONS.md](DEVIATIONS.md). For how the *original* works, see
[re/SUBSYSTEMS.md](re/SUBSYSTEMS.md).

## 1. The big idea

The game is mostly **data**, and the engine is a player for it. Rooms, puzzles and dialogue are text files inside
the game's archives. The C++ code reads them and obeys them. No puzzle is written in C++.

So when something behaves wrongly, the cause is either in how the engine **reads** a file or in how it **obeys** it.

## 2. The pieces of data

| Data | What it holds |
|---|---|
| `ROOMxxxx.DAT` | A room: background, walk map (where you can walk), character scaling, entry script, and animated sprites, music and palette effects |
| `OBJ_xxxx.DAT` | The room's clickable objects and their scripts |
| `CONVxxxx.TXT` | A conversation: lines, replies, conditions |
| `.IDX` variable list | Every variable and its starting value |
| Images, sounds, videos, MIDI | The media those files name |

### Variables

The game's whole memory: `HaveMagnet`, `SysCall`, `102MomTurned` and so on. Most are just 0 or 1.

| Written as | In a condition | In a change |
|---|---|---|
| `Name` | is not 0 | set to 1 |
| `!Name` | is 0 | set to 0 |
| `=Name,3` | equals 3 | set to 3 |

(`*`, `+` and `@` prefixes also exist and mean particular numbers.)

### Objects and their scripts

An object has a rectangle and up to three scripts, one per **cursor mode**: go (walk), use, look. A script is split
into **blocks**, each starting with `Cond=`. A click runs the **first block whose condition is true**.

Mike's mother in the kitchen, shortened:

```text
ObjDesc=MOM
ObjXY=300 130 410 290
UseStart=
    Cond=UsingNothing !102MomTurned      ; block 1: she has not turned round yet
    XYROOM=216 293 0 2                   ;   walk to this spot, face this way
    Change=102MomTurn !ShowMike
    Cond=102MomTurned !SysCall           ; block 2: talk to her
    XYROOM=216 293 0 2
    Midi=MM008
    Dialog=CONV0002                      ;   open the conversation
    Change=LastAction SysCall            ;   then "click again for me"
    Cond=SysCall                         ; block 3: wrap up
    ...
    WaitUntil=!102MomTurnBack            ;   wait for her animation to finish
    Change=!SysCall
UseEnd=
```

Common script lines: `XYRoom` (walk, maybe change room), `Change`, `Text` (speech), `Effect` (sound), `Midi`
(music), `Anim` (video), `Dialog` (conversation), `WaitUntil`.

`SysCall` is how a script says "a cutscene is in charge": while it is 1, the player's clicks do nothing.

### Animations are driven by variables

A script does not play an animation directly. It sets a variable, and a **room sprite** whose condition is that
variable appears and plays. When its frames run out it changes variables itself (usually clearing its own), and the
script's `WaitUntil` sees that and carries on.

```text
script: Change=102MomTurnBack → sprite plays → sprite clears 102MomTurnBack → WaitUntil=!102MomTurnBack passes
```

## 3. The code

### Startup

`darkseed2.cpp` creates one object for each subsystem, indexes the game's files, loads the variables, then hands
over to `Events`. `Events` runs the fixed opening: intro videos, title screen, intro movie, then room 101.

### The main loop

`Events::mainLoop` in `events.cpp`, about 100 times a second:

```mermaid
flowchart TD
    A[Read mouse and keys] --> B[Update speech]
    B --> C[Update room sprites, music, palette]
    C --> D[Update graphics]
    D --> E[Run one line of each active script]
    E --> F[Repeat a click if LastAction asks, change room if asked]
    F --> G[Move Mike]
    G --> H[Draw the screen]
    H --> A
```

While a video is playing the loop does almost nothing else. While Mike is walking, scripts are paused.

### What happens on a click

```mermaid
flowchart LR
    Click --> Find[Which object is under the pointer?]
    Find -->|none, walk cursor| Floor[Walk to that spot]
    Find --> Verb[Pick its go, use or look script]
    Verb --> Block[First block with a true condition]
    Block --> Queue[Script queue]
    Queue --> Run[One line per loop]
```

### The files

| File | Job |
|---|---|
| `darkseed2.cpp` | Startup, shutdown, saving and loading the whole game |
| `events.cpp` | Main loop, clicks, cursor modes, room changes |
| `inter.cpp` | The script interpreter: runs lines, waits for videos, conversations and conditions |
| `script.cpp` | A script block and its lines |
| `variables.cpp` | Variables, conditions and changes |
| `room.cpp` | Loads a room |
| `roomconfig.cpp` | The room's animated sprites, music, palette and mirror effects |
| `objects.cpp` | Objects and "what is under the pointer" |
| `mike.cpp`, `pathfinder.cpp` | The player character: walking, turning. The path finder works on the original's 80 by 48 grid of cells and returns the corner cells of the route |
| `talk.cpp`, `sound.cpp` | Speech with subtitles, sound effects |
| `conversation.cpp` | A conversation's lines and which are available |
| `conversationbox*.cpp` | The on-screen box where you pick a line |
| `inventory.cpp`, `inventorybox.cpp` | Carried items and their bar |
| `graphics.cpp`, `graphicalobject.cpp`, `sprite.cpp`, `palette.cpp` | Drawing |
| `cursors.cpp` | Mouse pointer images |
| `movie.cpp`, `music.cpp` | Videos and MIDI |
| `resources.cpp`, `datfile.cpp` | Reading the game's archives and text files |
| `saveload.cpp`, `saveable.cpp` | Savegame format |

### Drawing order

Back to front: background, room sprites and Mike, speech text, conversation box, inventory bar. A playing video
replaces all of it. Only the parts of the screen that changed are redrawn.

**Clicking bare floor** with the walk cursor makes Mike walk there (added 16 Dec 2026). The click is ignored
while a script or a room change is pending, or if it is on the inventory bar.

**Colours.** The screen has 256 colours (added 16 Dec 2026). Every picture is a grid of
colour numbers, and the palette says which colour each number is. Each room's background picture brings the
palette; `fix.pal` overrides the first 100 colours and two more, so Mike, the cursors and the boxes look the
same everywhere. A second table gives the darker version of each colour, used behind the conversation and
inventory boxes (`colorlookup.cpp`). A full-screen video shows its own colours; a smaller video, or a
true-colour one, is converted to the current palette.

## 4. Testing

`re/tools/trace_compare.py` plays the same scripted session in the engine and in the original game's code (run
without a screen), and compares room, position, facing, cursor mode and every variable after each step. Sessions
are in `re/harness/sessions/`. From `re/`:

```bash
sh harness/build.sh
```

```bash
.venv/bin/python tools/trace_compare.py harness/sessions/kitchen.txt
```

It does not see timing, graphics or sound. Details in [re/TRACE_COMPARE.md](re/TRACE_COMPARE.md).

## 5. The `LastAction` change (16 Dec 2026)

### What `LastAction` means

A script's way of saying "when the player is free, click again for them". `1` means click with the use cursor,
`0` with the walk cursor, `4` means nothing to do. In the MOM example, the conversation ends with
`Change=LastAction`, the game clicks her again, and block 3 runs.

It is also how a room starts by itself: after entering, the click goes to the top left corner, where an invisible
object called `AutoStart` sits.

### Before

If `LastAction` was 1, the engine set it to 0 and re-ran the use script of the last object. The common cases worked.
It differed from the original: the cursor mode did not change, the value 0 was ignored, and the stored value was
wrong.

### Commit 1: the fix (staged)

| Part | What it does |
|---|---|
| `Events::repeatClick()` | When the player is free: takes `LastAction` as the cursor mode, sets it to 4, clicks |
| `Events::clickObjects()` | One path for real and repeated clicks. If a script starts, remembers the position and sets `LastAction` to 4 |
| `_lastActionPos` (was `_lastObject`) | The original clicks a screen point again, not a remembered object |
| `_roomEntered` (replaces `findAutoStart()`) | The first repeat click in a room goes to the top left corner |
| `ScriptInterpreter::isBusy()` | Holds the click until running scripts finish; a script only waiting on a condition does not count |
| `saveload.cpp` | Saves the click position instead of the object name; save version 1 becomes 2 |

`isBusy()` is our own adaptation. The original applies a whole block at once, while this engine runs it line by
line, so without the wait it could click halfway through a block.

### Commit 2: the conversation box (not staged)

| Part | What it does |
|---|---|
| Cursor | The old code switched to walk mode while the box was open and never switched back, wiping the mode a script had just set. Now it only shows the plain cursor |
| Clicks | A click on the box also reached the room object behind it. Now the box takes the click (not covered by a test) |

### Not done or not checked

- The original also holds the repeat click while `SysCutScene` is set. The engine does not yet.
- Saving and loading with the new version has not been run.
- The cursor picture, including on the title screen, has not been looked at.
