// One row per local chapter, in reading order. The short exchanges are game
// dialogue. The reader opens the original files separately from the game pack.
import {readFileSync,writeFileSync} from 'node:fs'
import {SKILLS,ENEMIES,COLLECTIBLES,TITLE} from './story.mjs'
const read = path => JSON.parse(readFileSync(new URL(path,import.meta.url)))
const places = read('../data/world/meta.json').places
const rows = `
road manor|The red notices|Inspect the seizure notices in Lloyd’s room|Suho Kim wakes as the doomed heir in the novel he read. Javier is real. So is the debt.|I know how this story ends.|Javier:Then do try to arrive sober.
contract pub|A debt in broken chairs|Settle the damage at the tavern|The publican’s wife suffers in the cold. Lloyd offers to build her a heated room against his tab.|Put down the price of every chair.|Javier:We may need another sheet.
ondol pub|Three days underfoot|Build the ondol demonstration room|Heat from the firebox travels under the stone floor. Javier sees Lloyd keep a promise.|Would you get up and test the other end?|Javier:In a minute.
orders lane|Five bundles free|Open the model room to customers|The neighbours queue for the warmth. The firewood promotion turns curiosity into orders.|You have to leave the floor to place an order.|Javier:That explains the queue.
warrant manor|An investment in trust|Secure permission to run the work|Better relationships earn RP. Suho’s engineering education gives him skills worth buying.|I shall improve my relationship with you.|Javier:I preferred it when you threatened me.
summon yard|A very small workforce|Try the first random draw after dark|Ppodong grows with a red sunflower seed and shrinks with a blue one. The corps needs training.|Who’s a good little excavator?|Javier:He’s eaten the wheelbarrow.
safety drillField|Helmets first|Organise the safety drill|Ulrich mistreats a worker. Lloyd interrupts the briefing with the flat of his shovel.|What did I say about protecting your head?|Javier:Sir Ulrich appears to have protected his helmet.
briefing yard|The price of discipline|Face the knights after Ulrich falls|Lloyd puts the men back to work. The officers object to a lord’s son striking a knight.|The next demonstration concerns heat distribution.|Javier:Someone fetch Sir Ulrich’s teeth first.
challenge court|Equal footing|Answer Sir Neumann’s challenge|A duel removes the protection of rank. Lloyd needs sword training and knows Javier’s secret.|I need a teacher. You need a decent night’s sleep.|Javier:Those problems have nothing in common.
sleep manor|A lecture before bed|Try a civil engineering lecture on Javier|The knight’s chronic insomnia loses to a remarkably dull lecture.|Chapter one. Soil mechanics.|Javier:Please… start again. I missed everything after soil.
drill yard|One more lap|Finish Javier’s conditioning circuit|Javier expects a quitter. Lloyd remembers what it cost to work through exhaustion in Korea.|How many laps did you say?|Javier:One more. You’ve been asking since dawn.
lesson court|The improbable pupil|Review the duel and the mana heart|The baron’s faith grows. Lloyd remembers the training method Javier has yet to invent.|I may know something about your future technique.|Javier:You regularly forget where you left your boots.
circle yard|Outside the heart|Test a separate orbit for external mana|Javier tests Lloyd’s suggestion. An external circle works without overloading the heart.|Apparently you explained it in your sleep.|Javier:Then apparently I owe myself tuition.
stance yard|The fourth weapon|Take the field against Neumann|The spectators expect a sword fight. Lloyd plants the blade of a shovel instead.|I brought something with a longer warranty.|Javier:And a considerably shorter pedigree.
duel yard|Bayonet drill|Disarm Sir Neumann with the shovel|Old military drills and the new circle help Lloyd get inside a swordsman’s guard.|All those mornings in uniform…|Javier:Is this what your people call gardening?
letters court|Inside the wall|Present the letters to the baron|Ppodong’s search exposes Neumann’s deal with Tordes, the swindler who ruined the family.|I would like to call my witness.|Javier:Your witness is chewing the evidence.
mouse yard|A merciful sentence|Let the court weigh the punishment|Lloyd offers a test of repentance involving a mouse. Nobody asks how large it is.|You agree that a mouse would be harmless?|Javier:My lord, put the red seed down.
route east|Where Rome began|Trace a route through the eastern gate|Ppodong’s verdict settles the duel. Lloyd turns the corps toward a road and a new source of fuel.|All roads lead to Rome.|Javier:Not this one. I checked.
grade works|The surveyor’s bargain|Survey grades and compare land values|Intermediate surveying and land valuation reveal how cheaply the road can reach the mountain.|It’s nearly worthless.|Javier:I recognise that smile. You want all of it.
avenue works|The road to black stone|Lay the road with the engineering corps|Ppodong clears the route. At the end stands a sign reserving the bitumen deposit.|This was excellent exercise for the men.|Javier:They’ve asked me to exercise you next.
fuel mine|The second draw|Inspect the fuel concession|Hundreds of hot floors will need fuel. Lloyd draws a creature to tunnel through the mountain.|Our customers will keep coming back.|Javier:Winter. Your most loyal employee.
bangul gate|An appetite for earth|Test Bangul at the mine gate|Bangul eats soil. A moving shield will protect the crew as the tunnel advances.|Do you think she’ll eat the entire mountain?|Javier:Ask her after breakfast.
shield seam|Behind the shield|Advance the shield and line the tunnel|The crews change shifts inside the shield. Bangul bites through to an unexpected cavity.|The best tunnel is a boring tunnel.|Javier:In that case I recommend another lecture.
scan seam|Something bites back|Sample the breached seam|Beast ants swarm the face. The crew retreats while Lloyd searches for a way to stop them.|I was expecting coal.|Javier:The coal appears to be expecting us.
queen nest|The last torch|Cover the evacuation through the ant galleries|Javier holds the swarm back. The blast kills the ants and seals the escape route.|That was the exit.|Javier:I had grown rather fond of it.
trapped seam|The air runs thin|Find a pocket of air in the rubble|Javier is hurt and Bangul is unconscious. With little air left, Lloyd opens the skill menu.|Wake her up. Be gentle.|Javier:You just suggested slapping her.
double mine|Two circles|Excavate toward Ppodong’s signal|A second mana circle powers Lloyd’s desperate digging. A round head breaks through from outside.|What beautiful whiskers.|Javier:I shall tell your rescuer you said so.
escape manor|The longest sleep|Return to the baroness after the rescue|The household keeps vigil over Lloyd. Surviving the collapse earns an unexpected reward.|How long was I out?|Javier:Long enough for me to consider reading the textbook myself.
return mine|A miner shortage|Investigate a stranger at the reopened mine|Javier explains his own recovery. Blue nails on an unconscious orc give Lloyd an idea.|We need miners. Here’s a man who came looking for ants.|Javier:He is unconscious. Do let him negotiate.
arash gate|The coming-of-age hunt|Help Arosh account for the dead ants|Arosh came to hunt beast ants for his rite of passage. The destroyed colony changes the reckoning.|How many ants make a good coming-of-age hunt?|Javier:He’s going to claim the entire colony, isn’t he?
protein orcs|What spoils a workout|Ask Chief Akush about lost provisions|Meat rots before the tribe can eat it. Sickness means missed training. That is the real emergency.|You could lose muscle.|Javier:You’ve frightened an entire village.
ice_contract orcs|Payment by weight|Sign the icehouse agreement|The tribe promises recognition and its old exercise equipment in exchange for cold storage.|We’ll take the old weights as payment.|Javier:Those weights are made of gold.
quarry quarry|The knight and the quarry|Cut stone with Javier’s confined blast|Lloyd stakes unlimited bedtime lectures on Javier’s ability to blast rock precisely.|If it fails you can have a lullaby every night.|Javier:An unusually attractive failure.
footing ice|Living cranes|Level the floor and seat the stone courses|The orcs refuse inefficient lifting technique. Construction becomes a competition in proper form.|Lift with your legs!|Javier:They’ve appointed a coach to correct your posture.
missing flog|The missing party|Follow the injured party’s trail to Flogia Gorge|A curse wound and missing workers lead to the cave Lloyd remembers from the novel.|I know who lives in there.|Javier:And yet you’re walking toward it.
traps cave|A very careful entrance|Detect the trap array and break its anchors|Javier detects the magic circles. Lloyd dismantles the defences that Ruperlan spent years building.|How long did that last trap take him to make?|Javier:Considerably longer than it took you to ruin it.
asleep cave|A terrible choice of gas|Release the steel barrier|Asonia fills the chamber. The sorcerer has picked the worst possible target for a sleeping spell.|Should I start the lecture?|Javier:Absolutely not. This gas I can handle.
reckoning flog|The limits of repentance|Recover the captives and confront the sorcerer|Ruperlan invokes his lost family to excuse the deaths he caused. Javier carries out Lloyd’s judgment.|He wanted his family back. So did all those people.|Javier:I’ll see the survivors home.
seal ice|A roof of roots|Seal the chamber and freeze the first moulds|Lime and clay keep out moisture. A planted roof shades the store while the circles draw heat from water.|I’m making ice with my heart.|Javier:I suspected it could do that.
friends orcs|Friend of the orcs|Pass Akush’s cold-storage inspection|The store works. Akush recognises Lloyd. A hundred and twenty volunteers line up for the mines.|You told them mining was a workout?|Javier:They want to know how much the membership costs.
creditors manor|Two visitors, one mine|Refuse Shylo and Mitrosh’s offer|The lenders want the mine for a short reprieve. Arosh’s arrival changes the balance of the meeting.|Please take a seat.|Javier:They’ve both selected the one nearest the door.
terms court|A shrinking principal|Negotiate partial payments and falling interest|The creditors concede. Feeding the new workers now threatens the estate’s food supply.|A hundred and twenty miners!|Javier:And a hundred and twenty breakfasts. So far.
bog marez|The land beneath the water|Survey the sodden soil south of town|Floodwater collects in Marez. Removing surface water alone will leave saturated ground.|There’s a farm under here.|Javier:It just swallowed your boot.
drawing yard|The third draw|Return to the training ground for a water specialist|Lloyd needs water control. His third summon is a tiny pink hippo named Hamang.|I ordered a pump.|Javier:It’s looking up at you. Apologise.
hamang marez|An impressive drink|Measure Hamang’s capacity at Marez|Hamang can remove open water. For the water trapped below, Lloyd sketches vertical drains.|One more sip.|Javier:You said that about a pond ago.
drain ditch|Where the swamp went|Install sand drains and settle the fill|Sand columns give trapped water a way out. The surface sinks as the wet soil consolidates.|The ground’s getting lower.|Javier:I gather that’s a success. You’re still smiling.
boundary farm|A dispute over dry land|Mark the reclaimed boundary for Lacona’s envoy|The neighbouring viscount covets the new acreage. Lloyd explains the difference between water loss and stolen land.|Tell your master we kept the mud.|Javier:Shall I gift-wrap a sample?
migration farm|An onion for the viscount|Post the tenant migration terms|Lloyd’s policy offers tenants a choice. Across the border a perfectly innocent onion pays the price.|Did he receive our announcement?|Javier:His wall received an onion.
ceremony marez|A field fit for a ceremony|Demonstrate the drains to the baron and baroness|The soil holds enough water to grow crops while the surplus drains away. The family sees a future here.|Mother, please don’t cry.|Javier:It may still be the onion.
plans manor|A plan in the air|Examine the floor-plan display|The system rewards the project. Suho remembers being an outsider. A maid brings disturbing news.|I think they actually like me.|Javier:Try to let them finish before you charge them.
river radona|The animals knew first|Inspect the Radona water supply|People have headaches and animals refuse to drink. Upstream textile dyeing has contaminated the river.|Even the cattle noticed before we did.|Javier:They have a better nose for politics.
ultimatum court|Land for clean water|Take the baron’s answer to the volunteers|Lacona wants the new land. The household refuses. Volunteers arrive to build an independent supply.|How many did you tell to come?|Javier:Half as many as came.
reservoir cistern|Water for today|Build a temporary reservoir and send Hamang to Lake Capua|Hamang buys the estate time. A gorge interrupts the route from the permanent source.|A hippo is a fine emergency waterworks.|Javier:But a dreadful permanent employee. She needs naps.
span arches|An arch over the gap|Test the aqueduct alignment and set its piers|Repeated design trials settle the span. A gravity-fed channel will cross the gorge on arches.|Javier:How many bridges have you collapsed today?|Eleven. Luckily, paper is cheaper than stone.
flow filter|The first clear cup|Open the aqueduct and flush the settling tanks|Bangul and the corps finish the route. Clean water arrives without a leak. Lloyd asks who will pay.|Time to collect.|Javier:We have a client? I distinctly remember not having one.
devil lacona|The devil’s contract|Enter Lacona’s audience chamber|Lloyd refuses to settle for construction costs alone. The viscount recognises his visitor. The chapter ends before the bargain.|Javier:You’re walking in without a signed order.|I know. It’s so much easier when they invite you in.
`.trim().split('\n')
const plans = {
 safety:['Check the helmets','Inspect the muster line'],
 briefing:['Set a safe perimeter','Demonstrate the firebox'],
 drill:['Run to the far post','Touch the return post','Report to Javier'],
 circle:['Measure the mana flow','Form a ring outside the heart'],
 letters:['Recover the packet','Break the seal'],
 grade:['Measure the grade','Mark the cheapest alignment'],
 trapped:['Check the air pocket','Clear a breathing space'],
 double:['Locate Ppodong','Break through the collapse'],
 arash:['Inspect the blue nails','Bring cold water'],
 quarry:['Locate the bedding plane','Mark the cut for Javier','Split the exposed seam'],
 footing:['Level the foundation','Seat the first course','Raise the insulated walls'],
 traps:['Find the trigger','Pry out the anchors'],
 asleep:['Find the gas vent','Release the counterweight'],
 seal:['Pack lime and clay','Plant the roof','Freeze the moulds'],
 ice_contract:['List the old exercise equipment as payment','Sign the icehouse agreement'],
 terms:['Record partial payments','Tie interest to the balance'],
 bog:['Survey the water table','Take a core sample'],
 hamang:['Mark the shoreline','Ask Hamang to drink'],
 drain:['Mark three drain lines','Drive the sand columns','Lay the surcharge'],
 boundary:['Measure the settlement','Mark the new boundary'],
 migration:['Post the tenant terms','Open the register'],
 ceremony:['Open the sluice','Check the field moisture'],
 river:['Test the intake','Collect a sample upstream'],
 reservoir:['Dig the holding basin','Seal the banks','Collect water with Hamang at Lake Capua','Fill the reservoir'],
 span:['Measure the span','Set the piers','Close the arches'],
 flow:['Open the sluice','Flush the settling tanks','Taste the first cup']
}
const actions = {circle:'ES',grade:'ES',trapped:'EA',double:'EA',quarry:'ESA',footing:'ASS',traps:'EA',asleep:'ES',seal:'ASS',bog:'EA',drain:'EAS',boundary:'ES',river:'ES',reservoir:'ASS',span:'ESS'}
const existing = new Set(['contract','ondol','avenue','shield'])
const cast = [
 ['Lloyd Frontera','Suho Kim, a civil engineering student, wakes up as the baron’s disreputable heir.'],
 ['Javier Asrahan','The knight in the book Suho read. His insomnia makes an unlikely bargaining chip.'],
 ['Baron and Baroness Frontera','Their estate is under seizure after an investment fraud.'],
 ['The publican','The first client. His wife needs a warm place to rest.'],
 ['Ppodong','A hamster with a very large appetite for sunflower seeds.'],
 ['Sir Ulrich','The knight whose conduct triggers a safety demonstration.'],
 ['Sir Neumann and Tordes','A knight and a swindler connected by secret correspondence.'],
 ['Bangul','Earth eater and tunnel excavator.'],
 ['Arosh and Chief Akush','A young warrior and his father. Meat storage is a matter of athletic survival.'],
 ['Ruperlan','A dark magician operating in Flogia Gorge.'],
 ['Shylo and Mitrosh','The lenders who want the mine.'],
 ['Hamang','The tiny hippo behind the waterworks.'],
 ['Viscount Lacona','The upstream neighbour who wants the reclaimed fields.']
]
const impacts = {contract:'THE BILL',orders:'FREE FIREWOOD',summon:'FIRST DRAW',safety:'SAFETY FIRST',sleep:'… zzz',mouse:'ONE MOUSE',fuel:'SECOND DRAW',double:'×2',protein:'MUSCLE LOSS',ice_contract:'GOLD',quarry:'UNLIMITED',asleep:'… zzz',friends:'120',drawing:'THIRD DRAW',migration:'SPLAT',devil:'TO BE CONTINUED'}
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
   const repeat=action==='attack'||['Set the piers','Close the arches','Seat the first course'].includes(label)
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
for (const f of ['scenes-01','scenes-02-14','scenes-15-28','scenes-29-42','scenes-43-56'])
  Object.assign(scenes, (await import(new URL('./novel/'+f+'.mjs', import.meta.url))).default)
