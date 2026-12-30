// Lloyd's ledger: small jobs for the people of Frontera, between the chapters.
//
// The System gives no quests in the book. These are Lloyd's own notes: the
// people who come to him once word of the warm floor gets round (004.txt: 32
// Type A and 57 Type B contracts in a day), and the small troubles that follow
// the book's own works (the steel shovel, the road, coal, ice, Marez). Every
// line is our own wording.
//
// Each job:
//   id, title         ledger name
//   client            npc id (a new townsperson here, or one already in novel.mjs)
//   name, model       for a new townsperson: their name and their look in assets/people/cast.json
//   home              [place, [x, z]] where they wait
//   from              quest id: offered once that chapter is finished
//   until             quest id (optional): withdrawn once that chapter starts
//   need              one line for the ledger: what they want
//   reward            {silver, note}: what it pays, said plainly in the ledger
//   barks             what they call out when Lloyd walks past
//   ask               lines when he talks to them (the last one asks; the ledger adds the choice)
//   steps             [action, label, [place, [x, z]], count, hint]: stake = B, attack = shovel, skill = E (Surveying)
//   work              one or two lines when each step is done (optional)
//   done              lines when he comes back to them
//   waiting           one line if he talks to them before the work is done

const P = (s, t, extra = {}) => ({ s, t, ...extra })
const L = (t, extra) => P('Lloyd', t, extra)
const T = (t, extra) => P('Lloyd (thought)', t, extra)
const J = (t, extra) => P('Javier', t, extra)

