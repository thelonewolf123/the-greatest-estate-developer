"""What Lloyd builds: aqueduct, icehouse, heated floor, drains and fields, basins, avenue,
mine shield, cliffs, the laboratory in the cave, the viscount's court.

    ESTATE_RAW=/tmp/.../raw /opt/bpyenv/bin/python asset-src/realism/works.py [name,name | aq_ | all]

Put up by scripts/world/estate_works.gd, stage by stage. Frame as everywhere: metres, +Y up.
Masonry here is laid stone by stone (stones()): every block is ten triangles and eight corners,
with a worn edge, its own height out of the wall and its own colour, so joints are real."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import props as P
from props import Mesh, KitMesh, tn, vary, dye, rope, sag, leaf, nails, chain, hoop, disc, blob, coarse, noise3, fbm3, unit, rot_x, rot_y, rot_z, pi, tau, UP, BURLAP, CREAM

LIME = np.array([.70, .665, .585])              # tint of fresh cut limestone on the "cut" skin
GREY = np.array([.60, .60, .585])               # granite
WOOD = 1.7                                      # new timber; old is about .8


# --- masonry -----------------------------------------------------------------------------------
def stones(m, Q, out=.012, ch=.022, skin="cut", tint=LIME, var=.15, grime=0.0, rough=.008, toward=None, hue=.03):
    """Blocks by their four corners Q (n,4,3) in the plane of the joints. toward (n,3) or (3,): the side they are seen from."""
    Q = np.asarray(Q, float).reshape(-1, 4, 3)
    if not len(Q): return
    N = np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    if toward is not None:
        bad = (N * np.broadcast_to(np.asarray(toward, float), N.shape)).sum(1) < 0; Q = Q.copy(); Q[bad] = Q[bad][:, ::-1]; N[bad] *= -1
    n, rng = len(Q), m.rng; e = np.roll(Q, -1, 1) - Q; L = np.maximum(np.linalg.norm(e, axis=2, keepdims=True), 1e-6); u = e / L
    inn = u - np.roll(u, 1, 1); c = np.minimum(ch * rng.uniform(.6, 1.7, (n, 4)), np.minimum(L[..., 0], np.roll(L[..., 0], 1, 1)) * .3)
    I = Q + inn * c[..., None] + N[:, None] * (out + rng.uniform(-1, 1, (n, 1, 1)) * rough + rng.uniform(-.35, .35, (n, 4, 1)) * rough)
    nb = N[:, None] - inn * .85; nb /= np.linalg.norm(nb, axis=2, keepdims=True); ni = np.repeat(N[:, None], 4, 1)
    x = u[:, :1]; y = np.cross(N, x[:, 0])[:, None]; o = rng.random((n, 1, 2)) * 3
    def uv(p): d = p - Q[:, :1]; return np.stack([(d * x).sum(2), (d * y).sum(2)], 2) + o
    U, V = uv(Q), uv(I); T, TN, TU = [], [], []
    for a, b, c_ in ((0, 1, 2), (0, 2, 3)): T.append(I[:, [a, b, c_]]); TN.append(ni[:, [a, b, c_]]); TU.append(V[:, [a, b, c_]])
    for i in range(4):
        j = (i + 1) % 4; T += [np.stack([Q[:, i], Q[:, j], I[:, j]], 1), np.stack([Q[:, i], I[:, j], I[:, i]], 1)]; TN += [np.stack([nb[:, i], nb[:, j], ni[:, j]], 1), np.stack([nb[:, i], ni[:, j], ni[:, i]], 1)]; TU += [np.stack([U[:, i], U[:, j], V[:, j]], 1), np.stack([U[:, i], V[:, j], V[:, i]], 1)]
    k = 1 + rng.uniform(-var, var, n); w = rng.uniform(-hue, hue, n); t = np.clip(np.asarray(tint)[None] * np.sqrt(k)[:, None] * np.stack([1 + w, np.ones(n), 1 - w], 1), 0, 1); T = np.concatenate(T)
    g = grime(T.reshape(-1, 3)).reshape(-1, 3) if callable(grime) else np.full((len(T), 3), float(grime)); m.tris(T, np.concatenate(TN), np.concatenate(TU), skin, np.tile(t, (10, 1)), g)

class Frame:
    """A flat face: x runs along U, y along V, seen from U x V."""
    def __init__(s, O, U=(1, 0, 0), V=(0, 1, 0)): s.O, s.U, s.V = (np.asarray(a, float) for a in (O, U, V))
    def __call__(s, x, y): return s.O + np.multiply.outer(x, s.U) + np.multiply.outer(y, s.V)

def split(rng, a, b, size):
    """Cut a..b into stones of about `size`."""
    n = max(1, round((b - a) / size)); x = np.linspace(a, b, n + 1); x[1:-1] += rng.uniform(-.2, .2, n - 1) * (b - a) / n; return x

def coursed(m, f, rows, size=.8, **k):
    """rows: (y0, y1, left at y0, left at y1, right at y0, right at y1). Ends may slope, to meet an arch."""
    Q = []
    for i, (y0, y1, a0, a1, b0, b1) in enumerate(rows):
        lo, hi = max(a0, a1), min(b0, b1)
        if max(b0 - a0, b1 - a1) < .06: continue
        x = split(m.rng, lo, hi, size * m.rng.uniform(.8, 1.25)) if hi - lo > size * .7 else np.array([lo, hi]); l, r = x.copy(), x.copy(); l[0], r[0], l[-1], r[-1] = a0, a1, b0, b1
        Q += [[f(l[j], y0), f(l[j + 1], y0), f(r[j + 1], y1), f(r[j], y1)] for j in range(len(x) - 1)]
    stones(m, Q, toward=np.cross(f.U, f.V), **k)

def plain_rows(rng, y0, y1, h, a, b): y = split(rng, y0, y1, h); return [(p, q, a, a, b, b) for p, q in zip(y[:-1], y[1:])]

def block(m, x0, x1, y0, y1, z0, z1, h=.46, size=.8, sides="xXzZ", top=False, **k):
    """A solid of coursed stone, corners bonded: every other course turns its long stones round the corner."""
    ys = split(m.rng, y0, y1, h); faces = {"Z": (Frame((0, 0, z1)), x0, x1), "z": (Frame((0, 0, z0), (-1, 0, 0)), -x1, -x0), "X": (Frame((x1, 0, 0), (0, 0, -1)), -z1, -z0), "x": (Frame((x0, 0, 0), (0, 0, 1)), z0, z1)}
    for s in sides: f, a, b = faces[s]; coursed(m, f, [(p, q, a, a, b, b) for p, q in zip(ys[:-1], ys[1:])], size, **k)
    if top: cap(m, x0, x1, z0, z1, y1, size, **k)

def cap(m, x0, x1, z0, z1, y, size=.8, up=True, **k):
    nx, nz = max(1, round((x1 - x0) / size)), max(1, round((z1 - z0) / size)); Z = np.linspace(z0, z1, nz + 1); Q = []
    for a, b in zip(Z[:-1], Z[1:]): X = split(m.rng, x0, x1, (x1 - x0) / nx); Q += [[(p, y, b), (q, y, b), (q, y, a), (p, y, a)] for p, q in zip(X[:-1], X[1:])]
    stones(m, Q, toward=(0, 1 if up else -1, 0), **k)

def moulding(m, line, prof, size=1.0, closed=False, **k):
    """Run a moulded course along line (points x,z; outside on the right hand). prof: (out, y) from bottom to top."""
    line = np.asarray(line, float); n = len(line); seg = list(zip(range(n - (0 if closed else 1)), [(i + 1) % n for i in range(n)])); d = [unit(line[j] - line[i]) for i, j in seg]; Q, W = [], []
    nr = [np.array([-q[1], q[0]]) for q in d]                                     # to the right of the way, seen from above with z down
    def corner(i, o):                                                            # mitred
        a, b = (nr[i - 1] if closed or i > 0 else nr[0]), (nr[i] if closed or i < n - 1 else nr[-1]); s = a + b; return line[i] + s * (o / max((s @ a), .2))
    for s, (i, j) in enumerate(seg):
        t = split(m.rng, 0, 1, size / max(np.linalg.norm(line[j] - line[i]), .01))
        for (o0, y0), (o1, y1) in zip(prof[:-1], prof[1:]):
            a0, b0, a1, b1 = corner(i, o0), corner(j, o0), corner(i, o1), corner(j, o1)
            for p, q in zip(t[:-1], t[1:]): c = [a0 + (b0 - a0) * p, a0 + (b0 - a0) * q, a1 + (b1 - a1) * q, a1 + (b1 - a1) * p]; Q.append([(v[0], y, v[1]) for v, y in zip(c, (y0, y0, y1, y1))]); W.append((nr[s][0] * (y1 - y0 + 1e-4), o0 - o1, nr[s][1] * (y1 - y0 + 1e-4)))
    stones(m, Q, toward=np.array(W), **k)

def arch(m, cx, cy, r, R, z0, z1, n=13, a0=0.0, a1=pi, faces=(1, -1), soffit=3, key=0.0, out=.028, squash=1.0, **k):
    """Voussoirs round (cx, cy) between radius r and R, from depth z0 to z1. key: how far the keystone stands out."""
    A = np.linspace(a1, a0, n + 1); c, s = np.cos(A), np.sin(A) * squash; Q, W = [], []; mid = n // 2
    for q in faces:
        z = z1 if q > 0 else z0
        for i in range(n): e = R; Q.append([(cx + r * c[i], cy + r * s[i], z), (cx + r * c[i + 1], cy + r * s[i + 1], z), (cx + e * c[i + 1], cy + e * s[i + 1], z), (cx + e * c[i], cy + e * s[i], z)]); W.append((0, 0, q))
    if key and Q: i = np.arange(len(Q)) % n == mid; stones(m, np.array(Q)[i], out + key, toward=np.array(W)[i], **{**k, "ch": .03}); Q, W = [q for q, t in zip(Q, i) if not t], [w for w, t in zip(W, i) if not t]
    stones(m, Q, out, toward=np.array(W) if W else None, **k); Q, W = [], []
    if soffit:
        for i in range(n):
            Z = split(m.rng, z0 - .02, z1 + .02, (z1 - z0) / soffit); Z[1:-1] += (.12 if i % 2 else -.12) * (soffit > 1)
            for p, q in zip(Z[:-1], Z[1:]): Q.append([(cx + r * c[i], cy + r * s[i], p), (cx + r * c[i + 1], cy + r * s[i + 1], p), (cx + r * c[i + 1], cy + r * s[i + 1], q), (cx + r * c[i], cy + r * s[i], q)]); W.append((-(c[i] + c[i + 1]), -(s[i] + s[i + 1]), 0))
        stones(m, Q, .004, toward=np.array(W), **k)

def spandrel(m, half, cy, R, y1, z0, z1, h=.45, size=.8, cx=0.0, faces=(1, -1), squash=1.0, **k):
    """Courses between neighbouring arches, from the springing cy up to y1."""
    for q in faces:
        f = Frame((cx, 0, z1 if q > 0 else z0), (q, 0, 0)); top = cy + R * squash; y = np.concatenate([split(m.rng, cy, top, h), split(m.rng, top, y1, h)[1:] if y1 - top > .16 else []]); y[-1] = y1; X = lambda v: math.sqrt(max(R * R - ((v - cy) / squash) ** 2, 0)); rows = []
        for a, b in zip(y[:-1], y[1:]):
            if a >= top - .01: rows.append((a, b, -half, -half, half, half))
            else: rows += [(a, b, -half, -half, -X(a), -X(b)), (a, b, X(a), X(b), half, half)]
        coursed(m, f, rows, size, **k); g = np.linspace(-half, half, 17); lo = cy + np.sqrt(np.maximum(R * R - g * g, 0)) * squash - .05; U = np.stack([f(g, lo) - np.array([0, 0, q * .012]), f(g, np.full(17, y1)) - np.array([0, 0, q * .012])]); m.grid(U, U[..., :2], "cut", LIME * .62, flip=q > 0)

def weather(y0=0.0, tops=(), foot=.55, reach=1.5, base=.10, under=.34):
    """Dirt by height: splashed foot, streaks under each course in tops."""
    def g(p):
        y = p[:, 1]; n = noise3(p * [1.7, .35, 1.7], 1.0, 77) * .5 + .5; a = base + np.clip(1 - (y - y0) / reach, 0, 1) ** 1.4 * foot
        for t in tops: a = a + np.where(y < t + .02, np.clip(1 - (t - y) / 1.1, 0, 1), 0) * under * (n * 1.5)
        return np.clip(a * (.55 + .9 * n), 0, .85)
    return g

def around_boxes(*boxes):
    m = Mesh(1)
    for x0, x1, y0, y1, z0, z1 in boxes: m.slab(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))
    return m

RECT = lambda x, z: [(-x, z), (x, z), (x, -z), (-x, -z)]


# --- the aqueduct: three tiers, six-metre bays, 17 metres high ------------------------------------
# Heights are measured from the plateau, z from the middle of the wall.
Y1, Y2, Y3, YC = 7.0, 13.2, 15.62, 16.55          # top of each tier, and of the channel's walls
S1, S2, S3 = 3.4, 9.7, 14.12                      # springing of the arches
D1, D2, D3 = 1.30, 1.05, .76                      # half the thickness of each tier
CORNICE = lambda y, k=1.0: [(0, y - .46 * k), (.07 * k, y - .42 * k), (.07 * k, y - .32 * k), (.22 * k, y - .17 * k), (.25 * k, y - .14 * k), (.25 * k, y)]
IMPOST = lambda y, k=1.0: [(0, y - .30 * k), (.10 * k, y - .20 * k), (.10 * k, y - .02), (.0, y)]

def aq_pier(deep=False):
    m = Mesh(11 + deep); w = .65; g = weather(-.6, (S1 - .3,), .6)
    if not deep:
        block(m, -w - .22, w + .22, -2.5, .42, -D1 - .24, D1 + .24, .48, .9, grime=g); moulding(m, RECT(w, D1), [(.22 + .02, .42), (.22, .50), (.05, .60), (0, .62)], .8, True, grime=g); block(m, -w, w, .62, S1 - .30, -D1, D1, .46, .78, grime=g)
    else:
        g = weather(-8.6, (S1 - .3, -1.0), .7, 3.2, .14)
        block(m, -w - .55, w + .55, -9.4, -5.2, -D1 - .75, D1 + .75, .55, 1.0, grime=g); moulding(m, RECT(w, D1), [(.57, -5.2), (.55, -5.08), (.30, -4.80), (.28, -4.76)], .9, True, grime=g)
        block(m, -w - .28, w + .28, -4.76, -1.0, -D1 - .28, D1 + .28, .50, .9, grime=g); moulding(m, RECT(w, D1), [(.28, -1.0), (.36, -.92), (.36, -.80), (.05, -.66), (0, -.64)], .9, True, grime=g); block(m, -w, w, -.64, S1 - .30, -D1, D1, .46, .78, grime=g)
        for q in (-1, 1):                                            # cutwaters
            z0, z1 = q * (D1 + .75), q * (D1 + 2.0); a = w + .5; y = split(m.rng, -9.4, -4.4, .55); W = []; Q = []
            for p, r in zip(y[:-1], y[1:]):
                for e in (-1, 1): Q.append([(e * a, p, z0), (0, p, z1), (0, r, z1), (e * a, r, z0)]); W.append((e, 0, q * .5))
            for e in (-1, 1): Q.append([(e * a, -4.4, z0), (0, -4.4, z1), (0, -3.3, z0 - q * .45), (e * a * .5, -3.8, z0 - q * .45)]); W.append((e, 1, q))
            stones(m, Q, toward=np.array(W), tint=LIME, grime=g)
    moulding(m, RECT(w, D1), IMPOST(S1), .9, True, grime=g); m.flat([(-w, S1 - .01, -D1), (w, S1 - .01, -D1), (w, S1 - .01, D1), (-w, S1 - .01, D1)], (0, 1, 0), "cut", LIME); return m

def aq_arch():
    m = Mesh(21); g = weather(-9, (Y1 - .46,), 0); arch(m, 0, S1, 2.35, 2.96, -D1, D1, 15, soffit=3, key=.10, grime=.12); spandrel(m, 3, S1, 2.96, Y1 - .46, -D1, D1, .46, .85, grime=g)
    for q in (-1, 1): moulding(m, [(-3 * q, q * D1), (3 * q, q * D1)], CORNICE(Y1) + [(-.45, Y1 + .02)], 1.0, grime=.28)
    m.flat([(-3, Y1, -1), (3, Y1, -1), (3, Y1, 1), (-3, Y1, 1)], (0, 1, 0), "flags", (.6, .57, .5), grime=.35); return m

def aq_pier2():
    m = Mesh(31); w = .60; g = weather(Y1, (S2 - .3,), .5, 1.0); block(m, -w - .10, w + .10, Y1, Y1 + .42, -D2 - .08, D2 + .08, .42, .8, grime=g); moulding(m, RECT(w, D2), [(.10, Y1 + .42), (0, Y1 + .52)], .8, True, grime=g); block(m, -w, w, Y1 + .52, S2 - .3, -D2, D2, .45, .72, grime=g); moulding(m, RECT(w, D2), IMPOST(S2), .9, True, grime=g); return m

def aq_arch2():
    m = Mesh(41); g = weather(-9, (Y2 - .46,), 0); arch(m, 0, S2, 2.40, 2.96, -D2, D2, 15, soffit=2, key=.10, grime=.12); spandrel(m, 3, S2, 2.96, Y2 - .46, -D2, D2, .46, .85, grime=g)
    for q in (-1, 1): moulding(m, [(-3 * q, q * D2), (3 * q, q * D2)], CORNICE(Y2) + [(-.40, Y2 + .02)], 1.0, grime=.28)
    m.flat([(-3, Y2, -.8), (3, Y2, -.8), (3, Y2, .8), (-3, Y2, .8)], (0, 1, 0), "flags", (.6, .57, .5), grime=.35); return m

def aq_top():
    """Three little arches a bay, and the water's own channel on top."""
    m = Mesh(51); g = weather(Y2, (Y3 - .32,), .45, .7); gg = weather(-9, (YC - .1,), 0, under=.5)
    for x in (-2, 0, 2): arch(m, x, S3, .72, .985, -D3, D3, 9, soffit=1, key=.05, out=.02, ch=.016, grime=.12); spandrel(m, 1, S3, .985, Y3 - .32, -D3, D3, .36, .6, x, grime=g)
    for a, b, s in ((-3, -2.72, "XzZ"), (-1.28, -.72, "xXzZ"), (.72, 1.28, "xXzZ"), (2.72, 3, "xzZ")):
        block(m, a, b, Y2, S3 - .16, -D3, D3, .36, .6, s, grime=g); block(m, a - (.05 if a > -3 else 0), b + (.05 if b < 3 else 0), S3 - .16, S3, -D3 - .05, D3 + .05, .2, .6, s, grime=.2)
    for q in (-1, 1):
        L = [(-3 * q, q * D3), (3 * q, q * D3)]; moulding(m, L, CORNICE(Y3, .68) + [(-.05, Y3 + .01)], .9, grime=.28); coursed(m, Frame((0, 0, q * (D3 - .06)), (q, 0, 0)), plain_rows(m.rng, Y3, YC - .14, .42, -3, 3), .95, grime=gg)
        moulding(m, [(-3 * q, q * (D3 - .06)), (3 * q, q * (D3 - .06))], [(0, YC - .14), (.09, YC - .11), (.09, YC), (-.36, YC + .01)], 1.1, grime=.3)
        coursed(m, Frame((0, 0, q * .42), (-q, 0, 0)), [(Y3 + .1, YC, -3, -3, 3, 3)], 1.2, tint=LIME * .8, grime=.45)
    m.flat([(-3, Y3 + .1, -.45), (3, Y3 + .1, -.45), (3, Y3 + .1, .45), (-3, Y3 + .1, .45)], (0, 1, 0), "plaster", dye("#7d7263", "plaster"), grime=.4); return m

