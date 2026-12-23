# 7. Exploring

## Reading the game files

[tools/ds2dump.py](tools/ds2dump.py) reads the glues without the engine. It never writes into the game
folder. Use the full game folder; the copy under `DS2/` lacks the room graphics.

```bash
cd /Users/gabriel/Desktop/source/ds2-stuff
```

List files:

```bash
python3 -I docs/tools/ds2dump.py ~/Desktop/ags/DARKSEED2 list 'room01*'
```

Print one:

```bash
python3 -I docs/tools/ds2dump.py ~/Desktop/ags/DARKSEED2 cat OBJ_0101.DAT
```

Find every script that touches a variable:

```bash
python3 -I docs/tools/ds2dump.py ~/Desktop/ags/DARKSEED2 grep '101OpenDoor' '*.DAT'
```

Draw a room's walk grid and clickable areas:

```bash
python3 -I docs/tools/ds2dump.py ~/Desktop/ags/DARKSEED2 map 0101 room0101.svg
```

Room 101 (green = walk grid, yellow = objects; no game art):

![Room 101](img/room0101.svg)

## Debugger commands

Open ScummVM's debugger while playing:

| Command | Does |
| --- | --- |
| `walkareas` | draws the walk grid over the room |
| `hotspots` | draws the object rectangles; the list is topmost first |
| `room <n>` | jumps to a room |

A jump with `room` skips whatever the normal way there would have set, so scripts may behave oddly.

## Debug channels

Run with `--debugflags=` and `-d` for the level:

```bash
./scummvm -d3 --debugflags=Opcodes,Gameflow,Rooms darkseed2-win-es
```

| Channel | Shows |
| --- | --- |
| `Opcodes` (level 3) | each script action as it runs; a waiting `WaitUntil` only now and then |
| `Gameflow` | verbs used, walks |
| `Rooms` | room entry |
| `RoomConf` | animations, effects, music of the room |
| `Script`, `Objects`, `Conversation` | parsing |
| `Resources`, `Graphics`, `Sound`, `Music`, `Talk`, `Movie` | those subsystems |

## Tracing one puzzle step

1. `hotspots`, to learn the object's name.
2. `cat OBJ_xxxx.DAT`, find the verb and read the `Cond=` lines from the top.
3. For each variable in the condition, `grep` for who changes it.
4. Run with `Opcodes` and click. The first action printed tells you which chunk won.

## Adding a script action

1. Add it to the `ScriptAction` enum in `script.h` and its name to the list in `script.cpp`, in the
   same position.
2. Add `oName` to `inter.h`, and `OPCODE(oName)` to the table in `inter.cpp`, same position again.
3. Return `kResultOK`, `kResultWait` or `kResultStop`.
4. If it changes state that must survive a save, add it to the script's `sync` and mind `kSaveVersion`.
