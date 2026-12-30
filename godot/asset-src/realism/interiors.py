"""Rooms. furnish(M, kind, x, z, h, seed, floors) puts a whole lived-in room into Mesh M.

House frame: middle of the floor at the origin, front door in the +Z wall, walls centred on
x=±x and z=±z and .32 thick. Beds, tables, shelves, hearths, stairs and galleries stand exactly
where frontera.gd has its collision boxes. Loose things without a box are small or against a wall.

Returns {"windows": [...], "solids": [...], "ceiling": y, "lamps": [...]}:
  windows  the openings left in the plaster: face ('+z','-z','+x','-x'), along, y, w, h (middle and size)
  solids   [centre, size] of bigger new things that would like a collision box
  ceiling  height of the lowest ceiling (houses get a proper one at 3.4 instead of a 7 m shaft);
           a camera-only box there keeps the camera downstairs
  lamps    where real lights would help at night: x, y, z, reach, power
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from estate_kit import noise3, rot_x, rot_y, rot_z, unit
import props as P
from props import Mesh, tn, vary, dye, coarse, pi, tau, BLUE, RED, GREEN, GOLD, CREAM, UNDYED, BURLAP, BRASS, COPPER, PEWTER

IN = .18                   # the plaster's face, measured in from the middle of the shell wall
LOW_ROOMS = ("home", "books", "cloth", "baker", "potter", "tower", "barracks")

def door_half(kind): return 2.25 if kind == "manor" else 1.75 if kind == "pub" else 1.22

def windows(kind, x, z, floors, ceiling):
    """Where frontera._house puts windows, as [face, along, y, w, h], below the ceiling."""
    out = []; d = door_half(kind); bays = max(1, int(math.floor((x - d) / 3.35 + .5))); span = (x - d) / bays
    for f in range(floors):
        for s in (-1, 1):
            for i in range(bays):
                for face in ("-z", "+z"): out.append([face, s * (d + span * (i + .5)), 1.84 + f * 3.6, 1.38, 1.66])
            for j in (-1, 1): out.append(["+x" if s > 0 else "-x", j * z * .34, 1.9 + 3.6 * f, 1.69, 1.69])
    if floors > 1: out.append(["+z", 0.0, 5.42, 1.38, 1.66])
    return [w for w in out if w[2] + w[4] / 2 < ceiling]

def blocked(kind, x, z, seed):
    """Stretches of wall that furniture covers: [face, from, to, up to]."""
    b = []
    if kind in ("manor", "pub"):
        b.append(["-z", -4.6 - 1.4, -4.6 + 1.4, 9])
        if kind == "manor": b += [["-z", s * 11 - 1.5, s * 11 + 1.5, 2.5] for s in (-1, 1)] + [["-z", 3.6 - 1.5, 3.6 + 1.5, 6.1], ["-z", 14 - 1.5, 14 + 1.5, 6.1], ["-z", -3.4, 3.4, 3.2]]
        else: b.append(["-z", -3.3, 3.4, 3.3])
        # the stairs climb this wall
        rear = -z + 3.6; b.append(["-x", rear, rear + 8, 4.2])
    elif kind == "chapel": b.append(["-z", -1.4, 1.4, 9])
    else:
        b.append(["-z", x - 1.87 - 1.5, x - 1.87 + 1.5, 9 if hearth_home(kind, seed) else 2.45])
        if kind in ("forge", "baker", "guild", "town", "lodge"): b.append(["-z", -.68 - 1.35, -.68 + 1.35, 9])
    return b

def hearth_home(kind, seed): return kind == "home" and seed % 3 != 2

def openings(kind, x, z, h, floors, seed=0):
    """Windows that stay open to the room."""
    c = ceiling_of(kind, h); out = []
    for w in windows(kind, x, z, floors, c):
        if any(b[0] == w[0] and w[1] + w[3] / 2 > b[1] and w[1] - w[3] / 2 < b[2] and w[2] - w[4] / 2 < b[3] for b in blocked(kind, x, z, seed)): continue
        out.append(w)
    return out

def ceiling_of(kind, h): return 3.40 if kind in LOW_ROOMS and h > 4 else h - .11


# --- floors, walls, ceilings ----------------------------------------------------------------------
def planks(m, x0, x1, z0, z1, y=.014, width=.26, along="x", seg=1.4, v=1.0, skin="oak", holes=(), wear=None, down=False, length=3.6, plain=False):
    """Boards with worn edges and dark gaps. holes: (x0,x1,z0,z1) cut out. wear(x,z) -> 0..1 path."""
    a0, a1, b0, b1 = (x0, x1, z0, z1) if along == "x" else (z0, z1, x0, x1); n = max(1, round((b1 - b0) / width)); w = (b1 - b0) / n; s_ = -1 if down else 1
    for i in range(n):
        c = b0 + w * (i + .5); a = a0 - m.rng.uniform(0, length * .8)
        while a < a1 - .01:
            e = a + m.rng.uniform(.7, 1.1) * length; p, q = max(a, a0), min(e, a1); a = e
            if q - p < .02: continue
            for u0, u1 in _cut(p + .002, q - .002, c, w, holes, along): _plank(m, u0, u1, c, w, y, along, seg, v, skin, wear, s_, plain)

def _cut(p, q, c, w, holes, along):
    out = [(p, q)]
    for h in holes:
        ha, hb = ((h[0], h[1]), (h[2], h[3])) if along == "x" else ((h[2], h[3]), (h[0], h[1]))
        if c + w * .5 <= hb[0] + .01 or c - w * .5 >= hb[1] - .01: continue
        nxt = []
        for a, b in out:
            if b <= ha[0] or a >= ha[1]: nxt.append((a, b)); continue
            if a < ha[0] - .02: nxt.append((a, ha[0]))
            if b > ha[1] + .02: nxt.append((ha[1], b))
        out = nxt
    return out

def _plank(m, p, q, c, w, y, along, seg, v, skin, wear, s_, plain):
    k = max(1, round((q - p) / seg)); U = np.linspace(p, q, k + 1); e = w / 2 - .003; B, D = (np.array([-e, -e + .012, e - .012, e]), np.array([-.010, 0, 0, -.010])) if s_ > 0 and not plain else (np.array([-e, e]), np.zeros(2)); nb = len(B); yy = y + m.rng.uniform(-.0025, .0025); tilt = m.rng.uniform(-.002, .002)
    A = np.zeros((k + 1, nb, 3)); A[..., 0 if along == "x" else 2] = U[:, None]; A[..., 2 if along == "x" else 0] = c + B; A[..., 1] = yy + s_ * D + tilt * np.sign(B); o = m.rng.random(2) * 7
    t = vary(m, v, .20, .03); T = np.broadcast_to(t, (k + 1, nb, 3)).copy(); g = np.full((k + 1, nb), .12)
    if nb == 4: g[:, [0, 3]] = .5; T *= np.array([1.03, 1.0, .95])
    if wear is not None: r = np.array([wear(*((u, c) if along == "x" else (c, u))) for u in U])[:, None]; T = np.clip(T * (1 + .13 * r[..., None]), 0, 1); g = np.clip(g + .30 * (1 - r) * .5, 0, 1)
    m.grid(A, np.stack([np.repeat(U[:, None], nb, 1) + o[0], np.repeat((B + o[1])[None], k + 1, 0)], 2), skin, T, True, g, flip=(along == "x") == (s_ > 0))

def over(m, x0, x1, z0, z1, y):
    m.flat([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], (0, -1, 0), "smooth", dye("#17110c"))

def under(m, x0, x1, z0, z1, y=.003):
    m.slab(((x0 + x1) / 2, y - .005, (z0 + z1) / 2), (x1 - x0, .01, z1 - z0), "smooth", dye("#17110c"), open=("-y", "+x", "-x", "+z", "-z"))

def wall(m, face, at, a0, a1, y0, y1, holes=(), skin="plaster", tint=None, step=.55, rough=.010, soot=None):
    """Plaster between a0 and a1 along the wall whose face stands at `at`, looking inwards.
    holes: (along, y, w, h). soot(a, y) -> 0..1 darkens."""
    cuts = lambda lo, hi, marks: sorted({round(v, 4) for v in [lo, hi] + [q for q in marks if lo < q < hi]})
    A = cuts(a0, a1, [h[0] + s * h[2] / 2 for h in holes for s in (-1, 1)]); Y = cuts(y0, y1, [h[1] + s * h[3] / 2 for h in holes for s in (-1, 1)])
    def fill(L):
        out = [L[0]]
        for a, b in zip(L[:-1], L[1:]): n = max(1, round((b - a) / step)); out += list(np.linspace(a, b, n + 1)[1:])
        return np.array(out)
    A, Y = fill(A), fill(Y); U, V = np.meshgrid(A, Y, indexing="ij"); sgn = -1 if face[0] == "+" else 1; ax = face[1]; D = noise3(np.stack([U.ravel(), V.ravel(), np.full(U.size, at)], 1), .9, 7).reshape(U.shape) * rough
    Q = np.zeros(U.shape + (3,)); Q[..., 1] = V; Q[..., 0 if ax == "z" else 2] = U; Q[..., 2 if ax == "z" else 0] = at + sgn * D; N = np.zeros_like(Q); N[..., 2 if ax == "z" else 0] = sgn
    base = tn(.92) if tint is None else np.asarray(tint, float); T = np.broadcast_to(base, Q.shape).copy(); G = np.clip(.62 - (V - y0) * .75, 0, 1) * .8 + np.clip((V - y1 + .5) * .5, 0, .2)
    if soot is not None: k = np.vectorize(soot)(U, V)[..., None]; T = T * (1 - .45 * k)
    keep = np.ones((len(A) - 1, len(Y) - 1), bool); ca, cy = (A[:-1] + A[1:]) / 2, (Y[:-1] + Y[1:]) / 2
    for h in holes: keep &= ~((np.abs(ca - h[0]) < h[2] / 2)[:, None] & (np.abs(cy - h[1]) < h[3] / 2)[None])
    def quad(X): return np.stack([X[:-1, :-1], X[1:, :-1], X[1:, 1:], X[:-1, 1:]], 2)[keep]
    q, n, t, uv, g = quad(Q), quad(N), quad(T), quad(np.stack([U, V], 2)), quad(G[..., None])
    f = np.cross(q[0, 1] - q[0, 0], q[0, 2] - q[0, 0]) @ n[0, 0] < 0; idx = [[0, 2, 1], [0, 3, 2]] if f else [[0, 1, 2], [0, 2, 3]]
    for i in idx: m.tris(q[:, i], n[:, i], uv[:, i], skin, t[:, i].reshape(-1, 3), g[:, i, 0])

def frame(m, x, z, kind, y1, v=.55, opens=(), rail=True, every=()):
    """Posts and rails showing through the plaster, where frontera has its timbers."""
    d = door_half(kind); bays = max(1, int(math.floor((x - d) / 3.35 + .5))); span = (x - d) / bays; inn = IN - .03
    for s in (-1, 1):
        for j in range(4):
            zz = min(max(2 * z * (j / 3 - .5), -z + inn + .06), z - inn - .06); t = vary(m, v); f = "+x" if s > 0 else "-x"; cut = [(0, y1)]
            for w in every:
                if w[0] == f and abs(w[1] - zz) < w[3] / 2 + .1: cut = [q for a, b in cut for q in ((a, min(b, w[2] - w[4] / 2 - .05)), (max(a, w[2] + w[4] / 2 + .09), b)) if q[1] - q[0] > .15]
            for a, b in cut: m.beam((s * (x - inn), a, zz), (s * (x - inn), b, zz), .17, .13, tint=t, up=(0, 0, 1), rough=.010, step=1.7, bevel=.022, open=("-y",) if a == 0 else ())
        for i in range(1, bays):
            for e in (-1, 1): m.beam((s * (d + i * span), 0, e * (z - inn)), (s * (d + i * span), y1, e * (z - inn)), .13, .18, tint=vary(m, v), up=(1, 0, 0), rough=.010, step=1.2, bevel=.022)
    if rail:
        for s in (-1, 1): m.beam((-x + .16, y1 - .10, s * (z - inn)), (x - .16, y1 - .10, s * (z - inn)), .14, .20, tint=vary(m, v), rough=.008, step=1.4, bevel=.022); m.beam((s * (x - inn), y1 - .10, -z + .16), (s * (x - inn), y1 - .10, z - .16), .14, .20, tint=vary(m, v), rough=.008, step=1.4, bevel=.022)
    for s in (-1, 1): m.beam((s * (d + .07), 0, z - inn), (s * (d + .07), min(y1, 3.0), z - inn), .16, .15, tint=vary(m, v), rough=.006, bevel=.022, step=1.2)
    m.beam((-d - .2, 2.93, z - inn), (d + .2, 2.93, z - inn), .15, .18, tint=vary(m, v), rough=.006, bevel=.022)
    for w in opens:                                          # a plain oak lining round each window, sill below
        f, a, y, ww, hh = w; ax = f[1]; s = 1 if f[0] == "+" else -1; k = (x if ax == "x" else z) - IN + .005
        put = lambda da, dy, sa, sy, dep, q: m.slab(((a + da), y + dy, s * (k - dep / 2 + .03)) if ax == "z" else (s * (k - dep / 2 + .03), y + dy, a + da), (sa, sy, dep) if ax == "z" else (dep, sy, sa), "oak", vary(m, v * 1.2), None, None, 0, (f,))
        for e in (-1, 1): put(e * (ww / 2 + .03), 0, .08, hh + .06, .06, 0)
        put(0, hh / 2 + .045, ww + .20, .10, .07, 0); put(0, -hh / 2 - .025, ww + .26, .05, .16, 0)

def ceiling(m, x0, x1, z0, z1, y, along="x", gap=.85, v=.62, main=None, joist=(.11, .15), boards=True, holes=()):
    """Boards on joists. y is the boards' underside; joists run along x or z; main: a heavy beam across the middle."""
    if boards: over(m, x0, x1, z0, z1, y + .03); planks(m, x0, x1, z0, z1, y, .34, "z" if along == "x" else "x", 1.8, v * .9, holes=holes, down=True, length=4.5)
    a0, a1, b0, b1 = (x0, x1, z0, z1) if along == "x" else (z0, z1, x0, x1); n = max(1, round((b1 - b0) / gap))
    for i in range(n):
        b = b0 + (b1 - b0) / n * (i + .5)
        for p, q in _cut(a0, a1, b, .1, holes, along): A, B = ((p, y - joist[1] / 2, b), (q, y - joist[1] / 2, b)) if along == "x" else ((b, y - joist[1] / 2, p), (b, y - joist[1] / 2, q)); m.beam(A, B, *joist, tint=vary(m, v), rough=.010, step=2.4, open=("+y",))
    if main: 
        c = (a0 + a1) / 2 if main is True else main; A, B = ((c, y - joist[1] - .10, b0), (c, y - joist[1] - .10, b1)) if along == "x" else ((b0, y - joist[1] - .10, c), (b1, y - joist[1] - .10, c)); m.beam(A, B, .24, .24, tint=vary(m, v * .9), rough=.014, step=1.0, bevel=.035)

