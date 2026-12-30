// Run with a directory of original rigged GLBs. Keep every skeleton, weight,
// expression and animation channel. Deform expression endpoints with the skin.
import {readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
const base=process.argv[2]
const smooth=(a,b,x)=>{const t=Math.max(0,Math.min(1,(x-a)/(b-a)));return t*t*(3-2*t)}
for (const name of ['lloyd','javier','citizen_human','townsfolk']){
 const bytes=readFileSync(join(base,name+'.glb'))
 const end=20+bytes.readUInt32LE(12)
 const doc=JSON.parse(bytes.subarray(20,end))
 if(doc.asset.extras?.estateSculpt)throw Error('Use the unmodified export')
 doc.asset.extras={...doc.asset.extras,estateSculpt:1}
 const l=name==='lloyd', j=name==='javier', lead=l||j
 const bin=bytes.subarray(end+8)
 const sparse=new Map()
 function vectors(id){
  if(sparse.has(id))return sparse.get(id).expanded
  const a=doc.accessors[id],v=doc.bufferViews[a.bufferView]
  if(a.sparse){
   if(v)throw Error('Expected zero-based morphs')
   const {indices,values,count}=a.sparse
   const offset=o=>bin.byteOffset+(doc.bufferViews[o.bufferView].byteOffset||0)+(o.byteOffset||0)
   const Index={5121:Uint8Array,5123:Uint16Array,5125:Uint32Array}[indices.componentType]
   const ids=new Index(bin.buffer,offset(indices),count)
   const data=new Float32Array(bin.buffer,offset(values),3*count)
   const expanded=new Float32Array(3*a.count)
   ids.forEach((id,k)=>expanded.set(data.subarray(3*k,3*k+3),3*id))
   sparse.set(id,{ids,data,expanded})
   return expanded
  }
  if(a.componentType!==5126||a.type!=='VEC3'||a.sparse||v.byteStride>12)throw Error('Unexpected vector format')
  return new Float32Array(bin.buffer,bin.byteOffset+(v.byteOffset||0)+(a.byteOffset||0),3*a.count)
 }
 function profile(x,y,z,hair){
  const head=smooth(1.45,1.53,y)
  const jaw=smooth(1.46,1.505,y)*(1-smooth(1.52,1.58,y))
  const shoulder=smooth(1.08,1.37,y)*(1-smooth(1.39,1.48,y))
  const chest=smooth(.98,1.22,y)*(1-smooth(1.35,1.48,y))
  const lock=hair?smooth(1.51,1.7,y):0
  const cape=lead?smooth(.14,.25,-z)*(1-smooth(.68,1.04,y)):0
  return [x*(1+head*(lead?.044:.068)+jaw*(l?.065:.02)+shoulder*(l?.071:j?.05:.086)+cape*.12+lock*(l?.056:-.028)),
    y+lock*(l?.012:.018)+cape*.009,
    z*(1+chest*.078+head*.034+lock*.055)+jaw*(lead?.003:0)]
 }
 const used=new Set()
 for(const mesh of doc.meshes)for(const p of mesh.primitives){
  const id=p.attributes.POSITION
  if(used.has(id))continue
  used.add(id)
  const mat=doc.materials[p.material].name
  const hair=mat.startsWith('Tress')||mat==='Hair'
  const points=vectors(id)
  const targets=(p.targets||[]).map(t=>t.POSITION).filter(i=>i!=null)
  const morphs=targets.map(vectors)
  for(let i=0;i<points.length;i+=3){
   const x=points[i],y=points[i+1],z=points[i+2],q=profile(x,y,z,hair)
   for(const m of morphs){
    const pose=profile(x+m[i],y+m[i+1],z+m[i+2],hair)
    for(let k=0;k<3;k++)m[i+k]=pose[k]-q[k]
   }
   points.set(q,i)
  }
  for(const i of [id,...targets]){
   const a=doc.accessors[i],v=vectors(i)
   a.min=[Infinity,Infinity,Infinity]; a.max=[-Infinity,-Infinity,-Infinity]
   v.forEach((n,k)=>{a.min[k%3]=Math.min(a.min[k%3],n);a.max[k%3]=Math.max(a.max[k%3],n)})
  }
 }
 for(const {ids,data,expanded} of sparse.values())
  ids.forEach((id,k)=>data.set(expanded.subarray(3*id,3*id+3),3*k))
 const json=Buffer.from(JSON.stringify(doc)), header=Buffer.alloc(20+Math.ceil(json.length/4)*4,32)
 bytes.copy(header,0,0,20); json.copy(header,20)
 header.writeUInt32LE(header.length-20,12); header.writeUInt32LE(header.length+8+bin.length,8)
 writeFileSync('godot/assets/models/citizens/'+name+'.glb',Buffer.concat([header,bytes.subarray(end)]))
}
