"""The places outside the town: coal mine, ant nest, Iron Sand village, training yard, roads, camps, quay.

    ESTATE_RAW=/tmp/x/raw /opt/bpyenv/bin/python asset-src/realism/places.py [name,name]
Same frame as props.py: metres, on y=0, front towards +Z. MODELS at the end lists everything;
scripts/world/mine_dressing.gd, tribe_dressing.gd and land_dressing.gd put it in the world."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import props as P
from props import Mesh, KitMesh, tn, vary, dye, hexc, noise3, fbm3, rot_x, rot_y, rot_z, unit, pi, tau, UP, blob, rope, sag, leaf, disc, hoop, nails, chain, tongue, BLUE, RED, GREEN, GOLD, CREAM, UNDYED, BURLAP, BRASS
BONE, IVORY = "#cdbfa0", "#ddd0b0"


# --- shapes these places share ---------------------------------------------------------------------------
def pole(m, a, b, r=.06, tint=None, skin="oak", segs=8, bow=.02, n=4, taper=.88, grime=0.0, caps=True):
    """A round, barely worked pole, a little bowed."""
    a, b = np.asarray(a, float), np.asarray(b, float); t = np.linspace(0, 1, n + 1)[:, None]; off = m.rng.uniform(-1, 1, 3) * bow
    m.tube(a + (b - a) * t + off * np.sin(t * pi), r * (1 + (taper - 1) * t[:, 0]) * (1 + m.rng.uniform(-.04, .04, n + 1)), segs, skin, vary(m, .9) if tint is None else tint, caps, grime)

def lash(m, at, r, w=.09, way=None, tint=None, turns=4):
    """Rope wound round a joint."""
    for i in range(turns): hoop(m, r, (i - (turns - 1) / 2) * w / turns, w / turns * .9, .008, "linen", dye(BURLAP, "linen", m.rng.uniform(.75, 1.1)) if tint is None else tint, 8) if way is None else m.add(_ring(r, w / turns * .9, m.rng.uniform(.75, 1.1), tint), at if turns == 1 else np.asarray(at, float) + np.asarray(way, float) * ((i - (turns - 1) / 2) * w / turns), _along(way))

def _ring(r, w, v, tint=None):
    q = Mesh(3); hoop(q, r, 0, w, .008, "linen", dye(BURLAP, "linen", v) if tint is None else tint, 8); return q

def _along(d):
    d = unit(d); x = unit(np.cross(d, [.31, .2, .93])); return np.column_stack([x, d, np.cross(x, d)])

def heap(m, rx, rz, h, skin="gravel", tint=None, lumps=40, size=(.12, .34), lump_skin=None, lump_v=1.0, seed=0, rings=9, segs=26, foot=.35, at=(0, 0, 0), detail=1):
    """A tipped heap: steep above, spread at the foot, loose lumps lying on it. h may be a function of x, z (unit disc)."""
    r = np.linspace(0, 1, rings) ** .85; a = np.linspace(0, tau, segs + 1); R, A = np.meshgrid(r, a, indexing="ij"); X, Z = R * np.cos(A), R * np.sin(A); q = np.stack([X.ravel(), 0 * X.ravel(), Z.ravel()], 1)
    wob = (noise3(q, 1.5, seed) * .16 + noise3(q, 3.9, seed + 1) * .07).reshape(R.shape); prof = np.clip(1 - R * (1 + foot * .15), 0, 1) ** (1 + foot * .5) + .03 * (1 - R); H = h * prof * (1 + wob) + h * .06 * noise3(q, 4.7, seed + 2).reshape(R.shape) * (1 - R) - .05 * (R >= .999)
    spread = 1 + wob * .5 * R; G = np.stack([X * rx * spread, H, Z * rz * spread], 2); G[:, -1] = G[:, 0]; t = tn(1.0) if tint is None else tint
    with m.push(at):
        s = len(m.p); m.grid(G, np.stack([G[..., 0], G[..., 2] - H], 2), skin, t, True, .12, flip=True, closed=True)
        for i in range(lumps):
            i1 = int(m.rng.integers(1, rings)); j1 = int(m.rng.integers(segs)); low = i1 / rings; c = G[i1, j1] + (G[i1 - 1, j1] - G[i1, j1]) * m.rng.random(); s_ = m.rng.uniform(*size) * (.6 + .7 * low)
            m.stone(c + [0, s_ * .12, 0], (s_ * 1.25, s_ * .8, s_), lump_skin or skin, (t if np.ndim(t) == 1 else tn()) * m.rng.uniform(.85, 1.2) * math.sqrt(lump_v), rot_y(m.rng.uniform(0, tau)) @ rot_x(m.rng.uniform(-.5, .5)), detail, .18, .45, .1)
    return m

def board_sign(seed=0, w=2.2, h=.9, y=1.9, v=1.35):
    """A board for lettering (the game writes on it) on two posts; its face at z=.05, middle at height y."""
    m = Mesh(seed + 3001); n = max(2, round(h / .24))
    for s in (-1, 1): m.beam((s * w * .38, -.1, 0), (s * w * .38, y + h * .5 + .12, 0), .11, .11, tint=vary(m, .8), rough=.012, grime=.3, bevel=.025)
    for i in range(n): m.bar((m.rng.uniform(-.02, .02), y - h / 2 + h / n * (i + .5), .055), (w, h / n - .008, .035), "oak", vary(m, v), None, .008, "x", .004, 4, .15)
    nails(m, [(s * w * .38 + q, y - h / 2 + h / n * (i + .5), .074) for s in (-1, 1) for i in range(n) for q in (-.03, .03)], .009); return m


# --- the mine ---------------------------------------------------------------------------------------------
COAL = np.array([.150, .150, .158])                        # tint of coal in the rock picture; the mine's shader makes it glint
def _section(U, A, seed, coal, length, room=.62):
    """Hewn rock round a tunnel along x: U along, A angle from the floor on the +z side over the roof. coal: thickness of the seam at both ends."""
    rz, ry, e = 4.95, 6.25, .62; c, s = np.cos(A), np.sin(A); Z = np.sign(c) * np.abs(c) ** e * rz; Y = np.sign(s) * np.abs(s) ** e * ry; calm = np.clip((length / 2 - np.abs(U)) / 1.3, 0, 1); calm = calm * calm * (3 - 2 * calm)
    q = np.stack([U.ravel(), Y.ravel(), Z.ravel()], 1); ring = np.stack([0 * U.ravel(), Y.ravel(), Z.ravel()], 1)
    def rough(p, k):
        bed = p + np.stack([0 * p[:, 0], .25 * noise3(p, .4, 90), 0 * p[:, 0]], 1); f = bed[:, 1] * 1.25 + .3 * p[:, 0] * .2; step = (f - np.floor(f)) ** 3        # beds of rock, each standing a little over the next
        return np.abs(noise3(p, .55, 60 + k)) * .85 + noise3(p, 1.7, 62 + k) * .30 + noise3(p, 4.1, 64 + k) * .10 + step * .28
    D = rough(q, seed).reshape(U.shape) * calm + rough(ring, 0).reshape(U.shape) * (1 - calm)
    thick = coal[0] + (coal[1] - coal[0]) * np.clip(U / length + .5, 0, 1); mid = 2.05 + .35 * noise3(np.stack([U.ravel() * .25 * calm.ravel(), 0 * U.ravel(), np.sign(Z).ravel()], 1), 1.0, 71).reshape(U.shape) * calm; lie = np.abs(Y - mid) - thick * (1 + .25 * noise3(q, .8, 73).reshape(U.shape) * calm)
    k = np.clip(-lie / .16, 0, 1) * (thick > .03); block = (np.floor(noise3(q, 1.9, 75) * 3.2) / 3.2).reshape(U.shape)          # coal breaks in cubes
    D = D * (1 - .75 * k) + k * (.45 + .30 * block * calm); out = np.stack([0 * U, s, c], 2); return np.stack([U, Y, Z], 2) + out * (room - D * .72)[..., None], k, Y, Z

def _turn(m):
    """The last thing added, inside out."""
    for arr in (m.p, m.n, m.uv, m.c, m.k): z = arr[-1]; arr[-1] = z.reshape((-1, 3) + z.shape[1:])[:, ::-1].reshape(z.shape)
    m.n[-1] = -m.n[-1]

def tunnel(seed=0, coal=(0, 0), side=1, L=8.0, mouth=False):
    """Eight metres of the coal mine along x, floor at y=0. Neighbours meet because the rock is the same at both ends of every piece."""
    m = Mesh(3100 + seed); nu, nv = 27, 37; u = np.linspace(-L / 2, L / 2, nu); a = np.linspace(-.10, pi + .10, nv); U, A = np.meshgrid(u, a, indexing="ij"); Q, k, Y, Z = _section(U, A, seed, coal, L)
    q = Q.reshape(-1, 3); v = .80 + .28 * fbm3(q, .5, 77).reshape(U.shape) + .10 * noise3(q * [1, 6, 1], .8, 78).reshape(U.shape); T = np.repeat((.5 * np.sqrt(np.clip(v * .80, .1, 2)))[..., None], 3, 2) * [1.03, 1.0, .95]; T = T * (1 - k[..., None]) + COAL * (.75 + .5 * m.rng.random(U.shape)[..., None]) * k[..., None]
    wet = np.clip(fbm3(q * [1, .22, 1], .7, 79).reshape(U.shape) * 1.8 - .35, 0, .55); run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(Z[0]), np.diff(Y[0])))])
    m.grid(Q, np.stack([U, np.repeat(run[None], nu, 0)], 2), "rock", T, True, wet)
    if (m.p[-1] * m.n[-1])[:, 1:].sum(1).mean() > 0:                                   # look inwards
        _turn(m)
    if mouth:                                                      # a brim of rock round the first ring, behind the portal's masonry: no daylight past its corners
        k3 = np.array([1.0, 1.12, 1.4])[:, None]; m.grid(np.stack([np.repeat([[-L / 2 + .03]], 3, 0) * np.ones((1, nv)), np.minimum(Q[0, :, 1][None] * k3, 7.7), Q[0, :, 2][None] * k3], 2), np.stack([Q[0, :, 2][None] * k3, Q[0, :, 1][None] * k3], 2), "rock", np.repeat(T[:1], 3, 0), True, .3)
        if m.n[-1][:, 0].mean() > 0: _turn(m)
    # floor: trodden fines in the middle, muck along the walls, wet where it lies low (grime)
    U2, W = np.meshgrid(np.linspace(-L / 2, L / 2, 21), np.linspace(-5.45, 5.45, 23), indexing="ij"); nn = np.clip((L / 2 - np.abs(U2)) / 1.0, 0, 1); f = np.stack([U2.ravel(), 0 * W.ravel(), W.ravel()], 1); f0 = np.stack([0 * W.ravel(), 0 * W.ravel(), W.ravel()], 1)
    lump = noise3(f, 1.1, 81 + seed).reshape(U2.shape) * nn + noise3(f0, 1.1, 81).reshape(U2.shape) * (1 - nn); H = .075 + .30 * np.clip(np.abs(W) / 4.9 - .74, 0, 1) ** 1.3 * 3 + .035 * lump; pool = np.clip(noise3(f, .42, 85 + seed).reshape(U2.shape) * 2.2 - .15, 0, 1) * nn * np.clip(1.25 - np.abs(W) / 4.2, 0, 1); H = H - .025 * pool
    m.grid(np.stack([U2, H, W], 2), np.stack([U2, W], 2), "gravel", np.repeat(np.clip((.40 + .05 * lump)[..., None], 0, 1), 3, 2) * ([.95, .93, .95] if max(coal) > .2 else [1.35, 1.27, 1.18]), True, pool, flip=True)
    # timber sets, wedged, with boards over the roof and lagging behind some posts
    for i, x in enumerate((-L / 2, 0)):
        for e in (-1, 1):
            if x < 0 and mouth: continue
            pole(m, (x + m.rng.uniform(-.05, .05), -.1, e * 4.50), (x, 5.42, e * 4.12), .185, vary(m, .72, .2), segs=10, bow=.04, n=5, taper=.92, grime=.25); m.bar((x, 5.47, e * 4.10), (.34, .06, .30), "oak", vary(m, .9), rot_z(.03), .01, "x")
            if e == side: pole(m, (x, 4.35, e * 4.18), (x, 5.45, e * 2.95), .10, vary(m, .7), segs=7, n=2)
        if x < 0 and mouth: continue
        pole(m, (x, 5.66, -4.62), (x + .03, 5.63, 4.62), .20, vary(m, .66, .2), segs=10, bow=.05, n=7, taper=.95)
    for i in range(8): z = -3.85 + 1.1 * i; m.bar((m.rng.uniform(-.05, .05), 5.89 + .02 * (i % 2), z + m.rng.uniform(-.12, .12)), (L - .03, .05, .27 + .04 * (i % 3)), "boards", vary(m, .62, .25), rot_y(m.rng.uniform(-.008, .008)), .01, "x", .012, 3)
    for e in (-1, 1):
        for i in range(5):
            if m.rng.random() < .72: x = (-L / 4 if i % 2 else L / 4); m.bar((x + m.rng.uniform(-.2, .2), 2.6 + .52 * i, e * (4.66 - .045 * i)), (L / 2 + .1, .20, .045), "boards", vary(m, .55, .25), rot_x(-e * .07) @ rot_z(m.rng.uniform(-.015, .015)), .008, "x", .01, 2, .2)
    # air pipe: tarred canvas on hoops, hung from the caps on the lamp's far side
    y, z = 4.96, -3.32; X = np.linspace(-L / 2, L / 2, 17); m.tube(np.stack([X, y - .035 * np.sin((X + L / 2) / 4 * tau) ** 2 - .05 * np.abs(np.sin((X + L / 2) / 4 * pi)), z + 0 * X], 1), .165 + .010 * np.cos(X * tau / 1.0), 10, "linen", dye("#3e362b", "linen"), caps=False)
    for x in (-L / 2 + .02, -2, 0, 2): m.lathe([(.178, -.02), (.190, 0), (.178, .02)], 12, "iron", vary(m, .8), (x, y - .03, z), rot_z(pi / 2)); m.tube([(x, y + .12, z), (x, 5.55, z)], .006, 4, "linen", dye(BURLAP, "linen"), caps=False)
    # one lantern on an iron arm; the shader knows where it hangs
    m.tube([(.0, 5.30, side * 3.78), (.24, 5.22, side * 3.50), (.45, 5.02, side * 3.30), (.45, 4.78, side * 3.30)], .014, 5, "iron", vary(m, .8)); m.add(P.lantern(seed, True, .42, power=3.2), (.45, 4.76, side * 3.30))
    with m.push((0, .04, -2.6)): rails(m, [(-L / 2, 0), (L / 2, 0)])
    # fallen stone and coal at the feet of the walls
    for i in range(24):
        e = 1 if i % 2 else -1; r = m.rng.uniform(.10, .42) * (.7 if i % 3 else 1); black = m.rng.random() < (.65 if max(coal) > .2 else .12); m.stone((m.rng.uniform(-3.6, 3.6), .12 + r * .2, e * m.rng.uniform(3.95, 4.75)), (r * 1.4, r, r * 1.1), "rock", COAL * m.rng.uniform(.8, 1.4) if black else tn(m.rng.uniform(.4, .85)), rot_y(m.rng.uniform(0, 6)), 2, .22, .5, .3)
    return m

def tunnel_0():
    m = tunnel(0, side=1)
    with P.coarse(.55): m.add(P.barrel(3), (2.6, .05, 3.75)); m.add(P.keg(3), (3.2, .05, 3.6)); m.add(P.pick(1), (1.7, .05, 4.12), rot_x(.13)); m.add(P.shovel(4), (-1.4, .05, -4.15), rot_x(-.13))
    return m
def tunnel_1():
    m = tunnel(3, side=-1)
    with P.coarse(.55): m.add(P.timber_pile(1, 2.6, 7), (-1.6, .05, 3.55)); m.add(P.crate(2), (2.2, .05, 3.7), rot_y(.2)); m.add(P.bucket(3), (1.4, .05, 3.75)); m.add(P.sack(2), (2.9, .05, 3.6))
    return m
def tunnel_turn():
    m = tunnel(5, (0, .95), side=1)
    with P.coarse(.55): m.add(P.pick(3), (2.2, .05, 4.05), rot_x(.15)); m.add(P.pick(2), (2.45, .05, 4.1), rot_x(.17) @ rot_z(.1)); m.add(P.wheelbarrow(1), (-1.8, .05, 3.3), rot_y(1.3))
    return m
def tunnel_seam_0():
    m = tunnel(8, (.95, .95), side=-1)
    with P.coarse(.55): heap(m, 1.1, .75, .62, "rock", COAL * 1.2, 34, (.10, .26), at=(1.7, .04, 3.85), seed=3, rings=6, segs=14); m.add(P.basket(4, .24, .26, None, False), (.2, .05, 3.7)); m.add(P.shovel(2), (.55, .05, 4.15), rot_x(.14))
    return m
def tunnel_seam_1():
    m = tunnel(11, (.95, .95), side=1); P.LOW = .55; heap(m, .9, .7, .5, "rock", COAL * 1.2, 26, (.10, .28), at=(-2.3, .04, -3.95), seed=5, rings=6, segs=14); m.add(P.hammer(2, big=True), (-1.2, .05, -4.2), rot_x(-.16))
    m.add(P.bench(5, 1.5), (2.0, .05, 3.6)); m.add(P.jug(3), (1.6, .57, 3.6)); m.add(P.mug(2), (2.1, .57, 3.62)); P.LOW = 1.0; return m
def tunnel_mouth(): m = tunnel(14, side=-1, mouth=True); return m

def _plug(x, yaw=0.0):
    q = Mesh(1); q.slab((x, 3.2, 0), (.2, 8, 14), "rock"); return q

def rails(m, pts, gauge=.80, sleepers=True, ballast=True):
    """Iron-strapped rails on sleepers along a flat path of (x, z)."""
    p = np.asarray(pts, float); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); n = np.stack([-d[:, 1], d[:, 0]], 1); run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); at = lambda s, off: np.array([np.interp(s, run, p[:, 0] + n[:, 0] * off), np.interp(s, run, p[:, 1] + n[:, 1] * off)])
    L = run[-1]; k = max(1, round(L / .72))
    if ballast:
        S = np.linspace(0, L, max(3, round(L / .6) + 1)); off = np.array([-1.05, -.75, -.2, .2, .75, 1.05]); G = np.zeros((len(S), 6, 3)); 
        for i, s in enumerate(S):
            for j, o in enumerate(off): q = at(s, o * (1 + .10 * math.sin(s * 2.1 + j))); G[i, j] = (q[0], [-.05, .035, .055, .055, .035, -.05][j] + .010 * math.sin(s * 3.3 + j * 2), q[1])
        m.grid(G, np.stack([G[..., 0], G[..., 2]], 2), "gravel", tn(.42), True, .25, flip=True)
        if m.n[-1][:, 1].mean() < 0:
            for arr in (m.p, m.n, m.uv, m.c, m.k): z = arr[-1]; arr[-1] = z.reshape((-1, 3) + z.shape[1:])[:, ::-1].reshape(z.shape)
            m.n[-1] = -m.n[-1]
    for i in range(k if sleepers else 0): s = L / k * (i + .5); q = at(s, 0); e = at(min(s + .1, L), 0) - at(max(s - .1, 0), 0); m.bar((q[0], .075, q[1]), (1.36 + m.rng.uniform(-.1, .1), .10, .17), "oak", vary(m, .62, .25), rot_y(math.atan2(e[0], e[1])  + m.rng.uniform(-.05, .05)), .018, "x", .010, 2, .35)
    S = np.linspace(0, L, max(2, len(p) if len(p) > 2 else round(L / 1.6) + 1))
    for e in (-1, 1):
        for w, h, y, sk, t in ((.075, .085, .165, "oak", vary(m, .7)), (.060, .022, .218, "iron", tn(1.7))):
            G = np.zeros((len(S), 5, 3)); prof = [(-w / 2, y - h / 2), (-w / 2, y + h / 2), (w / 2, y + h / 2), (w / 2, y - h / 2)]
            for a_, b_ in ((0, 1), (1, 2), (2, 3)):
                R = np.zeros((len(S), 2, 3))
                for i, s in enumerate(S):
                    for j, c in enumerate((prof[a_], prof[b_])): q = at(s, e * gauge / 2 + c[0]); R[i, j] = (q[0], c[1], q[1])
                nrm = np.cross(R[1, 0] - R[0, 0], R[0, 1] - R[0, 0]); want = np.array([0, 1.0, 0]) if a_ == 1 else np.append(at(L * .02, e * gauge / 2 + prof[a_][0] * 3) - at(L * .02, e * gauge / 2), 0)[[0, 2, 1]]; m.grid(R, np.stack([np.repeat(S[:, None], 2, 1), R[..., 1] + a_ * .1], 2), sk, t, False, .1, flip=bool(nrm @ want < 0))
    return m


def rails_out():
    """From the mine's mouth (x=0) out west, bending away from the road to the loading stage."""
    m = Mesh(3202); t = np.linspace(0, 1, 17); X = -29.0 * t; Z = -3.35 * np.clip((t - .10) / .42, 0, 1) ** 2 * (3 - 2 * np.clip((t - .10) / .42, 0, 1)); rails(m, np.stack([X, Z], 1))
    for e in (-1, 1): m.beam((-28.7, 0, -3.35 + e * .42), (-28.7, .75, -3.35 + e * .42), .20, .20, tint=vary(m, .8), grime=.3); m.beam((-29.5, 0, -3.35 + e * .42), (-28.75, .62, -3.35 + e * .42), .14, .14, tint=vary(m, .8))
    m.beam((-28.62, .62, -4.1), (-28.62, .62, -2.6), .24, .20, tint=vary(m, .9)); return m

