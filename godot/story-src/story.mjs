// ---------------------------------------------------------------------------
// The Greatest Estate Developer — Season 1. Cue IDs are from the supplied SRT.
// See docs/frontera.md for the quest timeline and world layout.
// Build: node godot/story-src/build.mjs  ->  godot/data/story/story.json
//
// Line:   { s: speaker, t: text, choices?: [{ text, id }], if?: flag, unless?: flag,
//           bg?: 'flood' | 'black' }   bg darkens the screen behind the line
//         (the Prologue's flood and the dark before waking).
//         `if` / `unless` show a line only when a flag (e.g. 'choice_spare') is set / unset.
// Quest:  id, title, objective, type, target, count, at (place key), radius,
//         intro (lines when the quest starts), outro (lines when it completes),
//         spawns [{ enemy, at, offset, count, spread, boss }],
//         pickups [{ kind, spots: [[x,z]...] }], pickups_if_missing (only spawn
//         the pickups when none of that kind is lying in the world already),
//         hour (set the clock when the quest starts), wake_after_intro (spawned
//         enemies stay dormant through the intro),
//         reward { skills: [], form, resources: {}, items: {}, flag, hp_max, mana_max },
//         skip_if (flag: quest is skipped when set), card (chapter title card on start)
// Types:  talk (target npc) · reach (at + radius) · collect (target kind, count)
//         kill (target enemy kind, count) · build (target design) · choice
// ---------------------------------------------------------------------------

const CIT = 'res://assets/models/citizens/'

export const TITLE = "The Greatest Estate Developer"

export const SPEAKERS = {
  System: '#9cecff', Baron: '#ebc38b', Newman: '#f89687', Arash: '#c4db8c', Chief: '#eabc8b', Ppodong: '#ffcf96', Narrator: '#d8d8e0', Lloyd: '#9fe3d0', 'Lloyd (thought)': '#7fb8aa',
  Javier: '#b5d6ff',
}

export const SKILLS = {
  shovel: {name:'Shovel Strike', action:'attack', cooldown:.42, damage:16, range:3.5, arc:76},
  survey: {name:'Survey', action:'skill', cooldown:4, mana:6},
  summon: {name:'Summon', action:'burst', cooldown:8},
  footwork: {name:'Footwork', action:'dash', cooldown:.9, mana:8},
}

export const ENEMIES = {
  newman: {name:'Sir Newman',model:CIT+'citizen_human.glb',height:1.9,archetype:'duelist',hp:48,damage:14,speed:4.4,drops:'',tint:{Tunic:'=#7d2731',Hair:'=#373038',Trousers:'=#232333'}},
  wild_ant: {name:'Wild Ant', model:'', height:1.15, archetype:'pack', hp:54, damage:9, speed:4.8, drops:''},
}

export const COLLECTIBLES = {
  clay: { name: 'Clay sample', look: 'ore', color: '#b06146' },
  coal: { name: 'Coal seam', look: 'ore', color: '#423d48' },
}
export const KILL_RESOURCES = {  }
export const RESOURCE_NODES = {}
// Roaming creatures (respawn when far away). `from`: they appear once that quest starts.
export const ROAMERS = []

// --- the settlement ------------------------------------------------------------------
// Where a new game begins (the road into the estate) and at what hour.
export const START = { place: 'road', offset: [-3, 0], hour: 7.2 }
export const RESOURCES = {}
export const VILLAGES = {}
export const KINGDOM = { name:'Frontera Estate',place:'manor' }
export const BUILDINGS = {}

// --- set pieces (built in code by scripts/world/setpieces.gd) ----------------------
export const SETPIECES = {}

// --- cast ------------------------------------------------------------------------
// appears: [{ from: questId, at: place, offset: [dx,dz], line?, routine? }]
// routine: [[hour, place, dx, dz, activity], ...] activity: wander|work|stand|sit|sleep|patrol
export const NPCS = {
  javier: { name: 'Javier', model: CIT + 'javier.glb', height: 1.92, color: '#b5d6ff', greet: 'Talk',
    line: { s: 'Javier', t: 'Young Master Lloyd, what exactly are you planning this time?' },
    appears: [] },
}

