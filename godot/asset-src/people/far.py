"""People as they look from across the street: one small mesh for each dressed body, with the head on.
    /opt/bpyenv/bin/python far.py [body ...]          -> build/far/<body>.glb
tools/people/bake_far.tscn then walks each of them through its motions and writes later/far_<body>.res
Vertex colour: rgb the cloth's own colour (or shade, where it is dyed), a which dye: 0 none, .25 top, .5 low, .75 hair, 1 skin."""
import sys, os, json
import numpy as np
import bpy
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "../../assets/people/")
UPPER = ["waistcoat", "coat", "tunic", "gown", "kirtle", "dress", "jerkin", "robe", "shawl", "doublet"]      # as in people.gd
LOWER = ["breeches", "trousers", "hose", "petticoat"]
HEAD = {"man_labourer": "m1", "man_tradesman": "m2", "woman_goodwife": "w1", "woman_worker_f": "w3", "woman_maid": "w2", "stout_tradesman": "s1", "stout_merchant": "s1",
        "oldman_elder": "e1", "oldman_tradesman": "e2", "oldwoman_goodwife": "g1", "child_child": "k1", "man_guard": "m4"}
BUDGET = {"cloth": 500, "skin": 90, "scalp": 100, "hair": 120}


def path(name):
    for d in ["", "later/"]:
        if os.path.exists(OUT + d + name): return OUT + d + name
    raise FileNotFoundError(name)


def load(name):
    was = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path(name + ".glb"), loglevel=50)
    new = [o for o in bpy.data.objects if o not in was]
    for o in new:
        if o.type == "MESH" and o.name.startswith("Icosphere"): bpy.data.objects.remove(o)
        elif o.type == "MESH":
            if o.data.shape_keys: o.shape_key_clear()
            o.modifiers.clear()
    return [o for o in bpy.data.objects if o not in was]


def active(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def weld(o, d):
    active(o)
    m = o.modifiers.new("w", "WELD"); m.merge_threshold = d
    bpy.ops.object.modifier_apply(modifier="w")


def thin(o, tris):
    active(o)
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if n > tris:
        m = o.modifiers.new("d", "DECIMATE"); m.ratio = tris / n; m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="d")


def points(o): return np.array([o.matrix_world @ v.co for v in o.data.vertices])


def weights(o):
    names = [g.name for g in o.vertex_groups]
    return [{names[g.group]: g.weight for g in v.groups if g.weight > .02} for v in o.data.vertices]


def colours(o):
    a = o.data.color_attributes[0]
    c = np.ones((len(o.data.vertices), 4))
    if a.domain == "POINT":
        for i, d in enumerate(a.data): c[i] = d.color
    else:
        for l in o.data.loops: c[l.vertex_index] = a.data[l.index].color
    return c


def tree(p):
    t = KDTree(len(p))
    for i, q in enumerate(p): t.insert(q, i)
    t.balance()
    return t


