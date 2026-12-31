// The prologue and chapters 1 to 12, played rather than read.
// Rules for this file (docs/manhwa-direction.md; `node story-src/novel.mjs` checks them):
//   a scene stops the player for at most 9 lines, a line has at most 90 letters, nobody narrates;
//   whatever can be done is done: `do` inside a scene, `play` for a step of the work (scripts/story/story_play.gd);
//   banter goes over people's heads while the player is busy (`quips`, `work`, `cry`, `talk`).
// The events and numbers follow facts.md. Every line is newly written.
const say = (s, t, x = {}) => ({s, t, ...x})
const L = (t, mood, x = {}) => say('Lloyd', t, {...(mood ? {mood} : {}), ...x})
const T = (t, mood, x = {}) => say('Lloyd (thought)', t, {...(mood ? {mood} : {}), ...x})
const J = (t, mood, x = {}) => say('Javier', t, {...(mood ? {mood} : {}), ...x})
const S = (t, x = {}) => say('System', t, x)
const at = t => say('Narrator', t, {kind:'caption', shot:'wide'})           // a time or a place, three words
const rel = (who, change, now, rp, total) => ({kind:'reward', title:'[Relationship improved]',
  rows:[[who, `${change} (now ${now})`], ['RP earned', `+${rp}`], ['Current RP', String(total)]]})
const seoul = (t, shot, x = {}) => say('Suho (thought)', t, {bg:'seoul', shot, ...x})

