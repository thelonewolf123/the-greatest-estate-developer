"""Bedding that has been slept in, settled by a small cloth solver.
    /opt/bpyenv/bin/python asset-src/realism/bedding.py [name,name]      -> asset-src/realism/bedding.npz      (numpy, numba)
Every piece is a grid of points (a, b, 3) in bed space: middle of the mattress top at the origin,
head towards -Z, Y up. interiors.py lays them as cloth."""
import math, os, sys, time
import numpy as np
from numba import njit
HERE = os.path.dirname(os.path.abspath(__file__))

@njit(cache=True, fastmath=True)
def pull(X, I, J, R, K, order):
    for q in order:
        i, j = I[q], J[q]; dx, dy, dz = X[i, 0] - X[j, 0], X[i, 1] - X[j, 1], X[i, 2] - X[j, 2]; d = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12; c = .5 * K[q] * (d - R[q]) / d
        X[i, 0] -= c * dx; X[i, 1] -= c * dy; X[i, 2] -= c * dz; X[j, 0] += c * dx; X[j, 1] += c * dy; X[j, 2] += c * dz

@njit(cache=True, fastmath=True)
def apart(X, nu, h):
    """Layers of the same cloth keep h apart."""
    n = len(X); g = 1 / h; size = 16384; head = np.full(size, -1, np.int64); nxt = np.full(n, -1, np.int64); C = np.floor(X * g).astype(np.int64)
    for i in range(n): k = (C[i, 0] * 73856093 ^ C[i, 1] * 19349663 ^ C[i, 2] * 83492791) % size; nxt[i] = head[k]; head[k] = i
    for i in range(n):
        for a in range(-1, 2):
            for b in range(-1, 2):
                for c in range(-1, 2):
                    k = ((C[i, 0] + a) * 73856093 ^ (C[i, 1] + b) * 19349663 ^ (C[i, 2] + c) * 83492791) % size; j = head[k]
                    while j >= 0:
                        if j > i and (abs(i // nu - j // nu) > 2 or abs(i % nu - j % nu) > 2):
                            dx, dy, dz = X[i, 0] - X[j, 0], X[i, 1] - X[j, 1], X[i, 2] - X[j, 2]; d = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-9
                            if d < h: e = .5 * (h - d) / d; X[i, 0] += e * dx; X[i, 1] += e * dy; X[i, 2] += e * dz; X[j, 0] -= e * dx; X[j, 1] -= e * dy; X[j, 2] -= e * dz
                        j = nxt[j]

@njit(cache=True, fastmath=True)
def rest_on(X, P, hx, hz, r, foot, grip, lumps):
    """The mattress (a slab with rounded edges), the footboard, pillows as balls (x,y,z,rx,ry,rz)."""
    for i in range(len(X)):
        qx, qy, qz = abs(X[i, 0]) - (hx - r), X[i, 1] + r, abs(X[i, 2]) - (hz - r); hit = False
        if qy > -.25:
            ax, ay, az = max(qx, 0.), max(qy, 0.), max(qz, 0.); d = math.sqrt(ax * ax + ay * ay + az * az)
            if qx < r and qz < r and d < r:
                if qy >= max(qx, qz) or d > 1e-6 and qy > 0:
                    if d < 1e-6: X[i, 1] = 0.
                    else: k = r / d; X[i, 0] = math.copysign(hx - r + ax * k, X[i, 0]) if qx > 0 else X[i, 0]; X[i, 1] = -r + ay * k if qy > 0 else X[i, 1]; X[i, 2] = math.copysign(hz - r + az * k, X[i, 2]) if qz > 0 else X[i, 2]
                elif qx > qz: X[i, 0] = math.copysign(hx, X[i, 0])
                else: X[i, 2] = math.copysign(hz, X[i, 2])
                hit = True
        if X[i, 2] > hz + foot and X[i, 1] < .16: X[i, 2] = hz + foot; hit = True
        for l in range(len(lumps)):
            ux, uy, uz = (X[i, 0] - lumps[l, 0]) / lumps[l, 3], (X[i, 1] - lumps[l, 1]) / lumps[l, 4], (X[i, 2] - lumps[l, 2]) / lumps[l, 5]; d = math.sqrt(ux * ux + uy * uy + uz * uz)
            if d < 1 and d > 1e-6: X[i, 0] = lumps[l, 0] + ux / d * lumps[l, 3]; X[i, 1] = lumps[l, 1] + uy / d * lumps[l, 4]; X[i, 2] = lumps[l, 2] + uz / d * lumps[l, 5]; hit = True
        if hit:
            for a in (0, 2): X[i, a] = P[i, a] + (X[i, a] - P[i, a]) * (1 - grip)

def links(nu, nv, du, dv, stiff, bend):
    """Threads, bias and folds. bend: how unwilling it is to crease, near and further off."""
    idx = np.arange(nu * nv).reshape(nu, nv); I, J, R, K = [], [], [], []
    def put(a, b, r, k): I.append(a.ravel()); J.append(b.ravel()); R.append(np.full(a.size, r)); K.append(np.full(a.size, k))
    put(idx[:-1], idx[1:], du, stiff); put(idx[:, :-1], idx[:, 1:], dv, stiff); e = math.hypot(du, dv); put(idx[:-1, :-1], idx[1:, 1:], e, stiff * .5); put(idx[1:, :-1], idx[:-1, 1:], e, stiff * .5)
    for n, k in ((2, bend[0]), (4, bend[1])): put(idx[:-n], idx[n:], du * n, k); put(idx[:, :-n], idx[:, n:], dv * n, k)
    return [np.concatenate(q) for q in (I, J, R, K)]

def settle(X, nu, nv, size, slab, steps=240, bend=(.10, .02), stiff=.9, grip=.35, thick=.016, lumps=(), foot=.02, gravity=.0011, damp=.90, inner=5):
    X = X.reshape(-1, 3).astype(np.float64).copy(); I, J, R, K = links(nu, nv, size[0] / (nu - 1), size[1] / (nv - 1), stiff, bend); V = np.zeros_like(X); r = np.random.default_rng(1); lumps = np.array(lumps, float).reshape(-1, 6)
    for s in range(steps):
        P = X.copy(); V *= damp; V[:, 1] -= gravity; m = np.linalg.norm(V, axis=1, keepdims=True); V *= np.minimum(1, .02 / np.maximum(m, 1e-9)); X = X + V
        for k in range(inner): pull(X, I, J, R, K, r.permutation(len(I))); rest_on(X, P, slab[0] / 2, slab[1] / 2, .05, foot, grip, lumps)
        apart(X, nv, thick); V = X - P
    Q = X.reshape(nu, nv, 3)
    for _ in range(1): Q[1:-1, 1:-1] = Q[1:-1, 1:-1] * .6 + .1 * (Q[2:, 1:-1] + Q[:-2, 1:-1] + Q[1:-1, 2:] + Q[1:-1, :-2])
    Q[..., 1] += .004; return Q.astype(np.float32)

def quilt(w, L, qw, ql, nu, nv, seed, line=(.25, .05), turn=.45, squeeze=(.82, .84), rad=.05, at=0.0, bend=(.12, .05), thick=.022, steps=170, grip=.86, up=.030):
    """A quilt thrown back on getting up: turned over on itself along a slanting line, pushed together, then left.
    line: where the fold crosses, from the middle of the quilt, towards the head."""
    r = np.random.default_rng(seed); U, V = np.meshgrid(np.linspace(-.5, .5, nu) * qw, np.linspace(-.5, .5, nv) * ql, indexing="ij"); q = np.stack([U, V], 2); n = np.array([math.sin(turn), math.cos(turn)]); c = np.array([line[0] * qw, line[1] * ql]); d = (q - c) @ n
    back = np.where(d < 0, d, np.where(d < math.pi * rad, rad * np.sin(np.clip(d / rad, 0, math.pi)), -(d - math.pi * rad))); p = q + (back - d)[..., None] * n; h = np.where(d < 0, 0, np.where(d < math.pi * rad, rad * (1 - np.cos(np.clip(d / rad, 0, math.pi))), 2 * rad))
    for i in range(40): k = r.uniform(-.5, .5, 2) * [qw, ql]; th = r.normal(.6, .7); s = (q - k) @ [math.cos(th), math.sin(th)]; t = (q - k) @ [-math.sin(th), math.cos(th)]; h = h + r.uniform(.01, .045) * np.exp(-(s / r.uniform(.03, .08)) ** 2 - (t / r.uniform(.12, .5)) ** 2)
    p = p * squeeze; X = np.stack([p[..., 0] + at, h + .02, L / 2 - (p[..., 1] + ql * squeeze[1] / 2) + .015], 2); return settle(X, nu, nv, (qw, ql), (w + .07, L + .03), steps, bend, thick=thick, grip=grip, gravity=.0007) + np.float32([0, up, 0])

def sheet(w, L, nu, nv, seed, steps=60):
    """The under-sheet: tucked in, pulled into creases where somebody turned over all night."""
    r = np.random.default_rng(seed); W, H = w + .34, L + .26; U, V = np.meshgrid(np.linspace(-.5, .5, nu) * W, np.linspace(-.5, .5, nv) * H, indexing="ij"); h = 0 * U
    for i in range(46): c = r.uniform(-.42, .42, 2) * [W, H]; th = r.normal(.5, .6); s = (U - c[0]) * math.cos(th) + (V - c[1]) * math.sin(th); t = -(U - c[0]) * math.sin(th) + (V - c[1]) * math.cos(th); h += r.uniform(.004, .017) * np.exp(-(s / .022) ** 2 - (t / r.uniform(.08, .34)) ** 2)
    return settle(np.stack([U * .955, h + .01, V * .97], 2), nu, nv, (W, H), (w, L), steps, (.05, .01), grip=.97, thick=.006, gravity=.0004)

def pillow(w, l, nu, nv, seed, fat=.13, dent=(0.0, 0.0), deep=.045):
    """Down in a linen case: full in the middle, puckered at the seam, with the hollow of a head. Top and underside, lying on y=0."""
    r = np.random.default_rng(seed); U, V = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv), indexing="ij"); k = np.maximum((1 - np.abs(U) ** 2.6) * (1 - np.abs(V) ** 2.6), 0) ** .5; edge = np.minimum(1 - np.abs(U), 1 - np.abs(V)); a = np.arctan2(V, U)
    pinch = 1 - .07 * (1 - np.abs(U) ** 6) * (np.abs(V) ** 3) - .0; pinch2 = 1 - .06 * (1 - np.abs(V) ** 6) * (np.abs(U) ** 3); x = U * w / 2 * pinch2; z = V * l / 2 * pinch
    pucker = np.sin(a * 23 + seed) * .5 + np.sin(a * 41 + seed * 2.1) * .5; h = fat * k * .62 + .006 * pucker * np.exp(-edge / .16) * np.clip(edge * 14, 0, 1); sag = 0 * U
    for i in range(14): c = r.uniform(-.8, .8, 2); th = r.uniform(0, 3.14); s = (U - c[0]) * math.cos(th) + (V - c[1]) * math.sin(th); t = -(U - c[0]) * math.sin(th) + (V - c[1]) * math.cos(th); h += r.uniform(-.006, .008) * np.exp(-(s / .05) ** 2 - (t / .3) ** 2) * k
    e = ((U - dent[0]) * w / 2 / .13) ** 2 + ((V - dent[1]) * l / 2 / .105) ** 2; h = h - deep * np.exp(-e) + deep * .22 * np.exp(-(np.sqrt(e) - 1.5) ** 2 / .12) * k; low = np.maximum(-.025 * k, -fat * .3) ; y0 = fat * .22
    top = np.stack([x, y0 + h, z], 2); bot = np.stack([x, y0 - fat * .22 * np.clip(k * 1.6, 0, 1), z], 2); return top.astype(np.float32), bot.astype(np.float32)

