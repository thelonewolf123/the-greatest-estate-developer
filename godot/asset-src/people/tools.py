"""Things people hold: Lloyd's all-steel shovel, a knight's sword and scabbard.
Writes assets/people/tools.glb, dressed by cloth.gdshader (regions below).
  Shovel  fist of the right hand at the origin, shaft and blade up +Y, hollow of the blade towards +Z
  Sword   fist at the origin, blade along +Z, edges up and down
  Scabbard  mouth at the origin, hanging down -Y"""
import os, json
import numpy as np
from glb import Glb
from fabrics import TILE

STEEL, DARK, HIDE, BRASS, WOOD, STRAW, WATER = range(7)
F = dict(steel=5, leather=6)


def norm(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


class Shape:
    def __init__(self): self.P, self.N, self.U, self.C, self.T, self.n = [], [], [], [], [], 0

    def grid(self, P, region, occ=1., dirt=0., wear=.2, flip=False, closed=False):
        """A sheet of points (a, b, 3); seams are split so that normals stay smooth across `closed` b."""
        a, b, _ = P.shape; du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1)
        if closed: dv[:, 0] = dv[:, -1] = (P[:, 1] - P[:, -2]) / 2
        n = norm(np.cross(du, dv)); n = -n if flip else n
        u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, b // 2], axis=0), axis=1))]; v = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[a // 2], axis=0), axis=1))]
        uv = np.stack(np.meshgrid(u, v, indexing="ij"), -1); i = np.arange(a * b).reshape(a, b); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); t = t[:, ::-1] if flip else t
        c = np.zeros((a, b, 4)); c[..., 0] = occ; c[..., 1] = region / 8; c[..., 2] = dirt; c[..., 3] = wear
        self.P.append(P.reshape(-1, 3)); self.N.append(n.reshape(-1, 3)); self.U.append(uv.reshape(-1, 2)); self.C.append(c.reshape(-1, 4)); self.T.append(t + self.n); self.n += a * b

    def tube(self, path, radius, region, seg=12, flat=(1., 1.), **k):
        """path (n,3), radius (n,): a round bar. flat squashes it along its two cross directions."""
        path = np.asarray(path, float); r = np.broadcast_to(np.asarray(radius, float), len(path)); t = norm(np.gradient(path, axis=0)); up = np.array([0, 0, 1.]) if abs(t[0, 2]) < .8 else np.array([0, 1., 0]); x = norm(np.cross(up, t)); y = np.cross(t, x)
        a = np.linspace(0, 2 * np.pi, seg + 1); P = path[:, None] + r[:, None, None] * (x[:, None] * np.cos(a)[None, :, None] * flat[0] + y[:, None] * np.sin(a)[None, :, None] * flat[1]); self.grid(P, region, flip=True, closed=True, **k)

    def prim(self): return dict(mat="Tool", pos=np.concatenate(self.P), nrm=np.concatenate(self.N), uv=np.concatenate(self.U), uv2=np.concatenate(self.U), col=np.concatenate(self.C), tri=np.concatenate(self.T))


def line(a, b, n): return np.linspace(a, b, n)


