# 3. Script reference

"Uses" counts the lines with that key in all `.DAT` files of the Spanish game.

## Actions in chunks

Each is a `ScriptInterpreter::o...` function in `inter.cpp`.

| Key | Uses | Value | Effect | Waits |
| --- | --- | --- | --- | --- |
| `Cond` | 4655 | terms | starts a chunk | |
| `Cond2` | 461 | terms | an alternative condition | |
| `XYRoom` | 3954 | x y room dir [atOnce] | walk (or place) Mike; change room if room is not 0 | while walking |
| `Text` | 2416 | line name | subtitle and voice | |
| `Change` | 2254 | terms | change variables (also inside configs) | |
| `Anim` | 1230 | x y w h name [marked] | play a video; in a config section it names an animation instead | until the video ends |
| `WaitUntil` | 611 | terms | stay here until true; ends a record | yes |
| `From` | 274 | x y room | chunk matches only when coming from that room (0 = any); places Mike | |
| `Effect` | 264 | sound name | sound effect | |
| `SpeechVar` | 246 | variable | follow the last sound with this variable | |
| `Midi` | 213 | name | change music | |
| `Cursor` | 92 | sprite name | put a picture on the pointer (using an item) | |
| `Dialog` | 65 | `CONVxxxx` | start a conversation | until it ends |
| `Speech` | 17 | line name | voice without subtitle | |
| `PaletteChange` | 12 | 1 or 2 | asks for a fade when the room is entered | |
| `Picture` | 3 | picture name | close-up picture; sets `SysCutScene` | |
| `ChangeAt` | 26 | frame terms | in an entry: applied at its start | |

Directions: 0 north, 1 north east, 2 east, 3 south east, 4 south, 5 south west, 6 west, 7 north
west, 8 none. `x y` of `0 0` means "stay where you are".

`Chnage` is read as `Change` (misspelled once in the data). Other unknown keys give a warning and are
skipped.

## Room file

| Key | Meaning |
| --- | --- |
| `BackDrop` | background picture |
| `WalkMap` | walk grid picture, optionally followed by its top y and cell height |
| `ScaleFactor` | three numbers that size Mike by his y position |
| `ObjXY` | area of the screen that sprites are clipped to |
| `LocalVar` | a variable that lives only in this room |
| `EntryStart` to `EntryEnd` | chunks run on entering |
| `SpriteStart`, `MusicStart`, `PaletteStart`, `MirrorStart` | config sections |

## Object file

| Key | Meaning |
| --- | --- |
| `ObjDesc` | object name, starts an object |
| `ObjXY` | left top right bottom |
| `GoStart`, `LookStart`, `UseStart` to `...End` | the chunks of each verb |

## Room animation (`SpriteStart`)

| Key | Uses | Meaning |
| --- | --- | --- |
| `Anim` | | animation name |
| `Status` | 1144 | six numbers, see below |
| `Sequence` | 849 | frame numbers, counted from 1. `start(count inc)` is a short way to write a run |
| `SpriteIDX` | 562 | which drawing slot. 0 and 1 are Mike's own; 2 to 99 are shared; 100 (none) = its own |
| `Effect`, `Speech` | | `frame name`: sound played when that frame starts |
| `PosX`, `PosY` | 63, 61 | position of each frame |
| `ScaleVal` | 26 | size of each frame, in 128ths |
| `LoopPoint` | 1 | first and last frame of the loop |
| `LoadCond` | 27 | tested once when the room is entered; false leaves the config out |
| `ChangeAt` | 26 | `frame terms`: change variables on reaching that frame |
| `LoopCond` | 1 | read and ignored, as the original does |
| `Change` | | variables changed when the animation reaches its end |

`Status`, in order:

| Position | Meaning |
| --- | --- |
| 0 | flags: 2 = can be hidden behind things by depth, 4 = loops, 8 = drawn at Mike's position and size, 16 = sized by depth |
| 1, 2 | random window: a step advances it only when a number from 0 to 32767 falls between them |
| 3 | draw list: not 0 draws over everything |
| 4 | number of frames |
| 5 | extra steps each frame is held |

## Mirror (`MirrorStart`, 6 uses)

`ClipXY` is the glass; `PosX` and `PosY` are the sums that turn Mike's position into the
reflection's; `ScaleVal` sets its size and facing.

## Palette cycling (`PaletteStart`, 1 use)

`StartIndex` and `EndIndex`: that run of colors rotates by one on each world step.

## Conversation file

| Key | Meaning |
| --- | --- |
| `speaker = n, Name` | a character; 0 is the player |
| `node = Name` | a set of choices. The first node is where it starts |
| `fallthrough = n, Node` | when n or fewer choices are left, go there |
| `goto = Node` (under a node) | a node with no choices just forwards |
| `entry = name, initial, persist` | a choice. `initial`: offered from the start. `persist`: stays after being picked |
| `text = LINE` | what the player says |
| `message = LINE` | a reply; may be repeated |
| `assign = var, value` | set a variable; `assign = speaker, n` changes who says the following replies |
| `hide`, `unhide`, `destroy = [(terms),] entry` | change which choices are offered |
| `goto = [(terms),] Node` or `exit` | where to go next; without it the node stays |

`conversation`, `declare` and `import` lines are ignored.

## System variables

| Variable | Meaning |
| --- | --- |
| `LastAction` | 0, 1, 2: repeat the click as walk, use, look. 4: nothing pending |
| `SysCall`, `SysCall2` | a scripted sequence is running: room clicks and inventory blocked |
| `SysCutScene` | a close-up is up; also blocks room changes and freezes room animations |
| `SysReadyExit` | 0 holds back a room change (starts as 1) |
| `SysMapBlock` | walk grid cells with a value up to this are walls; 0 on entering |
| `SysTalking0` to `SysTalking5`, `SysTalkingMike` | usual speech variables, one per speaker |
| `Speaker` | set to 1 when a conversation starts |
| `ShowMike` | 0: Mike is not updated, but his last picture stays |
| `EraseMike` | 1: remove him from the screen |
| `FromRoom` | the room just left |
| `UsingNothing` | 1 when no item is on the pointer |
| `SysRandom` | 0 or 1, rolled again for every script lookup |
| `SysRandom4` | 0 to 4, rolled the same way (the original: 0 to 3, undecided) |
| `SysBlackOut` | listed in `GAMEVAR.IDX` |
| `True` | 1, so that `Cond=TRUE` works |
