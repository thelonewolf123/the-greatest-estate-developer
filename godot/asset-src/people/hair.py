"""Hair, beards, brows and lashes as strand cards grown from the morphed head.

    from hair import hair, beard, brows, lashes, scalp_mask, beard_mask
    for p in hair(person, "tousled"): person.add("Hair", p)
    for p in beard(person, "boxed"): person.add("Hair", p)
    person.skin(keep, colour)      # colour[:, 1] = scalp_mask(person, style), colour[:, 2] = beard_mask(person, style)

Everything is grown in the space of one reference head (metres, crown at y 1.748,
ears at y 1.62 z .05, forehead z .157), then carried to the person, so every
number below reads as a length on an average head. Steps: roots inside a hairline
polygon, strands that walk along a flow field over the skull at the height of
their layer, locks, ribbons, then occlusion and normals from the hair's own density."""
import functools
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
from mh import base, morph, Proxy, N
from parts import vnormals
from rig import INDEX, NAMES
from skin import layout
from strands import CELLS, S as ATLAS

NB = 13380
DEG = .00131                                             # metres per degree of azimuth round the reference head
X, Y, Z = np.eye(3)
norm = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
step = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


# ---------------------------------------------------------------- where hair grows

@functools.lru_cache(None)
def refhead():
    v = morph(dict(gender=1., age=.5, muscle=.55, weight=.5)); _, _, q, _, g = base(); qb = q[g == "body"]
    return v, vnormals(v, qb), qb


def azimuth(p): return np.degrees(np.arctan2(np.abs(p[..., 0]), p[..., 2] - .05))


# (azimuth from the front, height) round one side of the head
LINES = {"man": [(0, 1.7135), (10, 1.7145), (20, 1.7185), (29, 1.721), (38, 1.712), (46, 1.698), (53, 1.681), (60, 1.668), (65, 1.650), (69, 1.632), (71, 1.612), (77, 1.612), (80, 1.640), (86, 1.653), (95, 1.653), (103, 1.640), (108, 1.615), (116, 1.592), (130, 1.572), (150, 1.560), (180, 1.557)],
         "woman": [(0, 1.7000), (10, 1.7020), (20, 1.705), (30, 1.703), (40, 1.692), (48, 1.680), (55, 1.668), (61, 1.656), (66, 1.645), (70, 1.630), (76, 1.630), (80, 1.643), (86, 1.653), (95, 1.653), (103, 1.640), (108, 1.615), (116, 1.592), (130, 1.574), (150, 1.560), (180, 1.553)],
         "receding": [(0, 1.7215), (8, 1.7225), (16, 1.730), (26, 1.7385), (38, 1.7365), (48, 1.722), (56, 1.698), (62, 1.676), (66, 1.655), (69, 1.632), (71, 1.612), (77, 1.612), (80, 1.640), (86, 1.653), (95, 1.653), (103, 1.640), (108, 1.615), (116, 1.592), (130, 1.572), (150, 1.560), (180, 1.557)],
         "ring": [(180, 1.700), (150, 1.700), (120, 1.697), (95, 1.692), (75, 1.685), (62, 1.672), (66, 1.655), (69, 1.632), (71, 1.612), (77, 1.612), (80, 1.640), (86, 1.653), (95, 1.653), (103, 1.640), (108, 1.615), (116, 1.592), (130, 1.572), (150, 1.560), (180, 1.557)]}


def inside(p, line="man", ragged=0.):
    """Signed distance (m, positive inside the hair) from reference-space points to the hairline."""
    L = np.array(LINES[line], float); a, y = azimuth(p), p[..., 1]
    P = np.stack([a * DEG, y], -1); Q = L * [DEG, 1]
    A, B = Q[:-1], Q[1:]; d = B - A; w = P[..., None, :] - A
    t = np.clip((w * d).sum(-1) / (d * d).sum(-1), 0, 1); dist = np.linalg.norm(w - d * t[..., None], axis=-1).min(-1)
    poly = np.concatenate([Q, [[180 * DEG, 2.], [0, 2.]]] if line != "ring" else [Q]); x, yy = P[..., 0], P[..., 1]; ins = np.zeros(x.shape, bool)
    for i in range(len(poly)):
        (x0, y0), (x1, y1) = poly[i], poly[i - 1]
        if y0 != y1: ins ^= ((y0 > yy) != (y1 > yy)) & (x < (x1 - x0) * (yy - y0) / (y1 - y0) + x0)
    out = np.where(ins, dist, -dist); out = np.where(azimuth(p) > 178, np.where((y > 1.557) & ((line != "ring") | (y < 1.7)), np.maximum(out, .003), out), out)
    if ragged: out = out + ragged * (np.sin(a * .55 + 1.3 * np.sign(p[..., 0])) * .5 + np.sin(a * 1.7 + y * 300) * .3 + np.sin(a * 3.9 + 2 * np.sign(p[..., 0])) * .25)
    ear = (np.abs(p[..., 0]) > .0745) & (y < 1.655); return np.where(ear, np.minimum(out, -.004), out)


def beard_d(p, kind="full"):
    """Signed distance to the beard area, 0..1 style units folded to metres."""
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; a = azimuth(p)
    cheek = np.interp(a, [0, 14, 22, 32, 45, 58, 70, 80], [1.600, 1.598, 1.588, 1.576, 1.578, 1.592, 1.618, 1.625])           # upper edge
    neck = np.interp(z, [.02, .05, .075, .10, .13, .16], [1.585, 1.560, 1.535, 1.515, 1.512, 1.512])                          # lower edge, side view
    d = np.minimum(cheek - y, y - neck); d = np.minimum(d, (80 - a) * DEG); d = np.minimum(d, z - .052)
    lipw = np.sqrt(np.maximum(1 - (x / .0265) ** 2, 0)); up, lo = 1.5705 + .0095 * lipw, 1.5705 - .0135 * lipw                        # the mouth
    m = np.where((x < .030) & (z > .135), np.maximum(y - up, lo - y), 1); d = np.minimum(d, np.where((x < .030) & (z > .135) & (y < 1.60), m, d))
    d = np.where((y > 1.5945) & (a < 12), np.minimum(d, 1.5945 - y), d)
    if kind == "moustache": d = np.minimum(d, np.minimum(y - 1.5695, .031 - x))
    if kind == "goatee": d = np.minimum(d, np.minimum(.031 - x, z - .118))
    if kind == "chin": d = np.minimum(d, np.minimum(.022 - x, 1.553 - y))
    return d


@functools.lru_cache(None)
def _maskgeo():
    v, _, _ = refhead(); m = np.zeros(N, bool); m[:NB] = (v[:NB, 1] > 1.49) & (np.abs(v[:NB, 0]) < .1); return m


def scalp_mask(person, style=None):
    """0..1 per body vertex: how much hair covers the skin there."""
    v, _, _ = refhead(); m = _maskgeo(); o = np.zeros(N); st = STYLES.get(style, {}) if style else {}
    line = st.get("line", "man" if getattr(person, "male", True) else "woman"); d = inside(v[m], line)
    f = step(d, -.0035, .0065); f = np.where(d < -.02, 0, f)
    if line == "woman": f = f * (.30 + .70 * off_ear(v[m]))
    if "thin" in st: f = f * (1 - st["thin"] * step(v[m][:, 1], 1.715, 1.74))
    o[m] = f * st.get("tint", 1.); return o


def beard_mask(person, style="full"):
    v, _, _ = refhead(); m = _maskgeo(); o = np.zeros(N); d = beard_d(v[m], BEARDS[style]["area"] if style in BEARDS else "full"); o[m] = step(d, -.003, .007); return o


# ---------------------------------------------------------------- the head as a distance field

class Grid:
    """A field on a box, read with trilinear interpolation."""
    lo, h, shape = np.array([-.24, 1.24, -.20]), .005, (97, 122, 86)
    def __init__(self, f): self.f = f; self.g = np.stack(np.gradient(f, self.h), 0)
    def at(self, p): return map_coordinates(self.f, ((p.reshape(-1, 3) - self.lo) / self.h).T, order=1, mode="nearest").reshape(p.shape[:-1])
    def grad(self, p):
        c = ((p.reshape(-1, 3) - self.lo) / self.h).T; return np.stack([map_coordinates(k, c, order=1, mode="nearest") for k in self.g], -1).reshape(p.shape)
    @classmethod
    def points(cls): return np.stack(np.meshgrid(*[l + np.arange(n) * cls.h for l, n in zip(cls.lo, cls.shape)], indexing="ij"), -1)


class Head:
    """One person's head moved into reference space."""
    def __init__(self, person):
        rv, _, qb = refhead(); self.person = person; v = person.v
        c = (rv[:NB, 1] > 1.655) & (rv[:NB, 1] < 1.76); c = np.where(c)[0]; A = np.stack([rv[c], v[c]])
        lo, hi = A.min(1), A.max(1); self.s = (hi[1] - lo[1]) / (hi[0] - lo[0]); self.t = lo[1] - lo[0] * self.s
        self.v = self.to_ref(v[:NB]); f = qb[(self.v[np.minimum(qb, NB - 1)][..., 1] > 1.22).all(1) & (np.abs(self.v[qb][..., 0]) < .30).all(1)]
        # skin where a root may sit: not the inside of the mouth or nose
        reg = layout()[1][base()[4] == "body"]; o = qb[(rv[qb][..., 1] > 1.49).all(1) & (reg != "mouth")]; o = np.concatenate([o[:, [0, 1, 2]], o[:, [0, 2, 3]]]); q = rv[o]; m = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); c = q.mean(1) - [0, 1.60, .05]
        face = (q[..., 2].mean(1) > .11) & (q[..., 1].mean(1) < 1.61); self.outer = o[~face | ((norm(m) * norm(c)).sum(1) > .05)]
        self.f = f; T = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); self.T = T; self.rv = rv; n = vnormals(self.v, qb)[:NB]; self.n = n
        P, M = [self.v[np.unique(T)]], [n[np.unique(T)]]; e = np.linalg.norm(self.v[T[:, [1, 2, 0]]] - self.v[T], axis=2).max(1)
        for k, t in ((2, T[(e > .005) & (e <= .010)]), (4, T[(e > .010) & (e <= .025)]), (8, T[e > .025])):
            b = np.array([[i, j, k - i - j] for i in range(k + 1) for j in range(k + 1 - i)]) / k
            P.append(np.einsum("bk,tkc->tbc", b, self.v[t]).reshape(-1, 3)); M.append(np.einsum("bk,tkc->tbc", b, n[t]).reshape(-1, 3))
        P = np.concatenate(P); M = norm(np.concatenate(M)); tree = cKDTree(P); self.skin = (tree, P, M); g = Grid.points()
        def signed(x):
            d, i = tree.query(x, eps=.02); sd = ((x - P[i]) * M[i]).sum(1); return np.where(np.abs(sd) > d * .35, np.sign(sd) * d, sd)
        c = g[::4, ::4, ::4]; far = signed(c.reshape(-1, 3)).reshape(c.shape[:3])                # coarse everywhere, fine near the skin
        sd = map_coordinates(far, np.indices(Grid.shape).reshape(3, -1) / 4., order=1, mode="nearest").reshape(Grid.shape)
        m = np.abs(sd) < .030; sd[m] = signed(g[m])
        self.sd = Grid(gaussian_filter(sd, .7)); self.soft = Grid(gaussian_filter(sd, 4.))

    def to_ref(self, p): return (p - self.t) / self.s
    def to_person(self, p): return p * self.s + self.t

    def scatter(self, n, density, rng, spacing=1.):
        """About n blue-noise roots where density(reference points) > 0. Returns position, normal, reference position."""
        T = self.outer; R = self.rv[T]; ar = np.linalg.norm(np.cross(R[:, 1] - R[:, 0], R[:, 2] - R[:, 0]), axis=1)
        k = max(6000, n * 24); t = rng.choice(len(T), k, p=ar / ar.sum()); b = rng.random((k, 2)); b = np.where(b.sum(1, keepdims=True) > 1, 1 - b, b); b = np.c_[b, 1 - b.sum(1)]
        ref = np.einsum("nk,nkc->nc", b, R[t]); w = density(ref); keep = (w > 0) & (rng.random(k) < w / max(w.max(), 1e-9)); ref, t, b = ref[keep], t[keep], b[keep]
        if len(ref) > n:                                   # weighted farthest-point thinning, in chunks
            tree = cKDTree(ref); lo, hi = 0., .05
            for _ in range(12):
                r = (lo + hi) / 2; alive = np.ones(len(ref), bool)
                for i, nb in enumerate(tree.query_ball_point(ref, r)):
                    if alive[i]: nb = np.array(nb); alive[nb[nb > i]] = False
                if alive.sum() > n: lo = r
                else: hi = r
            ref, t, b = ref[alive], t[alive], b[alive]
        q = np.einsum("nk,nkc->nc", b, self.v[T[t]]); return q, norm(self.soft.grad(q) * .5 + np.einsum("nk,nkc->nc", b, self.n[T[t]]) * .5), ref


