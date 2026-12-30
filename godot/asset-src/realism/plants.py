"""Grows the valley's trees, bushes, flowers and boulders as meshes.
    ESTATE_RAW=/tmp/plants_raw /opt/bpyenv/bin/python asset-src/realism/plants.py [name ...]
then  godot --headless --path godot -s res://tools/realism/pack_meshes.gd -- /tmp/plants_raw res://assets/models/plants
Names are the ones in data/world/props.json. NAME is the near mesh, NAME_b the middle-distance one.
Corners carry: COLOR.rgb tint, .a skin (50 = the leaf sheet of plants_atlas.py);
CUSTOM0 r open sky, g how far it sways, b light let through, a moss.
"""
import math, sys
import numpy as np
from estate_kit import Mesh, SKINS, write_raw, noise3, fbm3, unit, hexc, rot_y, rot_x, rot_z
from plants_atlas import CELLS
SKINS["leaf"] = (50, 1.0)
UP = np.array([0, 1.0, 0])

class Plant:
    def __init__(s, seed): s.r = np.random.default_rng(seed); s.parts = []; s.seed = seed; s.blobs = []
    def raw(s, p, n, uv, tint, k, ao, sway, through=0.0, moss=0.0):
        m = len(p); f = lambda v: np.broadcast_to(np.asarray(v, float), (m,)); t = np.broadcast_to(np.asarray(tint, float), (m, 3))
        s.parts.append((np.asarray(p, float), np.asarray(n, float), np.asarray(uv, float), np.column_stack([t, f(moss)]), np.full(m, k), np.column_stack([f(ao), f(sway), f(through)])))
    def solid(s, mesh, ao=1.0, sway=0.0, moss=0.0):
        p, n, uv, c, k = mesh.arrays(); a = ao(p, n) if callable(ao) else ao; w = sway(p) if callable(sway) else sway; m = moss(p, n) if callable(moss) else moss
        for key in np.unique(k):
            q = k == key; pick = lambda v: v[q] if np.ndim(v) else v
            s.raw(p[q], n[q], uv[q], c[q, :3], key, pick(a), pick(w), 0, pick(m))
    def card(s, base, up, right, h, w, cell, tint=(.5, .5, .5), normal=None, ao=1.0, sway=(0, 1), through=.55, segs=1, droop=0.0, flip=None, cup=0.0):
        """A picture from the sheet: base is the middle of its lower edge. normal: function(points) -> normals."""
        x, y, cw, ch = CELLS[cell]; e = .004; u0, u1 = (x + e) / 4, (x + cw - e) / 4; v0, v1 = (y + e) / 3, (y + ch - e) / 3
        if (s.r.random() < .5) if flip is None else flip: u0, u1 = u1, u0
        up = unit(up); right = unit(right - np.dot(right, up) * up); fw = np.cross(right, up); P, T = [], []; c = np.asarray(base, float).copy(); d = up.copy()
        for i in range(segs + 1):
            t = i / segs; P.append([c - right * w / 2 + fw * cup * w, c + right * w / 2 + fw * cup * w]); T.append([(u0, v1 + (v0 - v1) * t), (u1, v1 + (v0 - v1) * t)])
            if i < segs: d = unit(d - UP * droop / segs); c = c + d * h / segs
        P = np.array(P); T = np.array(T); tris, uv, hh = [], [], []
        for i in range(segs):
            a, b, c_, d_ = (i, 0), (i, 1), (i + 1, 1), (i + 1, 0)
            for tr in ((a, b, c_), (a, c_, d_)): tris += [P[q] for q in tr]; uv += [T[q] for q in tr]; hh += [q[0] / segs for q in tr]
        p = np.array(tris); hh = np.array(hh); n = normal(p) if normal else np.repeat(np.cross(right, up)[None], len(p), 0)
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); A = ao(p) if callable(ao) else ao
        s.raw(p, n, np.array(uv), tint, 50, A, sway[0] + (sway[1] - sway[0]) * hh, through)
    def shade(s, p, k=.55, dirs=26, low=.10):
        """Open sky at points inside a cloud of leaf blobs (centre, radius, density)."""
        B = np.array(s.blobs); i = np.arange(dirs) + .5; y = 1 - i / dirs * 1.15; a = i * 2.39996; D = np.stack([np.cos(a) * np.sqrt(np.maximum(0, 1 - y * y)), y, np.sin(a) * np.sqrt(np.maximum(0, 1 - y * y))], 1)
        o = p[:, None, :] - B[None, :, :3]; out = np.zeros(len(p)); W = .35 + .65 * np.maximum(D[:, 1], 0)
        for d, w in zip(D, W):
            b = (o * d).sum(2); c = (o * o).sum(2) - B[None, :, 3] ** 2; q = b * b - c; r = np.sqrt(np.maximum(q, 0)); L = np.where(q > 0, np.maximum(-b + r, 0) - np.maximum(-b - r, 0), 0)
            out += w * np.exp(-k * (L * B[None, :, 4]).sum(1))
        return low + (1 - low) * out / W.sum()
    def save(s, name):
        a = [np.concatenate(x) for x in zip(*s.parts)]; p, n, uv, c, k, l = a; l = l.copy(); l[:, 1] = 4 * np.clip(l[:, 1], 0, 1) ** 2; l[:, 2] = np.clip(l[:, 2], 0, 1) ** 2
        write_raw(name, p, n, uv, c, k, l, lod=False); print(name, len(p) // 3, "tris", np.round(p.min(0), 2), np.round(p.max(0), 2), flush=True)

# --- wood -----------------------------------------------------------------------
def colonise(r, pts, trunk, step=.32, reach=2.2, kill=.55, wander=.18, up=.05, limit=900):
    """Branches grow towards the free space in pts, as real crowns do. Returns nodes, parents."""
    X = [np.asarray(t, float) for t in trunk]; par = [-1] + list(range(len(trunk) - 1)); pts = pts.copy()
    for _ in range(90):
        if not len(pts) or len(X) > limit: break
        N = np.array(X); d = np.linalg.norm(pts[:, None] - N[None], axis=2); j = d.argmin(1); m = d[np.arange(len(pts)), j]; ok = m < reach
        if not ok.any(): reach *= 1.4; continue
        new = []
        for i in np.unique(j[ok]):
            v = pts[ok & (j == i)] - N[i]; g = unit((v / np.linalg.norm(v, axis=1, keepdims=True)).sum(0)) + r.normal(0, wander, 3) + UP * up; q = N[i] + unit(g) * step
            if np.linalg.norm(N - q, axis=1).min() > step * .45: new.append((q, i))
        if not new: break
        for q, i in new: X.append(q); par.append(int(i))
        d = np.linalg.norm(pts[:, None] - np.array([q for q, _ in new])[None], axis=2).min(1); pts = pts[d > kill]
    return np.array(X), np.array(par)

def wood(M, X, par, base_r, tip_r=.012, expo=2.4, min_r=.02, segs=(10, 7, 5, 4), tint=(.5, .5, .5), smooth=2, thin=1):
    """Pipe-model thickness, then one tube per run of nodes. Returns node radii and children."""
    n = len(X); kids = [[] for _ in range(n)]
    for i in range(1, n): kids[par[i]].append(i)
    R = np.zeros(n)
    for i in range(n - 1, -1, -1): R[i] = (sum(R[k] ** expo for k in kids[i])) ** (1 / expo) if kids[i] else tip_r
    f = math.log(base_r / tip_r) / math.log(max(R[0] / tip_r, 1.01)); R = tip_r * (R / tip_r) ** f
    X = X.copy()
    for _ in range(smooth):
        Y = X.copy()
        for i in range(1, n):
            if kids[i]: big = max(kids[i], key=lambda k: R[k]); Y[i] = X[i] * .5 + (X[par[i]] + X[big]) * .25
        X = Y
    todo = [(0, None)]
    while todo:
        i, frm = todo.pop(); run = [i]
        while kids[run[-1]]:
            ks = sorted(kids[run[-1]], key=lambda k: -R[k]); todo += [(k, run[-1]) for k in ks[1:]]; run.append(ks[0])
        rad = [R[q] for q in run]; path = [X[q] for q in run]
        if frm is not None: path = [X[frm]] + path; rad = [min(R[frm] * .8, rad[0] * 1.15)] + rad
        keep = [q for q in range(len(path)) if rad[q] >= min_r]
        if len(keep) < 2: continue
        path = np.array(path)[keep]; rad = np.array(rad)[keep]
        if thin > 1 and len(path) > 3: q = np.unique(np.concatenate([[0], np.arange(1, len(path) - 1, thin), [len(path) - 1]])); path, rad = path[q], rad[q]
        g = segs[0] if rad[0] > base_r * .6 else segs[1] if rad[0] > base_r * .3 else segs[2] if rad[0] > base_r * .13 else segs[3]
        M.tube(path, rad, g, "bark", tint, caps=False)
    return X, R, kids

def flare(M, base_r, seed, roots=6, h=.62, spread=1.7, tint=(.5, .5, .5), segs=16, rings=5):
    """Root flare: the foot of the trunk widens into ribs that go into the ground."""
    ang = np.linspace(0, 2 * math.pi, segs + 1); r = np.random.default_rng(seed); ph = r.random() * 6; P, U = [], []
    for i in range(rings + 1):
        t = i / rings; y = -.25 + (h + .25) * t; k = (1 - t) ** 2.4; rib = .5 + .5 * np.cos(ang * roots + ph + .6 * np.sin(ang * 2 + ph)); rad = base_r * (1 - .14 * t * t + k * ((spread - 1) * (.35 + .9 * rib)))
        P.append(np.stack([rad * np.cos(ang), np.full(segs + 1, y), rad * np.sin(ang)], 1)); U.append(np.stack([np.full(segs + 1, y), ang * base_r * 1.2], 1))
    M.grid(np.array(P), np.array(U), "bark", tint, True, 0, closed=True)

def clumps(r, n, centre, rad, size, squash=.8, low=-.55):
    """Leafy masses round a crown: a golden spiral on an ellipsoid, jittered."""
    out = []
    for i in range(n):
        y = 1 - (i + .5) / n * (1 - low); a = i * 2.39996 + r.normal(0, .25); q = math.sqrt(max(0, 1 - y * y)); d = np.array([math.cos(a) * q, y, math.sin(a) * q])
        s_ = size * r.uniform(.8, 1.2); out.append((np.asarray(centre) + d * (np.asarray(rad) - s_ * .55) * r.uniform(.86, 1.08), s_, squash))
    return out

def crown(pl, B, centre, cell, per, size, tint, sway=.55, top=.25, through=.42, hue=.035, inner=.25, droop=0.0):
    r = pl.r; pl.blobs = [(*c, s_, .85) for c, s_, q in B]; centre = np.asarray(centre, float)
    for c, s_, sq in B:
        for i in range(per):
            y = 1 - (i + .5) / per * 1.75; a = i * 2.39996 + r.random() * .8; q = math.sqrt(max(0, 1 - y * y)); d = np.array([math.cos(a) * q, y * sq, math.sin(a) * q])
            if np.dot(unit(c - centre + d * s_), d) < -.35 and r.random() < .75: continue
            deep = r.random() < inner; at = c + d * s_ * (r.uniform(.35, .6) if deep else r.uniform(.72, 1.0)); out = unit(d + (at - centre) * .25)
            face = unit(out * .75 + r.normal(0, .55, 3)); up = unit(np.cross(face, r.normal(0, 1, 3)) + UP * r.uniform(.0, .8) - UP * droop + out * .55); right = np.cross(up, face)
            h = size * r.uniform(.8, 1.2); w = h * r.uniform(.88, 1.05); t = np.asarray(tint) * (1 + r.normal(0, hue)) * np.exp(r.normal(0, .03, 3))
            nrm = lambda p, c=c, s_=s_: .55 * (p - c) / s_ + .75 * (p - centre) / np.linalg.norm(p - centre, axis=1, keepdims=True) + UP * top
            pl.card(at - up * h * .5, up, right, h, w, cell, np.clip(t, 0, 1), nrm, lambda p: pl.shade(p), (sway * .7, sway), through)

def core(pl, centre, rad, cell, n, size, tint):
    """Dark leaves deep in the crown, so the sky doesn't show through the middle."""
    r = pl.r
    for i in range(n):
        y = 1 - (i + .5) / n * 1.7; a = i * 2.39996; q = math.sqrt(max(0, 1 - y * y)); d = np.array([math.cos(a) * q, y, math.sin(a) * q]); at = np.asarray(centre) + d * np.asarray(rad) * r.uniform(.38, .66); up = unit(d + UP * .3 + r.normal(0, .3, 3)); right = np.cross(up, r.normal(0, 1, 3))
        pl.card(at - up * size * .5, up, right, size, size, cell, np.asarray(tint) * .92, lambda p: p - np.asarray(centre) + UP * .5, lambda p: np.clip(pl.shade(p) * .8, .06, .5), (.2, .4), .3)

def broadleaf(name, seed, height, girth, crown_c, crown_r, n, clump, cell, tint, bole, per=20, size=1.05, lean=.12, squash=.8, low=-.80, bark=(.5, .5, .5)):
    r = np.random.default_rng(seed); B = clumps(r, n, crown_c, crown_r, clump, squash, low); pts = np.concatenate([c + r.normal(0, .42, (22, 3)) * s_ for c, s_, q in B])
    k = int(bole / .32); tr = [np.array([lean * math.sin(i * .5 + seed) * max(i - 1, 0) * .09, -.1 + i * .32, lean * math.cos(i * .45 + seed * 2) * max(i - 1, 0) * .08]) for i in range(k)]
    X, par = colonise(r, pts, tr)
    for lod in (0, 1):
        pl = Plant(seed + 1); M = Mesh(seed)
        X2, R, kids = wood(M, X, par, girth, min_r=.030 if lod == 0 else .085, segs=(11, 7, 5, 4) if lod == 0 else (6, 4, 3, 3), tint=bark, thin=1 if lod == 0 else 3)
        if lod == 0: flare(M, girth * 1.02, seed, tint=bark)
        pl.blobs = [(*c, s_, .85) for c, s_, q in B]
        pl.solid(M, ao=lambda p, n: np.clip(pl.shade(p, .5) * (.55 + .45 * np.clip(p[:, 1] / .8, 0, 1)), .08, 1), sway=lambda p: np.clip(p[:, 1] / height - .4, 0, 1) * .25, moss=lambda p, n: np.clip(.95 - p[:, 1] / 1.5, 0, 1) * .75)
        if lod == 0: crown(pl, B, crown_c - UP * .6, cell, per, size, tint, inner=.10); core(pl, crown_c, crown_r, cell, 44, size * 1.5, tint)
        else: crown(pl, B, crown_c - UP * .6, cell, max(4, per // 5), size * 1.75, np.asarray(tint) * .97, inner=.05); core(pl, crown_c, crown_r, cell, 14, size * 2.4, tint)
        pl.save(name + ("" if lod == 0 else "_b"))

def spruce_tree(name, seed, height, girth, radius, tint, whorls=19, bare=.07, droop=.35):
    for lod in (0, 1):
        r = np.random.default_rng(seed); pl = Plant(seed + 5); M = Mesh(seed); lean = r.normal(0, .015, 2); ys = np.linspace(-.1, height * .97, 9 if lod == 0 else 4); path = np.stack([ys * lean[0], ys, ys * lean[1]], 1)
        M.tube(path, girth * (1 - ys / height) ** .85 + .012, 9 if lod == 0 else 5, "bark", (.46, .42, .40), caps=False)
        if lod == 0: flare(M, girth * 1.03, seed, 5, .6, 1.5, (.46, .42, .40), 12, 4)
        shape = lambda y: radius * (1 - ((y / height - bare) / (1 - bare))) ** .82 * (.62 + .38 * np.clip((y / height - bare) * 9, 0, 1))
        def ao(p):
            rr = np.linalg.norm(p[:, [0, 2]], axis=1); R = np.maximum(shape(np.clip(p[:, 1], height * bare, height * .98)), .12); q = np.clip(rr / R, 0, 1.1); return np.clip(.13 + .72 * q ** 1.7 + .30 * np.clip(p[:, 1] / height - .62, 0, 1), .1, 1)
        pl.solid(M, ao=lambda p, n: ao(p) * .8 + .08, sway=lambda p: np.clip(p[:, 1] / height - .3, 0, 1) * .2, moss=lambda p, n: np.clip(1 - p[:, 1] / 1.2, 0, 1) * .8)
        W = whorls if lod == 0 else (18 if height > 9 else 14)
        for i in range(W):
            t0 = (i + r.random() * .5) / W; m = (6 if t0 < .8 else 4) if lod == 0 else 5; a0 = i * 1.1
            for j in range(m):
                t = min(t0 + r.random() * .8 / W, .99); y = height * (bare + (1 - bare) * t ** .92); a = a0 + j * 6.283 / m + r.normal(0, .18); d = np.array([math.cos(a), 0, math.sin(a)]); L = max(shape(y) * r.uniform(.82, 1.14), .22) * (1.0 if lod == 0 else 1.05); rise = .50 * t - .12 + r.normal(0, .05)
                up = unit(d + UP * rise); side = np.cross(up, UP); w = min(L * (.86 if lod == 0 else 1.25), 1.6); tt = np.clip(np.asarray(tint) * (1 + r.normal(0, .09)) * (.92 + .2 * t), 0, 1)
                nrm = lambda p: .85 * p * [1, 0, 1] / np.maximum(np.linalg.norm(p[:, [0, 2]], axis=1, keepdims=True), .05) + UP * .75
                b = np.array([y * lean[0], y, y * lean[1]])
                if lod == 0:
                    roll = r.normal(0, .15)
                    for q in (roll, 1.0 + roll): pl.card(b, up, side * math.cos(q) + np.cross(up, side) * math.sin(q), L, w * (1 if q < .7 else .72), "spruce", tt, nrm, ao, (.02, .5), .30, 2 if L > .7 else 1, droop)
                else:                                       # one card a branch: turned well out of the level, or nobody at eye height sees it
                    q = (1 if (i + j) % 2 else -1) * r.uniform(.72, 1.12); pl.card(b, up, side * math.cos(q) + np.cross(up, side) * math.sin(q), L, w, "spruce", tt * .93, nrm, lambda p: ao(p) * .84, (.02, .5), .30, 1, 0)
        for q in range(2 if lod == 0 else 1): a = q * 1.57; pl.card(np.array([height * lean[0], height * .84, height * lean[1]]), UP, np.array([math.cos(a), 0, math.sin(a)]), height * .17, .55, "spruce", tint, lambda p: p * [1, 0, 1] + UP * .6, 1.0, (.3, .6), .3)
        pl.save(name + ("" if lod == 0 else "_b"))

def scots(name, seed, height, girth, tint):
    r0 = np.random.default_rng(seed); B = []; n = 14
    for i in range(n): t = i / (n - 1); a = i * 2.4 + r0.random(); R = 2.15 * math.sin(math.pi * min(1, .28 + t * .66)) * r0.uniform(.6, 1.05) * (1 - t * .25); B.append((np.array([math.cos(a) * R, height * (.48 + .48 * t), math.sin(a) * R]), r0.uniform(.85, 1.1) * (1.05 - .3 * t), .62))
    pts = np.concatenate([c + r0.normal(0, .3, (16, 3)) * s_ * [1, .5, 1] for c, s_, q in B]); tr = [np.array([.16 * math.sin(i * .16 + seed), -.1 + i * .34, .13 * math.cos(i * .13 + seed)]) for i in range(int(height * .5 / .34))]; tr = [q - tr[0] * [1, 0, 1] for q in tr]
    X, par = colonise(r0, pts, tr, .34, up=.0); c0 = np.array([0, height * .66, 0])
    for lod in (0, 1):
        pl = Plant(seed + 1); M = Mesh(seed); wood(M, X, par, girth, min_r=.028 if lod == 0 else .08, segs=(10, 6, 5, 4) if lod == 0 else (5, 3, 3, 3), tint=(.56, .49, .42), thin=1 if lod == 0 else 3)
        if lod == 0: flare(M, girth * 1.02, seed, 5, .6, 1.45, (.52, .48, .43), 12, 4)
        pl.blobs = [(*c, s_, .8) for c, s_, q in B]; pl.solid(M, ao=lambda p, n: pl.shade(p, .45), sway=lambda p: np.clip(p[:, 1] / height - .4, 0, 1) * .25, moss=lambda p, n: np.clip(1 - p[:, 1] / 1.2, 0, 1) * .6)
        crown(pl, B, c0, "pine", 21 if lod == 0 else 5, 1.0 if lod == 0 else 1.75, tint, through=.22, top=.45, hue=.08, inner=.2)
        pl.save(name + ("" if lod == 0 else "_b"))

def dead(name, seed, height, girth):
    r = np.random.default_rng(seed); pts = []; 
    for i in range(170): y = height * (.35 + .64 * r.random() ** .8); a = r.random() * 6.283; R = 2.5 * math.sin(math.pi * min(1, .12 + (y / height - .3) * 1.15)) * math.sqrt(r.random()); pts.append((math.cos(a) * R, y, math.sin(a) * R))
    tr = [np.array([.3 * math.sin(i * .15 + seed), -.1 + i * .33, .25 * math.cos(i * .12 + seed)]) for i in range(int(height * .55 / .33))]; tr = [q - tr[0] * [1, 0, 1] for q in tr]; X, par = colonise(r, np.array(pts), tr, .33, wander=.42, up=-.03, limit=420); grey = (.60, .58, .55)
    for lod in (0, 1):
        pl = Plant(seed + 1); M = Mesh(seed); X2, R, kids = wood(M, X, par, girth, .008, 2.2, .014 if lod == 0 else .05, (11, 6, 4, 3) if lod == 0 else (5, 3, 3, 3), grey, 1, 1 if lod == 0 else 3)
        if lod == 0: flare(M, girth * 1.02, seed, 5, .7, 1.7, grey, 14, 4)
        pl.solid(M, ao=lambda p, n: np.clip(.62 + .38 * n[:, 1], .35, 1) * np.clip(.4 + p[:, 1], .4, 1), sway=0, moss=lambda p, n: np.clip(1.2 - p[:, 1] / 1.5, 0, 1))
        tips = [i for i in range(len(X)) if not kids[i]]; r2 = np.random.default_rng(seed + 9)
        for i in tips[::1 if lod == 0 else 2]:
            d = unit(X2[i] - X2[par[i]]); pl.card(X2[i] - d * .12, d, r2.normal(0, 1, 3), .95 * r2.uniform(.7, 1.2), .85, "bare", (.5, .5, .5), lambda p, d=d: np.repeat((d + UP * .5)[None], len(p), 0), .9, (0, .12), 0)
        pl.save(name + ("" if lod == 0 else "_b"))

def ancient(name, seed, height, girth, reach):
    """An old giant: a twisted, hollowed bole and a wide broken crown."""
    r = np.random.default_rng(seed); B = clumps(r, 27, np.array([.4, height * .60, 0]), np.array([reach, height * .37, reach * .92]), 2.0, .76, -.60); pts = np.concatenate([c + r.normal(0, .42, (22, 3)) * s_ for c, s_, q in B])
    tr = [np.array([.75 * math.sin(i * .19 + seed), -.2 + i * .55, .6 * math.cos(i * .16 + seed)]) for i in range(int(height * .24 / .55))]; tr = [q - tr[0] * [1, 0, 1] for q in tr]; X, par = colonise(r, pts, tr, .6, 4.5, 1.1, .26); c0 = np.array([.4, height * .55, 0])
    for lod in (0, 1):
        pl = Plant(seed + 1); M = Mesh(seed); wood(M, X, par, girth, .02, 2.3, .06 if lod == 0 else .2, (14, 8, 6, 4) if lod == 0 else (7, 4, 3, 3), (.48, .46, .42), 2, 1 if lod == 0 else 3)
        # the bole twists: ribs that wind round it
        for i in range(len(M.p)):
            p = M.p[i]; y = p[:, 1]; w = np.clip(1 - y / (height * .4), 0, 1); a = np.arctan2(p[:, 2], p[:, 0]); k = 1 + w * .13 * np.sin(a * 5 + y * 1.1 + seed); M.p[i] = np.column_stack([p[:, 0] * k, y, p[:, 2] * k])
        flare(M, girth * 1.0, seed, 7, 2.0, 2.1, (.48, .46, .42), 20 if lod == 0 else 8, 6 if lod == 0 else 2)
        pl.blobs = [(*c, s_, .5) for c, s_, q in B]; pl.solid(M, ao=lambda p, n: np.clip(pl.shade(p, .4) * (.55 + .45 * np.clip(p[:, 1] / 1.5, 0, 1)), .1, 1), sway=0, moss=lambda p, n: np.clip(1.3 - p[:, 1] / 4 + .4 * n[:, 1], 0, 1))
        crown(pl, B, c0, "oak", 32 if lod == 0 else 7, 1.25 if lod == 0 else 2.2, (.40, .395, .34), .4); core(pl, c0, [reach, height * .34, reach], "oak", 60 if lod == 0 else 16, 2.0 if lod == 0 else 3.2, (.40, .395, .34)); pl.save(name + ("" if lod == 0 else "_b"))

# --- small things -----------------------------------------------------------------
def bush(name, seed, cell, tint, flower=None, R=.95):
    r = np.random.default_rng(seed); B = [(np.array([math.cos(i * 2.4) * R * .48 * (i > 0), .48 + .22 * (i == 0) + r.normal(0, .06), math.sin(i * 2.4) * R * .48 * (i > 0)]), r.uniform(.46, .60), .85) for i in range(6)]; c0 = np.array([0, .15, 0])
    for lod in (0, 1):
        pl = Plant(seed); r = pl.r
        crown(pl, B, c0, cell, 13 if lod == 0 else 3, .62 if lod == 0 else 1.0, tint, .35, .35, inner=.15)
        if flower: crown(pl, [(c, s_ * 1.08, q) for c, s_, q in B], c0, "blossom", 15 if lod == 0 else 4, .19 if lod == 0 else .5, flower, .35, .5, .5, .04, 0)
        if lod == 0:
            for i in range(5): a = i * 1.257 + r.random(); pl.card(np.array([math.cos(a) * .6, -.06, math.sin(a) * .6]), UP + .4 * np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)]), .5, .55, "tuft", (.40, .41, .36), lambda p: p * [1, 0, 1] * .4 + UP, lambda p: np.clip(.35 + p[:, 1], .3, .8), (0, .5), .5)
        pl.save(name + ("" if lod == 0 else "_b"))

