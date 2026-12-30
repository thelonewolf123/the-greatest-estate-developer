// Chapters 29 to 42: the orcs of Sand and Steel, the icehouse, Ruperlan's cave
// and the creditors. Newly written game dialogue; see README.md for the schema.
const N = (t, x = {}) => ({s:'Narrator', t, ...x})
const L = (t, x = {}) => ({s:'Lloyd', t, ...x})
const T = (t, x = {}) => ({s:'Lloyd (thought)', t, ...x})
const J = (t, x = {}) => ({s:'Javier', t, ...x})
const S = (t, sys, x = {}) => ({s:'System', t, sys, ...x})
const A = (t, x = {}) => ({s:'Arosh', t, ...x})
const K = (t, x = {}) => ({s:'Chief Akush', t, ...x})
const O = (t, x = {}) => ({s:'Orc', t, ...x})
const R = (t, x = {}) => ({s:'Ruperlan', t, ...x})
const F = (t, x = {}) => ({s:'Corps foreman', t, ...x})
const W = (t, x = {}) => ({s:'Worker', t, ...x})

export default {
  // 29 ─ Coal Mine
  return: {
    intro: [
      N('Two weeks after the collapse, the coal mine reopens. The galleries are propped again. The crew is still deciding whether it believes in tunnels.'),
      T('Half the corps flinches at the word “mine”. The other half flinches at the word “Lloyd”. Neither half digs coal.'),
      J('You are walking unaided. I was told men who sleep for three days walk like newborn calves.', {mood:'deadpan'}),
      L('And you are walking without a limp, Sir Javier. Last time I counted, your ribs were in several pieces.'),
      J('Three. The fourth was only cracked. I am precise about my injuries.'),
      L('Then be precise about the cure. Nobody heals that fast.'),
      J('The outer circle. It keeps gathering mana while I rest, and it feeds the body. And I rested. Properly. For once.'),
      T('Because I left Introduction to Geotechnics on his bedside table. That book could sedate a cavalry regiment.'),
      J('I opened your book to the first page. I woke eleven hours later with a mended rib and a diagram printed on my cheek.'),
      L('I’m delighted my scholarship has medical uses.', {mood:'smug'}),
      N('That is where the good news stops. Coal sells. Coal needs miners. And nobody in Frontera wants to go back down where the beast ants were.'),
      S('A workforce is required.', {kind:'quest', title:'[Quest] Staff the mine', body:'Find workers for the reopened coal mine.', reward:'RP +30', penalty:'Coal output: zero. Interest: unchanged.'}, {fx:'quest'}),
      T('Thank you. The interest never sleeps. Unlike Javier, lately.'),
      L('I’ll inspect the old ant galleries myself first. If they’re safe, the men will see me come back out.'),
      J('Why must the heir of the estate walk in front?'),
      L('Because when the man in charge goes first, nobody complains when he takes the largest share.'),
      J('I cannot tell whether that was noble or appalling.'),
      S('Relationship with Javier almost increased.', {kind:'notice', title:'[Notice]', body:'Javier’s opinion of you almost improved. It did not.'}),
    ],
    plan: [['skill','Inspect the reopened entrance'], ['skill','Search the old ant chambers'], ['stake','Send for a stretcher']],
    work: [
      [T('The new props are carrying load and not complaining. Best employees on the estate.'), J('They are also the only ones you have not lectured.')],
      [N('Behind the last chamber wall, wrapped in dried ant silk, lies a stranger the colony had stored for later.', {fx:'dig'}), T('Green skin. Tusks. Arms like bridge girders. And every fingernail stained blue.')],
      [F('Six men for the stretcher, my lord. Make it eight. Make it ten.'), T('He walked into an ant nest alone, on purpose. That is the most motivated job applicant I have ever met.')],
    ],
    quips: [
      T('Every day the mine sits idle, the creditors’ ledger grows a little fatter.'),
      J('If something in there is still alive, stand behind me. If it is the bill, stand behind your father.'),
      F('Nobody’s been past the third gallery since the blast, my lord. On purpose, I mean.'),
    ],
    outro: [
      N('The stranger is an orc. Two metres of muscle, a snapped spear, and a body the beast ants paralysed and packed away like a winter ham.'),
      J('Orcs live in the hills past the gorge. They do not come down for coal. They come down for something to fight.'),
      L('The venom has turned his nails blue. He’s breathing, slowly. He needs air, water and shade, not a sword at his throat.'),
      T('The ants were saving him for later. Lucky for him, I blew up later.'),
      T('We need miners. Miners need strong backs and no fear of the dark. This man has both and is currently in no state to refuse.'),
      L('We need miners. Here’s a man who came looking for ants.', {mood:'grin'}),
      J('He is unconscious. Do let him negotiate.', {mood:'deadpan'}),
      N('It takes ten of the corps to carry him to the gate. They complain the whole way. Lloyd counts it as team building.'),
    ],
    check: 'Lloyd inspects the old ant tunnels himself and finds a young orc the ants paralysed and stored; the blue nails are read here as a venom sign, which is uncertain in the source; Javier credits the outer circle and sleep for healing.'
  },

  // 30 ─ Mine Gate
  arash: {
    intro: [
      N('At the mine gate the orc lies in the shade of a coal cart, breathing like a bellows with a hole in it.'),
      T('Engineering student, army veteran, first aid training. At last, a line of my old résumé that applies here.'),
      J('You will not touch him until his hands are tied.'),
      L('If he wanted to harm us, Sir Javier, he would first need to be awake. Let’s keep him alive long enough to have the choice.'),
      W('Begging your pardon, my lord. What if he wakes up hungry?'),
      L('Then we shall learn something about orcs, and you will be paid for the full day.'),
      T('Assuming payroll survives the month. It won’t. Don’t think about payroll.'),
      S('Unidentified individual detected.', {kind:'notice', title:'[Notice]', body:'Unknown orc. Relationship: none. Potential: very high.'}),
      T('Potential: very high. You never say that about anyone who is awake and polite.'),
      N('First aid comes first. Recruitment, Lloyd has decided, can wait until the candidate has a pulse he can be proud of.'),
    ],
    work: [
      [T('Press the nail, count until the colour comes back. Slow. The venom is wearing off, but he’s baked dry inside that silk.'), J('You are holding an orc’s hand. I will not mention it to your mother.')],
      [N('The bucket goes over his head. The orc sits up with a roar and drenches everyone in reach.', {fx:'burst'}), A('WHERE ARE THE ANTS? Oink.', {mood:'angry'})],
    ],
    quips: [
      W('His hands are the size of shovels. Do we give him one?'),
      T('Shade, water, loosen the armour straps. If he wakes up swinging, Javier is the shade.'),
      J('Orcs are said to be very proud. Try not to call him a cart.'),
    ],
    outro: [
      A('I am Arosh, son of Akush, chief of the Sand and Steel. You pulled me from the ant larder. I owe you my life. Oink.'),
      T('Did he just say oink? He did. With total dignity. I am not going to laugh. I am an investor.'),
      N('Among the orcs, a boy becomes a warrior by hunting beast ants and carrying home the proof. Arosh came for his rite. Lloyd recently blew up the colony.'),
      A('I followed their trail for nine days. Then the mountain roared and the trail ended. Now my hunt is ruined. Oink.', {mood:'sad'}),
      L('Your hunt, Arosh, ended in the death of every ant in that mountain. In front of witnesses. That has to count for something.'),
      T('There are sacks of mandibles in the cleared galleries. Rubble did the hunting, but rubble doesn’t need a coming-of-age ceremony.'),
      L('How many ants make a good coming-of-age hunt?'),
      J('He’s going to claim the entire colony, isn’t he?', {mood:'deadpan'}),
      A('A life debt and a whole colony. Human, ask what you want. Oink.'),
      L('Workers. A hundred and twenty strong backs for the mine.'),
      A('Impossible. Warriors follow only warriors. And you clicked your tongue just now, like a bad man. Oink.'),
      L('A habit. Like your oink.', {mood:'grin'}),
      T('Fine. If I can’t hire the son, I’ll pitch the father. What do I ask for now?', {choices:[{id:'friendship', text:'Only your friendship.'}, {id:'introduce', text:'An introduction to your father.'}]}),
    ],
    react: {
      friendship: [
        L('Only your friendship, Arosh. And perhaps one day a cup of tea with your father.'),
        T('Friendship gets a meeting. A meeting gets a contract. This is just a very long sales funnel with tusks.'),
        A('Friendship! You are small, human, but your heart lifts heavy. I will take you to my father. Oink.'),
        J('He means that as a compliment. I think.'),
      ],
      introduce: [
        L('Just an introduction to your father. I have a proposal he may find strengthening.'),
        A('Strengthening? Then you must say it to the chief yourself. Come to the Sand and Steel. Oink.'),
        T('A direct line to the decision maker. Investor relations, orc edition.'),
        J('I will pack bandages. For whom, I have not decided.'),
      ],
    },
    check: 'Arosh, son of Chief Akush, wakes owing Lloyd his life, ends sentences with “oink”, and gets credit for the destroyed colony as his coming-of-age hunt; he refuses to lend workers because warriors follow only warriors.'
  },

  // 31 ─ Sand and Steel
  protein: {
    intro: [
      N('A week later, Lloyd and Javier reach the Sand and Steel: a village of log halls, stone racks and orcs lifting boulders as a way of saying good morning.'),
      T('Everyone here has more shoulder than I have body. This is the most intimidating gym I’ve ever walked into.'),
      O('Human. Small. Skinny. Do you squat? Oink.'),
      L('Every morning. Mostly in fear.'),
      N('Chief Akush is Arosh’s father: older, broader, and built like a granary with opinions.'),
      K('My son says you killed a mountain of ants and gave him the credit. That is generous. Generosity is suspicious. Oink.'),
      L('I only want to talk business, Chief. My mine needs workers. Your people are the strongest I’ve ever met.'),
      K('True. And they cannot be spared. We hunt in three shifts, every day, all day.'),
      J('Three shifts? For one village?'),
      K('Meat spoils after a single day in summer. So we hunt again. And again. Oink.'),
      T('So it’s a cold-chain problem. Their whole economy is a refrigerator that doesn’t exist.'),
      S('A logistics problem detected.', {kind:'quest', title:'[Quest] What spoils a workout', body:'Find out why the Sand and Steel cannot spare workers.', reward:'RP +20'}, {fx:'quest'}),
    ],
    plan: [['skill','Inspect the meat racks'], ['skill','Visit the sick hall'], ['stake','Report to Chief Akush']],
    work: [
      [T('Flies, heat, and meat hung where the afternoon sun hits it. This rack is a slow-motion food poisoning machine.'), J('It smells like a battlefield in August.')],
      [N('In the sick hall, six warriors groan beside untouched barbells.', {fx:'squelch'}), O('Two days without training. My arms are shrinking. I can feel them shrinking. Oink.', {mood:'sad'})],
      [T('There it is. Spoiled meat, sickness, missed training. That’s not a food problem to them. That’s a tragedy.')],
    ],
    quips: [
      O('Your knight has good shoulders. You do not. Oink.'),
      T('A whole tribe organised around the terror of muscle loss. I respect the commitment.'),
      J('An orc just offered to spot me. I do not know what that means and I declined.'),
    ],
    outro: [
      L('Chief, I visited your sick hall. Bad meat makes your warriors ill. Ill warriors cannot train.'),
      K('Yes. It is our oldest enemy. Oink.'),
      L('And when you cannot train, you could lose muscle.', {mood:'calm'}),
      N('Silence falls across the Sand and Steel. Somewhere, a dumbbell hits the floor.', {fx:'slam'}),
      O('He said it. He said it out loud. Oink.', {mood:'shock'}),
      J('You’ve frightened an entire village.', {mood:'deadpan'}),
      J('I suggest we give up and go home while they are still in shock.'),
      L('What if your meat lasted for days, Chief? Weeks, even, in the hottest summer. You would need one hunting shift, not three.'),
      K('Meat that does not rot. Then my warriors could train, and lift, and still have hands spare for your mine. Is that what you are saying? Oink.'),
      L('That is exactly what I am saying.'),
      T('An icehouse. Stone, earth, drainage and insulation. My ancestors kept ice through summer a thousand years ago. Time to plagiarise them.'),
      S('Quest complete.', {kind:'reward', title:'[Quest complete]', rows:[['RP','+20'], ['Relationship: Akush','+1']]}, {fx:'collect'}),
    ],
    check: 'Chief Akush refuses workers because meat spoils within a day and forces three hunting shifts; sickness means missed training and muscle loss; Lloyd promises meat that keeps (an icehouse here, a smokehouse in the older adaptation).'
  },

  // 32 ─ Sand and Steel
  ice_contract: {
    intro: [
      N('Lloyd draws the icehouse in the dirt: a stone vault sunk half into the ground, a sloped floor to drain meltwater, a thick earth roof, and vents to let warm air out.'),
      K('A cave that keeps winter inside it. Through summer. Oink.'),
      L('Ice cut in winter, packed in straw, stored below ground. Your meat hangs beside it and stays cold for months.'),
      T('A Korean stone icehouse. My ancestors kept ice through summer in these for centuries. Nobody here holds the patent.'),
      K('And what does the small human want for this miracle?'),
      L('Recognition, Chief. If it works, the Sand and Steel calls me a friend, and friends lend each other a hand. Or a hundred and twenty.'),
      K('If it works. Orcs do not pay for words. Oink.'),
      T('Fair. I wouldn’t either. Now what do they own that I can take as a deposit without insulting anyone?'),
      N('His eye falls on a heap of old training weights rusting by the hall. Dented, unfashionable, and glinting a very particular yellow.'),
      T('Wait. Those aren’t rusting. Gold doesn’t rust. That pile of “old junk” is solid gold.', {mood:'shock'}),
      O('Those? Too soft. They bend when you drop them. Useless for real training. Oink.'),
    ],
    work: [
      [T('Item one: dumbbells, gold, dented, six. Item two: barbell, gold, bent, one. Keep your face neutral, Suho. Neutral.', {mood:'grin'}), J('Your face is not neutral. Your face is counting.')],
      [N('Chief Akush signs with a thumbprint the size of a teacup.', {fx:'place'}), S('Agreement registered.', {kind:'notice', title:'[Notice]', body:'Icehouse agreement signed. Payment: obsolete exercise equipment.'})],
    ],
    quips: [
      T('Don’t run toward the gold. Never run toward the gold. Walk toward the gold like it bores you.'),
      O('Why does the human stare at the old weights? Does he want to lift? Oink.'),
      J('You are humming. You never hum.'),
    ],
    outro: [
      L('Then let’s agree. I build the icehouse. If it works, the tribe recognises me as a friend.'),
      K('And for the building itself? Labour must be paid. Orcs know this. Oink.'),
      L('We’ll take the old weights as payment.', {mood:'calm'}),
      J('Those weights are made of gold.', {mood:'deadpan'}),
      L('Sir Javier, a friend never haggles over sentimental equipment.'),
      K('Take them! They are bent. They embarrass us. Oink.'),
      T('That pile could pay three months of interest. I am going to cry. Not here. Later. Into the gold.'),
      S('Contract concluded.', {kind:'reward', title:'[Quest complete]', rows:[['RP','+40'], ['Relationship: Akush','+2'], ['Asset','Obsolete gold weights']]}, {fx:'collect'}),
      J('For the record, I said nothing. Because if I said something, you would make me carry them.'),
      N('Javier carries them anyway.'),
    ],
    check: 'The tribe agrees to recognise Lloyd and pay with its old exercise equipment, which turns out to be gold the orcs consider too soft; verify which weights are listed and whether recognition comes at signing or after the inspection (here after).'
  },

  // 33 ─ Stone quarry
  quarry: {
    intro: [
      N('An icehouse needs stone. Lots of it, cut square, with no cracks for warm air to sneak through.'),
      T('No dynamite, no wire saw, no hydraulic splitter. Just a quarry, a deadline and a knight who cuts trees for fun.'),
      L('Sir Javier, you can concentrate mana into a sword stroke. Could you concentrate it inside the rock instead? A small, confined blast?'),
      J('Aura spreads. That is its nature. Forcing it into a point that small is a technique nobody uses.'),
      L('Because nobody has needed a perfect stone block before. I have. You can do it.'),
      J('You have no basis for that confidence.'),
      L('Then let’s make it interesting. If it fails, you get a bedtime lecture. Every night. As many as you like.'),
      T('Unlimited free sleep for an insomniac. I just bet the most valuable thing I own.'),
      J('If it fails, I can have a lullaby every night.'),
      J('An unusually attractive failure.', {mood:'smug'}),
      T('Wait. I just paid him to fail. Who designed this incentive structure? Me. I did.', {mood:'shock'}),
    ],
    work: [
      [T('Look at the bedding planes. The rock already wants to split along these layers. We only have to persuade it.'), S('Intermediate Surveying applied.', {kind:'notice', title:'[Notice]', body:'Bedding plane located. Fracture line: favourable.'})],
      [L('Here, Sir Javier. One finger width deep, along the chalk line. Not a hair wider.'), J('You realise every hair I miss by earns me a night’s sleep.')],
      [N('A dull thump. The face of the quarry opens like a book, and a clean slab slides free.', {fx:'burst'}), J('…It worked.', {mood:'shock'})],
    ],
    quips: [
      J('I am considering missing on purpose.'),
      T('He won’t miss on purpose. His pride is bigger than his insomnia. Probably.'),
      O('The knight hits rock with a sword and the rock breaks square. We want to learn this. Oink.'),
    ],
    outro: [
      N('Block after block comes free, square-edged and sound. The orcs who came to watch stop laughing and start stacking.'),
      J('The aura stayed where I put it. I did not think it could.'),
      L('You had never needed it to. You just needed a reason.'),
      J('My reason was a lecture. I am not proud of that.', {mood:'tired'}),
      T('He did it perfectly. Which means I owe him nothing. Which means he lost the bet. Which means he looks sad.'),
      S('Technique observed.', {kind:'reward', title:'[Quest complete]', rows:[['RP','+30'], ['Relationship: Javier','+1'], ['Stone','Icehouse blocks: ready']]}, {fx:'collect'}),
      J('You won. Enjoy it. I shall lie awake tonight thinking about how well I did.'),
      T('That sounds miserable. He just cut a quarry for me. What do I do?', {choices:[{id:'lecture', text:'Read him chapter two tonight anyway.'}, {id:'leverage', text:'Keep the lectures for the next favour.'}]}),
    ],
    react: {
      lecture: [
        L('Sir Javier. Tonight, eight o’clock. Chapter two. Consolidation of clays.'),
        J('You lost nothing and you are paying anyway. That is either kindness or a trap.'),
        L('Call it maintenance. A rested knight cuts straighter.'),
        J('…Eight o’clock. Do not be late.'),
      ],
      leverage: [
        T('No. Sleep is currency. A good merchant does not give away currency.'),
        L('I shall hold on to chapter two, Sir Javier. In case of emergencies.'),
        J('So you are a merchant even of sleep. I am not surprised. I am, however, keeping count.'),
      ],
    },
    check: 'Lloyd bets unlimited bedtime lectures that Javier can confine his aura into a precise blast to cut stone; Javier is tempted to fail, but the technique works.'
  },

  // 34 ─ Icehouse site
  footing: {
    intro: [
      N('At the icehouse site, a hundred stone blocks wait in rows. Each weighs about as much as a small cart. There is no crane. There are, however, orcs.'),
      L('Good morning, gentlemen. Today we lift the stones into place by hand. With care, please.'),
      O('Lifting? You should have said! Oink!', {mood:'grin'}),
      N('A dozen orcs fight over who gets the first block. The winner lifts it with his back curved like a fishhook.'),
      T('No. No, no. That’s a slipped disc with tusks. In this world they don’t even have physiotherapy.'),
      L('Lift with your legs!', {fx:'slam'}),
      N('The quarry goes very quiet. Then every orc on site turns to look at the one with the curved back.'),
      O('…He is right. My form was shameful. I apologise to the stone. Oink.', {mood:'sad'}),
      T('Wait. That worked? They care about posture more than about being yelled at by a human?'),
      L('Feet shoulder width. Hips back. Chest up. The stone comes to you. You do not go to the stone.'),
      K('Who taught the small human lifting? He speaks like an old trainer. Oink.'),
      J('He is full of surprises. Most of them involve someone else carrying something.'),
      S('A construction stage begins.', {kind:'quest', title:'[Quest] Living cranes', body:'Level the floor and set the icehouse stones.', reward:'RP +40'}, {fx:'quest'}),
    ],
    work: [
      [T('Slope the floor toward the drain. Meltwater has to leave, or it warms everything it touches.'), O('Digging is leg day! Oink!')],
      [N('The first course goes down with a thud an engineer can feel in his teeth. Level, tight, perfect.', {fx:'place'}), O('Seven points for form. Your knees wobbled. Oink.')],
      [T('Double walls, straw and chaff between them. Heat crosses a gap of air the way debt crosses a good contract: slowly.'), J('They have started scoring each other’s lifts. Out loud.')],
    ],
    quips: [
      O('Brother! Neutral spine! Do you want to be a hunchback at forty? Oink!'),
      T('Best construction crew I’ve ever had. They don’t need a foreman. They need a judge.'),
      J('One of them asked me to grade his deadlift. I gave him a six. He has not stopped staring at me.'),
      O('The human lifts with his back. Somebody should help him. Oink.'),
    ],
    outro: [
      N('By sunset the walls are up, the floor drains, and no orc has injured his back. Construction has become a sport, scored by form.'),
      O('Human. You lift like a newborn. It is painful to watch. Oink.'),
      L('I’m an engineer. Lifting is not my department.'),
      O('Everyone’s back is their department. Oink.'),
      J('They’ve appointed a coach to correct your posture.', {mood:'deadpan'}),
      N('The coach is Arosh. He has brought a pebble for Lloyd to practise on.'),
      A('Hips back. Chest up. You did a good thing for my brothers today. Now let me do a good thing for your spine. Oink.'),
      T('The tribe is starting to like me. I can tell, because they’re bullying me with love.'),
      S('Stage complete.', {kind:'reward', title:'[Quest complete]', rows:[['RP','+40'], ['Relationship: Arosh','+2'], ['Relationship: Akush','+1']]}, {fx:'collect'}),
    ],
    check: 'The orcs act as cranes and refuse bad lifting form, turning the build into a contest of technique; the icehouse layout (sunk floor, drain, insulated double wall) follows the stone-icehouse idea and may differ in detail from the novel.'
  },

  // 35 ─ Flogia Gorge
  missing: {
    intro: [
      N('The icehouse still needs clay and lime. A small party of workers and two young orcs went east to dig them in Flogia Gorge. Only one came back.'),
      W('There was mist, my lord. Then a light. Then they were just… gone. I ran. I’m sorry. I ran.', {mood:'sad'}),
      N('His forearm is grey around a small wound. Thin black lines spread from it like cracks in thin ice.'),
      J('That is not a cut. That is a curse. Someone is feeding on it.', {mood:'angry'}),
      T('Flogia Gorge. Mist, disappearances, curse marks. I know this chapter. In the book, someone finds that cave much later, when it’s already full of bones.'),
      L('How many went with you?'),
      W('Six of ours. Two from the tribe. Five days ago.'),
      T('Five days. In the novel, the people he took did not last long. Move, Suho.'),
      A('Two of my brothers are missing. I am coming. Do not tell me no. Oink.'),
      L('Then stay behind Sir Javier and do exactly what he says. That goes for me, too.'),
      S('Urgent.', {kind:'quest', title:'[Quest] The missing party', body:'Follow the trail into Flogia Gorge.', reward:'RP +50', time:'Before the trail goes cold'}, {fx:'quest'}),
    ],
    plan: [['skill','Examine the curse wound'], ['skill','Follow the drag marks'], ['stake','Mark the cave mouth']],
    work: [
      [J('The curse is anchored somewhere else. Far from here, someone is pulling on that thread.'), T('A remote drain. A pipe that runs from the wound to the man who made it.')],
      [T('Heel marks. Dragged, not walking. And no blood. Whoever took them wanted them alive.'), A('These are my brother’s beads. He would never drop them. Oink.', {mood:'angry'})],
      [N('Under an overhang, a crack in the rock breathes out air that is warmer than the morning.', {fx:'place'}), J('The mist ends here. It is coming from inside.')],
    ],
    quips: [
      T('No jokes in this gorge. My mouth won’t make them.'),
      J('Stay where I can see you. That is not a request.'),
      A('If they are hurt, I will not be polite. Oink.'),
    ],
    outro: [
      N('The cave mouth is narrow and very old. Someone has cut fresh steps into it.'),
      L('I know who lives in there.'),
      J('And yet you’re walking toward it.'),
      L('His name is Ruperlan. A sorcerer who works with forbidden magic. In the story I read, he hid here for years, and the people he took never came out.'),
      J('The story you read. The same one that told you about my technique before I invented it.'),
      L('Yes.'),
      J('Then I will not ask how. Tell me what he does.'),
      L('He traps everything. He never meets anyone face to face until they cannot move. So we take nothing for granted.'),
      T('I’m an engineer. I don’t fight sorcerers. I fix structures. So treat his lair like a structure. Every structure has load paths.'),
      A('My brothers are in there. Oink.', {mood:'angry'}),
      J('Then we go in carefully, and we come out with them.'),
    ],
    check: 'A curse wound and missing workers lead to the cave in Flogia Gorge that Lloyd remembers as Ruperlan’s; who exactly was in the missing party (here workers and two orcs collecting clay and lime) is a guess.'
  },

  // 36 ─ The sealed chamber
  traps: {
    intro: [
      N('The passage slopes down into the dark. The walls are too smooth. Someone carved this tunnel with patience and bad intentions.'),
      J('Stop. Do not take another step.', {mood:'angry'}),
      N('Javier holds out a hand. To Lloyd the floor looks like floor. To a knight who can feel mana, it hums like a hive.'),
      J('Circles. Under the floor, in the walls, in the roof. One inside another, like the rings of a tree.'),
      T('Traps on traps. Layered defence, redundancy, overlapping coverage. Awful man. Excellent engineer.'),
      L('What do they do?'),
      J('That one burns. That one crushes. That one I do not recognise, and I would rather not meet it.'),
      L('Magic circles still have to be fixed to something. An anchor. A stone that holds the pattern in place.'),
      T('Find the load path. Every structure has to carry its load to the ground somewhere. Cut the support, and the whole thing falls.'),
      S('A structure is analysed.', {kind:'notice', title:'[Notice]', body:'Intermediate Surveying: anomalies detected in the wall joints.'}),
      A('Tell me where to hit. Oink.'),
      L('Nowhere yet, Arosh. Hitting is how traps win.'),
    ],
    work: [
      [J('There. The trigger is the third floor tile. Step on it and the whole corridor wakes up.'), T('So we never step on it. We go around the cause instead of fighting the effect.')],
      [N('One by one, Lloyd prises out carved stones from the joints. Each time, a line of light in the walls flickers and dies.', {fx:'break'}), J('He spent years on this. You are spending seconds.')],
    ],
    quips: [
      J('Slowly. A dead engineer builds no icehouses.'),
      T('Anchor, anchor, anchor. It’s a foundation inspection with extra screaming potential.'),
      A('I do not understand this kind of fighting. I respect it. Oink.'),
    ],
    outro: [
      N('The last anchor comes loose. Somewhere deep in the rock, a dozen patterns go dark at once.', {fx:'quake'}),
      J('That was the last. The corridor is clean.'),
      L('How long did that last trap take him to make?'),
      J('Considerably longer than it took you to ruin it.', {mood:'deadpan'}),
      T('Years of work, undone with a shovel and a building inspector’s mindset. I almost feel sorry for him. Almost.'),
      J('You think like no swordsman I know. You did not fight his work. You took away what held it up.'),
      L('Everything stands on something, Sir Javier. Even magic.'),
      N('Ahead, a wide chamber opens up. In the far wall, a steel door stands ajar.'),
      J('He knows we are here now.'),
      S('Area cleared.', {kind:'reward', title:'[Quest complete]', rows:[['RP','+30'], ['Relationship: Javier','+1']]}, {fx:'collect'}),
    ],
    check: 'Javier detects Ruperlan’s layered trap circles and Lloyd disables them by removing their anchors, ruining years of work; the skill Lloyd uses to find the anchors is assumed here to be surveying.'
  },

  // 37 ─ The sealed chamber
  asleep: {
    intro: [
      N('The chamber is round and bare. The moment the three of them step inside, a slab of steel slams down across the entrance behind them.', {fx:'slam'}),
      A('A wall! I will break it. Oink!'),
      N('He hits it. The steel rings like a bell. Arosh’s fist does not improve the situation.', {fx:'hit'}),
      R('Welcome, guests. You have been tiresome. Now rest.'),
      N('The voice comes from nowhere. Then a pale, sweet-smelling vapour starts to seep from the walls.'),
      J('Asonia. A sleeping gas. A strong one. Hold your breath.'),
      T('A sorcerer hidden in a cave just tried to put Javier Asrahan to sleep. The man the best doctors in the kingdom failed to put to sleep for years.'),
      N('The sorcerer has chosen the worst possible target for a sleeping spell.'),
      A('I am… very… relaxed. Oink…', {mood:'tired'}),
      N('Arosh, who sleeps beautifully every night, sits down and begins to snore.'),
      T('And me? I sleep like a normal person, which in this room is a catastrophe. Breathe through the sleeve. Think. Fast.'),
      J('I feel nothing. A pleasant fragrance. Nothing more.', {mood:'deadpan'}),
    ],
    work: [
      [T('The gas is denser than air. It pools low and flows from somewhere. Find the source. There.'), J('A vent in the floor. I will block it. Stay upright. Do not lie down, whatever your body says.')],
      [N('Under the slab, Lloyd finds the chain and the stone counterweight that lowered it. One blow knocks the pin free.', {fx:'break'}), N('The counterweight drops. The steel wall groans upward, and fresh air pours in.', {fx:'quake'})],
    ],
    quips: [
      T('Steel door, counterweight. Heavy things that go down can be made to go up. Physics doesn’t care about sorcery.'),
      J('My lord. Your eyes are closing. Talk to me. Anything.'),
      T('Stay awake, Suho. Think about interest rates. Compound interest. Yes. Terror is wonderful.'),
    ],
    outro: [
      N('The gas thins. Arosh wakes up, ashamed, and apologises to everyone, including the door.'),
      L('Should I start the lecture? Just to be thorough. In case you need help sleeping.', {mood:'grin'}),
      J('Absolutely not. This gas I can handle.', {mood:'deadpan'}),
      J('Your lectures I cannot. They are a far more dangerous substance.'),
      T('He’s joking. In a cave. With a sorcerer in it. That means he’s nervous. That also means he’s decided to trust me.'),
      R('Interesting. You should all be asleep. No matter. Come deeper, then. I have been waiting for someone to complain to.'),
      N('The voice is close now. And from behind the last door comes another sound: someone, very weakly, calling for help.'),
      J('Survivors.'),
      L('Then we don’t stop.'),
      S('Escape successful.', {kind:'reward', title:'[Quest complete]', rows:[['RP','+30'], ['Relationship: Javier','+2']]}, {fx:'collect'}),
    ],
    check: 'Ruperlan traps them behind a steel barrier and floods the room with Asonia; Javier’s chronic insomnia leaves him unaffected; Lloyd raises the barrier by releasing its counterweight; who else falls asleep (Arosh here) is not confirmed.'
  },

  // 38 ─ Flogia Gorge
  reckoning: {
    intro: [
      N('The deepest chamber is a laboratory. Tables, cages, glass vessels and circles drawn in something dark that is not paint.'),
      N('In the cages are the missing workers and two young orcs. Thin, grey with the curse, but alive. Barely.'),
      A('Brothers! Oink!', {mood:'shock'}),
      R('Please, keep your voice down. You will wake my samples.'),
      N('The man at the table is older than Lloyd expected. Grey-faced, neat, tired. He does not look like a monster. That is the worst part.'),
      R('My name is Ruperlan. I lost my family, young lord. A wife. A son. Everything that made me want to stay alive.'),
      R('Every life I borrow brings me closer to bringing them back. One more. Ten more. It is a small price for what was taken.'),
      L('Borrow. Those people have families too, waiting for them, exactly the way you waited.'),
      R('Their families are not my family.', {mood:'calm'}),
      T('There it is. Not madness. Arithmetic. He’s done the sum, and everyone else came out as zero.'),
      J('My lord. Get them out. I will keep his attention.'),
    ],
    plan: [['attack','Break the cage locks'], ['stake','Lead the captives out'], ['skill','Face Ruperlan']],
    work: [
      [N('The locks are crude and heavy. The shovel is heavier.', {fx:'break'}), W('My lord? Is it… is it really you?')],
      [T('Count them. Eight in. Eight out. I’m not losing a single one to the dark.'), A('Lean on me, brother. I have you. Oink.')],
      [N('Javier’s sword is at Ruperlan’s throat. The sorcerer is not resisting. He is waiting to be understood.'), J('He is yours to judge. You are the lord here.')],
    ],
    quips: [
      T('Don’t look at the jars. Don’t look at what’s in the jars. Look at the living.'),
      J('Stay focused. He wants you to argue with him.'),
      R('You will understand when you lose something, young lord.'),
    ],
    outro: [
      R('You would condemn grief? Is that the justice of the Fronteras?'),
      L('I don’t condemn grief. I condemn what you did with it.'),
      L('You lost your family. So you took other people’s fathers and sons, and called it a loan.'),
      L('He wanted his family back. So did all those people.', {mood:'sad'}),
      T('I want to be the kind of man who has a clever answer. I don’t. There’s only one answer here.'),
      L('Sir Javier. By the authority of House Frontera, on whose land these people were taken… he doesn’t leave this cave.'),
      J('Understood.', {mood:'calm'}),
      N('It is quick. It is quiet. Javier does not look away, and neither does Lloyd.', {fx:'slam'}),
      N('The circles on the walls go dark. The grey lines on the survivors’ arms begin, slowly, to fade.'),
      J('I’ll see the survivors home.'),
      J('You gave that order well. You did not enjoy it. Good. A lord who enjoys it should be the next one judged.'),
      T('Nobody asked me if I wanted to be a lord who sentences people. I wanted to pay off a debt. Heated floors. Roads.'),
      S('Quest complete.', {kind:'reward', title:'[Quest complete]', rows:[['Captives rescued','8'], ['RP','+80']]}, {fx:'collect'}),
      T('Not now, System. Just… not now.', {mood:'tired'}),
    ],
    check: 'The captives are rescued and Ruperlan justifies his killings by his lost family; Lloyd judges him and Javier carries out the sentence; the family details, captive count and exact sentence wording are kept vague or invented.'
  },

  // 39 ─ Icehouse site
  seal: {
    intro: [
      N('Back at the icehouse site, the survivors are home, the clay and lime have arrived, and the orcs are waiting with almost unbearable enthusiasm.'),
      T('Back to work. Work is good. Work has right angles and nobody in it dies if you do the maths properly.'),
      J('You have not slept.'),
      L('Says the insomniac.'),
      J('I slept. I had to read your book again.', {mood:'deadpan'}),
      L('Then today, gentlemen, we make the vault waterproof. Lime and clay in every joint. Moisture is ice’s worst enemy.'),
      T('Wet air brings heat. Heat melts ice. Melted ice raises humidity. Repeat until bankruptcy.'),
      K('And the roof? Stone gets hot in the sun. Oink.'),
      L('The roof will be earth, Chief. With grass and roots on top. The sun will warm the plants, and the plants will shade the stone.'),
      O('A garden on a roof. The human is mad. I like him. Oink.'),
      S('A final stage begins.', {kind:'quest', title:'[Quest] A roof of roots', body:'Seal the icehouse and make the first ice.', reward:'RP +60'}, {fx:'quest'}),
      T('One problem. It’s summer. There’s no winter ice to put in it. I need to make the first batch myself.'),
    ],
    work: [
      [T('Every joint packed, every crack sealed. Javier’s blocks fit so well I barely need the mortar.'), J('You are complimenting my stonework. Remember this day.')],
      [N('Turf goes over the earth roof, row by row. The orcs plant it like a crop and water it like a pet.', {fx:'place'}), O('Grow, grass. Grow strong. Oink.')],
      [N('Lloyd sets both hands on the first water mould and turns his two mana circles inside out.', {fx:'unlock'}), S('Heat transfer detected.', {kind:'skill', title:'[Skill acquired]', body:'Mana circles can draw heat out of water.'})],
    ],
    quips: [
      T('Two circles spinning. Heat in, heat out. It’s a refrigeration cycle that runs on my heart. Please don’t give me a bill for this, System.'),
      O('He is making ice with his hands. Is that training? Can I do it? Oink.'),
      J('Your lips are blue. Stop when your lips are blue.'),
    ],
    outro: [
      N('Under Lloyd’s palms, the water in the first mould clouds, cracks and turns white. By noon, a whole row of ice blocks stands steaming in the shade.'),
      L('I’m making ice with my heart.', {mood:'grin'}),
      J('I suspected it could do that.', {mood:'deadpan'}),
      T('He suspected. Of course he did. My outer circle is his technique. He’s probably been waiting for me to find this out.'),
      J('Mana moves heat as well as force. A swordsman uses it to strike. You used it to freeze water. That is a new use.'),
      L('Would you like a lesson in thermodynamics?'),
      J('Later. When I am tired.'),
      S('Construction complete.', {kind:'reward', title:'[Quest complete]', rows:[['RP','+60'], ['Relationship: Javier','+1'], ['Building','Icehouse: operational']]}, {fx:'collect'}),
    ],
    check: 'Lime and clay keep moisture out, a planted earth roof shades the stone, and Lloyd uses his mana circles to draw heat from water to make the first ice; how the novel explains the freezing mechanism is not confirmed.'
  },

  // 40 ─ Sand and Steel
  friends: {
    intro: [
      N('Inspection day. The whole tribe gathers outside the icehouse. Chief Akush walks around it twice, slowly, the way a buyer walks around a horse.'),
      K('It looks like a hill. With a door. Oink.'),
      L('It is a hill with a door, Chief. The best kind. Please, step inside.'),
      T('The longest walk in the world is a client walking to the room you built for him. Every engineer on Earth knows this walk.'),
      N('Behind the heavy door, the air is cold enough to see. Blocks of ice line the walls. Meat hangs from hooks, firm and fresh, three days after the hunt.'),
      K('…Three days. It smells like this morning. Oink.', {mood:'shock'}),
      O('The meat is still good! The meat is still good! Oink!'),
      J('I have seen men cheer for victories with less enthusiasm.'),
      S('An inspection is under way.', {kind:'quest', title:'[Quest] Friend of the orcs', body:'Pass Chief Akush’s inspection.', reward:'RP +100'}, {fx:'quest'}),
    ],
    plan: [['skill','Open the store for inspection'], ['stake','Hang the tribe’s meat'], ['stake','Post the mine sign-up board']],
    work: [
      [K('Cold, dry, clean. I touched the wall. My hand is cold. Oink.'), T('Do not grin. Grinning loses points. Just nod like you’ve built a thousand of these.')],
      [N('The next hunt’s meat goes onto the hooks. One shift of hunters. One. Not three.', {fx:'place'}), O('Two shifts free. What will we do with two shifts? Oink?')],
      [T('Now for the clever part. Present the mine as a gym with a salary.'), S('Notice posted.', {kind:'notice', title:'[Notice]', body:'Recruitment: coal mine. Heavy lifting. All day. Pay included.'})],
    ],
    quips: [
      O('More meat. Less hunting. More time to lift. Oink. I am weeping.'),
      T('Two shifts of free time, every day, for a tribe that hates doing nothing. I happen to have a vacancy.'),
      J('Arosh has told everyone you killed the ant colony personally. With your hands.'),
    ],
    outro: [
      K('Lloyd Frontera. From today the Sand and Steel calls you friend. Your enemies are our enemies. Oink.'),
      S('Recognition achieved.', {kind:'reward', title:'[Quest complete]', rows:[['RP','+100'], ['Relationship: Akush','+5'], ['Title','Friend of the Orcs']]}, {fx:'unlock'}),
      N('Then the line starts forming at the sign-up board. And keeps forming. Down the slope. Past the hall. Around the training rocks.'),
      A('One hundred and twenty volunteers for your mine. I could have brought more, but the chief needs someone to hunt. Oink.'),
      L('You told them mining was a workout?', {mood:'shock'}),
      A('I told them the truth. Lift rocks all day, in the cool, every day. They nearly fought each other. Oink.'),
      J('They want to know how much the membership costs.', {mood:'deadpan'}),
      T('They want to pay to work? No. Stop. Don’t charge them. Don’t. Paying them is the decent thing. Paying them is also the legal thing.'),
      L('There is no fee, gentlemen. The mine pays you.'),
      O('A gym that pays? The human is a saint. Oink!'),
    ],
    check: 'The icehouse passes Akush’s inspection, the tribe names Lloyd a friend, and a hundred and twenty orcs volunteer for the mine believing it is a workout.'
  },

  // 41 ─ Baron's Manor
  creditors: {
    intro: [
      N('At the manor, the good news has reached the wrong people first. Two creditors are waiting in the drawing room: Shylo and Mitrosh.'),
      N('They hold most of the estate’s debt, bought cheap after the swindler Tordes bled the family dry. They have smelled coal.'),
      {s:'Shylo', t:'Young Lord Lloyd. What a recovery. From the gaming tables to a coal mine. We are so very proud.'},
      {s:'Mitrosh', t:'And so very worried. Mines are dangerous. Collapses. Ants. Such a burden for a struggling house.'},
      T('Ah. Vultures in good coats. They want the mine before it starts paying.'),
      L('How kind of you to worry. Please take a seat.', {mood:'calm'}),
      N('They both select the chair nearest the door. Habit, perhaps. Or instinct.'),
      J('They’ve both selected the one nearest the door.', {mood:'deadpan'}),
      {s:'Shylo', t:'We bring a generous offer. Sign the mine over to us, and we will postpone your next payment. A whole season.'},
      T('A season of delay for a mine that pays for decades. That’s not a loan. That’s a mugging with stationery.'),
      S('A negotiation is detected.', {kind:'quest', title:'[Quest] Two visitors, one mine', body:'Refuse the creditors’ offer without losing the estate.', reward:'RP +50'}, {fx:'quest'}),
    ],
    plan: [['stake','Set out the mine ledgers'], ['skill','Read the creditors’ offer']],
    work: [
      [T('Projected output, buyers lined up, orc labour signed. My numbers are better than theirs, and they know it.'), {s:'Mitrosh', t:'Ledgers? He keeps ledgers now?'}],
      [T('Clause four: if any payment is late by a day, the mine transfers in full. They wrote a trapdoor and called it a carpet.'), J('Shall I fetch a sword or a pen?')],
    ],
    quips: [
      J('Your smile is the one you use on people you are about to ruin.'),
      T('Stay polite. Polite is free, and they can’t charge interest on it.'),
      {s:'Shylo', t:'You read the whole contract? How… unusual for a nobleman.'},
    ],
    outro: [
      L('Thank you, gentlemen. I must decline. The mine is not for sale, rent, or collateral.'),
      {s:'Mitrosh', t:'Then the next instalment is due in full. On the day. Every coin. You cannot possibly—'},
      N('The door opens. Arosh ducks under the frame, which is a long way up, and enters with a sack of coal on each shoulder.', {fx:'slam'}),
      A('Friend Lloyd! The first shift is done. We want more. Who are these small men? Oink.'),
      {s:'Shylo', t:'Is that… an orc? Inside the manor?'},
      L('My business partner. Arosh, these are our creditors. They are worried about the mine’s safety.'),
      A('Worried? For my friend’s mine? Then I will worry about them. Oink.', {mood:'smug'}),
      N('Both creditors edge their chairs, by a thumb’s width, closer to the door.'),
      T('Leverage. Beautiful, two-metre, tusked leverage.'),
      L('Now. Shall we discuss a schedule of payments that suits everyone?'),
    ],
    check: 'Shylo and Mitrosh offer a short reprieve in exchange for the mine; Lloyd refuses and Arosh’s arrival shifts the balance; the creditors’ exact offer and how they acquired the debt are approximated.'
  },

  // 42 ─ Manor Court
  terms: {
    intro: [
      N('The meeting moves to the manor court, where there is more room, more light, and, by coincidence, more orcs.'),
      L('Here is my proposal. We pay every month, part of the debt, starting now. No more waiting for one impossible lump sum.'),
      {s:'Mitrosh', t:'Part of the debt? We are owed the whole.'},
      L('And you will get the whole. But the interest is charged on what we still owe, not on the original sum. As the balance shrinks, so does the interest.'),
      T('A reducing balance. In Korea every high schooler with a student loan knows this. Here, it sounds like witchcraft.'),
      {s:'Shylo', t:'That means we earn less.'},
      L('It means you get paid. A lender who is paid is a happier man than a lender who owns a mine he can’t dig.'),
      T('They don’t have workers, Bangul, or a hamster. Without us, that mine is a hole in a hill.'),
      A('Is the small man unhappy? Should I make him happy? Oink.'),
      {s:'Mitrosh', t:'No! No. We are very happy. Extremely happy.'},
      S('Terms under negotiation.', {kind:'quest', title:'[Quest] A shrinking principal', body:'Agree on partial payments and falling interest.', reward:'RP +60'}, {fx:'quest'}),
    ],
    work: [
      [N('Lloyd writes it out in a table: month, payment, remaining balance, interest. The creditors have never seen a table.', {fx:'place'}), {s:'Shylo', t:'The numbers… go down?'}],
      [T('Interest tied to the balance. Every coin we pay pays twice. Now sign before you figure that out.'), {s:'Mitrosh', t:'Where do we… just here? With the orc watching?'}],
    ],
    quips: [
      T('Smile. Slide the pen across. Never touch the pen yourself. It looks needy.'),
      J('You enjoy this more than the duel.'),
      A('I am standing here. I am not doing anything. Oink.'),
    ],
    outro: [
      N('The creditors sign. They leave quickly, and not through the nearest door, because Arosh is standing in it.'),
      S('Negotiation successful.', {kind:'reward', title:'[Quest complete]', rows:[['RP','+60'], ['Interest','Falling'], ['Relationship: Baron','+3']]}, {fx:'collect'}),
      {s:'Baron', t:'Son. I watched those men take this house apart for three years. And you sent them away smiling.'},
      L('They’ll come back smaller every month, Father. I promise.'),
      T('Debt under control. Mine staffed. Orcs happy. Nothing can go wrong now. Why did I think that? I always think that.'),
      L('A hundred and twenty miners!', {mood:'grin'}),
      J('And a hundred and twenty breakfasts. So far.', {mood:'deadpan'}),
      N('Orcs, it turns out, eat like they lift. One shift of miners can clear a week of the estate’s grain in two days.'),
      {s:'Maid', t:'My lord, the kitchen says the storeroom will be empty by the end of the month.'},
      T('Of course. Every solution creates a bigger problem. That’s not engineering. That’s just my life.', {choices:[{id:'buy', text:'Buy grain from the neighbours.'}, {id:'grow', text:'Grow our own food.'}]}),
    ],
    react: {
      buy: [
        T('Buy grain? With what money? Every coin is already promised to Shylo. And grain prices just went up because I’m asking.'),
        L('Buying is a bandage, Father. We need land that feeds us.'),
        J('And where is this land? Everything south of town is swamp.'),
        L('Exactly, Sir Javier. Exactly.', {mood:'grin'}),
      ],
      grow: [
        L('We grow our own, Father. Enough to feed the estate and a hundred and twenty orcs.'),
        {s:'Baron', t:'On what? Everything south of town is the Marez marsh.'},
        T('A marsh is just farmland with a drainage problem. And I am a drainage specialist.'),
        J('You are smiling at a swamp. I am going to bed.'),
      ],
    },
    check: 'Lloyd negotiates monthly partial payments with interest charged on the remaining balance and the creditors concede; feeding the new workers then threatens the estate’s food supply, leading toward the Marez marsh.'
  },
}
