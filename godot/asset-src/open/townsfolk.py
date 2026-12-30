"""Builds assets/models/citizens/townsfolk.glb: the project's own citizen_human
model reduced to a crowd-friendly triangle count, same rig and clips.

    /opt/bpyenv/bin/python -I godot/asset-src/open/townsfolk.py <repo> [target_tris]

Hands, face and clothes are reduced separately so the face keeps its shape."""
import sys
import bpy

repo = sys.argv[1]
target = int(sys.argv[2]) if len(sys.argv) > 2 else 6500
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=repo + "/godot/assets/models/citizens/citizen_human.glb")
for o in list(bpy.data.objects):
    if o.type == "MESH" and not o.data.materials:
        bpy.data.objects.remove(o)      # the importer's bone gizmo
body = next(o for o in bpy.data.objects if o.type == "MESH")
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.separate(type="MATERIAL")
bpy.ops.object.mode_set(mode="OBJECT")
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
tris = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
total = sum(tris(o) for o in meshes)
print("before", total, [(o.name, tris(o), [m.name for m in o.data.materials]) for o in meshes])
# Small face parts keep more of their detail; nails go entirely.
KEEP = {"EyeWhite": .22, "Iris": .3, "EyeDark": .35, "Lips": .16, "Hair": .1, "Tunic": .07, "Trousers": .07, "Belt": .08, "Skin": .11}
for o in list(meshes):
    names = [o.data.materials[o.data.polygons[0].material_index].name.split(".")[0]]
    if names == ["Nails"]:
        bpy.data.objects.remove(o)
        continue
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new("d", "DECIMATE")
    m.ratio = max(KEEP.get(n, .07) for n in names) * target / 6500
    # Decimate before the armature deforms.
    bpy.ops.object.modifier_move_to_index(modifier="d", index=0)
    bpy.ops.object.modifier_apply(modifier="d")
    for p in o.data.polygons:
        p.use_smooth = True
left = [o for o in bpy.data.objects if o.type == "MESH"]
print("after", sum(tris(o) for o in left), [(o.name, tris(o)) for o in left])
bpy.ops.object.select_all(action="DESELECT")
for o in left:
    o.select_set(True)
bpy.context.view_layer.objects.active = left[0]
bpy.ops.object.join()
left[0].name = "Townsfolk"
bpy.ops.object.material_slot_remove_unused()
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
print("bones", [b.name for b in arm.data.bones])
bpy.ops.export_scene.gltf(filepath=repo + "/godot/assets/models/citizens/townsfolk.glb", export_format="GLB",
                          export_animations=True, export_animation_mode="ACTIONS", export_yup=True, export_skins=True)
