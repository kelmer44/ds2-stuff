# 6. Maintainer's guide

## File map

Line counts at `d5406ea086b`. Read them in this order.

| Files (`.cpp`) | Lines | Holds |
| --- | --- | --- |
| `darkseed2` | 442 | start-up, subsystem ownership, save order, options |
| `events` | 1484 | main loop, title and intro, clicks, keys, room changes |
| `inter` | 592 | the script queue and every script action |
| `script` | 357 | chunks and the register of how far each got |
| `variables` | 320 | conditions and changes |
| `room`, `objects` | 471, 306 | room and object files |
| `roomconfig` | 1258 | animations, music, palette, mirrors |
| `mike`, `pathfinder` | 777, 312 | the player character |
| `graphics`, `sprite`, `palette` | 926, 737, 307 | screen |
| `talk`, `sound` | 375, 295 | speech and sound |
| `conversation`, `conversationbox*` | 966, 493 | dialogs |
| `inventorybox` | 382 | inventory bar (items in `inventory`) |
| `movie`, `resources` | 311, 520 | video, archives |

Stale object files (`tim.o`, `imageconverter.o` and so on) in the folder are leftovers of removed
sources.

## Start-up

`run()` sets 640x480, creates the subsystems, indexes the glues, loads cursors, fonts and
`GAMEVAR.IDX`, loads a save if one was asked for, then calls `Events::run()` until quit. A new game
goes: room 0001 (logos), room 0002 (title with four buttons), room 1501 (intro videos), room 0101.

## Where to look for a bug

| Symptom | Start at |
| --- | --- |
| A click does nothing | the object's `Cond=` lines; then `Events::mouseClickedLeft` and what blocks it (`SysCall`, `LastAction`, `isActionWaiting`) |
| The wrong reaction | chunk order in the object file; overlapping objects (last one first) |
| A sequence stops half way | the `WaitUntil=` it is on (debug channel `Opcodes`): which config or line should clear it? |
| An animation does not play, or stays | its `Cond`, `LoadCond`, `SpriteIDX` and random window (`roomconfig.cpp`) |
| Mike is missing or doubled | `ShowMike`, `EraseMike`, configs on slots 0 and 1, `Mike::takeSprite` |
| Mike cannot get somewhere | the walk grid, `SysMapBlock`, the `walkareas` command |
| Room never changes | `SysReadyExit`, `SysCutScene`, `LastAction`, a script still busy |
| Wrong drawing order | feet y, draw list, depth flag (`graphics.cpp`) |
| Subtitle or voice wrong | `talk.cpp`; `Text=` against `Speech=` in the same record |
| Conversation choices wrong | `conversation.cpp`: flags, `fallthrough`, `goto` conditions |
| Broken only after loading | the `saveLoad` and `loading` of the subsystem involved |

## Testing

The engine has no test code, by rule. All checking is outside it, in `ds2-stuff/re`:

```bash
/Users/gabriel/Desktop/source/ds2-stuff/re/harness/build.sh
```

```bash
/Users/gabriel/Desktop/source/ds2-stuff/re/harness/check.sh
```

The first builds the engine for the harness. The second loads every room, then compares scaling,
paths, variables, conversations and recorded sessions with the original's code run in an emulator.
It exits 0 only if no unlisted difference appears. `re/tools/playthrough.py` plays through to the
credits. See [re/HANDOFF.md](../re/HANDOFF.md) for the normal build.

For a change to a shared part (variables, interpreter, room configs, walking), run `check.sh`.

## Weak spots

- **`events.cpp` does too much**: title screen, clicks, keys, room changes and the loop, with several
  flags that interact. Change one blocking rule at a time.
- **Script and config order is delicate.** Behavior depends on what runs first within a loop.
- **Saves** serialize internal structures directly; changing a field means handling `kSaveVersion`.
- **`Conversation::saveLoad` prints a warning on every save and load** that looks like leftover
  debugging (`conversation.cpp`).
- **`oFrom` also uses `warning`** for a normal event, and `oAnim` says `TODO` for short argument
  lists. All three are worth tidying before submission.
- **Workarounds for bad game data** are spread around: `Chnage`, `goto` without `=`, `message` without
  `=`, CONV0011's `assign`, exit targets like `exit, Greeting`.

## Open decisions

The rows marked `undecided` in [DEVIATIONS.md](../DEVIATIONS.md) include: videos the original cannot
break off, FM MIDI, the range of `SysRandom4`, a damaged video on the Italian disc, and five lines that
never play.

## Rules for the branch you write

From `AI-GUIDELINES.md` in the ScummVM repository and this project's `AGENTS.md`: you write the code
and the commit messages, you must understand what you submit, there is no AI co-authorship, the pull
request says that AI assisted, and there are no engine test hooks or addresses in source comments.
Code copied from the 2011 engine keeps its authors' credit.
