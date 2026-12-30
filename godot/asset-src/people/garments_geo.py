"""Surface tools for clothes: subdivided fitting shell, cutting along drawn
lines, pattern unwrapping, reduction, occlusion and baking. Plain numpy, with
numba for the rasteriser and meshoptimizer for the reduction."""
import functools
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from scipy.spatial import cKDTree
from numba import njit
from mh import base, morph, N
from rig import joints, weights, INDEX, NAMES, PARENT

unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


# ---------------------------------------------------------------- fitting shell
def subdiv(F, nv):
    """Catmull-Clark as a matrix. F (m,4) quads, triangles repeat their last corner.
    Returns S (new, nv), the new quads and the parent face of each."""
    m = len(F); tri = F[:, 2] == F[:, 3]; k4 = np.where(tri, 3, 4); fi4 = np.repeat(np.arange(m), 4).reshape(m, 4); ok = np.ones((m, 4), bool); ok[tri, 3] = False
    nx = np.roll(F, -1, 1); nx[tri, 2] = F[tri, 0]; e = np.sort(np.stack([F, nx], 2)[ok], 1); ef = fi4[ok]
    E, inv0, cnt = np.unique(e, axis=0, return_inverse=True, return_counts=True); ne = len(E); inv = np.full((m, 4), -1); inv[ok] = inv0.ravel()
    Fm = sp.csr_matrix(((1 / k4)[ef], (ef, F[ok])), (m, nv))
    Em = sp.csr_matrix((np.full(2 * ne, .5), (np.repeat(np.arange(ne), 2), E.ravel())), (ne, nv))
    EF = sp.csr_matrix((np.ones(len(ef)), (inv0.ravel(), ef)), (ne, m)); b = cnt != 2
    Ei = sp.diags(np.where(b, 1., .5)) @ Em + sp.diags(np.where(b, 0, .25)) @ EF @ Fm
    used = np.zeros(nv, bool); used[F] = True
    VF = sp.csr_matrix((np.ones(len(ef)), (F[ok], ef)), (nv, m))
    VE = sp.csr_matrix((np.ones(2 * ne), (E.ravel(), np.repeat(np.arange(ne), 2))), (nv, ne))
    nf = np.maximum(np.asarray(VF.sum(1)).ravel(), 1); nn = np.maximum(np.asarray(VE.sum(1)).ravel(), 1)
    vb = np.zeros(nv, bool); vb[E[b]] = True
    I = sp.identity(nv, format="csr")
    Vi = sp.diags(1 / (nn * nf)) @ VF @ Fm + sp.diags(2 / nn ** 2) @ VE @ Em + sp.diags((nn - 3) / nn) @ I
    Eb = sp.csr_matrix((np.ones(2 * b.sum()), (E[b].ravel(), np.repeat(np.where(b)[0], 2))), (nv, ne)); nb = np.maximum(np.asarray(Eb.sum(1)).ravel(), 1)
    Vb = .5 * I + sp.diags(.5 / nb) @ Eb @ Em
    V = sp.diags(np.where(used & ~vb, 1., 0.)) @ Vi + sp.diags(np.where(used & vb, 1., 0.)) @ Vb
    S = sp.vstack([V, Ei, Fm]).tocsr(); ei = nv + inv; fi = nv + ne + np.arange(m); Q, par = [], []
    for k in range(4):
        r = ok[:, k]; pv = np.where(tri, (k - 1) % 3, (k - 1) % 4); Q.append(np.stack([F[r, k], ei[r, k], fi[r], ei[np.arange(m), pv][r]], 1)); par.append(np.where(r)[0])
    Q, par = np.concatenate(Q), np.concatenate(par); o = np.argsort(par, kind="stable"); Q, par = Q[o], par[o]
    k = np.unique(Q); r = np.full(S.shape[0], -1); r[k] = np.arange(len(k)); return S[k], r[Q], par


@functools.lru_cache(None)
def canon():
    """The one body every pattern is drawn on. Any other body wears it through the shared topology."""
    v = morph(dict(gender=1., age=.5, muscle=.55, weight=.5)); return v, joints(v)


@functools.lru_cache(None)
def shell(level=2, group="helper-tights"):
    _, _, q, _, g = base(); F = q[g == group]; k = np.unique(F); r = np.full(N, -1); r[k] = np.arange(len(k))
    S = sp.csr_matrix((np.ones(len(k)), (np.arange(len(k)), k)), (len(k), N)); F = r[F]
    for _ in range(level):
        M, F, _ = subdiv(F, S.shape[0]); S = (M @ S).tocsr()
    return S, F


