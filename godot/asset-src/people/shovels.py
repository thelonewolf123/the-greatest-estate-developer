"""Lloyd's two shovels, modelled and painted here. Writes assets/people/shovels.glb and a pair of maps for each.
  Shovel       the one off the building site: an ash shaft gone grey and dark with hands, a forged blade
               rusty in its corners, bright at the edge, clay still on it
  SteelShovel  "made entirely of solid steel, even the handle": his own drawing, forged for the duel.
               Eight-sided bar, two knurled grips, rings, a sharpened bevel all the way round
Fist of the right hand at the origin, blade up +Y, hollow of the blade towards +Z; the shaft is 30 mm
thick wherever a hand closes on it (grip.py fits the fingers to that).
  <name>.webp    colour, alpha = metal (.1 none, 1 bare: Godot repaints pixels whose alpha is 0)
  <name>_n.webp  RG normal (tangent space, x across, y down the picture), B roughness"""
import os, sys
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates, spline_filter
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb import Glb

S = 1024
R = .015                                     # of the shaft in the hand
TIP = 1.318


def norm(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): t = np.asarray(t)[..., None]; return a * (1 - t) + np.asarray(b) * t
def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255.


class Noise:
    """Smooth noise in space, so that nothing shows where two pieces of the map meet."""
    def __init__(self, seed): self.g = spline_filter(np.random.default_rng(seed).standard_normal((64, 64, 64)), 3, mode="grid-wrap")
    def __call__(self, P, f, octaves=1):
        o, k = 0, 1.
        for i in range(octaves): o = o + k * map_coordinates(self.g, np.moveaxis((P * f * 2 ** i + 7.3 * i) % 64, -1, 0), order=3, mode="grid-wrap", prefilter=False); k *= .5
        return o / .9


def bend(P, amount, a=.90, b=1.04):
    """The neck leans the blade towards its hollow side."""
    y = P[..., 1]; w = np.clip((y - a) / (b - a), 0, 1); th = amount * w * w * (3 - 2 * w); s = np.linspace(0, .6, 400); ws = np.clip(s / (b - a), 0, 1); ts = amount * ws * ws * (3 - 2 * ws)
    cy, cz = np.r_[0, np.cumsum(np.cos(ts[1:]) * np.diff(s))], np.r_[0, np.cumsum(np.sin(ts[1:]) * np.diff(s))]; d = np.clip(y - a, 0, None)
    Q = P.copy(); Q[..., 1] = np.where(y > a, a + np.interp(d, s, cy), y) - P[..., 2] * np.sin(th); Q[..., 2] = np.interp(d, s, cz) + P[..., 2] * np.cos(th); return Q


