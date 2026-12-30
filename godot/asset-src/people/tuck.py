"""Settles the layers of finished clothes. Cloth that lies under other cloth (a coat under its belt, a
chemise under the sleeve) is moved a few millimetres in and made to bend with what lies over it, so
that nothing pokes through when somebody moves; a hem crushed into shards by a belt is smoothed first.
Changes positions, normals and skin weights inside the .glb; the number of points stays the same.
  python tuck.py            every person listed in LAYERS
  python tuck.py javier     one of them"""
import json, os, struct, sys
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/people/")
SIZE = {5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}
# who: [(under, over, how far in, how near counts, smooth?)]  regions by number, as in the vertex colours
LAYERS = {
    "body_woman_goodwife": [(1, 0, .007, .022, False), (0, 2, .004, .020, False)],
    "later/body_oldwoman_goodwife": [(1, 0, .007, .022, False), (0, 2, .004, .020, False)],
    "body_woman_maid": [(1, 0, .006, .020, False), (0, 2, .005, .020, False)],
    "later/body_woman_worker_f": [(1, 0, .006, .020, False)],
    "body_man_labourer": [(0, 1, .006, .022, False)],
    "body_man_tradesman": [(0, 1, .006, .022, False)],
}

# who: (region of the coat, region of the belts). Run once on a freshly built figure
BELTED = {"javier": (0, 4)}

# whose skin lies deeper under the shirt
SINK = {"body_woman_maid": (.009, .030), "later/body_stout_baker": (.016, .010), "later/head_otto": (.016, .006, "later/body_stout_baker")}
# who: region of the shawl, drawn anew
SHAWLS = {"body_woman_goodwife": 2, "later/body_oldwoman_goodwife": 2}


def norm(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


class File:
    def __init__(self, path):
        self.path, self.f = path, bytearray(open(path, "rb").read()); n = struct.unpack("<I", self.f[12:16])[0]; self.j = json.loads(self.f[20:20 + n]); self.base = 28 + n

    def view(self, i):
        a = self.j["accessors"][i]; v = self.j["bufferViews"][a["bufferView"]]; k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        return np.frombuffer(self.f, SIZE[a["componentType"]], a["count"] * k, self.base + v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)

    def pack(self, body):
        while len(body) % 4: body += b"\0"
        self.j["buffers"][0]["byteLength"] = len(body); t = json.dumps(self.j, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4)
        self.f = bytearray(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(body)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(body), b"BIN\0") + bytes(body)); self.base = 28 + len(t)

    def save(self): open(self.path, "wb").write(self.f)


def samples(P, T, W, step=.006):
    """Points all over a sheet, with the sheet's normal and weights there."""
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; g = np.cross(b - a, c - a); n = max(1, 0); o, nn, w = [], [], []; e = np.maximum.reduce([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1)]); k = np.clip(np.ceil(e / step), 1, 8).astype(int)
    for q in np.unique(k):
        s = k == q
        for i in range(q + 1):
            for j in range(q + 1 - i):
                u, v = i / q, j / q; r = 1 - u - v; o.append(a[s] * r + b[s] * u + c[s] * v); nn.append(g[s]); w.append(W[T[s, 0]] * r + W[T[s, 1]] * u + W[T[s, 2]] * v)
    return np.concatenate(o), norm(np.concatenate(nn)), np.concatenate(w)


