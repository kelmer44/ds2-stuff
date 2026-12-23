# 5. Timing

Most "it happens too fast, too late or in the wrong order" bugs are about which clock something is on.

| What | Clock |
| --- | --- |
| Input, drawing, the script queue | each engine loop, about 10 ms plus drawing |
| Walking, room animations, color cycling | world step: 12 a second. F11 cycles 5, 15 and 24 |
| Subtitles | the voice's length, then at least 1000 ms more |
| Fades | blocking, inside the call |
| Videos | the video's own frame rate |
| Ambient sounds | every 12 to 14 seconds, in rooms above 600 |

Fast mode (Ctrl+F) divides delays by 4.

The subtitle hold is `(255 - talk speed) * 20` ms, at least 1000. A talk speed of 0 or less keeps the
line until a click.

## What waits for what

| While | Held back |
| --- | --- |
| Mike is walking | the whole script queue, room changes |
| a video plays | everything: the loop only reads input and plays the video |
| a script waits on a conversation | that script |
| inventory bar open | subtitles expiring, room animations, scripts, walking (voice, music and color cycling go on) |
| `SysCutScene` not 0 | room animations (color cycling goes on unless a picture is up), room clicks, saving, room changes |
| `SysCall` or `SysCall2` not 0 | room clicks, opening the inventory |
| a subtitle is up | a left click only ends it (after 5 steps), except on the inventory |

## Order within one world step

The room configs run **before** the scripts in the same loop, and Mike moves **after** them. So a
variable set by an animation's `Change=` is seen by a `WaitUntil=` in the same loop, while one set by
a script reaches the animations on the next step.

## The random window

A room animation with a narrow window in `Status` does not move on every step: each step one random
number is rolled for the room, and only configs whose window contains it advance. That is how
blinking and flickering are written. On the step a room is entered, all advance.