class Tool:
    def __init__(self): self.isl = []

    def sheet(self, P, box, kind, out=1, **k):
        """P (a, b, 3): rows run down the picture. out: which way the normals look."""
        self.isl.append((P, box, kind, out, k))

    def prim(self):
        p, n, uv, t, tri, k = [], [], [], [], [], 0
        for P, (x0, y0, w, h), kind, out, q in self.isl:
            a, b, _ = P.shape; dv, du = np.gradient(P, axis=0), np.gradient(P, axis=1)
            if q.get("closed"): du[:, 0] = du[:, -1] = (P[:, 1] - P[:, -2]) / 2
            if q.get("lay"): dv[0] = dv[-1] = (P[1] - P[-2]) / 2
            N = norm(np.cross(du, dv)) * out; thin = np.linalg.norm(du, axis=-1).max(1) < 1e-4                      # a pole: look along the axis
            for i in np.where(thin)[0]: j = 1 if i == 0 else i - 1; N[i] = norm(np.cross(du[j], dv[i] if np.linalg.norm(dv[i]) > 1e-9 else dv[j]) * out)
            T = norm(du - N * (du * N).sum(-1, keepdims=True)); w4 = np.sign((np.cross(N, T) * dv).sum(-1)); w4[w4 == 0] = 1
            v = (np.arange(a) + 0.) / (a - 1) if q.get("v") is None else q["v"]; u = np.arange(b) / (b - 1) if q.get("u") is None else q["u"]
            U = np.stack(np.meshgrid((x0 + 2 + u * (w - 4)) / S, (y0 + 2 + v * (h - 4)) / S), -1); i = np.arange(a * b).reshape(a, b); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
            X = P.reshape(-1, 3); g = np.cross(X[f[:, 1]] - X[f[:, 0]], X[f[:, 2]] - X[f[:, 0]]); f = f[np.linalg.norm(g, axis=1) > 1e-12]; g = np.cross(X[f[:, 1]] - X[f[:, 0]], X[f[:, 2]] - X[f[:, 0]]); back = (g * N.reshape(-1, 3)[f[:, 0]]).sum(1) < 0; f[back] = f[back][:, ::-1]
            p.append(X); n.append(N.reshape(-1, 3)); uv.append(U.reshape(-1, 2)); t.append(np.c_[T.reshape(-1, 3), w4.reshape(-1)]); tri.append(f + k); k += a * b
        n_ = np.concatenate(p); c = np.ones((len(n_), 4)); return dict(mat="Shovel", pos=n_, nrm=np.concatenate(n), uv=np.concatenate(uv), uv2=np.concatenate(uv), tan=np.concatenate(t), col=c, tri=np.concatenate(tri))

    def paint(self, painter, name, out):
        C = np.zeros((S, S, 4)); C[..., :3] = .3; M = np.full((S, S, 3), .5)
        for P, (x0, y0, w, h), kind, o, q in self.isl:
            a, b, _ = P.shape; v = np.arange(a) / (a - 1) if q.get("v") is None else q["v"]; u = np.arange(b) / (b - 1) if q.get("u") is None else q["u"]
            py = np.interp(np.clip((np.arange(h) + .5 - 2) / (h - 4), 0, 1), v, np.arange(a)); px = np.interp(np.clip((np.arange(w) + .5 - 2) / (w - 4), 0, 1), u, np.arange(b)); g = np.stack(np.meshgrid(py, px, indexing="ij"))
            X = np.stack([map_coordinates(P[..., i], g, order=1) for i in range(3)], -1); extra = {k: map_coordinates(np.broadcast_to(e, (a, b)).astype(float), g, order=1) for k, e in q.get("extra", {}).items()}
            col, metal, rough, height = painter(kind, X, extra); gy, gx = np.gradient(height); sx = np.linalg.norm(np.gradient(X, axis=1), axis=-1); sy = np.linalg.norm(np.gradient(X, axis=0), axis=-1); nx, ny = -gx / np.maximum(sx, 2e-4), -gy / np.maximum(sy, 2e-4)
            l = np.sqrt(1 + nx ** 2 + ny ** 2); C[y0:y0 + h, x0:x0 + w] = np.concatenate([col, .1 + .9 * np.clip(metal, 0, 1)[..., None]], -1); M[y0:y0 + h, x0:x0 + w] = np.stack([nx / l * .5 + .5, ny / l * .5 + .5, rough], -1)
        Image.fromarray((np.clip(C, 0, 1) * 255 + .5).astype(np.uint8)).save(f"{out}/{name}.webp", quality=88, method=6, exact=True); Image.fromarray((np.clip(M, 0, 1) * 255 + .5).astype(np.uint8)).save(f"{out}/{name}_n.webp", quality=86, method=6)


def ring(y, r, seg=16, flat=1., faces=0):
    """A turned bar along Y. faces > 0 gives it that many flat sides with their corners just broken."""
    y, r = np.asarray(y, float), np.broadcast_to(np.asarray(r, float), np.shape(y))
    if faces: k = 2 * np.pi / faces; a = np.concatenate([(i + np.array([-.42, 0, .42])) * k for i in range(faces)] + [[(faces - .42) * k]]); d = (a + k / 2) % k - k / 2; f = np.cos(k / 2) / np.cos(d) * 1.035
    else: a = np.linspace(0, 2 * np.pi, seg + 1); f = np.ones_like(a)
    return np.stack([r[:, None] * f * np.sin(a), np.repeat(y[:, None], len(a), 1), r[:, None] * f * np.cos(a) * np.broadcast_to(flat, len(y))[:, None]], -1)