def settle(name, dry=False):
    F = File(HERE + name + ".glb"); nb = len(F.j["skins"][0]["joints"])
    for m in F.j["meshes"]:
        for p in m["primitives"]:
            if F.j["materials"][p["material"]]["name"] != "Cloth": continue
            at = p["attributes"]; P = F.view(at["POSITION"]); N = F.view(at["NORMAL"]); J = F.view(at["JOINTS_0"]); Wq = F.view(at["WEIGHTS_0"]); T = F.view(p["indices"]).reshape(-1, 3).astype(int); T = T[(T[:, 0] != T[:, 1])]; C = F.view(at["COLOR_0"]); reg = np.round(C[:, 1] / (255. if C.dtype == np.uint8 else 65535.) * 8).astype(int)
            full = 255. if Wq.dtype == np.uint8 else 65535. if Wq.dtype == np.uint16 else 1.; X, inv = np.unique(P.round(5), axis=0, return_inverse=True); inv = inv.reshape(-1); X = X.astype(float); X[inv] = P; W = np.zeros((len(P), nb)); np.add.at(W, (np.arange(len(P))[:, None], J.astype(int)), Wq / full); w = np.zeros((len(X), nb)); w[inv] = W; r = np.zeros(len(X), int); r[inv] = reg; t = inv[T]; r3 = reg[T[:, 0]]
            q = [(np.array(F.view(k["attributes"]["POSITION"]), float), np.array(F.view(k["attributes"]["NORMAL"]), float)) for mm in F.j["meshes"] for k in mm["primitives"] if F.j["materials"][k["material"]]["name"] != "Cloth"]; bare = np.concatenate([a for a, _ in q]) if q else X[:0]; bn = norm(np.concatenate([b for _, b in q])) if q else X[:0]; skin = cKDTree(bare) if len(bare) else None
            X0 = X.copy(); vn = np.zeros_like(X); vn[inv] = N; hit = np.zeros(len(X), bool); neww = {}
            for under, over, depth, near, smooth in LAYERS[name]:
                to = t[r3 == over]; g = np.cross(X[to[:, 1]] - X[to[:, 0]], X[to[:, 2]] - X[to[:, 0]]); to = to[np.linalg.norm(g, axis=1) > 1e-10]; S, Sn, Sw = samples(X, to, w); mid = np.zeros_like(S); axis = S - np.stack([0 * S[:, 0], S[:, 1], 0 * S[:, 0]], 1)
                u = np.unique(t[r3 == under]); tree = cKDTree(S); d, i = tree.query(X[u])
                if smooth:
                    e = t[r3 == under]; e = np.concatenate([e[:, [0, 1]], e[:, [1, 2]], e[:, [2, 0]]]); A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(X), len(X))).tocsr(); A.data[:] = 1; deg = np.maximum(np.asarray(A.sum(1)).ravel(), 1); k = np.zeros(len(X)); k[u] = np.clip((.065 - d) / .03, 0, 1)
                    for it in range(24): X = X + (k * (.55 if it % 2 == 0 else -.52 if it < 16 else .55))[:, None] * (diags(1 / deg) @ A @ X - X)
                    hit |= k > 0; d, i = tree.query(X[u])
                # which way is out: away from the under cloth's own body side
                q = d < near; uu, ii = u[q], i[q]; out = Sn[ii]; ref = vn[uu]; out = np.where((out * ref).sum(1, keepdims=True) < 0, -out, out); s = ((X[uu] - S[ii]) * out).sum(1); side = np.linalg.norm(X[uu] - S[ii] - s[:, None] * out, axis=1); ok = (side < .009) & ((Sn[ii] * ref).sum(1).__abs__() > .35)
                uu, ii, out, s = uu[ok], ii[ok], out[ok], s[ok]; low = np.array([S[j_].copy() for j_ in []]); push = np.maximum(0, s + depth); far = push > .045; push[far] = 0
                print(f"{name}: {under} under {over}: {len(uu)} points covered, {(s > -.0005).sum()} stood out by up to {1000 * s.max() if len(s) else 0:.0f} mm")
                X[uu] -= push[:, None] * out; hit[uu] |= push > 0
                if len(bare):                                                                 # not into the skin: there what lies over it gives way
                    dd, jj = skin.query(X[uu]); h = ((X[uu] - bare[jj]) * bn[jj]).sum(1); z = (dd < .03) & (h < .0015); X[uu[z]] += bn[jj[z]] * (.0015 - h[z])[:, None]
                tu = t[r3 == under]; g = np.cross(X[tu[:, 1]] - X[tu[:, 0]], X[tu[:, 2]] - X[tu[:, 0]]); tu = tu[np.linalg.norm(g, axis=1) > 1e-10]; U, Un, _ = samples(X, tu, w); f = vn[tu].mean(1); un = np.unique(to); du, iu = cKDTree(U).query(X[un]); nn = Un[iu]; nn = np.where((nn * vn[un]).sum(1, keepdims=True) < 0, -nn, nn); h = ((X[un] - U[iu]) * nn).sum(1); z = (du < .020) & (h < .0025) & (h > -.018) & (np.abs((Un[iu] * vn[un]).sum(1)) > .5); X[un[z]] += nn[z] * (.0025 - h[z])[:, None]; print(f"  {z.sum()} points of {over} lifted")
                for a, b_ in zip(uu, ii): neww[a] = Sw[b_]
            if dry: continue
            mv = np.linalg.norm(X - X0, axis=1) > 1e-6; P2 = np.array(P); ch = mv[inv]; P2[ch] = X[inv][ch]; P[:] = P2
            g = np.cross(X[t[:, 1]] - X[t[:, 0]], X[t[:, 2]] - X[t[:, 0]]); near_ = np.zeros(len(X), bool); near_[t[mv[t].any(1)]] = True; vv = np.zeros((len(X), 9, 3))
            for c_ in range(3): np.add.at(vv, (t[:, c_], r3), g)
            q = near_[inv]; new = norm(vv[inv, reg]); flip = (new * N).sum(1) < 0; new[flip] *= -1; good = q & (np.linalg.norm(vv[inv, reg], axis=1) > 1e-12); N2 = np.array(N); N2[good] = new[good]; N[:] = N2
            Jn, Wn = np.array(J), np.array(Wq); idx = np.array([neww.get(x) is not None for x in inv])
            for a in np.where(idx)[0]:
                b_ = .25 * w[inv[a]] + .75 * neww[inv[a]]; o = np.argsort(-b_)[:4]; z = b_[o] / b_[o].sum(); z = np.round(z * full) if full > 1 else z
                if full > 1: z[0] += full - z.sum()
                Jn[a], Wn[a] = o, z
            J[:], Wq[:] = Jn, Wn; print(f"  {mv.sum()} moved, {idx.sum()} bend with what covers them")
    if not dry: F.save()


