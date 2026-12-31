# The game as a manhwa

Notes from reading the comic adaptation, chapters 1 to 25, for look, faces, staging and timing.
The comic is a reference only: no panel, logo or line from it is in this repository. Every picture is
drawn or modelled here and every line of dialogue is our own.

## How it tells a story

- Two people talking carry the scene. Narration is rare: a time or a place, or a dry fact, in a small white box.
- Lines are short. A bubble holds one breath; a second thought gets a second bubble that overlaps the first.
- A joke has four beats: set-up, line, **silence on the other face**, then the flat answer. The silence is drawn ("...").
- Shots go wide (where are we), two people, close, very close (eyes or mouth only), then back out. A new shot for almost every line.
- When a feeling is big the background goes away: focus lines, flat red, dread grey, false sparkles, flames.
- The System is a character. It heckles, takes sides, and gets shouted at.
- Sounds are lettering in the picture.

## A line's fields (story-src/novel, all optional)

| field | values |
|---|---|
| `kind` | `say` `shout` `think` `loud` (loud inner voice) `weak` `beat` (only dots, ! or ?) `caption` `system`. Left out, it is worked out from the speaker and the text |
| `shot` | `wide` `two` `close` `eyes` `mouth` `low` `high` `over` `back` `keep`. Left out, the director picks one. In the Seoul room: the room's own shots |
| `on` | whose face the camera shows, when it is not the speaker's |
| `bgfx` | `focus` `red` `dread` `pink` `flames` `gold` `plan` `tone` |
| `sfx` | brush lettering in the picture, e.g. `SLAM`; `sfxc` its colour |
| `mark` | `sweat` `vein` `spark` `puff` `gloom` `bulb` `ask` `bang` `zzz` over the speaker's (or `on`'s) head |
| `card` | `[name, what they are]`: a name plate, the first time we meet somebody |
| `inset` | `{on, mood, mark}`: a small slanted panel with the listener's face |
| `act` | `{speaker name: motion clip}`, played once |
| `join` | true: the bubble before it stays on the page |

| `do` | something the player does before the scene goes on: `{kind: mash, hold or timing, say, ...}` |

## Played, not read

A story beat is something the player does. Chapters 1 to 12 (`story-src/novel/scenes-01-12.mjs`) keep to this, and the
build refuses them otherwise: at most 9 lines before the player has control again, at most 90 letters a line, no narration.
The rest of the talk goes over people's heads while the player is busy (`scripts/ui/manhwa/chatter.gd`).
A quest's `play` gives a step of the work an activity (`scripts/story/story_play.gd`):

| kind | what the player does |
|---|---|
| `mash` | hits it again and again (slap the System's window, hammer the desk) |
| `hold` | keeps a needle in the band (hold the smile, breathe with the mana) |
| `timing` | strikes as the mark crosses (call the cut, helmets on) |
| `catch` | runs people down (the tavern keeper, the neighbours, Ppodong, Javier) |
| `tail` | follows two people unseen and hears what they say |
| `laps` | runs from ring to ring with somebody alongside |

Nobody can get stuck: each miss makes the next try easier.

## Faces

calm grin shock deadpan angry tired smug sad, plus the comic ones: `scream` (white eyes, square mouth),
`villain` (shadowed face, wide teeth), `blank` (dot eyes), `shaded` (eyes lost in shadow), `sparkle`
(customer-service smile), `sulk`, `panic`.