def pyramid(m, x, z, y0, y1, over=.35, rows=7, **k):
    """A low roof of stone slabs; each course steps over the one below."""
    X, Z = x + over, z + over; t = np.linspace(0, .93, rows + 1); r = min(X, Z)
    for a, b in ((X, Z), ) :
        for i in range(rows):
            p, q = t[i], t[i + 1]; ya, yb = y0 + (y1 - y0) * p, y0 + (y1 - y0) * q; s0, s1 = 1 - p, 1 - q + .02
            for (ux, uz), (nx, nz), L, D in (((1, 0), (0, 1), X, Z), ((-1, 0), (0, -1), X, Z), ((0, -1), (1, 0), Z, X), ((0, 1), (-1, 0), Z, X)):
                n = max(1, round(2 * L * s0 / .75)); e = np.linspace(-1, 1, n + 1); Q = [[(ux * L * s0 * c + nx * D * s0, ya + .06, uz * L * s0 * c + nz * D * s0), (ux * L * s0 * d + nx * D * s0, ya + .06, uz * L * s0 * d + nz * D * s0), (ux * L * s1 * d + nx * D * s1, yb + .02, uz * L * s1 * d + nz * D * s1), (ux * L * s1 * c + nx * D * s1, yb + .02, uz * L * s1 * c + nz * D * s1)] for c, d in zip(e[:-1], e[1:])]
                stones(m, Q, .02, .02, toward=(nx, 1.2, nz), **k); lip = [[(c[0][0], c[0][1] - .08, c[0][2]), (c[1][0], c[1][1] - .08, c[1][2]), c[1], c[0]] for c in Q]; stones(m, lip, .0, .008, toward=(nx, 0, nz), **k)
    top = y0 + (y1 - y0) * .93; m.lathe([(.30, top - .05), (.30, top + .10), (.16, top + .20), (.12, top + .30), (.24, top + .44), (.27, top + .60), (.18, top + .76), (.0, top + .82)], 12, "cut", LIME, grime=.2)

