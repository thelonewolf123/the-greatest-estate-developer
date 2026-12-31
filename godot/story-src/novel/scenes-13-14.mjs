// Chapters 13 and 14: the circle, and the first blow of the duel.
// Revised against source-library/the-greatest-estate-developer/001.txt to 014.txt.
// Every line is newly written for the game. See README.md for the schema and
// facts.md for what these chapters establish.
const N = (t, x = {}) => ({s:'Narrator', t, ...x})
const L = (t, x = {}) => ({s:'Lloyd', t, ...x})
const T = (t, x = {}) => ({s:'Lloyd (thought)', t, ...x})
const J = (t, x = {}) => ({s:'Javier', t, ...x})
const S = (t, sys, x = {}) => ({s:'System', t, sys, ...x})
const say = (s, t, x = {}) => ({s, t, ...x})
// The relationship window, worded as the chapters word it.
const rel = (who, change, now, rp, total, extra = []) => ({kind:'reward', title:'[Relationship improved]',
  rows:[[who, `${change} (now ${now})`], ['RP earned', `+${rp}`], ...extra, ['Current RP', String(total)]]})

export default {











 // 13 • Outside the heart (013.txt)
 circle: {
  intro: [
   N('Javier has hidden that technique from everyone. He named it only a month ago. It is not even finished. And this drunk knows its name.'),
   J('How did you find out?'),
   L('You told me. In your sleep. You talk a lot, you know.'),
   T('A lie. He sleeps like a painting. But he can’t check, can he?', {mood:'smug'}),
   L('A mana heart has a limit, fixed at birth. Like a bucket that holds one litre, or a computer with eight gigs of RAM. No human escapes it.'),
   L('That’s why dragons, with dragon hearts, are unfair. So you thought: what if I drew mana from outside, past my limit? The Asrahan Technique.'),
   J('…You are correct.'),
   L('And you’re teaching me what any fencing nursery teaches. That’s a fish-shaped pastry with no filling.'),
   J('You are merely my ward. And it is unfinished: I have the theory and no success. For a novice who knows nothing of mana, it is dangerous.'),
   L('Then let’s make it less dangerous. You pull outside mana into your heart to merge it with your own, and they clash and repel. Every time. Right?'),
   J('How… could you know that?', {mood:'shock'}),
   L('Sleep-talking.', {mood:'smug'}),
  ],
  work: [
   [T('In the novel he cracks it five years from now. I’ll just borrow the answer early.'), L('The mistake is the merging. Why cram outside mana into a heart that’s already full? That’s just habit talking.')],
   [N('Lloyd picks up a twig and draws in the dirt: the heart, and a loop running around it.'), L('Turn the outside mana around the heart, not into it. Keep your own inside. A circle. Nice name, isn’t it?')],
  ],
  outro: [
   L('I’m a novice at mana. Maybe that’s why I’m not stuck in the usual ideas. Try it.'),
   N('Javier closes his eyes. Time passes. When he opens them, there is something new in the way he looks at Lloyd.'),
   J('Thank you.'),
   S('[Javier Asrahan’s favorability toward you has increased by +5.]', rel('Javier Asrahan', '+5', '−22', 90, 192, [['Intimacy level up','+5']]), {fx:'quest'}),
   J('One circle seemed inefficient, so I made several. Three.'),
   T('Three circles, first try. In the book: four at Sword Master, five as Grandmaster, six at the end. And I just moved it five years early.', {mood:'shock'}),
   L('So you’re grateful. Then teach me the Asrahan Technique.'),
   J('Master the basics first. The technique after.'),
   L('In two weeks? Then I lose the duel. All right: no technique, no lullabies.', {mood:'smug'}),
   J('That is a little petty.', {mood:'deadpan'}),
   N('But he has tasted real sleep. Nobody with a smartphone goes back to a flip phone.'),
   J('Haa. I will teach you the Asrahan Technique.', {mood:'tired'}),
   N('Two weeks of training follow, and one strange order at the smithy: solid steel, exactly to Lloyd’s drawing. The smith cannot see how it is a weapon.'),
   N('On the morning of the duel, a servant brings the finished piece to the mansion. Lloyd closes his hand on it. Time to cut out the rotten roots.'),
  ],
  quips: [
   T('A bucket holds what a bucket holds. So stop pouring. Go around.'),
   T('A fish-shaped pastry with no red bean. Javier, you fraud.'),
   T('If he forms one ring tonight, I’ve rewritten the novel. No pressure.'),
  ],
  check: 'Checked against 013.txt. The two steps are Lloyd’s diagnosis and his twig drawing; Javier, not Lloyd, forms the circles here (three of them), and Lloyd learns the technique over the next two weeks off-screen. The later circle counts are Lloyd’s memory of the novel.',
 },

 // 14 • The fourth weapon (014.txt)
 stance: {
  intro: [
   N('A clear noon in early spring. Farmers, woodcutters, shepherds and washerwomen have put off lunch. The mansion’s training ground is packed.'),
   say('Villager', 'How will it go? Obvious. Today we finally watch the young master roll in the dirt.'),
   say('Villager', 'They say he beat Sir Ulrich badly. What if he wins? He’ll be unbearable.'),
   say('Shepherd boy', 'But he hasn’t caused trouble lately. And he put a heated floor in our house. It’s so warm!'),
   say('Woodcutter', 'People don’t change, lad. I’ve signed for a floor too. We’ll see once it’s in.'),
   N('Earlier, the baron took Sir Neumann aside. My son may have been rude, he said, but one day you will serve him. Go easy. Don’t hurt him badly.'),
   say('Servant', 'Young Master Lloyd has arrived!'),
   N('Every head turns. Lloyd strolls in with a shovel in his hand.'),
   say('Soldier', 'Is there building work today? Is he putting a heated floor in the training ground?'),
   N('In the sunlight the truth shows: the shovel is solid steel, handle and all. It is not a tool. It is a weapon.'),
  ],
  plan: [['stake','Present yourself to the baron'], ['skill','Measure the gap'], ['stake','Take your stance']],
  work: [
   [L('I, Lloyd Frontera, son of Arcos Frontera, am ready for my duel with Sir Neumann. This is my weapon.'), N('The baron’s face hardens. He gives Sir Neumann the smallest nod. Be rough with him. Knock some sense into him.')],
   [T('Four metres to Neumann. Level ground, packed hard. No excuses there.')],
   [N('Hands wide on the shaft: left just under the blade, right at the top of the grip. Arms a little bent. The tip of the blade points at Sir Neumann.')],
  ],
  outro: [
   say('Sir Neumann', 'You do know this is a duel, Lord Lloyd? What is that stance? Do you mock me with a child’s game?', {mood:'angry'}),
   L('No. I’m getting ready to beat you with this.'),
   say('Sir Neumann', 'You will regret those words. …My lord, I too am ready.'),
   say('Baron', 'I, Baron Arcos Frontera, declare this honourable duel begun.', {fx:'slam'}),
   N('Neumann covers four metres in a single leap. He doesn’t even draw: the sheathed sword comes down at Lloyd’s left collarbone.'),
   N('In his head he has already left: paid by the businessman who took the baron’s fortune with his help, and promised more, far from this backwater.'),
   N('Only Javier frowns. The stance is strange, but steady. Practised. Made for a real fight. A chill runs down his spine.'),
   N('The steel shovel moves at last, one clean line upward. Clang. The sword stops.', {fx:'hit'}),
   say('Sir Neumann', 'A lucky block. Then feel this!', {mood:'angry'}),
   N('Mana flows into Neumann’s blade, a faint aura… and it is gone. Drawn into the shovel. Then more, pulled out of his own mana heart.'),
   say('Sir Neumann', 'What…?', {mood:'shock'}),
   N('The shovel brushes his sword aside like a fly. Its head comes in at a strange angle and meets his face. Blood flies.', {fx:'slam'}),
  ],
  quips: [
   say('Villager', 'A shovel? Is he going to dig his own grave and save us the bother?'),
   T('Left hand under the blade. Right on the grip. Breathe.'),
   say('Woodcutter', 'Look at the baron’s face. Poor man.'),
  ],
  check: 'Checked against 014.txt. The three steps stage Lloyd’s declaration, the distance and his stance; the outro ends, as the chapter does, on the first counter-blow, and chapter 15 picks up from there. The name of the stance is left for chapter 15.',
 },
}