def sink(name, depth=.009, rim=.030, under=None):
    """Skin that cloth covers everywhere round it goes a little deeper, so no shoulder shows through a shirt."""
    F = File(HERE + name + ".glb"); cloth, bare = [], []
    for m in F.j["meshes"]:
        for p in m["primitives"]: (cloth if F.j["materials"][p["material"]]["name"] == "Cloth" else bare).append(p)
    G = File(HERE + under + ".glb") if under else F; pts, edges = [], []                   # a head's neck lies under the shirt of its body
    if under: cloth = [p for m in G.j["meshes"] for p in m["primitives"] if G.j["materials"][p["material"]]["name"] == "Cloth"]
    for p in cloth:
        P = np.array(G.view(p["attributes"]["POSITION"]), float); T = G.view(p["indices"]).reshape(-1, 3).astype(int); T = T[T[:, 0] != T[:, 1]]; X, inv = np.unique(P.round(5), axis=0, return_inverse=True); t = inv.reshape(-1)[T]; e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1); k, n = np.unique(e, axis=0, return_counts=True); b = k[n == 1]; C = G.view(p["attributes"]["COLOR_0"]); reg = np.round(C[:, 1] / (255. if C.dtype == np.uint8 else 65535.) * 8).astype(int); pts.append(samples(P, T, np.zeros((len(P), 1)), .008)[0]); edges.append(.5 * (X[b[:, 0]] + X[b[:, 1]]))
    tree, brim = cKDTree(np.concatenate(pts)), cKDTree(np.concatenate(edges)); c = 0
    for p in bare:
        V, N = F.view(p["attributes"]["POSITION"]), F.view(p["attributes"]["NORMAL"]); P = np.array(V, float); n = norm(np.array(N, float)); d, i = tree.query(P); near = d < .022; far = brim.query(P)[0]; k = np.where(near, np.clip((far - rim * .5) / rim, 0, 1), 0); k = np.where(P[:, 1] < 1.45, k, 0) if under else k; V[:] = P - n * (k * depth)[:, None]; c += (k > 0).sum()
    F.save(); print(f"{name}: {c} points of skin laid deeper")