def aq_tower_low():
    """The water tower at either end, 4.4 by 3.9: from 6 metres below the plateau up to the first cornice."""
    m = Mesh(61); x, z = 2.05, 1.80; g = weather(-5.2, (Y1 - .4,), .65, 2.6)
    block(m, -x - .30, x + .30, -6.4, -3.4, -z - .30, z + .30, .60, 1.2, grime=g); moulding(m, RECT(x, z), [(.30, -3.4), (.38, -3.32), (.38, -3.18), (.04, -2.98), (0, -2.96)], 1.2, True, grime=g)
    block(m, -x, x, -2.96, Y1 - .46, -z, z, .56, 1.15, grime=g); moulding(m, RECT(x, z), CORNICE(Y1) + [(-.6, Y1 + .02)], 1.3, True, grime=.28); m.flat([(-1.6, Y1, -1.4), (1.6, Y1, -1.4), (1.6, Y1, 1.4), (-1.6, Y1, 1.4)], (0, 1, 0), "flags", (.6, .57, .5), grime=.35); niche(m, z, 1.0, 4.4, g); return m

def niche(m, z, y0, yi, g, r=.80):
    """A blind arch on the two free sides."""
    for q in (-1, 1):
        zz = q * (z + .10); lo, hi = sorted((q * (z - .02), zz)); arch(m, 0, yi, r, r + .34, lo, hi, 9, faces=(q,), soffit=1, key=.05, grime=.15)
        for e in (-1, 1): block(m, e * (r + .17) - .17, e * (r + .17) + .17, y0, yi, lo, hi, .50, .5, "xX" + ("Z" if q > 0 else "z"), grime=g)
        m.box((0, y0 - .09, q * (z + .10)), (2.6, .18, .34), "cut", LIME, None, .03, "x", .006, 1, .4); f = Frame((0, 0, q * (z + .022)), (q, 0, 0)); coursed(m, f, plain_rows(m.rng, y0, yi + r, .55, -r, r), .8, out=.004, tint=LIME * .74, grime=.45)