def room(m, kind, x, z, h, seed, floors, floor="boards", v=1.0, skin="plaster", tint=None, dado=None, rail=True, soot=None):
    """The empty room. Returns what openings() left open."""
    c = ceiling_of(kind, h); op = openings(kind, x, z, h, floors, seed); d = door_half(kind); X, Z = x - IN, z - IN; wear = lambda a, b: math.exp(-(a / 1.0) ** 2) * .9 if b > -z * .5 else .3
    under(m, -X, X, -Z, Z)
    if floor == "boards": planks(m, -X, X, -Z, Z + .02, .014, .27 if x < 7 else .32 if x < 12 else .42, "x", 1.7 if x < 12 else 2.4, 1.05 * v, wear=wear, length=3.6 if x < 12 else 5.2, plain=x < 7); planks(m, -d, d, Z + .02, z + .16, .016, .16, "x", 2, .8)
    elif floor == "flags": flags(m, -X, X, -Z, Z, seed); m.box((0, .008, z), (2 * d, .03, .34), "cut", vary(m, 1.1), None, .01, "x", open=("-y",))
    else: earth(m, -X, X, -Z, Z + .1, seed)
    door = (0.0, 1.425, 2 * d, 2.85); T = tint
    for f in ("+z", "-z"): wall(m, f, (Z if f == "+z" else -Z), -X, X, .0, c, [w[1:] for w in op if w[0] == f] + ([door] if f == "+z" else []), skin, T, soot=soot)
    for f in ("+x", "-x"): wall(m, f, (X if f == "+x" else -X), -Z, Z, .0, c, [w[1:] for w in op if w[0] == f], skin, T, soot=soot)
    frame(m, x, z, kind, c, opens=op, rail=rail, every=op)
    if dado: panelling(m, x, z, kind, dado, op, blocked(kind, x, z, seed))
    return op, c

def flags(m, x0, x1, z0, z1, seed=0, size=.66, v=.95):
    """Worn flagstones, each its own slab with rubbed edges."""
    if (x1 - x0) * (z1 - z0) > 220: size = .92
    n = round((z1 - z0) / size); d = (z1 - z0) / n
    for i in range(n):
        a = x0 - m.rng.uniform(0, .5)
        while a < x1:
            w = m.rng.uniform(.8, 1.65) * size; p, q = max(a, x0), min(a + w, x1); a += w
            if q - p < .06: continue
            c0, c1 = z0 + d * i, z0 + d * (i + 1); X = np.array([p + .004, p + .022, q - .022, q - .004]); Z_ = np.array([c0 + .004, c0 + .022, c1 - .022, c1 - .004]); U, W = np.meshgrid(X, Z_, indexing="ij"); edge = np.ones((4, 4)); edge[1:3, 1:3] = 0; y = .016 + m.rng.uniform(-.003, .003) + (U - U.mean()) * m.rng.uniform(-.004, .004) - edge * .012; o = m.rng.random(2) * 5; m.grid(np.stack([U, y, W], 2), np.stack([U + o[0], W + o[1]], 2), "cut", vary(m, v, .24, .03), True, .1 + edge * .4, flip=True)

def earth(m, x0, x1, z0, z1, seed=0):
    U, V = np.meshgrid(np.linspace(x0, x1, max(4, int((x1 - x0) / .9))), np.linspace(z0, z1, max(4, int((z1 - z0) / .9))), indexing="ij"); y = .010 + .012 * (noise3(np.stack([U.ravel(), V.ravel(), 0 * U.ravel()], 1), .7, seed).reshape(U.shape) + 1) / 2; m.grid(np.stack([U, y, V], 2), np.stack([U, V], 2), "gravel", tn(1.25), True, .15, flip=True)
    for i in range(int((x1 - x0) * (z1 - z0) * .5)): P.Mesh.slab(m, (m.rng.uniform(x0, x1), .024, m.rng.uniform(z0, z1)), (.16, .003, .006), "smooth", dye("#a8935c", v=m.rng.uniform(.5, 1)), rot_y(m.rng.uniform(0, 3)), open=("-y", "+x", "-x", "+z", "-z"))

def panelling(m, x, z, kind, top, op, block, v=.50):
    """Oak panels up to `top` along every wall, broken by the door and by furniture."""
    d = door_half(kind) + .16
    for face in ("+z", "-z", "+x", "-x"):
        ax = face[1]; s = 1 if face[0] == "+" else -1; L = (x if ax == "z" else z) - IN; k = (z if ax == "z" else x) - IN - .02; gaps = [(-d, d)] if face == "+z" else []; gaps += [(b[1], b[2]) for b in block if b[0] == face and b[3] > .3]
        spans = [(-L, L)]
        for g in gaps: spans = [q for a, b in spans for q in ((a, min(b, g[0])), (max(a, g[1]), b)) if q[1] - q[0] > .3]
        for a, b in spans:
            n = max(1, round((b - a) / .78)); w = (b - a) / n; rot = {"+z": pi, "-z": 0, "+x": -pi / 2, "-x": pi / 2}[face]
            for i in range(n):
                c = a + w * (i + .5); at = (c, 0, s * k) if ax == "z" else (s * k, 0, c)
                with m.push(at, rot_y(rot)): P.pane(m, (0, top / 2 + .02, .002), w - .12, top - .26, "oak", vary(m, v * 1.25), None, 2, 1 if x > 12 else 2); P.pane(m, (w / 2 - .03, top / 2, .022), .10, top - .12, "oak", vary(m, v), None, 0, 2); m.slab((w / 2 - .03, top / 2, .008), (.10, top - .05, .026), "oak", vary(m, v * .8), None, "y", open=("-z", "+y", "-y", "+z"))
            c = (a + b) / 2; at = (c, 0, s * k) if ax == "z" else (s * k, 0, c)
            with m.push(at, rot_y(rot)): cu = max(1, round((b - a) / 1.6)); m.bar((0, .09, .012), (b - a, .18, .035), "oak", vary(m, v * .9), None, .010, "x", 0, cu, .3, open=("-z", "-y")); m.bar((0, top - .08, .008), (b - a, .10, .03), "oak", vary(m, v), None, .008, "x", 0, cu, open=("-z",)); m.bar((0, top, .022), (b - a, .05, .07), "oak", vary(m, v * 1.15), None, .014, "x", 0, cu, open=("-z",))


# --- small habits shared by rooms --------------------------------------------------------------------
WARES = {"mug", "trencher", "bowl", "jug", "plate", "bread_cut", "cheese", "loaf", "tankard", "stool", "bar_stool"}

SOLID = {"chest", "barrel", "loom", "spinning_wheel", "drying_shelves", "dough_trough", "weapon_rack", "armour_stand", "wardrobe", "dresser", "washstand", "potters_wheel", "anvil", "washtub", "firewood", "keg", "cradle", "sack", "crate", "timber_pile", "plank_pile"}

class Room:
    """Shorthand for putting props down."""
    def __init__(self, m, seed): self.m, self.seed, self.i, self.solids, self.lamps, self.low = m, seed, 0, [], [], .5
    def __call__(self, name, at, yaw=0.0, k=1.0, low=None, rot=None, **o):
        self.i += 1; f = getattr(P, name)
        if name == "lantern": o["clear"] = True
        k_ = min(low or 1.0, self.low)
        if name in WARES: k_ = max(k_, .58)
        with coarse(k_): q = f(o.pop("seed", self.seed * 13 + self.i), **o)
        T = rot_y(yaw) if rot is None else rot; self.m.add(q, at, T, k)
        if name in SOLID and at[1] < .1 and abs(at[0] - 8.8) > .01:                        # the casks at 8.8 have their box already
            p = q.arrays()[0] @ T.T * k + np.array(at); lo, hi = p.min(0), p.max(0); self.solids.append([[round(float(v), 2) for v in (lo + hi) / 2], [round(float(v), 2) for v in hi - lo]])
        return self
    def light(self, x, y, z, reach, power): self.lamps.append([x, y, z, reach, power])

def dust(m, spots):
    """Motes of straw and crumbs on the boards."""
    for x, z, n, r in spots:
        for i in range(n): a, q = m.rng.uniform(0, tau), r * math.sqrt(m.rng.random()); m.slab((x + math.cos(a) * q, .0215, z + math.sin(a) * q), (m.rng.uniform(.03, .10), .002, .005), "smooth", dye("#a8935c", v=m.rng.uniform(.4, 1)), rot_y(m.rng.uniform(0, 3)), open=("-y", "+x", "-x", "+z", "-z"))

def meal(R, at, L, places, seed, feast=True, low=.62, top=.865):
    """Lay a table that runs along z, both sides. places: list of (side, z, what)."""
    x0, _, z0 = at
    for s, zz, what in places:
        X = x0 + s * .38
        if what == "empty": R("plate", (X, top, z0 + zz), 0, low=low); continue
        if what == "book": R("ledger", (X, top, z0 + zz), s * pi / 2, low=low); R("inkwell", (X - s * .1, top, z0 + zz - .34), low=low); continue
        R("trencher", (X, top, z0 + zz), s * pi / 2 + .2, low=low, food=what); R("mug", (X - s * .06, top, z0 + zz + .22), s + zz, low=low, kind=["wood", "pewter", "clay"][(R.i + seed) % 3])


