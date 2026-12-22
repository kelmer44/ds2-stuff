# Reference runtime for Dark Seed II

Two oracles, used for different questions:

| Oracle | Good for | Not good for |
|---|---|---|
| **Unicorn** (`re/tools/ne_unicorn.py`) | Pure routines: runs the game's own machine code on chosen inputs and compares with our models and later with the engine's C++. Fast, repeatable, can be mutation-tested. | Anything that needs Windows (windows, timers, MCI, audio drivers) unless the API calls are modelled. |
| **DOSBox-X + Windows 3.11** (this folder) | Observed behaviour of the real game: what appears on screen, timing, saves, input handling. | Exact numbers inside a routine (use Unicorn). |

## Running the original game (DOSBox-X)

- Double-click `DS2 Reference (DOSBox).app` in the repository root (a copy of the original launcher with its script replaced), or run `re/reference/run-reference.sh`.
- It starts DOSBox-X with `re/reference/dosbox-ref.conf`, which is `DS2/dosbox-mac.conf` minus the splash
  `PAUSE`, with captures written to `re/captures/`.
- The game runs from a **working copy** in `local-media/reference/C` (a copy of `DS2/C`). The original install
  under `DS2/` and the ISO (`DS2/CD/DS2.iso`, mounted read-only as drive D) are never written to.
  To reset the working copy: delete `local-media/reference/C` and copy `DS2/C` there again.
- `Dark Seed II (DOSBox).app` (symlink) still runs the original config with its splash.
- Needs DOSBox-X in `/Applications/dosbox-x.app`.

Verified on 15 Dec 2026: DOSBox-X starts with this config and the game was played in it (by the user).
Not verified by us: screenshot and video capture shortcuts (DOSBox-X has them in its mapper; check the
Main menu → Capture), or recording of the CPU state.

## Asking Windows how it shows a video (no window on the Mac, no clicks)

Used on 22 Dec 2026 (P101). Media Player uses the same video driver as the game.

1. Copy `local-media/reference/C/WINDOWS`, `C/DARKSEED` (Program Manager stops at a dialog without it) and the
   `.AVI` files to a scratch folder `X/C`. Never run this on the working copy.
2. A config with `[sdl] output=surface`, `[dosbox] captures=X/cap`, `machine=svga_s3`, `memsize=16`, and an
   `[autoexec]` that mounts `X/C` as C, adds `C:\WINDOWS` to `PATH` and runs
   `DX-CAPTURE /V WIN MPLAYER.EXE /play /close C:\FA315A.AVI`.
3. `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy /opt/homebrew/bin/dosbox-x -conf c.conf -fastlaunch -nopromptfolder -nomenu -exit -time-limit 60`
4. The recording is `cap/krnl386_NNN.avi` (ZMBV; `ffmpeg` reads it). The player window opens at the top left;
   the video's top left corner was at (4, 23).

It shows what the driver does with a file at its own size. It does not show what the game does with
`put vfw destination` at another size.

## Running routines of the original (Unicorn)

`re/tools/ne_unicorn.py` loads every segment of `DARK0001.EXE` in protected mode with the same selectors as
Ghidra (`0x1000 + 8*(segment-1)`), applies the relocations, and calls a routine through `Machine.call_far`.
Imports (KERNEL, USER, ...) stop with `ImportCalled(module, ordinal)` so a test has to model each one.
It needs `re/.venv` (`python3 -m venv re/.venv && re/.venv/bin/pip install unicorn capstone`).

Win16 and DOS services are stood in for by `re/tools/win16_stubs.py` (name, signature, handler); signatures come from
`re/win16-signatures-report.tsv`, import names from Ghidra's `re/export/imports.tsv` zipped with the ordinals in the
relocations and checked against eight known ordinals.

Tests so far: `re/tools/emu_glue.py` (decompressor) and `re/tools/emu_gfile.py` (`GFILE.HDR` loader with file, memory and DOS stand-ins).

First test, `re/tools/emu_glue.py`: the glue block decompressor `10b8:0368` run on every compressed glue
file and compared with the independent Python model. Its result and limits are in `re/captures/`
(see the result file) and in the contract `re/contracts/10b8_0368.md`.
