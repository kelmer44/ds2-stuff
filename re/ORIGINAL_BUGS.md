# Original bugs the engine copies (review for Gabriel, 23 Dec 2026)

**Gabriel, 23 Dec:** 1, 2, 3 and 6 fixed in the engine.
4 discarded. 5 to be discussed.

Rule being applied: match the original, except fix its obvious bugs. Nothing was changed; this is for deciding.
"Run" means the original's own code was executed (our Windows stand-in, not real Windows). "Read" means notes,
disassembly or game data only. Sizes: S = a few lines or one small routine.

Sorted by how much a player would notice.

## Copied bugs

### 1. Some animations play only once per room visit (P105)
- **In play:** open Mike's closet in the first room (101) a second time without leaving: the door is suddenly open,
  with no movement. The same applies to other one-time animations of the kind used for doors, cabinets and some
  characters (not each one tried).
- **Now:** the engine does this since commit 1fde09c9326. The second time shows only the last frame, and what should
  happen at the end of the animation happens at once.
- **Fix:** start a finished one-time animation from its first frame when it is asked for again, still leaving its last
  picture on screen in between. S.
- **Why a bug:** the animation is in the data and asked for again. The program rewinds one kind of sprite and forgets
  the shared kind.
- **Rests on:** run (second closet opening in 101; room 302 keeps its frame the same way).

### 2. Mike's reach and crossbow animations in room 805 are never seen (P075)
- **In play:** use an item or the crossbow on the creature: Mike just stands there.
- **Now:** copied since 6f7473e1e33: Mike's standing picture wins over the animation.
- **Fix:** hide the standing Mike while such an animation runs. S.
- **Why a bug:** the pictures exist, and the animation ends by showing Mike again, so it expected him to be hidden.
  The script forgot to hide him. Other rooms do hide him.
- **Rests on:** run (rooms 805 and 816, with the animation's variable set directly, not by clicking).

### 3. Mike does not move while talking to the barker, room 307 (P011, P010)
- **23 Dec, on screen:** with the typo read as intended, the only change while Mike speaks is 18 pixels at one hand
  (engine, slot 4). Practically invisible; Mike is seen from behind.
- **In play:** use the barker with nothing in hand: in the conversation Mike's talking animation never shows.
- **Now:** the script says `Chnage=!ShowMike`. The original skips the misspelled line, and since 21 Dec so does the
  engine (DrMcCoy's workaround was removed).
- **Fix:** read that line as `Change=`, as the 2011 engine did. S.
- **Why a bug:** a plain typo. The same action later sets `ShowMike` again.
- **Rests on:** read (data, and the rule shown by the run in item 2). Room 307 itself was not watched.

### 4. Gaps around Mike over some furniture (P018)
- **In play:** room 601, walk past the bed: the part of the bed he passed is left drawn as background. **Barely
  visible** (23 Dec screenshot: about 1,200 pixels differ, only slightly dimmer than a full redraw). A few props
  in rooms 106, 603, 705 and 802 have the same mark and may do it too (not looked at).
- **Now:** copied since 22 Dec.
- **Fix:** apply the "do not redraw" rule only to the masks that are identical to the background (rooms 307, 309, 503),
  and redraw the other marked props normally. S.
- **Why a bug:** furniture with holes in it. The shortcut is harmless only where the prop equals the background.
- **Rests on:** run (room 601: engine and original give the same pixels, about 130 of them background).

### 5. Four "second time" lines are never heard
- **Gabriel, 23 Dec:** parked for the end (`PORT_WORKLIST.md` P108); first check whether the lines ever show up on their own.
- **23 Dec:** searched all game resources and files again: the four flags appear only in the conditions that test
  them and in the variable list (start value 0). No script or conversation sets them.
- **In play:** looking again repeats the first description.
  - Court door (401): "El juzgado suele estar abierto..." every time; the lines about the Mayor and "No veo a nadie
    dentro" never play.
  - Morgue door (403): the "electric lock" line (DNA245) never plays.
  - Clown (301): "El payaso está cada vez más enfermo..." (DNA125) never plays.
  - Mayor's car (401): the "I left the hanger in the car" line (DNA364) never plays. It hangs on the briefcase
    having been taken, so it is not simply a second-look line, and when it was meant to play is unknown.
- **Now:** the engine runs the data as it is, like the original.
- **Fix:** set the four flags after the first look or try, as an engine special case. S, but where to set each one is
  our guess, especially for the car and the clown.
- **Why a bug:** the data tests `CourtDoorLooked`, `MorgueDoorTried`, `TalkClown` and `BriefcaseTaken`, and nothing
  ever sets them.
- **Rests on:** read (all room, item and conversation data; the four names are not in the program file either).

## Unclear: not calling these bugs

- **A silent wait after some sound effects (P031).** An effect with a speech variable is held like a subtitle: about
  4.5 s of nothing after it (start of room 101: 6.3 s where the sound takes 0.9). Could be pacing. Timing run.
- **Mike stands still while speaking elsewhere** (wheel machine in 816, probably Slim in 316, maybe 812). Same rule as
  item 2, but nothing shows the authors meant him to move. Read; 816 run.
- **Bottom rows cut off in the two mirror videos of room 315 (P101).** The files disagree with their own headers;
  Windows shows the smaller size. Checked in Windows' player, not in the game.
- **Mirror not updated while Mike stands still (P026).** No visible case found. Read.
- **A room whose entry asks for a click that no block accepts would stay locked (P091).** No such room found, and not
  searched for thoroughly.
- **Three animations depend on flags that are never set** (592 sitting, 904 "erase Mike", and 702, where the test is
  negated so it has no effect). May be cut content. Read.

## Leads checked that change nothing in play

- `goto = exit, Greeting` (Goth): ends the conversation, which is what it asks for. Already fixed on our side (P106).
- Bare `SysMapBlock` line in room 601: the value is already set from room entry, so losing the line shows nothing (read).
- `LoopCond=` (room 301), never read: the sprite already stops when the speaker stops (read).
- `Change=` in music entries: no room file has one.
- Walk patches in 604/702 (P100): already your choice.

## Found on the way: the engine differs from the original here (not a copy)

**6. Two conversation lines missing their `=` are dropped by the engine but obeyed by the original.**
- **In play:** Mom (CONV0002, late in the story): after "Me duele la cabeza" the original ends the talk; the engine
  offers the three goodbyes again. CONV0021, one choice (`goto Convo`): the engine stays where it was instead of
  moving on.
- **Fix:** accept `goto name` without `=` in conversation files. S.
- **Rests on:** Mom: run on both sides. CONV0021: the original's loader run; engine side read (`datfile.cpp` keeps
  lines without `=` only if they contain "message").
- **Note:** P028 in `PORT_WORKLIST.md` says the original ignores such a line. It does not. The other lines of this kind
  point to the node they are already in, which is why the conversation check did not notice.