def patch(name, seed, items, lod_keep=.34, r_ground=.5):
    """items: (cell, count, height, width, spread, lean, tint). Crossed pictures standing in loose company."""
    for lod in (0, 1):
        pl = Plant(seed); r = pl.r
        for cell, n, h, w, sp, lean, tint in items:
            n2 = n if lod == 0 else max(1, int(round(n * lod_keep)))
            for i in range(n2):
                a = r.random() * 6.283; R = sp * math.sqrt((i + r.random()) / n2); b = np.array([math.cos(a) * R, -.03, math.sin(a) * R]); d = np.array([math.cos(a), 0, math.sin(a)]); f = r.random() * 3.14; k = r.uniform(.75, 1.15) * (1 if lod == 0 else 1.15); t = np.clip(np.asarray(tint) * (1 + r.normal(0, .08)), 0, 1)
                pl.card(b, unit(UP + d * lean * r.uniform(.3, 1.3)), np.array([math.cos(f), 0, math.sin(f)]), h * k, w * k, cell, t, lambda p: p * [1, 0, 1] * .5 + UP * 1.0, lambda p, h=h: np.clip(.32 + .75 * p[:, 1] / h, .3, 1), (0, .8), .5)
        pl.save(name + ("" if lod == 0 else "_b"))

def fern(name, seed):
    for lod in (0, 1):
        pl = Plant(seed); r = pl.r; n = 17 if lod == 0 else 7
        for i in range(n):
            a = i * 2.4 + r.normal(0, .15); d = np.array([math.cos(a), 0, math.sin(a)]); L = r.uniform(.85, 1.25) * (1.08 - .3 * (i / n)); up = unit(d * (.50 + .45 * (1 - i / n)) + UP * (.95 + .6 * i / n))
            pl.card(d * .04 - UP * .03, up, np.array([-d[2], 0, d[0]]), L, L * .44, "fern", np.clip(np.array([.42, .43, .37]) * (1 + r.normal(0, .08)), 0, 1), lambda p: p * [1, 0, 1] * .5 + UP, lambda p: np.clip(.25 + .75 * np.linalg.norm(p[:, [0, 2]], axis=1) / .7, .25, 1), (0, .55), .5, 4 if lod == 0 else 2, 1.5)
        pl.save(name + ("" if lod == 0 else "_b"))

