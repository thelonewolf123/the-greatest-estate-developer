# Post-process an exported cast GLB: tuck the top of each lower sleeve inside
# the upper sleeve so the elbow seam is a clean overlap, not a zigzag where two
# coat tubes cross. Run from /tmp: GLB=<in> OUT=<out> python3.11 -I fix_cast_sleeves.py
import bpy, bmesh, os
from mathutils import Vector
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=os.environ["GLB"])
body = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('Body')][0]
me = body.data
mat = os.environ.get("MAT", "Coat")
idx = {i: body.material_slots[i].name for i in range(len(body.material_slots))}
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
seen = set(); sleeves = []
for f in bm.faces:
    if f.index in seen or idx[f.material_index] != mat: continue
    stack=[f]; comp=[]; seen.add(f.index)
    while stack:
        g=stack.pop(); comp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen and idx[h.material_index]==mat:
                    seen.add(h.index); stack.append(h)
    vs = {v.index for g in comp for v in g.verts}
    zs=[bm.verts[i].co.z for i in vs]; xs=[bm.verts[i].co.x for i in vs]
    if min(zs) < 1.0 and 1.17 < max(zs) < 1.22 and min(abs(x) for x in xs) > 0.13 and len(comp) > 100:
        sleeves.append(vs)
print("sleeves", len(sleeves))
Z0, Z1, K = float(os.environ.get("Z0", 1.128)), float(os.environ.get("Z1", 1.143)), float(os.environ.get("K", .8))
old = {}
for vs in sleeves:
    pts = [(i, bm.verts[i].co.copy()) for i in vs]
    for i, co in pts:
        if co.z <= Z0: continue
        band = [c for _, c in pts if abs(c.z - co.z) < .004]
        cx = sum(c.x for c in band)/len(band); cy = sum(c.y for c in band)/len(band)
        t = min(1.0, max(0.0, (co.z - Z0)/(Z1 - Z0))); t = t*t*(3-2*t)
        k = 1.0 + (K - 1.0)*t
        old[i] = co.copy()
        bm.verts[i].co = Vector((cx + (co.x-cx)*k, cy + (co.y-cy)*k, co.z))
print("moved", len(old))
bm.to_mesh(me); bm.free()
if me.shape_keys:
    kbs = me.shape_keys.key_blocks
    basis = kbs[0]
    for kb in kbs[1:]:
        for i in old:
            d = kb.data[i].co - basis.data[i].co
            kb.data[i].co = me.vertices[i].co + d
    for i in old:
        basis.data[i].co = me.vertices[i].co
me.update()
bpy.ops.export_scene.gltf(filepath=os.environ["OUT"], export_format='GLB', export_animations=True,
                          export_morph=True, export_skins=True, export_yup=True)
print("EXPORTED")