@functools.lru_cache(None)
def fields():
    """Per base vertex: arm (0 shoulder, 1 elbow, 2 wrist), leg (0 hip, 1 knee, 2 ankle), the
    around-the-limb angles, and how much a vertex belongs to an arm."""
    v, J = canon(); W = weights(); out = {}
    def along(chain):
        """distance along a polyline of joints, in segments, blended at the bends"""
        best = np.full(N, 1e9); t = np.zeros(N); ax = np.zeros((N, 3))
        for i in range(len(chain) - 1):
            a, b = J[INDEX[chain[i]]], J[INDEX[chain[i + 1]]]; d = b - a; L = np.linalg.norm(d)
            u = ((v - a) @ d) / L ** 2; uc = np.clip(u, 0 if i else -9, 1 if i < len(chain) - 2 else 9); p = a + uc[:, None] * d
            r = np.linalg.norm(v - p, axis=1); m = r < best; best[m] = r[m]; t[m] = (i + uc)[m]; ax[m] = p[m]
        return t, ax, best
    for s in "LR":
        out["arm" + s], out["armax" + s], out["armr" + s] = along([f"upper_arm_{s}", f"forearm_{s}", f"hand_{s}"])
        out["leg" + s], out["legax" + s], out["legr" + s] = along([f"thigh_{s}", f"shin_{s}", f"foot_{s}"])
    left = v[:, 0] > 0
    out["arm"] = np.where(left, out["armL"], out["armR"]); out["leg"] = np.where(left, out["legL"], out["legR"])
    out["C"] = v
    return out


# ------------------------------------------------------------------ cut sheets
class Sheet:
    """A piece of cloth drawn on the canonical body: S maps base vertices to sheet
    vertices, F are quads (triangles repeat the last corner), lab names the
    pattern piece of each face."""
    def __init__(self, level=1):
        self.S, self.F = even_shell() if level == 1 else shell(level); self.lab = np.zeros(len(self.F), int); self.keepS = None; self.lock = np.zeros(self.S.shape[0], np.int64); self.nb = 1

    def field(self, k): return self.S @ fields()[k]

    @property
    def C(self): return self.S @ canon()[0]

    def snap(self, fn):
        """Move vertices along edges so that fn == 0 runs along mesh edges. Returns fn per vertex."""
        S = self.S; f = np.asarray(fn(self), float).copy(); done = np.zeros(len(f), bool); lock = self.lock.copy(); lock[boundary(tris(self.F))] |= 1
        F = self.F; E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1), axis=0); E = E[E[:, 0] != E[:, 1]]
        P = self.C; L = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1)
        n = len(f); rows, cols, vals = [], [], []; idx = np.arange(n); src = np.stack([idx, idx], 1); wt = np.stack([np.ones(n), np.zeros(n)], 1)
        for it in range(6):
            a, b = E[:, 0], E[:, 1]; m = f[a] * f[b] < 0
            if not m.any(): break
            e = E[m]; fa, fb = f[e[:, 0]], f[e[:, 1]]; t = fa / (fa - fb); near = np.where(t < .5, 0, 1)
            la, lb = lock[e[:, 0]], lock[e[:, 1]]; free = np.stack([(la & lb) == la, (la & lb) == lb], 1) & ~done[e]; r_ = np.arange(len(e))     # points of earlier lines only slide along them
            near = np.where(free[r_, near], near, 1 - near); ok_ = free[r_, near]; e, t, near = e[ok_], t[ok_], near[ok_]
            if not len(e): break
            i = e[np.arange(len(e)), near]; j = e[np.arange(len(e)), 1 - near]; ti = np.where(near == 0, t, 1 - t); d = ti * np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1)
            o = np.argsort(d); _, k = np.unique(i[o], return_index=True); k = o[k]
            i, j, ti = i[k], j[k], ti[k]
            keep = ~done[i]; i, j, ti = i[keep], j[keep], ti[keep]
            if not len(i): break
            # neighbours that are both about to move in the same edge: let the closer one go first
            mv = np.zeros(n, bool); mv[i] = True; bad = mv[j] & (ti > .5); i, j, ti = i[~bad], j[~bad], ti[~bad]
            src[i, 1] = j; wt[i] = np.stack([1 - ti, ti], 1); f[i] = 0; done[i] = True
        M = sp.csr_matrix((wt.ravel(), (np.repeat(idx, 2), src.ravel())), (n, n)); self.S = (M @ S).tocsr(); self.nb += 1; self.lock[np.abs(f) < 1e-9] |= 1 << self.nb
        return f

    def _halves(self, f):
        """Split quads whose diagonal lies on the line; return the side of each face."""
        s = np.sign(np.where(np.abs(f) < 1e-9, 0, f))[self.F]; tri = self.F[:, 2] == self.F[:, 3]
        mix = (s.max(1) > 0) & (s.min(1) < 0) & ~tri
        A = mix & (s[:, 0] == 0) & (s[:, 2] == 0); B = mix & (s[:, 1] == 0) & (s[:, 3] == 0)
        F = self.F
        new = [F[~(A | B)], F[A][:, [0, 1, 2, 2]], F[A][:, [0, 2, 3, 3]], F[B][:, [0, 1, 3, 3]], F[B][:, [1, 2, 3, 3]]]
        l = self.lab; self.lab = np.concatenate([l[~(A | B)], l[A], l[A], l[B], l[B]]); self.F = np.concatenate(new)
        return f[self.F].sum(1)

    def cut(self, fn):
        """Keep the side where fn > 0."""
        side = self._halves(self.snap(fn)); k = side > 0; self.F, self.lab = self.F[k], self.lab[k]; return self.compact()

    def drop(self, mask): self.F, self.lab = self.F[~mask], self.lab[~mask]; return self.compact()

    def seam(self, fn, where=None):
        """A seam along fn == 0: faces on the positive side get a new pattern piece number."""
        side = self._halves(self.snap(fn)); m = side > 0
        if where is not None: m &= where(self)[self.F].mean(1) > 0
        self.lab = self.lab * 2 + m; return self

    def compact(self):
        k = np.unique(self.F); r = np.full(self.S.shape[0], -1); r[k] = np.arange(len(k)); self.F = r[self.F]; self.S = self.S[k]; self.lock = self.lock[k]; return self

    def largest(self):
        n = self.S.shape[0]; F = self.F; A = sp.coo_matrix((np.ones(4 * len(F)), (F.ravel(), np.roll(F, 1, 1).ravel())), (n, n))
        _, c = sp.csgraph.connected_components(A, False); k = np.argmax(np.bincount(c)); return self.drop(c[F[:, 0]] != k)

    def copy(self): s = Sheet.__new__(Sheet); s.S, s.F, s.lab, s.keepS = self.S.copy(), self.F.copy(), self.lab.copy(), None; s.lock, s.nb = self.lock.copy(), self.nb; return s