# where each piece of the map goes: x, y, w, h
FRONT, BACK, NECK, SHAFT1, SHAFT2, RIM, STEP, RIVET = (0, 0, 420, 580), (420, 0, 420, 580), (840, 0, 184, 580), (0, 586, 1024, 200), (0, 792, 1024, 200), (0, 996, 640, 28), (644, 996, 340, 28), (988, 994, 30, 30)


def lay(P):
    """The shaft's map lies on its side: its length runs across the picture."""
    return np.swapaxes(P, 0, 1)


def outline(v, top, wide, at, tip, k=2.3, p=1.75):
    """Half the blade's width from its top edge (v 0) to the point (v 1)."""
    w = np.where(v < at, top + (wide - top) * np.sin(np.clip(v / at, 0, 1) * np.pi / 2), wide * np.clip(1 - np.clip((v - at) / (1 - at), 0, 1) ** k, 0, 1) ** (1 / p)); return np.maximum(w, tip * (v < 1) + tip * .35)


def blade(t, form, L, y0, dish, bow, ridge, lift, thick, drop, foot):
    """One plate with an inner and an outer face, dished, its middle swelling where the socket runs into it, and a bar along each shoulder for the foot."""
    v = np.r_[0, .006, .02, .045, np.linspace(.08, .76, 14), .81, .855, .895, .928, .955, .975, .989, .997, 1.]; u = np.linspace(-1, 1, 35); u = np.sign(u) * (np.abs(u) ** .9); H = outline(v, *form); vv = v[:, None]
    X = H[:, None] * u[None]; ax = np.abs(X); Y = np.repeat(y0 + vv * L, len(u), 1) - drop * step(.2, 1, np.abs(u))[None] * (1 - vv) ** 3
    cup = lambda ax, vv: dish * (ax / .11) ** 2.2 * np.interp(vv, [0, .25, .75, 1], [.85, 1., .75, .25]); Z = cup(ax, vv) + bow * vv ** 2.2
    wide = np.interp(vv, [0, .30, .55, 1], [.0245, .015, .004, .003]); up = ridge * np.interp(vv, [0, .10, .30, .55, 1], [1., .84, .42, 0, 0]) * np.clip(1 - (ax / wide / 1.45) ** 2, 0, 1) ** 1.2
    P = np.stack([X, Y, Z], -1); n = norm(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))); n = np.where(n[..., 2:] < 0, -n, n)
    edge = np.minimum((1 - np.abs(u))[None] * H[:, None], (1 - vv) * L); q = thick * (.25 + .75 * step(0, .012, edge)); th = q[..., None]
    lifted = lambda sg: bend(P + n * th * sg + np.stack([0 * X, 0 * X, up * sg], -1), lift); e = dict(edge=edge, v=vv, u=u[None], up=up / ridge); un = (u + 1) / 2
    f, b = lifted(1), lifted(-1); t.sheet(f, FRONT, "front", 1, v=v, u=un, extra=e); t.sheet(b, BACK, "back", 1, v=v, u=un, extra=e)
    loop = lambda Q: np.concatenate([Q[::-1, 0], Q[0, 1:], Q[1:, -1], Q[-1, ::-1][1:]]); a, c = loop(f), loop(b); m = (a + c) / 2; o = norm(m - bend(np.array([[0, y0 + L * .42, .01]]), lift)); t.sheet(np.stack([a, m + o * thick * .5, c]), RIM, "rim", 1, extra=dict(edge=0.))
    for sg in (-1, 1):                                                                 # the treads
        x = np.linspace(.030, H[0] - .001, 11); g = np.linspace(0, 2 * np.pi, 13); w, h = foot; end = np.sqrt(np.clip(1 - (np.abs(np.linspace(-1, 1, 11)) ** 9), .02, 1)); c = np.stack([sg * x, y0 - drop * step(.2, 1, x / H[0]) + .0005, cup(x, 0) - w * .55], -1)
        t.sheet(bend(c[:, None] + np.stack([0 * g, np.sign(np.sin(g)) * np.abs(np.sin(g)) ** .7 * h, np.sign(np.cos(g)) * np.abs(np.cos(g)) ** .7 * w], -1)[None] * end[:, None, None], lift), STEP, "step", 1, closed=True)


