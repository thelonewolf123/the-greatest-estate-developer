"""MakeHuman base mesh, morph targets, fitted proxies and rig, as plain numpy.

All source data is CC0 (see CREDITS.md). Paths come from the environment:
  MPFB   .../mpfb2/src/mpfb/data                 base mesh, targets, rigs
  MHDATA .../usr/share/makehuman/data            skins, hair, eyes, teeth
Units: metres, +Y up, +Z front (the source is in decimetres).
"""
import gzip, json, os, functools
import numpy as np

MPFB = os.environ.get("MPFB", "/home/claude/makehumancommunity/mpfb2/src/mpfb/data")
MHDATA = os.environ.get("MHDATA", "/home/claude/dl/mhdeb/usr/share/makehuman/data")
N = 19158


@functools.lru_cache(None)
def base():
    """verts (N,3) dm, uv (M,2), quads (F,4) vertex ids, quad uv ids, group name per face."""
    v, vt, f, ft, g = [], [], [], [], []
    cur = ""
    for line in open(f"{MPFB}/3dobjs/base.obj"):
        p = line.split()
        if not p: continue
        if p[0] == "v": v.append([float(x) for x in p[1:4]])
        elif p[0] == "vt": vt.append([float(x) for x in p[1:3]])
        elif p[0] == "g": cur = p[1]
        elif p[0] == "f":
            a = [q.split("/") for q in p[1:]]
            f.append([int(q[0]) - 1 for q in a]); ft.append([int(q[1]) - 1 if len(q) > 1 and q[1] else 0 for q in a]); g.append(cur)
    q = np.array([x + [x[-1]] * (4 - len(x)) for x in f]); qt = np.array([x + [x[-1]] * (4 - len(x)) for x in ft])
    return np.array(v), np.array(vt), q, qt, np.array(g)


@functools.lru_cache(None)
def target(path):
    fn = f"{MPFB}/targets/{path}.target.gz"
    idx, d = [], []
    for line in gzip.open(fn, "rt"):
        if line[0] in "#\n": continue
        p = line.split()
        if len(p) < 4: continue
        idx.append(int(p[0])); d.append([float(x) for x in p[1:4]])
    return np.array(idx, int), np.array(d, float).reshape(-1, 3)


def exists(path): return os.path.exists(f"{MPFB}/targets/{path}.target.gz")


def _axis(value, parts):
    for lo, hi, a, b in parts:
        if lo <= value <= hi:
            u = min(1, max(0, (value - max(lo, 0)) / (min(hi, 1) - max(lo, 0))))
            return [(n, w) for n, w in ((a, 1 - u), (b, u)) if w > 1e-4]
    raise ValueError(value)


def macro_weights(gender=1., age=.5, muscle=.5, weight=.5, height=.5, proportions=.5, race=None, cup=.5, firm=.5):
    race = race or {"caucasian": 1.}
    s = sum(race.values())
    A = {"race": [(k, v / s) for k, v in race.items()],
         "gender": _axis(gender, [(0, 1, "female", "male")]),
         "age": _axis(age, [(0, .1875, "baby", "child"), (.1875, .5, "child", "young"), (.5, 1, "young", "old")]),
         "muscle": _axis(muscle, [(0, .5, "minmuscle", "averagemuscle"), (.5, 1, "averagemuscle", "maxmuscle")]),
         "weight": _axis(weight, [(0, .5, "minweight", "averageweight"), (.5, 1, "averageweight", "maxweight")]),
         "height": _axis(height, [(0, .5, "minheight", ""), (.5, 1, "", "maxheight")]),
         "prop": _axis(proportions, [(0, .5, "uncommonproportions", ""), (.5, 1, "", "idealproportions")]),
         "cup": _axis(cup, [(0, .5, "mincup", "averagecup"), (.5, 1, "averagecup", "maxcup")]),
         "firm": _axis(firm, [(0, .5, "minfirmness", "averagefirmness"), (.5, 1, "averagefirmness", "maxfirmness")])}
    out = {}
    def add(p, w):
        if w > 1e-4 and exists(p): out[p] = out.get(p, 0) + w
    for g, wg in A["gender"]:
        for a, wa in A["age"]:
            for r, wr in A["race"]: add(f"macrodetails/{r}-{g}-{a}", wg * wa * wr)
            for m, wm in A["muscle"]:
                for w, ww in A["weight"]:
                    k = wg * wa * wm * ww
                    add(f"macrodetails/universal-{g}-{a}-{m}-{w}", k)
                    for h, wh in A["height"]:
                        if h: add(f"macrodetails/height/{g}-{a}-{m}-{w}-{h}", k * wh)
                    for p, wp in A["prop"]:
                        if p: add(f"macrodetails/proportions/{g}-{a}-{m}-{w}-{p}", k * wp)
                    if g == "female":
                        for c, wc in A["cup"]:
                            for fm, wf in A["firm"]: add(f"breast/{g}-{a}-{m}-{w}-{c}-{fm}", k * wc * wf)
    return out