def aq_tower_up():
    """The upper storeys, and an open lantern with the tank in it."""
    m = Mesh(62); x, z = 2.05, 1.80; g = weather(Y1 - 1, (Y2 - .4, 17.0), .5, 1.8)
    for a, b in ((Y1, Y2 - .46), (Y2, 15.2)): block(m, -x, x, a, b, -z, z, .56, 1.15, grime=g)
    moulding(m, RECT(x, z), CORNICE(Y2) + [(0, Y2 + .02)], 1.3, True, grime=.28); niche(m, z, Y1 + .9, 10.6, g); moulding(m, RECT(x, z), [(0, 15.2), (.10, 15.28), (.10, 15.42), (-.70, 15.44)], 1.2, True, grime=.25)
    for e in (-1, 1):                                                              # a stout pier at each corner, an arch each way
        for q in (-1, 1): block(m, e * 1.70 - .35, e * 1.70 + .35, 15.42, 17.0, q * 1.45 - .35, q * 1.45 + .35, .52, .7, grime=g)
    for q in (-1, 1):
        arch(m, 0, 17.0, 1.36, 1.72, q * 1.45 - .34, q * 1.45 + .34, 11, soffit=1, key=.05, squash=.55, grime=.15); spandrel(m, 2.05, 17.0, 1.72, 18.15, q * 1.45 - .35, q * 1.45 + .35, .4, .7, squash=.55, grime=g)
        with m.push((0, 0, 0), pi / 2): arch(m, 0, 17.0, 1.11, 1.46, q * 1.70 - .34, q * 1.70 + .34, 11, soffit=1, key=.05, squash=.55, grime=.15); spandrel(m, 1.8, 17.0, 1.46, 18.15, q * 1.70 - .35, q * 1.70 + .35, .4, .7, squash=.55, grime=g)
    moulding(m, RECT(x, z), [(0, 18.15), (.08, 18.2), (.08, 18.3), (.30, 18.48), (.30, 18.62), (.0, 18.64)], 1.2, True, grime=.25); pyramid(m, x, z, 18.62, 20.3, .30, 5, grime=.35, tint=GREY)
    m.flat([(-x, 18.16, -z), (x, 18.16, -z), (x, 18.16, z), (-x, 18.16, z)], (0, -1, 0), "boards", tn(.6)); block(m, -1.3, 1.3, 15.42, 15.95, -1.05, 1.05, .3, .8, grime=.3); m.flat([(-1.2, 15.96, -.95), (1.2, 15.96, -.95), (1.2, 15.96, .95), (-1.2, 15.96, .95)], (0, 1, 0), "smooth", dye("#16211f")); return m

