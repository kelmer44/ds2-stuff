# Dark Seed II: deviations from the original

Goal: behave like the original Spanish Windows 3.x build (`DARK0001.EXE`, our SHA-256) except where
Gabriel decides otherwise. This file lists every place the engine does or may differ, so nothing
deviates by accident. Worklist row ids (`P0xx`, `D-*`) refer to [re/PORT_WORKLIST.md](re/PORT_WORKLIST.md).

Status values:
- **forced**: the ScummVM platform cannot or should not do what the original does.
- **chosen**: Gabriel decided to deviate (date and reason recorded).
- **undecided**: needs Gabriel's decision. Until then the engine's current behaviour is *not* approved.
- **open**: not a choice; an unfixed difference that the worklist will close.

Rule: a difference with no entry here is a bug. Add the entry in the same change that introduces it.

## Platform (forced unless noted)

| Id | Original | Engine | Status | Notes |
|---|---|---|---|---|
| V1 | 8-bit WinG bitmap with a 256-colour palette; fades, pause dimming and colour cycling are palette tricks | 8-bit (CLUT8) palette screen like the original (P061, reference engine, 16 Dec). Full-screen 8-bit videos show their own colours; smaller and true-colour videos are reduced to the current palette. Fades, pause dimming and colour cycling are still missing (P023, P024, P025) | chosen | Gabriel, 16 Dec 2026: switch to 8-bit (replaces the plan's D1 recommendation). Cost accepted: a later Saturn port needs its true-colour pictures reduced or a 16-bit path. Indeo 3 video (16 or 32-bit only in ScummVM): **reduce each frame to the current palette in the engine**; the screen stays 8-bit (Gabriel, 16 Dec; replaces the same day's switch-formats choice). Deviation: some video colour is lost. Confirmed by Gabriel (16 Dec) after seeing a `CUTSCN08` comparison: keep 256 colours, no true-colour switch for videos. The original gives the game's palette to `CUTSCN04/06/08/11` (and `T0703`); the other Indeo videos are left to the video player's own colours (contract `1058_01e0`). Whether Windows dithered is not checked. |
| V2 | MCIAVI plays the cutscenes | ScummVM AVI decoder with Indeo 3 | forced | Video skip rules (`1048:24ee`) and the frame timing must still match. |
| V3 | MCISEQ plays the MIDI | ScummVM MIDI driver | forced | Selection, loop points and start/stop/wait timing must match; the sound of the synth differs. |
| V4 | WAVMIX16 mixes speech and effects | ScummVM mixer | forced | Start, stop and completion timing must match. |
| V5 | `DARKSEED.INI` options | ScummVM settings (D3) | chosen | Gabriel, 16 Dec 2026. Still to check: each option has an equivalent; any without one comes back to Gabriel. |
| V6 | Original saves `DS2SGnn.SAV` | ScummVM save format (D2); original saves do not load | chosen | Gabriel, 16 Dec 2026. Importing old saves stays an optional late step (P040, not decided). Save contents must cover the whole recovered state (P058 interacts). |
| V7 | Windows 3.x window, system palette takeover, message boxes | ScummVM window, `error()`/`warning()` | forced | |

## Decisions made by Gabriel

