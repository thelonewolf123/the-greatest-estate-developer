# Novel scenes

Each file here (`scenes-13-14.mjs`, `scenes-15-28.mjs`, `scenes-29-42.mjs`, `scenes-43-56.mjs`, and `scenes-01-12.mjs` for the opening, which is played more than read: see the rules at its top and docs/manhwa-direction.md) exports one object keyed by the chapter id used in `../novel.mjs` (the first word of each row, for example `contract`, `ondol`). `../novel.mjs` merges these into `data/story/novel.json`. Whatever a scene file leaves out falls back to the short row in `novel.mjs`.

```js
export default {
  contract: {
    intro:  [ /* lines played before the objective, 8 to 18 lines */ ],
    outro:  [ /* lines played when the objective is done, 6 to 14 lines */ ],
    quips:  [ /* 2 to 4 short asides shown as subtitles while the player works */ ],
    plan:   [ ['stake','Mark the firebox'], ['skill','Survey the floor'], ['attack','Break the old floor'] ], // optional, see below
    work:   [ [ /* 1 or 2 short lines when step 1 of the plan is done */ ], [ /* step 2 */ ] ], // optional, one entry per plan step
    react:  { choiceId: [ /* lines that answer a choice made on the last outro line */ ] }, // optional
    check:  'What to verify against the chapter text, in one sentence.'
  },
}
```

## A line

`{s:'Speaker', t:'Text'}` with optional fields:

- `sys` — a System window that opens with the line (see below).
- `fx` — a sound: `quest`, `unlock`, `collect`, `slam`, `hit`, `burst`, `quake`, `dig`, `place`, `break`, `squelch`.
- `mood` — the speaker's face for this line: `calm`, `grin`, `shock`, `deadpan`, `angry`, `tired`, `smug`, `sad`.
- `choices` — `[{id:'short_id', text:'Choice text'}]`, only on the last line of an `outro`. Put each answer in `react`.

Speakers: `Narrator`, `Lloyd` (what he says aloud, always polite and smooth), `Lloyd (thought)` (his inner voice: blunt, panicked, greedy, funny), `System`, `Javier`, `Baron`, `Baroness`, `Publican`, `Publican's mother`, `Ppodong`, `Bangul`, `Hamang`, `Sir Ulrich`, `Sir Neumann`, `Sir Bayern`, `Knight`, `Worker`, `Maid`, `Arosh`, `Chief Akush`, `Orc`, `Ruperlan`, `Shylo`, `Mitrosh`, `Sir Curno`, `Viscount Lacona`, `Villager`. Use another name only if the chapter needs it and you are sure of it.

Keep each `t` under 170 characters. The text box is two lines wide.

## A System window (`sys`)

- `{kind:'quest', title:'[Quest] Short name', body:'What to do.', reward:'Reward text', penalty:'Penalty text', time:'Time limit'}`
- `{kind:'notice', title:'[Notice]', body:'Text'}`
- `{kind:'reward', title:'[Quest complete]', rows:[['RP','+36'],['Relationship: Javier','+2']]}`
- `{kind:'penalty', title:'[Penalty]', body:'Text'}`
- `{kind:'shop', title:'[Skill shop]', rows:[['Intermediate Surveying','10 RP'],['Basic Design','10 RP']], pick:'Intermediate Surveying'}`
- `{kind:'summon', title:'[Random summon]', result:'Ppodong', grade:'Grade text', body:'One line about it'}`
- `{kind:'skill', title:'[Skill acquired]', body:'Name and what it does'}`
- `{kind:'status'}` — shows Lloyd's live status window.

The System speaks in short, flat, bracketed sentences. Lloyd argues with it in thought, it never wins an argument and never loses one either.

## The plan (optional)

Only for chapters whose row in `novel.mjs` has no plan yet and whose objective is just "walk there". Two to four steps that turn the chapter's events into work: `stake` (press B to place a peg or a marker, deliver a thing, post a notice), `skill` (press E to survey, measure, inspect, use a skill), `attack` (swing the shovel: dig, break, strike). Labels are short commands in the player's voice ("Check the helmets").

`work` gives one or two short lines (banter, an inner-voice tip, a System pop) for each plan step as the player finishes it. They play as subtitles without stopping play. Give `work` for every chapter that has a plan, whether the plan is in `novel.mjs` already or yours.

## Faithfulness

The scenes follow the chapter texts in `source-library/` (checked for every chapter; facts in `facts.md`). Each `check` note lists where the game departs from the book and why. Lloyd talks to Javier in the book's casual, teasing way; he is smooth and polite with clients, creditors and nobles.

## Writing

- Follow the chapter's events, order, people and jokes as the row in `novel.mjs` and the table in `docs/novel.md` give them, and what you know of the novel and webtoon. Write every line in your own words. Never quote the novel or the webtoon.
- Someone who never read the novel must follow it: who is this, why does it matter, what changed. The narrator carries that, with dry humour.
- Lloyd's two voices are the core joke: a polite, smiling, reasonable young lord aloud; a debt-terrified, money-counting engineer inside.
- Javier starts contemptuous and tired, and slowly trusts him. Show one small step of that in most chapters.
- The System gives quests, rewards, penalties, skills and summons where the chapter has them.
- Funny first, and frightening where the chapter is (the mine collapse, the cave).
- No modern slang beyond what Suho would think as a Korean engineering student. No swearing stronger than "damn".
- If you are unsure of a detail, keep the scene vaguer and say so in `check`.