def aq_foot():
    """The western tower's feet stand in the lake; three giant bamboo pipes climb out of the water to its tank."""
    m = Mesh(71); x, z = 2.05, 1.80; g = weather(-9.6, (), .8, 1.8, .16); block(m, -x - .75, x + .75, -13.5, -6.4, -z - .75, z + .75, .58, 1.1, grime=g); moulding(m, RECT(x, z), [(.75, -6.4), (.70, -6.30), (.34, -5.95), (.30, -5.93)], 1.0, True, grime=g)
    for i in range(3): bamboo(m, [(-x - 4.6, -13.2, -1.0 + i), (-x - 3.0, -9.0, -1.0 + i), (-x - 1.35, -4.4, -.80 + i * .8), (-x - .42, -1.6, -.62 + i * .62), (-x - .30, 6.0, -.55 + i * .55), (-x - .30, 15.7, -.5 + i * .5), (-x + .5, 16.05, -.45 + i * .45)], .15)
    for y in (-2.2, 1.6, 5.2, 9.2, 12.2, 14.9): m.bar((-x - .47, y, 0), (.05, .14, 1.9), "iron", vary(m, .8), None, .01, "z"); [m.bar((-x - .25, y, e * .93), (.46, .12, .05), "iron", vary(m, .8), None, .01, "x") for e in (-1, 1)]
    return m

def bamboo(m, path, r=.12, segs=7, gap=.85):
    """A pipe of giant bamboo: yellow-green, with a ring at every joint."""
    path = np.asarray(path, float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); n = max(3, int(d[-1] / gap)); t = np.linspace(0, d[-1], n); c = np.stack([np.interp(t, d, path[:, i]) for i in range(3)], 1)
    for _ in range(2): c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
    m.tube(c, r, segs, "smooth", dye("#a99a55"), caps=True, grime=.25)
    for i in range(1, n - 1): w = unit(c[i + 1] - c[i - 1]); X = unit(np.cross(w, [.3, .2, .9])); m.lathe([(r * 1.0, -.035), (r * 1.13, 0), (r * 1.0, .035)], segs, "smooth", dye("#7e7440"), c[i], np.column_stack([X, w, np.cross(X, w)]), grime=.3)

