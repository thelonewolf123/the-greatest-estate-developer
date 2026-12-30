"""The tailor's bench: turns cut sheets into draped cloth, adds collars, cuffs,
belts, buttons and boots, and finally welds everything into one Cloth prim with
one baked texture. Everything is built in the `idle` pose, where cloth is
draped, and carried back to the rest pose at the end."""
import os
import numpy as np
from garments_geo import *
from garments_geo import _rays
from garments_sim import drape, Collider
from fabrics import NAMES as FABRICS, TILE
from mh import N

Y_ = np.array([0, 1., 0])


def resample(P, k, closed, *A):
    """k points evenly spaced along a polyline, and per-point data carried along."""
    Q = np.concatenate([P, P[:1]]) if closed else P; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); t = np.linspace(0, s[-1], k + 1)[:-1] if closed else np.linspace(0, s[-1], k)
    f = lambda a: np.stack([np.interp(t, s, c) for c in (np.concatenate([a, a[:1]]) if closed else a).T], 1)
    return [f(P)] + [f(a) for a in A]


def fair(P, n, closed=False, k=.5):
    P = np.array(P, float)
    for _ in range(n):
        Q = .5 * (np.roll(P, 1, 0) + np.roll(P, -1, 0))
        if not closed: Q[0], Q[-1] = P[0], P[-1]
        P += k * (Q - P)
    return P


def fair_ring(P, n):
    """Rounds a closed curve without shrinking it."""
    c = P.mean(0); r = np.linalg.norm(P - c, axis=1).mean(); Q = fair(P, n, True); d = Q.mean(0); return d + (Q - d) * r / np.linalg.norm(Q - d, axis=1).mean()


def vertex_mean(F, n):
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1), axis=0); E = E[E[:, 0] != E[:, 1]]; A = sp.csr_matrix((np.ones(2 * len(E)), (np.concatenate([E[:, 0], E[:, 1]]), np.concatenate([E[:, 1], E[:, 0]]))), (n, n)); return sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A


def untangle(Y, F, A=None, rounds=8):
    """Irons out cloth that was pushed over itself."""
    T = tris(F)
    for _ in range(rounds):
        f = np.cross(Y[T[:, 1]] - Y[T[:, 0]], Y[T[:, 2]] - Y[T[:, 0]]); n = np.zeros_like(Y)
        for k in range(3): np.add.at(n, T[:, k], f)
        A = vertex_mean(F, len(Y)) if A is None else A; n = unit(A @ (A @ n)); bad = (unit(f) * unit(n[T].mean(1))).sum(1) < .15
        if not bad.any(): break
        m = np.zeros(len(Y)); m[T[bad]] = 1; m = np.minimum((A @ (A @ m)) * 3, 1)[:, None] + m[:, None]; m = np.minimum(m, 1) * .8; Y = Y + (A @ Y - Y) * m
    return Y


class Drape:
    """A draped sheet: high resolution surface in the idle pose with its pattern."""
    def loop(self, near=None, longest=False):
        """One boundary curve as an ordered list of vertices; `near` picks the closest to a point."""
        L = self._loops
        if near is not None: i = np.argmin([np.linalg.norm(self.Y[l].mean(0) - near) for l, _ in L])
        else: i = np.argmax([len(l) for l, _ in L])
        return L[i]


