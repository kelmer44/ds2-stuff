# Handoff: where the Dark Seed II work stands (15 December 2026)

Read this first when starting a new conversation. It says what exists, how to run it, what rules apply,
and what to do next. Keep it current: change the "Status" and "Next steps" sections when you stop.

## Rules that apply (details in `AGENTS.md` and the ScummVM `AI-GUIDELINES.md`)
- **Never commit, amend, rebase or push for Gabriel.** He commits himself. Leave changes in the working tree and say what changed.
- Claude's code is a reference implementation and is never submitted. No AI co-author lines. No AI art.
- Do not ask for screen or computer control (Gabriel works on a work machine and declined it). Use logs, files and tests.
- Original files (`ags/DARKSEED2`, `DS2/`) are evidence: never modify them. The reference game copy to play and write is `local-media/reference/C`.
- Unknown stays `unknown`. A decoded asset, a finished decompile or a passing test is not proof of fidelity.

## The engine (ScummVM)
- Worktree `~/Desktop/source/scummvm-darkseed2`, branch **`darkseed2-work`**: current upstream ScummVM master plus DrMcCoy's real Dark Seed II history
  (449 commits from his fork `github.com/DrMcCoy/scummvm`, branch `darkseed2`, authors and dates kept), each commit fixed so it compiles
  on current ScummVM, then commits by Gabriel/Claude on top (platform removal, Spanish detection, 16bpp, Indeo 3, video speed).
- Scope for now: **Windows PC versions only** (English, German, French, Spanish, English demo). Saturn, Mac and PlayStation code was removed in three
  separate commits so each can be reverted to bring a platform back.
- Other branches there (`darkseed2-engine`, `darkseed2-2011`, `darkseed2-work-attempt1..5`, `-unfixed`) are old tries; safe to delete when Gabriel wants.
  Remote `drmccoy` points to DrMcCoy's fork. Nothing is pushed.
- Build (what works): in that worktree
  `./configure --disable-all-engines --disable-discord --disable-sonivox --enable-engine=darkseed2 --enable-optimizations` then `make -j12`.
  Without `--enable-optimizations` the game is far too slow. Indeo 3 is pulled in by `engines/darkseed2/configure.engine`.
- Run on the Spanish copy: `./scummvm --add --path=~/Desktop/ags/DARKSEED2` then start target `darkseed2-win-es` (use a scratch `--config=` to keep the real one untouched).
- Lessons learned porting the 2011 code (they hit again): many 2011 calls still compile but mean something else now (for example
  `AVIDecoder(soundType)` became a frame-rate override). Compile success is not behaviour. `initGraphics` must ask for RGB565 explicitly.
  Details of the API changes: `PORT_PLAN.md` ("The reference port workspace").

## The reverse engineering (this repo, `ds2-stuff`)
- Ledger complete: 356 functions (264 understood, 92 replaced: Win16 runtime). Contracts in `re/contracts/`, layouts in `re/STRUCTS.md`,
  subsystem map in `re/SUBSYSTEMS.md`, 2011-engine verdicts in `re/COMPARISON_2011.md`. Use `re/tools/mark.py` for ledger changes (never edit the checklist by hand).
- **What is missing** is the second half of the process used for Shadow of the Comet (`~/Desktop/source/shadow-stuff`,
  see its `REVERSEENGINEERING_PROCESS.md`, `re/PORT_WORKLIST.md`, `re/TRUST_TABLE.md`, `re/port_tests/`):
  verify the understanding against the original, compare with the prior engine row by row, then fix the engine in small slices with a test per row.

### The process, mapped to this project
1. **Reachability and gaps** (Shadow Steps 35-36): which functions the Windows PC game can reach; run the reachable game logic in the emulator until none is unchecked. *Not started.*
2. **Compare the engine with the contracts, then one worklist** (Shadow `PORT_WORKLIST.md`). The first comparison by reading was on 6-14 Nov 2026 (`COMPARISON_2011.md`). **On 15 Dec 2026 it was redone as a map of every function** (`ENGINE_MAP.md`) with worklist rows `PORT_WORKLIST.md`; 76 functions are still `unknown`. *In progress.*
3. **Decisions** the worklist will need from Gabriel before the slices that depend on them (frame/game timing, 16-bit vs original palette behaviour (`PORT_PLAN.md` D1), save format).
4. **Oracles:**
   - *Unicorn* for pure routines (see below). Working.
   - *DOSBox-X + Windows 3.11* for observed behaviour. Working, see `re/reference/README.md`.
