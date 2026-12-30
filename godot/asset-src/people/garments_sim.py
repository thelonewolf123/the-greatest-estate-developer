"""A small cloth solver (position based, many tiny steps) so that every garment
hangs, buckles and creases on the body that wears it."""
import numpy as np
from numba import njit
from scipy.spatial import cKDTree
from garments_geo import tris, normals, unit


def springs(F, R, bend=1., stretch=0., shear=2e-7, stiff=0.):
    """Edges, both diagonals and across-the-edge bending pairs, with rest lengths from R (n,3)."""
    F = np.asarray(F); q = F[:, 2] != F[:, 3]
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[q][:, [2, 3]], np.stack([F[:, 3], F[:, 0]], 1)]); e = np.unique(np.sort(e, 1), axis=0); e = e[e[:, 0] != e[:, 1]]
    d = np.concatenate([F[q][:, [0, 2]], F[q][:, [1, 3]]])
    # bending: vertices two edges apart across a shared edge of two faces
    ed = {}; b = []
    T = [(F[i, k], F[i, (k + 1) % 4], F[i, (k + 3) % 4], F[i, (k + 2) % 4]) for k in range(4) for i in ()]
    a0 = np.concatenate([np.stack([F[:, k], F[:, (k + 1) % 4], F[:, (k + 3) % 4], F[:, (k + 2) % 4]], 1) for k in range(4)]); a0 = a0[a0[:, 0] != a0[:, 1]]
    s = np.sort(a0[:, :2], 1); fl = a0[:, 0] > a0[:, 1]; o1 = np.where(fl, a0[:, 3], a0[:, 2]); o2 = np.where(fl, a0[:, 2], a0[:, 3]); key = s[:, 0] * (F.max() + 1) + s[:, 1]
    o = np.argsort(key, kind="stable"); k = key[o]; same = np.where(k[1:] == k[:-1])[0]; i, j = o[same], o[same + 1]
    b = np.concatenate([np.stack([o1[i], o1[j]], 1), np.stack([o2[i], o2[j]], 1)]); b = np.unique(np.sort(b, 1), axis=0); b = b[b[:, 0] != b[:, 1]]
    P = np.concatenate([e, d, b]).astype(np.int64); L = np.linalg.norm(R[P[:, 0]] - R[P[:, 1]], axis=1)
    c = np.concatenate([np.full(len(e), stretch), np.full(len(d), shear), np.full(len(b), 1e-5 / max(bend, 1e-6))])
    kind = np.concatenate([np.zeros(len(e), int), np.ones(len(d), int), np.full(len(b), 2)])
    return P, L, c, kind


@njit(cache=True, fastmath=True)
def _run(x, v, w, P, L, C, cp, cn, thick, goal, gk, sub, dt, g, damp, mu, pairs, pd, flip):
    n = len(x); m = len(P); old = np.empty_like(x)
    for s in range(sub):
        for i in range(n):
            for k in range(3):
                old[i, k] = x[i, k]
                if w[i] > 0: v[i, k] = (v[i, k] + g[k] * dt) * damp; x[i, k] += v[i, k] * dt
            if gk[i] > 0:
                for k in range(3): x[i, k] += (goal[i, k] - x[i, k]) * gk[i]
        for q in range(m):
            e = q if (s + flip) % 2 == 0 else m - 1 - q
            a, b = P[e, 0], P[e, 1]; ww = w[a] + w[b]
            if ww == 0: continue
            dx = x[a, 0] - x[b, 0]; dy = x[a, 1] - x[b, 1]; dz = x[a, 2] - x[b, 2]; l = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12
            f = (l - L[e]) / (l * (ww + C[e] / (dt * dt)))
            x[a, 0] -= w[a] * f * dx; x[a, 1] -= w[a] * f * dy; x[a, 2] -= w[a] * f * dz; x[b, 0] += w[b] * f * dx; x[b, 1] += w[b] * f * dy; x[b, 2] += w[b] * f * dz
        for q in range(len(pairs)):
            a, b = pairs[q, 0], pairs[q, 1]; ww = w[a] + w[b]
            if ww == 0: continue
            dx = x[a, 0] - x[b, 0]; dy = x[a, 1] - x[b, 1]; dz = x[a, 2] - x[b, 2]; l = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12
            if l < pd:
                f = .5 * (l - pd) / (l * ww)
                x[a, 0] -= w[a] * f * dx; x[a, 1] -= w[a] * f * dy; x[a, 2] -= w[a] * f * dz; x[b, 0] += w[b] * f * dx; x[b, 1] += w[b] * f * dy; x[b, 2] += w[b] * f * dz
        for i in range(n):
            if w[i] == 0: continue
            d = 0.
            for k in range(3): d += (x[i, k] - cp[i, k]) * cn[i, k]
            d -= thick[i]
            if d < 0 and d > -.09:
                for k in range(3): x[i, k] -= d * cn[i, k]
                t0 = 0.
                for k in range(3): t0 += (x[i, k] - old[i, k]) * cn[i, k]
                for k in range(3): x[i, k] -= mu * ((x[i, k] - old[i, k]) - t0 * cn[i, k])
            for k in range(3): v[i, k] = (x[i, k] - old[i, k]) / dt
            sp = np.sqrt(v[i, 0] ** 2 + v[i, 1] ** 2 + v[i, 2] ** 2)
            if sp > 3.:
                for k in range(3): v[i, k] *= 3. / sp