| Id | Decision | Date | Original | Engine (after the change) | Reason and notes |
|---|---|---|---|---|---|
| D-TIMING / P022 | **12 game steps per second** (about 83 ms) | 15 Dec 2026 | 1000 / `DS:0046` ms; default 12 per second; F11 cycles 5, 24 and 15. On Windows 95 the 83 ms timer may only run near 9 per second | 12 per second fixed (replaces the 100 ms step); the speed setting is not offered (see P041) | The developers' intended pace: the stored default is 12 and the Windows 95 timer request is 1000 / 12. Not measured in DOSBox-X; the Windows 95 effective rate (maybe 9 per second) is a hypothesis. Not a deviation from the original's default, a deviation from its speed setting and its possible Windows 95 slowness. Implementation: P022 |
| P001 | **Skip missing sounds only** | 15 Dec 2026 | A missing resource shows a message box and the game continues with a null result (silent for six-letter names ending `wav`) | A missing `.wav` logs a warning and is skipped; any other missing resource ends the game with `error()` | Callers of the engine may not handle a null result, so only the sound case is relaxed. No resource referenced by the room and object data is missing in the Spanish copy (scan of about 2,800 references), so this only matters for damaged or other-language installs. Deviation: no message box, other resources still end the game. Implementation: P001 |
| P041 | **Keys: all original keys except F1** (supersedes the earlier Space-only choice of the same day) | 15 Dec 2026 | Arrows, number pad and I/K/J/L move the pointer (step 2 growing to 10); Space cycles the cursor mode; Enter ends a subtitle or cut-scene wait; D and M toggle sound and music; P pauses (halves the palette, writes "Pausa Juego"); F1 help (`DSII.HLP`); F2 play settings; F6 new game; F7 load; F8 save; F9 centred picture (`BOSSKEY.BMP`); F11 cycles speed 5, 24, 15; A about box; Esc asks to quit | The same keys as rebindable ScummVM keymap actions, using ScummVM's dialogs for settings, load, save and About; F5 stays as ScummVM's own menu key; Esc asks whether to quit; the right mouse button ends a talk (as in the original) | **Chosen deviation: no F1 help.** `DSII.HLP` is a WinHelp file and ScummVM cannot open it; a text version could be added later (not chosen). Temporary deviation until P024/P025 (palette effects) exist: P pauses the engine without the halved palette. Keys are rebindable and the pointer keys use ScummVM's pointer warp. Gabriel asked on 15 Dec 2026 why not all keys; the answer was no real obstacle. Implementation: P041. **18 Dec: first part in the reference engine (committed):** pointer keys, Enter, Space, D, M, P, F7, F8 as keymap actions; D and M mute through ScummVM's settings without the original's message box ("Sin Sonido Digital" and the like), which is a deviation not yet decided; Enter does not end a cut-scene wait. **19 Dec: second part in the reference engine (committed):** F2, A, Esc, F9 and F11 as keymap actions; Esc asks two questions instead of the original's one with three answers (quit? then save first?), the engine's Esc no longer ends a talk (the right button does, as in the original), F11 is not saved between runs; **20 Dec: F6 (new game) in the reference engine (committed):** the question is a ScummVM window in English (the original's is Spanish) and the original's own cursor change to the wait cursor is not copied |
| P027 | **Do not offer the palette lightening** | 16 Dec 2026 | Command-line switch `/p1` (`DS:0062` = 1): every colour component becomes `c + ((255 - c) >> 3)` when a palette is built | Not offered | Chosen deviation: no `/p1` equivalent. The default picture is identical to the original's default. |
| P039 | **ScummVM's screens for menus and dialogs** | 16 Dec 2026 | Windows dialog boxes: the button strip at the top of the screen (`DS2POPUP`), load, save, play settings, about and others | ScummVM's menu, save/load and options screens; no top strip | Chosen deviation: the original's dialogs are not imitated. Nothing to implement beyond P041's keys and P060's setting. |
| D-FONT / P048 | **Keep ScummVM's font; add the subtitle shadow** | 16 Dec 2026 | Windows System font; subtitles white with a one-pixel black drop shadow; conversation lines white (selected) and RGB 238, 165, 125 | ScummVM's built-in `helvB12` (`kBigGUIFont`); shadow added; conversation colours already match to within rounding | Chosen deviation: letter shapes, widths and therefore line breaks differ from the original. Windows fonts cannot be bundled and reading a player's own file was not chosen. **To revisit at the end** (Gabriel, 16 Dec): whether to support the player's Windows font file. The pause message (P024, 16 Dec, chosen by Gabriel after the stretched bitmap font looked bad) uses ScummVM's Liberation Sans at the original's size in place of Arial; without FreeType or `fonts.dat` it falls back to the small bitmap font. |