def ore_cart(seed=0, load=True, L=1.55, w=1.02, h=.72):
    """An iron-bound mine tub running along x. Wheels on a .80 gauge, their treads at y=.23."""
    m = Mesh(seed + 3221); y0 = .56
    for sx in (-1, 1):
        m.tube([(sx * .42, .42, -.47), (sx * .42, .42, .47)], .032, 7, "iron", vary(m, .8))
        for sz in (-1, 1):
            with m.push((sx * .42, .42, sz * .40), rot_x(pi / 2 * sz)): m.lathe([(.0002, .055), (.06, .055), (.065, .02), (.13, .012), (.15, .035), (.185, .035), (.19, .0), (.215, -.02), (.215, -.045), (.0002, -.045)][::-1], 16, "iron", vary(m, .85), grime=.15)
    for s in (-1, 1): m.beam((-L / 2 + .02, .50, s * .24), (L / 2 - .02, .50, s * .24), .10, .11, tint=vary(m, .75), grime=.3); m.bar((s * (L / 2 + .06), .50, 0), (.09, .13, .78), "oak", vary(m, .8), None, .012, "z"); m.lathe([(.05, 0), (.055, .05), (.0002, .06)][::1], 8, "iron", vary(m, .8), (s * (L / 2 + .10), .50, .26), rot_z(-s * pi / 2)); m.lathe([(.05, 0), (.055, .05), (.0002, .06)], 8, "iron", vary(m, .8), (s * (L / 2 + .10), .50, -.26), rot_z(-s * pi / 2))
    n = 4; lean = .13
    for k in range(n):                                             # sides lean out
        y = y0 + h / n * (k + .5); o = lean * (y - y0) / h
        for s in (-1, 1): m.bar((0, y, s * (w / 2 - .10 + o)), (L + 2 * o - .06, h / n - .008, .04), "oak", vary(m, .95), rot_x(s * lean / h), .008, "x", .005, 2, .35); m.bar((s * (L / 2 - .08 + o), y, 0), (.04, h / n - .008, w - .2 + 2 * o - .02), "oak", vary(m, .95), rot_z(-s * lean / h), .008, "z", .005, 1, .35)
    m.bar((0, y0 + .01, 0), (L - .1, .04, w - .22), "oak", vary(m, .8), None, .01, "x")
    for x in (-L * .36, 0, L * .36):
        for s in (-1, 1): m.beam((x, y0 - .05, s * (w / 2 - .07)), (x, y0 + h + .01, s * (w / 2 - .07 + lean)), .055, .014, "iron", vary(m, .85), up=(1, 0, 0), bevel=.003); nails(m, [(x, y0 + h * q, s * (w / 2 - .055 + lean * q)) for q in (.15, .5, .85)], .012)
    r = w / 2 - .06 + lean; q = L / 2 - .04 + lean
    for s in (-1, 1): m.slab((0, y0 + h - .02, s * r), (2 * q, .06, .014), "iron", vary(m, .85)); m.slab((s * q, y0 + h - .02, 0), (.014, .06, 2 * r), "iron", vary(m, .85))
    if load: heap(m, q * .98, r * .98, .34, "rock", COAL * 1.15, 46, (.10, .24), seed=seed + 2, rings=6, segs=16, at=(0, y0 + h - .16, 0))
    return m

def coal_heap(seed=0): return heap(Mesh(seed + 3241), 2.9, 2.3, 1.55, "rock", COAL * 1.15, 120, (.10, .36), seed=seed)
def spoil_heap(seed=0):
    m = heap(Mesh(seed + 3245), 4.2, 3.4, 2.1, "gravel", tn(.8), 110, (.14, .55), "rock", 1.35, seed + 4, 10, 30)
    for i in range(8): a = m.rng.uniform(0, tau); s = m.rng.uniform(.5, .95); m.stone((math.cos(a) * 3.9, s * .2, math.sin(a) * 3.2), (s * 1.3, s * .8, s), "rock", vary(m, 1.0), rot_y(a), 3, .2, .5, .3)
    return m

def loading_stage(seed=0):
    """A timber stage beside the end of the track with a chute to load wagons. Track runs along x behind it (z=-1.6); wagons stand in front (+z)."""
    m = Mesh(seed + 3261); H = 1.55
    for x in (-2.4, -.8, .8, 2.4):
        for z in (-1.0, .95): pole(m, (x, -.1, z), (x, H - .12, z), .11, vary(m, .85), segs=8, grime=.3); m.stone((x, .02, z), (.42, .22, .4), "rock", vary(m, .9), None, 2, .15, .6, .5)
        m.beam((x, H - .10, -1.25), (x, H - .10, 1.2), .15, .16, tint=vary(m, .85), rough=.012)
    for z in (-1.0, .95): pole(m, (-2.4, .25, z), (-.8, H - .3, z), .055, vary(m, .9), segs=6); pole(m, (2.4, .25, z), (.8, H - .3, z), .055, vary(m, .9), segs=6)
    for i in range(17): m.bar((-2.72 + .34 * i, H + .01, -.02 + m.rng.uniform(-.03, .03)), (.325, .055, 2.5 + m.rng.uniform(-.06, .06)), "oak", vary(m, 1.1, .25), None, .01, "z", .008, 3, .3)
    for x in (-2.7, -.95, .95, 2.7): pole(m, (x, H, 1.12), (x, H + 1.02, 1.14), .05, vary(m, .95), segs=7, n=2)
    for a, b in ((-2.75, -.9), (.9, 2.75)):
        for y in (.52, .96): pole(m, (a, H + y, 1.14), (b, H + y, 1.14), .036, vary(m, 1.0), segs=6, n=2)
    # the chute, a shallow box of planks shod with iron
    A, B = np.array([0, H + .02, 1.05]), np.array([0, H - .42, 2.55]); d = unit(B - A); up = np.cross(d, [1, 0, 0]); up = up if up[1] > 0 else -up; R = np.column_stack([[1, 0, 0], up, np.cross([1, 0, 0], up)]); L = np.linalg.norm(B - A)
    m.box((A + B) / 2, (1.25, .05, L), "oak", vary(m, .95), R, .01, "z", .006, 2, .5); m.slab((A + B) / 2 + up * .028, (1.18, .008, L - .02), "iron", tn(1.3), R)
    for s in (-1, 1): m.box((A + B) / 2 + np.array([s * .64, 0, 0]) + up * .16, (.05, .36, L), "oak", vary(m, 1.0), R, .01, "z", .006, 2, .35)
    for s in (-1, 1): pole(m, (s * .55, -.05, 2.35), (s * .55, H - .42, 2.35), .07, vary(m, .85), segs=7, grime=.3)
    for i in range(14): c = A + (B - A) * m.rng.uniform(.1, 1) + up * .08; s = m.rng.uniform(.08, .18); m.stone(c + [m.rng.uniform(-.45, .45), 0, 0], (s * 1.3, s, s), "rock", COAL * m.rng.uniform(.9, 1.4), rot_y(m.rng.uniform(0, 6)), 1, .15, .6)
    heap(m, .9, .55, .36, "rock", COAL * 1.15, 22, (.08, .22), seed=9, rings=5, segs=12, at=(1.7, H + .02, -.1)); m.add(P.shovel(6), (2.35, H + .03, .95), rot_x(-.22)); m.add(P.ladder(3, 2.3), (-3.05, 0, .3), rot_y(-pi / 2) @ rot_x(-.20)); return m

def headframe(seed=0, H=7.6):
    """The winding frame over the air shaft: four raking legs, a sheave wheel, a windlass, a kibble on its rope."""
    m = Mesh(seed + 3281); legs = {}
    for sx in (-1, 1):
        for sz in (-1, 1):
            a, b = np.array([sx * 1.7, -.6, sz * 1.5]), np.array([sx * .55, H, sz * .55]); legs[sx, sz] = (a, b); m.beam(a, b, .24, .24, tint=vary(m, .85), rough=.02, step=1.0, bevel=.04, grime=.2)
    at = lambda k, y: legs[k][0] + (legs[k][1] - legs[k][0]) * (y + .6) / (H + .6)
    for y in (1.2, 3.3, 5.3):
        for k, j in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1))): d = unit(at(j, y) - at(k, y)) * .2; m.beam(at(k, y) - d, at(j, y) + d, .16, .16, tint=vary(m, .85), rough=.012)
    for y0, y1 in ((1.2, 3.3), (3.3, 5.3)):
        for z in (-1, 1): m.beam(at((-1, z), y0), at((1, z), y1), .11, .11, tint=vary(m, .85)); m.beam(at((1, z), y0) + [0, 0, .06], at((-1, z), y1) + [0, 0, .06], .11, .11, tint=vary(m, .85))
    for z in (-1, 1): m.beam((-1.0, H + .08, z * .55), (1.0, H + .08, z * .55), .26, .24, tint=vary(m, .85), rough=.015)
    with m.push((0, H + .42, 0), rot_x(pi / 2)): m.lathe([(.60, -.07), (.66, -.07), (.62, 0), (.66, .07), (.60, .07), (.56, .03), (.56, -.03), (.60, -.07)], 28, "iron", vary(m, .85)); m.lathe([(.0002, -.12), (.09, -.12), (.09, .12), (.0002, .12)], 10, "iron", vary(m, .8)); [m.tube([(math.cos(a) * .08, 0, math.sin(a) * .08), (math.cos(a) * .57, 0, math.sin(a) * .57)], .024, 5, "iron", vary(m, .85), caps=False) for a in np.arange(6) * tau / 6]
    m.tube([(0, H + .42, -.62), (0, H + .42, .62)], .04, 8, "iron", vary(m, .8))
    y = H + 1.35                                                                                  # a little shingled hood
    for sx in (-1, 1):
        for sz in (-1, 1): m.beam((sx * .75, H + .1, sz * .55), (sx * .75, y, sz * .55), .10, .10, tint=vary(m, .85))
        with m.push((0, y + .42, 0), rot_y(0 if sx > 0 else pi)): m.add(P.shingles(seed + sx, 1.5, .95, .55), (0, -.42 + .0, .45), None) if False else [m.bar((0, .02 - .13 * i, .10 + .21 * i), (2.1, .03, .26), "oak", vary(m, .85, .3), rot_x(.55), .006, "x", .008, 4, .3) for i in range(5)]
    R0 = .24; m.tube([(-1.35, 1.0, 1.75), (1.35, 1.0, 1.75)], .13, 10, "oak", vary(m, .9)); [m.beam((s * 1.2, -.6, 1.75), (s * 1.2, 1.22, 1.75), .17, .17, tint=vary(m, .85)) for s in (-1, 1)]
    for i in range(9): hoop(m, .135, -.36 + i * .09, .08, .018, "linen", dye(BURLAP, "linen", m.rng.uniform(.6, .9)), 10) if False else m.add(_ring(.140, .085, m.rng.uniform(.6, .9)), (-.36 + i * .09, 1.0, 1.75), rot_z(pi / 2))
    for s in (-1, 1): m.tube([(s * 1.35, 1.0, 1.75), (s * 1.5, 1.0, 1.75), (s * 1.5, 1.42 if s > 0 else .58, 1.75), (s * 1.78, 1.42 if s > 0 else .58, 1.75)], .020, 6, "iron", vary(m, .9))
    m.tube([(0, 1.12, 1.68), (0, H + .72, .62)], .017, 5, "linen", dye(BURLAP, "linen", .7), caps=False); m.tube([(0, H + .72, -.60), (0, 1.55, -.60)], .017, 5, "linen", dye(BURLAP, "linen", .7), caps=False); m.add(P.bucket(5, .30, .52, None), (0, .95, -.60))
    for sx in (-1, 1): m.beam((sx * .95, .02, -1.5), (sx * .95, .02, .6), .24, .26, tint=vary(m, .8), grime=.4); m.beam((-1.05, .10, -.45 + sx * 1.0), (1.05, .10, -.45 + sx * 1.0), .24, .24, tint=vary(m, .8), grime=.4)
    m.slab((0, .04, -.45), (1.7, .02, 1.8), "smooth", dye("#060505")); return m

def blower(seed=0):
    """The crank fan that sends air down the pipe: a drum on a stand, two cranks. The pipe leaves at (-.0, 1.45, -1.0) towards -z."""
    m = Mesh(seed + 3301)
    with m.push((0, 1.25, 0), rot_z(pi / 2)): m.lathe([(.0002, -.30), (.78, -.30), (.82, -.27), (.82, .27), (.78, .30), (.0002, .30)][::1], 22, "oak", vary(m, 1.05), grime=.15); [hoop(m, .825, y, .05, .006, "iron", None, 22) for y in (-.22, 0, .22)]; m.lathe([(.0002, .32), (.16, .32), (.16, .30)][::-1], 12, "iron", vary(m, .8)); m.lathe([(.16, -.30), (.16, -.33), (.0002, -.33)][::-1], 12, "iron", vary(m, .8))
    for i in range(12): a = i * tau / 12; [m.flat([(s * .302, 1.25 + math.cos(a) * .22, math.sin(a) * .22), (s * .302, 1.25 + math.cos(a + .28) * .22, math.sin(a + .28) * .22), (s * .302, 1.25 + math.cos(a + .28) * .62, math.sin(a + .28) * .62), (s * .302, 1.25 + math.cos(a) * .62, math.sin(a) * .62)], (s, 0, 0), "smooth", dye("#0b0908")) for s in (-1, 1)]
    for s in (-1, 1):
        m.beam((s * .42, 0, -.55), (s * .42, 1.32, 0), .11, .11, tint=vary(m, .85), grime=.25); m.beam((s * .42, 0, .55), (s * .42, 1.32, 0), .11, .11, tint=vary(m, .85), grime=.25); m.beam((s * .42, .08, -.75), (s * .42, .08, .75), .13, .12, tint=vary(m, .8), grime=.4)
        m.tube([(s * .3, 1.25, 0), (s * .66, 1.25, 0), (s * .66, 1.25 + s * .30, .10), (s * .95, 1.25 + s * .30, .10)], [.026, .026, .022, .022], 7, "iron", vary(m, .9)); m.tube([(s * .72, 1.25 + s * .30, .10), (s * .96, 1.25 + s * .30, .10)], .030, 8, "oak", vary(m, 1.3))
    m.beam((-.42, .5, .33), (.42, .5, .33), .09, .09, tint=vary(m, .85)); m.beam((-.42, .5, -.33), (.42, .5, -.33), .09, .09, tint=vary(m, .85))
    m.box((0, 1.72, -.72), (.42, .42, .75), "oak", vary(m, 1.0), None, .012, "z", .004, 1, .15); [m.lathe([(.225, -.02), (.235, 0), (.225, .02)], 4, "iron", tn(.8), (0, 1.72, z), rot_x(pi / 2) @ rot_y(pi / 4), False) for z in ()]
    m.lathe([(.21, 0), (.17, .16), (.17, .30)], 12, "iron", vary(m, .8), (0, 1.72, -1.08), rot_x(-pi / 2)); return m

def air_pipe(m, pts, r=.165):
    p = np.asarray(pts, float); run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); S = np.arange(0, run[-1] + .01, .3); q = np.stack([np.interp(S, run, p[:, i]) for i in range(3)], 1)
    for _ in range(3): q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    m.tube(q, r * (1 + .05 * np.cos(S * tau / .6)), 10, "linen", dye("#3e362b", "linen"), caps=False)
    for i in range(2, len(q) - 1, 4): d = unit(q[i + 1] - q[i]); m.lathe([(r + .012, -.02), (r + .024, 0), (r + .012, .02)], 12, "iron", vary(m, .8), q[i], _along(d))

def air_line():
    """From the blower (which stands at this mesh's origin) into the tunnel's roof."""
    m = Mesh(3311); air_pipe(m, [(0, 1.72, -1.35), (0, 1.80, -1.9), (.7, 2.9, -2.3), (2.1, 4.5, -2.6), (3.3, 4.98, -3.2), (3.68, 4.97, -3.8), (3.68, 4.96, -4.5)]); return m

def helmet_rack(seed=0, n=5):
    """'Helmets first': a peg rail under a small roof with iron hats and lamps."""
    m = Mesh(seed + 3321); w = 2.3
    for s in (-1, 1): m.beam((s * w / 2, -.1, 0), (s * w / 2, 2.15, 0), .11, .11, tint=vary(m, .85), rough=.01, grime=.3)
    m.bar((0, 1.62, .03), (w + .1, .20, .04), "oak", vary(m, 1.2), None, .008, "x", .004, 4); m.bar((0, 1.02, .03), (w + .1, .13, .035), "oak", vary(m, 1.15), None, .008, "x", .004, 4); m.bar((0, .30, .14), (w - .1, .04, .30), "oak", vary(m, 1.15), None, .008, "x", .004, 4)
    for i in range(6): m.bar((0, 2.26 - .055 * abs(i - 2.5) * 2 + .06, -.42 + i * .17), (w + .5, .025, .20), "oak", vary(m, .95, .3), rot_x(.33 if i > 2 else -.33), .005, "x", .006, 4, .3)
    for i in range(n):
        x = -w / 2 + .32 + i * (w - .64) / (n - 1); m.tube([(x, 1.62, .04), (x, 1.63, .14)], .012, 5, "oak", vary(m, 1.3))
        if i != 3: helmet(m, (x, 1.50, .17), rot_x(1.05) @ rot_y(m.rng.uniform(-.2, .2)))
    for i in range(3): x = -.75 + i * .75; m.tube([(x, 1.03, .05), (x, 1.04, .13)], .010, 5, "iron", tn(.8)); m.add(P.lantern(i, False, .26, dark=True), (x, 1.02, .13))
    for i, x in enumerate((-.7, -.2, .45)): helmet(m, (x, .33, .16), rot_y(i * 1.3)); 
    m.add(P.pick(3), (w / 2 + .12, 0, .16), rot_x(-.10) @ rot_z(-.10)); m.add(P.shovel(3), (-w / 2 - .14, 0, .16), rot_x(-.10) @ rot_z(.08)); return m

def helmet(m, at, rot=None, colour="#b8862f"):
    with m.push(at, rot): m.lathe([(.175, 0), (.172, .012), (.128, .022), (.126, .05), (.112, .10), (.072, .143), (.0002, .158)], 14, "paint", dye(colour, "paint", m.rng.uniform(.8, 1.1)), grime=.25); m.lathe([(.0002, .02), (.12, .03), (.172, .0)], 14, "leather", tn(.8)); m.tube([(0, .055, .130), (0, .115, .108), (0, .158, 0), (0, .115, -.108), (0, .055, -.130)], .010, 5, "iron", tn(.9), caps=False)

