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

LIME = np.array([.735, .675, .58])              # tint of fresh cut limestone on the "cut" skin
GREY = np.array([.60, .60, .585])               # granite
WOOD = 1.7                                      # used timber; old is about .8

def pine(m, v=1.0): return np.clip(vary(m, 3.0 * v, .16, .03) * [1.06, .96, .80], 0, 1)      # timber sawn this month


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

def arch(m, cx, cy, r, R, z0, z1, n=13, a0=0.0, a1=pi, faces=(1, -1), soffit=3, key=0.0, out=.028, squash=1.0, back=0, **k):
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
    if back:
        Z = np.linspace(z0, z1, back + 1); stones(m, [[(cx + R * c[i], cy + R * s[i], p), (cx + R * c[i + 1], cy + R * s[i + 1], p), (cx + R * c[i + 1], cy + R * s[i + 1], q), (cx + R * c[i], cy + R * s[i], q)] for i in range(n) for p, q in zip(Z[:-1], Z[1:])], out, toward=np.repeat(np.stack([c[1:] + c[:-1], s[1:] + s[:-1], 0 * c[1:]], 1), back, 0), **k)

def spandrel(m, half, cy, R, y1, z0, z1, h=.45, size=.8, cx=0.0, faces=(1, -1), squash=1.0, **k):
    """Courses between neighbouring arches, from the springing cy up to y1."""
    for q in faces:
        f = Frame((cx, 0, z1 if q > 0 else z0), (q, 0, 0)); top = cy + R * squash; y = np.concatenate([split(m.rng, cy, top, h), split(m.rng, top, y1, h)[1:] if y1 - top > .16 else []]); y[-1] = y1; X = lambda v: math.sqrt(max(R * R - ((v - cy) / squash) ** 2, 0)); rows = []
        for a, b in zip(y[:-1], y[1:]):
            if a >= top - .01: rows.append((a, b, -half, -half, half, half))
            else: rows += [(a, b, -half, -half, -X(a), -X(b)), (a, b, X(a), X(b), half, half)]
        coursed(m, f, rows, size, **k); g = np.linspace(-half, half, 17); lo = cy + np.sqrt(np.maximum(R * R - g * g, 0)) * squash - .05; U = np.stack([f(g, lo) - np.array([0, 0, q * .012]), f(g, np.full(17, y1)) - np.array([0, 0, q * .012])]); m.grid(U, U[..., :2], "cut", LIME * .62, flip=q > 0)

def weather(y0=0.0, tops=(), foot=.55, reach=1.5, base=.05, under=.34):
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
        for a, b in zip(A[:-1], A[1:]): m.beam((math.cos(a) * r, math.sin(a) * r, z), (math.cos(b) * r, math.sin(b) * r, z), .07, .20, tint=pine(m), rough=.006, up=(math.cos((a + b) / 2), math.sin((a + b) / 2), 0))
        t = lambda a, b, w=.10: m.beam(a, b, w, .15, tint=pine(m), rough=.008); t((-r, .06, z), (r, .06, z)); t((0, .1, z), (0, r - .05, z)); [t((0, .25, z + .02), (e * r * .70, r * .70, z + .02)) for e in (-1, 1)]; [t((e * 1.1, .1, z - .02), (e * 1.55, 1.5, z - .02), .08) for e in (-1, 1)]
    for a in np.linspace(.03, pi - .03, 25): m.bar((math.cos(a) * 2.33, math.sin(a) * 2.33, m.rng.uniform(-.04, .04)), (.045, .262, 2.62 + m.rng.uniform(-.08, .08)), "oak", pine(m, 1.05), rot_z(a), .006, "z", .004)
    return m

def aq_shores():
    """Posts on wedges that carry a centring from the ground to the springing."""
    m = Mesh(92)
    for e in (-1, 1):
        for z in (-1.02, 0, 1.02): m.beam((e * 2.12, -2.6, z), (e * 2.12, S1 - .24, z), .17, .17, tint=pine(m, .8), rough=.012); m.bar((e * 2.12, S1 - .17, z), (.34, .06, .22), "oak", pine(m), rot_z(.06), .004); m.bar((e * 2.12, S1 - .11, z), (.34, .06, .22), "oak", pine(m), rot_z(-.06), .004)
        m.beam((e * 2.12, S1 - .06, -1.25), (e * 2.12, S1 - .06, 1.25), .16, .12, tint=pine(m)); m.beam((e * 2.05, .4, -1.0), (e * 2.05, 2.9, 1.0), .05, .14, tint=pine(m)); m.beam((e * 2.19, 2.9, -1.0), (e * 2.19, .4, 1.0), .05, .14, tint=pine(m))
    return m

def aq_stage():
    """One lift of scaffolding six metres long: boards at 3.1, rails, a ladder. Lifts stand on each other."""
    m = Mesh(93); H = 3.1; w = .62
    for x in (-2.9, -.97, .97, 2.9):
        for z in (-w, w): pole(m, (x, -.12, z), (x + m.rng.uniform(-.02, .02), H + .15, z), .05)
        pole(m, (x, H - .10, -w - .3), (x, H - .10, w + .3), .038); lash(m, (x, H - .12, w)); lash(m, (x, H - .12, -w))
    for z in (-w - .07, w + .07): pole(m, (-3.25, H - .18, z), (3.25, H - .18, z), .042); pole(m, (-3.2, H + .92, z), (3.2, H + .92, z), .034) if z > 0 else None
    pole(m, (-2.9, .1, w + .1), (-.97, H - .3, w + .1), .034); pole(m, (2.9, .1, w + .1), (.97, H - .3, w + .1), .034); pole(m, (-2.9, H - .3, -w - .1), (.97, .1, -w - .1), .034)
    for i in range(5): m.bar((m.rng.uniform(-.12, .12), H - .035, -w + .10 + i * .26), (6.3, .042, .235), "oak", pine(m, .8), rot_y(m.rng.uniform(-.006, .006)), .008, "x", .012, 5, .3)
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


# --- the icehouse -------------------------------------------------------------------------------------
# Inside: 8.5 wide, 11.4 long. A low barrel vault on ribs springs from 1.5 and crowns at 4.4.
IX, IZ, OX, OZ, SP = 4.25, 5.70, 5.36, 6.34, 1.5
VR = (IX ** 2 + 2.9 ** 2) / 5.8; VC = SP + 2.9 - VR; VA = math.asin((SP - VC) / VR)

def behind(m, z, q, x0, x1, low, high, tint, n=25):
    """Dark mortar behind a wall with a round top, so no daylight shows between its stones."""
    x = np.linspace(x0, x1, n); G = np.stack([np.stack([x, np.vectorize(f)(x) * 1.0, 0 * x + z], 1) for f in (low, high)]); m.grid(G, G[..., :2], "cut", tint, flip=q > 0, grime=.3)

def ice_footing():
    """Oak sills in a lime-lined trench, pegs and a chalked line: the plan on the ground."""
    m = Mesh(101)
    for e in (-1, 1):
        for i in range(3): m.beam((e * 5.0, .13, -6 + 4 * i + .03), (e * 5.0, .13, -2 + 4 * i - .03), .24, .26, tint=vary(m, WOOD), rough=.012, step=.7, grime=.25)
        for i in range(2): m.beam((e * (1.7 + 1.7 * i), .13, 6.0), (e * (3.35 + 1.7 * i), .13, 6.0), .24, .26, tint=vary(m, WOOD), rough=.012, grime=.25)
    for i in range(3): m.beam((-5 + 10 / 3 * i + .03, .13, -6), (-5 + 10 / 3 * (i + 1) - .03, .13, -6), .24, .26, tint=vary(m, WOOD), rough=.012, grime=.25)
    rubble(m, [(-5, -6), (-5, 6), (-1.7, 6)], .30, 30, .20); rubble(m, [(1.7, 6), (5, 6), (5, -6), (-5, -6)], .30, 40, .20)
    for x, z in ((-5.7, 6.7), (5.7, 6.7), (5.7, -6.7), (-5.7, -6.7)): m.beam((x, -.1, z), (x, .72, z), .05, .05, tint=vary(m, WOOD))
    for a, b in (((-5.7, 6.7), (5.7, 6.7)), ((5.7, 6.7), (5.7, -6.7)), ((5.7, -6.7), (-5.7, -6.7)), ((-5.7, -6.7), (-5.7, 6.7))): m.tube(sag((a[0], .62, a[1]), (b[0], .62, b[1]), .03, 4), .004, 4, "linen", dye("#efe8d6", "linen"), caps=False)
    return m