@functools.lru_cache(8)
def _head(key): return Head(_people[key])
_people = {}
def head_of(person): _people[id(person)] = person; return _head(id(person))


# ---------------------------------------------------------------- strands

def grow(H, p, n, length, flow, lift, steps=30, rise=.02, up=.7, stiff=.72, gravity=.25, cling=.5, keep=.0025, free=None, over=None):
    """Walk strands over the head. flow(pos, s) -> wanted direction (metres along s). lift: layer height (m).
    rise: arc length over which a strand climbs to its layer; cling: how firmly it is held down to it."""
    m = len(p); L = np.broadcast_to(np.asarray(length, float), m); ds = L / steps; lift = np.broadcast_to(np.asarray(lift, float), m)
    d = norm(norm(flow(p, np.zeros(m))) * (1 - up) + n * up); out = [p + n * .0004]; q = out[0].copy()
    for i in range(steps):
        s = ds * (i + 1); u = np.minimum(s / L, 1); w = norm(flow(q, s)); g = np.broadcast_to(np.asarray(gravity(u) if callable(gravity) else gravity, float), m)
        d = norm(d * stiff + (w + np.outer(g, -Y)) * (1 - stiff)); q = q + d * ds[:, None]
        sd, nn = H.sd.at(q), norm(H.sd.grad(q)); want = np.maximum(lift * step(s, 0, rise), keep * np.minimum(1, s / .006)); e = want - sd
        k = np.where(e > 0, .8, np.broadcast_to(cling(u) if callable(cling) else cling, m)); q = q + nn * (e * k)[:, None]
        d = norm(d + nn * np.clip(-(d * nn).sum(1), 0, 1)[:, None] * .8)         # slide along the skull, never into it
        out.append(q.copy())
    return np.stack(out, 1)