def rivets(t, at, r=.0055, h=.0026):
    for y, z, sg in at:
        a = np.linspace(0, 2 * np.pi, 13); q = np.linspace(np.pi / 2, 0, 5); P = np.stack([r * np.cos(q)[:, None] * np.cos(a) * sg, y + r * np.cos(q)[:, None] * np.sin(a), z + sg * h * np.repeat(np.sin(q)[:, None], 13, 1)], -1); t.sheet(bend(P, t.lift), RIVET, "rivet", 1, closed=True)


def outward(t):
    """Every sheet looks away from the bar's own axis, or for a plate away from its other face."""
    for i, (P, box, kind, o, q) in enumerate(t.isl):
        dv, du = np.gradient(P, axis=0), np.gradient(P, axis=1); N = norm(np.cross(du, dv)); c = P[..., [0, 2]] * 0
        if kind == "front": s = N[..., 2].mean()
        elif kind == "back": s = -N[..., 2].mean()
        elif kind == "rim": m = np.array([0, 1.16, .03]); s = (N * (P - m)).sum()
        elif kind == "step": s = (N * (P - P.mean(1, keepdims=True))).sum()
        elif kind == "rivet": s = (N * (P - P.mean((0, 1)) + [0, 0, 0])).sum() + (N[..., 2] * np.sign(P[0, 0, 2] - .02)).sum()
        else: w = P - np.array([0, 1, 0]) * P[..., 1:2]; mid = w.mean(axis=0 if q.get("lay") else 1, keepdims=True); s = (N * (w - mid)).sum()
        t.isl[i] = (P, box, kind, 1 if s > 0 else -1, q)


def shaft(t, y, r, kind, cut, **k):
    """In two lengths, so that the map stays fine enough to see the grain up close."""
    P = bend(ring(y, r, **k), t.lift); i = int(np.argmin(np.abs(np.asarray(y) - cut))); y = np.asarray(y, float)
    for a, b, box in ((0, i, SHAFT1), (i, len(y) - 1, SHAFT2)): t.sheet(lay(P[a:b + 1]), box, kind, 1, u=(y[a:b + 1] - y[a]) / (y[b] - y[a]), lay=True, extra=dict(y=y[a:b + 1][None], r=np.broadcast_to(r, len(y))[a:b + 1][None]))


# ------------------------------------------------------------------ the one from the site
def wooden():
    t = Tool(); t.lift = .24; y = np.r_[-.130, -.1295, -.1275, -.123, -.116, -.103, np.linspace(-.075, .86, 26), .885, .905]; r = np.interp(y, [-.130, -.1295, -.1275, -.123, -.116, -.103, -.075, 0, .55, .80, .905], [.0004, .0050, .0098, .0136, .0160, .0168, R + .0004, R, R + .0002, .0176, .0184]); w = np.random.default_rng(2)
    r = r * (1 + .012 * np.interp(y, np.linspace(-.13, .905, 14), w.standard_normal(14))); shaft(t, y, r, "wood", .38, seg=18, flat=.94)
    y = np.r_[.872, .8722, .874, .888, .92, .96, 1.0, 1.025, 1.045]; r = np.array([.0184, .0206, .0212, .0208, .0210, .0222, .0232, .0205, .012]); f = np.array([.95, .95, .95, .95, .96, .92, .80, .62, .4])
    P = np.stack([ring(y[i:i + 1], r[i:i + 1], 20, f[i])[0] for i in range(len(y))]); t.sheet(bend(P, t.lift), NECK, "neck", 1, closed=True, extra=dict(y=y[:, None]))
    blade(t, (.0985, .1075, .34, .0050), .302, 1.006, .020, .018, .0165, t.lift, .0013, .004, (.0075, .0030)); rivets(t, ((.915, .0196, 1), (.955, .0202, 1), (.915, -.0196, -1), (.955, -.0202, -1))); outward(t); return t


