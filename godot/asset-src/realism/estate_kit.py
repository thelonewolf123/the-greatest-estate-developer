"""Builds the estate's solid things out of numbers: beams, stones, tiles, pots.

Run with a Python that has numpy (and g++ on the PATH for the light bake):
    /opt/bpyenv/bin/python -I  is NOT used here, because -I hides this folder; use
    PYTHONSAFEPATH= /opt/bpyenv/bin/python asset-src/realism/<script>.py
Everything is in Godot's frame: metres, +Y up, a front door looks along +Z.
A Mesh collects triangles with a skin (which material), a tint and a texture
position in metres. save() bakes soft light into the corners and writes a .raw file
that tools/realism/pack_meshes.gd turns into a compressed Godot mesh.
"""
import ctypes, json, math, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get("ESTATE_RAW", "/tmp/estate_raw")

# skin: (index, metres covered by one repeat). 0-31 are in the big array, 32+ in the small one.
SKINS = {
    "plaster": (0, 3.0), "plaster_worn": (1, 3.0), "rubble": (2, 2.4), "ashlar": (3, 2.4),
    "oak": (4, 1.5), "boards": (5, 2.0), "thatch": (6, 2.0), "roof": (7, 2.4),
    "cobble": (8, 3.0), "mud": (9, 4.0), "gravel": (10, 3.0), "flags": (11, 3.0),
    "brick": (12, 1.6), "rock": (13, 3.0), "grass": (14, 3.0), "forest": (15, 3.0),
    "sand": (16, 3.0), "soil": (17, 3.0),
    "clay": (32, 1.0), "slate": (33, 1.0), "linen": (34, 0.4), "iron": (35, 0.8),
    "brass": (36, 0.8), "straw": (37, 0.8), "wicker": (38, 0.4), "bark": (39, 1.0),
    "leather": (40, 0.5), "smooth": (41, 1.0), "crust": (42, 0.5), "paint": (43, 0.8),
    # no picture: handled by the shader
    "glass_out": (60, 1.0), "glass_in": (61, 1.0), "flame": (62, 1.0), "ember": (63, 1.0),
}

_lib = None
def lib():
    global _lib
    if _lib is None:
        so = "/tmp/estate_bake.so"
        src = os.path.join(HERE, "bake.cpp")
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
            tmp = so + ".%d" % os.getpid()
            subprocess.check_call(["g++", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC", src, "-o", tmp])
            os.replace(tmp, so)
        _lib = ctypes.CDLL(so)
    return _lib


# --- noise ---------------------------------------------------------------------
def _h(ix, iy, iz, seed):
    n = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + iz.astype(np.int64) * 2147483647 + seed * 974711) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffffff) / 0xffffff

def noise3(p, scale=1.0, seed=0):
    """Smooth value noise, -1..1. p is (n,3)."""
    q = np.asarray(p, float) * scale
    i = np.floor(q); f = q - i; f = f * f * f * (f * (f * 6 - 15) + 10)
    i = i.astype(np.int64)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * _h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return out * 2 - 1

def fbm3(p, scale=1.0, seed=0, octaves=3):
    a, s = 0, 0
    for o in range(octaves):
        a = a + noise3(p, scale * 2 ** o, seed + o * 17) * .5 ** o; s += .5 ** o
    return a / s


def hexc(h):
    h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])

