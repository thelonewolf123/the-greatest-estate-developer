"""Workshop for the animals: bodies are sculpted as blended distance fields, meshed,
thinned out, unwrapped and then baked straight from the field (relief, occlusion, paint).
Units are metres, +Y up, front +Z. One half is modelled and mirrored across x = 0."""
import os, sys, json, struct, time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy import ndimage
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb import Glb

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/people/")
LATER = ("hamster", "pool_hippo", "ore_serpent", "beast_ant", "donkey", "hen", "dog")                         # met in later chapters: the web build fetches these in its second pack
def out(name): return OUT + ("later/" if name.startswith(LATER) else "") + name
F = np.float32


CHUNK = 12000; POOL = ThreadPoolExecutor(3)


def V(*a): return np.array(a, F)
def norm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a + (b - a) * t
def hexc(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)


def euler(x=0, y=0, z=0):
    """Degrees; applied z, then x, then y."""
    x, y, z = np.radians([x, y, z]); cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Y @ X @ Z


# ------------------------------------------------------------------ noise
_rng = np.random.default_rng(7)
_LAT = [_rng.random((64, 64, 64), F) for _ in range(3)]
_LATS = [ndimage.spline_filter(l, 3, mode="grid-wrap", output=F) for l in _LAT]

def noise(p, freq, k=0, order=3):
    q = (p * freq + 17.3 * (k + 1)).reshape(-1, 3).T
    n = ndimage.map_coordinates(_LATS[k % 3] if order == 3 else _LAT[k % 3], q, order=order, mode="grid-wrap", prefilter=False, output=F)
    return n.reshape(p.shape[:-1])                                       # 0..1

def fbm(p, freq, octaves=4, k=0, gain=.5):
    s = 0; a = 1; w = 0
    for i in range(octaves): s = s + a * noise(p, freq * 2.03 ** i, k + i); w += a; a *= gain
    return s / w

def worley(p, freq, seed=0, jitter=.9):
    """Distance to the nearest and second nearest cell point, and the cell's random number."""
    q = p.reshape(-1, 3) * freq; b = np.floor(q); lo = b.min(0) - 2; n = (b.max(0) - lo + 3).astype(int)
    r = np.random.default_rng(seed); g = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1).reshape(-1, 3)
    pts = lo + g + .5 + (r.random((len(g), 3)) - .5) * jitter; idr = r.random(len(g))
    d, i = cKDTree(pts).query(q, 2)
    return d[:, 0].reshape(p.shape[:-1]).astype(F), d[:, 1].reshape(p.shape[:-1]).astype(F), idr[i[:, 0]].reshape(p.shape[:-1]).astype(F)


# ------------------------------------------------------------------ distance field
def d_ell(p, c, r, R=None):
    q = p - c
    if R is not None: q = q @ R.astype(F)
    k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)

def d_cone(p, a, b, ra, rb):
    ba = b - a; l2 = float(ba @ ba); t = np.clip(((p - a) @ ba) / l2, 0, 1)
    return np.linalg.norm(p - a - t[..., None] * ba, axis=-1) - (ra + (rb - ra) * t)

def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * h * k / 6


