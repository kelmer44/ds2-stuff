# Trace-compare: the same session in the original and in the engine

Status (16 December 2026): **the headless original plays the opening conversation, walks, clicks and changes rooms,
and its state matches two saves made in DOSBox-X** (after the opening talk, and after the exit to the kitchen). The
the engine side and the diff tool work, and two deliberately wrong engines are caught (below). What a match does and does not show is under each result.
Items marked *unverified* must be tested before anything depends on them. Handoff notes: `HANDOFF.md`, "Harness handoff".

## Engine side: what works (16 Dec 2026)

The unmodified engine runs headless with scripted input. `re/harness/build.sh` copies the ScummVM sources to
`analysis/engine-harness/` (ignored by git), links `engines/darkseed2` to the worktree and replaces the null platform
layer with `re/harness/driver.cpp` (virtual clock, scripted mouse, state dumps). No engine file is changed.

```
re/harness/build.sh
re/harness/run.sh re/harness/opening.txt
```

Script commands: `title`, `click X Y`, `rclick X Y`, `go|use|look X Y`, `choose N`, `idle`, `wait MS`, `dump LABEL`, `move X Y`, `key LETTER`, `box` (wait for conversation choices), `shot FILE` (screen as size line, 768 palette bytes, then colour indices; the headless original keeps the same in `Headless.frame`),
`quit`. Dumps (room, position, facing, cursor, variables by name) go to `analysis/engine-harness/run/state.jsonl`.

The opening talk with the calibration route (nine choices) takes about 6 s and two runs are identical. After it the
engine agrees with the headless original on room 101, position 385,295, facing 2, cursor 0 and 326 of the 330
variables. It differs in `FromRoom` (0, original 1501), `LastAction` (0, 4) and `Speaker` (0, 1), causes not looked
into (worklist P062), and in `SysRandom4` (random). It also holds 10 variables the original does not
(`aaaaaaaaaaa01`..`10`). Compared by a one-off script; the diff tool is the next step.

Limits: a choice calls the conversation box's own pick routine, not a mouse click; `idle` is our definition (3 s with
no talk, video, walk, conversation or `SysCall`); speed and conversation used-line records are not dumped; reads
private engine members, so it must be rebuilt when they change; nothing about timing, pixels or sound.

## Comparison tool (16 Dec 2026)

```
re/harness/build.sh
cd re
.venv/bin/python tools/trace_compare.py harness/sessions/opening.txt
.venv/bin/python tools/trace_compare.py harness/sessions/room101.txt
```

A session file lists `choose N` and `go|use|look X Y` in play order. Both sides run it; room, position, facing, cursor
and every variable by name are compared after the opening talk and after each click. `SysRandom*` is ignored.
`harness/known.txt` lists differences that already have a worklist row (a name, or `name@checkpoint`): they are
printed but do not fail. Exit 0 no unlisted difference, 1 differences, 2 a run did not get through.

Result: `opening` and `room101` pass, with listed differences P047 (click on bare floor does not walk), P062, P063
and P019 (where a walk ends). **17 Dec:** with the original path search the end of the floor-click walk and of the look and use walks matches; the only P019 difference left is the exit walk (`go:600:200`, x 95 against 100).

**Wrong variants, both caught** (built from a copy of the engine folder, worktree untouched):

| Change made on purpose | Result |
|---|---|
| `inter.cpp`: `XYRoom` facing one step off | `facing` differs (1 of 1 and 4 of 5 checkpoints) |
| `variables.cpp`: `!X` sets 1 instead of 0 | the engine never gets through the session (exit 2) |

To make one: copy `analysis/engine-harness` (without `src/engines/darkseed2`) to a new folder, copy the engine folder
there as a real directory, change it, and run `build.sh` and `trace_compare.py` with `DS2_HARNESS_OUT` set to the folder.

Limits: a listed difference hides any value of that field at that place, so a regression there goes unseen; a wrong
walking step length would not show (a walk ends on its target either way); speed, conversation used-line records,
timing, pixels and sound are not compared; the original side is our stand-in for Windows, checked against two saves.

## Draw compare: what is on the screen (17 Dec 2026)