export default [
 {
  id: 'firewood', title: 'Five bundles, as promised', client: 'marta', name: 'Goodwife Marta', model: 'villager',
  home: ['lane', [7, 5]], from: 'orders',
  need: 'Signed for a Type B room. Wants the five free bundles of firewood from the brochure.',
  reward: { silver: 3, note: 'her deposit, paid on delivery' },
  barks: ['Young master! The firewood!', 'Five bundles, the paper said!', 'Is the free wood real, my lord?'],
  ask: [
   P('Goodwife Marta', 'My lord. I signed. The paper says five bundles of firewood, free. I can read, you know.', { mood: 'angry' }),
   T('She expects me to wriggle out of it. The old Lloyd would have.'),
   L('Five bundles, free, as written. I’ll bring them myself.'),
  ],
  steps: [
   ['stake', 'Pick up five bundles at the woodpile', ['cross', [-6, -5]], 1, 'Split and bound, by the guild yard. Five, not four.'],
   ['stake', 'Stack them by Marta’s door', ['lane', [8, 7.5]], 1, 'Dry side up, off the wet ground.'],
  ],
  work: [[T('Five bundles. The cheapest advertising I will ever buy.', { mood: 'grin' })], [J('A lord’s son carrying firewood. The street is staring, my lord.'), L('Let it stare. Then let it talk.')]],
  done: [
   P('Goodwife Marta', 'Five. I counted twice. And you carried them.', { mood: 'shock' }),
   P('Goodwife Marta', 'Here. The deposit. I’ll tell my sister on Cross Street.'),
   T('Word of mouth. The only marketing that works in a town with no newspaper.', { mood: 'grin' }),
  ],
  waiting: P('Goodwife Marta', 'Five bundles, my lord. I’m not going anywhere.'),
 },
 {
  id: 'type_a', title: 'Where the firebox goes', client: 'tomas', name: 'Tomas the cooper', model: 'craftsman',
  home: ['cross', [4, 6]], from: 'orders',
  need: 'Signed for a Type A room. Won’t clear his kitchen until he knows where the firebox goes.',
  reward: { silver: 5, note: 'deposit for a Type A room' },
  barks: ['My lord! A word about my floor?', 'Young master, my kitchen!'],
  ask: [
   P('Tomas the cooper', 'Type A, I signed for. The big one. But my kitchen’s full of barrels, and nobody will tell me where the fire goes.'),
   P('Tomas the cooper', 'If I move forty barrels and you want them on the other side, I’ll weep.'),
   L('Fair. I’ll look at the floor and mark the firebox. You move the barrels once.'),
  ],
  steps: [
   ['skill', 'Survey the cooper’s floor', ['cross', [8, 9]], 1, 'Surveying shows the slope and what lies under the boards.'],
   ['stake', 'Chalk the firebox by the outside wall', ['cross', [10, 7]], 1, 'Fire in on the low side, chimney out on the high side.'],
  ],
  work: [[T('Packed earth, a slight fall to the street. The flues climb toward the back wall. Easy.')], [T('Firebox outside, so the smoke never comes into the room. That part matters more than the floor.')]],
  done: [
   P('Tomas the cooper', 'A chalk box and an arrow. Even I can follow that.'),
   P('Tomas the cooper', 'The deposit, then. And if it’s warm by winter, I’ll make your barrels for nothing.'),
  ],
  waiting: P('Tomas the cooper', 'Barrels stay where they are until you’ve chalked it, my lord.'),
 },
 {
  id: 'shovel', title: 'A shovel of solid steel', client: 'blacksmith', name: 'Blacksmith', model: 'smith',
  home: ['smith', [3, 4]], from: 'challenge', until: 'stance',
  need: 'Has Lloyd’s order for the duel, and can’t make sense of the drawing.',
  reward: { silver: 0, note: 'the shovel is Lloyd’s to collect' },
  barks: ['Young master! About this drawing…', 'My lord, this order of yours…'],
  ask: [
   P('Blacksmith', 'My lord. This drawing. It has a blade, a socket and a handle as long as a spear. It isn’t a sword. It isn’t a spear.'),
   L('It’s a shovel. Solid steel, one piece, the edge sharpened. I need it before the duel.'),
   P('Blacksmith', 'A shovel. For a duel.', { mood: 'deadpan' }),
   L('Mark the measurements with me and you’ll see why.'),
  ],
  steps: [
   ['stake', 'Mark the handle length on the bench', ['smith', [5, 6]], 1, 'Long enough to keep a sword at a distance, short enough to turn fast.'],
   ['attack', 'Test the edge on the old post', ['smith', [7, 3]], 2, 'Two strikes. If it bends, it goes back in the fire.'],
  ],
  work: [[T('The length of a rifle with a bayonet. My drill sergeant would weep with joy.')], [T('Good. It bites and it doesn’t bend.', { mood: 'grin' })]],
  done: [
   P('Blacksmith', 'I’ve made swords for knights who couldn’t hold them like that.'),
   L('Then don’t tell anyone. I’d like it to be a surprise.', { mood: 'smug' }),
  ],
  waiting: P('Blacksmith', 'The steel’s in the fire. Measurements first, my lord.'),
 },
 {
  id: 'cart', title: 'Stuck at the South Gate', client: 'carter', name: 'Carter Hob', model: 'worker',
  home: ['arch', [5, -6]], from: 'summon',
  need: 'His cart is sunk to the axle in the gate’s mud, with a load of clay for the ondol crews.',
  reward: { silver: 2, note: 'a load of clay for the crews, on time' },
  barks: ['My lord! The wheel’s gone under!', 'Help! She won’t budge!'],
  ask: [
   P('Carter Hob', 'Clay for your floors, my lord, and the gate’s swallowed my wheel. Two horses can’t pull it out.'),
   T('The gate is the lowest point of the road. Every rain ends up there. That’s a drainage problem, not a horse problem.'),
   L('Dig out the wheel, then put something under it. Stand back.'),
  ],
  steps: [
   ['attack', 'Dig out the sunken wheel', ['arch', [7.4, -4.6]], 3, 'Clear the mud from in front of the wheel, not behind it.'],
   ['stake', 'Lay planks under the wheel', ['arch', [5.8, -5]], 1, 'Planks spread the load, like a road does.'],
  ],
  work: [[J('You dig faster than the soldiers do.'), L('Practice.')], [P('Carter Hob', 'She’s rolling! She’s rolling!', { mood: 'grin' })]],
  done: [
   P('Carter Hob', 'Your clay, my lord, at the yard by noon. I’ll tell the others to go round by the west gate.'),
   T('One day the whole gate gets a crowned road and a drain. Write it down.'),
  ],
  waiting: P('Carter Hob', 'She’s still stuck, my lord.'),
 },
 {
  id: 'puddle', title: 'The old street floods', client: 'ida', name: 'Ida the chandler', model: 'villager',
  home: ['high', [-6, 5]], from: 'avenue',
  need: 'The new road sheds the rain, and it all runs into the old street outside her shop.',
  reward: { silver: 4, note: 'paid by the chandlers of the street' },
  barks: ['My lord! Look at my doorstep!', 'Young master, the water!'],
  ask: [
   P('Ida the chandler', 'Your road is lovely, my lord. Dry as a bone. All its water comes down here, to my door.', { mood: 'angry' }),
   T('Of course. A crowned road throws the rain to the sides. If the gutter stops, it goes wherever it likes.'),
   L('Then the gutter goes on as far as your street. I’ll break up the rut and cut a channel.'),
  ],
  steps: [
   ['attack', 'Break up the rutted patch', ['high', [-3, 9]], 3, 'Three strikes along the low line where the water stands.'],
   ['stake', 'Cut a channel to the road’s gutter', ['high', [2, 10]], 1, 'Downhill, all the way, or it isn’t a channel.'],
  ],
  work: [[T('Clay under cobbles. Water sits on clay and waits.')], [P('Ida the chandler', 'It’s running away! Look at it go!', { mood: 'grin' })]],
  done: [
   P('Ida the chandler', 'The whole street put in for it. Take it before they change their minds.'),
   J('People are paying you to dig now, my lord.'),
  ],
  waiting: P('Ida the chandler', 'Still wet, my lord.'),
 },
 {
  id: 'coal', title: 'Coal for the chapel', client: 'amabel', name: 'Sister Amabel', model: 'sister',
  home: ['church', [4, 5]], from: 'return',
  need: 'The chapel’s ondol room keeps the sick warm, and the wood is running out.',
  reward: { silver: 0, note: 'the chapel’s thanks, and a warm room for the sick' },
  barks: ['Master Lloyd, a moment, please.', 'My lord! The chapel’s fire…'],
  ask: [
   P('Sister Amabel', 'Your warm floor has six sick people sleeping on it, my lord. But the forest men say there is less wood every week.'),
   T('There it is. Every ondol room in the estate burns wood, and the forest won’t keep up. That was always why the mine mattered.'),
   L('Coal burns longer. I’ll bring you a sack from the mine and show you how much to use.'),
  ],
  steps: [
   ['stake', 'Collect a sack of coal at the Mine Gate', ['gate', [-4, 4]], 1, 'From the estate’s own seam.'],
   ['stake', 'Fill the chapel’s fire box', ['church', [7, 7]], 1, 'A small shovelful keeps going for hours.'],
  ],
  work: [[T('Our own coal, from our own mine. The interest is paid this month because of this black stone.')], [P('Sister Amabel', 'It burns so slowly!', { mood: 'shock' })]],
  done: [
   P('Sister Amabel', 'Six people slept warm last night because of you. I will say so on Sunday.'),
   T('Not a single RP for it. Strangely, I don’t mind.'),
  ],
  waiting: P('Sister Amabel', 'The fire is low, my lord, but not out.'),
 },
 {
  id: 'ice', title: 'Ice in high summer', client: 'publican', from: 'friends',
  home: ['pub', [-3, -2]],
  need: 'Wants the first ice from the orcs’ store to keep his ale cold, and will pay for it.',
  reward: { silver: 6, note: 'the estate’s first sale of ice' },
  barks: ['My lord! Is it true about the ice?', 'Young master! Cold ale, in summer!'],
  ask: [
   P('Publican', 'They say you’ve got ice up at the orcs’ village. Real ice. In summer.', { mood: 'shock' }),
   P('Publican', 'Cold ale in summer, my lord. They’d come from Lacona for it.'),
   T('My first ice customer is the man whose floor I warmed. There’s a shape to that.', { mood: 'grin' }),
   L('Two blocks, packed in straw. You’ll pay like everyone else.'),
  ],
  steps: [
   ['stake', 'Take two blocks from the icehouse', ['ice', [5, 6]], 1, 'Packed in straw, under a cloth, out of the sun.'],
   ['stake', 'Deliver the ice to the Copper Stag', ['pub', [-1, -3]], 1, 'Into the cellar, quickly.'],
  ],
  work: [[J('It is still ice, my lord. I checked.')], [P('Publican', 'Cold! It’s cold!', { mood: 'grin' })]],
  done: [
   P('Publican', 'Six silver, and worth it. Mother says to tell you the floor is still warm.'),
  ],
  waiting: P('Publican', 'The cellar’s ready, my lord.'),
 },
 {
  id: 'plot', title: 'A settler’s boundary', client: 'jonn', name: 'Settler Jonn', model: 'worker',
  home: ['farm', [-6, 5]], from: 'migration',
  need: 'Signed up for a plot on the drained Marez land, and his neighbour has moved the pegs.',
  reward: { silver: 2, note: 'his first rent, paid early' },
  barks: ['My lord! The pegs have moved!', 'Master Lloyd! My plot!'],
  ask: [
   P('Settler Jonn', 'I signed the register for this plot, my lord. Yesterday it was twelve paces wide. Today it’s nine.'),
   T('The oldest dispute in farming. Thankfully, I am a surveyor.'),
   L('I’ll measure it against the register and peg the corners. Then nobody moves them.'),
  ],
  steps: [
   ['skill', 'Survey the plot against the register', ['farm', [-3, 9]], 1, 'Twelve paces of drained ground, as written.'],
   ['stake', 'Drive the corner pegs', ['farm', [0, 9]], 4, 'Four corners, driven deep.'],
  ],
  work: [[T('Twelve paces, exactly as the register says. Someone has been optimistic.')], [P('Settler Jonn', 'Let him try moving those.', { mood: 'grin' })]],
  done: [
   P('Settler Jonn', 'My first rent, my lord. Early. A man ought to pay for land that stays where it was put.'),
  ],
  waiting: P('Settler Jonn', 'Still nine paces, my lord.'),
 },

 ...[['ivy','Ivy','The cold nursery','orders',-7,7,'The baby sleeps in her mittens. Could you run a flue under the nursery?','She threw both mittens out of the cot last night.'],
     ['otto','Otto','The baker’s floor','avenue',10,-6,'My dough won’t rise. Can we borrow the heat from the bread oven?','The dough rose so high we had to raise the shelf.']]
 .map(([client,name,title,from,x,z,need,thanks])=>({
   id:'warm_'+client,client,name,title,from,home:['lane',[x,z]],model:'villager',floor:true,
   need,reward:{silver:12,note:'Change terms or hire help in the quest journal.'},
   barks:[need],ask:[P(name,need),L('I’ll put your address in my ledger. We can settle up once the room is warm.')],
   steps:[['attack','Dig the flue at '+name+'’s house',['lane',[x,z+1]],3,'Cut three channels beside the hearth.'],
          ['stake','Seal the slabs and light the stove',['lane',[x+1,z+1]],1,'Test the floor before you collect.']],
   waiting:P(name,'Still cold here. Is my address in the ledger?'),done:[P(name,thanks)],thanks
 })),
]