def expand(details):
    """{'nose/nose-hump': .4, 'eyes/eye-scale': -.2} -> target file weights.
    Signed names pick incr/decr, up/down, in/out, ...; l-/r- twins are added."""
    PAIRS = [("incr", "decr"), ("up", "down"), ("out", "in"), ("forward", "backward"), ("convex", "concave"), ("round", "square"), ("triangle", "pointed"), ("uncompress", "compress")]
    out = {}
    for k, w in details.items():
        folder, name = k.split("/")
        done = False
        for pre in ("", "l-", "r-"):
            p = f"{folder}/{pre}{name}"
            if exists(p): out[p] = out.get(p, 0) + w; done = True; continue
            for a, b in PAIRS:
                q = f"{p}-{a if w >= 0 else b}"
                if exists(q): out[q] = out.get(q, 0) + abs(w); done = True; break
        if not done: raise KeyError(k)
    return out


def morph(macro, details=None):
    """All N vertices of a person, metres, feet on y=0, centred."""
    v = base()[0].copy()
    ws = macro_weights(**macro)
    for p, w in expand(details or {}).items(): ws[p] = ws.get(p, 0) + w
    for p, w in ws.items():
        i, d = target(p); v[i] += d * w
    v *= .1
    body = v[:13380]
    v[:, 1] -= body[:, 1].min()
    return v


def delta(path_weights):
    """Vertex offsets in metres for a set of targets."""
    d = np.zeros((N, 3))
    for p, w in path_weights.items():
        i, t = target(p); d[i] += t * w * .1
    return d


def cube(v, name):
    _, _, q, _, g = base()
    return v[np.unique(q[g == f"joint-{name}"])].mean(0)


class Proxy:
    """A MakeHuman .mhclo mesh that follows the body through any morph."""
    def __init__(self, folder, name):
        self.dir = f"{MHDATA}/{folder}/{name}"
        fn = [f for f in os.listdir(self.dir) if f.endswith(".mhclo")]
        fn = f"{name}.mhclo" if f"{name}.mhclo" in fn else fn[0]
        d = np.load(f"{self.dir}/{fn[:-6]}.npz")
        self.uv, self.quads, self.quv = d["texco"], d["fvert"].astype(int), d["fuvs"].astype(int)
        nv = len(d["coord"])
        self.scale, rows, on, self.delete = {}, [], False, []
        dele = False
        for line in open(f"{self.dir}/{fn}"):
            p = line.split()
            if not p or p[0][0] == "#": continue
            if p[0] in ("x_scale", "y_scale", "z_scale"): self.scale["xyz".index(p[0][0])] = (int(p[1]), int(p[2]), float(p[3]))
            elif p[0] == "verts": on = True
            elif p[0] == "delete_verts": on, dele = False, True
            elif on and len(rows) < nv: rows.append([float(x) for x in p])
            elif dele:
                try:
                    i = 0
                    while i < len(p):
                        if i + 2 < len(p) and p[i + 1] == "-": self.delete += range(int(p[i]), int(p[i + 2]) + 1); i += 3
                        else: self.delete.append(int(p[i])); i += 1
                except ValueError: dele = False
        self.ref = np.array([[int(r[0])] * 3 if len(r) == 1 else [int(x) for x in r[:3]] for r in rows])
        self.w = np.array([[1, 0, 0] if len(r) == 1 else r[3:6] for r in rows], float)
        self.off = np.array([[0, 0, 0] if len(r) < 9 else r[6:9] for r in rows], float)

    def fit(self, v):
        s = np.array([abs(v[self.scale[a][0], a] - v[self.scale[a][1], a]) / self.scale[a][2] if a in self.scale else .1 for a in range(3)])
        return np.einsum("ij,ijk->ik", self.w, v[self.ref]) + self.off * s

    def carry(self, d):
        """How a body offset field (N,3) moves this proxy."""
        return np.einsum("ij,ijk->ik", self.w, d[self.ref])

    def weights(self, W):
        """Skin weights (nverts, nbones) from the body's (N, nbones)."""
        w = np.clip(self.w, 0, None); w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
        return np.einsum("ij,ijk->ik", w, W[self.ref])
