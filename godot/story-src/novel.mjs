// One row per local chapter, in reading order. The short exchanges are game
// dialogue. The reader opens the original files separately from the game pack.
import {readFileSync,writeFileSync} from 'node:fs'
import {SKILLS,ENEMIES,COLLECTIBLES,TITLE} from './story.mjs'
const read = path => JSON.parse(readFileSync(new URL(path,import.meta.url)))
const places = read('../data/world/meta.json').places
const rows = `
road manor|The red notices|Read the seizure notices and face the mirror|Kim Suho falls asleep over a novel and wakes as Lloyd Frontera, the estate’s drunken heir. Javier Asrahan is at his bedside, and every piece of furniture wears a red seizure notice.|One year until they give up. Two until the debt falls due.|Javier:You remember my name at last. I’m grateful.
contract pub|A debt in broken chairs|Settle last night’s damage at the tavern|The tavern owner nurses his elderly mother through the late winter cold. Nobody here knows ondol, so Lloyd offers to build her a heated room instead of paying for the broken furniture.|Let’s put it in a contract. Bring paper and a pen.|Javier:I thought you had come to apologise and pay.
ondol pub|Three days underfoot|Build the ondol room behind the tavern|Firebox, winding flues and flat stones under yellow clay carry the heat under the whole floor. Javier splits the roof panels with an axe, and Lloyd tells his father not to give up.|Fire in at one end, smoke out the other. Warmth in between.|Javier:Knights are not labourers, my lord.
orders lane|Five bundles free|Open the model room to the neighbours|The old woman loves her warm floor. A crowd comes to look; a brochure, ten per cent off for both types and five free bundles of firewood bring in orders at the price you chose. Then the System speaks.|Sign today and the firewood is free.|Javier:My duty is your safety, not your business.
warrant manor|An investment in trust|Try the new skills, then see who has come|Javier’s better opinion pays in RP, and RP buys Basic Surveying and Basic Design out of Suho’s own degree. Then Lloyd throws two loan sharks out of the baron’s office for coming uninvited.|May I see your invitation?|Javier:I have always thought you complete rubbish, my lord.
summon yard|A very small workforce|Try the first random draw after dark|Fifty RP buys a fist-sized hamster. On a red seed Ppodong grows ten metres tall, digs a twenty-metre trench in three minutes, rolls it flat and pockets a boulder in one cheek.|Excavator, roller and dump truck in one.|Javier:You look pleased with yourself this morning, my lord.
safety drillField|Helmets first|Lead the stretches and the safety chant|The baron lends Lloyd eighty soldiers in return for a promise to quit drinking. On the riverbank they stretch, chant about helmets and haul clay, until Sir Ulrich calls the work beneath a knight and meets the shovel.|Safety helmets, on point!|Javier:A knight refusing his lord’s order. That never ends well.
briefing yard|The price of discipline|Hand the site to Sir Bayern and teach the craftsmen|Sir Ulrich loses three teeth and his footing. Loyal Sir Bayern takes charge of the soldiers, the craftsmen learn the ondol from Lloyd’s blueprint, and Sir Neumann comes to complain.|Make sure they work, and make sure they rest.|Javier:Sir Neumann is looking for you. He does not look pleased.
challenge court|Equal footing|Challenge Sir Neumann before witnesses|Lloyd needles the senior knight who sold the family’s secrets until he can challenge him: a duel in a month, Neumann’s rank against Lloyd’s inheritance. Then he offers Javier a cure for his insomnia.|Teach me the sword and I’ll cure your insomnia.|Javier:No. I simply do not want to.
sleep manor|A lecture before bed|Pester Javier until he agrees to a trial|Javier has slept badly for three years and told no one. After days of pestering he agrees to one test, and a lecture on reinforced concrete puts him to sleep in his armchair.|The yield strength of steel shall be…|Javier:Sleep first. Lessons after.
drill yard|One more lap|Run Javier’s circuit until he calls a halt|Javier starts the lessons with laps and waits for Lloyd to quit. Lloyd remembers carrying bricks all day in Korea and keeps running until Javier has to stop him.|Are you fit to teach me?|Javier:That is enough. You are staggering.
lesson court|The improbable pupil|Practise the slash and feel Javier’s mana|Two weeks of drills and nightly lectures. The maids think Lloyd mad and the soldiers suspect drugs. After his first taste of mana he names the technique Javier has told no one about.|Teach me the Asrahan Technique.|Javier:One cannot fill one’s belly on the first bite.
circle yard|Outside the heart|Show Javier where his technique goes wrong|Lloyd blames Javier’s sleep-talking and hands him the novel’s answer: turn outside mana around the heart instead of forcing it in. Javier forms three circles on his first try.|A circle. Nice name, isn’t it?|Javier:One seemed inefficient, so I made three.
stance yard|The fourth weapon|Take your stance against Sir Neumann|The whole estate crowds the training ground to watch the wastrel lose. Lloyd walks in with a shovel of solid steel and takes a stance that only Javier sees is practised.|This is my weapon.|Javier:That stance was not learned in a hurry.
duel yard|Bayonet drill|Disarm Sir Neumann with the shovel|A mana circle that drinks Neumann’s aura, a steel shovel, Tool Mastery and army bayonet drill. When the knight finally draws his blade, Lloyd tears it out of his hands.|I am fighting like an engineer.|Javier:It was made for real fighting, not for show.
letters court|Letters under the cloth|Show the baron Neumann’s letters|Lloyd keeps beating the disarmed knight, then shows his father the letters Ppodong took from Neumann’s drawer. Neumann sold the family’s secrets to Tordes, the swindler who took the baron’s fortune.|Lift the cloth beside you, Father.|Javier:Do I want to know how you came by them?
mouse yard|A merciful sentence|Let the court weigh the punishment|Lloyd proposes mercy: drop a mouse on Neumann, and if he is unhurt he serves on as a common soldier. Nobody asks how big the mouse is. The duel day earns Lloyd 507 RP.|You agree a mouse would be harmless?|Javier:The mouse has landed, my lord.
route east|Where Rome began|Walk through town and sight the road line|Neumann leaves crippled, and Javier becomes deputy commander. Townspeople greet Lloyd now. He looks from the mansion gate to the eastern mountains and thinks of Roman roads.|All roads lead to Rome.|Javier:Never heard of it. Is Rome a person?
grade works|The surveyor’s bargain|Appraise the land and lay out the road|Lloyd pours 540 of his 659 RP into surveying and design and takes both to Intermediate: Land Appraisal, Underground Scan, Blueprint Printing and plan lines only he can see.|Everything is ready. Now we build.|Javier:This territory’s biggest problem? Until recently, you.
avenue works|The road to black stone|Build the road to the eastern mountains|Ppodong digs a trench thirteen metres wide and rolls it flat; the corps lays sand, gravel and stone in layers under fitted paving. When the spring rains come, it is the only dry road in Frontera.|This was excellent exercise for the men.|Javier:So that is why you curved it.
fuel mine|The second draw|Stake the mine site and scan for coal|Lloyd plants his sign before the village grannies plant cabbages. Ondol will burn the forests bare and the estate will sell coal. The baron approves the shield method, and Lloyd spends 70 RP on a second draw.|When the wood runs out, they buy coal. From us.|Javier:You are a cunning man, Lord Lloyd. I dislike it.
bangul gate|An appetite for earth|Seat Bangul in the shield and advance it|The second draw is Bangul, a ten-centimetre rattlesnake with a bell on her tail. She eats earth and excretes red-hot rebar, and the shield slides its first metre into the mountain.|She is a walking steel mill.|Javier:I have become a rebar cutter.
shield seam|Behind the shield|Advance the shield and line the tunnel|Crews swap shifts in the sauna heat while Lloyd scans for methane three times a day. Ppodong, left at home, takes on the baroness’s mouse problem. The tunnel reaches the coal seam.|Nobody step on the air pipe!|Javier:Cut. Next length, my lord.
scan seam|Something bites back|Bring back three lumps of coal|The shield comes apart for pillars and plates as the crew widens the seam. Then something digs toward them from beyond the coal: a beast ant from the wastelands, and then many more.|I was expecting coal.|Javier:A beast ant, I think. From beyond the mountains.
queen nest|The last torch|Fight through the beast ants|Lloyd sends the crew out and leads Javier down into the nest, looking for methane. The baron rides for the mine in old armour. At the bottom the queen arrives, and Lloyd throws his torch.|Somewhere under all this coal there has to be gas.|Javier:My kneecaps are better looking than your face.
trapped seam|The air runs thin|Clear a breathing space in the rubble|The queen’s body corked the blast. Javier’s ankles are sprained and Bangul is out cold. Lloyd carries Javier until the tunnel closes at both ends: thirty minutes of air and 157 RP.|I am spending every point.|Javier:Both my ankles are sprained. Help me up.
double mine|Two circles|Dig through to the open passage|Talent Skill Awakening turns Lloyd’s breathing practice into the Asrahan Heart Technique. He spends everything on a Double Circle, digs twelve metres in ten minutes, and a hamster pokes through.|Not tired. Not tired at all.|Javier:I can crawl, my lord. Go.
escape manor|The longest sleep|Make it home to the manor|Ppodong chased a mouse into the mine and dug through to them. Power Saving Mode carries Lloyd to his father’s arms. He sleeps four days, and the estate’s praise is worth 500 RP.|Home. Bed. In that order.|Javier:He got the workers out, and then he carried me.
return mine|A miner shortage|Inspect the old anthill|The ondol money now covers the interest, and the seizure notices are gone. Sixteen days inspecting the old nest turn up an orc’s sword, then a live orc, paralysed in the ants’ larder.|Bingo.|Javier:I do not know that word. I already dislike it.
arash gate|The coming-of-age hunt|Cure the orc and hear his story|The physician cures the venom with Tanaria. The orc is Arosh, son of the Iron Sand tribe’s chief, hunting beast ants for his rite. Lloyd claims a joint kill of the queen so the chief will make him a warrior.|Take me to your chief.|Javier:Your sword, I believe.
protein orcs|What spoils a workout|Present the queen’s head to Chief Akush|Ten days east, Akush names Arosh a warrior and Lloyd an honoured one, then demands leg day. The tribe buries its spoiled meat, so Lloyd offers a cold store instead of squatting a golden statue.|I’ll build you a cold store instead.|Javier:You have frightened an entire village, Chief.
ice_contract orcs|Payment by weight|Sign the ice store contract|Akush signs with his fist, a hand deep into the rock. Lloyd is paid in the tribe’s gold exercise gear and replaces it with stone weights. Then he asks whether Javier can cut stone.|We’ll take the old weights as payment.|Javier:You never asked what it is worth. Only what it weighs.
quarry quarry|The knight and the quarry|Mark the granite for Javier’s blasts|Lloyd teaches Javier Confined Blasting years before the novel does. Javier bets unlimited lullabies that it is a lie, gets it on the first try, and splits a granite outcrop.|Three! Two! One! Fire in the hole!|Javier:That was easier than I feared.
footing ice|Living cranes|Lay the floor and set the granite|Ppodong hauls granite and digs a seven-metre pit. When the blocks hurt the engineers, Lloyd plays weak so the orcs will correct his form, and they set the walls in a day.|Amazing! But I could never get one up there.|Javier:They have appointed themselves your coaches.
missing flog|The missing party|Follow the straw trail to the cave|Ten soldiers sent home for insulation never come back. Javier finds a work glove and a curse burn in Flogia Gorge. Lloyd knows the cave from the novel: Ruperlan, a dark sorcerer.|I know who lives in there.|Javier:And yet you are walking toward it.
traps cave|A very careful entrance|Read the hidden circles and break the traps|The Asrahan Technique feels a hidden circle as a rush of mana. Javier calls them by the clock while Lloyd knocks arrows aside with his shovel. Then steel walls drop and gas pours in.|After you, robot vacuum.|Javier:Three steps ahead. One o’clock.
asleep cave|A terrible choice of gas|Dig out from between the steel walls|Asonia fills the trap. Lloyd chews Insomnia leaves, and Javier the insomniac barely yawns. Energizer digs them under the wall, Javier blasts up, and fifty ghouls fall in one stroke.|Want me to start a lecture?|Javier:Absolutely not. This gas I can handle.
reckoning flog|The limits of repentance|Free the captives and judge the sorcerer|Twenty soldiers are alive in Ruperlan’s cells. He weeps for his lost family while planning more sacrifices. The law lets a noble execute a proven serial killer; Lloyd gives the order and turns away.|Do tears bring back the people you killed?|Javier:On Lord Lloyd’s order, I carry out the law.
seal ice|A roof of roots|Insulate the store and fill the moulds|Lloyd carries a weak soldier’s load home. The store gets its insulation, a lime-clay skin, an earth mound and a thorny grass roof. Then Lloyd draws the heat out of water with his circles.|I’m making ice with my heart.|Javier:He went into that cave with only me, to save you.
friends orcs|Friend of the orcs|Show the tribe its cold store|By dawn every mould is ice. Akush calls Lloyd a true friend, the System unlocks the orcs as a race, and a hundred and twenty orcs follow him home to teach humans to exercise.|Keep the door shut all summer.|Javier:They believe they are going to Frontera to coach your people.
creditors manor|Two visitors, one mine|Hear the lenders out and counter|Shylo and Mitrosh come with the baron’s leave this time and want the mine for three months’ interest. Lloyd asks for partial payments, then calls in Arosh with a Kargas fang: a blood alliance.|Has anyone offered you something to drink?|Javier:They have both picked the chairs nearest the door.
terms court|A shrinking principal|Have the lenders sign two clauses|Partial repayments, and interest that falls with the debt. The lenders sign in front of Arosh. The orcs mine in four teams named for muscle groups, and eat enough to empty the stores by the year after next.|A hundred and twenty miners!|Javier:And a hundred and twenty appetites.
bog marez|The land beneath the water|Survey Marez with the baron|More mouths need more farmland. The baron wades into the Marez Swamp beside Lloyd, carrying boiled eggs and honeyed tomatoes. Twenty days of surveys and a mud model unlock a new design option.|Father, your boots are full of swamp.|Javier:Levee drainage again, my lord? …Zzz.
drawing yard|The third draw|Rehearse in Simulation Mode, then draw|Simulation Mode turns the design space into a terrain editor. After five days of planning Lloyd spends 100 RP at night and summons Hamang, a pink baby hippo that fits in two palms.|Please don’t be another hamster.|Javier:I see a man conducting thin air.
hamang marez|An impressive drink|Let Hamang drink at Marez|Hamang eats no seeds, has no giant form, and the draw works once a day. Then it drinks: the waterline races back and the hippo swells into a water balloon fifty metres wide.|Drink as much as you like.|Javier:Where did that corner of the swamp go?
drain ditch|Where the swamp went|Sink the sand drains and roll the peat|Javier’s sword punches holes ten metres deep, Sir Bayern’s team plants hollow bamboo, and Ppodong fills and rolls while Hamang drinks through the straws. Three months later Marez is dry.|Pairs, a break every hour, salted water.|Javier:The hamster is rolling over my holes again.
boundary farm|A dispute over dry land|Check the sunken peat and walk the old border|The drained peat has sunk, so Lloyd orders a waterwheel and screw pumps. Then Viscount Lione Lacona rides up in person with about twenty knights and claims the south half of the new farmland.|Shall I explain why your claim is worth nothing?|Javier:Mind your tone. This is the baron’s eldest son.
migration farm|An onion for the viscount|Post the settlement policy and open the register|Article 321 gives reclaimed wasteland to whoever developed it, once it has given a harvest. Javier’s secret onion is that harvest. The settlement policy follows, and the onion hits the viscount’s wall.|You have just witnessed the first harvest.|Javier:I will see you safely to your border.
ceremony marez|A field fit for a ceremony|Start the pumps and sign up the settlers|Lacona reads the small print and sends for his dye workshops. In Frontera it rains on cue: the waterwheel turns, six screw pumps lift the water away, and every tenant signs with a thumbprint.|Then your thumb will do. Press here.|Javier:Not a puddle after that downpour.
plans manor|A plan in the air|Test the 3D floor-plan display|The System rewards Marez: surveying and design reach Intermediate Lv. 3, a 3D display only Lloyd can see, and 206 RP. The servants welcome him home. By morning everyone has a headache.|Do you see anything at the tip of my finger?|Javier:I see your finger. It is not a handsome finger.
river radona|The animals knew first|Trace the headaches to the river|The whole estate has headaches, and a shepherd boy’s sheep will not drink. Lacona is dumping waste from its Radona fruit dye into the Prona, upstream. Sir Curno admits it: half of Marez, or more poison.|This is Viscount Lacona’s doing.|Javier:My lord, please do not taste the river.
ultimatum court|Land for clean water|Post the proclamation and call for workers|Lloyd throws Sir Curno out, proposes an aqueduct with Hamang as a stopgap, and asks his father for a proclamation. The baron’s words move the estate, and most of its able-bodied people volunteer.|I did not ask for an army.|Javier:Half the estate is at the gate with shovels.
reservoir cistern|Water for today|Build the reservoir and fill it with Hamang|Humans and orcs dig and line a reservoir in half a day, and Hamang fills it. Only Lloyd can command Hamang, so it is a stopgap. Next day he surveys Lake Capua and the gorge in the way.|An aqueduct. On arches, the Roman way.|Javier:That gorge is eighty metres across.
span arches|An arch over the gap|Survey the gorge and test the arches|Lloyd says his knowledge comes from Korea University, in his dreams. Javier’s affinity drops a point and costs no RP. Days of surveys and simulated landslides finish the design of the continent’s first aqueduct.|This will work.|Javier:Where did you learn all this?
flow filter|The first clear cup|Open the line and taste the water|Twelve teams of humans and orcs lay giant bamboo pipe bound with Bangul’s steel rings, and Javier splits limestone for three tiers of arches. Two months later the water arrives without a leak.|Time to go and collect payment.|Javier:Payment? Collect what, exactly?
devil lacona|The devil’s contract|Walk into Lacona unannounced|Lloyd leaves Sir Bayern to finish up and walks to Lacona with Javier. The viscount lets them straight in. Lloyd asks after his dye workshops, and the viscount realises who caused his trouble. To be continued.|Your dye workshops have been struggling, haven’t they?|Javier:He let us in without an appointment. I do not like it.
`.trim().split('\n')
const plans = {
 safety:['Check the helmets','Split the work groups'],
 briefing:['Hand the site to Sir Bayern','Teach the craftsmen the floor'],
 drill:['Run to the far post','Touch the return post','Report to Javier'],
 circle:['Find the flaw in the technique','Draw the circle in the dirt'],
 letters:['Uncover the letters','Show the magical seal'],
 grade:['Appraise the town centre','Lay out the plan lines'],
 trapped:['Check the air pocket','Clear a breathing space'],
 double:['Find the open passage','Break through the collapse'],
 arash:['Inspect the blue nails','Bring cold water'],
 quarry:['Survey the granite','Paint the blast marks','Break up the outcrop'],
 footing:['Level the foundation','Seat the first course','Raise the granite walls'],
 traps:['Sense the hidden circle','Smash the arrow slots'],
 asleep:['Find the gas vents','Look for a way out'],
 seal:['Pack the insulation','Seed the grass roof','Fill the moulds'],
 ice_contract:['List the old exercise gear as payment','Sign the ice store contract'],
 terms:['Record partial payments','Tie interest to the balance'],
 bog:['Survey the water table','Take a core sample'],
 hamang:['Mark the shoreline','Ask Hamang to drink'],
 drain:['Mark the drain holes','Plant the bamboo drains','Roll the peat flat'],
 boundary:['Measure the settlement','Walk the old border'],
 migration:['Post the settlement policy','Open the register'],
 ceremony:['Start the waterwheel','Check the field moisture'],
 river:['Ask about the animals','Follow the Prona upstream'],
 reservoir:['Dig the holding basin','Line the pit with stone','Collect water with Hamang at Lake Capua','Fill the reservoir'],
 span:['Scan the gorge bedrock','Project the piers','Test the arches'],
 flow:['Open the intake gate','Flush the settling tanks','Taste the first cup']
}
const actions = {circle:'ES',grade:'ES',trapped:'EA',double:'EA',quarry:'ESA',footing:'ASS',traps:'EA',asleep:'ES',seal:'ASS',bog:'EA',drain:'EAS',boundary:'ES',river:'ES',reservoir:'ASS',span:'ESS'}
const existing = new Set(['contract','ondol','avenue','shield'])
const cast = [
 ['Lloyd Frontera','Kim Suho, a civil engineering student from Seoul, fell asleep over a novel and woke as the baron’s wastrel heir.'],
 ['Javier Asrahan','The novel’s hero and Lloyd’s guard: a silver-haired swordsman one step from Sword Master who has barely slept in three years.'],
 ['Baron Arcos Frontera','Lloyd’s kind, tired father. A swindler took his fortune; in the novel he gives up within a year.'],
 ['Baroness Marbella Frontera','Lloyd’s dignified mother, who has stopped expecting anything of her son.'],
 ['The tavern owner and his mother','The first client, and the frail old woman he looks after alone. She is the first to lie on a warm floor.'],
 ['Sir Bayern','A steady, loyal knight of average talent who runs the soldiers on Lloyd’s building sites.'],
 ['Sir Ulrich','The weakest knight, who calls the building work beneath his honour and meets the shovel.'],
 ['Sir Neumann and Tordes','The senior knight who sold the family’s secrets, and the swindler he sold them to.'],
 ['Ppodong','A hamster from the first draw. A red sunflower seed makes him ten metres tall: excavator, roller and dump truck.'],
 ['Bangul','A small, plump rattlesnake with a bell on her tail. She eats earth and turns it into steel.'],
 ['Arosh and Chief Akush','A young warrior of the Iron Sand orc tribe and his father, its chief. Muscle loss is their gravest fear.'],
 ['Ruperlan','The dark sorcerer of Flogia Gorge, who takes the living for his experiments.'],
 ['Shylo and Mitrosh','The two loan sharks who hold the family’s debt and want the mine.'],
 ['Hamang','A pink baby hippo that fits in two palms. It swells like a water balloon when it drinks.'],
 ['Viscount Lione Lacona','The goat-bearded neighbour to the south who wants half of the reclaimed Marez land.'],
 ['Sir Curno','Lacona’s short, solid senior knight, who delivers his lord’s threat.']
]
const impacts = {contract:'THE BILL',orders:'FREE FIREWOOD',summon:'FIRST DRAW',safety:'SAFETY FIRST',sleep:'… zzz',mouse:'ONE MOUSE',fuel:'SECOND DRAW',double:'×2',protein:'MUSCLE LOSS',ice_contract:'GOLD',quarry:'UNLIMITED',asleep:'NOT SLEEPY',friends:'120',drawing:'THIRD DRAW',migration:'SPLAT',devil:'TO BE CONTINUED'}
const line = text => text.startsWith('Javier:') ? {s:'Javier',t:text.slice(7)} : {s:'Lloyd',t:text}
const quests = rows.map((row,i)=>{
 const [key,title,objective,recap,left,right] = row.split('|')
 const [id,at] = key.split(' ')
 if(!places[at] || !right) throw Error(key)
 const chapter = i+1
 const q = {id,at,title,objective,recap,cue:chapter,source_chapter:chapter,type:'reach',radius:4,
  intro:[],outro:[{s:'Narrator',t:recap},line(left),line(right)],outro_scene:'ambient',outro_with:'none',
  card:[1,7,14,18,23,29,35,41,47,51,56].includes(chapter)}
 if (i===0) q.intro=[{s:'Lloyd (thought)',t:'Last night I was Suho Kim. Today my furniture has seizure notices and my body belongs to Lloyd Frontera.'}]
 if(impacts[id]) for (const [k,l] of q.outro.slice(1).entries()) l.cut={id:'novel_'+id,pose:l.s==='Javier'?(id==='sleep'?'sleep':'deadpan'):(id==='mouse'?'giant':id==='fuel'?'snake':'grin'),impact:k?impacts[id]:''}
 if(existing.has(id)||plans[id]) q.type='project'
 if(plans[id]) q.plan=plans[id].map((label,k)=>{
   if(id==='reservoir' && k===2) return ['stake',label,places.capua.at.map((v,j)=>v-places.cistern.at[j]),1,'Take the track past the aqueduct crossing to Lake Capua.']
   const action=({E:'skill',A:'attack',S:'stake'})[actions[id]?.[k]||'S']
   const x=(k-(plans[id].length-1)/2)*(id==='drill'?11:3)
   const repeat=action==='attack'||['Project the piers','Test the arches','Seat the first course'].includes(label)
   // The circuit ends where it began: reporting to Javier is beside the return post, not past it.
   if(id==='drill' && k===2) return [action,label,[0,3],1,objective]
   return [action,label,repeat?[[x,-1.6],[x,0],[x,1.6]]:[x,0],repeat?3:1,objective]
 })
 if(id==='scan') Object.assign(q,{type:'collect',target:'coal',count:3,pickups:[{kind:'coal',spots:[[296,-71],[300,-74],[305,-71]]}]})
 if(id==='duel'||id==='queen'){
   const duel=id==='duel'
   const target=duel?'newman':'wild_ant',count=duel?1:3
   Object.assign(q,{type:'kill',target,count,spawns:[{enemy:target,at,count,offset:[duel?-2:-9,0],spread:duel?0:2}]})
 }
 if(['sleep','summon','drawing'].includes(id))q.hour=21
 if(['safety','drill','hamang'].includes(id))q.hour=8
 if(['ondol','circle','escape','drawing','flow','devil'].includes(id))q.reward={flag:({circle:'asrahan_core',escape:'mine_rescue',devil:'novel_56'})[id]||id}
 return q
})
if(quests.length!==56||new Set(quests.map(q=>q.id)).size!==56)throw Error('Expected 56 distinct chapters')

