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
 ]),
]
