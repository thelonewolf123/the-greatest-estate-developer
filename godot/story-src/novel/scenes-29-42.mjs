// Chapters 29 to 42: the orc in the anthill, the Iron Sand tribe, the ice
// store, Ruperlan's dungeon in Flogia Gorge, and the moneylenders.
// Revised against source-library chapters 029 to 042. Our own words; see README.md.
const N = (t, x = {}) => ({s:'Narrator', t, ...x})
const L = (t, x = {}) => ({s:'Lloyd', t, ...x})
const T = (t, x = {}) => ({s:'Lloyd (thought)', t, ...x})
const J = (t, x = {}) => ({s:'Javier', t, ...x})
const S = (t, sys, x = {}) => ({s:'System', t, sys, ...x})
const A = (t, x = {}) => ({s:'Arosh', t, ...x})
const K = (t, x = {}) => ({s:'Chief Akush', t, ...x})
const O = (t, x = {}) => ({s:'Orc', t, ...x})
const R = (t, x = {}) => ({s:'Ruperlan', t, ...x})
const F = (t, x = {}) => ({s:'Sir Bayern', t, ...x})
const B = (t, x = {}) => ({s:'Baron', t, ...x})
const D = (t, x = {}) => ({s:'Physician', t, ...x})
const W = (t, x = {}) => ({s:'Soldier', t, ...x})
const Sh = (t, x = {}) => ({s:'Shylo', t, ...x})
const Mi = (t, x = {}) => ({s:'Mitrosh', t, ...x})
const P = (t, x = {}) => ({s:'Ppodong', t, ...x})

