# 2. Scripts

Code: `datfile.cpp` (reads lines), `script.cpp` (builds chunks), `objects.cpp` and `room.cpp` (hold
them), `inter.cpp` (runs them), `variables.cpp` (conditions and changes).

## The file format

Every line is `key=value`. A `;` starts a comment. Indentation and blank lines mean nothing. Lines
without `=` are ignored (with two special cases for typos in conversation files). Keys and variable
names ignore upper and lower case.

## Objects and chunks

A room's object file lists clickable areas. From `OBJ_0101.DAT`:

```ini
 ObjDesc=RIGHT EXIT
 ObjXY=570 110 640 360          ; left top right bottom, edges included

  GoStart=                      ; the walk verb
   Cond=TRUE
   XYROOM=0 0 0 8
   change=!SysMapBlock

   WaitUntil=TRUE
   XYROOM=660 300 102 2         ; walk there, then go to room 102
  GoEnd=
```

A verb section holds **chunks**. Each starts with `Cond=` (and optionally `Cond2=`, meaning "or")
and runs to the next `Cond=` or `*End=`. When a verb is used:

1. Objects under the click are tried, the one listed last first.
2. In an object, chunks are tried in file order. **Only the first** whose condition holds and whose
   `From=` matches is queued.
3. If an object has no matching chunk, the click passes to the object under it.

So chunk order in a file is meaningful: put a general condition first and it hides the rest.

## Conditions and changes

A condition and a change use the same notation: up to 10 terms separated by spaces, commas or tabs.
In a condition all terms must hold ("and"). In a change all are applied.

| Term | As a condition | As a change |
| --- | --- | --- |
| `Name` | equals 1 | set to 1 |
| `!Name` | equals 0 | set to 0 |
| `*Name` | equals 2 | set to 2 |
| `+Name` | 1 or more | add 1 |
| `-Name` | 1 or less | subtract 1 |
| `^Name` | 2 or more | add 2 |
| `@Name` | 2 or less | subtract 2 |
| `/Name` | always true | toggle between 0 and 1 |
| `=Name n` | equals n | set to n (0 to 31) |

Traps:

- An **empty** condition is true.
- A **plain name that does not exist** ends the list. If it is the first term the condition is false;
  later, the terms before it decide.
- A prefixed name that does not exist reads and writes one shared dummy variable, so typos in the
  game files do not fail loudly.
- Item variables `Have<Item>` use 0 = not owned, 1 = carried, 2 = held on the pointer.

Variables are global (from `GAMEVAR.IDX`, saved with the game) or local to a room (`LocalVar=` in the
room file, zero on each entry).

## How a chunk runs

`ScriptInterpreter` keeps a queue of running chunks. On each engine loop it carries out **one action
of each**, unless that script is waiting.

![What a queued script can be doing](img/script.svg)

Actions are grouped in **records**, separated by `WaitUntil=`. A record is one "beat": walk to a
spot, say a line, set the variables that follow it. Some actions look at their whole record before
deciding what to do:

- `Speech=` does nothing if the record has `Text=` (the text brings its own voice).
- `Effect=` waits its turn behind speech if the record has `SpeechVar=` and no `Text=` or `Speech=`.
- A record with `Picture=` is carried out all at once.
- `Picture=` is moved in front of the first `Text=`, `Speech=` or `Effect=` of the chunk.

### Walking and leaving

`XYRoom=x y room direction` does two things: it walks Mike to `x y`, facing `direction`, and, when
`room` is not 0, changes room at the end of that record. While Mike walks, the whole interpreter is
paused. A new click that queues a chunk drops a script that was still walking.

Entry chunks differ: they start the walk without requiring the exact end point, ask for the room
change at once, and apply their `ChangeAt=` lines before anything else.

### Speech variables

`SpeechVar=Name` ties a variable to the sound started just before it:

| Value | Meaning |
| --- | --- |
| 1 | being spoken |
| 2 | the voice has finished, the subtitle is still up |
| 0 | the line is over |

That is why scripts read like this:

```ini
   Text=DMN001                  ; start the line
   SpeechVar=SysTalking0        ; follow it
   Change=101SheriffIn SysTalking0 !ShowMike

   WaitUntil=!SysTalking0 !101SheriffIn   ; until the line AND the animation are done
```

`101SheriffIn` is cleared by a room animation when it reaches its last frame. **Scripts and room
animations talk to each other only through variables.** A script sets a variable, a config with that
condition starts to play, and its `Change=` clears the variable when it ends.

## How the player reaches a script

A click does not call a script directly. It sets the cursor mode and position, and
`Events::doObjectVerb` queues the chunk and sets `LastAction=4` ("done"). Scripts can set
`LastAction` to 0 (walk), 1 (use) or 2 (look) to ask for **that click to be repeated** once nothing
is busy. Right after entering a room the repeat happens at point (5, 5), where many rooms have an
object called `AutoStart`.

Room 101 starts like this:

```ini
EntryStart=
 Cond=!Location0101
 From=150 310 0
 XYRoom=150 310 0 7
 Change=ShowMike LastAction SysCall Location0101 SysMapBlock
EntryEnd=
```

`LastAction` as a plain name means 1, "use". So the engine uses the object at (5, 5):

```ini
 ObjDesc=AutoStart
 ObjXY=0 0 10 10
  UseStart=
   Cond=101From601
   ...
   Cond=SysCall                 ; true, the entry just set it
   XYRoom=150 310 0 7
   Effect=SE020
   SpeechVar=SysTalking3
   Change=SysTalking3

   WaitUntil=!SysTalking3       ; the sound has ended
   XYRoom=150 310 0 2
   Text=DMN001
   ...
   WaitUntil=TRUE
   XYROOM=385 295 0 2           ; walk over
   Dialog=CONV0001              ; the script waits until the conversation ends
   Midi=MM001
   change=!SysCall ShowMike 101SheriffOut
```

Two system variables hold the player back during such a sequence: while `SysCall` or `SysCutScene`
is not 0, clicks on the room are ignored and the inventory bar does not open.

## Saving a running script

A chunk is identified by a signature, "file:line". `ScriptRegister` remembers how far each signature
got, and a save stores the queue and the sound each script was following. On loading, the room file
is read again, the chunks are found by signature, and the voice is started again from the beginning.

Next: [Script reference](03-script-reference.md).
