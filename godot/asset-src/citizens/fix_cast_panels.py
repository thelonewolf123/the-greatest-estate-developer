# Post-process an exported cast GLB: the flat 3 mm waist panels (estate_kit's
# "Pointed waist" / "Waistcoat point") cut into the curved coat, which showed as
# a jagged hem and a dark triangle on Javier. The source mesh comes from the
# Sculta tool, so this edits the exported GLB with Blender's Python module.
#   cd /tmp && GLB=<in.glb> MAT=Coat MODE=delete OUT=<out.glb> python3.11 -I fix_cast_panels.py
# MODE=delete removes the panels (used for Javier: his coat underneath has the
# same colour). Without it, each vertex is seated on the surface below it
# instead (tried on Lloyd; it made his waistcoat point stick out, so Lloyd keeps
# his original mesh). Run from a folder outside the repo, with bpy installed.
import bpy, bmesh, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=os.environ["GLB"])
body = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('Body')][0]
mat = os.environ["MAT"]
idx = {i: body.material_slots[i].name for i in range(len(body.material_slots))}
me = body.data
bm = bmesh.new(); bm.from_mesh(me)
bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
seen = set(); panel_faces = set()
for f in bm.faces:
    if f.index in seen or idx[f.material_index] != mat: continue
    stack = [f]; comp = []; seen.add(f.index)
    while stack:
        g = stack.pop(); comp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen and idx[h.material_index] == mat:
                    seen.add(h.index); stack.append(h)
    c = sum((v.co for g in comp for v in g.verts), Vector()) / sum(len(g.verts) for g in comp)
    if len(comp) <= 3 and 0.88 < c.z < 1.08 and c.y < -0.05:
        panel_faces.update(g.index for g in comp)
print("panel faces", len(panel_faces))
pverts = {v.index for f in panel_faces for v in bm.faces[f].verts}
if os.environ.get("MODE") == "delete":
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in panel_faces], context='FACES')
    print("deleted", len(panel_faces))
bm.to_mesh(me); bm.free()
# Keep shape keys consistent: apply the same offset to every key's copy.
if me.shape_keys and os.environ.get("MODE") != "delete":
    basis = me.shape_keys.key_blocks[0]
    for kb in me.shape_keys.key_blocks[1:]:
        for i in pverts:
            d = kb.data[i].co - basis.data[i].co
            kb.data[i].co = me.vertices[i].co + d
    for i in pverts:
        basis.data[i].co = me.vertices[i].co
me.update()
bpy.ops.export_scene.gltf(filepath=os.environ["OUT"], export_format='GLB', export_animations=True,
                          export_morph=True, export_skins=True, export_apply=False, export_yup=True)
print("EXPORTED", os.environ["OUT"])
