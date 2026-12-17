# Dark Seed II: master plan

Created 6 November 2026, rewritten 15 December 2026. Owner: Gabriel. Claude does analysis and reverse
engineering; Gabriel rewrites everything he keeps. This plan covers the analysis and the reference
engine built on the way. It does not cover submission.

## Goal

A complete ScummVM engine for the Spanish Windows 3.x build of Dark Seed II (`DARK0001.EXE`) that
behaves **as close to the original as possible, except where Gabriel chooses to deviate**. Every
deviation, chosen or forced, is recorded in [DEVIATIONS.md](DEVIATIONS.md). A difference with no entry
there is a bug.

Scope for now: Windows PC versions only (Spanish verified; English, German, French and the demo are
detected but unverified). Saturn, Mac and PlayStation are out of scope.

## Rules (from the ScummVM `AI-GUIDELINES.md`)

- Anything Claude writes is a **reference implementation** and is never submitted. Gabriel rewrites the
  engine himself on a separate branch, as if the reference were the original source.
- Claude is never author or co-author. No `Co-Authored-By` lines, no AI-written commit or PR messages
  for the submitted branch. The final PR discloses the AI assistance. Claude does not commit for Gabriel.
- No AI-generated art or media. ScummVM formatting, naming and short-comment conventions apply.
  Executable addresses and RE provenance stay in the notes, not in source comments.
- DrMcCoy's 2011 code is GPLv2-or-later: keep his credit where code is carried over.
- Original files (`ags/DARKSEED2`, `DS2/`) are evidence and stay unmodified.
- Unknown stays unknown. A decoded asset, a finished decompile or a passing test is not proof of fidelity.

## How we establish fidelity

Evidence levels, weakest to strongest. A claim must say which level it rests on.

1. **Reading**: contract written from the decompile and assembly.
2. **Data scan**: the claim holds on every file of the corpus.
3. **Model test**: a Python model agrees with the original routine run in Unicorn.
4. **Original run**: the engine's own code (or the original routine) is compared with the original's
   results, with deliberately wrong variants that must fail.
5. **Observed behaviour**: the same input in the original (DOSBox-X) and in the engine gives the same
   state and picture at checkpoints.

Levels 1 and 2 do not count as "matches the original" for anything a player can see (timing, draw
order, palette, walking, speech). Those need level 4 or 5.

## What we have

| Item | Where |
|---|---|
| Game data (490 MB, Spanish) | `~/Desktop/ags/DARKSEED2` (108 glue archives, `GFILE.HDR`, `DS2RUN.HDR`, AVIs, MIDI, `DARK0001.EXE`) |
| Executable | `DARK0001.EXE`, 16-bit NE (Windows 3.x), 356 functions, 28 code segments; segments `10b8` and `10c8` are USE32 |
| Reverse engineering | `re/`: ledger (`ledger.json`), 356 contracts, `STRUCTS.md`, `SUBSYSTEMS.md`, `COMPARISON_2011.md`, `ENGINE_MAP.md`, `PORT_WORKLIST.md`, tools in `re/tools/` |
| Oracles | Unicorn harness (`ne_unicorn.py`, `win16_stubs.py`, `emu_*.py`); reference game in DOSBox-X with Windows 3.11 (`re/reference/`) |
| Engine | worktree `~/Desktop/source/scummvm-darkseed2`, branch `darkseed2-work`: DrMcCoy's 2011 history on current ScummVM, Windows PC only, Spanish detection, RGB565, Indeo 3 |
| Decisions and differences | [DEVIATIONS.md](DEVIATIONS.md) |
| Where we stand now | [re/HANDOFF.md](re/HANDOFF.md) (read first in a new conversation) |

## Status (16 December 2026)

- Ledger: 264 game functions with contracts and 92 runtime functions replaced. About 85 contracts
  still list an open question (rough text count) and only a few record a validation.
- Comparison with the engine complete, mostly by reading: 28 match, 77 differ, 23 missing,
  81 replaced, 55 not needed, 0 unknown. 63 worklist rows, none `unknown`.