def build(body):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cast = json.load(open(OUT + "cast.json"))
    look = cast["body_" + body]
    b = load("body_" + body)
    h = load("head_" + HEAD[body])
    pick = lambda lot, n: next((o for o in lot if o.type == "MESH" and o.name.split(".")[0] == n), None)
    arm = next(o for o in b if o.type == "ARMATURE")
    parts = []

    def keep(o, kind, budget, dye):
        """dye(point, nearest original vertex) -> rgba"""
        p0, w0 = points(o), weights(o)
        c0 = colours(o) if o.data.color_attributes else None
        t = tree(p0)
        weld(o, .0004)
        thin(o, budget)
        p1 = points(o)
        w, c = [], []
        for q in p1:
            i = t.find(q)[1]
            w.append(w0[i])
            near = [j for (_, j, _) in t.find_n(q, 5)]
            c.append(dye(q, c0[near] if c0 is not None else None))
        parts.append((p1, [tuple(f.vertices) for f in o.data.polygons], w, c, kind))

    reg = look["regions"]; pal = look["Cloth"]["region_colour"]

    def cloth(q, c):
        if c is None: return (.5, .45, .4, 0)
        r = np.bincount(np.clip((c[:, 1] * 8 + .5).astype(int), 0, 7)).argmax()
        occ = .45 + .55 * float(c[:, 0].mean())
        n = reg[r] if r < len(reg) else ""
        if n in UPPER: return (occ, occ, occ if n != "shawl" else occ * .92, .25)
        if n in LOWER: return (occ, occ, occ, .5)
        k = pal[r]
        return (k[0] * occ, k[1] * occ, k[2] * occ, 0)

    skin = lambda q, c: (.95, .95, .95, 1)
    keep(pick(b, "Clothes"), "cloth", BUDGET["cloth"], cloth)
    keep(pick(b, "Body"), "skin", BUDGET["skin"], skin)
    # Hair becomes one solid cap: cards swollen into a shell, everything loose thrown away.
    hair = pick(h, "Hair")
    scalp, face = pick(h, "Scalp"), pick(h, "Face")
    hair_w = weights(scalp); hair_t = tree(points(scalp))
    ht = tree(points(hair)) if hair else None
    for o in [scalp, face]:
        if o is face:                                # skin only: no lashes, no teeth
            active(o); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT")
            for i, s in enumerate(o.material_slots):
                if not s.material.name.startswith("Skin"): o.active_material_index = i; bpy.ops.object.material_slot_select()
            bpy.ops.mesh.delete(type="FACE"); bpy.ops.object.mode_set(mode="OBJECT")
        def head(q, c, o=o):
            hairy = ht is not None and ht.find(q)[2] < (.012 if o is scalp else .006)
            return (.9, .9, .9, .75) if hairy else (.95, .95, .95, 1)
        keep(o, "scalp" if o is scalp else "face", BUDGET["scalp"], head)
    if hair:
        active(hair)
        m = hair.modifiers.new("s", "SOLIDIFY"); m.thickness = .016; m.offset = 0
        bpy.ops.object.modifier_apply(modifier="s")
        m = hair.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .011
        bpy.ops.object.modifier_apply(modifier="r")
        m = hair.modifiers.new("m", "SMOOTH"); m.factor = .6; m.iterations = 6
        bpy.ops.object.modifier_apply(modifier="m")
        thin(hair, BUDGET["hair"])
        p = points(hair)
        parts.append((p, [tuple(f.vertices) for f in hair.data.polygons], [hair_w[hair_t.find(q)[1]] for q in p], [(.95, .95, .95, .75)] * len(p), "hair"))
    # Put it together, split where one colour group meets another so that nothing smears.
    P, F, W, C = [], [], [], []
    for p, f, w, c, _ in parts:
        at = len(P)
        P += list(p); W += w; C += c
        for g in f:
            for k in range(1, len(g) - 1): F.append((g[0] + at, g[k] + at, g[k + 1] + at))
    slot = np.array([c[3] for c in C]); C = np.array(C, float); P = np.array(P)
    Q, G, N, seen = [], [], [], {}
    for t in F:
        s = np.bincount((slot[list(t)] * 4).astype(int)).argmax() / 4
        row = []
        for i in t:
            key = (i, s)
            if key not in seen:
                seen[key] = len(Q)
                same = C[i] if slot[i] == s else next(C[j] for j in t if slot[j] == s)
                Q.append((i, same))
            row.append(seen[key])
        G.append(row)
    mesh = bpy.data.meshes.new("Far")
    mesh.from_pydata([P[i] for i, _ in Q], [], G)
    mesh.validate()
    a = mesh.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    for k, (_, c) in enumerate(Q): a.data[k].color = c
    o = bpy.data.objects.new("Far", mesh)
    bpy.context.scene.collection.objects.link(o)
    groups = {}
    for k, (i, _) in enumerate(Q):
        for n, w in W[i].items():
            if n not in groups: groups[n] = o.vertex_groups.new(name=n)
            groups[n].add([k], w, "REPLACE")
    # Normals of the whole, not of each colour group.
    whole = np.zeros_like(P)
    for t in F:
        x = np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]])
        for i in t: whole[i] += x
    whole /= np.maximum(np.linalg.norm(whole, axis=1, keepdims=True), 1e-9)
    for f in mesh.polygons: f.use_smooth = True
    mesh.normals_split_custom_set_from_vertices([whole[i] for i, _ in Q])
    for x in list(bpy.data.objects):
        if x.type == "MESH" and x is not o: bpy.data.objects.remove(x)
        elif x.type == "ARMATURE" and x is not arm: bpy.data.objects.remove(x)
    o.parent = arm
    m = o.modifiers.new("a", "ARMATURE"); m.object = arm
    os.makedirs(HERE + "/build/far", exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=HERE + "/build/far/%s.glb" % body, export_format="GLB", export_animations=False, export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_yup=True)
    print("far %-20s %5d vertices %5d triangles" % (body, len(Q), len(G)))


if __name__ == "__main__":
    for b in sys.argv[1:] or HEAD: build(b)
