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
- A subsystem finding in plain words: update the table "Where the ScummVM engine stands" in `SUBSYSTEMS.md` (and the section it points to).
- Before you stop: update **Status** and **Next steps** below.

## Status (15 Dec 2026)
- Engine: runs the Spanish copy on current ScummVM at the right speed (Gabriel confirmed). Compared with the original by reading, function by function, today.
- `re/engine_map/*.tsv` + `ENGINE_MAP.md`: all 264 non-runtime functions have a verdict: matches 14, differs 52, missing 19, replaced 77, notneeded 26, **unknown 76**.
  The 76 unknowns are the unfinished part of the comparison (each says what would settle it).
- `PORT_WORKLIST.md`: rows P001-P043 and D-TIMING. Settled with a test: P004 (decompression, engine code vs original on 85 files). Everything else is by reading
  (re-checked in the engine source today: P006, P007, P011, P015, P016, P023, P024, P025; the rest rests on the November reading).
- Ledger/checklist: 66 functions `ported` (engine has equivalent code), 169 `replaced`, 121 still `understood`; `10b8:0368` is `emu-compared`.
- Tests that run the original: `emu_glue.py`, `emu_gfile.py`, `emu_engine_glue.py` (engine C test in `re/port_tests/engine_glue.c`), `emu_variables.py` (variable conditions and changes; the engine side is a hand transcription, not compiled C++).

## Next steps (in this order)
1. **Resolve the 76 unknowns** (see `engine_map.py check -v` and grep `unknown` in the TSVs), reading the engine code against the contract for each; biggest groups:
   clicks and verbs (P036), conversations (P028-P030), scene drawing (P018), scaling/resampling (P042), text and tokenizer helpers.
2. **Run the original for the rows that can be tested cheaply** (variable conditions P006-P009 are done: `emu_variables.py`): name normalize/lookup (`1088:04c8/051c`),
   the scale formula (`1020:0656` / `1038:1ade`, P016/P017), facing and step length (P021), placement words (P015: also count how many real sprites have an anchor outside the sprite).
3. **Decisions needed from Gabriel:** D-TIMING (and P022), P001 (missing resource: quit or continue), P027 (palette lightening option), P041 (original keys).
4. **Engine slices** (reference code only; Gabriel commits): start with the small needs-change rows (P006, P007, P010, P011, P013, P016, P017, P037), then P015, P019-P021.
5. Process log in plain words (Shadow's `REVERSEENGINEERING_PROCESS.md` style) if Gabriel wants one.