## Decisions waiting for Gabriel

None (16 Dec 2026).

## Accepted differences

Worklist rows marked `accepted` where the engine differs on purpose or harmlessly. All approved by Gabriel.

| Id | Difference | Why it is acceptable | Status |
|---|---|---|---|
| P002 | A plain disk file with a resource's name overrides the packed data, so loose patch files work. The original reads plain files only before the index is loaded | Wanted by Gabriel for possible patches (none known); no such file exists in the Spanish copy. Already what the engine does | chosen 16 Dec 2026 (by Gabriel) |
| P004 | The engine decodes a glue file on first request and frees all decoded glue files at each room change; the original decodes per room | Same data, a little more decoding work; decompression itself was run against the original on all 85 compressed files | chosen 16 Dec 2026 (accepted by Gabriel) |
| P012 | A `COND=` directly followed by another `COND=`: the original shows a message box; the engine is to log a warning and go on to the next chunk | A warning is enough for a script error | chosen 16 Dec 2026 (by Gabriel); warning still to be added |
| P028 | Conversation entry flags: a destroyed entry came back when unhidden, a persist entry was hidden after being picked, and an entry without a goto ended the conversation. Fixed in the reference engine 21 Dec (committed), equal to the original's dialog in 10 runs; saves from before do not load (save version 3) | Fixed (status: open until confirmed in play) |
| P058 | A conversation started again offered the choices already used. The original remembers each conversation's entry flags between talks; the engine now does too (reference engine 21 Dec, committed), equal to the original in 10 two-talk runs; saves from before do not load (save version 4) | Fixed (status: open until confirmed in play) |
| P053 | The held item: the engine kept it after use, undid it on a right click and ignored bar clicks while holding. Now as the original (reference engine 22 Dec, not committed); checked in the engine only | Fixed (status: open until committed) |
| P051 | A room change kept the item in the cursor and cut off a spoken line. Now as the original (reference engine 22 Dec, committed). The engine still waits for `SysCall` to be 0, which the original's routine does not test | Fixed (status: open until confirmed in play) |
| P032 | Effects could pile up without limit; the original plays at most three plain effects at once. Fixed in the reference engine 22 Dec (committed). The original's cache of `SE` effects is not ported (no audible difference) | Fixed (status: open until confirmed in play) |
| P031 | Spoken lines cut each other off, and an effect with a speech variable was released about 5 s early. Lines now wait their turn as in the original (reference engine 22 Dec, committed). The queue is not saved with the game | Fixed (status: open until confirmed in play) |
| P050, P052 | Speech variable states and subtitle hold: the engine never set 2, had no one-second minimum and defaulted to 3.9 s. Fixed in the reference engine 22 Dec (committed) | Fixed (status: open until confirmed in play) |
| P052 (read speed) | The original offers four read speeds (1, 4.5, 10, 100 s after the sound); the engine uses ScummVM's subtitle speed slider, default 4.5 s, and its lowest setting waits for a click | Undecided (status: open) |
| P003 | A listed data file is missing: the original starts and fails only when something in it is needed; the engine refuses to start | Better to find a broken install at once; all files are present in the Spanish copy | chosen 16 Dec 2026 (by Gabriel) |
| P029 | The engine has no postfix expression evaluator for conversation conditions and assigns | All 306 conditions and 318 assigns in the 51 conversation files are a plain name or number; breaks other data (mods, other language builds not checked) | chosen 16 Dec 2026 (accepted by Gabriel) |

## Open differences (to be fixed, not chosen)

Everything the worklist marks `needs-change` or `missing` is an open difference. P030 and P058 were run on
the original's code on 16 Dec (`re/tools/emu_conv.py`, headless stand-in for Windows).

