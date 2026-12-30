# Novel campaign

Choose **New Game • Novel 1–56** or **Continue Novel**. The campaign uses the `novel56` save slot. Press **Tab** and select **Story** to replay a completed exchange, check the cast or open a chapter. The final encounter stops at Lacona's recognition of Lloyd in chapter 56.

The quest dialogue is condensed and newly written. The local reader preserves the full chapter text, including narration and jokes. It opens numbered files from `source-library/the-greatest-estate-developer/001.txt` through `056.txt` when running the project with Godot. Exports look in `user://novel/`. The web build includes the adapted scenes and quest recaps. The reading copies stay outside the game pack.

## Chapter route

Each row maps one numbered source chapter to the playable objective. Some places are reused as the estate changes. The temporary reservoir also requires a round trip to Lake Capua.

| Chapter | Quest | Place | Objective |
|---|---|---|---|
| 1 | The red notices | Baron’s Manor | Inspect the seizure notices in Lloyd’s room |
| 2 | A debt in broken chairs | The Copper Stag | Settle the damage at the tavern |
| 3 | Three days underfoot | The Copper Stag | Build the ondol demonstration room |
| 4 | Five bundles free | Market Square | Open the model room to customers |
| 5 | An investment in trust | Baron’s Manor | Secure permission to run the work |
| 6 | A very small workforce | Training Yard | Try the first random draw after dark |
| 7 | Helmets first | Corps assembly | Organise the safety drill |
| 8 | The price of discipline | Training Yard | Face the knights after Ulrich falls |
| 9 | Equal footing | Manor Court | Answer Sir Neumann’s challenge |
| 10 | A lecture before bed | Baron’s Manor | Try a civil engineering lecture on Javier |
| 11 | One more lap | Training Yard | Finish Javier’s conditioning circuit |
| 12 | The improbable pupil | Manor Court | Review the duel and the mana heart |
| 13 | Outside the heart | Training Yard | Test a separate orbit for external mana |
| 14 | The fourth weapon | Training Yard | Take the field against Neumann |
| 15 | Bayonet drill | Training Yard | Disarm Sir Neumann with the shovel |
| 16 | Inside the wall | Manor Court | Present the letters to the baron |
| 17 | A merciful sentence | Training Yard | Let the court weigh the punishment |
| 18 | Where Rome began | Eastern Gate | Trace a route through the eastern gate |
| 19 | The surveyor’s bargain | Eastern Road | Survey grades and compare land values |
| 20 | The road to black stone | Eastern Road | Lay the road with the engineering corps |
| 21 | The second draw | Coal Mine | Inspect the fuel concession |
| 22 | An appetite for earth | Mine Gate | Test Bangul at the mine gate |
| 23 | Behind the shield | Coal Face | Advance the shield and line the tunnel |
| 24 | Something bites back | Coal Face | Sample the breached seam |
| 25 | The last torch | Ant Nest | Cover the evacuation through the ant galleries |
| 26 | The air runs thin | Coal Face | Find a pocket of air in the rubble |
| 27 | Two circles | Coal Mine | Excavate toward Ppodong’s signal |
| 28 | The longest sleep | Baron’s Manor | Return to the baroness after the rescue |
| 29 | A miner shortage | Coal Mine | Investigate a stranger at the reopened mine |
| 30 | The coming-of-age hunt | Mine Gate | Help Arosh account for the dead ants |
| 31 | What spoils a workout | Sand and Steel | Ask Chief Akush about lost provisions |
| 32 | Payment by weight | Sand and Steel | Sign the icehouse agreement |
| 33 | The knight and the quarry | Stone quarry | Cut stone with Javier’s confined blast |
| 34 | Living cranes | Icehouse site | Level the floor and seat the stone courses |
| 35 | The missing party | Flogia Gorge | Follow the injured party’s trail to Flogia Gorge |
| 36 | A very careful entrance | The sealed chamber | Detect the trap array and break its anchors |
| 37 | A terrible choice of gas | The sealed chamber | Release the steel barrier |
| 38 | The limits of repentance | Flogia Gorge | Recover the captives and confront the sorcerer |
| 39 | A roof of roots | Icehouse site | Seal the chamber and freeze the first moulds |
| 40 | Friend of the orcs | Sand and Steel | Pass Akush’s cold-storage inspection |
| 41 | Two visitors, one mine | Baron’s Manor | Refuse Shylo and Mitrosh’s offer |
| 42 | A shrinking principal | Manor Court | Negotiate partial payments and falling interest |
| 43 | The land beneath the water | Marez Swamp | Survey the sodden soil south of town |
| 44 | The third draw | Training Yard | Return to the training ground for a water specialist |
| 45 | An impressive drink | Marez Swamp | Measure Hamang’s capacity at Marez |
| 46 | Where the swamp went | South drains | Install sand drains and settle the fill |
| 47 | A dispute over dry land | Tenant plots | Mark the reclaimed boundary for Lacona’s envoy |
| 48 | An onion for the viscount | Tenant plots | Post the tenant migration terms |
| 49 | A field fit for a ceremony | Marez Swamp | Demonstrate the drains to the baron and baroness |
| 50 | A plan in the air | Baron’s Manor | Examine the floor-plan display |
| 51 | The animals knew first | Radona River | Inspect the Radona water supply |
| 52 | Land for clean water | Manor Court | Take the baron’s answer to the volunteers |
| 53 | Water for today | Temporary reservoir | Build a temporary reservoir and send Hamang to Lake Capua |
| 54 | An arch over the gap | Aqueduct crossing | Test the aqueduct alignment and set its piers |
| 55 | The first clear cup | Settling tanks | Open the aqueduct and flush the settling tanks |
| 56 | The devil’s contract | Lacona | Enter Lacona’s audience chamber |

## Development

Edit `scripts/frontera.mjs` for the map and `godot/story-src/novel.mjs` for the chapter sequence. Run the following from the repository root.

```sh
node scripts/bake-world.mjs
node godot/story-src/novel.mjs
godot --headless --path godot --fixed-fps 60 res://tools/test_story.tscn -- novel
```

The runner verifies paths between objectives, drives project actions and checks the final ledger. It teleports between work points and accelerates combat. Use a separate manual playthrough to judge pacing and encounter difficulty.