# --- ordinary houses --------------------------------------------------------------------------------------
def cottage(m, kind, x, z, h, seed, floors):
    """home, books, cloth, baker, potter (and the tower's ground floor)."""
    R = Room(m, seed); hot = kind == "baker" or hearth_home(kind, seed); bx, bz = -x + 1.39, -z + 1.99; tx, tz = x - 1.34, 1.0; sx, sz = x - 1.87, -z + .49; X, Z = x - IN, z - IN
    lx = sx if kind != "baker" else -.68; soot = (lambda a, y: .5 * math.exp(-((a - lx) / 1.6) ** 2) * min(1, max(0, y - 1.6))) if hot else None
    op, c = room(m, kind, x, z, h, seed, floors, tint=[tn(.92), dye("#e8d3a8", "smooth", .9), dye("#e6ddcc", "smooth", .95), dye("#dcc6ae", "smooth", .92)][seed % 4] * 1.0, soot=soot)
    ceiling(m, -X, X, -Z, Z, c, "x", .82, .62, True if c < 3.6 else None)
    dust(m, [(0, 2, 14, 1.6), (tx - .6, tz, 10, .9)])
    # the bed, its rug and what hangs near it
    R("bed", (bx, 0, bz), state=["made", "slept", "made"][seed % 3], colour=["#6d3a34", "#3f5d6e", "#6f6a42", "#7a5a3a"][seed % 4]); R("rug", (bx + 1.35, .014, bz + .3), .04, kind="rag", w=.8, L=1.5)
    R("chest", (bx, 0, bz + 1.62), 0, w=.9, d=.45, h=.46); R("pegs", (-X, 0, .35), pi / 2, w=1.1, things=("coat", "hat", "coat")); m.box((-X + .34, .05, .1), (.10, .10, .26), "leather", tn(.9), rot_y(1.4), .02); m.box((-X + .34, .05, .26), (.10, .10, .26), "leather", tn(.9), rot_y(1.7), .02)
    R("candlestick", (bx - .62, .55, bz + 1.55), h=.12, power=.05) if False else None
    if kind == "home":
        if hearth_home(kind, seed): R("hearth", (sx, 0, -z + .55), w=2.4, d=.60, h=c, ceiling=c, power=2.4, stone="cut", low=.8); R.light(sx, 1.0, -z + 1.6, 7, 2.2); R("firewood", (sx + 1.02 if False else x - .42, 0, -z + 1.55), -pi / 2, L=.8, h=.55, d=.32, posts=False, low=.8); R("stool", (sx - .9, 0, -z + 1.75), 1)
        else: R("shelf", (sx, 0, sz), fill="mixed", low=.7); None
        _supper(R, m, tx, tz, seed, c)
        if seed % 2: R("cradle", (bx + 1.45, 0, bz + 1.35), .5, low=.8)
        else: R("spinning_wheel", (-X + .75, 0, 2.6), .9, low=.7); R("basket", (-X + .62, 0, 3.3), low=.7, fill=None, handle=False); [R("yarn", (-X + .62 + .08 * (i % 2), .10 + .03 * i, 3.26 + .07 * i), colour=[BLUE, CREAM, RED][i], low=.7) for i in range(3)]
        R("washstand", (X - .30, 0, -z * .34 - 1.35 if x > 4 else -1.6), -pi / 2, low=.7) if not hearth_home(kind, seed) else None
    elif kind == "books":
        R("shelf", (sx, 0, sz), fill="books", low=.8); R("table", (tx, 0, tz)); R("ledger", (tx - .05, .865, tz + .2), -pi / 2 + .1); R("inkwell", (tx + .25, .865, tz - .15)); R("candlestick", (tx + .30, .865, tz + .62), power=.35); [P.book(m, (tx + .28, .865 + .02 + k * .045, tz - .75), .042, .26, .19, dye(P.BOOKS[k], "leather"), rot_y(.2 * k) @ rot_z(pi / 2)) for k in range(5)]
        [P.book(m, (tx - .30, .865 + .02 + k * .045, tz - .95), .042, .26, .19, dye(P.BOOKS[k + 2], "leather"), rot_y(.3 * k + 1) @ rot_z(pi / 2)) for k in range(3)]; R("letters", (tx - .2, .865, tz + .8), n=5); R("chair", (tx - 1.0, 0, tz + .1), pi / 2 + .2)
        wall_books(R, m, -X, Z - 1.5, seed); R("ladder", (sx - 1.0, 0, sz + .75), 0, rot=rot_x(-.20), h=2.7); R("scroll", (tx + .4, .865, tz + 1.0), .5); R("rug", (0, .014, .6), w=1.7, L=2.4, colour="#5a3432")
    elif kind == "cloth":
        R("shelf", (sx, 0, sz), fill="cloth", low=.8); R("table", (tx, 0, tz)); cols = [BLUE, "#6f7a48", RED, UNDYED]
        for i in range(4): P.fold(m, (tx + .18, .865 + i * .07, tz - .7), .34, .066, .7, cols[i])
        P.fold(m, (tx - .05, .865, tz + .35), .9, .03, .5, cols[0]); m.box((tx - .35, .872, tz + .75), (.05, .012, .5), "oak", vary(m, 2)); R("knife", (tx - .28, .90, tz + .25), 1); R("candlestick", (tx + .4, .865, tz + .95), power=.35)
        R("loom", (-x + 1.35 if x > 4 else -x + 1.2, 0, 1.55), pi / 2, low=.8); R("spinning_wheel", (-X + .65, 0, Z - .75), .5, low=.7); [R("yarn", (tx - .2 + .13 * i, .895 if i < 3 else 1.0, tz - .15 - .02 * i), colour=[RED, CREAM, BLUE][i % 3]) for i in range(3)]; [R("curtain", (X - .06, 3.05, -.15 - i * .68), -pi / 2, w=.6, h=1.5, colour=cols[i + 1], folds=3) for i in range(2)]; R("stool", (tx - .95, 0, tz + .3))
    elif kind == "baker":
        bread_oven(R, m, -.68, -z + .6, c, seed); R.light(-.5, 1.2, -z + 1.9, 7, 2.4); R("shelf", (sx, 0, sz), fill="bread", low=.7); R("table", (tx, 0, tz)); m.slab((tx, .868, tz + .5), (.9, .006, .8), "smooth", dye("#ece4d2"), open=("-y",)); [R("loaf", (tx - .25 + (i % 3) * .24, .870, tz - .95 + (i // 3) * .27), i, low=.75, kind=["round", "round", "long"][i % 3]) for i in range(7)]
        P.blob(m, (tx - .1, .93, tz + .45), (.32, .15, .26), "smooth", dye("#e6d8b8"), 6, 12, None, .10); m.tube([(tx - .3, .90, tz + .85), (tx + .3, .90, tz + .75)], .024, 8, "oak", vary(m, 1.8)); R("dough_trough", (-X + .45, 0, 2.0), pi / 2, low=.8); [R("sack", (-X + .35 + .04 * i, 0, 3.0 + i * .48), i, state=["open", "tied", "slumped"][i], fill="flour", colour=CREAM) for i in range(3 if z > 5.2 else 2)]; R("scales", (tx + .35, .865, tz + 1.0), -pi / 2); R("broom", (X - .15, 0, 2.7), rot=rot_z(.12)); R("basket", (tx - .95, 0, tz + 1.35), fill="bread", low=.7)
    elif kind == "potter":
        R("shelf", (sx, 0, sz), fill="pots", low=.7); R("table", (tx, 0, tz)); R("potters_wheel", (-1.6 if x > 4 else -1.3, 0, -.95), low=.85); R("drying_shelves", (-X + .22, 0, 2.6), pi / 2, low=.42, w=1.7); R("bucket", (-2.4, 0, -.4), fill="water"); [R(["pot", "jug", "bowl", "pot", "jug", "pot"][i], (tx - .25 + (i % 2) * .45, .865, tz - .9 + i * .33), i, low=.8) for i in range(6)]
        P.blob(m, (X - .5, .20, 3.1), (.7, .5, .6), "clay", dye("#6e574a", "clay"), 6, 10, None, .15); m.box((X - .5, .03, 3.1), (.9, .05, .8), "oak", vary(m, .8)); R("candlestick", (tx + .4, .865, tz + 1.1), power=.35); R("stool", (tx - 1.0, 0, tz))
    if kind in ("home", "cloth", "books") and not hearth_home(kind, seed): plate_rack(R, m, max(sx - 1.62 - .75, -.55), -Z, seed=seed, what="books" if kind == "books" else "crockery")
    # a lantern over the middle of the room, where the light has always hung
    y = c - .39; R("lantern", (.35, y, .2), .4, h=.30, power=.9); m.tube([(.35, y, .2), (.35, c - .2, .2)], .004, 4, "iron", tn(.7), caps=False); R.light(.3, 2.5, .2, 8, 1.4)
    R("herbs", (tx - .3, c - .17, -.8)); R("herbs", (tx, c - .17, -.8), 1); R("garlic", (tx + .35, c - .17, -.8)); R("broom", (X - .12, 0, Z - .5), rot=rot_z(.10)) if kind != "baker" else None
    if kind == "home": R("barrel", (X - .36, 0, Z - 1.15 if z > 5.6 else Z - 1.0), h=.75, r=.25, low=.5); R("jug", (X - .36, .72, Z - 1.1 if z > 5.6 else Z - 1.0), 2, low=.8)
    return op, c, R

def _supper(R, m, tx, tz, seed, c):
    """The family table, half cleared."""
    R(["table", "trestle"][seed % 2], (tx, 0, tz)); y = .865; low = .7; k = seed % 3
    R("candlestick", (tx + .10, y, tz + .05), power=.35, low=low); R("jug", (tx + .32, y, tz - .28), 1.2, low=low)
    if k == 0: R("trencher", (tx - .35, y, tz + .45), -1.3, low=low, food="stew"); R("trencher", (tx - .35, y, tz - .45), -1.5, low=low, food="eaten"); R("bread_cut", (tx + .22, y, tz + .55), 1.2, low=.8)
    elif k == 1: R("bread_cut", (tx - .20, y, tz + .30), 1.3, low=.8); R("cheese", (tx + .25, y, tz + .62), 2, low=low); R("bowl", (tx - .30, y, tz - .55), low=low, fill="apples", r=.13); R("cabbage", (tx + .30, y, tz - .85), low=.7); [R("carrot", (tx - .02 + .05 * i, y, tz - .75), .3 * i, low=low) for i in range(3)]; R("knife", (tx - .1, y, tz - .95), .6)
    else: R("trencher", (tx - .35, y, tz + .1), -1.4, low=low, food="cheese"); R("ledger", (tx - .30, y, tz - .65), -pi / 2 - .1, low=low); R("inkwell", (tx, y, tz - .75)); R("letters", (tx + .3, y, tz + .8), n=5)
    R("mug", (tx - .18, y, tz + .22), 2, low=low, kind="clay"); R("mug", (tx - .16, y, tz - .20), 4, low=low)
    R("chair", (tx - 1.02, 0, tz + .45), pi / 2 + .15); R("chair", (tx - .95, 0, tz - .55), pi / 2 - .3); R("stool", (tx + .05, 0, tz + 1.55), 1)

def plate_rack(R, m, x, z_, y=1.52, w=1.35, seed=0, what="crockery"):
    """A board on brackets against the back wall, with what the house is proud of."""
    m.box((x, y, z_ + .10), (w, .03, .20), "oak", vary(m, .9), None, .008, "x", .003, 2); m.box((x, y + .30, z_ + .10), (w, .03, .20), "oak", vary(m, .9), None, .008, "x", .003, 2); [m.panel([(0, 0), (.17, 0), (.15, -.05), (.03, -.16), (0, -.16)], .03, "oak", vary(m, .8), (x + s * (w / 2 - .10), y - .015 + k * .30, z_), rot_y(-pi / 2)) for s in (-1, 1) for k in (0, 1)]
    with m.push((x, 0, z_ + .10)), coarse(.5): P._stock(m, what, -w / 2 + .05, w / 2 - .05, y + .015, .2, .26, seed); P._stock(m, "jars" if what == "crockery" else what, -w / 2 + .05, w / 2 - .05, y + .315, .2, .3, seed + 1)

def wall_books(R, m, wx, zz, seed):
    """Three boards of books on the left wall."""
    for i, y in enumerate((1.05, 1.50, 1.95)):
        m.box((wx + .11, y, zz), (.22, .03, 1.9), "oak", vary(m, .8), None, .006, "z", .003, 2); [m.box((wx + .06, y - .09, zz + s * .75), (.10, .16, .03), "oak", vary(m, .8), None, .006) for s in (-1, 1)]
        with m.push((wx + .10, y + .016, zz), rot_y(pi / 2)): P.book_row(m, -.92, .92, 0, 0, .16, seed + i, .32, .9)

def bread_oven(R, m, cx, cz, c, seed):
    """Fills the baker's fire block: brick front, arched mouth, wood store, loaves going in."""
    w, d, f = 2.55, .76, .38
    with m.push((cx, 0, cz)):
        P.KitMesh.box(m, (0, .40, 0), (w, .80, d), "rubble", vary(m, 1.0), None, .03, "x", .012, 5, .3); P.KitMesh.box(m, (0, .835, .03), (w + .10, .08, d + .10), "cut", vary(m, .95), None, .02, "x", .006, 4); q = f
        for s in (-1, 1): P.KitMesh.box(m, (s * (w / 4 + .22), 1.42, -.02), (w / 2 - .44, 1.10, d - .06), "brick", vary(m, .95), None, .02, "x", .006, 3)
        P.KitMesh.box(m, (0, 1.80, -.02), (.90, .34, d - .06), "brick", vary(m, .95), None, .01, "x", .004, 2)
        a = np.linspace(0, pi, 10)
        for i in range(9): e = (a[i] + a[i + 1]) / 2; m.box((math.cos(e) * .45, 1.12 + math.sin(e) * .45, .02), (.17, .165, d - .02), "brick", vary(m, 1.1, .2), rot_z(e - pi), .012, "x", .004)
        for s in (-1, 1): m.box((s * .45, 1.0, .02), (.165, .25, d - .02), "brick", vary(m, 1.05), None, .012, "y", .004)
        m.box((0, .885, .02), (.76, .03, d), "brick", tn(.45), None, .004, "x"); m.panel([(math.cos(q_) * .40, 1.10 + math.sin(q_) * .40) for q_ in np.linspace(0, pi, 11)] + [(-.40, .88), (.40, .88)], .01, "brick", tn(.10), (0, 0, -.24)); m.slab((0, .905, -.12), (.62, .012, .22), "ember", tn()); [P.tongue(m, (x, .90, -.17), .24, .12, .03, 0, x * 9) for x in (-.24, -.12, .02, .16, .26)]; m.lamp((0, 1.15, .05), 1.3); m.lamp((0, 1.05, .50), .6)
        [m.add(P.loaf(seed + i, "round"), (-.16 + .3 * i, .90, .10 + .05 * i), None, .85) for i in range(2)]
        P.KitMesh.box(m, (0, 2.02, .0), (w + .08, .10, d + .06), "cut", vary(m, 1.0), None, .025, "x", .005, 4); top = [(w / 2 - .02, 2.07, f - .04), (w / 2 - .45, c, f - .26)]
        for s in (-1, 1): m.flat([(s * top[0][0], 2.07, f - .04), (s * top[0][0], 2.07, -f + .02), (s * top[1][0], c, -f + .02), (s * top[1][0], c, top[1][2])], (s, .3, 0), "plaster", tn(.72))
        m.flat([(-top[0][0], 2.07, f - .04), (top[0][0], 2.07, f - .04), (top[1][0], c, top[1][2]), (-top[1][0], c, top[1][2])], (0, .2, 1), "plaster", tn(.72))
        P.KitMesh.box(m, (0, .36, f + .001), (.9, .50, .02), "smooth", dye("#0f0a07"), None, .002); [m.add(P.log(i % 5, .30, .062), (-.37 + (i % 7) * .123 + .06 * (i // 7 % 2), .175 + (i // 7) * .100, f - .06), rot_y(pi / 2) @ rot_x(i * 1.3)) for i in range(27) if i % 7 < 6 or i // 7 % 2 == 0]
        m.box((1.42, 1.0, f + .06), (.03, 2.0, .02), "oak", vary(m, 1.5), rot_z(-.08), .006, "y"); m.panel([(-.14, 0), (.14, 0), (.15, .28), (.05, .36), (-.05, .36), (-.15, .28)], .015, "oak", vary(m, 1.5), (1.505, 2.25, f + .06), rot_z(pi - .08))


# --- the smithy, halls and the rest --------------------------------------------------------------------------
def forge(m, kind, x, z, h, seed, floors):
    R = Room(m, seed); X, Z = x - IN, z - IN; op, c = room(m, kind, x, z, h, seed, floors, "flags", tint=tn(.55), soot=lambda a, y: .7 * min(1, max(0, y - .8) / 2)); ceiling(m, -X, X, -Z, Z, c, "x", 1.0, .42, True); fx, fz = -.68, -z + .6; w, d, f = 2.55, .73, .365
    with m.push((fx, 0, fz)):
        P.KitMesh.box(m, (0, .37, .02), (w, .74, d + .04), "brick", vary(m, .85), None, .03, "x", .010, 5, .3); P.KitMesh.box(m, (0, .77, .03), (w + .06, .08, d + .10), "cut", vary(m, .6), None, .025, "x", .006, 4)
        P.blob(m, (.1, .83, .04), (1.5, .22, .62), "smooth", dye("#1a1614"), 6, 16, None, .16, 3); m.box((.12, .925, .05), (.72, .03, .34), "ember", tn(), None, .014, "x", .01, 3); [P.tongue(m, (-.12 + .08 * i, .92, .02 + .05 * (i % 3)), .18 + .08 * (i % 2), .10, .02, i, i) for i in range(7)]; m.lamp((.1, 1.2, .15), 2.2)
        for s in (-1, 1): P.KitMesh.box(m, (s * (w / 2 - .14), 1.30, -.12), (.28, 1.0, .45), "brick", vary(m, .6), None, .02, "y", .006, 2)
        m.flat([(-w / 2 + .28, .80, -.30), (w / 2 - .28, .80, -.30), (w / 2 - .28, 1.85, -.30), (-w / 2 + .28, 1.85, -.30)], (0, 0, 1), "brick", tn(.14)); m.beam((-w / 2 - .05, 1.86, f - .06), (w / 2 + .05, 1.86, f - .06), .16, .20, "iron", tn(.5))
        m.flat([(-w / 2, 1.90, f), (w / 2, 1.90, f), (.45, c, .12), (-.45, c, .12)], (0, .2, 1), "brick", tn(.45)); [m.flat([(s * w / 2, 1.90, f), (s * w / 2, 1.90, -f), (s * .45, c, -f), (s * .45, c, .12)], (s, .3, 0), "brick", tn(.4)) for s in (-1, 1)]
        for i in range(3): m.box((.35 + .10 * i, .96, .30 + .03 * i), (.02, .02, .5), "iron", tn(.9), rot_y(.2 * i - .2) @ rot_x(-.08), .003, "z"); 
    R("bellows", (fx - 1.34, 0, fz + .10), low=.8); R("anvil", (.62, 0, -2.55), .2); R("bucket", (1.35, 0, -2.3), fill="water"); R("washtub", (1.0, 0, fz + .9)); R("tool_rack", (X, 0, -z * .34 + 1.9 if False else 0.1), -pi / 2, kind="smith", w=1.5); R("tool_rack", (-X, 0, .3), pi / 2, kind="smith", w=1.5)
    R("bed", (-x + 1.39, 0, -z + 1.99), state="slept", colour="#5a4a3a"); R("table", (x - 1.34, 0, 1.0), v=.7); y = .865; tx = x - 1.34; [m.box((tx - .3 + .13 * i, y + .02, .3 + .1 * i), (.03, .03, .55), "iron", vary(m, 1.0), rot_y(.3 * i), .004, "z") for i in range(4)]; [m.lathe([(.055, 0), (.055, .012), (.04, .012), (.04, 0)], 12, "iron", vary(m), (tx + .25, y + .012 * i, 1.0 + .015 * i)) for i in range(5)]
    for i in range(6): a = np.linspace(-2.2, 2.2, 9); m.tube(np.stack([np.sin(a) * .06, 0 * a + 2.0, np.cos(a) * .07], 1) @ rot_z(0).T * 1.0 + [0, 0, 0], .008, 4, "iron", vary(m), caps=False) if False else None
    R("hammer", (tx - .2, y + .02, 1.7), rot=rot_z(pi / 2) @ rot_x(.4)); R("tongs", (tx + .2, y + .01, 1.3), rot=rot_x(pi / 2) @ rot_z(.4)); R("candlestick", (tx + .42, y, .1), power=.3); R("shelf", (x - 1.87, 0, -z + .49), fill="tools", low=.8, v=.6); R("barrel", (X - .4, 0, Z - .8), open_=True, fill="water"); R("sack", (-X + .4, 0, Z - .6), state="open", fill="apples", colour="#4a4238") if False else None
    P.blob(m, (-X + .7, .12, Z - .9), (1.3, .7, 1.1), "smooth", dye("#1c1a19"), 7, 12, None, .22, 3.5); R("shovel", (-X + .35, 0, Z - 1.5), rot=rot_z(-.2)); horseshoes(m, (X - .02, 1.95, 2.55), -pi / 2, 5); R("wheel", (X - .12, .56, 3.6), -pi / 2 + .0, rot=rot_y(-pi / 2) @ rot_x(-.10)); R("chopping_block", (2.4, 0, 4.6)); R("lantern", (.4, c - .5, 1.5), power=.8); m.tube([(.4, c - .5, 1.5), (.4, c - .2, 1.5)], .004, 4, "iron", tn(.6), caps=False)
    R.light(fx, 1.4, fz + 1.4, 8, 2.8); R.light(.4, 2.6, 1.5, 7, 1.2); return op, c, R

def horseshoes(m, at, yaw, n):
    with m.push(at, rot_y(yaw)):
        m.box((0, .12, .015), (n * .2, .05, .03), "oak", vary(m, .7))
        for i in range(n): a = np.linspace(-.6, pi + .6, 11); m.tube(np.stack([(i - (n - 1) / 2) * .19 + np.cos(a) * .058, -.02 + np.sin(a) * .07, 0 * a + .025], 1), .009, 5, "iron", vary(m, 1.0))

def hall(m, kind, x, z, h, seed, floors):
    """guild and town: one tall room under tie beams. barracks: low, with bunks and arms."""
    R = Room(m, seed); X, Z = x - IN, z - IN; town = kind == "town"; bar = kind == "barracks"; op, c = room(m, kind, x, z, h, seed, floors, tint=dye("#e6ddcc", "smooth", .92), dado=1.15 if not bar else None)
    if c > 4: trusses(m, X, Z, c, max(3, round(2 * z / 3.2)), .55); [m.beam((s * (x - .16), 3.62, -Z), (s * (x - .16), 3.62, Z), .16, .22, tint=vary(m, .55), rough=.01) for s in (-1, 1)]
    else: ceiling(m, -X, X, -Z, Z, c, "x", .9, .6, None); [m.beam((-X, c - .27, q), (X, c - .27, q), .24, .24, tint=vary(m, .55), rough=.012, bevel=.035) for q in (-z * .34, z * .34)]
    dust(m, [(0, 2, 24, 2.4)]); tx, tz, y = x - 1.34, 1.0, .865
    if not bar: R("hearth", (-.68, 0, -z + .6), h=c if c < 4 else 4.4, ceiling=c, mantel="hall", power=3.2); R.light(-.6, 1.1, -z + 1.7, 9, 2.6)
    R("bed", (-x + 1.39, 0, -z + 1.99), state="made", colour="#4d5a62" if bar else "#6d3a34"); R("shelf", (x - 1.87, 0, -z + .49), fill="ledgers" if not bar else "mixed", low=.8, v=.6); R("table", (tx, 0, tz)); R("trestle", (3.3, 0, -.29), L=3.1); [R("bench", (3.3 + s * 1.06, 0, -.29), L=2.8) for s in (-1, 1)]
    if bar:
        meal(R, (3.3, 0, -.29), 3.1, [(1, -.9, "stew"), (1, .2, "eaten"), (-1, -.5, "ham"), (-1, .8, "stew")], seed); R("dice_cards", (3.3, y, .75)); R("candles_melted", (3.3, y, -.35)); R("jug", (3.35, y, .1), low=.7)
        for i, (px, pz) in enumerate(((-x + 1.05, .9), (-x + 1.05, 3.6))): bunk(R, m, px, pz, seed + i)
        R("weapon_rack", (X - .35, 0, 3.7), -pi / 2, wood=False); [R("shield", (X - .02, 2.45, -1.2 + i * .75), -pi / 2, colour=[BLUE, BLUE, RED][i]) for i in range(0)]; R("armour_stand", (X - .5, 0, -3.2), -pi / 2); R("whetstone", (0, 0, 0)) if hasattr(P, "whetstone") else None; m.add(P.sword(seed), (tx, y + .02, tz - .3), rot_y(.2) @ rot_x(pi / 2)); R("candlestick", (tx + .3, y, tz + .8), power=.4); P.fold(m, (tx - .1, y, tz + .6), .3, .03, .3, UNDYED)
        R("pegs", (-3.0, 0, Z), pi, things=("coat", "bag", "coat", "hat"), w=1.4); R("chest", (-x + 2.6, 0, -z + 1.0)); [R("lantern", (q, c - .52, 0.0), power=1.0) for q in (-2.5, 3.3)]; R.light(3.3, 2.5, 0, 8, 1.6); R.light(-3, 2.5, 1, 8, 1.3)
    else:
        R("map_table", (3.3, y, -.9), 1.57, w=1.1, h=.75); R("ledger", (3.05, y, .55), -pi / 2); R("ledger", (3.55, y, .2), pi / 2 + .2, open_=False); R("inkwell", (3.35, y, .75)); R("candlestick", (3.3, y, .1), power=.5, h=.22); R("candlestick", (3.32, y, -1.62), power=.4); R("letters", (3.5, y, 1.0), n=6); R("scales", (tx + .1, y, tz + .5), -pi / 2); R("letters", (tx - .2, y, tz - .1), n=7); R("ledger", (tx - .15, y, tz - .75), -pi / 2, open_=True); R("chair", (tx - .98, 0, tz - .7), pi / 2); R("candlestick", (tx + .35, y, tz - .3), power=.4)
        R("chandelier", (0, c - .1 if c < 4 else c - .5, 0), r=1.0, n=8, drop=max(1.2, c - 4.4), kind="wheel", power=.5); R("rug", (0, .014, 1.2), w=2.1, L=2 * z - 5, kind="runner", colour="#5c2f2c" if town else "#2f4a5e"); [R("portrait", (-X, 2.55, q), pi / 2, seed=seed + i, w=.9, h=1.15) for i, q in enumerate((0.0,))]; R("tapestry", (X, 3.3, 0), -pi / 2, w=min(3.0, z * .4)) if c > 4 else None
        [R("banner", (s * (x - .32), min(c - .3, 6.4), q), s * -pi / 2, colour=BLUE if town else "#4c5a3f", w=1.1, h=2.2) for s in (-1, 1) for q in (-z * .68, 0.0, z * .68)] if c > 5 else None
        shelf_x = -X; [R("chest", (-X + .32, 0, .4 + i * 1.1), pi / 2) for i in range(2)]; R("notice_wall", (-X, 1.6, 2.2), pi / 2) if hasattr(P, "notice_wall") else None; [m.add(P.sconce(seed + i), (s * (X - .02), 1.9, q), rot_y(-s * pi / 2)) for i, (s, q) in enumerate(((-1, -1.2), (1, 3.9), (-1, 3.6)))]; R("scroll", (tx + .3, y + .0, tz + .95), 1); R("stool", (3.3, 0, 1.75)); R.light(0, 3.2, 0, 11, 2.4)
        if kind == "guild": guild_things(R, m, X, Z, seed)
        else: town_things(R, m, X, Z, seed)
    return op, c, R

def guild_things(R, m, X, Z, seed):
    R("plank_pile", (-X + 1.6, 0, Z - .75), 0, L=2.2, w=.8, n=4); R("tool_rack", (-X, 0, 4.2 if Z > 6 else 3.6), pi / 2, kind="wood", w=1.4); R("scaffold_model", (0, 0, 0)) if hasattr(P, "scaffold_model") else None; model_house(m, (3.35, .865, -.25), .5)

def town_things(R, m, X, Z, seed):
    R("lord_chair", (X - 1.2, 0, -Z + 3.2), -pi / 2, w=.9, back=2.0, cloth=BLUE); [R("bench", (-X + 2.2 + i * 1.1, 0, 3.4), 0, L=2.4) for i in range(3)]

def model_house(m, at, k):
    """A builder's model: frame, half a roof."""
    with m.push(at, rot_y(.4)):
        m.box((0, .01, 0), (.44, .02, .34), "oak", vary(m, 1.6), None, .004); [m.box((sx * .15, .10, sz * .10), (.012, .16, .012), "oak", vary(m, 2.2), None, .002, "y") for sx in (-1, 0, 1) for sz in (-1, 1)]; [m.box((0, .18, sz * .10), (.32, .012, .012), "oak", vary(m, 2.2), None, .002, "x") for sz in (-1, 1)]; [m.beam((q, .18, -.11), (q, .28, 0), .010, .010, tint=vary(m, 2.2), bevel=.002) for q in (-.15, -.05, .05, .15)]; [m.beam((q, .18, .11), (q, .28, 0), .010, .010, tint=vary(m, 2.2), bevel=.002) for q in (-.15, -.05, .05, .15)]; m.slab((-.05, .235, -.06), (.22, .006, .15), "oak", vary(m, 1.6), rot_x(-.74))

def bunk(R, m, px, pz, seed):
    """Two up, two down is what they were promised."""
    for y in (.36, 1.36): m.box((px, y, pz), (.92, .05, 2.0), "oak", vary(m, .9), None, .01, "z"); P.blob(m, (px, y + .10, pz), (.86, .18, 1.9), "linen", dye(UNDYED, "linen"), 5, 14, P._square, .05); P.blob(m, (px, y + .18, pz + .2), (.90, .10, 1.45), "linen", dye(["#4d5a62", "#5c4a3a"][int(y)], "linen"), 5, 14, P._square, .12); P.blob(m, (px, y + .20, pz - .76), (.5, .11, .3), "linen", dye(CREAM, "linen"), 5, 9, P._square, .08)
    for sx in (-1, 1):
        for sz in (-1, 1): m.beam((px + sx * .45, 0, pz + sz * .99), (px + sx * .45, 1.95, pz + sz * .99), .07, .07, tint=vary(m, .8))
    R.solids.append([[px, .95, pz], [1.0, 1.9, 2.1]])

def trusses(m, X, Z, c, n, v=.55, posts=None):
    """Tie beams on curved braces with boards above. posts: x of arcade posts that carry them."""
    over(m, -X, X, -Z, Z, c + .03); planks(m, -X, X, -Z, Z, c, .50 if X < 12 else .62, "z", 3.4, v * .8, down=True, length=6)
    nr = round(2 * X / (1.3 if X < 12 else 1.9))
    for i in range(nr): q = -X + (i + .5) * 2 * X / nr; m.beam((q, c - .08, -Z), (q, c - .08, Z), .12, .15, tint=vary(m, v), rough=.01, step=2.4, open=("+y",))
    for i in range(n):
        q = -Z + (i + .5) * 2 * Z / n; m.beam((-X, c - .33, q), (X, c - .33, q), .28, .36, tint=vary(m, v), rough=.018, step=1.2, bevel=.04)
        for s in (-1, 1): brace(m, (s * X, c - 1.75, q), (s * (X - 1.35), c - .50, q), .14, .18, v)

def brace(m, a, b, w, h, v=.55, n=5):
    """A curved knee from post a up to beam b."""
    a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, n); c = np.array([a[0], b[1], a[2]]) * .55 + (a + b) / 2 * .45
    C = ((1 - t) ** 2)[:, None] * a + (2 * t * (1 - t))[:, None] * c + (t ** 2)[:, None] * b; T = unit(np.gradient(C, axis=0)); side = unit(np.cross(b - a, [0, 1.0, 0])); O = np.cross(T, side); tt = vary(m, v); o = m.rng.random(2) * 5; k = .82; w, h = w / 2, h / 2; run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    ring = [((-k, -1), (k, -1)), ((k, -1), (1, -k)), ((1, -k), (1, k)), ((1, k), (k, 1)), ((k, 1), (-k, 1)), ((-k, 1), (-1, k)), ((-1, k), (-1, -k)), ((-1, -k), (-k, -1))]
    for i, (p, q) in enumerate(ring):
        if i % 2 and h < .05: continue
        A, B = (C + side * w * e[0] + O * h * e[1] for e in (p, q)); W = math.hypot((p[0] - q[0]) * w, (p[1] - q[1]) * h); m.grid(np.stack([A, B], 1), np.stack([np.stack([run + o[0], 0 * run + o[1] + i], 1), np.stack([run + o[0], 0 * run + o[1] + i + W], 1)], 1), "oak", tt, True, .1, flip=True)

def chapel(m, kind, x, z, h, seed, floors):
    R = Room(m, seed); X, Z = x - IN, z - IN; op, c = room(m, kind, x, z, h, seed, floors, "flags", tint=dye("#ddd6c8", "smooth", .95)); trusses(m, X, Z, c, 6, .5)
    for s in (-1, 1):
        for j in range(6): pew(R, m, s * 4, j * 2 - 4, 4.0, seed + j)
    with m.push((0, 0, -z + .65)):                         # altar in front of a niche with a lasting flame
        P.KitMesh.box(m, (0, .50, .02), (2.3, 1.0, .66), "cut", vary(m, 1.05), None, .03, "x", .006, 4, .1); P.KitMesh.box(m, (0, 1.04, .03), (2.55, .10, .74), "cut", vary(m, 1.15), None, .025, "x", .005, 4); m.cloth(np.array([[[a, 1.10, -.25], [a, 1.10, .40], [a, .72, .415], [a, .62, .42]] for a in np.linspace(-.55, .55, 5)]), .004, "linen", dye(CREAM, "linen")); m.flat([(.22, .85, .425), (0, .97, .425), (-.22, .85, .425), (0, .73, .425)], (0, 0, 1), "linen", dye(GOLD, "linen"))
        for s in (-1, 1): P.KitMesh.box(m, (s * 1.06, 2.0, -.22), (.42, 1.82, .30), "cut", vary(m, 1.0), None, .025, "y", .006, 3); [m.add(P.candlestick(seed + k, .34 - .07 * k, True, BRASS, .35), (s * (.42 + .28 * k), 1.09, -.02 + .06 * k)) for k in range(2)]
        a = np.linspace(0, pi, 10); [m.box((math.cos((p + q) / 2) * 1.02, 2.88 + math.sin((p + q) / 2) * 1.02, -.22), (.40, .36, .30), "cut", vary(m, 1.0), rot_z((p + q) / 2 - pi), .02, "x", .005) for p, q in zip(a[:-1], a[1:])]; m.panel([(math.cos(q) * .86, 2.88 + math.sin(q) * .86) for q in np.linspace(0, pi, 11)] + [(-.86, 1.1), (.86, 1.1)], .02, "plaster", dye("#8fa3b0", "smooth", .7), (0, 0, -.33)); [m.flat([(q, 2.35, -.312 + e), (0, 2.35 + q * 1.4, -.312 + e), (-q, 2.35, -.312 + e), (0, 2.35 - q * 1.4, -.312 + e)], (0, 0, 1), "brass", dye(cc, "brass")) for q, cc, e in ((.42, GOLD, 0), (.30, "#4a6a86", .004), (.17, GOLD, .008))]
        m.lathe([(.0002, 1.09), (.10, 1.09), (.04, 1.14), (.04, 1.22), (.20, 1.33), (.22, 1.36), (.19, 1.36), (.0002, 1.28)], 14, "brass", dye(BRASS, "brass"), (0, 0, -.02)); [P.tongue(m, (.06 * math.cos(i * 1.3), 1.30, -.02 + .05 * math.sin(i * 1.3)), .24 + .07 * (i % 2), .11, .02, i, i) for i in range(5)]; m.lamp((0, 1.55, .05), 2.6)
    R("rug", (0, .02, .5), w=1.6, L=2 * z - 5.5, kind="runner", colour="#4a5c6b"); R("chandelier", (0, c - .5, 1.5), r=1.15, n=10, drop=c - 4.1, kind="wheel", power=.6); [m.add(P.sconce(seed + i), (s * (X - .02), 2.1, q), rot_y(-s * pi / 2)) for i, (s, q) in enumerate(((s, q) for s in (-1, 1) for q in (-6.2, 0, 6.2)))]
    with m.push((-x + 2.4, 0, -z + 3.0)): m.lathe([(.0002, 0), (.34, 0), (.34, .10), (.17, .20), (.16, .70), (.38, .88), (.42, 1.0), (.36, 1.0), (.32, .90), (.0002, .86)], 12, "cut", vary(m, 1.1)); P.disc(m, .95, .34, "smooth", dye("#2c3a3a"), 12)
    with m.push((x - 2.4, 0, -z + 3.1), rot_y(-.35)): m.beam((0, 0, 0), (0, 1.05, 0), .10, .10, tint=vary(m, .7)); m.box((0, .03, 0), (.5, .06, .4), "oak", vary(m, .7)); m.box((0, 1.13, .02), (.62, .03, .46), "oak", vary(m, .9), rot_x(.45)); m.add(P.ledger(seed), (0, 1.16, .03), rot_x(.45))
    R("flower_pot", (1.55, 0, -z + 1.5), low=.8); R("flower_pot", (-1.55, 0, -z + 1.5), low=.8); [R("banner", (s * (x - .32), c - .5, q), -s * pi / 2, colour="#4a5c6b", w=1.0, h=2.3) for s in (-1, 1) for q in (-z * .16, z * .16)]; R.light(0, 1.9, -z + 1.6, 10, 2.6); R.light(0, 3.4, 1.5, 12, 2.2); return op, c, R

def pew(R, m, cx, cz, L, seed):
    """Seat faces the altar (-Z); collision is 4 x .35 x .61 at y .45."""
    v = .85; m.box((cx, .44, cz), (L, .045, .38), "oak", vary(m, v * 1.1), None, .012, "x", .004, 3); m.box((cx, .82, cz + .24), (L, .30, .03), "oak", vary(m, v), rot_x(-.12), .010, "x", .004, 3); m.box((cx, 1.0, cz + .255), (L, .05, .07), "oak", vary(m, v * 1.1), None, .014, "x", .003, 3)
    for s in (-1, 1): m.panel([(-.24, 0), (.27, 0), (.29, 1.02), (.20, 1.08), (.13, .62), (-.20, .56)], .05, "oak", vary(m, v * .85), (cx + s * (L / 2 - .03), 0, cz), rot_y(-pi / 2), .2)
    if seed % 3 == 0: P.book(m, (cx + (seed % 5 - 2) * .5, .48, cz), .035, .18, .13, dye("#2c3f50", "leather"), rot_y(.4) @ rot_z(pi / 2))

def tribal(m, kind, x, z, h, seed, floors):
    """lodge and hut: log walls, earth floor, hides, a longhouse fire."""
    R = Room(m, seed); X, Z = x - IN, z - IN; op, c = room(m, kind, x, z, h, seed, floors, "earth", skin="oak", tint=tn(.5), rail=False)
    for s in (-1, 1):                                       # half-round logs up the walls
        k = int(c / .34)
        for i in range(k):
            y = .17 + i * .34; free = lambda f: [w for w in op if w[0] == f and abs(w[2] - y) < w[4] / 2 + .08]
            for f, A, B in (("-z", -X, X), ("+x" if s > 0 else "-x", -Z, Z)) if s > 0 else (("-x", -Z, Z), ("+z", -X, X)):
                cuts = [(A, B)]
                for w in free(f): cuts = [q for a, b in cuts for q in ((a, min(b, w[1] - w[3] / 2)), (max(a, w[1] + w[3] / 2), b)) if q[1] - q[0] > .2]
                if f == "+z" and y < 2.9: cuts = [q for a, b in cuts for q in ((a, min(b, -1.3)), (max(a, 1.3), b)) if q[1] - q[0] > .2]
                for a, b in cuts: r = .17 + m.rng.uniform(-.012, .012); p = (lambda t: (t, y, (Z if f == "+z" else -Z))) if f[1] == "z" else (lambda t: ((X if f == "+x" else -X), y, t)); m.tube([p(a), p((a + b) / 2), p(b)], [r, r * .98, r], 8, "oak", vary(m, .62, .22, .05), caps=True)
    n = max(3, round(2 * z / 2.4)); planks(m, -X, X, -Z, Z, c, .5, "x", 2.4, .5, down=True)
    for i in range(n): q = -Z + (i + .5) * 2 * Z / n; m.tube([(-X, c - .2, q), (0, c - .16, q), (X, c - .2, q)], .15, 9, "oak", vary(m, .55), caps=False)
    R("bed", (-x + 1.39, 0, -z + 1.99), state="slept", colour="#6a4c34"); hide(m, (-x + 1.45, .60, -z + 2.3), 1.5, 1.5, seed); R("trestle", (x - 1.34, 0, 1.0), v=.8); R("shelf", (x - 1.87, 0, -z + .49), fill="mixed", low=.75, v=.7); y = .92 if False else .865
    if kind == "lodge":
        R("hearth", (-.68, 0, -z + .6), h=c, ceiling=c, mantel="plain", power=3.0, stone="rubble"); R.light(-.6, 1.1, -z + 1.7, 9, 2.6); R("trestle", (3.3, 0, -.29), L=3.1, v=.8); [R("bench", (3.3 + s * 1.06, 0, -.29), L=2.8) for s in (-1, 1)]; meal(R, (3.3, 0, -.29), 3.1, [(1, -.9, "ham"), (-1, -.2, "ham"), (1, .5, "eaten"), (-1, .9, "stew")], seed); R("candles_melted", (3.3, y, 0)); hide(m, (0, .03, 2.2), 2.4, 2.0, seed + 1); hide(m, (-5, .03, .5), 2.0, 1.7, seed + 2); [R("shield", (s * (X - .18), 2.1, q), -s * pi / 2, colour=["#7a3a2a", "#3f5a4a"][k], sign="diamond") for k, (s, q) in enumerate(((-1, 0), (1, 0)))]; R("meat_rack", (6.5, c - .4, -z + 1.4), 0); R("weapon_rack", (-X + .45, 0, 3.6), pi / 2, wood=False); R("barrel", (X - .6, 0, -2.4), low=.8); R("keg", (X - .6, 0, 3.4), -pi / 2)
    else:
        for i in range(9): a = i * tau / 9; m.stone((math.cos(a) * .55, .07, .1 + math.sin(a) * .55), (.24, .20, .22), "rock", vary(m, .9), rot_y(a), 2)
        with m.push((0, .0, .1)): m.add(P.fire(seed, .7, 2.2, 4))
        R("cauldron", (0, .75, .1)); [m.beam((math.cos(a) * .75, 0, .1 + math.sin(a) * .75), (-math.cos(a) * .06, 1.75, .1 - math.sin(a) * .06), .045, .045, "bark", vary(m, 1.2)) for a in (0, 2.1, 4.2)]; P.chain(m, (0, 1.68, .1), (0, 1.12, .1)); R.light(0, .9, .1, 7, 2.4); hide(m, (-1.6, .03, 1.6), 1.6, 1.3, seed); R("basket", (X - .5, 0, 3.0), fill="onions", low=.7)
    R("herbs", (x - 1.6, c - .3, .4)); R("herbs", (x - 1.2, c - .3, .5)); R("jug", (x - 1.2, y, .5), low=.8); R("trencher", (x - 1.6, y, 1.3), low=.7, food="ham"); R("candles_melted", (x - 1.2, y, 1.6)); return op, c, R

def hide(m, at, w, d, seed, kind="deer"):
    """A pelt spread out: neck, four rough legs and a tail, darker down the spine. w across, d along the spine."""
    n = 40; a = np.linspace(0, tau, n + 1); r = np.random.default_rng(seed + 5); e = lambda c, h, s_: h * np.exp(-(np.angle(np.exp(1j * (a - c))) / s_) ** 2)
    R0 = .86 + e(.80, .34, .26) + e(pi - .80, .32, .26) + e(-.74, .38, .26) + e(pi + .74, .36, .26) + e(pi / 2, .34, .30) + e(-pi / 2, .16, .12) + .035 * np.sin(a * 13 + seed) + .025 * np.sin(a * 7 + seed * 2); K = np.array([.001, .25, .5, .75, .92, 1.0]); X = np.cos(a)[None] * R0 * K[:, None] * w / 2.4; Z_ = np.sin(a)[None] * R0 * K[:, None] * d / 2.4; ny = noise3(np.stack([X.ravel() * 2, 0 * X.ravel(), Z_.ravel() * 2], 1), 1.3, seed).reshape(X.shape)
    Y = .012 + .010 * (ny + 1) * (1 - K[:, None] ** 4); Y[-1] = .002; c0, c1, c2 = dye({"deer": "#5a3c25", "cow": "#4a3322", "sheep": "#d8cdb4"}[kind]), dye({"deer": "#8e6a47", "cow": "#cbbba0", "sheep": "#e8dfca"}[kind]), dye("#c7b08c"); sp = np.clip(np.abs(X) / (w * .22), 0, 1)[..., None]; T = c0 * (1 - sp) + c1 * sp
    if kind == "cow": k = np.clip(ny * 4 + .4, 0, 1)[..., None]; T = c0 * k + c1 * (1 - k)
    T[-1] = T[-1] * .5 + c2 * .5
    with m.push(at, rot_y(seed * 1.7)): m.grid(np.stack([X, Y, Z_], 2), np.stack([X, Z_], 2), "linen" if kind != "sheep" else "smooth", T * (.93 + .07 * r.random((6, n + 1, 1))), closed=True, flip=True)

def shed(m, kind, x, z, h, seed, floors):
    """The mine's stores."""
    R = Room(m, seed); X, Z = x - IN, z - IN; op, c = room(m, kind, x, z, h, seed, floors, "earth", skin="boards", tint=tn(.7)); ceiling(m, -X, X, -Z, Z, c, "x", 1.0, .55, None); R("bed", (-x + 1.39, 0, -z + 1.99), state="slept", colour="#54504a"); R("table", (x - 1.34, 0, 1.0), v=.75); R("shelf", (x - 1.87, 0, -z + .49), fill="tools", v=.7, low=.8); y = .865; tx = x - 1.34
    R("lantern", (tx + .3, y, 1.5), hang=False, power=.7); R("map_table", (tx - .05, y, .7), 1.57, w=.9, h=.6); R("mug", (tx - .3, y, 1.4)); R("tool_rack", (-X, 0, .6), pi / 2); [R("pick", (-X + .3 + .12 * i, 0, Z - .3), rot=rot_x(-.12) @ rot_z(.05 * i)) for i in range(3)]; [R("crate", (X - .5, .42 * (i // 2), Z - .5 - .68 * (i % 2)), .05 * i) for i in range(3)]; [R("sack", (-X + .5 + .5 * i, 0, Z - .9), i, state=["tied", "slumped"][i % 2], colour="#7a6a50") for i in range(2)]; R("timber_pile", (0, 0, -Z + .65), L=2.4) if x > 6 else None; R("barrel", (X - .4, 0, -1.6)); R("lantern", (0, c - .55, 0), power=.9); m.tube([(0, c - .55, 0), (0, c - .1, 0)], .004, 4, "iron", tn(.6), caps=False); [R("helmet", (0, 0, 0)) for _ in ()]; R.light(0, 2.5, 0, 8, 1.6); return op, c, R


# --- the Copper Stag and the manor --------------------------------------------------------------------------------
def gallery(m, R, kind, x, z, h, v=.58):
    """Floors, rails, posts and stairs exactly on frontera._gallery's boxes."""
    manor = kind == "manor"; edge = 8.5 if manor else 5.5; rear = -z + 3.6; front = rear + 8; sx = -x + 1.76; X, Z = x - IN, z - IN; top = 3.605; under_ = 3.38; well_ = (-X, -x + 3.16, rear, front - .6)
    spans = [(-X, X, -Z, rear), (-X, -edge, rear, Z), (edge, X, rear, Z)]
    for i, (a, b, c, d) in enumerate(spans):
        hole = [well_] if i == 1 else []; planks(m, a, b, c, d, top, .30, "x" if i == 0 else "z", 1.8, 1.0, holes=hole, plain=True); planks(m, a, b, c, d, under_, .40, "z" if i == 0 else "x", 2.4, v * .85, holes=hole, down=True)
        if i == 0: [m.beam((q, under_ - .08, c), (q, under_ - .08, d), .13, .16, tint=vary(m, v), rough=.01, step=1.8, open=("+y",)) for q in np.arange(a + .5, b, 1.05 if X < 12 else 1.4)]
        else:
            for q in np.arange(c + .6, d, 1.05 if X < 12 else 1.4):
                for p0, p1 in _cut(a, b, q, .1, hole, "x"): m.beam((p0, under_ - .08, q), (p1, under_ - .08, q), .13, .16, tint=vary(m, v), rough=.01, step=1.8, open=("+y",))
        for (p0, p1, q0, q1) in ([(a, b, c, d)] if i != 1 else [(-x + 3.16, b, c, d), (a, -x + 3.16, front - .6, d)]): over(m, p0, p1, q0, q1, under_ + .03); m.flat([(p0, top - .03, q0), (p1, top - .03, q0), (p1, top - .03, q1), (p0, top - .03, q1)], (0, 1, 0), "smooth", dye("#17110c"))
    for s in (-1, 1): m.beam((s * edge, 3.6, rear), (s * edge, 4.72, rear), .17, .17, tint=vary(m, v), rough=.004, bevel=.03); m.lathe([(.06, 0), (.095, .05), (.08, .12), (.0002, .15)], 9, "oak", vary(m, v * 1.4), (s * edge, 4.72, rear))
    # posts carry on up to the roof, with knees
    posts = [q for q in range(math.ceil(rear), math.floor(z), 3)]; c = h - .11
    for s in (-1, 1):
        m.beam((s * edge, 3.49, rear), (s * edge, 3.49, Z), .26, .30, tint=vary(m, v), rough=.012, step=1.5, bevel=.035)
        for q in posts:
            m.beam((s * edge, 0, q), (s * edge, 3.36, q), .27, .27, tint=vary(m, v), rough=.014, step=.9, bevel=.04, grime=.12); m.beam((s * edge, 3.62, q), (s * edge, c - .45, q), .22, .22, tint=vary(m, v), rough=.012, step=1.0, bevel=.035); P.KitMesh.box(m, (s * edge, .10, q), (.40, .20, .40), "cut", vary(m, .85), None, .03, "y", .006, 1, .3)
            for e in (-1, 1): brace(m, (s * edge, 2.45, q + e * .10), (s * edge, 3.32, q + e * .95), .12, .15, v)
            brace(m, (s * edge, c - 1.7, q), (s * (edge - 1.3), c - .52, q), .14, .17, v)
        rail(m, (s * edge, 3.6, rear), (s * edge, 3.6, Z), v, manor)
    m.beam((-edge, 3.49, rear), (edge, 3.49, rear), .26, .30, tint=vary(m, v), rough=.012, step=1.5, bevel=.035); rail(m, (-edge, 3.6, rear), (edge, 3.6, rear), v, manor)
    rail(m, (-x + 3.16, 3.6, rear), (-x + 3.16, 3.6, front - .6), v, manor)
    # stairs: twenty treads, a string either side, a polished rail
    for i in range(20): t = (i + 1) * .18; zc = front - (i + .5) * .4; m.box((sx, t - .025, zc + .015), (2.62, .05, .44), "oak", vary(m, 1.05), None, .014, "x", .003, 2, .10 if i % 3 else .2); m.slab((sx, t - .11, zc + .19), (2.56, .14, .025), "oak", vary(m, .7), None, "x", open=("-z", "+y", "-y", "+x", "-x"))
    for s in (-1, 1): m.beam((sx + s * 1.33, -.02, front + .06), (sx + s * 1.33, 3.52, front - 7.95), .07, .32, tint=vary(m, v), rough=.006, step=1.6)
    A, B = np.array([sx + 1.31, .98, front - .05]), np.array([sx + 1.31, 4.50, front - 7.85]); m.beam(A, B, .09, .10, tint=vary(m, v * 1.6), rough=.004, step=1.6, bevel=.03); m.beam((sx + 1.31, 0, front + .02), (sx + 1.31, 1.18, front + .02), .14, .14, tint=vary(m, v)); m.lathe([(.05, 0), (.085, .05), (.07, .11), (.0002, .14)], 10, "oak", vary(m, v * 1.4), (sx + 1.31, 1.18, front + .02))
    for i in range(19): zc = front - (i + .5) * .4; y0 = (i + 1) * .18; m.add(baluster(i % 4, y1=.98 + (front - .05 - zc) * .4513 - y0 - .03, v=v), (sx + 1.31, y0, zc))
    stair_wall(m, sx, front, rear, X, v)
    return edge, rear, front, sx, posts, c

def stair_wall(m, sx, front, rear, X, v):
    """Boards close the triangle under the stairs, with a small door."""
    n = 16; xx = sx + 1.30
    for i in range(n):
        a = front - .75 - i * .45; b = a - .445; ya, yb = (front - a) * .45 - .24, (front - b) * .45 - .24; t = vary(m, v * 1.2); o = m.rng.random() * 5
        if yb < .12: continue
        ya = max(ya, .04); K = np.linspace(0, 1, 4); Q = np.stack([np.stack([np.full(4, xx), .03 + (y - .03) * K, np.full(4, q)], 1) for q, y in ((a, ya), (b, yb))]); m.grid(Q, np.stack([Q[..., 1] + o, Q[..., 2]], 2), "oak", t, flip=False)
    with m.push((xx + .01, .0, front - 6.55), rot_y(pi / 2)): P.door(m, (0, 1.0, 0), .8, 1.9, v * 1.5, 1)

def baluster(seed, y1=.9, v=.6):
    m = Mesh(seed); r = .022; m.lathe([(r * .95, 0), (r * .8, y1 * .14), (r * 1.45, y1 * .36), (r * .7, y1 * .82), (r * 1.1, y1)], 5, "oak", vary(m, v * 1.2), hard=80); return m

def rail(m, a, b, v, fine):
    """Gallery rail, 1 m high."""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); d = (b - a) / L; up = np.array([0, 1.0, 0]); m.beam(a + up * .98, b + up * .98, .12, .10, tint=vary(m, v * 1.5), rough=.005, step=1.6, bevel=.032); m.beam(a + up * .10, b + up * .10, .08, .08, tint=vary(m, v), rough=.005, step=1.6); n = int(L / (.30 if not fine else .36)); bs = [baluster(i, .80, v) for i in range(3)]
    for i in range(1, n): p = a + d * L * i / n + up * .13; m.add(bs[i % 3], p) if fine or i % 1 == 0 else None

def pub(m, kind, x, z, h, seed, floors):
    """The Copper Stag."""
    R = Room(m, seed); R.low = .45; X, Z = x - IN, z - IN; warm = dye("#e2c79b", "smooth", .85); op, c = room(m, kind, x, z, h, seed, floors, tint=warm, dado=1.20, v=.85, soot=lambda a, y: .45 * min(1, max(0, y - 2.2) / 3)); edge, rear, front, sx, posts, c = gallery(m, R, kind, x, z, h, .50); trusses(m, X, Z, c, 5, .42); y = .865
    # the hearth and its corner
    R("hearth", (-4.6, 0, -z + .63), h=3.38, ceiling=3.38, mantel="kitchen", power=5.5, stone="rubble"); chimney_breast(m, -4.6, -z + .63, 3.6, c); R.light(-4.6, 1.2, -z + 1.9, 10, 3.2); R("chair", (-6.05, 0, -5.2), 2.3 + pi * 0, cushion=RED); R("chair", (-3.15, 0, -5.35), -2.5 + pi * 0, cushion="#5d6b45") if False else None; R("firewood", (-6.6, 0, -z + .55), L=1.0, h=.8, d=.36, posts=False, low=.8); hide(m, (-4.6, .022, -5.45), 1.7, 1.5, 3, "cow")
    # bar: collision 6.8 x 1.14 x .94 at z -4.4
    R("bar_counter", (0, 0, -4.4)); t = 1.27; backbar(R, m, z, seed)
    [R("bar_stool", (-2.42 + i * 1.59, 0, -3.42), i) for i in range(4)]
    for i, (a, b, k) in enumerate(((-2.75, -.1, "wood"), (-1.15, .22, "pewter"), (-1.0, .05, "wood"), (.55, .25, "pewter"), (1.7, .2, "clay"), (1.88, .1, "wood"), (2.9, .24, "pewter"))): R("mug", (a, t, -4.4 + b), i, low=.8, kind=k)
    R("trencher", (-2.35, t, -4.18), .3, low=.8, food="pie"); R("bread_cut", (2.35, t, -4.35), .2, low=.85); R("cheese", (2.95, t, -4.5), 1, low=.8); R("candles_melted", (-.4, t, -4.3)); R("candlestick", (1.2, t, -4.55), power=.7); R("beer_pump", (.0, t, -4.55)); R("beer_pump", (.22, t, -4.55)); P.fold(m, (.75, t, -4.35), .24, .03, .2, CREAM); R("dice_cards", (-1.9, t, -4.45)); R("ledger", (3.2, t, -4.3), .1, low=.8) if False else None
    R("cat", (-6.05, .47, -5.2), 1.0); R("cat", (1.05, t, -4.52), 2.2, coat_="#4a4642") if False else None
    # tables: 1.28 x 4 at x 3.48, benches either side
    for s in (-1, 1): R("trestle", (s * 3.48, 0, 0), L=4.0, v=.8); [R("bench", (s * 3.48 + e * 1.06, 0, 0), L=3.7, v=.8) for e in (-1, 1)]
    meal(R, (-3.48, 0, 0), 4, [(-1, -1.45, "stew"), (1, -1.0, "ham"), (-1, -.2, "eaten"), (1, .35, "stew"), (-1, 1.1, "pie"), (1, 1.5, "cheese")], seed); meal(R, (3.48, 0, 0), 4, [(1, -1.4, "stew"), (-1, -.8, "ham"), (1, .1, "stew"), (-1, .9, "eaten"), (1, 1.45, "ham")], seed + 1)
    for s in (-1, 1): R("candles_melted", (s * 3.48, y, -.55)); R("candlestick", (s * 3.46, y, .75), power=.7, h=.2); R("jug", (s * 3.5, y, -.15), low=.8, h=.27); R("bread_cut", (s * 3.52, y, 1.25), 1.5, low=.8); R("loaf", (s * 3.4, y, -1.75), low=.75)
    R("dice_cards", (3.45, y, .35)); R("bowl", (-3.5, y, .3), low=.8, fill="apples", r=.13)
    # barrels along the right wall (collision 1.25 cubes)
    for i in range(4): R("barrel", (8.8, 0, -6 + i * 1.58), i, h=1.25, r=.50, v=.8); R(["mug", "candlestick", "jug", "mug"][i], (8.7, 1.215, -5.9 + i * 1.58), i, low=.8)
    # a settle and a small table in the front right corner, away from everybody's feet
    settle(m, (X - .28, 0, 5.6), -pi / 2, 2.6); R("stool", (8.35, 0, 6.6), 1); m.lathe([(.0002, .70), (.40, .70), (.42, .72), (.41, .745), (.0002, .745)], 18, "oak", vary(m, .8), (8.75, 0, 5.5)); m.lathe([(.05, .08), (.045, .4), (.06, .70)], 9, "oak", vary(m, .7), (8.75, 0, 5.5)); [m.beam((8.75, .10, 5.5), (8.75 + math.cos(a) * .32, .02, 5.5 + math.sin(a) * .32), .05, .06, tint=vary(m, .7)) for a in (.4, 2.5, 4.6)]; R("mug", (8.7, .745, 5.35)); R("mug", (8.9, .745, 5.7), 2, kind="pewter"); R("candles_melted", (8.8, .745, 5.5)); R.solids += [[[X - .28, .6, 5.6], [.6, 1.2, 2.7]], [[8.75, .38, 5.5], [.7, .76, .7]]]
    # the landlord himself, and things on the walls
    m.add(P.stag_trophy(seed), (0, 5.05, rear + .28), None, 1.35); trophy_board(m, rear, edge)
    [R("portrait", (X, 2.55, q), -pi / 2, w=.62, h=.76) for q in (.35,)]; [m.add(P.sconce(seed + i), (s * (edge - .14), 2.05, q), rot_y(-s * pi / 2)) for i, (s, q) in enumerate((s, q) for s in (-1, 1) for q in posts[1:3])]; R("pegs", (6.0, 0, Z), pi, w=1.6, things=("coat", "hat", "coat", "bag", "hat")) if False else None
    [garland(m, (s * (edge - .17), 3.30, posts[i] + .15), (s * (edge - .17), 3.30, posts[i + 1] - .15), seed + i) for s in (-1, 1) for i in range(len(posts) - 1)]
    R("meat_rack", (2.0, 3.12, -5.6), 0, w=1.8); R("meat_rack", (-1.4, 3.12, -5.6), 0, w=1.4); [R("banner", (s * (edge - .20), 6.65, q), -s * pi / 2, colour=RED, sign="stag", w=1.0, h=1.9) for s, q in ((-1, posts[1] + 1.5), (1, posts[1] + 1.5))]
    [R("chandelier", (0, c - .5, q), r=1.05, n=10, drop=c - .5 - 4.35, kind="wheel", power=1.1) for q in (-2.6, 2.6)]; R.light(0, 4, 0, 13, 2.9); R.light(0, 3, z - 2, 8, 1.4); R("rug", (0, .014, 5.6), w=1.9, L=2.2, kind="rag"); R("chest", (-9.2, 0, 5.4), pi / 2); R("broom", (X - .15, 0, Z - .25), rot=rot_z(.08)); R("barrel", (-9.2, 0, 6.8), lying=False); R("lantern", (-9.2, .90, 6.8), hang=False, power=.7); dust(m, [(0, 4, 26, 3), (-4.5, -5, 16, 1.4), (5, 2, 20, 2.5)])
    # upstairs: beds where they were, a lamp and a wash stand each side
    for s in (-1, 1): bx = s * (edge + 1.52); R("bed", (bx, 3.6, z - 2.2), pi * 0, state=["made", "slept"][s > 0], colour="#3f5d6e", low=.8); R("lantern", (s * (X - .3), 5.6, 0), power=.8, low=.8)
    R("washstand", (X - .3, 3.6, 2.6), -pi / 2, low=.7); R("chest", (X - .35, 3.6, 0.6), -pi / 2, low=.8); [R("wardrobe", (0.0, 3.6, -Z + .32), low=.8)]; [m.add(P.sconce(seed + 9), (q, 5.3, -Z + .02)) for q in (-2.2, 2.2)]; R("rug", (0, 3.61, -z + 1.9), pi / 2, w=1.3, L=6, kind="runner", colour="#6a3a30")
    return op, c, R

def chimney_breast(m, cx, cz, y0, y1, w=1.9, d=.60):
    P.KitMesh.box(m, (cx, (y0 + y1) / 2, cz - .05), (w, y1 - y0, d), "plaster", tn(.7), None, .04, "y", .012, 4)

def backbar(R, m, z, seed):
    """Behind the bar: five casks on a stillage (as before), a shelf of bottles over them."""
    zc = -z + .85
    m.box((0, .07, zc), (6.2, .14, .80), "oak", vary(m, .55), None, .015, "x", .004, 5)
    for k in range(-2, 3):
        with coarse(.5): b = P.barrel(seed + k + 5, .86, .40, lying=True, v=.8)
        m.add(b, (k * 1.14, .16, zc + .0), rot_y(-pi / 2)); m.lathe([(.014, 0), (.014, .08), (.02, .085), (.02, .10)], 7, "brass", dye(BRASS, "brass"), (k * 1.14, .30, zc + .43), rot_x(pi / 2)); m.box((k * 1.14, .335, zc + .50), (.055, .012, .012), "brass", dye(BRASS, "brass"))
        for s in (-1, 1): m.box((k * 1.14 + s * .30, .20, zc), (.16, .14, .70), "oak", vary(m, .55), rot_z(s * .5), .015, "z")
    for s in (-1, 1): m.box((s * 3.05, 1.25, zc - .12), (.09, 2.36, .55), "oak", vary(m, .5), None, .012, "y")
    m.box((0, 1.30, zc - .06), (6.2, .07, .66), "oak", vary(m, .8), None, .014, "x", .004, 6); m.box((0, 1.82, zc - .22), (6.0, .04, .30), "oak", vary(m, .7), None, .008, "x", .004, 6); m.box((0, 2.30, zc - .22), (6.0, .04, .30), "oak", vary(m, .7), None, .008, "x", .004, 6); m.box((0, 2.50, zc - .10), (6.4, .16, .50), "oak", vary(m, .5), None, .03, "x", .004, 6)
    for i in range(10): m.slab((-2.7 + i * .6, 1.9, -z + .24), (.59, 1.15, .02), "oak", vary(m, .5), grain="y", open=("-z", "+y", "-y", "+x", "-x"))
    r = m.rng
    with coarse(.4):
        for y, h in ((1.335, .30), (1.84, .27), (2.32, .22)):
            q = -2.85
            while q < 2.85:
                k = r.random()
                if y < 1.4 or k > .24: h_ = h * r.uniform(.8, 1.08); w = r.uniform(.075, .11); c_ = [("#24341f", "#3c2812", "#1c2b33", "#5a4a22", "#43201a")[int(r.integers(5))]]; m.lathe([(w * .46, 0), (w * .5, h_ * .06), (w * .48, h_ * .52), (w * .15, h_ * .72), (w * .16, h_), (.0002, h_ + .004)], 12, "smooth", dye(c_[0]), (q + w / 2, y, zc - .22 + r.uniform(-.03, .05) + (.10 if y < 1.4 else 0))); (m.lathe([(w * .505, h_ * .16), (w * .505, h_ * .42)], 12, "smooth", dye("#cdbb93"), (q + w / 2, y, zc - .22 + (.10 if y < 1.4 else 0) + .02)) if r.random() < .25 else None); q += w + (r.uniform(.004, .03) if r.random() < .8 else r.uniform(.10, .35)); continue
                if y > 1.4 and k < .16: g = P.jug(int(r.integers(99)), h * .8); w = .19
                elif k < .24: g = P.mug(int(r.integers(9)), "pewter", False); w = .12
                else: g = P.bottle(int(r.integers(99)), None, h * r.uniform(.8, 1.05)); w = .092
                m.add(g, (q + w / 2, y, zc - .22 + r.uniform(-.03, .05) + (.10 if y < 1.4 else 0)), rot_y(r.uniform(0, 6))); q += w + r.uniform(.01, .10)
    R("candlestick", (-2.6, 1.335, zc + .16), power=.8, h=.2); R("candlestick", (2.6, 1.335, zc + .16), power=.8, h=.2); m.lamp((0, 2.1, zc + .35), .5)

def trophy_board(m, rear, edge):
    """A carved board under the stag, on the gallery's rail."""
    m.box((0, 4.10, rear + .20), (3.6, .62, .05), "oak", vary(m, .45), None, .012, "x", .003, 4); [m.box((0, 4.10 + s * .33, rear + .22), (3.75, .06, .08), "oak", vary(m, .7), None, .015, "x") for s in (-1, 1)]

def garland(m, a, b, seed):
    """Dried hops slung between two posts."""
    pts = P.sag(a, b, .22, 12); P.rope(m, pts, .008, dye("#5f5a30", "linen")); r = np.random.default_rng(seed)
    for i in range(34): p = pts[r.integers(13)] * .5 + pts[r.integers(13)] * 0 + pts[min(12, r.integers(13))] * 0; k = r.random() * 12; j = int(k); p = pts[j] * (1 - k + j) + pts[min(j + 1, 12)] * (k - j); P.leaf(m, p + r.uniform(-.03, .03, 3), (r.uniform(-1, 1), r.uniform(-1.2, .2), r.uniform(-1, 1)), .10, .075, .3, dye(["#6d7038", "#7f7d42", "#59612f"][i % 3], v=r.uniform(.6, 1.1)), .3, 2)

def settle(m, at, yaw, L):
    """A high-backed bench, back at -Z."""
    with m.push(at, rot_y(yaw)):
        m.box((0, .44, .05), (L, .05, .46), "oak", vary(m, .7), None, .014, "x", .004, 3); n = 6
        for i in range(n): m.box((-L / 2 + L / n * (i + .5), .82, -.20), (L / n - .005, .80, .03), "oak", vary(m, .55), rot_x(-.06), .006, "y")
        m.box((0, 1.25, -.22), (L + .06, .07, .08), "oak", vary(m, .65), None, .02, "x"); m.box((0, .22, .24), (L, .38, .03), "oak", vary(m, .5), None, .008, "x", 0, 2, .2)
        for s in (-1, 1): m.panel([(-.26, 0), (.30, 0), (.30, .62), (.10, .72), (-.08, 1.24), (-.28, 1.24)], .05, "oak", vary(m, .55), (s * (L / 2), 0, 0), rot_y(-pi / 2) @ np.diag([1, 1, 1.0]))
        P.blob(m, (-L * .22, .53, .05), (.55, .14, .42), "linen", dye(RED, "linen"), 5, 12, P._square, .07); P.blob(m, (L * .25, .53, .05), (.55, .14, .42), "linen", dye("#5d6b45", "linen"), 5, 12, P._square, .07)

def manor(m, kind, x, z, h, seed, floors):
    """The baron's hall: good bones, sold silver, pale squares where the pictures were."""
    R = Room(m, seed); R.low = .45; X, Z = x - IN, z - IN; pale = dye("#dcd2be", "smooth", .9); op, c = room(m, kind, x, z, h, seed, floors, tint=pale, dado=1.35, v=.8); edge, rear, front, sx, posts, c = gallery(m, R, kind, x, z, h, .52); trusses(m, X, Z, c, 7, .45); y = .865
    # two long tables, benches; one laid at the head for four, the rest bare
    for s in (-1, 1): R("trestle", (s * 3.48, 0, 0), L=8.0, v=.72); [R("bench", (s * 3.48 + e * 1.06, 0, 0), L=7.7, v=.72) for e in (-1, 1)]
    meal(R, (-3.48, 0, 0), 8, [(-1, -3.3, "stew"), (1, -3.2, "eaten"), (-1, -2.2, "cheese"), (1, -2.1, "stew")], seed); meal(R, (3.48, 0, 0), 8, [(1, -3.2, "empty"), (-1, -3.2, "empty"), (1, -2.2, "empty"), (1, 2.6, "book")], seed)
    for s in (-1, 1): [R("candlestick", (s * 3.48, y, q), power=.8, h=.30, metal=[PEWTER, BRASS][s > 0]) for q in (-2.7, .2, 3.0)]
    R("jug", (-3.42, y, -1.6), low=.8, h=.28); R("bread_cut", (-3.5, y, -3.75), low=.85); R("bowl", (-3.45, y, -.9), low=.8, fill="apples", r=.14, kind="pewter"); R("letters", (3.4, y, 1.7), n=9); R("letters", (3.7, y, 3.4), n=6); R("ledger", (3.35, y, .9), .3, open_=False); P.fold(m, (3.5, y, -1.2), .5, .05, .4, CREAM)
    # the seat: collision 2.2 x 1.06 x 1.8 at z -9
    R("lord_chair", (0, 0, -z + 1.75), cloth=RED, w=1.15, back=2.75); canopy(m, z, c)
    [R("banner", (s * 2.43, 4.1 if False else 3.26, -Z + .06), 0, colour=BLUE, w=1.40, h=2.7, torn=s > 0, pole=True) for s in (-1, 1)]
    R("hearth", (-4.6, 0, -z + .63), h=3.38, ceiling=3.38, mantel="hall", power=5.5, stone="cut"); chimney_breast(m, -4.6, -z + .63, 3.6, c); R.light(-4.6, 1.2, -z + 1.9, 10, 3.0); [R("chair", (-6.2, 0, -z + 2.2), 2.2, cushion=BLUE), R("firewood", (-6.65, 0, -z + .5), L=1.0, h=.6, d=.34, posts=False, low=.8)]
    # partitions (x 8.6) with portals; private rooms beyond
    for s in (-1, 1): partitions(m, s, z, seed)
    for s in (-1, 1):
        R("shelf", (s * 11, 0, -z + .45), fill=["books", "mixed"][s > 0], v=.6, low=.75); R("bed", (s * 16, 0, -z + 2), fine=True, colour=[BLUE, "#6d3a34"][s > 0]); R("table", (s * 12, 0, 3), L=3.0); R.light(s * 13, 2.6, 1, 10, 1.9); R("lantern", (s * 13, 2.75, 1), power=1.4, low=.9); m.tube([(s * 13, 2.75, 1), (s * 13, 3.36, 1)], .004, 4, "iron", tn(.6), caps=False); R("rug", (s * 13.2, .014, -2.2), w=2.4, L=3.2, colour=["#38505f", "#6a3230"][s > 0]); R("chest", (s * 16, 0, -z + 3.65), fill=None)
    kitchen(R, m, x, z, seed); study(R, m, x, z, seed)
    # walls of the hall
    [R("banner", (s * 8.36, 4.40 if False else 3.30, q * 2.32), -s * pi / 2, colour=BLUE, w=1.2, h=2.2, torn=(q + s) % 3 == 0, pole=True) for s in (-1, 1) for q in (-2, 0, 2)] if False else hall_walls(R, m, z, edge, seed)
    R("rug", (0, .014, 1.6), w=2.1, L=2 * z - 6.2, kind="runner", colour="#7c2f2c", worn=.8); [R("chandelier", (0, c - .5, q), r=1.25, n=12, drop=c - .5 - 4.5, kind=["wheel", "crown"][i], power=1.2) for i, q in enumerate((-2.6, 2.6))]; R.light(0, 4, 0, 13, 2.9); R.light(0, 3, z - 2, 8, 1.6)
    R("armour_stand", (-7.7, 0, z - 1.4), 2.4); R("armour_stand", (7.7, 0, z - 1.4), -2.4); dust(m, [(0, 5, 30, 4), (-4.5, -8, 14, 1.4)])
    # upstairs, on the collision that is there
    [R("bed", (s * (edge + 1.52), 3.6, z - 2.2), state=["made", "bare"][s > 0], colour=[RED, BLUE][s > 0], fine=s < 0, low=.8) for s in (-1, 1)]; R("shelf", (3.6, 3.6, -z + .5), fill="books", v=.6, low=.7); R("table", (14, 3.6, 2), L=3.2); [R("bench", (14 + e * 1.06, 3.6, 2), L=2.9) for e in (-1, 1)]; R("shelf", (14, 3.6, -z + .5), fill="ledgers", v=.6, low=.7); R("bed", (-12, 3.6, -3), colour=RED, fine=True, low=.8); R("candlestick", (14, 4.465, 2.4), power=.8); R("map_table", (14, 4.465, 1.4), 1.57); wall_block(m, (-13, 1.75, front + 1.8), (3, 3.5, .24)); [R("lantern", (s * (X - .35), 5.7, 0), power=1.0) for s in (-1, 1)]; [m.add(P.sconce(seed + 9 + i), (q, 5.3, -Z + .02)) for i, q in enumerate((-9, 0.4, 9))]; R("rug", (0, 3.61, -z + 1.9), pi / 2, w=1.5, L=12, kind="runner", colour="#6a3a30"); [R("portrait", (q, 5.25, -Z + .02), seed=seed + i, w=.95, h=1.2) for i, q in enumerate((-1.2, 1.35, 5.8))]
    return op, c, R

def wall_block(m, at, size, tint=None):
    """An inside wall: plaster both sides, oak post at the ends."""
    x, y, z = at; w, h, d = size; P.KitMesh.box(m, at, size, "plaster", dye("#dcd2be", "smooth", .9) if tint is None else tint, None, .02, "x" if w > d else "z", .008, max(2, round(max(w, d) / .8)), .15); 
    for s in (-1, 1): e = (x + s * (w / 2 - .05), z) if w > d else (x, z + s * (d / 2 - .05)); m.beam((e[0], 0, e[1]), (e[0], h, e[1]), .30 if w < d else .16, .16 if w < d else .30, tint=vary(m, .5), up=(0, 0, 1), rough=.008, bevel=.03)

def partitions(m, s, z, seed):
    """frontera's three lengths of inner wall at x 8.6, linked over the gaps by lintels with curtains."""
    for c, L in ((-(z - 2), 4.0), (0.0, 6.0), (z - 2, 4.0)):
        wall_block(m, (s * 8.6, 1.68, c), (.28, 3.36, L - .02)); a, b = c - L / 2, c + L / 2
        for e in (-1, 1):
            n = max(1, round(L / .8)); 
            for i in range(n): q = a + L / n * (i + .5); m.slab((s * 8.6 + e * .155, .66, q), (.018, 1.0, L / n - .10), "oak", vary(m, .55), None, "y", open=("-y", "+y"))
            m.bar((s * 8.6 + e * .16, .09, c), (.05, .18, L), "oak", vary(m, .5), None, .012, "z", 0, 3, .3); m.bar((s * 8.6 + e * .165, 1.25, c), (.07, .06, L), "oak", vary(m, .6), None, .018, "z", 0, 3)
    for g in (-5.0, 5.0):
        m.beam((s * 8.6, 3.05, g - 2.05), (s * 8.6, 3.05, g + 2.05), .32, .26, tint=vary(m, .5), rough=.01, bevel=.035); m.slab((s * 8.6, 3.28, g), (.22, .20, 4.0), "plaster", dye("#dcd2be", "smooth", .9)); [brace(m, (s * 8.6, 2.2, g + e * 1.98), (s * 8.6, 2.94, g + e * 1.2), .16, .14, .5) for e in (-1, 1)]
        m.tube([(s * 8.6 - s * .22, 2.86, g - 1.95), (s * 8.6 - s * .22, 2.86, g + 1.95)], .018, 6, "brass", dye(BRASS, "brass")); [m.add(P.curtain(seed + int(g), .85, 2.75, "#5c2f33", True), (s * 8.6 - s * .22, 2.85, g + e * 1.6), rot_y(pi / 2 if e > 0 else -pi / 2)) for e in (-1, 1) if not (s > 0 and g > 0 and e > 0)]      # the seized goods stand there

def canopy(m, z, c):
    """Cloth of estate over the seat, from the landing's edge."""
    y = 3.30; zz = -z + .30; m.box((0, y, zz + .75), (2.5, .07, 1.5), "oak", vary(m, .45), None, .02, "x"); red = dye(RED, "linen", .9)
    m.add(P.curtain(3, 2.1, 2.9, RED, False, 7), (0, y - .03, zz + .02)); n = 13; U = np.linspace(-1.27, 1.27, n); Q = np.stack([np.stack([U, y + .03 - (0 * U if j == 0 else .30 + .05 * np.abs(np.sin(U * 5))), np.full(n, zz + 1.52 + .02 * j)], 1) for j in (0, 1)], 1); m.cloth(Q, .006, "linen", red); [m.cloth(np.stack([np.stack([np.full(7, s * 1.27), y + .03 - (0 if j == 0 else 1) * (.30 + .05 * np.abs(np.sin(np.linspace(0, 1.5, 7) * 5))), zz + np.linspace(0, 1.5, 7)], 1) for j in (0, 1)], 1), .006, "linen", red) for s in (-1, 1)]; m.box((0, y + .03, zz + 1.53), (2.6, .05, .04), "brass", dye(GOLD, "brass"), None, .01, "x")

def hall_walls(R, m, z, edge, seed):
    """Between hall and wings, above the panelling: banners, and squares where pictures used to be."""
    for s in (-1, 1):
        x = s * 8.42; [R("banner", (x, 3.20, q), -s * pi / 2, colour=BLUE, w=1.05, h=1.85, torn=q != 0) for q in (-2.0, 0.0, 2.0)]
        P.KitMesh.box(m, (x + s * .012, 2.25, s * 9.0 * 1), (.02, 1.15, .90), "plaster", dye("#efe7d6", "smooth", 1.0), None, .004); m.lathe([(.006, 0), (.008, .03)], 5, "iron", tn(.7), (x + s * .02, 2.95, s * 9.0), rot_z(s * pi / 2)); m.add(P.portrait(seed + s + 2, .9, 1.15), (x, 2.25, -s * 9.0), rot_y(-s * pi / 2)); [m.add(P.sconce(seed + i), (x, 1.95, q), rot_y(-s * pi / 2)) for i, q in enumerate((-2.85, -1.0, 1.0, 2.85))]

def kitchen(R, m, x, z, seed):
    """The right wing is where the household still works."""
    y = .865; t = (12, 0, 3); R("bread_cut", (11.8, y, 2.2), .4); R("cabbage", (12.3, y, 2.6)); R("cabbage", (12.2, y, 2.95), 2); R("bowl", (11.7, y, 3.4), fill="stew", r=.12); [R("carrot", (12.3 + .05 * i, y, 3.5), .2 * i) for i in range(4)]; [R("onion", (11.75 + .09 * i, y, 3.85)) for i in range(4)]; R("knife", (12.0, y, 3.7), 1); R("jug", (12.4, y, 4.1), h=.3); R("pie", (12.0, y, 4.25)); R("candlestick", (12.1, y, 3.05), power=.8); R("dresser", (18.9, 0, -.0), -pi / 2, low=.85, w=2.0); R("meat_rack", (12, 3.15, 3.0), pi / 2, w=2.4); R("barrel", (18.9, 0, 5.2)); R("sack", (18.9, 0, 6.2), state="open"); R("sack", (18.8, 0, 6.8), state="slumped"); R("crate", (17.9, 0, 6.6), .2, open_=True, fill="cabbages"); R("basket", (17.3, 0, 6.5), fill="onions"); R("stool", (10.8, 0, 3.6)); R("stool", (13.2, 0, 2.4)); R("washtub", (9.6, 0, z - .9)); R("broom", (9.1, 0, z - .35), rot=rot_z(-.1)); R("dough_trough", (14.6, 0, z - .8)); R("herbs", (12.4, 3.2, 1.2)); R("garlic", (11.6, 3.2, 1.2))

def study(R, m, x, z, seed):
    """The left wing keeps the books that say how bad it is."""
    y = .865; R("ledger", (-12.1, y, 2.6), pi / 2); R("ledger", (-11.7, y, 3.2), pi / 2 + .2, open_=False); R("ledger", (-11.75, y + .05, 3.22), pi / 2 - .1, open_=False); R("letters", (-12.3, y, 3.7), n=10); R("letters", (-11.8, y, 4.1), n=6); R("inkwell", (-11.75, y, 2.35)); R("candlestick", (-12.35, y, 2.1), power=.8); R("map_table", (-12.05, y, 1.95 if False else 4.35 - .55), 1.57, w=.6, h=.45) if False else None; R("chair", (-13.1, 0, 2.7), pi / 2, cushion=RED); R("chair", (-10.9, 0, 3.4), -pi / 2); R("wardrobe", (-14.4, 0, z - .5), pi, w=1.6); R("chest", (-11.8, 0, z - .5), pi); R("washstand", (-9.3, 0, -z + .6)); R("scroll", (-12.2, y, 1.75), .4); R("scroll", (-12.0, y, 1.65), .7)


ROOMS = {"home": cottage, "books": cottage, "cloth": cottage, "baker": cottage, "potter": cottage, "tower": hall, "barracks": hall, "guild": hall, "town": hall, "forge": forge, "chapel": chapel, "hut": tribal, "lodge": tribal, "shed": shed, "pub": pub, "manor": manor}

def merged(lamps, near=.8):
    """Candles that stand together bake as one flame."""
    out = []
    for l in lamps:
        l = np.array(l, float)
        for o in out:
            if np.linalg.norm(o[:3] - l[:3]) < near: w = o[3] + l[3]; o[:3] = (o[:3] * o[3] + l[:3] * l[3]) / w; o[3] = w; break
        else: out.append(l)
    return [tuple(o) for o in out]

def furnish(M, kind, x, z, h, seed=0, floors=2):
    m = Mesh(seed + 7); keep = P.KEEP["oak"]; P.KEEP["oak"] = np.array([2.05, 1.72, 1.36])             # indoors the oak is oiled and seen by little light
    try: op, c, R = tower(m, x, z, h, seed, floors) if kind == "tower" else ROOMS[kind](m, kind, x, z, h, seed, floors)
    finally: P.KEEP["oak"] = keep
    m.lamps = merged(m.lamps); M.add(m); return {"windows": op, "solids": R.solids, "ceiling": c, "lamps": R.lamps}

def tower(m, x, z, h, seed, floors):
    """A guardroom: arms, bunks' worth of blankets, a table with dice."""
    R = Room(m, seed); kind = "tower"; X, Z = x - IN, z - IN; op, c = room(m, kind, x, z, h, seed, floors, "flags", skin="rubble", tint=tn(1.1)); ceiling(m, -X, X, -Z, Z, c, "x", .82, .6, True); tx = x - 1.34; y = .865
    R("bed", (-x + 1.39, 0, -z + 1.99), state="slept", colour="#4d5a62"); R("shelf", (x - 1.87, 0, -z + .49), fill="mixed", low=.75, v=.65); R("table", (tx, 0, 1.0), v=.8); R("dice_cards", (tx, y, .8)); R("mug", (tx - .3, y, 1.2)); R("mug", (tx + .3, y, .5), 1, kind="pewter"); R("candles_melted", (tx + .1, y, 1.2)); R("stool", (tx - .95, 0, .9)); R("stool", (tx - .1, 0, 2.5)); R("weapon_rack", (-X + .35, 0, 2.0), pi / 2, wood=False, w=1.6); R("shield", (-X + .02, 2.2, .3), pi / 2); R("pegs", (-X, 0, .3) if False else (X, 0, 3.2 if z > 5.2 else 2.8), -pi / 2, things=("coat", "bag")); R("lantern", (0, c - .5, 0), power=1.2); m.tube([(0, c - .5, 0), (0, c - .1, 0)], .004, 4, "iron", tn(.6), caps=False); R("barrel", (X - .4, 0, Z - .5)); R.light(0, 2.5, 0, 8, 1.6); return op, c, R


if __name__ == "__main__":
    # python interiors.py <kind> x z h seed floors  -> writes room_<kind>.raw closed in a plain shell
    k, x, z, h, s, f = sys.argv[1], *map(float, sys.argv[2:5]), int(sys.argv[5]), int(sys.argv[6]); M = P.KitMesh(1); info = furnish(M, k, x, z, h, s, f)
    shell = P.KitMesh(2); 
    for c_, sz in (((0, h / 2, -z), (2 * x, h, .30)), ((x, h / 2, 0), (.30, h, 2 * z)), ((-x, h / 2, 0), (.30, h, 2 * z)), ((0, h + .1, 0), (2 * x, .2, 2 * z)), ((0, (h + 2.85) / 2, z), (2 * x, h - 2.85, .3))): shell.slab(c_, sz)
    d = door_half(k); [shell.slab((q * (x + d) / 2, 1.42, z), (x - d, 2.85, .3)) for q in (-1, 1)]
    # windows: glowing panes in the openings, as the real shell will have
    for w in info["windows"]:
        fc, a, y, ww, hh = w; q = 1 if fc[0] == "+" else -1; at = (a, y, q * (z - .16)) if fc[1] == "z" else (q * (x - .16), y, a); M.slab(at, (ww, hh, .01) if fc[1] == "z" else (.01, hh, ww), "glass_in", (.5, .5, .5))
    n = M.save("room_" + k, rays=int(os.environ.get("RAYS", 48)), bounces=2, ground=0, around=shell, lod=False, fill=.018); print(k, n, "tris", len(M.lamps), "lamps", "windows", len(info["windows"]), "ceiling", info["ceiling"])
