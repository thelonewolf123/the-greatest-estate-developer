# The First Instalment: plan for the open-world slice

A two-hour slice built on the current game, from section 17 of Hk's design ("What I would build first in Godot"), opening the way section 15 describes.

**What is new here is original.** The townspeople, the creditor, the quests, the monster, the places across the river and every line of dialogue in this mode are written for this game. It keeps the lead, the companion and the town that were already in the project, and does not restage scenes from the webtoon or copy its art. The image links in the design are mood references only and none of them is in the game.

## How it sits beside the existing campaign

- **New Game** starts the open-world slice. It saves to its own slot (`open`).
- **Season One** on the title screen starts or continues the existing campaign, unchanged, in the old slot (`main`). Old saves load there exactly as before.
- All new code is in `godot/scripts/open/`. Rules live in plain static scripts with no nodes (`open_*.gd`), so tests can run them without a scene. Views read that state and rebuild themselves from it, so a reload never duplicates anything.

## Section 17, row by row

| Row | Already in the game | What the slice does |
| --- | --- | --- |
| World, 1 km² | 1.2 km × 1.2 km terrain, walled town, manor, river, lake, woods | Keep it. Add the west bank farms and a real river crossing. The town starts muddy and run down, and changes with what is built. |
| Manor and one village | Both, with furnished interiors | Keep. The manor gets the opening, the office desk and a bed to sleep in. |
| 25–40 persistent characters | 12 anonymous walkers, Javier | 34 named people with homes, trades, families, wages, skills and an opinion of Lloyd. |
| Javier | Appears at quest spots | A companion who walks with you, guards you, works on site and comments on what you do. |
| 15–20 enterable buildings | About 60 furnished shells | Keep. 15 now belong to somebody and have a reason to go in. |
| Surveying and blueprints | A survey pulse that marks deposits | A survey lens (slope, ground, water) plus findings you walk up to and inspect, and a drawing board where each choice changes stability, flood resistance, price and time. |
| Heated floor, road, bridge | Scripted floor and road stages | All three designed by the player, built physically on site, with results that follow from the design. |
| Wages, materials, contracts, debt | Automatic daily sums | Hire people by name, pay them each evening, buy materials at a price that moves, bargain for contracts, and meet a debt instalment on day seven. |
| Swordsmanship, one monster | Shovel strikes, ants | Sword with stamina, guard, parry and dodge. One new creature, the gravelback, which eats mortar. |
| 5 main and 10 side quests | 25 linear story steps | Five main quests and ten side quests found by seeing or hearing them. No markers over heads. |
| Day/night, weather, schedules | Day/night, rain on or off | Keep both. Add storms, a river that rises, mud that slows you, and daily routines that react to rain and night. |

## Stages

1. **The main story** (done). Five quests from the bedroom to the instalment: the heated floor at the Copper Stag, Market Street, the fifty-eight-metre bridge, the flood that tests it, and the money on the table. All thirty-four people with routines, crews, wages, prices, opinion, Javier, and a save of its own.
2. **Trouble and side work** (done). Ten odd jobs found by seeing or hearing them, the gravelbacks, swordplay and Javier's lessons.
3. **After people have played it.** Pacing the two hours, difficulty of the fights, speed on real machines, and whatever players trip over.

Each stage is playable from a new game, saves and reloads, has its own test scene, and is exported to `site/`.

## Left for later

Mining and the wider supply chain, summoned creatures, horses, carts and boats to drive, cooking and body temperature, skill trees, other settlements, winter, and acts II to VI. The 16 km² map would need terrain streaming, which this project does not have.