def shovel():
    s = Shape(); Y = lambda y: np.stack([0 * y, y, 0 * y], 1)
    y = np.r_[-.115, -.113, -.105, -.09, -.078, -.072, -.05, line(.0, .84, 10), .87, .875, .885, .89, .95, 1.03, 1.035]
    r = np.r_[.004, .014, .0195, .0195, .014, .0128, .0130, np.full(10, .0132), .0136, .0175, .0180, .0172, .0185, .0215, .0190]; s.tube(Y(y), r, STEEL, 14, wear=.35)
    for a, b in ((-.068, .075), (.50, .69)):                                            # leather cord wound round the two grips
        n = 60; t = np.linspace(a, b, n); s.tube(Y(t), .0142 + .0012 * np.abs(np.sin(t * np.pi / .0085)), HIDE, 12, wear=.5, dirt=.3)
    # the blade: dished across, curling forward to a blunt point, with rolled treads on the shoulders
    v = np.r_[0, .02, np.linspace(.06, 1, 15)]; u = np.linspace(-1, 1, 19); half = np.interp(v, [0, .02, .10, .35, .62, .82, .93, 1], [.030, .098, .112, .115, .107, .082, .050, .010]); L = .315; y0 = .985
    yy = y0 + v * L; X = half[:, None] * u[None]; dish = .034 * (X / .115) ** 2 * np.interp(v, [0, .2, .8, 1], [1., 1., .75, .5])[:, None]; bow = .030 * v ** 2 - .012 * np.sin(np.pi * v); rib = -.008 * np.exp(-(X / .016) ** 2) * np.clip(1 - v / .55, 0, 1)[:, None]
    P = np.stack([X, np.repeat(yy[:, None], 19, 1), dish + bow[:, None] + rib - .004], -1); n = norm(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    occ = np.clip(.75 + .25 * np.abs(u)[None] + 0 * P[..., 0], 0, 1); dirt = np.repeat((np.interp(v, [0, .35, .8, 1], [.05, .25, .75, .45]))[:, None], 19, 1); wear = np.clip(np.interp(v, [0, .7, 1], [.2, .3, 1.])[:, None] + .7 * np.abs(u[None]) ** 8, 0, 1)
    s.grid(P - n * .0016, STEEL, occ=occ, dirt=dirt, wear=wear); s.grid(P + n * .0016, STEEL, occ=occ * .95, dirt=dirt * .7, wear=wear, flip=True)
    for sg in (-1, 1):                                                                 # treads
        t = np.linspace(.030, .100, 6); s.tube(np.stack([sg * t, y0 + .004 + .016 * ((t - .03) / .07), .028 * (t / .115) ** 2 - .004], 1), .0052, STEEL, 8, wear=.9)
    for yy_ in (.915, .985):                                                            # rivets through the socket
        a = np.linspace(0, np.pi / 2, 5); s.tube(np.stack([0 * a, 0 * a + yy_, .0165 + .0045 * np.sin(a)], 1), .0058 * np.cos(a) + 1e-4, DARK, 8, wear=.8)
    return s


def sword(length=.86):
    s = Shape(); z = np.r_[np.linspace(.075, .075 + length * .86, 12), .075 + length * .95, .075 + length]; w = np.interp(z, [.075, .075 + length * .86, .075 + length * .95, .075 + length], [.0250, .0170, .0110, .0008])
    prof = np.array([[1, 0], [.62, .55], [.34, .80], [.17, .42], [-.17, .42], [-.34, .80], [-.62, .55], [-1, 0], [-.62, -.55], [-.34, -.80], [-.17, -.42], [.17, -.42], [.34, -.80], [.62, -.55], [1, 0]])
    th = np.interp(z, [.075, .075 + length], [.0034, .0018]); full = np.clip((.075 + length * .62 - z) / .05, 0, 1)
    P = np.zeros((len(z), 15, 3)); q = np.where(np.isin(np.arange(15), [3, 4, 10, 11])[None], np.sign(prof[None, :, 1]) * (.42 * full[:, None] + 1. * (1 - full[:, None])), prof[None, :, 1]); P[..., 1] = w[:, None] * prof[None, :, 0]; P[..., 0] = th[:, None] * q; P[..., 2] = z[:, None]; s.grid(P, STEEL, wear=.35, closed=True)
    t = np.linspace(-1, 1, 13); s.tube(np.stack([0 * t, t * .098, .066 + .010 * t ** 4], 1), .0075 + .0035 * np.abs(t) ** 6, DARK, 10, flat=(1., 1.15), wear=.6)
    n = 46; g = np.linspace(-.085, .060, n); s.tube(np.stack([0 * g, 0 * g, g], 1), (.0128 + .0022 * np.sin(np.linspace(0, np.pi, n))) + .0010 * np.abs(np.sin(g * np.pi / .0065)), HIDE, 12, flat=(.86, 1.1), wear=.5, dirt=.2)
    a = np.linspace(0, np.pi, 10); s.tube(np.stack([0 * a, 0 * a, -.106 - .021 * np.cos(np.pi - a)][::1], 1) * [1, 1, 1], .0225 * np.sin(a) + 1e-4, DARK, 14, flat=(.55, 1.), wear=.6); return s


def scabbard(length=.88):
    s = Shape(); y = -np.r_[0, .001, np.linspace(.02, length - .05, 9), length - .02, length]; r = np.interp(-y, [0, length - .05, length - .02, length], [.0300, .0230, .0160, .002]); s.tube(np.stack([0 * y, y, 0 * y], 1), r, HIDE, 14, flat=(1., .36), wear=.45)
    for a, b in ((-.004, .055), (.20, .235), (length - .11, length + .004)): y = -np.linspace(a, b, 7); s.tube(np.stack([0 * y, y, 0 * y], 1), np.interp(-y, [0, length - .05, length - .02, length + .004], [.0318, .0247, .0178, .003]), DARK, 14, flat=(1., .40), wear=.6)
    return s


def hammer():
    """Fist at the origin, head up +Y, striking face towards +Z."""
    s = Shape(); y = np.linspace(-.10, .235, 9); s.tube(np.stack([0 * y, y, 0 * y], 1), np.interp(y, [-.10, -.09, .05, .235], [.010, .0165, .0135, .0125]), WOOD, 10, flat=(.8, 1.15), wear=.5, dirt=.3)
    z = np.r_[-.062, -.061, -.045, -.018, .018, .034, .040, .060, .061]; r = np.r_[.002, .007, .012, .0185, .0185, .0145, .0190, .0190, .002]; s.tube(np.stack([0 * z, 0 * z + .218, z], 1), r, DARK, 12, wear=.8); return s


def broom():
    """Held a little above the middle, brush up +Y (the sweeping end)."""
    s = Shape(); y = np.linspace(-.42, 1.02, 14); s.tube(np.stack([.004 * np.sin(y * 5), y, .003 * np.cos(y * 7)], 1), .0125, WOOD, 9, wear=.4, dirt=.3); r = np.random.default_rng(4)
    for i in range(46):
        a = r.uniform(0, 2 * np.pi); q = r.uniform(.2, 1) ** .5; t = np.linspace(0, 1, 5); o = np.array([np.cos(a), 0, np.sin(a)]) * q; L = r.uniform(.36, .46); P = np.stack([o[0] * (.018 + .085 * t ** 1.4), .97 + L * t, o[2] * (.018 + .055 * t ** 1.4)], 1) + r.normal(0, .003, (5, 3)); s.tube(P, .0055 * (1 - .5 * t), STRAW, 5, dirt=.2 + .4 * r.random(), wear=.3)
    for y0 in (.985, 1.02, 1.055): a = np.linspace(0, 2 * np.pi, 17); s.tube(np.stack([.028 * np.cos(a), 0 * a + y0, .026 * np.sin(a)], 1), .0035, HIDE, 6)
    return s


def bucket():
    """Hangs from the fist: the middle of the bail is the origin, the pail below it."""
    s = Shape(); k = 24; a = np.linspace(0, 2 * np.pi, k + 1); R = lambda y: np.interp(y, [-.42, -.17], [.112, .142])
    for y0, y1, inner in ((-.42, -.17, 0), (-.17, -.41, 1)):
        y = np.linspace(y0, y1, 5); r = R(y) - .013 * inner; P = np.stack([r[:, None] * np.cos(a), np.repeat(y[:, None], k + 1, 1), r[:, None] * np.sin(a)], -1); s.grid(P, WOOD, occ=1. - .45 * inner, dirt=.3, wear=.4, flip=True, closed=True)
    y = np.full(2, -.21); r = np.array([.001, .128]); s.grid(np.stack([r[:, None] * np.cos(a), np.repeat(y[:, None], k + 1, 1), r[:, None] * np.sin(a)], -1), WATER, flip=False, wear=0.)
    for y0 in (-.385, -.215): s.tube(np.stack([(R(y0) + .002) * np.cos(a), 0 * a + y0, (R(y0) + .002) * np.sin(a)], 1), .009, DARK, 6, flat=(.4, 1.), wear=.7)
    t = np.linspace(0, np.pi, 15); s.tube(np.stack([.140 * np.cos(t), -.17 + .165 * np.sin(t), 0 * t], 1), .0042, DARK, 7, wear=.8); x = np.linspace(-.045, .045, 6); s.tube(np.stack([x, 0 * x - .004, 0 * x], 1), .0125, WOOD, 9, wear=.6); return s


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/people"); g = Glb("Tools")
    for n, f in (("Shovel", shovel), ("Sword", sword), ("Scabbard", scabbard), ("Hammer", hammer), ("Broom", broom), ("Bucket", bucket)): p = f().prim(); g.mesh(n, [p]); print(n, len(p["tri"]), p["pos"].min(0).round(3), p["pos"].max(0).round(3))
    g.save(f"{out}/tools.glb")


if __name__ == "__main__": main()