def locks(P, k, amount, rng, power=1.3, group=None, jitter=.0):
    """Gather strands into k locks: each is pulled toward its lock's middle strand near the tip."""
    r = np.c_[P[:, 0], (P[:, P.shape[1] // 2] - P[:, 0]) * .8]; c = r[rng.choice(len(r), min(k, len(r)), replace=False)]      # alike in root and in direction
    for _ in range(5):
        i = cKDTree(c).query(r)[1]; c = np.stack([r[i == j].mean(0) if (i == j).any() else c[j] for j in range(len(c))])
    i = cKDTree(c).query(r)[1]; t = np.linspace(0, 1, P.shape[1]); G = np.stack([P[i == j].mean(0) if (i == j).any() else P[0] for j in range(len(c))])
    w = np.broadcast_to(np.asarray(amount, float), len(P))[:, None] * t ** power; return P + (G[i] - P) * w[..., None], i


def sway(P, amp, freq, rng, group=None, normal=None, ramp=.35):
    """Waves along the strand, shared by a lock."""
    m, k = P.shape[:2]; T = norm(np.gradient(P, axis=1)); t = np.linspace(0, 1, k); g = np.arange(m) if group is None else group; r = rng.random((g.max() + 1, 4))
    own = rng.random((m, 2)) * .9; ph, ph2 = r[g, 0] * 6.28 + own[:, 0], r[g, 1] * 6.28 + own[:, 1]; f = np.broadcast_to(np.asarray(freq, float), m) * (.8 + .4 * r[g, 2])
    a = norm(np.cross(T, Y + .01)); b = np.cross(T, a); A = (np.broadcast_to(np.asarray(amp, float), m) * (.6 + .8 * r[g, 3]))[:, None] * np.minimum(1, t / ramp)
    return P + a * (A * np.sin(6.283 * f[:, None] * t + ph[:, None]))[..., None] + b * (A * .6 * np.sin(6.283 * f[:, None] * t * .9 + ph2[:, None]))[..., None]


def fray(P, amp, rng, power=1.6):
    """Every strand wanders off by itself toward the tip."""
    t = np.linspace(0, 1, P.shape[1]); return P + rng.normal(0, 1, (len(P), 1, 3)) * np.broadcast_to(np.asarray(amp, float), len(P))[:, None, None] * (t ** power)[:, None]


def smooth(P, rounds=2):
    """Take the kinks out; roots and tips stay."""
    for _ in range(rounds): Q = P.copy(); Q[:, 1:-1] = P[:, 1:-1] * .5 + (P[:, :-2] + P[:, 2:]) * .25; P = Q
    return P


def clear(H, P, gap=.002, rounds=2):
    """Push strands out of skin and ears."""
    for _ in range(rounds):
        sd = H.sd.at(P); t = np.minimum(1, np.arange(P.shape[1]) / 2.); e = np.clip(gap * t - sd, 0, None); P = smooth(P + norm(H.sd.grad(P)) * e[..., None], 1)
    return P


def resample(P, k, bend=1.):
    """k + 1 points along each strand; bend > 1 puts more of them near the root."""
    d = np.linalg.norm(np.diff(P, axis=1), axis=2); s = np.c_[np.zeros(len(P)), np.cumsum(d, 1)]; out = np.zeros((len(P), k + 1, 3)); s /= s[:, -1:]
    x = s * .999999 + np.arange(len(P))[:, None]; g = (np.linspace(0, 1, k + 1) ** bend * .999999 + np.arange(len(P))[:, None]).ravel()
    for a in range(3): out[..., a] = np.interp(g, x.ravel(), P[..., a].ravel()).reshape(len(P), k + 1)
    return out


class Groom:
    """Collects ribbons, then shades them together."""
    def __init__(self, person, seed=1): self.H = head_of(person); self.person = person; self.r = np.random.default_rng(seed); self.parts = []; self.fan, self.fat, self.lean = .45, 1., 0

    def ribbons(self, P, width, cells, seg=6, cross=1, twist=.35, layer=1., flat=0., v=(0., 1.), taper=.25, face=None, puff=.45, wide=None, even=None, fan=None, ease=False):
        """P (m, k, 3) strand paths; width (m) or scalar in metres; cells: atlas names to choose from;
        cross: quads across a card (2 gives it a rounded section); layer: brightness of its depth 0..1."""
        if not len(P): return
        seg = max(2, seg - self.lean); r, m = self.r, len(P); P = resample(P, seg, 1.2); T = np.gradient(P, axis=1); T = norm(T); t = np.linspace(0, 1, seg + 1) ** 1.2
        n = norm(self.H.soft.grad(P)) if face is None else norm(face(P)); n = norm(n - T * (n * T).sum(-1, keepdims=True)); w = np.cross(T, n)
        a = r.normal(0, twist, m)[:, None] * (.35 + .65 * t); w, n = w * np.cos(a)[..., None] + n * np.sin(a)[..., None], n * np.cos(a)[..., None] - w * np.sin(a)[..., None]
        W = np.broadcast_to(np.asarray(width, float), m) * r.uniform(.8, 1.2, m) * self.fat; prof = (1 - taper * t ** 2) if wide is None else np.interp(t, np.linspace(0, 1, len(wide)), wide)
        prof = prof * (1 if even is not None else (lambda k: k + (1 - k) * step(t, -.02, .30))(self.fan if fan is None else fan)); half = W[:, None] * .5 * prof;       # a lock fans out from a narrow root
        e = np.linspace(-1, 1, cross + 1)
        pos = P[:, :, None] + w[:, :, None] * (half[..., None] * e)[..., None] - n[:, :, None] * ((half * .42)[..., None] * (e * e) * (cross > 1))[..., None]
        c = np.array([CELLS[k] for k in cells], float)[r.integers(0, len(cells), m)]; flip = np.where(r.random(m) < .5, -1, 1); uu = .5 + .5 * e * flip[:, None] * .985
        v0 = np.broadcast_to(np.asarray(v[0], float), m); v1 = np.broadcast_to(np.asarray(v[1], float), m); vv = v0[:, None] + (v1 - v0)[:, None] * t
        U = np.stack([np.broadcast_to((c[:, 0, None] + uu * (c[:, 2] - c[:, 0])[:, None])[:, None], (m, seg + 1, cross + 1)), np.broadcast_to((c[:, 1, None] + .5 + vv * (c[:, 3] - c[:, 1] - 1)[:, None])[..., None], (m, seg + 1, cross + 1))], -1) / ATLAS
        i = np.arange(m * (seg + 1) * (cross + 1)).reshape(m, seg + 1, cross + 1); q = np.stack([i[:, :-1, :-1], i[:, 1:, :-1], i[:, 1:, 1:], i[:, :-1, 1:]], -1).reshape(-1, 4)
        self.parts.append(dict(pos=pos.reshape(-1, 3), uv=U.reshape(-1, 2), tri=np.concatenate([q[:, [0, 2, 1]], q[:, [0, 3, 2]]]), T=np.repeat(T[:, :, None], cross + 1, 2).reshape(-1, 3),
                               side=(w[:, :, None] * (e * puff)[:, None]).reshape(-1, 3), own=np.repeat(n[:, :, None], cross + 1, 2).reshape(-1, 3), free=np.full(i.size, face is not None), layer=np.full(i.size, layer), flat=np.full(i.size, flat),
                               root=np.repeat((np.minimum(1, np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1) / .06) if even is None or ease else np.ones((m, seg + 1)))[..., None], cross + 1, 2).ravel(),
                               t=np.repeat(np.broadcast_to(vv if even is None else np.full((1, 1), even), (m, seg + 1))[..., None], cross + 1, 2).ravel(), rnd=np.repeat(r.random(m) if even is None else .5 + .3 * (r.random(m) - .5), (seg + 1) * (cross + 1)), P=P, w=W))

    def tris(self): return sum(len(p["tri"]) for p in self.parts)

    def bake(self, mat="HairMain", mesh=True, dark=1., long=False):
        """One prim: normals and occlusion from the density of all the ribbons."""
        H, g = self.H, self.parts; D = np.zeros(Grid.shape)
        for p in g:
            Q = resample(p["P"], 16).reshape(-1, 3); w = np.repeat(p["w"] * np.linalg.norm(np.diff(p["P"], axis=1), axis=2).sum(1) / 17, 17) * (1 - .4 * p["flat"][0])
            i = np.round((Q - Grid.lo) / Grid.h).astype(int); ok = ((i >= 0) & (i < Grid.shape)).all(1); np.add.at(D, tuple(i[ok].T), w[ok])
        D /= Grid.h ** 2; solid = (H.sd.f < .001) * 1.; near = Grid(gaussian_filter(D, .8)); bulk = Grid(gaussian_filter(np.minimum(D, 3) + solid * 3, 2.6))
        cat = lambda k: np.concatenate([p[k] for p in g]); pos, T, side, own, t = cat("pos"), cat("T"), cat("side"), cat("own"), cat("t")
        tree, SP, SN = H.skin                                                 # the grid is coarse: lift whatever still dips under the real skin
        for _ in range(2): dd, i = tree.query(pos); under_ = ((pos - SP[i]) * SN[i]).sum(1); lift = np.where(dd < .014, np.clip(.0004 + .0014 * np.minimum(1, cat("root") * 3) - under_, 0, .012), 0); pos = pos + SN[i] * lift[:, None]
        big = norm(-bulk.grad(pos)); out = norm(big * .6 + norm(H.soft.grad(pos)) * .4)
        cover = sum(near.at(pos + out * a) for a in (.005, .010, .016, .024)) * .42 + sum(near.at(pos + norm(out + Y * 1.2) * a) for a in (.012, .024, .04)) * .22
        occ = np.exp(-cover * .62 * dark) * (.55 + .45 * cat("layer")); occ = .20 + .80 * np.clip(occ, 0, 1) * (.62 + .38 * step(t, .0, .25))
        fr = cat("free")[:, None]; n = norm(np.where(fr, own * .75 + out * .35, out + own * .15 * np.sign((own * out).sum(-1, keepdims=True))) + side); n = norm(n - T * (n * T).sum(-1, keepdims=True) * .9)
        tan = norm(T - n * (T * n).sum(-1, keepdims=True)); col = np.stack([occ, cat("rnd"), t, cat("root")], 1); tri, o = [], 0
        for p in g: tri.append(p["tri"] + o); o += len(p["pos"])
        s = H.s; W = self.weights(pos)
        return dict(mat=mat, pos=H.to_person(pos), nrm=norm(n / s), uv=cat("uv"), tri=np.concatenate(tri), W=W, col=col, tan=np.c_[tan, np.ones(len(tan))])

    def weights(self, p):
        """Head only down to the nape, then the neck and chest take over so long hair rests on the back."""
        W = np.zeros((len(p), len(NAMES))); a = step(1.555 - p[:, 1], 0, .09); b = step(1.50 - p[:, 1], 0, .10)
        W[:, INDEX["head"]] = 1 - a; W[:, INDEX["neck"]] = a * (1 - b); W[:, INDEX["chest"]] = a * b; return W


# ---------------------------------------------------------------- flow fields

CROWN = np.array([.006, 1.742, -.012])


def tangent(H, p, d): n = norm(H.soft.grad(p)); return d - n * (d * n).sum(-1, keepdims=True)
WHORL = [CROWN]                                          # moves a little from layer to layer, so no one spot stays bare
def away(p, c=None): return norm(p - (WHORL[0] if c is None else c))


def parted(H, px=.022, sweep=1., fwd=.35, down=.8, crown=None, soft=.004):
    """Combed off a parting on the front half, falling from the crown behind it."""
    def f(p, s):
        side = np.tanh((p[:, 0] - px - .004 * np.sin(p[:, 2] * 260)) / soft); front = step(p[:, 2], .0, .07); high = step(p[:, 1], 1.655, 1.725)
        a = norm(np.stack([side * sweep, -down * (1 - high) - .15 * np.ones(len(p)), fwd * high - .25 * (1 - high)], 1)); b = away(p, crown) - Y * .5 * (1 - high)[:, None]
        k = front[:, None]; return tangent(H, p, norm(b) * (1 - k) + a * k)
    return f


def backward(H, down=.35, out=.15, crown=None):
    """Combed straight back from the forehead and temples."""
    def f(p, s):
        low = step(1.70 - p[:, 1], 0, .06); behind = step(.02 - p[:, 2], 0, .05)
        d = np.stack([np.sign(p[:, 0]) * out * (1 - low), -down * low - 1.2 * behind, -1 + .7 * behind], 1); return tangent(H, p, norm(d))
    return f


def cropped(H, crown=None, fwd=.55):
    """The way short hair lies: spiralling out of the crown, forward on top, down at the sides and back."""
    def f(p, s):
        d = away(p, crown); sw = np.stack([d[:, 2], 0 * d[:, 0], -d[:, 0]], 1); low = step(1.715 - p[:, 1], 0, .05)[:, None]; top = (1 - low[:, 0]) * step(p[:, 2], .0, .06)
        return tangent(H, p, norm(d + sw * .35 * (1 - low) + top[:, None] * Z * fwd + low * (-Y * .9 + Z * .12)))
    return f


def rim(H, line, n, r, lo=.0, hi=.006, where=None):
    """Roots along the hairline itself, for the fine first hairs."""
    return H.scatter(n, lambda p: ((inside(p, line) > lo) & (inside(p, line) < hi) & (True if where is None else where(p))).astype(float), r)


def pick(m, r, *pairs):
    return [k for k, w in pairs for _ in range(w)]


# ---------------------------------------------------------------- building blocks

DENSE, MID, LOOSE, WISP = ("dense0", "dense1"), ("dense1", "loose0", "dense1", "loose1"), ("loose0", "loose1", "dense1"), ("wisp0", "wisp1", "loose1")
WDENSE, WMID, WLOOSE = ("dense0", "dense1", "wavy0"), ("wavy0", "wavy1", "dense1"), ("wavy0", "wavy1", "loose1")
#        cards, height, width, cells, brightness, segments
LAYERS = ((120, .004, .026, DENSE, .35, 5), (180, .010, .019, MID, .70, 6), (170, .016, .015, LOOSE, 1., 7), (45, .019, .010, WISP, 1., 7))


def reach(q, hem):
    """Length of a hair that starts at q, lies over the skull and ends at height hem."""
    R, y0 = .097, 1.655; a = np.arccos(np.clip((q[:, 1] - y0) / R, -1, 1)); over = np.arccos(np.clip((hem - y0) / R, 0, 1)); return np.maximum(.024, R * (over - a) + np.maximum(0, y0 - hem))


def burn(H, p, d):
    """Sideburns grow straight down, whatever the rest is combed to."""
    k = step(np.abs(p[:, 0]), .052, .060) * step(1.668 - p[:, 1], 0, .014) * step(p[:, 2], .056, .064); return norm(d) * (1 - k)[:, None] + (-Y + .12 * Z) * k[:, None]


def around_ear(H, f):
    """For hair drawn back: it goes over the top of the ear, not across it."""
    def g(p, s):
        x = np.abs(p[:, 0]); k = step(x, .050, .062) * step(1.668 - p[:, 1], 0, .012) * step(p[:, 1], 1.585, 1.60) * step(p[:, 2], .018, .032) * step(.108 - p[:, 2], 0, .02); return norm(norm(f(p, s)) * (1 - .75 * k[:, None]) + (1.1 * Y - .35 * Z) * k[:, None])
    return g


def off_ear(q): return 1 - .97 * step(np.abs(q[:, 0]), .050, .060) * step(1.662 - q[:, 1], 0, .006) * step(q[:, 2], .030, .040)


def clipped(G, n, line, flow, cards=170, size=.030, top=1.70, heights=(.0010, .0024, .0042), width=.028, where=None):
    """Hair cut close: patches of short bristles laid along the flow, a few millimetres deep."""
    H, r = G.H, G.r
    for k, h in enumerate(heights):
        p, nn, ref = H.scatter(max(8, int(cards * n / len(heights))), lambda q: step(inside(q, line, .002), -.001 + .0012 * k, .006) * step(top + .012 - q[:, 1], 0, .02) * (1 if where is None else where(q)) * (1 - step(1.655 - q[:, 1], 0, .004) * step(q[:, 2], .026, .032) * step(.071 - q[:, 2], 0, .004)), r); fl = lambda q, s: burn(H, q, flow(q, s))
        a = r.normal(0, .22, len(p))[:, None]; fl2 = lambda q, s: (lambda d, m: d * np.cos(a) + np.cross(m, d) * np.sin(a))(norm(fl(q, s)), norm(H.soft.grad(q)))      # no two patches lie quite alike
        d = norm(fl2(p, 0 * p[:, 0])); p0 = p - d * size * .30; P = grow(H, p0, nn, size * r.uniform(.7, 1.3, len(p)), fl2, h, steps=10, rise=.004, up=.1, gravity=.1, cling=.9, keep=h)
        G.ribbons(clear(H, P, h, 1), width, ("beard1", "beard1", "beard0") if k else ("beard0",), seg=2, layer=.9, twist=.03, taper=0., puff=.05, even=.45)


def helix(P, radius, pitch, r, ramp=.012):
    """Wind strands into ringlets. Returns the curls and a facing function."""
    m, k = P.shape[:2]; s = np.c_[np.zeros(m), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)]; T = norm(np.gradient(P, axis=1)); a = norm(np.cross(T, Y * .3 + X * .9)); b = np.cross(T, a)
    th = r.random((m, 1)) * 6.283 + np.where(r.random((m, 1)) < .5, 1, -1) * 6.283 * s / (pitch * r.uniform(.8, 1.25, (m, 1))); R = radius * r.uniform(.7, 1.25, (m, 1)) * np.minimum(1, s / ramp)
    return P + (np.cos(th) * R)[..., None] * a + (np.sin(th) * R)[..., None] * b


def under(G, n, line, flow, part=None, back=False, cards=170, length=.046, width=.030, heights=(.0014, .0030), dens=None):
    """The bed the locks lie on: broad flat patches, laid like shingles, so no scalp shows between the roots."""
    H, r = G.H, G.r
    for k, h in enumerate(heights):
        w = lambda q: step(inside(q, line, .002), .006, .010) * (off_ear(q) if back else 1.) * (1. if part is None else 1. - np.exp(-((q[:, 0] - part) / .0022) ** 2) * (q[:, 2] > 0) * (q[:, 1] > 1.69)) * (1. if dens is None else (dens(q, 0) > .5) * 1.)
        p, nn, ref = H.scatter(max(10, int(cards * max(n, .75) / len(heights))), w, r); d = norm(flow(p, 0 * p[:, 0])); L = length * r.uniform(.8, 1.25, len(p)); s = np.zeros(len(p))
        for a in (.12, .24, .36):                               # start behind the root where there is hair behind it, but not over the parting or the brow
            b = ref - d * (L * a)[:, None]; ok = (inside(b, line) > .0045) & (True if part is None else ((b[:, 0] - part) * (ref[:, 0] - part) > 0) & (np.abs(b[:, 0] - part) > .0012) | (ref[:, 2] < 0)); s = np.where(ok & (s >= a - .13), a, s)
        keep = np.min([inside(ref + d * (L * (1 - s) * a)[:, None], line) for a in (.4, .75, 1.)], 0) > .001; p, nn, d, L, s = p[keep], nn[keep], d[keep], L[keep], s[keep]      # none may straggle over the brow
        P = grow(H, p - d * (L * s)[:, None], nn, L, flow, h, steps=12, rise=.004, up=.08, gravity=.1, cling=.95, keep=h * .8)
        G.ribbons(clear(H, P, h * .8, 1), width, DENSE, seg=4 + 2 * (n > .7), layer=.45 + .2 * k, twist=.04, taper=0., puff=.12, even=.42, v=(.06, 1.), ease=True)


def layered(G, n, line, flow, length, layers=LAYERS, vol=None, dens=None, part=None, up=.35, rise=.04, gravity=lambda s: .15 + 1.1 * s ** 1.5, cling=lambda s: .5 * (1 - s) ** 1.2 + .06,
            lock=.4, nlocks=60, wave=.003, freq=.7, loose=.003, gap=.003, twist=.3, vary=.15, ends=None, edge=.0015, after=None, seg=0, back=False, bed=1.):
    """The usual head of hair: a few layers of roots over the scalp, each walking the same flow a little higher up."""
    H, r = G.H, G.r
    if back: G.fan = .85
    raw = flow; flow = around_ear(H, raw) if back else lambda p, s: burn(H, p, raw(p, s))
    if bed: WHORL[0] = CROWN; under(G, n * bed, line, flow, part, back, dens=dens)
    for k, (cnt, lift, wd, cells, lay, sg) in enumerate(layers):
        WHORL[0] = CROWN + np.array([[.0, 0, -.004], [-.008, 0, .016], [.008, 0, .032], [0, 0, .024]])[k % 4]
        def rho(q):
            d = step(inside(q, line, .002), .0005 + edge * k, .011) * (.55 + .4 * step(q[:, 1], 1.67, 1.72)); d = d * (1 + 1.6 * np.exp(-(((q - CROWN) / .024) ** 2).sum(1)))
            if part is not None: d = d * (1 + 5. * np.exp(-((q[:, 0] - part) / .011) ** 2) * (q[:, 2] > -.02) * (q[:, 1] > 1.69))
            if back: d = d * off_ear(q) * (1 + 1.3 * step(.026 - inside(q, line), 0, .012) * step(q[:, 1], 1.665, 1.69))      # the brow line is what everybody looks at
            return d if dens is None else d * dens(q, k)
        p, nn, ref = H.scatter(max(6, int(cnt * n)), rho, r); m = len(p); top = step(ref[:, 1], 1.66, 1.72); cr = 1 - .45 * np.exp(-(((ref - CROWN) / .035) ** 2).sum(1)) - (0 if part is None else .35 * np.exp(-((ref[:, 0] - part) / .009) ** 2) * step(ref[:, 1], 1.70, 1.72))
        L = length(ref) * r.uniform(1 - vary, 1 + vary * .8, m); lf = lift * ((.55 + .6 * top) if vol is None else vol(ref)) * cr * r.uniform(.8, 1.25, m)
        P = grow(H, p, nn, L, flow, lf, rise=rise, up=up(ref)[:, None] if callable(up) else up, gravity=gravity, cling=cling); P, g = locks(P, int(nlocks * n ** .5) + 6, lock * (.6 if k == 0 else 1), r)
        if wave: P = sway(P, wave * (.8 + .25 * k), freq, r, g, ramp=.5)
        P = fray(P, loose * (.6 + .8 * k), r); P = smooth(P, 6)
        if ends is not None: P = ends(P, ref, k)
        P = clear(H, P, gap)
        if after is not None: P = after(P, ref, k)
        G.ribbons(P, wd, cells, seg=max(3, sg + seg + 3 * (n > .7)), layer=lay, twist=twist + .08 * k)
    if not back and line in ("man", "woman"):                 # a few locks laid across the whorl, or the scalp shows there
        p, nn, ref = H.scatter(max(6, int(20 * n)), lambda q: np.exp(-(((q - CROWN - [0, .003, .024]) / [.022, .02, .012]) ** 2).sum(1)), r); m = len(p)
        P = grow(H, p, nn, r.uniform(.050, .066, m), lambda q, s: np.stack([(q[:, 0] - .006) * 6 + .25, -.3 * np.ones(len(q)), -np.ones(len(q))], 1), layers[1][1] * (.35 + .5 * r.random(m)), rise=.03, up=.2, gravity=.1, cling=.6)
        G.ribbons(clear(H, smooth(fray(P, .003, r), 3), .002), .019, ("dense0", "dense1", "loose0"), seg=5, layer=.85, twist=.12)


def baby_hairs(G, n, line, flow):
    """The edge of hair that is drawn back: many fine hairs of uneven length, flat to the skin."""
    H, r = G.H, G.r
    for lo, hi, L, c in ((-.0030, .003, (.028, .052), 90), (.001, .008, (.040, .075), 120)):
        p, nn, ref = H.scatter(max(8, int(c * max(n, .85))), lambda q: ((inside(q, line, .003) > lo) & (inside(q, line, .003) < hi) & EDGE(q)).astype(float), r)
        P = grow(H, p, nn, r.uniform(*L, len(p)), flow, r.uniform(.002, .006, len(p)), rise=.03, up=.10, gravity=0., cling=.75, keep=.0012); G.ribbons(clear(H, fray(P, .0025, r), .001), .011, ("fine", "wisp0", "loose1"), seg=3, layer=.95, fan=1., puff=.15, twist=.12)


def edging(G, n, line, flow, cards=70, length=(.014, .032), lift=.004, width=.011, where=None, cells=("fine", "wisp0", "short1"), grav=.2, loose=.003, up=.32, cling=.5):
    """The short first hairs along the hairline."""
    H, r = G.H, G.r; p, nn, ref = H.scatter(max(8, int(cards * n)), lambda q: ((inside(q, line, .002) > -.0005) & (inside(q, line, .002) < .006) & (True if where is None else where(q))).astype(float), r)
    P = grow(H, p, nn, r.uniform(*length, len(p)), flow, lift, rise=.015, up=up, gravity=grav, cling=cling); G.ribbons(clear(H, fray(P, loose, r), .001), width, cells, seg=3, layer=.95)


def EDGE(q): return (off_ear(q) > .5) & (np.abs(q[:, 0]) > .006)


def draw_to(P, c, r, spread=.006, power=2.):
    """Bend strands so that they all end at a tie."""
    t = np.linspace(0, 1, P.shape[1]) ** power; e = c + norm(r.normal(0, 1, (len(P), 3))) * spread * r.random((len(P), 1)) ** .5; return P + (e - P[:, -1])[:, None] * t[None, :, None]


def tube(path, m, radius, r, turns=0., k=14, jitter=.25):
    """m strands lying round a centre line (j, 3); radius(s) in metres. Returns strands and a facing function."""
    C = resample(np.asarray(path, float)[None], k)[0]; T = norm(np.gradient(C, axis=0)); a = norm(np.cross(T, Z + .01 * X)); b = np.cross(T, a); s = np.linspace(0, 1, k + 1); th = (np.arange(m) + r.uniform(-.4, .4, m)) / m * 6.283
    R = np.array([radius(x) for x in s]) * (1 - jitter * r.random((m, 1)) ** 2); A = th[:, None] + turns * 6.283 * s; P = C + (np.cos(A) * R)[..., None] * a + (np.sin(A) * R)[..., None] * b
    return P, facing(C)


def facing(C):
    """Outward direction from a centre line, for cards wrapped round it."""
    tr = cKDTree(resample(np.asarray(C, float)[None], 60)[0]); return lambda P: P - tr.data[tr.query(P)[1]]


def tail(G, start, path, m, radius, cells=MID, width=.016, seg=9, layer=.9, turns=.1, droop=0., loose=.004, r=None):
    r = G.r; P, f = tube(path, m, radius, r, turns); P = fray(P, loose, r, 1.5); P = P * 1.; G.ribbons(P, width, cells, seg=seg, layer=layer, twist=.25, face=f, taper=.15); return P


def band(G, c, axis, radius, width=.009, m=3, cells=DENSE):
    """Hair wrapped round a tie."""
    r = G.r; axis = norm(np.asarray(axis, float)); a = norm(np.cross(axis, X + .01 * Z)); b = np.cross(axis, a); t = np.linspace(0, 1, 15) * 6.9
    P = np.stack([c + axis * (r.uniform(-.004, .004)) + (np.cos(t + k * 2.1)[:, None] * a + np.sin(t + k * 2.1)[:, None] * b) * radius * r.uniform(.95, 1.05) for k in range(m)]); G.ribbons(P, width, cells, seg=9, layer=.75, twist=.05, face=lambda Q: Q - c, v=(.05, .5), taper=0.)


def coil(G, c, axis, R, m=26, rows=(0., 1.25), flat=.8, width=.017, cells=DENSE, turns=.9, layer=(.6, 1.), wild=.0015, hole=.18):
    """A bun: strands wound round an axis over a flattened dome."""
    r = G.r; axis = norm(np.asarray(axis, float)); a = norm(np.cross(axis, X + .01 * Z)); b = np.cross(axis, a); c = np.asarray(c, float); t = np.linspace(0, 1, 18)
    for lay, k, sc in ((layer[0], int(m * .4), .86), (layer[1], m - int(m * .4), 1.)):
        ph = r.random(k) * 6.283; el = np.linspace(*rows, k) + r.normal(0, .05, k); tw = turns * r.uniform(.75, 1.2, k); dr = r.normal(.16, .10, k)
        E = np.clip(el[:, None] + dr[:, None] * (t - .3), -.35, 1.45); A = ph[:, None] + tw[:, None] * 6.283 * t; rho = R * sc * (np.cos(E) * (1 - hole) + hole) ; h = R * flat * sc * np.sin(E)
        P = c + (np.cos(A) * rho)[..., None] * a + (np.sin(A) * rho)[..., None] * b + h[..., None] * axis; P = P + r.normal(0, wild, (k, 1, 3)); q = c - axis * R * .35
        G.ribbons(P, width, cells, seg=9, layer=lay, twist=.12, face=lambda Q: Q - q, v=(0., .85), taper=.1)


def braid(G, path, R, period=.046, m=4, seg=None, taper=.45, width=.0125, tail_len=.05):
    """Three strands crossing over a centre line."""
    r = G.r; C = resample(np.asarray(path, float)[None], 90)[0]; L = np.linalg.norm(np.diff(C, axis=0), axis=1).sum(); T = norm(np.gradient(C, axis=0)); out = norm(smooth((lambda g: g)(G.H.soft.grad(C))[None], 8)[0]); out = norm(out - T * (out * T).sum(1, keepdims=True)); sd = np.cross(T, out)
    s = np.linspace(0, L, 91); env = R * (1 - taper * (s / L) ** 1.5); seg = seg or int(L / period * 6)
    for k in range(3):
        ph = 6.283 * (s / period + k / 3.); S = C + sd * (np.sin(ph) * env * .95)[:, None] + out * (np.sin(2 * ph) * env * .42)[:, None]; f = facing(S); Ts = norm(np.gradient(S, axis=0)); a = np.cross(Ts, out); b = np.cross(a, Ts)
        th = np.linspace(-1.9, 1.9, m) + r.normal(0, .08, m); P = np.stack([S + (a * np.sin(q) + b * np.cos(q)) * (env * .56)[:, None] for q in th]); G.ribbons(P, width * (R / .017), DENSE, seg=seg, layer=.95, twist=.06, face=f, v=(.02, .62), taper=.45)
    e, d = C[-1], T[-1]; tail(G, e, np.stack([e - d * .008, e + d * tail_len * .5, e + d * tail_len]), 9, lambda x: .006 + .004 * np.sin(3.1 * x), cells=("short0", "loose0"), width=.012, seg=4); band(G, e, d, R * (1 - taper) * .72, .006, 2)
    return C


# ---------------------------------------------------------------- haircuts
# Each builder fills a Groom. n scales the number of cards (1 = a lead, .45 = a crowd).

SHORT = ((100, .003, .018, ("dense0", "short0"), .4, 3), (230, .007, .0125, ("short0", "short0", "dense1"), .75, 3), (260, .012, .0095, ("short0", "short1", "loose1"), 1., 4), (50, .014, .008, ("short1", "fine"), 1., 4))


BRISTLE = ((120, .003, .013, ("dense1", "short0"), .45, 3), (330, .006, .0085, ("short1", "loose1", "dense1"), .75, 3), (420, .009, .0065, ("short1", "loose1", "fine"), 1., 3), (90, .011, .0060, ("fine", "wisp1"), 1., 3))


def crop(G, n=1., line="man", layers=None, long=1., tex=1., side=1., mess=0., aside=.35, gap_=1., long_back=0., lift=1.):
    """Short back and sides, a couple of fingers of textured hair on top."""
    H, r = G.H, G.r; base_ = cropped(H, fwd=.45); hi = lambda q: step(q[:, 1], 1.688, 1.718)
    def f(p, s):
        d = norm(base_(p, s)); fr = (hi(p) * step(p[:, 2], .05, .11))[:, None]; d = d - X * aside * fr
        if mess: d = d + mess * hi(p)[:, None] * np.stack([np.sin(p[:, 0] * 130 + p[:, 2] * 60 + 1), .3 * np.sin(p[:, 2] * 150), np.cos(p[:, 0] * 90 - p[:, 2] * 110 + 2)], 1)
        return d
    clipped(G, n, line, f, 330, .028 * side, 1.697)
    layered(G, n, line, f, lambda q: .020 + (.028 * long) * (.45 * hi(q) + .55 * step(q[:, 1], 1.70, 1.738)) * (1 - .3 * step(.03 - q[:, 2], 0, .05)) + .003 * long * step(q[:, 2], .08, .13), layers or SHORT, vol=lambda q: (.25 + (.80 + .35 * long) * hi(q)) * lift, up=(.42 + .10 * tex) * lift, rise=.016 * lift,
            gravity=lambda s: .1 + .30 * long * s, cling=.45, lock=.24 * tex, nlocks=130, wave=.0010 * long, loose=.0018 * tex, gap=.0015, edge=.001, vary=.32, dens=lambda q, k: .06 + .94 * step(q[:, 1] + .062 * step(azimuth(q), 95, 130) * long_back, 1.680, 1.700), after=None)
    edging(G, n * 1.4, line, f, 90, (.009, .020), .003, .009, cells=("short1", "fine"), grav=.05, loose=.0015)


def sidepart(G, n=1., line="man", px=.030, long=1., sleek=1.):
    """A gentleman's cut: a clean parting, the top combed over and back, tapered sides."""
    H, r = G.H, G.r; hi = lambda q: step(q[:, 1], 1.690, 1.718); par = parted(H, px, 1., -.35, .9, soft=.003); bk = backward(H, .60, .3)
    def f(p, s): k = (step(p[:, 0], px + .004, px + .02) * .4 + .5 * (1 - hi(p)))[:, None]; return norm(par(p, s)) * (1 - k) + norm(bk(p, s)) * k
    layers = ((100, .003, .022, DENSE, .4, 4), (180, .008, .0155, MID, .75, 5), (190, .0125, .0125, ("loose0", "dense1", "dense0"), 1., 6), (20, .014, .008, WISP, 1., 6))
    clipped(G, n, line, f, 330, .030, 1.692)
    layered(G, n, line, f, lambda q: .030 + .050 * long * hi(q), layers, vol=lambda q: .32 + .75 * hi(q) + .70 * hi(q) * step(q[:, 2], .07, .12) * (q[:, 0] < px), part=px, up=lambda q: .30 + .30 * step(.016 - inside(q, line), 0, .012) * step(q[:, 1], 1.70, 1.712), rise=.022, gravity=.12, cling=.5,
            lock=.22, nlocks=100, wave=.0010, loose=.0010, gap=.0018, edge=.0008, dens=lambda q, k: (.10 + .90 * step(q[:, 1], 1.672, 1.70)) * off_ear(q))
    edging(G, n, line, f, 90, (.012, .026), .004, .009, cells=("fine", "short1", "wisp0"), grav=.0, loose=.0015, up=.24, where=lambda q: (np.abs(q[:, 0] - px) > .005) & (off_ear(q) > .5))


def sleek(G, n=1., line="man", px=.034, fwd=.55, long=1., fall=.75):
    """Combed over from a side parting, the front falling loosely towards the brow, the sides kept short."""
    H, r = G.H, G.r; hi = lambda q: step(q[:, 1], 1.688, 1.716); par = parted(H, px, 1., fwd, .9, soft=.002); dn = cropped(H, fwd=.2)
    def f(p, s): k = (step(p[:, 0], px - .002, px + .012) * .75 + .6 * (1 - hi(p))).clip(0, 1)[:, None]; return norm(par(p, s)) * (1 - k) + norm(dn(p, s)) * k
    layers = ((130, .003, .023, DENSE, .4, 5), (210, .008, .0165, DENSE + ("loose0",), .75, 6), (210, .0125, .0130, ("loose0", "dense1", "dense0"), 1., 7), (26, .015, .008, WISP, 1., 7))
    clipped(G, n, line, f, 330, .030, 1.690)
    front = lambda q: step(q[:, 2], .055, .115) * (q[:, 0] < px)
    layered(G, n, line, f, lambda q: (.034 + .046 * hi(q) + .022 * front(q)) * long, layers, vol=lambda q: .34 + .70 * hi(q) + .55 * hi(q) * front(q), part=px, up=lambda q: .30 + .34 * step(.018 - inside(q, line), 0, .012) * step(q[:, 1], 1.70, 1.712), rise=.026, gravity=lambda s: .12 + fall * s ** 1.6, cling=lambda s: .5 * (1 - s) + .16,
            lock=.24, nlocks=95, wave=.0014, loose=.0012, gap=.0018, edge=.0008, vary=.16, dens=lambda q, k: (.10 + .90 * step(q[:, 1] + .066 * step(azimuth(q), 95, 130), 1.672, 1.70)) * off_ear(q))
    edging(G, n, line, f, 100, (.012, .028), .004, .009, cells=("fine", "short1", "wisp0"), grav=.1, loose=.0015, up=.24, where=lambda q: off_ear(q) > .5)


def tousled(G, n=1., line="man"):
    """Medium length, parted off centre, the long front falling across the forehead. Finger-combed at best."""
    H, r = G.H, G.r; px = .030; par = parted(H, px, .95, .75, .85, soft=.006)
    def length(q): front = step(q[:, 2], .06, .12); low = step(1.70 - q[:, 1], 0, .07); return .098 - .040 * low + .014 * front * (q[:, 0] < px) - .010 * step(-q[:, 2], -.02, .03)
    layered(G, n, line, par, length, ((120, .004, .026, DENSE, .35, 5), (200, .010, .020, MID, .70, 6), (165, .016, .0155, ("dense1", "loose0", "loose1", "wavy1"), 1., 7), (40, .019, .010, WISP, 1., 7)),
            part=px, lock=.34, nlocks=70, wave=.0035, loose=.0028, gravity=lambda s: .15 + 1.0 * s ** 1.4)
    edging(G, n, line, par, 70, up=.22, where=lambda q: np.abs(q[:, 0] - px) > .005)


def straight(G, n=1., line="man", px=.016, long=1.):
    """Fine straight hair, parted near the middle: shorter locks by the cheekbones, the rest to the jaw and nape."""
    H, r = G.H, G.r; par = parted(H, px, 1., .05, 1.3, soft=.002)
    def f(p, s): d = norm(par(p, s)); face = step(p[:, 2], .095, .125) * step(1.70 - p[:, 1], 0, .03); return d + np.stack([np.sign(p[:, 0]) * .28 * face, 0 * face, -.45 * face], 1)
    def length(q): return reach(q, np.interp(azimuth(q), [0, 25, 45, 70, 110, 180], [1.592, 1.585, 1.566, 1.550, 1.528, 1.510])) * long
    layers = ((100, .003, .029, DENSE, .4, 6), (150, .008, .021, DENSE + ("loose0",), .75, 7), (155, .012, .0150, ("loose0", "dense1", "dense0"), 1., 8), (24, .014, .009, WISP, 1., 7))
    layered(G, n, line, f, length, layers, vol=lambda q: .5 + .65 * step(q[:, 1], 1.67, 1.73), part=px, up=lambda q: .36 + .2 * step(.016 - inside(q, line), 0, .012) * step(q[:, 1], 1.70, 1.712), rise=.026, gravity=lambda s: .45 + .9 * s, cling=lambda s: .55 * (1 - s) + .22, lock=.22, nlocks=80, wave=.0015, loose=.0016, gap=.0028, vary=.14, twist=.18)
    edging(G, n, line, f, 80, (.014, .032), .004, .009, loose=.002, where=lambda q: np.abs(q[:, 0] - px) > .006)


def bedhead(G, n=1., line="man"):
    """Clipped short below, a mop on top that has been slept on."""
    crop(G, n, line, long=1.75, tex=1.2, side=.85, mess=.45, aside=.85)


def curly(G, n=1., line="man", long=1.):
    """Loose ringlets, shorter at the sides."""
    H, r = G.H, G.r; f = cropped(H, fwd=.7); hi = lambda q: step(q[:, 1], 1.67, 1.725); clipped(G, n, line, f, 200, .028, 1.70, (.0015, .004))
    for k, (cnt, lift, wd, lay, rad) in enumerate(((80, .004, .013, .45, .0035), (130, .011, .0105, .75, .0050), (125, .019, .0092, 1., .0055))):
        p, nn, ref = H.scatter(int(cnt * n), lambda q: step(inside(q, line, .002), .001 + .001 * k, .010) * (.5 + .5 * hi(q)), r); L = (.020 + .030 * hi(ref)) * long * r.uniform(.8, 1.25, len(p))
        P = grow(H, p, nn, L, f, lift * (.35 + .8 * hi(ref)) * r.uniform(.75, 1.25, len(p)), steps=26, rise=.020, up=.6, gravity=lambda s: .1 + .5 * s, cling=.35); P = fray(P, .006, r); C = P; P = helix(P, rad * (.7 + .3 * hi(ref))[:, None], .016, r); P = clear(H, P, .002, 1)
        tr = cKDTree(C.reshape(-1, 3)); G.ribbons(P, wd, ("loose0", "dense1", "loose1"), seg=9, layer=lay, twist=.1, face=lambda Q: Q - tr.data[tr.query(Q)[1]] + norm(H.soft.grad(Q)) * .004, taper=.2)
    edging(G, n, line, f, 60, (.014, .026), .005, .010, cells=("wavy1", "short1", "fine"), grav=.1)


def shaggy(G, n=1., line="man", long=1., fringe=1.):
    """Grown out and left alone: collar length, a rough fringe."""
    H, r = G.H, G.r
    def f(p, s):
        d = away(p); hi_ = step(p[:, 1], 1.70, 1.735)[:, None]; sw = np.stack([d[:, 2], 0 * d[:, 0], -d[:, 0]], 1); w = np.stack([np.sin(p[:, 2] * 120 + 1), 0 * p[:, 0], np.sin(p[:, 0] * 120)], 1); return tangent(H, p, d + sw * (.25 + .35 * step(p[:, 2], .06, .11)[:, None]) * hi_ + w * .22 - Y * .7 * (1 - hi_))
    def length(q): hi_ = step(q[:, 1], 1.70, 1.73); a = np.degrees(np.arctan2(np.abs(q[:, 0]), q[:, 2] - .05 * (1 - hi_) - WHORL[0][2] * hi_)); hem = np.interp(a, [0, 28, 50, 80, 120, 180], [1.670 + .012 * (1 - fringe), 1.662, 1.615, 1.605, 1.550, 1.535]); return reach(q, 1.655 + (hem - 1.655) * long)
    layered(G, n, line, f, length, ((120, .004, .027, DENSE, .35, 5), (200, .010, .020, MID, .7, 6), (170, .016, .016, ("loose0", "loose1", "wavy1", "dense1"), 1., 6), (40, .019, .010, WISP, 1., 6)), lock=.36, nlocks=75, wave=.0035, freq=.9, loose=.003, vary=.22)
    edging(G, n, line, f, 60)


def receding(G, n=1., line="receding"):
    """Combed back over a high forehead, thinning on top."""
    H, r = G.H, G.r; f = backward(H, .55, .30); hi = lambda q: step(q[:, 1], 1.695, 1.725)
    layers = ((70, .002, .017, ("dense1", "short0"), .6, 4), (150, .005, .0125, ("loose0", "loose1", "dense1"), .85, 5), (110, .008, .010, ("loose0", "loose1", "wisp0"), 1., 5))
    clipped(G, n, line, f, 300, .030, 1.70)
    layered(G, n, line, f, lambda q: .030 + .038 * hi(q), layers, vol=lambda q: .45 + .6 * hi(q), up=.28, rise=.02, gravity=.12, cling=.6, lock=.18, nlocks=90, wave=.0010, loose=.0012, gap=.0012, dens=lambda q, k: (.10 + .90 * step(q[:, 1], 1.675, 1.70)) * off_ear(q))
    edging(G, n, line, f, 90, (.014, .030), .002, .009, cells=("fine", "wisp0", "wisp1"), grav=.0, loose=.0015, up=.10, cling=.8, where=lambda q: off_ear(q) > .5)


def ring(G, n=1., line="ring"):
    """Bald on top, a soft fringe of hair from ear to ear."""
    H, r = G.H, G.r; f = lambda p, s: tangent(H, p, -Y + np.stack([0 * p[:, 0], 0 * p[:, 0], -.65 * np.ones(len(p))], 1))
    layers = ((110, .006, .012, ("short0", "loose0"), .8, 4), (130, .010, .010, ("loose1", "short1", "loose0"), 1., 4), (40, .013, .009, ("wisp0", "fine"), 1., 4))
    clipped(G, n, line, f, 320, .032, 1.72, (.0012, .003, .005))
    layered(G, n, line, f, lambda q: np.full(len(q), .036), layers, vol=lambda q: .5 + .5 * step(inside(q, line), 0, .02), up=.35, rise=.018, gravity=.25, cling=.4, lock=.2, nlocks=90, wave=.0015, loose=.002, gap=.0015)
    edging(G, n, line, f, 70, (.012, .026), .003, .010, cells=("fine", "short1", "wisp0"))


def tied(G, n=1., line="man", knot=(0., 1.655, -.062), tail_len=.10, loose=1.):
    """Pulled back from the face into a short tail."""
    H, r = G.H, G.r; c = np.array(knot); f = lambda p, s: tangent(H, p, norm(c - p) + .25 * Y * step(.05 - p[:, 2], .05, -.02)[:, None] * 0)
    length = lambda q: np.linalg.norm(q - c, axis=1) * 1.13
    layers = ((100, .003, .027, DENSE, .45, 5), (150, .006, .019, MID, .8, 6), (125, .009, .014, ("loose0", "dense1", "loose1"), 1., 6))
    layered(G, n, line, f, length, layers, vol=lambda q: .7 + .5 * step(q[:, 1], 1.69, 1.73), up=.26, rise=.02, gravity=.0, cling=.6, lock=.12, back=True, wave=.0008, loose=.0008, gap=.0016, vary=.0, ends=lambda P, q, k: draw_to(P, c, r, .008), twist=.15)
    clipped(G, n, line, cropped(H), 60, .024, 1.68, (.001, .0025), .020, where=lambda q: 1. - (off_ear(q) > .5) * (np.abs(q[:, 0]) > 0) * 1.)
    d = np.array([0, -.75, -.65]); tail(G, c, np.stack([c - d * .004, c + d * .03 + Y * .004, c + np.array([0, -tail_len * .62, -.030]), c + np.array([.004, -tail_len, -.026])]), int(22 * n) + 6, lambda s: .007 + .009 * np.sin(min(1, s * 1.5) * 1.57), seg=6); band(G, c + d * .006, d, .0098)
    baby_hairs(G, n, line, around_ear(H, f))


def long_man(G, n=1., line="man", px=-.012, long=1., wave=.006):
    """To the shoulders with a natural bend, parted in the middle and pushed back from the face."""
    flowing(G, n, line, px, 1.455, wave, .045 * long, men=True, freq=1.6)


def flowing(G, n=1., line="woman", px=.016, hem=1.38, wave=.017, vol=.05, men=False, freq=2.2):
    """Long hair falling over the shoulders and back."""
    H, r = G.H, G.r; par = parted(H, px, 1., -.10, 1.1, soft=.003)
    def f(p, s): d = norm(par(p, s)); face = step(p[:, 2], .085, .12) * step(1.71 - p[:, 1], 0, .04); return d + np.stack([np.sign(p[:, 0]) * .35 * face, 0 * face, -.75 * face], 1)
    def length(q): a = azimuth(q); h = hem + np.interp(a, [0, 60, 180], [.045, .02, 0]); return reach(q, h)
    layers = ((95, .004, .035, WDENSE, .45, 7), (130, .010, .027, WMID, .8, 9), (120, .016, .021, WLOOSE, 1., 10), (18, .019, .011, ("wisp0", "wavy1"), 1., 9))
    layered(G, n, line, f, length, layers, vol=lambda q: .5 + .6 * step(q[:, 1], 1.67, 1.73), part=px, up=.42, rise=.04, gravity=lambda s: .30 + .9 * s, cling=lambda s: .40 * (1 - s) ** 2 + .05, lock=.45, nlocks=52, wave=wave, freq=freq, loose=.004, gap=.005, vary=.12, twist=.25)
    edging(G, n, line, f, 70, (.016, .036), .003, .009, up=.2, where=lambda q: np.abs(q[:, 0] - px) > .005)


def bob(G, n=1., line="woman", px=.026, hem=1.548, turn=1.):
    """To the jaw, parted at the side, the ends turning in."""
    H, r = G.H, G.r; par = parted(H, px, 1., .05, 1.2, soft=.003)
    def f(p, s): d = norm(par(p, s)); face = step(p[:, 2], .09, .12) * step(1.70 - p[:, 1], 0, .03); return d + np.stack([np.sign(p[:, 0]) * .45 * face, 0 * face, -.5 * face], 1)
    def length(q): h = np.interp(azimuth(q), [0, 60, 180], [hem - .004, hem, hem + .006]); return reach(q, h)
    layers = ((100, .004, .031, DENSE, .45, 6), (150, .010, .023, DENSE + ("loose0",), .8, 7), (150, .016, .0165, ("loose0", "dense1", "loose1"), 1., 7), (20, .018, .009, WISP, 1., 7))
    layered(G, n, line, f, length, layers, vol=lambda q: .55 + .6 * step(q[:, 1], 1.67, 1.73), part=px, rise=.035, gravity=lambda s: .35 + .8 * s, cling=lambda s: .45 * (1 - s) + .10 + .30 * turn * step(s, .8, 1.), lock=.2, nlocks=64, wave=.002, loose=.0016, gap=.005, vary=.05, twist=.2)
    edging(G, n, line, f, 70, (.014, .030), .003, .009, up=.2, where=lambda q: np.abs(q[:, 0] - px) > .005)


def tendrils(G, n, spots, length, cells=("loose0", "wavy1", "wisp0"), width=.011, wave=.006, m=3, freq=1.4):
    """Loose locks let down from an updo. spots: (x, y) on the reference head seen from the front or side."""
    H, r = G.H, G.r; w = np.array(spots, float); ref = np.repeat(w, m, 0) + r.normal(0, .003, (len(w) * m, 3)); i = cKDTree(H.rv[:NB]).query(ref)[1]; p, nn = H.v[i] + r.normal(0, .002, (len(i), 3)), H.n[i]
    P = grow(H, p, nn, length * r.uniform(.7, 1.1, len(p)), lambda q, s: np.stack([np.sign(q[:, 0]) * .25, -np.ones(len(q)), -.12 * np.ones(len(q))], 1), .006, rise=.02, up=.4, gravity=1., cling=.03)
    P = sway(P, wave, freq, r, np.repeat(np.arange(len(w)), m), ramp=.5); G.ribbons(clear(H, fray(P, .003, r), .003), width, cells, seg=14, layer=1., twist=.4, fan=.3)


def updo(G, n=1., line="woman", c=(0., 1.735, -.052), R=.034, lift=1.6, curls=True, neat=1.):
    """Swept up with height at the front into a wound knot at the back of the crown, a few tendrils let down."""
    H, r = G.H, G.r; c = np.array(c); ax = norm(np.array([0, .62, -.78])); root = c - ax * .012
    def f(p, s): d = norm(root - p); return tangent(H, p, d + .55 * Y * (step(p[:, 2], .02, .08) * step(1.72 - p[:, 1], 0, .03))[:, None])
    length = lambda q: np.linalg.norm(q - root, axis=1) * np.interp(q[:, 2], [-.03, .05, .14], [1.05, 1.14, 1.25])
    layers = ((110, .005, .029, DENSE, .45, 6), (160, .012, .021, ("dense1", "dense0", "loose0"), .8, 7), (130, .016, .0145, ("loose0", "dense1", "loose1"), 1., 7))
    layered(G, n, line, f, length, layers, vol=lambda q: .35 + .5 * step(q[:, 1], 1.65, 1.72) + .75 * (lift - 1) * step(q[:, 2], .03, .11) * step(q[:, 1], 1.68, 1.72), up=.40, rise=.03, gravity=0., cling=.5, lock=.18, nlocks=60, back=True, wave=.0015, loose=.0014 * neat, gap=.002, vary=0., ends=lambda P, q, k: draw_to(P, root, r, .017), twist=.15)
    coil(G, c + ax * .004, ax, R, int(34 * max(.7, n))); coil(G, c + ax * .017, norm(ax + [.25, .1, 0]), R * .62, int(18 * max(.7, n)), rows=(.0, 1.3), width=.013, cells=("dense0", "dense1", "loose0"))
    if curls: tendrils(G, n, [(.066, 1.676, .090), (-.066, 1.676, .090), (.050, 1.575, -.002), (-.040, 1.572, -.010)], .13, m=3)
    baby_hairs(G, n, line, around_ear(H, f))


def bun(G, n=1., line="woman", c=(0., 1.668, -.066), R=.029, part=None, neat=1., wisps=True):
    """Drawn back smoothly into a knot at the back of the head."""
    H, r = G.H, G.r; c = np.array(c); ax = norm(np.array([0, .05 + (c[1] - 1.66) * 8, -1])); root = c + ax * -.006; hook = parted(H, part, 1., -.1, .7) if part is not None else None
    def f(p, s):
        d = tangent(H, p, norm(root - p))
        if hook is not None: k = (step(p[:, 2], .03, .09) * .75)[:, None]; d = norm(d) * (1 - k) + norm(hook(p, s)) * k
        return d
    length = lambda q: np.linalg.norm(q - root, axis=1) * (1.14 if part is None else 1.20)
    layers = ((110, .003, .027, DENSE, .45, 6), (160, .007, .020, ("dense1", "dense0", "loose0"), .8, 7), (120, .010, .0135, ("loose0", "dense1", "loose1"), 1., 7))
    layered(G, n, line, f, length, layers, vol=lambda q: .6 + .5 * step(q[:, 1], 1.68, 1.73), part=part, up=.28, rise=.025, gravity=.0, cling=.55, lock=.14, back=True, wave=.0010, loose=.0010 * neat, gap=.0018, vary=0., ends=lambda P, q, k: draw_to(P, root, r, .013), twist=.15)
    coil(G, c + ax * .006, ax, R, int(32 * max(.7, n)), turns=1.); baby_hairs(G, n, line, around_ear(H, f))
    if wisps: tendrils(G, n, [(.066, 1.674, .089), (-.066, 1.674, .089), (.0, 1.562, -.022)], .055, cells=("wisp0", "wisp1", "fine"), width=.010, wave=.003, m=2)


def chignon(G, n=1., line="woman", px=.012, c=(0., 1.640, -.070), R=.036, soft=1.):
    """Parted a little off centre, drawn back in loose waves over the tops of the ears, and wound low at the nape."""
    H, r = G.H, G.r; c = np.array(c); ax = norm(np.array([0, -.10, -1.])); root = c - ax * .006; hook = parted(H, px, 1., -.22, .95, soft=.002)
    def f(p, s): k = (step(p[:, 2], .02, .09) * step(p[:, 1], 1.655, 1.705) * .9)[:, None]; return norm(tangent(H, p, norm(root - p))) * (1 - k) + norm(hook(p, s)) * k
    side = lambda q: step(np.abs(q[:, 0]), .045, .062) * step(q[:, 1], 1.630, 1.660) * step(q[:, 2], -.02, .02)
    layers = ((110, .005, .028, DENSE, .45, 7), (165, .010, .020, ("dense1", "dense0", "wavy0"), .8, 8), (130, .014, .0145, ("loose0", "wavy1", "dense1"), 1., 8))
    layered(G, n, line, f, lambda q: np.linalg.norm(q - root, axis=1) * np.interp(q[:, 2], [-.03, .05, .13], [1.06, 1.18, 1.32]), layers, vol=lambda q: .55 + .5 * step(q[:, 1], 1.67, 1.73) + .45 * soft * side(q), part=px, up=.34, rise=.03, gravity=.10, cling=.42, lock=.22, nlocks=46, wave=.0032 * soft, freq=1.3, loose=.0016,
            gap=.0035, vary=0., ends=lambda P, q, k: draw_to(P, root, r, .016), twist=.18)
    coil(G, c + ax * .004, ax, R, int(34 * max(.7, n))); coil(G, c + ax * .016, norm(ax + [.2, .15, 0]), R * .62, int(18 * max(.7, n)), rows=(.0, 1.3), width=.013, cells=("dense0", "dense1", "loose0"))
    baby_hairs(G, n, line, f); tendrils(G, n, [(.064, 1.668, .092), (-.064, 1.668, .092)], .115, cells=("wavy1", "wisp0", "loose1"), width=.009, wave=.007, m=2)


def long_braid(G, n=1., line="woman", side=1.):
    """Parted in the middle, gathered at the nape into one thick braid brought forward over the shoulder."""
    H, r = G.H, G.r; c = np.array([.026 * side, 1.578, -.034]); hook = parted(H, 0., 1., -.60, .8, soft=.002)
    def f(p, s): k = (step(p[:, 2], .02, .08) * step(p[:, 1], 1.68, 1.72) * .8)[:, None]; return norm(tangent(H, p, norm(c - p))) * (1 - k) + norm(hook(p, s)) * k
    layers = ((110, .004, .027, DENSE, .45, 6), (150, .008, .020, ("dense1", "dense0", "loose0"), .8, 7), (115, .012, .0145, ("loose0", "dense1", "wavy1"), 1., 7))
    layered(G, n, line, f, lambda q: np.linalg.norm(q - c, axis=1) * np.interp(q[:, 1], [1.58, 1.70, 1.75], [1.05, 1.2, 1.32]), layers, vol=lambda q: .6 + .5 * step(q[:, 1], 1.68, 1.73), part=0., up=.30, rise=.03, gravity=.1, cling=.5, lock=.16, back=True, wave=.0015, loose=.0015, gap=.002, vary=0., ends=lambda P, q, k: draw_to(P, c, r, .013), twist=.18)
    way = np.array([[.026 * side, 1.590, -.030], [.050 * side, 1.545, -.012], [.078 * side, 1.505, .030], [.088 * side, 1.468, .078], [.080 * side, 1.415, .112], [.074 * side, 1.355, .128], [.070 * side, 1.290, .134]])
    way = resample(way[None], 60)[0]
    for _ in range(12): way = smooth(way[None], 2)[0]; e = np.clip(.018 - H.sd.at(way), 0, None); way = way + norm(H.sd.grad(way)) * e[:, None]
    braid(G, smooth(way[None], 6)[0], .0175, m=4 if n > .7 else 3); baby_hairs(G, n, line, around_ear(H, f)); tendrils(G, n, [(.066, 1.674, .089), (-.066, 1.674, .089)], .08, m=2)


def kid_messy(G, n=1., line="man"): shaggy(G, n, line, long=.80, fringe=.6)


def kid_pigtails(G, n=1., line="woman"):
    """A straight parting and two tails, neither quite level."""
    H, r = G.H, G.r; C = np.array([[.074, 1.668, .008], [-.075, 1.662, .010]]); near_ = lambda p: C[(p[:, 0] < 0) * 1]
    f = lambda p, s: tangent(H, p, norm(near_(p) - p)); layers = ((130, .003, .024, DENSE, .45, 5), (180, .006, .018, ("dense1", "dense0", "loose0"), .8, 6), (100, .009, .013, ("loose0", "dense1", "loose1"), 1., 6))
    layered(G, n, line, f, lambda q: np.linalg.norm(q - near_(q), axis=1) * 1.12, layers, part=0., up=.28, rise=.02, gravity=0., cling=.55, lock=.12, back=True, wave=.001, loose=.0012, gap=.0018, vary=0., ends=lambda P, q, k: draw_to(P, near_(q)[:, None][:, 0], r, .009), twist=.15)
    for c, s in zip(C, (1, -1)):
        d = norm(np.array([s * .85, .15, -.25])); way = np.stack([c - d * .004, c + d * .022, c + d * .040 - Y * .030, c + d * .040 - Y * .075, c + d * .034 - Y * .115]); tail(G, c, way, int(24 * n) + 6, lambda t: .006 + .011 * np.sin(min(1, t * 1.6) * 1.57), cells=("loose0", "wavy1", "dense1"), width=.017, seg=7, loose=.006); band(G, c + d * .006, d, .0095)
    baby_hairs(G, n, line, around_ear(H, f))


STYLES = {"sleek": dict(fn=sleek), "sleek2": dict(fn=sleek, args=dict(px=.038, fwd=.90, long=1.04, fall=1.0)), "swept": dict(fn=crop, args=dict(long=2.3, tex=.75, mess=.14, aside=1.15)), "fringe": dict(fn=crop, args=dict(long=2.7, tex=.8, mess=.18, aside=.55, long_back=1.)), "silver": dict(fn=straight, args=dict(px=.024, long=.66)), "crop": dict(fn=crop, args=dict(tex=.5, lift=.58, long=.85, layers=BRISTLE)), "sidepart": dict(fn=sidepart), "tousled": dict(fn=tousled), "straight": dict(fn=straight), "bedhead": dict(fn=bedhead), "curly": dict(fn=curly), "shaggy": dict(fn=shaggy),
          "receding": dict(fn=receding, line="receding", tint=.8, thin=.45), "ring": dict(fn=ring, line="ring", tint=.8), "tied": dict(fn=tied), "long_man": dict(fn=long_man),
          "updo": dict(fn=updo, line="woman"), "chignon": dict(fn=chignon, line="woman"), "braid": dict(fn=long_braid, line="woman"), "bun": dict(fn=bun, line="woman"), "wavy_long": dict(fn=flowing, line="woman"), "bob": dict(fn=bob, line="woman"),
          "grey_bun": dict(fn=bun, line="woman", args=dict(c=(0., 1.715, -.055), R=.025, neat=1.6)), "kid_messy": dict(fn=kid_messy), "kid_pigtails": dict(fn=kid_pigtails, line="woman")}


def hair(person, style, seed=1, budget=1.):
    """Prims for one haircut. budget .45 is right for a crowd."""
    st = STYLES[style]; G = Groom(person, seed); G.fat, G.lean = max(budget, .3) ** -.42, int(budget < .7); st["fn"](G, budget, **st.get("args", {})); return [G.bake("HairMain")]


# ---------------------------------------------------------------- beards

BEARDS = {"full": dict(area="full", len=.026, bulk=1.), "boxed": dict(area="full", len=.012, bulk=.62), "moustache": dict(area="moustache", len=.020, bulk=.8), "goatee": dict(area="goatee", len=.026, bulk=.9), "long_beard": dict(area="full", len=.105, bulk=1.5)}


def beard(person, style="full", seed=1, budget=1.):
    """A beard as HairBeard cards. Add it to the Face mesh: it carries the face shapes, so it moves with the mouth."""
    b = BEARDS[style]; G = Groom(person, seed); G.fan, G.fat, G.lean = .9, max(budget, .3) ** -.42, int(budget < .7); H, r = G.H, G.r; long = b["len"]; area = b["area"]; chin = lambda q: np.exp(-(q[:, 0] / .030) ** 2) * step(q[:, 2], .10, .135)
    def f(p, s):
        lip = (p[:, 1] > 1.572) & (p[:, 2] > .13); d = np.stack([p[:, 0] * 6, -np.ones(len(p)), .10 + .25 * step(p[:, 2], .12, .15)], 1)
        d[lip] = np.stack([np.sign(p[lip, 0]) * np.clip(np.abs(p[lip, 0]) * 60, .25, 1.4), -np.ones(lip.sum()) * .8, .25 * np.ones(lip.sum())], 1); return d
    roots = []; small = {"full": 1, "goatee": .42, "moustache": .22}[area]; full = area != "moustache"
    def lay(cnt, inset, L, lift, wd, cells, seg, shade, up, gather, even=None, back=0., hold=.3, jitter=.0012):
        p, nn, ref = H.scatter(max(8, int(cnt * budget * small)), lambda q: step(beard_d(q, area), inset, inset + .006) * (q[:, 1] > 1.50) * np.where((q[:, 1] > 1.572) & (q[:, 2] > .13), .55 if even else 1.7, .62), r); ck = step(beard_d(ref, area), 0, .02); lip = (ref[:, 1] > 1.572) & (ref[:, 2] > .13)
        ln = L(ref, ck) * r.uniform(.78, 1.22, len(p)); ln = np.where(lip, np.minimum(ln, .012 if full else .016), ln); p0 = p - norm(tangent(H, p, f(p, 0))) * ln[:, None] * back
        P = grow(H, p0, nn, ln, f, lift(ref, ck) * np.where(lip, .35, 1.), steps=16, rise=.010, up=up * (1. if full and area == "full" else .5), gravity=lambda s: .1 + .4 * s, cling=hold, keep=.0010); P, _ = locks(P, 60, gather, r); P = fray(P, jitter, r)
        P = clear(H, P, .0010)
        for m, w_, cs, ev in ((~lip, wd, cells, even), (lip, min(wd, .0052), ("fine", "loose1", "wisp1", "short1"), None)):               # lip hairs are fine and lie flat: broad cards there look like beads
            if m.any(): roots.append((p[m], P[m])); G.ribbons(P[m], w_, cs, seg=seg if ev is not None or not m is lip else 3, layer=shade, twist=.12 if even else .3, even=ev, puff=.1 if even else .4, taper=0. if ev else .2)
    for k, h in enumerate((.0010, .0026, .0044)): lay(120, -.001 + .0008 * k, lambda q, c: np.full(len(q), .022), lambda q, c: h * (.5 + .5 * c), .021, ("beard0", "beard1", "beard1"), 2, .85, .1, .0, even=.45, back=.30, hold=.9)
    bulk = b["bulk"]; mid = lambda q, c: .009 + (long - .008) * (.35 + .65 * chin(q)) * (.45 + .55 * c)
    if long > .015:
        big = long > .05; lay(170, .0015, mid, lambda q, c: .005 * bulk * (.4 + .6 * c + .8 * chin(q)), .013 if not big else .017, ("short0", "loose0", "dense1"), 4 if big else 3, .85, .32, .25, hold=.06 if big else .3, jitter=.0014 if not big else .004)
        lay(210, .002, mid, lambda q, c: .009 * bulk * (.35 + .65 * c + .8 * chin(q)), .0095 if not big else .013, ("short1", "loose1", "short0") if not big else ("loose0", "loose1", "wavy1"), 5 if big else 3, 1., .38, .30, hold=.06 if big else .25, jitter=.002 if not big else .006)
    else: lay(230, .0005, mid, lambda q, c: .0065 * bulk * (.4 + .6 * c), .0090, ("short1", "fine", "short0"), 2, 1., .30, .12)
    q = G.bake("HairBeard", dark=.8); carry(person, H, G, q, roots); return [q]


def carry(person, H, G, prim, roots):
    """Face shapes for cards: each one moves with the skin at its root."""
    ids = np.unique(H.f); ids = ids[(H.rv[ids, 1] > 1.48)]; pos = person.v[ids]; own = np.concatenate([np.repeat(p, len(g["pos"]) // len(p), 0) for (p, _), g in zip(roots, G.parts)]); d, i = cKDTree(pos).query(H.to_person(own), k=4); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True)
    prim["morph"] = {s: np.einsum("nk,nkc->nc", w, D[ids[i]]) for s, D in person.sd.items()}


# ---------------------------------------------------------------- brows and lashes

BROWS = {"soft": dict(h=.0062, arch=0., lift=.0), "thin": dict(h=.0044, arch=.0012, lift=.0008), "arched": dict(h=.0052, arch=.0022, lift=.001), "thick": dict(h=.0078, arch=0., lift=-.0002), "bushy": dict(h=.0090, arch=-.0006, lift=.0002)}


@functools.lru_cache(None)
def _front():
    """Front-of-face triangles of the reference head, for dropping points on the skin along z."""
    v, _, qb = refhead(); T = np.concatenate([qb[:, [0, 1, 2]], qb[:, [0, 2, 3]]]); p = v[T]; m = (p[..., 1] > 1.50).all(1) & (p[..., 1] < 1.74).all(1) & (p[..., 2] > .04).all(1); T = T[m]; p = p[m]
    return T, p[np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])[:, 2] > 0], T[np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])[:, 2] > 0]