5. **Harness** (Shadow `re/port_tests/`): run the engine's own C++ against the original's results, with deliberately wrong variants that must fail. *Not started; the Unicorn side exists.*
6. **Engine slices**, one worklist row each, small, with a trust-table entry saying what the check was (vs original / vs model / by reading / judgement) and what was never run.
7. Keep a plain-language process log like Shadow's (a learner's guide). *Not started for DS2; start one if Gabriel wants it.*

## Tools that exist (all under `re/tools/`, run from there with `../.venv/bin/python`)
- `ne_segments.py`: list/dump/disassemble NE segments (selector = `0x1000 + 8*(segment-1)`; some segments are USE32).
- `ne_unicorn.py`: loads `DARK0001.EXE` in Unicorn in protected mode with Ghidra's selectors, applies relocations, names the 150 imports,
  `Machine.call_far(sel, off, pushes)`; huge blocks use consecutive selectors 8 apart. See its docstring.
- `win16_stubs.py`: stand-ins for KERNEL/DOS calls (global memory, `_l*`/`_hread`, string calls, `DOS3CALL`/int 21h find-first and DTA). Add handlers as routines need them;
  an unmodelled import stops with `ImportCalled`. Signatures: `re/win16-signatures-report.tsv`.
- `emu_glue.py` (glue block decompressor `10b8:0368` vs the Python model on all files; `--mutants`) and `emu_gfile.py` (`GFILE.HDR` loader `1028:09f6`; `--mutants`).
  Results: `re/emu_glue_result.txt`, `re/emu_gfile_result.txt`. Findings and limits are in the two contracts.
- `.venv` in `re/` (Unicorn, Capstone); create with `python3 -m venv re/.venv && re/.venv/bin/pip install unicorn capstone`.
- Reference game: double-click `DS2 Reference (DOSBox).app` (or run `re/reference/run-reference.sh`). The app is a copy of the original `Dark Seed II.app` launcher
  with only its script replaced (a freshly compiled applet did nothing on this machine). `Dark Seed II (DOSBox).app` runs the original config with its splash.

## Open questions and caveats
- Glue files: 85 compressed and 23 raw, confirmed with the original routine and the files' own directories (an earlier 88/20 was a weak test, fixed). The engine's `isCompressed()` heuristic agrees on all 108.
- The 4-byte chunked copy of the decompressor differs from a byte copy only in bytes that read not-yet-written memory; the test cannot see it (mutant "bytecopy" passes).
- DOS find-first is modelled as "file exists" only; the table the loader builds from it after the entry table was not compared.
- Unicorn tests use our Win16/DOS models, not the real Windows; compare behaviour in DOSBox-X where it matters.
- The runtime guess that `ds:2bbe` and other far-data selectors hold the values from the file image was enough for `1028:09f6`; other routines may need more of the start-up state.