- Phase A (decisions): no decision is waiting (`DEVIATIONS.md`). P030 and P058 were run on the original
  code; the later Windows-font question remains.
- Phase B (trace-compare): the headless original plays through the opening conversation. State after the opening
  talk matches a real save (not timing, pixels or sound); engine side and diff tool work
  on two sessions, two wrong variants caught (`re/TRACE_COMPARE.md`).
- Phase C (reachability): done as a static pass, 298 reachable and 58 dead; tests are now
  written with each engine slice, not all up front (`re/REACHABILITY.md`).
- Phase D (engine slices): not started; waits for Gabriel's go-ahead.

## Phases

### Phase A: Decide what may differ (now)

Settle the open rows of [DEVIATIONS.md](DEVIATIONS.md): D-TIMING/P022, P001, P027, P041, P049,
D-FONT, and the platform rows V1 (palette design), V5, V6. Measure timing in the reference runtime
before deciding it. Exit: no `undecided` row that blocks a worklist row.

### Phase B: Trace-compare harness

Design in [re/TRACE_COMPARE.md](re/TRACE_COMPARE.md): run the same session script in the original
(headless in Unicorn, calibrated with saves made in DOSBox-X) and in the engine, and diff the game state
at event checkpoints. The original files stay unmodified and no hooks go into the engine. Exit: a
documented session that passes, a deliberately wrong variant that fails, and the limits of what it can
see.

### Phase C: Reachability, and a test per change

List which of the 264 functions the Windows PC game can reach (done: `re/REACHABILITY.md`). Tests are no
longer required up front (**Gabriel, 16 Dec 2026**): each engine slice gets its test as it is built, a
Unicorn test, a headless or trace-compare checkpoint, or a recorded reason why neither is possible, for
the functions that slice depends on. Accepted risk: a misreading in a row marked `matches` or in code no
slice touches may show up only in play testing (Phase E). Exit: the reachability pass (met).

### Phase D: Engine slices

Only after phases A and B (and the Phase C pass), and only when Gabriel says so. One worklist row per slice, small ones first,
reference code only, each with its test (Phase C) and a trust-table entry saying what the check was and what was never run.
Then the remaining subsystems in the order of `PORT_WORKLIST.md`: resource layer, graphics and palette,
interpreter, rooms and walking, talk system, movies and music, saves and options, known lock-ups
(fortune teller, hall of mirrors).

### Phase E: Completion and review

Play every area against the original, close the worklist, audit `DEVIATIONS.md`, and review Gabriel's
rewrite against the contracts, not against the reference code.

Deferred decisions to take at this point:
- Whether to support the player's own Windows font file (D-FONT; for now ScummVM's font plus the subtitle shadow).

## Order of work inside a slice

1. Read the worklist row, the contracts and `DEVIATIONS.md`.
2. Work out the original's behaviour (contract first; unknown stays unknown).
3. Check the 2011 code afterwards and record the verdict in `COMPARISON_2011.md`.
4. Change the engine in a small step; add or run the oracle; record the evidence level.
5. Update the worklist, ledger (`re/tools/mark.py`), `SUBSYSTEMS.md` and `DEVIATIONS.md`.

## Risks

- **Reading mistaken for proof.** Mitigation: the evidence levels above; phases B and C.
- **16-bit decompilation quality** (far pointers, mislabelled offsets in the large `1038` functions).
  Mitigation: assembly beside every decompile; emulator checks on pure routines.
- **Our stand-ins for Windows and DOS** in Unicorn are not the real system. Mitigation: confirm
  behaviour that depends on them in DOSBox-X.
- **Architecture drift.** The engine keeps the 2011 structure, so per-function matches do not guarantee
  matching frame order or yielding. Mitigation: phase B checks whole sessions.
- **Version mismatch.** Conclusions are tied to our SHA-256 and the Spanish data only.
- **Wholesale reuse of the 2011 code.** It is a hypothesis source until a cluster passes comparison.