// --- Full scenes (story-src/novel/scenes-*.mjs) ------------------------------
const scenes = {}
for (const f of ['scenes-01-12','scenes-13-14','scenes-15-28','scenes-29-42','scenes-43-56'])
  Object.assign(scenes, (await import(new URL('./novel/'+f+'.mjs', import.meta.url))).default)
for (const q of quests) {
  const sc = scenes[q.id]
  if (!sc) continue
  for (const k of ['intro','outro','quips','work','react','intro_scene','intro_with','outro_with','play']) if (sc[k]) q[k] = sc[k]
  // Extra steps after a shared job's own (scripts/sim/estate.gd plan()): [action,label,[x,z],count,hint].
  if (sc.plan_extra) q.plan_extra = sc.plan_extra.map(([a,l,at,n,h]) => [a,l,at,n??1,h??q.objective])
  if (sc.after) q.after = sc.after
  // A full scene is spoken by whoever is standing there, not as subtitles.
  if (sc.outro) { delete q.outro_scene; if (!sc.outro_with) delete q.outro_with }
  if (sc.plan && !q.plan && !existing.has(q.id)) {
    const n = sc.plan.length
    q.type = 'project'
    q.pause = 2
    q.plan = sc.plan.map(([action,label,at,count],k) => {
      const x = (k-(n-1)/2)*3
      // The manor hall has furniture either side: work steps line up down its middle.
      const spot = q.at === 'manor' ? [0, (k-(n-1)/2)*2.5] : [x,0]
      return [action, label, at ?? spot, count ?? 1, q.objective]
    })
  }
  if (sc.floor) q.floor = sc.floor
}
// The opening chapters are played, not read (scenes-01-12.mjs). Keep it so.
const terse = (await import(new URL('./novel/scenes-01-12.mjs', import.meta.url))).default
for (const [id, sc] of Object.entries(terse)) {
  const own = quests.find(q => q.id === id)
  if (own && !sc.intro_with && !own.intro_scene) own.intro_scene = 'place'
  if (own && (!sc.outro_with || sc.outro_with === 'none')) Object.assign(own, {outro_scene:'wait', outro_with:'none'})   // played on the spot; the camera brings whoever is missing
  if (own?.plan) own.pause = 2                                             // no standing about between two steps
  for (const part of ['intro','outro','after']) if ((sc[part]??[]).length > 9) throw Error(`${id} ${part}: ${sc[part].length} lines in one go`)
  const lines = [...(sc.intro??[]), ...(sc.outro??[]), ...(sc.quips??[]), ...(sc.after??[]), ...(sc.work??[]).flat(), ...Object.values(sc.react??{}).flat()]
  for (const l of lines) {
    if (l.t.length > 90) throw Error(`${id}: ${l.t.length} letters: ${l.t}`)
    if (l.s === 'Narrator' && l.t !== '{sales}' && l.t.split(' ').length > 4) throw Error(`${id}: nobody narrates: ${l.t}`)
  }
}
for (const q of quests) if (q.work && q.plan && q.work.length > q.plan.length && !existing.has(q.id)) q.work = q.work.slice(0, q.plan.length)

