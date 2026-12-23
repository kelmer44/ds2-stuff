# How the Dark Seed II engine works

Documentation of the ScummVM engine in `scummvm-darkseed2/engines/darkseed2`, written for the person
who is going to take it over one commit at a time.

| Read | Document | What it answers |
| --- | --- | --- |
| 1 | [Overview](01-overview.md) | What is data, what is C++, what happens in one loop and in one room |
| 2 | [Scripts](02-scripts.md) | How the room scripts run. This is the heart of the engine |
| 3 | [Script reference](03-script-reference.md) | Every keyword, operator and system variable |
| 4 | [Subsystems](04-subsystems.md) | Resources, room sprites, graphics, Mike, speech, conversations, inventory, saves |
| 5 | [Timing](05-timing.md) | The clocks: what moves at which speed and what waits for what |
| 6 | [Maintainer's guide](06-maintainers-guide.md) | File map, where to look for a bug, testing, weak spots |
| 7 | [Exploring](07-exploring.md) | The dump tool, debugger commands and debug channels |
| 8 | [Commit guide](08-commit-guide.md) | All 121 commits in order, to read before copying each one |
| | [Glossary](glossary.md) | Words used by the game files and by these documents |

For a first pass read 1 and 2, then keep 8 open while you go through the history and jump to 3 and 4
as a commit needs them.

## What these describe

Branch `darkseed2-work` at `d5406ea086b`, plus the uncommitted footstep sounds in `mike.cpp` and
`mike.h`. Everything here comes from **reading the code, the commit history and the game's text files**.
The engine was not built or run to write it, and the diagrams were not compared with a running game.

These documents describe **what our engine does**. Where that is also what the original does is a
separate question, answered by the notes listed below.

## Elsewhere in ds2-stuff

- [re/SUBSYSTEMS.md](../re/SUBSYSTEMS.md): how the **original** game works, in plain words.
- [re/SCRIPT_LANGUAGE.md](../re/SCRIPT_LANGUAGE.md): the original's script language.
- [DEVIATIONS.md](../DEVIATIONS.md): every known difference from the original and what was decided.
- [re/HANDOFF.md](../re/HANDOFF.md): how to build, run and test.
- [re/COMPARISON_2011.md](../re/COMPARISON_2011.md): which parts of the 2011 engine were kept.
- [engine_overview.md](../engine_overview.md): an older overview (16 December). It is out of date in
  places; for example, a plain variable name in a condition now means "equals 1", not "is not 0".