class Collider:
    """A cloud of surface points with outward normals."""
    def __init__(self): self.p, self.n = [], []
    def add(self, P, Nn): self.p.append(P); self.n.append(Nn); self.tree = None; return self
    def near(self, x, reach=.12):
        if self.tree is None: self.P = np.concatenate(self.p); self.N = np.concatenate(self.n); self.tree = cKDTree(self.P)
        d, i = self.tree.query(x, k=4, distance_upper_bound=reach); i0 = i[:, 0]; far = i0 == len(self.P); i = np.where(i == len(self.P), i0[:, None], i); i[far] = 0
        w = 1 / (np.where(np.isfinite(d), d, 9.) ** 2 + 4e-6); w /= w.sum(1, keepdims=True); n = unit((self.N[i] * w[..., None]).sum(1)); p = (self.P[i] * w[..., None]).sum(1)
        h = ((x - p) * n).sum(1); cp = p + (x - p) - n * h[:, None]; cp[far] = x[far] - 9 * n[far]; return cp, n


def drape(X, F, R, collider, pin=None, goal=None, goal_k=None, seconds=1.1, thick=.003, bend=1., stretch=0., shear=2e-7, gravity=(0, -9.8, 0), damp=.9975, mu=.25, grow=None, self_d=0., rate=60, sub=16, stiff=0., mask=None):
    """X start, R rest shape (metric), pin: per vertex 0/1 held in place, goal_k: soft pull to `goal`.
    grow: per vertex factor on rest lengths. Returns the settled positions."""
    X = np.array(X, float); n = len(X); P, L, C, kind = springs(F, R, bend, stretch, shear)
    if grow is not None: L = L * (np.asarray(grow)[P[:, 0]] + np.asarray(grow)[P[:, 1]]) / 2
    w = np.ones(n) if pin is None else 1. - np.clip(pin, 0, 1); w = np.where(w < .5, 0., 1.)
    o = np.argsort(-np.maximum(X[P[:, 0], 1], X[P[:, 1], 1])); P, L, C = P[o], L[o], C[o]
    v = np.zeros_like(X); goal = X.copy() if goal is None else np.array(goal, float); gk = np.zeros(n) if goal_k is None else np.asarray(goal_k, float) * .02
    thick = np.broadcast_to(np.asarray(thick, float), n).copy(); dt = 1 / rate / sub; pairs = np.zeros((0, 2), np.int64); T = tris(F); frames = int(seconds * rate)
    near = None
    if self_d > 0:
        near = cKDTree(R)
    for f in range(frames):
        cp, cn = collider.near(X)
        if self_d > 0 and f % 3 == 0:
            pr = cKDTree(X).query_pairs(self_d * 1.6, output_type="ndarray"); r = np.linalg.norm(R[pr[:, 0]] - R[pr[:, 1]], axis=1); pairs = pr[r > self_d * 3].astype(np.int64)
        ramp = min(1., .25 + f / (frames * .3)); late = damp if f < frames * .8 else damp - .01
        _run(X, v, w, P, L, C, cp, cn, thick, goal, gk, sub, dt, np.asarray(gravity, float) * ramp, late, mu, pairs, self_d, f)
        if not np.isfinite(X).all(): raise RuntimeError("cloth blew up")
    return X
