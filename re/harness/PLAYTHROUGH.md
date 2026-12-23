# Full playthrough

Plays the game in the headless engine from a new game to the end credits, to catch anything that blocks
progress. It needs the Spanish Windows data.

```sh
re/harness/build.sh
re/tools/playthrough.py              # pass or fail, about 3 minutes
re/tools/playthrough.py --screens    # also saves pictures to local-media/playthrough
```

The route is `playthrough.txt`. Besides the basic script commands, it uses these from `driver.cpp`:

| Command | What it does |
|---|---|
| `act go\|use\|look NAME` | Clicks the room object of that name, where it is not covered |
| `auto` | Waits until the game is idle, answering conversations |
| `prefer NAME` | Picks that conversation line the next time it is offered |
| `hold NAME [SHOT]` | Opens the inventory bar, scrolls to the item and clicks it |
| `drop` | Puts the held item away with a use click on nothing |
| `objects`, `inv` | Log the room's usable objects, or the items in the bar |

## What a pass does not show

- The engine is not compared with the original here; a pass only means nothing blocked the route.
- Objects are clicked by name and conversation lines are picked mechanically.
- The bar never needs to scroll on this route, and no item is examined in it.
- Sound, video and timing as a player sees them are not checked.
