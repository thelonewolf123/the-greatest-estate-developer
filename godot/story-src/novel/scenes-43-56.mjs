// Chapters 43 to 56: the Marez Swamp, Hamang, the onion, the Radona poison,
// the reservoir, the aqueduct and the walk into Lacona's mansion.
// Every line is newly written for the game and checked against the chapter
// texts in source-library. See README.md for the schema and facts.md.

const say = s => (t, mood, x) => ({s, t, ...(mood ? {mood} : {}), ...(x || {})})
const N = say('Narrator')
const L = say('Lloyd')
const T = say('Lloyd (thought)')
const J = say('Javier')
const B = say('Baron')
const BS = say('Baroness')
const F = say('Sir Bayern')     // the knight who leads the engineers
const V = say('Viscount Lacona')
const C = say('Sir Curno')
const AD = say('Administrator')    // Viscount Lacona's administrator
const H = say('Hamang')
const P = say('Ppodong')
const G = say('Bangul')
const VL = say('Villager')
const W = say('Worker')
const O = say('Orc')
const M = say('Maid')
const S = (t, sys, fx) => ({s:'System', t, sys, ...(fx ? {fx} : {})})

export default {
  // 43 ─ The Marez Swamp, surveyed with the baron
  bog: {
    intro: [
      N('Kim Suho, a civil engineering student from Seoul, fell asleep over a web novel and woke as Lloyd Frontera, the estate’s notorious wastrel. The debt came with the body.'),
      N('The lenders now accept partial payments. The coal mine runs on a hundred and twenty orc miners. And orc miners eat more than anyone has ever eaten.'),
      T('The stores hold for now. By the year after next they won’t. More mouths need more farmland, and we have none.', 'tired'),
      N('Except one place. South of the estate lies the Marez Swamp: sticky mud, reeds, and things nobody can name. Frontera holds the north half, Viscount Lacona the south.'),
      N('For generations both lords have treated it as if it did not exist. This morning Lloyd took a plan to reclaim it to the baron’s office, armed with arguments.'),
      B('A survey of the swamp? Splendid. I’m coming with you. No servants, just the two of us. Wait while I change.', 'grin'),
      T('He’s coming? I prepared five answers for a no. I prepared nothing for a yes.', 'shock'),
      N('The baron put on oiled knee-high boots, strapped on a short sword, and had a maid pack a lunch. Two hours later, the boots have surrendered.'),
      L('Father, the mud is over your knees. Your boots are full of swamp.', 'calm'),
      B('I expected as much. This is nothing.'),
      N('He wades thigh-deep, panting, holding a lunch basket above his head with both hands as if it were a holy relic.'),
      L('Let me carry the basket. It must be hard to keep your balance like that.'),
      B('I invited myself. I won’t have you carrying my load. Keep your eyes on your work.'),
      T('It’s a survey, not a picnic. Why is he so happy? Fine. The skill records everything by itself. I can study the data at home.'),
    ],
    work: [
      [T('Intermediate Surveying: forty metres by forty per use, saved automatically. This swamp is going to take a great many forties.'), B('Phew… phew… don’t mind me!')],
      [N('Lloyd drives a pole into the muck. It comes up black and dripping: peat, layer on layer of it, soaked like a sponge.', null, {fx:'squelch'}), T('Centuries of rotten reeds full of water. Squeeze the water out and the ground firms up. That’s the whole trick.')],
    ],
    outro: [
      N('They rest on a flat rock on a small dry mound in the middle of the swamp. The baron unwraps a wooden lunch box tied in clean white cloth.'),
      B('The best meal there is. Boiled eggs, and tomatoes with plenty of honey. Here, a fork.', 'grin'),
      T('Eggs and tomatoes? A noble’s picnic?'),
      B('You loved these as a boy. You turned down every rich dish in the house for them. It drove me to despair.', 'calm'),
      B('Sometimes I wish I had simply let you eat as many as you liked.', 'sad'),
      N('Lloyd holds an empty fork and says nothing. The baron peels an egg for him, offers salt, and reminds him to drink so it doesn’t stick in his throat.'),
      N('The baron wants to apologise for the years he treated his son as a stain on the family. The words won’t come. He passes the water instead. Lloyd passes the salt.'),
      N('On the way home, Lloyd carries the basket. This time the baron lets him.'),
      N('Twenty days of surveying follow. The data is good; the design is not. Two rivers’ tributaries, endless variables, and no computer to simulate any of it.'),
      N('One night Javier stirs in his armchair. Lloyd lulls him back to sleep with the textbook chapter on levee drainage, and finds his answer in it.'),
      N('By moonlight he shovels a four-metre model of Marez in the backyard. All the next day, under the summer sun, he floods it, fails, and shouts “Again!”'),
      N('The household gathers to watch. Some think he has discovered mud pies. Nobody laughs at him any more, which is new. At sunset the water finally runs true.'),
      L('Got it!', 'grin'),
      S('A window opens over the mud model.', {kind:'notice', title:'[Notice]', body:'You overcame your limits with wisdom and determination. A new skill option has been unlocked.'}, 'unlock'),
    ],
    quips: [
      B('Mind the basket! Not me. The basket!'),
      T('Forty by forty. Again. Forty by forty. Again.'),
      T('Mosquitoes. Of course this world has mosquitoes.'),
    ],
    check: 'Checked against 043.txt. Departures: the core sample is a game step (the book only surveys); Javier has no lines because the baron and Lloyd went alone, and he appears only in the night lullaby.'
  },

  // 44 ─ Simulation Mode, then the third random draw
  drawing: {
    plan: [['skill','Rehearse in Simulation Mode'], ['stake','Call Ppodong and Bangul'], ['skill','Execute the random draw']],
    intro: [
      S('The window rewrites itself.', {kind:'skill', title:'[New skill option unlocked]', body:'Design option ③ Simulation Mode: load survey terrain into the design space and watch how it changes physically.'}, 'unlock'),
      T('A simulator. The exact thing I wished for. Manuals later. Open it.', 'shock'),
      L('Design.'),
      N('A holographic design space unfolds that only Lloyd can see. He loads Marez into it and switches Simulation Mode on. The terrain becomes dots and lines.'),
      N('He pinches a contour line and pulls. A hill rises, and mud and water slide off it into the low ground around it.'),
      T('It’s a terrain editor. Civil engineering means calculating the land and then beating it. Now I can rehearse the beating as often as I like.', 'grin'),
      N('He flattens the backyard model, washes off the mud, and locks himself in his room for five days.'),
      J('Lloyd, it is time for lunch. You also ignored the breakfast I brought.'),
      L('Leave it there. Can’t you see how focused I am?'),
      J('I see a man conducting thin air from dawn to dusk.', 'deadpan'),
      L('The hands are full of nerves. Moving them wakes up the brain. Everyone knows that.'),
      J('If you skip another meal, I will tell the baroness you are neglecting your health.'),
      T('The ultimate weapon.', 'shock'),
      L('…Fine. Sit in the armchair and I’ll eat. Now relax. Packed drains work much like sand drains: a casing pipe is driven to a depth of…', 'calm'),
      J('What are you… zzz.', 'tired'),
      N('For five days the knight nags and the young lord answers with textbook lullabies. On the fifth day the plan for Marez is finished.'),
    ],
    work: [
      [T('Levee here, channel there, flood it… holds. To Javier I look like a man conducting an invisible orchestra.')],
      [N('Moonlight in the backyard. Javier sleeps indoors, courtesy of a lecture on plastic board drains.'), P('Ppodong!')],
      [S('The draw menu opens.', {kind:'notice', title:'[Fantastical Creature Random Draw]', body:'Invest RP to summon a creature that pledges absolute loyalty. Third draw: 100 RP. Execute? YES / NO'}), T('931 RP saved, twenty of them from eating eggs in a swamp. Four big water movers, at half again per draw. 800 should cover it.')],
    ],
    outro: [
      N('Lloyd presses YES. A magic circle opens in the air and a silhouette forms: round body, round head, round rump, round legs.', null, {fx:'burst'}),
      T('Round. Very round. Please don’t be another hamster.'),
      N('With a crackle, the third creature arrives, squeaks, and flies straight into Lloyd’s hands.'),
      H('Hamang!'),
      N('It is soft, plump and pink. It is a baby hippopotamus, and it fits in his two palms.'),
      L('…Why is a water-loving hippo turning up here?', 'shock'),
      S('Draw complete.', {kind:'summon', title:'[Random draw]', result:'Hamang', grade:'Third draw · 100 RP', body:'A tiny, chubby, pink baby hippo.'}, 'unlock'),
      H('Hamang!', 'grin'),
      G('Bangul!'),
      T('Round enough to bounce. Cute enough to be a crime. Useful? Ask me tomorrow.'),
    ],
    quips: [
      P('Ppodong?'),
      G('Bangul?'),
      T('YES or NO. The System never offers MAYBE.'),
    ],
    check: 'Checked against 044.txt. Departure: Javier stands in the yard in the game, but in the book he is asleep indoors during the night draw, so he has no lines after dark.'
  },

  // 45 ─ Hamang's manual, the daily limit, the first drink
  hamang: {
    intro: [
      N('Ppodong and Bangul greet the newcomer. Hamang wriggles its round rump in Lloyd’s palm and beams.'),
      L('Do you have a manual too, Hamang?'),
      N('Hamang opens its mouth. Inside is a crumpled note.'),
      S('Lloyd unfolds it.', {kind:'notice', title:'[Hamang User Manual]', body:'A lovable baby hippo; loyal for life, never abandon it. Does not eat sunflower seeds. Has no giant form. Skill: One-Shot (Lv. 1).'}),
      L('You really don’t like sunflower seeds? And you can’t grow huge like Ppodong?'),
      H('Hamang! Hamamang!'),
      T('It doesn’t need to, because it’s already cute enough. That’s the answer. I drew a dud.', 'sad'),
      N('He tries a fourth draw at once, for 150 RP. His fingertip gets an electric jolt.', null, {fx:'hit'}),
      S('A notice blocks the menu.', {kind:'notice', title:'[Notice]', body:'The random draw can be executed once per day. Next draw available in 23h 47m 16s.'}),
      T('A daily limit. Like day labour in Korea: rain, no job at the labour office, the boss takes a day off so you do too.', 'tired'),
      T('I spent those days studying instead of sulking. So: do what I can today. What is One-Shot?'),
      L('Hamang, do you like drinking water? How much?'),
      H('Hamamang!'),
      N('Hamang spreads two tiny arms as wide as they will go. About one palm’s width.'),
      T('A balloon’s worth, at best. Still, I check things myself. South, to the swamp.'),
    ],
    work: [
      [T('Peg at the waterline, so I’ll see if it moves even a hand’s width. Mosquitoes: present, hungry, unionised.')],
      [L('Go on. Drink as much as you like. All of it, if you want.'), H('Hamamang!', 'grin')],
    ],
    outro: [
      N('Hamang wiggles its rump for leverage, dips its head, and drinks. The swamp makes the sound of an enormous drain.', null, {fx:'squelch'}),
      N('The waterline races back past the peg, several paces in moments. And Hamang grows: two metres, three, five, and on.'),
      L('…What?', 'shock'),
      N('Lloyd scrambles back to avoid being sat on. What looms over him now is a water balloon fifty metres wide.'),
      H('Hamang! …Burp.'),
      L('Hamang? Are you all right? No stomach ache?'),
      H('Hamang!', 'grin'),
      N('Where the water was, fish and tadpoles flop on bare mud. It is one small corner of a vast swamp, but it is dry.'),
      T('The dud is a jackpot. No more draws needed. Hamang takes the surface water…', 'grin'),
      T('…and vertical drains take what’s trapped in the peat. The reclamation starts tomorrow.'),
    ],
    quips: [
      T('Mosquitoes. Draining this swamp is now personal.'),
      H('Hamang!'),
      T('Stay calm. Even a bucket or two would be a start.'),
    ],
    check: 'Checked against 045.txt. Departure: the game plays this in the morning; in the book Lloyd walks south under the moon straight after the draw, alone with Hamang.'
  },

  // 46 ─ Sand drains, levees and three months of work
  drain: {
    intro: [
      N('Next morning at Marez. A hundred and twenty combat engineers stand in rows; the corps has doubled since the ondol days. Javier and Sir Bayern stand beside Lloyd.'),
      L('Starting today, we turn this swamp into farmland.'),
      N('A frog answers. Nobody laughs. These men have built floors, roads, a mine and an icehouse. They know Lloyd’s briefings matter.'),
      L('Rule one: move in pairs. Sink alone in these reeds and nobody will find you until you’re dried out like salted fish.'),
      L('Rule two: in this heat, a break every hour and salted water at every break. Not plain water, or you’ll faint.'),
      W('Sir, what if the salted water tastes awful?'),
      L('Drink it. Faint because you didn’t, and a day comes off your bonus.', 'smug'),
      W('Yes, sir!'),
      L('Last and most important: the swamp water belongs to Hamang. Use the portable toilets. Anyone caught peeing in the swamp goes to the brig.'),
      N('Then he lifts a tiny pink hippo out of his coat. The ranks murmur: another of the young lord’s summons.'),
      L('Hamang, drink. Then roll over to that stream and spit it out, a little at a time, or you’ll flood everyone downstream.'),
      N('Hamang drinks, swells to ten metres, twenty, fifty, rolls off like a hill of water, and empties into the stream, fish, frogs and all.', null, {fx:'squelch'}),
      W('…What am I looking at?', 'shock'),
      L('Shovels! Clear every root and rotten stem from the marked lines. Bad groundwork means leaking levees.'),
    ],
    work: [
      [T('A hole every four metres, half a metre wide, ten deep. Modern sand drains, minus every modern machine.'), J('Show me where.')],
      [N('Javier’s sword strikes each mark and mana punches a hole ten metres down. Sir Bayern’s team plants an eleven-metre hollow bamboo pole in each.', null, {fx:'dig'}), N('Ppodong empties cheek pouches full of river sand, and the engineers shovel it in around the bamboo.')],
      [L('Ppodong, roll!'), N('Several tons of hamster roll across the field. Water squeezes out of the peat into the sand, and Hamang sips it up through the bamboo like straws.')],
    ],
    outro: [
      N('The peat shrinks under the weight. Ground that was a soaked sponge for thousands of years packs down firm. Lloyd calls it consolidation and looks delighted.'),
      T('The vertical drain method dates from 1936. Today it was done with a sword, bamboo straws, a hamster and a hippo.'),
      N('Then the levees: Ppodong spits out soil like a dump truck and rolls the slopes flat, and the engineers lay strips of turf so roots will hold the earth.'),
      T('Gentle slopes. Extra height for the settling still to come. A ditch along the foot. A levee is not a pile of dirt.'),
      N('The first section takes ten days. Marez is really dozens of small swamps, so the work goes sector by sector, and the dry summer helps.'),
      L('Keep going! When it’s all done, there’s a bonus party!', 'grin'),
      F('Into sector three! Water and a rest on the hour!'),
      N('Ten days a sector becomes nine, then eight, then six. Three months pass. The swamp becomes dry ground ringed with levees.'),
      N('The baron and baroness visit often, and so do the residents. The way they look at Lloyd shifts from amazement to respect.'),
      S('A window opens with a chime.', {kind:'notice', title:'[Notice]', body:'Every resident of the Frontera Barony is deeply moved by your miraculous achievement. A large amount of RP is granted.'}, 'collect'),
    ],
    quips: [
      F('Pairs! Nobody wanders off alone!'),
      W('Salted water again? …Yes, sir. Drinking it, sir.'),
      J('The hamster is rolling over my holes again.'),
    ],
    check: 'Checked against 046.txt. Sir Bayern leads the engineers here, as in the book. Departure: the three plan steps compress the order of work (holes, bamboo, sand, rolling) into game actions.'
  },

  // 47 ─ Waterwheels, and a visitor in a cape
  boundary: {
    intro: [
      S('A reward window opens.', {kind:'reward', title:'[Notice]', rows:[['Frontera’s admiration','Immense'], ['RP','+450']]}, 'collect'),
      T('Over a thousand RP, for the first time ever. I feel rich. Don’t spend it. Not yet.', 'grin'),
      N('Late summer. The sky has grown higher and the sun gentler. Autumn is coming, and in Frontera autumn brings heavy rain.'),
      T('That’s when the levees and drains face their real exam. If this land floods once, it’s a swamp again.'),
      J('Is that because the ground has sunk?'),
      L('Exactly. Squeeze water out of peat and the ground drops by that much. Low ground collects rain and won’t drain.'),
      J('Then pile more earth on top.'),
      L('Peat sinks again under the new earth. It never ends. Like blind dates: go on a hundred and you can still come home alone.'),
      J('What is a blind date?'),
      L('Something where all your effort gets you nowhere.'),
      J('Rather like your looks, my lord?', 'deadpan'),
      L('Exactly. Rather like your sleep.', 'grin'),
      L('So: waterwheels. The canals gather the water in one place, and screw pumps turned by the tributaries lift it out over the levee.'),
      T('Kinderdijk, minus the windmills. I paid the craftsmen in advance on day one. They should be here any moment.'),
    ],
    work: [
      [T('The middle has dropped the most. Lower than the rivers outside the levee when they flood. Pumps it is.')],
      [N('The old line runs through the middle of Marez: north half Frontera, south half Lacona. Lloyd walks it, smiling.'), T('Worthless for centuries. Not any more. Someone down south can read a map too.')],
    ],
    outro: [
      N('Riders come up from the south, about twenty of them. Not craftsmen. The man in front sits a white horse in a splendid cape.'),
      T('A cape, in this heat. The novel mentioned a southern neighbour who loves luxury. Viscount Lacona.'),
      C('You there. Are you in charge of this site?'),
      J('Mind your tone. This is Lloyd Frontera, the baron’s eldest son. Whom do you serve, and what is your business?', 'angry'),
      C('Lloyd Frontera? We want the lord of this estate. Where is the baron?'),
      L('Pardon me. Are you Viscount Lione Lacona? This is a conversation between nobles; the rest of you may stand back.', 'calm'),
      V('Rumour says Frontera’s heir is eccentric and reckless. The rumour seems sound.'),
      L('I’m flattered to be talked about. And your business, my lord?'),
      V('Land. Marez spans both our domains, and the south half is mine by the king’s trust. So the south half of this new farmland is mine.'),
      T('He waited until the work was nearly done, to claim half for nothing. Flies always find the picnic once it’s laid out.', 'angry'),
      V('Cede it, and fetch your father. Do not waste my time.', 'angry'),
      N('Over a hundred people are listening: his knights, the engineers, and the waterwheel craftsmen who have just arrived. Witnesses.'),
      L('Oh, I heard you, my lord. Flies are hard to ignore. Shall I explain, point by point, why your claim is worth nothing?', 'grin'),
    ],
    quips: [
      T('Waterwheels ordered. Craftsmen late. Mosquitoes, as ever, punctual.'),
      J('You are humming. That has never ended well for anyone.'),
      T('Rain is coming. Test everything twice.'),
    ],
    check: 'Checked against 047.txt. The viscount comes in person with about twenty knights; his knight (named Sir Curno in ch. 51) speaks first. The book gives +450 RP but a balance of 1,131, which does not add up, so only the +450 is shown. Departure: "Mark the new boundary" is a game step.'
  },

  // 48 ─ Article 321 and the onion
  migration: {
    intro: [
      L('Let me sum up, my lord. You claim the south half of the swamp, and therefore half of the farmland we built?'),
      V('Naturally.'),
      L('But Marez was wasteland for generations, and the kingdom’s land law covers exactly that: Article 321, the special provisions for cultivating wasteland.'),
      V('Article… what?', 'shock'),
      L('Wasteland is land unused for a century, with nobody living on it or farming it for a year. Whoever develops it, with intent, money and labour, owns it.', 'smug'),
      L('Conditions: people can live there for good, it suits farming for the long term, and it has yielded at least one harvest. Then it goes in the royal land register.'),
      N('The viscount had come to brush aside a drunk from the rumours. This one recites law as if he looked it up the night before.'),
      V('One harvest, you said. Have you harvested anything here, young man?', 'smug'),
      L('How funny you should ask. Would you move your horse two steps to the side?'),
      N('Lloyd leads the white horse aside himself and crouches where it stood, beside a green stalk.'),
      V('A weed?'),
      L('An onion.', 'grin'),
      N('He pulls a plump, reddish-brown onion out of the reclaimed ground and dusts it off.', null, {fx:'collect'}),
      L('Congratulations. You have just witnessed the first harvest of the Marez farmland, free of charge. Do take it home as a souvenir.'),
      N('The viscount does not take it. Lloyd ties it to his saddle.'),
      L('Javier, we have an honoured guest. Please see him home properly.'),
      J('I am Javier Asrahan, knight of Baron Frontera. I will see you safely to your border. This way, please.'),
      N('Javier grew that onion. Months ago Lloyd handed him a hoe and said his onions would protect Marez. A knight orphaned by war at five, he had only ever known the sword.'),
    ],
    work: [
      [B('A policy to settle Marez? Post it in my name, son. Gladly.'), N('The next day notices go up across the barony: the Marez Farmland Settlement Encouragement Policy.')],
      [N('Applicants come to put their names down. More than Lloyd planned for.'), T('Good. Empty farmland grows weeds, not wheat.')],
    ],
    outro: [
      N('South of the border, a copy of the notice reaches Viscount Lacona’s office, where he has been turning a certain onion over in his fingers for days.'),
      AD('My lord, Frontera is spreading these leaflets. They invite settlers onto the reclaimed Marez land, and the details are…'),
      V('Get to the point!', 'angry'),
      N('The viscount hurls the onion with a professional pitcher’s form. It bursts against the office wall.', null, {fx:'slam'}),
      N('What runs down the plaster is months of Sir Javier Asrahan’s careful gardening. Nobody in the room notices.'),
      V('Read it to me again!', 'angry'),
    ],
    quips: [
      W('Did you see the viscount’s face? After all our digging, he wanted it for free!'),
      L('Is something entertaining over here? Shovels!'),
      W('He nags, but he never forgets our breaks. Back to it.'),
    ],
    check: 'Checked against 048.txt (the file also holds chapter 49; chapter 48 ends when the viscount throws the onion). Departure: the engineers’ cheering and Lloyd snapping at them are moved to quips.'
  },

  // 49 ─ The leaflet, the rain test and the contracts
  ceremony: {
    intro: [
      N('In Lacona the onion is still sliding down the wall. The administrator, trembling, reads Frontera’s leaflet a second time.'),
      AD('Settlers on the Marez land get three years of help: free seed, no taxes at all, and one meal a day per household if the harvest fails.'),
      AD('And, er, in very small print at the bottom: settlers must stay on that land for five years.'),
      V('Five years bound, three years helped. Two lean years at the end, and they will work like oxen to survive them.', 'angry'),
      V('By then that swamp will be fine farmland. Half of it was mine.'),
      N('He bites his nails. Then he smiles, which is worse.'),
      V('Summon the supervisors of my dye workshops. At once.', 'smug'),
      N('In Frontera, meanwhile, the applicants have one worry, and it isn’t the small print. What happens to this land when it rains?'),
      T('Fair question. It was a swamp for longer than anyone remembers. So let’s show them.'),
      N('Six screw pumps are finished. The baron and baroness, the corps and most of the residents gather on the levee for a demonstration.'),
      L('Everyone, line up! Look, even the weather wants to help.', 'grin'),
      N('As if on cue, it starts to rain.'),
    ],
    work: [
      [N('Rainwater runs down the channels into the collecting basin, and the new waterwheel, still smelling of fresh wood, starts to turn.'), N('Its screw pumps lift the water uphill and pour it over the levee into the tributary. The basin drains fast. Then the rain stops.')],
      [VL('Not a puddle after that downpour… and the soil’s still moist!'), T('The drains take the surplus and the soil keeps the rest. Centuries of rotted reeds, so no manure needed.')],
    ],
    outro: [
      N('The fields are bare ochre earth with a few weeds. To tenant farmers who have never owned a furrow, it looks like hope.'),
      VL('Darling, we can’t farm someone else’s land forever. Our eldest wants to go to school in the city…'),
      VL('…I know. Let me think about it.'),
      N('At the edge of the field Lloyd sets up a neat table, a stack of contracts, and his friendliest smile.'),
      L('Come, sit! Some water? Well, what did you think of the land?', 'grin'),
      VL('I want it, young master. But I farm land for Hans, the orchard owner. He might not let me go.'),
      L('The territory backs this policy; nobody can stop a tenant who chooses to move. Finish your season with him first.', 'calm'),
      L('It won’t be easy. Five years of hard work. You don’t have to, of course… but a chance like this won’t come round again.', 'smug'),
      VL('I want to! Only… I can’t write.'),
      L('Then your thumb will do. Press here. And here. From next year this plot is yours to farm. Next!'),
      N('By evening every migration contract has been signed and the completion ceremony is over. Lloyd stands up, grinning.'),
      S('A golden window opens.', {kind:'notice', title:'[Notice]', body:'Monumental construction achievement: Marez, a swamp for untold years, is now fertile land. A milestone for Lorasia’s civil engineering. A special reward follows.'}, 'unlock'),
    ],
    quips: [
      B('Six pumps and a waterwheel. I counted them twice.'),
      VL('No manure needed? Truly?'),
      T('Thumbprints are binding. Ink pad: full.'),
    ],
    check: 'Checked against 049.txt (the same text also sits inside 048.txt). The baron and baroness attend but have no lines in the book here, so they only get a quip.'
  },

  // 50 ─ Rewards, a hologram, a welcome, a headache
  plans: {
    plan: [['skill','Survey a test plot'], ['stake','Project a test hut']],
    intro: [
      N('The completion ceremony is over. Lloyd and Javier are sorting the settlers’ contracts when windows start to fill the air.'),
      S('The first window.', {kind:'notice', title:'[Notice]', body:'Special rewards have been granted for a monumental achievement.'}, 'quest'),
      J('My lord? You are staring at nothing.'),
      L('Eye strain. That’s all.', 'calm'),
      J('Then rest. I will finish the paperwork.'),
      S('Skill experience pours in.', {kind:'skill', title:'[Skill level up]', body:'Surveying +2: Intermediate Lv. 3. 3,600 m² per use. Options: ① Land Price Assessment ② Underground Scanning.'}),
      S('And again.', {kind:'skill', title:'[Skill level up]', body:'Design +2: Intermediate Lv. 3. 216,000 m³ per use. Options: ① Blueprint Output ② Floor Plan Display (2D) ③ Simulation Mode.'}),
      T('Two levels each. I was about to pay RP for exactly this. Free. I never turn down free.', 'grin'),
      S('One line rewrites itself.', {kind:'skill', title:'[Skill option upgraded]', body:'Floor Plan Display (3D): shows a designed structure as a 3D hologram on the real ground. Visible only to you.'}, 'unlock'),
      T('A full-size hologram on the actual site. With Simulation Mode I can check stability while we build. This changes everything.', 'shock'),
    ],
    work: [
      [T('A quick survey of that patch of ground. Now a simple hut, designed in seconds.')],
      [L('Javier. Do you see anything there, at the tip of my finger?'), J('I see your finger, my lord. It is not a handsome finger.', 'deadpan')],
    ],
    outro: [
      L('Nothing else?'),
      J('Nothing else. Why does that please you?'),
      T('Because the hut is standing right there, and it’s still mine alone.', 'smug'),
      S('The rewards keep coming.', {kind:'reward', title:'[Reward]', rows:[['Shovel Mastery','Beginner Lv. 3'], ['Baron / Baroness','+5 / +5'], ['Javier Asrahan','+3'], ['Sir Bayern','+2'], ['Estate residents','+3'], ['RP','+206 (1,337)']]}, 'collect'),
      N('At the manor, butlers and maids come out to greet him: the same people who used to turn pale when they met him in a corridor.'),
      M('Welcome home, young master! If you need anything at all, please ask.', 'grin'),
      T('In Korea the only one who ever said welcome to me was the lady at the kimbap shop under my boarding house.', 'sad'),
      T('A café coffee for a group project made my hands shake. I was paid to be a test subject in a drug trial. Being unwelcome was normal.'),
      N('At dinner the baroness sits beside him and keeps the plates coming: meat, bread, fruit, roast duck. Reaching for salad twice earns a lecture.'),
      BS('Look how thin your cheeks have got. Eat. A man should not pick at his food.'),
      T('In the novel, about now, she’d be scrubbing floors as an unwanted guest and coughing blood from tuberculosis. Not this time.'),
      N('Lloyd spends the night running between his bed and the bathroom. In the morning his head pounds. So does Javier’s.'),
      M('Forgive me, my lord. My head has been splitting since I woke.', 'tired'),
      T('Three people, one headache. That is not a coincidence.', 'shock'),
    ],
    quips: [
      J('You have been smiling at thin air for an hour.'),
      T('Free. Free. Everything today is free.'),
      M('The young master said thank you to me. Twice!'),
    ],
    check: 'Checked against 050.txt. Departures: in the book the hologram hut test happens on a levee slope at Marez, not at the manor, and the two plan steps are a game addition.'
  },

  // 51 ─ Headaches, the Radona fruit and Sir Curno
  river: {
    intro: [
      N('Breakfast: wholemeal bread, sausage, salad, fried eggs and goat cheese. The baron and baroness smile at Lloyd, but something pinches behind the smiles.'),
      L('Do you both have headaches, by any chance?'),
      B('How did you know? Since dawn, both of us. I suppose a married couple come to share everything.', 'grin'),
      BS('Oh, darling. You do say the nicest things.'),
      T('Even in pain, they flirt. Javier has it. The maid has it. Every servant I passed in the corridor has it.'),
      L('Then I won’t keep you. I only came to say good morning.', 'calm'),
      T('No point frightening them before I know the cause. Find it first.'),
      L('Why the face, Javier? You look like a dog left out in the rain.'),
      J('I am not a dog, my lord.', 'deadpan'),
      N('Outside, in the cool early-autumn morning, the estate is busy: farmers, women with fresh goat milk, boys splitting firewood. Every brow is creased.'),
      VL('Young master! A headache? Since dawn, yes. My wife and children too. Bad dreams, I expect. I’ll say a prayer tonight.'),
      L('An illness, or something everyone shares. The air. Or the water.'),
    ],
    work: [
      [VL('My head hurts, but that’s not the worst of it. My sheep and dogs haven’t drunk since yesterday. Not one. I can’t make them.'), T('A shepherd boy just solved it. When animals refuse water, it’s the water.')],
      [N('The estate drinks from the Prona River, which flows north out of Lacona before it reaches Frontera.'), T('Upstream of us there is exactly one neighbour. The goat-bearded one.')],
    ],
    outro: [
      L('This is Viscount Lacona’s doing.', 'angry'),
      J('How can you know that?'),
      L('Lacona is famous for cloth dyed in deep colours that never run. Dyed with what?'),
      J('With Radona fruit, I have heard.'),
      L('Boiled down to a concentrate. Radona fruit carries a mild poison that causes headaches. These headaches. He’s dumping the dye waste in the Prona on purpose.'),
      L('North of us there’s nothing but gorges, so we’re the only ones who suffer. Back to the manor, quickly. I think his messenger is already there.'),
      N('In the baron’s study sits Sir Curno, the short, solid knight who spoke for the viscount at Marez.'),
      C('Hand over half the Marez land and the Radona concentrate stops. Refuse, and it keeps flowing. Yes, my lord. It is a threat.'),
      B('Then I will take this to the kingdom’s noble court!', 'angry'),
      C('Please do. You would win, in a year or two, after paying the court’s fees. Can Frontera last that long?', 'smug'),
      N('The baron runs the numbers. They all come out the same. For his people’s sake, he draws a breath.'),
      B('Very well. I…', 'sad'),
      L('Not another word. You, out. Now.', 'angry', {fx:'slam'}),
      L('Sorry for barging in, Father. There’s a way to keep every inch of that land. But first, let’s throw this rude man out. With a few bruises, ideally.', 'grin'),
    ],
    quips: [
      VL('The dogs won’t drink. The sheep won’t drink. And my head’s splitting.'),
      J('My lord, please do not taste the river.'),
      T('Breakfast skipped. Clues collected.'),
    ],
    check: 'Checked against 051.txt. The river is the Prona (spelled Frona once, in 053.txt); Radona is the dye fruit, and the game’s place called Radona is its riverside. Departure: the upstream step is a game addition; in the book Lloyd works it out from what people tell him.'
  },

  // 52 ─ Sir Curno thrown out, the water plan, the proclamation
  ultimatum: {
    plan: [['stake','Post the baron’s proclamation'], ['stake','Announce the water project']],
    intro: [
      N('The baron had been about to give in. The noble court is too slow and too costly, and Count Cremo, the regional overlord, never hurries and can be bribed.'),
      B('How do you know about this? It was said only in this room.', 'shock'),
      L('I worked it out while chasing the headaches, Father. Not one clod of Marez goes to him.'),
      L('If they want land, Sir Curno, they can dig it themselves instead of feeding off other people’s sweat like leeches.'),
      C('Insult me, and you insult my lord.'),
      L('Good, you follow. Yes, I’m insulting him. His conscience was sold off years ago, cheaply.', 'smug'),
      C('And the river? You do not fear more poison?'),
      L('I’ve breathed worse than your river for years. Tell your master: not a field, not a furrow, not a pinch of dirt. Off you go.'),
      N('Sir Curno leaves, slamming the door hard enough to rattle the inkwell.', null, {fx:'slam'}),
      B('Was that wise, son? Insulting his envoy?', 'shock'),
      L('Let’s sit, Father. I propose a water supply: clean water from a distant source, brought to the estate through pipes.', 'calm'),
      T('Roman aqueducts, two thousand years old. I am taking the credit anyway.'),
      B('Such a thing would take a long time to build. What do our people drink until then?'),
      L('Do you remember Hamang?'),
      B('The pink baby hippo with soft down on its sides, round as a ball, that grows enormous when it drinks? A charming creature.', 'grin'),
      T('…He memorised that in alarming detail.'),
      L('Hamang will haul water to a temporary reservoir. And one request, Father: a proclamation to the people, in your name.'),
    ],
    work: [
      [N('That afternoon the baron’s proclamation goes up: the headaches have a cause, the poison was deliberate, and Viscount Lacona wants half of Marez for nothing.'), T('Tell people the truth and let them be angry at the right man.')],
      [N('Word follows: tomorrow, Lloyd Frontera starts work against the poisoned water.')],
    ],
    outro: [
      VL('The viscount did this to us? On purpose? Who does such a thing?', 'shock'),
      VL('And he wants half of Marez for free! My son is in the engineering corps. He sweated blood for that land!', 'angry'),
      VL('Farmers, woodcutters, shepherds, everyone’s heard it. My head hurts and I’m furious, both at once.'),
      N('The news runs through the estate like fire through dry grass. Fists clench. Some people weep with anger.'),
      N('The next morning, most of the able-bodied people of Frontera come to join the work. They do not ask. They insist.'),
      T('I only asked Father to tell them the truth. I did not ask for an army.', 'shock'),
    ],
    quips: [
      B('Leave the wording to me, son. I have a way with words.'),
      VL('Have you read the lord’s proclamation? I cried twice.'),
      T('Seoul’s spring dust, every year, no mask. I’ll survive a headache.'),
    ],
    check: 'Checked against 052.txt. Sir Curno is spelled Courno twice in 051.txt and Curno eight times in 052.txt; Curno is used. The two plan steps turn the proclamation and the next day’s call into game actions.'
  },

  // 53 ─ A reservoir in half a day, then Lake Capua
  reservoir: {
    intro: [
      N('Dawn and early-autumn mist. The front of the baron’s mansion is packed with hundreds of farmers waving shovels. It looks like an uprising. It is a work crew.'),
      VL('Young master! Give me a job! I brought every tool I own, and my sons!'),
      O('We are here too, kuieek!'),
      B('Did you expect this?', 'shock'),
      L('Not this many, Father. That was your proclamation. It even moved me.'),
      T('The baron has a gift for words. Born in Seoul, he’d be a famous web novelist by now.'),
      N('Lloyd makes no speech. He lifts his steel shovel over his head, and the crowd roars and follows him to the site he surveyed and designed last night.'),
      L('Ppodong, breakfast!'),
      P('Ppododong!'),
      N('One red sunflower seed later, a ten-metre hamster is digging like a storm.', null, {fx:'dig'}),
    ],
    work: [
      [N('Thirty minutes later there is a pit fifty metres wide, a hundred long and two and a half deep.'), L('Corps Unit One, trim the pit. Unit Two and everyone else: flat stones, the bigger and flatter the better. Nobody gets hurt.')],
      [N('Farmers, woodcutters, shepherd boys and huntresses bring stones; toddlers bring pebbles. Unit Three and the plasterers line the pit like a bathing pool.'), T('Floor sloped to a drain, because still water breeds algae. The orcs drop a boulder the size of a lift into the drain as a cork.')],
      [N('Hamang drinks clean water at Lake Capua and swells past fifty metres to sixty. One-Shot reached Lv. 3 during the Marez work.'), T('Riding home with a sixty-metre water balloon rolling behind us, I’m tempted to steer it through Lacona. No. His people did nothing wrong.')],
      [N('Hamang lets go. The reservoir fills in a single go and overflows, and the cheering shakes the valley.', null, {fx:'burst'})],
    ],
    outro: [
      T('Built and filled in one day. But only I can command Hamang. If I leave, or if something happens to either of us, everyone drinks poison again.'),
      T('A stopgap. The real water supply starts tomorrow.'),
      N('The next day Lloyd and Javier climb the Eastern Mountains to Lake Capua, a clear alpine lake halfway up the slopes.'),
      J('Why Lake Capua? It lies in the territory of the King Stoma.'),
      L('A fierce monster, I know. It is also dormant, and will be for about fifty years.'),
      J('How could you know that?'),
      L('Knight of Blood and Iron mentioned it.', 'smug'),
      J('…And who is that?'),
      T('You, in the book. A wanted man after the funeral, you hid here for a month while the monster slept.'),
      L('Snowmelt all year, very clear water, and a steady, gentle slope down to the estate. Almost all the way.'),
      J('Almost. That gorge is eighty metres across with cliffs on both sides. How will your pipes cross that?'),
      L('An aqueduct. A siphon won’t work here. We carry the water over on arches, the Roman way.', 'grin'),
    ],
    quips: [
      O('Big stone into the hole! Best workout, kuieek!'),
      VL('Even the little ones are carrying pebbles!'),
      T('Floor slopes one way, drain at the low end. Check it twice.'),
    ],
    check: 'Checked against 053.txt. Departure: the game sends Hamang to fill up at Lake Capua; in the book Lloyd and Javier ride one horse south along the river, past Marez and around Lacona, to its clean upper reaches, and Lake Capua is first visited the next day for the survey.'
  },

  // 54 ─ Korea University, minus 1, plus 18
  span: {
    intro: [
      N('Rome fed a million people with aqueducts: the Aqua Appia, the Anio Vetus, the Aqua Marcia. Some still carry water two thousand years later.'),
      L('This is the spot. Solid ground on both sides, a small height difference, no earthquakes. Limestone in that outcrop, timber for the arch frames in that forest.'),
      J('Lloyd. Where did you learn all this?', 'calm'),
      J('The Lloyd I knew learned nothing. He drank, shouted, and played drinking games with a red face.', 'deadpan'),
      L('Was I at least good at maths?'),
      J('Not remotely.'),
      L('If you must know: Korea University. Every night I dream I’m a student there, and I wake up full of construction methods.', 'smug'),
      J('I do not believe you.'),
      L('Then it’s a lie. If you believe it, it’s true. Simple.'),
      S('A window opens.', {kind:'notice', title:'[Notice]', body:'Javier Asrahan found your answer insincere. Affinity −1 (now −9). The relationship is slightly worse, but no RP is deducted. RP: 1,337.'}),
      T('No RP lost? Then I can let affinity slip and earn it back later for fresh RP. Test it.', 'smug'),
      L('Javier, I’m grateful for everything you’ve done for me. I’ve never said it. I mean it.'),
      J('…I have gone cold all over. Are you ill? Did a rock fall on your head?', 'shock'),
      L('A slip of the tongue, obviously.'),
      J('What a relief.'),
      S('A chime.', {kind:'notice', title:'[Notice]', body:'Affinity with Javier Asrahan +1 (now −8). 18 RP gained. RP: 1,355.'}, 'collect'),
      L('Yes, what a relief. My precious eighteen RP.', 'grin'),
      J('Did you just call me something?'),
    ],
    work: [
      [T('Underground Scanning: sound bedrock under both cliffs. A little over eighty metres across.')],
      [N('In the 3D display, which only Lloyd can see, hologram piers rise from the gorge floor. Javier sees a man setting invisible stones.')],
      [N('Lloyd closes the hologram arches, then lets Simulation Mode throw landslides and earthquakes at them, over and over.')],
    ],
    outro: [
      N('For several days Lloyd walks the route from Lake Capua down to the estate with Survey, Underground Scanning, the 3D display and Simulation Mode at once.'),
      J('You have been staring at empty air for hours, with a very serious face.'),
      N('Watching him, Javier decides that the closer he gets to his master, the less he understands him.'),
      N('Nights go to design. Lloyd tests his plans against landslides, earthquakes and every disaster he can think of, dozens of times.'),
      T('Real structures never quite match the drawings. Mine can. I get to build them a hundred times before the first stone.'),
      L('This will work.', 'grin'),
      N('In a remote barony at the edge of the kingdom, the first aqueduct in the continent’s recorded history is about to be built.'),
    ],
    quips: [
      T('Eighteen RP per apology. Don’t overuse it. Probably.'),
      J('You are smiling at the gorge again.'),
      T('Limestone here, timber there. Short hauls. Beautiful.'),
    ],
    check: 'Checked against 054.txt. Departure: the plan steps (piers, arches) are holograms in the 3D display and Simulation Mode, because this chapter is survey and design only; building comes in chapter 55.'
  },

  // 55 ─ Bamboo, steel rings and a three-tier aqueduct
  flow: {
    intro: [
      N('At a spring deep in the Eastern Mountains, Lloyd stands on a rock and briefs his crews over the birdsong.'),
      L('Dig, lay, cut, carry, trim and bury: that’s your job now. These are the mountains. What do we watch for?'),
      W('Wild animals! Monsters!'),
      O('And going hungry, kuieek!'),
      L('All correct. Teams of twenty: ten humans, ten orcs. One to six cut giant bamboo, seven to nine carry it, ten to twelve prepare the pipe trench.'),
      N('The engineers are veterans now: tanned, tireless, with a badge stitched on the chest for each job. A hot stone, a paved road, a mine pit, an icehouse, a levee.'),
      L('And no swagger. On every site I’ve known, the old hand who stops looking is the one who gets hurt.'),
      N('Twelve teams, a hundred and twenty engineers and a hundred and twenty orcs, charge off cheering with saws and axes.'),
      N('Bamboo thicker than an orc’s chest is cut, hollowed and hauled. Bangul eats soil, rings the bell on her tail, and makes red-hot steel for the pipe rings.'),
      N('Ppodong digs the trenches to Lloyd’s marks. The pipes are bedded on stone and lime mud, sealed, and buried.'),
      L('Javier, blast the marked spots on that limestone. If the rock lands on you, I promise you a very nice headstone.'),
      J('…I will be back.', 'deadpan'),
      N('His blade moves faster than eyes can follow, and the bedrock bursts from inside. Carpenters build arch frames; masons lay limestone on them, tier on tier.', null, {fx:'quake'}),
      N('Nearly two months later, in a late-autumn drizzle, it stands: a three-tier limestone aqueduct, seventeen metres high and eighty-two long.'),
      N('Lloyd lays the last pipe on its slick top himself, with Javier, Sir Bayern and Arosh. A leader who stays safe while others risk their lives earns resentment.'),
    ],
    work: [
      [N('The gate opens. Lake water runs through a woven bamboo filter into the pipe.'), T('Between half a metre and three metres a second, all the way. Slower and silt settles; faster and the pressure bursts pipes.')],
      [N('The first water reaches the estate’s purification works, carrying the dust of construction out with it.'), T('Let the first rush run to waste. Patience is cheaper than sickness.')],
      [T('Clear. Cold. Tastes of nothing, which is exactly right.')],
    ],
    outro: [
      W('It’s flowing! The water’s flowing!'),
      W('No leaks anywhere on the line! Clean water into the purification works!'),
      N('The shout passes from post to post down the mountain. Fists and hats go up, and the whole site erupts.', null, {fx:'burst'}),
      N('Everyone celebrates except Lloyd, who just lets out a long breath.'),
      L('Well, that’s done. Time to go and collect payment.', 'grin'),
      N('He pats Javier on the shoulder as casually as if they were off to a PC café in Seoul.'),
      J('Payment? Collect what, exactly?', 'shock', {choices:[
        {id:'pay_wait', text:'“You’ll see.”'},
        {id:'pay_fee', text:'“The construction costs, of course.”'},
      ]}),
    ],
    react: {
      pay_wait: [J('I was afraid you would say that.')],
      pay_fee: [J('Nobody ordered this work. There is no one to bill.'), T('Exactly what he’s supposed to think.', 'smug')],
    },
    quips: [
      O('Carrying bamboo is good for the back, kuieek!'),
      F('Eyes! Mind the flying chips!'),
      T('Watch the veterans. It’s always the veterans.'),
    ],
    check: 'Checked against 055.txt. Departure: in the book Lloyd opens the intake gate at Lake Capua and hears the news shouted down the line; in the game he works at the estate’s purification works, and flushing and tasting are game steps.'
  },

  // 56 ─ The devil's contract, part one
  devil: {
    plan: [['stake','Announce yourself at the gate'], ['skill','Read the viscount’s face']],
    intro: [
      L('Right. Let’s go and collect the construction costs.', 'grin'),
      J('Construction costs? Nobody commissioned this work. It was the estate’s own repair, like mending a roof.'),
      J('Do you mean to demand compensation from Viscount Lacona?'),
      L('Compensation? Crumbs. There’s something much better. Sir Bayern!'),
      F('You called, Lord Lloyd?'),
      L('Wrap up here: count men and tools, and clear every scrap of food waste so no wild animals come near the intake station.'),
      F('Understood. Will you miss the completion ceremony?'),
      L('Skip a village feast? Never. Tell Father I’ll be quick; he knows where I’m going. And not one cork comes out before I’m back.'),
      N('Lloyd heads down the mountain. Not toward the estate. Javier knows this road. It goes to Lacona.'),
      J('My lord, scolding him to his face gains you nothing but a feeling. Sometimes it is wiser to accept the loss.'),
      L('Do you think I would ever do something that doesn’t pay?'),
      J('Honestly? You count every copper, you keep grudges, and losing even a little makes you ill. Which is why this outburst is so unlike you.', 'deadpan'),
      L('Just watch.', 'smug'),
      N('Three or four hours later they pass through two villages smelling of supper and stop at the gate of the viscount’s mansion.'),
    ],
    work: [
      [L('I am Lloyd Frontera, heir of Baron Frontera, here to see Viscount Lacona. Announce me.'), N('No appointment, no letter. Javier expects to be turned away. Instead the viscount’s own administrator comes out to fetch them.')],
      [N('The viscount is already waiting in the audience chamber, stroking his goatee. He watches Lloyd the way a snake watches a mouse.'), T('He’s holding in a lot of venom. Good. It means he needs this meeting more than I do.')],
    ],
    outro: [
      V('It has been a while. Sit.'),
      L('Thank you for such a warm welcome, my lord.', 'calm'),
      N('Javier cannot make sense of it. Lloyd should be the angry one and the viscount the sneering one. Instead the viscount is trembling and Lloyd is at ease.'),
      L('Tell me, my lord, anything troubling you lately? Dizzy when you wake? A queasy stomach, like seasickness?'),
      V('Nothing. I am in perfect health.'),
      L('Those come with heavy stress. You have a problem you can’t trace, and you suspect someone. That’s why you let me in, isn’t it?', 'smug'),
      V('I have no idea what you mean.'),
      L('Pride won’t fix it. Negotiation might. Few neighbours would be kind enough to come in person.'),
      L('Your dye workshops have been having a hard time lately, haven’t they?', 'grin'),
      N('The viscount turns red. His goatee trembles. He glares through bloodshot eyes, grinding his teeth.'),
      V('So. It was your doing, all of it?', 'angry'),
      N('Chapter 56 ends here, with that question hanging in the air. To be continued.', null, {fx:'unlock'}),
    ],
    quips: [
      J('He let us in without an appointment. I do not like it.'),
      T('Smile. Let him speak first.'),
      AD('This way, young lord. His lordship is expecting you.'),
    ],
    check: 'Checked against 056.txt. Ends where the chapter ends, on the viscount’s question; what Lloyd did to the dye workshops is not told yet, so the scene does not guess.'
  },
}