def tris(F):
    a = F[:, [0, 1, 2]]; b = F[F[:, 2] != F[:, 3]][:, [0, 2, 3]]; return np.concatenate([a, b])


def tri_src(F):
    return np.concatenate([np.arange(len(F)), np.where(F[:, 2] != F[:, 3])[0]])


def normals(P, T):
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); o = np.zeros_like(P)
    for k in range(3): np.add.at(o, T[:, k], n)
    return unit(o)


def boundary(T):
    """Directed boundary edges (a, b), the surface on their left."""
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); s = np.sort(e, 1); _, inv, c = np.unique(s, axis=0, return_inverse=True, return_counts=True)
    return e[c[inv.ravel()] == 1]


def loops(e):
    """Chains directed boundary edges into ordered vertex lists; returns [(ids, closed)]."""
    nxt = {}
    for a, b in e: nxt.setdefault(int(a), []).append(int(b))
    into = {}
    for a, b in e: into.setdefault(int(b), []).append(int(a))
    out = []; starts = [a for a in nxt if a not in into]
    while nxt:
        s = starts.pop() if starts else next(iter(nxt)); 
        if s not in nxt: continue
        c = [s]
        while c[-1] in nxt:
            l = nxt[c[-1]]; b = l.pop(); 
            if not l: del nxt[c[-1]]
            c.append(b)
            if b == s: break
        out.append((np.array(c[:-1] if c[-1] == s else c), c[-1] == s))
    return out