def aq_outlet():
    """Where the water comes down at the eastern end: an arched mouth, a basin and a stone gutter leading off. Set at the tower, ground at -4.95."""
    m = Mesh(81); G = -4.95; z = 2.10; g = weather(G, (), .6, 1.2, .16)
    arch(m, 0, G + 1.75, .62, 1.0, z - .1, z + .42, 9, soffit=1, key=.10, grime=.3)
    for e in (-1, 1): block(m, e * .81 - .19, e * .81 + .19, G - .3, G + 1.75, z - .1, z + .42, .42, .5, "xXZ", grime=g)
    m.box((0, G + 1.12, z + .30), (1.24, .22, .9), "cut", LIME, None, .04, "x", .008, 1, .6); m.flat([(-.62, G + 1.2, z - .02), (.62, G + 1.2, z - .02), (.62, G + 2.4, z - .02), (-.62, G + 2.4, z - .02)], (0, 0, 1), "smooth", dye("#0b0d0c"))
    A = np.linspace(0, pi, 15); R0, R1 = 2.35, 2.75; cz = z + .25                      # half-round basin
    ring = lambda r, y: np.stack([np.cos(A) * r, 0 * A + y, cz + np.sin(A) * r * .9], 1)
    for r, y0, y1, s in ((R1, G - .3, G + .62, 1), (R0, G + .04, G + .62, -1)):
        lo, hi = ring(r, y0), ring(r, y1); stones(m, [[lo[i], lo[i + 1], hi[i + 1], hi[i]] for i in range(14)], toward=np.stack([np.cos((A[1:] + A[:-1]) / 2) * s, 0 * A[1:], np.sin((A[1:] + A[:-1]) / 2) * s], 1), grime=g if s > 0 else .75, tint=LIME if s > 0 else LIME * .75)
    o, i_ = ring(R1 + .07, G + .62), ring(R0 - .05, G + .62); stones(m, [[o[i], o[i + 1], i_[i + 1], i_[i]] for i in range(14)], .10, .03, toward=(0, 1, 0), grime=.35); ou, ob = ring(R1 + .07, G + .72), ring(R1 + .07, G + .62); stones(m, [[ob[i], ob[i + 1], ou[i + 1], ou[i]] for i in range(14)], 0, .01, toward=np.stack([np.cos(A[1:]), 0 * A[1:], np.sin(A[1:])], 1), grime=.4)
    m.flat(np.concatenate([ring(R0, G + .05), [(0, G + .05, cz)]]), (0, 1, 0), "gravel", tn(.7), grime=.6)
    z0, z1 = cz + R1 * .9 - .1, cz + R1 * .9 + 9.0                                        # the gutter
    for e in (-1, 1):
        for a in np.arange(z0, z1, .9): m.box((e * .52, G + .02, a + .45), (.26, .42 + m.rng.uniform(0, .05), .88), "cut", np.clip(LIME * m.rng.uniform(.85, 1.02), 0, 1), rot_y(m.rng.uniform(-.02, .02)), .035, "z", .01, 1, .5)
    m.flat([(-.42, G + .02, z0), (.42, G + .02, z0), (.42, G + .02, z1), (-.42, G + .02, z1)], (0, 1, 0), "gravel", tn(.7), grime=.6); return m

# --- building it: centring, scaffold, crane, footings -----------------------------------------------
def pole(m, a, b, r=.042, v=1.15): a, b = np.asarray(a, float), np.asarray(b, float); m.tube([a, (a + b) / 2 + m.rng.uniform(-.015, .015, 3), b], [r * 1.05, r, r * .92], 6, "oak", vary(m, v, .2, .05))
def lash(m, at, r=.055): m.lathe([(r, -.04), (r * 1.15, 0), (r, .04)], 6, "linen", dye(BURLAP, "linen"), at, rot_z(.5))

def aq_centre():
    """The rainbow of timber an arch is laid on: three trussed ribs under close-set boards. Radius 2.33, standing on y=0 at the springing, 2.5 deep."""
    m = Mesh(91); r = 2.24; A = np.linspace(0, pi, 8)
    for z in (-1.02, 0, 1.02):
        for a, b in zip(A[:-1], A[1:]): m.beam((math.cos(a) * r, math.sin(a) * r, z), (math.cos(b) * r, math.sin(b) * r, z), .07, .20, tint=vary(m, WOOD), rough=.006, up=(math.cos((a + b) / 2), math.sin((a + b) / 2), 0))
        t = lambda a, b, w=.10: m.beam(a, b, w, .15, tint=vary(m, WOOD), rough=.008); t((-r, .06, z), (r, .06, z)); t((0, .1, z), (0, r - .05, z)); [t((0, .25, z + .02), (e * r * .70, r * .70, z + .02)) for e in (-1, 1)]; [t((e * 1.1, .1, z - .02), (e * 1.55, 1.5, z - .02), .08) for e in (-1, 1)]
    for a in np.linspace(.03, pi - .03, 25): m.bar((math.cos(a) * 2.33, math.sin(a) * 2.33, m.rng.uniform(-.04, .04)), (.045, .262, 2.62 + m.rng.uniform(-.08, .08)), "oak", vary(m, WOOD * 1.1), rot_z(a), .006, "z", .004)
    return m

def aq_shores():
    """Posts on wedges that carry a centring from the ground to the springing."""
    m = Mesh(92)
    for e in (-1, 1):
        for z in (-1.02, 0, 1.02): m.beam((e * 2.12, -2.6, z), (e * 2.12, S1 - .24, z), .17, .17, tint=vary(m, WOOD * .9), rough=.012); m.bar((e * 2.12, S1 - .17, z), (.34, .06, .22), "oak", vary(m, WOOD), rot_z(.06), .004); m.bar((e * 2.12, S1 - .11, z), (.34, .06, .22), "oak", vary(m, WOOD), rot_z(-.06), .004)
        m.beam((e * 2.12, S1 - .06, -1.25), (e * 2.12, S1 - .06, 1.25), .16, .12, tint=vary(m, WOOD)); m.beam((e * 2.05, .4, -1.0), (e * 2.05, 2.9, 1.0), .05, .14, tint=vary(m, WOOD)); m.beam((e * 2.19, 2.9, -1.0), (e * 2.19, .4, 1.0), .05, .14, tint=vary(m, WOOD))
    return m