class Body:
    """An ordered list of blended parts. `side` parts are given for +x (left) and mirrored."""
    def __init__(self): self.parts = []; self.disp = None

    def ell(self, bone, c, r, k=.1, rot=None, side=True, op="add", tag=""):
        r = V(*r) if np.ndim(r) else V(r, r, r); self._put("ell", bone, (V(*c), r, None if rot is None else euler(*rot)), k, side, op, tag); return self
    def cone(self, bone, a, b, ra, rb, k=.1, side=True, op="add", tag=""):
        self._put("cone", bone, (V(*a), V(*b), ra, rb), k, side, op, tag); return self
    def tube(self, bones, pts, radii, k=.05, side=True, op="add", tag=""):
        for i in range(len(pts) - 1): self.cone(bones[min(i, len(bones) - 1)] if isinstance(bones, (list, tuple)) else bones, pts[i], pts[i + 1], radii[i], radii[i + 1], k, side, op, tag)
        return self
    def _put(self, kind, bone, a, k, side, op, tag):
        self.parts.append((kind, bone + "_L" if side else bone, a, k, op, tag))
        if side:
            M = V(-1, 1, 1)
            if kind == "ell": b = (a[0] * M, a[1], None if a[2] is None else np.diag(M) @ a[2] @ np.diag(M))
            else: b = (a[0] * M, a[1] * M, a[2], a[3])
            self.parts.append((kind, bone + "_R", b, k, op, tag))

    def one(self, part, p): return d_ell(p, *part[2]) if part[0] == "ell" else d_cone(p, *part[2])

    def __call__(self, p, disp=True, tags=None):
        n = p.shape[:-1]; f = np.asarray(p, F).reshape(-1, 3)
        if len(f) <= CHUNK: return self._eval(f, disp, tags).reshape(n)
        return np.concatenate(list(POOL.map(lambda i: self._eval(f[i:i + CHUNK], disp, tags), range(0, len(f), CHUNK)))).reshape(n)

    def _eval(self, p, disp, tags):
        d = np.full(p.shape[:-1], 9., F)
        for q in self.parts:
            if tags is not None and q[5] not in tags: continue
            e = self.one(q, p)
            if q[4] == "add": d = smin(d, e, q[3])
            elif q[4] == "cut": d = -smin(-d, e, q[3])
            elif q[4] == "groove": d = d + q[3] * np.exp(-np.maximum(e, 0) ** 2 / (.35 * q[3]) ** 2 * .5) * 1.
        if disp and self.disp is not None: d = d - self.disp(p)
        return d

    def tag(self, p, *tags):
        d = np.full(p.shape[:-1], 9., F)
        for q in self.parts:
            if q[5] in tags: d = np.minimum(d, self.one(q, p))
        return d

    def grad(self, p, e=.004, disp=True):
        k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], F); g = 0
        for i in range(4): g = g + k[i] * self(p + k[i] * e, disp)[..., None]
        return norm(g)

    def bone_dist(self, p, bones):
        d = np.full((len(p), len(bones)), 9., F)
        for q in self.parts:
            if q[4] == "add" and q[1] in bones: j = bones.index(q[1]); d[:, j] = np.minimum(d[:, j], self.one(q, p))
        return d


def surface(f, lo, hi, h):
    """Naive surface nets; returns vertices and outward quads."""
    ax = [np.arange(l, u + h, h, F) for l, u in zip(lo, hi)]; n = [len(a) for a in ax]
    D = np.empty(n, F); yz = np.stack(np.meshgrid(ax[1], ax[2], indexing="ij"), -1)
    for i in range(0, n[0], 8):
        xs = ax[0][i:i + 8]; P = np.empty((len(xs), n[1], n[2], 3), F); P[..., 0] = xs[:, None, None]; P[..., 1:] = yz; D[i:i + 8] = f(P)
    S = D < 0; m = [k - 1 for k in n]; cnt = np.zeros(m, F); acc = np.zeros(m + [3], F)
    for a in range(3):
        d0 = np.moveaxis(D, a, 0); x = S.swapaxes(0, a)[:-1] != S.swapaxes(0, a)[1:]
        x = np.moveaxis(S, a, 0); x = x[:-1] != x[1:]; t = np.where(x, d0[:-1] / np.where(x, d0[:-1] - d0[1:], 1), 0)
        x = np.moveaxis(x, 0, a); t = np.moveaxis(t, 0, a); o = [q for q in range(3) if q != a]
        for u in (0, 1):
            for v in (0, 1):
                s = [slice(None)] * 3; s[o[0]] = slice(u, u + m[o[0]]); s[o[1]] = slice(v, v + m[o[1]]); s = tuple(s)
                cnt += x[s]; acc[..., a] += t[s]; acc[..., o[0]] += u * x[s]; acc[..., o[1]] += v * x[s]
    act = cnt > 0; idx = -np.ones(m, int); idx[act] = np.arange(act.sum())
    verts = (np.argwhere(act) + acc[act] / cnt[act][:, None]) * h + np.array(lo); quads = []
    for a in range(3):
        o = [(a + 1) % 3, (a + 2) % 3]; x = np.moveaxis(S, a, 0); q = np.argwhere(np.moveaxis(x[:-1] != x[1:], 0, a)); q = q[(q[:, o[0]] > 0) & (q[:, o[1]] > 0) & (q[:, o[0]] < m[o[0]]) & (q[:, o[1]] < m[o[1]])]
        e = np.zeros((1, 3), int); u = e.copy(); u[0, o[0]] = 1; v = e.copy(); v[0, o[1]] = 1
        c = [idx[tuple((q - w).T)] for w in (u + v, v, e, u)]; f4 = np.stack(c, 1); flip = ~S[tuple(q.T)]; f4[flip] = f4[flip][:, ::-1]; quads.append(f4)
    return verts.astype(F), np.concatenate(quads)