for (const q of quests) {
  const sc = scenes[q.id]
  if (!sc) continue
  for (const k of ['intro','outro','quips','work','react']) if (sc[k]) q[k] = sc[k]
  if (sc.after) q.after = sc.after
  // A full scene is spoken by whoever is standing there, not as subtitles.
  if (sc.outro) { delete q.outro_scene; delete q.outro_with }
  if (sc.plan && !q.plan && !existing.has(q.id)) {
    const n = sc.plan.length
    q.type = 'project'
    q.pause = 2
    q.plan = sc.plan.map(([action,label,at,count],k) => {
      const x = (k-(n-1)/2)*3
      return [action, label, at ?? [x,0], count ?? 1, q.objective]
    })
  }
  if (sc.floor) q.floor = sc.floor
}
for (const q of quests) if (q.work && q.plan && q.work.length > q.plan.length && !existing.has(q.id)) q.work = q.work.slice(0, q.plan.length)

// The prologue in Seoul, before chapter 1, and Javier's entrance after it.
const seoul = scenes.seoul
for (const id of ['trash','fix','javier']) seoul.react[id] = [...seoul.react[id], ...seoul.after]
const prologue = {id:'seoul', at:'manor', title:seoul.title, objective:'Read one more chapter', recap:'Kim Suho, an engineering student in Seoul, reads the end of a fantasy novel and falls asleep.',
  cue:0, source_chapter:0, type:'reach', radius:999, intro:seoul.intro, outro:seoul.outro, react:seoul.react,
  intro_scene:'cutscene', outro_scene:'cutscene', card:false}