def rot_y(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_x(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rot_z(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def unit(v):
    v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-9)


class Mesh:
    """Triangles with everything the estate shader wants. Corners are kept apart
    until save(), so hard edges stay hard."""
    def __init__(self, seed=1):
        self.p, self.n, self.uv, self.c, self.k = [], [], [], [], []
        self.rng = np.random.default_rng(seed)
        self.seed = seed
        self.lamps = []            # x, y, z, power: candles and hearths for the bake
        self.stack = [(np.eye(3), np.zeros(3))]

    # --- placing -----------------------------------------------------------------
    def push(self, at=(0, 0, 0), rot=None):
        R, t = self.stack[-1]; r = np.eye(3) if rot is None else (rot_y(rot) if np.isscalar(rot) else rot)
        self.stack.append((R @ r, R @ np.asarray(at, float) + t)); return self
    def pop(self): self.stack.pop(); return self
    def __enter__(self): return self
    def __exit__(self, *a): self.pop()

    def lamp(self, at, power):
        R, t = self.stack[-1]; q = R @ np.asarray(at, float) + t; self.lamps.append([*q, power])

    def tris(self, p, n, uv, skin, tint=(.5, .5, .5), grime=0.0):
        """p (m,3,3), n (m,3,3), uv (m,3,2) in metres. tint .5 grey leaves the picture as it is."""
        p = np.asarray(p, float); m = len(p)
        if m == 0: return
        n = np.asarray(n, float); uv = np.asarray(uv, float)
        R, t = self.stack[-1]
        idx, metres = SKINS[skin]
        self.p.append((p @ R.T + t).reshape(-1, 3)); self.n.append((n @ R.T).reshape(-1, 3))
        self.uv.append((uv / metres).reshape(-1, 2))
        tint = np.asarray(tint, float)
        if tint.ndim == 1: tint = np.broadcast_to(tint[:3], (m * 3, 3))
        elif tint.ndim == 2 and len(tint) == m: tint = np.repeat(tint[:, None, :3], 3, 1).reshape(-1, 3)
        else: tint = tint.reshape(-1, 3)
        g = np.broadcast_to(np.asarray(grime, float), (m, 3) if np.ndim(grime) < 2 else np.shape(grime)).reshape(-1) if np.ndim(grime) != 1 else np.repeat(grime, 3)
        self.c.append(np.column_stack([tint, g])); self.k.append(np.full(m * 3, idx))

    # --- shapes ------------------------------------------------------------------
    def grid(self, P, UV, skin, tint=(.5, .5, .5), smooth=True, grime=0.0, flip=False, closed=False):
        """A sheet of points P (a,b,3) with texture positions UV (a,b,2)."""
        P = np.asarray(P, float); UV = np.asarray(UV, float)
        du = np.zeros_like(P); dv = np.zeros_like(P)
        if closed:
            Q = P[:, :-1]
            dv[:, :-1] = np.roll(Q, -1, 1) - np.roll(Q, 1, 1); dv[:, -1] = dv[:, 0]
        else:
            dv[:, 1:-1] = P[:, 2:] - P[:, :-2]; dv[:, 0] = P[:, 1] - P[:, 0]; dv[:, -1] = P[:, -1] - P[:, -2]
        du[1:-1] = P[2:] - P[:-2]; du[0] = P[1] - P[0]; du[-1] = P[-1] - P[-2]
        N = np.cross(du, dv); l = np.linalg.norm(N, axis=2, keepdims=True); N = N / np.where(l < 1e-12, 1, l)
        for i, j in ((0, 1), (-1, -2)):             # a row drawn together to a point (a pole) faces the way its neighbours do
            if len(P) > 2 and np.ptp(P[i], axis=0).max() < 1e-7 or (len(P) == 2 and l[i].max() < 1e-12):
                a = N[j].mean(0); f = np.linalg.norm(a)
                if f > 1e-6: N[i] = a / f
        if flip: N = -N
        def q(A): return A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:]
        a, b, c, d = q(P); na, nb, nc, nd = q(N); ua, ub, uc, ud = q(UV)
        def two(a, b, c, d):
            t1 = np.stack([a, b, c], 2); t2 = np.stack([a, c, d], 2)
            if flip: t1 = t1[:, :, ::-1]; t2 = t2[:, :, ::-1]
            return np.concatenate([t1.reshape(-1, 3, a.shape[-1]), t2.reshape(-1, 3, a.shape[-1])])
        p, n, uv = two(a, b, c, d), two(na, nb, nc, nd), two(ua, ub, uc, ud)
        fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); L = np.linalg.norm(fn, axis=1)
        keep = L > 1e-9
        if not smooth: n = np.repeat((fn / np.where(L < 1e-12, 1, L)[:, None])[:, None], 3, 1)
        t = np.asarray(tint, float); g = grime
        if t.ndim == 3: t = two(*q(t))[keep].reshape(-1, 3)
        if np.ndim(g) == 2: g = two(*q(np.asarray(g, float)[..., None]))[keep][..., 0]
        self.tris(p[keep], n[keep], uv[keep], skin, t, g)

    def box(self, at, size, skin="oak", tint=(.5, .5, .5), rot=None, bevel=None, grain=None, rough=0.0, cuts=1, grime=0.0, open=()):
        """A worn box. grain: axis the wood runs along (default the longest). rough: how
        crooked, in metres. cuts: slices along the grain, so a long one can sag.
        open: faces left out, e.g. ('-y',)."""
        size = np.asarray(size, float); h = size / 2
        b = min(bevel if bevel is not None else .012, h.min() * .45)
        ax = int(np.argmax(size)) if grain is None else "xyz".index(grain)
        o = self.rng.random(2) * 7
        with self.push(at, rot):
            for f in range(3):
                for s in (-1, 1):
                    if ("+" if s > 0 else "-") + "xyz"[f] in open: continue
                    u, v = [(1, 2), (2, 0), (0, 1)][f]
                    if ax == v: u, v = v, u            # u runs along the grain when it can
                    nu = max(cuts, 1) if u == ax else 1
                    us = np.concatenate([[-h[u], ], np.linspace(-h[u] + b, h[u] - b, nu + 1), [h[u]]])
                    vs = np.array([-h[v], -h[v] + b, h[v] - b, h[v]])
                    U, W = np.meshgrid(us, vs, indexing="ij")
                    P = np.zeros(U.shape + (3,)); P[..., u] = U; P[..., v] = W
                    edge = (np.abs(U) > h[u] - b * .5) | (np.abs(W) > h[v] - b * .5)
                    P[..., f] = s * np.where(edge, h[f] - b * .55, h[f])
                    # corners of the bevel pull in
                    P[..., u] = np.where(np.abs(U) > h[u] - b * .5, np.sign(U) * (h[u] - b * .45), U)
                    P[..., v] = np.where(np.abs(W) > h[v] - b * .5, np.sign(W) * (h[v] - b * .45), W)
                    if rough: P = self._crook(P, rough)
                    N = np.zeros_like(P); N[..., f] = s
                    N[..., u] += np.where(np.abs(U) > h[u] - b * .5, np.sign(U) * .9, 0)
                    N[..., v] += np.where(np.abs(W) > h[v] - b * .5, np.sign(W) * .9, 0)
                    N /= np.linalg.norm(N, axis=2, keepdims=True)
                    UV = np.stack([U + o[0] + f * .37, W + o[1] + f * .71 + s * .13], 2)
                    even = np.linalg.det(np.eye(3)[[f, u, v]]) * s > 0
                    self._sheet(P, N, UV, skin, tint, grime, not even)

    def slab(self, at, size, skin="oak", tint=(.5, .5, .5), rot=None, grain=None, grime=0.0, open=()):
        """A plain six-sided block, two triangles a side. For small things and hidden parts."""
        size = np.asarray(size, float); h = size / 2
        ax = int(np.argmax(size)) if grain is None else "xyz".index(grain); o = self.rng.random(2) * 7
        with self.push(at, rot):
            for f in range(3):
                for s in (-1, 1):
                    if ("+" if s > 0 else "-") + "xyz"[f] in open: continue
                    u, v = [(1, 2), (2, 0), (0, 1)][f]
                    if ax == v: u, v = v, u
                    c = np.zeros((4, 3)); c[:, f] = s * h[f]; c[:, u] = np.array([-1, 1, 1, -1]) * h[u]; c[:, v] = np.array([-1, -1, 1, 1]) * h[v]
                    if (np.linalg.det(np.eye(3)[[f, u, v]]) * s) < 0: c = c[::-1]
                    n = np.zeros(3); n[f] = s; t = c[[0, 1, 2, 0, 2, 3]].reshape(2, 3, 3)
                    self.tris(t, np.broadcast_to(n, (2, 3, 3)), t[..., [u, v]] + o + f * .37, skin, tint, grime)

    def bar(self, at, size, skin="oak", tint=(.5, .5, .5), rot=None, bevel=None, grain=None, rough=0.0, cuts=1, grime=0.0, open=()):
        """Like box(), but only the long edges are worn: 28 triangles instead of 108. For
        planks, posts and rails."""
        size = np.asarray(size, float); ax = int(np.argmax(size)) if grain is None else "xyz".index(grain); u, v = (ax + 1) % 3, (ax + 2) % 3
        hu, hv, L = size[u] / 2, size[v] / 2, size[ax]; b = min(bevel if bevel is not None else .012, min(hu, hv) * .45); o = self.rng.random(2) * 7
        ring = np.array([[hu, -hv + b], [hu, hv - b], [hu - b, hv], [-hu + b, hv], [-hu, hv - b], [-hu, -hv + b], [-hu + b, -hv], [hu - b, -hv]]); nr = np.array([[1, 0], [1, 0], [0, 1], [0, 1], [-1, 0], [-1, 0], [0, -1], [0, -1.0]])
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([ring, ring[:1]]), axis=0), axis=1))]); n = max(cuts, 1) + 1
        ring = np.vstack([ring, ring[:1]]); nr = np.vstack([nr, nr[:1]]); X = np.linspace(-L / 2, L / 2, n)
        P = np.zeros((n, 9, 3)); P[..., ax] = X[:, None]; P[..., u] = ring[:, 0]; P[..., v] = ring[:, 1]; N = np.zeros((n, 9, 3)); N[..., u] = nr[:, 0]; N[..., v] = nr[:, 1]
        UV = np.stack([np.repeat(X[:, None], 9, 1) + o[0], np.repeat(run[None], n, 0) + o[1]], 2)
        with self.push(at, rot):
            if rough: P = self._crook(P, rough)
            skip = {("+" if s_ > 0 else "-") + "xyz"[a]: k for a, s_, k in ((u, 1, 0), (v, 1, 2), (u, -1, 4), (v, -1, 6))}
            out = [skip[f] for f in open if f in skip]
            for j in range(8):
                if j not in out: self._sheet(P[:, j:j + 2], N[:, j:j + 2], UV[:, j:j + 2], skin, tint, grime, True)
            for i, s_ in ((0, -1), (n - 1, 1)):
                if ("+" if s_ > 0 else "-") + "xyz"[ax] in open: continue
                e = P[i, :8]; T = np.stack([np.repeat(e[:1], 6, 0), e[1:7], e[2:8]], 1); T = T[:, ::-1] if s_ < 0 else T
                m = np.zeros(3); m[ax] = s_; self.tris(T, np.broadcast_to(m, T.shape), T[..., [u, v]] + o, skin, tint, grime)

    def flat(self, poly, toward, skin="oak", tint=(.5, .5, .5), uv=None, grime=0.0):
        """One flat convex shape (k,3) seen from the side `toward` points to."""
        q = np.asarray(poly, float); k = len(q); T = np.stack([np.repeat(q[:1], k - 2, 0), q[1:-1], q[2:]], 1); n = np.cross(q[1] - q[0], q[2] - q[0])
        for i in range(2, k - 1): n = n + np.cross(q[i] - q[0], q[i + 1] - q[0])
        n = unit(n)
        if n @ np.asarray(toward, float) < 0: n = -n; T = T[:, ::-1]
        x = unit(np.cross(n, [.13, .9, .31])); y = np.cross(n, x); self.tris(T, np.broadcast_to(n, T.shape), np.stack([T @ x, T @ y], 2) if uv is None else uv, skin, tint, grime)

    def _crook(self, P, amount):
        R, t = self.stack[-1]; w = P.reshape(-1, 3) @ R.T + t
        d = np.stack([noise3(w, 1.1, self.seed + 3), noise3(w, 1.1, self.seed + 5), noise3(w, 1.1, self.seed + 7)], 1) * amount
        d += np.stack([noise3(w, 6., self.seed + 13), noise3(w, 6., self.seed + 15), noise3(w, 6., self.seed + 17)], 1) * amount * .25
        return P + (d @ R).reshape(P.shape)

    def _sheet(self, P, N, UV, skin, tint, grime, flip):
        def q(A): return A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:]
        def two(A):
            a, b, c, d = q(A); t1 = np.stack([a, b, c], 2); t2 = np.stack([a, c, d], 2)
            if flip: t1 = t1[:, :, ::-1]; t2 = t2[:, :, ::-1]
            return np.concatenate([t1.reshape(-1, 3, A.shape[-1]), t2.reshape(-1, 3, A.shape[-1])])
        self.tris(two(P), two(N), two(UV), skin, tint, grime)

    def beam(self, a, b, w=.2, h=.2, skin="oak", tint=(.5, .5, .5), rough=.012, up=(0, 1, 0), bevel=.018, step=.8, grime=0.0, open=()):
        """A hewn timber from a to b. w across, h along `up`."""
        a = np.asarray(a, float); b = np.asarray(b, float); L = np.linalg.norm(b - a)
        z = (b - a) / L; up = np.asarray(up, float)
        if abs(np.dot(z, unit(up))) > .98: up = np.array([0, 0, 1.0]) if abs(z[2]) < .9 else np.array([1.0, 0, 0])
        x = unit(np.cross(up, z)); y = np.cross(z, x)
        self.box((a + b) / 2, (w, h, L), skin, tint, np.column_stack([x, y, z]), bevel, "z", rough, max(1, int(round(L / step))), grime, open)

    def lathe(self, profile, segs=16, skin="clay", tint=(.5, .5, .5), at=(0, 0, 0), rot=None, smooth=True, wobble=0.0, grime=0.0, hard=35):
        """Turn a list of (radius, height) round +Y. Corners sharper than `hard` degrees stay crisp."""
        prof = np.asarray(profile, float); ang = np.linspace(0, 2 * math.pi, segs + 1)
        d = np.diff(prof, axis=0); run = np.concatenate([[0], np.cumsum(np.linalg.norm(d, axis=1))])
        cuts = [0]
        for i in range(1, len(prof) - 1):
            c = np.dot(unit(d[i - 1]), unit(d[i]))
            if c < math.cos(math.radians(hard)): cuts.append(i)
        cuts.append(len(prof) - 1); o = self.rng.random(2) * 3
        with self.push(at, rot):
            for s, e in zip(cuts[:-1], cuts[1:]):
                r, y = prof[s:e + 1, 0], prof[s:e + 1, 1]
                R = r[:, None] * (1 + wobble * np.sin(ang * 3 + o[0] * 5)[None, :])
                P = np.stack([R * np.cos(ang)[None], np.repeat(y[:, None], segs + 1, 1), R * np.sin(ang)[None]], 2)
                rr = max(r.max(), .01)
                UV = np.stack([np.repeat((ang * rr)[None], e - s + 1, 0) + o[0], np.repeat(run[s:e + 1, None], segs + 1, 1) + o[1]], 2)
                self.grid(P, UV, skin, tint, smooth, grime, closed=True)

    def tube(self, path, radius=.02, segs=8, skin="oak", tint=(.5, .5, .5), caps=True, grime=0.0):
        """A round bar, rope or branch through points. radius may be a list."""
        path = np.asarray(path, float); n = len(path); r = np.broadcast_to(np.asarray(radius, float), (n,))
        T = np.gradient(path, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
        ref = np.array([0, 1.0, 0]) if abs(T[0][1]) < .9 else np.array([1.0, 0, 0])
        ang = np.linspace(0, 2 * math.pi, segs + 1); P = np.zeros((n, segs + 1, 3)); o = self.rng.random(2) * 3
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        for i in range(n):
            x = unit(np.cross(ref, T[i])); y = np.cross(T[i], x); ref = y
            P[i] = path[i] + r[i] * (np.cos(ang)[:, None] * x + np.sin(ang)[:, None] * y)
        UV = np.stack([np.repeat(run[:, None], segs + 1, 1) + o[0], np.repeat((ang * max(r.max(), .01))[None], n, 0) + o[1]], 2)
        self.grid(P, UV, skin, tint, True, grime, flip=True, closed=True)
        if caps:
            for i, s in ((0, -1), (n - 1, 1)):
                ring = P[i, :-1]; c = path[i]; m = segs
                tri = np.stack([np.repeat(c[None], m, 0), ring, np.roll(ring, -1, 0)], 1)
                if s < 0: tri = tri[:, ::-1]
                self.tris(tri, np.broadcast_to(T[i] * s, tri.shape), (tri @ np.column_stack([unit(np.cross(T[i], [.3, .8, .5])), unit(np.cross(T[i], np.cross(T[i], [.3, .8, .5])))])), skin, tint, grime)

    def stone(self, at, size, skin="rock", tint=(.5, .5, .5), rot=None, detail=3, lump=.12, square=.55, grime=0.0, seed=None):
        """One rounded stone. square 0 = pebble, 1 = nearly a block."""
        size = np.asarray(size, float); sd = int(self.rng.integers(1 << 20)) if seed is None else seed
        g = np.linspace(-1, 1, detail + 1); o = self.rng.random(2) * 5
        start = len(self.p)
        with self.push(at, rot):
            for f in range(3):
                for s in (-1, 1):
                    u, v = (f + 1) % 3, (f + 2) % 3
                    U, W = np.meshgrid(g, g, indexing="ij"); C = np.zeros(U.shape + (3,))
                    C[..., f] = s; C[..., u] = U; C[..., v] = W
                    S = C / np.linalg.norm(C, axis=2, keepdims=True)
                    Q = S * (1 - square) + C * square * .93
                    q = Q.reshape(-1, 3); q = q * (1 + lump * (noise3(q, 1.3, sd) + .4 * noise3(q, 3.1, sd + 1)))[:, None]
                    P = q.reshape(Q.shape) * size / 2
                    self.grid(P, np.stack([P[..., u] + o[0], P[..., v] + o[1]], 2), skin, tint, True, grime, flip=s < 0)
        self.weld(start)

    def weld(self, start=0):
        """Average the normals of corners that touch, from part `start` on: no seams on round things."""
        p = np.concatenate(self.p[start:]); n = np.concatenate(self.n[start:])
        _, inv = np.unique(np.round(p * 5000).astype(np.int64), axis=0, return_inverse=True); inv = inv.reshape(-1)
        a = np.stack([np.bincount(inv, n[:, i]) for i in range(3)], 1)[inv]
        a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9); i = 0
        for j in range(start, len(self.n)): self.n[j] = a[i:i + len(self.n[j])]; i += len(self.n[j])

    def panel(self, outline, depth, skin="oak", tint=(.5, .5, .5), at=(0, 0, 0), rot=None, grime=0.0):
        """A flat shape (list of x,y, anticlockwise, convex or star-shaped round its middle) with thickness."""
        o = np.asarray(outline, float); c = o.mean(0); m = len(o); nx = np.roll(o, -1, 0)
        with self.push(at, rot):
            for s in (1, -1):
                t = np.stack([np.repeat(c[None], m, 0), o, nx], 1); p = np.dstack([t, np.full((m, 3), s * depth / 2)])
                if s < 0: p = p[:, ::-1]
                self.tris(p, np.broadcast_to([0, 0, s], p.shape), p[..., :2], skin, tint, grime)
            e = nx - o; n = np.stack([e[:, 1], -e[:, 0], 0 * e[:, 0]], 1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            a = np.column_stack([o, np.full(m, depth / 2)]); b = np.column_stack([o, np.full(m, -depth / 2)])
            c_, d = np.column_stack([nx, np.full(m, -depth / 2)]), np.column_stack([nx, np.full(m, depth / 2)])
            p = np.concatenate([np.stack([a, b, c_], 1), np.stack([a, c_, d], 1)])
            uv = np.stack([p[..., 0] + p[..., 1], p[..., 2]], 2)
            self.tris(p, np.repeat(np.concatenate([n, n])[:, None], 3, 1), uv, skin, tint, grime)

    def cloth(self, P, thick=.004, skin="linen", tint=(.5, .5, .5), scale=1.0, grime=0.0):
        """A sheet seen from both sides. P (a,b,3)."""
        P = np.asarray(P, float)
        du = np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1); dv = np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0)
        U, W = np.meshgrid(np.concatenate([[0], np.cumsum(du)]), np.concatenate([[0], np.cumsum(dv)]), indexing="ij")
        UV = np.stack([U, W], 2) * scale
        n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
        self.grid(P + n * thick / 2, UV, skin, tint, True, grime); self.grid(P - n * thick / 2, UV, skin, tint, True, grime, flip=True)

    def add(self, other, at=(0, 0, 0), rot=None, scale=1.0):
        """Copy another Mesh in."""
        R, t = self.stack[-1]; r = np.eye(3) if rot is None else (rot_y(rot) if np.isscalar(rot) else rot)
        A = R @ r; b = R @ np.asarray(at, float) + t
        for p, n, uv, c, k in zip(other.p, other.n, other.uv, other.c, other.k):
            self.p.append(p * scale @ A.T + b); self.n.append(n @ A.T); self.uv.append(uv); self.c.append(c); self.k.append(k)
        for l in other.lamps: self.lamps.append([*(A @ (np.asarray(l[:3]) * scale) + b), l[3]])

    # --- finishing ----------------------------------------------------------------
    def arrays(self):
        return tuple(np.concatenate(x) for x in (self.p, self.n, self.uv, self.c, self.k))

    def count(self): return sum(len(p) for p in self.p) // 3

    def save(self, name, rays=72, bounces=2, reach=30.0, ground=None, around=None, light=True, lod=True, meta=None, fill=0.0, indoor=0.0, lift=0.0, skip=0, gain=1.0, calm=0.0):
        """ground: height of plain ground under it (darkens the foot). around: another Mesh that only casts.
        fill: daylight that hangs in a closed room after many bounces, added where no sky is seen (about .015).
        gain: how much brighter than measured the windows light the room.
        calm: metres over which the measured light is evened out (few rays find a small window).
        skip: triangles before this one only take part in the light; they are not written.
        lift: plaster is measured this far out from the wall, clear of the timbers let into it, so panels don't smudge at the edges.
        indoor: for furniture the game puts into rooms: open sky turns into this much window light (about .08) and a little lamplight."""
        p, n, uv, c, k = self.arrays()
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        out = np.ones((len(p), 3)) * [1, 0, 0]
        if light:
            tri = p.reshape(-1, 9).astype(np.float32); kk = k[::3]
            emit = np.zeros((len(tri), 2), np.float32); emit[kk == 62, 0] = 6; emit[kk == 63, 0] = 5; emit[kk == 61, 1] = 1
            alb = np.full(len(tri), .42, np.float32); alb[np.isin(kk, [0, 1])] = .6; alb[np.isin(kk, [4, 5, 35, 39, 40])] = .28; alb[kk >= 60] = 0
            if around is not None:
                q = around.arrays()[0].reshape(-1, 9).astype(np.float32); tri = np.vstack([tri, q])
                emit = np.vstack([emit, np.zeros((len(q), 2), np.float32)]); alb = np.concatenate([alb, np.full(len(q), .4, np.float32)])
            if ground is not None:
                r = 60; g = np.array([[-r, ground, -r, -r, ground, r, r, ground, r], [-r, ground, -r, r, ground, r, r, ground, -r]], np.float32)
                tri = np.vstack([tri, g]); emit = np.vstack([emit, np.zeros((2, 2), np.float32)]); alb = np.concatenate([alb, np.full(2, .3, np.float32)])
            key = np.round(np.column_stack([p * 400, n * 20])).astype(np.int64)
            _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
            q0 = p[first] + n[first] * (np.isin(k[first], [0, 1]) * lift)[:, None]
            pts = q0.astype(np.float32); nr = n[first].astype(np.float32); res = np.zeros((len(pts), 3), np.float32)
            L = np.asarray(self.lamps, np.float32).reshape(-1, 4)
            F = ctypes.POINTER(ctypes.c_float); f = lambda a: np.ascontiguousarray(a, np.float32).ctypes.data_as(F)
            tri = np.ascontiguousarray(tri); emit = np.ascontiguousarray(emit); L = np.ascontiguousarray(L)
            lib().bake(f(tri), len(tri), f(emit), f(alb), f(pts), f(nr), len(pts), f(L), len(L), rays, bounces, ctypes.c_float(reach), res.ctypes.data_as(F))
            if calm:
                from scipy.spatial import cKDTree
                T = cKDTree(pts)
                for reach_ in (calm, calm * .6):
                    d_, j = T.query(pts, k=24, distance_upper_bound=reach_ * 2, workers=-1); ok = np.isfinite(d_); j = np.where(ok, j, 0); w = np.where(ok, np.exp(-(np.where(ok, d_, 0) / reach_) ** 2), 0) * np.clip((nr[j] * nr[:, None]).sum(2), 0, 1) ** 3 + 1e-9; res = ((res[j] * w[..., None]).sum(1) / w.sum(1)[:, None]).astype(np.float32)
            res[:, 2] *= gain
            if fill: d = res[:, 0] < (2 if gain != 1 else .10); res[d, 2] += res[d, 0]; res[d, 0] = 0; res[:, 2] += fill * np.clip(1 - res[:, 0] * 8, 0, 1)   # the bit of sky through a door counts as window light, so no moss grows indoors
            if indoor: res[:, 2] += res[:, 0] * indoor; res[:, 1] += res[:, 0] * indoor * .35; res[:, 0] = 0
            out = res[inv]
        q = skip * 3; write_raw(name, p[q:], n[q:], uv[q:], c[q:], k[q:], out[q:], lod, meta)
        return len(p) // 3


