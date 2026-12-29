# The First Instalment

The open-world chapter behind **New Game**. It covers seven days: from waking up in a bed that is being carried away to counting three hundred silver onto a table. It keeps its own save, so Season One saves are never touched. The plan and what comes after it are in [open-world-plan.md](open-world-plan.md).

The estate, Lloyd and Javier come from the webtoon this fan game is based on. Everything added here is original: the thirty-four townspeople, the lenders, the jobs, the places' problems and every line of dialogue.

## How it plays

1. **Look.** Walk up to things and press **F**. Press **E** for the survey lens: slopes, water, measurements and faults the eye misses.
2. **Draw.** At a drawing table, pick how it will be built. The sheet moves the way the real thing would, and the bars only know what you have found out.
3. **Agree a price, hire, build.** Dig, carry and set stone yourself, or hire people from the square. They have a wage, a skill and a mood, they work seven to six, and they leave if they aren't paid.
4. **Live with it.** Floors warm up or smoke, streets carry carts or swallow them, and on the sixth evening the river tests the bridge you drew.

| Key | Does |
|---|---|
| WASD, Shift, Space | Walk, run, jump |
| F | Talk, inspect, pick up (hold when the ring fills) |
| E | Survey lens |
| Left mouse | Swing the shovel: dig, or hit |
| Tab | Lloyd's book: findings, accounts, crew, people, map |
| T | Let time run faster |
| G | Build with blocks anywhere |
| H | See through Lloyd's eyes |

Beds let you sleep from seven in the evening. Javier can let the days go by when there is nothing to do but wait.

## Where the code is

| File (godot/scripts/open) | Holds |
|---|---|
| `open_works.gd` | What can be found, what can be drawn, what a drawing will do |
| `open_rules.gd` | Money, wages, opinion, weather, river, overnight progress |
| `open_people.gd` | The cast, their days and what they mutter |
| `open_story.gd` | The five main quests and every conversation |
| `open_site.gd`, `open_board.gd`, `open_sheet.gd` | Survey lens, hands-on jobs, the drawing table |
| `open_town.gd` | How streets, bridge, houses and rooms look for a given state |
| `folk.gd`, `companion.gd`, `open_route.gd` | Townspeople, Javier, and finding the way through doors |
| `open_book.gd`, `open_hud.gd` | The pocket book and the slate in the corner |

## Checks

```bash
cd godot
godot --headless res://tools/open/test_open_rules.tscn          # the rules, without a world
godot --headless --fixed-fps 60 res://tools/open/play_open.tscn -- cart keep=/tmp/keep
```

`play_open` plays the game from the title with real key presses and logs each step. `keep=` stores a save per step and `from=` starts from one, so later parts can be replayed on their own. Add `bad` to sign the worst drawing first, `random` for random answers, `shots=dir` for stills.