def rosette(name, seed):
    for lod in (0, 1):
        pl = Plant(seed); r = pl.r
        for i in range(7 if lod == 0 else 3): a = i * 2.4; d = np.array([math.cos(a), 0, math.sin(a)]); pl.card(d * .10 * (i > 0) - UP * .03, unit(UP * .8 + d * .75), np.array([-d[2], 0, d[0]]), r.uniform(.42, .6), r.uniform(.5, .66), "dock", np.clip(np.array([.40, .42, .36]) * (1 + r.normal(0, .08)), 0, 1), lambda p: p * [1, 0, 1] * .6 + UP, lambda p: np.clip(.4 + 1.2 * p[:, 1], .35, 1), (0, .3), .5)
        for i in range(4 if lod == 0 else 1): a = r.random() * 6.28; pl.card(np.array([math.cos(a) * .45, -.03, math.sin(a) * .45]), UP, r.normal(0, 1, 3) * [1, 0, 1], .32, .36, "tuft", (.41, .41, .37), lambda p: p * [1, 0, 1] * .4 + UP, lambda p: np.clip(.4 + 1.8 * p[:, 1], .35, 1), (0, .6), .5)
        pl.save(name + ("" if lod == 0 else "_b"))

def boulder(name, seed, size, centre):
    """One weathered rock: a sphere cut by flat breaks, then worn, cracked and settled into the turf."""
    r = np.random.default_rng(seed); cuts = [(unit(r.normal(0, 1, 3) * [1, .6, 1] + [0, .35, 0]), r.uniform(.52, .80)) for _ in range(15)]; o = r.random(3) * 50; size = np.asarray(size, float)
    def shape(S):
        d = np.full(len(S), 1.0)
        for n, c in cuts: k = S @ n; d = np.minimum(d, np.where(k > .15, c / np.maximum(k, .15), 9))
        d = d * (1 + .10 * fbm3(S + o, 1.6, seed, 3)) + .030 * fbm3(S + o, 6., seed + 3, 3); crack = np.abs(noise3(S + o, 1.9, seed + 7)); return d - .06 * np.exp(-(crack / .035) ** 2)
    def rock(S):                                   # below its waist it keeps the waist's outline: settled in, never perched
        P = S * shape(S)[:, None]; c = np.maximum(np.hypot(S[:, 0], S[:, 2]), 1e-6); h = np.stack([S[:, 0] / c, np.zeros(len(S)), S[:, 2] / c], 1); w = np.clip(-S[:, 1] * 3, 0, 1)[:, None]
        L = h * (shape(h) * np.minimum(1, c / .62) * (1 + .13 * np.clip(-S[:, 1], 0, 1) + .09 * fbm3(S + o, 2.4, seed + 5, 3)))[:, None] + UP * P[:, 1:2]; return P + (L - P) * w
    ref = None
    for lod, n in ((0, 15), (1, 6)):
        M = Mesh(seed); g = np.linspace(-1, 1, n + 1); g = np.tan(g * math.pi / 4)
        for f in range(3):
            for s in (-1, 1):
                U, W = np.meshgrid(g, g, indexing="ij"); C = np.zeros(U.shape + (3,)); C[..., f] = s; C[..., (f + 1) % 3] = U; C[..., (f + 2) % 3] = W; S = (C / np.linalg.norm(C, axis=2, keepdims=True)).reshape(-1, 3); P = rock(S)
                if ref is None: q = np.random.default_rng(1).normal(0, 1, (4000, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); q = rock(q); ref = (q.min(0), q.max(0))
                P = (P - (ref[0] + ref[1]) / 2) / (ref[1] - ref[0]) * size + centre; P = P.reshape(C.shape); M.grid(P, np.stack([P[..., (f + 1) % 3], P[..., (f + 2) % 3]], 2) + f * .37 + s * .21, "rock", (.5, .5, .5), True, 0, flip=s < 0)
        M.weld(); pl = Plant(seed)
        for i in range(len(M.p)):                  # lay the picture on from the side each face really looks to
            t = M.p[i].reshape(-1, 3, 3); fn = np.abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])) * [1, 1.25, 1]; ax = np.repeat(fn.argmax(1), 3); q = M.p[i] / 3.0
            M.uv[i] = np.where((ax == 0)[:, None], np.column_stack([q[:, 2], -q[:, 1]]), np.where((ax == 1)[:, None], np.column_stack([q[:, 0], q[:, 2]]) + .37, np.column_stack([q[:, 0], -q[:, 1]]) + .71))
        def ao(p, n):
            c = np.abs(noise3((p - centre) / size * 2 + o, 1.9, seed + 7)); return np.clip((.45 + .55 * np.clip(.55 + .6 * n[:, 1], 0, 1)) * np.clip(.45 + p[:, 1] / .5, .35, 1) * (1 - .3 * np.exp(-(c / .06) ** 2)), .15, 1)
        pl.solid(M, ao=ao, moss=lambda p, n: np.clip(n[:, 1] * 1.25 - .15 + .55 * fbm3(p, .9, seed + 11), 0, 1)); pl.save(name + ("" if lod == 0 else "_b"))

