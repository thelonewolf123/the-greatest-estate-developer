"""Builds one person: morph, skin meshes, eyes, mouth, brows, lashes, then
whatever hair and clothes the caller hangs on, and writes the GLB."""
import numpy as np
from mh import base, morph, Proxy, N, cube
from rig import B, NAMES, INDEX, PARENT, joints, rest, weights
from skin import layout
BEARD = ("Open", "Smile")                 # a beard rides on the jaw and the mouth's corners; the brows are nothing to it
from parts import SHAPES, shape_delta, vnormals, split, eyeball, teeth
from glb import Glb


def merged(prims):
    """One surface per material: each one is a draw call."""
    out = {}
    for p in prims: out.setdefault((p["mat"], tuple(sorted(k for k in p if k not in ("mat", "morph", "morphn")))), []).append(p)
    r = []
    for (mat, keys), l in out.items():
        if len(l) == 1: r.append(l[0]); continue
        n = np.cumsum([0] + [len(p["pos"]) for p in l]); m = dict(mat=mat); m.update({k: np.concatenate([p[k] for p in l]) for k in keys if k != "tri"}); m["tri"] = np.concatenate([p["tri"] + a for p, a in zip(l, n)])
        for k in ("morph", "morphn"):
            names = {s for p in l for s in p.get(k, {})}
            if names: m[k] = {s: np.concatenate([p.get(k, {}).get(s, np.zeros_like(p["pos"])) for p in l]) for s in names}
        r.append(m)
    return r