export default {
 seoul: {
  title: 'One more chapter',
  intro: [
   say('Narrator', 'Seoul, 3 a.m.', {bg:'seoul', shot:'room'}),
   seoul('Homework done. Thirty free minutes!', 'desk'),
   seoul('I could sleep. Or… one more chapter.', 'bed', {fx:'ui_move'}),
  ],
  outro: [
   seoul('Javier gets a dragon. Lloyd the drunk dies in a ditch. Good.', 'phone', {phone:{title:'Knight of Blood and Iron', text:'The final chapter\n\nJavier Asrahan sheathed his sword.\n\nOf the barony where he once served, nothing was left: not the house, not the old baron and his lady, and least of all their drunken son.\n\nNobody had looked for him.'}}),
   seoul('Leave a comment before bed.', 'phone', {phone:{title:'Leave a comment', text:'|'}, choices:[{id:'trash', text:'“Lloyd had it coming.”'}, {id:'fix', text:'“I could have saved that estate.”'}, {id:'javier', text:'“Javier deserved a nap.”'}]}),
  ],
  react: {
   trash: [seoul('Ha. Who would want to be THAT guy?', 'phone', {fx:'ui_select'})],
   fix: [seoul('Drains, a road, heating. How hard can it be?', 'phone', {fx:'ui_select'})],
   javier: [seoul('Ten volumes and not one good night’s sleep.', 'phone', {fx:'ui_select'})],
  },
  after: [seoul('Just resting… my eyes…', 'dark', {do:{kind:'hold', say:'KEEP YOUR EYES OPEN', low:.55, high:.8, secs:1.6}})],
 },

 // 1 • The red notices
 road: {
  intro_scene: 'talk', intro_with: 'javier',
  intro: [
   S('[Good morning!! The System is live!!]', {bg:'black', fx:'system'}),
   J('Wake up, Lord Lloyd.', 'deadpan', {card:['JAVIER ASRAHAN', 'finest sword in the north, badly paid'], shot:'low'}),
   L('…', 'blank', {kind:'beat', mark:'sweat'}),
   L('WHO ARE YOU?!', 'scream', {bgfx:'focus', sfx:'GYAAH'}),
   S('[Hello, host! Would you like to hear about our many exciting features?]', {on:'Lloyd'}),
   L('Get out of my face!', 'angry', {mark:'vein', do:{kind:'mash', n:9, say:'SLAP THE WINDOW', sfx:['SLAP','SMACK','WHAP','SLAP SLAP']}}),
   S('[…Ow.]', {on:'Lloyd', mark:'puff'}),
   J('You are hitting the air, my lord. Even the furniture is worried.', 'deadpan', {inset:{on:'Lloyd', mood:'panic'}}),
  ],
  plan: [['stake','Read the red notices',[[-18.1,4.9],[-10,-3.1],[-11.9,5.6]],3], ['stake','Look in the mirror',[-15.4,-2.9],1]],
  floor: 9.6,
  quips: [J('Those red papers were not there yesterday.'), T('Red seals. On a wardrobe?')],
  work: [[J('Four thousand silver owed. The bed goes on Tuesday.'), T('Debt notices. Even in my dreams I get debt notices.', 'tired')], []],
  outro_with: 'javier',
  outro: [
   L('THAT’S NOT MY FACE!!', 'scream', {bgfx:'focus', sfx:'KRAKOOM', shot:'close'}),
   J('It is the usual one, my lord.', 'deadpan'),
   T('Lloyd Frontera. The drunk. The one who dies in a ditch!', 'panic', {bgfx:'dread', card:['LLOYD FRONTERA', 'heir, hooligan, walking disaster']}),
   J('…', 'deadpan', {kind:'beat', shot:'two'}),
   J('You also broke the tavern last night. All of it.', 'deadpan'),
   L('Then I’ll go and say sorry.', 'earnest'),
   J('…Shall I fetch a doctor?', 'shock', {mark:'bang', inset:{on:'Lloyd', mood:'deadpan'}}),
  ],
 },
 hall: {
  outro_with: 'baroness',
  outro: [
   say('Baroness', 'Lloyd… please. Just once. Apologise to the tavern keeper.', {mood:'sad', card:['MARBELLA FRONTERA', 'has asked this 214 times']}),
   L('Okay.', 'calm'),
   say('Baroness', '…', {kind:'beat', mood:'blank', bgfx:'tone'}),
   J('…', 'blank', {kind:'beat', bgfx:'tone'}),
   L('What? Bow, right? I can bow.', 'worried', {do:{kind:'hold', say:'BOW, NOT TOO LOW', low:.5, high:.74, secs:1.8}}),
   say('Baroness', 'Javier. Write down the date.', {mood:'warm', bgfx:'pink', mark:'spark'}),
  ],
 },

 // 2 • A debt in broken chairs
 contract: {
  intro_with: 'publican',
  intro: [
   J('People are leaving, my lord.', 'deadpan', {shot:'wide'}),
   L('Is something dangerous coming?', 'worried'),
   J('It has arrived. It is you.', 'deadpan', {mark:'puff'}),
   say('Publican', 'N-nothing is broken! It all looked like that BEFORE!', {mood:'panic', mark:'sweat', card:['THE TAVERN KEEPER', 'has counted his chairs. Twice.']}),
   L('Good man. I have come to APOLOGISE.', 'sparkle', {bgfx:'pink', mark:'spark', shot:'low'}),
   say('Publican', 'HE’S BEING POLITE! RUN!!', {mood:'scream', bgfx:'focus', sfx:'DASH'}),
  ],
  play: {
   0: {kind:'catch', n:1, who:['publican'], say:'CATCH THE TAVERN KEEPER', speed:4.9, home:15, cry:['HE SAID SORRY!!','IT’S A TRAP!','TAKE THE TILL!','NOT THE CHAIRS!','I HAVE A MOTHER!'], got:['Make it quick…'], sfx:['GOTCHA']},
   1: {kind:'mash', n:8, say:'DIG', sfx:['SHUNK','SCOOP','CRUNCH','SHUNK'], sound:'dig'},
  },
  plan_extra: [['attack','Dig a test pit behind the tavern',[0,-4],1,'Damp ground steals heat. See how deep the wet goes.']],
  work: [
   [L('Sign here. I build your mother a warm floor. We forget the chairs.'), say('Publican', 'A… warm… floor?'), J('He has invented a new way to break it.')],
   [T('Wet at one foot. Gravel first, then stone.')],
  ],
  outro: [
   L('Javier. Shovel.', 'grin'),
   J('Knights do not dig.', 'deadpan'),
   L('Fine. It’s only an old woman, freezing…', 'sparkle', {mark:'spark', choices:[{id:'cold', text:'“Hear that? Her teeth. Chattering.”'}, {id:'wish', text:'“Her last wish was a warm nap.”'}]}),
  ],
  react: {
   cold: [J('That is a loose shutter.', 'deadpan'), J('…Give me the shovel.', 'tired', {mark:'puff', sfx:'SNATCH'})],
   wish: [J('She is waving at us, my lord. She is fine.', 'deadpan'), J('…Give me the shovel.', 'tired', {mark:'puff', sfx:'SNATCH'})],
  },
 },

 // 3 • Three days underfoot
 ondol: {
  intro: [
   say('Publican’s mother', 'So you’re the hooligan. You’re shorter than the shouting.', {mood:'warm'}),
   L('Madam, in three days this floor will be HOT.', 'grin', {bgfx:'plan', mark:'bulb'}),
   say('Publican', 'He’s going to set fire to the house!', {mood:'panic', mark:'sweat'}),
   L('Under the house. Completely different.', 'smug'),
  ],
  play: {
   2: {kind:'timing', n:4, say:'CALL THE CUT', speed:.95, sfx:['SHING','SLICE','KRAK','SHING'], sound:'slice'},
   3: {kind:'timing', n:2, say:'SET IT LEVEL', speed:.8, sfx:['THUNK','CLACK'], sound:'place'},
   '4/1': {kind:'hold', say:'BLOW ON THE FIRE', low:.45, high:.72, secs:2.4},
  },
  quips: [T('Fire in at one end, smoke out at the other. Warm in between.'), J('I have fought trolls with less mud.')],
  work: [
   [J('You drew on the floor. With numbers.'), L('It’s called a plan.')],
   [J('Is a nobleman supposed to be good at this?'), L('Only the ones in debt.')],
   [J('Twelve years I trained this arm.'), L('And now it has a career!')],
   [L('Level. I cut nothing, I lifted nothing. Perfect teamwork.')],
   [say('Publican', 'Smoke! From the CHIMNEY!'), L('Yes. That’s where we want it.')],
  ],
  outro_with: 'none',
  outro: [
   say('Publican’s mother', '…Oh.', {mood:'shock', shot:'close'}),
   say('Publican’s mother', 'Ohhh. Nobody move me. Ever.', {mood:'warm', bgfx:'pink', mark:'spark'}),
   say('Publican', 'Mother… you took off your gloves.', {mood:'sad', mark:'sweat'}),
   T('That. That is the face of a CUSTOMER.', 'greedy', {bgfx:'gold', sfx:'KA-CHING', shot:'close'}),
   J('For a moment I almost respected him.', 'deadpan', {mark:'puff'}),
  ],
 },

 // 4 • Five bundles free
 orders: {
  intro_with: 'publican',
  intro: [
   L('Warm floors! Who wants a warm floor?', 'sparkle', {shot:'low', bgfx:'pink'}),
   say('Villager', '…', {kind:'beat', mood:'panic', mark:'sweat'}),
   J('They think it is a new kind of threat.', 'deadpan'),
   L('Then we bring the customers to the floor.', 'villain', {bgfx:'red', sfx:'GRIN'}),
  ],
  plan: [['stake','Bring neighbours in to feel the floor',[-3,0],1], ['stake','Build the sales desk',[0,0],1], ['stake','Sell warm floors',[3,0],1]],
  play: {
   0: {kind:'catch', n:3, who:['villager','worker','craftsman'], say:'BRING IN THE NEIGHBOURS', speed:4.3, home:10, cry:['HE WANTS OUR FEET!','LOCK THE DOOR!','I PAID MY TAXES!','WHY IS HE SMILING?!'], got:['…It’s warm?','My toes. I can feel my toes.','Can I bring my wife?'], sfx:['GOTCHA','NEXT','COZY']},
   1: {kind:'mash', n:7, say:'HAMMER IT TOGETHER', sfx:['BANG','BANG','BONK','BANG'], sound:'place'},
   2: {kind:'timing', n:5, say:'SELL IT', speed:1.15, sfx:['SOLD','DEAL','SOLD','FREE FIREWOOD','SOLD'], sound:'collect'},
  },
  work: [
   [say('Villager', 'It’s like standing on a cat!')],
   [J('My duty is your safety. Not your furniture.')],
   [L('Two types! Ten per cent off! Five bundles of firewood, free!'), say('Villager', 'Two! I’ll take two!')],
  ],
  outro: [
   say('Narrator', '{sales}', {fx:'collect'}),
   J('They queued. For you. Without weapons.', 'shock'),
   S('[Javier Asrahan dislikes you slightly less.]', {on:'Lloyd', sys:rel('Javier Asrahan','+2','−29',36,36), fx:'quest'}),
   L('Minus twenty-nine?! What was it BEFORE?', 'scream', {bgfx:'focus'}),
   J('My lord, why are you shouting at the air again?', 'deadpan', {inset:{on:'Lloyd', mood:'blank'}}),
  ],
 },

 // 5 • An investment in trust
 warrant: {
  intro: [
   S('[Points to spend! May we suggest: brains?]', {on:'Lloyd', sys:{kind:'skill', title:'[Basic Surveying] 15 RP', body:'Read land and water at a glance.'}, fx:'unlock'}),
   L('Both. Take my points!', 'greedy', {bgfx:'gold', sys:{kind:'skill', title:'[Basic Design] 20 RP', body:'Draw buildings in the air. Mistakes glow red.'}, fx:'unlock'}),
   S('[NEW! Creature Draw! 50 RP. You have: 1.]', {on:'Lloyd', shot:'bust'}),
   L('Even here there are loot boxes?!', 'scream', {bgfx:'focus', mark:'vein'}),
  ],
  plan: [['skill','Survey the hall',[0,-2.5],1], ['skill','Try Basic Design',[0,0],1], ['stake','Follow the two strangers outside',[0,16],1]],
  play: {2: {kind:'tail', who:['lender','mitrosh'], path:[[0,0],[5,1],[9,5],[5,9],[-3,9],[-9,5],[-6,1]], secs:22, near:2.6, far:10, speed:1.35, say:'FOLLOW THEM. DON’T GET TOO CLOSE.', caught:'IS THAT THE DRUNK ONE?',
   talk:[[0,'The boy builds floors now.'],[1,'And they SELL.'],[0,'Then we collect tonight.'],[1,'He can’t pay tonight.'],[0,'Exactly.'],[1,'…So we get the land!']]}},
  quips: [T('My eyes are glowing. That’s fine. That’s probably fine.')],
  work: [[J('Your eyes are green, my lord. Again: a doctor?')], [T('A house. In the air. I drew a HOUSE in the AIR.')], [T('Moneylenders. In MY hallway.', 'angry')]],
  outro: [
   say('Creditor', 'Pay tonight, Baron. Or pack.', {mood:'sly', card:['THE CREDITORS', 'very sorry for your loss, in advance'], shot:'low'}),
   say('Baron', 'Please. A little more time…', {mood:'sad', card:['ARCOS FRONTERA', 'baron, father, signed the wrong paper']}),
   L('Gentlemen! Leaving already?', 'villain', {bgfx:'red', shot:'close', sfx:'GRAB'}),
   L('Javier. Threaten a baron on his own doorstep. What’s the fine?', 'sparkle'),
   J('An arm, my lord. Each.', 'stern', {bgfx:'dread', sfx:'SHING', shot:'low'}),
   L('He’s joking.', 'villain', {do:{kind:'hold', say:'HOLD THE SMILE', low:.6, high:.85, secs:2.2}, bgfx:'red', shot:'mouth'}),
   say('Creditor', 'N-NEXT YEAR IS FINE!!', {mood:'scream', bgfx:'focus', sfx:'ZOOM'}),
   say('Baron', '…Was that my son?', {mood:'shock', mark:'ask', sys:rel('Baron Arcos Frontera','+6','−14',60,61), fx:'quest'}),
  ],
 },

 // 6 • A very small workforce
 summon: {
  intro: [
   L('Sixty-one points. Something huge. With wings. PLEASE.', 'greedy', {bgfx:'gold'}),
   S('[Creature Draw! 50 RP! No refunds!]', {on:'Lloyd', do:{kind:'mash', n:10, say:'PULL', sfx:['WHIRR','CLUNK','WHIRR','RATTLE'], sound:'system_tick'}}),
   S('[Congratulations!!]', {on:'Lloyd', sys:{kind:'summon', title:'[Creature Draw]', result:'Ppodong', grade:'Fantasy creature', body:'Soft fur. Tiny paws. Size of a fist.'}}),
   L('…', 'blank', {kind:'beat', shot:'eyes'}),
   L('IT’S A POTATO WITH FEET!!', 'scream', {bgfx:'focus', sfx:'WHY'}),
   J('It looks at you with love, my lord. Somebody should.', 'deadpan'),
  ],
  plan: [['stake','Catch Ppodong and feed him a red seed',[-4.5,0],1], ['attack','Mark a trench for him',[-1.5,0],1], ['skill','Survey the filled trench',[1.5,0],1], ['stake','Point him at the boulder',[4.5,0],1]],
  play: {
   0: {kind:'catch', n:1, beast:'Ppodong', tame:true, say:'CATCH PPODONG', speed:5.4, home:12, got:[], sfx:['CHOMP']},
   3: {kind:'timing', n:3, say:'PUSH… NOW', speed:1.0, sfx:['RUMBLE','HEAVE','BOOOM'], sound:'slam'},
  },
  work: [
   [L('He’s… growing. He’s still growing.'), J('My lord. Step back. Further back.')],
   [T('Three minutes. Twenty metres. No lunch break.')],
   [L('Flat! He rolls it FLAT!')],
   [J('That boulder was a landmark.')],
  ],
  outro: [
   L('You’re not a dud. You’re HEAVY EQUIPMENT!', 'greedy', {bgfx:'gold', shot:'low'}),
   J('He is about to hug you.', 'deadpan'),
   L('He’s wha—', 'shock', {bgfx:'focus', sfx:'WHUMP', fx:'slam'}),
   J('He flew well. For a nobleman.', 'deadpan', {shot:'wide', sfx:'TWINKLE', sfxc:'#e0a21c'}),
  ],
 },

 // 7 • Helmets first
 safety: {
  intro: [
   say('Baron', 'Eighty soldiers? You’ll quit drinking? …Last time I trust you.', {mood:'worried'}),
   L('Deal! …Men! Today you carry CLAY!', 'grin', {shot:'low'}),
   say('Soldier', '…', {kind:'beat', mood:'blank', mark:'sweat'}),
   say('Soldier', 'I trained with a SPEAR.', {mood:'sad'}),
  ],
  play: {
   0: {kind:'timing', n:4, say:'HELMETS ON', speed:.9, sfx:['BONK','TOK','BONK','CLANG'], sound:'place'},
   1: {kind:'timing', n:6, say:'SAFETY… FIRST!', speed:1.25, sfx:['SAFETY','FIRST','SAFETY','FIRST','SAFETY','FIRST'], sound:'system_stamp', ink:'#c2410c'},
  },
  quips: [say('Soldier', 'Why is he stretching? Is he going to hit us?'), L('Bend the knees! Backs are expensive!')],
  work: [[say('Soldier', 'My ears are in the way.'), L('Then you’re wearing it right!')], [say('Soldier', 'I hate it. It’s in my head.'), say('Soldier', 'Safety first…')]],
  outro_with: 'none',
  outro: [
   say('Sir Ulrich', 'I am a KNIGHT. I do not supervise mud.', {mood:'smug', bgfx:'awe', mark:'spark', card:['SIR ULRICH', 'fifth-best knight, out of five']}),
   L('So that’s a no?', 'sparkle', {bgfx:'pink'}),
   say('Sir Ulrich', 'It is a matter of hon—', {mood:'proud'}),
   L('Shovel.', 'villain', {bgfx:'red', shot:'close', sfx:'KLONNNG', fx:'slam', do:{kind:'timing', n:1, say:'SWING', speed:1.1, sfx:['KLONNNG'], sound:'slam'}}),
  ],
 },

 // 8 • The price of discipline
 briefing: {
  intro: [
   say('Soldier', 'Three teeth. I counted.', {mood:'shock', mark:'sweat'}),
   L('Anyone else allergic to clay?', 'sparkle', {bgfx:'pink', mark:'spark'}),
   say('Soldier', 'WE LOVE CLAY!!', {mood:'panic', bgfx:'focus'}),
   say('Sir Bayern', 'You called, my lord. Where do I dig?', {mood:'earnest', card:['SIR BAYERN', 'does what he says. Rare.']}),
   T('No talent, all heart. I’d hire ten of him.', 'grin'),
  ],
  play: {
   0: {kind:'timing', n:3, say:'PASS THE SHOVELS', speed:1.0, sfx:['CATCH','CATCH','OOF'], sound:'place'},
   1: {kind:'mash', n:10, say:'SHOW THEM HOW', sfx:['SCRAPE','TAP TAP','SPLAT','SMOOTH'], sound:'dig'},
  },
  work: [[say('Sir Bayern', 'Water. Shade. Then back to it.')], [say('Craftsman', 'A lord’s son, on his knees, in clay…'), say('Craftsman', 'Hang on. What does THAT line do?')]],
  outro: [
   say('Craftsman', 'When do we start the next one?', {mood:'jolly'}),
   T('A machine that runs itself. Beautiful.', 'greedy', {bgfx:'gold'}),
   say('Sir Neumann', 'Lord Lloyd. A word about my colleague’s TEETH.', {mood:'stern', bgfx:'dread', shot:'low', card:['SIR NEUMANN', 'senior knight, seller of secrets']}),
   L('Finally. The big fish.', 'villain', {bgfx:'red', shot:'mouth'}),
  ],
 },

 // 9 • Equal footing
 challenge: {
  intro: [
   say('Sir Neumann', 'You shamed a knight. I demand you explain yourself!', {mood:'angry'}),
   L('Uh-huh.', 'deadpan'),
   say('Sir Neumann', 'Are you LISTENING?!', {mood:'angry', mark:'vein', bgfx:'red'}),
   L('Sorry, your moustache was talking.', 'smug', {inset:{on:'Sir Neumann', mood:'angry'}}),
  ],
  plan: [['stake','Stare him down',[-1.5,0],1], ['stake','Challenge him in front of everyone',[1.5,0],1]],
  play: {
   0: {kind:'hold', say:'STARE HIM DOWN', low:.62, high:.86, secs:2.6},
   1: {kind:'mash', n:9, say:'SHOUT IT SO EVERYONE HEARS', sfx:['DUEL','YOU','ME','ONE MONTH'], ink:'#b3261e'},
  },
  quips: [say('Soldier', 'He’s going red. Redder. Is that a record?')],
  work: [[say('Sir Neumann', 'He… he didn’t blink.')], [L('I win, you’re out. You win, I’m not the heir. One month!'), say('Soldier', 'Did he just bet the HOUSE?')]],
  outro: [
   J('Can you beat him, my lord?', 'worried'),
   L('Not a chance.', 'sparkle', {mark:'spark'}),
   J('…', 'deadpan', {kind:'beat', shot:'two'}),
   L('So teach me the sword!', 'greedy'),
   J('No.', 'deadpan', {shot:'close'}),
   L('I can cure your insomnia.', 'villain', {bgfx:'dread', shot:'mouth'}),
   J('HOW DO YOU KNOW ABOUT THAT?', 'shock', {bgfx:'focus', shot:'eyes'}),
  ],
 },

 // 10 • A lecture before bed
 sleep: {
  intro: [
   J('Insomnia? I sleep like a baby.', 'sparkle', {bgfx:'pink', shot:'close'}),
   L('That smile is the scariest thing I’ve seen here.', 'worried', {mark:'sweat'}),
   J('Good NIGHT, my lord.', 'deadpan', {sfx:'STRIDE'}),
  ],
  plan: [['stake','Pester him in the hall',[0,-2.5],1], ['stake','Pester him in the courtyard',[0,16],1], ['stake','Bore him to sleep',[0,2.5],1]],
  play: {
   0: {kind:'mash', n:7, say:'TEACH ME TEACH ME TEACH ME', sfx:['PLEASE','JAVIER','JAAAVIER','PRETTY PLEASE']},
   1: {kind:'catch', n:1, who:['javier'], say:'HE’S ESCAPING. CATCH JAVIER.', speed:5.3, home:13, tame:true, cry:['No.','I decline.','Go to bed.','I am on duty.'], got:['…Fine. One night.'], sfx:['GOTCHA']},
   2: {kind:'hold', say:'KEEP YOUR VOICE FLAT', low:.38, high:.58, secs:4.5},
  },
  quips: [J('I am not tired. Put that on record.')],
  work: [[J('I heard you the first forty times.')], [J('Sleep first. Lessons after. IF it works.')], [L('…the yield strength of a steel bar shall be…'), J('That is… not… a…')]],
  outro: [
   J('Zzz.', 'asleep', {kind:'weak', mark:'zzz', shot:'close'}),
   L('Four minutes. Reinforced concrete never fails.', 'grin', {bgfx:'plan', mark:'bulb'}),
   T('And tomorrow that sword arm is MINE.', 'villain', {bgfx:'red', choices:[{id:'blanket', text:'Put a blanket on him'}, {id:'finish', text:'Finish the chapter'}]}),
  ],
  react: {
   blanket: [J('…thank you… you awful man… zzz.', 'asleep', {kind:'weak', mark:'zzz'})],
   finish: [L('Chapter two: bending moments!', 'sparkle'), J('ZZZZZ.', 'asleep', {kind:'weak', mark:'zzz'})],
  },
 },

 // 11 • One more lap
 drill: {
  intro: [
   L('Rise and shine, sleepyhead!', 'sparkle', {shot:'low', bgfx:'pink'}),
   J('…I slept? I SLEPT?', 'shock', {bgfx:'awe', shot:'close'}),
   L('You snore. It’s adorable. Now teach me.', 'smug'),
   J('Run until I say stop.', 'villain', {bgfx:'dread', sfx:'DOOM'}),
  ],
  play: {
   0: {kind:'laps', points:[[9,-5],[2,-5],[-1,2],[3,6],[6,3]], n:1, with:'javier', say:'RUN! FOLLOW THE RINGS', talk:[[0,'You will quit by the third post.'],[1,'You wish!'],[0,'Your knees sound like gravel.'],[1,'That’s… the ground!']]},
   1: {kind:'laps', points:[[-5,3],[-8,6],[-12,2],[-9,-5],[-2,-5]], n:2, with:'javier', say:'ONE MORE LAP. AND ONE MORE.', talk:[[0,'You may stop.'],[1,'Did you say faster?'],[0,'I said STOP.'],[1,'Can’t hear you!'],[0,'Why are you smiling?!'],[1,'It’s warmer than night shift!']]},
  },
  work: [[J('Lap one.')], [J('That was fifty. FIFTY.')], []],
  outro: [
   J('Enough! You are running sideways!', 'worried', {mark:'sweat'}),
   L('You had a speech ready. “No willpower.” Go on.', 'tired', {mark:'puff'}),
   J('…', 'shock', {kind:'beat', inset:{on:'Lloyd', mood:'smug'}}),
   J('I threw it away at lap thirty.', 'kind'),
   S('[Javier Asrahan: +1. He will deny it.]', {on:'Lloyd', sys:rel('Javier Asrahan','+1','−28',18,29), fx:'quest'}),
  ],
 },

 // 12 • The improbable pupil
 lesson: {
  intro: [
   say('Maid', 'Two weeks sober. He’s ill. In the HEAD.', {mood:'worried'}),
   say('Soldier', 'It’s drugs. Exercise drugs.', {mood:'think'}),
   say('Baroness', 'It is my son. You were saying?', {mood:'warm', bgfx:'dread', sfx:'RUMBLE', shot:'low'}),
   J('Again. The same slash.', 'stern', {sys:{kind:'reward', title:'[RP balance]', rows:[['Javier Asrahan +1','+18'],['Baron Arcos Frontera +2','+20'],['Baroness Marbella Frontera +3','+30'],['Current RP','97']]}}),
  ],
  plan: [['attack','Practise the slash',[-1.5,0],1], ['skill','Follow Javier’s mana',[1.5,0],1]],
  play: {
   0: {kind:'timing', n:6, say:'SLASH', speed:1.3, sfx:['SWISH','SWOOSH','SWISH','SHING','SWISH','SHIIING'], sound:'slice'},
   1: {kind:'hold', say:'FOLLOW THE MANA. BREATHE.', low:.44, high:.62, secs:4.0},
  },
  work: [[J('Your hands are bleeding. Rest. That is an order.')], [T('Whoa. The whole world just went to high definition.')]],
  outro: [
   J('Well? How does it feel?', 'smug', {bgfx:'awe'}),
   L('Meh.', 'deadpan'),
   J('MEH?!', 'scream', {bgfx:'focus', mark:'vein'}),
   L('You’re holding out on me. Teach me the good one.', 'smug'),
   J('There is no good one.', 'panic', {mark:'sweat', shot:'eyes'}),
   L('The Asrahan Technique.', 'villain', {bgfx:'red', shot:'mouth'}),
   J('I HAVEN’T TOLD ANYONE ABOUT THAT!!', 'scream', {bgfx:'focus', sfx:'GAAAH'}),
  ],
 },
}