The state compare above cannot see what is drawn. This records the screen on both sides during a session and lets you look at it.

```
cd re
.venv/bin/python tools/film_orig.py DIR_ORIG --ticks 14000 --click 40:315:225 --choose 0 --choose 2 ...   # original, about 100 s
DS2_FILM=DIR_ENGINE harness/run.sh ../analysis/engine-harness/session.txt                                  # engine
python3 tools/film_sheet.py DIR_ORIG 250 330 4 sheet.png                                                    # contact sheet (system python, PIL)
```

Each side writes `film.txt` (frame number, clock in ms, hash, an event such as `choice`, and `SysTalking0..2`, `ShowMike`) and one raw
frame file per change (`W H`, 768 palette bytes, the indices). The clocks differ (the original has its own start-up), so line the two
up by the `choice` events, not by time. The engine harness also has `configs LABEL`, which lists the room's sprite configs (type,
running, conditions, animation, sprite index) at that moment.

First use, the opening talk: the variables match, the screens do not. The original keeps Mike and the sheriff on screen the whole
talk; the engine drew only the speaker (worklist P068). After the fix (17 Dec, reference engine) filming it again shows both people on screen and the sheriff leaving as in the original; the three trace sessions are unchanged. Limits: no subtitles and no conversation box in the original's frame
(the stand-in draws no GDI text); frames are compared by eye, not yet by a script (P069).

## Channels compare: text, sound, music, movies (17 Dec 2026)

```
cd re
.venv/bin/python tools/channels.py harness/sessions/opening.txt      # also room101, kitchen; --orig-cache FILE reuses the original's run
```

Runs the session in the headless original and in the engine and compares what the player sees and hears, cut into segments at the
conversation picks: **subtitles** (the strings), **sounds** (WAV files started), **music** (MIDI files started) and **movies** (AVI files).
Exit 0 if every difference is on the list `harness/channels_known.txt`, whose lines name the worklist row that will remove them.

How each side is read. *Original*: `headless.py` now records `TextOut` and `DrawText` strings, `WaveMixPlay`, the MCI strings (music is
`open sequencer!...`, movies `open avivideo!...`) and every name the game's own resource loader (`1088:06b4`) is asked for (a sound is
opened from memory, so the name is only seen there). *Engine*: the harness driver logs `DRIVER say`, `DRIVER subtitle` and `DRIVER choice`
lines as each talk line starts, and the run uses `--debugflags=Sound,Music,Movie -d2` for the rest; nothing in the engine is changed.

Result 17 Dec: opening, room101 and kitchen have no unlisted difference. Listed: P071 (subtitle separator, 66 lines, the tool flags
all of them without the listing), P072 (4 intro sound effects missing), P073 (2 extra music starts in the kitchen).

Limits: the position of text is not compared, and the engine's subtitle text is put together by the driver from the same pieces
the talk manager uses (speaker, its separator, the line), so a change in how the talk manager joins them would not show, but the
separator, the speaker and the line text do; sounds and music are compared by name and order inside a segment, not by time; a sound
the engine fails to find is not listed by the engine (only what it plays); the stand-in is not Windows, so check a difference
against the disassembly before blaming the engine.

## Headless original: what works (`re/tools/headless.py`)

```
cd re
.venv/bin/python tools/headless.py --ticks 14000 --click 40:315:225 $(printf -- '--choose 0 %.0s' {1..30})
```

From the program's real entry point it boots, shows the title menu, takes a scripted click on "Nueva Partida", plays
the intro videos on a virtual clock (lengths from the AVI headers), loads room 101, runs the opening talk and, with
`--choose N` (the N-th line offered), answers the sheriff (18 times with `--choose 0`) until the conversation window closes by itself. The
lines offered at each choice are printed with `-v`.

Checked: two identical runs end with the same state (mode 101, Mike at 385,295 facing 2, 330 variables, same value
hash), the same screen and the same functions executed; 193 functions ran and none is one `reachability.py` calls dead.
330 is also the variable count of the sample save.

### First calibration against the real game (16 Dec 2026) ✅