def paint_wood(kind, P, e):
    n, m = Noise(5), Noise(9); f = lambda k, o=1: n(P, k, o); tone = lambda h, k: rgb(h) * np.clip(1 + k, .3, 2)[..., None]
    if kind == "wood":
        a = np.arctan2(P[..., 0], P[..., 2]); y = e["y"]; Q = np.stack([np.sin(a), y * .030, np.cos(a)], -1); g = n(Q, 7, 3); fine = m(Q * [1, 2.2, 1], 30, 2); pores = np.clip(m(Q * [1, 7, 1], 44, 1) - .7, 0, 1); wave = np.sin((np.sin(a + .6) * 1.1 + .20 * g + .6 * y) * 24); line = step(.35, 1., wave)
        c = mix(tone("87683f", .10 * g + .06 * fine), tone("553a20", .08 * fine), np.clip(.62 * line + .55 * pores, 0, 1))
        grey = np.clip(.50 + .40 * f(8, 3), 0, 1); c = mix(c, tone("7b7467", .12 * fine - .25 * pores - .16 * line), .62 * grey)                                         # weathered
        hand = np.maximum(np.exp(-(np.abs(y) / .095) ** 3), np.exp(-(np.abs(y - .43) / .15) ** 3)); hand = hand * np.clip(.88 + .20 * f(26, 2), 0, 1); c = mix(c, tone("48301c", .16 * g + .05 * fine - .25 * pores), .74 * hand)       # dark and shiny from hands
        crack = np.zeros_like(y); dents = crack.copy(); r = np.random.default_rng(3); d = lambda ac: (((a - ac + np.pi) % (2 * np.pi)) - np.pi) * .0175
        for _ in range(30): ac, yc, l = r.uniform(-np.pi, np.pi), r.uniform(-.14, .87), r.uniform(.02, .11); crack = np.maximum(crack, step(.00050, .0001, np.abs(d(ac + .12 * np.sin((y - yc) * 55)))) * step(l, l * .6, np.abs(y - yc)) * r.uniform(.4, 1))
        for _ in range(40): ac, yc = r.uniform(-np.pi, np.pi), r.uniform(-.14, .87); dents = np.maximum(dents, np.exp(-(d(ac) / r.uniform(.0012, .004)) ** 2 - ((y - yc) / r.uniform(.002, .008)) ** 2) * r.uniform(.3, 1))
        c = c * (1 - .70 * crack - .22 * dents)[..., None]; low = np.clip(step(.60, .90, y) * .62 + .30 * f(26, 3) - .12, 0, 1) * (1 - .8 * hand); c = mix(c, tone("6f5c42", .10 * f(150, 2)), .80 * low); c = mix(c, rgb("3f3022"), .55 * step(-.120, -.130, y))
        rough = np.clip(.80 - .36 * hand + .06 * fine + .10 * pores, .3, .95); return c, 0 * y, rough, .00010 * g + .00012 * fine - .00022 * pores - .00012 * line - .0008 * crack - .0008 * dents + .00025 * low * f(130, 2)
    # forged iron: hammer marks, rust where water sits, a film of dry clay, bright where the ground has polished it
    v = e.get("v", np.zeros(P.shape[:2])); ed = e.get("edge", np.full(P.shape[:2], .03)); ham = np.minimum(f(44), .7); pit = f(360, 2); drag = .6 * m(P * [1, .02, 1], 520, 2); big = f(15, 3); plate = kind in ("front", "back")
    c = tone("55514c", .10 * ham + .06 * drag); shine = np.clip(step(.42, .98, v) * (.84 + .22 * drag + .25 * big) + step(.011, .001, ed) * (.65 + .3 * drag) * step(.03, .15, v), 0, 1) if plate else 0 * v + dict(rim=.8, step=.55, rivet=.3).get(kind, .06)
    rust = np.clip((.40 + .34 * big + .16 * pit) * (1 - .94 * shine), 0, 1); c = mix(c, mix(tone("4a3022", .1 * pit), tone("74452a", .1 * pit), np.clip(.45 + .5 * f(60, 2), 0, 1)), .85 * step(.12, .75, rust)); c = mix(c, tone("a19d95", .10 * drag + .06 * big), .78 * shine)
    if kind == "front": sit = .50 * step(.60, .0, v) + .42 * np.exp(-((e["up"] - .08) / .16) ** 2) * step(.6, .3, v) + .25 * step(.4, 1, np.abs(e["u"])) * step(.5, .1, v)
    elif kind == "back": sit = .14 * step(.5, .0, v) + .12
    else: sit = dict(neck=.12 + .35 * step(.98, 1.03, P[..., 1]), step=.16).get(kind, 0.) + 0 * v
    film = np.clip(sit * .9 + .20 * f(28, 3) + .05 * pit, 0, 1) * (1 - .55 * shine); crust = step(.52, .72, sit + .30 * f(34, 3) + .10 * f(120, 2)) * (kind == "front"); on = np.clip(.72 * film + crust, 0, 1); c = mix(c, tone("6d5a41", .10 * f(190, 2) + .10 * f(45, 2)), .90 * on)
    scr = np.clip(m(P * [1, .018, 1], 620) - 1.2, 0, 1) * (1 - on) * plate; c = c * (1 + .5 * scr)[..., None]
    metal = np.clip((1 - .80 * rust) * (1 - on), 0, 1) * .95; rough = np.clip(.55 + .28 * rust - .24 * shine + .05 * drag + .32 * on, .22, .96)
    return c, metal, rough, .0007 * ham + .00006 * pit * (.4 + 2 * rust) + .0010 * crust * (.8 + .25 * f(150, 2)) - .00006 * scr