def rubble(m, line, wide, n, size=.16, skin="cut", tint=None):
    """Broken stone tipped along a line on the ground."""
    line = np.asarray(line, float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    for t in m.rng.uniform(0, d[-1], n): x, z = (np.interp(t, d, line[:, i]) + m.rng.normal(0, wide * .5) for i in (0, 1)); r = size * m.rng.uniform(.5, 1.5); m.stone((x, r * .22, z), (r * 1.4, r * .8, r * 1.1), skin, np.clip((GREY if tint is None else tint) * m.rng.uniform(.75, 1.1), 0, 1), rot_y(m.rng.uniform(0, 6)), 2, .2, .5, .3)

def ice_skins(m, h, front=True, jag=0.0):
    """The double walls to height h: two skins of granite with straw and clay rammed between."""
    g = weather(0, (), .6, .9); k = dict(grime=g, tint=GREY)
    def wall(x0, x1, z0, z1, s):
        block(m, x0, x1, 0, h, z0, z1, .38, .82, s, **k)
    for e in (-1, 1):
        a, b = sorted((e * OX, e * (OX - .36))); wall(a, b, -OZ, OZ, "X" if e > 0 else "x"); a, b = sorted((e * IX, e * (IX + .36))); wall(a, b, -IZ, IZ, "x" if e > 0 else "X")
    wall(-OX, OX, -OZ, -OZ + .36, "z"); wall(-IX, IX, -IZ - .3, -IZ, "Z")
    if front:
        for e in (-1, 1): a, b = sorted((e * 1.6, e * OX)); wall(a, b, IZ - .02, OZ, "Zz" + ("x" if e > 0 else "X"))

def ice_low():
    """Stage two: the walls waist high, straw going in between the skins."""
    m = Mesh(102); h = 1.0; ice_skins(m, h); T = lambda x0, x1, z0, z1: (cap(m, x0, x1, z0, z1, h, .75, grime=.15, tint=GREY))
    for e in (-1, 1):
        a, b = sorted((e * OX, e * (OX - .36))); T(a, b, -OZ, OZ); a, b = sorted((e * IX, e * (IX + .36))); T(a, b, -IZ, IZ); a, b = sorted((e * (IX + .36), e * (OX - .36))); straw(m, a, b, -IZ, IZ, h - .10); a, b = sorted((e * 1.6, e * OX)); T(a, b, IZ, OZ)
    T(-OX, OX, -OZ, -OZ + .36); T(-IX, IX, -IZ - .3, -IZ)
    for x, z, a in ((-5.9, 2.2, .3), (-5.95, -1.4, 1.2), (6.0, 3.1, -.4)): KitMesh.box(m, (x, .2, z), (.72, .40, .5), "cut", np.clip(GREY * m.rng.uniform(.9, 1.1), 0, 1), rot_y(a), .025, "x", .014, 2, .15)
    for z in (-3.2, 1.8): m.add(P.sack(int(z) + 9, state="open", fill="grain"), (5.95, 0, z)); 
    rubble(m, [(-5.8, -5), (-5.8, 5)], .3, 24, .11); return m

def straw(m, x0, x1, z0, z1, y, n=12, tint=(.62, .60, .5)):
    """A bed of straw, tousled."""
    U, W = np.meshgrid(np.linspace(x0, x1, 4), np.linspace(z0, z1, max(3, int((z1 - z0) / .35))), indexing="ij"); q = np.stack([U.ravel(), 0 * U.ravel(), W.ravel()], 1); Y = y + .055 * noise3(q, 2.3, 9).reshape(U.shape); m.grid(np.stack([U, Y, W], 2), np.stack([U, W], 2), "straw", tint, flip=True)
    with m.push(((x0 + x1) / 2, y - .02, (z0 + z1) / 2)): P._wisps(m, n, (abs(x1 - x0) / 2, .07, abs(z1 - z0) / 2))

def ice_shell():
    """The finished masonry: walls, ribbed vault, the front with its arched door, floor and drain. Lit from the door, the vent and three lanterns."""
    m = Mesh(103); k = dict(grime=.10, tint=GREY); ice_skins(m, SP, False); g = weather(0, (), .6, 1.0)
    arch(m, 0, VC, VR, VR + .5, -IZ, IZ, 19, VA, pi - VA, faces=(), soffit=13, back=0, **k)
    for z in np.linspace(-4.75, 4.75, 5): arch(m, 0, VC, VR - .20, VR, z - .26, z + .26, 15, VA + .02, pi - VA - .02, soffit=1, out=.02, **{**k, "tint": GREY * 1.08}); [block(m, *sorted((e * (IX - .22), e * IX)), 0, SP + .12, z - .26, z + .26, .5, .6, "zZ" + ("x" if e > 0 else "X"), grime=.2, tint=GREY * 1.05) for e in (-1, 1)]
    half = lambda y: OX if y <= 2.5 else math.sqrt(max(FR ** 2 - (y - FC) ** 2, 0)); front(m, IZ, OZ, half, 5.25, 1.6, 1.75, g)                      # front
    f = Frame((0, 0, -IZ), (1, 0, 0)); H = lambda y: IX if y <= SP else math.sqrt(max(VR ** 2 - (y - VC) ** 2, 0)); y = np.concatenate([split(m.rng, SP, SP + 2.1, .42), np.linspace(SP + 2.1, SP + 2.9, 6)[1:]]); coursed(m, f, [(a, b, -H(a), -H(b), H(a), H(b)) for a, b in zip(y[:-1], y[1:])], .85, **k); behind(m, -IZ - .01, 1, -IX, IX, lambda x: SP, lambda x: VC + math.sqrt(VR ** 2 - x * x), GREY * .7)
    for e in (-1, 1):                                                          # wing walls hold the bank back at the front; the skins run up behind them
        block(m, *sorted((e * (OX - .36), e * OX)), SP, 1.98, 4.9, OZ, .40, .82, "X" if e > 0 else "x", grime=.3, tint=GREY); W = lambda y: OX + (8.35 - OX) * float(np.clip((2.45 - y) / 2.15, 0, 1)); ys = split(m.rng, 0, 2.45, .36)
        for q, z in ((1, OZ - .08), (-1, OZ - .50)): coursed(m, Frame((0, 0, z), (q, 0, 0)), [(a, b, OX - .02, OX - .02, W(a), W(b)) if e * q > 0 else (a, b, -W(a), -W(b), -OX + .02, -OX + .02) for a, b in zip(ys[:-1], ys[1:])], .75, grime=g, tint=GREY)
        n = 5; t = np.linspace(0, 1, n + 1); X = (OX - .04 + (8.45 - OX) * t) * e; Y = 2.47 - 2.12 * t; stones(m, [[(X[i], Y[i] + .02, OZ), (X[i + 1], Y[i + 1] + .02, OZ), (X[i + 1], Y[i + 1] + .02, OZ - .58), (X[i], Y[i] + .02, OZ - .58)] for i in range(n)], .10, .035, toward=(0, 1, 0), grime=.4, tint=GREY * 1.05); [stones(m, [[(X[i], Y[i] - .02, zz), (X[i + 1], Y[i + 1] - .02, zz), (X[i + 1], Y[i + 1] + .11, zz), (X[i], Y[i] + .11, zz)] for i in range(n)], 0, .012, toward=(0, 0, qq), grime=.4, tint=GREY * 1.05) for zz, qq in ((OZ, 1), (OZ - .58, -1))]
        block(m, *sorted((e * 8.25, e * 8.72)), 0, .42, OZ - .60, OZ + .02, .4, .6, "xXzZ", top=True, grime=.45, tint=GREY)
    cap(m, -IX, IX, -IZ, OZ, .02, .95, grime=.35, tint=GREY * .9); m.box((0, .035, 0), (.18, .02, 11), "smooth", dye("#4a504d")); [m.box((e * .14, .05, -.0), (.10, .07, 11.2), "cut", GREY * .95, None, .015, "z", .01, 12, .3) for e in (-1, 1)]
    for e in (-1, 1):                                                          # the doors stand open: two thicknesses of oak with straw between
        with m.push((e * 1.62, 0, OZ - .12), rot_y(-e * 1.95)):
            for i in range(5): m.bar((-e * (.16 + .30 * i), 1.55, 0), (.29, 2.95 if i else 2.95, .06), "oak", vary(m, 1.3), None, .01, "y", .006, 4, .2); m.bar((-e * (.16 + .30 * i), 1.55, -.14), (.29, 2.95, .05), "oak", vary(m, 1.2), None, .01, "y", .006, 4, .2)
            m.box((-e * .76, 1.55, -.07), (1.44, 2.8, .09), "straw", (.6, .58, .5)); [m.slab((-e * .72, y, .04), (1.38, .09, .02), "iron", vary(m, .8)) for y in (.55, 2.5)]; m.lathe([(.05, 0), (.065, .01), (.065, .02), (.05, .03)], 10, "iron", vary(m, .9), (-e * 1.3, 1.35, .05), rot_x(pi / 2))
    for x, z in ((-3.98, -2.4), (3.98, 2.4), (-3.98, 2.4), (3.98, -2.4)): m.add(P.lantern(int(z * 3) + 9, True, clear=True, power=None), (x, 1.92, z)); m.lamp((x * .84, 1.95, z), 1.5); m.tube([(x * 1.05, 2.2, z), (x, 2.2, z), (x, 1.95, z)], .012, 5, "iron", vary(m, .7), caps=False)
    return m

FR = (OX ** 2 + 2.6 ** 2) / 5.2; FC = 2.5 + 2.6 - FR                             # the front's round top: from 2.5 at the sides to 5.1

half_top = lambda x: FC + math.sqrt(max(FR ** 2 - x * x, 0))

def front(m, z0, z1, half, ytop, r, yi, g):
    """A wall across the vault's end with a round-headed doorway."""
    R = r + .44; ytop = FC + FR; arch(m, 0, yi, r, R, z0, z1, 13, soffit=2, key=.06, grime=.12, tint=GREY * 1.08)
    for e in (-1, 1): a, b = sorted((e * r, e * (r + .42))); block(m, a, b, 0, yi, z0, z1, .44, .42, "zZ" + ("x" if e > 0 else "X"), grime=g, tint=GREY * 1.08)
    for q in (1, -1):
        f = Frame((0, 0, z1 if q > 0 else z0), (q, 0, 0)); rows = []; ys = np.concatenate([split(m.rng, 0, yi, .38), split(m.rng, yi, yi + R, .38)[1:], split(m.rng, yi + R, ytop - .75, .38)[1:], np.linspace(ytop - .75, ytop, 6)[1:]]); X = lambda y: r + .42 if y <= yi else math.sqrt(max(R * R - (y - yi) ** 2, 0))
        for a, b in zip(ys[:-1], ys[1:]):
            if a >= yi + R - .01: rows.append((a, b, -half(a), -half(b), half(a), half(b)))
            else: rows += [(a, b, -half(a), -half(b), -X(a + 1e-4 if a == yi else a), -X(b)), (a, b, X(a + 1e-4 if a == yi else a), X(b), half(a), half(b))]
        coursed(m, f, rows, .85, grime=g, tint=GREY); behind(m, (z1 if q > 0 else z0) - q * .015, q, -OX, OX, lambda x: min(yi + math.sqrt(max(R * R - x * x, 0)), half_top(x)), half_top, GREY * .7)
    a0 = math.asin((2.5 - FC) / FR); arch(m, 0, FC, FR - .02, FR + .20, z0 - .06, z1 + .10, 19, a0, pi - a0, soffit=1, back=1, out=.01, grime=.4, tint=GREY * 1.05)
    for e in (-1, 1): block(m, *sorted((e * (OX - .5), e * (OX + .1))), 2.35, 2.72, z0 - .06, z1 + .10, .4, .6, "xXzZ", top=True, grime=.4, tint=GREY * 1.05)

def mound_y(X, Z, top):
    """Height of the earth over the vault: follows it, then runs out in banks at the sides and back."""
    u = np.abs(X); y = np.where(u < 4.6, VC + np.sqrt(np.maximum((VR + .5 + top) ** 2 - u ** 2, 0)), 0); e = VC + math.sqrt((VR + .5 + top) ** 2 - 4.6 ** 2); s = np.clip((u - 4.6) / 3.3, 0, 1); y = np.where(u >= 4.6, e * (1 - s) ** 1.35 - .06 * s, y); b = np.clip((-5.6 - Z) / 2.9, 0, 1); return y * (1 - b) ** 1.2 - .06 * b

def ice_back(kind):
    """What lies on the vault: 'bare' stone, half under clay, or 'turf' with vents, sown over."""
    m = Mesh(104 + (kind == "turf"))
    if kind == "bare":
        arch(m, 0, VC, VR + .1, VR + .5, -OZ + .1, IZ - .05, 17, VA - .02, pi - VA + .02, faces=(-1,), soffit=0, back=13, out=.03, rough=.03, grime=.2, tint=GREY * .95)
        for e in (-1, 1): block(m, *sorted((e * (IX + .5), e * OX)), SP, SP + .32, -OZ, OZ - .1, .32, .8, "xX", top=True, grime=.3, tint=GREY)
        block(m, -OX, OX, SP, SP + .3, -OZ, -IZ, .3, .85, "z", top=True, grime=.3, tint=GREY); f = Frame((0, 0, -OZ + .05), (-1, 0, 0)); H = lambda y: math.sqrt(max((VR + .4) ** 2 - (y - VC) ** 2, 0)); y = split(m.rng, SP + .3, VC + VR + .38, .4); coursed(m, f, [(a, b, -H(a), -H(b), H(a), H(b)) for a, b in zip(y[:-1], y[1:])], .8, grime=.25, tint=GREY)
        A = np.linspace(VA + .1, 1.95, 13); Z = np.linspace(-6.1, 5.6, 19); U, W = np.meshgrid(A, Z, indexing="ij"); q = np.stack([U.ravel() * 5, W.ravel(), 0 * U.ravel()], 1); D = noise3(q, .9, 5).reshape(U.shape); cut = np.clip((1.95 - U) * 1.4 + D * .5, -.3, .5); r = VR + .47 + np.clip(cut, -.12, .10) + .025 * noise3(q, 3.1, 8).reshape(U.shape); m.grid(np.stack([np.cos(U) * r, VC + np.sin(U) * r, W], 2), np.stack([U * 5, W], 2), "mud", np.array([.72, .62, .52]), True, .0, flip=True)
        for x, z in ((3.4, 3.9), (2.0, 1.4), (3.6, -1.8)): a = math.acos(x / (VR + .62)); blob(m, (x, VC + math.sin(a) * (VR + .62), z), (.8, .34, .6), "mud", np.array([.72, .62, .52]), 6, 10, lump=.2)
        [m.add(P.ladder(5, 4.2), (e * 6.6, 0, .6), rot_y(e * pi / 2) @ rot_x(-.32)) for e in (1,)]; return m
    X = np.linspace(-8.1, 8.1, 45); Z = np.concatenate([np.linspace(-8.7, -5.7, 8), np.linspace(-5.2, 5.66, 21)]); U, W = np.meshgrid(X, Z, indexing="ij"); q = np.stack([U.ravel(), 0 * U.ravel(), W.ravel()], 1); n = noise3(q, .55, 21).reshape(U.shape) * .16 + noise3(q, 1.7, 22).reshape(U.shape) * .06
    Y = mound_y(U, W, .42); Y = Y + n * np.clip(Y, 0, 1); T = np.array([.42, .435, .37]) * (1 + .22 * noise3(q, .4, 31).reshape(U.shape))[..., None]; bare = np.clip(noise3(q, .8, 41).reshape(U.shape) * 2.4 - 1.1, 0, 1)[..., None]; m.grid(np.stack([U, Y, W], 2), np.stack([U, W], 2), "grass", np.clip(T * (1 - bare * .25), 0, 1), True, np.clip(bare[..., 0] * .8, 0, .8), flip=True)
    for z in (-3.1, 2.3):                                                       # vents
        y = float(mound_y(np.array(0.0), np.array(z), .42)) - .25; block(m, -.42, .42, y, y + .85, z - .42, z + .42, .28, .45, tint=GREY, grime=.35); [m.slab((a, y + .55, z + b), (.16 if b else .02, .28, .02 if b else .16), "smooth", dye("#0c0c0b")) for a, b in ((-.18, .435), (.18, .435), (-.18, -.435), (.18, -.435), (.435, -.18), (.435, .18), (-.435, -.18), (-.435, .18))]; moulding(m, [(-.42, z + .42), (.42, z + .42), (.42, z - .42), (-.42, z - .42)], [(0, y + .85), (.14, y + .88), (.14, y + 1.0), (-.05, y + 1.05)], .6, True, tint=GREY, grime=.45); m.box((0, y + 1.08, z), (.72, .1, .72), "cut", GREY, None, .04, "x", .01, 1, .5)
    for i in range(26): x, z = m.rng.uniform(-7.8, 7.8), m.rng.uniform(-8, 5.4); r = m.rng.uniform(.10, .30); m.stone((x, float(mound_y(np.array(x), np.array(z), .42)) + r * .05, z), (r * 1.6, r * .8, r * 1.2), "rock", tn(m.rng.uniform(.8, 1.2)), rot_y(m.rng.uniform(0, 6)), 2, .2, .4, .4)
    return m

def ice_bins(full=False):
    """Two long stone troughs bedded with straw: with the empty moulds, or cleared for the ice."""
    m = Mesh(106 + full)
    for e in (-1, 1):
        x0, x1 = sorted((e * 2.55, e * 4.05)); block(m, x0, x1, 0, .46, -4.1, 4.1, .30, .8, "xXzZ", grime=.25, tint=GREY); a, b = sorted((e * 2.55, e * 2.80)); cap(m, a, b, -4.1, 4.1, .46, .8, grime=.25, tint=GREY); straw(m, *sorted((e * 2.8, e * 4.05)), -4.05, 4.05, .44, 60)
        if not full:
            for i in range(7):                                                  # moulds of pine, two deep
                for j in range(2 if i % 3 else 3): z = -3.5 + i * 1.14; m.add(mould(i + j), (e * 3.38 + m.rng.uniform(-.05, .05), .47 + j * .34, z + m.rng.uniform(-.05, .05)), rot_y(m.rng.uniform(-.08, .08)))
        else:
            for i in range(9): z = -3.8 + .95 * i; straw(m, *sorted((e * 2.85, e * 4.0)), z - .10, z + .10, .82 + .30 * (i % 2), 8)
    m.add(P.ladder(8, 2.4), (-2.2, 0, -4.9), rot_x(-.2)); return m

def mould(seed=0):
    m = Mesh(seed + 108); t = pine(m, .9)
    for e in (-1, 1): m.slab((0, .16, e * .39), (.86, .30, .035), "oak", pine(m, .9)); m.slab((e * .43, .16, 0), (.035, .30, .74), "oak", pine(m, .9))
    m.slab((0, .02, 0), (.84, .03, .76), "oak", t); [m.slab((e * .46, .16, 0), (.02, .32, .06), "iron", vary(m, .8)) for e in (-1, 1)]; return m

def ice_stack():
    """A metre of the harvest: blocks lifted from the moulds, two abreast and three high, in their straw. Drawn with ice.gdshader; set along both bins."""
    m = Mesh(109)
    for j in range(3):
        for q in (-1, 1):
            if j == 2 and q > 0: continue
            KitMesh.box(m, (q * .30 + m.rng.uniform(-.02, .02), .44 + .17 + j * .345, m.rng.uniform(-.03, .03)), (.56, .33, .84), "smooth", (.5, .5, .5), rot_y(m.rng.uniform(-.05, .05)), .035, "z", .018, 1)
    return m


# --- the heated floor under the tavern: 2.12 by 5.65, its middle at the origin -------------------------------
def dirt(m, x0, x1, z0, z1, fn, nx, nz, skin="mud", tint=(.70, .58, .48), seed=5, lump=.008, grime=0.0):
    """A patch of worked earth; fn(X, Z) gives its height."""
    U, W = np.meshgrid(np.linspace(x0, x1, nx) if np.isscalar(nx) else np.asarray(nx, float), np.linspace(z0, z1, nz), indexing="ij"); q = np.stack([U.ravel(), 0 * U.ravel(), W.ravel()], 1); Y = fn(U, W) + (noise3(q, 6.0, seed) + .5 * noise3(q, 17.0, seed + 1)).reshape(U.shape) * lump; m.grid(np.stack([U, Y, W], 2), np.stack([U, W], 2), skin, tint, True, grime, flip=True)

def bricks(m, a, b, y0, rows, inward, h=.062, L=.20, t=.09, tint=(.62, .56, .52)):
    """A little wall of bricks from a to b (x,z), seen from the top and from the side `inward` (x,z)."""
    a, b, w = np.asarray(a, float), np.asarray(b, float), np.asarray(inward, float); d = np.linalg.norm(b - a); u = (b - a) / d; n = max(1, round(d / L)); Q, W = [], []
    for r in range(rows):
        e = np.clip((np.arange(n + 2) - (.5 if r % 2 else 0)) / n, 0, 1)
        for p, q in zip(e[:-1], e[1:]):
            if q - p < .2 / n: continue
            A, B = a + u * d * p, a + u * d * q; y, Y = y0 + r * h, y0 + (r + 1) * h; Q.append([(A[0], y, A[1]), (B[0], y, B[1]), (B[0], Y, B[1]), (A[0], Y, A[1])]); W.append((w[0], 0, w[1]))
            if r == rows - 1: C, D = B - w * t, A - w * t; Q.append([(A[0], Y, A[1]), (B[0], Y, B[1]), (C[0], Y, C[1]), (D[0], Y, D[1])]); W.append((0, 1, 0))
    stones(m, Q, .002, .007, "clay", np.asarray(tint), .30, .25, .002, np.array(W), .06)

def ondol_frame():
    """The hole in the tavern floor: sawn ends of boards, a sill of oak, sand and shavings about it, beaten sand under it."""
    m = Mesh(121); dirt(m, -1.09, 1.09, -2.86, 2.86, lambda X, Z: 0 * X + .034, 9, 23, "sand", (.38, .33, .28), 12, .004, .3)
    for e in (-1, 1): m.beam((e * 1.09, .045, -2.86), (e * 1.09, .045, 2.86), .075, .10, tint=vary(m, .9), rough=.004, bevel=.006); m.beam((-1.12, .045, e * 2.86), (1.12, .045, e * 2.86), .075, .10, tint=vary(m, .9), rough=.004, bevel=.006)
    for i in range(26): x, z = m.rng.choice([-1, 1]) * m.rng.uniform(1.15, 1.4), m.rng.uniform(-2.8, 2.8); r = m.rng.uniform(.015, .05); m.stone((x, r * .3, z), (r * 1.5, r, r), "soil", np.array([.8, .62, .5]), rot_y(m.rng.uniform(0, 6)), 2, .3, .3)
    return m

def ondol_chalk():
    """One strip of beaten clay, .4 wide, with the line of a flue snapped on it in chalk."""
    m = Mesh(122); dirt(m, -.2, .2, -2.82, 2.82, lambda X, Z: 0 * X + .058, 5, 57)
    for q in (-1, 1):
        z = np.linspace(-2.72, 2.72, 60); w = .011 * (1 + .6 * noise3(np.stack([z, 0 * z + q, 0 * z], 1), 7, 3)); x = q * .11 + .004 * noise3(np.stack([z, 0 * z + q, 0 * z], 1), 2, 5); G = np.stack([np.stack([x + e * w, .068 + .004 * noise3(np.stack([z, 0 * z + e, 0 * z], 1), 9, 7), z], 1) for e in (-1, 1)]); m.grid(G, G[..., [0, 2]], "smooth", dye("#efeadd"), flip=True)
    return m

def ondol_flue():
    """The same strip dug: a brick-lined flue with soot-dark sand in the bottom, a rim of trodden clay."""
    m = Mesh(123); prof = np.array([-.2, -.16, -.13]); 
    for q in (-1, 1): dirt(m, 0, 0, -2.82, 2.82, lambda X, Z: .066 + .016 * np.clip((.2 - np.abs(X)) / .05, 0, 1), np.sort(q * np.array([.2, .175, .145])), 45, seed=9 + q)
    dirt(m, -.10, .10, -2.82, 2.82, lambda X, Z: .040 + .010 * (np.abs(X) / .1) ** 2, 5, 57, "sand", (.40, .34, .29), 12, .006, .35)
    for q in (-1, 1): bricks(m, (q * .098, -2.8), (q * .098, 2.8), .020, 1, (-q, 0), .062, .21, .052)
    for z in (-2.2, -1.1, .0, 1.1, 2.2): m.box((m.rng.uniform(-.01, .01), .045, z + m.rng.uniform(-.1, .1)), (.10, .068, .10), "clay", np.array([.62, .55, .5]) * m.rng.uniform(.9, 1.1), rot_y(m.rng.uniform(-.2, .2)), .006, "x")      # the piers that carry the slabs
    return m

def ondol_spoil():
    """What came out of one flue."""
    m = Mesh(124); blob(m, (0, .045, 0), (.20, .13, .46), "mud", np.array([.78, .62, .5]), 6, 10, lump=.25, freq=3.0)
    for i in range(16): r = m.rng.uniform(.018, .05); m.stone((m.rng.normal(0, .08), .05 + m.rng.uniform(-.03, .05), m.rng.normal(0, .17)), (r * 1.4, r, r), "mud", np.array([.82, .64, .5]) * m.rng.uniform(.75, 1.1), rot_y(m.rng.uniform(0, 6)), 2, .3, .3)
    return m

def ondol_slabs():
    """Thin flagstones over the flues; a few still wait beside, so the channels show."""
    m = Mesh(125); y = split(m.rng, -2.8, 2.8, .52)
    for j, (a, b) in enumerate(zip(y[:-1], y[1:])):
        x = split(m.rng, -1.04, 1.04, .44 if j % 2 else .52)
        for i, (p, q) in enumerate(zip(x[:-1], x[1:])):
            if (j, i) in ((2, 1), (6, 2), (9, 1)): continue
            stones(m, [[(p + .005, .058, b - .005), (q - .005, .058, b - .005), (q - .005, .058, a + .005), (p + .005, .058, a + .005)]], .032, .012, tint=GREY, var=.3, rough=.004, toward=(0, 1, 0), grime=.12)
    return m

def ondol_plank():
    """One of the boards Javier cut: 2.1 long, .42 wide, pegged at the ends."""
    m = Mesh(126); m.bar((0, 0, 0), (2.1, .040, .415), "oak", pine(m, .55), None, .007, "x", .003, 5); nails(m, [(e * .98, .021, q * .13) for e in (-1, 1) for q in (-1, 1)], .009, "y"); return m

def ondol_logs():
    """Squared timber on two bearers, waiting for the sword."""
    m = Mesh(127); [m.beam((-.26, .03, z), (.26, .03, z), .07, .06, tint=vary(m, .9)) for z in (-.6, .6)]
    for i, (x, y) in enumerate(((-.125, .17), (.125, .165), (0, .385))): m.beam((x, y, -.95 + .03 * i), (x + .01, y, .95 - .02 * i), .22, .215, tint=vary(m, WOOD), rough=.012, bevel=.03); [m.lathe([(.0002, .003), (.09, .002)], 12, "oak", pine(m, .9), (x, y, e * (.955 - .03 * i)), rot_x(e * pi / 2)) for e in (-1, 1)]
    return m

def ondol_firebox(lit=False):
    """The stove beside the floor, 2.1 long: bare brick, or clayed over and burning. Its mouth looks at the floor, its flue goes up."""
    m = Mesh(128 + lit); x0, x1, z0, z1, H = -.26, .26, -1.05, 1.05, .54; t = (.62, .55, .50)
    if not lit:
        for a, b, n in (((x0, z0), (x0, -.24), (-1, 0)), ((x0, .24), (x0, z1), (-1, 0)), ((x1, z1), (x1, z0), (1, 0)), ((x0, z1), (x1, z1), (0, 1)), ((x1, z0), (x0, z0), (0, -1))): bricks(m, a, b, .01, 8, n, .066, .21, .11, t)
        bricks(m, (x0, -.24), (x0, .24), .01 + .066 * 6, 2, (-1, 0), .066, .21, .11, t); m.box((x0 + .05, .39, 0), (.10, .02, .62), "iron", tn(.7)); dirt(m, x0 + .1, x1 - .1, z0 + .1, z1 - .1, lambda X, Z: 0 * X + .10, 4, 12, "sand", (.36, .30, .26), 3, .01, .4)
        block_c(m, .15, .0, .92, -.5, t)
        for i in range(9): m.box((.52 + m.rng.uniform(-.1, .1), .035 + .066 * (i // 4), -.6 + .24 * (i % 4)), (.10, .062, .205), "clay", np.array(t) * m.rng.uniform(.85, 1.15), rot_y(m.rng.uniform(-.3, .3)), .006, "z")
        return m
    sh = lambda D, P_: np.stack([np.sign(D[..., 0]) * np.abs(D[..., 0]) ** .32 * .30, np.where(D[..., 1] > 0, np.abs(D[..., 1]) ** .32 * (H + .03), 0), np.sign(D[..., 2]) * np.abs(D[..., 2]) ** .28 * 1.10], 2)
    soot = lambda D: dye("#a88a68", "plaster") * (1 - .55 * np.exp(-((D[..., 2] / .22) ** 2 + ((D[..., 1] - .75) / .30) ** 2))[..., None] * (D[..., :1] < -.2)) * (1 + .10 * noise3(D.reshape(-1, 3), 2.2, 4).reshape(D.shape[:2]))[..., None]
    blob(m, (0, 0, 0), 1, "plaster", soot, 14, 28, sh, grime=.12)
    m.box((0, H + .045, .25), (.44, .03, 1.2), "iron", vary(m, 1.0), None, .008, "z", .003, 2); m.box((0, H + .045, -.72), (.52, .035, .42), "cut", GREY, None, .01, "z", .004)
    with m.push((-.315, 0, 0), rot_y(-pi / 2)):                                       # the mouth: an iron arch, fire behind it
        A = np.linspace(0, pi, 9); r = .19; pts = np.concatenate([[(r, .06, 0)], np.stack([np.cos(A) * r, .24 + np.sin(A) * r * .8, 0 * A], 1), [(-r, .06, 0)]]); m.tube(pts, .022, 6, "iron", vary(m, .9)); m.flat(np.concatenate([[(-r, .05, .0), (r, .05, .0)], np.stack([np.cos(A) * r, .24 + np.sin(A) * r * .8, 0 * A], 1)]), (0, 0, 1), "smooth", dye("#0c0806")); m.slab((0, .075, .02), (.34, .03, .05), "ember", tn()); [P.tongue(m, (x, .08, .018 + .006 * (i % 2)), .22 + .07 * (i % 2), .10, .03, 0, i * 2.1) for i, x in enumerate((-.10, -.03, .05, .11))]; m.box((0, .035, .14), (.62, .03, .28), "cut", GREY * .9, None, .01, "x"); m.lamp((0, .25, .24), 1.5)
        with m.push((r + .02, .24, .02), rot_y(-1.1)): m.panel([(0, -.18), (.36, -.18), (.36, .02), (.32, .12), (.18, .17), (.04, .12), (0, .02)], .016, "iron", vary(m, 1.0)); m.tube([(.30, -.03, .02), (.30, -.03, .06), (.24, -.03, .06)], .007, 5, "iron", vary(m, .8))
    m.lathe([(.0002, .0), (.10, .0), (.135, .05), (.13, .11), (.08, .15), (.05, .155), (.045, .17), (.0002, .185)][::1], 14, "iron", vary(m, 1.1), (0, H + .06, .40)); m.tube([(0, H + .16, .52), (0, H + .22, .58), (0, H + .235, .62)], [.018, .012, .010], 6, "iron", vary(m, 1.1)); block_c(m, .15, .0, 1.32, -.5, None); m.add(P.firewood(3, .7, .34, .30, False), (.55, 0, .45), rot_y(pi / 2)); return m

def block_c(m, r, x, top, z, tint):
    """The flue: bricks to begin with, later clayed and limewashed, with a pot on it."""
    if tint is not None:
        for a, b, n in (((x - r, z - r), (x - r, z + r), (-1, 0)), ((x - r, z + r), (x + r, z + r), (0, 1)), ((x + r, z + r), (x + r, z - r), (1, 0)), ((x + r, z - r), (x - r, z - r), (0, -1))): bricks(m, a, b, .54, max(1, int((top - .54) / .066)), n, .066, .20, .08, tint)
        return
    m.lathe([(r * 1.35, .50), (r * 1.12, .62), (r * 1.02, .8), (r * .98, top - .10), (r * 1.14, top - .07), (r * 1.14, top), (r * .7, top), (r * .6, top - .1), (.0002, top - .1)], 12, "plaster", dye("#ab8d6b", "plaster"), (x, 0, z), wobble=.02, grime=.15)

def ondol_seal():
    """Clay smoothed along every edge, still damp, and the trowel that did it."""
    m = Mesh(130)
    for a, b in (((-1.06, -2.80), (-1.06, 2.80)), ((1.06, 2.80), (1.06, -2.80)), ((-1.06, 2.82), (1.06, 2.82)), ((1.06, -2.82), (-1.06, -2.82))):
        a, b = np.array(a), np.array(b); n = 26; t = np.linspace(0, 1, n)[:, None]; c = a + (b - a) * t; q = np.stack([c[:, 0], 0 * c[:, 0], c[:, 1]], 1); w = .034 + .012 * noise3(q, 4, 3); out = np.array([-(b - a)[1], (b - a)[0]]); out = out / np.linalg.norm(out); P_ = np.stack([np.stack([c[:, 0] + out[0] * w * k, .112 + h + .002 * noise3(q + k, 9, 5), c[:, 1] + out[1] * w * k], 1) for k, h in ((-1.3, 0), (-.5, .010), (.5, .010), (1.3, -.004))]); m.grid(P_, P_[..., [0, 2]], "plaster", dye("#a57f5c", "plaster"), True, .1, flip=True); f = np.cross(P_[1, 1] - P_[0, 1], P_[0, 2] - P_[0, 1])
    return m


# --- the avenue: a module 4.6 long along x, five across ----------------------------------------------------
RL = 4.6
def road_peg():
    m = Mesh(141); m.beam((0, -.12, 0), (.01, .86, 0), .055, .055, tint=pine(m, .9), rough=.004, bevel=.01); m.box((0, .72, 0), (.062, .08, .062), "paint", dye("#b5382c", "paint")); m.tube(sag((0, .62, 0), (4, .62, 0), .05, 8), .0045, 4, "linen", dye("#efe6d0", "linen"), caps=False); m.cloth(np.array([[[.02, .80, .03], [.02, .70, .03]], [[.12, .79, .05], [.11, .70, .045]], [[.20, .74, .03], [.19, .66, .035]]]), .003, "linen", dye("#c23b2e", "linen")); return m

def road_bed():
    """The bed as Ppodong left it: raw earth cut flat, claw marks across it, the spoil thrown to both sides."""
    m = Mesh(142); claw = lambda X, Z: -.020 * np.abs(np.sin(X * 6.8 + .5 * np.sin(Z * 1.7))) ** 3; bank = lambda Z: .20 * np.exp(-((np.abs(Z) - 2.95) / .20) ** 2)
    U, W = np.meshgrid(np.linspace(-RL / 2, RL / 2, 33), np.array([-3.45, -3.2, -3.0, -2.85, -2.7, -2.5, -2.2, -1.7, -1.2, -.6, 0, .6, 1.2, 1.7, 2.2, 2.5, 2.7, 2.85, 3.0, 3.2, 3.45]), indexing="ij"); near = np.clip((RL / 2 - np.abs(U)) / .4, 0, 1); q = np.stack([U.ravel(), 0 * U.ravel(), W.ravel()], 1); n = noise3(q, 2.1, 5).reshape(U.shape) * near; Y = .045 + claw(U, W) * near + bank(W) * (1 + .5 * n) + .018 * n - .07 * (np.abs(W) > 3.4); m.grid(np.stack([U, Y, W], 2), np.stack([U, W], 2), "soil", np.array([.60, .50, .42]), True, .1, flip=True)
    for i in range(26): e = m.rng.choice([-1, 1]); r = m.rng.uniform(.04, .13); m.stone((m.rng.uniform(-2.2, 2.2), .05 + r * .2, e * m.rng.normal(2.95, .14) if i % 4 else m.rng.uniform(-2.3, 2.3)), (r * 1.5, r, r * 1.1), "rock" if i % 3 else "soil", tn(m.rng.uniform(.7, 1.2)), rot_y(m.rng.uniform(0, 6)), 2, .25, .4, .2)
    return m

crown = lambda z: .045 + .075 * (1 - (np.abs(z) / 2.5) ** 2)

def road_setts():
    """Hammer-dressed setts in courses across the way, crowned to shed the rain, worn in two tracks, earth in the joints."""
    m = Mesh(143); x = split(m.rng, -RL / 2, RL / 2, .215); Q = []; wear = lambda v: .022 * (np.exp(-((v - .75) / .16) ** 2) + np.exp(-((v + .75) / .16) ** 2)); near = lambda v: float(np.clip((RL / 2 - abs(v)) / .3, 0, 1))
    for a, b in zip(x[:-1], x[1:]):
        z = split(m.rng, -2.49, 2.49, .29 * m.rng.uniform(.85, 1.25)); w = lambda u, v: u + .035 * near(u) * math.sin(v * 1.3 + u * .7)
        Q += [[(w(a, p) + g, crown(p) - wear(p), p + g), (w(a, q) + g, crown(q) - wear(q), q - g), (w(b, q) - g, crown(q) - wear(q), q - g), (w(b, p) - g, crown(p) - wear(p), p + g)] for p, q in zip(z[:-1], z[1:]) for g in (m.rng.uniform(.004, .012),)]
    dust = lambda p: np.clip(.10 + .55 * np.clip((np.abs(p[:, 2]) - 1.7) / .8, 0, 1) + .30 * noise3(p, .9, 8), 0, .8); stones(m, Q, .016, .040, "cut", GREY * .80, .40, dust, .010, (0, 1, 0), .07)
    U, W = np.meshgrid(np.linspace(-RL / 2, RL / 2, 9), np.linspace(-2.5, 2.5, 21), indexing="ij"); m.grid(np.stack([U, crown(W) - wear(W) - .012, W], 2), np.stack([U, W], 2), "soil", np.array([.50, .44, .38]), True, .4, flip=True); return m

def road_kerb():
    """Kerbs and stone gutters down both sides, a grating where the water goes under."""
    m = Mesh(144)
    for e in (-1, 1):
        x = split(m.rng, -RL / 2, RL / 2, .92)
        for a, b in zip(x[:-1], x[1:]): m.bar(((a + b) / 2, .075 + m.rng.uniform(-.006, .006), e * 2.62), (b - a - .012, .23, .25), "cut", np.clip(GREY * 1.12 * m.rng.uniform(.88, 1.08), 0, 1), rot_y(m.rng.uniform(-.008, .008)), .028, "x", .009, 1, .3)
        x = split(m.rng, -RL / 2, RL / 2, .62); Q = []
        for a, b in zip(x[:-1], x[1:]):
            for p, q, y0, y1 in ((2.76, 2.92, .055, .018), (2.92, 3.08, .018, .06)): Q.append([(a, y0, e * p), (b, y0, e * p), (b, y1, e * q), (a, y1, e * q)])
        stones(m, Q, .004, .014, tint=GREY * .95, var=.2, grime=.45, toward=(0, 1, 0)); x = split(m.rng, -RL / 2, RL / 2, .5); stones(m, [[(a, .062, e * 3.08), (b, .062, e * 3.08), (b, .07, e * 3.24), (a, .07, e * 3.24)] for a, b in zip(x[:-1], x[1:])], .012, .02, tint=GREY, var=.2, grime=.4, toward=(0, 1, 0)); stones(m, [[(a, -.03, e * 3.24), (b, -.03, e * 3.24), (b, .07, e * 3.24), (a, .07, e * 3.24)] for a, b in zip(x[:-1], x[1:])], 0, .012, tint=GREY, grime=.6, toward=(0, 0, e))
        m.slab((.9 * e, .035, e * 2.92), (.52, .02, .30), "smooth", dye("#0a0a0a")); [m.box((.9 * e - .21 + .084 * i, .052, e * 2.92), (.030, .022, .33), "iron", vary(m, .9), None, .004, "z") for i in range(6)]
    return m


# --- the mine's shield: frames every three metres, 8 wide, 5.5 high -----------------------------------------
def riveted(m, at, size, skin="iron", rot=None, step=.16, face="z", tint=None):
    """An iron plate with a row of rivets down both edges; its face looks along +z of rot."""
    w, h, d = size
    with m.push(at, rot):
        m.box((0, 0, 0), size, skin, vary(m, 1.5) if tint is None else tint, None, .006, "x" if w > h else "y", .002)
        L = max(w, h); n = max(2, round(L / step)); a = np.linspace(-L / 2 + .06, L / 2 - .06, n); e = min(w, h) / 2 - .035
        for t in a:
            for q in ((-1, 1) if e > .05 else (0,)): m.lathe([(.017, 0), (.014, .009), (.0002, .014)], 6, skin, vary(m, 1.7), (t, q * e, d / 2) if w > h else (q * e, t, d / 2), rot_x(pi / 2))

def shield_frame():
    """Oak posts shod and strapped with iron, a cambered beam, gussets, and a tie rod under it."""
    m = Mesh(151)
    for e in (-1, 1):
        m.beam((0, .02, e * 3.84), (0, 5.2, e * 3.84), .30, .31, tint=vary(m, 1.15), rough=.012, step=.8, bevel=.025); m.box((0, .07, e * 3.80), (.62, .14, .62), "cut", GREY * .9, None, .03, "x", .01, 1, .3); inn = rot_y(pi if e > 0 else 0)
        for y, h in ((.42, .62), (2.6, .16), (4.1, .16)):
            with m.push((0, y, e * 3.84), inn): riveted(m, (0, 0, .165), (.34, h, .018)); [m.box((q * .165, 0, 0), (.016, h, .34), "iron", vary(m, 1.4), None, .004, "y") for q in (-1, 1)]
        with m.push((0, 4.85, e * 3.84), inn):                                      # gusset plates on both faces of the joint
            for q in (-1, 1): m.panel([(-.05, -.55), (.17, -.55), (.17, -.30), (.62, .28), (.62, .66), (-.17, .66), (-.17, -.55)][1:], .018, "iron", vary(m, 1.5), (q * .165, 0, 0), rot_y(-pi / 2)); [m.lathe([(.024, 0), (.020, .013), (.0002, .02)], 6, "iron", vary(m, 1.8), (q * .176, y, z), rot_z(-q * pi / 2)) for y, z in ((-.45, .0), (-.2, .0), (.05, .02), (.5, .5), (.5, .25), (.5, .0), (.25, .3))]
    m.beam((0, 5.36, -4.02), (0, 5.42, 0), .30, .34, tint=vary(m, 1.1), rough=.012, step=.8, bevel=.025); m.beam((0, 5.42, 0), (0, 5.36, 4.02), .30, .34, tint=vary(m, 1.1), rough=.012, step=.8, bevel=.025)
    for z in (-1.9, 0, 1.9): m.box((0, 5.40, z), (.325, .36, .11), "iron", vary(m, 1.4), None, .006, "x"); [m.lathe([(.022, 0), (.018, .012), (.0002, .018)], 6, "iron", vary(m, 1.8), (q * .163, 5.40 + r, z), rot_z(-q * pi / 2)) for q in (-1, 1) for r in (-.1, .1)]
    m.tube([(0, 4.80, -3.62), (0, 4.92, 0), (0, 4.80, 3.62)], .022, 6, "iron", vary(m, 1.5)); m.tube([(0, 4.92, 0), (0, 5.2, 0)], .022, 6, "iron", vary(m, 1.5)); m.lathe([(.05, -.10), (.055, -.04), (.055, .04), (.05, .10)], 8, "iron", vary(m, 1.6), (0, 4.92, 0), rot_x(pi / 2)); return m

def shield_lining():
    """Between two frames: riveted steel segments up both walls, boards overhead, knee braces of fresh timber."""
    m = Mesh(152)
    for e in (-1, 1):
        inn = rot_y(pi if e > 0 else 0)
        for j, (y, h) in enumerate(((.72, 1.40), (2.14, 1.40), (3.56, 1.40), (4.72, .86))):
            for i in range(2):
                w = 1.336; x = -.67 + 1.34 * i
                with m.push((x, y, e * (4.02 + .02 * ((i + j) % 2))), inn): m.box((0, 0, 0), (w, h - .005, .022), "iron", np.clip(np.array(dye("#6f7d85", "iron") if False else vary(m, 1.5, .14)) * [.98, 1.0, 1.04], 0, 1), None, .006, "x", .003, 1, .12); [m.lathe([(.016, 0), (.013, .009), (.0002, .013)], 5, "iron", vary(m, 1.8), (q * (w / 2 - .05), t, .012), rot_x(pi / 2)) for q in (-1, 1) for t in np.linspace(-h / 2 + .1, h / 2 - .1, max(2, round(h / .24)))]
        for x in (-1.34, 1.34): q = -1 if x > 0 else 1; m.beam((x + q * .02, 4.30, e * 3.72), (x + q * .02, 5.22, e * 2.80), .15, .17, tint=pine(m, .8), rough=.008); 
        m.beam((-1.32, .30, e * 3.86), (1.32, 1.9, e * 3.86), .12, .14, tint=pine(m, .75), rough=.008); m.beam((-1.32, 2.7, e * 3.84), (1.32, 2.7, e * 3.84), .13, .16, tint=pine(m, .8), rough=.008)
    for i in range(13): m.bar((m.rng.uniform(-.03, .03), 5.60, -3.7 + .617 * i), (2.96, .05, .56), "oak", vary(m, 1.2), None, .008, "x", .008, 2)
    return m

def shield_spoil():
    """Rock Bangul shook loose, thrown up along the wall: 2.9 long."""
    m = Mesh(153)
    for i in range(60): r = m.rng.uniform(.07, .30) * (1 if i > 6 else 1.4); x = m.rng.uniform(-1.4, 1.4); z = m.rng.normal(0, .16); m.stone((x, max(.05, (.42 - abs(z) * 1.1) * m.rng.uniform(.1, 1)), z), (r * 1.4, r, r * 1.1), "rock", tn(m.rng.uniform(.25, 1.0)), rot_y(m.rng.uniform(0, 6)) @ rot_x(m.rng.uniform(-.4, .4)), 2, .22, .5)
    return m

def shield_rod():
    """A surveyor's rod in red and white, leaned at the wall with a lamp hung on it."""
    m = Mesh(154)
    for i in range(8): m.lathe([(.022, i * .4), (.022, i * .4 + .4)], 7, "paint", dye("#c23b2e" if i % 2 else "#eee7d8", "paint"))
    m.lathe([(.022, 3.2), (.0002, 3.25)], 7, "iron", tn()); m.box((0, 2.75, 0), (.30, .05, .02), "paint", dye("#eee7d8", "paint")); m.box((0, 2.75, 0), (.05, .30, .02), "paint", dye("#eee7d8", "paint")); return m


# --- swamp, drains and fields ---------------------------------------------------------------------------
def swamp_bed():
    """The Marez as it was: 32 by 29 of black mud with a ragged rim and hummocks that stand clear of the water at .13."""
    m = Mesh(161); X, Z = np.linspace(-18, 18, 46), np.linspace(-16.5, 16.5, 42); U, W = np.meshgrid(X, Z, indexing="ij"); q = np.stack([U.ravel(), 0 * U.ravel(), W.ravel()], 1); n = noise3(q, .16, 5).reshape(U.shape); f = noise3(q, .55, 6).reshape(U.shape)
    r = SHORE["swamp"](U, W); rim = np.exp(-((r - .985) / .055) ** 2) * .24; inside = np.clip((.98 - r) / .05, 0, 1); hum = np.clip(n * .9 + f * .55 - .50, 0, 1) * .62
    Y = np.where(r > .985, rim - np.clip((r - .985) / .05, 0, 1) * .10, np.maximum(rim, .035 + .03 * f + hum) * inside + rim * (1 - inside)); wet = np.clip(1 - Y / .22, 0, 1); T = np.array([.56, .50, .42]) * (1 - .30 * wet[..., None]) * (1 + .12 * f[..., None]); m.grid(np.stack([U, Y, W], 2), np.stack([U, W], 2), "mud", T, True, .30 + .45 * np.clip(Y / .3, 0, 1), flip=True)
    m.hums = [(float(a), float(b), float(c)) for a, b, c in zip(U.ravel(), Y.ravel(), W.ravel()) if b > .20 and abs(a) < 15 and abs(c) < 13.5]
    for i in range(18): a, b, c = m.hums[int(m.rng.integers(len(m.hums)))]; r_ = m.rng.uniform(.10, .30); m.stone((a + m.rng.uniform(-.4, .4), b * .8, c + m.rng.uniform(-.4, .4)), (r_ * 1.6, r_ * .8, r_), "rock", tn(m.rng.uniform(.5, .9)), rot_y(m.rng.uniform(0, 6)), 2, .2, .4, .6)
    for x, z, a, L in ((-7.5, 5.2, .5, 4.2), (6.4, -6.0, 2.3, 3.4)):                     # drowned trunks
        c, s_ = math.cos(a), math.sin(a); t = np.linspace(0, 1, 7); path = np.stack([x + c * L * t, .10 + .16 * np.sin(t * 5) * .5, z + s_ * L * t], 1); m.tube(path, .19 * (1 - .55 * t), 9, "bark", (.42, .40, .36), grime=.4); [m.tube([path[k], path[k] + [m.rng.uniform(-.3, .3), .55, m.rng.uniform(-.3, .3)], path[k] + [m.rng.uniform(-.5, .5), .95, m.rng.uniform(-.6, .6)]], [.07, .045, .012], 6, "bark", (.42, .40, .36)) for k in (2, 4, 5)]
    return m

def sheet(name):
    """Still water cut to its own shore: the cells of the bed that lie inside the rim, flat at y=0."""
    m = Mesh(160)
    if name == "swamp": X, Z, crest = np.linspace(-18, 18, 46), np.linspace(-16.5, 16.5, 42), .985
    else: X, Z, crest = np.linspace(-13.6, 13.6, 47), np.linspace(.4, 14.2, 27), 1.02
    U, W = np.meshgrid(X, Z, indexing="ij"); r = SHORE[name](U, W); ok = np.minimum(np.minimum(r[:-1, :-1], r[1:, :-1]), np.minimum(r[1:, 1:], r[:-1, 1:])) < crest; P_ = np.stack([U, 0 * U, W], 2); a, b, c, d = P_[:-1, :-1][ok], P_[1:, :-1][ok], P_[1:, 1:][ok], P_[:-1, 1:][ok]; T = np.concatenate([np.stack([a, c, b], 1), np.stack([a, d, c], 1)]); m.tris(T, np.broadcast_to([0, 1.0, 0], T.shape), T[..., [0, 2]], "smooth"); return m

def _shore(kind, U, W):
    q = np.stack([U.ravel(), 0 * U.ravel(), W.ravel()], 1)
    if kind == "swamp": return np.maximum(np.abs(U) / 16.2, np.abs(W) / 14.6) * .55 + np.hypot(U / 16.6, W / 15.0) * .45 + .10 * noise3(q, .16, 5).reshape(U.shape)
    return np.hypot(U / 12.2, (W - 7.6) / 5.7) * .8 + np.maximum(np.abs(U) / 12.2, np.abs(W - 7.6) / 5.7) * .2 + .07 * noise3(q, .28, 5).reshape(U.shape)
SHORE = {k: (lambda U, W, k=k: _shore(k, U, W)) for k in ("swamp", "tarn")}

def scum():
    """A raft of duckweed, ragged at the edge."""
    m = Mesh(159); A = np.linspace(0, tau, 25); R = np.array([0, .35, .7, 1.0]); U, B = np.meshgrid(R, A, indexing="ij"); w = 1 + .42 * noise3(np.stack([np.cos(B).ravel() * 1.4, np.sin(B).ravel() * 1.4, 0 * B.ravel()], 1), 1.0, 7).reshape(B.shape) + .18 * noise3(np.stack([np.cos(B).ravel() * 5, np.sin(B).ravel() * 5, 0 * B.ravel()], 1), 1.0, 8).reshape(B.shape); w[:, -1] = w[:, 0]; X, Z = U * w * np.cos(B), U * w * np.sin(B); m.grid(np.stack([X, .006 * (1 - U ** 4), Z], 2), np.stack([X, Z], 2) * 2.2, "grass", np.array([.70, .72, .42]) * (1 - .25 * U[..., None]), True, 0, flip=True); return m

def reedmace():
    """Bulrushes: long blades and brown heads, 1.7 high."""
    m = Mesh(158); K = []
    for i in range(20):
        a = m.rng.uniform(0, tau); d = m.rng.uniform(0, .30); x, z = math.cos(a) * d, math.sin(a) * d; L = m.rng.uniform(.9, 1.6); b = m.rng.uniform(0, tau); lean = m.rng.uniform(.06, .32); t = np.linspace(0, 1, 5); w = np.array([.9, 1, .85, .5, .02]) * .017; c = np.stack([x + math.cos(b) * lean * L * t ** 2, L * t * (1 - .10 * lean * t), z + math.sin(b) * lean * L * t ** 2], 1); s_ = np.array([-math.sin(b), 0, math.cos(b)]); m.cloth(np.stack([c - s_ * w[:, None], c + s_ * w[:, None]], 1), .001, "smooth", dye("#66763a", v=m.rng.uniform(.55, 1.15)))
    for i in range(5): a = i * 2.4; x, z = math.cos(a) * .14, math.sin(a) * .14; h = 1.25 + .1 * (i % 3) + .12 * (i % 2); m.tube([(x, 0, z), (x * 1.3, h, z * 1.3), (x * 1.35, h + .34, z * 1.35)], [.007, .006, .002], 4, "smooth", dye("#7a8245"), caps=False); m.lathe([(.004, 0), (.017, .02), (.018, .15), (.004, .17)], 6, "linen", dye("#4a2e1c", "linen"), (x * 1.3, h, z * 1.3))
    return m

def lilies():
    """A raft of round leaves on still water, a flower or two."""
    m = Mesh(162)
    for i in range(15):
        a, d = i * 2.4, .28 * math.sqrt(i + .4); x, z = d * math.cos(a), d * math.sin(a); r = m.rng.uniform(.09, .17); o = m.rng.uniform(0, tau); t = np.linspace(.18, tau - .18, 9) + o; c = np.array([x, .006, z]); P_ = np.concatenate([[c], np.stack([x + np.cos(t) * r, .008 + .006 * np.cos(t * 3), z + np.sin(t) * r], 1)]); T = np.stack([np.repeat(P_[:1], 8, 0), P_[1:-1], P_[2:]], 1)[:, ::-1]; m.tris(T, np.broadcast_to([0, 1.0, 0], T.shape), T[..., [0, 2]], "smooth", dye("#5c7430", v=m.rng.uniform(.6, 1.1)), .1)
    for x, z in ((.12, .30), (-.5, -.2)):
        for k in range(9): b = k * .698; leaf(m, (x, .012, z), (math.cos(b), .9 if k % 2 else .45, math.sin(b)), .085, .04, .1, dye("#f1e9ee"), .2, 1)
        m.lathe([(.016, .01), (.018, .035), (.0002, .042)], 6, "smooth", dye("#e2b53c"), (x, 0, z))
    return m

def blades(m, at, n, h, spread, tint, w=.020, bend=.5):
    """A tuft of sedge."""
    for i in range(n): a = m.rng.uniform(0, tau); d = m.rng.uniform(0, 1) ** .6; L = h * m.rng.uniform(.6, 1.15); base = np.asarray(at) + [math.cos(a) * d * spread, 0, math.sin(a) * d * spread]; leaf(m, base, (math.cos(a) * d * .7, 1, math.sin(a) * d * .7), L, w, bend * m.rng.uniform(.4, 1.3), np.clip(tint * m.rng.uniform(.75, 1.2), 0, 1), .15, 3)

def tussock():
    """A hummock of sedge standing in the wet."""
    m = Mesh(163); blob(m, (0, .05, 0), (.62, .42, .56), "mud", (.42, .40, .30), 5, 9, lump=.2, grime=.5); blades(m, (0, .16, 0), 46, .66, .22, dye("#7d8240")); return m

BLACK = np.array([.300, .278, .255])                # drained marsh: the blackest soil of the barony
def field_tile(end=False):
    """Two metres of ploughland by 4.25: a bed 1.5 wide in three ridges, and the furrow beside it."""
    m = Mesh(164); X = np.array([-1.0, -.86, -.74, -.62, -.47, -.32, -.17, 0, .17, .32, .47, .62, .74, .86, 1.0]); H = np.array([.015, .018, .05, .105, .150, .095, .10, .155, .10, .095, .150, .105, .05, .018, .015]); Z = np.linspace(-2.125, 2.125, 21); U, W = np.meshgrid(X, Z, indexing="ij"); near = np.clip((2.125 - np.abs(W)) / .3, 0, 1); q = np.stack([U.ravel(), 0 * U.ravel(), W.ravel()], 1); lump = (noise3(q, 4.2, 5) * .6 + noise3(q, 9.0, 6) * .4).reshape(U.shape) * near; e = np.clip((1 - np.abs(U)) / .1, 0, 1); taper = np.clip((1.95 - W + .30 * noise3(q * [3, 0, .5], 1.0, 9).reshape(U.shape)) / .55, 0, 1) if end else 1.0; Y = (H[:, None] - .015) * taper + .015 + .040 * lump * e - (.06 * (1 - taper) if end else 0); m.grid(np.stack([U + .02 * lump * e, Y, W], 2), np.stack([U, W], 2), "soil", BLACK[None, None] * (1 + .25 * lump[..., None]) * (.72 + .28 * np.clip(H / .1, 0, 1))[:, None, None], True, np.clip(.45 - H * 4, 0, .5)[:, None].repeat(21, 1), flip=True)
    for i in range(34): x = m.rng.uniform(-.72, .72); r = m.rng.uniform(.025, .075); z = m.rng.uniform(-2, 2); m.stone((x, (.03 if end and z > 1.6 else .10) + r * .3, z), (r * 1.4, r, r * 1.1), "soil", BLACK * m.rng.uniform(.85, 1.25), rot_y(m.rng.uniform(0, 6)), 2, .3, .35)
    return m

def kites(m, K, skin="smooth"):
    """Little leaves seen from above, folded along the rib, all in one go. K: (base, way, length, width, droop, tint)."""
    p, n, u, c = [], [], [], []
    for at, way, L, w, droop, t in K:
        way = unit(way); s = np.cross(way, UP); s = unit(s) if np.linalg.norm(s) > .05 else np.array([1.0, 0, 0]); up = np.cross(s, way); at = np.asarray(at, float)
        rib = [at, at + way * L * .5 + up * L * .05, at + way * L - UP * droop * L]; side = [rib[1] + q * s * w / 2 + up * w * .22 - way * L * .04 for q in (-1, 1)]
        for q, e in ((-1, side[0]), (1, side[1])):
            N = unit(up + UP * .5 - q * s * .35)
            for tri in ((rib[0], rib[1], e), (rib[1], rib[2], e)):
                f = np.cross(tri[1] - tri[0], tri[2] - tri[0]); tri = tri if f @ up > 0 else tri[::-1]; p.append(tri); n.append([N] * 3); u.append([[(v - at) @ s, (v - at) @ way] for v in tri]); c.append(np.stack([np.clip(np.asarray(t) * (.62 if np.allclose(v, rib[0]) else 1.12 if np.allclose(v, rib[2]) else 1.0), 0, 1) for v in tri]))
    m.tris(np.array(p), np.array(n), np.array(u), skin, np.array(c).reshape(-1, 3), 0)

def crop_tile():
    """Seedlings for one bed: three rows of young kale and beet, a hand apart."""
    m = Mesh(165); K = []
    for j, x in enumerate((-.47, 0, .47)):
        for i in range(12):
            if m.rng.random() < .06: continue
            z = -2.125 + 4.25 / 12 * (i + .5) + m.rng.uniform(-.05, .05); xx = x + m.rng.uniform(-.03, .03); s = m.rng.uniform(.7, 1.25) * (1.1 if j != 1 else .9)
            for k in range(7): a = k * 2.4 + i; up = (.55, .75, 1.0, 1.4, 2.0, 2.8, 4.0)[k]; K.append(((xx, .135, z), (math.cos(a), up, math.sin(a)), (.22, .22, .21, .19, .16, .13, .10)[k] * s, .10 * s * (1 - k * .06), .30, dye("#476f30" if j != 1 else "#5c7a3c", v=m.rng.uniform(.6, 1.2) * (1 + .10 * k))))
    kites(m, K); return m

def drain_tile():
    """The same ground being drained: a trench lined with clay pipe, spoil thrown up on one side; 2 by 4.25."""
    m = Mesh(166); X = np.array([-1.0, -.85, -.62, -.42, -.28, -.20, -.15, 0, .15, .20, .28, .45, .70, 1.0]); H = np.array([.0, .04, .20, .24, .16, .10, .022, .016, .022, .10, .085, .06, .035, .0]); Z = np.linspace(-2.125, 2.125, 19); U, W = np.meshgrid(X, Z, indexing="ij"); near = np.clip((2.125 - np.abs(W)) / .3, 0, 1); q = np.stack([U.ravel(), 0 * U.ravel(), W.ravel()], 1); lump = (noise3(q, 2.4, 5) * .7 + noise3(q, 6.0, 6) * .4).reshape(U.shape) * near; k = np.clip(H / .1, .1, 1)[:, None]; m.grid(np.stack([U + .03 * lump * k, H[:, None] + .055 * lump * k, W], 2), np.stack([U, W], 2), "soil", BLACK[None, None] * 1.15 * (1 + .2 * lump[..., None]), True, np.clip(.5 - H * 4, 0, .5)[:, None].repeat(19, 1), flip=True)
    for i in range(13): z = -2.125 + 4.25 / 13 * (i + .5); m.lathe([(.058, -.155), (.066, -.155), (.066, .10), (.080, .11), (.080, .155), (.060, .155)], 9, "clay", np.clip(vary(m, 1.25, .2), 0, 1), (m.rng.uniform(-.008, .008), .075, z), rot_x(pi / 2)) if i % 6 != 4 else None
    for i in range(20): r = m.rng.uniform(.03, .10); m.stone((-.52 + m.rng.normal(0, .14), .20 + r * .2, m.rng.uniform(-2, 2)), (r * 1.4, r, r * 1.1), "soil", BLACK * m.rng.uniform(.95, 1.4), rot_y(m.rng.uniform(0, 6)), 2, .3, .35)
    return m

def sand_drain():
    """The head of a sand column: a woven sleeve full of river sand, with its peg and number rag."""
    m = Mesh(167); m.add(P.basket(5, .17, .30, None, False), (0, 0, 0)); blob(m, (0, .28, 0), (.33, .14, .33), "sand", tn(1.1), 6, 10, lump=.08); m.beam((.24, -.1, .1), (.25, .62, .1), .035, .035, tint=pine(m, .8)); m.cloth(np.array([[[.26, .60, .11], [.26, .52, .11]], [[.35, .59, .13], [.35, .51, .13]], [[.43, .55, .11], [.42, .48, .11]]]), .003, "linen", dye("#d9b24a", "linen")); return m

def pile_driver():
    """A tripod with an iron-shod ram: four pull the ropes, the sand sleeve goes down."""
    m = Mesh(168); top = np.array([0, 5.2, 0])
    for a in (.5, .5 + tau / 3, .5 + 2 * tau / 3): f = np.array([math.cos(a) * 1.9, 0, math.sin(a) * 1.9]); m.tube([f, (f + top) / 2 + m.rng.uniform(-.04, .04, 3), top + (top - f) * .05], [.085, .075, .06], 8, "oak", vary(m, WOOD)); lash(m, f + (top - f) * .97, .09)
    m.lathe([(.05, -.06), (.17, -.06), (.13, 0), (.17, .06), (.05, .06)], 12, "oak", vary(m, 1.3), (0, 4.85, 0), rot_z(pi / 2)); m.lathe([(.0002, 0), (.19, .0), (.19, .12), (.16, .13), (.17, .9), (.15, .96), (.0002, .97)], 12, "oak", vary(m, 1.0), (0, 2.1, 0)); hoop(m, .185, 2.17, .12, segs=12); hoop(m, .170, 2.95, .06, segs=12); rope(m, [(0, 3.06, 0), (.0, 4.8, .15), (0, 5.02, 0), (0, 4.8, -.15), (.1, 3.6, -.5)], .016)
    for a in (-.5, 0, .5): rope(m, [(.1, 3.6, -.5), (.1 + a * .6, 2.3, -.9), (.1 + a * 1.2, 1.0, -1.35)], .012)
    m.tube([(0, .0, 0), (0, 2.05, 0)], .12, 9, "wicker", tn(1.0)); [m.beam((e * .30, .06, -.8), (e * .30, .06, .8), .16, .12, tint=vary(m, 1.2)) for e in (-1, 1)]; return m

def sluice():
    """A lifting gate between two stone cheeks, 1.6 wide: oak frame, paddle on a screw with a hand wheel."""
    m = Mesh(169); g = weather(0, (), .6, .7)
    for e in (-1, 1): block(m, *sorted((e * .80, e * 1.18)), -.1, .95, -.42, .42, .34, .5, "xXzZ", top=True, tint=GREY, grime=g); m.beam((e * .72, -.05, 0), (e * .72, 2.05, 0), .16, .18, tint=vary(m, 1.3), rough=.008, grime=.2); [m.box((e * .66, 1.0, q * .075), (.06, 1.9, .035), "oak", vary(m, 1.1), None, .006, "y") for q in (-1, 1)]
    m.beam((-.98, 2.08, 0), (.98, 2.08, 0), .20, .18, tint=vary(m, 1.3), rough=.008)
    for i in range(5): m.bar((-.52 + .26 * i, .92, 0), (.25, .86, .05), "oak", vary(m, 1.0), None, .006, "y", .004, 2, .35)
    for y in (.62, 1.2): m.slab((0, y, .035), (1.26, .07, .02), "iron", vary(m, .9))
    m.tube([(0, 1.3, .0), (0, 2.75, 0)], .026, 7, "iron", vary(m, 1.3)); a = np.linspace(0, tau, 17); m.tube(np.stack([np.cos(a) * .30, 0 * a + 2.42, np.sin(a) * .30], 1), .018, 6, "iron", vary(m, 1.2), caps=False); [m.tube([(math.cos(b) * .30, 2.42, math.sin(b) * .30), (-math.cos(b) * .30, 2.42, -math.sin(b) * .30)], .013, 5, "iron", vary(m, 1.2)) for b in (0, pi / 2)]; m.lathe([(.05, 2.18), (.07, 2.20), (.07, 2.34), (.045, 2.36), (.045, 2.46), (.0002, 2.47)], 10, "iron", vary(m, 1.2)); return m


# --- basins, river, wharf and lake: 14 by 6 about (0, 4) ----------------------------------------------------------
def basin():
    """A masonry tank fourteen by six: coursed walls, a broad worn coping, two steps up on the near side, corners stepped."""
    m = Mesh(171); g = weather(0, (), .55, .6); x, z, t = 7.25, 3.18, .50
    with m.push((0, 0, 4)):
        block(m, -x, x, -.1, .60, -z, z, .24, .78, tint=GREY, grime=g)
        wet = lambda p: np.clip(.80 - p[:, 1] * .7, .2, .8)
        for q in (-1, 1): coursed(m, Frame((0, 0, q * (z - t)), (-q, 0, 0)), [(.02, .30, -x + t, -x + t, x - t, x - t), (.30, .60, -x + t, -x + t, x - t, x - t)], .8, tint=GREY * .85, grime=wet); coursed(m, Frame((q * (x - t), 0, 0), (0, 0, q)), [(.02, .30, -z + t, -z + t, z - t, z - t), (.30, .60, -z + t, -z + t, z - t, z - t)], .8, tint=GREY * .85, grime=wet)
        for q in (-1, 1):                                                       # coping
            L = split(m.rng, -x - .06, x + .06, .95); [m.bar(((a + b) / 2, .67, q * (z - t / 2)), (b - a - .010, .16, t + .16), "cut", np.clip(GREY * 1.10 * m.rng.uniform(.9, 1.08), 0, 1), None, .03, "x", .008, 1, .3) for a, b in zip(L[:-1], L[1:])]
            L = split(m.rng, -z + t + .08, z - t - .08, .85); [m.bar((q * (x - t / 2), .67, (a + b) / 2), (t + .16, .16, b - a - .010), "cut", np.clip(GREY * 1.10 * m.rng.uniform(.9, 1.08), 0, 1), None, .03, "z", .008, 1, .3) for a, b in zip(L[:-1], L[1:])]
        for i, (d, h) in enumerate(((.95, .19), (.62, .38), (.30, .56))): X = split(m.rng, -1.3, 1.3, .85); [m.box(((a + b) / 2, h / 2, -z - d / 2), (b - a - .008, h, d), "cut", np.clip(GREY * m.rng.uniform(.92, 1.08), 0, 1), None, .022, "x", .006, 1, .3, open=("-y", "+z")) for a, b in zip(X[:-1], X[1:])]
        cap(m, -x + t, x - t, -z + t, z - t, .03, 1.2, tint=GREY * .7, grime=.65)
    return m

def pit_banks():
    """The basin while it is only a hole: banks of dug clay, beaten smooth inside, boards to run the barrows on."""
    m = Mesh(172); X, Z = np.linspace(-8.6, 8.6, 47), np.linspace(-4.6, 4.6, 31); U, W = np.meshgrid(X, Z, indexing="ij"); q = np.stack([U.ravel(), 0 * U.ravel(), W.ravel()], 1); n = (noise3(q, .9, 5) * .6 + noise3(q, 2.6, 6) * .3).reshape(U.shape); d = np.minimum(6.9 - np.abs(U), 2.95 - np.abs(W)); ridge = np.exp(-((d + .30) / np.where(d > -.30, .30, .62)) ** 2) * (.62 + .16 * n); Y = np.where(d > .9, .03 + .012 * n, np.maximum(ridge, .03 * (d > 0) - .06 * (d < -1.2))); inner = np.clip(d / .3 + 1, 0, 1)[..., None]
    with m.push((0, 0, 4)):
        m.grid(np.stack([U, Y, W], 2), np.stack([U, W], 2), "mud", np.array([.74, .60, .48]) * (1 - inner) + np.array([.66, .52, .42]) * inner, True, .12 * (1 - inner[..., 0]), flip=True); [m.stone((m.rng.uniform(-7.5, 7.5), .10, m.rng.choice([-1, 1]) * m.rng.uniform(3.6, 4.3)), (r * 1.4, r, r), "mud", np.array([.78, .62, .48]), rot_y(m.rng.uniform(0, 6)), 2, .3, .4) for r in m.rng.uniform(.08, .26, 34)]
        for x, a in ((-3.2, .08), (2.6, -.05)): m.box((x, .50, -3.7), (.34, .05, 3.0), "oak", vary(m, 1.5), rot_y(a) @ rot_x(-.30), .01, "z", .01, 4)
    return m

def filter_beds():
    """Inside the purification works: two weirs part the tank into stone, gravel and sand, and a stepped fall lets the water breathe."""
    m = Mesh(173); g = lambda p: np.clip(.7 - p[:, 1] * .7, .15, .7)
    with m.push((0, 0, 4)):
        for x in (-2.3, 2.3):
            block(m, x - .20, x + .20, .02, .56, -2.68, 2.68, .27, .8, "xX", tint=GREY, grime=g); L = split(m.rng, -2.68, 2.68, .9); [m.bar((x, .60, (a + b) / 2), (.52, .10, b - a - .01), "cut", np.clip(GREY * 1.1 * m.rng.uniform(.9, 1.06), 0, 1), None, .022, "z", .006, 1, .3) for a, b in zip(L[:-1], L[1:]) if abs((a + b) / 2) > .5]
        U, W = np.meshgrid(np.linspace(-2.1, 2.1, 9), np.linspace(-2.68, 2.68, 11), indexing="ij"); q = np.stack([U.ravel(), 0 * U.ravel(), W.ravel()], 1); H = .19 + .04 * noise3(q, .9, 4).reshape(U.shape); m.grid(np.stack([U, H, W], 2), np.stack([U, W], 2), "gravel", tn(1.3), True, .2, flip=True); m.grid(np.stack([U * 1.05 + 4.5, H + .02, W], 2), np.stack([U, W], 2), "sand", tn(1.35), True, .05, flip=True)
        for i in range(70): r = m.rng.uniform(.05, .16); m.stone((-4.5 + m.rng.uniform(-2.0, 2.0), .10 + r * .3, m.rng.uniform(-2.5, 2.5)), (r * 1.5, r, r * 1.2), "cut", GREY * m.rng.uniform(.6, 1.05), rot_y(m.rng.uniform(0, 6)), 2, .15, .1, .3)
        for i, (x, h) in enumerate(((-8.35, 1.62), (-7.85, 1.26), (-7.35, .92))): block(m, x - .28, x + .28, 0, h, -.95, .95, .32, .6, "xXzZ", top=True, tint=GREY, grime=weather(0, (), .6, .8)); [m.box((x, h + .06, q * .86), (.56, .16, .18), "cut", GREY * 1.05, None, .025, "x", .006, 1, .4) for q in (-1, 1)]
        for q in (-.5, 0, .5): bamboo(m, [(-14.0, .35, q * .8 - 2.4), (-11.8, .9, q * .8 - 1.2), (-9.8, 1.72, q * .7), (-8.45, 1.80, q)], .11)
        for x in (-12.6, -10.6): y = .75 if x < -12 else 1.35; zz = -1.7 if x < -12 else -.45; m.beam((x, 0, zz - .7), (x, y + .1, zz - .15), .09, .09, tint=vary(m, WOOD)); m.beam((x, 0, zz + .7), (x, y + .1, zz + .15), .09, .09, tint=vary(m, WOOD)); m.beam((x, y - .13, zz - .8), (x, y - .13, zz + .8), .10, .10, tint=vary(m, WOOD))
    return m

def turf(m, U, Y, W, k):
    """Grass laid over the outer rows of a bank grid (the last |k| columns), its near edge torn."""
    pick = slice(-abs(k), None) if k > 0 else slice(0, abs(k)); u, y, w = U[:, pick].copy(), Y[:, pick].copy(), W[:, pick].copy(); q = np.stack([u.ravel(), 0 * u.ravel(), w.ravel()], 1); j = 0 if k > 0 else -1; w[:, j] += np.sign(k) * (.06 + .16 * noise3(q, 2.6, 33).reshape(u.shape)[:, j]); y = y + .03 + .025 * noise3(q, 2.2, 34).reshape(u.shape); y[:, j] -= .05; m.grid(np.stack([u, y, w], 2), np.stack([u, w], 2), "grass", np.array([.44, .455, .37]) * (1 + .2 * noise3(q, 1.2, 35).reshape(u.shape))[..., None], True, np.clip(.25 + .4 * noise3(q, .9, 36).reshape(u.shape), 0, .6), flip=True)

def reach():
    """A reach of the river between two culverts: shingle banks, wet stones, headwalls with low arches; water at .34."""
    m = Mesh(174); X, W0 = np.linspace(-7.0, 7.0, 36), np.array([-4.3, -3.95, -3.6, -3.25, -2.95, -2.7, -2.45, -2.15, -1.6, -.8, 0, .8, 1.6, 2.15, 2.45, 2.7, 2.95, 3.25, 3.6, 3.95, 4.3]); U, W = np.meshgrid(X, W0, indexing="ij"); q = np.stack([U.ravel(), 0 * U.ravel(), W.ravel()], 1); n = noise3(q, .5, 5).reshape(U.shape); f = noise3(q, 1.9, 6).reshape(U.shape); a = np.abs(W) + .32 * n * (np.abs(W) > 1.5); Y = np.interp(a, [0, 1.6, 2.2, 2.6, 2.95, 3.4, 4.0, 4.3], [.02, .03, .12, .36, .55, .50, .14, -.08]) + .05 * f * np.clip(a - 1.8, 0, 1)
    with m.push((0, 0, 4)):
        T = np.where((Y < .40)[..., None], np.array([.46, .43, .38]), np.array([.58, .54, .46])) * (1 + .15 * f[..., None]); m.grid(np.stack([U, Y, W], 2)[:, 3:-3], np.stack([U, W], 2)[:, 3:-3], "gravel", T[:, 3:-3], True, np.clip(.55 - np.abs(Y - .36) * 2.5, .05, .55)[:, 3:-3], flip=True)
        turf(m, U, Y, W, 5); turf(m, U, Y, W, -5)
        for i in range(88): e = m.rng.choice([-1, 1]); r = m.rng.uniform(.07, .34) ** 1.15; d = m.rng.normal(2.62, .42); m.stone((m.rng.uniform(-6.6, 6.6), float(np.interp(d, [2.2, 2.6, 2.95, 3.4, 4.0], [.10, .34, .55, .5, .12])) + r * .12, e * d), (r * 1.6, r * .9, r * 1.2), "rock" if i % 3 else "cut", tn(m.rng.uniform(.6, 1.2)) if i % 3 else GREY * m.rng.uniform(.7, 1.05), rot_y(m.rng.uniform(0, 6)), 2, .18, .3, .35)
        g = weather(0, (), .6, .7)
        for e in (-1, 1):                                                          # headwalls: a wide low arch the water goes in and out by
            with m.push((e * 7.0, 0, 0), rot_y(-e * pi / 2)):
                r, yi, R = 1.75, -.55, 2.10; arch(m, 0, yi, r, R, -.30, .30, 11, .33, pi - .33, faces=(1, -1), soffit=1, key=.03, tint=GREY, grime=.35); X_ = lambda y: math.sqrt(max(R * R - (y - yi) ** 2, 0))
                for q_ in (1, -1): f_ = Frame((0, 0, q_ * .30), (q_, 0, 0)); ys = np.linspace(-.05, 1.56, 6); coursed(m, f_, sum([[(a_, b_, -3.7, -3.7, -X_(a_), -X_(b_)), (a_, b_, X_(a_), X_(b_), 3.7, 3.7)] if a_ < yi + R - .02 else [(a_, b_, -3.7, -3.7, 3.7, 3.7)] for a_, b_ in zip(ys[:-1], ys[1:])], []), .8, tint=GREY, grime=g)
                [m.slab((q_ * 2.88, .75, 0), (1.62, 1.6, .56), "cut", GREY * .8) for q_ in (-1, 1)]; m.flat([(-1.7, 0, -.28), (1.7, 0, -.28), (1.7, 1.2, -.28), (-1.7, 1.2, -.28)], (0, 0, 1), "smooth", dye("#0a0d0d")); L = split(m.rng, -3.8, 3.8, .95); [m.bar(((a_ + b_) / 2, 1.64, 0), (b_ - a_ - .01, .18, .78), "cut", np.clip(GREY * 1.08 * m.rng.uniform(.9, 1.06), 0, 1), None, .03, "x", .008, 1, .4) for a_, b_ in zip(L[:-1], L[1:])]; [block(m, *sorted((q_ * 3.7, q_ * 3.72)), -.05, 1.56, -.30, .30, .4, .6, "xX", tint=GREY, grime=g) for q_ in (-1, 1)]
    return m

def river_intake():
    """Where the river's water is drawn and tested: a timber crib with a screen, a plank stage, a bench of sample jars."""
    m = Mesh(175)
    for x in (-1.5, 1.5):
        for z in (.35, 2.1): m.beam((x, -.1, z), (x, 1.02 if z < 1 else 1.0, z), .15, .15, tint=vary(m, 1.1), rough=.01, grime=.3)
    for i in range(8): m.bar((-1.4 + .4 * i, .78, 1.15), (.38, .045, 2.4), "oak", vary(m, 1.25), rot_y(m.rng.uniform(-.01, .01)), .008, "z", .008, 3, .2)
    for i in range(12): m.bar((-1.1 + .2 * i, .38, 2.42), (.045, .84, .045), "iron", vary(m, .9), rot_x(-.12), .006, "y")
    m.beam((-1.3, .74, 2.38), (1.3, .74, 2.38), .12, .10, tint=vary(m, 1.1)); m.beam((-1.6, 1.62, .35), (1.6, 1.62, .35), .06, .07, tint=vary(m, 1.2)); [m.beam((x, .8, .35), (x, 1.65, .35), .07, .07, tint=vary(m, 1.2)) for x in (-1.5, 1.5)]
    with P.coarse(.6): m.add(P.bench(3, 1.3, .48, .34), (2.7, 0, -.6)); [m.add(P.bottle(i, c, .24), (2.25 + .22 * i, .48, -.6 + .05 * (i % 2))) for i, c in enumerate(("#7a3f6c", "#8a5a72", "#5c7a86", "#8fb6bd", "#b9d6da"))]; m.add(P.bucket(4, fill="water"), (3.6, 0, -.2)); m.add(P.ledger(2), (-2.5, .02, -.6), rot_y(.4))
    return m

DYES = ("#884871", "#315787", "#9c5a3c", "#3f6a58")
def dye_cloth(kind=0):
    """A length of new-dyed wool over a pole, 1.5 by 2.8, stiff with wet; two shades by kind."""
    m = Mesh(176 + kind); U, V = np.meshgrid(np.linspace(-.74, .74, 12), np.linspace(0, 1, 13), indexing="ij"); q = np.stack([U.ravel() * 2.4, V.ravel() * .5, 0 * U.ravel() + kind], 1); f = noise3(q, 1.0, 5 + kind).reshape(U.shape); c = dye(DYES[kind], "linen"); fade = (1 + .16 * f + .10 * (V - .5))[..., None]; hem = np.where(V > .93, .72, 1.0)[..., None]
    drop = 2.78 + .05 * np.sin(U * 5 + kind); Z = (.055 * np.sin(U * 9 + kind * 2 + V * 1.2) + .05 * f) * np.clip(V * 2, 0, 1) + .05; m.cloth(np.stack([U * (1 - .05 * V), 3.20 - V * drop, Z], 2), .008, "linen", np.clip(c * fade * hem, 0, 1), grime=.05); U2, V2 = U[:, :5], V[:, :5] * 3; m.cloth(np.stack([U2, 3.20 - V2 * .55, -.05 - .04 * np.sin(U2 * 8) * V2], 2), .008, "linen", np.clip(c * .95, 0, 1))
    a = np.linspace(0, pi, 5); G = np.stack([np.stack([U[:, 0], 0 * U[:, 0] + 3.20 + .045 * math.sin(b), .05 * math.cos(b) + 0 * U[:, 0]], 1) for b in a], 1); m.grid(G, G[..., :2], "linen", np.clip(c, 0, 1), flip=False); m.grid(G, G[..., :2], "linen", np.clip(c, 0, 1), flip=True); return m

def dye_rack():
    """Twelve metres of drying rail on splayed poles, at z=0, rail at 3.2."""
    m = Mesh(181)
    for x in (-6.1, -2.03, 2.03, 6.1):
        for q in (-1, 1): pole(m, (x, -.05, q * .72), (x, 3.42, -q * .07), .055, 1.0)
        lash(m, (x, 3.18, 0), .075); pole(m, (x, 1.0, -.62), (x, 1.0, .62), .035, 1.0)
    for a, b in ((-6.5, -1.9), (-2.2, 2.2), (1.9, 6.5)): pole(m, (a, 3.20, 0), (b, 3.20, 0), .042, 1.1)
    return m

def dye_works():
    """The dyers' wharf: a plank stage over the water, vats of madder and woad, a copper on its fire, a gutter that runs purple."""
    m = Mesh(182)
    for i in range(27): m.bar((-5.2 + .40 * i, .62, .55), (.385, .05, 2.1), "oak", np.clip(vary(m, 1.05) * (np.array([.86, .62, .80]) if m.rng.random() < .25 else 1), 0, 1), rot_y(m.rng.uniform(-.01, .01)), .009, "z", .01, 2, .3)
    for x in (-5.2, -2.6, 0, 2.6, 5.2):
        for z in (-.35, 1.45): m.tube([(x, -.1, z), (x + .02, .60 if z < 1 else 1.05, z)], .10, 8, "oak", vary(m, .8), grime=.4)
    m.beam((-5.5, .56, -.35), (5.5, .56, -.35), .12, .14, tint=vary(m, .8)); m.beam((-5.5, .56, 1.45), (5.5, .56, 1.45), .12, .14, tint=vary(m, .8)); [m.box((0 + x, .30 - .0, -.75 - .26 * k), (1.4, .20 * (2 - k) + .04, .27), "oak", vary(m, 1.0), None, .012, "x", .006, 1, .3) for x in (0,) for k in (0, 1)]
    for i, (x, z, c) in enumerate(((-4.2, .35, "#5e2347"), (-2.5, .5, "#1f3a66"), (2.6, .4, "#6a2550"), (4.2, .45, "#234a63"))):
        with m.push((x, .645, z)): m.add(P.barrel(i + 4, .82, .62, True, None, v=.8, staves=18)); m.lathe([(.60, .66), (.0002, .665)], 18, "smooth", dye(c)); m.tube([(-.25, .3, 0), (.42, 1.55, .16)], .022, 6, "oak", vary(m, 1.2)); m.add(P.linens(i, .25, .10), (.1, .60, -.18), 0, .8) if False else None
    with m.push((0, 0, -1.9)):                                                       # the copper
        block(m, -.62, .62, 0, .62, -.62, .62, .20, .4, tint=GREY, grime=.4); m.lathe([(.58, .60), (.66, .9), (.70, 1.02), (.66, 1.04), (.60, .90), (.0002, .86)], 18, "brass", dye(P.COPPER, "brass")); m.lathe([(.61, .94), (.0002, .95)], 18, "smooth", dye("#4b1c3a")); m.slab((0, .24, .625), (.44, .30, .02), "smooth", dye("#0c0807")); m.slab((0, .13, .64), (.36, .05, .05), "ember", tn()); [P.tongue(m, (q * .1, .13, .64), .2, .09, .02, 0, q + 1.0) for q in (-1, 0, 1)]
    m.box((1.3, .14, -1.2), (.30, .10, 3.6), "oak", vary(m, .8), rot_y(.0) @ rot_x(.03), .01, "z"); m.slab((1.3, .20, -1.2), (.18, .02, 3.5), "smooth", dye("#4b1c3a"), rot_x(.03))
    with P.coarse(.6): m.add(P.basket(3, .3, .3, None, False), (-1.2, 0, -1.7)); m.add(P.sack(2, state="open"), (-1.9, 0, -1.5)); m.add(P.bucket(7), (1.9, .645, .2)); m.add(P.washtub(2, None), (-.9, .645, .7))
    return m

def tarn():
    """The lip of Lake Capua: twenty-four metres of rocky shore round clear water that stands at .32, shelving from z=1.4 to 13."""
    m = Mesh(183); X, Z = np.linspace(-13.6, 13.6, 47), np.linspace(.4, 14.2, 27); U, W = np.meshgrid(X, Z, indexing="ij"); q = np.stack([U.ravel(), 0 * U.ravel(), W.ravel()], 1); n = noise3(q, .28, 5).reshape(U.shape); f = noise3(q, 1.1, 6).reshape(U.shape); r = SHORE["tarn"](U, W)
    Y = np.interp(r, [0, .72, .86, .95, 1.02, 1.12, 1.2], [.02, .03, .14, .38, .50, .12, -.10]) + .06 * f * np.clip((r - .7) * 5, 0, 1); T = np.where((r > .97)[..., None], np.array([.50, .49, .44]), np.array([.52, .52, .48])) * (1 + .15 * f[..., None]); m.grid(np.stack([U, Y, W], 2), np.stack([U, W], 2), "gravel", T, True, np.clip(.6 - np.abs(Y - .34) * 2.2, .05, .6), flip=True)
    out = (np.minimum(np.minimum(r[:-1, :-1], r[1:, :-1]), np.minimum(r[1:, 1:], r[:-1, 1:])) > .985); G = np.stack([U, Y + .03 + .02 * f, W], 2); G[..., 1] -= .06 * (r < 1.01); a_, b_, c_, d_ = G[:-1, :-1][out], G[1:, :-1][out], G[1:, 1:][out], G[:-1, 1:][out]; tr = np.concatenate([np.stack([a_, c_, b_], 1), np.stack([a_, d_, c_], 1)]); nn = np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0]); nn /= np.linalg.norm(nn, axis=1, keepdims=True); start = len(m.p); m.tris(tr, np.repeat(nn[:, None], 3, 1), tr[..., [0, 2]], "grass", np.array([.44, .455, .37]), .25); m.weld(start)
    for i in range(110):
        a = m.rng.uniform(0, tau); d = m.rng.normal(.97, .07); s_ = m.rng.uniform(.10, .42) ** 1.1 * (3.4 if i % 13 == 0 and math.sin(a) > -.35 else 1); x, z = math.cos(a) * d * 11.6, 7.6 + math.sin(a) * d * 5.4
        if abs(x) < 3.2 and z < 3.4 and s_ > .3: continue
        m.stone((x, .34 + s_ * .05, z), (s_ * 1.6, s_ * (1.0 if s_ < .5 else .8), s_ * 1.25), "rock" if i % 4 else "cut", tn(m.rng.uniform(.75, 1.25)) if i % 4 else GREY * m.rng.uniform(.75, 1.05), rot_y(m.rng.uniform(0, 6)), 2 if s_ < .5 else 4, .2, .35, .35)
    return m

def headworks():
    """The intake at Lake Capua: a stone mouth with a screen, and the first three lengths of the bamboo main going off down the valley."""
    m = Mesh(184); g = weather(0, (), .6, .7)
    block(m, -1.25, -.75, -.1, 1.25, -.8, .8, .33, .6, tint=GREY, grime=g, top=True); block(m, .75, 1.25, -.1, 1.25, -.8, .8, .33, .6, tint=GREY, grime=g, top=True); [m.bar((-.86 + .86 * i, 1.33, 0), (.85, .20, 1.9), "cut", np.clip(GREY * 1.08 * m.rng.uniform(.92, 1.06), 0, 1), None, .03, "z", .008, 1, .35) for i in range(3)]; [m.bar((-.66 + .165 * i, .62, .74), (.035, 1.25, .035), "iron", vary(m, .9), None, .005, "y") for i in range(9)]; m.flat([(-.75, 0, -.2), (.75, 0, -.2), (.75, 1.25, -.2), (-.75, 1.25, -.2)], (0, 0, 1), "smooth", dye("#0b1010"))
    for i in (-1, 0, 1): bamboo(m, [(i * .42, .75, -.7), (i * .42, .70, -2.0), (i * .40 + .1, .42, -4.2), (i * .40 + .7, .36, -7.0), (i * .40 + 1.6, .22, -9.8), (i * .4 + 2.1, -.2, -11.0)], .15)
    for z, x in ((-2.2, 0.0), (-4.6, .2), (-7.2, .85)): m.beam((x - .95, .12, z), (x + .95, .12, z), .20, .22, tint=vary(m, 1.1), rough=.01); [m.tube([(x + k - .2, .22, z), (x + k, .62 if z > -3 else .56, z), (x + k + .2, .22, z)], .014, 5, "straw", dye(BURLAP, "straw"), caps=False) for k in (-.4, 0, .4)]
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

IN = dict(indoor=.08, ground=0)                    # stands in the tavern: room light instead of open sky

WORKS = {
    "aq_pier": (aq_pier, dict(ground=0, around=lambda: around_boxes((-12, 12, S1 + 2.6, Y1, -D1, D1), (-6.65, -5.35, -1, S1, -D1, D1), (5.35, 6.65, -1, S1, -D1, D1)))),
    "aq_pier_deep": (lambda: aq_pier(True), dict(around=lambda: around_boxes((-12, 12, S1 + 2.6, Y1, -D1, D1), (-60, 60, -9.6, -9.4, -60, 60)))),
    "aq_arch": (aq_arch, dict(ground=0, around=lambda: around_boxes(*bays(1, 2), (-9, -3, S1 + 2.6, Y1, -D1, D1), (3, 9, S1 + 2.6, Y1, -D1, D1)))),
    "aq_pier2": (aq_pier2, dict(around=lambda: around_boxes((-12, 12, 6, Y1, -D1 - .2, D1 + .2), (-12, 12, S2 + 2.6, Y2, -D2, D2)))),
    "aq_arch2": (aq_arch2, dict(around=lambda: around_boxes((-12, 12, 6, Y1, -D1 - .2, D1 + .2), *bays(2, 3)[:4], *bays(3)))),
    "aq_top": (aq_top, dict(around=lambda: around_boxes((-12, 12, Y2 - .4, Y2, -D2 - .2, D2 + .2)))),
    "aq_tower_low": (aq_tower_low, dict(ground=-5)), "aq_tower_up": (aq_tower_up, dict(around=lambda: around_boxes((-2.3, 2.3, 5, Y1, -2, 2)))), "aq_foot": (aq_foot, dict(around=lambda: around_boxes((-2.05, 2.05, -6.4, 19, -1.8, 1.8)))), "aq_outlet": (aq_outlet, dict(ground=-5, around=lambda: around_boxes((-2.2, 2.2, -6, 15, -1.9, 1.9)))),
    "aq_centre": (aq_centre, {}), "aq_shores": (aq_shores, dict(ground=0)), "aq_stage": (aq_stage, dict(ground=0)), "crane": (crane, dict(ground=0)), "aq_stub": (aq_stub, dict(ground=0)), "ashlar_pile": (ashlar_pile, dict(ground=0)),
    "ice_footing": (ice_footing, dict(ground=0)), "ice_low": (ice_low, dict(ground=0)), "ice_shell": (ice_shell, dict(rays=128, around=lambda: ice_dark(), fill=.035, ground=0)),
    "ice_bare": (lambda: ice_back("bare"), dict(ground=0)), "ice_turf": (lambda: ice_back("turf"), dict(ground=0)), "ice_bins": (ice_bins, dict(around=lambda: ice_lit(), fill=.035)), "ice_bins_full": (lambda: ice_bins(True), dict(around=lambda: ice_lit(), fill=.035)), "ice_stack": (ice_stack, dict(light=False)),
    "ondol_frame": (ondol_frame, IN), "ondol_chalk": (ondol_chalk, IN), "ondol_flue": (ondol_flue, IN), "ondol_spoil": (ondol_spoil, IN), "ondol_slabs": (ondol_slabs, IN), "ondol_plank": (ondol_plank, dict(indoor=.08)), "ondol_logs": (ondol_logs, IN),
    "ondol_firebox": (ondol_firebox, IN), "ondol_firebox_lit": (lambda: ondol_firebox(True), IN), "ondol_seal": (ondol_seal, IN),
    "road_peg": (road_peg, dict(ground=0)), "road_bed": (road_bed, {}), "road_setts": (road_setts, {}), "road_kerb": (road_kerb, dict(around=lambda: around_boxes((-7, 7, -.1, .05, -2.5, 2.5)))),
    "shield_frame": (shield_frame, dict(around=lambda: mine_air(), fill=.004)), "shield_lining": (shield_lining, dict(around=lambda: mine_air(), fill=.004)), "shield_spoil": (shield_spoil, dict(around=lambda: mine_air(3.3), fill=.004)), "shield_rod": (shield_rod, dict(around=lambda: mine_air(3.84), fill=.004)),
    "swamp_bed": (swamp_bed, dict(rays=48)), "swamp_water": (lambda: sheet("swamp"), dict(light=False, lod=False)), "tarn_water": (lambda: sheet("tarn"), dict(light=False, lod=False)), "scum": (scum, dict(light=False)), "reedmace": (reedmace, dict(ground=0)), "field_end": (lambda: field_tile(True), dict(around=lambda: tiles(field_tile))), "lilies": (lilies, dict(light=False)), "tussock": (tussock, dict(ground=0)), "field_tile": (field_tile, dict(around=lambda: tiles(field_tile))), "crop_tile": (crop_tile, dict(ground=.05)), "drain_tile": (drain_tile, dict(around=lambda: tiles(drain_tile))),
    "sand_drain": (sand_drain, dict(ground=0)), "pile_driver": (pile_driver, dict(ground=0)), "sluice": (sluice, dict(ground=0)), "basin": (basin, dict(ground=0)), "pit_banks": (pit_banks, dict(ground=0)), "filter_beds": (filter_beds, dict(ground=0, around=lambda: around_boxes((-7.25, 7.25, 0, .7, .8, 1.3), (-7.25, 7.25, 0, .7, 6.7, 7.2)))),
    "reach": (reach, dict(rays=56)), "river_intake": (river_intake, dict(ground=0)), "dye_purple": (lambda: dye_cloth(0), dict(ground=0)), "dye_blue": (lambda: dye_cloth(1), dict(ground=0)), "dye_rack": (dye_rack, dict(ground=0)), "dye_works": (dye_works, dict(ground=0)), "tarn": (tarn, dict(rays=56)), "headworks": (headworks, dict(ground=0)),
#LIST
}

def ice_dark():
    """The earth over the vault, which keeps the daylight out."""
    m = Mesh(1); X, Z = np.linspace(-8.1, 8.1, 25), np.linspace(-8.7, 5.66, 15); U, W = np.meshgrid(X, Z, indexing="ij"); Y = mound_y(U, W, .42); q = np.stack([U, Y, W], 2); m.grid(q, q[..., :2], "soil"); m.grid(q, q[..., :2], "soil", flip=True); return m

def ice_lit():
    m = ice_dark(); s = Mesh(2); s.add(ice_shell()); m.add(s); LAMPS.extend(s.lamps); return m

LAMPS = []

def tiles(fn):
    m = Mesh(1); t = fn()
    for x in (-2, 0, 2):
        for z in (-4.25, 0, 4.25):
            if x or z: m.add(t, (x, 0, z))
    return m

def mine_air(z=0.0):
    """The tunnel round a piece that stands z from its middle, and the lanterns that hang in it."""
    m = Mesh(1); r = 5.0
    for a, b in (((-20, -.02, -r - z), (20, 0, r - z)), ((-20, 6.2, -r - z), (20, 6.4, r - z)), ((-20, 0, -r - .2 - z), (20, 6.2, -r - z)), ((-20, 0, r - z), (20, 6.2, r + .2 - z)), ((-20.2, 0, -r - z), (-20, 6.2, r - z)), ((20, 0, -r - z), (20.2, 6.2, r - z))): a, b = np.array(a), np.array(b); m.slab((a + b) / 2, b - a)
    LAMPS.extend([[x, 4.35, e * 3.25 - z, 2.6] for x, e in ((-11.55, 1), (-3.55, -1), (4.45, 1), (12.45, -1))]); return m      # where the galleries' lanterns hang

if __name__ == "__main__":
    want = sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] != "all" else list(WORKS); want = [k for k in WORKS if any(k == w or (w.endswith("_") and k.startswith(w)) for w in want)]; total = 0
    for id_ in want:
        fn, o = WORKS[id_]; m = fn(); o = {"rays": 72, **o}; a = o.pop("around", None); LAMPS.clear(); a = a() if a else None; m.lamps += LAMPS; p = m.arrays()[0]; lo, hi = p.min(0), p.max(0); n = m.save(id_, around=a, **o); total += n
        print(f"{id_:16s} {n:6d} tris   {hi[0] - lo[0]:.2f} x {hi[1] - lo[1]:.2f} x {hi[2] - lo[2]:.2f}", flush=True)
    print(total, "triangles")