def grow(F, p, new):
    """Adds points and faces to one piece of a figure: new = {attribute: values}, "indices": faces."""
    tail = bytearray(); at = p["attributes"]; n0 = F.j["accessors"][at["POSITION"]]["count"]; end = len(F.f) - F.base
    for k, i in list(at.items()) + [("indices", p["indices"])]:
        a = F.j["accessors"][i]; old = np.array(F.view(i)); add = np.asarray(new[k]).reshape(-1, old.shape[1]); add = add + n0 if k == "indices" else add; v = np.concatenate([old, add.astype(old.dtype)])
        if k == "indices" and v.max() > 65535: raise SystemExit("too many points")
        while (end + len(tail)) % 4: tail += b"\0"
        F.j["bufferViews"].append({"buffer": 0, "byteOffset": end + len(tail), "byteLength": v.nbytes, "target": 34963 if k == "indices" else 34962}); b = dict(a, bufferView=len(F.j["bufferViews"]) - 1, count=len(v)); b.pop("byteOffset", None)
        if "min" in b: b["min"], b["max"] = v.min(0).tolist(), v.max(0).tolist()
        F.j["accessors"].append(b); q = len(F.j["accessors"]) - 1; tail += v.tobytes()
        if k == "indices": p["indices"] = q
        else: at[k] = q
    F.pack(F.f[F.base:] + tail)


def cuffs(name, coat, start=.186):
    """The end of a sleeve that nobody sees inside a turned-back cuff is taken out, so it can't poke through."""
    F = File(HERE + name + ".glb"); names = [F.j["nodes"][i]["name"] for i in F.j["skins"][0]["joints"]]; IB = np.array(F.view(F.j["skins"][0]["inverseBindMatrices"])).reshape(-1, 4, 4).transpose(0, 2, 1); JP = np.array([np.linalg.inv(m)[:3, 3] for m in IB])
    for m in F.j["meshes"]:
        for p in m["primitives"]:
            if F.j["materials"][p["material"]]["name"] != "Cloth": continue
            at = p["attributes"]; P = np.array(F.view(at["POSITION"]), float); C = F.view(at["COLOR_0"]); reg = np.round(C[:, 1] / (255. if C.dtype == np.uint8 else 65535.) * 8).astype(int); T = F.view(p["indices"]).reshape(-1, 3); live = T[:, 0] != T[:, 1]
            X, inv = np.unique(P.round(5), axis=0, return_inverse=True); inv = inv.reshape(-1); t = inv[T[live & (reg[T[:, 0]] == coat)]]; A = coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), shape=(len(X), len(X))); part = connected_components(A, directed=False)[1][inv]
            for s in "RL":
                a, b = JP[names.index("forearm_" + s)], JP[names.index("hand_" + s)]; ax = norm(b - a); d = P - a; h = d @ ax; r = np.linalg.norm(d - h[:, None] * ax, axis=1); q = (reg == coat) & (r < .1) & (h > .1) & (h < .28); sleeve = [c for c in np.unique(part[q]) if h[q & (part == c)].min() < .15]; out = live & (np.isin(part, sleeve) & q)[T].all(1) & (h[T].max(1) > start); T[out] = T[out][:, :1]; print(f"{name}: {out.sum()} hidden faces of sleeve {s} out")
    F.save()


def plain(name):
    """A spot of the baked map with nothing on it: flat, unshaded, far from any seam."""
    from PIL import Image
    from scipy.ndimage import maximum_filter
    im = np.asarray(Image.open(HERE + name + "_cloth.webp").convert("RGBA")).astype(float) / 255; bad = np.abs(im[..., 0] - .5) + np.abs(im[..., 1] - .5) + .5 * np.abs(im[..., 2] - .97) + 2 * np.maximum(0, .96 - im[..., 3]); bad = maximum_filter(bad, 5); y, x = np.unravel_index(np.argmin(bad), bad.shape); return np.array([(x + .5) / im.shape[1], (y + .5) / im.shape[0]])