| Id | Difference | Check |
|---|---|---|
| P062 | `FromRoom` and `Speaker` are not kept as variables in the engine (no script condition was found that reads them) | To be fixed |
| P065 | Mike is not drawn after entering a room until they move or turn; the original draws them (screen comparison, 16 Dec) | Fixed in the reference engine, 16 Dec (committed) |
| P066 | Subtitles are drawn in the top-left corner; the original centres a 300-wide box, near the bottom or near the top depending on where Mike stands (disassembly, 16 Dec) | Fixed in the reference engine, 16 Dec (committed) |
| P067 | German and French versions would show the English pause message; their own wording is not known until their executables are available (16 Dec) | To be fixed (status: open) |
| P023 | Fade to black: its speed in the original is not measured (the engine takes about half a second), and the fade when a `SysCutScene` wait ends is not done | To be fixed (status: open) |
| P063 | The original holds back the repeated click while `SysCutScene` is set; the engine does not look at it (no engine code sets it back to 0). The rest of `LastAction` was fixed in the reference engine on 16 Dec | To be fixed (status: open) |
| P047 | After an exit has run and while Mike is still leaving, the original lets a floor click cancel the room change (`GoingOut` set to 0); the engine ignores floor clicks while a room change or a script is pending (by reading, not run) | To be fixed (status: open) |
| P019 | Fixed in the reference engine, 17 Dec (committed): a walk from a bare floor click ends on the middle of the target cell, a walk to a spot ends on the exact pixel, as the original does. The walk that a room's entry section starts ends on the middle of its last grid cell, as the original's does (fixed 17 Dec, committed; kitchen and room101 walk compares equal) | Fixed (committed 17 Dec) |
| P019 | A target in a floor region the start can't reach gives no path in the engine (Mike stays); the original reads outside its tables there (unknown result) | Chosen: none needed (status: forced) |
| P020 | `SysMapBlock` is not supported yet: the path finder treats every cell above 0 as floor | To be fixed (status: open) |
| P019 | After the `room101` session's last walk the engine draws Mike in a mid-step pose where the original draws them standing (screen comparison, 16 Dec; cause not looked at; the path search is now the original's, so check again after this is committed) | Fixed by P070 (committed 17 Dec) |
| P068 | Room sprites: configs with the same `SpriteIDX` share one sprite and a shared sprite keeps its last picture when the condition turns false. Fixed in the reference engine, 17 Dec (committed): both people now stay on screen in the opening talk | Fixed (committed 17 Dec) |
| P068 | A sprite config that stopped starts again from frame 0 in the engine; the original keeps its frame counter (resets it only for a config with its own sprite). Old saves hold sprite index 0 for configs without one | To be looked at (status: open) |
| P070 | Mike kept the last walking frame (one step behind) when a walk ended. Fixed in the reference engine, 17 Dec (committed): the standing picture is drawn on arrival | Fixed (committed 17 Dec) |
| P021 | Mike's step length, angle, facing and walking picture follow the original. Fixed in the reference engine, 17 Dec (committed): no turning animation (the original has none), steps along the true angle, step length by depth | Fixed (committed 17 Dec) |
| P021 | A room with no scale range: the engine steps 14 pixels, the original divides by zero; a script that sets Mike's position does not set the walk target (not read in the original); saves from the middle of a walk resume from where Mike stands | To be looked at (status: open) |
| P071 | Conversation subtitles: fixed in the reference engine, 17 Dec (committed): `Name :` and a line break, the language table's placeholder for an unnamed speaker (`AUNQUE` Spanish, `THOUGHT` English), a fixed `Mike` for the player. Unnamed-speaker case not exercised by any session; the wording of the German and French versions is not known (P067) | Fixed (committed 17 Dec) |
| P074 | The mouse cursor had a black border (the transparency mask was not applied). Fixed in the reference engine, 17 Dec (committed); the cursors with the inverting white of a Windows mask are drawn opaque, not inverted | Fixed (committed 17 Dec) |
| P018 | Depth: Mike is drawn in front of props that are nearer the screen (seen in play, 17 Dec). The room 101 case was P046 (below). Tie order inside one list now follows the original's selection sort (18 Dec, not committed; reading only, no session has equal heights). Still open: P015 (anchor against feet) and the `+0x12` threshold rule | Partly fixed (status: open) |
| P015 | Sprite placement: the first two placement words of a sprite are the offset from its anchor to its top-left corner; the engine used their absolute values clamped to the picture size. Fixed in the reference engine 18 Dec (committed), checked on rooms 202 and 203 against the original | Fixed (status: open until confirmed in play) |
| P046 | Sprites on draw list 1 (`Status=` 4th number not 0, e.g. the chair in room 101) were layered by height like all others; the original always draws them over list 0, Mike included. Fixed in the reference engine, 17 Dec (committed) | Fixed in the reference engine (status: open until committed) |
| P072 | The ambient sound effects of the rooms above 600 (random `SE130` to `SE138` every 12 to 14 s while no movie plays) were missing, the intro sounds with them. Fixed in the reference engine, 17 Dec (committed). The timer is not saved with a game | Fixed (committed 17 Dec) |
| P073 | A room's music was re-picked on every tick, so the room's default music replaced a script's (`MM001` after the kitchen's `MM008`). Fixed in the reference engine, 17 Dec (committed): the music is picked when the room is entered, the first entry with true conditions | Fixed (committed 17 Dec) |
| P075 | Mike disappeared when `ShowMike` became 0 (the dialog options); the original keeps his last picture and only `EraseMike` removes it. Fixed in the reference engine, 17 Dec (committed) | Fixed (committed 17 Dec) |
| P075 | A room config sprite drawn on a player sprite while Mike is shown: the original shows Mike's picture, the engine draws both | To be looked at (status: open) |
| P076 | Five to eight pixels in the last row at the bottom left of rooms 101 and 104 differ from the headless original's screen: they hold two colour-table entries of the backdrop file. Cause narrowed (19 Dec), not settled: a real screenshot of the original would tell whether the real game does it or only the emulation | Unknown (status: open) |
| P042 | Mike and other scaled pictures were sampled differently from the original (a speckled difference all over Mike). Fixed in the reference engine, 18 Dec (committed): size and pixels equal the original's scaler in 342 of 342 tests, and on screen. Open: the original's mirrored rightmost column in 3 of 12 test cases | Fixed in the reference engine (status: open until committed) |
| P079 | Text lost the tails of g, q, p, y: the font draws below the height it reports and the engine sized text from that height (seen by Gabriel in subtitles and conversation choices, 17 Dec). Fixed in the reference engine (committed); lines are about 3 pixels taller | Fixed in the reference engine (status: open until committed) |
| P080 | The conversation list scrolled by text line and had nothing selected until the mouse was over a line; the original scrolls by choice, always has one choice selected and shows a choice only if 8 pixels of it fit. Done in the reference engine, 17 Dec (not committed; Gabriel confirmed it looks right in play). The list is also empty while a choice is spoken now (committed). Still different: the keys, the unselected marker's height, arrows on release, line height | Fixed in the reference engine (status: open until committed); the listed differences are open |
| P081 | `ChangeAt` did nothing: a script stub that warned (rooms 807, 808) and a stored string on sprites (room 706's crossbow pick-up). Fixed in the reference engine, 18 Dec (committed). Open: not compared with the original in room 706 (headless limit); the three variables the original applies at entry before the rest of `Change=` | Fixed in the reference engine (status: open until committed); the listed differences are open |
| P082 | Entering room 706 made the engine warn about 30 times that all sound channels were occupied. Cause: sprite sound effects replayed on every step. Fixed in the reference engine, 18 Dec (committed), with P083 | Fixed in the reference engine (status: open until committed) |
| P083 | Room sprites were animated differently: no hold count, no random window, every sequence looped. Fixed in the reference engine, 18 Dec (committed): sprites now step like the original and cycle the same way on screen (`anim_compare.py`). Open: `ChangeAt` (P081); `Speech=`; the `LoopCond=` of one sprite; the engine's `- 1` on an effect's frame number is unchecked; older saves do not load (new hold counter) | Fixed in the reference engine (status: open until committed); the listed differences are open |
| P026 | The mirror section was parsed but never drawn: Mike's reflection was missing in the six rooms with a mirror. Fixed in the reference engine 18 Dec (committed), checked in room 601 against the original; the other mirror rooms are not compared | Fixed (status: open until confirmed in play) |
| P084 | After a room change Mike kept the old room's size until he moved (seen in room 506, about 10% too small). Fixed in the reference engine 18 Dec (committed), room 506 checked against the original | Fixed (status: open until confirmed in play) |
| P006-P009 | Variable conditions and changes did not follow the original's operators, value width or unknown-name rule (`*`, `+`, `@` were guesses, `-` `^` `/` missing, values were bytes). Fixed in the reference engine 21 Dec (committed), equal to the original's term code on 351 cases; saves from before do not load (save version 2) | Fixed (status: open until confirmed in play) |
| P010, P011 | Unknown keys in script and room files made the engine refuse the file, and `Chnage=` in `OBJ_0307.DAT` was treated as `Change=`. The original skips such lines. Fixed in the reference engine 21 Dec (committed): a warning, then the line is skipped | Fixed (status: open until confirmed in play) |
| P012 | A condition with no action before the next condition: the original shows a message box, the engine started the next chunk silently. Now a warning (your 16 Dec choice), reference engine 21 Dec (committed) | Fixed (status: open until confirmed in play) |
| P020 | The path search ignored `SysMapBlock`, so closable parts of the floor (value 1 in the walk map) never closed. Fixed in the reference engine 20 Dec (committed), checked against the original's path function in 80 cases | Fixed (status: open until confirmed in play) |
| P033 (part) | `SysMapBlock` kept the previous room's value on entering a room (the original sets it to 0 at the room start). Fixed in the reference engine 19 Dec (committed), checked on room 506 against the original | Fixed (status: open until confirmed in play) |
| P022 | The game step was a 100 ms timer for Mike and another for the room sprites; the original has one tick. Fixed in the reference engine, 18 Dec (not committed): one clock, 12 steps per second as decided in D-TIMING; measured 12.02 per second | Fixed in the reference engine (status: open until committed) |
| P078 | Rooms 601 and 602 did not load: the entry section came after the sprite section in their file and the parser rejected it. Fixed in the reference engine, 17 Dec (not committed) | Fixed in the reference engine (status: open until committed) |
| P077 | A `Sequence=` frame below 0 (a blank picture) kept the previous frame on screen (the sheriff left a sliver in the doorway). Fixed in the reference engine, 17 Dec (committed) | Fixed (committed 17 Dec) |
| P073 | The engine applies a music entry's `Change=` lines when the entry starts; the original's loop was not seen applying them (no room file has one that was checked) | To be looked at (status: open) |
| P030 | CONV0032 `.<tab><tab>message = DAR018`: the original loads that entry with no reply; the engine's `.` workaround shows it | Done: none needed |
| P060 | With sound or speech off the original forces text-only subtitles; the engine shows nothing if subtitles are also off (the normal default, audio only with subtitles off, agrees) | None; to be fixed (status: open) |
| P058 | A repeated conversation: the original keeps used choices hidden and unhidden ones shown; the engine starts from the initial flags | Done: none needed |

The 80 "differs" and 26 "missing" function verdicts are listed in
[re/PORT_WORKLIST.md](re/PORT_WORKLIST.md); this file does not repeat them.

## Out of scope (not deviations)

Saturn, Mac, PlayStation and other-language builds are outside the goal for now. The engine's
detection and tables for the Windows English, German, French, Spanish and demo builds exist, but only
the Spanish copy is verified.

## How to use this file

1. Before changing engine behaviour away from the original, add a row here.
2. When Gabriel decides, change the status to **chosen**, add the date and the reason, and update the
   worklist row.
3. Review the **undecided** rows before declaring any cluster `original-compared`.