# --------------------------------------------------------------------- pattern
def unwrap(P, T, up, iters=12):
    """Flattens one disc of cloth almost without stretch (LSCM start, then
    as-rigid-as-possible), in metres, with `up` (per vertex 3D direction) pointing to -v."""
    n = len(P); a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    e1 = b - a; l1 = np.linalg.norm(e1, axis=1); x = e1 / np.maximum(l1, 1e-9)[:, None]; nn = np.cross(e1, c - a); A2 = np.linalg.norm(nn, axis=1); ok = A2 > 1e-10; y = np.cross(nn / np.maximum(A2, 1e-12)[:, None], x)
    q = np.zeros((len(T), 3, 2)); q[:, 1, 0] = l1; q[:, 2, 0] = ((c - a) * x).sum(1); q[:, 2, 1] = ((c - a) * y).sum(1)
    T = T[ok]; q = q[ok]; A2 = A2[ok]; m = len(T)
    # LSCM: gradient of (u + iv) conformal
    G = np.stack([q[:, 2] - q[:, 1], q[:, 0] - q[:, 2], q[:, 1] - q[:, 0]], 1) / np.sqrt(A2)[:, None, None]
    r = np.repeat(np.arange(m), 3); cc = T.ravel(); wr, wi = G[..., 0].ravel(), G[..., 1].ravel()
    M = sp.vstack([sp.hstack([sp.csr_matrix((wr, (r, cc)), (m, n)), sp.csr_matrix((-wi, (r, cc)), (m, n))]), sp.hstack([sp.csr_matrix((wi, (r, cc)), (m, n)), sp.csr_matrix((wr, (r, cc)), (m, n))])]).tocsc()
    d0 = np.linalg.norm(P - P.mean(0), axis=1); i = int(np.argmax(d0)); j = int(np.argmax(np.linalg.norm(P - P[i], axis=1)))
    pin = np.array([i, j, n + i, n + j]); val = np.array([0, np.linalg.norm(P[i] - P[j]), 0, 0]); free = np.setdiff1d(np.arange(2 * n), pin)
    B = M[:, free]; H = (B.T @ B + 1e-12 * sp.identity(len(free))).tocsc(); s = np.zeros(2 * n); s[pin] = val; s[free] = spl.spsolve(H, -B.T @ (M[:, pin] @ val)); uv = np.stack([s[:n], s[n:]], 1)
    # ARAP
    I, K, C, own = [], [], [], []
    for k in range(3):
        i0, i1, i2 = k, (k + 1) % 3, (k + 2) % 3; u, w = q[:, i0] - q[:, i2], q[:, i1] - q[:, i2]
        cot = np.clip((u * w).sum(1) / np.maximum(np.abs(u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]), 1e-12), .02, 20); I.append(T[:, i0]); K.append(T[:, i1]); C.append(cot); own.append((i0, i1))
    Lm = sum(sp.csr_matrix((C[k], (I[k], K[k])), (n, n)) for k in range(3)); Lm = Lm + Lm.T; D = sp.diags(np.asarray(Lm.sum(1)).ravel() + 1e-9) - Lm
    fac = spl.splu((D + sp.csr_matrix(([1.], ([0], [0])), (n, n))).tocsc())
    for _ in range(iters):
        cov = np.zeros((m, 2, 2))
        for k in range(3): du = uv[I[k]] - uv[K[k]]; dq = q[:, own[k][0]] - q[:, own[k][1]]; cov += (C[k][:, None] * du)[:, :, None] * dq[:, None, :]
        th = np.arctan2(cov[:, 1, 0] - cov[:, 0, 1], cov[:, 0, 0] + cov[:, 1, 1]); R = np.stack([np.stack([np.cos(th), -np.sin(th)], 1), np.stack([np.sin(th), np.cos(th)], 1)], 1)
        rhs = np.zeros((n, 2))
        for k in range(3):
            t = C[k][:, None] * np.einsum("ijk,ik->ij", R, q[:, own[k][0]] - q[:, own[k][1]]); np.add.at(rhs, I[k], t); np.add.at(rhs, K[k], -t)
        uv = fac.solve(rhs)
    # turn upright: mean gradient of height over the pattern
    y3 = np.einsum("ijk,ik->ij", P[T], up[T].mean(1)); e1, e2 = uv[T[:, 1]] - uv[T[:, 0]], uv[T[:, 2]] - uv[T[:, 0]]; d1, d2 = y3[:, 1] - y3[:, 0], y3[:, 2] - y3[:, 0]; det = e1[:, 0] * e2[:, 1] - e2[:, 0] * e1[:, 1]
    h = (np.stack([d1 * e2[:, 1] - d2 * e1[:, 1], d2 * e1[:, 0] - d1 * e2[:, 0]], 1) * np.sign(det)[:, None]).sum(0)
    h /= np.linalg.norm(h); R = np.array([[-h[1], h[0]], [-h[0], -h[1]]])          # h goes to (0, -1): up is -v
    return uv @ R.T


@njit(cache=True)
def _place(occ, m):
    H, W = occ.shape; h, w = m.shape
    for y in range(H - h + 1):
        for x in range(W - w + 1):
            hit = False
            for i in range(h):
                for j in range(w):
                    if m[i, j] and occ[y + i, x + j]: hit = True; break
                if hit: break
            if not hit: return y, x
    return -1, -1


def pack(islands, size, pad, cell=8):
    """islands: [(uv metres, triangles)]. Nests the real outlines, biggest first. Returns px/m and the px offset of each island's origin."""
    from scipy.ndimage import binary_dilation
    g = size // cell; lo_ = [uv[np.unique(T)].min(0) for uv, T in islands]; hi_ = [uv[np.unique(T)].max(0) for uv, T in islands]; order = np.argsort([-np.prod(h - l + .01) for l, h in zip(lo_, hi_)])
    def fit(s):
        occ = np.zeros((g, g), np.bool_); pos = np.zeros((len(islands), 2))
        for i in order:
            uv, T = islands[i]; q = ((uv - lo_[i]) * s + pad * .5) / cell; w, h = np.ceil((hi_[i] - lo_[i]) * s / cell + pad / cell).astype(int)
            if w > g or h > g: return None
            n = max(w, h); im = np.zeros((n, n, 1), np.float32); m = np.zeros((n, n), np.bool_); _raster(q, np.asarray(T, np.int64), np.zeros((len(uv), 1), np.float32), n, im, m, .75); m = m[:h, :w]
            if not m.any(): m[:] = True
            y, x = _place(occ, m)
            if y < 0: return None
            occ[y:y + h, x:x + w] |= m; pos[i] = x * cell + pad * .5, y * cell + pad * .5
        return pos
    lo, hi = 10., size * 12.; best = None
    for _ in range(14):
        mid = np.sqrt(lo * hi); r = fit(mid)
        if r is not None: lo, best = mid, r
        else: hi = mid
    return lo, best


