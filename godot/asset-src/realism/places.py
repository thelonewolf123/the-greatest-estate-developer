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

def tunnel(seed=0, coal=(0, 0), side=1, L=8.0, mouth=False):
    """Eight metres of the coal mine along x, floor at y=0. Neighbours meet because the rock is the same at both ends of every piece."""
    m = Mesh(3100 + seed); nu, nv = 27, 37; u = np.linspace(-L / 2, L / 2, nu); a = np.linspace(-.10, pi + .10, nv); U, A = np.meshgrid(u, a, indexing="ij"); Q, k, Y, Z = _section(U, A, seed, coal, L)
    q = Q.reshape(-1, 3); v = .80 + .28 * fbm3(q, .5, 77).reshape(U.shape) + .10 * noise3(q * [1, 6, 1], .8, 78).reshape(U.shape); T = np.repeat((.5 * np.sqrt(np.clip(v * .80, .1, 2)))[..., None], 3, 2) * [1.03, 1.0, .95]; T = T * (1 - k[..., None]) + COAL * (.75 + .5 * m.rng.random(U.shape)[..., None]) * k[..., None]
    wet = np.clip(fbm3(q * [1, .22, 1], .7, 79).reshape(U.shape) * 1.8 - .35, 0, .55); run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(Z[0]), np.diff(Y[0])))])
    m.grid(Q, np.stack([U, np.repeat(run[None], nu, 0)], 2), "rock", T, True, wet)
    if (m.p[-1] * m.n[-1])[:, 1:].sum(1).mean() > 0:                                   # look inwards
        for arr in (m.p, m.n, m.uv, m.c, m.k): z = arr[-1]; arr[-1] = z.reshape((-1, 3) + z.shape[1:])[:, ::-1].reshape(z.shape)
        m.n[-1] = -m.n[-1]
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
            m.slab((.36, (H - .4) / 2, e * ((d0 if i else 5.2) + d1 - .1) / 2), (.8, H + .4, d1 - (d0 if i else 5.2) + .1), "rubble", tn(.9), None, "y", .3, open=("+x", "-y"))
            D, TT = np.meshgrid(np.linspace(d0, d1, 4), np.linspace(0, 1, max(4, round(H / .75))), indexing="ij"); Y = -.4 + (H + .4) * TT; q = np.stack([0 * D.ravel(), Y.ravel(), e * D.ravel()], 1); X = -.10 - (noise3(q, .9, 5) * .05 + noise3(q, 2.6, 6) * .035).reshape(D.shape) - .34 * np.clip(1 - Y / 8.15, 0, 1) - .10 * i
            g = np.clip(1 - Y / 1.8, 0, 1) * .7 + .30 * np.clip(TT * 3 - 2, 0, 1) + .15; m.grid(np.stack([X, Y, e * D], 2), np.stack([D, -Y], 2), "rubble", tn(1.0), True, g, flip=e < 0)
            n = 2; [m.box((.10 - .05 * i, H + .08, e * (d0 + (d1 - d0) / n * (j + .5) + .04)), (1.05 + .1 * i, .19, (d1 - d0) / n + .06 * j), "cut", vary(m, 1.0, .2), None, .035, "x", .014, 1, .55) for j in range(n)]
            low = steps[i + 1][2] if i < 3 else -.3; k = max(1, round((H - low) / .45)); [m.box((.10 - .05 * i - .02 * (j % 2), low + (H - low) / k * (j + .5) + (.17 if i < 3 else 0) * (1 - (j + .5) / k), e * (d1 - (.26 if j % 2 else .19))), (.98 + .1 * i, (H - low) / k - .015, .52 if j % 2 else .38), "cut", vary(m, 1.02, .2), None, .035, None, .014, 1, .35) for j in range(k)]
        for i in range(13):                                       # jamb: long and short work, standing out like a pier
            w = 1.15 if i % 2 else .82; m.box((-.30 + .03 * (i % 2), .22 + i * .455, e * (4.50 + w / 2)), (.72, .435, w), "cut", vary(m, 1.05, .2), None, .035, "z", .012, 1, .35 if i > 2 else .6)
    # wall over the opening
    z = np.linspace(-4.7, 4.7, 19); t = np.linspace(0, 1, 5); Zg, TT = np.meshgrid(z, t, indexing="ij"); Y = 6.55 + 1.6 * TT; q = np.stack([0 * Y.ravel(), Y.ravel(), Zg.ravel()], 1); m.grid(np.stack([-.10 - noise3(q, .9, 5).reshape(Y.shape) * .05, Y, Zg], 2), np.stack([Zg, -Y], 2), "rubble", tn(1.0), True, .15 + .3 * TT, flip=False)
    if m.n[-1][:, 0].mean() > 0:
        for arr in (m.p, m.n, m.uv, m.c, m.k): z_ = arr[-1]; arr[-1] = z_.reshape((-1, 3) + z_.shape[1:])[:, ::-1].reshape(z_.shape)
        m.n[-1] = -m.n[-1]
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
    m = Mesh(3500 + part); L = 16.0; nu, nv = 49, 41; u = np.linspace(-L / 2, L / 2, nu); a = np.linspace(-.10, pi + .10, nv); U, A = np.meshgrid(u, a, indexing="ij"); c, s = np.cos(A), np.sin(A); X = U + part * L; spots = []
    # one even hall: wider and higher than the mine, ribbed like something chewed and spat out
    wide = 5.15 + .55 * np.sin(X * .37 + .6); high = 6.9 + 1.5 * np.sin(X * .21 - .5) + .5 * np.sin(X * .8); Z = np.sign(c) * np.abs(c) ** .80 * wide; Y = np.sign(s) * np.abs(s) ** .85 * high
    q = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1); rib = np.abs(np.sin(X * 2.15 + 1.1 * noise3(q, .35, 5).reshape(U.shape) + .5 * A)); D = (fbm3(q, .45, 11).reshape(U.shape) * .75 + .16 * (rib ** .5 - .6) + .10 * noise3(q, 2.3, 12).reshape(U.shape)) * np.clip(np.abs(s) * 3 + .3, 0, 1)
    deep = np.zeros_like(U); sets = SOFT if part == 0 else [(x + 1.3, -e, y, r, d) for x, e, y, r, d in SOFT[:2]]; runs = HOLES if part == 0 else [(x - .5, -e, y, r, d) for x, e, y, r, d in HOLES[:2]]
    for x, e, y, r, d in sets: k = np.sqrt((U - x) ** 2 + ((Y - y) * 1.15) ** 2); deep += np.where(Z * e > 0, d * np.exp(-(k / r) ** 4), 0)
    hole = np.zeros_like(U)
    for x, e, y, r, d in runs: k = np.sqrt((U - x) ** 2 + (Y - y) ** 2) + .10 * noise3(q, 1.8, 15).reshape(U.shape); w = np.where(Z * e > 1.0, 1 / (1 + (k / r) ** 7), 0); hole = np.maximum(hole, w); lip = np.where(Z * e > 1.0, .30 * np.exp(-((k - r * 1.18) / .22) ** 2), 0); deep += d * w - lip
    P0 = np.stack([U, Y + s * D, Z + c * D + np.sign(c) * deep], 2)
    if part == 0:                                                  # grow out of the mine's own section
        M, _, _, _ = _section(np.full_like(U, -4.0), A, 0, (.95, .95), 8.0); k = np.clip((U + L / 2) / 1.5, 0, 1)[..., None]; k = k * k * (3 - 2 * k); P0 = np.concatenate([U[..., None], M[..., 1:] * (1 - k) + P0[..., 1:] * k], 2)
    else:
        k = np.clip((U - (L / 2 - 6.0)) / 6.0, 0, 1); g = np.sqrt(np.clip(1 - k ** 2.4, .0004, 1)); P0[..., 1] = P0[..., 1] * g + .4 * (1 - g); P0[..., 2] *= g
    tone = .85 + .45 * fbm3(q, .6, 21).reshape(U.shape) + .25 * (rib - .6); T = RESIN * np.sqrt(np.clip(tone, .2, 2))[..., None] * (1 - .82 * np.clip(hole * 1.5, 0, 1))[..., None]; run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(Z[24]), np.diff(Y[24])))])
    m.grid(P0, np.stack([U, np.repeat(run[None], nu, 0)], 2) * .5, "leather", np.clip(T, 0, 1), True, .0)
    if (m.p[-1] * m.n[-1])[:, 1:].sum(1).mean() > 0:
        for arr in (m.p, m.n, m.uv, m.c, m.k): z = arr[-1]; arr[-1] = z.reshape((-1, 3) + z.shape[1:])[:, ::-1].reshape(z.shape)
        m.n[-1] = -m.n[-1]
    foot = lambda e: P0[:, 2 if e > 0 else -3, 2]                    # floor, from wall to wall
    t = np.linspace(0, 1, 19); zl, zr = foot(-1), foot(1); W = zl[:, None] * (1 - t) + zr[:, None] * t; Uf = np.repeat(u[:, None], 19, 1); f = np.stack([Uf.ravel() + part * L, 0 * W.ravel(), W.ravel()], 1); edge = np.minimum(t, 1 - t)[None] * (zr - zl)[:, None]; H = .09 + .05 * fbm3(f, .7, 31).reshape(W.shape) + .30 * np.clip(1 - edge / 1.1, 0, 1) ** 2; mine = np.clip((Uf + L / 2) / 2.5, 0, 1) if part == 0 else np.ones_like(Uf); pool = np.clip(fbm3(f, .33, 33).reshape(W.shape) * 2.4 - .25, 0, 1) * np.clip(edge - .8, 0, 1)
    m.grid(np.stack([Uf, H, W], 2), np.stack([Uf, W], 2), "gravel", np.clip(np.array(tn(.62)) * (1 - mine[..., None]) + np.array([.46, .36, .27]) * mine[..., None], 0, 1), True, pool, flip=True)
    def wall(x, y, e):                                             # a spot on the wall
        i = int(np.argmin(np.abs(u - x))); half = np.arange(nv // 2 + 1) if e > 0 else np.arange(nv - 1, nv // 2 - 1, -1); j = half[int(np.argmin(np.abs(P0[i, half, 1] - y)))]; return P0[i, j].copy()
    ground = lambda x, z: float(H[int(np.argmin(np.abs(u - x))), int(np.argmin(np.abs(W[int(np.argmin(np.abs(u - x)))] - z)))])
    # columns run together from drips, near the walls
    for x, z in ([(-3.4, -4.1), (.9, 4.2), (4.6, -3.95), (7.0, 4.25)] if part == 0 else [(-4.9, 4.0), (-2.6, -4.2), (1.2, 4.1)]):
        top = high[int(np.argmin(np.abs(u - x))), 0] * .93; k = 13; yy = np.linspace(-.1, top, k); r = .22 + .55 * np.abs(np.linspace(-1, 1, k)) ** 3.2 + .05 * np.sin(yy * 3.1); path = np.stack([x + .22 * np.sin(yy * .9 + x), yy, z - np.sign(z) * .25 * np.sin(yy / top * pi) + .10 * np.sin(yy * 2.0)], 1); m.tube(path, r, 10, "leather", RESIN * m.rng.uniform(.85, 1.1), caps=False)
        for i in range(5): b = m.rng.uniform(0, tau); y0 = m.rng.uniform(.1, .8); m.tube([(x + math.cos(b) * .75, -.05, z + math.sin(b) * .75), (x + math.cos(b) * .35, y0 * .5, z + math.sin(b) * .35), (x + math.cos(b) * .18, y0 + .7, z + math.sin(b) * .18)], [.16, .12, .05], 6, "leather", RESIN * m.rng.uniform(.8, 1.05), caps=False)
    # webs of spittle from the roof
    for i in range(26):
        x = m.rng.uniform(-L / 2 + 1.5, L / 2 - (.5 if part == 0 else 4)); z = m.rng.uniform(-3.8, 3.8); i0 = int(np.argmin(np.abs(u - x))); half = P0[i0]; j = int(np.argmin(np.abs(half[:, 2] - z) + (half[:, 1] < 3) * 9)); y = half[j, 1]; d = m.rng.uniform(.3, 1.9); m.tube([(x, y + .05, z), (x + .02, y - d * .4, z), (x + .03, y - d * .85, z), (x + .03, y - d, z)], [.05, .018, .012, .028], 5, "leather", RESIN * 1.15, caps=False)
    # the brood: eggs heaped in the niches, a few broken
    for x, e, y, r, d in sets:
        laid = []
        for i in range(12):
            k = m.rng.uniform(.85, 1.2)
            if i < 8: ex = x + (i % 4 - 1.5) * .62 + m.rng.uniform(-.12, .12); zz = abs(wall(ex, .55, e)[2]); ez = e * max(4.5, min(zz - .35 - (i // 4) * .52 + m.rng.uniform(-.1, .1), 7.4)); g = ground(ex, ez) + .27 * k; laid.append((ex, g, ez))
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
        shade = np.clip(light[:, 0] * 0 + 1, 0, 1); light[:, 2] = np.clip(.075 * g * shade + .022, 0, 1); light[:, 0] = 0; was(name, p, n, uv, c, k, light, lod, meta)
    K.write_raw = with_glow
    try: return m.save(id_, rays=90, bounces=2, reach=40, around=q, calm=.25)
    finally: K.write_raw = was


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
    m = f(); q = _between(west, east); m.lamps += q.lamps; q.lamps = []
    if west is None: p = portal(); p.lamps = []; q.add(p, (-4.0, 0, 0)); roof = Mesh(1); roof.slab((6, 8.6, 0), (20, 1, 30), "rock"); [roof.slab((6, 4, s * 9.5), (20, 9, 6), "rock") for s in (-1, 1)]; q.add(roof)
    return m.save(id_, rays=110, bounces=3, reach=60, ground=-.3 if west is None else None, around=q, fill=.0, calm=.25)

MODELS = {
    "mine_mouth": lambda i: _bake_tunnel(i, tunnel_mouth, None, tunnel_0), "mine_0": lambda i: _bake_tunnel(i, tunnel_0, tunnel_1, tunnel_1), "mine_1": lambda i: _bake_tunnel(i, tunnel_1, tunnel_0, tunnel_0),
    "mine_turn": lambda i: _bake_tunnel(i, tunnel_turn, tunnel_1, tunnel_seam_0), "mine_seam_0": lambda i: _bake_tunnel(i, tunnel_seam_0, tunnel_seam_1, tunnel_seam_1), "mine_seam_1": lambda i: _bake_tunnel(i, tunnel_seam_1, tunnel_seam_0, tunnel_seam_0),
    "nest_0": lambda i: _bake_nest(i, 0), "nest_1": lambda i: _bake_nest(i, 1),
    "mine_portal": (portal, {}), "mine_rails_out": (rails_out, {}), "ore_cart": (ore_cart, {}), "ore_cart_empty": (ore_cart, dict(seed=1, load=False)), "coal_heap": (coal_heap, {}), "spoil_heap": (spoil_heap, {}),
    "loading_stage": (loading_stage, {}), "headframe": (headframe, {}), "blower": (blower, {}), "air_line": (air_line, {}), "helmet_rack": (helmet_rack, {}), "board_sign": (board_sign, {}),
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