export default {
  // 29 ─ Jackpot Plan (1)
  return: {
    intro: [
      N('Four days after the collapse, Lloyd wakes in his own bed. The System has already paid him five hundred RP for becoming the estate’s hero.'),
      T('Five hundred and seven RP. Rule one: don’t spend it. Down in that tunnel, RP was the only thing between me and a grave.'),
      T('Rule two: why is there a knight sitting beside my bed, staring at me?'),
      L('Javier. How long have you been sitting there?'),
      J('About three hours. I took over from the baron after breakfast.', {mood:'deadpan'}),
      L('Three hours of watching a man sleep. Is that a hobby of yours?'),
      J('I was looking after you. Had you stopped breathing, I would have called someone.'),
      J('I was joking.'),
      L('It didn’t sound like one. And your ankle? Four days ago you couldn’t stand on it. I carried you out on my back.'),
      J('Fully healed. Three circles mend a body quickly.'),
      L('So I hauled you through half a mountain for an ankle that fixed itself. Were you putting it on?'),
      J('What does “putting it on” mean? Never mind. You are older than I am, and heal more slowly. Perhaps that comforts you.'),
      L('You could flatten a man with plain facts alone.'),
      J('…I am glad you are awake, Lord Lloyd.', {mood:'calm'}),
      L('Yeah. Me too, you menace.', {mood:'grin'}),
      N('Helped by his new second circle, his torn muscles heal in under ten days. Better still, the red seizure notices are gone from the mansion.'),
      N('The ondol money now covers the interest every month, so the seizure was lifted. In the novel, the family had lost this house by now.'),
      T('Interest paid, principal untouched. The principal is the real fight. So the mine has to open, and open safely. No rushing.'),
    ],
    plan: [['skill','Survey the new galleries'], ['stake','Pick up the strange sword'], ['skill','Search the lowest chamber']],
    work: [
      [L('Surveying.', {fx:'unlock'}), T('Ground stable, props carrying load, no settling. Safety first. Safety second. Profit a respectable third.')],
      [J('A sword. Crude, badly balanced. Orc work, by the grip.'), T('Orcs live past the eastern mountains, out in the wasteland. Why is an orc blade this deep in an anthill?')],
      [N('Sixteen days into the inspection, at the very bottom of the anthill, they reach the ants’ food store.', {fx:'dig'}), J('An orc. Paralysed by venom. And unless I am mistaken, alive.')],
    ],
    quips: [
      F('Last beam’s in, my lord. We all got the bonus. Nobody pinched so much as a finger.'),
      J('Nobles rarely check danger with their own hands. It is reckless. It is also commendable. Reckless first.'),
      T('In Korea they hurried everything and swapped injured workers like spare parts. Not on my site. Not ever.'),
      J('What is “prickly”? You keep calling me that.'),
    ],
    outro: [
      N('A young orc warrior lies among the ants’ stores, packed away alive. In the novel Lloyd read, orcs are pig-headed brutes of the eastern waste.'),
      T('Right. Beast ants paralyse some of their prey to keep it fresh. This one is still in date.'),
      T('Orcs. Enormous, tireless, fearless. Almost as good as dwarves in a mine. And I own a brand-new mine with no miners.'),
      L('Bingo.', {mood:'grin'}),
      J('I do not know that word. I already dislike it.'),
      L('It means we carry him home, Javier. Gently.'),
      L('We need miners. Here’s a man who came looking for ants.'),
      J('He is unconscious. Do let him negotiate.', {mood:'deadpan'}),
    ],
    check: 'Checked against 029.txt. The +500 RP window that opens the chapter is shown at the end of the previous scene, so this one picks up just after it; the sixteen-day inspection is cut down to three steps.'
  },

  // 30 ─ Jackpot Plan (2)
  arash: {
    intro: [
      N('Carrying a live orc into a baron’s mansion causes a scene. The maids have never seen an orc. They scream in relays.'),
      N('The baron comes running in his pyjamas and turns pale.'),
      B('Lloyd. What are you doing?'),
      L('Raising an army to take the throne, Father. Only joking. It’s an orc.'),
      B('Why… an orc?'),
      L('I have a plan. But first, Father, please drink a glass of cold water.'),
      L('Orcs always repay a debt and never forget a grudge. Save this one and the estate gains a great deal. If he wakes angry, Javier is here.'),
      T('Behind me, Javier is wondering when he became the household’s emergency plan.'),
      N('They lay the orc on Lloyd’s own bed and send for the estate’s physician.'),
      D('Look at his nails, my lord. Blue. That is the venom beast ants use to keep their prey alive.'),
      D('Tanaria leaf, dried and ground. It undoes the paralysis. Give it ten minutes.'),
    ],
    work: [
      [T('Blue to the cuticle. The ants kept him alive so the meat stayed fresh. Nature’s icebox. Nature is horrible.'), D('The colour is already fading. The powder is working.')],
      [B('…Thank you. I believe I needed that more than the orc did.'), N('Ten minutes later, the orc opens his eyes and sits up in Lloyd’s bed.', {fx:'burst'})],
    ],
    quips: [
      J('The maids have locked themselves in the linen room.'),
      T('Physician, medicine, my own bed. This is an investment. Investments get the good pillow.'),
      B('Your mother will ask why there is an orc in your room. I shall let you answer.'),
    ],
    outro: [
      A('I am Arosh the Brave! Thirty-forty-fifth descendant of the great orc Akash! Forty, take away thirty, add five. Kuieek!'),
      L('So the fifteenth.'),
      A('You worked it out in one breath! The human is a genius, kuieek!'),
      T('Did I rescue an orc with fifteen folds in his brain? Doesn’t matter. Huge, tireless, and in my debt. Close the deal.'),
      A('Hunting beast ants makes us warriors. I wanted the queen, so I charged the nest alone. Warriors fear nothing. Then, venom. Kuieek.'),
      L('Then you owe me your life. I’d like a hundred and twenty orc men to work in my mine.'),
      A('…That I cannot do. Only a warrior may command orc men: one who passed the rite and whom the chief recognised. Kuieek.', {mood:'sad'}),
      L('Then look at my wall, Arosh. That is the queen ant’s head. I killed her.', {mood:'smug'}),
      L('She was worn out when I found her. Someone had fought her first. And near her, Javier found this.'),
      J('Your sword, I believe.', {mood:'deadpan'}),
      A('My sword! So the queen was tired because of me? We hunted her… together? Kuieek!', {mood:'shock'}),
      T('The sword was nowhere near the queen. Behind me, Javier’s eyes are calling me a swindler in very neat handwriting.'),
      L('Take me to your chief. He names me a warrior, you go home with a queen, and a hundred and twenty men come to Frontera.', {choices:[{id:'shake', text:'Offer him a handshake.'}, {id:'chin', text:'Tell him to hold his head high.'}]}),
    ],
    react: {
      shake: [
        A('Arosh never forgets a kindness! I will make you a warrior, savior, kuieek!'),
        N('A hand the size of a pot lid swallows Lloyd’s. Javier watches the orc with open pity.'),
        T('The best miners in the world, free of charge. All it cost me was one bedroom wall.'),
      ],
      chin: [
        L('Head up, Arosh. You’re an exceptional orc.', {mood:'grin'}),
        A('Kuieek! Then I take you to my father, savior! On my honour!'),
        J('He has no idea what just happened to him.'),
      ],
    },
    check: 'Checked against 030.txt. The book sets all of this in Lloyd’s bedroom at the mansion; the quest marker stays at the mine gate, so the lines avoid naming where the player stands. The “cold water” step is the drink Lloyd offers the baron, as in the book.'
  },

  // 31 ─ A Structure to Prevent Muscle Loss (1)
  protein: {
    intro: [
      N('The baron let Lloyd go only with thirty men of the engineering corps and Javier. He and the baroness saw them off at the gate, worried.'),
      N('Arosh guides them east over the mountains, around every monster den. Ten days later they reach the village of the Iron Sand tribe.'),
      N('Arosh breaks into a run. From the far side, an even bigger orc charges back. They meet like two loaded carts.', {fx:'slam'}),
      K('My son! Don’t cry. A crying warrior wastes nutrients, and then his muscles shrink, kuieek!'),
      A('Muscle loss! Father, you are as wise as ever, kuieek!'),
      T('Wise. His brain is shaped like a dumbbell. The novel called orcs muscle-heads. The novel was being polite.'),
      K('I am Akush, father of Arosh and chief of the tribe. You saved my son? Then you saved me too, kuieek!'),
      L('I also hunted the queen ant alongside him, Chief. Javier, if you would.'),
    ],
    plan: [['stake','Unwrap the queen ant’s head'], ['skill','Look over the golden gym']],
    work: [
      [N('Out of Javier’s bundle rolls a black, glossy head the size of an exercise ball. Hundreds of orcs gasp.', {fx:'place'}), K('It is real. My son wore down a queen! Arosh, I name you a warrior of the tribe, kuieek!')],
      [N('To celebrate, Akush declares leg day. Arosh shoulders a gilded statue of half a ton and squats with it.', {fx:'slam'}), T('A chandelier as a weight plate. A pearl-studded beam as a bar. A chest of gold coins as a kettlebell. Decades of loot, used as gym kit.', {mood:'shock'})],
    ],
    quips: [
      O('It looks fierce! It looks strong! It looks… delicious. Kuieek!'),
      O('Small human. Do you train? Kuieek?'),
      T('Everyone here has more shoulder than I have person.'),
      J('An orc asked whether my sword counts as a dumbbell. I said no. He looked disappointed in me.'),
    ],
    outro: [
      K('And you, human. Your name? Kuieek?'),
      L('Lloyd. Lloyd Frontera.'),
      K('I name the human Lloyd Frontera an honoured warrior of the tribe! And today is leg day for him too, kuieek!', {fx:'slam'}),
      T('He doesn’t mean the half-ton golden statue. Please don’t mean the half-ton golden statue.', {mood:'shock'}),
      L('Chief, I’m strong for a human, but that may be too heavy for me. Is there anything lighter?'),
      K('That is the lightest. Our young ones warm up with it. A warrior who cannot lift it is no warrior, kuieek.', {mood:'angry'}),
      T('Squat that and my spine snaps. Refuse and the hundred and twenty walk away. Look around. Find another way to prove myself.'),
      L('Chief, what is that pit over there?'),
      K('Where we bury spoiled meat. Bad meat, bellyache. Bellyache, no training. No training… muscle loss. Kuieek.', {mood:'sad'}),
      J('You have frightened an entire village, Chief. Several of them just flinched.', {mood:'deadpan'}),
      T('In the novel, Javier beat an orc tribe by spoiling their hunts. They had no way to keep food. Within ten days they were starving.'),
      L('Then let me skip leg day, Chief. Instead I’ll build a cold store where your meat won’t rot. Recognise me as a warrior for that.', {mood:'grin'}),
      T('Warrior status, a hundred and twenty miners, and a building contract paid in gold furniture. Three birds. One very small stone.'),
    ],
    check: 'Checked against 031.txt. The tea with the baron and the ten-day crossing are told in narration. In the book Akush himself names muscle loss; Javier’s remark stands in for the row’s joke.'
  },

  // 32 ─ A Structure to Prevent Muscle Loss (2)
  ice_contract: {
    intro: [
      L('Chief, I’ll build you a cold store. Your meat stays fresh, and every scrap of protein goes into muscle instead of into that pit.'),
      K('Meat that does not rot? Is that possible, kuieek?'),
      L('Think of a huge beast you hunted, half of it rotting before you finish it. All that protein. Wasted.'),
      K('KUIEEK! That makes me angry!', {mood:'angry'}),
      L('Then we agree. And for work like this, we write a contract. Javier?'),
      N('Javier already has paper and pen out. He has learned to recognise the moment just before a contract.'),
      T('No contract, no clarity. No clarity, a quarrel later. And this is a client I never want to quarrel with.'),
      L('Chief, all you need to do is put your mark here.'),
      K('A mark? I am very good at marks, kuieek!'),
    ],
    work: [
      [T('Clause three: payment in the exercise gear the tribe uses now. Clause four: I replace it with stone weights of equal heft.'), T('They get gear that doesn’t bend. I get the gold. Everyone’s better off. I’m not a crook. I’m a supplier.', {mood:'grin'})],
      [N('Akush signs with his fist. The contract ends up a hand’s depth into the rock beneath it.', {fx:'slam'}), T('In the novel even Javier struggled to beat him. And he does that without one drop of mana.', {mood:'shock'})],
    ],
    quips: [
      J('You never asked what the exercise gear is worth. Only what it weighs.'),
      T('Walk past the gold slowly. Like it bores me. It does not bore me.'),
      O('Why does the small warrior stare at the kettlebell? Does he want to train? Kuieek?'),
    ],
    outro: [
      J('Lord Lloyd. What exactly is an ice store?'),
      L('A house that keeps ice through summer. Here, mages chill wine for the rich, so nobody ever bothered to build one.'),
      T('Korea had stone ice houses. Persia kept ice in the desert. I joined a traditional architecture club for this moment, apparently.'),
      N('For four days Lloyd surveys the slope and draws. The door faces south. The store room lies to the cool north, half sunk in the ground.'),
      L('An arched roof so warm air rises, hollows to trap it, a vent at each. Walls at the door to catch the cold mountain wind in winter.'),
      T('Clay and lime from here. Straw, husks and sawdust from home: I’ll send ten soldiers. Thorny local grass on top. And granite. Lots of it.'),
      L('Javier, can you cut stone with your sword?'),
      J('About a metre of rock in one stroke.'),
      L('Only a metre? I thought you were good.', {mood:'smug'}),
      J('Most Sword Masters could not. If you mean to make me your stonemason, Lord Lloyd, I respectfully refuse.', {mood:'deadpan'}),
      L('And if I taught you a technique that drives into rock and blows it apart from inside? Would you help me then?'),
      J('That is…', {mood:'shock'}),
    ],
    check: 'Checked against 032.txt. The book tells the contract as a flashback during the four design days; here it comes first, then the design. The ten soldiers sent home for insulation are mentioned here, since 035.txt says that was arranged before the first blast.'
  },

  // 33 ─ Building at the Speed of Light with Muscles (1)
  quarry: {
    intro: [
      J('A hole metres deep in rock, from one sword? No Sword Master has ever done that. It sounds like a madman talking.'),
      L('Even so. Draw, spin your circles flat out, and drive two of them into each other. Keep the third wrapped round your heart.'),
      J('Circles push apart the faster they spin. You want me to force them to collide?', {mood:'shock'}),
      T('In the novel he finds this by accident, years from now, at the Wall of Namaran, with four circles. Confined Blasting. His signature move.'),
      J('Then I want a promise. If this is a lie or a prank, you provide your lullabies. Free. Unlimited.'),
      L('Wait. Are you telling me you can’t sleep without my lectures now?', {mood:'grin'}),
      J('You are reading too much into it.'),
      L('Then why won’t you look me in the eye?'),
      L('Fine. If I’m lying, unlimited lullabies. Go on.'),
      T('First attempt. He’ll need a week to get this right. Two, maybe. I should pad the schedule—'),
      N('A thump. Ten metres of ground split open from the inside, in a perfectly straight line.', {fx:'burst'}),
      J('That was easier than I feared.', {mood:'calm'}),
      L('Javier. Are you even human?'),
      J('Entirely, Lord Lloyd. And thank you. You were not making fun of me after all.'),
      S('[Javier Asrahan is grateful for your guidance.]', {kind:'reward', title:'[Relationship improved]', rows:[['Javier Asrahan','+3 (now −11)'], ['RP','+54 (now 561)']]}, {fx:'collect'}),
      T('Minus eleven. After everything. Still minus eleven. Fine. Up is up.'),
    ],
    work: [
      [N('Next morning, at a granite outcrop west of the orc village.'), T('Surveying. Hard, even granite, no twist in it. The charge has to sit ten metres down, along these seams.')],
      [N('Lloyd dabs fist-sized red marks on the rock with a big brush.', {fx:'place'}), L('Each mark: ten metres deep, full blast, then run back to me. Fast. Or the rock lands on you.')],
      [L('Three! Two! One! Fire in the hole!'), N('Light flashes from every red mark. Javier is back beside Lloyd, sword sheathed, a breath before the rock goes up.', {fx:'burst'})],
    ],
    quips: [
      J('For the record: two slaps in the anthill, not three. I stopped the moment you came round.'),
      T('I can’t do this myself until I have a third circle to guard my heart. One day.'),
      J('Whatever the task, as promised. Within reason. Mostly.'),
    ],
    outro: [
      N('The whole outcrop breaks into giant pieces and crashes down. The ground shakes for a long time afterwards.', {fx:'quake'}),
      T('Dynamite changed quarrying on Earth. Here I have a knight who does the same job and complains less.'),
      L('Well done, Javier. That’s a quarry’s worth of granite before lunch.'),
      J('Then the wager is settled. You told the truth. So, no unlimited lullabies for me.', {mood:'tired'}),
      T('He won, and he sounds disappointed. He won, and he sounds disappointed.'),
      J('I will follow your orders, as I promised.'),
      T('He just cut a mountain for me. What do I do?', {choices:[{id:'lecture', text:'Give him a lecture tonight anyway.'}, {id:'leverage', text:'Keep the lectures for the next favour.'}]}),
    ],
    react: {
      lecture: [
        L('Tonight anyway, Javier. Chapter two. Consolidation of clays.'),
        J('You owe me nothing and you pay anyway. That is either kindness or a trap.'),
        L('Call it maintenance. A rested knight cuts straighter.'),
        J('…Do not be late.'),
      ],
      leverage: [
        T('No. Sleep is currency. A good merchant doesn’t hand out currency.'),
        L('I’ll keep chapter two in reserve, Javier. For emergencies.'),
        J('A merchant even of sleep. I am not surprised. I am, however, keeping count.'),
      ],
    },
    check: 'Checked against 033.txt. In the book the wager is Javier’s idea and pays out only if Lloyd is lying, not if the blast fails; the trial trench comes the day before the quarry. Granite has no true bedding planes, so the step label is kept and the line speaks of seams.'
  },

  // 34 ─ Building at the Speed of Light with Muscles (2)
  footing: {
    intro: [
      N('Day after day Javier blasts, and cube-shaped blocks of granite topple free, each one several tons.', {fx:'burst'}),
      L('Ppodong! A red seed for you. One red and one blue per pack, one RP a pack. I bought fifty yesterday. That is love.'),
      P('Ppodong!'),
      N('A ten-metre hamster stuffs a granite cube into each cheek and plods off to the orc village like a dump truck.', {fx:'place'}),
      N('There, Arosh and twenty men of the engineering corps chisel the blocks into shape.'),
      A('Stone’s here! Smash it, kuieek!'),
      L('Ppodong, dig along this line. Seven metres deep.'),
      T('Only I can see the line. Surveying draws it on the ground for me. Out by a centimetre? Fix it. The dig is the base of everything.'),
      T('Human, orc, monster: if they pay, they’re a client, and a client gets my best work. That’s not craftsmanship. That’s invoicing.'),
    ],
    work: [
      [N('Ten days later the pit is done. Lloyd strips to the waist and lays floor stones like the tiles he set for cash in Korea.', {fx:'dig'}), T('Level, sloped to the drain, lime in the mortar for waterproofing. Same as tiling. A few tons heavier.')],
      [W('Ugh. My back, my lord. I heard it go.', {mood:'tired'}), T('Backs, wrists, shoulders. The blocks are breaking my crew. Arosh is off hunting, and Ppodong would shift the fresh foundation.')],
      [O('Back straight! Hips back! Chest out! You are using all the wrong muscles, human! Kuieek!'), T('An old orc is coaching me from the edge of the pit. Wait. Keep struggling. Struggle louder.', {mood:'smug'})],
    ],
    quips: [
      O('Breathe! Lower grip! One more! Kuieek!'),
      T('Anyone who pays me is a client. Anyone who coaches me for free is a crane.'),
      J('I have blasted granite since dawn. Do not ask me to lift it as well.'),
    ],
    outro: [
      N('A dozen orcs storm into the pit to show the weak human how it is done. They lift the blocks like folding chairs.', {fx:'slam'}),
      L('Amazing! But I could never get one all the way up there.'),
      O('That is where humans go wrong. Watch closely. Kuieek.'),
      N('The block lands exactly where Lloyd pointed, as gently as a crate of eggs.', {fx:'place'}),
      T('Groan. Wobble. Wince. Every time I suffer, another orc rushes in to correct my form. Someone give me an acting prize.'),
      J('They have appointed themselves your coaches. All of them.', {mood:'deadpan'}),
      N('With orc help the walls go up in less than a day and the arched roof in less than two. Nobody cuts a single corner.'),
      T('Hydraulic gorillas who care about technique. The fastest site I’ve ever run, and I barely lifted a thing.'),
    ],
    check: 'Checked against 034.txt. In the book the orcs correct Lloyd’s lifting, and he plays weak on purpose; Arosh is away hunting. The step “Raise the insulated walls” keeps its label, but the insulation itself only goes in later (039.txt).'
  },

  // 35 ─ Building at the Speed of Light with Muscles (3)
  missing: {
    intro: [
      A('This was a pit when I left to hunt! Now it is a stone house! Kuieek!', {mood:'shock'}),
      A('Savior, you are a Great Nose! A big nose breathes well, never tires, and makes the best warrior. Kuieek!'),
      L('That’s a compliment? Then thank you. I never even studied ice stores. My field is civil engineering.'),
      T('Old buildings were just a university club. Study trips, back when my family still had money.'),
      L('And it’s only a shell. Without insulation, summer heat walks straight in. I sent ten soldiers home for straw, husks and sawdust.'),
      N('One day passes. Then five. Then ten. The soldiers do not come back.'),
      L('Javier. Go and look over the mountains. Be careful. And bring me a snack.'),
      J('…Likewise.', {mood:'deadpan'}),
      N('Three days later Javier returns holding a worn work glove. Lloyd handed out those gloves to the corps himself.'),
      J('Flogia Gorge, on the eastern slope. I searched past Pano Peak and Pesano Peak. Then straw, scattered along a path into a large cave.'),
      N('He rolls up his left sleeve. The burn on his pale arm is red and blue at once, like fire and frostbite together.'),
      J('A circle went off the moment I stepped inside. A curse. It did not reach the muscle. A few days of mana will mend it.'),
      J('A high-level dark sorcerer lives there. I will go home for reinforcements and storm the cave.'),
      L('By then the men will be dead. We go now.'),
      J('Unprepared, you would be cut, frozen, broken, or fried like a shrimp dropped into hot oil.'),
      T('Flogia Gorge. A cave of curses and traps. In the novel, Javier clears it years from now. And the sorcerer is Ruperlan.'),
    ],
    plan: [['skill','Follow the scattered straw'], ['stake','Mark the cave mouth']],
    work: [
      [T('Straw, every few steps. Either my men left it for us to find, or the bales split. Either way, it’s a trail.'), J('This is where I found the glove. The trail goes on down.')],
      [N('The gorge is so narrow and deep that no sun reaches its floor. Moss and pale mushrooms crowd the cave mouth.', {fx:'place'}), J('That is where the circle burned me.')],
    ],
    quips: [
      J('Cut, frozen, broken, or fried. I gave you the whole list.'),
      T('Ten men overdue. A good contractor plans for delays. A good lord goes and fetches his people.'),
      J('Lord Lloyd, it is not too late to turn back.'),
    ],
    outro: [
      L('I know who lives in there.'),
      J('And yet you are walking toward it.'),
      L('He took my soldiers and my building materials. I’m not walking toward him. I’m delivering an invoice.', {mood:'angry'}),
      T('Curses, traps, and whatever treasure he’s been hoarding. Revenge and profit. Not necessarily in that order.'),
      J('You have not heard a word I said.'),
      L('I heard every word. I’m just not using any of them.', {mood:'grin'}),
    ],
    check: 'Checked against 035.txt. In the book Javier finds the trail alone and comes back wounded; here the player then walks that trail with him to the cave mouth, which opens 036.txt. Only Lloyd and Javier go; the orcs and the other soldiers stay at the village.'
  },

  // 36 ─ The True Path to Repentance (1)
  traps: {
    intro: [
      J('Lord Lloyd, the enemy is a sorcerer. We should go home and prepare properly.'),
      L('Have you turned into a parrot? You’ve said that at every step since the orc village.', {mood:'deadpan'}),
      L('Here is the truth you’re avoiding. If we go home first, the men inside die. You decided a few soldiers aren’t worth the heir.'),
      J('…Yes. Probably.', {mood:'tired'}),
      L('That would be sound, if we had no way past his circles. We do. The Asrahan Technique.'),
      L('When you draw mana from the air, it comes in evenly. Like breathing. So what happens near a hidden circle?'),
      J('The circle gathers mana unnaturally. It would rush into me all at once… Ah.', {mood:'shock'}),
      J('Then wait here. I will go in alone.'),
      L('And leave me alone at the bottom of a cursed gorge? Is that safe?'),
      J('…Together, then. But if it turns bad, you retreat at once. Even if it means leaving me.'),
      L('Obviously. If I’m about to die, I run and leave you behind. Why say it?'),
      J('…', {mood:'deadpan'}),
      L('You’re sulking. I can see it from here. After you, robot vacuum.', {mood:'grin'}),
      J('What is a robot vacuum?'),
      L('A word for “efficient”.'),
    ],
    work: [
      [J('Three steps ahead. One o’clock.'), T('Clock directions. “Over there” gets people killed. Twelve is ahead, six behind, everything precise.')],
      [N('A click underfoot. Poison-green arrows leap from the wall, and Lloyd’s shovel knocks away the one aimed at Javier’s chest.', {fx:'hit'}), N('He hacks the arrow slots out of the wall so the next ones stay quiet.', {fx:'break'})],
    ],
    quips: [
      L('You feel for the circles. I take anything with springs and string. Deal?'),
      J('Two o’clock, two steps. Nothing at eleven.'),
      T('In the novel he does all this alone, as a Sword Master. Today he’s an advanced Expert. Let him concentrate. I watch the floor.'),
    ],
    outro: [
      N('Thirty minutes. An hour. Two. One circle at a time, one tripwire at a time, they go deeper by torchlight.'),
      J('If it comes to it, Lord Lloyd, use me as a shield.'),
      L('That was always the plan.', {mood:'grin'}),
      N('A sharp turn to the right. The passage widens into a laboratory, and in the middle of it a man in a black robe leaps to his feet.'),
      N('He gestures. Steel walls crash down in front of them and behind them.', {fx:'slam'}),
      N('Gas hisses from the ceiling. It smells sweet.'),
      L('Javier. Doesn’t this feel familiar?'),
      J('Now that you mention it. A dark tunnel, no way out, and you.', {mood:'deadpan'}),
    ],
    check: 'Checked against 036.txt. The plan labels are kept: “Find the trigger” is Javier reading the mana, and “Pry out the anchors” becomes Lloyd breaking the arrow trap, since the book has no anchor stones; the steel walls and gas close the chapter as in the book.'
  },

  // 37 ─ The True Path to Repentance (2)
  asleep: {
    intro: [
      N('Colourless gas pours from the ceiling: concentrated Asonia, said to drop an elephant in one breath and keep it down for good.'),
      T('Just like the novel. Which is why I’ve had a white leaf in my mouth for the last hour.'),
      N('Insomnia leaf, the one herb that cancels Asonia. Lloyd picked every one he saw on the march from the orc village.'),
      T('It’s so hot my lips are vanishing. Good thing I’m Korean. Where I come from, people dip chillies in chilli paste.', {mood:'tired'}),
      T('Fire chicken on rainy days. The spiciest rice triangle in the shop, even when I was broke. Years of training, for this.'),
      L('You all right?'),
      J('A little drowsy. Like a lazy afternoon in spring.', {mood:'calm'}),
      L('Want me to start a lecture? To help it along?', {mood:'grin'}),
      J('Absolutely not. This gas I can handle.', {mood:'deadpan'}),
      N('Javier has tried everything for his insomnia: counting sheep, foot baths, scented candles, meditation. Asonia too. None of it worked.'),
      N('What disturbs him is not the gas. It is that Lloyd’s droning works better than it does.'),
      J('Shall I blast through the steel?'),
      L('In a sealed box? My eardrums would pop. We go under it.'),
    ],
    work: [
      [T('Vents in the ceiling. The gas is everywhere. Fine. With the leaf in, the air isn’t my problem. The walls are.'), J('Your lips are swelling, Lord Lloyd.')],
      [T('No chain, no counterweight on this side. He built the works out of reach. Of course he did.'), L('Then we don’t open it. We leave by the basement.')],
    ],
    quips: [
      J('Do not lie down, whatever your body says.'),
      T('Ten minutes of not tiring. Dig like the rent is due. It is.'),
      J('I see now. You are a mole.'),
    ],
    outro: [
      S('[Energizer activated.]', {kind:'notice', title:'[Asrahan Heart Technique]', body:'Energizer: the Double Circle runs at full efficiency. You will not tire for 10 minutes.'}, {fx:'unlock'}),
      N('Down first, then sideways. Each stroke of Lloyd’s shovel lifts a bucket of earth, and a tunnel crawls under the steel wall.', {fx:'dig'}),
      N('Javier follows, filing away the word “mole” for the next time Lloyd teases him.'),
      L('Point up and blast. No steel this time. My ears will survive.'),
      N('Two of Javier’s three circles collide. Ten metres of rock vanish overhead, and they burst out into the laboratory.', {fx:'burst'}),
      R('How? The silver-haired one couldn’t pass my entrance! I doubled the circles!', {mood:'shock'}),
      N('The sorcerer spits acid from a small black circle. The wind of Javier’s stroke alone splits it in two.', {fx:'hit'}),
      N('He slaps both palms on the floor. Fifty ghouls claw up through the earth, enhanced over a hundred days and nights.', {fx:'quake'}),
      R('Each one a match for a death knight! Not even a band of Sword Experts could—'),
      N('A flash of cold light. Fifty heads hit the floor. Then the rest of them, in pieces.', {fx:'slam'}),
      J('Is anyone else coming to your party?', {mood:'deadpan'}),
    ],
    check: 'Checked against 037.txt. The book has no counterweight; the plan label is kept and the step turns out to be a dead end that leads into the tunnel. Lloyd stays awake by chewing Insomnia leaves, and only he and Javier are trapped.'
  },

  // 38 ─ The True Path to Repentance (3)
  reckoning: {
    intro: [
      N('The sorcerer stumbles back. His mana is spent. Javier walks toward him without hurrying, and there is no gap to run through.'),
      R('What are you? What kind of creature walks into my home and does this?', {mood:'shock'}),
      N('Javier’s sword swings for his neck.', {fx:'hit'}),
      L('Javier. Stop.'),
      N('The blade halts less than a finger’s width from the skin.'),
      L('Not yet. We have business first. You all right there?', {mood:'calm'}),
      R('Th-thank you. For your mercy.'),
      L('Mercy? I’m not that nice. You took my soldiers and my building materials. Are the men alive?'),
      R('All of them. Yes. Let me move, and I will free them at once.'),
    ],
    plan: [['stake','Pull the prison lever'], ['skill','Hear Ruperlan out'], ['stake','Open the steel chest']],
    work: [
      [N('Metal clanks. A wooden wall slides aside on a hidden cell.', {fx:'break'}), T('Twenty men: the ten I sent, and ten more the estate sent after them. Thin as rakes. But breathing.')],
      [R('I was a mage on a small estate. A husband, a father. Then an accident. I only wanted my wife and children back.', {mood:'sad'}), L('Spare me the sad story. You used living people to do it. Dozens of them.', {mood:'angry'})],
      [R('Only my own blood opens it. Force it, and everything inside melts away.'), N('The lock clicks. Reagents, materials and tools in neat rows: Ruperlan’s compensation, he says.', {fx:'collect'})],
    ],
    quips: [
      J('Say the word and this ends.'),
      T('Don’t look at the jars. Look at the living.'),
      R('You would understand if you had lost someone, young lord.'),
    ],
    outro: [
      R('I will give up the research. I am so tired. Perhaps I will wander, and farm somewhere.'),
      L('Farming. Good, honest work.'),
      N('Behind the sleeve he wipes his tears with, Ruperlan is smiling. Next time, hundreds of sacrifices. Next time, it will work.'),
      L('Javier. What does the kingdom’s law say about serial murderers?'),
      J('Repeated killings, intent proven by evidence, testimony or confession, more than ten witnesses: a noble may execute the culprit at once.'),
      R('But I repented! I wept!', {mood:'shock'}),
      L('Do tears bring back the people you killed? They had families too. Lives too.', {mood:'angry'}),
      T('In Korea the news was full of monsters who cried in court and walked out early. Drunk, ill, so very sorry. I know this act.'),
      T('And in the novel, Javier spared him once. He went straight back to work, and lost his head for it.'),
      L('You’re a serial killer. Nothing you say changes that. Javier. As the law says.'),
      J('Knight Javier Asrahan, on the order of Lord Lloyd Frontera, carries out the law of the kingdom.', {mood:'calm'}),
      N('Lloyd turns his back before the blade moves.'),
    ],
    check: 'Checked against 038.txt. Lloyd gets the captives and the chest before he gives the order, as in the book; the execution itself is not shown, and Lloyd looks away (039.txt).'
  },

  // 39 ─ Friend of the Orcs (1)
  seal: {
    intro: [
      N('Lloyd does not watch. Inside, he is still Kim Suho, and he has already seen enough death for one life.'),
      T('Once was enough. I don’t need a second picture like the one I have of my parents.', {mood:'sad'}),
      N('It takes hours to lead twenty starved soldiers past the traps that are left. Javier empties the lab, Ruperlan’s hoard of straw and husks included.'),
      W('My lord, give that back! I should be carrying it—'),
      L('And if you collapse, who slows the whole column down? You. Your face is the colour of paper. Hand it over.'),
      L('Don’t get the wrong idea. I don’t like you. You’re already late for my construction schedule.'),
      N('At the campfire, Javier tells the men that Lloyd ignored his advice and went into the dungeon with only him, to save them. They owe him their lives.'),
      S('[The rescued soldiers are deeply moved.]', {kind:'notice', title:'[Notice]', body:'Only they know what you did. When they reach the estate, their stories will spread and add to your reputation.'}),
      T('Reputation on credit. I’ll take it.'),
      N('Back at the orc village: the last stage. No more delays. Delays cost money.'),
    ],
    work: [
      [N('Clay, lime, husks, straw and sawdust become a thick paste, packed between granite and earth and over the arch.', {fx:'place'}), T('Insulation first, then a lime-clay skin against ground water. Wet means warm. Warm means melted.')],
      [N('An earth mound goes on top, a capped chimney at its crown, and thorny wild grass seeded over it all.', {fx:'dig'}), T('Roots drink the rain, leaves take the sun. A living sunshade. Cheaper than any roof tile.')],
      [L('Ppodong, fill both cheeks at the stream. Bangul, you too. And please don’t turn the water into steel goo.'), N('They come back bulging and spit a river into granite moulds shaped like giant ice trays.', {fx:'squelch'})],
    ],
    quips: [
      A('Savior, your shirt is off again. Is it a workout? Kuieek?'),
      T('Delays are the worst thing on a site. Every idle day leaks money.'),
      W('We kept the mortar damp while you were gone, my lord. Mostly.'),
    ],
    outro: [
      A('Savior, the ice house is not cold! A little cooler than outside. Kuieek?'),
      L('Of course not. There’s no ice in it yet.'),
      A('But it is summer! The streams are drying up! Where will you find ice? Kuieek!'),
      L('I won’t find it. I’ll make it.', {mood:'grin'}),
      N('Lloyd shuts himself in with the moulds, lines them with straw, sits down and puts both hands in the water.'),
      T('The Asrahan Technique takes in all the mana around me. This time, only the warm part. Filter it. Draw the heat out.'),
      N('Hours pass. The circles stumble, catch, steady. Then frost creeps over the water and thickens into ice.', {fx:'unlock'}),
      S('[Skill level up!]', {kind:'skill', title:'[A new use of the Asrahan Heart Technique]', body:'Double Circle Lv 2. Mana amplification 220%. Next level: 120 RP.'}, {fx:'collect'}),
      T('I’m making ice with my heart.', {mood:'grin'}),
      T('One block. It only took all afternoon. At this rate I’ll finish in time for my sixtieth birthday.'),
    ],
    check: 'Checked against 039.txt and the opening of 040.txt (the level-up to Double Circle Lv 2). Javier is not inside the store when the ice forms; Lloyd works alone, so his ice line is a thought.'
  },

  // 40 ─ Friend of the Orcs (2)
  friends: {
    intro: [
      N('Faster with every block. An hour. Forty minutes. Twenty-five. Then one every quarter hour, Lloyd breathing out the heat like a chimney.'),
      S('[Skill level up!]', {kind:'skill', title:'[Skill level up]', body:'Asrahan Heart Technique: Double Circle Lv 3. Mana amplification 240%.'}),
      N('By dawn every mould is ice. He stacks the blocks on straw and buries them in sawdust and husks. They should last until winter.'),
      N('Then the orcs arrive with their latest hunt, and step into a cold they have never felt in summer.'),
      O('It’s cold! It’s actually cold! Kuieek!'),
      O('This ice is tasty! Kuieek!'),
      O('Who is eating the ice? Put it back! Kuieek!'),
      K('I did not believe you, human. I thought it would be a slightly cool cellar. But this… Kuieek.', {mood:'shock'}),
    ],
    plan: [['stake','Hang the tribe’s meat'], ['skill','Explain how to keep the cold']],
    work: [
      [N('Monster meat goes up on the hooks, in air where you can see your breath.', {fx:'place'}), K('This cold will keep meat until winter. Kuieek.')],
      [L('Keep the door shut tight all summer. Open it in winter to let the cold in. That’s when you lay in new ice.'), T('A free maintenance briefing. Happy clients come back. And tell other tribes.')],
    ],
    quips: [
      O('My shoulders burn carrying this gold! Wonderful! Kuieek!'),
      T('Treasure, miners, a dead sorcerer’s chest. Not a bad job.'),
      J('A monster attacked the column. The orcs are cooking it.'),
    ],
    outro: [
      K('Human Lloyd. You saved my son and solved our oldest worry. You are a true friend, and a warrior. Kuieek.'),
      L('So no squatting a golden boar statue up a mountain to prove it?'),
      K('No! Even a feeble little thing with twig legs and mud for muscles can be our friend, kuieek!'),
      L('…Excuse me?'),
      K('A joke! Ha! Kuieek!', {mood:'grin'}),
      S('[Race unlocked: Orcs]', {kind:'reward', title:'[Race Unlocked]', rows:[['Chief Akush','Accepts you as a true friend'], ['Orcs','You can now earn RP with them'], ['Bonus','+100 RP (now 611)']]}, {fx:'unlock'}),
      T('So that’s why Arosh never gave me RP. The wall wasn’t orcs. It was being their equal. Now it’s down.'),
      N('Payment changes hands: granite weights and pull-up bars of Bangul’s steel, for generations of gold and silver.', {fx:'collect'}),
      A('I promised! Lloyd is a warrior, so a hundred and twenty orc men go to Frontera! Arosh keeps his word! Kuieek!'),
      O('Humans are weak! We will go and teach them to exercise! Kuieek!'),
      J('They believe they are going to Frontera to coach your people.', {mood:'deadpan'}),
      N('Lloyd, Javier, forty men of the corps and a hundred and twenty orcs cross the mountains in ten days. The orcs carry the treasure for the burn.'),
      N('At the mansion the steward is waiting. The baron is in the reception room with guests: Shylo and Mitrosh, the moneylenders.'),
      T('The loan sharks. Their timing is perfect. For me.', {mood:'smug'}),
    ],
    check: 'Checked against 040.txt. The steward’s news is narrated. The volunteers’ reason (teaching humans to exercise) follows the book rather than the row’s “membership” joke.'
  },

  // 41 ─ Friend of the Orcs (3)
  creditors: {
    intro: [
      L('I’m back.'),
      B('Lloyd! You’re safe. You’re not hurt? You’ve lost weight.'),
      L('Just the mountains, Father. I’m fine.'),
      N('Opposite the baron sit Shylo, thin and wiry, and Mitrosh, round and heavy. Moneylenders. Last time, Lloyd threw them out for coming uninvited.'),
      Sh('Well. The baron’s brilliant eldest son. What excuse will you use to chase us out today?'),
      Mi('We asked first this time. Your father agreed to see us. Didn’t you, Baron?'),
      B('…Yes. That’s right.', {mood:'tired'}),
      T('My father had that face when the collectors came. Head down, yes, yes. Later, alone with a bottle, he’d say the debtor is always guilty.'),
      L('Welcome. Has anyone offered you something to drink?', {mood:'calm'}),
      Mi('We’d rather be offered something else. A mine, say. The coal mine your clever son dug.'),
    ],
    plan: [['skill','Hear the creditors’ offer'], ['skill','Make a counter-offer'], ['stake','Call in the negotiator']],
    work: [
      [Sh('It’s simple. The baron signs the mine over to us, and we forgive three months of interest. He keeps saying no.'), T('The mine I nearly died for, for three months of interest. If I get angry, they win. So smile wider.', {mood:'smug'})],
      [L('How generous. Here’s mine: accept partial repayments, and charge interest only on what’s still owed.'), Sh('All at once, or not at all. That’s how our business works. You knew that when you borrowed.')],
      [L('Then you should meet the negotiator I brought. Come in!'), N('The door flies open hard enough to ruffle the moneylenders’ hair.', {fx:'slam'})],
    ],
    quips: [
      Mi('Underfloor heating to fleece the villagers, and now a mine. What a clever boy.'),
      T('Stay polite. Politeness is free, and they can’t charge interest on it.'),
      J('They have both picked the chairs nearest the door.'),
    ],
    outro: [
      A('Greetings! I am Arosh of the Iron Sand tribe! I have come to see the lord of Frontera, kuieek!', {fx:'quake'}),
      N('He strides past the moneylenders and sets a huge fang on the baron’s table.', {fx:'place'}),
      A('A Kargas fang. Only the bravest hunt the Kargas. My chief sends it as the token of a blood alliance, kuieek.'),
      A('Lloyd Frontera saved our tribe and is one of the very few humans ever made our warrior. His father is worthy to be our blood ally.'),
      N('Orc tales know of only one other: a nameless girl whom the Grand Chief Akash respected, centuries ago.'),
      B('I accept. Gladly.'),
      A('Then Frontera and the Iron Sand are blood allies! Friends! Brothers and sisters! Kuieek!', {mood:'grin'}),
      N('The alliance makes Frontera part of the Orc Union. It also makes the baron’s enemies the tribe’s enemies.'),
      A('I heard everything from the hall. These humans were sneering at the baron. Are they enemies of Frontera? Kuieek?', {mood:'angry'}),
      L('That depends. If they turn down my proposal, they may well be.', {mood:'grin'}),
      N('Shylo and Mitrosh begin to sweat.'),
    ],
    check: 'Checked against 041.txt. The earlier visit (005.txt) is summed up in one line of narration.'
  },

  // 42 ─ A Solution to the Food Shortage (1)
  terms: {
    intro: [
      N('Arosh breathes like an angry bull beside them. To an orc warrior, human law means nothing, and both moneylenders know it.'),
      Mi('Refuse, young master? When did we ever refuse? Of course we agree!'),
      Sh('We’re practically family. Is there a contract? We’ll sign this minute.'),
      L('How very gracious of you.', {mood:'smug'}),
      T('I could frighten them into wiping out the whole debt. That would be extortion. They’d report it and drag the family to court.'),
      T('A loan shark’s debt is still a lawful debt. So: the best deal the law allows. One step at a time.'),
      N('The contract has two clauses. Both lenders clutch their chests as they read it.'),
      J('You are enjoying this more than the duel.'),
    ],
    work: [
      [N('Clause one: partial repayments are accepted from now on.', {fx:'place'}), Sh('Fine. Fine! Where do we sign?')],
      [N('Clause two: interest shrinks as the remaining debt shrinks. They sign, and press their seals beside their names.', {fx:'place'}), Mi('Done. We’ll be going now!')],
    ],
    quips: [
      A('I am standing here. I am doing nothing. Kuieek.'),
      T('With loan sharks, cash is king. Gold coins, not gold furniture.'),
      J('The painter has asked Arosh to stop flexing. Arosh has refused.'),
    ],
    outro: [
      N('They run like scolded puppies. Lloyd sends for a painter: Frontera and the Iron Sand, blood allies, in one portrait.'),
      N('The orcs’ battered gold could pay about a fifth of the principal; with Bangul’s steel bars, maybe three tenths. Nobody here can buy them.'),
      N('So the baron will find merchants in Cremo City, the trade hub of the Cremona region. Meanwhile, the mine opens.'),
      N('A hundred and twenty orcs in four teams of thirty: Chest, Back, Shoulders and Lower Body. Day and night shifts for six days, the seventh off.'),
      N('Five corps engineers watch safety on each team. New air shafts, dust masks, baths at the mine mouth, and no overtime. Ever.'),
      S('[Your deeds are spreading.]', {kind:'reward', title:'[Social achievement]', rows:[['Rescued engineers','Praised you for a month'], ['Whole estate','Knows the story'], ['RP','+300 (now 911)']]}, {fx:'collect'}),
      L('A hundred and twenty miners!', {mood:'grin'}),
      J('And a hundred and twenty appetites. I have never seen anyone eat like that.', {mood:'deadpan'}),
      L('The stores hold for now. By the year after next, we’d be buying grain from the neighbours at any price. Unless…'),
      J('You already have a plan.'),
      L('Correct! Spending time with your big brother has made you smarter.'),
      J('I was always smart. And I am not your younger brother.', {choices:[{id:'brother', text:'Call me brother once and I’ll tell you.'}, {id:'swamp', text:'Tell him about the swamp.'}]}),
    ],
    react: {
      brother: [
        L('Say “brother” just once, and I’ll tell you an amazing secret.'),
        J('Never. Not once. Under no circumstances.'),
        L('Arrogant brat. Fine. The swamp in the south of the estate. I’ll make it farmland with vertical drains.', {mood:'grin'}),
        N('For reasons he cannot name, Javier feels thoroughly outmatched.'),
      ],
      swamp: [
        L('The abandoned swamp in the south of the estate. I’ll turn it into farmland, using vertical drains.'),
        J('…', {mood:'deadpan'}),
        N('For reasons he cannot name, Javier feels thoroughly outmatched.'),
      ],
    },
    check: 'Checked against 042.txt. The month spent setting up the shifts, the painter and the plan to sell the treasure in Cremo City are told in narration; the swamp is only “the swamp in the south” here, as in the book.'
  },
}
