class_name OpenPeople
extends RefCounted
## The thirty-four people of the open-world slice: who they are, where they live and
## work, what their day looks like and how they talk to Lloyd. Original cast.
##
## home / work are indices into meta.json "buildings". `post` is a spot outside
## a building as [x, z, yaw]. `op` is what they think of Lloyd at the start.
## `ask` (silver a day) and `skill` make them hireable; `need` is the opinion
## they want before they sign on. look: [height, tunic, trousers, hair, extras].
##
## say: [cold, civil, warm, about themselves]

const FOLK := {
	"bettany": {"name": "Bettany Crake", "trade": "Innkeeper", "home": 3, "work": 3, "in": [4.3, -4.0], "op": -45,
		"look": [1.68, "8b3a3a", "3b2d2a", "a5502c", ["skirt", "apron", "bun"]],
		"say": ["The door you came in by still works. Try it from the other side.", "What'll it be? Paid first, mind.", "Sit. Your boots are filthy and your money's no good before supper.", "My mother ran this house, and her mother. Neither of them ever bought a door twice in one year."]},
	"wat": {"name": "Old Wat Crake", "trade": "Bettany's father", "home": 3, "work": 3, "in": [-5.6, -3.6], "op": -10,
		"look": [1.62, "6b5a48", "4a4038", "d8d2c6", ["beard", "shawl"]],
		"say": ["Eh? Speak up, or better, don't.", "Fire cooks my face and the floor eats my feet. That's old age, lad.", "I can feel all ten toes. I counted them for the priest.", "I laid the first cobble on this street. It sank. So did the second."]},
	"dob": {"name": "Dob Marrin", "trade": "Labourer", "home": 17, "work": -1, "post": [-41, 27, -1.4], "op": -15, "ask": 5, "skill": 1.0, "need": -30,
		"look": [1.86, "7a6a3c", "3d362c", "6b4a2b", ["cap"]],
		"say": ["I'm not lazy. I'm waiting. There's a difference.", "Got work? I've two arms and a flexible attitude to mornings.", "I got up before the cock today, boss. Frightened him.", "I can lift anything. It's putting it down gently that costs extra."]},
	"tilda": {"name": "Tilda Brask", "trade": "Would-be builder", "home": 19, "work": -1, "post": [-43, 31, 2.2], "op": -5, "ask": 3, "skill": 0.8, "need": -30,
		"look": [1.57, "3f6b57", "3a3330", "2b211c", ["cap", "satchel"]],
		"say": ["Is it true you measured the tavern door before you broke it?", "How do you know a wall's straight? Really know?", "I checked it twice with the string, and then I checked the string.", "Everyone says girls don't build. Everyone's roof leaks."]},
	"hew": {"name": "Hew Sallow", "trade": "Mason, retired twice", "home": 26, "work": -1, "post": [-55.5, 27, 1.2], "op": -20, "ask": 7, "skill": 1.5, "need": -25,
		"look": [1.72, "6d6f73", "403c38", "b8b2a6", ["beard", "hat"]],
		"say": ["I built that gatehouse. You were sick on it.", "Stone doesn't hurry. I took after it.", "That's a clean joint, young lord. I'd put my name under it.", "I retired when my knees went. Then I met my own company."]},
	"harl": {"name": "Harl Dunmore", "trade": "Smith", "home": 7, "work": 7, "in": [0.6, -3.4], "op": -30,
		"look": [1.84, "4d3a34", "2e2a28", "3a2a20", ["beard", "apron"]],
		"say": ["Cough. Busy. Cough.", "Nails by the pound, hinges by the pair, opinions free.", "I kept you the straight nails. Don't tell the others there's bent ones.", "This forge smoked before I was born. I assumed it was the forge's personality."]},
	"isolde": {"name": "Isolde Dunmore", "trade": "Farrier", "home": 7, "work": 7, "in": [-3.0, 1.6], "op": -20,
		"look": [1.70, "5a4636", "3a3330", "8a5a34", ["skirt", "scarf"]],
		"say": ["Horses kick for a reason. Think about that.", "Mind the grey, she bites. Mind me too.", "There's a stool there. It's the good one.", "Harl makes the shoes. I'm the one who has the conversation with the horse."]},
	"maud": {"name": "Maud Tansley", "trade": "Widow, takes in washing", "home": 31, "work": -1, "post": [-18, 26, 1.5], "op": -10,
		"look": [1.58, "6a6f86", "3d3a40", "9a9288", ["skirt", "shawl", "scarf"]],
		"say": ["Not now. These are heavy.", "Two trips before breakfast, two after. You get to know a road.", "I had a bath, young man. A whole one.", "My Edmund dug that well. It outlived him by a year, then it gave up too."]},
	"perrin": {"name": "Perrin Loy", "trade": "Fiddler", "home": 24, "work": 3, "in": [5.6, 1.6], "op": -50,
		"look": [1.74, "7b3f63", "2f2a35", "c08a3e", ["hat", "satchel"]],
		"say": ["I had a fiddle. Then I had you at a table near it.", "I hum now. Nobody pays for humming.", "This one's called The Heir Goes Straight. It's a very short tune.", "A fiddle is forty bits of wood pretending to be a voice. You sat on the voice."]},
	"alder": {"name": "Alder Finch", "trade": "Baker", "home": 21, "work": 21, "in": [0.4, -1.8], "op": -15,
		"look": [1.69, "d8c7a4", "5a4a3a", "6b4a2b", ["apron", "cap"]],
		"say": ["Crusts are a penny. For you, tuppence.", "Everything comes out leaning. I sell it as rustic.", "First flat loaf in eleven years. I wept on it, so it's salted.", "Put a bun down on that counter and it'll be in the street before you've paid."]},
	"nessa": {"name": "Nessa Finch", "trade": "Baker", "home": 21, "work": 21, "in": [2.2, 1.2], "op": -10,
		"look": [1.63, "c98f5a", "4a3a30", "3a241a", ["skirt", "apron", "bun"]],
		"say": ["He's the soft one. I'm not.", "Up at three, asleep at seven. We've been married nine years and met twice.", "Take the end piece. The end piece is love.", "Alder talks to the dough. The dough has better manners than most."]},
	"pim": {"name": "Pim Finch", "trade": "Aged eight", "home": 21, "work": -1, "post": [-41, 40, 0.0], "op": 10, "child": true,
		"look": [1.12, "b5553c", "4a4038", "6b4a2b", ["cap"]],
		"say": ["Are you the bad one or the other one?", "I'm not lost. I'm exploring near my house.", "I told everyone I know you. That's six people.", "I've a goat. She's not mine. She just agrees with me."]},
	"wenna": {"name": "Wenna Hale", "trade": "Post rider", "home": 22, "work": -1, "post": [-52.5, 80, 0.3], "op": -5,
		"look": [1.71, "3b5a78", "3a3330", "a5502c", ["hat", "satchel"]],
		"say": ["Nothing for you but bills, and they've stopped writing.", "Rain, mud, dogs. In that order.", "Letter for you. It's from a stranger and it says thank you. I'd frame it.", "Farside is fifty-eight metres off and eleven miles by road. I've walked every one."]},
	"cosmo": {"name": "Cosmo Vane", "trade": "Merchant", "home": 6, "work": 6, "in": [2.6, 2.2], "op": 0,
		"look": [1.76, "6b4f86", "2f2a35", "2b211c", ["hat", "belly"]],
		"say": ["My lord! Prices are up. Nothing personal, it's arithmetic.", "Stone, timber, lime. I sell all three and I'm sorry about all three.", "For you, the honest price. It hurts me here. And here.", "People say I'd sell my grandmother. I'd never. I'd lease."]},
	"odile": {"name": "Odile Marsh", "trade": "Guild clerk", "home": 6, "work": 6, "in": [-3.2, 2.6], "op": -15,
		"look": [1.66, "3e4a5a", "33302e", "55402c", ["skirt", "bun"]],
		"say": ["Complaints about you are filed under L. We've started a second L.", "Forms on the left, excuses on the right.", "I've closed the second L. There was a small ceremony.", "The guild has minutes going back two hundred years. It's mostly about the soup."]},
	"jory": {"name": "Old Jory", "trade": "Lamplighter", "home": 33, "work": -1, "post": [-44, 52, 3.0], "op": 0, "night": true,
		"look": [1.70, "4a4a42", "37322c", "c9c2b4", ["beard", "hat"]],
		"say": ["Dark, isn't it. That's rather my point.", "Nine posts, no oil. I go round and apologise to them.", "Look down that street, my lord. Go on. Isn't she something.", "My father lit these. When the money stopped I kept the walk, out of manners."]},
	"sister": {"name": "Sister Amabel", "trade": "Keeps the chapel", "home": 5, "work": 5, "in": [0.0, 4.4], "op": 5,
		"look": [1.65, "ded6c6", "8a8378", "8a7a66", ["skirt", "scarf"]],
		"say": ["All are welcome. I've had to read that aloud to myself about you.", "The bell's cracked and the roof's thin. The faith's all right.", "I mentioned you last week. Favourably. There was a silence.", "People confess far more on cold days. I think they just want to sit near somebody."]},
	"garrick": {"name": "Garrick Holt", "trade": "Carter", "home": 19, "work": -1, "post": [-45, 62, 0.4], "op": -25,
		"look": [1.80, "7a5a34", "3a3028", "4a3020", ["cap", "beard", "belly"]],
		"say": ["You want this road? Take it. I've most of it on my axle.", "Four wheels, three good. That's a quorum.", "Eleven minutes, gate to square. I timed it. I've never timed a thing in my life.", "A wheel's four silver. A street would be cheaper, if you live long enough."]},
	"sabeth": {"name": "Sabeth Holt", "trade": "Wheelwright", "home": 19, "work": 20, "in": [1.4, 1.0], "op": -10, "ask": 6, "skill": 1.3, "need": 5,
		"look": [1.67, "8a6a3a", "3a3028", "2b211c", ["apron", "scarf"]],
		"say": ["Garrick's broke another. I could hear it from the way he walked in.", "Ash for spokes, elm for hubs, patience for husbands.", "If you're building in timber, build it with me.", "I make them round. The street makes them something else."]},
	"corin": {"name": "Corin Ashby", "trade": "Labourer", "home": 71, "work": -1, "post": [-14, 27, 0.6], "op": -20, "ask": 5, "skill": 1.0, "need": -5,
		"look": [1.78, "5a6a3c", "3d362c", "8a5a34", []],
		"say": ["You owe my cousin a window.", "Work's work. Is it work?", "My girl told her class her da builds with Lloyd Frontera. Class. Imagine.", "Three children. The fourth is a rumour my wife is spreading."]},
	"joss": {"name": "Joss Ashby", "trade": "Labourer", "home": 71, "work": -1, "post": [-11, 26, -0.6], "op": -20, "ask": 5, "skill": 0.9, "need": -5,
		"look": [1.81, "6a4a3a", "33302e", "8a5a34", ["cap"]],
		"say": ["Corin does the talking.", "What he said.", "What he said, but I mean it more.", "I had an opinion once. Corin has it now."]},
	"ottilie": {"name": "Ottilie Reeve", "trade": "Potter", "home": 20, "work": 20, "in": [-1.6, -2.0], "op": -10,
		"look": [1.64, "a06a4a", "4a3a30", "c9a26a", ["skirt", "apron", "scarf"]],
		"say": ["You break it, you bought it. You've bought eleven.", "There's a spring under this end of the street. I can hear it sulking.", "I made you a mug. It has a handle for each hand, in case of good news.", "Clay wants to be a bowl. You just have to stop it being an ashtray first."]},
	"linus": {"name": "Linus Oake", "trade": "Bookseller", "home": 25, "work": 25, "in": [1.0, 1.2], "op": 0,
		"look": [1.73, "3a3f55", "33302e", "3a241a", ["bald"]],
		"say": ["You once asked if I had anything with fewer words.", "The damp gets into the poetry first. It's drawn to it.", "I've put you by the window. The shelf, I mean. Local authors.", "I've read every book here. Nobody else has, so I tell them different endings."]},
	"greta": {"name": "Greta Oake", "trade": "Teaches letters", "home": 25, "work": 25, "in": [-1.8, 2.6], "op": -5,
		"look": [1.66, "4f6a72", "3a3a3a", "a5502c", ["skirt", "bun"]],
		"say": ["The children draw you with horns. I mark them on composition.", "Sums in the morning, letters after, chaos throughout.", "They draw you with a measuring stick now. Still horns, but smaller.", "I ask them what they want to be. Pim said 'taller', which is at least a plan."]},
	"rufus": {"name": "Rufus Tarn", "trade": "Gate guard", "home": 4, "work": -1, "post": [-44.6, 84.0, 0.0], "op": -10,
		"look": [1.83, "2f4a62", "2e2a28", "4a3020", ["helm"]],
		"say": ["State your business. Actually, don't.", "Nothing to report. I report it hourly.", "Evening, my lord. I nearly saluted. Next time I might let it happen.", "In nine years I've stopped one man. He was going the other way."]},
	"hilde": {"name": "Hilde Voss", "trade": "Gate guard", "home": 4, "work": -1, "post": [-51.4, 84.0, 0.0], "op": -20,
		"look": [1.76, "2f4a62", "2e2a28", "c08a3e", ["helm"]],
		"say": ["I've a list of people to stop coming in. You're on it, but you live here.", "Boots wet, helmet wet, sense of duty damp.", "You're off the list. I had to ask for a new list.", "Rufus counts carts. I count how many go home again."]},
	"mirela": {"name": "Mirela Quill", "trade": "Weaver", "home": 23, "work": 23, "in": [0.8, 0.8], "op": -15,
		"look": [1.65, "7a4a6a", "3a2f38", "2b211c", ["skirt", "shawl"]],
		"say": ["That coat was my best work. You wore it into a pond.", "Wool's dear, dye's dearer, and the rain is free.", "Bring me that coat. I'll mend it, and we'll say no more about the pond.", "You can tell a town by its hems. Ours are brown to the knee."]},
	"tobiah": {"name": "Tobiah Fen", "trade": "Ferryman without a ferry", "home": 80, "work": -1, "post": [-160, 62, 1.6], "op": -5, "ask": 5, "skill": 1.1, "need": 0,
		"look": [1.77, "4a5a52", "37322c", "9a9288", ["beard", "hat"]],
		"say": ["If you've come to cross, you've come to swim.", "She went down in the spring melt. Good boat. Poor listener.", "A ferryman helping build a bridge. My father's turning over, at a steady rowing pace.", "Water's lowest at noon and meanest after rain. Same as my aunt."]},
	"elspeth": {"name": "Elspeth Rowe", "trade": "Farmer, Farside", "home": -1, "work": -1, "post": [-243, 58, 1.6], "op": -10,
		"look": [1.68, "8a7a3a", "4a4030", "8a5a34", ["skirt", "hat"]],
		"say": ["You came all this way to be disliked in person?", "Forty sacks in the barn and nobody to sell them to but the mice.", "First market day in a year. I sold out by nine and cried in a cabbage.", "Good land, this side. It just happens to be on this side."]},
	"padric": {"name": "Padric Rowe", "trade": "Farmer, Farside", "home": -1, "work": -1, "post": [-250, 66, 0.4], "op": -10,
		"look": [1.79, "6a5a34", "3d362c", "3a241a", ["hat", "beard"]],
		"say": ["Mind the leeks.", "It's quiet over here. That's not a boast, it's a complaint.", "I walked to the Stag last night. Walked! On a Tuesday!", "I shout to Tobiah across the river of an evening. We've a chess game going. I think I'm winning."]},
	"pell": {"name": "Octavia Pell", "trade": "Auditor, Pell & Daughters", "home": 40, "work": 0, "in": [2.4, -3.0], "op": 0,
		"look": [1.74, "26303c", "1f2226", "d8d2c6", ["skirt", "bun", "ledger"]],
		"say": ["I don't dislike you, Lord Frontera. I've priced you.", "Good books are a form of courtesy.", "You round down when it costs you and up when it costs us. I noticed. I said nothing. I'm saying it now.", "My mother founded the firm. My sister does the shouting. I do the sums."]},
	"grummet": {"name": "Grummet", "trade": "Carries things for Miss Pell", "home": 40, "work": 0, "in": [5.2, -0.6], "op": 5,
		"look": [1.93, "3a3f3a", "2a2a2a", "4a3020", ["bald", "belly"]],
		"say": ["Sorry about the bed.", "You learn a lot about people from their wardrobes. I never say what.", "I put the bed back. Bit to the left. The light's better.", "I wanted to be a florist."]},
	"baron": {"name": "The Baron", "trade": "Your father", "home": 0, "work": 0, "in": [-1.6, -4.2], "op": 15,
		"look": [1.78, "4a3d5e", "2f2a35", "b8b2a6", ["beard", "belly"]],
		"say": ["I'm not angry. I've run out.", "I sign things, Lloyd. It's what's got us here.", "I walked down to the Stag last night, in slippers. Slippers! On a floor like toast!", "I was going to be an astronomer. Then I inherited a drainage problem."]},
	"baroness": {"name": "The Baroness", "trade": "Your mother", "home": 0, "work": 0, "in": [0.4, -5.2], "op": 25,
		"look": [1.67, "7a3f52", "3a2f38", "8a7a66", ["skirt", "bun", "shawl"]],
		"say": ["Eat something. Ruin is no reason to skip breakfast.", "You've ink on your cuff. I'd forgotten what that looked like on you.", "I told the cook my son builds things. She had to sit down.", "I hid forty silver in the tea. Your father doesn't drink tea. It's the only safe we have."]},
}