class Person:
    def __init__(self, macro, details=None, shapes=tuple(SHAPES), height=None, head=1.):
        self.v = morph(macro, details)
        if head != 1.:                                  # a bigger or smaller head, growing out of the neck
            w = weights()[:, INDEX["head"]].copy(); _, _, q0, _, g0 = base()
            for k in ("eye", "teeth", "tongue", "eyelashes"): w[np.unique(q0[np.char.find(g0.astype(str), k) >= 0])] = 1
            for nm in ("l-eye", "r-eye"): i = [k for k in np.unique(q0[g0 == f"joint-{nm}"])] if (g0 == f"joint-{nm}").any() else []; w[i] = 1
            c = cube(self.v, "neck") if (g0 == "joint-neck").any() else self.v[:13380].mean(0); c = np.array([0, c[1] + .02, c[2]]); self.v = c + (self.v - c) * (1 + (head - 1) * w)[:, None]
        if height: self.v *= height / self.v[:13380, 1].max()
        self.J, self.R, self.W = joints(self.v), rest(), weights()
        self.shapes = tuple(shapes)
        k = self.v[:13380, 1].max() / 1.7
        self.sd = {s: shape_delta(s, self.v) * k for s in self.shapes}
        self._lids()
        self.meshes = {}                                # mesh name -> [prims]
        _, _, self.q, _, self.g = base()
        self.n = vnormals(self.v, self.q[self.g == "body"])
        self.eye_r = {}

    def _lids(self):
        """Keep the closing lids in front of the eyeball."""
        for s, m in (("L", "l"), ("R", "r")):
            _, _, q, _, g = base(); e = np.unique(q[g == f"helper-{m}-eye"]); c = self.v[e].mean(0); r = np.linalg.norm(self.v[e] - c, axis=1).max()
            for name in ("Blink", "Squint"):
                if name not in self.sd: continue
                d = self.sd[name]; i = np.where(np.linalg.norm(d[:13380], axis=1) > 1e-4)[0]
                p = self.v[i] + d[i]; o = p - c; l = np.linalg.norm(o, axis=1); m2 = (l < r * 1.06) & (np.sign(p[:, 0]) == np.sign(c[0]))
                d[i[m2]] += (o / l[:, None] * (r * 1.06 - l)[:, None])[m2]

    def occ(self, cover=()):
        """How much sky each body vertex sees past the brow, nose, chin, hair and clothes, 0..1. cover: (points, triangles, solidity)."""
        from garments_geo import Surf
        q = self.q[self.g == "body"]; T = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); n = self.n[:13380]; o = self.v[:13380] + n * .0016
        k = 72; i = np.arange(k) + .5; ph = np.arccos(1 - i / k); th = np.pi * (1 + 5 ** .5) * i; d = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)
        a = np.where(np.abs(n[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]]); t = np.cross(n, a); t /= np.linalg.norm(t, axis=1, keepdims=True); b = np.cross(n, t); body = Surf(self.v[:13380], T); more = [(Surf(P, F), s) for P, F, s in cover]; got = np.zeros(13380); full = np.zeros(13380)
        for z in d:
            w = t * z[0] + b * z[1] + n * z[2]; f = z[2] * (.30 + .70 * np.clip(.5 + .75 * w[:, 1], 0, 1)); h, _ = body.ray(o, w, far=.30); see = np.where(h > 0, np.clip(h / .30, 0, 1) ** 1.5 * .6, 1.)
            for S, s in more: h, _ = S.ray(o, w, far=.22); see = np.minimum(see, np.where(h > .002, 1 - s, 1.))
            got += f * see; full += f
        out = np.ones(N); out[:13380] = got / full; g = out[:13380].copy()                                             # a little smoothing over neighbours, light bleeds
        e = np.concatenate([q[:, [j, (j + 1) % 4]] for j in range(4)]); s = np.zeros(13380); c = np.zeros(13380); np.add.at(s, e[:, 0], g[e[:, 1]]); np.add.at(s, e[:, 1], g[e[:, 0]]); np.add.at(c, e.ravel(), 1); out[:13380] = .6 * g + .4 * s / np.maximum(c, 1); return out

    def add(self, mesh, prim): self.meshes.setdefault(mesh, []).append(prim)

    def shaped(self, prim, ids=None, proxy=None):
        """Attach morph offsets to a prim made of body vertices or a proxy."""
        prim["morph"] = {s: (d[ids] if proxy is None else proxy.carry(d)[ids]) for s, d in self.sd.items()}
        return prim

    def skin(self, keep, colour=None, only=None):
        """keep: bool per body vertex; faces with all corners kept are exported."""
        uv, reg = layout(); body = np.isin(reg, ["head", "hand", "foot", "body", "mouth"])
        f = body & keep[self.q].all(1)
        if only is not None: f &= only
        moves = np.zeros(N, bool)
        for d in self.sd.values(): moves |= np.linalg.norm(d, axis=1) > 2e-4
        face = f & moves[self.q].any(1)
        col = np.ones((N, 4)) if colour is None else colour
        qb = self.q[self.g == "body"]
        for name, m in (("Face", face), ("Body", f & ~face)):
            if not m.any(): continue
            ids, u, t = split(self.q[m], uv[m])
            p = dict(mat="Skin", pos=self.v[ids], nrm=self.n[ids], uv=u, tri=t, W=self.W[ids], col=col[ids])
            if name == "Face":
                self.shaped(p, ids); p["morphn"] = {s: vnormals(self.v + d, qb)[ids] - self.n[ids] for s, d in self.sd.items()}
            self.add(name, p)

    def eyes(self):
        for s, m in (("L", "l"), ("R", "r")):
            e = np.unique(self.q[self.g == f"helper-{m}-eye"]); c = self.v[e].mean(0); r = np.linalg.norm(self.v[e] - c, axis=1).max() * .985
            self.J[INDEX[f"eye_{s}"]] = c; self.eye_r[s] = r
            P, Nn, U, T, W = eyeball(c, r, s); self.add("Eyes", dict(mat="Eye", pos=P, nrm=Nn, uv=U, tri=T, W=W))

    def mouth(self):
        open_ = self.sd.get("Open")
        for w in ("upper", "lower"):
            ids, uv, t = teeth(self.v, w); uv = uv * [1, .5] + [0, 0 if w == "upper" else .5]
            f = self.q[self.g == f"helper-{w}-teeth"]; n = vnormals(self.v, f)[ids]
            p = dict(mat="Mouth", pos=self.v[ids], nrm=n, uv=uv, tri=t, W=np.tile(np.eye(len(NAMES))[INDEX["head"]], (len(ids), 1)))
            self.shaped(p, ids); self.add("Face", p)

    def cards(self, folder, name, mat, lift=0., mesh="Face", col=None):
        """A CC0 brow, lash or hair proxy as alpha cards."""
        px = Proxy(folder, name); P = px.fit(self.v); q, quv = px.quads, px.uv[px.quv] * [1, -1] + [0, 1]
        ids, u, t = split(q, quv); n = vnormals(P, q)
        P = P + n * lift
        W = px.weights(self.W)[ids]
        p = dict(mat=mat, pos=P[ids], nrm=n[ids], uv=u, tri=t, W=W)
        if col is not None: p["col"] = np.tile(col, (len(ids), 1))
        if mesh == "Face": self.shaped(p, ids, px)
        self.add(mesh, p); return P, q

    def save(self, path, name):
        g = Glb(name); g.skeleton(NAMES, PARENT, self.J, self.R); tris = 0
        for m, prims in self.meshes.items():
            prims = merged(prims)
            g.mesh(m, prims, self.shapes if m == "Face" else BEARD if m == "Beard" else ()); tris += sum(len(p["tri"]) for p in prims)
        g.save(path); return tris