def snap(f, v, steps=3, e=.004, lock_x=None):
    for _ in range(steps):
        n = f.grad(v, e); v = v - n * np.clip(f(v), -.03, .03)[:, None]
        if lock_x is not None: v[lock_x, 0] = 0
    return v


def halve_and_thin(verts, quads, target, weight=None, angle=66, margin=.004, name="beast"):
    """Keep x >= 0, collapse to `target` triangles (weight 0..1 keeps detail), unwrap."""
    import bpy, bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new(name); me.from_pydata(verts.tolist(), [], quads.tolist()); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    n = len(me.polygons); co = np.array([v.co for v in me.vertices], F)
    if weight is not None:
        g = ob.vertex_groups.new(name="keep"); w = np.clip(weight(co), 0, 1) * .93
        for lvl in np.unique(np.round(w * 20)): g.add(np.nonzero(np.round(w * 20) == lvl)[0].tolist(), float(lvl) / 20, "REPLACE")
    for k in range(6):
        now = len(me.polygons)
        if now < target * 1.08: break
        mod = ob.modifiers.new("d", "DECIMATE"); mod.ratio = max(target / now, .12 if k == 0 else .5)
        if weight is not None: mod.vertex_group = "keep"; mod.invert_vertex_group = True; mod.vertex_group_factor = 1.
        bpy.ops.object.modifier_apply(modifier="d")
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.uv.smart_project(angle_limit=np.radians(angle), island_margin=margin, area_weight=.2, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    co = np.array([v.co for v in me.vertices], F); tri = np.array([p.vertices[:] for p in me.polygons]); uv = np.array([d.uv for d in me.uv_layers.active.data], F).reshape(-1, 3, 2)
    print(f"  thinned {n} -> {len(tri)}"); return co, tri, uv


def raster(uvt, size, pad=6):
    """Texel map: triangle index and barycentrics for every covered texel."""
    T = -np.ones((size, size), int); B = np.zeros((size, size, 3), F); P = uvt * size - .5
    for i, t in enumerate(P):
        lo = np.maximum(np.floor(t.min(0)) - 1, 0).astype(int); hi = np.minimum(np.ceil(t.max(0)) + 2, size).astype(int)
        if (hi <= lo).any(): continue
        x, y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); a, b, c = t; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9: continue
        w1 = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / d; w2 = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / d; w = np.stack([1 - w1 - w2, w1, w2], -1)
        e = 1.1 / max(np.abs(t - t.mean(0)).max(), 1.5); ok = (w > -e).all(-1); s = T[lo[1]:hi[1], lo[0]:hi[0]]; bb = B[lo[1]:hi[1], lo[0]:hi[0]]
        better = ok & ((s < 0) | (w.min(-1) > bb.min(-1))); s[better] = i; bb[better] = w[better]
    return T, B


def fill(img, mask):
    """Bleed colours into the empty texels so mipmaps stay clean."""
    i = ndimage.distance_transform_edt(~mask, return_distances=False, return_indices=True); return img[tuple(i)]


def ao_field(f, p, n, reach=.35, floor_y=None):
    """Occlusion read from the field itself along a small fan of directions."""
    t = norm(np.cross(n, np.where(np.abs(n[..., 1:2]) < .9, V(0, 1, 0), V(1, 0, 0)))); b = np.cross(n, t); s = 0.; w = 0.
    dirs = [(0, 0)] + [(.75, a) for a in np.arange(5) * np.pi * 2 / 5]
    for sn, a in dirs:
        d = n * np.sqrt(1 - sn * sn) + (t * np.cos(a) + b * np.sin(a)) * sn
        for q in (.12, .3, .62, 1.):
            r = reach * q; e = f(p + d * r + n * .004, False)
            if floor_y is not None: e = np.minimum(e, (p + d * r)[..., 1] - floor_y)
            k = 1. / (1 + 2 * q); s = s + k * np.clip(e / (r * .8), 0, 1); w += k
    return s / w