Gabriel saved in DOSBox-X right after the opening talk (`captures/calibration/DS2SG01.SAV`, local). The used-lines
record in the save allows one route through the talk, nine choices (`0 2 1 0 0 0 1 0 1`), found from `CONV0001.TXT`.
With those choices the headless run matches the save in the game mode, Mike's position and facing, the cursor mode, the
speed, all 330 variables and the conversation record:

    .venv/bin/python tools/save_compare.py captures/calibration/DS2SG01.SAV --ticks 14000 --click 40:315:225 \
        --choose 0 --choose 2 --choose 1 --choose 0 --choose 0 --choose 0 --choose 1 --choose 0 --choose 1

The all-first-line route fails on the conversation record, as it should. What this shows: the state after the new game
and this one talk. It does not check timing, pixels, sound, message order or anything after the talk; the choices were
deduced from the save, not recorded, and the variables happen to be the same on both routes.

### Scripted play (16 Dec 2026)

`--do go:X:Y`, `--do use:X:Y` and `--do look:X:Y` run in order. Each waits until the game has been still for 36 timer
ticks (no dialog, video, subtitle wait, pending walk-then-act or room entry, and Mike not moving), sets the cursor mode
with right clicks as a player would, then left-clicks. After each action a checkpoint (room, position, facing, cursor,
speed, every variable) goes to `captures/headless/checkpoints.json`, and the run prints what changed. The 36 ticks and
the idle test are ours, not the game's.

Run in room 101 after the conversation (`--do go:320:340 --do look:70:170 --do use:260:250 --do go:600:200`): a walk
ends at 325,335; look and use walk Mike to the object and play a speech line; the last click leaves for room 102
(position 95,295, `FromRoom` 101). Two runs give identical checkpoints and final screen. `SysRandom` and `SysRandom4`
change between checkpoints on their own.

**The exit matches the real game ✅** Gabriel loaded the first save in DOSBox-X, walked out to the kitchen and saved
(`captures/calibration/DS2SG02.SAV`). Room, position, facing, cursor, speed, every variable except the two random ones
and the conversation record match the run with `--do go:600:200`, with or without the walk, look and use before it:

    .venv/bin/python tools/save_compare.py captures/calibration/DS2SG02.SAV --ticks 40000 --click 40:315:225 \
        --choose 0 --choose 2 --choose 1 --choose 0 --choose 0 --choose 0 --choose 1 --choose 0 --choose 1 --do go:600:200

**The kitchen session** (`harness/sessions/kitchen.txt`) goes on from there and talks to Mike's mother. That talk ends
with `Change=LastAction`, so the game clicks her again by itself; an engine copy without that repeat click does not get
through the session (checked 16 Dec 2026). Conversation lines may follow a click in a session file.

**The walk, look and use are still not compared:** the save was taken after the exit, so it says nothing about where
they left Mike.

The conversation window is modelled as a modal dialog with a list box. Not modelled: the owner-draw messages (so the
choices are never drawn), the mouse moving over the list, scrolling arrows and skipping a reply with a click. A choice
sends the same command a click would, after 12 game steps.

Assumptions in the model, each to be calibrated: MCI music never ends and videos last exactly their header length;
message order and timer delivery; message boxes answer yes or OK; `SetTimer` below 55 ms runs every 55 ms; the date is
fixed. Imports that only return a default value are printed at the end of each run.

Open points:
- The game clears the system palette with an all-black palette and it is not known what real Windows leaves on screen.
  The screenshot uses the game's last full palette.
- No GDI text is drawn.

Fixed on 16 Dec 2026, both faults of the Windows model, not of the game:
- Broken rectangles around redrawn areas. The game reads pictures through an alias selector and reaches past 64 KB by
  adding to it, so `AllocSelector` must make one selector per 64 KB (Windows 3.x tiling; taken from how Windows and
  Wine behave, not measured here). The stand-in made only one. Full-screen redraws were unaffected.
- A black box at the top. It was the conversation window, drawn at the screen origin: window positions (`MoveWindow`)
  are now honoured, and the game window is asked to repaint when the dialog closes.
The state values and the functions executed are the same as before both fixes.