const road = quests[0]
road.intro_scene = 'cutscene'
road.outro_scene = 'cutscene'
const meet = {id:'meet', at:'manor', title:'The household knight', objective:'Go downstairs. Javier is waiting',
  recap:'Javier Asrahan, the knight in the book, is real, and he despises Lloyd.', cue:1, source_chapter:1,
  type:'reach', radius:4, intro:[], outro:scenes.road.meet, outro_with:'javier'}

const person=(name,model,appears,t,tint={})=>({name,model:'res://assets/models/citizens/'+model+'.glb',height:model==='javier'?1.92:1.76,greet:'Talk',tint,line:{s:name,t},appears})
const people={
 baroness:person('Baroness','townsfolk',[{from:'road',at:'manor',offset:[4,1]},{from:'ceremony',at:'marez',offset:[4,1]},{from:'plans',at:'manor',offset:[4,1]}],'When did he start staying up to do the accounts?',{Tunic:'=#846589'}),
 foreman:person('Corps foreman','citizen_human',[{from:'safety',at:'yard',offset:[-4,3]},{from:'avenue',at:'east',offset:[-3,2]},{from:'shield',at:'seam',offset:[-4,3]},{from:'escape',at:'gate',offset:[-3,2]},{from:'footing',at:'ice',offset:[-3,2]},{from:'drain',at:'marez',offset:[-3,2]},{from:'flow',at:'filter',offset:[-3,2]}],'Count the men before you count the tools.',{Tunic:'=#a67141'}),
 lender:person('Creditor','citizen_human',[{from:'creditors',at:'court',offset:[4,2]}],'We were expecting a signature. He brought a ledger.',{Tunic:'=#344344'}),

 javier:person('Javier','javier',[...quests.map(q=>({from:q.id,at:q.at,offset:[2,1]})),{from:'meet',at:'manor',offset:[2,1]}],'Shall I bring my sword or your measuring stick?'),
 publican:person('Publican','citizen_human',[{from:'contract',at:'pub',offset:[-3,-2]}],'Pay first. Sit down second.',{Tunic:'=#784532'}),
 baron:person('Baron','citizen_human',[{from:'road',at:'manor',offset:[-3,1]},{from:'letters',at:'court',offset:[-2,2]},{from:'route',at:'manor',offset:[-3,1]},{from:'ceremony',at:'marez',offset:[-3,1]},{from:'plans',at:'manor',offset:[-3,1]}],'Show me how the figures add up, son.',{Tunic:'=#523669',Hair:'=#a9a4a1'})
}
const data={title:TITLE,start:{place:'manor',offset:[-13.4,1],hour:8,y:9.6},setpieces:{},skills:SKILLS,
 enemies:{...ENEMIES,newman:{...ENEMIES.newman,name:'Sir Neumann'},wild_ant:{...ENEMIES.wild_ant,name:'Beast ant'}},
 collectibles:COLLECTIBLES,kill_resources:{},resource_nodes:{},roamers:[],resources:{},kingdom:{name:'Frontera Estate',place:'manor'},villages:{},buildings:{},
 speakers:{Suho:'#e8e2d4','Suho (thought)':'#c9c2b4',Maid:'#e6c7b0',Baroness:'#e7b8d0',Ppodong:'#f0c48a',Bangul:'#e89ab0',Hamang:'#f2a5b8',Ruperlan:'#b59ad6','Viscount Lacona':'#d6a66a',Lloyd:'#ffcd86','Lloyd (thought)':'#ffcd86',Javier:'#b5d6ff',Narrator:'#d8d8e0',System:'#9cecff',Baron:'#ebc38b',Publican:'#cfa872'},
 cast,next:[],npcs:people,chapters:[{id:'novel_0',title:prologue.title,subtitle:'Novel • Prologue',quests:[prologue]},
  ...quests.map(q=>({id:'novel_'+q.cue,title:q.title,subtitle:'Novel • Chapter '+q.cue+' / 56',quests:q===road?[q,meet]:[q]}))]}
writeFileSync(new URL('../data/story/novel.json',import.meta.url),JSON.stringify(data))
console.log(quests.length,'chapters',quests.filter(q=>q.plan||existing.has(q.id)).length,'projects')