## Where people go through the day. Each entry: [hour, spot]. Spots: home,
## work, square, well, chapel, pub, post, stroll, gate. `rain` replaces outdoor
## spots when it rains.
const DAYS := {
	"shop": [[6, "home"], [7, "work"], [12, "square"], [13, "work"], [18, "pub"], [21, "home"]],
	"inn": [[0, "home"], [6, "work"]],
	"post": [[6, "home"], [7, "post"], [12, "square"], [13, "post"], [18, "pub"], [22, "home"]],
	"guard": [[0, "post"]],
	"lamp": [[0, "post"], [5, "home"], [16, "square"], [18, "post"]],
	"child": [[7, "work"], [9, "post"], [12, "square"], [14, "post"], [19, "home"]],
	"washer": [[5, "well"], [7, "post"], [9, "well"], [11, "stroll"], [14, "post"], [17, "well"], [19, "home"]],
	"far": [[0, "post"]],
	"family": [[0, "home"], [7, "work"], [22, "home"]],
	"creditor": [[0, "home"], [8, "work"], [12, "square"], [13, "work"], [19, "pub"], [22, "home"]],
}
const DAY_OF := {"bettany": "inn", "wat": "inn", "rufus": "guard", "hilde": "guard", "jory": "lamp", "pim": "child", "maud": "washer",
	"elspeth": "far", "padric": "far", "pell": "creditor", "grummet": "creditor", "baron": "family", "baroness": "family"}