def lic(p, flow, freq, length, steps=11, k=0, bend=None):
    """Noise smeared along the flow: combed hairs."""
    s = 0
    for i in range(steps):
        t = (i / (steps - 1) - .5) * length; s = s + noise(p + flow * t, freq, k, order=1)
    return s / steps


def save_webp(name, arr, q=82):
    from PIL import Image
    a = (np.clip(arr, 0, 1) * 255 + .5).astype(np.uint8); Image.fromarray(a).save(out(name), quality=q, method=6); print("  ", name, os.path.getsize(out(name)) // 1024, "KB")


# ------------------------------------------------------------------ rig and clips
class Rig:
    """Bones rest without rotation, so a pose is written in the animal's own axes."""
    def __init__(self, bones):
        self.names = []; self.parent = []; self.pos = []
        for n, par, p in bones:
            for s in ((("_L", 1), ("_R", -1)) if n.endswith("*") else (("", 1),)):
                b = n.rstrip("*"); q = (par or "").rstrip("*") + (s[0] if (par or "").endswith("*") else "")
                self.names.append(b + s[0]); self.parent.append(self.names.index(q) if par else -1); self.pos.append((p[0] * s[1], p[1], p[2]))
        self.pos = np.array(self.pos, float); self.ix = {n: i for i, n in enumerate(self.names)}

    def pose(self): return Pose(self)

    def weights(self, body, v, tri, sharp=3., eps=.03, iters=6, extra=None):
        """Closeness to each bone's own parts, then relaxed over the surface."""
        W = 1 / (np.maximum(body.bone_dist(v, self.names), 0) + eps) ** sharp; W[body.bone_dist(v, self.names) > 8] = 0
        if extra is not None: W = extra(v, W)
        W /= W.sum(1, keepdims=True); return relax(W, tri, iters)


def relax(W, tri, iters):
    from scipy.sparse import coo_matrix
    n = len(W); e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr(); A.data[:] = 1
    d = np.maximum(np.asarray(A.sum(1)), 1)
    for _ in range(iters): W = .5 * W + .5 * (A @ W) / d
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


class Pose:
    def __init__(self, rig): self.r = rig; n = len(rig.names); self.L = np.tile(np.eye(3), (n, 1, 1)); self.t = np.zeros((n, 3)); self.s = np.ones((n, 3)); self.G = None
    def rot(self, b, x=0, y=0, z=0):
        for q, sg in ((b, 1),) if b in self.r.ix else ((b + "_L", 1), (b + "_R", -1)): i = self.r.ix[q]; self.L[i] = euler(x, y * sg, z * sg) @ self.L[i]
        return self
    def move(self, b, x=0, y=0, z=0): self.t[self.r.ix[b]] += (x, y, z); return self
    def scale(self, b, x, y=None, z=None):
        for q in (b,) if b in self.r.ix else (b + "_L", b + "_R"): self.s[self.r.ix[q]] *= (x, y or x, z or x)
        return self
    def fk(self):
        r = self.r; n = len(r.names); R = np.zeros((n, 3, 3)); P = np.zeros((n, 3))
        for i in range(n):
            p = r.parent[i]
            if p < 0: R[i] = self.L[i]; P[i] = r.pos[i] + self.t[i]
            else: R[i] = R[p] @ self.L[i]; P[i] = P[p] + R[p] @ (r.pos[i] - r.pos[p] + self.t[i])
        return R, P
    def aim(self, b, R): """Give bone b the global rotation R."""; i = self.r.ix[b]; G, _ = self.fk(); p = self.r.parent[i]; self.L[i] = (G[p].T if p >= 0 else np.eye(3)) @ R; return self
    def ik(self, a, b, c, target, pole, end=None):
        """Two bones a-b reach so that c's joint lands on target, knee towards pole."""
        r = self.r; ia, ib, ic = r.ix[a], r.ix[b], r.ix[c]; _, P = self.fk(); A = P[ia]; l1 = np.linalg.norm(r.pos[ib] - r.pos[ia]); l2 = np.linalg.norm(r.pos[ic] - r.pos[ib])
        d = np.asarray(target, float) - A; L = np.linalg.norm(d); L2 = np.clip(L, abs(l1 - l2) + .01, (l1 + l2) * .995); d = d / max(L, 1e-6)
        x = (l1 * l1 - l2 * l2 + L2 * L2) / (2 * L2); h = np.sqrt(max(l1 * l1 - x * x, 0)); q = np.asarray(pole, float); q = q - d * (q @ d); q /= max(np.linalg.norm(q), 1e-6); K = A + d * x + q * h; T = A + d * L2
        rest_n = np.cross(r.pos[ib] - r.pos[ia], r.pos[ic] - r.pos[ib]); new_n = np.cross(K - A, T - K)
        fr = lambda u, n: np.stack([u / np.linalg.norm(u), np.cross(n / np.linalg.norm(n), u / np.linalg.norm(u)), n / np.linalg.norm(n)], 1)
        R1 = fr(K - A, new_n) @ fr(r.pos[ib] - r.pos[ia], rest_n).T; R2 = fr(T - K, new_n) @ fr(r.pos[ic] - r.pos[ib], rest_n).T
        self.aim(a, R1); self.aim(b, R2)
        if end is not None: self.aim(c, end)
        return self


class Writer(Glb):
    """Glb in compact numbers (KHR_mesh_quantization), with tangents and scale tracks."""
    def __init__(self, name): super().__init__(name); self.j["extensionsUsed"] = ["KHR_mesh_quantization"]      # Godot reads these types but refuses the file if the extension is marked required

    def pack(self, a, kind, ct, stride=0):
        i = self.acc(a, kind, ct, 34962, True)
        if stride: self.j["bufferViews"][-1]["byteStride"] = stride
        return i

    def dirs(self, v):                                                       # unit vectors as signed bytes, padded to four
        q = np.zeros((len(v), 4), np.int8); q[:, :v.shape[1]] = np.round(np.clip(v, -1, 1) * 127); i = self.pack(q, "VEC4", 5120)
        if v.shape[1] == 3: self.j["accessors"][i]["type"] = "VEC3"; self.j["bufferViews"][-1]["byteStride"] = 4
        return i

    def mesh(self, name, prims):
        out = []
        for p in prims:
            at = {"POSITION": self.acc(p["pos"].astype(F), "VEC3", 5126, 34962, minmax=True), "NORMAL": self.dirs(norm(p["nrm"])), "TEXCOORD_0": self.pack(np.round(np.clip(p["uv"], 0, 1) * 65535).astype(np.uint16), "VEC2", 5123)}
            if "tan" in p: at["TANGENT"] = self.dirs(np.concatenate([norm(p["tan"][:, :3]), p["tan"][:, 3:]], 1))
            if "col" in p: at["COLOR_0"] = self.pack(np.clip(p["col"] * 255 + .5, 0, 255).astype(np.uint8), "VEC4", 5121)
            k = np.argsort(-p["W"], 1)[:, :4]; w = np.take_along_axis(p["W"], k, 1); w = w / w.sum(1, keepdims=True); q = np.floor(w * 255 + .5).astype(int); q[:, 0] += 255 - q.sum(1); k[q == 0] = 0
            at["JOINTS_0"] = self.acc(k.astype(np.uint8), "VEC4", 5121, 34962); at["WEIGHTS_0"] = self.pack(q.astype(np.uint8), "VEC4", 5121)
            big = len(p["pos"]) > 65000
            out.append({"attributes": at, "indices": self.acc(p["tri"].reshape(-1).astype(np.uint32 if big else np.uint16), "SCALAR", 5125 if big else 5123, 34963), "material": self.mat(p["mat"])})
        self.j["meshes"].append({"name": name, "primitives": out}); self.j["nodes"].append({"name": name, "mesh": len(self.j["meshes"]) - 1, "skin": 0}); self.j["nodes"][self.arm]["children"].append(len(self.j["nodes"]) - 1)

    def rig(self, rig): self.skeleton(rig.names, rig.parent, rig.pos, np.tile(np.eye(3), (len(rig.names), 1, 1))); self.r = rig

    def clips(self, todo):
        """todo: (name, seconds, pose_at(u), fps). Every bone that moves in any clip is written in all of them, so nothing is left over from the last one."""
        from scipy.spatial.transform import Rotation
        got = []; used = set(); nb = len(self.r.names)
        for name, sec, fn, fps in todo:
            n = max(2, int(round(sec * fps)) + 1); ps = [fn(i / (n - 1)) for i in range(n)]; tr = {}
            for b in range(nb):
                q = Rotation.from_matrix(np.stack([p.L[b] for p in ps])).as_quat()
                for i in range(1, n):
                    if q[i] @ q[i - 1] < 0: q[i] = -q[i]
                p0 = self.r.pos[b] - (self.r.pos[self.r.parent[b]] if self.r.parent[b] >= 0 else 0); t = np.stack([p.t[b] for p in ps]); s = np.stack([p.s[b] for p in ps]); tr[b, "rotation"], tr[b, "translation"], tr[b, "scale"] = q, p0 + t, s
                if np.abs(np.abs(q[:, 3]) - 1).max() > 1e-8: used.add((b, "rotation"))
                if np.abs(t).max() > 1e-5: used.add((b, "translation"))
                if np.abs(s - 1).max() > 1e-4: used.add((b, "scale"))
            got.append((name, sec, n, tr))
        zero = self.acc(np.zeros(1, F), "SCALAR", 5126, minmax=True)
        for name, sec, n, tr in got:
            T = self.acc(np.linspace(0, sec, n).astype(F), "SCALAR", 5126, minmax=True); S, C = [], []
            for b, path in sorted(used):
                v = tr[b, path]; still = np.ptp(v, 0).max() < 2e-4; v = v[:1] if still else v
                if still:                                                    # Godot throws away a track that equals the rest pose, and the last clip's pose would stay
                    rest = {"rotation": [0, 0, 0, 1], "scale": [1, 1, 1]}.get(path, self.r.pos[b] - (self.r.pos[self.r.parent[b]] if self.r.parent[b] >= 0 else 0))
                    if np.abs(v - rest).max() < 1e-3: v = v + ([.0025, 0, 0, 0] if path == "rotation" else [.0004, .0004, .0004])
                o = self.acc(np.round(np.clip(v, -1, 1) * 32767).astype(np.int16), "VEC4", 5122, norm=True) if path == "rotation" else self.acc(v.astype(F), "VEC3", 5126)
                C.append({"sampler": len(S), "target": {"node": self.bones[b], "path": path}}); S.append({"input": zero if still else T, "output": o, "interpolation": "LINEAR"})
            self.j.setdefault("animations", []).append({"name": name, "samplers": S, "channels": C})


def ball(c, r, axis, bones, bone, mat, seg=20, rings=14, cap=np.pi, uv_scale=1., squash=(1, 1, 1), half=False):
    """A sphere (or cap of it) facing `axis`, uv centred on the axis like an eye."""
    z = norm(V(*axis)); x = norm(np.cross(V(0, 1, 0), z)); y = np.cross(z, x); th = np.linspace(0, cap, rings + 1); ph = np.linspace(0, np.pi * (1 if half else 2), seg + 1)
    T, P = np.meshgrid(th, ph, indexing="ij"); d = np.stack([np.sin(T) * np.cos(P), np.sin(T) * np.sin(P), np.cos(T)], -1).reshape(-1, 3); n = d[:, :1] * x + d[:, 1:2] * y + d[:, 2:] * z
    uv = .5 + .5 * uv_scale * (T.reshape(-1, 1) / (np.pi / 2)) * np.stack([np.cos(P), -np.sin(P)], -1).reshape(-1, 2); i = np.arange(rings)[:, None] * (seg + 1) + np.arange(seg)[None]; i = i.reshape(-1)
    tri = np.concatenate([np.stack([i, i + seg + 1, i + seg + 2], 1), np.stack([i, i + seg + 2, i + 1], 1)]); W = np.zeros((len(n), len(bones)), F); W[:, bones.index(bone)] = 1
    keep = np.linalg.norm(np.cross(n[tri[:, 1]] - n[tri[:, 0]], n[tri[:, 2]] - n[tri[:, 0]]), axis=1) > 1e-7
    s = V(*squash); tan = np.concatenate([np.tile(x, (len(n), 1)), np.ones((len(n), 1), F)], 1); t3 = tan[:, :3] - n * (tan[:, :3] * n).sum(1, keepdims=True); tan[:, :3] = norm(t3 + 1e-5)
    return {"mat": mat, "pos": V(*c) + n * r * s, "nrm": norm(n / s), "uv": uv, "tan": tan, "tri": tri[keep], "W": W, "col": np.ones((len(n), 4), F)}


def tube(pts, radii, bones, W, mat, seg=6, flat=1., uv=None, col=(1, 1, 1, 1), tip=False):
    """A swept round (or flattened) strip: whiskers, feelers, claws. W: (n, bones) or a bone name."""
    pts = np.asarray(pts, F); n = len(pts); r = np.asarray(radii, F); d = norm(np.gradient(pts, axis=0)); up = V(0, 1, 0) if abs(d[0][1]) < .9 else V(0, 0, 1); x = norm(np.cross(up, d)); y = np.cross(d, x); a = np.linspace(0, 2 * np.pi, seg + 1)
    nr = x[:, None] * np.cos(a)[None, :, None] * flat + y[:, None] * np.sin(a)[None, :, None]; pos = pts[:, None] + nr * r[:, None, None]; nn = norm(x[:, None] * np.cos(a)[None, :, None] / max(flat, .1) + y[:, None] * np.sin(a)[None, :, None])
    i = (np.arange(n - 1)[:, None] * (seg + 1) + np.arange(seg)[None]).reshape(-1); tri = np.concatenate([np.stack([i, i + 1, i + seg + 2], 1), np.stack([i, i + seg + 2, i + seg + 1], 1)])
    if isinstance(W, str): w = np.zeros((n, len(bones)), F); w[:, bones.index(W)] = 1; W = w
    u = np.stack(np.broadcast_arrays(np.linspace(0, 1, seg + 1)[None], np.linspace(0, 1, n)[:, None]), -1) if uv is None else np.broadcast_to(np.array(uv, F), (n, seg + 1, 2))
    return {"mat": mat, "pos": pos.reshape(-1, 3), "nrm": nn.reshape(-1, 3), "uv": u.reshape(-1, 2), "tan": np.concatenate([np.repeat(d[:, None], seg + 1, 1).reshape(-1, 3), np.ones((n * (seg + 1), 1), F)], 1), "tri": tri, "W": np.repeat(W[:, None], seg + 1, 1).reshape(-1, W.shape[1]), "col": np.tile(np.array(col, F), (n * (seg + 1), 1))}


def flip(p, rig):
    """The right-hand copy of a left-hand part."""
    q = dict(p); M = V(-1, 1, 1); q["pos"] = p["pos"] * M; q["nrm"] = p["nrm"] * M; q["tri"] = p["tri"][:, ::-1]
    if "tan" in p: q["tan"] = p["tan"] * V(-1, 1, 1, -1)
    sw = [rig.ix[n[:-2] + ("_R" if n.endswith("_L") else "_L")] if n[-2:] in ("_L", "_R") else i for i, n in enumerate(rig.names)]; q["W"] = p["W"][:, sw]; return q


def join(*ps):
    ps = [q for p in ps for q in (p if isinstance(p, list) else [p])]; o = {"mat": ps[0]["mat"]}; n = np.cumsum([0] + [len(p["pos"]) for p in ps])
    for k in ("pos", "nrm", "uv", "tan", "col", "W"): o[k] = np.concatenate([np.asarray(p[k], F) for p in ps])
    o["tri"] = np.concatenate([p["tri"] + n[i] for i, p in enumerate(ps)]); return o


class Skin:
    """One meshed, unwrapped and mirrored body, ready to be painted and weighted."""
    def __init__(self, body, rig, lo, hi, h, tris, keep=None, size=1024, flow=None, name="beast", angle=66, eps=.004, sharp=3., weps=.03, relaxing=6, extra=None):
        t0 = time.time(); self.body, self.rig, self.size, self.e = body, rig, size, eps
        v, q = surface(lambda p: body(p), (-h * 2.5, lo[1], lo[2]), hi, h); print("  field", len(v), round(time.time() - t0, 1), "s")
        co, tri, uv = halve_and_thin(v, q, tris, keep, angle, name=name); edge = co[:, 0] < 1e-4; co = snap(body, co, 4, eps, edge)
        self.uvt = uv.copy(); self.n_co = body.grad(co, eps * 2, False); self.n_co[edge, 0] = 0; self.n_co = norm(self.n_co)
        fl = flow(co, self.n_co) if flow else np.tile(V(0, 0, -1), (len(co), 1)); fl = fl - self.n_co * (fl * self.n_co).sum(1, keepdims=True); self.lean = np.clip(np.linalg.norm(fl, axis=1), 0, 1); fl[edge, 0] = 0; self.flow = norm(fl + 1e-5)
        W = rig.weights(body, co, tri, sharp, weps, 0, extra)
        full_co, full_tri, m = self._weld(co, tri, edge); sw = [rig.ix[n[:-2] + ("_R" if n.endswith("_L") else "_L")] if n[-2:] in ("_L", "_R") else i for i, n in enumerate(rig.names)]
        FW = np.zeros((len(full_co), W.shape[1])); FW[m] = W[:, sw]; FW[:len(co)] = W; FW[np.nonzero(edge)[0]] = .5 * (W[edge] + W[edge][:, sw]); self.W = relax(FW, full_tri, relaxing)[:len(co)]
        self.co, self.tri, self.edge = co, tri, edge; self._texels(); print("  ready", len(co), "points", len(tri) * 2, "triangles", round(time.time() - t0, 1), "s")

    def _weld(self, co, tri, edge):
        m = np.arange(len(co)) + len(co); m[edge] = np.nonzero(edge)[0]; full = np.concatenate([co, co * V(-1, 1, 1)]); return full, np.concatenate([tri, m[tri][:, ::-1]]), m

    def _texels(self):
        T, B = raster(self.uvt, self.size); self.mask = T >= 0; t = self.tri[T[self.mask]]; b = B[self.mask]; lerp = lambda a: (a[t] * b[..., None]).sum(1)
        self.p0 = lerp(self.co).astype(F); self.N = norm(lerp(self.n_co)).astype(F); f = lerp(self.flow); self.T = norm(f - self.N * (f * self.N).sum(1, keepdims=True)).astype(F); self.B = np.cross(self.N, self.T).astype(F)
        p = self.p0.copy()
        for _ in range(2): p = p - self.N * np.clip(self.body(p), -.02, .02)[:, None]
        self.p = p

    def normals(self, height=None, eps=None, strength=1.):
        """Field relief plus an optional fine height(p), as seen in the thinned mesh's own frame. Returns xy 0..1."""
        e = eps or self.e; n = self.body.grad(self.p, e)
        if height is not None:
            h0 = height(self.p); n = norm(n - self.T * ((height(self.p + self.T * e) - h0) / e * strength)[:, None] - self.B * ((height(self.p + self.B * e) - h0) / e * strength)[:, None])
        z = np.maximum((n * self.N).sum(1), .15); return np.stack([(n * self.T).sum(1), (n * self.B).sum(1)], 1) / np.sqrt(((n * self.T).sum(1)) ** 2 + ((n * self.B).sum(1)) ** 2 + z * z)[:, None] * .5 + .5

    def image(self, cols):
        im = np.zeros((self.size, self.size, cols.shape[1]), F); im[self.mask] = cols; return fill(im, self.mask)

    def prim(self, mat, col, pick=None):
        """Split on uv seams, mirror, and hand over as a writer prim. col: (n, 4) per point; pick chooses triangles."""
        tri = self.tri if pick is None else self.tri[pick]; uvt = self.uvt if pick is None else self.uvt[pick]
        key = np.concatenate([tri.reshape(-1, 1), np.round(uvt.reshape(-1, 2) * 8192).astype(int)], 1); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); v = tri.reshape(-1)[first]; inv = inv.reshape(-1, 3)
        p = {"mat": mat, "pos": self.co[v], "nrm": self.n_co[v], "uv": uvt.reshape(-1, 2)[first], "tan": np.concatenate([self.flow[v], np.ones((len(v), 1), F)], 1), "tri": inv, "W": self.W[v], "col": col[v]}
        return join(p, flip(p, self.rig))