class Bench:
    def __init__(self, person, palette=None, detail=1.):
        p = self.p = person; self.detail = detail; self.res = 1.; self.G = pose_mats(p.J, poses(p.J, "idle")); q = p.q[p.g == "body"]; self.k = p.v[:13380, 1].max() / 1.75      # size against the canonical man
        self.bv = lbs(p.v, p.W, self.G)[:13380]; self.bT = tris(q); self.bn = normals(self.bv, self.bT); S, F, _ = subdiv(q, N); b2 = S @ np.concatenate([self.bv, np.zeros((N - 13380, 3))]); T2 = tris(F)
        self.body = Surf(self.bv, self.bT, p.W[:13380], self.bn); self.J = lbs(p.J, np.eye(len(p.J)), self.G); hv = p.W[:13380, INDEX["head"]] > .6; self.skull = Surf(self.bv, self.bT[hv[self.bT].all(1)], None, self.bn)
        fing = p.W[:, [i for n, i in INDEX.items() if n.startswith(("thumb", "index", "middle", "ring", "pinky", "eye"))]].sum(1); use = np.asarray(S @ fing) < .5
        self.cb = (b2[use], normals(b2, T2)[use]); self.armb = [i for n, i in INDEX.items() if n.startswith(("upper_arm", "forearm", "hand"))]; aw = np.asarray(S @ p.W[:, self.armb].sum(1)); self.trunk = b2[use & (aw < .25)]; self.env = [self.cb]; self.layers = []; self.items = []; self.regions = {}; self.palette = palette or {}; self.rng = np.random.default_rng(7); self.shellP = {}

    def q(self, n, lo=6): return max(lo, int(round(n * self.res)))         # columns of a trim, fewer for the crowd

    # ---- colours and stuffs
    def stuff(self, name, colour, fabric="linen", second=None, scale=1., depth=1., stitch=0, rough=None, metal=0., sheen=.3, wear=.6, vary=.5):
        """Registers a region of the outfit and returns its index; the caller's palette may override any of it."""
        d = dict(colour=colour, second=second or colour, fabric=fabric, scale=scale, depth=depth, stitch=stitch, rough=rough, metal=metal, sheen=sheen, wear=wear, vary=vary); o = self.palette.get(name, {}); d.update(o if isinstance(o, dict) else dict(colour=o))
        if name not in self.regions:
            assert len(self.regions) < 8, "eight regions at most"
            self.regions[name] = (len(self.regions), d)
        return self.regions[name][0]

    def collider(self, *skip):
        c = Collider()
        for P, n in self.env: c.add(P, n)
        return c

    def wear(self, S, gap=.0035, cloth_only=False):
        """A new outermost layer: pull what is below under it, and let only what still shows push back on the next one."""
        self.tuck(S, gap, cloth_only=cloth_only, edge=.002 if cloth_only else .012); self.layers.append(S); B = np.unique(boundary(S.T)); eb = cKDTree(S.P[B]) if len(B) else None; lo, hi = S.P.min(0) - .02, S.P.max(0) + .02; env = []
        for P, n in [self.env[0]] + [(q.P, q.N) for q in self.layers[:-1]] if False else self.env:
            m = np.where(((P > lo) & (P < hi)).all(1))[0]; keep = np.ones(len(P), bool)
            if len(m): p, t, bc = S.closest(P[m]); h = ((P[m] - p) * unit(S.at(t, bc, S.N))).sum(1); far = np.linalg.norm(P[m] - p, axis=1); c = (h < .002) & (far < .06); c &= True if eb is None else eb.query(p)[0] > .010; keep[m[c]] = False
            env.append((P[keep], n[keep]))
        self.env = env + [(S.P.copy(), S.N.copy())]

    def surf(self): return join([self.body] + self.layers)

    # ---- cloth
    def fit(self, sheet, ease):
        """Lay a sheet on the body in the rest pose at the given distance."""
        p = self.p; S, F = even_shell(); P = S @ p.v; n = normals(P, tris(F)); key = "n"
        if key not in self.shellP: self.shellP[key] = Surf(P, tris(F), None, n)
        X = sheet.S @ p.v; _, ti, bc = self.shellP[key].closest(X); return X + unit(self.shellP[key].at(ti, bc, n)) * np.reshape(ease, (-1, 1))

    def cloth(self, sheet, reg, ease, ease_rest=None, grow=1.03, pin=None, goal=None, skirt=None, thick=.004, gather=None, shape=None, weights=None, **kw):
        """Drapes a cut sheet. ease / ease_rest / pin / goal / grow may be numbers, arrays or functions of the sheet."""
        call = lambda a: a(sheet) if callable(a) else a; n0 = sheet.S.shape[0]; full = lambda a, d=0.: np.broadcast_to(np.asarray(d if a is None else call(a), float), (n0,)).copy()
        X0 = self.fit(sheet, full(ease)); R = X0 if ease_rest is None else self.fit(sheet, full(ease_rest)); W = np.asarray(sheet.S @ self.p.W); W /= W.sum(1, keepdims=True); F, lab = sheet.F, sheet.lab
        at = dict(C=np.asarray(sheet.C), arm=np.asarray(sheet.field("arm")), leg=np.asarray(sheet.field("leg")), depth=np.zeros(n0), pin=full(pin), goal=full(goal), grow=full(grow), gather=full(gather), thick=full(thick))
        if shape is not None: X0, R = shape(sheet, X0, R)
        if weights is not None: W = weights(sheet, W); W /= W.sum(1, keepdims=True)
        for sk in ([skirt] if isinstance(skirt, dict) else skirt or []): X0, R, W, F, lab, at = self.extend(X0, R, W, F, lab, at, **sk)
        return self.hang(lbs(X0, W, self.G), R, W, F, lab, at, reg, **kw)

    def panel(self, X, reg, pin, W=None, R=None, grow=1.0, gather=0., thick=.004, goal=0., closed=False, ups=1, lab=None, follow=.75, arm=None, up=(0, 1, 0), **kw):
        """A free piece of cloth given as a grid (rows down, columns across) in the idle pose: aprons, tabards, shawls, cloaks."""
        r, c, _ = X.shape; i = np.arange(r * c).reshape(r, c); j = np.arange(c if closed else c - 1); jn = (j + 1) % c; F = np.stack([i[:-1][:, j], i[1:][:, j], i[1:][:, jn], i[:-1][:, jn]], -1).reshape(-1, 4); P = X.reshape(-1, 3); n = r * c
        if W is None: W = self.hang_weights(P, self.no_arms(self.surf().snap(P)[2]), np.full(n, 1.), follow)
        cen = self.J[INDEX["chest"]] if P[:, 1].mean() > self.J[INDEX["hips"]][1] else self.J[INDEX["hips"]]; nn = normals(P, tris(F)); o = P - P.mean(0) if closed else P - cen
        if (nn * o * [1, .3, 1]).sum() < 0: F = F[:, ::-1]
        f = lambda a: np.broadcast_to(np.asarray(a, float), (r, c)).ravel().copy(); C = P.copy(); C[:, 1] = 1.2
        at = dict(C=C * [0, 1, 0], arm=np.zeros(n), leg=np.zeros(n), depth=np.zeros(n), pin=f(pin), goal=f(goal), grow=f(grow), gather=f(gather), thick=f(thick)); return self.hang(P.copy(), P.copy() if R is None else R.reshape(-1, 3), W, F, np.zeros(len(F), int) if lab is None else lab, at, reg, ups=ups, **kw)

    def skirt_weights(self, X, Wb, dp, follow, shin):
        tight = follow > .9; side = smooth(-.13, .13, X[:, 0] * (1.5 if tight else 1.)); hy, kn = self.p.J[INDEX["thigh_L"]][1], self.p.J[INDEX["shin_L"]][1]; low = smooth(hy + .10, hy - (.14 if tight else .28), X[:, 1]) * follow; sh = smooth(kn + .06, kn - .30, X[:, 1]) * shin; legs = np.zeros_like(Wb)
        for sd, ss in (("L", side), ("R", 1 - side)): legs[:, INDEX[f"thigh_{sd}"]] = ss * low * (1 - sh); legs[:, INDEX[f"shin_{sd}"]] = ss * low * sh
        hips = np.zeros_like(Wb); hips[:, INDEX["hips"]] = 1; m = smooth(0, .12, dp)[:, None]; return (Wb * (1 - m) + hips * m) * (1 - low[:, None]) + legs

    def hang_weights(self, X, Wb, t, follow=.75, shin=.35):
        """Cloth hanging below the hips swings with the thigh on its side, a little with the shin."""
        tight = follow > .9; side = smooth(-.13, .13, X[:, 0] * (1.5 if tight else 1.)); hy, kn = self.p.J[INDEX["thigh_L"]][1], self.p.J[INDEX["shin_L"]][1]; low = smooth(hy + .10, hy - (.14 if tight else .28), X[:, 1]) * follow; sh = smooth(kn + .06, kn - .30, X[:, 1]) * shin; legs = np.zeros_like(Wb)
        for sd, ss in (("L", side), ("R", 1 - side)): legs[:, INDEX[f"thigh_{sd}"]] = ss * low * (1 - sh); legs[:, INDEX[f"shin_{sd}"]] = ss * low * sh
        hips = np.zeros_like(Wb); hips[:, INDEX["hips"]] = 1; m = (np.asarray(t) * smooth(hy + .16, hy + .02, X[:, 1]) if np.ndim(t) and np.max(t) <= 1 else t)[:, None]; return (Wb * (1 - m) + hips * m) * (1 - low[:, None]) + legs

    def hang(self, X, R, W, F, lab, at, reg, bend=1., tri=3000, seconds=1.2, ups=2, mu=.25, self_d=0., rim=.0035, quilt=None, creases=1., damp=.9975, level=1, gravity=9.8, layer=True, pucker=1., tear=None, collide=True, unseen=None, bond="top"):
        col = self.collider()
        for _ in range(6 if collide else 0):                                # start outside whatever is worn below
            cp, cn = col.near(X); h = ((X - cp) * cn).sum(1); m = (h < at["thick"]) & (h > -.09); X[m] += (cn * (at["thick"] - h)[:, None])[m]
        for _ in range(level - 1):
            M, F2, par = subdiv(F, len(X)); X, R, W = M @ X, M @ R, M @ W; at = {k: M @ a for k, a in at.items()}; F, lab = F2, lab[par]; ups -= 1
        Y = drape(X, F, R, col, pin=(at["pin"] > .5).astype(float), goal=X, goal_k=at["goal"], seconds=seconds, thick=at["thick"], bend=bend, grow=at["grow"], mu=mu, self_d=self_d, damp=damp, gravity=(0, -gravity, 0)) if seconds > 0 else X
        wF, wv, uvm, isl = self.pattern(R, F, lab, at)                      # the pattern: every piece unrolled on its own
        for _ in range(ups):
            M, F2, par = subdiv(F, len(Y)); Mw, wF2, _ = subdiv(wF, len(wv)); Y, W = M @ Y, M @ W; at = {k: M @ a for k, a in at.items()}; uvm = Mw @ uvm; F, wF, lab, isl = F2, wF2, lab[par], isl[par]; wv = np.zeros(len(uvm), int); wv[wF.ravel()] = F.ravel()
        if collide:
            A = None
            for _ in range(3):
                cp, cn = col.near(Y, .05); h = ((Y - cp) * cn).sum(1); need = np.where((h < .0028) & (h > -.045) & (at["thick"] > 0), .0028 - h, 0)
                if not (need > 1e-4).any(): break
                if A is None: A = vertex_mean(F, len(Y))
                for _ in range(3): need = np.maximum(need, A @ need * .9)
                Y = Y + cn * need[:, None]
        Y = untangle(Y, F) if collide else Y
        if tear is not None:                                                # rags: cut, then round off the steps of the cut
            old = np.zeros(len(Y), bool); old[boundary(tris(F))] = True; k = ~tear(Y, at)[F].any(1); F, wF, lab, isl = F[k], wF[k], lab[k], isl[k]
            for lp, cl in loops(boundary(tris(F))):
                if len(lp) < 12: continue
                q = Y[lp]; f = fair(q, 5, cl, .6); m = ~old[lp]; Y[lp[m]] = f[m]
        W = np.clip(W, 0, None); W /= W.sum(1, keepdims=True); W = self.bond(Y, W, F, bond) if bond and seconds > 0 and self.layers else W; d = Drape(); d.Y, d.F, d.T, d.W, d.at, d.reg, d.lab = Y, F, tris(F), W, at, reg, lab; d.N = normals(Y, d.T); d._loops = [l for l in loops(boundary(d.T)) if len(l[0]) > 8]; d.surf = Surf(Y, d.T, W, d.N); d.surf.P = d.Y
        if layer: self.wear(d.surf)
        self.items.append(dict(kind="cloth", d=d, wF=wF, wv=wv, uvm=uvm, isl=isl, reg=reg, tri=int(tri * self.detail), rim=rim, quilt=quilt, creases=creases, pucker=pucker, unseen=unseen)); return d

    def no_arms(self, W, to="hips"):
        """Things at the waist must not follow a sleeve that happens to hang beside them."""
        W = np.array(W, float); W[..., self.armb] = 0; s = W.sum(-1, keepdims=True); W[..., INDEX[to]] += np.where(s[..., 0] < .3, 1., 0.); return W / W.sum(-1, keepdims=True)

    def bond(self, Y, W, F, how, near=.012, far=.045):
        """Cloth lying on cloth moves with it: take over the skin weights of the layer below, fading out where the cloth hangs free.
        how: "top" only above the hips (coats, waistcoats), "all" everywhere (aprons, tabards, shawls)."""
        S = join(self.layers); its = 14 if isinstance(how, tuple) else 4; how, near, far = how if isinstance(how, tuple) else (how, near, far); p, t, bc = S.closest(Y); k = smooth(far, near, np.linalg.norm(Y - p, axis=1)); Wu = S.at(t, bc, S.W); arm = lambda w: w[:, self.armb].sum(1)
        if how != "arms": k = k * smooth(.35, .15, np.abs(arm(W) - arm(Wu)))
        if how == "top": hy = self.J[INDEX["hips"]][1]; k = k * smooth(hy + .02, hy + .12, Y[:, 1])
        if not (k > 0).any(): return W
        W = W + (Wu - W) * k[:, None]; A = vertex_mean(F, len(Y)); m = smooth(0, .2, k)[:, None]
        for _ in range(its): W = W + (A @ W - W) * .7 * m
        W = np.clip(W, 0, None); return W / W.sum(1, keepdims=True)

    def tuck(self, S, gap=.0035, reach=.035, edge=.012, cloth_only=False):
        """Whatever is worn below may not show through: pull it back under the new layer, away from its edges."""
        eb = cKDTree(S.P[np.unique(boundary(S.T))]) if len(boundary(S.T)) else None; lo, hi = S.P.min(0) - .02, S.P.max(0) + .02
        for it in self.items:
            X = it["d"].Y if it["kind"] == "cloth" else it["X"]
            if X is S.P or it.get("stiff") or (cloth_only and it["kind"] != "cloth"): continue
            m = np.where(((X > lo) & (X < hi)).all(1))[0]
            if not len(m): continue
            p, t, bc = S.closest(X[m]); n = unit(S.at(t, bc, S.N)); h = ((X[m] - p) * n).sum(1); far = np.linalg.norm(X[m] - p, axis=1); ok = (h > -gap) & (far < reach)
            if eb is not None: ok &= eb.query(p)[0] > edge
            if S.W is not None: aw = S.at(t, bc, S.W)[:, self.armb].sum(1); iw = (it["d"].W if it["kind"] == "cloth" else it["W"]); iw = iw[m][:, self.armb].sum(1) if len(iw) == len(X) else aw; ok &= np.abs(aw - iw) < .6          # a skirt does not swallow a hanging sleeve
            q = (p - n * gap)[ok]
            if len(q): bp, bt, bb = self.body.closest(q); bn = unit(self.body.at(bt, bb, self.body.N)); bh = ((q - bp) * bn).sum(1); q += bn * np.clip(.0015 - bh, 0, .02)[:, None] * (np.linalg.norm(q - bp, axis=1) < .03)[:, None]
            if not len(q): continue
            if it["kind"] == "cloth":
                dsp = np.zeros_like(X); mv = np.zeros(len(X), bool); mv[m[ok]] = True; dsp[m[ok]] = q - X[m[ok]]; A = it.setdefault("A", None); A = it["A"] = vertex_mean(it["d"].F, len(X)) if A is None else A
                for _ in range(4): dsp = np.where(mv[:, None], dsp, .92 * (A @ dsp))
                X += dsp; it["d"].N = normals(X, it["d"].T); it["d"].surf.P[:] = X; it["d"].surf.N[:] = it["d"].N
            else: X[m[ok]] = q

    def pattern(self, R, F, lab, at):
        n = len(R); wF = np.zeros_like(F); wv, uv, isl = [], [], np.zeros(len(F), int); k = 0; ni = 0
        for l in np.unique(lab):
            fi = np.where(lab == l)[0]; f = F[fi]; nf = len(f); nx = np.roll(f, -1, 1); nx[f[:, 2] == f[:, 3], 2] = f[f[:, 2] == f[:, 3], 0]; e = np.sort(np.stack([f, nx], 2).reshape(-1, 2), 1); own = np.repeat(np.arange(nf), 4); g_ = e[:, 0] != e[:, 1]; e, own = e[g_], own[g_]; key = e[:, 0].astype(np.int64) * n + e[:, 1]; o = np.argsort(key, kind="stable"); same = np.where(key[o][1:] == key[o][:-1])[0]
            _, c = sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(same)), (own[o[same]], own[o[same + 1]])), (nf, nf)), False)        # joined along edges, not at a single point
            for cc in np.unique(c):
                m = c == cc; g = f[m]; ids = np.unique(g); r = np.full(n, -1); r[ids] = np.arange(len(ids)); T = tris(r[g]); P = R[ids]
                # along the limb for sleeves and legs, straight up elsewhere
                a = at["arm"][ids]; onarm = (a > .02) & (np.abs(at["C"][ids, 0]) > .17); u = np.tile(Y_, (len(ids), 1))
                if onarm.mean() > .5: s = "L" if at["C"][ids, 0].mean() > 0 else "R"; u = np.where(a[:, None] < 1, self.p.J[INDEX[f"upper_arm_{s}"]] - self.p.J[INDEX[f"forearm_{s}"]], self.p.J[INDEX[f"forearm_{s}"]] - self.p.J[INDEX[f"hand_{s}"]])
                uv.append(unwrap(P, T, u)); wF[fi[m]] = r[g] + k; wv.append(ids); isl[fi[m]] = ni; k += len(ids); ni += 1
        return wF, np.concatenate(wv), np.concatenate(uv), isl

    def extend(self, X0, R, W, F, lab, at, length, flare=.35, rows=None, near=None, fullness=1.0, follow=.75, gores=None, start=.0, vent=None, below=None, limb=None, spread=None, shin=.35, gather=None):
        """Grows a skirt down from the lowest boundary curve. flare = metres outward per metre down (number or
        function of the angle, 0 front .. pi back); fullness widens the cloth without widening its start shape."""
        T = tris(F); L = [l for l in loops(boundary(T)) if len(l[0]) > 6 and np.abs(at["C"][l[0], 0]).max() < .30]; cy = at["C"][:, 1] - (0 if below is None else below(at["C"]))
        lp, closed = min(L, key=lambda l: cy[l[0]].min()) if near is None else min(L, key=lambda l: np.linalg.norm(at["C"][l[0]].mean(0) - near)); ok = cy[lp] < cy[lp].min() + .02
        if not ok.all():                                                    # an open garment: only the run along the bottom
            if closed: r0 = int(np.where(~ok)[0][0]); lp, ok = np.roll(lp, -r0), np.roll(ok, -r0)
            s = np.where(ok)[0]; lp = lp[s[0]:s[-1] + 1]; closed = False
        rows = rows or max(3, int(round(length / .016))); n0 = len(X0); k = len(lp); c = np.array([0, 0, self.p.J[INDEX["hips"]][2] - .004]); P = X0[lp]; Rp = R[lp]; rad = P - c; rad[:, 1] = 0; ang = np.arctan2(np.abs(rad[:, 0]), rad[:, 2]); rad = unit(rad)
        fl = flare(ang) if callable(flare) else np.full(k, flare); ln = length(ang) if callable(length) else np.full(k, float(length)); s = np.linspace(0, 1, rows + 1)[1:]; ln = ln + (P[:, 1] - np.median(P[:, 1]))
        out = lambda P0, f: np.concatenate([P0 + rad * (f * ln * t * (1 - .25 * t))[:, None] - Y_ * (ln * t * np.sqrt(np.clip(1 - (f * .8) ** 2, .1, 1)))[:, None] for t in s])
        X1 = out(P, fl); R1 = out(Rp, fl)
        if fullness != 1.: R1 = R1 * [fullness, 1, fullness]; R = R.copy(); R[lp] = R[lp] * [fullness, 1, fullness]
        dp = np.concatenate([ln * t for t in s]); W1 = self.skirt_weights(X1, np.tile(W[lp], (rows, 1)), dp, follow, shin)
        idx = np.concatenate([lp[None], n0 + np.arange(rows * k).reshape(rows, k)]); a = idx[:-1]; b = idx[1:]; cols = k if closed else k - 1; j = np.arange(cols); jn = (j + 1) % k
        Fn = np.stack([a[:, j], a[:, jn], b[:, jn], b[:, j]], -1).reshape(-1, 4)
        # keep the winding of the sheet
        nn = np.cross(X1[jn[0]] - X1[0], P[0] - X1[0]); 
        if (np.cross(P[jn[0]] - P[0], X1[0] - P[0]) @ rad[0]) < 0: Fn = Fn[:, ::-1]
        lab1 = np.zeros(len(Fn), int) + lab.max() * 2 + 2
        if gores: g = np.digitize(np.arctan2(P[j, 0], P[j, 2] - c[2]), np.sort(gores)); lab1 += np.tile(g, rows)
        C1 = np.tile(at["C"][lp], (rows, 1)); C1[:, 1] -= dp; at1 = dict(C=C1, arm=np.zeros(rows * k), leg=np.zeros(rows * k), depth=dp, pin=np.zeros(rows * k), goal=np.zeros(rows * k), grow=np.tile(at["grow"][lp], rows) * 0 + 1.0, gather=np.concatenate([(at["gather"][lp] if gather is None else np.full(k, float(gather))) * np.exp(-ln * t / .07) for t in s]), thick=np.tile(at["thick"][lp], rows) + .002)
        X, R, W, F, lab = np.concatenate([X0, X1]), np.concatenate([R, R1]), np.concatenate([W, W1]), np.concatenate([F, Fn]), np.concatenate([lab, lab1]); at = {q: np.concatenate([at[q], at1[q]]) for q in at}
        for v in vent or []:                                                # open the cloth along a column, from some depth to the hem
            va, vd = v; cj = int(np.argmin(np.abs(np.arctan2(P[:, 0], P[:, 2] - c[2]) - va))); r0 = int(np.ceil(vd * rows)); old = idx[r0 + 1:, cj]; new = len(X) + np.arange(len(old)); mp = dict(zip(old, new)); jj = (cj if (Fn[0, 0] == a[0, 0]) else cj); fs = len(F) - len(Fn) + np.arange(len(Fn)); colid = np.tile(j, rows); rr = fs[colid == cj]
            sub = F[rr]; F[rr] = np.vectorize(lambda q: mp.get(q, q))(sub); X, R, W = np.concatenate([X, X[old]]), np.concatenate([R, R[old]]), np.concatenate([W, W[old]]); at = {q: np.concatenate([at[q], at[q][old]]) for q in at}
        return X, R, W, F, lab, at

    # ---- made-up parts
    def slab(self, P, reg, W, N_=None, th=.003, closed=False, back=False, seam=True, stitch=True, wear=.25, smoothn=None, dirt=0., flat=False, flip=False, rim_reg=None, sense=None, edge=None):
        """A stiff piece from a grid of points (rows, cols, 3) with a rounded, visible edge."""
        r, c, _ = P.shape; idx = np.arange(r * c).reshape(r, c); j = np.arange(c if closed else c - 1); jn = (j + 1) % c; a, b = idx[:-1], idx[1:]
        F = np.stack([a[:, j], b[:, j], b[:, jn], a[:, jn]], -1).reshape(-1, 4); X = P.reshape(-1, 3); Tn = tris(F); n = normals(X, Tn)
        if sense is not None: # +1 when (next column) x (next row) points to the good side
            if sense > 0: F = F[:, ::-1]; Tn = tris(F); n = -n
        elif N_ is not None and (n * N_.reshape(-1, 3)).sum() < 0: F = F[:, ::-1]; Tn = tris(F); n = -n
        if flip: F = F[:, ::-1]; Tn = tris(F); n = -n
        du = np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0); u = np.concatenate([[0], np.cumsum(du)]); dv = np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1); v = np.concatenate([[0], np.cumsum(dv)])
        W = np.broadcast_to(W if W.ndim == 3 else W[None], (r, c, W.shape[-1])).reshape(r * c, -1)
        if closed: # seam column
            X = np.concatenate([X, P[:, 0]]); n = np.concatenate([n, n[idx[:, 0]]]); W = np.concatenate([W, W[idx[:, 0]]]); extra = r * c + np.arange(r); F = F.copy().reshape(r - 1, c, 4)
            f0, f1 = F[:, -1].copy(), None; m = {int(q): int(e) for q, e in zip(idx[:, 0], extra)}; F[:, -1] = np.vectorize(lambda q: m.get(int(q), q))(f0); F = F.reshape(-1, 4); L = np.linalg.norm(P[:, 0] - P[:, -1], axis=1).mean(); uu = np.concatenate([np.tile(u, r), np.full(r, u[-1] + L)]); vv = np.concatenate([np.repeat(v, c), v])
        else: uu, vv = np.tile(u, r), np.repeat(v, c)
        self.items.append(dict(kind="slab", X=X, n=n, F=F, W=W, uvm=np.stack([uu, vv], 1), reg=reg, th=th, wear=wear, dirt=dirt, flat=flat, back=back, rim_reg=rim_reg, edge=None if edge is None else self._rows(r, c, closed, edge))); return X, F

    @staticmethod
    def _rows(r, c, closed, which):
        m = np.zeros((r, c), bool); m[which] = True; m = m.ravel(); return np.concatenate([m, np.arange(r) == (r + which if which < 0 else which)]) if closed else m

    def flange(self, path, out, up, profile, reg, W, closed=True, clear=None, gap=.004, th=.0035, fairn=0, good="last", **kw):
        """Sweeps a profile of (out, up) pairs along a curve: collars, cuffs, bands. profile: (rows, 2) or (rows, cols, 2)."""
        pr = np.asarray(profile, float); pr = np.broadcast_to(pr[:, None], (len(pr), len(path), 2)) if pr.ndim == 2 else pr
        P = path[None] + out[None] * pr[..., :1] + up[None] * pr[..., 1:]
        if fairn: P = np.stack([fair(q, fairn, closed) for q in P])
        if clear is not None:
            surf, rowsel = clear if isinstance(clear, tuple) else (clear, slice(None)); Q = P[rowsel].reshape(-1, 3)
            for _ in range(2):
                c, t, b = surf.closest(Q); nn = unit(surf.at(t, b, surf.N)); h = ((Q - c) * nn).sum(1); m = (h < gap) & (h > -.06); Q = Q + nn * np.where(m, gap - h, 0)[:, None]
            P = P.copy(); P[rowsel] = Q.reshape(P[rowsel].shape)
        Q = P if good == "out" else P[:5] if good == "up" else P[3:6] if good == "mid" else P[-2:]; f = np.cross(Q[:-1, 1:] - Q[:-1, :-1], Q[1:, :-1] - Q[:-1, :-1]); sg = np.sign((f * (out[None, :-1] if good != "up" else (out[None, :-1] * .5 + Y_))).sum()); kw.setdefault('sense', sg); self.slab(P, reg, W, th=th, closed=closed, **kw); return P

    def patch(self, surf, centre, up, outline, reg, lift=.003, th=.003, n=(5, 7), bulge=0., W=None, tuck=False, **kw):
        """A flat shape laid onto a surface. outline(u in 0..1) -> (left, right) half widths, or (w, h) for a box; rows run downwards from centre."""
        c, nn, w = surf.snap(centre, 0); c, nn, w = c[0], nn[0], w[0]; up = unit(up - nn * (up @ nn)); side = np.cross(up, nn); r, k = n; W0, H = outline[:2]; sh = outline[2] if len(outline) > 2 else None
        v = np.linspace(0, 1, r); u = np.linspace(-1, 1, k); U, V = np.meshgrid(u, v)
        x = U * W0 / 2; y = -V * H
        if sh == "flap": y = y - (H * .28 * (1 - np.abs(U)) ** .8) * V                                          # pointed flap
        elif sh == "round": y = y * (1 - .30 * np.abs(U) ** 4 * V)
        elif callable(sh): x, y = sh(U, V, x, y)
        Q = c + side * x[..., None] + up * y[..., None]; P, nq, wq = surf.snap(Q.reshape(-1, 3) + nn * .004, lift); P = P.reshape(r, k, 3) + nq.reshape(r, k, 3) * (bulge * (1 - U ** 2) * np.sin(np.pi * np.clip(V, 0, 1)))[..., None]
        for _ in range(2): P[1:-1, 1:-1] = P[1:-1, 1:-1] * .5 + .125 * (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:])
        self.slab(P, reg, (np.broadcast_to(w if W is None else W, (r * k, len(w))) if kw.pop("rigid", False) or W is not None else wq).reshape(r, k, -1), N_=nq, th=th, **kw); return P, nq.reshape(r, k, 3)

    def dome(self, pos, n, reg, W, r=.009, h=.004, seg=8, rings=2, dish=0., wear=.3, up=None, sx=1.):
        """Buttons, studs and rivets."""
        seg = self.q(seg, 5)
        n = unit(np.asarray(n, float)); a = unit(np.cross(n, [.2, 1, .1])) if up is None else unit(np.cross(n, up)); b = np.cross(n, a); X, Nn = [pos + n * (h * (1 - dish))], [n]
        for i in range(1, rings + 1):
            t = i / rings; rr = r * np.sin(t * np.pi / 2) if not dish else r * t; hh = h * np.cos(t * np.pi / 2) if not dish else h * (1 - dish * (1 - np.clip(t * 1.6, 0, 1) ** 2)) * (1 if t < 1 else .0)
            for s in range(seg): an = 2 * np.pi * s / seg; d = a * np.cos(an) * sx + b * np.sin(an); X.append(pos + d * rr + n * hh); Nn.append(unit(d * (t ** 2 if not dish else (1. if t == 1 else -.25)) + n * (1 - t * .75)))
        T = [[0, 1 + s, 1 + (s + 1) % seg] for s in range(seg)]
        for i in range(rings - 1):
            for s in range(seg): p, q, u, v = 1 + i * seg + s, 1 + i * seg + (s + 1) % seg, 1 + (i + 1) * seg + s, 1 + (i + 1) * seg + (s + 1) % seg; T += [[p, u, v], [p, v, q]]
        self.solid(np.array(X), np.array(T), reg, W, Nn=np.array(Nn), wear=wear)

    def solid(self, X, T, reg, W, Nn=None, wear=.3, dirt=0., uvm=None, crease=None):
        """Any closed little mesh. crease: split normals above this angle in degrees."""
        X, T = np.asarray(X, float), np.asarray(T, int)
        if crease is not None:
            fn = unit(np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]])); ar = np.linalg.norm(np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]), axis=1); inc = [[] for _ in X]
            for i, t in enumerate(T):
                for v in t: inc[v].append(i)
            ct = np.cos(np.radians(crease)); X2, N2, T2, key = [], [], np.zeros_like(T), {}; W_ = np.asarray(W); W2 = []
            for i, t in enumerate(T):
                for k, v in enumerate(t):
                    g = [j for j in inc[v] if fn[j] @ fn[i] > ct]; n = unit((fn[g] * ar[g][:, None]).sum(0)); kk = (v, *np.round(n, 3))
                    if kk not in key: key[kk] = len(X2); X2.append(X[v]); N2.append(n); W2.append(W_ if W_.ndim == 1 else W_[v])
                    T2[i, k] = key[kk]
            X, T, Nn, W = np.array(X2), T2, np.array(N2), np.array(W2)
        fn = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); vn = Nn if Nn is not None else normals(X, T)
        if (fn * vn[T].mean(1)).sum() < 0: T = T[:, ::-1]
        if Nn is None: Nn = normals(X, T)
        a = np.abs(Nn); k = np.argmax(a, 1); uv = np.where((k == 0)[:, None], X[:, [2, 1]], np.where((k == 1)[:, None], X[:, [0, 2]], X[:, [0, 1]])) * [1, -1] if uvm is None else uvm
        self.items.append(dict(kind="solid", X=X, n=Nn, T=T, W=np.broadcast_to(W, (len(X), len(self.p.J))), uvm=uv, reg=reg, wear=wear, dirt=dirt))

    def tube(self, path, r, reg, W, seg=6, closed=False, flat=1., up=None, wear=.3, taper=None):
        """Cord, piping, chain links, buckle frames: a round (or flattened) bar along a path."""
        seg = self.q(seg, 4); P = np.asarray(path, float); n = len(P); t = unit(np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0)); ref = np.broadcast_to(np.asarray(up if up is not None else [.13, .98, .11], float), P.shape); a = unit(np.cross(t, ref)); b = np.cross(a, t); th = np.arange(seg) * 2 * np.pi / seg; rr = np.broadcast_to(r, n) * (1 if taper is None else np.asarray(taper))
        d = a[:, None] * np.cos(th)[None, :, None] * flat + b[:, None] * np.sin(th)[None, :, None]; X = (P[:, None] + d * rr[:, None, None]).reshape(-1, 3); Nn = unit((a[:, None] * np.cos(th)[None, :, None] / flat + b[:, None] * np.sin(th)[None, :, None])).reshape(-1, 3); T = []
        for i in range(n if closed else n - 1):
            for s in range(seg): p, q, u, v = i * seg + s, i * seg + (s + 1) % seg, ((i + 1) % n) * seg + s, ((i + 1) % n) * seg + (s + 1) % seg; T += [[p, q, v], [p, v, u]]
        T = np.array(T)
        if not closed: # flat ends
            for e, i in ((0, 0), (1, (n - 1) * seg)): T = np.concatenate([T, [[i, i + (k + 1 if e else k), i + (k if e else k + 1)] for k in range(1, seg - 1)]])
        W = np.asarray(W); W = np.repeat(W, seg, 0) if W.ndim == 2 and len(W) == n else W
        self.solid(X, T, reg, W, Nn=Nn, wear=wear)

    # ---- everything into one surface
    def finish(self, name, out_dir, size=1024):
        from PIL import Image
        from scipy.ndimage import distance_transform_edt as edt, gaussian_filter
        lows, over = [None] * len(self.items), []                                # from the outside in: what is covered is never built
        for i in range(len(self.items) - 1, -1, -1):
            it = self.items[i]
            if it["kind"] == "cloth":
                d = it["d"]; d.Y0 = d.Y; Yn = untangle(d.Y, d.F); d.Y = Yn; d.N = normals(d.Y, d.T); wv, uvm, wF = it["wv"], it["uvm"], it["wF"]; T = tris(wF); P, Nn = d.Y[wv], d.N[wv]; ti = it["isl"][tri_src(wF)]; vi = np.zeros(len(wv), int); vi[T.ravel()] = np.repeat(ti, 3); it["hT"], it["hi"], it["vi"] = T, ti, vi
                cov = self.covered(P, Nn, over, .030, .014, 5); at_ = {k: a[wv] for k, a in d.at.items()}; cov = cov if it["unseen"] is None else cov | it["unseen"](at_); ar = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1); vis = ~cov[T].all(1)
                if vis.any() and not vis.all():                             # small islands (armpits, folds) are not openings: joined along the cloth itself, across seams
                    tv = wv[T[vis]]; n_ = len(d.Y); _, c = sp.csgraph.connected_components(sp.csr_matrix((np.ones(3 * len(tv)), (tv.ravel(), np.roll(tv, 1, 1).ravel())), (n_, n_)), False); ca = np.bincount(c[tv[:, 0]], ar[vis] * .5, len(c)); drop_ = (ca < .0028) & (ca < .12 * ca.max()); iv = np.where(vis)[0][drop_[c[tv[:, 0]]]]
                    if len(iv): cov = cov.copy(); cov[T[iv].ravel()] = True; vis = ~cov[T].all(1)
                f = ar[vis].sum() / ar.sum(); t = reduce(P, Nn, T, min(it["tri"] / max(f, .12), 9000)) if f > 0 else T[:0]
                for tries in range(3):
                    if tries == 0: t0_ = len(t)
                    if f >= 1 or not len(t): break
                    c = cKDTree(P[::3]).query(np.concatenate([P[t].mean(1), P[t[:, [0, 1]]].mean(1), P[t[:, [1, 2]]].mean(1), P[t[:, [2, 0]]].mean(1)]))[1] * 3; t = t[~(cov[t].all(1) & cov[c].reshape(4, -1).all(0))]
                    if len(t) <= it["tri"] * 1.12: break
                    if tries < 2: t0_ = int(t0_ * max(.35, it["tri"] / len(t))); t = reduce(P, Nn, T, t0_)
                it["low"] = t
                L = dict(P=P, N=Nn, T=t, T0=t, W=d.W[wv], uvm=uvm, reg=it["reg"], isl=vi, high=it, at={k: a[wv] for k, a in d.at.items()})
            else:
                k = it["kind"] == "slab"; P, Nn, T = it["X"], it["n"], tris(it["F"]) if k else it["T"]; cov = self.covered(P, Nn, over, -.0005, -.0005, 1); L = dict(P=P, N=Nn, T=T[~cov[T].all(1)], T0=T, W=it["W"], uvm=it["uvm"], reg=it["reg"], isl=np.zeros(len(P), int) if k and not it["flat"] else None, high=None); L["slab" if k else "solid"] = it
            lows[i] = L
            if len(L["T"]) > 60 and np.linalg.norm(np.cross(P[L["T"][:, 1]] - P[L["T"][:, 0]], P[L["T"][:, 2]] - P[L["T"][:, 0]]), axis=1).sum() > .04: over.append((P, L["T"]))
        arm_ = lambda W: np.asarray(W)[:, self.armb].sum(1); out_ = []                                                                   # and nothing may show through the coarser surface above it
        for L in lows[::-1]:
            L["P0"] = L["P"]
            if not len(L["T"]): continue
            ids = np.unique(L["T"]); lo, hi = L["P"][ids].min(0) - .03, L["P"][ids].max(0) + .03; near_ = [q for q in out_ if ((q["P"][np.unique(q["T"])] > lo) & (q["P"][np.unique(q["T"])] < hi)).all(1).any()]; O = [(q["P"][q["T"]].reshape(-1, 3), q["T"]) for q in near_]
            if O and (L["high"] is not None or ("slab" in L and not L["slab"].get("stiff"))):
                X = np.concatenate([p for p, _ in O]); aX = np.concatenate([arm_(q["W"])[q["T"]].ravel() for q in near_]); X, i0_, inv = np.unique(np.round(X, 6), axis=0, return_index=True, return_inverse=True); aX = aX[i0_]; To = inv.reshape(-1, 3); To = To[(To[:, 0] != To[:, 1]) & (To[:, 1] != To[:, 2]) & (To[:, 0] != To[:, 2])]; S = Surf(X, To); be = boundary(To); eb = cKDTree(np.concatenate([X[be[:, 0]] * (1 - f) + X[be[:, 1]] * f for f in (0, .34, .67)])) if len(be) else None; Q = L["P"][ids]
                for _ in range(2):
                    p, t, bc = S.closest(Q); fn = unit(np.cross(X[To[t, 1]] - X[To[t, 0]], X[To[t, 2]] - X[To[t, 0]])); h = ((Q - p) * fn).sum(1); m = (h > -.0025) & (h < .022) & (np.linalg.norm(Q - p, axis=1) < .024)
                    if eb is not None: m &= eb.query(p)[0] > .009
                    m &= np.abs((aX[To[t]] * bc).sum(1) - arm_(L["W"])[ids]) < .5
                    Q[m] = (Q - fn * (h + .003)[:, None])[m]
                L["P"] = L["P"].copy(); L["P"][ids] = Q
                if L["high"] is not None:                                           # the other way round: dents above push out over what is below
                    Pi, Ti = L["P"], L["T"]; Si = Surf(Pi, Ti); u_, iv = np.unique(np.round(Pi[ids], 6), axis=0, return_inverse=True); rr = np.zeros(len(Pi), int); rr[ids] = iv.ravel(); bi = boundary(rr[Ti]); ei = cKDTree(u_[np.unique(bi)]) if len(bi) else None
                    for q in near_:
                        io = np.unique(q["T"]); Xo = q["P"][io]; p, t, bc = Si.closest(Xo); fn = unit(np.cross(Pi[Ti[t, 1]] - Pi[Ti[t, 0]], Pi[Ti[t, 2]] - Pi[Ti[t, 0]])); h = ((Xo - p) * fn).sum(1); m = (h < .002) & (h > -.02) & (np.linalg.norm(Xo - p, axis=1) < .022) & ((q["N"][io] * fn).sum(1) > .3)
                        if ei is not None: m &= ei.query(p)[0] > .004
                        m &= np.abs((arm_(L["W"])[Ti[t]] * bc).sum(1) - arm_(q["W"])[io]) < .5
                        if m.any(): q["P"] = q["P"].copy(); Xo[m] += (fn * (.0028 - h)[:, None])[m]; q["P"][io] = Xo
            if L["high"] is not None: out_.append(L)
        for L in lows:                                                               # a moved corner may not turn its triangle inside out
            if L["high"] is None or not len(L["T"]): continue
            turned = lambda P: (np.cross(P[L["T"][:, 1]] - P[L["T"][:, 0]], P[L["T"][:, 2]] - P[L["T"][:, 0]]) * L["N"][L["T"]].mean(1)).sum(1) < 0
            bad = turned(L["P"])
            if bad.any() and L["P"] is not L["P0"]: v = np.unique(L["T"][bad]); key = np.round(L["P0"], 6); L["P"] = L["P"].copy(); same = np.isin(np.unique(key, axis=0, return_inverse=True)[1].ravel(), np.unique(np.unique(key, axis=0, return_inverse=True)[1].ravel()[v])); L["P"][same] = L["P0"][same]; bad = turned(L["P"])
            L["T"] = np.where(bad[:, None], L["T"][:, ::-1], L["T"])
        lows = [L for L in lows if len(L["T"])]
        # pack the pattern pieces
        isl, own = [], []
        for i, L in enumerate(lows):
            if L["isl"] is None: continue
            for g in np.unique(L["isl"][L["T"]]): t = L["T"][L["isl"][L["T"][:, 0]] == g]; isl.append((L["uvm"], t)); own.append((i, g, L["uvm"][np.unique(t)].min(0)))
        pad = 5; f0 = np.array([[0, 0], [.012, 0], [.012, .012], [0, .012]]); isl.append((f0, np.array([[0, 1, 2], [0, 2, 3]]))); ppm, pos = pack(isl, size, pad); flat = (pos[-1] + .006 * ppm) / size; self.ppm = ppm
        for L in lows: L["uv"] = np.tile(flat, (len(L["P"]), 1)); L["uv2"] = L["uvm"] + self.rng.uniform(0, .5, 2)
        for (i, g, lo), p in zip(own, pos): L = lows[i]; m = L["isl"] == g; L["uv"][m] = ((L["uvm"][m] - lo) * ppm + p) / size
        # bake
        img = np.zeros((size, size, 4), np.float32); img[..., :2] = .5; img[..., 2:] = 1; cover = np.zeros((size, size), bool); solid = [self.cb[0]]
        for L in lows:
            solid.append(L["high"]["d"].Y if L["high"] else L["P"][np.unique(L["T"])])
            tr = L["P"][L["T"]]; ar = np.linalg.norm(np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0]), axis=1); k = np.repeat(np.arange(len(tr)), np.clip((ar / 6e-5).astype(int), 1, 60)); r = self.rng.dirichlet([1, 1, 1], len(k)); solid.append(np.einsum("ij,ijk->ik", r, tr[k]))
        sky = Sky(np.concatenate(solid))
        for L in lows: ids = np.unique(L["T"]); L["occ"] = np.ones(len(L["P"])); L["occ"][ids] = sky.open(L["P"][ids], L["N"][ids])
        for L in lows:
            if L["isl"] is None: continue
            iu = np.unique(L["isl"][L["T"]]); uvp = L["uv"] * size; ids = np.unique(L["T"]); full = np.concatenate([L["N"], tangents(L["P"], L["N"], L["uv"], L["T"]), L["occ"][:, None], L["uvm"]], 1)
            if L["high"] is not None:
                it = L["high"]; d = it["d"]; hk = np.isin(it["hi"], iu); hT, hi = it["hT"][hk], it["hi"][hk]; sel = np.unique(hT); hocc = np.ones(len(L["P"])); hocc[sel] = sky.open(L["P"][sel], L["N"][sel], step=2); at = L["at"]; elbow = np.exp(-((at["arm"] - 1) / .25) ** 2) * (np.abs(at["C"][:, 0]) > .2); knee = np.exp(-((at["leg"] - 1) / .2) ** 2) * (at["C"][:, 1] < .7)
                hfull = np.concatenate([L["N"], hocc[:, None], L["uvm"], at["gather"][:, None], (elbow + knee)[:, None]], 1)
            for g in iu:                                                     # one pattern piece at a time, in its own window
                Tl = L["T"][L["isl"][L["T"][:, 0]] == g]; q = uvp[np.unique(hT[hi == g] if L["high"] is not None else Tl)]; x0, y0 = np.maximum(np.floor(q.min(0)).astype(int) - 3, 0); x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int) + 4, size); sh = (y1 - y0, x1 - x0); uw = uvp - [x0, y0]
                lowA, lm = raster(uw, Tl, full, sh)
                if not lm.any(): continue
                if L["high"] is not None: hA, hm = raster(uw, hT[hi == g], hfull, sh)
                else: hA, hm = np.concatenate([lowA[..., :3], lowA[..., 7:8], lowA[..., 8:10], np.zeros((*sh, 2), np.float32)], -1), lm
                m = lm; hA = np.where(hm[..., None], hA, np.concatenate([lowA[..., :3], lowA[..., 7:8], hA[..., 4:]], -1)); w = np.sign(lowA[..., 6:7]); nh = unit(hA[..., :3])
                nn = unit(lowA[..., :3][m]); tt = unit(lowA[..., 3:6][m]); bt = np.cross(nn, tt) * w[m]; h = nh[m]; x, y, z = (h * tt).sum(1), (h * bt).sum(1), np.maximum((h * nn).sum(1), .15); l = np.sqrt(x * x + y * y + z * z); x, y = x / l, y / l
                dist = edt(np.pad(m | hm, 1))[1:-1, 1:-1] / ppm             # metres from the pattern edge
                hh = self.relief(L, hA[..., 4:6], hA[..., 6], hA[..., 7], dist, m, ppm); gy, gx = np.gradient(gaussian_filter(hh, .6)); gx, gy = gx * ppm, gy * ppm; edge = edt(np.pad(m, 1))[1:-1, 1:-1] < 1.5; gx[edge] = gy[edge] = 0
                x = x - gx[m]; y = y + gy[m]; o = np.zeros((*sh, 4), np.float32); cav = np.clip(hA[..., 3] / np.maximum(lowA[..., 7], .15), 0, 1.15) / 1.15
                o[m, 0], o[m, 1] = np.clip(x * .5 + .5, 0, 1), np.clip(y * .5 + .5, 0, 1); o[m, 2] = np.clip(cav[m] + (hh[m] - gaussian_filter(hh, 4)[m]) * 60, 0, 1); o[m, 3] = np.clip(dist[m] / .030, 0, .998); img[y0:y1, x0:x1][m] = o[m]; cover[y0:y1, x0:x1] |= m
        fx, fy = (flat * size).astype(int); fr = max(3, int(.004 * ppm)); img[fy - fr:fy + fr + 1, fx - fr:fx + fr + 1] = [.5, .5, 1 / 1.15, 1]; cover[fy - fr:fy + fr + 1, fx - fr:fx + fr + 1] = True
        a = img[..., 3].copy(); far = edt(~cover); img = dilate(img, cover); img[..., 3] = np.where(cover, a, np.where(far < 5, img[..., 3], 0))
        # collect the surface
        pos_, nrm_, uv_, uv2_, tan_, col_, W_, tri_ = [], [], [], [], [], [], [], []; k = 0; Ginv = lambda P, W: lbs(P, W, self.G, inverse=True)
        def push(P, Nn, uv, uv2, tan, occ, reg, dirt, wear, W, T):
            nonlocal k
            if not len(T): return
            ids = np.unique(T); r = np.full(len(P), -1); r[ids] = np.arange(len(ids)); f = lambda a: a[ids]
            pos_.append(f(P)); nrm_.append(f(Nn)); uv_.append(f(uv)); uv2_.append(f(uv2)); tan_.append(f(tan)); W_.append(f(W)); n = len(ids); col_.append(np.stack([f(occ), np.full(n, reg / 8), f(np.broadcast_to(dirt, len(P))), f(np.broadcast_to(wear, len(P)))], 1)); tri_.append(r[T] + k); k += n
        self.count = {}
        for L in lows:
            t0 = sum(len(t) for t in tri_); uv, T = L["uv"], L["T"]; tan = tangents(L["P"], L["N"], uv if L["isl"] is not None else L["uv2"], T); y = L["P"][:, 1]; dirt = smooth(.55, .05, y) * .55
            if L["high"] is not None:
                at = L["at"]; it = L["high"]; wear = np.exp(-((at["arm"] - 1) / .2) ** 2) * (np.abs(at["C"][:, 0]) > .2) * .35 + np.exp(-((at["leg"] - 1) / .16) ** 2) * (at["C"][:, 1] < .7) * .4
                dirt = np.clip(dirt + np.exp(-((at["leg"] - 1) / .16) ** 2) * (at["C"][:, 1] < .7) * .25, 0, 1); push(L["P"], L["N"], uv, L["uv2"], tan, L["occ"], L["reg"], dirt, wear, L["W"], T)
                if it["rim"] > 0: self._rim(push, L, flat, it["rim"], dirt)
            else:
                it = L.get("slab") or L["solid"]; push(L["P"], L["N"], uv, L["uv2"], tan, L["occ"], L["reg"], np.clip(dirt + it["dirt"], 0, 1), it["wear"], L["W"], T)
                if "slab" in L: self._edge(push, L, flat, it, dirt)
            self.count[len(self.count), [n for n, r in self.regions.items() if r[0] == L["reg"]][0]] = sum(len(t) for t in tri_) - t0
        P, Nn, W = np.concatenate(pos_), np.concatenate(nrm_), np.concatenate(W_); tan = np.concatenate(tan_)
        # sharpen the weights to four bones before going back, so the game gets exactly this shape in idle
        o = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, o, 1); w[w < .004] = 0; w /= w.sum(1, keepdims=True); W = np.zeros_like(W); np.put_along_axis(W, o, w, 1); M = np.einsum("ij,jkl->ikl", W, self.G)[:, :, :3]; Mi = np.linalg.inv(M)
        prim = dict(mat="Cloth", pos=Ginv(P, W), nrm=unit(np.einsum("ijk,ik->ij", Mi, Nn)), uv=np.concatenate(uv_), uv2=np.concatenate(uv2_), tan=np.concatenate([unit(np.einsum("ijk,ik->ij", Mi, tan[:, :3])), tan[:, 3:]], 1), col=np.concatenate(col_), tri=np.concatenate(tri_), W=W)
        self.idleP = P; os.makedirs(out_dir, exist_ok=True); fn = f"{name}_cloth.webp"; Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8), "RGBA").save(os.path.join(out_dir, fn), lossless=False, quality=93, alpha_quality=95, method=5, exact=True)
        self.tex = os.path.getsize(os.path.join(out_dir, fn)); return prim, fn

    def covered(self, P, Nn, over, back, tilt, step):
        """Which vertices lie so far under the layers in `over` that no view can reach them."""
        out = np.zeros(len(P), bool)
        if not over: return out
        k = np.cumsum([0] + [len(p) for p, _ in over]); lo, hi = P.min(0) - .1, P.max(0) + .1; X = np.concatenate([p for p, _ in over]); T = np.concatenate([t + o for (_, t), o in zip(over, k)]); T = T[((X[T] > lo) & (X[T] < hi)).all((1, 2))]
        if not len(T): return out
        ids = np.unique(np.arange(0, len(P), step)); n = Nn[ids]; a = unit(np.cross(n, [.3, .9, .2])); b = np.cross(n, a); cov = np.ones(len(ids), bool)
        for q, dr in enumerate((n, n + 1.1 * a, n - 1.1 * a, n + 1.1 * b, n - 1.1 * b)):
            m = np.where(cov)[0]; h, _ = _rays(P[ids][m] - n[m] * (back if q == 0 else tilt), unit(dr[m]), X, T, .105 if back > 0 and q == 0 else .075, True); cov[m] = h > 0
        if step == 1: out[ids] = cov; return out
        if cov.any() and not cov.all(): near_ = cKDTree(P[ids]).query(P[ids], k=9)[1]; cov = np.where(cov, cov[near_].mean(1) > .3, cov[near_].mean(1) > .65)      # no lone patches
        if cov.all(): out[:] = True; return out
        return cov[cKDTree(P[ids]).query(P)[1]] & (cKDTree(P[ids[~cov]]).query(P)[0] > .017)

    def relief(self, L, uvm, gather, bend, dist, m, ppm):
        """Fine height in metres on the pattern: puckered seams, turned hems, gathers, quilting, small creases."""
        h = np.zeros(m.shape, np.float32); it = L["high"]; q = uvm * 1.
        def waves(f, seed, s=1.):
            r = np.random.default_rng(seed); o = 0
            for a in range(5): k = r.normal(0, 1, 2); k = k / np.linalg.norm(k) * f * (1.0 + .5 * a); o = o + np.sin((q @ k) * 2 * np.pi + r.uniform(0, 6) + 1.7 * np.sin((q @ (k[::-1] * [.6, -.5])) * 2 * np.pi)) / (1 + .4 * a)
            return o / 2.4
        pk = it["pucker"] if it else .25
        h += pk * .0006 * np.exp(-dist / .007) * waves(58, 3) - pk * .0005 * np.exp(-(dist / .0018) ** 2)
        h += pk * .00035 * smooth(.0125, .0112, dist)                                                          # the turned hem is double
        if it:
            c = it["creases"]; w = waves(16, 5); h += c * .00035 * (1 - np.abs(w)) * (.35 + waves(4, 9) * .3 + bend * .8) + c * .0002 * waves(34, 11)
            if gather.max() > 0: g = np.sin(q[..., 0] * 2 * np.pi * 75 + 2.2 * np.sin(q[..., 0] * 57) + 1.3 * np.sin(q[..., 1] * 40 + q[..., 0] * 30)); h += gather * .0016 * g
            if it["quilt"]:
                kind, w_, dep = it["quilt"]; u, v = q[..., 0], q[..., 1]
                if kind == "channels": t = np.abs(np.mod(u / w_, 1) - .5) * 2
                else: t = np.maximum(np.abs(np.mod((u + v) / w_, 1) - .5), np.abs(np.mod((u - v) / w_, 1) - .5)) * 2
                h += dep * np.sqrt(np.clip(1 - t ** 2.6, 0, 1)) + dep * .10 * waves(45, 13) * t
        return np.where(m, h, 0)

    def _rim(self, push, L, flat, th, dirt):
        """Gives every open edge of a draped sheet its thickness and a turned-in hem."""
        T = L["T"]; ids = np.unique(T); P = L["P"]; key = np.round(L["P0"][ids], 6); _, inv = np.unique(key, axis=0, return_inverse=True); rep = np.full(len(P), -1); rep[ids] = inv.ravel(); w = rep[T]; first = np.zeros(inv.max() + 1, int); first[inv.ravel()[::-1]] = ids[::-1]
        e = boundary(w); orig = L["high"]["d"]; hb = orig.Y[np.unique(boundary(orig.T))]; tr = cKDTree(hb); on = tr.query(L["P0"][first[np.unique(e)]])[0]; okv = set(np.unique(e)[on < 1e-6]); e = np.array([x for x in e if x[0] in okv and x[1] in okv])
        if not len(e): return
        fe = {}; tw = w; c = P[first]
        for t in tw:
            for a in range(3): fe[(t[a], t[(a + 1) % 3])] = t[(a + 2) % 3]
        nv = {}; dv = {}
        Nn = L["N"][first]
        for a, b in e:
            o = c[fe[(a, b)]]; t = c[b] - c[a]; d = np.cross((Nn[a] + Nn[b]) / 2, t); d = d / (np.linalg.norm(d) + 1e-12) * np.linalg.norm(t)
            for v in (a, b): dv[v] = dv.get(v, 0) + d
        vs = np.array(sorted(dv)); r = {v: i for i, v in enumerate(vs)}; o = first[vs]; n = L["N"][o]; d = unit(np.array([dv[v] for v in vs])); X0 = P[o]; k = len(vs)
        r1 = X0 - n * th * .5 - d * th * .35; r2 = X0 - n * th + d * .001; r2 = r2 + d * .0035
        X = np.concatenate([X0, r1, r2]); NN = np.concatenate([unit(n * .8 - d * .6), -d, unit(-n - d * .4)]); E = np.array([[r[a], r[b]] for a, b in e]); T2 = []
        for q in range(2): a, b = E[:, 0] + q * k, E[:, 1] + q * k; T2 += [np.stack([a, a + k, b], 1), np.stack([b, a + k, b + k], 1)]
        T2 = np.concatenate(T2); f = np.cross(X[T2[:, 1]] - X[T2[:, 0]], X[T2[:, 2]] - X[T2[:, 0]]); 
        if (f * NN[T2].mean(1)).sum() < 0: T2 = T2[:, ::-1]
        t4 = lambda a: np.concatenate([a] * 3); uv2 = t4(L["uv2"][o]); uv2[k:] += np.repeat([[.002, .003], [.005, .008]], k, 0); tan = np.concatenate([unit(np.cross(NN, np.tile(d, (3, 1)))), np.ones((3 * k, 1))], 1)
        push(X, NN, np.tile(flat, (3 * k, 1)), uv2, tan, t4(L["occ"][o]) * np.repeat([1, .95, .6], k), L["reg"], t4(np.broadcast_to(dirt, len(P))[o]), np.repeat([.7, .8, .2], k), t4(L["W"][o]), T2)

    def _edge(self, push, L, flat, it, dirt):
        T = L["T"]; P, n = L["P"], L["N"]; key = np.round(P, 6); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); first = np.zeros(inv.max() + 1, int); first[inv[::-1]] = np.arange(len(P))[::-1]; e = boundary(inv[L.get("T0", T)]); live = np.zeros(inv.max() + 1, bool); live[inv[T]] = True; e = e[live[e].all(1)]; th = it["th"]
        if it["edge"] is not None: em = np.zeros(inv.max() + 1, bool); em[inv[it["edge"]]] = True; e = e[em[e].all(1)]
        T = L["T"]; c, Nn = P[first], n[first]; dv = {}
        for a, b in e:
            t = c[b] - c[a]; d = np.cross((Nn[a] + Nn[b]) / 2, t)
            for v in (a, b): dv[v] = dv.get(v, 0) + d
        if not len(e) or th < .0015: return
        vs = np.array(sorted(dv)); r = {v: i for i, v in enumerate(vs)}; n, d, X0 = Nn[vs], unit(np.array([dv[v] for v in vs])), c[vs]; k = len(vs); o = first[vs]
        X = np.concatenate([X0, X0 - n * th * .45 - d * th * .38, X0 - n * th * 1.02 - d * th * .05]); NN = np.concatenate([unit(n * .75 - d * .65), -d, unit(-n * .5 - d)]); E = np.array([[r[a], r[b]] for a, b in e]); T2 = []
        for q in range(2): a, b = E[:, 0] + q * k, E[:, 1] + q * k; T2 += [np.stack([a, a + k, b], 1), np.stack([b, a + k, b + k], 1)]
        T2 = np.concatenate(T2); f = np.cross(X[T2[:, 1]] - X[T2[:, 0]], X[T2[:, 2]] - X[T2[:, 0]])
        if (f * NN[T2].mean(1)).sum() < 0: T2 = T2[:, ::-1]
        t3 = lambda a: np.concatenate([a] * 3); uv2 = t3(L["uv2"][o]); uv2[k:] += np.repeat([[.002, .002], [.004, .004]], k, 0); tan = np.concatenate([unit(np.cross(NN, np.tile(d, (3, 1)) + 1e-3)), np.ones((3 * k, 1))], 1)
        push(X, NN, np.tile(flat, (3 * k, 1)), uv2, tan, t3(L["occ"][o]) * np.repeat([1, .9, .6], k), L["reg"] if it["rim_reg"] is None else it["rim_reg"], t3(np.broadcast_to(dirt, len(P))[o]), np.repeat([.7, .7, .3], k), t3(L["W"][o]), T2)

    def params(self):
        """Uniforms of cloth.gdshader for this outfit."""
        lin = lambda h: [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; ROUGH = dict(linen=.9, twill=.95, leather=.62, damask=.75, homespun=.98, knit=.95, steel=.42, fur=.98, mail=.5); col, sec, cl, sf = [], [], [], []
        for nm, (i, d) in sorted(self.regions.items(), key=lambda x: x[1][0]):
            f = FABRICS.index(d["fabric"]); col.append(lin(d["colour"]) + [d["vary"]]); sec.append(lin(d["second"]) + [1.]); cl.append([f, 1 / (TILE[f] * d["scale"]), d["depth"], d["stitch"]]); sf.append([ROUGH[d["fabric"]] if d["rough"] is None else d["rough"], d["metal"], d["sheen"], d["wear"]])
        while len(col) < 8: col.append([.5, .5, .5, 0]); sec.append([.5, .5, .5, 1]); cl.append([0, 20, .5, 0]); sf.append([.9, 0, 0, 0])
        r = lambda a: [[round(float(x), 4) for x in v] for v in a]; return dict(region_colour=r(col), region_second=r(sec), region_cloth=r(cl), region_surf=r(sf), lining=[round(x, 4) for x in lin(getattr(self, "lining", "#4d3a2b"))] + [1.], **self.palette.get("shader", {}))

    def hidden(self):
        """Body vertices under cloth, two rings in from any opening."""
        S = [it for it in self.items]; P, T, k = [], [], 0
        for it in S:
            if it["kind"] == "cloth": x, t = it["d"].Y[it["wv"]], it["low"]
            elif it["kind"] == "slab": x, t = it["X"], tris(it["F"])
            else: continue
            P.append(x); T.append(t + k); k += len(x)
        srf = Surf(np.concatenate(P), np.concatenate(T)); n = self.bn; t0, _ = srf.ray(self.bv - n * .02, n, far=.18); hid = t0 > 0
        q = self.p.q[self.p.g == "body"]
        E = np.concatenate([q[:, [k, (k + 1) % 4]] for k in range(4)]); E = E[~hid[E].any(1)]; _, c = sp.csgraph.connected_components(sp.csr_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (13380, 13380)), False); size_ = np.bincount(c)[c]     # islands of skin inside the clothes (armpits) are not openings
        hid |= size_ < 260
        for it in range(2): m = hid[q].all(1); vis = np.zeros(13380, bool); vis[q[~m]] = True; hid = hid & ~vis
        W = self.p.W[:13380]; hid[W[:, INDEX["head"]] > .6] = False; hid[W[:, [INDEX[n] for n in getattr(self, "hide_bones", [])]].sum(1) > .5] = True; out = np.zeros(N, bool); out[:13380] = hid; return out