def write_raw(name, p, n, uv, c, k, light, lod=True, meta=None):
    """light: sky, fire, window. Fire and window are stored by square root so dim light keeps its steps."""
    sky = np.clip(light[:, 0], 0, 1); fire = np.clip(np.sqrt(np.maximum(light[:, 1], 0) / 4), 0, 1); win = np.clip(np.sqrt(np.maximum(light[:, 2], 0)), 0, 1)
    col = np.round(np.column_stack([np.clip(c[:, :3], 0, 1), k / 255]) * 255).astype(np.uint8)
    cus = np.round(np.column_stack([sky, fire, win, np.clip(c[:, 3], 0, 1)]) * 255).astype(np.uint8)
    row = np.column_stack([np.round(p * 2000), np.round(n * 100), np.round(uv * 2048), col, cus]).astype(np.int64)
    _, first, inv = np.unique(row, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1).astype(np.int32)
    os.makedirs(RAW, exist_ok=True)
    head = {"verts": int(len(first)), "index": int(len(inv)), "lod": bool(lod), "meta": meta or {}}
    tmp = f"{RAW}/{name}.tmp"
    with open(tmp, "wb") as fh:
        h = json.dumps(head).encode(); fh.write(np.uint32(len(h)).tobytes()); fh.write(h)
        fh.write(p[first].astype("<f4").tobytes()); fh.write(n[first].astype("<f4").tobytes()); fh.write(uv[first].astype("<f4").tobytes())
        fh.write(col[first].tobytes()); fh.write(cus[first].tobytes())
        # Godot winds clockwise; everything above is anticlockwise.
        fh.write(inv.reshape(-1, 3)[:, ::-1].astype("<i4").tobytes())
    os.replace(tmp, f"{RAW}/{name}.raw")
