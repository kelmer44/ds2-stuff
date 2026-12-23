# Saves for looking at the cases in ORIGINAL_BUGS.md (23 Dec 2026)

Slot numbers below are the ones in the games' load windows' order; the names match in the original.

**Original:** double-click `DS2 Reference (DOSBox).app`, press F7, pick the name.

**Engine:** start with one slot, then F7 for the others (same names as in the original):

```bash
/Users/gabriel/Desktop/source/scummvm-darkseed2/scummvm --savepath=/Users/gabriel/Desktop/source/ds2-stuff/local-media/bug-saves/engine -x 2 darkseed2-win-es
```

Right button changes the cursor (walk, use, look). Items are in the bar at the bottom edge of the screen.

| Slot (-x) | Name in the original | Do this | What to watch |
|---|---|---|---|
| 2 | 1 armario | Use the closet (right of the bed), use the open door to close it, use the closet again | The second opening has no movement |
| 3 | 2 criatura | Take the magnet (or crossbow) from the bar, use it on the creature | Mike never reaches or shoots |
| 4 | 3 feriante | Use the barker (man behind the counter, left) with empty hands | Mike stands still while speaking |
| 5 | 4 cama | Walk around the bed | Bits of background showing over the bed near Mike |
| 6 | 5a juzgado | Look at the court door twice; look at the car twice | Same line each time |
| 7 | 5b morgue | Look at the morgue door twice | Same line each time |
| 8 | 5c payaso | Look at the ticket booth twice | Same line about the clown each time |
| 9 | 6 mama | Use Mom (again if she only turns), pick the flowers line, then "Me duele la cabeza" | Original: the talk ends. Engine: the goodbyes come back |

## How they were made, and what was checked

- Original: `tools/bug_saves.py SLOT` sets each scene in the headless original and saves with the game's own save
  routine. All eight load back identically with the game's own load routine (our Windows stand-in).
  **Not loaded in real Windows yet.**
- Engine: the same variables and room, saved from the harness. All load into the right room, and all
  330 variables match the original's saves (first set, 23 Dec morning, had most variables missing; remade). Case 3:
  Mike stands at x 435 in the engine and 467 in the original; not looked into.
- Clicks tried in the original: 1, 3, 5c, 5b, 5a and 6. Not tried: the items on the creature (the headless original has
  no inventory bar) and the exact spot by the bed where the gaps show.

## Undo

The saves are slots `DS2SG02.SAV` to `DS2SG09.SAV` in `local-media/reference/C/DARKSEED/` (your two saves are
untouched). The settings file from before is in `local-media/bug-saves/original-backup/`.
