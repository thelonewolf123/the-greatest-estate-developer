# Facts from the chapter texts

Shared notes for everyone writing scenes, merged from the five writers' notes and checked against `source-library/the-greatest-estate-developer/001.txt` to `056.txt`. Our own words only; no quotations. Chapter numbers are the book's; the game's quest ids are the first word of each row in `../novel.mjs` (chapter *n* is row *n*). Where the notes disagreed, the chapter text decided. Note: `048.txt` holds chapter 48 *and* a copy of chapter 49 in its middle; chapter 48's real ending (the policy is announced, the viscount throws the onion) is at the very end of that file.

## Names, spellings and speaker labels

One spelling everywhere, in the scenes, the rows and these notes.

- **Kim Suho** (in Seoul) / **Lloyd Frontera** (in the book's world). Speakers `Suho (thought)`, `Lloyd`, `Lloyd (thought)`.
- **Javier Asrahan**: calls Lloyd "Lord Lloyd" or "my lord" (the translation drifts to "Sir Lloyd" from ch. 12; the game keeps "Lord Lloyd", and so do the other knights).
- **Baron Arcos Frontera** (`Baron`), **Baroness Marbella Frontera** (`Baroness`). **Matthias Frontera**, the previous lord (relation not stated).
- **The tavern owner** (`Publican`, never named) and **his elderly mother** (`Publican’s mother`). He looks after her alone; the old woman is his mother, not his wife.
- Knights: **Sir Neumann** (senior knight, traitor), **Sir Ulrich** (weakest; calls the work beneath his honour as a knight), **Sir Conte** (Neumann's follower, no lines), **Sir Bayern** (loyal; speaker `Sir Bayern`, formerly `Corps foreman`; first appears in ch. 8). After ch. 18 only Bayern and Javier remain.
- **Tordes**, the swindler. **Shylo** (gaunt, thin) and **Mitrosh** (round, heavy), the loan sharks; unnamed (`Creditor`) when they first visit in ch. 5.
- Summons: **Ppodong** (hamster, "he"), **Bangul** (small rattlesnake with a bell on her tail, "she"), **Hamang** (pink baby hippo, "it").
- Orcs: **Arosh**, **Chief Akush** (his father), **Akash** (their legendary ancestor). The tribe is the **Iron Sand tribe** (never "Sand and Steel"). Orcs grunt **"kuieek"** at the end of a line; the translation's "squeak", "kwuik" and "squawk" are the same sound. Ppodong never says it.
- **Ruperlan**, the dark sorcerer of **Flogia Gorge**. Herbs: **Tanaria**, **Asonia**, **Insomnia**. **Kargas** (monster; its fang seals a blood alliance).
- **Viscount Lione Lacona** (`Viscount Lacona`), lord of the **Lacona Viscounty** to the south; **Sir Curno** (`Sir Curno`; "Courno" twice in 051.txt is a slip), his senior knight; his unnamed **administrator** (`Administrator`).
- Places: **Frontera**, **Marez Swamp** ("Maritz" in 048.txt is a slip), the **Prona River** ("Frona" once in 053.txt is a slip), **Lake Capua**, the **Eastern Mountains**, **Pano Peak**, **Pesano Peak**, **Cremo City** in the **Cremona** region under **Count Cremo**, the continent **Lorasia**. **Radona** is a dye fruit, not a river or a place.
- The novel Suho read: ***Knight of Blood and Iron*** (later chapters of the translation call it *The Iron-Blooded Knight*). Lloyd's made-up school is "Hanguk University" in ch. 3 and "Korea University, in my dreams" in ch. 54: the same joke, Hanguk being Korean for Korea.
- Ranks: **Sword Expert** (lower, advanced), **Sword Master**, **Grandmaster**. The technique: **Asrahan Technique** (Javier's) and **Asrahan Heart Technique** (Lloyd's System skill).

## RP and relationships, chapter by chapter

The System pays RP for relationship gains with key characters: 18 RP a point for Javier, 10 for the baron and the baroness (residents, Sir Bayern and orcs count too, in amounts the book only totals). Values start very negative: Javier −31, the baron −20. A drop in affinity costs no RP (ch. 54). `scripts/core/powers.gd` `NOVEL_MILESTONES` applies these numbers when each chapter's quest completes.

| Ch | Quest | What happens | RP after |
|---|---|---|---|
| 4 | orders | Javier +2 (−29), +36 | 36 |
| 5 | warrant | Basic Surveying 15, Basic Design 20; baron +6 (−14), +60 | 61 |
| 6 | summon | first draw −50 (Ppodong) | 11 |
| 11 | drill | Javier +1 (−28), +18 | 29 |
| 12 | lesson | Javier +1, baron +2, baroness +3, +68 | 97 |
| 13 | circle | Javier +5 (−22), +90, intimacy bonus +5 | 192 |
| 14 | stance | Tool Mastery: Shovel bought before the duel, −40 | 152 |
| 15–17 | mouse | duel day: baron +20, baroness +20, Javier +2 (−20), Bayern +1, residents +6, +507 (totalled in ch. 19) | 659 |
| 19 | grade | Surveying and Design Lv 2 → Intermediate Lv 1, −540 | 119 |
| 21 | fuel | second draw −70 (Bangul) | 49 |
| 26 | trapped | Javier +6 (−14), +108 | 157 |
| 27 | double | Heart Technique awakened 15, Single Lv 6–10 and Double grade-up 135 | 7 |
| 28–29 | escape | the estate's praise, +500 (stated in 029.txt) | 507 |
| 33 | quarry | Javier +3 (−11), +54 | 561 |
| 34 | footing | fifty seed packs, −50 | 511 |
| 40 | friends | orcs unlocked as a race, +100 | 611 |
| 42 | terms | the rescue becomes known, +300 | 911 |
| 43–44 | bog | the swamp picnic with the baron, +20 | 931 |
| 44–45 | drawing | third draw −100 (Hamang) | 831 |
| 46–47 | boundary | the Marez "miracle": the book says +450 but states 1,131; the game adds 300 | 1,131 |
| 50 | plans | baron +5, baroness +5, Javier +3 (−8), Bayern +2, residents +3, +206 | 1,337 |
| 54 | span | Javier −1 (−9, no RP lost), then +1 (−8), +18 | 1,355 |

Skill levels: Basic Surveying and Design are bought at Lv 1 (ch. 5), reach Lv 2 through the ondol jobs (recalled in ch. 19), tier up to Intermediate Lv 1 (ch. 19) and reach Intermediate Lv 3 as a reward (ch. 50). Tool Mastery: Shovel Lv 1 (bought before ch. 14), Beginner Lv 3 (ch. 50). Asrahan Heart Technique: awakened at Single Circle Lv 5, Double Circle Lv 1 (ch. 27), Lv 2 (ch. 39), Lv 3 (ch. 40); Power Saving Mode (ch. 28).

## Chapter 1

- The novel Suho read is **Knight of Blood and Iron**, an epic whose hero is **Javier Asrahan**: cold, calculating, honourable, later the greatest sword master (Grandmaster) of the continent **Lorasia**.
- **Suho**: civil engineering student, only son of an ordinary family. During his military service his parents were ruined by a **real estate scam**, died leaving huge debts, and everything was seized; he **renounced the inheritance**. He stays in school on low-income scholarships, attends lectures by day and works **part-time jobs** at night, lives in a **2-pyeong** (about 6.6 m²) boarding-house room with yellowing wallpaper, gets nosebleeds from exhaustion, and lives on the boarding house's free rice and kimchi. Walking is his only free comfort. He remembers his mother making dried pollack soup when he came home hungover as a freshman.
- The night it happens he finished his assignments and **stayed up all night reading the novel to relax**. He did not die or get hit by anything in the text: he falls asleep and wakes as Lloyd.
- The **System speaks first**, before he opens his eyes: RP (Relationship Point) System activated; RP is earned by improving relationships with key characters; RP is invested to unlock talent skills; current RP 0. No quest in chapter 1.
- He wakes to **Javier sitting beside the bed**, telling him coldly to wake up. Javier: **silver hair**, stunningly handsome, about twenty, never smiles, smirks with one corner of his mouth. The baron ordered him to **protect (watch) Lloyd**.
- Last night drunk Lloyd wrecked the tavern: **three tables, five chairs, nineteen plates, six candlesticks** and the owner's prized **buffalo horn** decoration.
- **Red seizure notices**, posted yesterday, on the cabinet, the big bookshelf, the snack table, the chair, the bed and the mirror.
- In the novel's story the baron and baroness are cheated by a **swindler**, lose everything and take their own lives **one year from now**; the debt was due in **two years**; five months later Lloyd dies of drink, vomiting blood in his tavern room; Javier buries him and leaves, and the epic begins.
- **Lloyd** in the mirror: **sleek black hair**, handsome. Known as the **Wastrel of Frontera**: drinks from waking, smashes things, abuses and strikes servants. Residents flee from him; Javier calls him a "state of emergency" for the estate.
- **Baroness Marbella Frontera**, dignified, ages beautifully; meets him in the hallway: is he going out drinking again; try not to overdo it. She does not notice the change.
- Suho wants a quiet life as a backwater baron's son, far from rebellions, "a niche market", if the debt can be cleared.
- The walk ends at **his regular tavern**; Javier is disappointed he will not go in to apologise and pay. The tavern owner cares alone for his **elderly mother**, who is suffering in the **late winter cold**. Suho realises nobody here knows **ondol** (underfloor heating; the mansion has fireplaces) and sees a fortune in it. He walks into the tavern.

## Chapters 2 to 14

### People

- **Lloyd Frontera** (Kim Suho inside). Sleek black hair, handsome; to Javier he looks about mid-twenties. Polite and smooth aloud, blunt and money-minded inside. Answers people's suspicion with "that's prejudice". At work he takes off his outer coat and wears a light shirt, work gloves and later a tool belt. From chapter 11 he trains in light leather armour over his clothes, leather elbow and knee guards, a wooden practice sword and a towel round his neck. Training improves his stamina and complexion (ch. 12). **He promises the baron to quit drinking for good** (ch. 7) and keeps it: the soldiers note two weeks without a drink by ch. 12.
- **Suho's past, as these chapters add it**: part-time jobs in a pub (difficult drunk customers, broken bottles), on building sites every school break (a mentor who cursed him daily until Suho swung a shovel at him when he insulted his parents; after that, peace), carrying bricks up four floors, night shifts loading parcels; in the army he was the company's construction machine because he studied civil engineering. As a middle-schooler he spent academy money in PC rooms and promised his mother never to go again. On his last leave from the army his father told him everything was fine; a year later his parents were dead. He grew up on Korean online games and is unbothered by insults.
- **Javier Asrahan**. Silver hair, about twenty, refined noble looks but palms callused hard. Addresses Lloyd as "Lord Lloyd" (the translation switches to "Sir Lloyd" from ch. 12; the game keeps "Lord Lloyd"/"my lord"). Looks away when he lies, and lies badly; his first smile in front of Lloyd is a fake one (ch. 10). Has guarded Lloyd for "the past few months" and despised him. Will help "the weak" (the tavern owner's mother) but refuses to be Lloyd's human excavator for business (ch. 4). Already an **advanced (upper) Sword Expert**, one step from Sword Master, though nobody in the barony knows, not even him. Formed his mana heart in **one day**, alone.
  - **Insomnia**: three years, since he reached upper Sword Expert at seventeen. Cause (unknown to him): **Sword Master Syndrome**, senses abnormally sharpened near the threshold. In the novel he learns the cause two years later and beats it three years after that. He has told no one.
  - **The cure**: Lloyd's monotone engineering lectures. The first one (ch. 10) is on **reinforced concrete** (yield strength of rebar, the 0.003 strain limit, 5,500 kgf/cm², minimum rebar ratio), later ones on concrete, stress and bending moments. He falls asleep in minutes, snores and grinds his teeth. In the novel he first slept by overhearing a droning incantation. Lloyd's threat to stop the "lullaby service" is his lever (ch. 13).
- **The tavern owner** ("Publican" label): bald, weak and frightened, runs a shabby tavern that is his life's work; cares alone for his **elderly mother**. He found Lloyd's politeness scarier than his rudeness. Pays a pouch of coins as thanks once the room works. Not named.
- **The owner's mother**: old, pale, wrinkled hands, early-stage **dementia**, so she says whatever she feels; loves the warm floor.
- **Baron Arcos Frontera**: handsome, middle-aged, tired face. Family has ruled the land **five generations**. Tells his son not to worry, it's a passing storm (ch. 3), exactly as Suho's father did. Two years ago he **sold the family's summer house** to pay Lloyd's academy fees, which Lloyd blew on drink, hooligans and parties. Gives Lloyd the soldiers in exchange for the no-drinking promise, "the last time I trust you" (ch. 7). Before the duel he asks Neumann to go easy, then, seeing the shovel, nods to him to be rough (ch. 14).
- **Baroness Marbella Frontera**: dignified, gracious. In ch. 12 she overhears soldiers gossiping that Lloyd is on drugs, gives them a towel for her son and a gentle warning to mind their topics.
- **The estate administrator** (also "the steward"): handles stores and lumber; hands over timber on Lloyd's list before lunch (ch. 2); issues the written order for the soldiers (ch. 7–8).
- **Frontera's forces**: five knights and a hundred soldiers. Eighty soldiers are lent to Lloyd's construction work, unpaid beyond their wages (a small bonus was suggested).
  - **Sir Neumann**: senior (first) knight, lower-tier Sword Expert ("threshold of Sword Expert"), cares for promotion and money. He sold the barony's information to the swindler who took the baron's fortune, was paid, and was promised more and a post away from Frontera. The strongest knight in the territory in the villagers' eyes.
  - **Sir Ulrich**: 26, the weakest of the five, a low-tier sword user who has only just formed his mana heart; follows Neumann. In the novel he is the first to desert: steals the baron's prized horse and spits in Lloyd's face. Lloyd beats him with a shovel (ch. 7–8): **three teeth** out, cheekbone shattered, lips torn, a shin blow, then knocked out with an upward swing of the flat to the chin.
  - **Sir Conte**: follows Neumann; also deserts in the novel. Not yet seen.
  - **Sir Bayern**: solid build, sturdy presence, honest and diligent, average talent; loyal to the end in the novel (with Javier). Put in charge of the soldiers and later the whole site (ch. 8). His lines use the `Sir Bayern` speaker label (an earlier draft called him `Corps foreman`).
- **The two loan sharks**: one portly with a protruding belly, one gaunt and sickly pale. Notorious; would sell a corpse to recover a debt. In the novel Javier kills both at the baron's funeral a year on and is acquitted. Not named in these chapters; they are **Shylo** (gaunt) and **Mitrosh** (rotund) from ch. 40.
- **Craftsmen**: carpenters, stonemasons, plasterers and others summoned from around the territory; contemptuous until Lloyd's blueprint and lesson (ch. 8).
- **The blacksmith** makes Lloyd's steel weapon to his drawing, baffled (ch. 13).

### The System

- Sound and wording: a "Ding dong" chime, then bracketed lines, e.g. relationship with X **improved/increased by +N**, **Current relationship with X: N**, **RP earned for improving a relationship with a key character**, **Current RP: N**.
- **RP per point depends on the character**: Javier gives **18 RP per point**, the baron and baroness **10 per point** each (Lloyd's own deduction in ch. 12: importance in the story; he wonders whether the parents have hidden roles).
- **Intimacy level**: a separate tier; when it rises with Javier there is a bonus (+5 RP in ch. 13).
- **Relationship values** (they start very negative):
  - Javier: −31 → **−29** (+2, 36 RP, ch. 4) → **−28** (+1, 18 RP, ch. 11) → one more +1 in ch. 12 (implied by the RP total) → **−22** after +5 (90 RP) in ch. 13, plus intimacy level up (+5 RP).
  - Baron Arcos: −20 → **−14** (+6, 60 RP, ch. 5), then +2 (20 RP) in ch. 12.
  - Baroness: +3 (30 RP) in ch. 12.
- **RP balance**: 0 → 36 (ch. 4) → 1 after skills (ch. 5) → 61 (ch. 5) → 11 after the draw (ch. 6) → 29 (ch. 11) → 97 (ch. 12) → 187 → **192** (ch. 13).
- Lloyd ignored the first System voice on waking as a dream; he only takes it seriously in ch. 4–5. No quests, no penalties and no passive skills appear in chapters 1–14 (the "Human Scum" passive in older game text is not in the book).
- **"Skill window"** said aloud opens the menu. It lists **talent skills** built from what Suho already knows ("Detected: knowledge in …"):
  - **Basic Surveying**, **15 RP** (from land surveying and spatial sense, soil mechanics, hydraulics). Small mana cost; reads terrain, area, height differences, soil and water properties by sight. **Max 100 m² per survey** (a 10 m × 10 m grid, like augmented reality).
  - **Basic Design**, **20 RP** (material mechanics, statics, structural engineering, water and sewer, steel and reinforced concrete design, CAD). Small mana cost; projects 3D designs from points, lines and surfaces into a black workspace, imports survey data, auto-corrects physical errors. **Max 1,000 m³ per structure.** Both skills can be upgraded later.
  - No machinery skills: he is a civil, not a mechanical, engineer.
- **Fantasy Creature Random Draw**: **50 RP per draw**; creatures are unique, powerful, absolutely loyal and have various abilities. The draw draws a glowing magic circle on the ground five steps away and a shockwave.

### Ppodong (first draw, ch. 6)

- A hamster: soft fur, tiny limbs, round chubby body the size of a fist. Says only "Ppodong" (variants "Ppodongdong", "Ppododong", "Ptooey" when spitting); Lloyd understands him. Sleeps in Lloyd's pocket.
- Came with a **user manual** (from his cheek) and an envelope of **10 red and 10 blue sunflower seeds**. A **red/blue seed set costs 1 RP**.
- **Red seed**: grows, max **12 hours**. **Blue seed**: back to normal. Large for over 12 hours, he shrinks on his own and is **exhausted for 24 hours**, unable to grow.
- Large, he is about **10 metres tall** (grows explosively, like an airbag: stand back). Skills when large: **Digging (Lv. 1)**, **Earth Compacting (Lv. 1)**, **Pouch Storage (Lv. 1)**.
- Tests: a trench **2 m deep, 20 m long in 3 minutes**; fills it like a vacuum and rolls it flat like a steamroller; stores a **2 m boulder** (several tons) in one cheek and spits it out. Next dawn he opens a yellow-clay pit by the river in 30 minutes.
- Lloyd carries a book, **Introduction to Summoning Magic**, as cover for having a summon.

### Ondol and the business

- The first room (ch. 2–3) stands on the **empty yard behind the tavern**, between the tavern and the owner's house. Contract: client the owner, contractor Lloyd; price: the damage from the brawl written off.
- The yard's soil is grey on top and **hwangto** (yellow clay) a few centimetres down. Lloyd surveys the river for a big clay source.
- Build: layered compaction on a raised pad; room **3.6 m × 3.6 m**; timber frame, roof beams, walls of straw-and-mud plaster on yellow clay (three days); the **gudeul**: firebox mouth (bunengi), winding flues, a pit to catch heat at the far end, chimney; trench walls lined with yellow clay; **thick flat stones by the firebox, thin ones at the far end**; filler stones in the gaps, clay over; three days for the floor. Roof of **red pine panels split with an axe** by Javier (a hand wide, two hands long, a finger thick; sawing would ruin the grain), **charred 3 mm deep** to resist rot (good for ten years). Floor finish: thick clay, paper glued down, soybean oil and resin. One firing keeps it warm **two days**.
- Lloyd says he learned all this at **Hanguk University**, which Javier has never heard of.
- **Model house opening** (ch. 4): the rumours were free advertising; at least a hundred onlookers; a frightened woman is led in first. A brochure offers **Type A** (a separate room in the yard) and **Type B** (tear up the ground floor of the house and install it); both together, **10% off**; sign now and get **five bundles of firewood** free. Lloyd uses people's fear of him to close. Result: **32 Type A and 57 Type B contracts** and a hefty advance. Goal one: an ondol brand across the region.
- The deposit purse covers **one month's interest** (ch. 5). The loan sharks were five days overdue.
- Work system (ch. 7–10): soldiers dig and carry clay (start at one sack each, two within days), craftsmen do the technical work, Sir Bayern oversees; the first house is done, the second faster; Lloyd only inspects daily. A shepherd boy's family already has a heated floor by the duel; a woodcutter has signed for one.
- **Safety routine** (ch. 7): stretching ("one, two"), then the chant tapping the helmet: safety helmets on point, safety gloves on point, safety shoes extra on point; a joke-filled safety sign ending "Think it won't happen to you? Lol". Work groups: group 1 shovels and fills sacks, group 2 carries.

### Law and plot

- **Royal Nobility Act, Article 3, Clause 6**: nobles may protect their status and rights; no one may enter a noble house uninvited. Lloyd uses it to throw the loan sharks out ("show me your invitation"). Nobody enforces it, but it is real; it is what acquits Javier in the novel.
- Neumann's betrayal triggered the fall: he sold the barony's information to the con men who persuaded the baron to invest a large sum and vanished with it. Neumann thinks of the fraudster as a "businessman".
- **The duel** (ch. 9): Lloyd provokes Neumann at the building site at dusk (the "uh-huh" answers, taxi-driver and pizza-delivery jibes) and **challenges him himself**. Date: **one month later**, at the **mansion's training ground**. Stakes: if Lloyd wins, Neumann is stripped of rank and dismissed; if Lloyd loses, he **forfeits his inheritance rights** as eldest son. The soldiers are witnesses. That day the baron had kept Javier away from Lloyd. A duel strips both sides of rank; Javier will not interfere.
- **Mana**: forming a mana heart takes 10+ years with no talent, about 5 for most, about 2 for a genius, 6 months for a prodigy. **Mana sensitivity training** (ch. 12): the teacher's palm on the back; mana sinks below the navel, turns, climbs the spine, crowns the head and wraps the heart; senses sharpen ("HD to full HD"). Lloyd calls it underwhelming to provoke Javier.
- **The Asrahan Technique** (ch. 13): Javier's own unfinished method, named a month earlier: draw outside mana to exceed the heart's fixed capacity (a bucket, a computer's RAM; dragons' hearts are why dragons are overpowered). It kept failing because outside and inside mana clash when merged. Lloyd's fix, from the novel's breakthrough five years later: **keep them separate and rotate the outside mana in a ring around the heart: a "circle"**. Javier forms **three circles** on his first try. Each circle is like an extra engine. In the novel: four circles at Sword Master, five as Grandmaster, six in the final battle, more mana than a dragon heart. Lloyd's cover story for knowing all this: **Javier talks in his sleep** (he never does). Javier then teaches Lloyd the technique for two weeks.
- Two weeks before the duel Lloyd has 97 RP; at the duel he has learned the technique (the book shows one circle in ch. 15).

### The duel morning (ch. 14)

- A clear noon in early spring. Farmers, women, woodcutters, shepherds and soldiers on their day off crowd the training ground; almost all expect and hope to see Lloyd beaten. A young shepherd boy speaks up for him.
- Lloyd walks in with a **shovel made entirely of solid steel, handle included**, declares himself ready to the baron, and calls it his weapon.
- **Stance**: hands wide apart on the shaft, left just under the blade, right at the top of the handle, arms slightly bent, blade tip aimed at the opponent. Javier alone sees it is practised and built for real combat. (Chapter 15 explains it.)
- Neumann starts about **4 metres** away, closes in one leap and swings his **sheathed** sword at Lloyd's left collarbone. Lloyd blocks upward; when Neumann pours mana into his blade, the aura and then mana from his heart are **drawn into the shovel**; Lloyd swats the sword aside and hits his face with the shovel's head. Chapter 14 ends there.

### Running jokes

- Javier "hitting with facts" at 160 km/h; Javier looking away when he lies.
- "That's prejudice."
- Guilt-tripping Javier into labour with the shivering old woman ("because the honourable Sir Asrahan refuses to shovel"), until he says "Give me the shovel."
- Rumours about Lloyd: gone mad, digging his own grave, burying wine, blackmailing the owner (ch. 3); maids think he is mad, soldiers think drugs (ch. 12).
- Korean comparisons: model houses and ads, Kim Yushin's horse, salmon going home, fish where warm and cold currents meet, PC rooms, online-game trash talk, fish-shaped pastry with no filling, smartphones versus flip phones, the soldier as the supply officer's summoned creature.
- The engineering lecture as a sleeping pill; "sleep-talking" as Lloyd's excuse for knowing secrets.

### Who knows what (end of ch. 14)

- Nobody knows Lloyd is Suho. Javier suspects Lloyd hid his abilities all along; he once thinks "another soul" and dismisses it.
- Nobody knows about the System or that Ppodong exists.
- Javier knows Lloyd knows his insomnia and his technique, and believes he sleep-talks.
- The baron learned of the ondol business from Javier (ch. 5), and of Lloyd's sobriety pledge directly.
- Lloyd knows from the novel that Neumann sold the barony's secrets; nobody else does yet.

## Chapters 15 to 28

### People and names

- **Baron Arcos Frontera** (Lloyd's father). Kind, fair, soft-hearted; struggles to punish people he trusted. Hasn't used a sword in **over ten years**, but in ch25 he arms himself (steel-plated brigandine, knee guards, demi-greaves, bascinet helmet, shield on his back, a well-worn longsword) and gallops to the mine. In the rescue he **breaks an arm** and runs a fever, yet stays at Lloyd's bedside.
- **Baroness Marbella Frontera**. Gardens herself (dirt-stained gloves, flower beds behind the mansion). Clasps her hands when anxious. While Lloyd sleeps she runs the estate and visits the soldiers wounded in the ant fight.
- **Matthias Frontera**: the previous lord (the baron's predecessor; exact relation not stated). Tried to open the coal mine **twice**; both tunnels (broken by heating and cooling the rock) collapsed **under 30 m** in and buried the men. He paid **three expensive wizards** for geological surveys whose records pinpoint the coal seams. In the novel Suho read, the baron, just before his suicide, says things would have been different if that mine had worked.
- **Sir Neumann**: senior knight, family served Frontera for **five generations**; low-rank Sword Expert. Hated the backwater, sold the estate's secrets and the baron's tastes to Tordes so the barony would fall and he could leave without being branded a traitor. Tordes promised him a post afterwards. After the duel and the hamster he has nearly every bone broken; the physician says he will never stand or walk again and will be spoon-fed for life. **Expelled** with his family a few days later.
- **Sir Ulrich** and **Sir Conte**: Neumann's followers; expelled with him, **tendons cut** so they can never use a sword. (Ulrich is the knight Lloyd beat earlier.)
- **Sir Bayern** (also "Lord Bayern" in the translation): after the expulsions, one of only **two knights left** (Bayern and Javier). Stands with Javier in the crowd at the sentencing; at the ant crisis he posts soldiers at the tunnel mouth and prepares to seal it.
- **Javier Asrahan**: silver (silver-grey) hair, **blue eyes**, absurdly handsome even sooty. Becomes **deputy commander of the knights** (ch18). An **advanced/high-rank Sword Expert** close to Sword Master who deliberately hides his level out of loyalty to the baron; Lloyd knows and says nothing. Already has a **Triple Circle** (since ch13). Strips his shirt in the tunnel heat; very muscular. Says he has two boxes of love letters; single, devoted to the sword. Addresses Lloyd as "Lord Lloyd". Dry, literal, sometimes savage (the honesty game). Relationship to Lloyd: **−22** after ch13, **−20** after the duel, **−14** in ch26 (first "genuine trust" message). Both **ankles sprained** in the blast; passes out from lack of air at the end; wakes before Lloyd. By ch29 his triple circle has healed the ankles in four days.
- **Tordes**: the swindler. A young merchant who seemed ambitious and honest; recommended land that was cheap now and sure to soar; the baron bought it with estate money plus heavy borrowing; the land existed **only on paper**; Tordes vanished. He won the baron over with gifts tailored by Neumann's information: **mahogany furniture**, **shirts trimmed with eagle feathers**. His letters to Neumann bear a **magical seal** proving authorship.
- **Rosalia**: someone (probably a sister or daughter) whose school fees one tunnel worker hopes to pay with his bonus. Only a name in his thoughts.
- The estate also has: a **physician**, blacksmiths, stonemasons, miners, the **engineering corps** (two squads of 30 soldiers, 60 men; "Engineer Squad One/Two").

### Lloyd

- Calls the duel weapon set his **four weapons**: (1) the single **mana circle** from Javier's technique, which drains an opponent's mana through weapon contact and feeds it to Lloyd; (2) a **shovel of solid steel, handle included**, forged by the estate blacksmith to Lloyd's drawing; (3) **Tool Mastery: Shovel**, bought for **40 RP** before the duel; (4) Korean army **bayonet drill**, combined with Javier's basic swordwork.
- He used shovels in the army (where, as a civil engineering student, he spent his service on maintenance: grass, fences, drains, roofs, greenhouses, sheds), and on day-labour building sites. Especially good at mixing mortar by hand with a shovel. Carried cement and bricks up villa stairs.
- Boarding-house memory: someone kept stealing his braised beef from the shared fridge; he asked politely and it went on. Lesson: forgiving too easily gets you used.
- Cover story for his summons: he has carried a **basic summoning book** for a month, so people think he taught himself summoning magic. Nobody knows about the System.
- Lectures put Javier to sleep every night (now soil-testing lectures: plastic limit, liquid limit). Lloyd uses this as leverage ("shall I stop the service?").
- Townspeople now greet him warmly; Javier says they see him as a hero / capable heir. After the mine, stories spread that he evacuated the workers, went into the nest and carried his knight out.
- Sleeps **four days** after the escape. Physician: only strained muscles and ligaments.

### System, RP and skills

- RP history: **192** after ch13 → −40 (Tool Mastery) → the duel day gives **+507 RP** (relationship gains: baron +20, baroness +20, Javier +2, Bayern +1, residents +6) → **659** at ch19 → upgrades → **119** → summon −70 → **49** → +108 (Javier +6, ch26) → **157** → awakening and levels → **7** → +500 for the estate's praise (stated in ch29) → **507**.
- **Tool Mastery: Shovel Lv 1**: while using a shovel, stamina use −10%, speed +5%, striking force +5%, chance of dropping it −20%. Upgrade to Lv 2 costs 15 RP (not bought).
- Skill upgrades cost **10 RP** for the first level and **+5 RP more each level**. Basic Surveying and Basic Design go from Lv 2 to Lv 10, then one more level = **tier up to Intermediate**.
  - Basic Surveying Lv 2: 121 m² per use; Lv 3: 144 m². Basic Design Lv 2: 1,331 m³; Lv 3: 1,728 m³.
  - Skills can be used about **ten times a day**; past that, dizziness and fatigue, nearly a day to recover.
  - **Intermediate Surveying Lv 1**: 1,600 m² per use (a 40 × 40 m square). Option 1 **Land Appraisal** (estimated price per unit area, ±5%). Option 2 **Underground Scanning** (up to **5 m** deep: soil, groundwater, buried resources; also gas pockets and cavities). Lloyd's eyes glow faintly blue when he surveys.
  - **Intermediate Design Lv 1**: 64,000 m³ per use. Option 1 **Blueprint Printing** (prints the design onto paper). Option 2 **2D Floor Plan Projection** (plan lines laid over the ground, visible only to him).
  - Land in the town centre (tavern, shops) appraises at **under 1 gold** per unit area.
- **Random Summon**, second attempt: **70 RP** (with 119 RP, YES/NO prompt), done at night in Lloyd's room after Javier is asleep; light and a magic circle on the floor.
- **Seed sets** (one red, one blue): **1 RP** each. Scarce; that is why Ppodong is benched during the tunnel.
- **Talent Skill Awakening** (a menu in the skill window): turns real talents into skills. In ch27 it detects mana absorption, processing and amplification and offers the **Asrahan Heart Technique** for **15 RP**.
  - Awakens at **Single Circle Lv 5**, amplification **120%**; each level +5% and +5 RP cost (Lv 6 costs 10, Lv 7 15 … the grade-up from Lv 10 costs 35).
  - **Double Circle Lv 1**: amplification **200%**; next level 100 RP. The second circle sits **at a right angle** to the first, so the heart looks wrapped in a cross.
  - Option ① **Energizer**: no fatigue for **10 minutes**, once a day.
  - Option ② **Potential Burst**: amplification ×3 (**600%**) for **20 seconds**, once a day; afterwards exhaustion and **no Heart Technique for a day**.
  - Option ③ **Power Saving Mode** (unlocked in ch28 for surviving by unusual means): keeps the technique faintly running even when exhausted, amplification fixed at **10%**, circles turning at about a tenth of normal speed.
- Message style: short bracketed lines; "Ding-dong" chime. Relationship messages name the character, the change and the new total, then the RP gained and current RP. No System **quests** appear in chapters 15 to 28.

### Creatures

- **Ppodong**: hamster summon. Says only his name ("Ppodong!", "Ppododong!"). Plump, round head, cheeks that wobble like rice cakes, tiny paws, a musty smell. Enlarged by a red seed to about **10 m** long/tall and **25 tons**; uses his belly to crush (the "mouse" on Neumann), digs like an excavator and rolls like a road roller. Loves walnuts. Javier formally introduces himself to him. Left bored at the mansion for ~20 days, he takes on the baroness's request to stop the **mice** wrecking her flower beds; the mice only squeak and can't understand him, so he wages war on them; chasing the **mouse leader** he runs all the way into the mine and the anthill, hears Lloyd's breathing and digs through to him. Bites Lloyd's nose on request to wake him.
- **Bangul**: second summon, a **rattlesnake** "of cartoon proportions": about **10 cm** long, plump, head as big as the body (1:1), big round bright eyes, a sassy grin, a **golden bell tied with a ribbon at the tip of her tail** that jingles. Says "Bangul!" / "Ppa-Bangul!". Mostly "she" in the text (once "he"). **Colour not stated.** Came with a pouch in her mouth: ten seed sets and a user guide. Red seed: grows to about **5 m**, for up to **12 hours**; overstay → exhausted, back to small size, can't grow for 24 hours; blue seed shrinks her. Skills: **Earth-Eating Lv 1, Accelerated Digestion of Earth Lv 1, Steel Excretion Lv 1**. She eats earth and rock and fires from her rear a **red-hot rod of rebar about 10 m long and thumb-thick**, perfectly even. Children gather at the mine for her "show". Knocked out by the blast, carried in Lloyd's pocket.
- **Beast ants**: from the **wastelands beyond the eastern mountains**; villagers scare children with "wolf-ants". Each stronger than a wolf, fearless, coordinated, in huge numbers; paralyse and store prey for larvae. Soldier ant head **about twice a watermelon**, mandibles wider than a man's arm is long, club-like antennae, clear fluid, shriek. Their tunnels are about **2 m** across and dug very fast; they heard the excavation and dug toward it. The nest is lit by **bioluminescent mushrooms**.
- **Queen ant**: head twice a soldier's, body fills the tunnel, mandibles longer than a longsword, antennae that hit like sledgehammers; roars. Javier, with three circles, fights her to a standstill. Her body corks the methane blast and shields Lloyd and Javier.

### Places and works

- **Training ground** next to the mansion: duel and sentencing in front of hundreds of residents; the baron sits on a raised platform with a table.
- **The road** ("All roads lead to Rome", modelled on the **Via Appia**): from the **estate's main gate** in a straight line through the **town centre and market** to the **eastern mountains**. Trench 13 m wide, 1.5 m deep; layers of river sand 30 cm, egg-sized gravel 30 cm, fist-sized stones 30 cm, walnut-sized pebbles 30 cm, fine sand 20 cm, then large flat paving stones fitted like a puzzle. Carriageway **6 m**, crowned; drains **50 cm wide, 20 cm deep**; **3 m sidewalks** both sides; no trees near it. Built before the **spring rains** (over ten days of rain); it is the only road that stays dry.
- **The sign** at the road's end: construction site, bituminous coal mine, no unauthorised farming (ch20 says excavation), by order of the lord's son. Running joke: village grannies plant peppers and cabbages on any empty plot.
- **The coal mine**: bituminous coal under the eastern mountain. Built with the **shield method**: a steel cylinder about **3 m** across, like a can on its side, open at both ends; Bangul's seat at the front, honeycomb bracing, workers behind; Javier cuts Bangul's rebar with his longsword, blacksmiths bend and tie it into cylindrical panels; engineers push the shield forward **1 m** at a time with a lever. Forced ventilation: a forearm-thick metal pipe fed by a hand-cranked fan at the entrance. Hot as a sauna at the face; shifts of blacksmiths and engineers. When the seam is reached the shield is dismantled and replaced with support pillars and plates.
- **Ondol** coverage passes **30%** of homes in spring. Lloyd's plan: ondol creates a firewood shortage by winter; then sell coal; later export both.

### Who knows what

- Everyone saw Lloyd beat Neumann and the giant hamster; the baron read the letters. The crowd thought "a mouse" meant mercy; only Javier suspected a trick.
- Javier knows Lloyd planned the firewood shortage and coal sales from the first ondol contract; he calls him cunning, then accepts the plan.
- The baron approved the shield method on condition Lloyd stays out of the tunnel; Lloyd argued him out of it.
- Javier told the baron and baroness what happened in the nest. Nobody knows about the System, the RP or that the methane was found by a skill.

## Chapters 29 to 42

### Names and spellings

- **Arosh** (young orc warrior, son of the chief). Calls himself "Arosh the Brave". Claims to be the "thirty-forty-fifth" descendant of the great orc **Akash**, which he works out as forty minus thirty plus five, i.e. the fifteenth.
- **Akush**, chief of the tribe, Arosh's father ("Chief Akush").
- **Akash**: the tribe's legendary ancestor, also called Grand Chief Akash. Centuries ago an unknown human girl is said to have won his respect; until Lloyd, that was the only human honoured this way.
- The tribe is the **Iron Sand tribe** (not "Sand and Steel"). Its village lies in the **eastern wilderness / wasteland** beyond the **Eastern Mountains**, about ten days' march from the estate.
- **Ruperlan**: the dark sorcerer of **Flogia Gorge** (also called "black magician" in the text).
- **Shylo** (thin) and **Mitrosh** (fat): the two moneylenders ("loan sharks").
- Herbs: **Tanaria** (ground dried leaf, cures beast-ant paralysis), **Asonia** (sleeping gas extract), **Insomnia** (a white leaf, the only antidote to Asonia, fiercely spicy).
- **Kargas**: a colossal monster only the bravest orcs hunt; its fang is the token of a blood alliance.
- Places: **Flogia Gorge** on the eastern slope of the mountain range; **Pano Peak** and **Pesano Peak** on the route over the mountains; **Cremo City**, trade hub of the **Cremona** region, which includes the Frontera estate. The novel's **Wall of Namaran** is where Javier invents Confined Blasting in the original story.
- The novel inside the novel is called *The Iron-Blooded Knight* in this translation (chapter 1 has *Knight of Blood and Iron*; same book, and the game uses that title throughout).

### How orcs talk (running joke)

- Every orc ends sentences with a pig-like grunt. The translation spells it inconsistently ("kuieek", "squeak", "kwuik"). In our scenes we use **"kuieek"** everywhere, usually after a comma at the end of the line. Not "oink".
- Orcs think about everything in terms of muscle and training: crying wastes nutrients and shrinks muscles; spoiled meat means bellyache, no training, muscle loss; "leg day" is how they celebrate; mining is exercise; they want to go to Frontera to teach weak humans to work out.
- Orcs repay debts and settle grudges with their lives. A non-warrior cannot command orc men: you must pass the rite (hunting beast ants) and be recognised by the chief.
- "Great Nose" is Arosh's top compliment (a big nose breathes well, so you never tire).

### Appearance (for modellers)

- **Orcs**: "pig-headed" monsters in the novel; big fangs/tusks; huge, all muscle. Skin colour is **never stated** in these chapters.
- **Arosh**: young, enormous, built like a wild boar, calves as thick as lamp posts, hands the size of a pot lid, big fangs.
- **Akush**: even bigger than Arosh; arms like pythons, legs thicker than telegraph poles, massive chest, heavy eyelids, thick brows, **deep green eyes**. Strong enough to punch a contract ten centimetres into stone; somewhere between an advanced Sword Expert and a Swordmaster in strength, without mana.
- **Javier**: silver hair, **icy blue eyes**, pale skin. After ch35 a burn scar (red and blue, fire and frost) on his **left forearm** from Ruperlan's curse circle; it should heal in a few days.
- **Lloyd**: black hair. Works shirtless on site and wears a tool belt.
- **Ruperlan**: black robe; once an ordinary mage on a small estate, a husband and father. Age and face not described.
- **Shylo**: gaunt, wiry, pale, pointed chin, sneers. **Mitrosh**: round, heavy, protruding belly, fleshy cheeks, heavy jaw, small eyes sunk in fat.
- **Queen ant's head**: black, glossy, bulbous, about the size of an exercise ball; mounted on Lloyd's bedroom wall, later carried east by Javier.
- **Orc treasure gym**: a gilded statue of about half a ton (the "lightest", for warm-ups), a chandelier used as a weight, a pearl-studded beam as a bar, a chest of gold coins as a kettlebell.

### System, RP and skills

- RP running total: 507 on waking (ch29, after +500) → 561 (ch33: Javier +3 favourability, now **−11**, +54 RP) → 511 (ch34: 50 seed packs) → 611 (ch40: Race Unlocked, +100) → 911 (ch42: social achievement, +300).
- Lloyd's rule after the collapse: hoard RP as his trump card; don't spend recklessly.
- **Seed packs**: one red and one blue sunflower seed per pack, 1 RP a pack. Red makes Ppodong about ten metres tall; Bangul also grows on red seeds.
- **Asrahan Heart Technique** (Lloyd): Double Circle Lv 1 at the start. Options: ① **Energizer** (no fatigue for 10 minutes, once a day), ② **Potential Burst**, ③ **Power Saving Mode**. Ch39 → **Lv 2, 220%** (next level 120 RP), ch40 → **Lv 3, 240%**, both earned by inventing the ice-making use, not by spending RP.
- Ice-making: Lloyd puts his hands in water and lets the circles take in only the "warm" mana, breathing the heat out. First block took an afternoon; later one every 15 minutes.
- **Race Unlocked** window (ch40): Chief Akush accepts him as a true friend; orcs now count as equals; RP can now be earned from orcs; +100 RP. Before this, Arosh's gratitude gave no RP.
- Ch39 notice: the rescued soldiers are moved; only they know for now, their stories will spread on return. Ch42: a month later the whole estate knows → +300 RP.
- Skills Lloyd uses by name: Surveying (eyes glow faintly; can draw lines on the ground only he sees), intermediate design.
- Javier has **three circles** (Triple Circle); his fast healing comes from it. He is an **advanced Sword Expert** now (Swordmaster only years later in the novel). He can cut about a metre of rock with one stroke.
- **Confined Blasting**: spin the circles at full speed and force two to collide, keeping a third around the heart; the shock runs down the sword and blasts inside whatever it pierces, about 10 metres deep. Lloyd teaches it in ch33; Javier gets it on his first try. Lloyd can't use it until he has a third circle.
- Detecting magic circles: run the Asrahan technique while walking; ambient mana flows in evenly, so a sudden clump of mana means a hidden circle. Directions are given by clock face.
- No [Quest] windows appear in chapters 29 to 42.

### Events and who knows what

- Ch29: Lloyd sleeps four days; Javier sits by his bed (took over from the baron). Javier's ankle is healed. The seizure notices are gone: ondol income now pays the monthly interest; the principal is untouched. The mine is finished (last support beam, bonuses for everyone). Lloyd and Javier spend 16 days inspecting the old anthill for safety; find an orc sword, then the paralysed orc in the lowest storage chamber.
- Ch30: Maids scream, baron runs in in pyjamas; Lloyd offers him cold water. Estate physician identifies the venom from the blue nails and cures it with Tanaria. Arosh refuses to send 120 workers because Lloyd isn't a warrior. Lloyd claims a joint kill of the queen ant (he killed her with the methane blast; the sword was found far from her). Javier knows it's a con.
- Ch31: The baron allows the trip only with at least 30 soldiers; Lloyd takes 30 men of the engineering corps plus Javier. Akush names Arosh a warrior, then Lloyd an honoured warrior, then demands leg day. Lloyd can't lift the statue, sees the pit for spoiled meat, and offers a cold store instead. He remembers that in the novel Javier defeated an orc tribe by disrupting its hunting.
- Ch32: Contract terms: (1) Lloyd builds the ice store; (2) the tribe recognises him as a warrior and pays; (3) payment is the exercise gear they use now (the treasure); (4) Lloyd gives back stone gear of the same weight. Design: door south, store room north, half underground, arched roof, hollows with vents to let warm air out, retaining walls to funnel winter wind. Materials: local clay and limestone; rice husks, straw and sawdust from the estate; local thorny grass for the roof; granite.
- Ch33–34: Granite is quarried west of the orc village by Confined Blasting; Ppodong carries cubes in his cheeks and digs a 7 m pit; Arosh and 20 engineers shape stone. The engineers get hurt lifting; Arosh is away hunting; an old orc and then a dozen more take over, coaching Lloyd's form while he pretends to be weak. Walls in under a day, arch in under two.
- Ch35: Ten soldiers sent home for insulation never return. Javier scouts for three days, finds an estate work glove and straw in Flogia Gorge, is burned by a curse circle at the cave. Lloyd recognises the dungeon from the novel (Javier clears it years later; the sorcerer is Ruperlan) and goes at once.
- Ch36–38: **Only Lloyd and Javier** enter. Lloyd blocks a poisoned arrow with his shovel. Steel walls trap them front and back; Asonia gas. Lloyd chews Insomnia leaves; Javier is barely drowsy (insomnia; Lloyd's lectures work better). Lloyd digs under the wall with Energizer, Javier blasts up. Ruperlan's acid is split by sword wind; 50 enhanced ghouls are cut down at once. Prisoners: **20 soldiers** (the 10 sent home plus 10 more the estate sent later), starved but alive. Ruperlan's chest opens only to his own living blood. Javier cites the law: repeated murder, proven by evidence/testimony/confession, more than ten witnesses → a noble may execute at once. Lloyd orders it and turns away. In the novel, Javier once spared Ruperlan, who returned to killing and was beheaded later.
- Ch39–40: Lloyd carries a weak soldier's load and nags him all the way home; Javier tells the soldiers they owe Lloyd their lives. Ice store finished (insulating paste, lime-clay waterproofing, earth mound, capped chimney, thorny grass). Ppodong and Bangul fetch stream water; Bangul must not turn it to steel goo. Akush's teasing joke about Lloyd's weakness. Payment: orc gold and silver for granite weights and pull-up bars made of Bangul's steel. 120 orc volunteers. The return party: Lloyd, Javier, **40** engineering corps soldiers, 120 orcs; ten days.
- Ch41–42: Shylo and Mitrosh came with the baron's permission this time (in ch5 Lloyd threw them out for trespassing without an invitation; in the novel Javier kills both at the baron's funeral). Their offer: the mine for three months of interest. Lloyd's demand: partial repayments allowed, interest reduced as the remaining debt falls. Arosh brings a Kargas fang from Akush: blood alliance between Frontera and the Iron Sand tribe, which makes Frontera part of the **Orc Union**; the baron accepts. The lenders sign and seal. Lloyd refuses to wipe the debt by threats because that would be a crime. A painter is called for a commemorative picture.
- Ch42 numbers: the orc treasure could pay about **20%** of the debt; with Bangul's steel bars (rebar) about **30%** of the principal; it must be sold for gold coins in Cremo City, and the baron will find merchants first. Orc miners: four teams of 30 named **Chest, Back, Shoulders, Lower Body**; 24-hour day/night shifts for six days, the seventh day everyone rests, teams swap day and night every six days; five engineers per team as safety officers; extra ventilation shafts, dust masks, no overtime, baths at the mine entrance, lodging; the estate warehouse enlarged. Set-up takes a month. Orcs eat enormously: food lasts now, crisis by the year after next. Lloyd's plan: farm the abandoned swamp in the south with vertical drainage.

### Running jokes and voices

- Javier: formal, terse, dry, deadpan jokes he has to label as jokes. Calls Lloyd "Lord Lloyd". Asks what Lloyd's odd modern words mean ("putting it on", "prickly", "robot vacuum", "bingo"). Insists he has never assaulted Lloyd (two slaps in the anthill, not three). Secretly depends on Lloyd's lullabies / engineering lectures to sleep and is ashamed of it. Refuses ever to call Lloyd "brother". Plans to call Lloyd a "mole".
- Lloyd with Javier: cheeky, teasing, calls him "Javier"; with clients and lenders: smooth and smiling; inside: money, safety, Korean memories (rushed, unsafe work sites; his father bowing to debt collectors; lenient courts; spicy food; mukbang; selfie).
- "Anyone who pays is a client": Lloyd treats orcs as clients and works carefully to keep their trust.
- Javier's relationship with Lloyd is still **negative (−11)** at ch33.

## Chapters 43 to 56

### Names and spellings

- **Marez Swamp** (the translation slips to "Maritz" inside 048.txt; use Marez). After reclamation: the Marez farmland / reclaimed land.
- **Viscount Lione Lacona**, lord of the **Lacona Viscounty**, which lies **south** of Frontera (not upriver to the west). Marez sits between them: the **north half belongs to Frontera, the south half to Lacona**.
- **Sir Curno**, Lacona's senior knight (spelled "Courno" twice in 051.txt, "Curno" eight times in 052.txt; use Curno). He is the rude knight on the black horse in chapter 47; his name is first given in chapter 51.
- **Sir Bayern** (also "Lord Bayern"), the knight who leads the combat engineers under Lloyd. His lines use the `Sir Bayern` speaker label.
- **Prona River** (once "Frona" in 053.txt; use Prona): the river that flows from the south through Lacona and then through Frontera. North of Frontera there are only barren gorges.
- **Radona** is a **fruit**, not a river or a place. Lacona boils its juice down to a concentrate to dye cloth. It contains a mild poison that causes headaches.
- **Lake Capua**: a clear alpine lake halfway up the **Eastern Mountains**, fed by snowmelt all year; part of the territory of the **King Stoma**, a fierce monster that is dormant for roughly the next fifty years.
- **Count Cremo**: the regional overlord of the **Cremona** region (which includes Frontera); slow to act and open to bribes. **Cremo City** is the region's trade hub (from ch. 42).
- **Hans**: an orchard owner who has tenant farmers (ch. 49).
- The continent is **Lorasia** (the translation writes "Loracian").
- The novel Suho read is called *Iron-Blooded Knight* in these chapters (*Knight of Blood and Iron* in ch. 1; same book; the game uses *Knight of Blood and Iron*).
- No maid is named in these chapters. The viscount's **administrator** (unnamed) reads him the leaflet and later fetches Lloyd at the gate.

### Looks (for modelling)

- **Hamang**: a tiny, chubby, **pink baby hippo**, round everywhere (body, head, rump, legs), small enough to sit in two palms, one-hand arm span, with **soft downy fur on its sides** (the baron's description). When it drinks it swells like a **water balloon**: 50 m wide at first (One-Shot Lv. 1), 60 m after One-Shot reaches Lv. 3. It rolls when full. It has no separate giant form and does not eat sunflower seeds. The text calls Hamang "it" (Lloyd once says "good boy"); avoid gendered pronouns.
- **Ppodong**: hamster with big cheek pouches; with a red sunflower seed he becomes about **10 m** tall and weighs several tons. Used as a dump truck (spits soil and sand from his pouches), roller and digger. The text uses "he/his".
- **Bangul**: "she"; has a **plump tail with a bell at its tip** that jingles when she wags it; after eating soil she produces **glowing red-hot steel from her rear**, which blacksmiths shape into rings and rebar. Her stomach can also carry tank-loads of water.
- **Viscount Lacona**: a **goat-like beard (goatee)** that twitches when he is annoyed; loves luxury; wears an **ostentatious cape** even in late-summer heat; rides a **white horse**; strong, muscular fingers (he throws like a pitcher). Lives in a **mansion** with an audience chamber, gate guards and an administrator; his villages smell of cooking at supper time.
- **Sir Curno**: **short but solidly built**, sharp gaze, simple clothes, a sword at his waist, an expert rider on a **black horse**. About **twenty knights** ride with the viscount.
- **Sir Bayern**: a knight with a solid build and a sturdy presence (from ch. 8).
- **Javier**: silver hair (ch. 1); orphaned by war at **five**, taken in by Baron Frontera, has only ever trained with the sword.
- **Baron Frontera**: wears oiled knee-high boots and carries a short travelling sword into the swamp.
- **The combat engineers**: now veterans, sun-browned and tireless, with **embroidered badges on the left chest** for each project: a heated stone (ondol), a flat road, a deep pit (mine), a rectangular chamber (icehouse), a levee (Marez).
- **Orc miners**: huge and muscular; the giant bamboo is "thicker than an orc warrior's torso". They swing great axes.
- **Marez after reclamation**: bare **yellowish-ochre** soil with scattered weeds, a web of drainage channels, levees with grass sod on gentle slopes, and a **wooden waterwheel** driving **six screw pumps** at a collecting basin.
- **Temporary reservoir**: a rectangular pit **50 m × 100 m × 2.5 m**, lined with flat stones and plaster, floor sloped to a drain plugged by an orc-placed boulder "the size of a lift".
- **Aqueduct**: **three tiers of limestone arches, 17 m high and 82 m long**, across a gorge about **80 m** wide with steep cliffs, carrying giant-bamboo pipes bound with **steel rings**. The rest of the line is buried bamboo pipe bedded on stone and lime mud. A steel intake gate with a **woven bamboo filter** at Lake Capua; a "purification facility" at the estate end.

### The System in these chapters

- No quests are given in chapters 43 to 56. The System only announces unlocks, rewards and limits, in short bracketed messages.
- Ch. 43 end: overcoming limits with wisdom and determination unlocks a new skill option.
- Ch. 44: **Design option ③ Simulation Mode** (load survey terrain into the design space and watch physical changes; Lloyd drags contour lines like a terrain editor). The design space is **visible only to Lloyd**; to others he seems to wave his arms at nothing.
- **Random draw** (title "Fantastical Creature Random Draw"): third draw costs **100 RP** (about 1.5× the second); fourth would cost **150 RP**; the draw works **once per day** (the lock showed 23h 47m 16s). Summoned creatures pledge absolute loyalty and only obey Lloyd.
- **Hamang's manual** comes out of its mouth as a crumpled note: lovable baby hippo; lifelong loyalty, never abandon it; eats no sunflower seeds; no giant form; skill **One-Shot (Lv. 1)**. One-Shot reaches **Lv. 3** after Marez (capacity nearly doubled).
- Ch. 46/47: residents moved by the "miracle": **+450 RP**. The book then states a balance of **1,131**, which does not add up from 831; ch. 50's numbers agree with 1,131, so treat the +450 as the slip. The scene shows the +450 window; `powers.gd` adds 300 so the game's balance matches the stated 1,131, 1,337 and 1,355.
- Ch. 49 end: monumental construction achievement; a milestone for Lorasia's civil engineering, to be recorded in the kingdom's architectural history; special reward to follow.
- Ch. 50 rewards: **Intermediate Surveying Lv. 3** (3,600 m² per use; options ① Land Price Assessment, ② Underground Scanning); **Intermediate Design Lv. 3** (216,000 m³ per use; options ① Blueprint Output, ② Floor Plan Display, ③ Simulation Mode). **Floor Plan Display upgrades from 2D to 3D**: a full-size hologram on the real ground, **visible only to Lloyd**. **Shovel Mastery Beginner Lv. 3** (20% less stamina, +10% speed and power, 30% less chance of dropping the shovel). Relationship: baron +5, baroness +5, Javier +3, Sir Bayern +2, residents +3, together **+206 RP → 1,337**.
- Ch. 54: affinity can fall without costing RP. **Javier's affinity is negative**: −1 to **−9** ("insincere answer"), then +1 to **−8** with **+18 RP → 1,355**. Lloyd plans to farm RP by letting affinity drop and winning it back.

### RP running total

911 (end of ch. 42) → +20 for the swamp picnic with the baron → **931** → third draw −100 → **831** → (+450, see above) → **1,131** → +206 → **1,337** → +18 → **1,355**.

### Running jokes and voices

- **Textbook lullabies**: Lloyd recites civil engineering textbooks (levee drainage, packed drains, plastic board drains) to put the insomniac Javier to sleep, and now uses it to win arguments (sit in the armchair and I'll eat). Waking Javier each morning has become Lloyd's job.
- **Javier's deadpan insults**: "rather like your looks", the not-handsome finger, "petty, holds grudges, hates losing". He calls Lloyd "Lloyd", "my lord" or "Lord Lloyd". He refuses ever to call Lloyd "brother" (ch. 42).
- **The onion**: Javier, on Lloyd's orders, secretly grew onions at Marez from the start ("your onions will protect Marez"). One onion proves the "one harvest" condition of **Article 321** (Special Provisions for the Cultivation of Wasteland). Lloyd ties it to the viscount's saddle; the viscount later smashes it against his office wall.
- **Lloyd's two faces**: smiling showman in public, ruthless salesman at the contract table ("five hard years… a chance like this won't come twice"), money-counter inside; loves anything free.
- **Korea**: day labour on construction sites, days with no work, studying on days off; a café coffee for group work was unaffordable; a paid drug trial; the only welcome came from the lady at the kimbap shop below his boarding house; fine dust without a mask. Lloyd tells Javier his knowledge comes from "**Korea University**, in my dreams".
- **Orc speech**: orcs end lines with a grunt (the translation writes "squeak", "Kwuik" in ch. 42 and "squawk" in ch. 55); the scenes write it "kuieek" everywhere, as in chapters 29 to 42. They treat all work as exercise; the four mine teams are named Chest, Back, Shoulders and Lower Body (ch. 42).
- **The baron** is a natural writer: his proclamation moves the whole estate to volunteer (Lloyd jokes he would be a hit web novelist in Korea). He memorised Hamang's looks in loving detail. The baron and baroness flirt shamelessly even with headaches.
- **The baroness** overfeeds Lloyd (more meat, never salad).
- **Lloyd's safety briefings** before each job: pairs in the swamp, a break every hour, **salted water** (or a day off the bonus), no peeing in Hamang's swamp (portable toilets, or the brig), teams of 20 (10 humans + 10 orcs) in the mountains, overconfident veterans get hurt first.

### Events and who knows what

- **Ch. 43**: the baron insists on joining the first survey alone with Lloyd, with a packed lunch of **boiled eggs and honeyed tomatoes**, Lloyd's childhood favourites. Neither manages to say what they feel. Twenty days of surveying; a 4 m × 4 m mud model in the backyard; it is **summer**.
- **Ch. 44–45**: five days in Simulation Mode; night draw in the backyard with Ppodong and Bangul watching (Javier asleep); Hamang drinks part of the swamp the same night.
- **Ch. 46**: **120 combat engineers** (the corps has doubled). Javier's mana sword strikes make holes **50 cm wide, 10 m deep, every 4 m**; Sir Bayern's team inserts **11 m hollow bamboo poles**; Ppodong supplies river sand (sand drains); Ppodong rolls and Hamang drinks through the bamboo "straws". First sector ten days, later six; Marez is dozens of small swamps worked in sectors; **three months** in a dry summer.
- **Ch. 47**: late summer; Lloyd plans **waterwheel-driven screw pumps** (his model is Kinderdijk, without windmills) because consolidated peat has sunk below the surroundings. The viscount arrives in person and claims the south half before **over a hundred witnesses**.
- **Ch. 48–49**: the **Marez Farmland Settlement Encouragement Policy**: three years of free seed, no taxes and one meal a day per household after a failed harvest; in small print, settlers must stay **five years**. The viscount, furious, summons his **dye workshop supervisors**. Rain demonstration with six screw pumps; tenant farmers sign with **thumbprints**; every contract is signed that day.
- **Ch. 50**: about **half a year** since Suho arrived. In the novel's original timeline the baroness would now be sick with **tuberculosis** after working as an unwelcome guest; she and the baron later take their own lives in the manor's dining hall. That will not happen now. Next morning Lloyd, Javier and a maid all have headaches.
- **Ch. 51–52**: early autumn; everyone in the estate has headaches; a shepherd boy's sheep and dogs refuse to drink. Lloyd deduces the Radona dye poison. Sir Curno openly admits the threat; the baron nearly gives up half of Marez. Lloyd throws Curno out, proposes a **water supply system** (Roman aqueduct, claimed as his own idea) and Hamang as a stopgap, and asks the baron for a **proclamation**. Most able-bodied residents volunteer.
- **Ch. 53**: humans and orcs build the reservoir in **half a day**; Lloyd and Javier ride **one horse** south past Marez and **around** Lacona to the clean upper river, with Hamang rolling behind. Lloyd refuses to harm Lacona's commoners. Only Lloyd can command Hamang, so the reservoir is a stopgap. Next day: survey to Lake Capua. In the original novel Javier, wanted for killing **two loan sharks at the baron and baroness's funeral**, hid at Lake Capua for a month.
- **Ch. 54**: several days of survey and nights of design (landslide and earthquake simulations). The first aqueduct in the continent's recorded history.
- **Ch. 55**: 120 engineers + 120 orcs in twelve teams; team 13 (60 men) under Javier builds the aqueduct; Javier's confined blasting splits the limestone. **Nearly two months**; finished in a **late-autumn drizzle**. Lloyd lays the last pipe with **Javier, Sir Bayern and Arosh**. Flow kept between 0.5 and 3.0 m/s. No leaks. Lloyd: time to collect payment.
- **Ch. 56**: Lloyd leaves Sir Bayern to finish up (count men and tools, clear food waste from the intake station) and promises to be back for the completion party. He walks **3–4 hours** to Lacona with Javier, unannounced, and is admitted at once. The viscount is visibly stressed. Lloyd asks whether his **dye workshops** have been struggling; the viscount realises Lloyd is the cause. **The chapter ends there; what Lloyd did is not yet told.** Lloyd says he does not want mere compensation.