# ------------------------------------------------------------------ the weapon
def steel():
    t = Tool(); t.lift = .17; y = np.r_[-.1545, -.1540, -.151, -.144, -.137, -.130, -.127, -.1265, -.122, -.1215]; r = np.r_[.0004, .0085, .0150, .0196, .0204, .0196, .0150, .0190, .0190, .0146]
    core = np.linspace(-.118, .86, 26); y = np.r_[y, core, .864, .8645, .878, .8785, .884, .8845, .898, .8985, .905, .95, 1.0]; r = np.r_[r, np.full(26, .0146), .0146, .0204, .0204, .0170, .0170, .0204, .0204, .0186, .0192, .0212, .0205]
    shaft(t, y, r, "bar", .36, faces=8)
    P = np.stack([ring([q], [a], 20, f)[0] for q, a, f in ((.960, .0200, .98), (.985, .0212, .92), (1.005, .0214, .82), (1.025, .0190, .62), (1.045, .010, .4))]); t.sheet(bend(P, t.lift), NECK, "neck", 1, closed=True, extra=dict(y=np.array([.96, .985, 1.005, 1.025, 1.045])[:, None]))
    blade(t, (.0940, .1040, .32, .0022, 1.95, 1.45), .322, 1.006, .017, .012, .0165, t.lift, .0019, .014, (.0060, .0036)); outward(t); return t