const TIERS := [[-1000, "Despised"], [-25, "Tolerated"], [15, "Respected"], [45, "Trusted"], [75, "Beloved"]]

## Things people say to nobody in particular as Lloyd goes by. Picked by what
## the town looks like and how it feels about him.
const MUTTER := {
	"cold": ["Eyes down. He's looking for a table to stand on.", "Inside, love. Now.", "Is that him? He looks shorter sober.", "Hide the good chair.", "Don't lend him anything. Not even an ear.", "Count the hens."],
	"mild": ["That's him that did the Stag's floor.", "He said good morning. I checked, there was nobody behind me.", "He measured my doorstep and thanked it.", "They say he pays. On the day. In money."],
	"warm": ["Morning, my lord!", "There he goes. Always looking at the ground, that one.", "My feet thank you, my lord.", "Mind out, let the man through, he's thinking."],
	"rain": ["Lovely. More mud.", "My left boot's still in there from Tuesday.", "Get in before the street gets in with you."],
	"night": ["Can't see my own hand. Could be anyone's hand.", "Straight home and touch the wall as you go."],
	"stag_cold": ["I'd go to the Stag, but I'm warmer in the street.", "The Stag? I'd rather keep my toes.", "Bettany's lost half her tables to that floor."],
	"inn_cold": ["I'm sitting on my hands. It isn't manners, it's survival.", "Pass the blanket. No, the big one.", "If I drink it fast it can't freeze.", "I've one warm shin. I'm taking turns.", "Is that my foot or yours?"],
	"inn_warm": ["Budge up, this board's the good one.", "I only came in to dry one sock. That was yesterday.", "He's asleep. Leave him. He's thawing.", "Same again, and I'll have it on the floor.", "I've undone a button. In public!"],
	"crew": ["That's deep enough. Is that deep enough?", "Mind your toes. Not you, the stone.", "I've dug worse holes for worse people.", "Who moved my line?", "Are we stopping for bread?", "Left a bit. Your other left.", "It's level. The world's crooked."],
	"street_bad": ["Garrick's stuck again. You can hear him from the chapel.", "That street ate a pig once."],
	"street_good": ["Dry feet! In Frontera! I've gone all the way round twice.", "Did you hear the carts? They rattle now. It's beautiful."],
	"bridge_good": ["Farside onions. Real ones.", "My sister walked over last night. First time in a year."],
}


static func tier(op: float) -> int:
	var t := 0
	for i in TIERS.size():
		if op >= float(TIERS[i][0]):
			t = i
	return t


static func tier_name(op: float) -> String:
	return str(TIERS[tier(op)][1])


## Which of the four `say` lines fits an opinion.
static func greeting(key: String, op: float) -> String:
	var say: Array = FOLK[key].say
	return str(say[0] if op < -5 else say[1] if op < 40 else say[2])


static func day_of(key: String) -> Array:
	if DAY_OF.has(key):
		return DAYS[DAY_OF[key]]
	return DAYS.shop if int(FOLK[key].work) >= 0 else DAYS.post
