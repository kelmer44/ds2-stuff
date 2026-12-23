# 4. Subsystems

`DarkSeed2Engine` (`darkseed2.cpp`) creates one of each and keeps a public pointer to it, so any
subsystem can reach any other through `_vm`.

## Resources (`resources.cpp`)

`GFILE.HDR` lists the archives ("glues") and which one holds each file. A glue may be compressed;
the engine guesses that from its header and unpacks it in memory. A loose file on disk with the same
name wins over the archived one. Unpacked glues are dropped on each room change. A missing `.wav` is
only a warning; anything else missing stops the engine.

## Room (`room.cpp`, `objects.cpp`)

`Room` reads `ROOMxxxx.DAT` and `OBJ_xxxx.DAT` and holds the background, walk grid, scale factors,
objects and entry chunks. It holds data; `events.cpp` decides what happens with it.

## Room configs (`roomconfig.cpp`)

Four kinds, each with a condition:

- **Sprite**: the animations. Advanced once per world step: check the condition, roll against the
  random window, play the frame's sounds, draw, count the hold, move on; at the end loop or keep the
  last frame, then apply `Change=`.
- **Music**: only on entering a room, the first match plays.
- **Palette**: rotates colors while its condition holds.
- **Mirror**: used by Mike to draw his reflection; only the first one counts.

**Shared drawing slots.** Configs with the same `SpriteIDX` draw in the same place, so the last one
that drew is what you see. When such a config's condition fails, its picture **stays**. A config with
its own slot is removed and starts over. This explains many "why is that still on screen" cases.

**Mike's slots.** Slots 0 and 1 are Mike. A config using them replaces him for as long as it draws;
one that sets `ShowMike` in its `Change=` hides him first.

## Graphics (`graphics.cpp`, `sprite.cpp`, `palette.cpp`, `colorlookup.cpp`)

- The screen is 640x480 in 256 colors.
- Draw order: background (or a video, or a close-up picture), then sprites, then subtitles, then the
  conversation and inventory boxes.
- Sprites are sorted by the y of their feet, so lower on screen means in front. There are two
  queues; the second is always on top.
- Only changed rectangles are redrawn.
- Palette entries 0 to 99, 247, 248 and 255 come from `fix.pal` and stay; rooms own the rest.
  Pictures with other colors are mapped to the nearest ones.
- Fades, the dimmed pause screen and the credits (triggered by showing room 0999's picture) are here
  too.

## Mike and walking (`mike.cpp`, `pathfinder.cpp`)

- Animations exist for north, north west, west, south west and south; the eastern three are the
  western ones mirrored. Each has a standing frame and eight walking frames.
- The path finder works on a grid: cells 10 pixels wide, as tall as the room says. A cell is floor
  when its value in the walk map is greater than `SysMapBlock`. A click on a wall goes to the nearest
  floor. If there is no path, Mike stays.
- One move per world step. The step length and Mike's size both depend on his y position and the
  room's scale factors.
- Footsteps (uncommitted): walk frames 4 and 8 play a sound in a list of outdoor and dream rooms.

## Speech and subtitles (`talk.cpp`, `gametext.cpp`, `font.cpp`)

A line is `NAME.WAV` plus `NAME.TXT`. `TalkManager` queues up to 20. A line with no sound lasts one
second; after the sound, the subtitle stays for at least one more, longer at slow talk speeds.
`gametext.cpp` holds the few messages the engine itself writes, per language.

## Sound and music (`sound.cpp`, `music.cpp`)

Eight digital channels, of which at most three carry effects (the oldest is reused). Music is MIDI
from `sndtrack/`.

## Conversations (`conversation.cpp`, `conversationbox*.cpp`)

`Conversation` is the logic (nodes, choices, what is hidden), `ConversationBox` the state machine
(wait for a choice, play the line, play the replies), `ConversationBoxWindows` the drawing and the
mouse.

![A conversation](img/conversation.svg)

Which choices are shown, hidden or destroyed is remembered per conversation for the rest of the game.
`destroy` outlasts a later `unhide`; only `hide` clears it.

## Inventory (`inventory.cpp`, `inventorybox.cpp`)

Items come from `OBJ_9999.DAT` and are recomputed when any variable changes:

```ini
ObjDesc=CoatHanger
 LookStart=                     ; which icon to show and what looking says
  Cond=HaveCoatHanger
  Cond2=*HaveCoatHanger
  Cursor=bCHanger
  Text=DNR005
 UseStart=                      ; picking it up and putting it back
  Cond=HaveCoatHanger UsingNothing
  Cursor=cCHanger
  Change=*HaveCoatHanger !UsingNothing
  Cond=*HaveCoatHanger
  Cursor=cUseIt
  Change=HaveCoatHanger UsingNothing
```

So "holding an item" is just its variable being 2, and a room script tests `*HaveCoatHanger`. The bar
shows ten items, opens when the pointer is below y 470 and closes above 380. While it is open the
game stands still.

## Videos (`movie.cpp`)

AVI files. Small ones are doubled to full screen unless the "center videos" option is on. Some bring
their own palette; the others are mapped to the room's. Any key or left click breaks a video off.

## Input and keys (`events.cpp`, `metaengine.cpp`)

Keys are ScummVM keymap actions turned into the original's functions. The mouse:

- **Right click** cycles walk, use, look.
- **Left click** is offered in this order: title buttons, conversation box, inventory bar, current
  subtitle (ends it), room objects, plain floor.

## Saves (`saveload.cpp`)

A save is each subsystem serializing itself, in a fixed order: variables, music, script register,
graphics, room configs, video, interpreter, Mike, events, cursors. The format version is
`kSaveVersion` (6). Saving is refused while `SysCutScene` is not 0; there is no autosave.

## Detection and options (`detection*.{cpp,h}`, `metaengine.cpp`, `options.cpp`)

Windows releases in English, German, French, Italian and Spanish, plus the English demo, recognized
by the checksums of `gfile.hdr` and `gl00_txt.000`. Game options: skip transitions, skip cut scenes,
center videos, skip intro videos one at a time.