def pebbles(name, seed):
    pl = Plant(seed); M = Mesh(seed); r = pl.r
    for i in range(7): a = r.random() * 6.28; R = .26 * math.sqrt(r.random()); q = r.uniform(.06, .17) * (1.2 if i == 0 else 1); M.stone((math.cos(a) * R, q * .16, math.sin(a) * R), (q * 1.35, q * .75, q), "rock", np.clip(np.array([.5, .49, .47]) * r.uniform(.85, 1.2), 0, 1), r.random() * 6, 2, .12, .25)
    pl.solid(M, ao=lambda p, n: np.clip(.45 + 5 * p[:, 1], .4, 1)); pl.save(name)

def cap(M, at, h, w, stem, tint, tilt=0.0, segs=10):
    M.lathe([(0, -.02), (stem * 1.25, -.02), (stem, h * .35), (stem * .85, h * .86)], 7, "smooth", hexc("#8d8068") * .9, at, rot_x(tilt)); M.lathe([(stem * .8, h * .84), (w * .72, h * .80), (w, h * .83), (w * .93, h * .95), (w * .62, h * 1.07), (w * .25, h * 1.13), (0, h * 1.14)], segs, "smooth", tint, at, rot_x(tilt), wobble=.03)

def mushrooms(name, seed):
    pl = Plant(seed); M = Mesh(seed); r = pl.r
    for i in range(6): a = i * 2.4; R = .05 + .17 * math.sqrt(i / 6); k = r.uniform(.6, 1.15) * (1.25 if i == 0 else .8); cap(M, (math.cos(a) * R, 0, math.sin(a) * R), .17 * k, .085 * k, .020 * k, np.clip(hexc(["#7a4f30", "#8a5c38", "#6a4228"][i % 3]) * .78, 0, 1), r.normal(0, .12))
    pl.solid(M, ao=lambda p, n: np.clip(.45 + 3.5 * p[:, 1], .4, 1) * np.where(n[:, 1] < -.2, .5, 1))
    for i in range(3): a = r.random() * 6.28; pl.card(np.array([math.cos(a) * .22, -.02, math.sin(a) * .22]), UP, r.normal(0, 1, 3) * [1, 0, 1], .22, .26, "tuft", (.39, .40, .35), lambda p: UP + 0 * p, .7, (0, .4), .5)
    pl.save(name)