def aq_stage():
    """One lift of scaffolding six metres long: boards at 3.1, rails, a ladder. Lifts stand on each other."""
    m = Mesh(93); H = 3.1; w = .62
    for x in (-2.9, -.97, .97, 2.9):
        for z in (-w, w): pole(m, (x, -.12, z), (x + m.rng.uniform(-.02, .02), H + .15, z), .05)
        pole(m, (x, H - .10, -w - .3), (x, H - .10, w + .3), .038); lash(m, (x, H - .12, w)); lash(m, (x, H - .12, -w))
    for z in (-w - .07, w + .07): pole(m, (-3.25, H - .18, z), (3.25, H - .18, z), .042); pole(m, (-3.2, H + .92, z), (3.2, H + .92, z), .034) if z > 0 else None
    pole(m, (-2.9, .1, w + .1), (-.97, H - .3, w + .1), .034); pole(m, (2.9, .1, w + .1), (.97, H - .3, w + .1), .034); pole(m, (-2.9, H - .3, -w - .1), (.97, .1, -w - .1), .034)
    for i in range(5): m.bar((m.rng.uniform(-.12, .12), H - .035, -w + .10 + i * .26), (6.3, .042, .235), "oak", vary(m, 1.5), rot_y(m.rng.uniform(-.006, .006)), .008, "x", .012, 5, .3)
    m.add(P.ladder(3, 3.9), (1.9, 0, w + .62), rot_x(-.17)); return m

def crane():
    """The great wheel: two men walk in it and a ton of limestone goes up. Lifts towards -z; the hook hangs 4.6 before the axle, the head is 9.4 high."""
    m = Mesh(94); t = lambda a, b, w=.2, h=.2, v=WOOD * .75: m.beam(a, b, w, h, tint=vary(m, v), rough=.012); ax, R = 2.35, 2.0
    for e in (-1, 1):
        t((e * 1.05, .13, -3.0), (e * 1.05, .13, 3.2), .26, .26); t((e * 1.05, .2, -1.35), (e * 1.05, ax + .1, -.05)); t((e * 1.05, .2, 1.35), (e * 1.05, ax + .1, .05)); t((e * 1.05, 1.1, -.86), (e * 1.05, 1.1, .86), .12, .16); m.box((e * 1.05, ax + .06, 0), (.24, .34, .46), "oak", vary(m, 1.0)); m.box((e * 1.18, ax, 0), (.03, .3, .3), "iron", vary(m, .8))
        t((e * 1.05, .3, -2.75), (e * .20, 9.2, -4.4), .20, .24); rope(m, [(e * .2, 9.05, -4.35), (e * 1.05, .3, 3.05)], .022); t((e * 1.05, .3, 2.6), (e * 1.05, ax - .1, .1), .14, .14)
    for z in (-2.8, -1.35, 1.35, 3.0): t((-1.35, .16, z), (1.35, .16, z), .22, .22)
    for y, z in ((2.6, -3.17), (5.0, -3.62), (7.2, -4.03)): h = 1.05 - (y - .3) * .0955; t((-h - .1, y, z), (h + .1, y, z), .12, .14)
    m.tube([(-1.35, ax, 0), (1.35, ax, 0)], .13, 10, "oak", vary(m, 1.0)); A = np.linspace(0, tau, 17)
    for x in (-.52, .52):
        for a, b in zip(A[:-1], A[1:]): m.beam((x, ax + math.sin(a) * R, math.cos(a) * R), (x, ax + math.sin(b) * R, math.cos(b) * R), .07, .20, tint=vary(m, WOOD), rough=.005, up=(0, math.sin((a + b) / 2), math.cos((a + b) / 2)))
        for i in range(4): a = i * pi / 4 + .2; c, s = math.cos(a) * R * .97, math.sin(a) * R * .97; m.beam((x + .03 * i - .05, ax - s, -c), (x + .03 * i - .05, ax + s, c), .06, .11, tint=vary(m, WOOD * .9), rough=.004)
    for a in np.linspace(0, tau, 45)[:-1]: m.bar((0, ax + math.sin(a) * R * .985, math.cos(a) * R * .985), (1.14, .035, .235), "oak", vary(m, WOOD * 1.05), rot_x(-a + pi / 2), .006, "x", .003)
    for i in range(9): q = np.linspace(0, tau, 11); m.tube(np.stack([0 * q + .68 + i * .036, ax + np.sin(q) * .155, np.cos(q) * .155], 1), .017, 5, "linen", dye(BURLAP, "linen"), caps=False)
    rope(m, [(.84, ax + .15, -.03), (.10, 9.1, -4.30)], .018); m.lathe([(.05, -.05), (.17, -.05), (.14, 0), (.17, .05), (.05, .05)], 14, "oak", vary(m, 1.2), (.08, 9.08, -4.42), rot_z(pi / 2)); m.tube([(-.3, 9.08, -4.42), (.3, 9.08, -4.42)], .035, 6, "iron", tn(.8))
    y = 5.3; rope(m, [(.08, 9.1, -4.60), (.08, y + 1.1, -4.60)], .018); m.tube([(.08, y + 1.12, -4.6), (.08, y + .95, -4.6)], .03, 6, "iron", tn(.8))                                   # the stone in its sling
    for e in (-1, 1): m.tube([(.08, y + .98, -4.6), (.08 + e * .42, y + .52, -4.6), (.08 + e * .46, y + .02, -4.6), (.08 + e * .30, y - .05, -4.6)], .016, 5, "linen", dye(BURLAP, "linen"), caps=False)
    KitMesh.box(m, (.08, y + .24, -4.6), (.90, .50, .62), "cut", np.clip(LIME * 1.05, 0, 1), rot_y(.12), .025, "x", .012, 2, .05); return m