# ----------------------------------------------------------- reduction, baking
def reduce(P, Nn, T, target, extra=None, wn=.35, lock=None, err=.02):
    """Fewer triangles over a subset of the same vertices, keeping seams and folds."""
    import ctypes as ct, meshoptimizer.simplifier as mo
    fp, ip = ct.POINTER(ct.c_float), ct.POINTER(ct.c_uint); mo.lib.meshopt_simplifyWithAttributes.argtypes = [ip, ip, ct.c_size_t, fp, ct.c_size_t, ct.c_size_t, fp, ct.c_size_t, fp, ct.c_size_t, ct.POINTER(ct.c_ubyte), ct.c_size_t, ct.c_float, ct.c_uint, fp]; mo.lib.meshopt_simplifyWithAttributes.restype = ct.c_size_t
    P = np.ascontiguousarray(P, np.float32); at = np.ascontiguousarray(Nn if extra is None else np.concatenate([Nn, extra], 1), np.float32)
    w = np.array([wn] * 3 + [1.] * (at.shape[1] - 3), np.float32); ix = np.ascontiguousarray(T.reshape(-1), np.uint32); out = np.zeros_like(ix)
    n = mo.simplify_with_attributes(out, ix, P, at, w, target_index_count=int(target) * 3, target_error=err, vertex_lock=lock)
    return deslither(P, Nn, out[:n].reshape(-1, 3).astype(int))


def deslither(P, Nn, T, thin=.0025, ratio=14.):
    """Turns the long edge of needle triangles, which shade and bake badly."""
    T = T.copy()
    for _ in range(3):
        E = {}
        for i, t in enumerate(T):
            for k in range(3): E.setdefault((min(t[k], t[(k + 1) % 3]), max(t[k], t[(k + 1) % 3])), []).append((i, k))
        L = np.stack([np.linalg.norm(P[T[:, (k + 1) % 3]] - P[T[:, k]], axis=1) for k in range(3)], 1); A = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1); H = A / np.maximum(L.max(1), 1e-9); bad = np.where((H < thin) | (L.max(1) / np.maximum(H, 1e-9) > ratio))[0]; busy = set(); n = 0
        h = lambda t: (lambda a, l: a / max(l, 1e-9))(np.linalg.norm(np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]])), max(np.linalg.norm(P[t[1]] - P[t[0]]), np.linalg.norm(P[t[2]] - P[t[1]]), np.linalg.norm(P[t[0]] - P[t[2]])))
        for i in bad[np.argsort(H[bad])]:
            if i in busy: continue
            k = int(np.argmax(L[i])); a, b, c = T[i, k], T[i, (k + 1) % 3], T[i, (k + 2) % 3]; q = E.get((min(a, b), max(a, b)), ())
            if len(q) != 2: continue
            j = q[0][0] if q[1][0] == i else q[1][0]
            if i in busy or j in busy or j == i: continue
            d = [v for v in T[j] if v != a and v != b]
            if len(d) != 1 or (min(c, d[0]), max(c, d[0])) in E: continue
            d = d[0]; t1, t2 = (a, d, c), (d, b, c); n0 = Nn[a] + Nn[b] + Nn[c] + Nn[d]
            if min(h(t1), h(t2)) <= min(h(T[i]), h(T[j])) * 1.2 or any(np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]) @ n0 <= 0 for t in (t1, t2)): continue
            T[i], T[j] = t1, t2; busy |= {i, j}; n += 1
        if not n: break
    return T


@njit(cache=True, fastmath=True)
def _raster(uv, T, A, size, out, mask, grow=.0):
    k = A.shape[1]; H, Wd = mask.shape
    for t in range(len(T)):
        a, b, c = T[t]; x0, y0 = uv[a]; x1, y1 = uv[b]; x2, y2 = uv[c]
        d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-12: continue
        ax = max(0, int(np.floor(min(x0, x1, x2) - .5 - grow))); bx = min(Wd - 1, int(np.ceil(max(x0, x1, x2) + .5 + grow))); ay = max(0, int(np.floor(min(y0, y1, y2) - .5 - grow))); by = min(H - 1, int(np.ceil(max(y0, y1, y2) + .5 + grow)))
        for y in range(ay, by + 1):
            for x in range(ax, bx + 1):
                px, py = x + .5, y + .5; w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / d; w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / d; w0 = 1 - w1 - w2; e = -.02
                if grow > 0:                                    # conservative: any part of the triangle near the cell
                    e1 = np.hypot(x1 - x0, y1 - y0); e2 = np.hypot(x2 - x1, y2 - y1); e3 = np.hypot(x0 - x2, y0 - y2); ad = abs(d)
                    if w0 * ad > -grow * e2 and w1 * ad > -grow * e3 and w2 * ad > -grow * e1: mask[y, x] = True
                    continue
                if w0 >= e and w1 >= e and w2 >= e:
                    mask[y, x] = True
                    for j in range(k): out[y, x, j] = w0 * A[a, j] + w1 * A[b, j] + w2 * A[c, j]