def log(name, seed):
    """A fallen trunk going back to earth, with shelves of bracket fungus."""
    pl = Plant(seed); M = Mesh(seed); r = pl.r; x = np.linspace(-.95, .95, 9); path = np.stack([x, .17 + .03 * np.sin(x * 3), .06 * np.cos(x * 2)], 1); M.tube(path, .20 + .015 * np.sin(x * 7) - .03 * x, 10, "bark", (.44, .42, .38)); M.tube([(-.3, .3, .05), (-.42, .46, .16), (-.46, .60, .22)], [.06, .045, .035], 6, "bark", (.44, .42, .38))
    for i in range(7): u = -.6 + i * .19; w = r.uniform(.07, .13); M.lathe([(0, 0), (w, .005), (w * 1.02, .02), (w * .6, .035), (0, .045)], 9, "smooth", np.clip(hexc(["#b98a54", "#a5713c", "#c9a470"][i % 3]) * .8, 0, 1), (u, .20 + r.uniform(-.06, .12), .19 + .05 * math.cos(u * 2)), rot_x(-.12))
    pl.solid(M, ao=lambda p, n: np.clip(.35 + 2.2 * p[:, 1], .3, 1) * np.clip(.7 + .4 * n[:, 1], .4, 1), moss=lambda p, n: np.clip(n[:, 1] * 1.6 - .1 + .5 * noise3(p, 3, 5), 0, 1))
    for i in range(6): a = r.random() * 6.28; pl.card(np.array([r.uniform(-.8, .8), -.02, r.choice([-1, 1]) * .24]), UP, r.normal(0, 1, 3) * [1, 0, 1], .28, .3, "tuft" if i % 3 else "fern", (.40, .41, .36), lambda p: UP + 0 * p, .7, (0, .4), .5)
    pl.save(name)