def on_face(xy):
    """Body triangle and barycentric weights under each reference (x, y), looking along z."""
    _, p, T = _front(); a, b, c = p[:, 0, :2], p[:, 1, :2], p[:, 2, :2]; den = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); out, W = [], []
    for x, y in xy:
        u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / den; w = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / den; k = np.stack([u, w, 1 - u - w], 1); ok = np.where(k.min(1) > -1e-4)[0]
        i = ok[np.argmax((k[ok] * p[ok][..., 2]).sum(1))]; out.append(T[i]); W.append(k[i])
    return np.array(out), np.array(W)


def outward(p):
    """Wind the triangles so that their front is on the normal's side."""
    t = p["tri"]; a, b, c = (p["pos"][t[:, i]] for i in range(3)); m = (np.cross(b - a, c - a) * p["nrm"][t[:, 0]]).sum(1) < 0; t[m] = t[m][:, ::-1]; return p


def cell_uv(name, u, v): x0, y0, x1, y1 = CELLS[name]; return np.stack([(x0 + 1.5 + u * (x1 - x0 - 3)), (y0 + 3.5 + v * (y1 - y0 - 7))], 1) / ATLAS


def brows(person, kind="soft"):
    """Brow cards (HairBrow) that ride on the forehead's own vertices and their shapes."""
    b = BROWS[kind]; k, m = 11, 3; t = np.linspace(0, 1, k); cx = np.interp(t, [0, 1], [.0105, .0595]); cy = 1.6492 + b["lift"] + np.interp(t, [0, .3, .62, .85, 1], [-.0012, .0012, .0040, .0022, -.0016]) + b["arch"] * np.exp(-((t - .62) / .22) ** 2); out = []
    for s in (1, -1):
        g = np.stack([np.repeat(cx * s, m), (cy[:, None] + np.array([1, 0, -1]) * b["h"]).ravel()], 1); T, W = on_face(g); at = lambda F: np.einsum("nk,nkc->nc", W, F[T]); n = norm(at(person.n)); pos = at(person.v) + n * .0011
        i = np.arange(k * m).reshape(k, m); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); q = q if s > 0 else q[:, ::-1]; tri = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); tan = np.repeat(norm(np.gradient(pos.reshape(k, m, 3)[:, 1], axis=0)), m, 0)
        p = dict(mat="HairBrow", pos=pos, nrm=n, uv=cell_uv("brow", np.repeat(t * .96 + .01, m), np.tile([0., .5, 1.], k)), tri=tri, W=at(person.W), col=np.tile([1., .5, .45, 1.], (k * m, 1)), tan=np.c_[norm(tan - n * (tan * n).sum(1, keepdims=True)), np.ones(k * m)])
        p["morph"] = {a: at(D) for a, D in person.sd.items()}; out.append(outward(p))
    return out