def portal(seed=0):
    """The way into the hill, seen from -x: wing walls of rubble, dressed jambs, a double timber lintel. Stands in the plane x=0, opening 9 m wide and 5.9 high, y=0 the road."""
    import grounds as G
    m = Mesh(seed + 3341); steps = [(4.50, 6.30, 8.15), (6.30, 7.75, 6.75), (7.75, 9.15, 5.05), (9.15, 10.6, 3.10)]
    for e in (-1, 1):                                             # wing walls going down in steps, each with its coping
        for i, (d0, d1, H) in enumerate(steps):
            m.slab((.36, (H - .4) / 2, e * ((d0 if i else 5.2) + d1 - .14) / 2), (.8, H + .4, d1 - (d0 if i else 5.2) + .06), "rubble", tn(.9), None, "y", .3, open=("+x", "-y"))
            D, TT = np.meshgrid(np.linspace(d0, d1, 4), np.linspace(0, 1, max(4, round(H / .75))), indexing="ij"); Y = -.4 + (H + .4) * TT; q = np.stack([0 * D.ravel(), Y.ravel(), e * D.ravel()], 1); X = -.10 - (noise3(q, .9, 5) * .05 + noise3(q, 2.6, 6) * .035).reshape(D.shape) - .34 * np.clip(1 - Y / 8.15, 0, 1) - .10 * i
            g = np.clip(1 - Y / 1.8, 0, 1) * .7 + .30 * np.clip(TT * 3 - 2, 0, 1) + .15; m.grid(np.stack([X, Y, e * D], 2), np.stack([D, -Y], 2), "rubble", tn(1.0), True, g, flip=e < 0)
            if i:                                                 # each step stands a hand's breadth before the last: its cheek
                m.grid(np.stack([np.stack([X[0], X[0] + .22]), np.stack([Y[0]] * 2), np.full((2, Y.shape[1]), e * (d0 + .004))], 2), np.stack([np.stack([X[0], X[0] + .22]), np.stack([-Y[0]] * 2)], 2), "rubble", tn(.9), False, np.stack([g[0]] * 2))
                if m.n[-1][:, 2].mean() * e > 0: _turn(m)
            n = 2; [m.box((.10 - .05 * i, H + .08, e * (d0 + (d1 - d0) / n * (j + .5) + .04)), (1.05 + .1 * i, .19, (d1 - d0) / n + .06 * j), "cut", vary(m, 1.0, .2), None, .035, "x", .014, 1, .55) for j in range(n)]
            low = steps[i + 1][2] if i < 3 else -.3; k = max(1, round((H - low) / .45)); [m.box((.10 - .05 * i - .02 * (j % 2), low + (H - low) / k * (j + .5) + (.17 if i < 3 else 0) * (1 - (j + .5) / k), e * (d1 - (.26 if j % 2 else .19))), (.98 + .1 * i, (H - low - (.17 if i < 3 else 0)) / k - .02, .52 if j % 2 else .38), "cut", vary(m, 1.02, .2), None, .035, None, .014, 1, .35) for j in range(k)]
        for i in range(13):                                       # jamb: long and short work, standing out like a pier
            w = 1.15 if i % 2 else .82; m.box((-.30 + .03 * (i % 2), .22 + i * .455, e * (4.50 + w / 2)), (.72, .435, w), "cut", vary(m, 1.05, .2), None, .035, "z", .012, 1, .35 if i > 2 else .6)
    # wall over the opening
    z = np.linspace(-4.7, 4.7, 19); t = np.linspace(0, 1, 5); Zg, TT = np.meshgrid(z, t, indexing="ij"); Y = 6.55 + 1.6 * TT; q = np.stack([0 * Y.ravel(), Y.ravel(), Zg.ravel()], 1); m.grid(np.stack([-.10 - noise3(q, .9, 5).reshape(Y.shape) * .05, Y, Zg], 2), np.stack([Zg, -Y], 2), "rubble", tn(1.0), True, .15 + .3 * TT, flip=False)
    if m.n[-1][:, 0].mean() > 0:
        _turn(m)
    for i in range(10): m.box((.12, 8.24, -4.95 + 1.1 * i), (.95, .17, 1.085), "cut", vary(m, 1.0, .2), None, .03, "x", .012, 1, .55)
    # timber: posts, knees, two lintels, a pent of boards over the sign
    for e in (-1, 1):
        m.beam((-.30, -.2, e * 4.40), (-.30, 5.86, e * 4.28), .46, .44, tint=vary(m, .85), rough=.03, step=.6, bevel=.06, grime=.25); m.beam((-.30, 4.55, e * 4.2), (-.30, 5.85, e * 2.95), .28, .26, tint=vary(m, .8), rough=.02, bevel=.04)
        m.box((-.34, .16, e * 4.42), (.78, .40, .80), "cut", vary(m, .95), None, .05, "x", .02, 1, .6)
        for y in (1.7, 3.6): m.slab((-.535, y, e * 4.36), (.02, .09, .52), "iron", tn(.8)); nails(m, [(-.55, y, e * 4.36 + q) for q in (-.17, .17)], .024, "x")
    m.beam((-.32, 6.12, -5.35), (-.32, 6.12, 5.35), .54, .50, tint=vary(m, .85), rough=.04, step=.8, bevel=.07); m.beam((-.24, 6.56, -5.0), (-.24, 6.56, 5.0), .42, .36, tint=vary(m, .8), rough=.03, step=.8, bevel=.05)
    for i in range(9): m.beam((.05, 7.62, -4.4 + 1.1 * i), (-1.25, 7.02, -4.4 + 1.1 * i), .10, .13, tint=vary(m, .8))
    for i in range(6): m.bar((-.02 - .235 * i, 7.74 - .108 * i, 0), (.275, .03, 9.7), "oak", vary(m, .85, .3), rot_z(.43), .006, "z", .012, 9, .35)
    m.bar((-.62, 6.33, 0), (.05, .92, 5.6), "oak", vary(m, 1.5), None, .015, "z", .006, 7, .2)                                                       # sign board; the game letters it
    for s in (-1, 1): m.slab((-.655, 6.33, s * 2.62), (.012, .92, .07), "iron", tn(.8))
    for e in (-1, 1):
        m.tube([(-.52, 4.35, e * 4.32), (-.72, 4.55, e * 4.32), (-1.02, 4.50, e * 4.32), (-1.02, 4.28, e * 4.32)], .018, 5, "iron", vary(m, .8)); m.add(P.lantern(3 + e, True, .46, power=.9), (-1.02, 4.27, e * 4.32))
    # stones that came down, and turf on the wall's head
    for i in range(18): e = 1 if i % 2 else -1; s = m.rng.uniform(.25, .75); m.stone((-.4 - m.rng.uniform(0, .5), s * .25, e * m.rng.uniform(5.6, 10.6)), (s * 1.2, s * .8, s), "rock", vary(m, .95, .25), rot_y(m.rng.uniform(0, 6)), 3, .22, .45, .45)
    return m


# --- the ant nest ------------------------------------------------------------------------------------------
RESIN = np.array([.52, .40, .27])
SOFT = [(-5.2, 1, 1.0, 2.1, 2.3), (-.6, -1, 1.1, 2.3, 2.5), (5.4, 1, .9, 2.0, 2.1)]                      # niches: x, side, height, radius, depth; the brood lies in them
HOLES = [(-2.3, 1, 1.7, .95, 3.4), (3.0, -1, 1.5, 1.0, 3.6), (-5.6, -1, 2.5, .75, 2.8)]                 # the ants' own runs, going off into the dark

def glow_cap(m, at, h, r, spots, lean=(0, 0)):
    """A mushroom that shines; spots collects where the light comes from."""
    at = np.asarray(at, float); top = at + [lean[0], h, lean[1]]; m.tube([at - [0, .03, 0], (at + top) / 2 + [lean[0] * .2, 0, lean[1] * .2], top], [r * .30, r * .20, r * .22], 4, "smooth", dye("#8fb5a4"), caps=False); m.lathe([(r, -.12 * r), (r * .94, .10 * r), (r * .62, .42 * r), (.0002, .58 * r)], 7, "glass_in", (.5, .5, .5), top); m.lathe([(.0002, .04 * r), (r, -.12 * r)], 7, "smooth", dye("#5e8f80"), top); spots.append([*(top + [0, r * .7, 0]), r])