def sheet(F, name, p, Q, near, W, out, note, closed, shade):
    """Puts a new smooth sheet of cloth (a grid of points) into a figure in place of the faces `out`."""
    at = p["attributes"]; get = lambda k: np.array(F.view(at[k])); T = F.view(p["indices"]).reshape(-1, 3); P = get("POSITION").astype(float); C0 = get("COLOR_0"); old = T[near].reshape(-1); T[out] = T[out][:, :1]; f0 = np.array(T[near & ~out]) if (near & ~out).sum() > 40 else old.reshape(-1, 3)
    f0 = old.reshape(-1, 3) if len(f0) < 40 else f0; f0 = f0[f0[:, 0] != f0[:, 1]]; Wq = get("WEIGHTS_0"); full = 255. if Wq.dtype == np.uint8 else 65535. if Wq.dtype == np.uint16 else 1.
    du = np.gradient(Q, axis=1); dv = np.gradient(Q, axis=0)
    if closed: du[:, 0] = du[:, -1] = Q[:, 1] - Q[:, -2]
    N = norm(np.cross(du, dv)); mid = Q.mean((0, 1)); N *= np.sign(((Q - mid) * [1, .4, 1] * N).sum(-1).mean()); n = Q.shape[0] * Q.shape[1]; o = np.argsort(-W, 1)[:, :4]; ww = np.take_along_axis(W, o, 1); ww /= ww.sum(1, keepdims=True); ww = np.round(ww * full) if full > 1 else ww
    if full > 1: ww[:, 0] += full - ww.sum(1)
    I = np.arange(n).reshape(Q.shape[:2]); f = np.concatenate([np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:]], -1).reshape(-1, 3), np.stack([I[:-1, :-1], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 3)]); q = Q.reshape(-1, 3); s = np.sign((np.cross(q[f[:, 1]] - q[f[:, 0]], q[f[:, 2]] - q[f[:, 0]]) * N.reshape(-1, 3)[f[:, 0]]).sum(1).sum())
    e = f0; area = np.cross(P[e[:, 1]] - P[e[:, 0]], P[e[:, 2]] - P[e[:, 0]]); sense = np.sign(((area * get("NORMAL")[e[:, 0]]).sum(1) > 0).mean() - .5); f = f if s == sense else f[:, ::-1]; uv = get("TEXCOORD_1"); sc = np.sqrt(np.abs(np.cross(uv[e[:, 1]] - uv[e[:, 0]], uv[e[:, 2]] - uv[e[:, 0]])).sum() / np.linalg.norm(area, axis=1).sum())
    lu = np.concatenate([np.zeros((Q.shape[0], 1)), np.cumsum(np.linalg.norm(np.diff(Q, axis=1), axis=2), 1)], 1).mean(0); lv = np.concatenate([np.zeros((1, Q.shape[1])), np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=2), 0)], 0).mean(1); new = {}; pts = np.unique(old); ni = pts[cKDTree(P[pts]).query(q)[1]]
    for K in at:
        if K == "POSITION": new[K] = Q
        elif K == "NORMAL": new[K] = N
        elif K == "TANGENT": new[K] = np.concatenate([norm(du), np.ones(du.shape[:2] + (1,))], -1)
        elif K == "JOINTS_0": new[K] = o
        elif K == "WEIGHTS_0": new[K] = ww
        elif K == "TEXCOORD_1": new[K] = np.stack(np.meshgrid(lu * sc, lv * sc), -1)
        elif K == "TEXCOORD_0": new[K] = plain(name)[None].repeat(n, 0)
        elif K == "COLOR_0": c = np.median(C0[pts], 0)[None].repeat(n, 0); c[:, 0] = np.clip(shade.ravel(), 0, 1) * 255; new[K] = c
        else: new[K] = get(K)[ni]
    grow(F, p, dict(new, indices=f)); print(f"  {note}: {n} points, texture {sc:.2f} per metre")


