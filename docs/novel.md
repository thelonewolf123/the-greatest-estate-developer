# Novel campaign

Choose **New Game • Novel 1–56** or **Continue Novel**. The campaign uses the `novel56` save slot. Press **Tab** and select **Story** to replay a completed exchange, check the cast or open a chapter. The campaign ends where chapter 56 ends, on Viscount Lacona's question.

The quest dialogue is condensed and newly written. The local reader preserves the full chapter text, including narration and jokes. It opens numbered files from `source-library/the-greatest-estate-developer/001.txt` through `056.txt` when running the project with Godot. Exports look in `user://novel/`. The web build includes the adapted scenes and quest recaps. The reading copies stay outside the game pack.

## Chapter route

Each row maps one numbered source chapter to the playable objective. Some places are reused as the estate changes. The temporary reservoir also requires a round trip to Lake Capua.

| Chapter | Quest | Place | Objective |
|---|---|---|---|
| 1 | The red notices | Baron’s Manor | Read the seizure notices and face the mirror |
| 2 | A debt in broken chairs | The Copper Stag | Settle last night’s damage at the tavern |
| 3 | Three days underfoot | The Copper Stag | Build the ondol room behind the tavern |
| 4 | Five bundles free | Market Square | Open the model room to the neighbours |
| 5 | An investment in trust | Baron’s Manor | Try the new skills, then see who has come |
| 6 | A very small workforce | Training Yard | Try the first random draw after dark |
| 7 | Helmets first | Corps assembly | Lead the stretches and the safety chant |
| 8 | The price of discipline | Training Yard | Hand the site to Sir Bayern and teach the craftsmen |
| 9 | Equal footing | Manor Court | Challenge Sir Neumann before witnesses |
| 10 | A lecture before bed | Baron’s Manor | Pester Javier until he agrees to a trial |
| 11 | One more lap | Training Yard | Run Javier’s circuit until he calls a halt |
| 12 | The improbable pupil | Manor Court | Practise the slash and feel Javier’s mana |
| 13 | Outside the heart | Training Yard | Show Javier where his technique goes wrong |
| 14 | The fourth weapon | Training Yard | Take your stance against Sir Neumann |
| 15 | Bayonet drill | Training Yard | Disarm Sir Neumann with the shovel |
| 16 | Letters under the cloth | Manor Court | Show the baron Neumann’s letters |
| 17 | A merciful sentence | Training Yard | Let the court weigh the punishment |
| 18 | Where Rome began | Eastern Gate | Walk through town and sight the road line |
| 19 | The surveyor’s bargain | Eastern Road | Appraise the land and lay out the road |
| 20 | The road to black stone | Eastern Road | Build the road to the eastern mountains |
| 21 | The second draw | Coal Mine | Stake the mine site and scan for coal |
| 22 | An appetite for earth | Mine Gate | Seat Bangul in the shield and advance it |
| 23 | Behind the shield | Coal Face | Advance the shield and line the tunnel |
| 24 | Something bites back | Coal Face | Bring back three lumps of coal |
| 25 | The last torch | Ant Nest | Fight through the beast ants |
| 26 | The air runs thin | Coal Face | Clear a breathing space in the rubble |
| 27 | Two circles | Coal Mine | Dig through to the open passage |
| 28 | The longest sleep | Baron’s Manor | Make it home to the manor |
| 29 | A miner shortage | Coal Mine | Inspect the old anthill |
| 30 | The coming-of-age hunt | Mine Gate | Cure the orc and hear his story |
| 31 | What spoils a workout | Sand and Steel | Present the queen’s head to Chief Akush |
| 32 | Payment by weight | Sand and Steel | Sign the ice store contract |
| 33 | The knight and the quarry | Stone quarry | Mark the granite for Javier’s blasts |
| 34 | Living cranes | Icehouse site | Lay the floor and set the granite |
| 35 | The missing party | Flogia Gorge | Follow the straw trail to the cave |
| 36 | A very careful entrance | The sealed chamber | Read the hidden circles and break the traps |
| 37 | A terrible choice of gas | The sealed chamber | Dig out from between the steel walls |
| 38 | The limits of repentance | Flogia Gorge | Free the captives and judge the sorcerer |
| 39 | A roof of roots | Icehouse site | Insulate the store and fill the moulds |
| 40 | Friend of the orcs | Sand and Steel | Show the tribe its cold store |
| 41 | Two visitors, one mine | Baron’s Manor | Hear the lenders out and counter |
| 42 | A shrinking principal | Manor Court | Have the lenders sign two clauses |
| 43 | The land beneath the water | Marez Swamp | Survey Marez with the baron |
| 44 | The third draw | Training Yard | Rehearse in Simulation Mode, then draw |
| 45 | An impressive drink | Marez Swamp | Let Hamang drink at Marez |
| 46 | Where the swamp went | South drains | Sink the sand drains and roll the peat |
| 47 | A dispute over dry land | Tenant plots | Check the sunken peat and walk the old border |
| 48 | An onion for the viscount | Tenant plots | Post the settlement policy and open the register |
| 49 | A field fit for a ceremony | Marez Swamp | Start the pumps and sign up the settlers |
| 50 | A plan in the air | Baron’s Manor | Test the 3D floor-plan display |
| 51 | The animals knew first | Radona River | Trace the headaches to the river |
| 52 | Land for clean water | Manor Court | Post the proclamation and call for workers |
| 53 | Water for today | Temporary reservoir | Build the reservoir and fill it with Hamang |
| 54 | An arch over the gap | Aqueduct crossing | Survey the gorge and test the arches |
| 55 | The first clear cup | Settling tanks | Open the line and taste the water |
| 56 | The devil’s contract | Lacona | Walk into Lacona unannounced |

## Faithfulness

Every chapter scene in `godot/story-src/novel/scenes-*.mjs` was checked against its chapter text, and the chapter rows, plan steps, cast and RP numbers were brought in line with them. Each chapter's `check` note in the scene files says which text it was checked against and lists where the game departs from the book and why, for example a step added so there is something to do, or a scene moved to a place the map has. `godot/story-src/novel/facts.md` collects the names, spellings, numbers and events the scenes rely on, and `NOVEL_MILESTONES` in `godot/scripts/core/powers.gd` follows the book's RP and relationship changes chapter by chapter. All dialogue is newly written; none of it is quoted from the novel.

## Development

Edit `scripts/frontera.mjs` for the map and `godot/story-src/novel.mjs` for the chapter sequence. Run the following from the repository root.

```sh
node scripts/bake-world.mjs
node godot/story-src/novel.mjs
godot --headless --path godot --fixed-fps 60 res://tools/test_story.tscn -- novel
```

The runner verifies paths between objectives, drives project actions and checks the final ledger. It teleports between work points and accelerates combat. Use a separate manual playthrough to judge pacing and encounter difficulty.
