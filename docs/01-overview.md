# 1. Overview

## The one idea to hold on to

The game is **mostly text files**. Rooms, hotspots, puzzles, cut scenes and conversations are
written in a small script language. The C++ is a player for those files: it reads them, tests their
conditions against a table of variables, and carries out their lines one at a time.

So when something goes wrong in a puzzle, the first question is "what does the room's file say?",
and only then "what did the engine do with it?".

![The parts of the engine](img/architecture.svg)

## What is data and what is C++

| Game behavior | Where it lives |
| --- | --- |
| Which rooms exist, their picture, walk grid and entry scripts | `ROOMxxxx.DAT` |
| Clickable areas and what walk, look and use do | `OBJ_xxxx.DAT` |
| Inventory items | `OBJ_9999.DAT` |
| Animations in a room, music, color cycling, mirrors | the sections of `ROOMxxxx.DAT` |
| Conversations | `CONVxxxx.TXT` |
| What a character says | one `.TXT` and one `.WAV` per line |
| The game's variables and their first values | `GAMEVAR.IDX` |
| Walking, path finding, scaling with depth | C++ (`mike.cpp`, `pathfinder.cpp`) |
| Drawing, palette, fades, credits | C++ (`graphics.cpp`) |
| The order in which things happen, what blocks a click | C++ (`events.cpp`, `inter.cpp`) |
| Title screen, ambient sounds, keys | C++ (`events.cpp`, `metaengine.cpp`) |

`xxxx` is the room number with four digits, for example `ROOM0101.DAT`.

## Words you need from the start

| Word | Meaning |
| --- | --- |
| **Resource** | A file of the game, usually packed inside a "glue" archive |
| **Object** | A clickable rectangle in a room with up to three scripts: go, look, use |
| **Verb** | Which of the three: walk (go), look or use |
| **Chunk** | One `Cond=` line with the action lines under it. The unit a script runs |
| **Record** | The actions of a chunk between two `WaitUntil=` lines |
| **Variable** | A named 16-bit number. All game state is these |
| **Config** | A room animation, music, palette or mirror entry, active while its condition holds |
| **Step** | One tick of the game world, 12 a second by default |

## One trip through the main loop

`Events::mainLoop()` runs about every 10 milliseconds. The order matters.

![One trip through the main loop](img/loop.svg)

While a video plays, the loop only reads input, draws the next frame and waits.

"Frozen" means the inventory bar is open or `SysCutScene` is not 0. "Mike busy" means Mike is
walking: scripts wait for him.

## The life of a room

![Entering and leaving a room](img/room.svg)

1. A script asks for another room with `XYRoom=x y room direction`.
2. The loop waits until nothing is busy (no script working, `SysCutScene` 0, `SysReadyExit` not 0,
   `LastAction` 4).
3. `roomLeave` drops everything that belongs to the room: sprites, scripts, local variables. Speech
   carries over; sound effects stop.
4. `roomEnter` reads the new room, shows the picture, starts its configs and music, and runs the
   first entry chunk whose condition holds and whose `From=` matches the room Mike came from.

## Loops inside loops

There are three levels of "what runs next", and most confusion comes from mixing them up.

| Level | Advances | Owned by |
| --- | --- | --- |
| Engine loop | every ~10 ms | `Events::mainLoop` |
| Script queue | one action per script per engine loop | `ScriptInterpreter::updateStatus` |
| World step | 12 times a second | `Events::updateStepClock`: walking, room animations, color cycling |

Next: [Scripts](02-scripts.md).
