// Run with node scripts/voxel-cast.mjs next to a built voxel-video-engine.
// Keep the authored Godot animation tracks and skin. Repack only used accessors.
import fs from 'node:fs'
import {BoxGeometry, Vector3, Euler, Color} from 'three'
import {buildSculptedRig} from '../../voxel-video-engine/dist/character/sculpted.js'
const dir = new URL('../godot/assets/models/',import.meta.url)
const cube = new BoxGeometry()
for(const [name,hair,style,eyes,coat,vest,pants] of [
 ['lloyd','#84412d','messy','#67351e','#b6793e','#62342a','#37272b'],
 ['javier','#afdcf2','messy','#3689b4','#295899','#193965','#1b304e'],
 ['citizen_human','#523327','neat','#624733','#ffffff','#594131','#443436'],
 ['newman','#3c3031','short','#526050','#4d5367','#382733','#252130']
]){
 const hero=['lloyd','javier'].includes(name), villager=name==='citizen_human'
 const raw=fs.readFileSync(new URL('citizens/'+(hero?name:'citizen_human')+'.glb',dir))
 const end=20+raw.readUInt32LE(12), doc=JSON.parse(raw.toString('utf8',20,end))
 const old=doc.accessors, views=doc.bufferViews, chunks=[], cache=new Map()
 let bytes=0
 doc.accessors=[];doc.bufferViews=[]
 function append(data,meta){
   const view=doc.bufferViews.push({buffer:0,byteOffset:bytes,byteLength:data.length})-1
   chunks.push(data);bytes+=data.length
   if(bytes%4){let pad=4-bytes%4;chunks.push(Buffer.alloc(pad));bytes+=pad}
   return doc.accessors.push({...meta,bufferView:view})-1
 }
 function copy(i){
   if(!cache.has(i)){
     const a=old[i], v=views[a.bufferView], start=end+8+(v.byteOffset||0)
     cache.set(i,append(raw.subarray(start,start+v.byteLength),a))
   }
   return cache.get(i)
 }
 for(const a of doc.animations)for(const s of a.samplers){s.input=copy(s.input);s.output=copy(s.output)}
 const skin=doc.skins[0]
 skin.inverseBindMatrices=copy(skin.inverseBindMatrices)
 const joints=skin.joints.map(i=>doc.nodes[i].name)
 const rig=buildSculptedRig({height:18,skinColor:'#ffdabd',hair:{color:hair,style},eyeColor:eyes,
   clothing:{top:{style:'cardigan',color:coat,accentColor:vest},bottom:{style:'pants',color:pants},shoes:{color:'#382b27'}}})
 const parts=rig.parts, head=parts[2].model.blocks, torso=parts[1].model.blocks
 function detail(target,center,size,color,roll=0){target.push({center,size,color,rotation:[0,0,roll]})}
 if(hero){
   for(const s of [-1,1]){
     detail(torso,[s*.082,.45,.146],[.084,.16,.04],'#fff1d6',s*-.55)
     detail(torso,[s*.119,.329,.141],[.042,.23,.034],name==='lloyd'?'#d69c57':'#4787cd',s*-.36)
     detail(torso,[s*.176,.265,.12],[.056,.062,.03],coat)
     if(name==='lloyd')detail(parts[0].model.blocks,[s*.145,-.12,-.115],[.163,.39,.065],coat,s*.12)
     else detail(torso,[s*.193,.497,0],[.116,.043,.267],'#598ad1')
   }
   for(let i=0;i<4;i++)detail(torso,[0,.08+.068*i,.139],[.025,.025,.022],'#f6ca72')
   if(name==='javier')for(let i=0;i<3;i++)detail(torso,[0,.44-.048*i,.174],[.082+i*.018,.054,.042],'#fffbf1')
   else for(let i=0;i<3;i++)detail(head,[-.19+i*.033,.16+i*.042,.166],[.064,.27,.058],i===1?'#a95d3a':hair,-.18)
 }
 const bins=[[],[]]
 const origins={}
 for(const p of parts){
   const origin=new Vector3(...p.offset).add(origins[p.parent]||new Vector3())
   origins[p.joint]=origin
   const bone=p.joint.replace('torso','chest').replace('upperLeg','thigh_').replace('lowerLeg','shin_').replace('upperArm','upper_arm_').replace('lowerArm','forearm_')
   function add(block,mode='body'){
     const fabric=villager&&block.color.toLowerCase()==='#ffffff'&&p.joint!=='head'
     bins[+fabric].push({block,mode,origin,joint:joints.indexOf(bone),part:p.joint})
   }
   p.model.blocks.forEach(b=>add(b))
   if(bone==='head'){
     rig.eyes.neutral.blocks.forEach(b=>add(b,'eyes'))
     rig.mouths.closed.blocks.forEach(b=>add(b,'mouth'))
     if(hero){
       rig.eyes.sleepy.blocks.forEach(b=>add(b,'blink'))
       rig.eyes[name==='lloyd'?'smug':'thinking'].blocks.forEach(b=>add(b,'reactEyes'))
       rig.mouths[name==='lloyd'?'grin':'frown'].blocks.forEach(b=>add(b,'reactMouth'))
     }
   }
 }
 doc.materials=['Portrait','Tunic'].map(name=>({name,pbrMetallicRoughness:{metallicFactor:0,roughnessFactor:.88}}))
 function attr(arr,n=3,Type=Float32Array,bounds=false){
   const meta={count:arr.length/n,type:'VEC'+n,componentType:Type===Float32Array?5126:5123}
   if(bounds)for(const [key,op] of [['min',Math.min],['max',Math.max]])meta[key]=Array.from({length:n},(_,k)=>op(...arr.filter((_,i)=>i%n===k)))
   return append(Buffer.from(new Type(arr).buffer),meta)
 }
 const primitives=bins.filter(bin=>bin.length).map((bin,material)=>{
   const pos=[],norm=[],rgb=[],weights=[],bones=[],blink=[],react=[],idx=[]
   for(const {block:b,mode,origin,joint,part} of bin){
     if(joint<0)throw Error(part)
     const rot=new Euler(...b.rotation), color=new Color(b.color), start=pos.length/3
     for(let i=0;i<cube.attributes.position.count;i++){
       let v=new Vector3().fromBufferAttribute(cube.attributes.position,i).multiply(new Vector3(...b.size)).applyEuler(rot).add(new Vector3(...b.center)).add(origin)
       if(part.includes('Arm')){v.x*=.91;v.y=1.4+(v.y-1.45)*.8}
       if(part==='head')v.y-=.038
       if(part==='torso')v.x*=.94
       const tucked=['blink','reactEyes','reactMouth'].includes(mode)
       const depth=.104
       pos.push(v.x,v.y,v.z-(tucked?depth:0))
       blink.push(0,0,mode==='blink'?depth:mode==='eyes'?-depth:0)
       react.push(0,0,mode.startsWith('react')?depth:['eyes','mouth'].includes(mode)?-depth:0)
       norm.push(...new Vector3().fromBufferAttribute(cube.attributes.normal,i).applyEuler(rot).toArray())
       rgb.push(...color.toArray());weights.push(1,0,0,0);bones.push(joint,0,0,0)
     }
     for(const i of cube.index.array)idx.push(start+i)
   }
   let indices=append(Buffer.from(new Uint16Array(idx).buffer),{componentType:5123,type:'SCALAR',count:idx.length})
   return {material,indices,attributes:{POSITION:attr(pos,3,Float32Array,true),NORMAL:attr(norm),COLOR_0:attr(rgb),WEIGHTS_0:attr(weights,4),JOINTS_0:attr(bones,4,Uint16Array)},
     ...(hero?{targets:[blink,react].map(a=>({POSITION:attr(a,3,Float32Array,true)}))}:{})}
 })
 doc.meshes[0].primitives=primitives
 doc.buffers=[{byteLength:bytes}]
 let json=JSON.stringify(doc);while(json.length%4)json+=' '
 let buf=Buffer.from(json),headbuf=Buffer.alloc(20),tail=Buffer.alloc(8)
 ;[0x46546c67,2,28+bytes+buf.length,buf.length,0x4e4f534a].forEach((n,i)=>headbuf.writeUInt32LE(n,i*4))
 tail.writeUInt32LE(bytes);tail.writeUInt32LE(0x004e4942,4)
 fs.writeFileSync(new URL('voxel/'+name+'.glb',dir),Buffer.concat([headbuf,buf,tail,...chunks]))
}
