# 8. Commit guide

All 121 commits of `darkseed2-work`, oldest first, from `5be50530bdb` to `d5406ea086b`. They sit on top
of `9b90fd0f441`, the end of the 2011 history.

## How to go through them

Look at one:

```bash
git show <hash>
```

- The order matters: later commits change code that earlier ones introduced. Keep it unless you
  decide to squash.
- It was **not checked** that each commit compiles on its own.
- The notes come from the titles, the messages and the files touched, with the diff read for some of
  them. Trust the diff over the note.
- Some commits are undone or reworked later. The note says so where known; consider squashing those
  pairs when you rewrite.
- You write your own commit messages (`AI-GUIDELINES.md`). The titles below are only for finding them.
- The footstep sounds in `mike.cpp` and `mike.h` are not committed and are not listed.

Good squash candidates: `d224c53698b` into `9490d2cf1f1`; `0f430fd94c5` with `03bfad7441f`;
`b5dfe24127b` with `162830406a7`; `95edaec1c0a` with `b5927e4e5ea`; `646216a7197` with
`1fde09c9326`.


## 1. Make the 2011 engine run again (15 December)

Cuts the engine down to the Windows release and gets the old code working on current ScummVM.

| # | Commit | Title | Note | Files | +/- |
| --- | --- | --- | --- | --- | --- |
| 1 | `5be50530bdb` | Remove Sega Saturn support | Deletes the Saturn code and its video decoder. Large but only removal. | conversationbox, conversationboxsaturn, cursors, darkseed2 and 17 more | +8 -1414 |
| 2 | `494307553ad` | Remove Macintosh support | Deletes the Macintosh code. | cursors, darkseed2, detection, graphics and 8 more | +4 -675 |
| 3 | `252283e24ac` | Remove PlayStation support | Deletes the PlayStation code, including `tim.cpp`. | detection, module, movie, music and 3 more | +14 -484 |
| 4 | `cbedf06fc0b` | Add a detection entry for the Spanish Windows version | Lets ScummVM recognize the Spanish release. | detection | +12 -0 |
| 5 | `d224c53698b` | Request a 16bpp RGB565 screen format | Asks for a 16 bit screen. *Replaced later* by 256 colors (`9490d2cf1f1`). | darkseed2 | +3 -1 |
| 6 | `02d93e976a6` | Depend on the Indeo 3 codec | Declares the video codec some AVIs need. | configure | +2 -2 |
| 7 | `d5c17d63355` | Fix videos playing too slow | Video frame timing. | movie | +2 -1 |
| 8 | `a4627b8b616` | Fix off-by-one in sprite positions and mirror clip area | Frame sequences count from 1; positions do not. Also commas as separators. | roomconfig | +16 -7 |

## 2. Make it playable, modernize (16 December)

Click handling, the current ScummVM APIs, a debugger and 256 color drawing.