// The four jobs shared with the other campaign keep their steps (scripts/sim/estate.gd
// PLANS: same actions, counts and places) but are worded as the book does them.
const planLabels = {
 contract:[['Catch the tavern owner and get his signature','He runs faster than he looks. Stay on him.']],
 ondol:[
  ['Design the heated floor','The test pit was wet. Choose a dry base to keep heat in.'],
  ['Dig the gudeul channels','Swing the shovel along the marks. Follow the chalk from one channel to the next.'],
  ['Fetch Javier’s roof panels','He split the red pine with an axe. A saw would have ruined the grain.'],
  ['Lay a flat stone over the flues','Thick stones by the firebox, thin ones at the far end, yellow clay over the top.'],
  ['Light a small fire to dry the clay','Clay the gaps, then a small fire to dry the floor. The real test comes after dinner.']],
 avenue:[
  ['Survey the road line','Check the trench line and the grade against the blueprint.'],
  ['Call Ppodong to dig the trench','Thirteen metres wide, a metre and a half deep. Then he rolls it flat.'],
  ['Lay the layers and the paving','Sand, gravel, stones and pebbles in layers, then flat paving fitted like a puzzle.'],
  ['Inspect the gutters','Half a metre wide on both sides. The crowned road sheds the rain into them.']],
 shield:[
  ['Scan five metres ahead','Groundwater, gas pockets and hollows. Three scans a day at least.'],
  ['Send Bangul to eat the face','She eats the earth inside the shield and leaves red-hot rebar behind.'],
  ['Have Javier cut the rebar','Hot rebar, cut to length with a longsword before it cools.'],
  ['Fit the panels and check the air pipe','Rebar panels behind the shield, braces tight, and nobody steps on the air pipe.']],
}
for (const q of quests) if (planLabels[q.id]) q.plan_labels = planLabels[q.id]