def ivy(name, seed, w, h):
    """A climber on a wall: the wall is the plane z = 0, it grows up +Y and stands off by a hand.
    A few woody leaders wander up from the foot; the leaves hang about them, thick low down, ragged at the top."""
    pl = Plant(seed); r = pl.r; M = Mesh(seed); lead = max(2, round(w * 1.7)); foot = r.normal(0, w * .13, 2)
    for i in range(lead):
        side = (i + .5) / lead * 2 - 1; x = foot[i % 2] + side * .1; top = h * r.uniform(.45, 1.0) * (1 - .35 * abs(side)); path = [np.array([x, -.1, .05])]; y = 0; drift = side * w * .34 / max(top, .5)
        while y < top: y += .22; x += drift * .22 * (1.6 - 1.1 * y / top) + r.normal(0, .035); path.append(np.array([x, y, .035 + .02 * r.random()]))
        q = np.array(path); M.tube(q[::3] if len(q) > 6 else q, np.linspace(.022, .006, len(q[::3] if len(q) > 6 else q)), 5, "bark", (.40, .37, .34))
        L = len(q); n = int(top * 11) + 4
        for j in range(n):
            t = r.random() ** 1.15; c = q[min(int(t * (L - 1)), L - 1)]; wide = .30 * (1 - .62 * t) + .06; k = r.uniform(.42, .78) * (1 - .38 * t); an = r.normal(0, .5)
            at = np.array([c[0] + r.normal(0, wide), max(c[1] + r.normal(-.1, .12), -.1), .02 + .13 * r.random() * (1.2 - t)]); deep = .30 + .55 * min(at[2] / .13, 1)
            pl.card(at, np.array([math.sin(an), math.cos(an), r.uniform(.02, .30)]), np.array([1, r.normal(0, .3), r.normal(0, .30)]), k, k * .95, "ivy", np.clip(np.array([.355, .375, .335]) * (1 + r.normal(0, .10)) * (.86 + .22 * t), 0, 1),
                    (lambda nx, ny: lambda p: np.stack([nx + 0 * p[:, 0], ny + 0 * p[:, 0], 1 + 0 * p[:, 0]], 1))(r.normal(0, .45), r.uniform(.15, .8)), deep, (.02, .10), .28)
    pl.solid(M, ao=.6); pl.save(name)