Found on the way: the import Ghidra's list calls `WinGStretchBlt` is the 8-argument `WinGBitBlt` (all 18 call sites
push 16 bytes). Contracts and `SUBSYSTEMS.md` that speak of stretching at these calls need rechecking.

## Idea

Give both programs the same inputs (clicks and keys), stop at the same **checkpoints**, write down the game state at
each one, and diff the two lists. A checkpoint is an event, not a time: "room loaded", "Mike arrived", "talk
finished", "game step N". Wall-clock time is never compared. (The sections from here on are the design; the
headless side of it exists as described above, with `--do` in place of the session file.)

## The state to compare

The original's own save file already holds most of it (layout checked against a real `DS2SG00.SAV`, see
`STRUCTS.md`): game mode, Mike's position and facing, cursor mode, game speed, all game variables (330 in the
sample) and the entry flags of up to 50 conversations.

Not in the save, to be read from memory: current room, sprite draw list (picture, frame, position, scale, order),
running script and wait, subtitle text, sounds and music started or stopped.

Compare by variable **name** (from `GAMEVAR.IDX`), never by memory position.

## The original side

| Way | Scripted | Repeatable | What we can read | Verdict |
|---|---|---|---|---|
| **A. Headless original in Unicorn** | yes: we call the window procedure with clicks, keys and timer messages | yes: virtual clock | all memory, every draw and sound call | **primary** |
| B. DOSBox-X, a person plays and saves at checkpoints | no | no | save files (drive C is a host folder) | calibration and spot checks |
| C. DOSBox-X, scripted input | would need host mouse and keyboard control | partly | saves; maybe memory through the debugger (*unverified*) | not used: no screen control on this machine |

**Way A** reuses `ne_unicorn.py` and `win16_stubs.py`. The reachable code uses 145 imports. Many can do nothing
(dialog controls, cursor shape, palette realisation); the ones that matter are files, global memory, strings,
profile settings, the message queue and timer, WinG bitmaps (plain memory), and the sound and video calls (log the
request, report completion on the virtual clock).

Its weakness is that the Windows behaviour is **our model**: message order, timers and completion callbacks. So it
must be calibrated against way B before its results count.

## The engine side

No hooks go into the engine (project rule). Two external channels:

- **Input:** ScummVM's event recorder (`--enable-eventrecorder`, `--record-mode=playback`), with the recording
  generated from the same session script. *Unverified:* that it works with this engine and that a recording can be
  produced by a script. This is the riskiest item.
- **State:** the engine's ScummVM save files, read by a small parser. They hold variables, room, Mike and
  conversation state. *Unverified:* which of the fields above are in them, and how to trigger a save at a checkpoint.

If playback does not work, the fallback is a driver outside the engine tree that compiles the engine's logic files
against stand-ins (as `port_tests/engine_glue.c` does for one function). It covers logic, not the real event loop.

## Session script

One plain text file per scenario, read by both drivers:

```
new_game
checkpoint start
click 320 400 left
wait mike_arrived
checkpoint walked
```

## Order of work

Each milestone proves one assumption. Stop and rethink if one fails.

1. **Read an original save.** *Done* (`tools/save_compare.py`; saves made after the opening talk, not at once).
2. **Boot the original headless** to its first idle game step. *Done.*
3. **Calibrate.** *Done for two checkpoints,* by comparing memory with the save rather than calling the saver.
4. **One click** in the headless original. *Done* (`--do`, one checkpoint per action, not per game step).
5. **Engine input and state channels** (the two *unverified* items above).
6. **Diff tool and a wrong variant:** an engine built with a deliberate error (for example a wrong step length) must
   be reported. A comparison that has never failed proves nothing.
7. Grow scenarios along the worklist: walking (P021), verbs and inventory, conversations (P028, P058), speech queue
   (P031), room changes.

Steps 1 to 4 need no engine work and already give the original's real behaviour for worklist rows.

## Limits

- Pixels are not compared, only the draw list. Appearance, fonts, palette effects and synth sound stay human checks
  in the reference runtime.
- A match covers the sessions that were run, nothing more.
- Timing rests on the decision D-TIMING (12 steps per second): compare step by step, not by the clock.