def aq_stub():
    """A pier just begun: the footing course, a few stones set, mortar and tools."""
    m = Mesh(95); g = weather(-.4, (), .5, .8); block(m, -.92, .92, -1.4, .30, -1.62, 1.62, .42, .85, top=True, grime=g); block(m, -.65, .65, .30, .75, -1.3, .35, .45, .75, top=True, grime=g)
    for x, z, a in ((1.75, .7, .3), (1.9, -.6, 1.3), (-1.7, 1.4, -.4)): KitMesh.box(m, (x, .2, z), (.78, .42, .5), "cut", np.clip(vary(m, 1) / .5 * LIME, 0, 1), rot_y(a), .025, "x", .012, 2, .15)
    for e in (-1, 1): m.beam((e * 1.12, -.6, 1.75), (e * 1.12, 1.35, 1.75), .06, .06, tint=vary(m, WOOD)); m.beam((e * 1.12, -.6, -1.75), (e * 1.12, 1.35, -1.75), .06, .06, tint=vary(m, WOOD))
    for z in (-1.75, 1.75): m.tube([(-1.12, 1.2, z), (0, 1.19, z), (1.12, 1.2, z)], .004, 4, "linen", dye("#efe8d6", "linen"), caps=False)
    m.box((-1.95, .12, -.3), (.55, .20, .95), "oak", vary(m, 1.2), rot_y(.2)); m.slab((-1.95, .205, -.3), (.45, .06, .85), "smooth", dye("#b9b3a4"), rot_y(.2)); return m

def ashlar_pile(seed=0, n=(5, 4, 2)):
    """Dressed blocks from the quarry on their bearers."""
    m = Mesh(seed + 96); y = .10; [m.beam((x, .05, -.6), (x, .05, .6), .12, .10, tint=vary(m, .8), grime=.4) for x in (-1.2, 0, 1.2)]
    for j, k in enumerate(n):
        for i in range(k):
            for z in (-.3, .3):
                if j == len(n) - 1 and z > 0: continue
                KitMesh.box(m, ((i - (k - 1) / 2) * .78 + m.rng.uniform(-.03, .03), y + .20, z + m.rng.uniform(-.03, .03)), (.74, .40, .52), "cut", np.clip(LIME * m.rng.uniform(.9, 1.08), 0, 1), rot_y(m.rng.uniform(-.05, .05)), .022, "x", .012, 1, .2)
        y += .41
    for i in range(16): r = m.rng.uniform(.04, .12); m.stone((m.rng.uniform(-2.2, 2.2), r * .3, m.rng.uniform(.8, 1.3) * m.rng.choice([-1, 1])), (r * 1.5, r, r * 1.2), "cut", np.clip(LIME * 1.05, 0, 1), rot_y(m.rng.uniform(0, 6)), 2, .2, .5)
    return m

#MORE

# --- writing them out ---------------------------------------------------------------------------
def bays(*tiers):
    """What stands around one bay of the aqueduct, as plain blocks, for the light."""
    b = []
    for k in tiers:
        for i in (-9, -3, 3, 9):
            if k == 1: b += [(i - .65, i + .65, -1, S1, -D1, D1)]
            if k == 2: b += [(i - .6, i + .6, Y1, S2, -D2, D2)]
            if k == 3: b += [(i - .28 + j, i + .28 + j, Y2, S3, -D3, D3) for j in (0, 2, 4) if i < 9]
        if k == 1: b += [(-12, 12, S1 + 2.6, Y1, -D1, D1)]
        if k == 2: b += [(-12, 12, S2 + 2.6, Y2, -D2, D2)]
        if k == 3: b += [(-12, 12, S3 + .8, Y3 + .8, -D3, D3)]
    return b

WORKS = {
    "aq_pier": (aq_pier, dict(ground=0, around=lambda: around_boxes((-12, 12, S1 + 2.6, Y1, -D1, D1), (-6.65, -5.35, -1, S1, -D1, D1), (5.35, 6.65, -1, S1, -D1, D1)))),
    "aq_pier_deep": (lambda: aq_pier(True), dict(around=lambda: around_boxes((-12, 12, S1 + 2.6, Y1, -D1, D1), (-60, 60, -9.6, -9.4, -60, 60)))),
    "aq_arch": (aq_arch, dict(ground=0, around=lambda: around_boxes(*bays(1, 2), (-9, -3, S1 + 2.6, Y1, -D1, D1), (3, 9, S1 + 2.6, Y1, -D1, D1)))),
    "aq_pier2": (aq_pier2, dict(around=lambda: around_boxes((-12, 12, 6, Y1, -D1 - .2, D1 + .2), (-12, 12, S2 + 2.6, Y2, -D2, D2)))),
    "aq_arch2": (aq_arch2, dict(around=lambda: around_boxes((-12, 12, 6, Y1, -D1 - .2, D1 + .2), *bays(2, 3)[:4], *bays(3)))),
    "aq_top": (aq_top, dict(around=lambda: around_boxes((-12, 12, Y2 - .4, Y2, -D2 - .2, D2 + .2)))),
    "aq_tower_low": (aq_tower_low, dict(ground=-5)), "aq_tower_up": (aq_tower_up, dict(around=lambda: around_boxes((-2.3, 2.3, 5, Y1, -2, 2)))), "aq_foot": (aq_foot, dict(around=lambda: around_boxes((-2.05, 2.05, -6.4, 19, -1.8, 1.8)))), "aq_outlet": (aq_outlet, dict(ground=-5, around=lambda: around_boxes((-2.2, 2.2, -6, 15, -1.9, 1.9)))),
    "aq_centre": (aq_centre, {}), "aq_shores": (aq_shores, dict(ground=0)), "aq_stage": (aq_stage, dict(ground=0)), "crane": (crane, dict(ground=0)), "aq_stub": (aq_stub, dict(ground=0)), "ashlar_pile": (ashlar_pile, dict(ground=0)),
#LIST
}

if __name__ == "__main__":
    want = sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] != "all" else list(WORKS); want = [k for k in WORKS if any(k == w or (w.endswith("_") and k.startswith(w)) for w in want)]; total = 0
    for id_ in want:
        fn, o = WORKS[id_]; m = fn(); o = {"rays": 72, **o}; a = o.pop("around", None); p = m.arrays()[0]; lo, hi = p.min(0), p.max(0); n = m.save(id_, around=a() if a else None, **o); total += n
        print(f"{id_:16s} {n:6d} tris   {hi[0] - lo[0]:.2f} x {hi[1] - lo[1]:.2f} x {hi[2] - lo[2]:.2f}", flush=True)
    print(total, "triangles")