def clipped(name, seed, boxes, cones=(), size=.27, tint=(.335, .36, .30)):
    """Shorn box: a dark heart, and sprays standing off every face, close enough to hide it. boxes: (middle, size); cones: (foot, height, radius)."""
    pl = Plant(seed); r = pl.r; M = Mesh(seed); t0 = np.asarray(tint, float)
    def spray(q, nn, low, k=1.0):
        way = unit(nn * r.uniform(.25, .75) + r.normal(0, .55, 3) + UP * .25); face = unit(nn + r.normal(0, .38, 3)); way = unit(way - np.dot(way, face) * face * .8); h = size * k * r.uniform(.8, 1.2)
        pl.card(q - way * h * .5 + nn * .015, way, np.cross(way, face), h, h * .95, "bush", np.clip(t0 * (1 + r.normal(0, .06)) * np.exp(r.normal(0, .03, 3)), 0, 1), lambda p: np.repeat((nn + UP * .22)[None], len(p), 0), np.clip(.34 + .66 * low, .2, 1), (.0, .06), .35)
    for c, b in boxes:
        c, b = np.asarray(c, float), np.asarray(b, float); M.box(c, b * [.92, .92, .86], "smooth", (.20, .235, .15), None, .02)
        for ax in range(3):
            for sg in (-1, 1):
                if ax == 1 and sg < 0: continue
                o = [i for i in range(3) if i != ax]; nu, nv = [max(1, round(b[i] / (size * .46))) for i in o]
                for i in range(nu):
                    for j in range(nv):
                        q = c.copy(); q[ax] += sg * b[ax] * .47; q[o[0]] += b[o[0]] * ((i + .5 + r.normal(0, .22)) / nu - .5) * .96; q[o[1]] += b[o[1]] * ((j + .5 + r.normal(0, .22)) / nv - .5) * .96
                        nn = np.zeros(3); nn[ax] = sg; spray(q, nn, np.clip((q[1] - c[1] + b[1] / 2) / b[1], 0, 1) if ax != 1 else 1.0)
    for f, H, R in cones:
        f = np.asarray(f, float); M.lathe([(R * .86, 0), (R * .45, H * .5), (.0002, H * .95)], 9, "smooth", (.20, .235, .15), f); n = int(H * R * 6.283 / 2 / (size * .46) ** 2 * 1.35)
        for i in range(n): t = 1 - math.sqrt(1 - (i + .5) / n); a = i * 2.39996; d = np.array([math.cos(a), .24, math.sin(a)]); spray(f + UP * H * t + d * [1, 0, 1] * R * (1 - t) * .97, unit(d), .5 + .5 * t, .72 - .2 * t)
    pl.solid(M, ao=.35); pl.save(name)