LASHES = {"soft": (.0082, .0040), "long": (.0105, .0052), "short": (.0060, .0028), "none": (0, 0)}


def lid_edges(person, side, k=15):
    """The rims of the open eye, found by looking out from the middle of the eyeball: body triangles and
    weights under k points on the upper and on the lower lid, from the inner corner to the outer."""
    _, _, q, _, g = base(); c = person.v[np.unique(q[g == f"helper-{side}-eye"])].mean(0); R = np.linalg.norm(person.v[np.unique(q[g == f"helper-{side}-eye"])] - c, axis=1).max(); sg = 1 if side == "l" else -1
    qb = q[g == "body"]; T = np.concatenate([qb[:, [0, 1, 2]], qb[:, [0, 2, 3]]]); p = person.v[T]; near = (np.linalg.norm(p - c, axis=2).max(1) < R * 2.4) & (p[..., 2].min(1) > c[2] - .2 * R); T, p = T[near], p[near]
    e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
    def cast(yaw, el):
        d = np.stack([np.sin(yaw) * np.cos(el) * sg, np.sin(el), np.cos(yaw) * np.cos(el)], -1); h = np.cross(d[:, None], e2[None]); a = (e1 * h).sum(-1); a = np.where(np.abs(a) < 1e-14, 1e-14, a); t0 = c - p[:, 0]
        u = (t0 * h).sum(-1) / a; qv = np.cross(t0, e1); v = (d[:, None] * qv).sum(-1) / a; t = (e2 * qv).sum(-1) / a; ok = (u > -1e-6) & (v > -1e-6) & (u + v < 1 + 1e-6) & (t > R * .8); t = np.where(ok, t, -1); i = t.argmax(1); n = np.arange(len(d)); return t[n, i] > 0, T[i], np.stack([1 - u[n, i] - v[n, i], u[n, i], v[n, i]], 1)
    el = np.radians(np.arange(-62, 63, 1.)); yaw = np.radians(np.arange(-80, 96, 2.)); hit = cast(np.repeat(yaw, len(el)), np.tile(el, len(yaw)))[0].reshape(len(yaw), -1); mid = np.abs(np.degrees(el) + 2) < 14; gap = (~hit & mid).sum(1) > 2; j = np.arange(len(yaw)); m0 = np.argmin(np.abs(yaw)); lo = m0
    while lo > 0 and gap[lo - 1]: lo -= 1
    hi = m0
    while hi < len(yaw) - 1 and gap[hi + 1]: hi += 1
    out = []; yy = np.linspace(yaw[lo] + .03, yaw[hi] - .02, k)
    for up in (True, False):
        I = []
        for y in yy:
            h = cast(np.full(len(el), y), el)[0]; o = np.where(~h & mid)[0]; o = o[np.argmin(np.abs(o - np.median(o)))]; step_ = 1 if up else -1
            while 0 < o < len(el) - 1 and not h[o]: o += step_
            I.append(el[o] + step_ * .030)
        _, t, w = cast(yy, smooth(np.array(I)[None, :, None], 2)[0, :, 0]); out.append((t, w))
    return c, out