def nest(part=0):
    """Sixteen metres of the ants' hall along x: part 0 opens out of the mine's broken end, part 1 closes in a dome."""
    m = Mesh(3500 + part); L = 16.0; nu, nv = 61, 47; u = np.linspace(-L / 2, L / 2, nu); a = np.linspace(-.10, pi + .10, nv); U, A = np.meshgrid(u, a, indexing="ij"); c, s = np.cos(A), np.sin(A); X = U + part * L; spots = []
    # one even hall: wider and higher than the mine, ribbed like something chewed and spat out
    wide = 5.15 + .55 * np.sin(X * .37 + .6); high = 6.9 + 1.5 * np.sin(X * .21 - .5) + .5 * np.sin(X * .8); Z = np.sign(c) * np.abs(c) ** .80 * wide; Y = np.sign(s) * np.abs(s) ** .85 * high
    q = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1); rib = np.abs(np.sin(X * 2.15 + 1.1 * noise3(q, .35, 5).reshape(U.shape) + .5 * A)); D = (fbm3(q, .45, 11).reshape(U.shape) * .75 + .16 * (rib ** .5 - .6) + .10 * noise3(q, 2.3, 12).reshape(U.shape)) * np.clip(np.abs(s) * 3 + .3, 0, 1)
    deep = np.zeros_like(U); sets = SOFT if part == 0 else [(x + 1.3, -e, y, r, d) for x, e, y, r, d in SOFT[:2]]; runs = HOLES if part == 0 else [(x - .5, -e, y, r, d) for x, e, y, r, d in HOLES[:2]]
    for x, e, y, r, d in sets: k = np.sqrt((U - x) ** 2 + ((Y - y) * 1.15) ** 2); deep += np.where(Z * e > 0, d * np.exp(-(k / r) ** 4), 0)
    hole = np.zeros_like(U); dim = np.zeros_like(U)
    for x, e, y, r, d in runs: k = np.sqrt((U - x) ** 2 + (Y - y) ** 2) + .10 * noise3(q, 1.8, 15).reshape(U.shape); w = np.where(Z * e > 1.0, 1 / (1 + (k / r) ** 7), 0); hole = np.maximum(hole, w); dim = np.maximum(dim, np.where(Z * e > 1.0, 1 / (1 + (k / (r * 1.45)) ** 6), 0)); lip = np.where(Z * e > 1.0, .30 * np.exp(-((k - r * 1.18) / .22) ** 2), 0); deep += d * w - lip
    P0 = np.stack([U, Y + s * D, Z + c * D + np.sign(c) * deep], 2)
    if part == 0:                                                  # grow out of the mine's own section
        M, _, _, _ = _section(np.full_like(U, -4.0), A, 0, (.95, .95), 8.0); k = np.clip((U + L / 2) / 1.5, 0, 1)[..., None]; k = k * k * (3 - 2 * k); P0 = np.concatenate([U[..., None], M[..., 1:] * (1 - k) + P0[..., 1:] * k], 2)
    else:
        k = np.clip((U - (L / 2 - 6.0)) / 6.0, 0, 1); g = np.sqrt(np.clip(1 - k ** 2.4, .0004, 1)); P0[..., 1] = P0[..., 1] * g + .03 * (1 - g); P0[..., 2] *= g
    tone = .85 + .45 * fbm3(q, .6, 21).reshape(U.shape) + .25 * (rib - .6); T = RESIN * np.sqrt(np.clip(tone, .2, 2))[..., None] * (1 - .82 * np.clip(np.maximum(hole * 1.5, dim), 0, 1))[..., None]; run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(Z[24]), np.diff(Y[24])))])
    m.grid(P0, np.stack([U, np.repeat(run[None], nu, 0)], 2) * .5, "leather", np.clip(T, 0, 1), True, .0)
    if (m.p[-1] * m.n[-1])[:, 1:].sum(1).mean() > 0:
        _turn(m)
    foot = lambda e: P0[:, 2 if e > 0 else -3, 2]                    # floor, from wall to wall
    t = np.linspace(0, 1, 19); zl, zr = foot(-1), foot(1); W = zl[:, None] * (1 - t) + zr[:, None] * t; Uf = np.repeat(u[:, None], 19, 1); f = np.stack([Uf.ravel() + part * L, 0 * W.ravel(), W.ravel()], 1); edge = np.minimum(t, 1 - t)[None] * (zr - zl)[:, None]; H = .09 + .05 * fbm3(f, .7, 31).reshape(W.shape) + .30 * np.clip(1 - edge / 1.1, 0, 1) ** 2; mine = np.clip((Uf + L / 2) / 2.5, 0, 1) if part == 0 else np.ones_like(Uf); pool = np.clip(fbm3(f, .33, 33).reshape(W.shape) * 2.4 - .25, 0, 1) * np.clip(edge - .8, 0, 1)
    lap = (Uf > L / 2 - .01) * (part == 0)                          # runs a little under the next piece's floor, so no light shows between
    m.grid(np.stack([Uf + .10 * lap, H - .012 * lap, W], 2), np.stack([Uf, W], 2), "gravel", np.clip(np.array(tn(.62)) * (1 - mine[..., None]) + np.array([.46, .36, .27]) * mine[..., None], 0, 1), True, pool, flip=True)
    def wall(x, y, e):                                             # a spot on the wall
        i = int(np.argmin(np.abs(u - x))); half = np.arange(nv // 2 + 1) if e > 0 else np.arange(nv - 1, nv // 2 - 1, -1); j = half[int(np.argmin(np.abs(P0[i, half, 1] - y)))]; return P0[i, j].copy()
    ground = lambda x, z: float(H[int(np.argmin(np.abs(u - x))), int(np.argmin(np.abs(W[int(np.argmin(np.abs(u - x)))] - z)))])
    # columns run together from drips, near the walls
    for x, z in ([(-3.4, -4.75), (.9, 4.8), (4.6, -4.7), (7.0, 4.8)] if part == 0 else [(-4.9, 4.7), (-2.6, -4.75), (1.2, 4.7)]):
        i = int(np.argmin(np.abs(u - x))); j = int(np.argmin(np.abs(P0[i, :, 2] - z * .74) + (P0[i, :, 1] < 3) * 9)); top = P0[i, j, 1] + .25; k = 13; yy = np.linspace(-.1, top, k); r = .22 + .55 * np.abs(np.linspace(-1, 1, k)) ** 3.2 + .05 * np.sin(yy * 3.1); path = np.stack([x + .22 * np.sin(yy * .9 + x), yy, z * (1 - .26 * np.clip(yy / top, 0, 1) ** 2.4) + .10 * np.sin(yy * 2.0)], 1); m.tube(path, r, 10, "leather", RESIN * m.rng.uniform(.85, 1.1), caps=False)
        for i in range(5): b = m.rng.uniform(0, tau); y0 = m.rng.uniform(.1, .8); m.tube([(x + math.cos(b) * .75, -.05, z + math.sin(b) * .75), (x + math.cos(b) * .35, y0 * .5, z + math.sin(b) * .35), (x + math.cos(b) * .18, y0 + .7, z + math.sin(b) * .18)], [.16, .12, .05], 6, "leather", RESIN * m.rng.uniform(.8, 1.05), caps=False)
    # webs of spittle from the roof
    for i in range(26):
        x = m.rng.uniform(-L / 2 + 1.5, L / 2 - (.5 if part == 0 else 4)); z = m.rng.uniform(-3.8, 3.8); i0 = int(np.argmin(np.abs(u - x))); half = P0[i0]; j = int(np.argmin(np.abs(half[:, 2] - z) + (half[:, 1] < 3) * 9)); y = half[j, 1]; d = m.rng.uniform(.3, 1.9); m.tube([(x, y + .05, z), (x + .02, y - d * .4, z), (x + .03, y - d * .85, z), (x + .03, y - d, z)], [.05, .018, .012, .028], 5, "leather", RESIN * 1.15, caps=False)
    # the brood: eggs heaped in the niches, a few broken
    for x, e, y, r, d in sets:
        laid = []
        for i in range(12):
            k = m.rng.uniform(.85, 1.2)
            if i < 8: ex = x + (i % 4 - 1.5) * .58 + m.rng.uniform(-.22, .22); zz = abs(wall(ex, .55, e)[2]); ez = e * max(4.5, min(zz - .35 - (i // 4) * .50 + m.rng.uniform(-.2, .2), 7.4)); g = ground(ex, ez) + .27 * k; laid.append((ex, g, ez))
            else: a_, b_ = laid[i - 8], laid[i - 4]; ex, ez = (a_[0] + b_[0]) / 2, (a_[2] + b_[2]) / 2; g = max(a_[1], b_[1]) + .40
            blob(m, (ex, g, ez), (.42 * k, .62 * k, .42 * k), "smooth", dye("#d8c9a2" if i % 5 else "#b9ad86", v=m.rng.uniform(.8, 1.1)), 6, 8, None, .05, rot=rot_y(m.rng.uniform(0, 6)) @ rot_x(m.rng.uniform(-.5, .5)))
        for i in range(5): ex = x + m.rng.uniform(-1.6, 1.6); ez = e * m.rng.uniform(4.3, 4.9); m.lathe([(.17, .26), (.21, .12), (.15, .02), (.0002, 0)][::-1], 8, "smooth", dye("#a99c78"), (ex, ground(ex, ez) + .02, ez), rot_x(m.rng.uniform(-.7, .7)) @ rot_z(m.rng.uniform(-.7, .7)))
    # glow-caps in crowds along the walls and on the columns' feet
    for x, e, n in ([(-6.6, -1, 6), (-3.2, 1, 8), (-1.6, -1, 5), (2.2, 1, 9), (4.4, -1, 8), (7.2, 1, 6)] if part == 0 else [(-6.8, -1, 8), (-3.6, 1, 7), (-.4, -1, 9), (1.6, 1, 6), (3.6, -1, 7)]):
        for i in range(n):
            ex = x + m.rng.normal(0, .55); zz = abs(wall(ex, .35, e)[2]); ez = e * max(4.0, min(zz - .15, 5.6) - abs(m.rng.normal(0, .45))); h = m.rng.uniform(.10, .42); glow_cap(m, (ex, ground(ex, ez), ez), h, h * m.rng.uniform(.32, .55), spots, (m.rng.uniform(-.05, .05), -e * m.rng.uniform(0, .08)))
        for i in range(4):                                          # and higher, out of the wall
            ex = x + m.rng.normal(0, .7); w_ = wall(ex, m.rng.uniform(1.2, 3.6), e); h = m.rng.uniform(.06, .16); glow_cap(m, w_ - [0, 0, e * .02], h, h * m.rng.uniform(.6, .9), spots, (0, -e * h * 1.1))
    # what the ants dragged in
    for i in range(16): x = m.rng.uniform(-L / 2 + 1, L / 2 - 3 * part - .5); e = 1 if i % 2 else -1; z = e * m.rng.uniform(3.6, 4.6); r = m.rng.uniform(.10, .34); m.stone((x, ground(x, z) + r * .15, z), (r * 1.4, r, r * 1.1), "rock", COAL * m.rng.uniform(.9, 1.5) if i % 3 else tn(.6), rot_y(m.rng.uniform(0, 6)), 2, .2, .5, .3)
    for i in range(5): x = m.rng.uniform(-L / 2 + 3, 4); z = (1 if i % 2 else -1) * m.rng.uniform(3.2, 4.2); y = ground(x, z); b = m.rng.uniform(0, 6); blob(m, (x, y + .06, z), (.62, .30, .44), "smooth", dye("#2b1712"), 6, 9, lambda D, P_: P_ * np.where(D[..., 1:2] < 0, [1, .1, 1], [1, 1, 1]), .06, rot=rot_y(b))      # cast shells
    if part == 0:                                                  # the mine's last timbers, bitten through
        pole(m, (-7.6, .0, 4.3), (-7.3, 3.1, 3.9), .18, vary(m, .7), segs=9, bow=.05); pole(m, (-7.4, .12, -3.9), (-3.9, .32, -3.2), .18, vary(m, .7), segs=9); pole(m, (-7.9, 5.6, -4.4), (-6.9, 3.2, -1.6), .19, vary(m, .66), segs=9); pole(m, (-7.0, .15, 2.2), (-6.4, .85, 4.6), .10, vary(m, .75), segs=7)
        for i in range(7): m.bar((m.rng.uniform(-7.4, -5.0), .12 + .05 * i, (1 if i % 2 else -1) * m.rng.uniform(2.7, 4.2)), (m.rng.uniform(1.2, 2.4), .05, .26), "boards", vary(m, .65), rot_y(m.rng.uniform(-.8, .8)) @ rot_z(m.rng.uniform(-.12, .12)), .01, "x", .012, 2, .3)
        heap(m, 1.4, .9, .8, "rock", tn(.7), 26, (.14, .42), at=(-6.6, .02, 4.2), seed=7, rings=6, segs=14); m.add(P.lantern(9, True, .42, False, power=2.0), (-5.7, .13, 2.9), rot_y(.7))
    m.spots = spots; return m

def _bake_nest(id_, part):
    """Lantern light is measured; the glow of the caps is added up from where they stand."""
    import estate_kit as K
    m = nest(part); q = Mesh(1)
    if part == 0: t = tunnel_seam_0(); q.lamps = []; m.lamps += [[l[0] - 12, *l[1:]] for l in t.lamps]; t.lamps = []; q.add(t, (-12, 0, 0)); q.add(_plug(-16.4)); o = nest(1); q.add(o, (16, 0, 0)); far = o.spots; dx = 16
    else: o = nest(0); m.lamps += [[l[0] - 16, *l[1:]] for l in o.lamps]; o.lamps = []; q.add(o, (-16, 0, 0)); q.add(_plug(-24.4)); far = o.spots; dx = -16
    S = np.array(m.spots + [[x + dx, y, z, r] for x, y, z, r in far]); was = K.write_raw
    def with_glow(name, p, n, uv, c, k, light, lod=True, meta=None):
        g = np.zeros(len(p))
        for x, y, z, r in S:
            d = np.array([x, y, z]) - p; d2 = (d * d).sum(1); way = (d * n).sum(1) / np.sqrt(d2 + 1e-6); g += (r / .12) ** 1.6 * np.clip(way * .75 + .25, 0, 1) / (d2 + .06) * np.clip(1 - d2 / 49, 0, 1)
        light[:, 2] = np.clip((.10 * g + .024) * np.clip(light[:, 0] * 1.35 + .10, 0, 1), 0, 1); light[:, 0] = 0; was(name, p, n, uv, c, k, light, lod, meta)
    K.write_raw = with_glow
    try: return m.save(id_, rays=110, bounces=1, reach=1.7, around=q, calm=.12)
    finally: K.write_raw = was


# --- Iron Sand village ---------------------------------------------------------------------------------------
RUST, OCHRE, SOOT = "#8a3f26", "#b98d42", "#2b2622"
SAND_IRON = np.array([.205, .20, .215])                     # tint of iron sand in the sand picture

def tusk(m, pts, r=.05, v=1.0): m.tube(pts, np.interp(np.linspace(0, 1, len(pts)), [0, .5, 1], [r, r * .8, r * .12]), 7, "smooth", dye(IVORY, v=v), grime=.15)
def streamer(m, at, L=.8, w=.12, colour=RUST, yaw=0.0, wave=.05):
    t = np.linspace(0, 1, 5); x = np.array([-w / 2, w / 2]); G = np.zeros((5, 2, 3)); G[..., 0] = x[None] * (1 - .35 * t[:, None]); G[..., 1] = -t[:, None] * L; G[..., 2] = (wave * np.sin(t * 5 + m.rng.uniform(0, 6)))[:, None] * t[:, None]
    with m.push(at, rot_y(yaw)): m.cloth(G, .006, "linen", dye(colour, "linen", m.rng.uniform(.8, 1.15)))

def boar_head(m, at, k=1.0, rot=None, tint="#5a4030", carved=True):
    """Looking along +z."""
    sk, t = ("oak", vary(m, .9)) if carved else ("smooth", dye(IVORY))
    with m.push(at, rot):
        blob(m, (0, 0, 0), (.52 * k, .56 * k, .60 * k), sk, t, 7, 11, None, .05); blob(m, (0, -.08 * k, .34 * k), (.30 * k, .27 * k, .46 * k), sk, t, 6, 10, None, .04); m.lathe([(.0002, .03 * k), (.10 * k, .03 * k), (.13 * k, 0), (.11 * k, -.05 * k)][::1], 10, sk, t * .9, (0, -.08 * k, .55 * k), rot_x(pi / 2)); [blob(m, (s * .045 * k, -.075 * k, .582 * k), .045 * k, "smooth", dye("#120d0a"), 4, 6) for s in (-1, 1)]
        for s in (-1, 1):
            m.lathe([(.0002, .26 * k), (.05 * k, .14 * k), (.075 * k, 0), (.0002, -.02 * k)][::-1], 7, sk, t, (s * .20 * k, .20 * k, -.02 * k), rot_z(-s * .55) @ rot_x(-.2)); blob(m, (s * .165 * k, .07 * k, .20 * k), .07 * k, "smooth", dye("#d9a03a" if carved else "#0d0a08"), 5, 7); m.tube([(s * .10 * k, .15 * k, .28 * k), (s * .19 * k, .155 * k, .22 * k), (s * .25 * k, .09 * k, .12 * k)], [.03 * k, .035 * k, .02 * k], 5, sk, t * .92)
            tusk(m, np.array([(s * .10, -.17, .42), (s * .20, -.14, .50), (s * .24, .02, .52), (s * .20, .16, .46)]) * k, .032 * k)
    return m

def totem(seed=0, H=4.4):
    """A carved, painted post: a boar on top, a face with tusks, bands that count the clan's winters."""
    m = Mesh(seed + 4001); r = .29; y = -.3; pr = [(r * 1.05, -.3), (r * 1.02, .25)]
    for b in (.55, 1.05, 2.42, 2.92, 3.42): pr += [(r, b - .10), (r * .86, b - .08), (r * .86, b + .04), (r, b + .06)]
    pr += [(r * .95, H - .55), (r * .80, H - .45), (.0002, H - .40)]; m.lathe(pr, 14, "oak", vary(m, .92), wobble=.02, grime=.2, hard=25)
    for i, (b, c) in enumerate(((.53, RUST), (1.03, OCHRE), (2.40, SOOT), (2.90, RUST), (3.40, OCHRE))): m.lathe([(r * .872, b - .075), (r * .876, b + .035)], 14, "paint", dye(c, "paint", m.rng.uniform(.8, 1.05)), grime=.25)
    # the face
    with m.push((0, 1.72, 0)):
        m.panel([(-.30, -.48), (.30, -.48), (.37, -.10), (.36, .36), (.20, .50), (-.20, .50), (-.36, .36), (-.37, -.10)], .16, "oak", vary(m, 1.05), (0, 0, .26)); m.beam((-.34, .20, .36), (0, .12, .40), .10, .09, tint=vary(m, .85)); m.beam((0, .12, .40), (.34, .20, .36), .10, .09, tint=vary(m, .85)); m.beam((0, .16, .37), (0, -.14, .42), .13, .11, tint=vary(m, .95))
        for s in (-1, 1): m.panel([(-.075, -.03), (.075, -.045), (.085, .04), (-.06, .045)], .02, "paint", dye(OCHRE, "paint"), (s * .17, .075, .345)); blob(m, (s * .17, .075, .36), .05, "smooth", dye("#15100c"), 4, 6); tusk(m, [(s * .15, -.30, .36), (s * .22, -.27, .45), (s * .23, -.10, .47), (s * .20, .0, .43)], .035); m.panel([(-.13, -.02), (.13, -.02), (.13, .02), (-.13, .02)], .012, "paint", dye(RUST, "paint"), (s * .24, -.05 - .0, .345), rot_z(s * .5))
        m.box((0, -.30, .345), (.30, .06, .03), "smooth", dye("#1a120d"), None, .01, "x")
    boar_head(m, (0, H - .16, .06), 1.25); 
    for s in (-1, 1): m.beam((s * .2, H - .75, 0), (s * .95, H - .62, 0), .10, .10, tint=vary(m, .9)); [streamer(m, (s * (.45 + .2 * i), H - .74 + .035 * i, .02), .6 + .25 * ((i + s) % 2), .13, (RUST, OCHRE, UNDYED)[i % 3]) for i in range(3)]
    for i in range(3): a = (i - 1) * .8; p0 = np.array([math.sin(a) * r * 1.02, 1.17, math.cos(a) * r * 1.02]); rope(m, [p0, p0 + [0, -.28, .02]], .008); m.lathe([(.0002, -.07), (.04, -.05), (.045, .02), (.0002, .06)], 7, "smooth", dye(IVORY), p0 + [0, -.33, .02])
    for i in range(7): a = m.rng.uniform(0, tau); m.stone((math.cos(a) * .42, .06, math.sin(a) * .42), (.36, .24, .28), "rock", vary(m, .95, .25), rot_y(a), 2, .16, .5, .4)
    return m

def palisade(seed=0, L=4.0):
    """Four metres of sharpened trunks along x, the outside towards +z."""
    m = Mesh(seed + 4021); n = 13
    for i in range(n):
        x = -L / 2 + L / n * (i + .5); h = 2.65 + m.rng.uniform(-.22, .28); r = L / n / 2 * m.rng.uniform(.92, 1.08); m.lathe([(r * 1.05, -.4), (r, 1.2), (r * .94, h - .34), (.02, h), (.0002, h)], 8, "bark" if m.rng.random() < .25 else "oak", vary(m, .85, .25), (x, 0, m.rng.uniform(-.03, .03)), rot_z(m.rng.uniform(-.018, .018)) @ rot_x(m.rng.uniform(-.02, .02)), wobble=.03, grime=.25)
    for y in (.75, 1.85): pole(m, (-L / 2 - .1, y, -.20), (L / 2 + .1, y + m.rng.uniform(-.05, .05), -.20), .075, vary(m, .8), segs=7)
    for x in (-L * .33, 0, L * .33):
        for y in (.75, 1.85): m.tube([(x - .05, y - .09, -.28), (x, y + .10, -.24), (x + .06, y + .02, .16), (x, y - .10, .17), (x - .05, y - .09, -.10)], .016, 5, "linen", dye(BURLAP, "linen"), caps=False)
    for i in range(5): x = m.rng.uniform(-L / 2, L / 2); m.stone((x, .03, .24 * (1 if i % 2 else -1)), (.34, .24, .28), "rock", vary(m, .95), rot_y(x), 2, .16, .5, .5)
    return m

def tribe_gate(seed=0, w=8.6, H=5.2):
    """Two great posts and a lintel hung with horn, iron and cloth; the road goes through along z. The front looks along +z."""
    m = Mesh(seed + 4041)
    for s in (-1, 1):
        x = s * w / 2; m.lathe([(.40, -.4), (.36, .3), (.33, 2.5), (.30, H - .3), (.24, H + .5), (.0002, H + .62)], 13, "oak", vary(m, .85), (x, 0, 0), rot_z(s * .03), wobble=.03, grime=.25)
        for b, c in ((1.0, RUST), (1.16, OCHRE), (3.6, RUST), (3.76, SOOT)): m.lathe([(.352 - b * .010, b - .06), (.354 - b * .010, b + .06)], 13, "paint", dye(c, "paint"), (x, 0, 0), rot_z(s * .03), grime=.3)
        for z in (-1, 1): pole(m, (x + s * .1, -.1, z * 1.35), (x + s * .02, 2.9, z * .28), .13, vary(m, .8), segs=8, grime=.3)
        for i in range(8): a = i * tau / 8; m.stone((x + math.cos(a) * .55, .08, math.sin(a) * .55), (.46, .34, .36), "rock", vary(m, .95, .25), rot_y(a), 2, .16, .5, .45)
        boar_head(m, (x + s * .02, 2.62, .44), 1.05, rot_y(s * -.12)); m.add(P.shield(3, RUST, "diamond"), (x * .985, 4.45, .33), rot_z(s * .02), .95)
        tusk(m, [(x + s * .2, H - .2, 0), (x + s * .95, H + .15, .1), (x + s * 1.35, H + .95, .12), (x + s * 1.2, H + 1.75, .1)], .15)
    m.tube([(-w / 2 - .75, H - .18, 0), (-w / 4, H - .05, 0), (0, H + .02, 0), (w / 4, H - .05, 0), (w / 2 + .75, H - .18, 0)], [.25, .27, .28, .27, .25], 11, "oak", vary(m, .82)); pole(m, (-w / 2, H - .95, .02), (w / 2, H - .95, .02), .11, vary(m, .85), segs=8, n=6)
    for s in (-1, 1): [m.tube([(s * w / 2 + .3 * math.cos(a + k * 2.1), H - .16 + .3 * math.sin(a + k * 2.1), -.34 + .0 * k + .34 * (1 - math.cos(a))) for a in np.linspace(0, tau, 9)], .022, 5, "linen", dye(BURLAP, "linen"), caps=False) for k in range(2)]
    # skull of a horned beast in the middle, iron rings and cloth
    with m.push((0, H + .02, .30)): horned_skull(m, 1.35)
    for i, x in enumerate(np.linspace(-w / 2 + .8, w / 2 - .8, 9)):
        if i == 4: continue
        if i % 2: G = np.array([[[x - .28, H - .92, .03], [x + .28, H - .92, .03]], [[x - .27, H - 1.5, .06], [x + .27, H - 1.5, .02]], [[x - .25, H - 2.0, .02], [x + .25, H - 2.0, .07]], [[x - .02, H - 2.25, .04], [x + .02, H - 2.25, .04]]]); m.cloth(G, .008, "linen", dye((RUST, OCHRE)[i // 2 % 2], "linen", m.rng.uniform(.8, 1.1)), grime=.15); m.panel([(0, -.15), (.11, 0), (0, .15), (-.11, 0)], .008, "paint", dye(CREAM, "paint"), (x, H - 1.42, .075))
        else: chain(m, (x, H - .98, .04), (x, H - 1.45, .04), .02); a = np.linspace(0, tau, 13); m.tube(np.stack([x + np.cos(a) * .11, H - 1.56 + np.sin(a) * .11, 0 * a + .04], 1), .017, 5, "iron", tn(.9), caps=False)
    return m

def horned_skull(m, k=1.0):
    """Bleached, its brow at the origin, looking along +z."""
    t = dye(IVORY); blob(m, (0, 0, 0), (.46 * k, .40 * k, .46 * k), "smooth", t, 7, 11, None, .05); blob(m, (0, -.22 * k, .20 * k), (.30 * k, .46 * k, .32 * k), "smooth", t, 7, 10, None, .05); blob(m, (0, -.44 * k, .27 * k), (.24 * k, .16 * k, .24 * k), "smooth", t * .97, 5, 8)
    for s in (-1, 1):
        blob(m, (s * .135 * k, -.02 * k, .19 * k), (.12 * k, .11 * k, .10 * k), "smooth", dye("#1b130e"), 5, 7); blob(m, (s * .05 * k, -.36 * k, .345 * k), (.05 * k, .11 * k, .05 * k), "smooth", dye("#1b130e"), 4, 6); tusk(m, np.array([(s * .18, .10, -.02), (s * .55, .20, -.02), (s * .86, .46, .06), (s * .88, .86, .16)]) * k, .085 * k)
        [m.box((s * (.03 + .045 * i) * k, -.52 * k, (.36 - .035 * i) * k), (.035 * k, .06 * k, .03 * k), "smooth", t, None, .006) for i in range(2)]
    return m

def skull_post(seed=0):
    m = Mesh(seed + 4061); pole(m, (0, -.2, 0), (.04, 2.35, 0), .09, vary(m, .85), segs=8, grime=.3); pole(m, (-.62, 1.88, .02), (.66, 1.92, .02), .05, vary(m, .9), segs=6, n=2)
    with m.push((0, 2.38, .10)): horned_skull(m, .85)
    for i, x in enumerate((-.52, -.34, .34, .52)): streamer(m, (x, 1.86, .04), .55 + .2 * (i % 2), .11, (RUST, UNDYED, OCHRE, RUST)[i])
    lash(m, (0, 1.9, .02), .095, .12, (0, 1, 0)); [m.stone((math.cos(a) * .22, .04, math.sin(a) * .22), (.26, .2, .22), "rock", vary(m, .95), rot_y(a), 2, .16, .5, .4) for a in np.arange(5) * tau / 5]; return m

def hide(m, w, h, colour="#8a6a48", torn=True, seed=0):
    """A stretched hide in the x-y plane, middle at the origin, laced to nothing yet."""
    a = np.linspace(0, tau, 21)[:-1]; r = .80 + .42 * np.abs(np.sin(2 * a)) ** 2.6 + .05 * np.sin(a * 7 + seed * 2) + .10 * np.maximum(0, np.sin(a)) ** 8; out = np.stack([np.cos(a) * w / 2 * r, np.sin(a) * h / 2 * r], 1); R = np.linspace(0, 1, 5); P0 = np.zeros((5, 21, 3)); P0[..., :2] = np.concatenate([out, out[:1]])[None] * R[:, None, None]; P0[..., 2] = .03 * noise3(np.concatenate([P0[..., :2].reshape(-1, 2), np.zeros((105, 1))], 1), 2.2, seed).reshape(5, 21) * (1 - R[:, None])
    v = 1 - .35 * R[:, None] ** 3 + .22 * noise3(np.concatenate([P0[..., :2].reshape(-1, 2), np.zeros((105, 1))], 1), 1.6, seed + 4).reshape(5, 21); T = dye(colour, "leather")[None, None] * np.sqrt(np.clip(v, .3, 1.5))[..., None]; UV = P0[..., :2] * 1.0
    for s in (1, -1): m.grid(P0 + [0, 0, s * .004], UV, "leather", np.clip(T, 0, 1), True, .08, flip=s < 0)
    if m.n[-2][:, 2].mean() < 0:
        for k in (-1, -2):
            for arr in (m.p, m.n, m.uv, m.c, m.k): z = arr[k]; arr[k] = z.reshape((-1, 3) + z.shape[1:])[:, ::-1].reshape(z.shape)
            m.n[k] = -m.n[k]
    return out

def hide_rack(seed=0, n=2):
    """Frames of poles with hides laced in to cure, a scraper and a tub by them."""
    m = Mesh(seed + 4081)
    for j in range(n):
        x0 = (j - (n - 1) / 2) * 1.95
        with m.push((x0, 0, 0), rot_x(-.10)):
            for s in (-1, 1): pole(m, (s * .84, -.1, 0), (s * .84, 2.3 + .1 * s, 0), .048, vary(m, .95), segs=7, grime=.25)
            for y in (.32, 2.12): pole(m, (-1.0, y, .03), (1.0, y, .03), .042, vary(m, .95), segs=7, n=3)
            with m.push((0, 1.22, .02)):
                out = hide(m, 1.16, 1.36, ("#97744e", "#6e4a30", "#b09468")[(j + seed) % 3], seed=seed * 3 + j)
                for i in range(0, 20, 2): p_ = out[i]; q = np.array([np.clip(p_[0] * 3, -.82, .82), np.clip(p_[1] * 3, -.88, .88)]); m.tube([(p_[0] * .95, p_[1] * .95, .008), (q[0], q[1], .02)], .006, 4, "linen", dye(BURLAP, "linen"), caps=False)
        pole(m, (x0 - .7, -.05, -.95), (x0 - .82, 1.7, -.18), .036, vary(m, .9), segs=6, n=2)
    m.add(P.bucket(seed, .15, .27), (n * .98 + .12, 0, .35)); m.tube([(n * .98 - .15, .0, .5), (n * .98 - .05, .03, .15)], .018, 6, "smooth", dye(IVORY)); return m

def meat_rack(seed=0):
    """Meat and fish drying in the wind, over a low smoky fire."""
    m = Mesh(seed + 4101); L = 3.0
    for s in (-1, 1): pole(m, (s * L / 2, -.1, -.5), (s * L / 2 * .97, 2.0, .06), .052, vary(m, .9), segs=7, grime=.3); pole(m, (s * L / 2, -.1, .5), (s * L / 2 * .97, 2.0, -.06), .052, vary(m, .9), segs=7, grime=.3); lash(m, (s * L / 2 * .97, 1.86, 0), .075, .14, (0, 1, 0))
    for y, z in ((1.94, 0), (1.45, .17), (1.45, -.17)): pole(m, (-L / 2 - .2, y, z), (L / 2 + .2, y, z), .032, vary(m, 1.0), segs=6, n=4)
    for y, z in ((1.92, 0), (1.43, .17), (1.43, -.17)):
        for i in range(8):
            x = -L / 2 + .2 + i * (L - .4) / 7 + m.rng.uniform(-.05, .05); h = m.rng.uniform(.26, .42)
            if (i + int(y * 10)) % 4 == 0: m.add(P.fish(i, .34), (x, y - .02, z), rot_z(-pi / 2)) if False else blob(m, (x, y - h / 2, z), (.10, h, .035), "smooth", dye("#8f8a7c"), 5, 7)
            else: c = dye(("#6e2f22", "#5a241b", "#7d4030")[i % 3], v=m.rng.uniform(.8, 1.1)); w = m.rng.uniform(.10, .16); t = np.linspace(0, 1, 4); G = np.stack([np.stack([x - w / 2 * (1 - .3 * t), y + .02 - h * t, z + .02 * np.sin(t * 4 + i)], 1), np.stack([x + w / 2 * (1 - .2 * t), y + .02 - h * t * .94, z - .02 * np.sin(t * 3 + i)], 1)], 1); m.cloth(G, .022, "smooth", c)
    for i in range(9): a = i * tau / 9; m.stone((math.cos(a) * .52, .05, math.sin(a) * .36), (.24, .2, .2), "rock", vary(m, .55, .3), rot_y(a), 2, .16, .5, .2)
    m.slab((0, .03, 0), (.7, .015, .42), "ember", tn(), open=("-y",)); [pole(m, (m.rng.uniform(-.35, .35), .06, -.2), (m.rng.uniform(-.35, .35), .10, .22), .04, tn(.18), "bark", 6, n=2) for _ in range(4)]; m.lamp((0, .3, 0), .5); return m

def smelter(seed=0):
    """A clay stack for smelting iron sand, belted with timber, twin bellows behind, slag running out in front (+z)."""
    m = Mesh(seed + 4121); prof = [(.98, -.1), (.92, .3), (.80, 1.0), (.66, 1.7), (.55, 2.15), (.50, 2.3), (.40, 2.32), (.36, 2.1), (.0002, 1.9)]; q = len(m.p); m.lathe(prof, 18, "mud", tn(1.9) * [1.03, 1.0, .92], wobble=.05, grime=.30)
    c = np.concatenate([m.c[-1]]); 
    for i in range(q, len(m.p)):                                    # soot climbs to the lip, clay burnt red round the hearth
        y = m.p[i][:, 1]; m.c[i][:, :3] *= (1 - .62 * np.clip((y - 1.5) / .8, 0, 1))[:, None]; near = np.exp(-(np.hypot(m.p[i][:, 0], y - .3) / .55) ** 2) * (m.p[i][:, 2] > 0); m.c[i][:, :3] = m.c[i][:, :3] * (1 - near[:, None] * .55) + np.array([.33, .20, .14]) * near[:, None] * .55
    for y, r in ((.62, .885), (1.38, .745)):
        for k in range(9): a, b = k * tau / 9, (k + 1) * tau / 9; m.beam((math.cos(a) * r, y, math.sin(a) * r), (math.cos(b) * r, y, math.sin(b) * r), .05, .12, tint=vary(m, .75), bevel=.01, step=2)
    with m.push((0, 0, .82)):                                       # hearth mouth
        a = np.linspace(0, pi, 9); m.flat([(math.cos(t) * .24, .10 + math.sin(t) * .36, .13) for t in a], (0, 0, 1), "ember", tn()); [m.stone((math.cos(t) * .31, .10 + math.sin(t) * .43, .13), (.17, .15, .22), "rock", vary(m, .6), rot_z(t), 2, .1, .7, .1) for t in np.linspace(0, pi, 7)]
        t = np.linspace(0, 1, 7); w = .16 + .10 * np.sin(t * 4); x = .10 * np.sin(t * 5); G = np.stack([np.stack([x - w, .02 + 0 * t, .12 + t * 1.15], 1), np.stack([x, .075 - .03 * t, .12 + t * 1.15], 1), np.stack([x + w, .02 + 0 * t, .12 + t * 1.15], 1)], 1); m.grid(G, G[..., [0, 2]], "rock", tn(.20), True); m.grid(G * [.45, 1, .55] + [0, .012, .06], G[..., [0, 2]], "ember", tn(), True)
        if m.n[-1][:, 1].mean() < 0:
            for k in (-1, -2):
                for arr in (m.p, m.n, m.uv, m.c, m.k): z = arr[k]; arr[k] = z.reshape((-1, 3) + z.shape[1:])[:, ::-1].reshape(z.shape)
                m.n[k] = -m.n[k]
    m.lamp((0, .45, 1.35), 1.6)
    for s in (-1, 1): m.add(P.bellows(seed + s, 1.15), (s * .42, .55, -1.55), rot_y(s * -.16)); [m.beam((s * .42 + d, 0, z), (s * .42 + d, .55, z), .08, .08, tint=vary(m, .8), grime=.3) for d in (-.22, .22) for z in (-1.9, -1.3)]
    m.beam((-.9, 1.62, -1.75), (.9, 1.62, -1.75), .08, .08, tint=vary(m, .9)); [m.beam((s * .85, 0, -1.75), (s * .85, 1.7, -1.75), .10, .10, tint=vary(m, .8), grime=.3) for s in (-1, 1)]; [rope(m, [(s * .42, 1.6, -1.75), (s * .42, .95, -1.8)], .012) for s in (-1, 1)]
    m.add(P.tongs(2, .9), (1.02, .05, .7), rot_z(-.25) @ rot_x(-.1)); m.add(P.shovel(5), (-1.12, .0, .45), rot_z(.12)); return m

def iron_sand(seed=0): return heap(Mesh(seed + 4141), 1.5, 1.25, .85, "sand", SAND_IRON, 0, seed=seed + 3, rings=9, segs=24)
def ingots(seed=0):
    """Bars and blooms from the smelter, stacked on sleepers."""
    m = Mesh(seed + 4145); [m.beam((x, .05, -.35), (x, .05, .35), .10, .10, tint=vary(m, .8), grime=.4) for x in (-.4, .4)]
    for r in range(4):
        for i in range(5 - r): 
            if r % 2 == 0: m.box(((i - (4 - r) / 2) * .19, .135 + r * .085, 0), (.15, .078, .66), "iron", vary(m, .85), rot_y(m.rng.uniform(-.04, .04)), .014, "z", .004)
            else: m.box((0, .135 + r * .085, (i - (4 - r) / 2) * .17), (.70, .078, .13), "iron", vary(m, .85), rot_y(m.rng.uniform(-.04, .04)), .014, "x", .004)
    for i in range(4): m.stone((.75 + .10 * (i % 2), .10, -.25 + i * .19), (.28, .20, .26), "iron", vary(m, .55), rot_y(i), 2, .3, .4, .2)
    return m

def sluice(seed=0, L=4.2):
    """A stepped wooden race in which water parts the black iron sand from the pale."""
    m = Mesh(seed + 4161); a = np.array([-L / 2, 1.05, 0]); b = np.array([L / 2, .42, 0]); d = unit(b - a); up = np.array([-d[1], d[0], 0]); R = np.column_stack([d, up, np.cross(d, up)])
    m.box((a + b) / 2, (L, .045, .62), "oak", vary(m, .9), R, .008, "x", .006, 5, .4); [m.box((a + b) / 2 + up * .13 + np.array([0, 0, s * .33]), (L, .28, .045), "oak", vary(m, .95), R, .008, "x", .006, 5, .3) for s in (-1, 1)]
    for i in range(6): c = a + (b - a) * (i + .6) / 6.4; m.box(c + up * .06, (.035, .08, .60), "oak", vary(m, .8), R, .006, "z"); m.grid(np.stack([np.stack([c - d * (.30 * t) + up * (.028 + .055 * (1 - t) ** 2) + np.array([0, 0, z]) for z in (-.30, 0, .30)]) for t in np.linspace(0, 1, 4)]), np.stack([np.stack([[t * .3, z] for z in (-.3, 0, .3)]) for t in np.linspace(0, 1, 4)]), "sand", SAND_IRON, True, flip=False)
    m.slab((a + b) / 2 + up * .075, (L - .05, .006, .58), "glass_out", (.5, .5, .5), R) if False else None
    for x in (-L / 2 + .3, 0, L / 2 - .3): y = float(np.interp(x, [-L / 2, L / 2], [1.05, .42])); [pole(m, (x, -.05, s * .55), (x, y + .26, s * .30), .045, vary(m, .85), segs=6, n=2, grime=.3) for s in (-1, 1)]; pole(m, (x, y - .06, -.46), (x, y - .06, .46), .04, vary(m, .85), segs=6, n=2)
    m.add(P.washtub(seed, "water"), (L / 2 + .42, 0, 0)); m.add(P.basket(3, .25, .22, None, True), (-L / 2 - .1, 0, .75)); heap(m, .7, .55, .34, "sand", tn(.9), 0, at=(-L / 2 + .2, 0, -.95), seed=2, rings=6, segs=14); heap(m, .5, .42, .26, "sand", SAND_IRON, 0, at=(L / 2 - .5, 0, .95), seed=4, rings=6, segs=14); return m

def war_drum(seed=0, r=.78, h=.95):
    """A hollowed trunk with a laced hide, tilted on a cradle, its sticks beside it. Struck to call the tribe to eat, mostly."""
    m = Mesh(seed + 4181)
    with m.push((0, 1.05, 0), rot_x(.62)):
        m.lathe([(r * .80, -h / 2), (r * .97, -h * .2), (r * 1.02, h * .1), (r, h / 2)], 20, "oak", vary(m, .95), grime=.15); m.lathe([(r * 1.03, h / 2 - .10), (r * 1.045, h / 2 + .005), (r * .97, h / 2 + .03), (r * .5, h / 2 + .02), (.0002, h / 2 + .02)], 20, "leather", dye("#c0a274", "leather")); disc(m, h / 2 + .026, r * .30, "paint", dye(RUST, "paint"), 14); m.lathe([(.0002, -h / 2 + .02), (r * .8, -h / 2)], 20, "oak", tn(.4)); m.lathe([(r * 1.05, h / 2 - .115), (r * 1.075, h / 2 - .09), (r * 1.05, h / 2 - .06)], 20, "linen", dye(BURLAP, "linen"))
        for i in range(16): a, b = i * tau / 16, (i + (1 if i % 2 else -1) * .5) * tau / 16; m.tube([(math.cos(a) * r * 1.045, h / 2 - .09, math.sin(a) * r * 1.045), (math.cos(b) * r * 1.0, -h * .22, math.sin(b) * r * 1.0)], .008, 4, "linen", dye(BURLAP, "linen"), caps=False)
        for y, c in ((.05, RUST), (-.12, OCHRE)): m.lathe([(r * 1.022 - abs(y) * .05, y - .04), (r * 1.026 - abs(y) * .05, y + .04)], 20, "paint", dye(c, "paint"), grime=.2)
    for s in (-1, 1): m.beam((s * .62, 0, -.75), (s * .62, 1.0, .10), .13, .13, tint=vary(m, .85), grime=.25); m.beam((s * .62, 0, .72), (s * .62, .95, .0), .13, .13, tint=vary(m, .85), grime=.25)
    m.beam((-.72, .42, -.42), (.72, .42, -.42), .11, .11, tint=vary(m, .85)); m.beam((-.72, .55, .40), (.72, .55, .40), .11, .11, tint=vary(m, .85))
    for s in (-1, 1): m.tube([(1.05, .0, .1 * s), (.80, .95, .2 * s)], .020, 6, "oak", vary(m, 1.3)); blob(m, (.79, .99, .2 * s), .13, "leather", dye("#8a5a38", "leather"), 5, 8)
    return m

def cook_fire(seed=0):
    """The tribe's kettle over a ring of stones; a spit beside it, stools of sawn log round about."""
    m = Mesh(seed + 4201)
    for i in range(13): a = i * tau / 13; m.stone((math.cos(a) * .92, .10, math.sin(a) * .92), (.44, .32, .34), "rock", vary(m, .75, .3), rot_y(-a), 3, .16, .55, .25)
    disc(m, .03, .85, "soil", tn(.25), 16); m.add(P.fire(seed + 3, 1.15, 3.2, 5), (0, .02, 0)); 
    for i in range(3): a = i * tau / 3 + .3; pole(m, (math.cos(a) * 1.35, -.05, math.sin(a) * 1.35), (math.cos(a) * -.10, 2.75, math.sin(a) * -.10), .055, vary(m, .8), segs=7, grime=.2)
    lash(m, (0, 2.52, 0), .12, .16, (0, 1, 0)); chain(m, (0, 2.48, 0), (0, 1.62, 0), .026)
    m.lathe([(.0002, .72), (.26, .74), (.44, .88), (.50, 1.10), (.46, 1.32), (.42, 1.40), (.48, 1.44), (.46, 1.47), (.39, 1.42), (.42, 1.25), (.0002, 1.22)], 18, "iron", tn(.45), grime=.2); disc(m, 1.33, .41, "smooth", dye("#6e4526"), 14); [blob(m, (m.rng.uniform(-.25, .25), 1.335, m.rng.uniform(-.25, .25)), .09, "smooth", dye(c), 4, 7) for c in ("#a5662c", "#7e8a3c", "#8a4a2c", "#c4a25a", "#a5662c", "#7e8a3c")]
    a = np.linspace(0, pi, 9); m.tube(np.stack([np.cos(a) * .47, 1.42 + np.sin(a) * .28, 0 * a], 1), .014, 5, "iron", tn(.6), caps=False); m.tube([(.28, 1.36, .1), (.55, 1.95, .2)], .016, 6, "oak", vary(m, 1.2))
    for i, a in enumerate((.9, 1.8, 2.7, 3.9, 5.0)): r = m.rng.uniform(.20, .26); m.lathe([(r * 1.04, 0), (r, .1), (r * .98, .42)], 11, "bark", vary(m, .9), (math.cos(a) * 2.35, 0, math.sin(a) * 2.35), grime=.3); disc(m, .42, r * .98, "smooth", dye("#a5865d"), 11, (math.cos(a) * 2.35, 0, math.sin(a) * 2.35))
    return m

def log_seat(seed=0, L=2.6): 
    m = Mesh(seed + 4221); r = .23; m.tube([(-L / 2, .30, 0), (0, .29, .03), (L / 2, .30, 0)], [r, r * 1.05, r * .96], 12, "bark", vary(m, .9), grime=.2); [m.lathe([(r * 1.0, 0), (.0002, .002)][::1], 12, "smooth", dye("#a5865d"), (s * L / 2, .30, 0), rot_z(-s * pi / 2)) for s in (-1, 1)]; m.box((0, .505, 0), (L * .94, .03, .30), "oak", vary(m, 1.5), None, .01, "x", .006, 4); [m.stone((s * L * .33, .06, 0), (.30, .22, .46), "rock", vary(m, .9), None, 2, .14, .6, .4) for s in (-1, 1)]; return m

def iron_weights(seed=0):
    """What the tribe does before breakfast: a squat stand with a stone-wheeled bar, a bench, a press log, round stones in a row by size."""
    m = Mesh(seed + 4241)
    def bar_(y, z, n=2, r=.40, L=2.35):
        m.tube([(-L / 2, y, z), (L / 2, y, z)], .025, 8, "iron", tn(1.1))
        for s in (-1, 1):
            for k in range(n): m.lathe([(.0002, -.075), (r * .93, -.075), (r, -.04), (r, .04), (r * .93, .075), (.0002, .075)][::1], 16, "rock", vary(m, 1.15, .2), (s * (.72 + k * .19), y, z), rot_z(pi / 2), wobble=.02)
            m.lathe([(.04, -.02), (.05, 0), (.04, .02)], 8, "iron", tn(.8), (s * (.72 + n * .19 - .06), y, z), rot_z(pi / 2))
    for s in (-1, 1): m.beam((s * .55, -.1, -1.2), (s * .55, 1.62, -1.2), .15, .15, tint=vary(m, .85), rough=.01, grime=.25); m.beam((s * .55, .05, -1.75), (s * .55, .05, -.55), .14, .12, tint=vary(m, .8), grime=.4); m.beam((s * .55, .08, -1.68), (s * .55, .9, -1.24), .10, .10, tint=vary(m, .85)); m.tube([(s * .55, 1.42, -1.13), (s * .55, 1.42, -.98), (s * .55, 1.56, -.95)], .024, 6, "iron", tn(.8))
    m.beam((-.55, 1.15, -1.22), (.55, 1.15, -1.22), .11, .11, tint=vary(m, .85)); bar_(1.47, -1.03, 2, .42)
    m.box((-2.2, .46, .1), (.42, .09, 1.75), "oak", vary(m, 1.2), None, .02, "z", .006, 3); [m.box((-2.2, .21, z), (.36, .42, .12), "oak", vary(m, .85), None, .02, "y", grime=.3) for z in (-.55, .75)]; [m.beam((-2.2 + s * .42, 0, -.72), (-2.2 + s * .42, 1.08, -.72), .11, .11, tint=vary(m, .85), grime=.3) for s in (-1, 1)]; [m.tube([(-2.2 + s * .42, .98, -.66), (-2.2 + s * .42, .98, -.54), (-2.2 + s * .42, 1.08, -.52)], .02, 5, "iron", tn(.8)) for s in (-1, 1)]
    with m.push((-2.2, 0, 0)): bar_(1.02, -.58, 1, .33, 1.95)
    for i in range(5): r = .16 + .055 * i; blob(m, (1.75 + i * (.45 + .06 * i), r * .93, .95), (2 * r, 1.88 * r, 2 * r), "rock", vary(m, 1.15, .2), 8, 12, None, .05)
    m.tube([(1.5, .22, -.25), (2.6, .23, -.2), (3.7, .22, -.25)], [.20, .215, .20], 11, "bark", vary(m, .9)); [m.lathe([(.2, 0), (.0002, .003)], 11, "smooth", dye("#a5865d"), (x, .22, -.25), rot_z(-s * pi / 2)) for x, s in ((1.5, -1), (3.7, 1))]; [m.tube([(x, .42, -.33), (x, .50, -.23), (x, .42, -.13)], .018, 5, "iron", tn(.9), caps=False) for x in (2.25, 2.95)]
    m.add(P.barrel(4, .62, .24, True, "flour") if False else P.sack(3, .4, .2, "open"), (.95, 0, -.4)); return m

def pull_bar(seed=0):
    """A frame of trunks to hang and climb on, ropes and rings from it."""
    m = Mesh(seed + 4261); H = 3.1; L = 3.6
    for s in (-1, 1): pole(m, (s * L / 2, -.2, 0), (s * L / 2, H, 0), .14, vary(m, .85), segs=9, grime=.25); pole(m, (s * L / 2, 0, -.85), (s * L / 2, 1.8, -.06), .075, vary(m, .85), segs=7, n=2); pole(m, (s * L / 2, 0, .85), (s * L / 2, 1.8, .06), .075, vary(m, .85), segs=7, n=2); lash(m, (s * L / 2, H - .13, .0), .16, .16, (0, 1, 0))
    pole(m, (-L / 2 - .3, H - .10, .0), (L / 2 + .3, H - .10, .0), .115, vary(m, .95), segs=9); m.tube([(-L / 2, 2.35, .12), (-.2, 2.35, .12)], .035, 8, "iron", tn(1.0))
    for x in (.35, .85): rope(m, [(x, H - .1, 0), (x, 1.95, .01)], .015); a = np.linspace(0, tau, 13); m.tube(np.stack([x + np.cos(a) * .12, 1.83 + np.sin(a) * .12, 0 * a + .01], 1), .018, 6, "oak", vary(m, 1.3), caps=False)
    m.tube([(1.45, H - .15, 0), (1.46, 1.5, .02), (1.44, .25, .0)], .024, 7, "linen", dye(BURLAP, "linen")); [blob(m, (1.45, y, .01), .085, "linen", dye(BURLAP, "linen"), 5, 7) for y in (.45, 1.1, 1.75)]; return m

def canopy(seed=0, w=3.6, d=2.8, h=2.5, colour="#a08a62"):
    """A patched hide-and-cloth awning on four poles, sagging, with goods beneath."""
    m = Mesh(seed + 4281)
    for sx in (-1, 1):
        for sz in (-1, 1): y = h + (.35 if sz < 0 else -.15); pole(m, (sx * w / 2, -.1, sz * d / 2), (sx * w / 2, y + .12, sz * d / 2), .055, vary(m, .95), segs=7, grime=.25); rope(m, [(sx * w / 2, y, sz * d / 2), (sx * (w / 2 + .55), .02, sz * (d / 2 + .75))], .010); m.tube([(sx * (w / 2 + .5), .16, sz * (d / 2 + .68)), (sx * (w / 2 + .62), -.05, sz * (d / 2 + .8))], .022, 5, "oak", vary(m, 1.0))
    u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-1, 1, 9), indexing="ij"); Y = h + .10 - .25 * v - .30 * (1 - u ** 2) * (1 - .5 * v ** 2) + .03 * np.sin(u * 9 + v * 4); G = np.stack([u * (w / 2 + .14), Y, v * (d / 2 + .14)], 2); q = np.floor((u + 1) * 1.6) + 4 * np.floor((v + 1) * 1.1); C = [dye(c, "linen") for c in (colour, "#8a6f4a", "#b49b70", RUST, "#97804f")]; T = np.array(C)[(q.astype(int) * 3 + seed) % 5]; m.cloth(G[::1], .010, "linen", T, 1.0, .1)
    m.add(P.crate(seed), (-w * .28, 0, -d * .25), rot_y(.2)); m.add(P.basket(seed + 1, .24, .24, "apples", False), (-w * .05, 0, -d * .28)); m.add(P.sack(seed + 2), (w * .14, 0, -d * .3)); m.add(P.sack(seed + 5, state="slumped"), (w * .30, 0, -d * .22)); m.add(P.jug(seed), (-w * .28, .43, -d * .22)); 
    for i, (x, r) in enumerate(((.38, .20), (.22, .16))): m.lathe([(.0002, 0), (r * .6, .01), (r, r * .9), (r * .92, r * 1.6), (r * .55, r * 2.1), (r * .62, r * 2.3), (r * .5, r * 2.28), (.0002, r * 1.7)], 14, "clay", vary(m, 1.1), (w * x, 0, d * .12 + .1 * i), grime=.2)
    return m

def tribe_loom(seed=0):
    """An upright loom with a half-made blanket in the tribe's colours; yarn by it."""
    m = Mesh(seed + 4301); [pole(m, (s * .82, -.1, 0), (s * .80, 2.05, -.12), .06, vary(m, .95), segs=8, grime=.25) for s in (-1, 1)]; [pole(m, (-1.0, y, z), (1.0, y, z), .045, vary(m, 1.0), segs=7, n=3) for y, z in ((1.92, -.06), (.42, .02))]
    cols = [RUST, CREAM, RUST, OCHRE, SOOT, OCHRE, RUST, CREAM, SOOT, RUST, OCHRE, CREAM]
    for i in range(12): y = .46 + i * .075; m.box((0, y, .015 - (y - .42) * .053), (1.36, .074, .014), "linen", dye(cols[i], "linen", m.rng.uniform(.85, 1.1)), rot_x(-.053), .004, "x", .003, 5)
    for i in range(5): m.panel([(0, -.09), (.09, 0), (0, .09), (-.09, 0)], .01, "linen", dye(CREAM if i % 2 else SOOT, "linen"), (-.5 + .25 * i, .80, .012))
    for i in range(27): x = -.65 + .05 * i; m.tube([(x, 1.35, -.03), (x, 1.90, -.055)], .0035, 3, "linen", dye(CREAM, "linen"), caps=False)
    m.box((0, 1.42, -.01), (1.55, .05, .03), "oak", vary(m, 1.4), None, .008, "x"); [m.add(P.yarn(i, c, .08), (.95 + .15 * (i % 2), .08, .32 + .14 * (i // 2))) for i, c in enumerate((RUST, OCHRE, CREAM, SOOT))]; m.add(P.stool(3), (0, 0, .75)); return m

def spear_stand(seed=0):
    m = Mesh(seed + 4321); w = 2.0; [m.beam((s * w / 2, -.1, 0), (s * w / 2, 1.35, 0), .11, .11, tint=vary(m, .85), grime=.25) for s in (-1, 1)]; m.beam((-w / 2 - .1, 1.25, .02), (w / 2 + .1, 1.25, .02), .10, .09, tint=vary(m, .9)); m.beam((-w / 2, .28, .14), (w / 2, .28, .14), .12, .06, tint=vary(m, .85))
    for i in range(5): x = -.75 + i * .375; L = 2.5 + .15 * (i % 3); m.tube([(x, .0, .30), (x + .02, L * .5, .16), (x, L, .0)], [.022, .022, .018], 7, "oak", vary(m, 1.25)); m.panel([(0, 0), (.055, .12), (.035, .26), (0, .42), (-.035, .26), (-.055, .12)], .016, "iron", tn(1.35), (x, L - .02, .0), rot_x(-.1)); m.lathe([(.026, -.05), (.030, 0), (.026, .05)], 8, "linen", dye((RUST, OCHRE)[i % 2], "linen"), (x, L - .08, .01)); streamer(m, (x + .03, L - .1, .03), .34, .06, (RUST, OCHRE, CREAM)[i % 3], .3)
    m.add(P.shield(2, SOOT, "diamond"), (-.5, .62, .24), rot_x(-.12), 1.15); m.add(P.shield(5, OCHRE, "diamond"), (.52, .62, .24), rot_x(-.12), 1.15); return m


def clan_pole(seed=0, H=6.6):
    """A long pennant on a leaning pole, a tuft of straw at its tip."""
    m = Mesh(seed + 4341); m.tube([(0, -.3, 0), (.04, H * .4, .02), (.18, H * .8, .0), (.42, H, 0)], [.062, .055, .042, .028], 8, "oak", vary(m, 1.0), grime=.2); t = np.linspace(0, 1, 9); u = np.linspace(0, 1, 4); T, U = np.meshgrid(t, u, indexing="ij"); G = np.stack([.10 + .24 * (1 - T) + U * (.62 - .34 * T ** 3) + .06 * np.sin(T * 7) * U, H - .35 - T * 3.5 - .12 * U * (1 - T), .13 * np.sin(T * 6.0 + U * 2.2) * U], 2)
    band = np.where((T > .12) & (T < .22) | (T > .70) & (T < .78), 1, 0); C = np.where(band[..., None], dye(OCHRE, "linen"), dye(RUST, "linen")); m.cloth(G, .008, "linen", C, 1.0, .1); m.panel([(0, -.30), (.17, 0), (0, .30), (-.17, 0)], .006, "paint", dye(CREAM, "paint"), (.46, H - 1.95, .10)); m.beam((.18, H - .32, 0), (1.0, H - .42, 0), .035, .035, tint=vary(m, 1.1))
    for i in range(9): a = i * tau / 9; m.tube([(.42, H - .05, 0), (.42 + math.cos(a) * .10, H + .16, math.sin(a) * .10), (.42 + math.cos(a) * .19, H + .06, math.sin(a) * .19)], [.012, .012, .004], 4, "straw", vary(m, 1.4), caps=False)
    [m.stone((math.cos(a) * .24, .05, math.sin(a) * .24), (.3, .22, .24), "rock", vary(m, .95, .25), rot_y(a), 2, .16, .5, .4) for a in np.arange(5) * tau / 5]; return m


# --- the training yard ------------------------------------------------------------------------------------------
def sand_ring(seed=0, r=5.7):
    """Raked sand for bouts, edged with half-buried logs; open where people come in (-x and +x sides)."""
    m = Mesh(seed + 4501); R = np.array([0, .2, .4, .58, .72, .83, .95, 1.0]) * r; a = np.linspace(0, tau, 49); RR, A = np.meshgrid(R, a, indexing="ij"); X, Z = RR * np.cos(A), RR * np.sin(A); q = np.stack([X.ravel(), 0 * X.ravel(), Z.ravel()], 1); wob = 1 + .05 * np.sin(A * 5) * (RR / r) ** 4; H = .092 + .018 * noise3(q, .9, 3).reshape(X.shape) + .012 * noise3(q, 2.4, 4).reshape(X.shape) - .11 * np.maximum(np.clip((RR / r - .78) / .20, 0, 1) ** 1.3 * np.clip(np.cos(A) * 6 - 4.6, 0, 1), (RR > r * .97) * .9); H[0] = H[0].mean(); G = np.stack([X * wob, H, Z * wob], 2); G[:, -1] = G[:, 0]; v = .95 - .22 * np.exp(-((RR / r - .35) / .22) ** 2) + .12 * noise3(q, .8, 6).reshape(X.shape); m.grid(G, G[..., [0, 2]], "sand", np.repeat((.5 * np.sqrt(v))[..., None], 3, 2), True, .05, flip=True, closed=True)
    n = 30
    for i in range(n):
        b = (i + .5) * tau / n
        if abs(math.sin(b)) < .2: continue
        L = tau * (r + .12) / n - .06; m.tube([np.array([math.cos(b) * (r + .1), .06, math.sin(b) * (r + .1)]) + s * np.array([-math.sin(b), 0, math.cos(b)]) * L / 2 for s in (-1, 0, 1)], .115 * m.rng.uniform(.9, 1.1), 8, "oak", vary(m, .85, .25), grime=.4)
    return m

def pell(seed=0):
    """A post to strike: bound with rope and straw, hacked by years of it."""
    m = Mesh(seed + 4521); m.lathe([(.145, -.2), (.14, .4), (.125, .75), (.13, 1.1), (.115, 1.35), (.13, 1.75), (.10, 1.83), (.0002, 1.85)], 12, "oak", vary(m, .95), wobble=.05, grime=.3); blob(m, (0, 1.18, 0), (.40, .62, .40), "straw", dye("#8f815c", "straw"), 7, 12, None, .08)
    for y in (.94, 1.06, 1.18, 1.30, 1.42): m.add(_ring(.178 - abs(y - 1.18) * .10, .035, m.rng.uniform(.7, 1.0)), (0, y, 0))
    P._wisps(m, 14, (.20, 1.45, .20)); m.beam((-.42, 1.55, 0), (.42, 1.55, 0), .07, .07, tint=vary(m, 1.0)); m.box((0, .03, 0), (.9, .07, .12), "oak", vary(m, .8), None, .012, "x", grime=.5); m.box((0, .04, 0), (.12, .07, .9), "oak", vary(m, .8), None, .012, "z", grime=.5); return m

def straw_butt(seed=0, w=2.3):
    """Bales built up behind a painted target, a little pent roof over them; arrows in it. Faces +z."""
    m = Mesh(seed + 4541)
    for r in range(4):
        for i in range(2): m.add(_bale(seed * 7 + r * 2 + i), ((i - .5) * 1.06 + (.10 if r % 2 else -.06), .24 + r * .44, m.rng.uniform(-.05, .05)), rot_y(m.rng.uniform(-.05, .05)))
    for x, y, r in ((0, 1.02, .52),):
        for k, (q, c) in enumerate(((1.0, "#d9cdb0"), (.72, "#33566e"), (.45, "#9a332c"), (.17, "#c9973f"))): m.lathe([(r * q, 0), (r * q, .012), (.0002, .014)], 20, "linen", dye(c, "linen"), (x, y, .30 + .010 * k), rot_x(pi / 2))
        for i in range(5): ax, ay = m.rng.uniform(-.42, .42, 2); d = unit([m.rng.uniform(-.1, .1), m.rng.uniform(-.02, .12), 1]); a0 = np.array([x + ax, y + ay, .27]); m.tube([a0, a0 + d * .62], .005, 4, "oak", vary(m, 1.8), caps=False); [m.flat([a0 + d * .48 + np.array([0, 0, 0]), a0 + d * .60, a0 + d * .60 + np.array([math.cos(b), math.sin(b), 0]) * .035, a0 + d * .50 + np.array([math.cos(b), math.sin(b), 0]) * .03], (math.sin(b), -math.cos(b), 0), "smooth", dye("#d8d2c0" if i % 2 else "#8a3f26")) for b in (0, 2.1, 4.2)]
    for s in (-1, 1): m.beam((s * w / 2, -.1, -.42), (s * w / 2, 2.25, -.42), .10, .10, tint=vary(m, .9), grime=.3); m.beam((s * w / 2, 2.2, -.5), (s * w / 2, 2.02, .55), .08, .08, tint=vary(m, .9)); m.beam((s * w / 2, 1.5, -.42), (s * w / 2, 2.06, .28), .06, .06, tint=vary(m, .9))
    for i in range(5): m.bar((0, 2.27 - .045 * i, -.50 + i * .235), (w + .4, .028, .26), "oak", vary(m, .9, .3), rot_x(.19), .006, "x", .006, 5, .3)
    P._wisps(m, 24, (.9, .1, .5)); return m

def _bale(seed):
    m = Mesh(seed + 9); blob(m, (0, 0, 0), (1.05, .46, .56), "straw", dye("#988a62", "straw", m.rng.uniform(.85, 1.1)), 7, 12, lambda D, P_: np.sign(D) * np.abs(D) ** .38 * np.array([.52, .22, .27]), .05); [m.tube([(x, math.sin(b) * .235, math.cos(b) * .285) for b in np.linspace(0, tau, 9)], .009, 4, "linen", dye(BURLAP, "linen"), caps=False) for x in (-.24, .24)]; return m

def quintain(seed=0):
    """A post with a swinging arm: strike the shield and mind the sandbag."""
    m = Mesh(seed + 4561); m.beam((0, -.2, 0), (0, 1.95, 0), .16, .16, tint=vary(m, .85), rough=.012, bevel=.035, grime=.3); m.lathe([(.05, 1.93), (.05, 2.12), (.0002, 2.14)], 9, "iron", tn(.8)); [m.beam((math.cos(a) * .75, 0, math.sin(a) * .75), (0, .75, 0), .09, .09, tint=vary(m, .85), grime=.3) for a in np.arange(4) * pi / 2 + .4]
    with m.push((0, 0, 0), rot_y(.5)): m.beam((-1.15, 2.02, 0), (1.15, 2.02, 0), .10, .11, tint=vary(m, 1.05), rough=.01); m.add(P.shield(3, BLUE), (-.98, 1.66, .08), None, 1.05); m.tube([(-.98, 1.98, 0), (-.98, 1.85, .05)], .008, 4, "linen", dye(BURLAP, "linen"), caps=False); rope(m, [(1.02, 1.98, 0), (1.02, 1.55, 0)], .012); blob(m, (1.02, 1.30, 0), (.32, .52, .32), "linen", dye("#a58c5e", "linen"), 8, 12, None, .06); m.add(_ring(.07, .05, .8), (1.02, 1.55, 0))
    return m

def tiers(seed=0, L=4.4):
    """Three rising benches for whoever has nothing better to do. Faces +z."""
    m = Mesh(seed + 4581)
    for i in range(3):
        z = .55 - i * .62; y = .42 + i * .40
        for k in range(2): m.bar((m.rng.uniform(-.03, .03), y, z - .10 + k * .20), (L, .05, .185), "oak", vary(m, 1.2, .2), None, .012, "x", .008, 5, .15)
    for x in np.linspace(-L / 2 + .2, L / 2 - .2, 4):
        for i in range(3): z = .55 - i * .62; y = .39 + i * .40; m.beam((x, 0, z), (x, y, z), .10, .12, tint=vary(m, .85), grime=.35)
        m.beam((x, .32, .75), (x, 1.17, -.88), .08, .12, tint=vary(m, .85)); m.beam((x, .06, .75), (x, .06, -.9), .09, .10, tint=vary(m, .8), grime=.5)
    m.beam((-L / 2 + .2, .15, -.70), (L / 2 - .2, 1.05, -.72), .06, .08, tint=vary(m, .85)); m.add(P.mug(2), (.9, .45, .55)); m.add(P.basket(2, .18, .15, "bread"), (-1.4, .85, -.06)); return m

def flag_pole(seed=0, H=6.8):
    """The house colours on a painted pole in a stone foot."""
    m = Mesh(seed + 4601); m.box((0, .18, 0), (.72, .42, .72), "cut", vary(m, 1.05), None, .05, None, .012, 1, .45); m.box((0, .46, 0), (.48, .18, .48), "cut", vary(m, 1.05), None, .04, None, .008, 1, .2); m.tube([(0, .3, 0), (0, H * .5, 0), (0, H, 0)], [.062, .052, .038], 9, "oak", vary(m, 1.05)); m.lathe([(.0002, 0), (.07, .05), (.075, .09), (.03, .16), (.0002, .30)], 9, "brass", dye(BRASS, "brass"), (0, H - .02, 0))
    m.tube([(-.62, H - .42, .06), (.62, H - .42, .06)], .022, 7, "oak", vary(m, 1.0)); m.add(P.banner(3, 1.12, 2.9, BLUE, "diamond", pole=False), (0, H - .44, .08)); [rope(m, [(s * .60, H - .42, .06), (0, H - .10, .02)], .007) for s in (-1, 1)]; rope(m, [(.02, H - .1, -.04), (.05, H * .5, -.07), (.03, 1.1, -.07)], .006); m.tube([(-.06, 1.1, -.06), (.08, 1.12, -.06)], .010, 5, "iron", tn(.8)); return m

def lift_stones(seed=0):
    """Dressed weights with iron rings, a beam to walk, a log to carry."""
    m = Mesh(seed + 4621)
    for i, k in enumerate((.26, .32, .38, .45)): x = -1.6 + i * .62; m.box((x, k * .42, 0), (k, k * .84, k * .9), "cut", vary(m, 1.05), rot_y(m.rng.uniform(-.2, .2)), .03, None, .008, 1, .3); a = np.linspace(0, tau, 11); m.tube(np.stack([x + np.cos(a) * .065, k * .84 + .055 + np.sin(a) * .065, 0 * a], 1), .012, 5, "iron", tn(.9), caps=False)
    m.beam((-1.7, .58, -1.2), (1.9, .58, -1.2), .13, .16, tint=vary(m, 1.05), rough=.008); [m.beam((x + e * .22, 0, -1.2 + e * .02), (x, .54, -1.2), .09, .09, tint=vary(m, .85), grime=.3) for x in (-1.2, 1.4) for e in (-1, 1)]; m.tube([(1.35, .17, .1), (2.5, .16, .35), (3.4, .17, .5)], [.17, .17, .155], 10, "bark", vary(m, .95), grime=.2); return m


# --- roads and fields --------------------------------------------------------------------------------------------
def dry_wall(seed=0, L=3.0):
    """Field stones laid without mortar, cope stones on edge. Three metres along x."""
    m = Mesh(seed + 4701); y = .02
    m.slab((0, .42, 0), (L, .84, .26), "rock", tn(.35), open=("-y",))
    for r in range(4):
        h = .29 - .016 * r; x = -L / 2 + (.12 if r % 2 else 0); d = .50 - .055 * r
        while x < L / 2 - .1:
            w = min(m.rng.uniform(.34, .64), L / 2 - x); 
            for s in (-1, 1): m.stone((x + w / 2, y + h / 2, s * d * .32), (w * 1.02, h * 1.06, d * .55), "rock", vary(m, 1.0, .3, .05), rot_x(m.rng.uniform(-.05, .05)) @ rot_z(m.rng.uniform(-.06, .06)), 2, .13, .75, .45 if r == 0 else .2)
            x += w
        y += h * .92
    x = -L / 2
    while x < L / 2 - .05: w = m.rng.uniform(.17, .27); m.stone((x + w / 2, y + .09, m.rng.uniform(-.02, .02)), (w, .25, .38), "rock", vary(m, 1.0, .3, .05), rot_z(m.rng.uniform(-.18, .18)), 2, .14, .65, .35); x += w * .95
    return m

def hurdle(seed=0, w=2.0, h=1.05):
    """Woven hazel."""
    m = Mesh(seed + 4721); n = 7
    for i in range(n): x = -w / 2 + w * i / (n - 1); m.tube([(x, -.12, 0), (x + .01, h + (.12 if i in (0, n - 1) else .04), 0)], .020 if i not in (0, n - 1) else .028, 6, "oak", vary(m, .95))
    for r in range(12): y = .10 + r * (h - .12) / 11; X = np.linspace(-w / 2, w / 2, 13); m.tube(np.stack([X, y + m.rng.uniform(-.012, .012, 13), .030 * np.cos((X + w / 2) / (w / (n - 1)) * pi + r * pi)], 1), .021, 4, "oak", vary(m, 1.15 if r % 3 else .85, .3), caps=False)
    return m

def field_gate(seed=0, w=3.0):
    m = Mesh(seed + 4741); [m.beam((s * (w / 2 + .10), -.2, 0), (s * (w / 2 + .10), 1.45, 0), .20, .20, tint=vary(m, .9), rough=.015, bevel=.04, grime=.3) for s in (-1, 1)]
    for i, y in enumerate((.28, .50, .73, .97, 1.20)): m.bar((0, y, .02), (w - .05, .085, .03), "oak", vary(m, 1.15, .2), None, .008, "x", .006, 4)
    [m.bar((x, .76, .05), (.09, 1.08, .035), "oak", vary(m, 1.1), None, .008, "y", .004, 2) for x in (-w / 2 + .10, 0, w / 2 - .10)]; m.beam((-w / 2 + .1, .28, -.02), (w / 2 - .1, 1.18, -.02), .035, .085, tint=vary(m, 1.1)); [m.slab((-w / 2 + .02, y, .055), (.42, .05, .012), "iron", tn(.8)) for y in (.40, 1.10)]; a = np.linspace(0, tau, 9); m.tube(np.stack([w / 2 + .02 + np.cos(a) * .10, 1.32 + 0 * a, np.sin(a) * .14 + .02], 1), .010, 5, "iron", tn(.8), caps=False); return m

def haystack(seed=0, r=1.7, h=3.3):
    """Hay built round a pole, combed down by the rain, held by weighted ropes."""
    m = Mesh(seed + 4761); rows = [(0.0, .92), (.10, 1.0), (.30, 1.04), (.45, .98), (.62, .80), (.80, .50), (.93, .20), (1.0, .02)]; a = np.linspace(0, tau, 25); G = np.zeros((len(rows), 25, 3))
    for i, (y, k) in enumerate(rows): w = 1 + .05 * np.sin(a * 3 + seed) + .025 * np.sin(a * 11 + i); G[i] = np.stack([np.cos(a) * r * k * w, np.full(25, y * h) + .05 * np.sin(a * 5 + i * 2) * k, np.sin(a) * r * k * w], 1)
    G[:, -1] = G[:, 0]; rn = np.concatenate([[0], np.cumsum([math.hypot((rows[i + 1][0] - rows[i][0]) * h, (rows[i + 1][1] - rows[i][1]) * r) for i in range(len(rows) - 1)])]); UV = np.stack([np.repeat(rn[:, None], 25, 1), np.repeat((a * r)[None], len(rows), 0)], 2); v = np.array([.55, .8, .95, 1.0, 1.05, 1.05, 1.0, .9]); m.grid(G, UV * .8, "straw", dye("#968a66", "straw")[None, None] * np.sqrt(v)[:, None, None] * np.ones((1, 25, 1)), True, .1, closed=True)
    pole(m, (0, h * .9, 0), (.05, h + .55, 0), .045, vary(m, .9), segs=6, n=2)
    for i in range(110): b = m.rng.uniform(0, tau); q = m.rng.uniform(0, .95); y = q * h; k = np.interp(q, [r_[0] for r_ in rows], [r_[1] for r_ in rows]); p0 = np.array([math.cos(b) * r * k, y, math.sin(b) * r * k]); L = m.rng.uniform(.14, .34); d = np.array([math.cos(b) * .35, -.9, math.sin(b) * .35]) + m.rng.uniform(-.25, .25, 3); side = np.array([-math.sin(b), 0, math.cos(b)]) * .014; m.flat([p0 - side, p0 + side, p0 + unit(d) * L], (math.cos(b), .3, math.sin(b)), "straw", dye("#a89a70", "straw", m.rng.uniform(.7, 1.3)))
    for i in range(4): b = i * pi / 2 + .4; m.tube([(math.cos(b) * r * np.interp(q, [r_[0] for r_ in rows], [r_[1] for r_ in rows]) * 1.02, q * h, math.sin(b) * r * np.interp(q, [r_[0] for r_ in rows], [r_[1] for r_ in rows]) * 1.02) for q in (.99, .8, .62, .45, .32)], .014, 5, "linen", dye(BURLAP, "linen"), caps=False); m.stone((math.cos(b) * r * 1.07, h * .30, math.sin(b) * r * 1.07), (.2, .24, .18), "rock", vary(m, .9), None, 2)
    return m

def scarecrow(seed=0):
    m = Mesh(seed + 4781); pole(m, (0, -.3, 0), (.03, 1.95, 0), .04, vary(m, .9), segs=7, n=2); pole(m, (-.78, 1.38, 0), (.80, 1.45, 0), .028, vary(m, .95), segs=6, n=2); u = np.linspace(0, tau, 15); y = np.array([1.52, 1.42, 1.15, .85, .62]); w = np.array([.10, .24, .22, .27, .34]); G = np.stack([np.stack([np.cos(u) * w[i], np.full(15, y[i]) + .03 * np.sin(u * 5) * (i == 4), np.sin(u) * w[i] * .62 + .02 * np.sin(u * 4 + i)], 1) for i in range(5)]); m.cloth(G, .010, "linen", dye("#6b5236", "linen"), 1, .2)
    for s in (-1, 1): x = np.array([.18, .42, .72]); t = np.linspace(0, tau, 9); G = np.stack([np.stack([np.full(9, s * x_), 1.40 + .025 * i + np.sin(t) * r_ - .03 * i, np.cos(t) * r_], 1) for i, (x_, r_) in enumerate(zip(x, (.12, .10, .11)))]); m.cloth(G, .008, "linen", dye("#6b5236", "linen", 1.1), 1, .2); [m.tube([(s * .72, 1.43, 0), (s * (.86 + .05 * k), 1.36 + .06 * k, .04 * k - .04)], [.010, .003], 4, "straw", vary(m, 1.5), caps=False) for k in range(5)]
    blob(m, (.02, 1.72, .02), (.27, .32, .27), "linen", dye("#bda67a", "linen"), 7, 11, None, .07); m.lathe([(.30, 1.80), (.28, 1.815), (.13, 1.83), (.115, 1.97), (.0002, 2.02)], 13, "straw", dye("#94845a", "straw"), (.02, 0, 0), rot_z(.10)); [m.slab((.02 + s * .055, 1.74, .148), (.035, .035, .01), "smooth", dye("#1b130e")) for s in (-1, 1)]; m.panel([(-.05, -.03), (.10, .0), (.09, .12), (-.05, .10)], .012, "linen", dye("#8a3f26", "linen"), (-.06, 1.02, .165)); P._wisps(m, 12, (.16, .60, .14)); return m

def wheat(seed=0, L=1.5):
    """A metre and a half of ripe wheat in its row, along x."""
    m = Mesh(seed + 4801)
    for i in range(44):
        x = -L / 2 + L * (i + m.rng.random()) / 44; z = m.rng.normal(0, .075); h = m.rng.uniform(.72, .98); b = m.rng.uniform(0, tau); lean = np.array([math.cos(b), 0, math.sin(b)]) * m.rng.uniform(.03, .16); side = np.array([-math.sin(b), 0, math.cos(b)]) * .006; p0 = np.array([x, -.03, z]); p1 = p0 + lean * .3 + [0, h * .7, 0]; p2 = p0 + lean + [0, h, 0]; c = dye("#ad9c66", "straw", m.rng.uniform(.75, 1.25)); out = np.array([math.cos(b), .4, math.sin(b)])
        for s in (1, -1): m.flat([p0 - side, p0 + side, p1 + side, p1 - side], out * s, "straw", c * .85); m.flat([p1 - side, p1 + side, p2], out * s, "straw", c)
        e = p2 + lean * .25 + [0, .06, 0]; w = side * 2.6
        for s in (1, -1): m.flat([p2 - side - [0, .03, 0], p2 + w * .8, e, p2 - w * .8], out * s, "straw", c * 1.08)
        if i % 3 == 0: d = np.array([math.cos(b + 1), .6, math.sin(b + 1)]); [m.flat([p0 + [0, h * .3, 0] - side, p0 + [0, h * .3, 0] + side * 1.5, p0 + [0, h * .3, 0] + d * .26], out * s, "straw", c * .9) for s in (1, -1)]
    return m

def stook(seed=0):
    """Six sheaves leaning together."""
    m = Mesh(seed + 4821)
    for i in range(6):
        a = i * tau / 6; R = rot_y(-a) @ rot_z(.26); c = dye("#ad9c66", "straw", m.rng.uniform(.85, 1.15))
        with m.push((math.cos(a) * .42, 0, math.sin(a) * .42), R):
            m.lathe([(.21, 0), (.15, .22), (.082, .54), (.105, .76), (.135, .93), (.10, .95), (.0002, .90)], 9, "straw", c, wobble=.07); m.lathe([(.088, .51), (.098, .54), (.088, .57)], 9, "linen", dye(BURLAP, "linen"))
            for k in range(30):                                    # the ears nod outwards
                b = m.rng.uniform(0, tau); r = .13 * math.sqrt(m.rng.random()); o = np.array([math.cos(b), 0, math.sin(b)]); w = np.array([-math.sin(b), 0, math.cos(b)]) * .006; p0 = o * r + [0, .88, 0]; p1 = o * (r * 1.7 + .02) + [0, m.rng.uniform(1.06, 1.20), 0]; e = p1 + o * m.rng.uniform(.02, .07) + [0, m.rng.uniform(.05, .10), 0]; q = c * m.rng.uniform(.85, 1.2)
                for f in (1, -1): m.flat([p0 - w, p0 + w, p1 + w, p1 - w], (o + [0, .3, 0]) * f, "straw", q * .9); m.flat([p1 - w, p1 * .5 + e * .5 + w * 3, e, p1 * .5 + e * .5 - w * 3], (o + [0, .5, 0]) * f, "straw", q)
            for k in range(14): b = m.rng.uniform(0, tau); y = m.rng.uniform(.02, .3); r = .22 - y * .3; o = np.array([math.cos(b), 0, math.sin(b)]); w = np.array([-math.sin(b), 0, math.cos(b)]) * .005; m.flat([o * r + [0, y + .2, 0] - w, o * r + [0, y + .2, 0] + w, o * (r + m.rng.uniform(.03, .10)) + [0, y - .02, 0]], o, "straw", c * 1.1)
    return m

def skeps(seed=0):
    """Straw hives on a bench under a lean-to."""
    m = Mesh(seed + 4841); m.bar((0, .52, 0), (2.5, .06, .55), "oak", vary(m, 1.1), None, .012, "x", .006, 4); [m.beam((s * 1.05, 0, z), (s * 1.05, .5, z), .09, .09, tint=vary(m, .85), grime=.35) for s in (-1, 1) for z in (-.18, .18)]; [m.beam((s * 1.22, 0, z), (s * 1.22, h, z), .08, .08, tint=vary(m, .85), grime=.3) for s in (-1, 1) for z, h in ((-.36, 1.75), (.40, 1.45))]
    for i in range(3): x = -.8 + i * .8; pr = []; [pr.extend([(math.cos(q) * .25 + .012, .55 + math.sin(q) * .42), (math.cos(q + .07) * .25 - .004, .55 + math.sin(q + .07) * .42)]) for q in np.linspace(0, pi / 2 - .12, 9)]; m.lathe(pr + [(.0002, .985)], 13, "straw", dye("#8f7a50", "straw", m.rng.uniform(.85, 1.1)), (x, 0, 0), hard=80); m.slab((x, .60, .245), (.09, .035, .03), "smooth", dye("#120c08"))
    for i in range(6): m.bar((0, 1.76 - .062 * i, -.50 + i * .20), (2.9, .028, .23), "oak", vary(m, .85, .3), rot_x(.30), .006, "x", .008, 5, .35)
    return m

def shrine(seed=0):
    """A wayside pillar with a niche: a candle, a cup, whatever flowers the season has."""
    m = Mesh(seed + 4861); m.box((0, .10, 0), (1.05, .28, .95), "cut", vary(m, 1.0), None, .05, "x", .015, 1, .6); m.box((0, .32, 0), (.78, .20, .70), "cut", vary(m, 1.05), None, .04, "x", .012, 1, .4); m.box((0, .92, -.02), (.52, 1.04, .46), "cut", vary(m, 1.05), None, .04, "y", .012, 3, .25); m.box((0, 1.50, 0), (.72, .14, .64), "cut", vary(m, 1.05), None, .03, "x", .01, 1, .25)
    for s in (-1, 1): m.box((s * .27, 1.86, 0), (.13, .60, .52), "cut", vary(m, 1.05), None, .025, "y", .008, 1, .2)
    m.box((0, 1.86, -.20), (.44, .60, .12), "cut", vary(m, .9), None, .02, "y", .006, 1, .2); m.box((0, 2.20, 0), (.76, .12, .62), "cut", vary(m, 1.05), None, .025, "x", .008, 1, .3)
    for s in (-1, 1): m.box((s * .22, 2.42, 0), (.60, .09, .78), "slate", tn(.8), rot_z(-s * .72), .02, "z", .008, 1, .4)
    m.box((0, 2.62, 0), (.12, .12, .80), "slate", tn(.85), rot_z(pi / 4), .02, "z", .006, 2, .4); m.add(P.candle(2, .14, True, .10), (.07, 1.575, .05)); m.add(P.mug(4), (-.10, 1.575, .08), None, .8); m.add(P.flower_pot(3, .09, .13), (.0, .42, .30)); P.plants(m, (0, .43, .30), .30, .10, 16, 5, "#c9718a", .16) if False else None; streamer(m, (-.30, 1.48, .30), .5, .09, BLUE, .2); streamer(m, (.32, 1.48, .28), .42, .09, "#e6dcc4", -.2); return m

def cairn(seed=0, h=1.7):
    m = Mesh(seed + 4881); y = 0; r = .85
    while r > .12:
        n = max(1, round(r * 7)); k = .17 + .10 * r
        for i in range(n): a = i * tau / n + y * 3; q = r - k * .5 if n > 1 else 0; m.stone((math.cos(a) * q, y + k * .5, math.sin(a) * q), (k * 2.0, k * 1.15, k * 1.5), "rock", vary(m, 1.05, .3, .05), rot_y(-a + pi / 2 + m.rng.uniform(-.3, .3)), 2, .16, .55, .35 if y < .3 else .15)
        if n > 3: m.lathe([(r * .7, 0), (.0002, k)], 8, "rock", tn(.4), (0, y, 0))
        y += k * .82; r *= .80
    m.stone((0, y + .13, 0), (.24, .36, .20), "rock", vary(m, 1.2), rot_z(.1), 2, .15, .5); return m

def flag_line(seed=0, L=8.0, n=13):
    """Prayer flags on a cord between two leaning poles, along x."""
    m = Mesh(seed + 4901); H = 3.0; cols = ("#3d6a94", "#e6e0d0", "#a03a30", "#4f7a4a", "#c99a3c"); [pole(m, (s * L / 2, -.3, 0), (s * (L / 2 + .18), H + .25, 0), .06, vary(m, .95), segs=7, grime=.2) for s in (-1, 1)]; q = P.sag((-L / 2 - .15, H, 0), (L / 2 + .15, H, 0), .55, 24); rope(m, q, .010)
    for s in (-1, 1): rope(m, [(s * (L / 2 + .16), H, 0), (s * (L / 2 + 1.3), .0, .3 * s)], .010); [m.stone((s * L / 2 + math.cos(a) * .25, .07, math.sin(a) * .25), (.36, .26, .3), "rock", vary(m, 1.0, .25), rot_y(a), 2, .16, .5, .3) for a in np.arange(5) * tau / 5]
    for i in range(n):
        t = (i + .7) / (n + .4); p0 = np.array([np.interp(t, np.linspace(0, 1, 25), q[:, k]) for k in range(3)]); w, h = .42, .52; u, v = np.meshgrid(np.linspace(-.5, .5, 4), np.linspace(0, 1, 5), indexing="ij"); ph = m.rng.uniform(0, 6); kick = m.rng.uniform(.10, .30); G = np.stack([p0[0] + u * w * (1 - .05 * v), p0[1] - .01 - v * h * (1 - .12 * kick) - .02 * np.cos(u * 6) * v, p0[2] + kick * v ** 1.4 + .045 * np.sin(u * 7 + v * 4 + ph) * (.3 + v)], 2); m.cloth(G, .003, "linen", dye(cols[i % 5], "linen", m.rng.uniform(.75, 1.1)), 1, .08)
    return m

def standing_stone(seed=0, h=2.2):
    m = Mesh(seed + 4921); blob(m, (0, h * .44, 0), (.95, h * 1.16, .52), "rock", tn(1.0), 12, 14, lambda D, P_: np.sign(D) * np.abs(D) ** np.array([.62, .75, .62]) * np.array([.47, h * .58, .26]) * (1 + .10 * noise3(D.reshape(-1, 3), 1.9, seed).reshape(D.shape[:2])[..., None]) * np.where(D[..., 1:2] > 0, 1 - .22 * D[..., 1:2], 1), 0, grime=.35)
    for i in range(3): a = np.linspace(0, tau, 15); m.tube(np.stack([np.cos(a) * (.09 + .055 * i), h * .62 + np.sin(a) * (.09 + .055 * i), .245 + 0 * a], 1), .010, 4, "smooth", dye("#6d6a60"), caps=False)
    for i in range(6): a = i * tau / 6; m.stone((math.cos(a) * .6, .04, math.sin(a) * .42), (.36, .24, .3), "rock", vary(m, .95, .25), rot_y(a), 2, .16, .5, .5)
    return m


# --- clay bank, wood camp, water's edge -------------------------------------------------------------------------------
CLAY = "#9a6f52"
def brick_hack(seed=0, L=3.6):
    """New bricks set on edge to dry, a little thatched lid over them."""
    m = Mesh(seed + 5001); [m.beam((-L / 2, .05, z), (L / 2, .05, z), .12, .09, tint=vary(m, .8), grime=.5) for z in (-.17, .17)]
    for r in range(5):
        n = int(L / .19)
        for i in range(n):
            if r == 4 and (i < 4 or m.rng.random() < .25): continue
            m.slab((-L / 2 + .11 + i * .19, .165 + r * .135, m.rng.uniform(-.015, .015)), (.075, .125, .46), "plaster", dye(CLAY, "plaster", m.rng.uniform(.65, 1.0)), rot_y(.35 * (1 if r % 2 else -1) + m.rng.uniform(-.04, .04)), "z", .1)
    for x in (-L / 2 - .05, 0, L / 2 + .05): m.beam((x, 0, -.36), (x, 1.05, -.36), .05, .05, tint=vary(m, .9), grime=.3); m.beam((x, 0, .36), (x, 1.05, .36), .05, .05, tint=vary(m, .9), grime=.3); [m.beam((x, 1.30, 0), (x, 1.0, s * .52), .045, .045, tint=vary(m, .9)) for s in (-1, 1)]
    for s in (-1, 1):
        X = np.linspace(-L / 2 - .2, L / 2 + .2, 13); t = np.linspace(0, 1, 5); G = np.stack([np.stack([np.full(5, x), 1.40 - t * .38 + .02 * np.sin(x * 5 + t * 6), s * (t * .66)], 1) for x in X]); m.cloth(G, .07, "thatch", tn(1.0), 1, .2)
    return m

def brick_clamp(seed=0):
    """Bricks burning in the open: a stack daubed with clay, fire holes glowing along its foot."""
    m = Mesh(seed + 5021); W, D, H = 2.9, 2.1, 1.9; 
    for r in range(9):
        k = 1 - r * .035; y = .11 + r * .205
        for s in (-1, 1):
            n = 9; [m.slab((-W * k / 2 + W * k / n * (i + .5 + .5 * (r % 2) * (0 if i == n - 1 else 1)), y, s * D * k / 2), (W * k / n - .02, .19, .16), "brick", vary(m, .95, .35), None, "x", .35) for i in range(n) if not (r < 2 and i in (2, 6))]; n = 6; [m.slab((s * W * k / 2, y, -D * k / 2 + D * k / n * (i + .5)), (.16, .19, D * k / n - .02), "brick", vary(m, .95, .35), None, "z", .35) for i in range(n)]
    m.slab((0, H / 2, 0), (W * .90, H, D * .90), "mud", tn(.5), open=("-y",)); m.box((0, H + .04, 0), (W * .74, .16, D * .74), "mud", tn(1.2), None, .06, "x", .05, 4, .4)
    for s in (-1, 1): [(m.slab((x, .22, s * (D / 2 - .10)), (.26, .36, .05), "ember", tn()), m.lamp((x, .3, s * (D / 2 + .18)), .35)) for x in (-.80, .64)]
    for i in range(14): m.box((m.rng.uniform(1.8, 2.5), .05 + .08 * (i // 7), m.rng.uniform(-.9, .9)), (.21, .075, .105), "brick", vary(m, .95, .3), rot_y(m.rng.uniform(0, 3)), .006, "x", .003)
    return m

def clay_heap(seed=0): m = heap(Mesh(seed + 5041), 2.0, 1.6, 1.15, "mud", tn(1.25) * [1.12, .98, .84], 30, (.16, .42), "mud", 1.0, seed + 5, 9, 22); m.add(P.shovel(2), (.9, .55, .7), rot_x(-.35) @ rot_z(.3)); return m

def moulding_table(seed=0):
    m = Mesh(seed + 5061); m.add(P.trestle(seed, 2.0, .85, .82, .95)); [m.box((x, .92, z), (.30, .10, .17), "oak", vary(m, 1.1), rot_y(r), .006, "x") for x, z, r in ((-.5, .1, .1), (.1, -.15, -.2))]; [m.box((x, .89, z), (.235, .07, .115), "plaster", dye(CLAY, "plaster", .7), rot_y(r), .01, "x") for x, z, r in ((.55, .15, .1), (.58, -.08, .0), (.55, -.3, -.1))]; blob(m, (-.62, .93, -.22), (.36, .22, .30), "plaster", dye(CLAY, "plaster", .6), 6, 10, None, .1); m.add(P.bucket(2), (1.25, 0, .25)); return m

def log_deck(seed=0, L=5.2):
    """Felled pines stacked between stakes, waiting for the cart. Along x."""
    m = Mesh(seed + 5101); r = .24; [m.tube([(x, .09, -1.35), (x, .09, 1.35)], .10, 8, "bark", vary(m, .8), grime=.4) for x in (-L * .32, L * .32)]; y = .19 + r
    for row, n in enumerate((5, 4, 3, 2)):
        for i in range(n):
            z = (i - (n - 1) / 2) * r * 2.02; q = m.rng.uniform(-.25, .25); k = r * m.rng.uniform(.88, 1.04); w = m.rng.uniform(-.03, .03, 2); m.tube([(-L / 2 + q, y, z), (0 + q, y + w[0], z + w[1]), (L / 2 + q, y, z)], [k, k * .97, k * .92], 11, "bark", vary(m, .95, .25), False, .15 if row else .35)
            for s, e, f in ((-1, -L / 2, k), (1, L / 2, k * .92)):
                m.lathe([(f, 0), (.0002, .004)], 11, "smooth", dye("#b8925f", v=m.rng.uniform(.8, 1.1)), (e + q, y, z), rot_z(-s * pi / 2)); [m.lathe([(f * g + .008, .005), (f * g, .007)], 11, "smooth", dye("#8f6a42"), (e + q, y, z), rot_z(-s * pi / 2)) for g in (.35, .65)]
        y += r * 1.74
    [pole(m, (x, -.2, s * 1.42), (x, 1.75, s * 1.50), .055, vary(m, .9), segs=7, grime=.3) for x in (-L * .32, L * .32) for s in (-1, 1)]; [m.add(_chip(seed + i), (m.rng.uniform(-2.8, 2.8), .02, m.rng.uniform(1.5, 2.3)), rot_y(m.rng.uniform(0, 6))) for i in range(12)]; return m

def _chip(seed): m = Mesh(seed); m.slab((0, 0, 0), (.14, .015, .07), "smooth", dye("#c9a468", v=m.rng.uniform(.8, 1.1))); return m

def saw_stand(seed=0):
    """A log up on trestles, half ripped into planks, the long saw still in the cut; sawdust below."""
    m = Mesh(seed + 5121); H = 1.75; L = 4.4
    for x in (-1.4, 1.4):
        [m.beam((x + e * .10, -.1, s * .95), (x, H, s * .22), .14, .14, tint=vary(m, .85), rough=.012, grime=.3) for s in (-1, 1) for e in (0,)]; m.beam((x, H - .02, -.62), (x, H - .02, .62), .16, .16, tint=vary(m, .85)); m.beam((x, .7, -.62), (x, .7, .62), .09, .09, tint=vary(m, .85))
    a = np.linspace(-pi * .5, pi * .5, 8); r = .30; y = H + .06 + r
    for s in (-1, 1): X = np.array([-L / 2, 0, L / 2]); ring = np.stack([np.sin(a) * r, s * (np.cos(a) * r + .012)], 1); G = np.stack([np.column_stack([np.full(8, x), y + ring[:, 0], ring[:, 1]]) for x in X]); m.grid(G, np.stack([np.repeat(X[:, None], 8, 1), np.repeat((a * r)[None], 3, 0)], 2), "bark", vary(m, .95), True, .1, flip=s < 0); m.flat([(-L / 2, y - r, s * .012), (L / 2, y - r, s * .012), (L / 2, y + r, s * .012), (-L / 2, y + r, s * .012)], (0, 0, -s), "oak", vary(m, 2.0)); [m.flat(np.concatenate([G[k], [[X[k], y, s * .012]]]), (e, 0, 0), "smooth", dye("#c29c66")) for k, e in ((0, -1), (2, 1))]
    m.box((.25, y - .15, 0), (.014, 2.3, .20), "iron", tn(1.4), rot_z(.10), .002, "y"); [m.tube([(.25 - .115 * e, y - .15 + e * 1.14, -.26), (.25 - .115 * e, y - .15 + e * 1.14, .26)], .020, 6, "oak", vary(m, 1.3)) for e in (-1, 1)]
    heap(m, .95, .8, .34, "sand", dye("#cfae72", "smooth") * .85, 0, at=(.25, 0, 0), seed=3, rings=7, segs=16); m.add(P.plank_pile(seed, 3.2, .9, 4), (0, 0, 2.0)); return m

def lean_to(seed=0, w=3.4):
    """Poles and bark, open to the fire (+z); bracken beds, a chest, a kettle's worth of comfort."""
    m = Mesh(seed + 5141); H = 2.1; [pole(m, (s * w / 2, -.2, .9), (s * w / 2, H + .15, .9), .07, vary(m, .9), segs=7, grime=.3) for s in (-1, 1)]; pole(m, (-w / 2 - .3, H, .9), (w / 2 + .3, H, .9), .065, vary(m, .95), segs=7)
    for i in range(7): x = -w / 2 + w * i / 6; pole(m, (x, H + .10, 1.05), (x, .0, -1.35), .045, vary(m, .9), segs=6, n=2)
    d = unit([0, -(H + .1), -2.4]); 
    for r in range(6):
        for i in range(6): x = -w / 2 + w / 6 * (i + .5) + (.12 if r % 2 else -.05); c = np.array([x, H + .12, .95]) + d * (.28 + r * .50); m.box(c + np.array([0, .06 + .012 * ((i + r) % 2), 0]), (w / 6 + .12, .028, .62), "bark", vary(m, .95, .35), np.column_stack([[1, 0, 0], np.cross(d, [1, 0, 0]) * -1 if np.cross(d, [1, 0, 0])[1] < 0 else np.cross(d, [1, 0, 0]), np.cross([1, 0, 0], np.cross(d, [1, 0, 0]) * -1 if np.cross(d, [1, 0, 0])[1] < 0 else np.cross(d, [1, 0, 0]))]) @ rot_y(m.rng.uniform(-.06, .06)), .008, "z", .02, 1, .25)
    for x in (-.75, .75): blob(m, (x, .10, -.10), (.85, .26, 1.7), "straw", dye("#7d7450", "straw"), 6, 12, None, .12); m.cloth(np.stack([np.stack([[x - .40 + u * .8, .245 + .03 * math.sin(u * 9 + v * 5) - .16 * abs(u * 2 - 1) ** 4, .15 - v * .95] for v in np.linspace(0, 1, 6)]) for u in np.linspace(0, 1, 7)]), .02, "linen", dye("#7a4a3a" if x < 0 else "#4d5b48", "linen"), 1, .15)
    
    with P.coarse(.5): m.add(P.crate(2), (0, 0, -.35)); m.add(P.lantern(4, True, .30, power=0.0), (-w / 2 + .35, H - .02, .9)); m.add(P.axe(2), (w / 2 + .12, 0, 1.0), rot_x(-.12))
    return m

def camp_fire(seed=0):
    m = Mesh(seed + 5161); [m.stone((math.cos(a) * .52, .06, math.sin(a) * .52), (.28, .22, .24), "rock", vary(m, .65, .3), rot_y(a), 2, .16, .55, .2) for a in np.arange(10) * tau / 10]; disc(m, .02, .5, "soil", tn(.22), 12)
    with P.coarse(.7): m.add(P.fire(seed + 2, .72, 1.6, 4), (0, .0, 0))
    [pole(m, (s * .72, -.05, 0), (s * .70, .95, 0), .025, vary(m, .9), segs=5, n=2) for s in (-1, 1)]; pole(m, (-.85, .94, 0), (.85, .94, 0), .020, vary(m, .9), segs=5, n=2); m.add(P.cauldron(2, .15), (.1, .42, 0)); m.tube([(.1, .80, 0), (.1, .94, 0)], .005, 4, "iron", tn(.7), caps=False); return m

def stump(seed=0):
    m = Mesh(seed + 5181); a = np.linspace(0, tau, 17); rows = [(.0, 1.75), (.10, 1.35), (.24, 1.08), (.44, 1.0)]; r = .27; G = np.stack([np.stack([np.cos(a) * r * (1 + (k - 1) * (.55 + .45 * np.sin(a * 5 + seed) ** 2)), np.full(17, y) - .03 * (i == 0), np.sin(a) * r * (1 + (k - 1) * (.55 + .45 * np.sin(a * 5 + seed) ** 2))], 1) for i, (y, k) in enumerate(rows)]); G[:, -1] = G[:, 0]; m.grid(G, np.stack([np.repeat(np.array([0, .15, .3, .5])[:, None], 17, 1), np.repeat((a * r)[None], 4, 0)], 2), "bark", vary(m, .95), True, .35, closed=True); m.lathe([(r, .44), (r * .5, .455), (.0002, .45)], 16, "smooth", dye("#a98253")); [m.lathe([(r * g + .006, .4555), (r * g, .457)], 16, "smooth", dye("#86633e")) for g in (.3, .55, .8)]; return m

def jetty(seed=0, L=9.0, w=2.2):
    """Planks on driven piles, out over the water along +z from the bank at z=0; deck at y=0."""
    m = Mesh(seed + 5201); n = round(L / .235)
    for i in range(n): m.bar((m.rng.uniform(-.04, .04), -.03 + m.rng.uniform(-.008, .008), .12 + i * L / n), (w + m.rng.uniform(-.08, .08), .055, L / n - .018), "oak", vary(m, 1.05, .3), rot_y(m.rng.uniform(-.012, .012)), .010, "x", .008, 1, .3)
    for z in np.arange(.5, L, 2.0):
        for s in (-1, 1): h = m.rng.uniform(.45, .8) if int(z) % 4 < 2 else -.08; m.lathe([(.125, -3.2), (.12, -.5), (.115, h - .04), (.09, h), (.0002, h + .01)], 9, "oak", vary(m, .75), (s * (w / 2 + .05), 0, z), rot_z(m.rng.uniform(-.02, .02)), wobble=.03, grime=.5)
        m.beam((-w / 2 - .1, -.16, z), (w / 2 + .1, -.16, z), .16, .18, tint=vary(m, .75), grime=.4)
    [m.beam((s * w * .34, -.12, .1), (s * w * .34, -.12, L - .1), .10, .12, tint=vary(m, .75), step=2) for s in (-1, 1)]; [m.tube([(s * (w / 2 + .05) + .15 * math.cos(a), .32 + k * .035, 2.5 + .15 * math.sin(a)) for a in np.linspace(0, tau, 11)], .017, 5, "linen", dye(BURLAP, "linen"), caps=False) for s in (1,) for k in range(3)]
    with P.coarse(.5):
        with m.push((-w / 2 - .06, -1.25, L - 1.2), rot_y(pi / 2)): m.add(P.ladder(2, 1.55))
        m.add(P.crate(3), (.6, .0, L - .8), rot_y(.3)); m.add(P.basket(5, .22, .2, None), (-.55, .0, L - .7))
    m.tube([(.75 + .22 * math.cos(a) * (1 - .06 * (a // tau)), .02 + .012 * a / tau, 1.4 + .22 * math.sin(a) * (1 - .06 * (a // tau))) for a in np.linspace(0, tau * 3, 25)], .017, 3, "linen", dye(BURLAP, "linen"), caps=False); return m

def rowboat(seed=0, L=3.9, colour="#40617a"):
    """Clinker-built; keel at y=0, bow to +z, oars shipped."""
    m = Mesh(seed + 5221); nz = 13; t = np.linspace(0, 1, nz); half = .68 * np.sin(np.clip(t * .82 + .18, 0, 1) * pi) ** .55 * np.clip((1 - t) * 6 + .02, 0, 1) ** .5; half[0] = .46; sheer = .56 + .26 * (t * 2 - .9) ** 2; keel = .02 + .30 * np.clip(t - .8, 0, 1) ** 1.5 * 6; z = -L / 2 + L * t; K = 6
    def strake(q): return np.sin(q * pi / 2) ** .8, 1 - np.cos(q * pi / 2) ** 1.15
    for s in (-1, 1):
        for k in range(K):
            a0, b0 = strake(k / K); a1, b1 = strake((k + 1) / K); lo = np.stack([s * (half * a0 + .012), keel + (sheer - keel) * b0 - .012, z], 1); hi = np.stack([s * half * a1, keel + (sheer - keel) * b1, z], 1); sk, tnt = ("paint", dye(colour, "paint", m.rng.uniform(.85, 1.1))) if k >= K - 2 else ("oak", vary(m, .95, .15)); m.grid(np.stack([lo, hi], 1), np.stack([np.repeat(z[:, None], 2, 1), np.repeat(np.array([[0, .13]]), nz, 0) + k * .2], 2), sk, tnt, True, .3 if k < 2 else .12, flip=s > 0); inn = np.array([.025, 0, 0]) * -s; m.grid(np.stack([lo + inn, hi + inn], 1), np.stack([np.repeat(z[:, None], 2, 1), np.repeat(np.array([[0, .13]]), nz, 0) + k * .2], 2), "oak", vary(m, .85, .15), True, .3, flip=s < 0)
        m.tube(np.stack([s * (half + .012), sheer + .012, z], 1), .026, 6, "oak", vary(m, 1.1))
        for i in range(1, nz - 2, 2): m.tube([(s * (half[i] * strake(q)[0] - .02), keel[i] + (sheer[i] - keel[i]) * strake(q)[1] + .01, z[i]) for q in (0, .35, .7, .97)], .014, 4, "oak", vary(m, .9), caps=False)
    m.panel([(-.46, .60), (-.42, .30), (-.22, .10), (0, .03), (.22, .10), (.42, .30), (.46, .60)], .035, "oak", vary(m, .95), (0, .06, -L / 2 + .01)); m.beam((0, .02, -L / 2 + .2), (0, .10, L / 2 - .35), .05, .07, tint=vary(m, .8)); m.beam((0, .10, L / 2 - .42), (0, .98, L / 2 + .02), .06, .08, tint=vary(m, .85)); [m.bar((0, .40, zz), (1.18 * k, .035, .22), "oak", vary(m, 1.15), None, .008, "x") for zz, k in ((-1.15, .86), (-.15, 1.02), (.85, .86))]; [m.bar((x, .13, -.1), (.20, .02, 2.3), "oak", vary(m, 1.0), None, .005, "z") for x in (-.22, 0, .22)]
    for s in (-1, 1): m.tube([(s * .30, .50, -1.7), (s * .24, .47, .2), (s * .20, .52, 1.0)], .021, 6, "oak", vary(m, 1.35)); m.bar((s * .19, .53, 1.32), (.13, .014, .62), "oak", vary(m, 1.35), rot_x(-.05), .004, "z"); m.tube([(s * (half[6] + .01), sheer[6] + .01, .0), (s * (half[6] + .01), sheer[6] + .12, .0)], .012, 5, "iron", tn(.8))
    return m

def net_rack(seed=0, L=4.2):
    """Nets drying over a rail, corks along the head rope, pots and a tub beneath."""
    m = Mesh(seed + 5241); [pole(m, (s * L / 2, -.2, 0), (s * L / 2, 1.95, 0), .06, vary(m, .9), segs=7, grime=.3) for s in (-1, 1)]; pole(m, (-L / 2 - .25, 1.88, 0), (L / 2 + .25, 1.86, 0), .045, vary(m, .95), segs=7, n=5); c = dye("#6f6448", "linen")
    for s in (-1, 1):                                       # knotted mesh: two families of slanting cords
        n = 14; bot = lambda u: 1.86 - (1.25 + .22 * math.sin(u * 9 + s) + .15 * math.sin(u * 4)); W = L - .3; out = lambda y: s * (.06 + .16 * max(1.86 - y, 0) ** 1.2)
        for i in range(-6, n):
            for d in (1, -1):
                pts = []
                for k in range(7): u = (i + (k if d > 0 else 6 - k)) / n; y = 1.87 - k / 6 * 1.5; pts.append((u, y)) if 0 <= u <= 1 and y >= bot(u) else None
                if len(pts) > 1: m.tube([(-W / 2 + W * u, y, out(y)) for u, y in pts], .0045, 3, "linen", c, caps=False)
        U = np.linspace(0, 1, 25); rope(m, [(-W / 2 + W * u, bot(u), out(bot(u))) for u in U], .010); [m.lathe([(.0002, -.035), (.035, -.03), (.035, .03), (.0002, .035)][::1], 7, "bark", vary(m, 1.5), (-W / 2 + W * u, bot(u), out(bot(u))), rot_z(pi / 2)) for u in U[1::3]]
    for i, x in enumerate((-1.2, -.55)): m.add(_creel(i), (x, 0, .75 + .1 * i), rot_y(i)); 
    m.add(P.washtub(3), (1.3, 0, .85)); m.add(P.barrel(3), (1.95, 0, .55)); return m

def _creel(seed):
    m = Mesh(seed + 7); [m.lathe([(r - .008, y - .008), (r + .008, y), (r - .008, y + .008)], 12, "wicker", tn(1.0), (0, 0, 0)) for r, y in ((.24, .02), (.255, .14), (.25, .26), (.21, .36), (.12, .43))]; [m.tube([(math.cos(a) * .245, .01, math.sin(a) * .245), (math.cos(a) * .255, .16, math.sin(a) * .255), (math.cos(a) * .22, .34, math.sin(a) * .22), (math.cos(a) * .12, .43, math.sin(a) * .12)], .007, 3, "wicker", vary(m, 1.1), caps=False) for a in np.arange(14) * tau / 14]; return m

def parapet(seed=0, L=4.0):
    """Four metres of bridge wall along x: dressed courses, a rounded cope. The road is on the -z side, the water on +z, where it may stand over a drop."""
    m = Mesh(seed + 5261); 
    for r in range(2):
        n = 5; [m.box((-L / 2 + L / n * (i + .5) + (0 if r else .0), .19 + r * .36, 0), (L / n - .014, .35, .42), "cut", vary(m, 1.0, .25), None, .025, "x", .010, 1, .45 - .2 * r) for i in range(n)]
    n = 4; [m.box((-L / 2 + L / n * (i + .5), .79, 0), (L / n - .012, .15, .54), "cut", vary(m, 1.05, .2), None, .055, "x", .010, 1, .5) for i in range(n)]
    m.box((0, -.10, .02), (L, .20, .56), "cut", vary(m, .95), None, .03, "x", .012, 4, .5); return m


# --- one list of everything -----------------------------------------------------------------------------------
# id: (function, save options)
def _between(west, east):
    """What closes a piece of tunnel at both ends while its light is measured."""
    q = Mesh(1)
    for f, x in ((west, -8), (east, 8)):
        if f is None: continue
        a = f(); q.lamps += [[l[0] + x, l[1], l[2], l[3]] for l in a.lamps]; a.lamps = []; q.add(a, (x, 0, 0))
    q.add(_plug(-12.2)) if west else None; q.add(_plug(12.2)); return q

def _bake_tunnel(id_, f, west, east):
    """The floor runs on behind the walls, out under the sky; there it takes the light of the wall's foot instead, or daylight would show along it."""
    import estate_kit as K
    was = K.write_raw
    def shut(name, p, n, uv, c, k, light, lod=True, meta=None):
        out = (np.abs(p[:, 2]) > 4.4) & (p[:, 1] < 1.3) & (n[:, 1] > .5) & (p[:, 1] > -.05); foot = np.flatnonzero((np.abs(p[:, 2]) > 3.6) & (np.abs(p[:, 2]) <= 4.4) & (p[:, 1] < .5) & (n[:, 1] > .5))
        for i in np.flatnonzero(out): j = foot[np.argmin((p[foot, 0] - p[i, 0]) ** 2 + (p[foot, 2] - p[i, 2]) ** 2)]; light[i, :3] = np.minimum(light[i, :3], light[j, :3] * [.8, .75, 1])
        was(name, p, n, uv, c, k, light, lod, meta)
    K.write_raw = shut
    try: return _bake_piece(id_, f, west, east)
    finally: K.write_raw = was

def _bake_piece(id_, f, west, east):
    m = f(); q = _between(west, east); m.lamps += q.lamps; q.lamps = []
    if west is None: p = portal(); p.lamps = []; q.add(p, (-4.0, 0, 0)); roof = Mesh(1); roof.slab((6, 8.6, 0), (20, 1, 30), "rock"); [roof.slab((6, 4, s * 9.5), (20, 9, 6), "rock") for s in (-1, 1)]; q.add(roof)
    return m.save(id_, rays=110, bounces=3, reach=60, ground=-.3 if west is None else None, around=q, fill=.0, calm=.25)

MODELS = {
    "mine_mouth": lambda i: _bake_tunnel(i, tunnel_mouth, None, tunnel_0), "mine_0": lambda i: _bake_tunnel(i, tunnel_0, tunnel_1, tunnel_1), "mine_1": lambda i: _bake_tunnel(i, tunnel_1, tunnel_0, tunnel_0),
    "mine_turn": lambda i: _bake_tunnel(i, tunnel_turn, tunnel_1, tunnel_seam_0), "mine_seam_0": lambda i: _bake_tunnel(i, tunnel_seam_0, tunnel_seam_1, tunnel_seam_1), "mine_seam_1": lambda i: _bake_tunnel(i, tunnel_seam_1, tunnel_seam_0, tunnel_seam_0),
    "nest_0": lambda i: _bake_nest(i, 0), "nest_1": lambda i: _bake_nest(i, 1),
    "mine_portal": (portal, {}), "mine_rails_out": (rails_out, {}), "ore_cart": (ore_cart, {}), "ore_cart_empty": (ore_cart, dict(seed=1, load=False)), "coal_heap": (coal_heap, {}), "spoil_heap": (spoil_heap, {}),
    "loading_stage": (loading_stage, {}), "headframe": (headframe, {}), "blower": (blower, {}), "air_line": (air_line, {}), "helmet_rack": (helmet_rack, {}), "board_sign": (board_sign, {}),
    "totem": (totem, {}), "palisade": (palisade, {}), "tribe_gate": (tribe_gate, {}), "skull_post": (skull_post, {}), "hide_rack": (hide_rack, {}), "meat_rack": (meat_rack, {}), "smelter": (smelter, {}), "iron_sand": (iron_sand, {}), "ingots": (ingots, {}), "sluice": (sluice, {}),
    "war_drum": (war_drum, {}), "cook_fire": (cook_fire, {}), "log_seat": (log_seat, {}), "iron_weights": (iron_weights, {}), "pull_bar": (pull_bar, {}), "canopy": (canopy, {}), "tribe_loom": (tribe_loom, {}), "spear_stand": (spear_stand, {}), "clan_pole": (clan_pole, {}),
    "sand_ring": (sand_ring, dict(save=dict(ground=-.25))), "pell": (pell, {}), "straw_butt": (straw_butt, {}), "quintain": (quintain, {}), "tiers": (tiers, {}), "flag_pole": (flag_pole, {}), "lift_stones": (lift_stones, {}),
    "dry_wall": (dry_wall, {}), "hurdle": (hurdle, {}), "field_gate": (field_gate, {}), "haystack": (haystack, {}), "scarecrow": (scarecrow, {}), "wheat": (wheat, {}), "stook": (stook, {}), "skeps": (skeps, {}), "shrine": (shrine, {}), "cairn": (cairn, {}), "flag_line": (flag_line, {}), "standing_stone": (standing_stone, {}),
    "brick_hack": (brick_hack, {}), "brick_clamp": (brick_clamp, {}), "clay_heap": (clay_heap, {}), "moulding_table": (moulding_table, {}), "log_deck": (log_deck, {}), "saw_stand": (saw_stand, {}), "lean_to": (lean_to, {}), "camp_fire": (camp_fire, {}), "stump": (stump, {}),
    "jetty": (jetty, dict(save=dict(ground=-3.0))), "rowboat": (rowboat, {}), "net_rack": (net_rack, {}), "parapet": (parapet, {}),
}

if __name__ == "__main__":
    total = 0
    for id_ in (sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] else MODELS):
        f = MODELS[id_]
        if callable(f): n = f(id_)
        else:
            q, o = f; o = dict(o); s = o.pop("save", {}); m = q(**o); p = m.arrays()[0]; lo, hi = p.min(0), p.max(0); s = {"rays": 90, "ground": 0, "lod": m.count() > 400, **s}; n = m.save(id_, **s); print(f"{id_:18s} {hi[0] - lo[0]:.2f} x {hi[1] - lo[1]:.2f} x {hi[2] - lo[2]:.2f}   from {np.round(lo, 2)}", end="  ")
        total += n; print(id_, n, "tris", flush=True)
    print(total, "triangles")
