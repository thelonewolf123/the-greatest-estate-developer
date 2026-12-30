// Retain the height and footprint of each tree and rock without loading legacy
// glTF scenes, materials or textures in the browser.
import fs from 'node:fs'
const world=new URL('../godot/data/world/',import.meta.url)
const bounds={}
for(const model of JSON.parse(fs.readFileSync(new URL('props.json',world))).models){
  const path=new URL('../../assets/models/nature/'+model+'.gltf',world)
  const doc=JSON.parse(fs.readFileSync(path))
  if(doc.nodes.length!==1||Object.keys(doc.nodes[0]).some(k=>!['mesh','name'].includes(k))) throw Error('Expected identity transform for '+model)
  const a=doc.meshes[0].primitives.map(p=>doc.accessors[p.attributes.POSITION])
  const min=[0,1,2].map(i=>Math.min(...a.map(b=>b.min[i])))
  const size=min.map((v,i)=>Math.max(...a.map(b=>b.max[i]))-v)
  bounds[model]=[...min,...size].map(x=>Number(x.toFixed(5)))
}
fs.writeFileSync(new URL('voxel_bounds.json',world),JSON.stringify(bounds,null,1)+'\n')