def raster(uv, T, A, shape):
    """uv in texels of a (h, w) window; interpolates per-vertex A (n,k) into an image, with a coverage mask."""
    out = np.zeros((*shape, A.shape[1]), np.float32); mask = np.zeros(shape, np.bool_)
    _raster(np.asarray(uv, float), np.asarray(T, np.int64), np.asarray(A, np.float32), 0, out, mask, 0.); return out, mask


def dilate(img, mask):
    """Fills uncovered texels with the nearest covered one."""
    from scipy.ndimage import distance_transform_edt as edt
    _, i = edt(~mask, return_indices=True); return img[i[0], i[1]]


def tangents(P, Nn, uv, T):
    a, b, c = T.T; e1, e2 = P[b] - P[a], P[c] - P[a]; d1, d2 = uv[b] - uv[a], uv[c] - uv[a]; r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; s = np.where(r < 0, -1., 1.)
    t = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) * s[:, None]; w = np.zeros(len(P)); o = np.zeros_like(P)
    for k in range(3): np.add.at(o, T[:, k], t); np.add.at(w, T[:, k], s * np.abs(r))
    o -= Nn * (o * Nn).sum(1, keepdims=True); ln = np.linalg.norm(o, axis=1); bad = ln < 1e-14; o /= np.maximum(ln, 1e-30)[:, None]; o[bad] = np.cross(Nn[bad], [0.31, .8, .5]); o[np.linalg.norm(o, axis=1) < 1e-6] = (1., 0, 0); o /= np.linalg.norm(o, axis=1, keepdims=True)      # tiny triangles have tiny tangents: a zero one draws black
    # v runs down the image, so the bitangent of the picture's "up" is -dP/dv
    return np.concatenate([o, np.where(w >= 0, -1., 1.)[:, None]], 1)


class Sky:
    """How open a point is to the sky dome, from depth maps of the whole figure seen from many directions."""
    def __init__(self, solid, dirs=72, cell=.006):
        k = np.arange(dirs) + .5; phi = np.arccos(1 - 2 * k / dirs); th = np.pi * (1 + 5 ** .5) * k; self.D = np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1); self.cell = cell; self.maps = []; solid = solid.astype(np.float32)
        for d in self.D:
            u = unit(np.cross(d, [.3, 1, .2])); w = np.cross(d, u); su, sw, sd = solid @ u.astype(np.float32), solid @ w.astype(np.float32), solid @ d.astype(np.float32); mu, mw = su.min(), sw.min(); nx = int((su.max() - mu) / cell) + 3; ny = int((sw.max() - mw) / cell) + 3
            self.maps.append((u, w, mu, mw, _depth(((su - mu) / cell + 1).astype(np.int32), ((sw - mw) / cell + 1).astype(np.int32), sd, nx, ny)))
    def open(self, P, Nn, reach=.35, bias=.006, step=1):
        return _open(P + Nn * bias, Nn, self.D[::step], [], reach, bias) if False else self._open(P, Nn, reach, bias, step)
    def _open(self, P, Nn, reach, bias, step):
        acc = np.zeros(len(P)); tot = np.zeros(len(P)); Q = P + Nn * bias
        for d, (u, w, mu, mw, z) in list(zip(self.D, self.maps))[::step]: _look(Q, Nn, d, u, w, mu, mw, z, self.cell, reach, bias, acc, tot)
        return acc / np.maximum(tot, 1e-9)


@njit(cache=True)
def _depth(ix, iy, sd, nx, ny):
    z = np.full((nx, ny), np.float32(-1e9))
    for i in range(len(ix)):
        if sd[i] > z[ix[i], iy[i]]: z[ix[i], iy[i]] = sd[i]
    return z


@njit(cache=True, fastmath=True)
def _look(Q, N_, d, u, w, mu, mw, z, cell, reach, bias, acc, tot):
    nx, ny = z.shape
    for i in range(len(Q)):
        c = N_[i, 0] * d[0] + N_[i, 1] * d[1] + N_[i, 2] * d[2]
        if c <= .02: continue
        pu = Q[i, 0] * u[0] + Q[i, 1] * u[1] + Q[i, 2] * u[2]; pw = Q[i, 0] * w[0] + Q[i, 1] * w[1] + Q[i, 2] * w[2]; pd = Q[i, 0] * d[0] + Q[i, 1] * d[1] + Q[i, 2] * d[2]
        x = min(max(int((pu - mu) / cell + 1), 0), nx - 1); y = min(max(int((pw - mw) / cell + 1), 0), ny - 1); gap = z[x, y] - pd; vis = 1.
        if gap > bias * 1.5: vis = min(gap / reach, 1.) ** 1.5 * .8
        g = c * (1 + .35 * d[1]); acc[i] += vis * g; tot[i] += g