| # | Commit | Title | Note | Files | +/- |
| --- | --- | --- | --- | --- | --- |
| 9 | `dee74503df8` | Repeat the last click when LastAction asks for it | `LastAction` 0 to 2 repeats the click. This is what starts `AutoStart` sequences. | events, inter, saveload | +75 -44 |
| 10 | `0c921a8ec12` | Keep the cursor mode during conversations | A conversation no longer changes walk, use, look. | events | +17 -9 |
| 11 | `7c6501938aa` | Walk to the clicked spot when no object is there | Clicking bare floor walks there. | events, mike | +34 -6 |
| 12 | `21e338fb109` | Remove compilation warnings | Warning cleanup. | darkseed2, inter, inventorybox, script and 1 more | +27 -20 |
| 13 | `0796ecfc3df` | Move debug channels from runtime to detection plugin | Debug channels move to `detection.cpp`. | conversationbox, darkseed2, detection, events and 8 more | +63 -58 |
| 14 | `489882a38f8` | Remove useless pauseEngineIntern override | Removes a pause override that did nothing extra. | cursors, darkseed2, detection, saveload | +0 -22 |
| 15 | `8ee411c4863` | Extended save system | Drops the engine's own save dialog code for ScummVM's extended saves. | conversationbox, darkseed2, detection, events and 2 more | +29 -335 |
| 16 | `d4ac5707198` | Modernize detection scheme | Current detection layout: `detection_tables.h`, `metaengine.cpp`. | darkseed2, detection, detection_tables, metaengine and 1 more | +239 -158 |
| 17 | `62d77424b37` | Update syncSoundSettings to current api | Volume settings API. | darkseed2, music, options | +3 -46 |
| 18 | `90f0eb1b926` | Debugger console & walkarea drawing | Debugger console and `walkareas`. | console, darkseed2, graphics, mike and 2 more | +140 -0 |
| 19 | `0aff95891b1` | Remove unused Saturn and Mac picture loaders | Removes picture loaders left without users. | sprite | +0 -162 |
| 20 | `9490d2cf1f1` | Switch to 256 color rendering | The whole screen becomes 8 bit with a palette. A big change across drawing code. | conversationboxwindows, cursors, darkseed2, graphics and 6 more | +243 -446 |
| 21 | `766615697db` | Match the original's dimming colours | The dimmed colors used by the original. | graphics, imageconverter | +26 -10 |
| 22 | `8ff180e1c81` | Rename ImageConverter to ColorLookup | Rename only. | {imageconverter.cpp => colorlookup, {imageconverter.h => colorlookup, conversationboxwindows, font and 6 more | +33 -33 |
| 23 | `75cfd97eaab` | Show Mike when entering a room | Order of two steps when Mike is shown. | mike | +2 -3 |
| 24 | `d93ffdf67fd` | Use the original's scaling for Mike | Mike's size formula, clamped 10 to 180. | mike, roomconfig | +17 -2 |
| 25 | `86b4be1b30f` | Draw a shadow under subtitles | Subtitle shadow. | colorlookup, graphicalobject, graphics | +14 -6 |
| 26 | `52abbf5a251` | Place subtitles like the original | Subtitle position. | darkseed2, graphics | +28 -5 |
| 27 | `565625dddd3` | P to pause the game | Pause, and the new `gametext.cpp` for engine messages. | events, gametext, graphics, module and 1 more | +180 -0 |

## 3. Walking, sprites and rooms (17 December)

Path finding and walking are rewritten here; room animation behavior starts to follow the original.

| # | Commit | Title | Note | Files | +/- |
| --- | --- | --- | --- | --- | --- |
| 28 | `620cd348ec3` | Fade to black where the original does | Palette fades at room changes and videos. | events, graphics, inter, movie | +84 -4 |
| 29 | `0e7d600fddc` | Implement path finding | New grid path finder replaces the 2011 one. | mike, pathfinder | +247 -388 |
| 30 | `646216a7197` | Keep the last room sprite picture on screen | Shared sprite slots keep their picture. | roomconfig | +82 -14 |
| 31 | `4dfad4549ce` | Write subtitles like the original | Subtitle text format. | conversation, gametext, talk | +13 -6 |
| 32 | `702ed24d3b9` | Apply the cursor transparency mask | Cursor transparency. | cursors | +9 -1 |
| 33 | `8b2c609836a` | Show the standing pose when Mike stops | Standing frame at the end of a walk. | mike | +7 -5 |
| 34 | `0f430fd94c5` | Walk Mike like the original | Walking rewritten: step tables and step length. Read with the next one. | mike | +233 -90 |
| 35 | `03bfad7441f` | Remove Mike's turning animation | Removes the turning animation, mostly deletion. | mike | +6 -187 |
| 36 | `89e72ac620b` | Room console command | `room <n>` debugger command. | console | +24 -0 |
| 37 | `f1f64e013fc` | Implement fast mode | Ctrl+F divides delays by 4. | darkseed2, events, graphics, mike and 2 more | +56 -16 |
| 38 | `d8ff5a1fdc8` | End the entry walk in the middle of a cell | Entry walks do not need the exact end point; entry chunks are marked. | inter, room, script | +19 -1 |
| 39 | `92496905e98` | Play the ambient sound effects | Random ambient sounds in the later rooms. | darkseed2, events | +57 -0 |
| 40 | `7c560ca1d14` | Pick a room's music when it is entered | Music is chosen once, on entry. (The title lacks the `DARKSEED2:` prefix.) | music, roomconfig | +17 -4 |
| 41 | `18cf31e2f95` | Keep Mike on screen when he is not shown | `ShowMike=0` keeps his picture; `EraseMike` removes it. | events, mike, roomconfig | +80 -36 |
| 42 | `7c069af0ca0` | Draw nothing for a blank sprite frame | Negative frame number means blank. | roomconfig | +2 -1 |
| 43 | `3ec9bda99c4` | Draw list 1 sprites over everything else | The draw list value in `Status`. | graphics, roomconfig | +8 -4 |
| 44 | `bddb376ccb9` | Load rooms whose entry section follows other sections | Parsing fix for rooms with a different section order. | roomconfig | +2 -2 |
| 45 | `63dab59e455` | Make room for glyphs that draw below the font height | Font glyphs with descenders. | font | +40 -2 |
| 46 | `98fb29d102f` | Scroll the conversation list by choice | Conversation list scrolling rewritten. | conversationbox, conversationboxwindows | +146 -246 |
| 47 | `10f8a09c2d5` | Empty the conversation list while a choice is spoken | List empties while a line is spoken. | conversationbox, conversationboxwindows | +16 -0 |

## 4. Animation timing and drawing order (18 December)

The 12 steps a second world clock, mirrors, keys.

| # | Commit | Title | Note | Files | +/- |
| --- | --- | --- | --- | --- | --- |
| 48 | `1eeb8ff3916` | Scale pictures like the original | Scaling done with the original's arithmetic. | mike, sprite | +114 -54 |
| 49 | `2b4c7221509` | Animate room sprites with hold counts and random windows | Hold counts and random windows. The core of room animation timing. | roomconfig | +86 -51 |
| 50 | `de79119499f` | Step the game at 12 steps per second | Introduces the world step clock. | events, mike, roomconfig | +59 -15 |
| 51 | `0a5bcd2a128` | Apply ChangeAt in entries and sprites | `ChangeAt=` in entries and animations. | inter, roomconfig | +33 -4 |
| 52 | `2fdb615c578` | Order equal-height sprites like the original | Sprite sorting that orders ties like the original; removes `sortedlist.h`. | graphics, roomconfig, sortedlist | +102 -127 |
| 53 | `054a68de5ac` | Read sprite feet as offsets from the file | Sprite feet position read from the picture file. | sprite | +4 -3 |
| 54 | `3a68f45e713` | Draw Mike's reflection in mirrors | Mirror configs. | graphicalobject, mike, roomconfig | +165 -23 |
| 55 | `3f1d7ec9952` | Draw Mike at the new room's size on entering | Scale updated on entry. | mike | +7 -0 |
| 56 | `171d0271484` | Add the keys of the original as keymap actions | Original keys as keymap actions. | darkseed2, events, metaengine | +188 -5 |
| 57 | `caea84fee6e` | Add the remaining keys of the original | Remaining keys. | events, graphics, metaengine, sprite | +158 -16 |
| 58 | `4d1d6382ce5` | Clear SysMapBlock when a room starts | `SysMapBlock` reset on entry. | events | +3 -0 |
| 59 | `0f78f8530f3` | Start a new game from the F6 key | F6 new game. | darkseed2, events, metaengine, mike | +121 -5 |
| 60 | `744f4ee7d83` | Close the closable floor with SysMapBlock | `SysMapBlock` turns low grid values into walls. | mike, pathfinder | +10 -0 |

## 5. Script language (21 December)

Variables and the file parser are made to read the data as the original does.

| # | Commit | Title | Note | Files | +/- |
| --- | --- | --- | --- | --- | --- |
| 61 | `95edaec1c0a` | Follow the original's variable operators and value width | All the term operators and 16 bit values. *Important:* a plain name now means equals 1. | saveload, variables | +209 -89 |
| 62 | `7bc8e629fec` | Skip lines with unknown keys | Unknown keys are skipped, not fatal. | room, script | +9 -19 |
| 63 | `147b151f4a6` | Warn about a condition without an action | A warning. | script | +3 -0 |
| 64 | `e17c220ba99` | Remove assert when opening the glue file | Failing to open a glue no longer asserts. | resources | +6 -1 |
| 65 | `683cdaa9ba8` | Follow the original's conversation entry flags | Conversation entry flags: visible, persist, destroyed. | conversation, saveload | +32 -16 |

## 6. Speech, items, clicks and cut scenes (22 December)

The longest run. Read document 2 first.

| # | Commit | Title | Note | Files | +/- |
| --- | --- | --- | --- | --- | --- |
| 66 | `88043c96393` | Remember the entry flags of each conversation | Those flags last across talks and are saved. | conversation, conversationbox, darkseed2, saveload | +66 -2 |
| 67 | `5b258c2f349` | Follow the original's speech variables and subtitle hold | `SpeechVar` values 1, 2, 0, and the subtitle hold time. | conversationbox, darkseed2, sound, talk | +38 -7 |
| 68 | `a260b114636` | Queue spoken lines like the original | Lines queue instead of replacing each other; the "record" idea appears. | darkseed2, inter, script, talk | +120 -18 |
| 69 | `9a6703d0c43` | Play at most three effects at once | Effect channel limit. | events, inter, roomconfig, sound | +30 -4 |
| 70 | `b5dfe24127b` | Put the held item away when leaving a room | Held item dropped on leaving a room. *Reworked by the next commit.* | events, sound, variables | +42 -3 |
| 71 | `162830406a7` | Put the held item away like the original | When a use is finished with the item. | events, inter, inventorybox | +64 -51 |
| 72 | `044b54ac459` | Walk to an action's spot like the original | `XYRoom=` walking rules in the interpreter. Read with document 2. | events, inter, mike, saveload | +163 -27 |
| 73 | `77f910fef66` | Implement the Cursor script command | `Cursor=` puts an item on the pointer. | events, inter | +24 -4 |
| 74 | `2aa971ab0f7` | Pass clicks on to the next object like the original | An object with no matching chunk lets the click through. | events, objects | +26 -7 |
| 75 | `37f2abaeb52` | Choose the cursor from every object under the pointer | Cursor highlight considers all objects under it. | events | +7 -11 |
| 76 | `14926363e03` | Pick the inventory bar cursors like the original | Inventory bar cursors. | events, inventorybox | +42 -27 |
| 77 | `84349b87dfc` | Show ten items on the inventory bar | Ten items on the bar. | inventorybox | +30 -73 |
| 78 | `d9d20f3babb` | Cycle room colors like the original | Palette cycling configs. | graphics, roomconfig | +24 -1 |
| 79 | `50ce55cd569` | Keep the FromRoom and Speaker variables | `FromRoom` and `Speaker`. | conversationbox, events | +10 -1 |
| 80 | `cc660881618` | Place videos and color them like the original | Video position and colors, marked videos. | inter, movie | +38 -10 |
| 81 | `29e9a88336f` | Fade after a cut scene line like the original | Fade after a cut scene line. | graphics, talk | +18 -3 |
| 82 | `eed650304cd` | Redraw around moving sprites like the original | Dirty rectangle rules when sprites move. | graphics, mike, roomconfig | +109 -128 |
| 83 | `a48032606d4` | Place and size each room object on its own | Object scaling separate from Mike's. | mike, room, roomconfig | +27 -57 |
| 84 | `eb52709e6f5` | Scroll the credits and quit | Credits. | darkseed2, events, graphics, roomconfig | +93 -3 |
| 85 | `8e079bd7d90` | Dont fail on missing sound files | Missing sounds only warn. | resources, sound, talk | +20 -4 |
| 86 | `9ff79b9aa16` | Show subtitles when speech is muted | Forces subtitles when speech is muted. | options | +6 -2 |
| 87 | `0d32bd9c62e` | Use the player's Windows System font if available | Uses `vgasys.fon` if present. | conversationbox, conversationboxwindows, font | +88 -33 |
| 88 | `18dc7b7aa43` | Finish the keyboard controls | Keyboard control in conversations and elsewhere. | conversationbox, conversationboxwindows, events, inter and 1 more | +109 -20 |
| 89 | `9570e11ad75` | Ignore other keys during conversations | Follow-up to the previous one. | events | +6 -1 |
| 90 | `ccc15dbbd78` | Fix mouse clicks during subtitles and videos | Clicks during subtitles and videos. | conversationbox, conversationboxwindows, events | +87 -26 |
| 91 | `82dbe13680f` | Hide the pointer while lines are spoken | Pointer hidden while speaking. | conversationbox, cursors, events | +36 -1 |
| 92 | `8dc700cd9dd` | Show the game's messages in its language | Engine messages translated. | events, gametext | +65 -13 |
| 93 | `a28c1400bab` | Ignore room clicks while Mike is busy | Room clicks ignored while an action waits. | events, inter | +9 -12 |
| 94 | `8546b0c07a8` | Block clicks and the inventory during scripts | `SysCall`, `SysCutScene` block clicks and inventory. | events | +43 -21 |
| 95 | `0ab3ea2d621` | Open and close the inventory bar as the game does | Bar opens below y 470, closes above 380. | events | +44 -6 |
| 96 | `05fa5bc1e4c` | Stop the game while the inventory bar is open | The open bar freezes the game. | events, inventorybox, roomconfig, talk | +34 -9 |
| 97 | `242c6f146a0` | Hold the room during cut scenes and show their pictures | Cut scenes: `Picture=`, `SysCutScene`, what stands still. | darkseed2, events, graphics, inter and 2 more | +137 -37 |
| 98 | `8fa3afc867a` | Implement the Speech= script command | `Speech=`. | inter, roomconfig, saveload, script | +34 -17 |
| 99 | `5e3e19aa009` | Leave out sprites whose LoadCond fails | `LoadCond=`. | roomconfig | +20 -7 |
| 100 | `3aca4bf0117` | Try overlapping objects from the last one | Overlapping objects: last listed wins. | objects | +9 -6 |
| 101 | `66c8bccae5e` | Count the edges of object areas | Object rectangles include their edges. | objects | +6 -1 |
| 102 | `05f7d4b2b8c` | Stay put on a click with no path | No path, no movement. | mike | +6 -0 |
| 103 | `c38c34fdb2e` | List inventory items in the right order | Order of items on the bar. | inventory, inventorybox | +24 -6 |
| 104 | `7055987eb30` | Fix a crash on the videos of room 315 | Crash fix for taller video frames. | movie | +9 -5 |
| 105 | `e0b1bca067d` | Test room conditions again after loading | Removes a recheck flag; loading now counts as a variable change. | inventory, inventorybox, variables | +4 -16 |
| 106 | `6f7473e1e33` | Draw Mike over room sprites sharing his sprite | Who wins when a config draws in Mike's slot. See document 4. | mike, roomconfig | +16 -13 |
| 107 | `ae8e4cbf604` | Change room while SysCall is set | `SysCall` no longer blocks a room change. | events | +5 -3 |
| 108 | `2e17767f90a` | Add the French and Italian texts | French and Italian. | detection_tables, gametext | +44 -1 |
| 109 | `ca97332ffa1` | COMET: Add hotspots console command | `hotspots` debugger command. **The title says `COMET:` but it is a Dark Seed II change.** | console, graphics, objects | +97 -1 |

## 7. Fixes from playing, and video options (22 and 23 December)

Small, separate fixes.

| # | Commit | Title | Note | Files | +/- |
| --- | --- | --- | --- | --- | --- |
| 110 | `a0f385427e4` | Don't miss variable changes made in the same millisecond | Change counter instead of a millisecond time stamp. | variables | +10 -10 |
| 111 | `1fde09c9326` | Keep the frame of stopped shared room sprites | Shared sprite stays on the same frame when its condition fails. | roomconfig | +12 -11 |
| 112 | `9359af01ea0` | Fix conversation with Goth | `goto` without a condition takes the whole text as target. | conversation | +8 -6 |
| 113 | `8c9a49befe4` | Ignore Change= in music entries | Music entries no longer apply `Change=`. | roomconfig | +0 -1 |
| 114 | `948e9b41265` | Account for typo in "Change" script action | Reads `Chnage`. | script | +2 -1 |
| 115 | `7ab649f4a18` | Account for typo in goto= script opcode | Reads `goto` lines without `=`. | datfile | +3 -0 |
| 116 | `466d7adb92a` | restore first frame upon ending animation | A finished shared animation starts over. **A chosen difference from the original** (closet door, room 101). | roomconfig | +9 -1 |
| 117 | `522246603e0` | Hide mike on animations that end up showing him again (bow and arrow) | Configs in Mike's slots that show him again hide him first. | roomconfig | +20 -0 |
| 118 | `b5927e4e5ea` | Fix parsing conditions with runs of spaces | Runs of spaces no longer end a condition. Replaces part of `95edaec1c0a`'s parsing. | metaengine, variables | +11 -25 |
| 119 | `8440a415e49` | Add options to skip and center videos | Video skip and center options. | darkseed2, detection, detection_tables, events and 4 more | +120 -13 |
| 120 | `65b34b3ea95` | Skip the whole intro when a video is broken off | Breaking off an intro video skips the rest of the intro. | detection, detection_tables, events, inter and 2 more | +52 -10 |
| 121 | `d5406ea086b` | Set black border around small videos | Black border around centered videos. | movie | +9 -5 |