G = (.40, .41, .36)
MAKE = {
    "box_hedge": lambda n: clipped(n, 1201, [((0, .42, 0), (2.4, .84, .54))]), "box_cone": lambda n: clipped(n, 1202, [], [((0, 0, 0), 1.55, .38)], .22),
    "box_bed": lambda n: clipped(n, 1203, [((0, .17, s * 1.42), (3.05, .34, .24)) for s in (-1, 1)] + [((s * 1.42, .17, 0), (.24, .34, 2.6)) for s in (-1, 1)] + [((s * .42, .18, 0), (.5, .36, .22)) for s in (-1, 1)] + [((0, .18, s * .42), (.22, .36, .5)) for s in (-1, 1)], [((0, .1, 0), 1.0, .25)], .25),
    "CommonTree_1": lambda n: broadleaf(n, 101, 7.4, .165, np.array([0, 4.55, 0]), np.array([3.25, 2.75, 3.2]), 22, 1.05, "oak", (.385, .39, .335), 1.4, 21, .98, .05),
    "CommonTree_2": lambda n: broadleaf(n, 202, 7.7, .150, np.array([0, 4.7, 0]), np.array([2.75, 2.95, 2.7]), 21, 1.0, "linden", (.355, .365, .325), 1.5, 21, .92, .05),
    "CommonTree_3": lambda n: broadleaf(n, 303, 9.4, .165, np.array([.1, 5.6, 0]), np.array([2.7, 3.7, 2.7]), 24, 1.0, "wild", (.385, .39, .345), 1.7, 21, 1.0, .05),
    "CommonTree_4": lambda n: broadleaf(n, 404, 9.4, .180, np.array([0, 5.5, .1]), np.array([3.2, 3.75, 3.0]), 25, 1.10, "linden", (.325, .34, .29), 1.8, 21, 1.0, .06),
    "CommonTree_5": lambda n: broadleaf(n, 505, 7.1, .160, np.array([.2, 4.25, 0]), np.array([3.4, 2.55, 3.2]), 22, 1.05, "oak", (.41, .395, .315), 1.25, 21, .98, .08),
    "Pine_1": lambda n: spruce_tree(n, 611, 7.6, .105, 1.95, (.42, .43, .40), 25, .13), "Pine_2": lambda n: spruce_tree(n, 622, 7.6, .11, 2.35, (.40, .42, .41), 23, .10, .5),
    "Pine_3": lambda n: scots(n, 633, 7.9, .125, (.43, .435, .37)), "Pine_4": lambda n: spruce_tree(n, 644, 10.2, .13, 2.25, (.385, .41, .375), 31, .14, .3), "Pine_5": lambda n: scots(n, 655, 8.9, .135, (.41, .42, .37)),
    "DeadTree_1": lambda n: dead(n, 711, 9.3, .19), "DeadTree_2": lambda n: dead(n, 722, 11.2, .21),
    "TwistedTree_1": lambda n: ancient(n, 811, 15.5, .95, 6.2), "TwistedTree_2": lambda n: ancient(n, 822, 17.5, .90, 5.6), "TwistedTree_3": lambda n: ancient(n, 833, 15.2, .92, 6.0),
    "Bush_Common": lambda n: bush(n, 911, "bush", (.40, .405, .36)), "Bush_Common_Flowers": lambda n: bush(n, 922, "wild", (.40, .41, .36), (.47, .44, .44)),
    "Fern_1": lambda n: fern(n, 931), "Plant_7_Big": lambda n: rosette(n, 941),
    "Plant_1_Big": lambda n: patch(n, 951, [("nettle", 5, 1.05, .55, .5, .15, G), ("parsley", 3, 1.15, 1.0, .4, .12, (.5, .5, .48)), ("tuft", 6, .55, .6, .65, .3, G)]),
    "Clover_1": lambda n: patch(n, 961, [("clover", 9, .24, .30, .42, .35, G), ("tuft", 4, .34, .38, .5, .3, G)]),
    "Flower_3_Group": lambda n: patch(n, 971, [("daisy", 5, .55, .28, .42, .2, (.49, .49, .47)), ("poppy", 3, .62, .31, .4, .2, (.49, .49, .47)), ("butter", 3, .5, .25, .5, .2, (.41, .41, .37)), ("tuft", 6, .45, .5, .6, .3, G)]),
    "Flower_4_Group": lambda n: patch(n, 981, [("bell", 4, .62, .31, .4, .2, (.48, .48, .48)), ("foxglove", 3, 1.05, .5, .35, .1, (.48, .48, .47)), ("thistle", 3, .8, .4, .5, .2, (.48, .48, .46)), ("tuft", 6, .5, .55, .6, .3, G)]),
    "Mushroom_Common": lambda n: mushrooms(n, 991), "Mushroom_Laetiporus": lambda n: log(n, 992),
    "Pebble_Round_1": lambda n: pebbles(n, 1001), "Pebble_Round_2": lambda n: pebbles(n, 1002), "Pebble_Round_3": lambda n: pebbles(n, 1003),
    "Rock_Medium_1": lambda n: boulder(n, 1011, (3.1, 2.3, 2.9), np.array([-.1, .84, .34])), "Rock_Medium_2": lambda n: boulder(n, 1012, (3.0, 1.95, 2.45), np.array([-.18, .84, .08])), "Rock_Medium_3": lambda n: boulder(n, 1013, (3.3, 2.35, 3.3), np.array([-.1, .82, .85])),
    "blossom_tree": lambda n: broadleaf(n, 120, 7.4, .34, np.array([0, 4.9, 0]), np.array([4.3, 2.75, 4.2]), 26, 1.25, "blossom", (.50, .50, .50), 1.5, 24, 1.02, .10, bark=(.42, .37, .35)),
    # not in props.json: for the walls and yards of the town
    "wall_grass": lambda n: patch(n, 1101, [("tuft", 5, .30, .36, .30, .3, G), ("reed", 2, .34, .32, .25, .2, G)], .4), "wall_weeds": lambda n: patch(n, 1102, [("nettle", 2, .62, .34, .25, .15, G), ("dock", 2, .30, .38, .3, .4, G), ("tuft", 3, .32, .38, .35, .3, G)], .4),
    "wall_flowers": lambda n: patch(n, 1103, [("daisy", 2, .40, .2, .25, .2, (.49, .49, .47)), ("foxglove", 1, .85, .42, .1, .05, (.48, .48, .47)), ("bell", 1, .5, .25, .2, .1, (.48, .48, .48)), ("tuft", 3, .32, .38, .35, .3, G)], .4),
    "reeds": lambda n: patch(n, 1104, [("reed", 9, 1.35, 1.0, .5, .15, (.46, .47, .42))], .4),
    "ivy_small": lambda n: ivy(n, 1111, 1.5, 1.7), "ivy_tall": lambda n: ivy(n, 1112, 1.8, 3.6), "ivy_wide": lambda n: ivy(n, 1113, 3.6, 2.6),
}
if __name__ == "__main__":
    for k in sys.argv[1:] or MAKE: MAKE[k](k)