def lashes(person, kind="soft"):
    """Lash cards (HairLash) rooted on the lid rims; they swing with the lids."""
    out = []; k = 15; t = np.linspace(0, 1, k)
    for s, sg in (("l", 1), ("r", -1)):
        if not LASHES[kind][0]: continue
        c, rims = lid_edges(person, s, k)
        for up, (T, W), ln in ((True, rims[0], LASHES[kind][0]), (False, rims[1], LASHES[kind][1])):
            at = lambda F: smooth(np.einsum("nk,nkc->nc", W, F[T])[None], 1)[0]; root = at(person.v); hs = np.array([0., .30, .62, 1.]) if up else np.array([0., .5, 1.]); m = len(hs); env = np.interp(t, [0, .12, .65, .92, 1], [.45, .75, 1.05, 1., .7])[:, None, None]
            def shape(R):
                D = norm(R - c); D = norm(D + Z * .35 + X * sg * (t[:, None] - .30) * .75 + Y * (-.10 if up else -.05)); lift = (.62 if up else -.10) * hs ** 2
                return (R[:, None] - D[:, None] * .0006 + (D[:, None] * hs[:, None] + Y * lift[:, None]) * ln * env).reshape(-1, 3), D
            pos, D = shape(root); i = np.arange(k * m).reshape(k, m); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); n = np.tile(norm(Z + Y * .3), (k * m, 1)); tan = np.repeat(D, m, 0)
            w = np.zeros((k * m, len(NAMES))); w[:, INDEX["head"]] = 1
            p = dict(mat="HairLash", pos=pos, nrm=n, uv=cell_uv("lash", np.repeat(t * .97 + .01, m), np.tile(hs * .97, k)), tri=np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), col=np.tile([1., .5, .5, 1.], (k * m, 1)), tan=np.c_[norm(tan - n * (tan * n).sum(1, keepdims=True)), np.ones(k * m)], W=w)
            p["morph"] = {a: shape(root + at(F))[0] - pos for a, F in person.sd.items()}; out.append(outward(p))
    return out


def soft_shader(folder):
    """hair_soft.gdshader: the same code as the blended edge pass."""
    s = open(f"{folder}/hair.gdshader").read(); a = s.index("render_mode"); b = s.index("\n", a)
    s = s[:s.index("//")] + "// Made from hair.gdshader by hair.py: the blended edges, drawn as next_pass over the solid core.\n#define SOFT\nrender_mode cull_disabled, depth_draw_never, blend_mix, ambient_light_disabled, fog_disabled;" + s[b:]
    open(f"{folder}/hair_soft.gdshader", "w").write(s)


if __name__ == "__main__":
    import os; soft_shader(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/people"))
