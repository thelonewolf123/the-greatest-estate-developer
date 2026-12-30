// Metres, north = -Z. Roads and building footprints are shared by the
// navigation bake, the journal and the scene builder.
import { createNoise2D } from 'simplex-noise'
import { seededRandom } from '../src/worldgen.js'
const noise = createNoise2D(seededRandom(817))
const place = (name,x,z,y,r,label) => ({name,at:[x,z],y,r,label})
export const PLACES = {
  road: place('South Road',-48,106,6,10,[-34,8]),
  pub: place('The Copper Stag',-48,4,6,14,[-80,1]),
  spawn: place('Frontera',0,0,6,34,[6,0]),
  manor: place('Baron’s Manor',22,-94,6,26,[2,-28]),
  yard: place('Training Yard',-52,-78,6,18,[-90,-20]),
  clay: place('Clay Bank',-106,-22,2,15,[-76,-14]),
  west: place('West Town',-290,-130,9,35,[-36,-22]),
  works: place('Eastern Road',140,-72,16,10,null),
  mine: place('Coal Mine',260,-72,23,32,[-54,-24]),
  seam: place('Coal Face',300,-72,23,6,null),
  nest: place('Ant Nest',354,-72,23,8,[1,-2]),
  orcs: place('Sand and Steel',390,136,12,42,[-65,12]),
  timber: place('Pinewood',58,186,12,9,[5,4]),
  lake: place('South Lake',-204,310,-6,12,[-28,0]),
  lane: place('Market Square',-48,24,6,12,null),
  cross: place('Cross Street',-22,24,6,4,null),
  east: place('Eastern Gate',84,-66,6,6,null),
  high: place('High Street',22,-66,6,6,null),
  court: place('Manor Court',22,-78,6,5,null),
  arch: place('South Gate',-48,88,6,5,null),
  smith: place('Smiths’ Lane',-22,-66,6,4,null),
  smiths: place('Guild Row',-22,-22,6,4,null),
  church: place('Chapel Square',22,24,6,4,null),
  bridge: place('West Gate',-84,-22,6,4,null),
  outer: place('Carters’ Road',-95,95,5,4,null),
  quay: place('Riverside',-96,-78,5,4,null),
  northGate: place('North Gate',-52,-120,6,4,null),
  trail: place('Barracks Trail',-72,-78,6,5,null),
  fork: place('Town Gate',-251,-132,10,5,null),
  gate: place('Mine Gate',252,-72,23,6,null),
  bend: place('Hunter’s Bend',328,74,15,6,null),
  campGate: place('Tribal Gate',381,137,12,5,null),
  drillField: place('Corps assembly',-68,-78,6,6,null),
  quarryRoad: place('Quarry track',428,138,12,4,null),
  quarry: place('Stone quarry',423,91,15,13,null),
  ice: place('Icehouse site',390,166,12,13,[4,6]),
  flog: place('Flogia Gorge',469,27,24,15,[-53,-22]),
  cave: place('The sealed chamber',494,13,25,8,null),
  marez: place('Marez Swamp',-20,285,3,32,[4,8]),
  ditch: place('South drains',-41,264,3,10,null),
  farm: place('Tenant plots',8,270,3,10,null),
  radona: place('Radona River',-134,166,2,9,[-48,8]),
  lacona: place('Lacona',-303,72,12,20,[-30,6]),
  dye: place('Dyers’ wharf',-209,71,5,10,null),
  capua: place('Lake Capua',-247,410,14,18,[-58,6]),
  cistern: place('Temporary reservoir',-85,206,5,14,null),
  arches: place('Aqueduct crossing',-87,311,8,18,[5,-15]),
  filter: place('Settling tanks',-75,157,6,10,null),
  peaks: place('Eastern Range',374,-334,113,6,[-50,-10]),
  north: place('North Pass',-100,-346,41,12,[-30,-18]),
}
export const roads = [
 ['yard','drillField'],['orcs','ice'],['orcs','quarryRoad'],['quarryRoad','quarry'],['quarry','flog'],['flog','cave'],
 ['road','filter'],['filter','cistern'],['filter','radona'],['radona','dye'],['dye','lacona'],
 ['cistern','ditch'],['ditch','marez'],['marez','farm'],['ditch','arches'],['arches','capua'],
 ['road','arch'],['arch','lane'],['lane','pub'],['lane','cross'],['cross','spawn'],['cross','church'],
 ['cross','smiths'],['smiths','bridge'],['bridge','clay'],['smiths','smith'],['smith','high'],['high','court'],['court','manor'],
 ['church','high'],['high','east'],['east','works'],['works','mine'],['smith','yard'],['yard','trail'],['trail','quay'],['quay','west'],
 ['yard','northGate'],['northGate','north'],['north','fork'],['fork','west'],['road','outer'],['outer','fork'],
 ['mine','seam'],['seam','nest'],['gate','bend'],['bend','campGate'],['campGate','orcs'],['road','timber'],['timber','orcs'],
]
// Local +Z points out of the front door. Quarter turns face east, north, west.
export const buildings = [
 ['manor',22,-96,40,22],['tower',-4,-96,9,12],['tower',48,-96,9,12],
 ['pub',-48,2,20,16],['barracks',-70,-97,16,12],['chapel',24,46,16,22,2],
 ['guild',-50,-38,18,14,2],['forge',-70,-38,12,14,2],
 ['town',-290,-146,22,14],['tower',-308,-147,8,10],
 ['shed',245,-85,13,8],['shed',242,-59,11,7],
 ['lodge',390,117,26,13],['hut',351,126,10,9],['hut',414,128,11,9],['hut',373,154,13,10],['hut',409,156,12,9],
]
const row=(x,z,n,turn,spacing=11)=>{
 for(let i=0;i<n;i++){
  let id=buildings.length
  buildings.push([['baker','home','cloth','home','books','home','potter'][id%7],
   x+(turn%2?0:i*spacing),z+(turn%2?i*spacing:0),spacing-1.6-(id%3)*.45,10+id%3,turn])
 }
}
row(-62,36,4,1); row(-34,36,4,3)
row(-72,-8,4,1); row(-30,-9,3,3,10)
row(-32,-57,3,1,10); row(-70,-56,3,0)
row(-10,-54,3,0); row(34,-54,2,0); row(-10,-36,3,2); row(34,-36,2,2)
row(70,-54,7,3); row(70,32,5,3)
row(46,-13,3,1); row(33,-13,3,3); row(46,32,3,1)
row(-13,39,2,2); row(-13,58,2,0); row(-13,75,6,2)
row(-38,-106,3,1); row(-23,-106,2,3)
row(66,-105,3,3)
row(-316,-117,5,2); row(-316,-102,4,0)
row(-324,-150,2,1); row(-266,-153,2,3)
// Wall runs with openings at each road. Geometry and nav share these intervals.
export const streets = [[-48,55,10,75],[-48,20,28,20],[0,24,124,7],[-22,-22,7,94],[22,-29,9,104],[-51,-22,65,7],[14,-66,144,7],[22,-77,49,14],[-68,-78,34,8],[56,-3,7,140],[-52,-101,7,40],[-292,-130,70,10]]
export const ramparts=[]
for(const [axis,fixed,gaps] of [['x',88,[-48]],['x',-120,[-52]],['z',-84,[-78,-22]],['z',84,[-66]]]){
 let a=axis==='x'?-84:-120
 for(const b of [...gaps,axis==='x'?90:94]){
  const length=b-6-a,mid=a+length/2
  ramparts.push(axis==='x'?[mid,fixed,length,1.8]:[fixed,mid,1.8,length])
  a=b+6
 }
}
const city=(x,z)=>Math.max(Math.abs(x)-88,Math.abs(z+16)-108)
const west=(x,z)=>Math.max(Math.abs(x+294)-40,Math.abs(z+128)-37)
const street=(x,z)=>[-48,-22,22,56].some(a=>Math.abs(x-a)<=4)||[-78,-66,-22,24,50].some(a=>Math.abs(z-a)<=4)
const points = Object.values(PLACES)
const segments = roads.map(([u,v])=>{
 const a=PLACES[u], b=PLACES[v], dx=b.at[0]-a.at[0], dz=b.at[1]-a.at[1]
 return {a,b,dx,dz,length:dx*dx+dz*dz}
})
const sat = t=>Math.max(0,Math.min(1,t))
function smooth(t){t=sat(t);return t*t*(3-2*t)}
function route(x,z){
 let d=Infinity,y=0
 for(const {a,b,dx,dz,length} of segments){
  const X=x-a.at[0],Z=z-a.at[1],t=sat((X*dx+Z*dz)/length)
  const dist=(X-t*dx)**2+(Z-t*dz)**2
  if(dist<d){d=dist;y=a.y+(b.y-a.y)*t}
 }
 return [Math.sqrt(d),y]
}
export const CLEARINGS = [...points.map(p=>[p.at,p.r]), ...buildings.map(([,x,z,w,d])=>[[x,z],Math.hypot(w,d)/2+3])]
export function clearRoad(x,z){return city(x,z)>5 && west(x,z)>4 && route(x,z)[0]>7}
export function getHeight(x,z){
 const [distance,grade]=route(x,z)
 const n=noise(x/145,z/145), detail=noise(x/39,z/39)
 const ridge=smooth((x-160)/180)*smooth((120-z)/190)
 const rim=smooth((Math.max(Math.abs(x),Math.abs(z))-330)/240)
 let h=9+6*n+2*detail+noise(x/16,z/16)*.65+
   (ridge*85+rim*78)*(.82+.33*n+.11*detail)
 // Watercourse widens into the southern lake. The two road crossings are raised causeways.
 const river=Math.abs(x+166+36*Math.sin(z/75)+6*Math.sin(z/23))
 const basin=Math.hypot((x+204)*.78,z-310)
 const bank=Math.min(river-11,basin-100+n*15)
 h+=(-6-h)*(1-smooth((bank+5)/36))
 h+=(grade-h)*(1-smooth((distance-5)/(x>250 && z<0?26:23)))
 for(const p of points){
  const d=Math.hypot(x-p.at[0],z-p.at[1])
  if(d<p.r+18) h+=(p.y-h)*(1-smooth((d-p.r)/18))
 }
 h+=(6-h)*(1-smooth(city(x,z)/18))
 h+=(9-h)*(1-smooth(west(x,z)/14))
 return h
}
export function getBiome(x,z,h){
 if(city(x,z)<=2)return street(x,z)?'path':'soil'
 if(west(x,z)<=2)return Math.abs(z+130)<5?'path':'soil'
 if(h < -1.2)return 'water'
 if(h < .6)return 'sand'
 if(route(x,z)[0] < 3.4)return 'path'
 if(x>260 && x<364 && Math.abs(z+72)<12)return 'rock'
 for(const p of points)if(Math.hypot(x-p.at[0],z-p.at[1])<p.r*.72)return 'soil'
 if(h>94)return 'snow'
 if(h>52)return 'rock'
 if(x>300 && z>40)return noise(x/40,z/40)>.32?'grass':'sand'
 return noise(x/78,z/78)+.25*noise(x/22,z/22)>.09?'forest':'grass'
}