def shawl(name, cloth, length=.34, gap=.13, lift=.012):
    """Lays a whole new shawl round the shoulders: from the neck outwards over gown and arms, with an even hem."""
    F = File(HERE + name + ".glb"); nb = len(F.j["skins"][0]["joints"]); names = [F.j["nodes"][i]["name"] for i in F.j["skins"][0]["joints"]]; IB = np.array(F.view(F.j["skins"][0]["inverseBindMatrices"])).reshape(-1, 4, 4).transpose(0, 2, 1); neck = np.linalg.inv(IB[names.index("neck")])[:3, 3]
    for m in F.j["meshes"]:
        for p in m["primitives"]:
            if F.j["materials"][p["material"]]["name"] != "Cloth": continue
            at = p["attributes"]; P = np.array(F.view(at["POSITION"]), float); C = F.view(at["COLOR_0"]); reg = np.round(C[:, 1] / (255. if C.dtype == np.uint8 else 65535.) * 8).astype(int); T = np.array(F.view(p["indices"]).reshape(-1, 3)); live = T[:, 0] != T[:, 1]; J, Wq = F.view(at["JOINTS_0"]), F.view(at["WEIGHTS_0"]); W = np.zeros((len(P), nb)); np.add.at(W, (np.arange(len(P))[:, None], J.astype(int)), Wq.astype(float)); W /= W.sum(1, keepdims=True); mine = reg[T[:, 0]] == cloth; O = P[reg == cloth]; top = O[:, 1].max(); print(name, "neck", neck.round(3), "old shawl", O.min(0).round(2), O.max(0).round(2))
            S, _, Sw = samples(P, T[live & (reg[T[:, 0]] < 2) & (P[T][:, :, 1].min(1) > .9)], W, .008); skin = [np.array(F.view(k["attributes"]["POSITION"]), float) for mm in F.j["meshes"] for k in mm["primitives"] if F.j["materials"][k["material"]]["name"] != "Cloth"]; bare = np.concatenate(skin) if skin else S[:0]; bare = bare[(bare[:, 1] > 1.0) & (bare[:, 1] < top - .01) & (np.abs(bare[:, 0]) < .3)]; S = np.concatenate([S, bare]); Sw = np.concatenate([Sw, Sw[cKDTree(S[:len(Sw)]).query(bare)[1]]]) if len(bare) else Sw; d = S - [0, 0, neck[2]]; a = np.arctan2(d[:, 0], d[:, 2]); r = np.hypot(d[:, 0], d[:, 2]); hand = [i for i, x in enumerate(names) if "forearm" in x or "hand" in x]; q = (r < .42) & (Sw[:, hand].sum(1) < .6); S, Sw, a, r, y = S[q], Sw[q], a[q], r[q], S[q][:, 1]
            th = np.linspace(gap, 2 * np.pi - gap, 57); rr = np.linspace(.062, .40, 48); H = np.zeros((len(th), len(rr)))                                    # height of what lies under, by direction and distance
            for i, x in enumerate(th):
                w = np.abs((a - x + np.pi) % (2 * np.pi) - np.pi) * np.maximum(r, .08) < .016
                for j, z in enumerate(rr): k = w & (np.abs(r - z) < .008); H[i, j] = y[k].max() if k.any() else -1
            H = np.where(H > 0, H, -1); H = np.maximum.accumulate(H[:, ::-1], 1)[:, ::-1]; H = np.where(H > 0, H, .9); K = np.exp(-.5 * (np.arange(-6, 7) / 2.4) ** 2); K /= K.sum(); pad = lambda A: np.concatenate([A[:1].repeat(6, 0), A, A[-1:].repeat(6, 0)])
            soft = np.stack([np.convolve(pad(H)[:, j], K, "valid") for j in range(len(rr))], 1); H = np.maximum(H, soft)
            for it in range(6): H[:, 1:-1] = np.maximum(H[:, 1:-1], .5 * (H[:, :-2] + H[:, 2:]) - .0015)                                               # cloth spans hollows
            v = np.linspace(0, 1, 13); Q = np.zeros((13, len(th), 3)); f = np.minimum(th, 2 * np.pi - th); L = length * (.86 + .22 * np.clip((f - gap) / .5, 0, 1) - .10 * np.exp(-((f - np.pi / 2) / .45) ** 2)); L *= np.sqrt(np.clip((f - gap) / .30 + .62, 0, 1))
            for i, x in enumerate(th):
                h = np.minimum(H[i], top); path = np.stack([rr, h], 1); path = np.concatenate([path[:1], path]) ; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; t = v * L[i]; R = np.interp(t, s, path[:, 0]); Y = np.interp(t, s, path[:, 1]); fold = .010 * np.sin(7 * x + 1.1) * v ** 1.6 + .005 * np.sin(17 * x) * v ** 2; Q[:, i] = np.stack([np.sin(x) * (R + fold), Y + lift + .006 * np.sin(np.pi * np.clip(v * 2.2, 0, 1)), neck[2] + np.cos(x) * (R + fold)], -1)
            for it in range(3): Q[1:-1, 1:-1] = .4 * Q[1:-1, 1:-1] + .15 * (Q[:-2, 1:-1] + Q[2:, 1:-1] + Q[1:-1, :-2] + Q[1:-1, 2:])
            q = Q.reshape(-1, 3); tree = cKDTree(S); d, i = tree.query(q, k=24); k = np.exp(-d / .03) + 1e-9; w = (Sw[i] * k[..., None]).sum(1) / k.sum(1, keepdims=True); G = w.reshape(Q.shape[:2] + (nb,))
            for it in range(4): G[1:-1, 1:-1] = .4 * G[1:-1, 1:-1] + .15 * (G[:-2, 1:-1] + G[2:, 1:-1] + G[1:-1, :-2] + G[1:-1, 2:])
            hollow = np.zeros(Q.shape[:2]); out = norm(Q - [0, 1.1, neck[2]]); hollow[1:-1, 2:-2] = ((.5 * (Q[1:-1, :-4] + Q[1:-1, 4:]) - Q[1:-1, 2:-2]) * out[1:-1, 2:-2]).sum(-1); shade = np.clip(.95 - 16 * hollow, .45, 1) * np.interp(v, [0, .2], [.7, 1])[:, None]
            edge = np.ones(Q.shape[:2], bool); edge[1:-2, 3:-3] = False; edge[0, 3:-3] = True; near_d, near_i = cKDTree(q).query(P); hid = (near_d < .05) & ~edge.ravel()[near_i] & (reg < 2); gone = hid[T].all(1) & live; print(f"  {gone.sum()} faces nobody sees under it are out")
            sheet(F, name, p, Q, mine & live, G.reshape(-1, nb), mine | gone, "a new shawl", False, shade)
    F.save()