JOBS = {
    "lloyd_sheet": lambda: {"lloyd_sheet": sheet(1.80, 2.05, 61, 67, 3)},
    "lloyd_quilt": lambda: {"lloyd_quilt": quilt(1.80, 2.05, 2.55, 2.05, 86, 70, 4, (.22, .12), .42)},
    "pillow_a": lambda: dict(zip(("pillow_a", "pillow_a_low"), pillow(.78, .50, 29, 21, 5, .17, (.08, .05)))),
    "pillow_b": lambda: dict(zip(("pillow_b", "pillow_b_low"), pillow(.74, .48, 29, 21, 6, .19, (-1.2, .6), .02))),
    "suho_sheet": lambda: {"suho_sheet": sheet(.86, 1.94, 37, 77, 7)},
    "suho_quilt": lambda: {"suho_quilt": quilt(.86, 1.94, 1.45, 1.95, 62, 82, 8, (-.05, .10), -.55, (.80, .80), .045, .05, (.07, .02), .016)},
    "suho_pillow": lambda: dict(zip(("suho_pillow", "suho_pillow_low"), pillow(.58, .38, 27, 19, 9, .14, (.05, 0.0)))),
}
if __name__ == "__main__":
    want = sys.argv[1].split(",") if len(sys.argv) > 1 else JOBS; path = os.path.join(HERE, "bedding.npz"); have = dict(np.load(path)) if os.path.exists(path) else {}
    for k in want:
        t = time.time(); new = JOBS[k](); have.update(new); print(k, [(v.shape, v.reshape(-1, 3).min(0).round(2).tolist(), v.reshape(-1, 3).max(0).round(2).tolist()) for v in new.values()], round(time.time() - t, 1), "s", flush=True)
    np.savez_compressed(path, **have)