// The prologue in Seoul, before chapter 1, and Javier's entrance after it.
const seoul = scenes.seoul
for (const id of ['trash','fix','javier']) seoul.react[id] = [...seoul.react[id], ...seoul.after]
const prologue = {id:'seoul', at:'manor', title:seoul.title, objective:'Read one more chapter', recap:'Kim Suho, an engineering student in Seoul, reads the end of a fantasy novel and falls asleep.',
  cue:0, source_chapter:0, type:'reach', radius:999, intro:seoul.intro, outro:seoul.outro, react:seoul.react,
  intro_scene:'cutscene', outro_scene:'cutscene', card:false}
const road = quests[0]
const meet = {id:'hall', at:'manor', title:'Lloyd’s mother', objective:'Take a walk outside the mansion',
  recap:'Baroness Marbella sees only her drunken son. She does not notice that someone else is looking out of his eyes.', cue:1, source_chapter:1,
  type:'reach', radius:4, intro:[], outro:scenes.hall.outro, outro_with:'baroness'}

const person=(name,model,appears,t,tint={})=>({name,model:'res://assets/models/citizens/'+model+'.glb',height:model==='javier'?1.92:1.76,greet:'Talk',tint,line:{s:name,t},appears})
const people={
 baroness:person('Baroness','townsfolk',[{from:'road',at:'manor',offset:[4,1]},{from:'ceremony',at:'marez',offset:[4,1]},{from:'plans',at:'manor',offset:[4,1]}],'When did he start staying up to do the accounts?',{Tunic:'=#846589'}),
 foreman:person('Sir Bayern','citizen_human',[{from:'briefing',at:'yard',offset:[-4,3]},{from:'avenue',at:'east',offset:[-3,2]},{from:'shield',at:'seam',offset:[-4,3]},{from:'escape',at:'gate',offset:[-3,2]},{from:'footing',at:'ice',offset:[-3,2]},{from:'drain',at:'marez',offset:[-3,2]},{from:'flow',at:'filter',offset:[-3,2]}],'Count the men before you count the tools.',{Tunic:'=#a67141'}),
 lender:person('Creditor','citizen_human',[{from:'creditors',at:'court',offset:[4,2]}],'We were expecting a signature. He brought a ledger.',{Tunic:'=#344344'}),

 javier:person('Javier','javier',[{from:'seoul',at:'manor',offset:[-11.6,4.0],y:9.6},...quests.filter(q=>q.id!=='road').map(q=>({from:q.id,at:q.at,offset:[2,1]})),{from:'hall',at:'manor',offset:[2,1]}],'Shall I bring my sword or your measuring stick?'),
 publican:person('Publican','citizen_human',[{from:'contract',at:'pub',offset:[-3,-2]}],'Pay first. Sit down second.',{Tunic:'=#784532'}),
 baron:person('Baron','citizen_human',[{from:'road',at:'manor',offset:[-3,1]},{from:'letters',at:'court',offset:[-2,2]},{from:'route',at:'manor',offset:[-3,1]},{from:'ceremony',at:'marez',offset:[-3,1]},{from:'plans',at:'manor',offset:[-3,1]}],'Show me how the figures add up, son.',{Tunic:'=#523669',Hair:'=#a9a4a1'})
}
// Lloyd's ledger (story-src/novel/jobs.mjs): townspeople with small jobs between chapters.
const jobs=(await import(new URL('./novel/jobs.mjs', import.meta.url))).default
const qids=[prologue.id,...quests.map(q=>q.id)]
for(const j of jobs){
 for(const k of ['from','until']) if(j[k] && !qids.includes(j[k]) && j[k]!=='hall') throw Error('job '+j.id+': no quest '+j[k])
 if(!places[j.home[0]]) throw Error('job '+j.id+': no place '+j.home[0])
 for(const st of j.steps) if(!places[st[2][0]]) throw Error('job '+j.id+': no place '+st[2][0])
 if(j.work && j.work.length!==j.steps.length) throw Error('job '+j.id+': one work entry per step')
 // A new townsperson stands at home from the chapter after the one that opens the job.
 const after=qids[qids.indexOf(j.from)+1]
 if(!people[j.client]) people[j.client]=person(j.name,j.model,[{from:after,at:j.home[0],offset:j.home[1]}],j.waiting.t)
 else people[j.client].appears.push({from:after,at:j.home[0],offset:j.home[1]})
}
// Javier walks with Lloyd once he leaves the mansion (scripts/npc/npc.gd, walking with Lloyd).
people.javier.escort_from='contract'
// The last entry that has begun wins (scripts/npc/npc_director.gd), so keep each list in story order.
const order=Object.fromEntries(qids.map((id,i)=>[id,i<2?i:i+(id==='road'?0:1)]))
order.hall=2
for(const n of Object.values(people)) n.appears.sort((a,b)=>(order[a.from]??0)-(order[b.from]??0))
// A chapter's own scene is played where the chapter is. Someone who speaks in it but would
// otherwise be standing elsewhere (the baron at the manor while the scene is at the mine gate)
// comes to the chapter's place for it, and goes back afterwards.
{
 const all=[prologue,road,meet,...quests.slice(1)]
 const byOrder=all.slice().sort((a,b)=>order[a.id]-order[b.id])
 const pos=k=>places[k]?.at
 const chosen=(n,i)=>{let c=null;for(const e of n.appears) if(order[e.from]<=i) c=e;return c}
 for(const [id,n] of Object.entries(people)){
  if(id==='javier'||jobs.some(j=>j.client===id&&j.name)) continue
  const add=[]
  for(const q of byOrder){
   const i=order[q.id]
   const c=chosen(n,i)
   if(!c||c.y!==undefined||!pos(q.at)||!pos(c.at)) continue
   const [ax,az]=pos(q.at),[bx,bz]=pos(c.at)
   if(Math.hypot(ax-bx,az-bz)<30) continue
   let comes=false
   for(const part of ['intro','outro']){
    const L=q[part]||[]
    const k=L.findIndex(l=>l.s===n.name)
    if(k<0||q[part+'_with']) continue
    // The book moves to the mansion for this part (dinner, breakfast, the study): it plays as a
    // cut-away wherever Lloyd is, rather than sending him home for it.
    const before=L.slice(0,k).filter(l=>l.s==='Narrator').map(l=>l.t).join(' ')+' '+L[k].t
    if(/mansion|dinner|breakfast|study|flower beds/i.test(before)) q[part+'_with']='none'
    else comes=true
   }
   if(!comes) continue
   add.push({from:q.id,at:q.at,offset:[-3,2],for_scene:true})
   const next=byOrder[byOrder.indexOf(q)+1]
   if(next && !n.appears.some(e=>e.from===next.id)) add.push({...c,from:next.id})
  }
  n.appears.push(...add)
  n.appears.sort((a,b)=>(order[a.from]??0)-(order[b.from]??0))
 }
}
const data={title:TITLE,jobs,start:{place:'manor',offset:[-12.8,5.0],hour:8,y:9.6},setpieces:{},skills:SKILLS,
 enemies:{...ENEMIES,newman:{...ENEMIES.newman,name:'Sir Neumann'},wild_ant:{...ENEMIES.wild_ant,name:'Beast ant'}},
 collectibles:COLLECTIBLES,kill_resources:{},resource_nodes:{},roamers:[],resources:{},kingdom:{name:'Frontera Estate',place:'manor'},villages:{},buildings:{},
 speakers:{Suho:'#e8e2d4','Suho (thought)':'#c9c2b4',Maid:'#e6c7b0',Baroness:'#e7b8d0',Ppodong:'#f0c48a',Bangul:'#e89ab0',Hamang:'#f2a5b8',Ruperlan:'#b59ad6','Viscount Lacona':'#d6a66a',Lloyd:'#ffcd86','Lloyd (thought)':'#ffcd86',Javier:'#b5d6ff',Narrator:'#d8d8e0',System:'#9cecff',Baron:'#ebc38b',Publican:'#cfa872','Goodwife Marta':'#d8b9a0','Tomas the cooper':'#c7a982','Carter Hob':'#b9ab8c','Ida the chandler':'#d3b5c4','Sister Amabel':'#c9c4e0','Settler Jonn':'#b6c29b',
  'Publican’s mother':'#d9bfa6',Servant:'#c8bfb0',Villager:'#c2c8b4',Worker:'#b9b3a3',Craftsman:'#c9b08f','Shepherd boy':'#bcd1a8',Woodcutter:'#b3a487',
  Child:'#e3d3a6',Blacksmith:'#c79a7a',Soldier:'#a9b4bf',Physician:'#a8c9bd',Creditor:'#a7a29a',Administrator:'#b8b2c8',
  'Sir Bayern':'#c9a57d','Sir Ulrich':'#b7a08a','Sir Neumann':'#b08f8f','Sir Curno':'#9fa9b8',
  Arosh:'#a9c98f','Chief Akush':'#93b582',Orc:'#a3b894',Shylo:'#b4b8a2',Mitrosh:'#c4ab8e'},
 cast,next:[],npcs:people,chapters:[{id:'novel_0',title:prologue.title,subtitle:'Novel • Prologue',quests:[prologue]},
  ...quests.map(q=>({id:'novel_'+q.cue,title:q.title,subtitle:'Novel • Chapter '+q.cue+' / 56',quests:q===road?[q,meet]:[q]}))]}
writeFileSync(new URL('../data/story/novel.json',import.meta.url),JSON.stringify(data))
console.log(quests.length,'chapters',quests.filter(q=>q.plan||existing.has(q.id)).length,'projects')