// Cue numbers refer to the supplied English auto-caption SRT, not episode numbers.
// Javier's placements are generated from the same route as the journal.
// Each run of shots shares a skip boundary. Captions stay in the banter
// queue so Continue, voice lookup and the walking dialogue keep their order.
const shot = (id,pose,line,impact='') => ({...line,cut:{id,pose,impact}})
const say = s => t => ({s,t})
const L = say('Lloyd'), J = say('Javier'), T = say('Lloyd (thought)')
const N = say('Narrator'), alert = say('System'), baron = say('Baron')
const arash = say('Arash'), chief = say('Chief')
function stop(cue,id,title,at,objective,outro,extra={}) {
  NPCS.javier.appears.push({from:id,at,offset:[2,1]})
  return {cue,id,title,at,objective,type:['contract','ondol','avenue','crew','shield'].includes(id)?'project':'reach',radius:['pub','manor'].includes(at)?3.5:7,intro:[],outro,outro_scene:id==='protein'?'wait':'ambient',outro_with:'none',...extra}
}
function chapter(i,title,quests) {
  // Keep the road open across chapter boundaries.
  return {id:'season_'+i,title,subtitle:i?'Chapter '+i:'Prologue',quests}
}
export const CHAPTERS = [
 chapter(0,'Knight of Blood and Iron',[
  stop(1,'road','The Wrong Wish','road','Wake on the dirt road',[],{radius:999,intro_scene:'ambient',intro:[
   T('My name is Suho Kim. No, in this world, my name is Lloyd Frontera.'),
   L('Javier. This is all money.'),J('Have you finally lost it, sir?'),
   alert('Wish granted. Clap, clap, clap. Welcome to Knight of Blood and Iron.'),
   T('The book I read last night? Then why am I face down on a dirt road?'),
   alert('Health alert. Your jaw is out of place from sleeping on the ground.'),
   J('Master Lloyd! There you are. Let us return to the manor.'),
   T('Javier Asrahan. The hero of the novel. And the eldest son of the baron he serves is…'),
   L('I’m the hooligan Lloyd Frontera!'),J('I called your name. I never called you a hooligan.'),
   T('The baron loses everything to a swindler. His wife and he die. Lloyd dies penniless. I finished that book last night.'),
  ]}),
  stop(114,'pub','An Unwelcome Apology','pub','Enter the Copper Stag beyond the south gate',[
   shot('escort','market',L('Why are you following me?')),shot('escort','javier',J('His lordship ordered me to escort you. I’m protecting the villagers from you.')),
   shot('escort','lloyd',alert('Passive skill • Human Scum. Causes others to furrow their brows.'),'PASSIVE SKILL'),
   L('I came to apologize.'),J('The pub is the other way, sir.'),L('I knew that.'),
   J('His mother fell ill in the cold. Now he must replace everything you broke.'),
   T('One fireplace can’t heat this whole building. But a heated floor could. I studied civil engineering. I’ve built houses.'),
   L('Javier, let’s go back inside.'),J('Why?'),L('To get my first order.'),
  ]),
 ]),
 chapter(1,'The First Heated Floor',[
  stop(221,'contract','The First Order','pub','Sign the contract inside the Copper Stag',[
   alert('Improve relationships to earn RP. Current total 0.'),
   shot('flattery','grin',L('Javier, I really think you’re very good-looking.')),
   shot('flattery','deadpan',J('I know that already.')),
   shot('flattery','lloyd',alert('Javier’s approval fell by one point.'),'−1'),
   shot('flattery','lloyd',T('Wait. How did I lose a point?')),
   J('You threatened the pub owner into signing that contract.'),L('Then stay and watch me work.'),
   N('Lloyd marks the flue channels. Javier cuts thin lengths of wood with his sword.'),
   L('While you’re here, could you help me dig?'),
  ]),
  stop(337,'ondol','Warmth Underfoot','pub','Install the Ondol inside the Copper Stag',[
   shot('warmth','inn',N('Heat travels beneath the floor. For the first time all winter the publican’s mother can sleep in a warm room.')),
   J('He kept his promise. Those two people are smiling.'),
   alert('Javier’s approval rose by two. You earned 36 RP.'),
   shot('verdict','grin',L('You’re thinking I’m not total garbage after all.')),shot('verdict','deadpan',J('No. I think you are.')),
   T('The timber alone cost more than I charged. That’s fine. This is my model house.'),
  ],{reward:{flag:'ondol'}}),
  stop(390,'orders','Half in Advance','manor','Bring the new orders to Baron Frontera',[
   N('Visitors try the warm floor. Lloyd collects half the price of each new installation in advance.'),
   baron('Don’t worry. I can get us out of this trouble. Just don’t get too involved.'),
   T('My father in Korea said that too. I thought everything would be okay.'),
   shot('promise','quiet',L('Please don’t give up. I won’t either.')),
  ]),
  stop(443,'warrant','Show Me Your Warrant','manor','Intervene at the manor',[
   shot('debt','court',N('Two moneylenders have come for overdue interest. Lloyd spends RP on surveying and discovers the summon menu.')),
   L('Show me your warrant. Article three, clause six. Entering a noble residence without one is trespassing.'),
   shot('warrant','deadpan',J('Yes, Master Lloyd?')),shot('warrant','grin',L('Cut off the trespasser’s arm.')),
   N('The lenders retreat. Lloyd gives the baron the deposits to cover much of the interest.'),
   J('I will see that Master Lloyd fulfills the orders.'),T('I learned that law from you, Javier. In the book you used it far too late.'),
  ]),
  stop(593,'summon','A Packet of Seeds','clay','Survey the clay bank west of the pub',[
   N('The summoning circle produces a hamster. He offers to shoot acorns.'),
   alert('Ppodong • Red sunflower seeds enlarge him. Blue seeds shrink him. A pair costs one RP.'),
   T('Hamsters can dig. Even one the size of a man would be useful.'),shot('growth','giant',L('Wait. He’s over thirty feet tall!'),'?!'),
  ]),
  stop(635,'earth','A Night’s Work','clay','Collect three samples from Ppodong’s clay pile',[
   T('A whole night’s digging. Well, half an hour of Ppodong’s time.'),
  ],{type:'collect',target:'clay',count:3,pickups:[{kind:'clay',spots:[[-110,-22],[-106,-26],[-102,-21]]}]}),
 ]),
 chapter(2,'A Knight’s Honor',[
  stop(665,'challenge','Thirty Soldiers','yard','Assemble the soldiers at the training yard',[
   L('Move that clay to the construction site. We have heated floors to build.'),
   say('Newman')('You’re using my men for personal gain!'),shot('honesty','grin',L('That sounds right.'),'GUILTY'),
   T('Newman. The first knight to abandon my father in the novel.'),
   say('Newman')('You insult a knight’s honor? Then let’s settle this in a duel!'),
   N('They agree to meet in one month.'),
  ]),
  stop(752,'sleep','A Cure for Insomnia','manor','Ask Javier for sword lessons at the manor',[
   L('Teach me how to use a sword.'),J('I refuse. You would be an even greater danger to the people around you.'),
   L('Even if I cure your insomnia?'),
   shot('remedy','javier',J('I’ve tried herbs, exercise, aromatherapy. There’s nothing left to try.')),
   shot('remedy','lloyd',L('Chapter one. Principles of reinforced concrete.')),
   shot('remedy','sleep',N('Javier falls asleep before the first equation.'),'Z Z Z'),
   shot('remedy','grin',L('Your swordsmanship is mine!')),
   shot('remedy','deadpan',J('Fifty laps around the perimeter. Go.'),'50 LAPS'),
   L('You thought I’d quit, didn’t you?'),alert('Passive skill • Annoying Brat reached level four.'),T('You just made that one up.'),
   T('Back in Korea I kept telling myself to hold on one more day. Compared to that, fifty laps is nothing.'),
  ],{reward:{skills:['footwork']}}),
  stop(809,'drill','One Month Later','works','Run the eastern training route',[
   N('For a month Lloyd runs, teaches the village engineers, then practices sword work until bedtime.'),
   J('He has done it all without complaint. Master Lloyd is serious.'),
   N('The baron asks Newman to spare his son. Newman privately plans to kill them both.'),
  ]),
  stop(901,'duel','Four Weapons','yard','Disarm Sir Newman in the training yard [LMB]',[
   say('Newman')('Are you playing with me?'),T('My first weapon is this shovel. My second is Javier’s footwork.'),
   alert('Shoveling • 40 RP. Physical abilities increase while holding a shovel.'),
   T('That’s three. Now he’s putting mana into his blade. Time for the fourth.'),
   say('Newman')('You absorbed my mana? Is that my tooth?'),
   N('Lloyd wins. Javier recognizes the Asrahan Core Technique.'),
   N('Earlier, during training…'),L('Don’t force outside mana into your mana heart. Condense it beside the heart. Like an auxiliary engine.'),
   J('That was how I perfected the technique I had struggled with for so long.'),
  ],{type:'kill',target:'newman',count:1,spawns:[{enemy:'newman',at:'yard',offset:[-2,0]}],reward:{flag:'asrahan_core',mana_max:20}}),
  stop(1070,'letters','Letters in the Wall','manor','Present the hidden letters to the baron',[
   L('Look under the tablecloth before you speak of his honor.'),
   N('Ppodong recovered letters from inside a wall. Newman helped the swindler forge the papers that cost the baron his fortune.'),
   L('Drop a mouse on him. If it hurts him, exile him. Otherwise let him repent as a foot soldier.'),
   shot('mouse','grin',baron('A mouse? How could a mouse possibly hurt a knight?')),
   shot('mouse','giant',N('The mouse is Ppodong. Lloyd feeds him a red seed.')),
   shot('mouse','deadpan',baron('Exile.')),
  ]),
 ]),
 chapter(3,'The Eastern Road',[
  stop(1139,'avenue','A Road to the Mountain','works','Build the eastern road',[
   shot('mountain','pass',N('Ppodong cuts a route toward the mountain. The soldiers lay a road inspired by ancient Rome.')),
   shot('genius','javier',J('You never had a teacher. How did you learn summoning magic?')),
   shot('genius','grin',L('You can be a genius but I can’t? Come on. We’re going to get our money back.')),
  ]),
  stop(1206,'debtor','The Back Window','west','Find the swindler in the western town',[
   L('Wait at the back window, Javier.'),
   N('Javier intercepts the fleeing swindler and his guard. Lloyd stops Javier from dragging the man to court.'),
   L('Return the baron’s assets. Then sign this employment contract. We’ll withhold eighty percent of your salary for repayment.'),
   shot('terms','grin',L('You’ll be all paid up in just five hundred and twenty years.'),'520 YEARS'),
   shot('terms','grin',T('Why kill the man who owes me money?')),
  ]),
  stop(1308,'crew','The Hiring Line','yard','Hire the crew at the training yard',[
   J('That money would cover several months of interest.'),L('I’m hiring more men. Thirty soldiers aren’t enough.'),
   L('There’s a queue? I thought everyone here hated me.'),
   J('They did. Then you charged a fair price and finished on time.'),
   shot('queue','lloyd',L('That’s all it took?')),
   shot('queue','deadpan',J('You might have tried it sooner.')),
   T('Outside the estate I can charge extra for travel.'),
  ]),
  stop(1355,'fuel','The Price of Warmth','mine','Follow the eastern road to the coal mine',[
   shot('markup','tunnel',L('These hills will be bare if everyone keeps burning wood. That’s why the road ends here. We’ll mine coal.')),
   shot('markup','javier',J('And sell it at a huge markup?')),shot('markup','grin',L('Locals get a discount. A very small one.')),T('A hundred undead workers. Imagine the savings on wages.'),J('You could always draw the plans by hand again.'),L('No, thank you. I love this skill.'),
   alert('Intermediate surveying • Scan five metres into the ground.'),
   T('Ppodong is sick from overwork. I need another summon.'),
  ]),
 ]),
 chapter(4,'Beneath the Mountain',[
  stop(1427,'shield','Shield Tunneling','seam','Reinforce the coal seam',[
   N('The new summon is a snake. She eats the earth ahead of the shield and passes steel behind it.'),
   shot('steel','snake',N('Step two. Bangul produces steel. Step three. Cut it to length.')),
   shot('steel','grin',L('Step four. Assemble the supports.')),
   shot('steel','deadpan',J('I am a knight. Why am I underground slicing a giant snake’s droppings?'),'STEP FIVE'),
   shot('steel','lloyd',L('Uniform lengths, Javier. We need those segments to support the tunnel.')),
   J('You should go outside and rest.'),L('I’m in charge. That means I stay on site.'),
  ]),
  stop(1466,'scan','An Uncharted Void','seam','Inspect three coal deposits along the shaft',[
   alert('Survey scan • A new cavity has opened ahead.'),T('This wasn’t in the novel. Ants live in colonies…'),
   L('Everyone out! Now!'),
  ],{type:'collect',target:'coal',count:3,pickups:[{kind:'coal',spots:[[300,-71],[310,-73],[320,-71]]}]}),
  stop(1491,'queen','The Queen','nest','Defeat three wild ants with Javier in the mine',[
   N('Workers flee. Lloyd and Javier move deeper to keep the colony from reaching the surface.'),
   T('Javier is running out of air. There must be a methane pocket somewhere in the coal.'),
   shot('queen','lloyd',L('You can hold the queen back, right?')),shot('queen','deadpan',J('No.')),
   shot('queen','lloyd',L('Why don’t you tell me after you try?')),
   shot('queen','javier',J('There are things you know without trying.')),
   N('The blast destroys the colony. Javier shields Lloyd. The way back has collapsed.'),
  ],{type:'kill',target:'wild_ant',count:3,spawns:[{enemy:'wild_ant',at:'nest',offset:[-9,0],count:3,spread:2}]}),
  stop(1563,'escape','One Breath Left','mine','Carry Javier back toward daylight at the mine entrance',[
   alert('Warning • Oxygen running low.'),L('We’re getting out together. I’m responsible for you both.'),
   alert('Asrahan Core Technique • Double circle. Mana amplification 200%.'),
   N('Ten minutes of Energizer. Twenty seconds of Latent Power Surge. Lloyd digs until a pinhole of light appears.'),
   shot('oxygen','quiet',T('Oxygen. Come on, Suho. The sweet life of a nobleman’s son awaits you.')),
   N('The baron presses on with the search. Lloyd emerges with Javier on his back.'),
   alert('Power Saving Mode unlocked. Bonus award • 500 RP.'),
  ],{reward:{flag:'mine_rescue',hp_max:25}}),
 ]),
 chapter(5,'Sand and Steel',[
  stop(1684,'return','Two Weeks Later','nest','Inspect the abandoned ant chambers',[
   J('Why risk your life inspecting the tunnels yourself?'),
   L('The greater the risk, the more reason the man in charge should be out front. Then nobody complains when I get the most money.'),
   shot('approval','javier',J('I cannot tell if he is good or bad.')),shot('approval','grin',alert('Javier’s approval almost increased.'),'ALMOST'),
   N('Behind the last wall they find a young orc. The ants have paralyzed him and stored him for food.'),
  ]),
  stop(1741,'arash','A Life Debt','manor','Take the young orc to the baron’s physician',[
   arash('My name is Arash. You saved my life. Oink.'),
   L('You’re saying that on purpose, right?'),arash('I have no idea what you mean. Oink.'),
   N('The chief’s son offers to repay the debt.'),L('Then give me a hundred and twenty orcs to work the mine.'),
   arash('Impossible. Oink.'),L('Why?'),arash('You clicked your tongue like a bad man. Oink.'),shot('oink','grin',L('It’s a habit. Like your oink.')),arash('Warriors only follow a warrior. You are not a warrior.'),
   T('His coming-of-age trial was to bring home a wild ant’s head.'),
   L('We caught the queen together. You weakened her before I arrived!'),
   shot('ants','lloyd',arash('Can wild ants talk?')),shot('ants','grin',L('Very well, actually.')),
  ]),
  stop(1813,'protein','Three Hunting Shifts','orcs','Meet the chief of the Sand and Steel tribe',[
   N('One week later, Lloyd and Javier reach the tribe. The chief refuses to spare the workers.'),
   chief('We hunt in three shifts every day. Meat spoils after a day. Without meat we lose muscle.'),
   T('Does this man think about anything except muscle loss?'),J('I suggest we give up.'),
   L('What if your meat could last several days? You wouldn’t need three hunting shifts. You could lend us the workers.'),
   chief('We cannot risk muscle loss. Oink.'),
   L('I’m saying I can make the meat last for days without spoiling.'),
   chief('Is that so?'),
  ],{reward:{flag:'season_one'}}),
  stop(1900,'smokehouse','Salt and Smoke','orcs','Build a smokehouse beside the tribe’s camp',[],
   {type:'blocks',count:30,radius:16,outro:[]}),
 ]),
]