def girdle(name, coat, belt, above=.060, below=.046):
    """A clean sheet of coat under the belts: crushed cloth there is taken out and drawn again, smooth."""
    F = File(HERE + name + ".glb"); names = [F.j["nodes"][i]["name"] for i in F.j["skins"][0]["joints"]]; arms = [i for i, x in enumerate(names) if any(k in x for k in ("arm", "hand", "thumb", "index", "middle", "ring", "pinky"))]
    for m in F.j["meshes"]:
        for p in m["primitives"]:
            if F.j["materials"][p["material"]]["name"] != "Cloth": continue
            at = p["attributes"]; get = lambda k: np.array(F.view(at[k])); P, C, J, Wq = get("POSITION").astype(float), get("COLOR_0"), get("JOINTS_0").astype(int), get("WEIGHTS_0"); T = F.view(p["indices"]).reshape(-1, 3); reg = np.round(C[:, 1] / (255. if C.dtype == np.uint8 else 65535.) * 8).astype(int)
            full = 255. if Wq.dtype == np.uint8 else 65535. if Wq.dtype == np.uint16 else 1.; W = np.zeros((len(P), len(names))); np.add.at(W, (np.arange(len(P))[:, None], J), Wq / full); body = W[:, arms].sum(1) < .3; ct = (reg == coat) & body
            bl = P[(reg == belt) & body]; z0 = bl[:, 2].mean(); ang = lambda X: np.arctan2(X[:, 0], X[:, 2] - z0); rad = lambda X: np.hypot(X[:, 0], X[:, 2] - z0); ba, br = ang(bl), rad(bl); wide = br < np.percentile(br, 90) * 1.15; bl, ba, br = bl[wide], ba[wide], br[wide]
            turn = lambda a, b: np.abs((a - b + np.pi) % (2 * np.pi) - np.pi)
            def edge(a, f): return np.array([f(bl[turn(ba, x) < .22][:, 1]) for x in np.atleast_1d(a)])
            grid = np.linspace(-np.pi, np.pi, 73); lo = edge(grid, lambda y: np.percentile(y, 3)); hi = edge(grid, lambda y: np.percentile(y, 97))
            for it in range(3): lo = np.convolve(np.r_[lo[-3:-1], lo, lo[1:3]], [.1, .2, .4, .2, .1], "same")[2:-2]; hi = np.convolve(np.r_[hi[-3:-1], hi, hi[1:3]], [.1, .2, .4, .2, .1], "same")[2:-2]
            top, low = hi + above, lo - below; near = ct & (P[:, 1] > low.min() - .12) & (P[:, 1] < top.max() + .12); X = P[near]; xa, xr, xy = ang(X), rad(X), X[:, 1]; XW, XC = W[near], C[near]; UV = get("TEXCOORD_0")[near]
            def fit(a, y, sa=.16, sy=.022):
                k = np.exp(-.5 * (turn(a[:, None], xa[None]) / sa) ** 2 - .5 * ((y[:, None] - xy[None]) / sy) ** 2) + 1e-12; s = k.sum(1, keepdims=True); A = np.stack([np.ones((len(a), len(xa))), (xa[None] - a[:, None] + np.pi) % (2 * np.pi) - np.pi, xy[None] - y[:, None]], -1); r = np.zeros(len(a))
                rob = np.ones_like(k)
                for it in range(3):
                    kk = k * rob; M = np.einsum("ij,ijk,ijl->ikl", kk, A, A) + np.eye(3) * 1e-7 * s[:, :, None]; b = np.einsum("ij,ijk,j->ik", kk, A, xr); z = np.linalg.solve(M, b[..., None])[..., 0]; r = z[:, 0]; e = np.abs(xr[None] - np.einsum("ijk,ik->ij", A, z)); rob = np.exp(-(e / .007) ** 2)
                return r, k / s
            # out with the old: every face of the coat that lies inside the band
            tc = P[T].mean(1); ta = ang(tc); at_lo, at_hi = np.interp(ta, grid, low), np.interp(ta, grid, top); q = ct[T].all(1) & (P[T][:, :, 1].min(1) > at_lo) & (P[T][:, :, 1].max(1) < at_hi); print(f"{name}: {q.sum()} crushed faces out"); T[q] = T[q][:, :1]; q_out = q
            # cloth just outside it is laid on the smooth sheet, fading out
            u = np.where(ct & (P[:, 1] > low.min() - .06) & (P[:, 1] < top.max() + .06))[0]; ua = ang(P[u]); uy = P[u][:, 1]; d = np.maximum(np.interp(ua, grid, low) - uy, uy - np.interp(ua, grid, top)); k = np.clip(1 - d / .045, 0, 1); k = k * k * (3 - 2 * k); r, _ = fit(ua, uy); r0 = rad(P[u]); q = np.abs(r - r0) < .05; g = np.where(q, 1 + k * (r / np.maximum(r0, 1e-6) - 1), 1); V = F.view(at["POSITION"]); V[u, 0] = P[u, 0] * g; V[u, 2] = z0 + (P[u, 2] - z0) * g
            v = np.linspace(0, 1, 13); GA, GV = np.meshgrid(grid, v); GY = (low - .012)[None] * (1 - GV) + (top + .012)[None] * GV; a, y = GA.ravel(), GY.ravel(); r, k = fit(a, y); R = r.reshape(GA.shape); R[:, -1] = R[:, 0]
            by = np.zeros_like(R)
            for i, x in enumerate(grid):                                                       # never outside the leather
                s = turn(ba, x) < .1
                for h in range(13): z = s & (np.abs(bl[:, 1] - GY[h, i]) < .012); by[h, i] = br[z].min() - .003 if z.any() else 9
            R = np.minimum(R, by); R[1:-1] = .25 * R[:-2] + .5 * R[1:-1] + .25 * R[2:]; R = np.minimum(R, by); R[[0, -1]] -= .004; R[[1, -2]] -= .0015; Q = np.stack([R * np.sin(GA), GY, z0 + R * np.cos(GA)], -1)
            w = k @ XW; dl = np.minimum(np.abs(GY - lo[None]), np.abs(GY - hi[None])); inside = (GY > lo[None]) & (GY < hi[None]); shade = np.where(inside, .55, np.interp(dl, [0, .02], [.55, .95])); mine = ct[T].all(1) | q_out
            sheet(F, name, p, Q, mine & (T[:, 0] != T[:, 1]), w, q_out & False, "a new sheet under the belts", True, shade)
    F.save()


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--dry"]
    for n in a or list(dict.fromkeys(list(LAYERS) + list(BELTED) + list(SINK))):
        if n in BELTED: girdle(n, *BELTED[n]); cuffs(n, BELTED[n][0])
        elif n in SINK: settle(n) if n in LAYERS else None; sink(n, *SINK[n])
        else:
            if n in SHAWLS: shawl(n, SHAWLS[n])
            settle(n, "--dry" in sys.argv)