# --------------------------------------------------------------------- posing
def pose_mats(J, rots):
    """rots {bone: 3x3 world-axis rotation at its joint, on top of its parent}. Returns (nb,3,4)."""
    G = np.zeros((len(J), 3, 4))
    for i, p in enumerate(PARENT):
        R = rots.get(NAMES[i], np.eye(3)); L = np.concatenate([R, (J[i] - R @ J[i])[:, None]], 1)
        if p < 0: G[i] = L
        else: G[i, :, :3] = G[p, :, :3] @ L[:, :3]; G[i, :, 3] = G[p, :, :3] @ L[:, 3] + G[p, :, 3]
    return G


def rot(axis, deg):
    from scipy.spatial.transform import Rotation
    a = np.asarray(axis, float); return Rotation.from_rotvec(a / np.linalg.norm(a) * np.radians(deg)).as_matrix()


def lbs(P, W, G, inverse=False, vec=False):
    M = np.einsum("ij,jkl->ikl", W, G)
    if inverse: return np.linalg.solve(M[:, :, :3], (P if vec else P - M[:, :, 3])[..., None])[..., 0]
    return np.einsum("ijk,ik->ij", M[:, :, :3], P) + (0 if vec else M[:, :, 3])


def poses(J, which):
    """Named test poses. idle is also the pose cloth is draped in."""
    Z, X = [0, 0, 1], [1, 0, 0]
    if which == "rest": return {}
    if which == "idle": return {"upper_arm_L": rot(Z, -24), "upper_arm_R": rot(Z, 24), "forearm_L": rot([1, .2, .3], 16), "forearm_R": rot([1, -.2, -.3], 16)}
    if which == "stride":
        return {"thigh_L": rot(X, -32), "shin_L": rot(X, 14), "thigh_R": rot(X, 24), "shin_R": rot(X, 22), "foot_R": rot(X, 10),
                "upper_arm_L": rot(X, 28) @ rot(Z, -26), "upper_arm_R": rot(X, -30) @ rot(Z, 26), "forearm_L": rot(X, 5), "forearm_R": rot(X, -20)}
    if which == "sit":
        return {"thigh_L": rot([1, 0, .05], -84), "thigh_R": rot([1, 0, -.05], -84), "shin_L": rot(X, 82), "shin_R": rot(X, 82), "upper_arm_L": rot(X, -25) @ rot(Z, -24), "upper_arm_R": rot(X, -25) @ rot(Z, 24), "forearm_L": rot(X, -30), "forearm_R": rot(X, -30)}
    if which == "reach": return {"upper_arm_L": rot([1, 0, 0], -70) @ rot(Z, -20), "upper_arm_R": rot([1, 0, 0], -70) @ rot(Z, 20), "forearm_L": rot(X, -10), "forearm_R": rot(X, -10), "spine": rot(X, 8)}
    raise KeyError(which)


# ------------------------------------------------------------------- surfaces
@njit(cache=True, fastmath=True)
def _closest(q, P, T, cand, n):
    out = np.zeros((len(q), 3)); ti = np.zeros(len(q), np.int64); bc = np.zeros((len(q), 3))
    for i in range(len(q)):
        best = 1e18
        for j in range(cand.shape[1]):
            t = cand[i, j]
            if t >= n: continue
            a, b, c = P[T[t, 0]], P[T[t, 1]], P[T[t, 2]]; ab = b - a; ac = c - a; ap = q[i] - a
            d1 = (ab * ap).sum(); d2 = (ac * ap).sum(); bp = q[i] - b; d3 = (ab * bp).sum(); d4 = (ac * bp).sum(); cp = q[i] - c; d5 = (ab * cp).sum(); d6 = (ac * cp).sum()
            vc = d1 * d4 - d3 * d2; vb = d5 * d2 - d1 * d6; va = d3 * d6 - d5 * d4
            if d1 <= 0 and d2 <= 0: v, w = 0., 0.
            elif d3 >= 0 and d4 <= d3: v, w = 1., 0.
            elif vc <= 0 and d1 >= 0 and d3 <= 0: v, w = d1 / (d1 - d3 + 1e-18), 0.
            elif d6 >= 0 and d5 <= d6: v, w = 0., 1.
            elif vb <= 0 and d2 >= 0 and d6 <= 0: v, w = 0., d2 / (d2 - d6 + 1e-18)
            elif va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0: w = (d4 - d3) / ((d4 - d3) + (d5 - d6) + 1e-18); v = 1 - w
            else: s = 1 / (va + vb + vc + 1e-30); v, w = vb * s, vc * s
            p = a + ab * v + ac * w; d = ((q[i] - p) ** 2).sum()
            if d < best: best = d; out[i] = p; ti[i] = t; bc[i, 0] = 1 - v - w; bc[i, 1] = v; bc[i, 2] = w
    return out, ti, bc


