"""Builds one person: morph, skin meshes, eyes, mouth, brows, lashes, then
whatever hair and clothes the caller hangs on, and writes the GLB."""
import numpy as np
from mh import base, morph, Proxy, N, cube
from rig import B, NAMES, INDEX, PARENT, joints, rest, weights
from skin import layout
from parts import SHAPES, shape_delta, vnormals, split, eyeball, teeth
from glb import Glb


class Person:
    def __init__(self, macro, details=None, shapes=tuple(SHAPES), height=None):
        self.v = morph(macro, details)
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

    def add(self, mesh, prim): self.meshes.setdefault(mesh, []).append(prim)

    def shaped(self, prim, ids=None, proxy=None):
        """Attach morph offsets to a prim made of body vertices or a proxy."""
        prim["morph"] = {s: (d[ids] if proxy is None else proxy.carry(d)[ids]) for s, d in self.sd.items()}
        return prim

    def skin(self, keep, colour=None):
        """keep: bool per body vertex; faces with all corners kept are exported."""
        uv, reg = layout(); body = np.isin(reg, ["head", "hand", "foot", "body", "mouth"])
        f = body & keep[self.q].all(1)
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
            g.mesh(m, prims, self.shapes if m == "Face" else ()); tris += sum(len(p["tri"]) for p in prims)
        g.save(path); return tris