def paint_steel(kind, P, e):
    n, m = Noise(11), Noise(12); f = lambda k, o=1: n(P, k, o); draw = .45 * m(P * [1, .02, 1], 560, 2); base = rgb("8f9296"); h = 0 * P[..., 0]; scr = h.copy(); r = np.random.default_rng(8)
    if kind == "bar":
        y = e["y"]; a = np.arctan2(P[..., 0], P[..., 2]); c = np.broadcast_to(base, P.shape) * (1 + .05 * draw + .03 * f(16, 2))[..., None]; grip = np.maximum(step(-.112, -.110, y) * step(.078, .076, y), step(.285, .287, y) * step(.555, .553, y)); s1, s2 = y / .0030, a * 14 / np.pi
        kn = np.abs(((s1 + s2) % 1) - .5) + np.abs(((s1 - s2) % 1) - .5); cut = step(.62, .95, kn) * grip; edge = np.maximum(np.exp(-((y + .111) / .0014) ** 2) + np.exp(-((y - .077) / .0014) ** 2), np.exp(-((y - .286) / .0014) ** 2) + np.exp(-((y - .554) / .0014) ** 2)); hold = grip * np.clip(.75 + .3 * f(30, 2), 0, 1)
        c = c * (1 - .50 * cut - .55 * np.clip(edge, 0, 1))[..., None]; c = mix(c, rgb("5b5751") * (1 - .3 * cut)[..., None], .30 * hold); soot = np.clip(np.exp(-((y - .8815) / .0035) ** 2) + np.exp(-((y + .1243) / .003) ** 2), 0, 1); c = c * (1 - .6 * soot)[..., None]
        rough = np.clip(.31 + .05 * draw + .10 * cut + .06 * hold + .03 * f(24, 2) + .2 * soot, .2, .8); return c, 0 * y + 1., rough, -.00035 * cut - .0006 * np.clip(edge, 0, 1) + .00002 * draw
    ham = f(58, 1); ed = e.get("edge", np.full(P.shape[:2], .03)); v = e.get("v", np.zeros(P.shape[:2])); c = np.broadcast_to(rgb("94979b"), P.shape) * (1 + .025 * ham + .05 * draw + .03 * f(14, 2))[..., None]; blue = np.clip(.4 + .3 * f(9, 2), 0, 1); c = mix(c, rgb("757b87"), .35 * blue)
    bevel = step(.0125, .0115, ed) * (v > .03) if kind in ("front", "back") else 0 * ed + (kind == "rim") + .5 * (kind == "step"); c = mix(c, rgb("d6d8da") * (1 + .05 * draw)[..., None], .85 * bevel)
    for _ in range(46):                                                                # what the duel left
        x0, y0, th, l = r.uniform(-.10, .10), r.uniform(1.02, 1.30), r.normal(0, .5), r.uniform(.01, .06); dx, dy = P[..., 0] - x0, P[..., 1] - y0; s, q = dx * np.sin(th) + dy * np.cos(th), dx * np.cos(th) - dy * np.sin(th); scr = np.maximum(scr, step(.0004, 0, np.abs(q)) * step(l, l * .5, np.abs(s)) * r.uniform(.3, 1) * (r.random() < .5 or kind == "front"))
    c = mix(c, rgb("c4c6c8"), .35 * scr); seam = np.exp(-((e.get("up", 0 * ed) - .06) / .05) ** 2) * (v > 0) if kind in ("front", "back") else 0 * ed; c = c * (1 - .30 * seam)[..., None]
    return c, 0 * ed + 1., np.clip(.30 + .02 * ham + .04 * draw - .14 * bevel + .08 * seam, .15, .8), .00010 * ham * (1 - bevel) + .000015 * draw - .00010 * scr


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/people"); g = Glb("Shovels")
    for name, make, painter, file in (("Shovel", wooden, paint_wood, "shovel_wood"), ("SteelShovel", steel, paint_steel, "shovel_steel")):
        t = make(); p = t.prim(); g.mesh(name, [p]); t.paint(painter, file, out); print(name, len(p["tri"]), p["pos"].min(0).round(3), p["pos"].max(0).round(3), [os.path.getsize(f"{out}/{file}{x}.webp") // 1024 for x in ("", "_n")], "KB")
    g.save(f"{out}/shovels.glb")


if __name__ == "__main__": main()