@njit(cache=True, fastmath=True)
def _rays(o, d, P, T, far, first):
    out = np.full(len(o), -1.); ti = np.full(len(o), -1); cen = np.zeros((len(T), 4))
    for t in range(len(T)):
        c = (P[T[t, 0]] + P[T[t, 1]] + P[T[t, 2]]) / 3; cen[t, :3] = c
        for k in range(3): cen[t, 3] = max(cen[t, 3], np.sqrt(((P[T[t, k]] - c) ** 2).sum()))
    for i in range(len(o)):
        best = -1.
        for t in range(len(T)):
            lx, ly, lz = cen[t, 0] - o[i, 0], cen[t, 1] - o[i, 1], cen[t, 2] - o[i, 2]; pr = lx * d[i, 0] + ly * d[i, 1] + lz * d[i, 2]
            if pr < -cen[t, 3] or pr > far + cen[t, 3] or lx * lx + ly * ly + lz * lz - pr * pr > cen[t, 3] ** 2: continue
            a, b, c = P[T[t, 0]], P[T[t, 1]], P[T[t, 2]]
            e1x, e1y, e1z = b[0] - a[0], b[1] - a[1], b[2] - a[2]; e2x, e2y, e2z = c[0] - a[0], c[1] - a[1], c[2] - a[2]; dx, dy, dz = d[i, 0], d[i, 1], d[i, 2]
            px, py, pz = dy * e2z - dz * e2y, dz * e2x - dx * e2z, dx * e2y - dy * e2x; det = e1x * px + e1y * py + e1z * pz
            if abs(det) < 1e-14: continue
            sx, sy, sz = o[i, 0] - a[0], o[i, 1] - a[1], o[i, 2] - a[2]; u = (sx * px + sy * py + sz * pz) / det
            if u < 0 or u > 1: continue
            qx, qy, qz = sy * e1z - sz * e1y, sz * e1x - sx * e1z, sx * e1y - sy * e1x; v = (dx * qx + dy * qy + dz * qz) / det
            if v < 0 or u + v > 1: continue
            h = (e2x * qx + e2y * qy + e2z * qz) / det
            if h > 0 and h < far and (best < 0 or (first and h < best) or (not first and h > best)): best = h; ti[i] = t
        out[i] = best
    return out, ti


class Surf:
    """A triangle surface that answers closest-point and ray questions; W rides along."""
    def __init__(self, P, T, W=None, Nn=None):
        self.P, self.T, self.W = np.asarray(P, float), np.asarray(T, np.int64), W; self.N = normals(self.P, self.T) if Nn is None else Nn; self.tree = cKDTree(self.P[self.T].mean(1))
    def closest(self, q, k=16):
        q = np.asarray(q, float).reshape(-1, 3); _, c = self.tree.query(q, k=min(k, len(self.T))); p, t, b = _closest(q, self.P, self.T, c.reshape(len(q), -1), len(self.T)); return p, t, b
    def at(self, t, b, A): return np.einsum("ij,ijk->ik", b, A[self.T[t]])
    def snap(self, q, lift=0.):
        """Closest points lifted along the normal: positions, normals, skin weights."""
        p, t, b = self.closest(q); n = unit(self.at(t, b, self.N)); return p + n * np.asarray(lift).reshape(-1, 1), n, None if self.W is None else self.at(t, b, self.W)
    def side(self, q):
        p, t, b = self.closest(q); return ((np.asarray(q) - p) * unit(self.at(t, b, self.N))).sum(1)
    def ray(self, o, d, far=9., first=True): return _rays(np.asarray(o, float), unit(np.asarray(d, float)), self.P, self.T, far, first)


def join(surfs):
    P, T, W, N_, k = [], [], [], [], 0
    for s in surfs: P.append(s.P); T.append(s.T + k); W.append(s.W); N_.append(s.N); k += len(s.P)
    return Surf(np.concatenate(P), np.concatenate(T), None if W[0] is None else np.concatenate(W), np.concatenate(N_))


@functools.lru_cache(None)
def even_shell(iters=60):
    """The fitting shell at level 1 with its vertices spread evenly, so folds do not follow the modelling grid."""
    S0, F0 = shell(2); v = canon()[0]; P0 = S0 @ v; srf = Surf(P0, tris(F0)); S, F = shell(1); P = S @ v
    E = np.unique(np.sort(np.concatenate([F[:, [k, (k + 1) % 4]] for k in range(4)]), 1), axis=0); n = len(P); A = sp.csr_matrix((np.ones(2 * len(E)), (np.concatenate([E[:, 0], E[:, 1]]), np.concatenate([E[:, 1], E[:, 0]]))), (n, n))
    deg = np.asarray(A.sum(1)).ravel(); b = np.zeros(n, bool); b[boundary(tris(F))] = True; mid = np.abs(P[:, 0]) < 1e-5
    for i in range(iters):
        t = A @ P / deg[:, None]; t[b] = P[b]; t[mid, 0] = 0; q = P + .6 * (t - P); q[mid, 0] = 0; P, ti, bc = srf.closest(q); 
    P, ti, bc = srf.closest(P); M = sp.csr_matrix((bc.ravel(), (np.repeat(np.arange(n), 3), srf.T[ti].ravel())), (n, len(P0))); return (M @ S0).tocsr(), F