## Keeping the documents current (do this with every piece of work)
- A verdict about the engine: edit the line in `re/engine_map/*.tsv`, add or change the row in `PORT_WORKLIST.md`, run
  `python3 re/tools/engine_map.py md` and `... apply` (pushes verdicts into the ledger and fills the contracts' Port field through `mark.py`; the checklist is regenerated).
  `... check -v` lists what has no verdict.
- A test against the original: add `re/tools/emu_*.py` with mutants, save the result as `re/emu_*_result.txt`, add a "Unicorn run" line to the contract,
  and set the row's evidence. Use `mark.py <addr> emu-compared` only when the **engine's own code** was compared (not just a model).
- A decision from Gabriel, or any new difference from the original: update `DEVIATIONS.md` (status, date, reason) and the worklist row in the same change. Never implement a deviation whose entry is not `chosen`.
- A subsystem finding in plain words: update the table "Where the ScummVM engine stands" in `SUBSYSTEMS.md` (and the section it points to).
- Before you stop: update **Status** and **Next steps** below.

## Status (15 Dec 2026, end of day)
- **Comparison complete** (by reading, plus tests/scans named in each row): all 264 non-runtime functions have a verdict: matches 73, differs 41, missing 9, replaced 81, notneeded 60 (22 Dec), **unknown 0** (16 Dec). Dead code was proven with `tools/ne_xrefs.py` (searches every relocation of the executable for references to an address).
- `PORT_WORKLIST.md`: 62 rows (P001-P060, D-TIMING, D-FONT) with a size table at the top (S/M/L estimates). Reviewed and cleaned 15 Dec: P014 merged into P046, P036/P031/P028 split into smaller rows (P050-P058), every differs/missing function points to a row (checked by script). Gabriel asked for the full comparison and worklist before more engine work: **do not implement further rows until he says so.**
- Engine reference fixes already in the `scummvm-darkseed2` branch, committed (P044 `parsePackedIntLine` one-based only for `Sequence=`; P045 `parseArea` accepts commas). They build; not run in the game.
- Tests that run the original: `emu_glue.py`, `emu_gfile.py`, `emu_engine_glue.py`, `emu_variables.py`, `emu_numlist.py` (P044). Data scans (room/object text is in `gl00_scr.000`, stored raw; conversation `.TXT` files in glue 88): `tokenizer_chars.py`, `conv_levels.py`, `conv_order.py`, `text_lines.py`, `numlist_lines.py`. Beware: some glue files are raw, check `emu_glue.engine_is_compressed` before decompressing.
- Ledger/checklist regenerated with `engine_map.py apply`.

## Reachability and trace-compare (16 Dec 2026)
- **Reachability done:** 298 functions reachable, 58 dead; one oracle class per function in `re/oracles.tsv`, explained in `re/REACHABILITY.md` (only 23 reachable functions have a run oracle so far). Tools: `reachability.py`, `emu_coverage.py`, `oracle_map.py`.
- **Dead-code findings applied to the worklist (16 Dec):** 20 functions with no static reference are now `notneeded`; P048, D-FONT, P053 and P043 rewritten; new P060 (subtitles may be off by default, unconfirmed). Engine map: matches 29, differs 76, missing 23, replaced 81, notneeded 55, unknown 0. See `re/REACHABILITY.md`.
- **Trace-compare:** `re/tools/headless.py` runs the original from its entry point through the whole opening conversation (title, new game, intro videos, room 101, `--choose N`). State after the opening talk matches a DOSBox-X save (`save_compare.py`; not timing, pixels or sound). The scripted exit to the kitchen matches too; walk, look and use (`--do`) are not compared yet. Details in `re/TRACE_COMPARE.md`.

## Harness handoff (16 Dec 2026)
Written by the conversation that built the harness; the decisions conversation owns it from here. Nothing is committed
(`git status` shows the tools and notes below as modified or untracked).

**What works, and how to run it** (from `re/`, `.venv/bin/python tools/...`):
- `headless.py --ticks N --click 40:315:225 --choose ... --do go:X:Y` : the original from its entry point. `--click` is at a
  timer tick (40:315:225 is "Nueva Partida"); `--choose N` picks the N-th line (all first: 18 choices); `--do go|use|look`
  waits for the game to be still, then clicks; `-v` logs. Output in `captures/headless/` (`screen.png`,
  `checkpoints.json` with every variable by name, `executed.json`). About 45 s for the opening talk plus a few actions.
- `save_compare.py SAVE <headless arguments>` : diff a `DS2SGnn.SAV` with the run; `SysRandom*` listed, not counted.
  The exact commands that match the two saves are in `TRACE_COMPARE.md`.
- `conv_solve.py SAVE` : the `--choose` route that produces a save's used-lines record (CONV0001 only).
- `enter_rooms.py p059 | ROOM ...` : after the talk, change rooms with the game's own routines; prints Mike's position and
  the objects' disabled words.
- Also here, older: `reachability.py`, `emu_coverage.py`, `oracle_map.py`.
- Local, ignored by git: `captures/calibration/DS2SG01.SAV` (after the talk), `DS2SG02.SAV` (kitchen), `DARKSEED.INI`.
  The originals are in `DS2/C/DARKSEED/`. The harness reads its INI from `local-media/reference/C/`, not from `DS2/`.

**Recent changes, none half done:** `AllocSelector` tiling and `MoveWindow` positions (both model faults, fixed);
`--do` and checkpoints; the three scripts above (`enter_rooms.py` and `conv_solve.py` were tidied from scratch copies and
rerun); variable name table corrected to `10e0:05f0` in `STRUCTS.md` and four contracts; `1018_05c0`/`09ce` open
questions closed; run results added to worklist rows P003, P047, P054, P059.
**Still not done:** the `WinGStretchBlt` to `WinGBitBlt` correction in contracts, `SUBSYSTEMS.md` and `STRUCTS.md`.

**Known faults of the Windows stand-in:**
- `FreeSelector` does nothing, so a long run runs out of selectors (seen loading room 906 after ~75 rooms).
- Loading room 310 stops with `int 0dh` (protection fault); room 592 did too in a chain entering it from 803, though it
  loaded with `FromRoom` 0. Neither is explained; either could be a model fault that matters elsewhere.
- No GDI text (`DrawText` and colours only counted), no owner-drawn list, no hover or scroll in the conversation window,
  no click-to-skip. What real Windows shows after the all-black palette clear is unknown.
- Imports without a handler return a default; each run prints them.

**Unverified assumptions:** video length = AVI header; MCI music never ends; `WaveMixPlay` does nothing and no
sound-finished message (0x3bd) is ever sent, so speech length in the model has not been compared with the game;
message order and timer delivery; `SetTimer` below 55 ms runs every 55 ms; message boxes answer yes or OK; fixed date;
a conversation choice is sent after 12 ticks; "idle" for `--do` is 36 still ticks with a list of flags we chose
(`busy()`); window positions come only from `MoveWindow`; selector tiling taken from Windows/Wine behaviour.
None of timing, pixels, sound or message order has been compared with real Windows.

**Intended next steps (ideas, untried):**
1. Calibrate walking. A walk ends on a grid point, not the clicked pixel, so a hand click near a cell centre in DOSBox-X
   should land the same: e.g. load the slot 2 save, one walk click near 320,340, save; expected Mike 325,335. Script
   destinations (look/use) can be calibrated the same way with less care.
2. Diff tool: `checkpoints.json` (mode, position, facing, cursor, speed, variables by name) is the common format; have the
   engine side produce the same and reuse the comparison in `save_compare.py`. Add the conversation records.
3. Engine state without hooks: parse ScummVM saves made at checkpoints (which fields they hold: not checked); input by
   event recorder (not checked), else a driver outside the engine tree.
4. Expect many differences at first (values are 8-bit in the engine, P006-P009): tie each to a worklist row.
5. Wrong variant: choose an error that changes a checkpoint. A wrong **step length would not show** in end-of-action
   states, because a walk ends on its target either way; that needs per-game-step sampling (not built), or use a wrong
   grid rounding or variable operator instead.
6. P060 (subtitles off by default?) looks testable by logging `DrawText` text and length in the headless run.

**Scratch, processes, open requests:** nothing else worth keeping (the rest were one-off probes). No background process
of this conversation is running. Nothing asked of Gabriel is pending.

**Engine side (16 Dec, `re/harness/`):** `re/tools/trace_compare.py` compares it with the headless original on two sessions; two wrong variants are caught (`TRACE_COMPARE.md`). P062-P064 settled. Next: more sessions, then wait for the go-ahead for engine slices.

## Next steps (in this order; phases A to D are in `MASTER_PLAN.md`)
**Engine slices started 16 Dec (Gabriel).** P063 (`LastAction`) is fixed and committed; three `trace_compare.py` sessions (`opening`, `room101`, `kitchen`) pass. Saving and loading (save version now 2), the title screen cursor and `SysCutScene` are not checked. P047 (walk on a bare-floor click) is done and committed. P061 (8-bit screen, with the dimming table of P038) is done and committed: state sessions pass and the backgrounds match the headless original pixel for pixel; the cursor picture, windowed videos and loading a save are not checked. P065 (Mike not drawn after entering a room) is fixed and committed.

0. **Phase A decisions are done** (step 2). Now **Phase B: trace-compare harness** (same scripted session in the headless original and in the engine, diff game state at checkpoints, with a wrong variant that must fail). Gabriel, 16 Dec: no test of every function up front; each engine slice gets its own test as it is built (`MASTER_PLAN.md` Phase C). P003, P013, P047, P054 and P059 were settled by reading on 16 Dec (P003: keep failing at start); P047 and P059 are good first harness checks. Then finish **Phase C** oracles. **Phase D, engine slices, started 16 Dec** (palette effects can follow now that P061 is in). Pending note fix: the import listed as `WinGStretchBlt` is the 8-argument `WinGBitBlt` (found by the headless run); contracts and `STRUCTS.md` not yet updated.
1. Open edges of P042: mirror modes 2 and 3 (one column differs in 2 of 4 cases), pictures whose rows have a left skip. `emu_scale.py` (harness fixed 15 Dec: the game's pictures store each row as skip count, length and pixels, not as plain padded rows).
2. **Decisions:** V1 chosen 16 Dec: 8-bit screen (P061); video frames are reduced to the palette. V5 (ScummVM settings; option mapping still to check) and V6 (ScummVM saves; import optional) chosen 16 Dec. P039 decided 16 Dec: ScummVM's screens. Settled (see `DEVIATIONS.md`: D-TIMING 12 steps per second, P001 skip missing sounds, P027 no lightening, P041 all keys but F1, P049 in, D-FONT keep ScummVM font plus subtitle shadow). P002 (keep loose-file override), P004 and P029 accepted 16 Dec; P012 becomes a warning. P030 and P058 confirmed on the original code (`emu_conv.py`). Still open: the Windows font question at the end (MASTER_PLAN Phase E).
3. Cheap tests against the original that would turn readings into evidence: name lookup (`1088:04c8/051c`), scale formula (P016/P017), facing and step length (P021), speech-variable end value (P031: 2 versus the engine's 0), reference-runtime check of conversation revisit state (P028) and a few real clicks (P036/P047).
4. Engine slices from the worklist, small first (needs-change S rows), reference code only; Gabriel commits.
5. Process log in plain words if Gabriel wants one.

**17 Dec: checks that do not rely on watching the game.** `harness/check.sh` runs every session through the state compare (`tools/trace_compare.py`) and the channels compare (`tools/channels.py`: subtitles, sounds, music, movies; known differences in `harness/channels_known.txt`). Screen recording on both sides: `tools/film_orig.py`, `DS2_FILM=dir` in the harness, `tools/film_sheet.py` (by eye so far, P069). Run `check.sh` before every commit. See `TRACE_COMPARE.md`.

**17 Dec: frames compare.** `tools/frames_compare.py SESSION` compares the screen of both sides at every checkpoint (settled picture, animated parts and Mike's scaling sorted out; `harness/frames_known.txt`); `harness/check.sh` now runs it too. Next step of P069: a sweep over many rooms (enter each room on both sides, compare the settled first picture). See `TRACE_COMPARE.md`.

**18 Dec: the gate saves the original's results.** `harness/check.sh` keeps them in `analysis/orig-cache/` (named by a hash of the session and of the tools that produce them) and reads them on the next run: about 4 minutes instead of 23. `DS2_FRESH=1` runs the original again. Details in `re/TRACE_COMPARE.md`, "Saved original results in the gate".

**23 Dec: full playthrough.** `tools/playthrough.py` plays the engine from a new game to the end credits (about 3 minutes); it is not part of `check.sh`. See `harness/PLAYTHROUGH.md`.