// ---------------------------------------------------------------------------
// Unvoiced extras (subtitles only, written for this adaptation).
//   QUIPS: asides that play once a quest's intro is done.
//   AFTER: asides that play when a quest is finished.
//   RECAP: the journal's "Story so far", one paragraph per finished quest.
// ---------------------------------------------------------------------------
const S_ = (s,t) => ({s,t})
export const QUIPS = {
  road: [S_('Lloyd (thought)','Gold marker on the compass. Follow it to the Copper Stag. Apologise. Somehow.'),
         S_('System','Tip • Hold Shift to run. Press Y to skip a line of chatter. Tab opens the journal.')],
  pub: [S_('Javier','The publican is holding a chair leg, Master Lloyd.'),S_('Lloyd','Then I’ll talk fast.')],
  contract: [S_('System','Tip • Walk onto the glowing gold brackets and press the key on the prompt.')],
  ondol: [S_('Lloyd (thought)','Ondol. A firebox at one end, channels under the floor, a chimney at the other. The smoke heats the stone on its way out.'),
          S_('System','Tip • Every step of a job shows in the top-left panel and in the middle of the screen when you are close enough.')],
  orders: [S_('Javier','People are queuing to lie on the floor of a pub.'),S_('Lloyd','Warm floors, cold cash. Welcome to real estate.')],
  warrant: [S_('Lloyd (thought)','Two loan sharks at the manor. Good. I could use the practice.')],
  summon: [S_('System','Summoning unlocked. Results may vary. Results will be a hamster.'),S_('Ppodong','Squeak.')],
  earth: [S_('System','Tip • Walk into the glowing clay samples to collect them.')],
  challenge: [S_('Javier','Sir Newman has served the baron for twenty years.'),S_('Lloyd','Then he’s had twenty years to learn how to lose.')],
  sleep: [S_('Lloyd (thought)','Fifty laps. In this body. The original Lloyd thought stairs were a form of torture.')],
  drill: [S_('System','Tip • Follow the gold marker along the eastern route. Lloyd’s lungs will complain. Ignore them.')],
  duel: [S_('System','Tip • Left click swings the shovel. Alt dodges once you know Javier’s footwork.'),S_('Javier','Try not to hit yourself.')],
  letters: [S_('Ppodong','Squeak squeak.'),S_('Lloyd','He says the wall had more paperwork in it than our tax office.')],
  avenue: [S_('System','Tip • Press E to survey the road, then Q to call Ppodong. Your summons do the heavy lifting.'),S_('Lloyd (thought)','Straight lines. No curves. Curves cost money.')],
  debtor: [S_('Javier','Why the back window?'),S_('Lloyd','Because people who owe money never use the front door.')],
  crew: [S_('Lloyd (thought)','Twelve workers, fair wages, paid on time. In this world that’s practically a miracle.')],
  fuel: [S_('Javier','A coal mine. You intend to dig a mountain.'),S_('Lloyd','Only the profitable parts.')],
  shield: [S_('System','Tip • Survey with E, call Bangul with Q, then direct Javier with B at each marker.')],
  scan: [S_('System','Tip • The coal seams glow when surveyed. Walk into them to inspect.')],
  queen: [S_('Javier','There may be hundreds of them.'),S_('Lloyd','Then we’d better be thousands of times more annoying.')],
  escape: [S_('System','Tip • Carry Javier to daylight. Follow the gold marker. Breathe less. Dig more.')],
  return: [S_('Lloyd (thought)','Inspecting the tunnels myself. The man in charge goes first. Also, the man in charge counts the gold first.')],
  arash: [S_('Javier','He is very polite.'),S_('Lloyd','He says “oink” at the end of every sentence, Javier.'),S_('Javier','Politely.')],
  protein: [S_('Lloyd (thought)','A whole tribe organised around the fear of losing muscle. I respect the commitment.')],
  smokehouse: [S_('Lloyd','Salt draws the water out. Smoke keeps the flies off and the meat good for weeks.'),
               S_('Chief','And this keeps the muscles?'),S_('Lloyd','It keeps the muscles. Possibly adds some.'),
               S_('System','Tip • Press G for the Estate Builder. Place 30 blocks near the camp: stone walls, a roof, a lantern for the smoke-keeper.')],
}
export const AFTER = {
  ondol: [S_('System','Tip • You can now build anywhere: press G for blocks. Dig the ground with the shovel for clay and stone.')],
  duel: [S_('Javier','You won with a shovel.'),S_('Lloyd','I won with engineering. The shovel was just the delivery method.')],
  escape: [S_('Javier','You carried me.'),S_('Lloyd','Don’t get used to it. My back is worth more than your pride.')],
  smokehouse: [S_('Chief','The meat lasts for days. Oink.'),S_('Chief','Take one hundred and twenty of my warriors. They will dig. They will lift. They will not lose muscle.'),
               S_('Lloyd (thought)','Free labour, paid in jerky. My debt just got a lot more manageable.'),
               S_('Javier','Master Lloyd. You are smiling the bad smile again.'),
               S_('System','Season One complete. Keep building: the estate is yours.')],
}
export const RECAP = {
  road: 'Suho Kim, a civil engineering student from Korea buried in debt, wakes up inside a novel he finished last night: Knight of Blood and Iron. He is now Lloyd Frontera, the baron’s good-for-nothing eldest son, who in the book drinks, gambles and dies penniless while his family loses everything to a swindler. Javier Asrahan, the novel’s true hero, is stuck escorting him.',
  pub: 'Lloyd goes to apologise at the Copper Stag, the pub he smashed up while drunk. The publican’s mother is sick from the cold, and one fireplace can’t heat the building. Lloyd sees a business: heated floors.',
  contract: 'Lloyd talks the publican into the first order, loses a relationship point with Javier for complimenting his face, and learns the System rewards him with RP when people approve of him.',
  ondol: 'Lloyd builds an Ondol, a Korean underfloor heater: a firebox, flue channels dug under the floor, boards and clay on top. Javier cuts the timber with his sword. The pub is warm, the publican’s mother sleeps, and Lloyd unlocks the Estate Builder.',
  orders: 'Word spreads. Lloyd takes new floor-heating orders, collecting half the price in advance, and brings the deposits to his father, Baron Arcos Frontera.',
  warrant: 'Moneylenders barge into the manor. Lloyd quotes the law back at them, with Javier’s sword as punctuation, and the deposits pay off much of the interest.',
  summon: 'Spending RP, Lloyd discovers the summon menu and gets Ppodong, a hamster who grows to giant size on red sunflower seeds. A giant hamster is basically an excavator.',
  earth: 'Ppodong digs out a whole clay bank overnight. Lloyd collects the clay for more Ondol jobs.',
  challenge: 'Sir Newman, a senior knight, objects to Lloyd using soldiers for his business and challenges him to a duel in one month. In the novel, Newman betrayed the baron.',
  sleep: 'Lloyd needs to learn the sword. Javier refuses until Lloyd cures his insomnia by reading him a textbook on reinforced concrete. Javier sleeps. Then he makes Lloyd run fifty laps.',
  drill: 'A month of running, teaching the village engineers and sword practice. Even Javier admits Lloyd is serious.',
  duel: 'Lloyd beats Newman with four weapons: a shovel, Javier’s footwork, a System skill and a mana trick that becomes the Asrahan Core Technique, which he also teaches Javier.',
  letters: 'Ppodong finds letters hidden in a wall proving Newman helped the swindler ruin the baron. Newman is exiled.',
  avenue: 'Lloyd builds a road east toward the mountains, Roman style, with Ppodong cutting the roadbed and soldiers laying stone. Orders for heated floors keep coming.',
  debtor: 'Lloyd tracks down the swindler and, instead of sending him to court, puts him on a payroll that keeps 80 percent of his wages for repayment. Estimated freedom: 520 years.',
  crew: 'With fair pay and on-time work, villagers who used to hate Lloyd now queue to work for him. He hires a crew.',
  fuel: 'To stop the hills being stripped for firewood, Lloyd opens a coal mine at the end of the eastern road. Ppodong is exhausted, so Lloyd needs a new summon.',
  shield: 'The new summon is Bangul, a pink snake who eats rock and leaves steel behind. Javier, a knight, cuts her steel into tunnel supports and complains the entire time.',
  scan: 'Surveying the coal, Lloyd finds a void that was never in the novel: an ant colony.',
  queen: 'Lloyd and Javier fight into the nest. A methane blast destroys the colony, Javier shields Lloyd, and the tunnel collapses behind them.',
  escape: 'With little air, Lloyd doubles his mana core, digs out and carries Javier to daylight. The baron never stopped searching.',
  return: 'Back in the tunnels, Lloyd finds Arash, a young orc the ants had paralysed and stored as food.',
  arash: 'Arash owes Lloyd his life, and says “oink” at the end of his sentences. Lloyd asks for orc workers; Arash says warriors only follow warriors.',
  protein: 'At the Sand and Steel tribe, the chief won’t spare workers: they hunt three times a day because meat spoils and they fear losing muscle. Lloyd promises meat that lasts for days.',
  smokehouse: 'Lloyd builds a smokehouse at the orc camp. Salted, smoked meat keeps for weeks, the hunting shifts shrink, and the chief lends Lloyd his warriors. The estate finally has the workforce it needs.',
}
// Who's who, for the journal.
export const CAST = [
  ['Lloyd Frontera','Suho Kim in the body of the baron’s heir. Engineer, schemer, loves money, hates being idle and is never allowed to be.'],
  ['Javier Asrahan','The novel’s true hero and Lloyd’s escort. Polite to everyone except Lloyd. Insomniac. Excellent at cutting things.'],
  ['The System','A voice only Lloyd hears. Grants skills for Relationship Points and mocks him for free.'],
  ['Baron Arcos Frontera','Lloyd’s gentle father, drowning in a swindler’s debt.'],
  ['Ppodong','Hamster summon. Red seeds make him huge, blue seeds make him small. Digs like a fleet of excavators.'],
  ['Bangul','Snake summon. Eats rock, produces steel. Nobody wants to know how.'],
  ['Sir Newman','A knight with twenty years of service and one secret betrayal.'],
  ['Arash','A young orc of the Sand and Steel tribe. Oink.'],
]
// The journal's "What comes next" list: arcs from the original story that the
// estate can grow into.
export const NEXT = [
  'Draining the Maritz Wetlands into farmland',
  'An aqueduct carrying clean water from Lake Kapua, with a hippo summon called Hamang',
  'A suspension bridge in the royal capital, and a queen who calls Lloyd a potato',
  'Apartments built with the forest elves before the first snow',
  'Terraced fields, a county sewer system and a very angry Viscount Lacona',
]
