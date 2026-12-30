"""Furniture, tools, food and clutter for the estate, each a function returning a Mesh.

    /opt/bpyenv/bin/python asset-src/realism/props.py [name,name]     writes the stand-alone ones to ESTATE_RAW

Everything stands on y=0, centred on x and z, its front towards +Z, in metres.
`seed` changes the wear and small proportions. Interiors (interiors.py) copy these in
before the light is baked, so a mug on a table gets the hearth's glow.
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from estate_kit import Mesh as KitMesh, noise3, fbm3, hexc, rot_x, rot_y, rot_z, unit, SKINS

pi, tau = math.pi, 2 * math.pi
UP = np.array([0, 1.0, 0])

# --- colour -----------------------------------------------------------------------------
# Average brightness (linear) of the pictures that are meant to be dyed.
NEUTRAL = {"smooth": (.683, .655, .587), "linen": (.652, .600, .483), "brass": (.634, .608, .542), "paint": (.540, .519, .471), "plaster": (.679, .605, .452), "crust": (.438, .263, .112), "straw": (.214, .159, .067), "wicker": (.130, .089, .048), "clay": (.197, .097, .064), "leather": (.157, .078, .038)}

DEEP = {"linen": .60, "paint": .60, "smooth": .80}                # sun and film curve lift cloth and paint; meet them halfway

def tn(v=1.0):
    """Tint that makes the picture v times as bright."""
    return np.full(3, .5 * math.sqrt(v))

def vary(m, v=1.0, s=.16, hue=.035):
    """The same with a little chance in it, so no two boards match."""
    w = m.rng.uniform(-hue, hue); k = v * (1 + m.rng.uniform(-s, s))
    return np.clip(.5 * math.sqrt(k) * np.array([1 + w, 1, 1 - w]), 0, 1)

def dye(h, skin="smooth", v=1.0):
    """Tint that turns a neutral picture into the colour h ('#rrggbb')."""
    c = hexc(h) if isinstance(h, str) else np.asarray(h, float); c = np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    return np.clip(np.sqrt(c * v * DEEP.get(skin, 1) / np.asarray(NEUTRAL.get(skin, .5))) / 2, 0, 1)

BLUE, RED, GREEN, GOLD = "#2a5575", "#8a2f2b", "#3f5c40", "#c9973f"
PEWTER, SILVER, COPPER, BRASS = "#9b9a94", "#c9c9c6", "#b5673a", "#c39a4e"
CREAM, UNDYED, BURLAP = "#e6dcc4", "#c4b594", "#9c8762"


# How far each picture is dimmed for furniture. The oak picture is silvery outdoor timber;
# indoors it is oiled and smoked.
KEEP = {"oak": .62}
CUT = np.sqrt(np.array([.262, .238, .196]) / np.array([.140, .106, .072]))
LOW = 1.0                  # below 1, round things get fewer sides: see coarse()

def few(n, least=1): return n if LOW >= .99 else max(least, round(n * LOW * .8))

class coarse:
    """with coarse(.6): ...   for crockery on a far shelf."""
    def __init__(self, k): self.k = k
    def __enter__(self):
        global LOW
        self.was, LOW = LOW, LOW * self.k
    def __exit__(self, *a):
        global LOW
        LOW = self.was

class Mesh(KitMesh):
    def tris(self, p, n, uv, skin, tint=(.5, .5, .5), grime=0.0):
        if skin == "cut": skin, tint = "gravel", np.clip(np.asarray(tint, float) * CUT, 0, 1)      # one dressed stone, no joints in the picture
        if skin in KEEP: tint = np.asarray(tint, float) * np.sqrt(KEEP[skin])
        KitMesh.tris(self, p, n, uv, skin, tint, grime)

    def lathe(self, profile, segs=16, *a, **k):
        if profile[0][0] < .001 and profile[-1][0] < .001 and profile[0][1] > profile[-1][1] + .001: print("lathe upside down", profile[:3])
        if LOW < 1:
            segs = max(5, round(segs * LOW))
            if len(profile) > 7: profile = [q for i, q in enumerate(profile) if i in (0, len(profile) - 1) or i % 3]
        return KitMesh.lathe(self, profile, segs, *a, **k)

    def stone(self, at, size, skin="rock", tint=(.5, .5, .5), rot=None, detail=None, *a, **k): return KitMesh.stone(self, at, size, skin, tint, rot, detail or (2 if LOW < .8 or max(size) < .3 else 3), *a, **k)

    def tube(self, path, radius=.02, segs=8, *a, **k): return KitMesh.tube(self, path, radius, max(3, round(segs * LOW)) if LOW < 1 else segs, *a, **k)

    def box(self, at, size, *a, **k):
        q = sorted(size)
        if LOW < .8 and q[1] < .07 and q[2] < 1.2: return self.slab(at, size, a[0] if a else k.get("skin", "oak"), a[1] if len(a) > 1 else k.get("tint", (.5, .5, .5)), a[2] if len(a) > 2 else k.get("rot"), a[4] if len(a) > 4 else k.get("grain"), open=k.get("open", ()))
        return self.bar(at, size, *a, **k) if q[2] > 1.3 * q[1] or q[1] < .25 else KitMesh.box(self, at, size, *a, **k)


# --- shapes the props share --------------------------------------------------------------
def blob(m, at, size, skin="smooth", tint=(.5, .5, .5), rows=7, segs=10, fn=None, lump=.04, freq=1.7, rot=None, grime=0.0):
    """A ball pushed about: fruit, bread, hams. fn(D, P) moves points, tint may be a function of D."""
    size = np.broadcast_to(np.asarray(size, float), (3,)); sd = int(m.rng.integers(1 << 20)); o = m.rng.random(2) * 4
    if LOW < 1: rows, segs = max(4, round(rows * LOW)), max(6, round(segs * LOW))
    th = np.linspace(0, pi, rows + 1); ph = np.linspace(0, tau, segs + 1)
    A, B = np.meshgrid(th, ph, indexing="ij")
    D = np.stack([np.sin(A) * np.cos(B), np.cos(A), np.sin(A) * np.sin(B)], 2); D[:, -1] = D[:, 0]
    r = 1 + lump * noise3(D.reshape(-1, 3), freq, sd).reshape(A.shape)
    P = D * size / 2 * r[..., None]
    if fn is not None: P = fn(D, P)
    R = size.max() / 2; UV = np.stack([B * R + o[0], A * R + o[1]], 2)
    t = tint(D) if callable(tint) else tint
    with m.push(at, rot): m.grid(P, UV, skin, t, True, grime, flip=True, closed=True)

def shades(D, base, spot, freq=2.0, seed=0, lo=.45, hi=.65):
    """Per-corner tint: patches of `spot` on `base`."""
    k = noise3(D.reshape(-1, 3), freq, seed).reshape(D.shape[:2]) * .5 + .5
    k = np.clip((k - lo) / (hi - lo), 0, 1)[..., None]
    return np.asarray(base) * (1 - k) + np.asarray(spot) * k

def disc(m, y, r, skin="oak", tint=(.5, .5, .5), segs=12, at=(0, 0, 0), grime=0.0):
    segs = max(8, round(segs * LOW)); a = np.linspace(0, tau, segs + 1)[:-1]; m.flat(np.stack([at[0] + np.cos(a) * r, np.full(segs, at[1] + y), at[2] + np.sin(a) * r], 1), (0, 1, 0), skin, tint)

def round_boards(m, y, r, n, skin="oak", v=1.0, thick=.02, at=(0, 0, 0), up=True):
    """A round lid made of n boards."""
    e = np.linspace(-r, r, n + 1)
    for a, b in zip(e[:-1], e[1:]):
        a, b = a + .0015, b - .0015
        xs = np.linspace(a, b, 4); h = np.sqrt(np.maximum(r * r - xs * xs, 1e-6))
        out = [(x, -q) for x, q in zip(xs, h)] + [(x, q) for x, q in zip(xs[::-1], h[::-1])]
        m.panel(out, thick, skin, vary(m, v), (at[0], at[1] + y, at[2]), rot_x(-pi / 2) if up else rot_x(pi / 2), .25)

def hoop(m, r, y, w=.03, t=.004, skin="iron", tint=None, segs=16, at=(0, 0, 0), slope=0.0):
    m.lathe([(r, y - w / 2), (r + t, y - w / 2), (r + t + slope, y + w / 2), (r + slope, y + w / 2)], segs, skin, vary(m, .9) if tint is None else tint, at, grime=.2)

def leaf(m, at, way, length=.1, width=.04, droop=.3, tint=None, fold=.25, n=3, skin="smooth"):
    """One leaf seen from both sides, growing along `way` and drooping."""
    if LOW < .8: n = max(1, n - 1)
    way = unit(way); side = np.cross(way, UP); side = unit(side) if np.linalg.norm(side) > .05 else np.array([1.0, 0, 0]); nrm = np.cross(side, way)
    t = np.linspace(0, 1, n + 1); w = np.sin(np.clip(t * .93 + .07, 0, 1) * pi) ** .8 * width / 2
    c = np.asarray(at, float) + way * (t[:, None] * length) - UP * (droop * length * t[:, None] ** 2)
    P = np.stack([c - side * w[:, None] + nrm * (fold * w)[:, None], c, c + side * w[:, None] + nrm * (fold * w)[:, None]], 1)
    m.cloth(P, .0005, skin, dye("#4f6b2a") if tint is None else tint)

def rope(m, pts, r=.012, tint=None, segs=5):
    m.tube(pts, r, segs, "linen", dye(BURLAP, "linen") if tint is None else tint, caps=False)

def sag(a, b, drop, n=8):
    a, b = np.asarray(a, float), np.asarray(b, float); t = np.linspace(0, 1, n + 1)[:, None]
    return a + (b - a) * t - UP * (4 * drop * t * (1 - t))

def nails(m, spots, r=.008, way="z"):
    """Little iron heads."""
    for p in spots:
        q = {"z": rot_x(pi / 2), "y": None, "x": rot_z(-pi / 2)}[way]
        m.lathe([(r, 0), (r * .8, r * .5), (.0001, r * .7)], 5, "iron", vary(m, .8), p, q)

def tongue(m, at, h, w, lean=0.0, yaw=0.0, phase=0.0, core=True):
    """One tongue of a fire: an orange sheet that licks to a point, with a bright heart before and behind it."""
    t = np.linspace(0, 1, 7); wd = w * np.sin(pi * np.clip(t * .9 + .1, 0, 1)) ** .8 * (1 - t ** 3) ; cx = lean * t ** 1.5 + w * .28 * np.sin(t * 5.0 + phase) * t
    for k, (sk, a, b, z) in enumerate((("ember", 1.0, 1.0, 0.0), ("flame", .42, .55, .008), ("flame", .42, .55, -.008)) if core else (("ember", 1.0, 1.0, 0.0),)):
        P = np.stack([np.column_stack([cx * (.9 if k else 1) + s * wd * a / 2, t * h * b + (.01 if k else 0), np.full(7, z)]) for s in (-1, 1)])
        with m.push(at, rot_y(yaw)): 
            for f in ((False, True) if k == 0 else (k == 2,)): m.grid(P, P[..., :2] * .10 + phase, sk, flip=f)

def flame(m, at, h=.05, power=None, fat=.34):
    m.lathe([(.0002, 0), (h * fat * .8, h * .14), (h * fat, h * .3), (h * fat * .55, h * .62), (.0002, h)], 6, "flame", at=at)
    if power: m.lamp((at[0], at[1] + h * .7, at[2]), power)

def pane(m, at, w, h, skin="oak", tint=(.5, .5, .5), rot=None, n=2, k=3):
    """A flat board facing +Z, cut into n by k so soft light has points to land on. Its edge may sit behind a frame."""
    U, V = np.meshgrid(np.concatenate([[-w / 2], np.linspace(-w / 2 + .03, w / 2 - .03, n), [w / 2]]), np.concatenate([[-h / 2], np.linspace(-h / 2 + .03, h / 2 - .03, k), [h / 2]]), indexing="ij"); o = m.rng.random(2) * 7
    with m.push(at, rot): m.grid(np.stack([U, V, 0 * U], 2), np.stack([V + o[0], U + o[1]], 2), skin, tint, flip=False)

def turned(m, a, b, r, skin="oak", v=.9, segs=8, beads=True):
    """A lathe-turned leg from a up to b."""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); y = (b - a) / L
    x = unit(np.cross(y, [.1, .2, 1])); R = np.column_stack([x, y, np.cross(x, y)])
    p = [(r * .7, 0), (r * .8, L * .1), (r * .72, L * .2)] + ([(r * 1.15, L * .26), (r * .65, L * .32)] if beads else []) + [(r * .95, L * .6), (r * .7, L * .86)] + ([(r * 1.1, L * .9)] if beads else []) + [(r * .9, L)]
    m.lathe(p, segs, skin, vary(m, v), a, R, hard=80)


# --- barrels, boxes, sacks and baskets ------------------------------------------------------
def barrel(seed=0, h=.9, r=.30, open_=False, fill=None, lying=False, v=1.0, staves=16):
    """fill: None, 'water', 'apples', 'ale', 'grain', 'fish'. lying: on its side along x."""
    m = Mesh(seed + 11); low = LOW < .8; full = lambda k: max(3, round(k / LOW + .01)) if LOW < 1 else k; n = 11 if low else staves; k_ = 4 if low else 6; Y = np.linspace(0, h, k_); t = Y / h * 2 - 1
    R = r * (1 - .17 * t * t)
    for i in range(n):
        a0, a1 = i * tau / n + .006 / r, (i + 1) * tau / n - .006 / r; a = np.array([a0, a0 + .02, a1 - .02, a1]); d = np.array([-.006, 0, 0, -.006])
        k = 1 + m.rng.uniform(-.006, .006); P = np.zeros((k_, 4, 3)); o = m.rng.random(2) * 9
        rr = R[:, None] * k + d; P[..., 0] = rr * np.cos(a); P[..., 2] = rr * np.sin(a); P[..., 1] = Y[:, None]
        UV = np.stack([np.repeat(Y[:, None], 4, 1) + o[0], np.repeat((a * r)[None], k_, 0) + o[1]], 2)
        g = np.clip(.5 - Y / h, 0, .4)[:, None].repeat(4, 1) + .1
        m.grid(P, UV, "oak", vary(m, v), True, g)
    KitMesh.lathe(m, [(q - .008, y) for q, y in zip(R, Y)], n, "oak", tn(.22)); top = R[-1]
    m.lathe([(top, h), (top - .018, h + .002), (top - .02, h - .05)], full(n), "oak", vary(m, v * 1.1), hard=80)
    m.lathe([(R[0] - .02, .04), (R[0] - .018, 0), (R[0], 0)], full(n), "oak", vary(m, v * .7), hard=80)
    for y in (.05, .25, h - .25, h - .05) if low else (.045, .21, .30, h - .30, h - .21, h - .045):
        q = np.interp(y, Y, R); hoop(m, q + .0035, y, .034, .0045, slope=np.interp(y + .017, Y, R) - np.interp(y - .017, Y, R), segs=full(n))
    round_boards(m, .045, R[0] - .02, 5, "oak", v * .7, up=False)
    if not open_: round_boards(m, h - .04, top - .02, 6, "oak", v * 1.05); nails(m, [(.05, h - .028, .1)], .02, "y")
    else:
        m.lathe([(top - .02, h - .04), (np.interp(h * .55, Y, R) - .02, h * .55)], full(n), "oak", tn(v * .6), hard=80)
        if fill in ("water", "ale"): disc(m, h * .8, np.interp(h * .8, Y, R) - .018, "smooth", dye("#1d2320" if fill == "water" else "#6b3f12"), 12)
        elif fill:
            disc(m, h * .68, r * .97, "straw", tn(.5), 12); _heap(m, fill, r * .82, h * .72, h * .93, seed)
    if lying:
        o = Mesh(1); q = rot_z(-pi / 2); o.add(m, (-h / 2, r, 0), q); return o
    return m

def _heap(m, what, r, y0, y1, seed=0):
    """Pile goods over a round floor."""
    with coarse(.7): _heap_(m, what, r, y0, y1, seed)

def _heap_(m, what, r, y0, y1, seed):
    size = {"apples": .085, "onions": .08, "cabbages": .2, "carrots": .1, "eggs": .055, "bread": .2, "leeks": .1, "pumpkins": .24, "turnips": .1, "fish": .12, "grain": .1, "pears": .09}[what]
    if what == "grain":
        blob(m, (0, y0, 0), (2.1 * r, (y1 - y0) * 1.6, 2.1 * r), "straw", dye("#c4a05c", "straw"), 6, 12, lump=.05); return
    n = max(1, int((2 * r / size) ** 2 * (.85 if LOW > .5 else .6))); rng = m.rng
    kinds = [no_belly(_one(what, rng.integers(99))) for _ in range(4)]
    for layer in range(2):
        k = n if layer == 0 else int(n * .45); rr = r * (1 if layer == 0 else .62)
        for i in range(k):
            a = i * 2.39996; q = rr * math.sqrt((i + .5) / k) * .95; x, z = q * math.cos(a), q * math.sin(a)
            y = y0 + (y1 - y0 - size * .5) * (layer * .8 + .2 * (1 - math.hypot(x, z) / (r * 1.5))) + rng.uniform(0, .01)
            m.add(kinds[i % 4], (x, y, z), rot_y(rng.uniform(0, tau)) @ rot_x(rng.uniform(-.5, .5)))

def drop(m, fn):
    """Remove the triangles for which fn(middles, normals) is true: what nobody can ever see."""
    a = m.arrays(); p = a[0].reshape(-1, 3, 3); f = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); f /= np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-12); k = np.repeat(~fn(p.mean(1), f), 3); m.p, m.n, m.uv, m.c, m.k = ([q[k]] for q in a); return m

def no_belly(m, at=.45):
    """Fruit in a tray needs no underside."""
    y = np.concatenate([q[:, 1] for q in m.p]); lim = y.min() + (y.max() - y.min()) * at; return drop(m, lambda c, n: (n[:, 1] < -.25) & (c[:, 1] < lim))

def _one(what, seed):
    return {"apples": apple, "onions": onion, "cabbages": cabbage, "carrots": carrot, "eggs": egg, "bread": loaf, "leeks": leek, "pumpkins": pumpkin, "turnips": turnip, "fish": fish, "pears": pear}[what](seed)

def keg(seed=0):
    """A small cask lying in a cradle, with a tap in its front."""
    m = Mesh(seed + 21); b = barrel(seed, .58, .2, lying=True, staves=14)
    m.add(b, (0, .12, 0), rot_y(-pi / 2))
    for z in (-.17, .17):
        for s in (-1, 1):
            m.beam((s * .24, .02, z), (s * .02, .16, z), .06, .05, tint=vary(m, .8)); m.box((s * .17, .13, z), (.09, .1, .055), tint=vary(m, .8), rot=rot_z(s * .7))
        m.box((0, .025, z), (.56, .05, .07), tint=vary(m, .8), grime=.3)
    m.lathe([(.014, 0), (.014, .09), (.02, .095), (.02, .11)], 7, "brass", dye(BRASS, "brass"), (0, .24, .29), rot_x(pi / 2)); m.box((0, .285, .37), (.05, .012, .012), "brass", dye(BRASS, "brass"))
    m.lathe([(.009, 0), (.011, .045)], 6, "brass", dye(BRASS, "brass"), (0, .19, .37))
    return m

def crate(seed=0, w=.62, h=.42, d=.45, open_=False, fill=None, v=1.0):
    m = Mesh(seed + 31); n = max(2, round(h / .13)); t = .018; hh = h / n
    for i in range(n):
        for s in (-1, 1):
            j = m.rng.uniform(-.004, .004); m.box((j, hh * (i + .5), s * (d / 2 - t / 2)), (w - .004, hh - .010, t), "oak", vary(m, v * 1.25), rot_z(m.rng.uniform(-.008, .008)), .005, "x", .003, grime=.35 if i == 0 else .1)
            m.box((s * (w / 2 - t / 2), hh * (i + .5), j), (t, hh - .010, d - .04), "oak", vary(m, v * 1.2), None, .005, "z", .003, grime=.35 if i == 0 else .1)
    for x in (-1, 1):
        for z in (-1, 1): m.box((x * (w / 2 - .05), h / 2, z * (d / 2 + .008)), (.06, h - .02, .02), "oak", vary(m, v), None, .005, "y", grime=.2)
    nails(m, [(x * (w / 2 - .05), hh * (i + .5), d / 2 + .018) for x in (-1, 1) for i in range(n)], .006)
    m.slab((0, .012, 0), (w - .03, .02, d - .03), "oak", tn(.7), open=("-y",))
    if not open_:
        k = max(3, round(d / .12))
        for i in range(k): m.box((m.rng.uniform(-.005, .005), h + .009, -d / 2 + d / k * (i + .5)), (w + .02, .018, d / k - .008), "oak", vary(m, v * 1.3), None, .005, "x", .003)
    elif fill: _tray(m, fill, w - .06, d - .06, h * .55, h * .98)
    return m

def _tray(m, what, w, d, y0, y1, v=1.0):
    """Goods spread in rows over a rectangle."""
    with coarse(.55): _tray_(m, what, w, d, y0, y1)

def _tray_(m, what, w, d, y0, y1):
    s = {"apples": .122, "onions": .100, "cabbages": .188, "carrots": .072, "eggs": .06, "bread": .185, "leeks": .075, "pumpkins": .25, "turnips": .1, "fish": .135, "pears": .10}[what]
    long_ = what in ("carrots", "leeks", "fish")
    m.slab((0, y0 - .01, 0), (w, .02, d), "straw", tn(1.0), open=("-y",))
    kinds = [no_belly(_one(what, int(m.rng.integers(99)))) for _ in range(4)]
    if long_:
        nx = max(1, int(w / s)); nz = max(1, round(d / {"carrots": .26, "leeks": .5, "fish": .34}[what]))
        for i in range(nx):
            for j in range(nz): m.add(kinds[int(m.rng.integers(4))], (-w / 2 + w / nx * (i + .5), y0 + m.rng.uniform(.012, .05), -d / 2 + d / nz * (j + .5)), rot_y(m.rng.uniform(-.18, .18) + (pi if m.rng.random() < .1 else 0)))
        return
    nx, nz = max(1, int(w / s)), max(1, int(d / s))
    for layer in range(2):
        for i in range(nx - layer):
            for j in range(nz - layer):
                if layer and (m.rng.random() < .55 or y1 - y0 < s * .8): continue
                x = (-w / 2 + w / nx * (i + .5 + layer * .5)) + m.rng.uniform(-.12, .12) * s; z = (-d / 2 + d / nz * (j + .5 + layer * .5)) + m.rng.uniform(-.12, .12) * s
                m.add(kinds[int(m.rng.integers(4))], (x, y0 + layer * s * .62, z), rot_y(m.rng.uniform(0, tau)) @ rot_x(m.rng.uniform(-.3, .3)))

def sack(seed=0, h=.62, r=.24, state="tied", fill="grain", colour=BURLAP):
    """state: 'tied', 'open' (rolled down, showing what's in it), 'slumped' (tied, leaning)."""
    m = Mesh(seed + 41); segs, sd = 18 if LOW > .6 else 12, int(m.rng.integers(1 << 20)); t = dye(colour, "linen", m.rng.uniform(.8, 1.1))
    if state == "open": prof = [(.02, .004), (.82, 0), (1.0, .10), (1.08, .3), (1.05, .5), (1.0, .64)]
    else: prof = [(.02, .004), (.80, 0), (1.0, .10), (1.10, .28), (1.06, .48), (.88, .66), (.55, .79), (.24, .86), (.17, .885), (.26, .94), (.36, 1.0), (.20, .985)]
    prof = np.array(prof); ang = np.linspace(0, tau, segs + 1); lean = m.rng.uniform(.10, .3) if state == "slumped" else m.rng.uniform(0, .06); la = m.rng.uniform(0, tau)
    P = np.zeros((len(prof), segs + 1, 3)); D = np.stack([np.cos(ang), 0 * ang, np.sin(ang)], 1)
    for i, (q, y) in enumerate(prof):
        near = np.clip((y - .5) / .36, 0, 1) if state != "open" else 0
        w = 1 + .10 * noise3(D * 1.4 + [0, y * 2.2, 0], 1.1, sd) + near * .10 * np.sin(ang * 9 + sd % 7) * (1 if y < .9 else 1.6)
        w[-1] = w[0]; P[i] = D * (q * r * w)[:, None]; P[i, :, 1] = y * h * (1 + .06 * noise3(D + 5, 1.3, sd) * (y > .3)); P[i, -1] = P[i, 0]
        P[i] += np.array([math.cos(la), 0, math.sin(la)]) * lean * h * y ** 2; P[i, :, 1] -= lean * .22 * h * y ** 2
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof * [r, h], axis=0), axis=1))])
    UV = np.stack([np.repeat((ang * r)[None], len(prof), 0), np.repeat(run[:, None], segs + 1, 1)], 2)
    m.grid(P, UV, "linen", t, True, np.clip(.45 - prof[:, 1:2], 0, .4).repeat(segs + 1, 1), closed=True)
    if state == "open":
        c = P[5].mean(0) + [0, .03, 0]; q = ang * 3 + sd % 5; cuff = np.array([(1.10, .50), (1.13, .58), (1.10, .71), (1.03, .735), (.97, .69), (.94, .60)])
        C = np.stack([np.stack([np.cos(ang) * a_ * r * (1 + .03 * np.sin(q)), b_ * h + .012 * np.sin(q * 2 + a_ * 3), np.sin(ang) * a_ * r * (1 + .03 * np.sin(q))], 1) for a_, b_ in cuff]); m.grid(C, UV[:6], "linen", t * 1.03, closed=True)
        if fill == "grain": blob(m, c - [0, .02, 0], (r * 1.95, .16, r * 1.95), "straw", dye("#c4a05c", "straw"), 6, 14, lump=.08)
        elif fill == "flour": blob(m, c - [0, .02, 0], (r * 1.95, .14, r * 1.95), "smooth", dye("#efe8da"), 6, 14, lump=.10)
        else:
            with m.push(c - [0, .1, 0]): disc(m, 0, r * .98, "straw", tn(.5)); _heap(m, fill, r * .8, .03, .13, seed)
    else:
        c = P[8].mean(0); m.lathe([(r * .20, -.012), (r * .25, 0), (r * .20, .012)], 9, "linen", dye("#7d6236", "linen"), c)
        rope(m, [c + [r * .2, 0, 0], c + [r * .5, -.05, .03], c + [r * .56, -.13, .05]], .005)
    return m

def basket(seed=0, r=.2, h=.2, fill=None, handle=True, oval=1.0, v=1.0):
    m = Mesh(seed + 51); segs = 18 if LOW > .6 else 12; rim = 29 if LOW > .6 else 13; ang = np.linspace(0, tau, segs + 1)
    def wall(prof, flip=False):
        prof = np.asarray(prof, float); P = np.zeros((len(prof), segs + 1, 3))
        for i, (q, y) in enumerate(prof):
            w = 1 + .012 * np.cos(ang * 9 + (i % 2) * pi); P[i, :, 0] = np.cos(ang) * q * w * oval; P[i, :, 2] = np.sin(ang) * q * w; P[i, :, 1] = y
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]); P[:, -1] = P[:, 0]
        m.grid(P, np.stack([np.repeat((ang * r)[None], len(prof), 0), np.repeat(run[:, None], segs + 1, 1)], 2), "wicker", vary(m, v), True, .1, closed=True)
    wall([(.001, .004), (r * .74, .0), (r * .80, .01), (r * .92, h * .4), (r, h * .8), (r * 1.02, h)]); wall([(r * .99, h), (r * .96, h * .8), (r * .88, h * .4), (r * .76, .03), (.001, .03)])
    for k in range(2):                                     # a rim of two twisted withies
        a = np.linspace(0, tau, rim); w = a * 9 + k * pi
        m.tube(np.stack([np.cos(a) * (r * 1.005 + .009 * np.cos(w)) * oval, h + .009 * np.sin(w), np.sin(a) * (r * 1.005 + .009 * np.cos(w))], 1), .009, 5, "wicker", vary(m, v * .85), caps=False)
    if handle:
        a = np.linspace(0, pi, 11); H = np.stack([np.cos(a) * r * oval, h * .75 + np.sin(a) ** .8 * r * 1.35, 0 * a], 1)
        for k in (-1, 1): m.tube(H + np.stack([0 * a, 0 * a, k * .009 * np.cos(a * 7)], 1), .008, 5, "wicker", vary(m, v * .8), caps=False)
    if fill == "laundry": m.add(linens(seed, r * .85, h * .5), (0, h * .55, 0))
    elif fill:
        disc(m, h * .5, r * .9, "straw" if fill == "eggs" else "linen", dye("#c9a85c", "straw") if fill == "eggs" else dye(CREAM, "linen"), 14); _heap(m, fill, r * .76, h * .55, h * (1.15 if fill != "eggs" else .95), seed)
    return m

def linens(seed=0, r=.2, h=.12):
    """A heap of folded and crumpled washing."""
    m = Mesh(seed + 61)
    for i, c in enumerate([CREAM, "#b9c3c6", UNDYED, "#8fa1ab", CREAM][:4]):
        a = i * 2.2; blob(m, (math.cos(a) * r * .42, h * .35 + i * .03, math.sin(a) * r * .42), (r * 1.3, h * 1.1, r * 1.1), "linen", dye(c, "linen"), 7, 12, lump=.30, freq=3.2, rot=rot_y(a))
    return m

def bucket(seed=0, r=.15, h=.27, fill=None, v=1.0):
    m = Mesh(seed + 71); n = 12; Y = np.array([0, h * .5, h]); R = np.array([r * .84, r * .92, r])
    for i in range(n):
        a = np.array([i * tau / n + .03, i * tau / n + .07, (i + 1) * tau / n - .07, (i + 1) * tau / n - .03]); d = np.array([-.004, 0, 0, -.004]); o = m.rng.random(2) * 9; top = h + (m.rng.uniform(-.004, .004) if i not in (0, 6) else .055)
        y = np.array([0, h * .5, top]); P = np.zeros((3, 4, 3)); P[..., 0] = (R[:, None] + d) * np.cos(a); P[..., 2] = (R[:, None] + d) * np.sin(a); P[..., 1] = y[:, None]; t = vary(m, v)
        UV = np.stack([np.repeat(y[:, None], 4, 1) + o[0], np.repeat((a * r)[None], 3, 0) + o[1]], 2); m.grid(P, UV, "oak", t, True, .15)
        Q = P.copy(); Q[..., 0] = (R[:, None] - .014) * np.cos(a); Q[..., 2] = (R[:, None] - .014) * np.sin(a); m.grid(Q, UV, "oak", t * .85, True, .2, flip=True)
        m.grid(np.stack([P[-1], Q[-1]]), UV[:2], "oak", t, False)
    hoop(m, R[0] + .004, h * .16, .02, .003, segs=n); hoop(m, R[1] + .006, h * .72, .02, .003, segs=n)
    disc(m, .02, r * .84, "oak", tn(.5)); m.lathe([(.0001, 0), (r * .84, 0)], n, "oak", tn(.5))
    if fill == "water": disc(m, h * .78, r * .93, "smooth", dye("#20302f"), n)
    elif fill: _heap(m, fill, r * .75, h * .6, h * 1.05, seed)
    a = np.linspace(0, pi, 9); lean = m.rng.uniform(.6, 1.2)
    rope(m, np.stack([np.cos(a) * r * .97, h + .035 + np.sin(a) * .16 * math.cos(lean), np.sin(a) * .16 * math.sin(lean)], 1), .008)
    return m

def washtub(seed=0, fill="water"):
    m = bucket(seed + 5, .34, .34, fill); return m

def trough(seed=0, L=1.7, fill="water"):
    """A drinking trough hollowed from one trunk."""
    m = Mesh(seed + 81); w, h = .27, .42; a = np.linspace(-pi * .5 - 1.25, -pi * .5 + 1.25, 9); X = np.linspace(-L / 2, L / 2, 6)
    P = np.zeros((6, 11, 3)); prof = np.concatenate([[[-w, h]], np.stack([np.cos(a) * w * 1.04, .10 + .28 + np.sin(a) * .30], 1), [[w, h]]])
    for i, x in enumerate(X): P[i] = np.column_stack([np.full(11, x), prof[:, 1], prof[:, 0]]) + noise3(np.column_stack([np.full(11, x), prof * 2]), 2.0, seed)[:, None] * [0, .012, .015]
    UV = np.stack([np.repeat(X[:, None], 11, 1), np.repeat(np.linspace(0, 1.2, 11)[None], 6, 0)], 2)
    m.grid(P, UV, "bark", vary(m, 1.2), True, .4); 
    I = P.copy(); I[..., 2] *= .76; I[..., 1] = np.maximum(I[..., 1] + .06, .13); I[:, [0, -1], 1] = h; I[0, :, 0] += .1; I[-1, :, 0] -= .1
    m.grid(I, UV, "oak", vary(m, .8), True, .2, flip=True)
    for i, f in ((0, True), (-1, False)):
        rim = P[i]; q = rim.mean(0); q[1] = .24; T = np.stack([np.repeat(q[None], 10, 0), rim[:-1], rim[1:]], 1)
        s = -1 if i == 0 else 1; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); T = np.where((n[:, 0] * s < 0)[:, None, None], T[:, ::-1], T); m.tris(T, np.broadcast_to([s, 0, 0], T.shape), T[..., [2, 1]], "oak", vary(m, 1.0), .2)
    for z in (0, -1): m.grid(np.stack([P[:, z], I[:, z]], 0), np.stack([UV[:, z], UV[:, z] + [0, .06]], 0), "oak", vary(m, 1.3), False, .1, flip=z != 0)
    for i in (0, -1): m.slab((X[i] + (.05 if i == 0 else -.05), h - .004, 0), (.10, .008, w * 1.55), "oak", vary(m, 1.2), grain="x", open=("-y",))
    if fill: m.slab((0, h - .07, 0), (L - .2, .004, w * 1.6), "smooth", dye("#1f2c29"), open=("-y",))
    for x in (-.55, .55): m.stone((x, .03, 0), (.3, .13, .5), "rock", vary(m), grime=.4)
    return m


# --- wheels and carts ----------------------------------------------------------------------------
def wheel(seed=0, r=.55, spokes=10, w=.07):
    """Standing in the x-y plane, axle along z, centre at the origin."""
    m = Mesh(seed + 91); n = spokes; q = rot_x(pi / 2)
    for i in range(n // 2):                                 # felloes, two spokes each
        a = np.linspace(i * 2 * tau / n + .008, (i + 1) * 2 * tau / n - .008, 7); t = vary(m, .95)
        o = m.rng.random(2) * 5
        ring = [(r - .012, w / 2), (r - .012, -w / 2), (r - .085, -w / 2 + .008), (r - .085, w / 2 - .008), (r - .012, w / 2)]
        for (r0, z0), (r1, z1) in zip(ring[:-1], ring[1:]):
            P = np.stack([np.stack([np.cos(a) * r0, np.sin(a) * r0, np.full(7, z0)], 1), np.stack([np.cos(a) * r1, np.sin(a) * r1, np.full(7, z1)], 1)], 1)
            UV = np.stack([np.repeat((a * r)[:, None], 2, 1) + o[0], np.repeat([[0, .07]], 7, 0) + o[1]], 2); m.grid(P, UV, "oak", t, True, .25, flip=True)
    m.lathe([(r - .012, -w / 2 - .002), (r, -w / 2 - .002), (r, w / 2 + .002), (r - .012, w / 2 + .002)], 30, "iron", vary(m, .8), (0, 0, 0), q, grime=.3)
    m.lathe([(.001, -.13), (.05, -.13), (.055, -.09), (.085, -.045), (.088, .045), (.055, .09), (.05, .13), (.001, .13)], 12, "oak", vary(m, .8), (0, 0, 0), q)
    for z in (-.075, .075): m.lathe([(.066, z - .012), (.071, z - .012), (.071, z + .012), (.066, z + .012)], 12, "iron", vary(m, .8), (0, 0, 0), q)
    for i in range(n):
        a = (i + .5) * tau / n; d = np.array([math.cos(a), math.sin(a), 0]); m.beam(d * .07, d * (r - .08), .03, .042, "oak", vary(m, 1.05), .002, (0, 0, 1), .012, 9)
    return m

def _wheel_at(m, seed, x, z, r, spokes=10): m.add(wheel(seed, r, spokes), (x, r, z), rot_y(pi / 2) @ rot_z(m.rng.uniform(0, 1)))

def cart(seed=0, load=None, L=1.9, w=1.15, r=.62):
    """Two wheels, shafts forward (+Z), resting on a prop. load: None, 'hay', 'sacks', 'barrels', 'stone', 'timber'."""
    m = Mesh(seed + 101); y = r + .10
    m.beam((-w / 2 - .22, r, 0), (w / 2 + .22, r, 0), .09, .09, tint=vary(m, .8))
    for s in (-1, 1):
        _wheel_at(m, seed + s, s * (w / 2 + .14), 0, r, 12)
        m.beam((s * (w / 2 - .06), y, -L / 2 - .1), (s * (w / 2 - .12), y - .02, L / 2 + 1.55), .075, .085, tint=vary(m, .9), rough=.008)
        for z in np.linspace(-L / 2 + .06, L / 2 - .06, 4): m.beam((s * (w / 2 - .02), y, z), (s * (w / 2 + .09), y + .46, z), .045, .05, tint=vary(m, .9))
        for k in range(3): m.box((s * (w / 2 + .005 + k * .032), y + .13 + k * .14, 0), (.022, .125, L), "oak", vary(m, 1.15), rot_z(-s * .22), .006, "z", .006, 3, .25)
    for i in range(7): m.box((-w / 2 + w / 7 * (i + .5), y + .055, 0), (w / 7 - .006, .026, L), "oak", vary(m, 1.1), None, .006, "z", .004, 3, .4)
    for z in (-L / 2, 0, L / 2): m.beam((-w / 2 - .02, y - .02, z), (w / 2 + .02, y - .02, z), .07, .07, tint=vary(m, .8))
    for k in range(3): m.box((0, y + .13 + k * .14, L / 2), (w + .04 + k * .06, .125, .022), "oak", vary(m, 1.15), None, .006, "x", .005, 1, .2)
    m.beam((0, 0, L / 2 + .8), (0, y - .03, L / 2 + .7), .05, .05, tint=vary(m, .8)); m.beam((-w / 2 + .1, y - .02, L / 2 + .7), (w / 2 - .1, y - .02, L / 2 + .7), .05, .05, tint=vary(m, .8))
    _load(m, load, w, L, y + .07, seed); return m

def _load(m, load, w, L, y, seed):
    if load == "hay": m.add(hay_heap(seed, w * .62, L * .52, .85), (0, y, 0))
    elif load == "sacks":
        for i in range(6): m.add(sack(seed + i, .6, .22, "slumped" if i % 2 else "tied"), (-w * .27 + (i % 2) * w * .54, y + (i // 4) * .34, -L * .32 + (i % 4 // 2) * L * .36 + (i // 4) * L * .16), rot_y(i * 1.3))
    elif load == "barrels":
        with coarse(.6): casks = [barrel(seed + i, .72, .25) for i in range(4)]
        for i in range(4): m.add(casks[i], (-w * .25 + (i % 2) * w * .5, y, -L * .27 + (i // 2) * L * .5), rot_y(i))
    elif load == "stone":
        for i in range(16): m.stone((-w * .33 + (i % 3) * w * .33, y + .13 + (i // 9) * .22, -L * .36 + (i % 9 // 3) * L * .34 + (i // 9) * .15), (w * .33, .24, L * .3), "rock", vary(m, 1.1), rot_y(m.rng.uniform(-.2, .2)), 2, .12, .8)
    elif load == "timber":
        for i in range(8): m.beam((-w * .33 + (i % 4) * w * .22, y + .08 + (i // 4) * .15, -L * .75), (-w * .33 + (i % 4) * w * .22 + m.rng.uniform(-.05, .05), y + .08 + (i // 4) * .15, L * .7), .13, .13, tint=vary(m, 1.3), rough=.01)

def wagon(seed=0, load=None, L=3.0, w=1.3):
    """Four wheels, a draw pole forward."""
    m = Mesh(seed + 111); y = .82
    for z, r in ((L * .33, .46), (-L * .33, .58)):
        m.beam((-w / 2 - .22, r, z), (w / 2 + .22, r, z), .10, .10, tint=vary(m, .75)); m.beam((-w / 2, (r + y) / 2, z), (w / 2, (r + y) / 2, z), .12, y - r - .02, tint=vary(m, .8))
        for s in (-1, 1): _wheel_at(m, seed + s + int(z), s * (w / 2 + .15), z, r, 10 if r < .5 else 12)
    m.beam((0, .5, -L * .33), (0, .46, L * .33), .08, .09, tint=vary(m, .75)); m.beam((0, .45, L * .33), (0, .16, L * .33 + 1.9), .07, .08, tint=vary(m, .9), rough=.01)
    for i in range(7): m.box((-w / 2 + w / 7 * (i + .5), y + .03, 0), (w / 7 - .007, .03, L), "oak", vary(m, 1.1), None, .006, "z", .006, 4, .4)
    for s in (-1, 1):
        for z in np.linspace(-L / 2 + .08, L / 2 - .08, 5): m.beam((s * (w / 2 + .01), y - .06, z), (s * (w / 2 + .12), y + .58, z), .05, .055, tint=vary(m, .85))
        for k in range(3): m.box((s * (w / 2 - .01 + k * .035), y + .14 + k * .18, 0), (.024, .16, L), "oak", vary(m, 1.15), rot_z(-s * .17), .006, "z", .008, 4, .25)
    for z in (-1, 1):
        for k in range(3): m.box((0, y + .14 + k * .18, z * L / 2), (w + .04 + k * .07, .16, .024), "oak", vary(m, 1.1), None, .006, "x", .006, 2, .2)
    _load(m, load, w, L * .92, y + .05, seed); return m

def handcart(seed=0, load=None):
    """A stallholder's barrow with two wheels and a pull bar."""
    m = cart(seed + 7, load, 1.15, .74, .40); return m

def wheelbarrow(seed=0, load=None):
    m = Mesh(seed + 121); m.add(wheel(seed, .22, 6, .05), (0, .22, .62), rot_y(pi / 2))
    m.beam((-.13, .22, .62), (.13, .22, .62), .03, .03, "iron", vary(m))
    for s in (-1, 1):
        m.beam((s * .10, .24, .66), (s * .30, .46, -.78), .045, .05, tint=vary(m, .95), rough=.006); m.beam((s * .25, .40, -.32), (s * .27, 0, -.40), .04, .045, tint=vary(m, .85))
    for i in range(4): m.box((-.17 + i * .113, .43 - .02, .02), (.108, .022, .66), "oak", vary(m, 1.15), rot_x(.13), .005, "z", .003, 1, .4)
    for s in (-1, 1): m.box((s * .27, .53, .02), (.02, .20, .68), "oak", vary(m, 1.1), rot_z(-s * .35) @ rot_x(.13), .005, "z", .004, 1, .2)
    m.box((0, .52, .36), (.52, .28, .02), "oak", vary(m, 1.1), rot_x(.4), .005, "x", .004, 1, .2)
    if load == "earth": blob(m, (0, .52, 0), (.46, .3, .6), "soil", tn(1.0), 6, 10, lump=.15, freq=3)
    elif load == "stone":
        for i in range(5): m.stone((-.1 + (i % 2) * .2, .55 + (i // 4) * .12, -.18 + (i // 2) * .19), (.21, .16, .2), "rock", vary(m, 1.1), rot_y(i))
    return m


# --- ladders, wood, hay, tools --------------------------------------------------------------------
def ladder(seed=0, h=3.2, w=.42):
    """Upright; lean it when you place it."""
    m = Mesh(seed + 131)
    for s in (-1, 1): m.beam((s * w / 2, 0, 0), (s * (w / 2 - .03), h, 0), .045, .06, tint=vary(m, 1.05), rough=.008, step=.7)
    n = int(h / .3)
    for i in range(n): m.tube([(-w / 2 - .02, .28 + i * .3, 0), (0, .275 + i * .3, 0), (w / 2 + .02, .28 + i * .3, 0)], .016, 6, "oak", vary(m, 1.2))
    return m

def log(seed=0, L=.34, r=.055, split=True):
    """One billet lying along x: a split quarter with bark on its back, or a round."""
    m = Mesh(seed + 141); X = np.array([-L / 2, L / 2]); k = 1.35 if split else 1.0
    a = np.linspace(.18 * pi, .82 * pi, 5) if split else np.linspace(0, tau, 8); w = 1 + .08 * m.rng.uniform(-1, 1, len(a))
    if not split: w[-1] = w[0]
    ring = np.stack([-np.cos(a) * w, np.sin(a) * w], 1) * r * k; P = np.stack([np.column_stack([np.full(len(a), x), ring[:, 1], ring[:, 0]]) for x in X]); o = m.rng.random(2) * 3
    m.grid(P, np.stack([np.repeat(X[:, None], len(a), 1) + o[0], np.repeat((a * r)[None], 2, 0) + o[1]], 2), "bark", vary(m), True, .05, flip=True)
    end = dye("#a5865d", "smooth", m.rng.uniform(.55, .95))
    if split:
        for e, z in ((0, -1), (-1, 1)): m.flat([P[0, e], P[1, e], [X[1], 0, 0], [X[0], 0, 0]], (0, -.4, z), "oak", vary(m, 1.9))
    for i, s in ((0, -1), (1, 1)): m.flat(np.vstack([[[X[i], 0, 0]], P[i]]) if split else P[i, :-1], (s, 0, 0), "smooth", end)
    return m

def firewood(seed=0, L=1.6, h=.9, d=.36, posts=True):
    """A split stack, billets end-on to +Z."""
    m = Mesh(seed + 151); kinds = [log(seed * 9 + i, d * (.9 + .15 * (i % 2)), .05 + .008 * (i % 3), i % 4 != 0) for i in range(7)]
    row = 0; y = .05
    while y < h:
        n = int(L / .125)
        for i in range(n):
            x = -L / 2 + L / n * (i + .5 + (.35 if row % 2 else -.05)); 
            if abs(x) > L / 2: continue
            top = h * (1 - .18 * abs(x / L * 2) ** 3) + .03 * math.sin(x * 7 + seed)
            if y > top: continue
            m.add(kinds[int(m.rng.integers(7))], (x, y, m.rng.uniform(-.025, .025)), rot_y(pi / 2) @ rot_x(m.rng.uniform(0, tau)))
        y += .098; row += 1
    if posts:
        for s in (-1, 1): m.beam((s * (L / 2 + .05), 0, 0), (s * (L / 2 + .07), h + .12, 0), .07, .07, tint=vary(m, .8)); 
    return m

def axe(seed=0, L=.8):
    """Head up, haft along y."""
    m = Mesh(seed + 161); y = np.linspace(0, L, 6); m.tube(np.stack([.012 * np.sin(y / L * 5), y, 0 * y], 1), [.02, .016, .014, .015, .016, .014], 7, "oak", vary(m, 1.5))
    P = [(-.035, -.03, .016), (.05, -.035, .012), (.15, -.085, .001), (.165, .0, .001), (.15, .07, .001), (.05, .03, .012), (-.035, .03, .016)]
    c = np.array([.02, 0]); 
    for s in (-1, 1):
        q = np.array([[x, y_ + L - .05, s * z] for x, y_, z in P]); k = np.array([.02, L - .05, s * .016]); T = np.stack([np.repeat(k[None], 7, 0), q, np.roll(q, -1, 0)], 1)
        if s < 0: T = T[:, ::-1]
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); m.tris(T, np.repeat(n[:, None], 3, 1), T[..., :2], "iron", vary(m, 1.3))
    q0 = np.array([[x, y_ + L - .05, z] for x, y_, z in P]); q1 = q0 * [1, 1, -1]; j = np.roll(np.arange(7), -1); T = np.concatenate([np.stack([q0, q1, q1[j]], 1), np.stack([q0, q1[j], q0[j]], 1)]); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); g = np.linalg.norm(n, axis=1) > 1e-9; m.tris(T[g], np.repeat((n[g] / np.linalg.norm(n[g], axis=1, keepdims=True))[:, None], 3, 1), T[g][..., :2], "iron", vary(m, 1.2))
    return m

def chopping_block(seed=0):
    m = Mesh(seed + 171); a = 14; w = 1 + .06 * m.rng.uniform(-1, 1, a)
    m.lathe([(.27, 0), (.25, .06), (.235, .3), (.23, .47)], a, "bark", vary(m), wobble=.05, grime=.3); m.lathe([(.232, .47), (.0001, .475)], a, "smooth", dye("#a57f52", v=.8), wobble=.05)
    q = Mesh(3); ax = axe(seed, .75); q.add(ax, (0, -.70, 0)); m.add(q, (-.10, .53, 0), rot_y(.5) @ rot_z(-1.18))      # edge bitten into the top
    for i in range(3): m.add(log(seed + i, .33, .05), (.42 + .05 * i, .05, -.12 + i * .16), rot_y(.4 * i + 1) @ rot_x(i))
    for i in range(7): m.box((m.rng.uniform(-.5, .5), .006, m.rng.uniform(.25, .5)), (.06, .006, .03), "oak", vary(m, 2.0), rot_y(i), .002)
    return m

def hay_bale(seed=0):
    m = Mesh(seed + 181); m.box((0, .21, 0), (.92, .42, .46), "straw", dye("#b89c60", "straw", 1.0), None, .05, "x", .03, 3, .1)
    for x in (-.25, .25): rope(m, [(x, 0, -.24), (x, .43, -.235), (x, .435, .235), (x, 0, .24)], .008)
    _wisps(m, 26, (.5, .42, .25)); return m

def _wisps(m, n, half, tint=None):
    """Loose straws standing off a surface."""
    for i in range(n):
        f = m.rng.integers(3); p = m.rng.uniform(-1, 1, 3) * np.array(half); p[1] = m.rng.uniform(.02, half[1])
        if f == 0: p[0] = np.sign(p[0]) * half[0]
        elif f == 1: p[2] = np.sign(p[2]) * half[2]
        else: p[1] = half[1]
        d = unit(m.rng.normal(size=3) + [0, .2, 0]); L = m.rng.uniform(.06, .16); s = unit(np.cross(d, [.3, .7, .2])) * .003
        m.tris([[p - s, p + s, p + d * L], [p + s, p - s, p + d * L]], np.broadcast_to([0, 1.0, 0], (2, 3, 3)), np.zeros((2, 3, 2)), "smooth", dye("#bfa468", v=m.rng.uniform(.6, 1.2)) if tint is None else tint)

def hay_heap(seed=0, rx=.8, rz=.8, h=.7):
    m = Mesh(seed + 191); blob(m, (0, h * .22, 0), (rx * 2, h * 1.55, rz * 2), "straw", dye("#b39860", "straw"), 9, 16, lambda D, P: P * [1, 1, 1] * np.where(P[..., 1:2] < -h * .22, 0, 1) + np.where(P[..., 1:2] < -h * .22, P * [1, 0, 1] - [0, h * .22, 0], 0), .22, 2.6)
    for i in range(int(60 * rx * rz / .64)):
        a, e = m.rng.uniform(0, tau), m.rng.uniform(.1, 1.45); p = np.array([math.cos(a) * math.cos(e) * rx, h * .22 + math.sin(e) * h * .75, math.sin(a) * math.cos(e) * rz]); d = unit(p * [1, .7, 1] + m.rng.normal(size=3) * .5); s = unit(np.cross(d, [.3, .7, .2])) * .003; L = m.rng.uniform(.08, .2)
        m.tris([[p - s, p + s, p + d * L], [p + s, p - s, p + d * L]], np.broadcast_to([0, 1.0, 0], (2, 3, 3)), np.zeros((2, 3, 2)), "smooth", dye("#bfa468", v=m.rng.uniform(.6, 1.2)))
    return m

def _haft(m, L, r=.016, v=1.5):
    y = np.linspace(0, L, 5); m.tube(np.stack([.006 * np.sin(y * 3 + m.seed), y, .004 * np.cos(y * 2)], 1), [r * 1.05, r, r, r, r * .95], 7, "oak", vary(m, v))

def broom(seed=0):
    m = Mesh(seed + 201); 
    with m.push((0, .32, 0)): _haft(m, 1.05, .014)
    nb = few(46)
    for i in range(nb):
        a = i * 2.4; q = math.sqrt((i + .5) / nb); m.tube([(math.cos(a) * q * .028, .42, math.sin(a) * q * .028), (math.cos(a) * q * .05, .22, math.sin(a) * q * .05), (math.cos(a) * q * .11 + m.rng.uniform(-.01, .01), m.rng.uniform(0, .03), math.sin(a) * q * .07)], [.004, .003, .001] if nb > 40 else [.007, .006, .002], 3, "oak", vary(m, .9), caps=False)
    for y in (.33, .39): hoop(m, .034, y, .014, .003, "linen", dye(BURLAP, "linen"), 8)
    return m

def _blade(m, rows, skin="iron", tint=None, scale=(1, 1)):
    """A thin dished sheet from rows of (y, halfwidth, dish)."""
    R = np.array(rows, float); X = np.linspace(-1, 1, 5); P = np.stack([np.stack([X * w, np.full(5, y), -d * (1 - X * X)], 1) for y, w, d in R]); m.cloth(P, .004, skin, vary(m, 1.2) if tint is None else tint)

def shovel(seed=0):
    """Blade down."""
    m = Mesh(seed + 211)
    with m.push((0, .26, 0)): _haft(m, .95)
    _blade(m, [(0, .03, .004), (.05, .085, .012), (.16, .105, .02), (.27, .10, .022), (.30, .085, .02)]); m.lathe([(.02, .24), (.024, .27), (.021, .42)], 8, "iron", vary(m, .9)); m.tube([(-.06, 1.215, 0), (0, 1.22, 0), (.06, 1.215, 0)], .015, 7, "oak", vary(m, 1.4)); return m

def pick(seed=0):
    m = Mesh(seed + 221); _haft(m, .95, .018); x = np.linspace(-.3, .3, 9)
    m.tube(np.stack([x, .90 - .5 * x * x * 1.6, 0 * x], 1), [.003, .011, .015, .019, .024, .019, .015, .012, .008], 6, "iron", vary(m, 1.1)); return m

def rake(seed=0):
    m = Mesh(seed + 231); _haft(m, 1.55, .014)
    with m.push((0, 0, 0)):
        m.box((0, 1.55, 0), (.56, .035, .035), "oak", vary(m, 1.2), None, .006, "x")
        for i in range(9): m.beam((-.24 + i * .06, 1.55, 0), (-.24 + i * .06, 1.545, .09), .012, .012, tint=vary(m, 1.4), bevel=.003)
    for s in (-1, 1): m.tube([(s * .2, 1.54, 0), (0, 1.25, 0)], .007, 5, "oak", vary(m, 1.2), caps=False)
    return m

def hayfork(seed=0):
    m = Mesh(seed + 236); _haft(m, 1.45, .015)
    for s in (-1, 0, 1): m.tube([(0, 1.42, 0), (s * .07, 1.5, .01), (s * .10, 1.62, .03), (s * .09, 1.80, .02)], [.012, .010, .008, .002], 5, "oak", vary(m, 1.3), caps=False)
    return m

def hammer(seed=0, L=.32, big=False):
    """Haft along y, head on top."""
    m = Mesh(seed + 241); k = 1.7 if big else 1; _haft(m, L * k, .013 * k); y = L * k
    m.box((0, y, 0), (.11 * k, .036 * k, .036 * k), "iron", vary(m, 1.0), None, .006); m.box((.058 * k, y, 0), (.014 * k, .042 * k, .042 * k), "iron", vary(m, 1.4), None, .005); return m

def saw(seed=0, L=.62):
    """A frame saw lying in the x-y plane."""
    m = Mesh(seed + 251); m.box((0, 0, 0), (L, .035, .0025), "iron", vary(m, 1.5), None, .001); m.beam((-L / 2, .15, 0), (L / 2, .15, 0), .018, .024, tint=vary(m, 1.3), bevel=.005)
    for s in (-1, 1): m.beam((s * L / 2, -.05, 0), (s * (L / 2 + .015), .31, 0), .022, .03, tint=vary(m, 1.3), bevel=.006)
    for k in (-1, 1): rope(m, [(-L / 2, .28, k * .004), (0, .275, -k * .004), (L / 2, .28, k * .004)], .004)
    m.box((0, .235, 0), (.012, .10, .012), tint=vary(m, 1.4), bevel=.003); return m

def tongs(seed=0, L=.55):
    m = Mesh(seed + 256)
    for s in (-1, 1): m.tube([(s * .035, 0, 0), (s * .025, L * .45, 0), (0, L * .72, s * .006), (-s * .03, L * .84, 0), (-s * .008, L, 0)], [.006, .006, .008, .007, .006], 5, "iron", vary(m, .9))
    return m

def tool_rack(seed=0, w=1.7, kind="farm"):
    """A peg rail to hang on a wall behind it (back at z=0), tools standing on the floor. kind: 'farm', 'smith', 'wood'."""
    m = Mesh(seed + 261); m.box((0, 1.38, .025), (w, .10, .035), "oak", vary(m, .9), None, .008, "x", .004, 2); n = 6
    tools = {"farm": [shovel, rake, hayfork, pick, broom, axe], "smith": [tongs, hammer, tongs, hammer, tongs, hammer], "wood": [axe, saw, hammer, shovel, saw, axe]}[kind]
    for i in range(n):
        x = -w / 2 + w / n * (i + .5); f = tools[i]; m.tube([(x - .03, 1.38, .04), (x - .03, 1.385, .10), (x - .03, 1.40, .115)], .008, 5, "oak", vary(m, 1.2)); q = f(seed + i)
        if f in (hammer, tongs, saw, axe): m.add(q, (x, {hammer: 1.10, tongs: .92, saw: 1.12, axe: .72}[f], .10), rot_z(m.rng.uniform(-.05, .05)) @ rot_y(0 if f is not saw else 0), .9 if f is not saw else .40)
        else: m.add(q, (x, .0, .24), rot_x(-.14) @ rot_z(m.rng.uniform(-.05, .05)))
    return m


# --- food ------------------------------------------------------------------------------------------
def apple(seed=0):
    m = Mesh(seed + 301); red, grn = dye("#a3271f"), dye("#b9b04a"); s = .078 * m.rng.uniform(.88, 1.12)
    def fn(D, P): d = np.exp(-(D[..., 0] ** 2 + D[..., 2] ** 2) * 14); P = P.copy(); P[..., 1] -= np.sign(D[..., 1]) * d * s * .22; return P
    blob(m, (0, s * .47, 0), s, "smooth", lambda D: shades(D, red, grn, 1.3, seed, .5, .8), 5, 8, fn, .04)
    if LOW > .8: m.tube([(0, s * .75, 0), (.004, s * 1.12, 0)], .002, 3, "oak", tn(.6), caps=False)
    return m

def pear(seed=0):
    m = Mesh(seed + 303); s = .075
    blob(m, (0, s * .55, 0), (s, s * 1.35, s), "smooth", lambda D: shades(D, dye("#a9a13a"), dye("#8d6a2c"), 2, seed), 7, 9, lambda D, P: P * np.stack([1 - .38 * np.clip(D[..., 1], 0, 1), np.ones(D.shape[:2]), 1 - .38 * np.clip(D[..., 1], 0, 1)], 2)); m.tube([(0, s * 1.15, 0), (.006, s * 1.45, 0)], .002, 3, "oak", tn(.6), caps=False); return m

def onion(seed=0):
    m = Mesh(seed + 305); s = .072 * m.rng.uniform(.9, 1.15)
    m.lathe([(.0002, 0), (s * .3, .004), (s * .5, s * .35), (s * .47, s * .6), (s * .2, s * .86), (s * .07, s * 1.05), (s * .05, s * 1.35)], 9, "smooth", dye("#b9803a", v=m.rng.uniform(.8, 1.1)), hard=80); return m

def turnip(seed=0):
    m = Mesh(seed + 307); s = .09
    blob(m, (0, s * .4, 0), (s, s * .85, s), "smooth", lambda D: np.where(D[..., 1:2] > .25, dye("#7d3f63"), dye("#e8dcc6")), 7, 9)
    for i in range(4): a = i * 1.6; leaf(m, (0, s * .75, 0), (math.cos(a) * .6, 1, math.sin(a) * .6), .11, .035, .5)
    return m

def cabbage(seed=0):
    m = Mesh(seed + 309); s = .19 * m.rng.uniform(.9, 1.1); g = dye("#8fa557"); blob(m, (0, s * .47, 0), (s * .8, s * .8, s * .8), "smooth", lambda D: shades(D, g, dye("#c5cf93"), 2.2, seed), 5, 8, lump=.05)
    k = 4 if LOW > .8 else 3
    for i in range(7):
        a = i * 2.4; U, V = np.meshgrid(np.linspace(0, 1, k), np.linspace(-1, 1, k + 1), indexing="ij"); el = -.95 + U * (1.75 if i > 3 else 1.30); w = .66 * np.sin(np.clip(U * .8 + .22, 0, 1) * pi) ** .7
        rr = s * .43 * (1.05 + .20 * U * U * (1.5 if i < 4 else .7) + .04 * np.sin(V * 9 + i) * U); az = a + V * w; P = np.stack([np.cos(az) * np.cos(el) * rr, s * .47 + np.sin(el) * rr, np.sin(az) * np.cos(el) * rr], 2); T = dye("#5f7f3c" if i < 4 else "#7f9a4c", v=m.rng.uniform(.8, 1.1)); T = np.repeat(np.repeat(T[None, None], k, 0), k + 1, 1) * (1 + .22 * np.exp(-(V / .25) ** 2))[..., None]
        for f in ((True, False) if LOW > .8 else (True,)): m.grid(P * [1, 1, 1], np.stack([U, V], 2) * .1, "smooth", np.clip(T, 0, 1), flip=f == (np.cross(P[1, 1] - P[0, 1], P[0, 2] - P[0, 1]) @ [math.cos(a), 0, math.sin(a)] < 0))
    return m

def carrot(seed=0):
    """Lying along z, leaves to -z."""
    m = Mesh(seed + 311); L = .19 * m.rng.uniform(.85, 1.1); q = rot_x(pi / 2)
    m.lathe([(.0002, -L * .5), (.013, -L * .48), (.017, -L * .35), (.013, L * .05), (.006, L * .42), (.0002, L * .5)], 7, "smooth", dye("#cf6a1f", v=m.rng.uniform(.8, 1.05)), (0, .016, 0), q, hard=80)
    for i in range(3): leaf(m, (0, .016, -L * .48), (m.rng.uniform(-.5, .5), m.rng.uniform(.0, .5), -1), .13, .03, .5, dye("#5d7a33"), n=2)
    return m

def leek(seed=0):
    m = Mesh(seed + 313); m.tube([(0, .02, .24), (0, .02, .1), (0, .021, -.04), (0, .022, -.1)], [.017, .015, .015, .014], 7, "smooth", dye("#e6e3cb"))
    for i in range(4): leaf(m, (0, .022, -.08), ((i - 1.5) * .16, .12 * (i % 2), -1), .24, .036, .12, dye("#53743a", v=m.rng.uniform(.8, 1.1)), .5, 2)
    return m

def pumpkin(seed=0):
    m = Mesh(seed + 315); s = .24 * m.rng.uniform(.85, 1.15); ang = np.linspace(0, tau, 25); rib = .92 + .08 * np.abs(np.cos(ang * 4)) ** .6
    prof = [(.0002, .05), (.28, .01), (.46, .16), (.5, .34), (.44, .53), (.26, .64), (.0002, .60)]; P = np.stack([np.stack([np.cos(ang) * q * rib * s, np.full(25, y * s), np.sin(ang) * q * rib * s], 1) for q, y in prof])
    m.grid(P, np.stack([np.repeat((ang * s)[None], 7, 0), np.repeat(np.linspace(0, .3, 7)[:, None], 25, 1)], 2), "smooth", dye("#c76f22", v=m.rng.uniform(.75, 1.05)), closed=True); m.tube([(0, s * .58, 0), (.008, s * .72, 0), (.03, s * .78, 0)], [.018, .012, .014], 6, "smooth", dye("#77713a")); return m

def egg(seed=0):
    m = Mesh(seed + 317); s = .046; blob(m, (0, s * .5, 0), (s, s, s * 1.3), "smooth", dye(["#e9dcc4", "#d3a67c", "#efe8da"][seed % 3]), 5, 8, lump=0); return m

def loaf(seed=0, kind=None):
    """kind: 'round' with a cross, 'long' with slashes, 'bun'."""
    m = Mesh(seed + 319); kind = kind or ["round", "long", "round"][seed % 3]; w, h, d = {"round": (.21, .10, .21), "long": (.14, .085, .32), "bun": (.10, .06, .10)}[kind]
    crust, pale, flour = dye("#9c5a24", "crust", 1.0), dye("#e3bd83", "crust", 1.1), dye("#c58f4e", "crust")
    def cut(D):
        x, z = D[..., 0], D[..., 2]; up = np.clip(D[..., 1] * 2.2, 0, 1)
        if kind == "round": k = np.maximum(np.exp(-(x / .10) ** 2), np.exp(-(z / .10) ** 2)) * (np.hypot(x, z) < .8)
        elif kind == "long": s_ = (z * 2.6 + x * .9); k = np.exp(-((s_ - np.round(s_)) / .16) ** 2) * (np.abs(z) < .82)
        else: k = 0 * x
        return k * up
    def fn(D, P):
        P = P.copy(); P[..., 1] = np.where(P[..., 1] < 0, P[..., 1] * .35, P[..., 1]); P[..., 1] -= cut(D) * h * .10; P[..., 1] += h * .175; return P
    def col(D): k = cut(D)[..., None]; b = shades(D, crust, flour, 2.4, seed, .35, .75); b = np.where(D[..., 1:2] < -.2, crust * .8, b); return b * (1 - k) + pale * k
    r, s_ = (12, 18) if kind != "bun" else (5, 9); blob(m, (0, 0, 0), (w, h * 1.65, d), "crust", col, r if kind == "round" else 10, s_ if kind == "round" else 20, fn, .05); return m

def bread_cut(seed=0):
    """A loaf with its end cut off and two slices beside it, on a board."""
    m = Mesh(seed + 321); m.box((0, .011, 0), (.36, .022, .22), "oak", vary(m, 1.5), None, .006, "x"); crumb, crust = dye("#ead2a4", "crust", 1.1), dye("#9c5a24", "crust")
    a = np.linspace(-.25, pi + .25, 11); ring = np.stack([np.cos(a) * .06, .035 + np.sin(a) * .05], 1); ring[:, 1] = np.maximum(ring[:, 1], .023)
    def slice_(x0, x1, R=np.eye(3), at=(0, 0, 0)):
        with m.push(at, R):
            X = [x0, x1]; P = np.stack([np.column_stack([np.full(11, x), ring[:, 1], ring[:, 0]]) for x in X]); m.grid(P, np.stack([np.repeat(np.array(X)[:, None], 11, 1), np.repeat(a[None] * .06, 2, 0)], 2), "crust", crust, True)
            for i, s in ((0, -1), (1, 1)):
                q = np.array([X[i], .055, 0]); T = np.stack([np.repeat(q[None], 10, 0), P[i, :-1], P[i, 1:]], 1); n = np.cross(T[0, 1] - T[0, 0], T[0, 2] - T[0, 0]); T = T[:, ::-1] if n[0] * s < 0 else T; m.tris(T, np.broadcast_to([s, 0, 0], T.shape), T[..., [2, 1]], "crust", crumb)
    slice_(-.15, .02); slice_(-.007, .007, rot_z(-1.1), (.055, .012, 0)); slice_(-.007, .007, rot_z(-1.35), (.09, .015, .005)); m.add(knife(seed), (.02, .03, .13), rot_y(.2)); return m

def knife(seed=0, L=.24):
    """Lying along x."""
    m = Mesh(seed + 323); m.panel([(-.02, -.012), (L * .55, -.012), (L * .62, .0), (L * .5, .010), (-.02, .010)], .002, "iron", vary(m, 2.0), (0, .006, 0), rot_x(-pi / 2)); m.tube([(-.02, .008, 0), (-.06, .009, 0), (-.11, .008, 0)], [.008, .010, .008], 6, "oak", vary(m, .8)); return m

def cheese(seed=0, cut=True, r=.13, h=.08):
    m = Mesh(seed + 325); n = 18; a = np.linspace(.0, tau * (.84 if cut else 1), n + 1); rind, body = dye("#c08a37", "crust"), dye("#e8c66e", "smooth")
    prof = [(r - .008, 0), (r, .012), (r, h - .012), (r - .008, h)]; P = np.stack([np.stack([np.cos(a) * q, np.full(n + 1, y), np.sin(a) * q], 1) for q, y in prof]); m.grid(P, np.stack([np.repeat((a * r)[None], 4, 0), np.repeat(np.array([0, .01, h, h + .01])[:, None], n + 1, 1)], 2), "crust", rind)
    T = np.stack([np.repeat([[0, h, 0]], n, 0), P[-1, 1:], P[-1, :-1]], 1); m.tris(T, np.broadcast_to([0, 1.0, 0], T.shape), T[..., [0, 2]], "crust", rind)
    if cut:
        for k, s in ((0, -1), (n, 1)):
            e = np.array([[0, 0, 0], P[0, k], P[1, k], P[2, k], P[3, k], [0, h, 0]]); c = e.mean(0); T = np.stack([np.repeat(c[None], 6, 0), e, np.roll(e, -1, 0)], 1); nn = np.array([-math.sin(a[k]), 0, math.cos(a[k])]) * s; f = np.cross(T[0, 1] - T[0, 0], T[0, 2] - T[0, 0]); T = T[:, ::-1] if f @ nn < 0 else T; m.tris(T, np.broadcast_to(nn, T.shape), T[..., [0, 1]], "smooth", body)
    return m

def ham(seed=0, hang=False):
    """On its side along x, or hanging from its knuckle at the origin."""
    m = Mesh(seed + 327); skin_, fat = dye("#8a4526"), dye("#d9b48c")
    def fn(D, P): t = np.clip(P[..., 0] / .17 * .5 + .5, 0, 1); k = 1 - .62 * t ** 1.6; return P * np.stack([np.ones_like(k), k, k], 2)
    blob(m, (0, .085, 0), (.34, .17, .2), "smooth", lambda D: shades(D, skin_, fat, 1.6, seed, .5, .75), 8, 12, fn, .06, rot=rot_z(0)); m.tube([(.15, .085, 0), (.2, .085, 0), (.215, .088, 0)], [.018, .014, .018], 6, "smooth", dye("#e6d9bd"))
    if hang: o = Mesh(1); o.add(m, (-.085, -.36, 0), rot_z(pi / 2)); rope(o, [(0, -.16, 0), (0, 0, 0)], .005); return o
    return m

def sausages(seed=0, n=6, w=.34):
    """A string of links hanging between two hooks at y=0."""
    m = Mesh(seed + 329); x = np.linspace(-w / 2, w / 2, n + 1); y = -.24 * (1 - (x / (w / 2)) ** 2)
    for i in range(n):
        a, b = np.array([x[i], y[i], 0]), np.array([x[i + 1], y[i + 1], 0]); c = (a + b) / 2 + [0, -.015, 0]; m.tube([a, a * .8 + b * .2 + [0, -.006, 0], c, a * .2 + b * .8 + [0, -.006, 0], b], [.004, .017, .019, .017, .004], 7, "smooth", dye("#8c3a26", v=m.rng.uniform(.8, 1.1)), caps=False)
    return m

def fish(seed=0, L=.32):
    """Lying on its side along z, head to +Z."""
    m = Mesh(seed + 331); z = np.linspace(L / 2, -L / 2, 9); hh = np.array([.004, .020, .031, .035, .033, .026, .016, .009, .012]); ang = np.linspace(0, tau, 9); back, belly = dye("#4d6068"), dye("#cfd3cd")
    if LOW < .8: ang = np.linspace(0, tau, 7)
    e = len(ang); P = np.zeros((9, e, 3))
    for i in range(9): P[i] = np.stack([np.cos(ang) * hh[i], .014 + np.sin(ang) * hh[i] * .42, np.full(e, z[i])], 1)
    P[..., 1] = np.maximum(P[..., 1], .002); t = np.clip(.5 + np.cos(ang) * .9, 0, 1)[None, :, None] * back + np.clip(.5 - np.cos(ang) * .9, 0, 1)[None, :, None] * belly
    m.grid(P, np.stack([np.repeat(z[:, None], e, 1), np.repeat((ang * .03)[None], 9, 0)], 2), "smooth", np.repeat(t, 9, 0), closed=True, flip=False)
    m.panel([(-.004, 0), (.034, -.045), (.012, -.035), (-.012, -.035), (-.034, -.045)][::1], .002, "smooth", dye("#5d6f74"), (0, .013, -L / 2), rot_x(-pi / 2) @ rot_z(pi) @ rot_z(pi) @ np.diag([1, 1, 1])); m.panel([(0, 0), (.03, .02), (.02, .05), (0, .055)], .002, "smooth", dye("#5d6f74"), (.030, .013, .0), rot_x(-pi / 2))
    for s in (1,): m.lathe([(.005, 0), (.0002, .0015)], 6, "smooth", dye("#111111"), (.008, .0235, L / 2 - .028))
    return m

def pie(seed=0, r=.12):
    m = Mesh(seed + 333); m.lathe([(.0002, 0), (r * .8, 0), (r, .045), (r * 1.02, .047), (r * .97, .044)], 16, "clay", vary(m, 1.0))
    g = dye("#c78a43", "crust"); a = np.linspace(0, tau, 33); P = np.stack([np.stack([np.cos(a) * q * (1 + .02 * np.cos(a * 16) * k), np.full(33, y) + .003 * np.cos(a * 16) * k, np.sin(a) * q * (1 + .02 * np.cos(a * 16) * k)], 1) for q, y, k in ((r * 1.02, .044, 1), (r * 1.0, .056, 1), (r * .9, .05, 0), (r * .5, .062, 0), (.0003, .066, 0))])
    m.grid(P, np.stack([P[..., 0], P[..., 2]], 2), "crust", g, closed=True)
    for i in range(3): leaf(m, (0, .067, 0), (math.cos(i * 2.1), .02, math.sin(i * 2.1)), .05, .028, .2, dye("#b3712f", "crust"), skin="crust", n=2)
    return m


# --- pots, plates, drink -----------------------------------------------------------------------------
def _handle(m, r, y0, y1, out=.035, t=.006, skin="clay", tint=None, side=0.0):
    a = np.linspace(-pi / 2, pi / 2, 7); c, h = (y0 + y1) / 2, (y1 - y0) / 2; P = np.stack([r - .004 + np.cos(a) * out, c + np.sin(a) * h, 0 * a], 1) @ rot_y(side).T; m.tube(P, t, 6, skin, tn() if tint is None else tint, caps=False)

def mug(seed=0, kind="wood", full=True):
    """kind: 'wood' (little staved mug), 'clay', 'pewter'."""
    m = Mesh(seed + 341); r, h = .042, .11
    if kind == "wood":
        t = vary(m, 1.2); m.lathe([(.0002, 0), (r * 1.05, 0), (r, h), (r - .006, h), (r - .008, h * .78)], 9, "oak", t, smooth=False)
        for y in (.022, .085): hoop(m, r * (1.05 - .05 * y / h), y, .012, .002, segs=9)
        m.box((r + .03, h * .55, 0), (.012, .075, .012), "oak", t, None, .003); 
        for y in (.028, .092): m.box((r + .014, y, 0), (.03, .012, .012), "oak", t, None, .003)
    else:
        sk, t = ("brass", dye(PEWTER, "brass")) if kind == "pewter" else ("clay", vary(m, 1.1)); m.lathe([(.0002, 0), (r * 1.1, 0), (r * 1.1, .008), (r * .95, .02), (r, h * .6), (r * .92, h), (r * .8, h - .001), (r * .82, h * .78)], 12, sk, t); _handle(m, r * .95, h * .25, h * .82, .03, .005, sk, t)
    if full: m.lathe([(r * .85, h * .86), (.0002, h * .875)], 9, "smooth", dye("#e9dcc0"))
    return m

def tankard(seed=0): return mug(seed, "pewter")

def jug(seed=0, h=.24, glaze=None):
    """Earthenware with a dipped glaze over the shoulder. glaze: a colour or None."""
    m = Mesh(seed + 343); g = glaze or [None, "#6b7d4a", "#7a4a24", "#b99b5e"][seed % 4]; k = h / .24; low = [(.0002, 0), (.055 * k, 0), (.062 * k, .012 * k), (.085 * k, .07 * k), (.088 * k, .10 * k)]; up = [(.088 * k, .10 * k), (.078 * k, .14 * k), (.05 * k, .18 * k), (.044 * k, .205 * k), (.052 * k, .24 * k), (.045 * k, .238 * k), (.036 * k, .20 * k)]
    t = vary(m, 1.1); m.lathe(low, 14, "clay", t, hard=80); m.lathe(up, 14, "clay" if g is None else "smooth", t if g is None else dye(g), hard=80); _handle(m, .055 * k, .11 * k, .225 * k, .055 * k, .009 * k, "clay" if g is None else "smooth", t if g is None else dye(g)); return m

def pot(seed=0, r=.13, h=.2, lid=False, glaze=None):
    m = Mesh(seed + 345); t = vary(m, 1.1) if glaze is None else dye(glaze); sk = "clay" if glaze is None else "smooth"; m.lathe([(.0002, 0), (r * .6, 0), (r * .92, h * .3), (r, h * .55), (r * .84, h * .85), (r * .88, h), (r * .76, h * .99), (r * .72, h * .8), (r * .8, h * .55), (.0002, h * .5)], 14, sk, t, hard=70)
    if lid: m.lathe([(r * .9, h), (r * .9, h + .012), (r * .3, h + .035), (r * .1, h + .04), (r * .15, h + .065), (.0002, h + .07)], 12, sk, t)
    return m

def bottle(seed=0, colour=None, h=.27, lying=False):
    m = Mesh(seed + 347); c = colour or ["#28402c", "#4a2418", "#6e4a1c", "#27343a"][seed % 4]; k = h / .27; m.lathe([(.0002, .002), (.038 * k, 0), (.042 * k, .01 * k), (.042 * k, .13 * k), (.030 * k, .165 * k), (.0155 * k, .19 * k), (.0145 * k, .25 * k), (.018 * k, .252 * k), (.018 * k, .262 * k), (.011 * k, .264 * k)], 10, "smooth", dye(c), hard=60)
    m.lathe([(.011 * k, .262 * k), (.010 * k, .275 * k), (.0002, .276 * k)], 6, "smooth", dye("#a5805a"));
    if seed % 3 == 0: m.lathe([(.0425 * k, .045 * k), (.0425 * k, .10 * k)], 10, "smooth", dye("#d9cba6"))
    if lying: o = Mesh(1); o.add(m, (0, .042 * k, -h / 2), rot_x(pi / 2)); return o
    return m

def plate(seed=0, kind="pewter", r=.115):
    m = Mesh(seed + 349); sk, t = {"pewter": ("brass", dye(PEWTER, "brass")), "clay": ("clay", vary(m, 1.1)), "wood": ("oak", vary(m, 1.5))}[kind]; m.lathe([(.0002, 0), (r * .62, 0), (r, .014), (r, .018), (r * .66, .006), (.0002, .006)], 14, sk, t); return m

def bowl(seed=0, kind="wood", fill=None, r=.08):
    """fill: None, 'stew', 'porridge', 'apples'."""
    m = Mesh(seed + 351); sk, t = {"wood": ("oak", vary(m, 1.4)), "clay": ("clay", vary(m, 1.1)), "pewter": ("brass", dye(PEWTER, "brass"))}[kind]; h = r * .72; m.lathe([(.0002, 0), (r * .5, 0), (r * .55, .006), (r * .9, h * .5), (r, h), (r * .93, h), (r * .8, h * .5), (.0002, h * .28)], 14, sk, t, hard=75)
    if fill in ("stew", "porridge"):
        disc(m, h * .72, r * .90, "smooth", dye("#6e3f1c" if fill == "stew" else "#d9c59a"), 14)
        if fill == "stew":
            for i in range(7): a = i * 2.4; q = r * .62 * math.sqrt((i + .5) / 7); m.stone((math.cos(a) * q, h * .73, math.sin(a) * q), (.022, .016, .020), "smooth", dye(["#c8702a", "#7a4a2c", "#d8bf85", "#6b7f3a"][i % 4]), rot_y(a), 2)
            m.add(spoon(seed), (r * .55, h * .9, 0), rot_z(.45))
    elif fill: _heap(m, fill, r * 1.1, h * .55, h * 1.6, seed)
    return m

def spoon(seed=0, L=.17):
    """Along +x, bowl of the spoon at the origin."""
    m = Mesh(seed + 353); m.tube([(.012, .002, 0), (L * .5, .006, 0), (L, .004, 0)], [.004, .0035, .005], 5, "oak", vary(m, 1.5)); blob(m, (-.012, 0, 0), (.05, .014, .034), "oak", vary(m, 1.4), 3, 7, lump=0); return m

def trencher(seed=0, food="stew"):
    """A meal on a board. food: 'stew', 'ham', 'cheese', 'pie', 'eaten'."""
    m = Mesh(seed + 355); m.lathe([(.0002, 0), (.135, 0), (.14, .012), (.13, .017), (.122, .012), (.0002, .012)], 16, "oak", vary(m, 1.4)); y = .013
    if food == "stew": m.add(bowl(seed, "wood", "stew", .075), (-.03, y, 0)); m.add(loaf(seed, "bun"), (.075, y, .05))
    elif food == "ham":
        for i in range(3): blob(m, (-.03 + i * .02, y + .006 + i * .005, -.02 + i * .012), (.11, .008, .085), "smooth", lambda D: np.where(np.hypot(D[..., 0:1], D[..., 2:3]) > .9, dye("#e8cdaa"), dye("#b4574a")), 4, 10, lump=.05, rot=rot_z(.08))
        m.add(loaf(seed, "bun"), (.07, y, .06)); m.add(knife(seed), (.0, y, .10), rot_y(.3)); m.add(onion(seed), (-.07, y, -.07), None, .6)
    elif food == "cheese": m.add(cheese(seed, True, .06, .04), (-.02, y, -.01), rot_y(1)); m.add(loaf(seed, "bun"), (.07, y, .05)); m.add(apple(seed), (-.06, y, .07), None, .85)
    elif food == "pie": m.add(pie(seed, .085), (0, y, 0))
    elif food == "eaten":
        for i in range(6): m.stone((m.rng.uniform(-.08, .08), y + .003, m.rng.uniform(-.08, .08)), (.016, .008, .013), "crust", dye("#c99858", "crust"), None, 2)
        m.tube([(-.05, y + .008, 0), (.0, y + .010, .01), (.05, y + .008, .02)], [.009, .005, .008], 5, "smooth", dye("#e4d8bd"))
    return m


# --- tables, seats, beds ---------------------------------------------------------------------------------
def table(seed=0, L=2.45, w=1.28, h=.865, v=1.0):
    """Plank top on four square legs with stretchers; long side along z."""
    m = Mesh(seed + 401); n = max(4, round(w / .24))
    for i in range(n): m.box((-w / 2 + w / n * (i + .5), h - .024, m.rng.uniform(-.008, .008)), (w / n - .004, .048, L), "oak", vary(m, v * 1.15), None, .008, "z", .004, max(1, round(L / .7)), .12)
    for z in (-1, 1): m.box((0, h - .066, z * (L / 2 - .16)), (w - .10, .04, .10), "oak", vary(m, v * .85), None, .008, "x"); nails(m, [(-w / 2 + w / n * (i + .5) + .03, h, z * (L / 2 - .16)) for i in range(n)], .009, "y")
    lx, lz = w / 2 - .13, L / 2 - .16
    for x in (-1, 1):
        for z in (-1, 1): m.beam((x * lx, 0, z * lz), (x * lx, h - .05, z * lz), .095, .095, tint=vary(m, v * .85), rough=.004, grime=.25)
        m.beam((x * lx, h - .115, -lz), (x * lx, h - .115, lz), .035, .11, tint=vary(m, v * .85), rough=.004)
    for z in (-1, 1): m.beam((-lx, .16, z * lz), (lx, .16, z * lz), .05, .07, tint=vary(m, v * .8), rough=.004)
    m.beam((0, .16, -lz), (0, .16, lz), .05, .07, tint=vary(m, v * .8), rough=.006); return m

def trestle(seed=0, L=2.45, w=1.28, h=.865, v=1.0):
    """A long board on X-shaped trestles pegged to a stretcher, long side along z."""
    m = Mesh(seed + 411); n = max(4, round(w / .3))
    for i in range(n): m.box((-w / 2 + w / n * (i + .5), h - .028, m.rng.uniform(-.015, .015)), (w / n - .004, .056, L), "oak", vary(m, v * 1.15), None, .010, "z", .005, max(2, round(L / .8)), .12)
    k = max(2, round(L / 2.2) + 1)
    for z in np.linspace(-L / 2 + .32, L / 2 - .32, k):
        for s in (-1, 1): m.beam((s * (w / 2 - .12), 0, z), (-s * (w / 2 - .22), h - .11, z + s * .001), .07, .10, tint=vary(m, v * .85), up=(0, 0, 1), rough=.005, grime=.25)
        m.beam((-w / 2 + .10, h - .085, z), (w / 2 - .10, h - .085, z), .09, .06, tint=vary(m, v * .85), rough=.004)
    m.beam((0, h * .5, -L / 2 + .16), (0, h * .5, L / 2 - .16), .05, .09, tint=vary(m, v * .9), rough=.006)
    for z in (-L / 2 + .24, L / 2 - .24): m.box((0, h * .5 + .02, z), (.03, .16, .035), "oak", vary(m, v * 1.2), None, .006, "y")
    return m

def bench(seed=0, L=2.0, h=.52, w=.36, v=1.0):
    m = Mesh(seed + 421); m.box((0, h - .025, 0), (w, .05, L), "oak", vary(m, v * 1.1), None, .012, "z", .007, max(2, round(L / .6)), .15)
    for z in np.linspace(-L / 2 + .25, L / 2 - .25, max(2, round(L / 2.4) + 1)):
        o = [(-w / 2 + .01, 0), (-.06, 0), (0, .07), (.06, 0), (w / 2 - .01, 0), (w / 2 - .05, h - .05), (-w / 2 + .05, h - .05)]; m.panel(o, .045, "oak", vary(m, v * .85), (0, 0, z), None, .3)
    for s in (-1, 1): m.box((s * (w / 2 - .06), h - .085, 0), (.026, .07, L - .3), "oak", vary(m, v * .9), None, .006, "z")
    return m

def stool(seed=0, h=.46, r=.17, legs=3, v=1.0):
    m = Mesh(seed + 431); m.lathe([(.0002, h - .045), (r * .95, h - .045), (r, h - .03), (r * .97, h - .004)], 14 if LOW > .7 else 22, "oak", vary(m, v * 1.2), hard=50); disc(m, h - .004, r * .975, "oak", vary(m, v * 1.25), 14 if LOW > .7 else 22)
    for i in range(legs):
        a = i * tau / legs + .5; turned(m, (math.cos(a) * r * 1.12, 0, math.sin(a) * r * 1.12), (math.cos(a) * r * .55, h - .035, math.sin(a) * r * .55), .024, v=v * .9, segs=7, beads=False)
    return m

def bar_stool(seed=0): 
    m = stool(seed, .74, .19, 4)
    for i in range(4): a, b = i * tau / 4 + .5, (i + 1) * tau / 4 + .5; r = .19; m.tube([(math.cos(a) * r * .97, .22, math.sin(a) * r * .97), (math.cos(b) * r * .97, .22, math.sin(b) * r * .97)], .012, 6, "oak", vary(m, .9), caps=False)
    return m

def chair(seed=0, v=1.0, cushion=None):
    """A ladderback with a rush seat."""
    m = Mesh(seed + 441); w, d, h = .44, .40, .45
    for s in (-1, 1):
        m.tube([(s * w / 2, 0, -d / 2 - .02), (s * w / 2, h, -d / 2), (s * (w / 2 - .005), .80, -d / 2 - .035), (s * (w / 2 - .01), 1.04, -d / 2 - .075)], [.019, .021, .019, .014], 7, "oak", vary(m, v)); turned(m, (s * w / 2, 0, d / 2), (s * w / 2, h + .01, d / 2), .021, v=v, segs=7, beads=False)
        for y in (.15, .28): m.tube([(s * w / 2, y, -d / 2), (s * w / 2, y, d / 2)], .011, 5, "oak", vary(m, v), caps=False)
    for y, z in ((.2, d / 2), (.22, -d / 2)): m.tube([(-w / 2, y, z), (w / 2, y, z)], .011, 5, "oak", vary(m, v), caps=False)
    for y in (.60, .76, .93):
        z = -d / 2 - np.interp(y, [h, .8, 1.04], [0, .035, .075]); x = np.linspace(-w / 2, w / 2, 5); arc = -.03 * (1 - (x / (w / 2)) ** 2); P = np.stack([np.stack([x, y + e + (.012 * (1 - (x / w * 2) ** 2) if e > 0 else 0 * x), z + arc], 1) for e in (-.032, .034)]); m.cloth(P, .012, "oak", vary(m, v * 1.1))
    c = np.array([0, h - .004, 0]); q = [np.array([sx * w / 2, h + .006, sz * d / 2]) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4): m.flat([q[i], q[(i + 1) % 4], c], (0, 1, 0), "wicker", vary(m, 1.1)); e = q[(i + 1) % 4] - q[i]; m.flat([q[i], q[(i + 1) % 4], q[(i + 1) % 4] - [0, .045, 0], q[i] - [0, .045, 0]], np.cross(e, UP) * np.sign(np.cross(e, UP) @ q[i]), "wicker", vary(m, .8))
    m.flat([a - [0, .045, 0] for a in q], (0, -1, 0), "wicker", tn(.5))
    if cushion: blob(m, (0, h + .03, .01), (w * .9, .09, d * .9), "linen", dye(cushion, "linen"), 6, 14, _square, .05)
    return m

def _square(D, P):
    """Turn a ball towards a cushion."""
    k = np.maximum(np.abs(D[..., 0]), np.abs(D[..., 2])); n = np.maximum(np.hypot(D[..., 0], D[..., 2]), 1e-6); s = np.where(k > 1e-6, n / np.maximum(k, 1e-6), 1) ** .75; return P * np.stack([s, np.ones_like(s), s], 2)

def lord_chair(seed=0, cloth=RED, w=1.0, back=2.6):
    """A high carved seat with a worn velvet back and a brass diamond, on a step."""
    m = Mesh(seed + 451); v = .55
    m.box((0, .07, .12), (w + .9, .14, 1.35), "oak", vary(m, .9), None, .02, "x", .004, 3, .3); m.box((0, .19, 0), (w + .45, .12, .98), "oak", vary(m, .8), None, .02, "x", .004, 2, .2)
    y = .25
    for s in (-1, 1):
        m.beam((s * w / 2, y, -.34), (s * w / 2, y + back, -.40), .11, .11, tint=vary(m, v), rough=.003, step=.6); m.lathe([(.03, 0), (.05, .03), (.03, .06), (.06, .12), (.045, .18), (.0002, .22)], 10, "brass", dye(GOLD, "brass"), (s * w / 2, y + back, -.40))
        m.beam((s * w / 2, y, .32), (s * w / 2, y + .72, .32), .10, .10, tint=vary(m, v)); m.beam((s * w / 2, y + .73, -.36), (s * w / 2, y + .72, .40), .12, .07, tint=vary(m, v * 1.15), bevel=.02); m.lathe([(.055, 0), (.065, .03), (.0002, .06)], 10, "brass", dye(GOLD, "brass"), (s * w / 2, y + .755, .36))
        m.panel([(-.31, .08), (.28, .08), (.28, .42), (.0, .60), (-.31, .66)], .03, "oak", vary(m, v), (s * w / 2, y, 0), rot_y(-pi / 2))
    m.box((0, y + .30, .02), (w - .06, .36, .66), "oak", vary(m, v), None, .012, "x")
    for x in (-.28, 0, .28): m.box((x * w, y + .28, .352), (.24 * w, .24, .014), "oak", vary(m, v * 1.4), None, .006, "x")
    blob(m, (0, y + .53, .03), (w * .84, .17, .70), "linen", dye(cloth, "linen", .9), 7, 18, _square, .04)
    m.box((0, y + back * .55, -.40), (w - .08, back * .82, .05), "oak", vary(m, v), None, .01, "y", 0, 3)
    u = np.linspace(-1, 1, 7); t = np.linspace(0, 1, 8); U, T_ = np.meshgrid(u, t, indexing="xy"); P = np.stack([U * (w / 2 - .11), y + .62 + T_ * (back * .62), -.355 + .035 * (1 - U ** 2) * (1 - (2 * T_ - 1) ** 4)], 2); m.grid(P, P[..., :2], "linen", dye(cloth, "linen", .9), flip=True)
    nails(m, [(s * (w / 2 - .11), y + .66 + i * .1, -.35) for s in (-1, 1) for i in range(int(back * 6))], .009)
    for r_, c, z in ((.26, GOLD, -.318), (.19, cloth, -.314), (.13, GOLD, -.310)): m.panel([(r_, 0), (0, r_), (-r_, 0), (0, -r_)], .006, "brass" if c == GOLD else "linen", dye(c, "brass" if c == GOLD else "linen"), (0, y + 1.65, z))
    top = [(-w / 2 - .02, 0), (w / 2 + .02, 0), (w / 2 + .02, .10), (w * .28, .16), (w * .15, .30), (0, .38), (-w * .15, .30), (-w * .28, .16), (-w / 2 - .02, .10)]; m.panel(top, .09, "oak", vary(m, v), (0, y + back - .06, -.40)); m.panel([(.09, 0), (0, .09), (-.09, 0), (0, -.09)], .02, "brass", dye(GOLD, "brass"), (0, y + back + .10, -.35)); return m

def bed(seed=0, state="made", w=1.65, L=2.44, colour="#6d3a34", fine=False):
    """Head at -Z. state: 'made', 'slept', 'bare'. fine: tall carved posts."""
    m = Mesh(seed + 461); v = .8; hy = .30; y = .42; x, z = w / 2 - .05, L / 2 - .05
    for sx in (-1, 1):
        for sz, h in ((-1, 1.75 if fine else 1.28), (1, 1.2 if fine else .74)):
            if fine: m.beam((sx * x, 0, sz * z), (sx * x, .5, sz * z), .10, .10, tint=vary(m, v)); turned(m, (sx * x, .5, sz * z), (sx * x, h, sz * z), .05, v=v); m.lathe([(.03, 0), (.05, .04), (.0002, .09)], 8, "oak", vary(m, v), (sx * x, h, sz * z))
            else: m.beam((sx * x, 0, sz * z), (sx * x, h, sz * z), .09, .09, tint=vary(m, v), rough=.005, grime=.2)
        m.box((sx * x, hy, 0), (.05, .22, L - .12), "oak", vary(m, v), None, .01, "z", .004, 2)
    head = [(-x, .30), (x, .30), (x, .95), (x * .55, 1.10), (0, 1.18), (-x * .55, 1.10), (-x, .95)]; m.panel(head, .045, "oak", vary(m, v * 1.1), (0, .08, -z)); m.box((0, hy, z), (2 * x, .26, .045), "oak", vary(m, v * 1.1), None, .01, "x"); m.box((0, .56, z), (2 * x, .07, .05), "oak", vary(m, v), None, .01, "x")
    m.slab((0, .30, 0), (2 * x, .03, L - .1), "oak", tn(.5), open=("-y",))
    blob(m, (0, y, 0), (w - .16, .30, L - .20), "linen", dye(UNDYED if state == "bare" else CREAM, "linen", .9), 8, 20, _square, .035, 2.2, grime=.15 if state == "bare" else 0)
    if state != "bare":
        blob(m, (-.02, y + .17, -L / 2 + .40), (.78, .19, .46), "linen", dye("#e9e2d0", "linen"), 7, 14, _square, .10, 2.4, rot_x(.12))
        nu, nv = 13, 13; U, V = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing="ij"); z0 = -L / 2 + (.72 if state == "made" else 1.0); W = w / 2 + .10
        over = np.clip((np.abs(U) * W - (w / 2 - .07)) / .17, 0, 1); xx = np.sign(U) * np.minimum(np.abs(U) * W, w / 2 - .02 + .02 * over); yy = y + .165 - .02 * U ** 2 - over * .22
        zz = z0 + V * (L / 2 - .09 - z0) + (0 if state == "made" else .16 * np.sin(U * 2.4 + 1)); p = np.stack([U * 2, V * 3, 0 * U], 2).reshape(-1, 3)
        yy += (.012 if state == "made" else .035) * fbm3(p, 1.6, seed + 5).reshape(U.shape) * (1 - over * .6) + (.05 * np.exp(-((V - .02) / .08) ** 2) if state == "slept" else .03 * np.exp(-(V / .06) ** 2)); xx += over * .015 * np.sin(V * 21 + seed)
        P = np.stack([xx, yy, zz], 2); d = np.linalg.norm(np.diff(P, axis=0), axis=2).cumsum(0); UU = np.vstack([np.zeros((1, nv)), d]); c = dye(colour, "linen"); T = np.repeat(np.repeat(c[None, None], nu, 0), nv, 1) * (1 + .10 * (np.sin(V * 40) > .8))[..., None]; T[:, :2] = dye(CREAM, "linen")
        m.grid(P, np.stack([UU, V * L], 2), "linen", T, flip=np.cross(P[7, 6] - P[6, 6], P[6, 7] - P[6, 6])[1] < 0)
    return m

def cradle(seed=0):
    m = Mesh(seed + 471); v = 1.0; L, w = .78, .40
    for s in (-1, 1): 
        m.box((s * w * .46, .33, 0), (.018, .30, L), "oak", vary(m, v * 1.1), rot_z(-s * .20), .006, "z", .003, 2); a = np.linspace(-.62, .62, 9); 
        P = np.stack([np.stack([np.sin(a) * .42, .42 - np.cos(a) * .42 + e, np.full(9, s * L * .38)], 1) for e in (0, .05)]); m.cloth(P, .03, "oak", vary(m, v)); m.box((0, .125, s * L * .38), (w * .62, .17, .032), "oak", vary(m, v), None, .006, "x")
    for s, h in ((-1, .32), (1, .20)): m.panel([(-w * .40, 0), (w * .40, 0), (w * .5, h), (0, h + .10), (-w * .5, h)], .02, "oak", vary(m, v * 1.1), (0, .19, s * L / 2))
    m.box((0, .2, 0), (w * .8, .018, L), "oak", vary(m, .8), None, .004, "z"); blob(m, (0, .30, .06), (w * .82, .16, L * .8), "linen", dye("#7f93a0", "linen"), 6, 12, _square, .10); blob(m, (0, .36, -L * .32), (w * .6, .09, .18), "linen", dye(CREAM, "linen"), 5, 10, _square, .08); return m


# --- cupboards, shelves, chests -------------------------------------------------------------------------------
def book(m, at, w, h, d, tint, rot=None, lean=0.0):
    """Upright, spine towards +Z. About 20 triangles."""
    x = w / 2; z = d / 2
    with m.push(at, (np.eye(3) if rot is None else rot) @ rot_z(lean)):
        a = np.linspace(-1, 1, 4); w_ = LOW > .6; P = np.stack([np.stack([a * x, np.full(4, y), z + .35 * x * (1 - a * a)], 1) for y in (0, h)], 1); m.grid(P, P[..., :2], "leather", tint)
        for s in (-1, 1): m.flat([(s * x, 0, -z), (s * x, 0, z), (s * x, h, z), (s * x, h, -z)], (s, 0, 0), "leather", tint)
        m.flat([(-x, h - .006, -z), (x, h - .006, -z), (x, h - .006, z), (-x, h - .006, z)], (0, 1, 0), "smooth", dye("#d6c7a0"))
        if h > .26 and w_: 
            for y in (h * .22, h * .78): P2 = np.stack([np.stack([a * x * 1.02, np.full(4, y + e), z + .002 + .36 * x * (1 - a * a)], 1) for e in (-.004, .004)], 1); m.grid(P2, P2[..., :2], "brass", dye(GOLD, "brass"))

BOOKS = ["#5f2a23", "#2c3f50", "#6b5330", "#3a4a33", "#4a2f45", "#73603f", "#2f2a27"]
def book_row(m, x0, x1, y, z, d=.17, seed=0, hmax=.36, full=.9):
    r = np.random.default_rng(seed); x = x0
    while x < x1 - .03:
        if r.random() > full: x += r.uniform(.05, .16); continue
        w = r.uniform(.022, .055) if LOW > .6 else r.uniform(.034, .075); h = min(hmax, r.uniform(.2, .33)); ln = 0 if r.random() < .85 else r.uniform(-.16, -.06)
        book(m, (x + w / 2, y, z + r.uniform(-.015, .01)), w, h, d * r.uniform(.8, 1), dye(BOOKS[r.integers(7)], "leather", r.uniform(.8, 1.3)), None, ln); x += w + .002 + abs(ln) * .1

def shelf(seed=0, w=2.9, h=2.36, d=.47, fill="books", v=.85):
    """A case against a wall behind it. fill: 'books', 'ledgers', 'crockery', 'jars', 'cloth', 'bread', 'tools', 'pots', 'mixed'."""
    m = Mesh(seed + 481); n = 4; r = m.rng
    for s in (-1, 0, 1) if w > 2.2 else (-1, 1): m.box((s * (w / 2 - .025), h / 2, 0), (.05, h, d), "oak", vary(m, v), None, .010, "y", .003, 3, .15)
    m.box((0, h + .02, .01), (w + .08, .06, d + .06), "oak", vary(m, v * 1.1), None, .015, "x", .004, 3); m.box((0, h - .05, d / 2 - .012), (w - .06, .09, .02), "oak", vary(m, v), None, .008, "x")
    for i in range(6): m.slab((-w / 2 + w / 6 * (i + .5), h / 2, -d / 2 + .01), (w / 6 - .004, h, .016), "oak", vary(m, v * .6), grain="y", open=("-z", "+y", "-y", "+x", "-x"))
    ys = [.08 + i * (h - .16) / n for i in range(n)]
    for y in ys: m.box((0, y, .005), (w - .06, .035, d - .03), "oak", vary(m, v * 1.05), None, .008, "x", .005, 4, .1)
    half = [(-w / 2 + .07, -.05), (.05, w / 2 - .07)] if w > 2.2 else [(-w / 2 + .07, w / 2 - .07)]
    for i, y in enumerate(ys):
        for j, (a, b) in enumerate(half):
            with coarse(min(LOW, .6)): _stock(m, fill if fill != "mixed" else ["books", "crockery", "jars", "cloth", "books", "pots", "jars", "bread"][(i * 2 + j + seed) % 8], a, b, y + .018, d, (h - .16) / n - .06, seed * 31 + i * 7 + j)
    return m

def _stock(m, what, a, b, y, d, hmax, seed):
    """Fill one stretch of shelf from a to b."""
    r = np.random.default_rng(seed); x = a; z = 0.0
    if what in ("books", "ledgers"):
        book_row(m, a, b, y, .06, d * .55, seed, hmax - .03, .93 if what == "books" else .8)
        if r.random() < .5:
            for k in range(3): book(m, (b - .16, y + .02 + k * .045, .05), .042, .26, .19, dye(BOOKS[r.integers(7)], "leather"), rot_z(pi / 2))
        return
    if what == "crockery":
        while x < b - .22:
            k = r.integers(4)
            if k == 0: m.add(plate(seed, "pewter", .12), (x + .12, y + .13, -d * .25), rot_x(pi / 2 - .18)); x += .25
            elif k == 1:
                for i in range(3): m.add(bowl(seed + i, "clay", None, .075), (x + .08, y + i * .026, .04))
                x += .18
            elif k == 2: m.add(jug(seed + int(x * 9), .22), (x + .10, y, .02), rot_y(r.uniform(-1, 1))); x += .21
            else: 
                for i in range(2): m.add(mug(seed + i, ["clay", "pewter"][i], False), (x + .05 + i * .10, y, .06), rot_y(r.uniform(-1, 1)))
                x += .22
    elif what in ("jars", "pots"):
        while x < b - .16:
            q = r.uniform(.06, .10) if what == "jars" else r.uniform(.09, .14); g = [None, None, "#5e6f45", "#7b4a26", "#a08a55"][r.integers(5)]; m.add(pot(int(r.integers(99)), q, min(hmax - .08, q * r.uniform(1.5, 2.1)), what == "jars", g), (x + q, y, r.uniform(-.04, .05)), rot_y(r.uniform(0, 6))); x += 2 * q + r.uniform(.005, .05)
    elif what == "cloth":
        cols = [BLUE, RED, "#5d6b45", UNDYED, "#7a5a3a", "#86919a", CREAM, "#6b4560"]
        while x < b - .2:
            n = r.integers(2, 5); w = .22
            for i in range(n): fold(m, (x + w / 2, y + .002 + i * .055, .03), w - r.uniform(0, .03), .052, d * .75, cols[r.integers(8)])
            x += w + .015
    elif what == "bread":
        while x < b - .2: k = int(r.integers(9)); m.add(loaf(k), (x + .11, y, .02), rot_y(r.uniform(-.4, .4) + (pi / 2 if k % 3 == 1 else 0) * 0)); x += .23
    elif what == "tools":
        while x < b - .2: m.box((x + .1, y + .03, 0), (r.uniform(.08, .18), .06, .12), ["oak", "iron"][r.integers(2)], vary(m, 1.0), rot_y(r.uniform(-.5, .5)), .008); x += .24

def fold(m, at, w, h, d, colour):
    """One folded length of cloth: a soft roll at the front."""
    a = np.linspace(-pi / 2, pi / 2, 5); ring = np.concatenate([[[-d / 2, 0]], np.stack([d / 2 - h / 2 + np.cos(a) * h / 2, h / 2 + np.sin(a) * h / 2], 1), [[-d / 2, h]]]); t = dye(colour, "linen", m.rng.uniform(.85, 1.1)); X = [-w / 2, w / 2]
    P = np.stack([np.column_stack([np.full(len(ring), x), ring[:, 1], ring[:, 0]]) for x in X]); run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))])
    with m.push(at):
        m.grid(P, np.stack([np.repeat(np.array(X)[:, None], len(ring), 1), np.repeat(run[None], 2, 0)], 2), "linen", t, flip=True)
        for i, s in ((0, -1), (1, 1)): m.flat(P[i], (s, 0, 0), "linen", t * .8)

def dresser(seed=0, w=1.5):
    """Cupboard below, plate rack above."""
    m = Mesh(seed + 491); v = .85; d, h = .48, .88
    m.box((0, h / 2 + .03, 0), (w, h - .10, d), "oak", vary(m, v), None, .012, "x", .003, 2, .15); m.box((0, h, .01), (w + .06, .045, d + .05), "oak", vary(m, v * 1.25), None, .012, "x", .004, 3)
    for s in (-1, 1):
        door(m, (s * w * .235, h * .47, d / 2 + .008), w * .42, h - .28, v * 1.1, s); m.box((s * (w / 2 - .05), .04, d / 2 - .06), (.07, .08, .07), "oak", vary(m, v * .8)); m.box((s * (w / 2 - .02), h + .52, -d / 2 + .12), (.03, 1.0, .22), "oak", vary(m, v), None, .008, "y")
    for i, y in enumerate((h + .36, h + .70, h + 1.02)): m.box((0, y, -d / 2 + .12), (w - .04, .026, .22), "oak", vary(m, v), None, .006, "x", .003, 2)
    for i in range(5): m.slab((-w / 2 + w / 5 * (i + .5), h + .5, -d / 2 + .02), (w / 5 - .004, 1.0, .014), "oak", vary(m, v * .7), grain="y", open=("-z", "+y", "-y", "+x", "-x"))
    for y in (h + .025, h + .375, h + .715):
        with coarse(.65): _stock(m, "crockery", -w / 2 + .05, w / 2 - .04, y, .22, .30, seed + int(y * 10))
    return m

def door(m, at, w, h, v=1.0, side=1, ring=True):
    """A framed cupboard door with a raised field, iron hinges and a knob."""
    with m.push(at):
        for s in (-1, 1): m.box((s * (w / 2 - .035), 0, .006), (.07, h, .02), "oak", vary(m, v), None, .005, "y"); m.box((0, s * (h / 2 - .035), .005), (w - .12, .07, .02), "oak", vary(m, v), None, .005, "x")
        KitMesh.box(m, (0, 0, .002), (w - .13, h - .13, .016), "oak", vary(m, v * 1.15) * math.sqrt(1), None, .007, "y")
        for s in (-1, 1): m.box((side * (w / 2 - .06), s * h * .36, .019), (.10, .016, .004), "iron", vary(m, .8), None, .002, "x")
        if ring: m.lathe([(.006, 0), (.006, .012), (.014, .018), (.012, .028), (.0002, .032)], 8, "iron", vary(m, .9), (-side * (w / 2 - .035), 0, .014), rot_x(pi / 2))

def chest(seed=0, w=.95, h=.52, d=.5, open_=False, v=.9, fill="cloth"):
    m = Mesh(seed + 501); H = h * .66; nb = 3 if LOW > .6 else 0
    if not nb: [m.bar((0, .05 + H / 2, s * (d / 2 - .012)), (w, H, .024), "oak", vary(m, v), None, .006, "x", .003, 2, .2, ("-y",)) for s in (-1, 1)]; [m.slab((s * (w / 2 - .012), .05 + H / 2, 0), (.024, H, d - .05), "oak", vary(m, v), None, "z", open=("-y", "+z", "-z")) for s in (-1, 1)]
    for i in range(nb): 
        for s in (-1, 1): m.box((0, .05 + H / 3 * (i + .5), s * (d / 2 - .012)), (w, H / 3 - .003, .024), "oak", vary(m, v), None, .005, "x", .003, 2, .25 - i * .08)
        for s in (-1, 1): m.box((s * (w / 2 - .012), .05 + H / 3 * (i + .5), 0), (.024, H / 3 - .003, d - .05), "oak", vary(m, v), None, .005, "z")
    m.slab((0, .06, 0), (w - .04, .02, d - .04), "oak", tn(.5))
    a = np.linspace(0, pi, 8); prof = np.stack([np.cos(a) * d / 2, np.sin(a) * h * .34], 1); L = Mesh(seed)
    for i in range(7):
        q = np.array([prof[i], prof[i + 1]]); X = np.array([-w / 2, 0, w / 2]); P = np.stack([np.column_stack([np.full(2, x), q[:, 1], q[:, 0]]) for x in X]); L.grid(P, np.stack([np.repeat(X[:, None], 2, 1), np.repeat([[i * .1, i * .1 + .09]], 3, 0)], 2), "oak", vary(m, v * 1.05), False, flip=False if np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]) @ [0, q[:, 1].sum(), q[:, 0].sum()] > 0 else True)
    if open_:
        q = prof * .94; P = np.stack([np.column_stack([np.full(8, x), q[:, 1], q[:, 0]]) for x in (-w / 2, w / 2)]); L.cloth(P, .002, "oak", vary(m, v * .6))
    for s in (-1, 1): L.flat(np.column_stack([np.full(8, s * w / 2), prof[:, 1], prof[:, 0]]), (s, 0, 0), "oak", vary(m, v))
    for x in (-w * .33, 0, w * .33): P = np.stack([np.column_stack([np.full(8, x + e), prof[:, 1] * 1.03 + .001, prof[:, 0] * 1.02]) for e in (-.022, .022)]); L.grid(P, P[..., [0, 1]], "iron", vary(m, .85), flip=False if np.cross(P[1, 3] - P[0, 3], P[0, 4] - P[0, 3])[1] > 0 else True)
    for x in (-w * .33, 0, w * .33): m.box((x, .05 + H / 2, d / 2 + .003), (.044, H, .006), "iron", vary(m, .85), None, .002, "y")
    m.box((0, H - .02, d / 2 + .012), (.10, .11, .02), "iron", vary(m, .8), None, .004); m.tube([(w / 2 + .01, H * .7, -.08), (w / 2 + .05, H * .6, -.05), (w / 2 + .05, H * .6, .05), (w / 2 + .01, H * .7, .08)], .008, 5, "iron", vary(m, .8), caps=False)
    if open_:
        m.add(L, (0, .05 + H + d / 2 * .95, -d / 2 - .06), rot_x(-1.45))
        if fill == "cloth":
            for i in range(3): fold(m, (-w * .28 + i * w * .28, H - .08, 0), w * .26, .07, d * .7, [BLUE, CREAM, RED][i])
    else: m.add(L, (0, .05 + H, 0))
    return m

def wardrobe(seed=0, w=1.3, h=2.05, d=.58, open_=False):
    m = Mesh(seed + 511); v = .7
    for s in (-1, 1): m.box((s * (w / 2 - .02), h / 2, 0), (.04, h - .06, d), "oak", vary(m, v), None, .01, "y", .003, 3, .1)
    m.box((0, .10, 0), (w, .14, d), "oak", vary(m, v), None, .012, "x"); m.box((0, h - .02, .015), (w + .10, .09, d + .08), "oak", vary(m, v * 1.1), None, .025, "x"); m.box((0, h - .10, .008), (w + .04, .05, d + .03), "oak", vary(m, v), None, .012, "x"); m.slab((0, h / 2, -d / 2 + .02), (w - .04, h - .1, .02), "oak", tn(v * .4), open=("-z",))
    for s in (-1, 1):
        if open_ and s > 0:
            with m.push((w / 2 - .02, h * .51, d / 2), rot_y(-1.9)): door(m, (w * .235, 0, 0), w * .47, h - .30, v * 1.15, -1)
        else: door(m, (s * w * .24, h * .51, d / 2 + .004), w * .47, h - .30, v * 1.15, s)
    if open_:
        m.tube([(-w / 2, h - .28, 0), (w / 2, h - .28, 0)], .012, 6, "brass", dye(BRASS, "brass"))
        for i, c in enumerate([RED, BLUE, "#6d5526", "#46385a", "#35564a", "#53443a"]): coat(m, (-w / 2 + .10 + i * (w - .2) / 5, h - .28, 0), c, .95 + .1 * (i % 3), pi / 2)
    return m

def coat(m, at, colour, L=1.0, yaw=0.0, w=.42):
    """A garment on a peg or rail, hanging from `at`, broad side across x."""
    s = int(m.rng.integers(99)); t = dye(colour, "linen", m.rng.uniform(.85, 1.1)); ang = np.linspace(0, tau, 13)
    prof = [(.02, .03, 0), (.35, .5, .05), (.95, .95, .12), (.90, .95, .40), (1.0, 1.1, .75), (1.12, 1.3, 1.0)]; P = np.zeros((6, 13, 3))
    for i, (a, b, y) in enumerate(prof): f = 1 + .13 * np.sin(ang * 4 + s) * y; P[i] = np.stack([np.cos(ang) * a * w / 2 * f, np.full(13, -y * L), np.sin(ang) * b * .07 * f], 1); P[i, -1] = P[i, 0]
    with m.push(at, rot_y(yaw)):
        m.grid(P, np.stack([np.repeat((ang * .15)[None], 6, 0), P[..., 1]], 2), "linen", t, closed=True, flip=True)
        for q in (-1, 1): m.tube([(q * w * .44, -.10 * L, 0), (q * w * .56, -.35 * L, .02), (q * w * .54, -.62 * L, .04)], [.05, .048, .045], 7, "linen", t * .97)

def pegs(seed=0, w=1.2, things=("coat", "hat", "coat", "bag")):
    """A rail of pegs with clothes, back at z=0, rail at y=1.75."""
    m = Mesh(seed + 521); m.box((0, 1.75, .018), (w, .09, .03), "oak", vary(m, .9), None, .008, "x"); n = len(things); cols = ["#5b4632", BLUE, "#6e6a58", RED, "#4c5a3f"]
    for i, k in enumerate(things):
        x = -w / 2 + w / n * (i + .5); m.tube([(x, 1.75, .03), (x, 1.76, .09), (x, 1.78, .105)], .009, 5, "oak", vary(m, 1.2))
        if k == "coat": coat(m, (x, 1.77, .10), cols[(i + seed) % 5], m.rng.uniform(.85, 1.1))
        elif k == "apron": coat(m, (x, 1.77, .06), CREAM, .8, 0, .34)
        elif k == "hat": 
            with m.push((x, 1.72, .08), rot_x(1.25)): m.lathe([(.17, 0), (.18, .006), (.09, .012), (.085, .10), (.05, .12), (.0002, .115)], 14, "straw", dye("#b89c60", "straw", m.rng.uniform(.8, 1.1)), wobble=.03)
        elif k == "bag": blob(m, (x, 1.42, .09), (.26, .28, .11), "leather", tn(1.2), 6, 10, None, .12); m.tube([(x - .09, 1.5, .09), (x, 1.78, .10), (x + .09, 1.5, .09)], .007, 5, "leather", tn(1.0), caps=False)
    return m

def washstand(seed=0):
    m = Mesh(seed + 531); m.add(table(seed, .75, .46, .78), (0, 0, 0), rot_y(pi / 2)); m.lathe([(.0002, .78), (.07, .78), (.17, .85), (.185, .855), (.175, .845), (.06, .79), (.0002, .79)], 16, "smooth", dye("#ddd6c4"), hard=70); disc(m, .82, .115, "smooth", dye("#5e6f70"), 14); m.add(jug(seed, .28, "#ddd6c4"), (.25, .78, -.04), rot_y(-.5))
    P = np.stack(np.meshgrid(np.linspace(-.13, .13, 5), [0, 1, 2, 3], indexing="ij"), 2).astype(float); y = np.array([.45, .74, .786, .60]); z = np.array([.245, .245, .15, .15]); m.cloth(np.stack([P[..., 0] - .22, y[None].repeat(5, 0) + .01 * np.sin(P[..., 0] * 30), z[None].repeat(5, 0)], 2), .003, "linen", dye(CREAM, "linen")); return m


# --- workshops -------------------------------------------------------------------------------------------------
def loom(seed=0, w=1.35):
    """A floor loom with half a length of blue cloth on it; the weaver sits at +Z."""
    m = Mesh(seed + 541); v = .95; d = 1.15; h = 1.65
    for s in (-1, 1):
        for z, k in ((-d / 2, h), (.05, h + .1), (d / 2, .95)): m.beam((s * w / 2, 0, z), (s * w / 2, k, z), .085, .085, tint=vary(m, v), rough=.004, grime=.2)
        for y in (.25, .92): m.beam((s * w / 2, y, -d / 2), (s * w / 2, y, d / 2), .05, .09, tint=vary(m, v)); 
        m.beam((s * w / 2, h, -d / 2 - .1), (s * w / 2, h + .08, .15), .06, .08, tint=vary(m, v))
    for y, z, r in ((.88, d / 2, .045), (.88, -d / 2, .06), (h + .12, .05, .035), (.35, d / 2 - .1, .07)): m.tube([(-w / 2 - .06, y, z), (w / 2 + .06, y, z)], r, 9, "oak", vary(m, v))
    c = dye(BLUE, "linen"); P = np.array([[[x, .93, d / 2 - .02], [x, .925, .22]] for x in (-w * .40, 0, w * .40)]); m.cloth(P, .003, "linen", c); m.lathe([(.082, -w * .40), (.082, w * .40)], 10, "linen", c, (0, .35, d / 2 - .1), rot_z(pi / 2)); P = np.array([[[x, .93, d / 2 + .03], [x, .40, d / 2 - .02]] for x in (-w * .40, w * .40)]); m.cloth(P, .003, "linen", c)
    n = 26
    for i in range(n):
        x = -w * .39 + i * w * .78 / (n - 1); k = .035 if i % 2 else -.035; a, b, e = np.array([x, .925, .22]), np.array([x, .925 + k, -.05]), np.array([x, .935, -d / 2])
        for p, q in ((a, b), (b, e)): s_ = np.array([.0022, 0, 0]); m.flat([p - s_, p + s_, q + s_, q - s_], (0, 1, 0), "linen", dye(CREAM, "linen"))
    for z, y in ((.14, .0), (-.04, .03), (-.10, -.03)):
        for e in (-.13, .13): m.box((0, .925 + y + e, z), (w * .84, .025, .02), "oak", vary(m, 1.3), None, .005, "x")
        for i in range(12): m.box((-w * .38 + i * w * .76 / 11, .925 + y, z), (.004, .26, .003), "linen" if z < .1 else "oak", dye(CREAM, "linen") if z < .1 else vary(m, 1.3), None, .001)
        for s in (-1, 1): rope(m, [(s * w * .3, .925 + y + .14, z), (s * w * .28, h + .12, .05)], .004)
    for i in range(3): m.beam((-.2 + i * .2, .06, .5), (-.2 + i * .2, .16, -.25), .07, .025, tint=vary(m, v))
    m.box((0, .56, d / 2 + .38), (w * .8, .05, .26), "oak", vary(m, 1.1), None, .012, "x", .004, 2)
    for s in (-1, 1): m.beam((s * w * .33, 0, d / 2 + .38), (s * w * .33, .54, d / 2 + .38), .06, .22, tint=vary(m, .9), up=(0, 0, 1))
    m.add(shuttle(seed), (.2, .94, .36), rot_y(.3)); return m

def shuttle(seed=0):
    m = Mesh(seed + 545); m.lathe([(.0002, -.14), (.012, -.08), (.018, 0), (.012, .08), (.0002, .14)], 7, "oak", vary(m, 1.6), (0, .015, 0), rot_z(pi / 2)); m.lathe([(.014, -.04), (.022, 0), (.014, .04)], 7, "linen", dye(BLUE, "linen"), (0, .018, 0), rot_z(pi / 2)); return m

def yarn(seed=0, colour=BLUE, r=.06):
    m = Mesh(seed + 547); blob(m, (0, r * .95, 0), 2 * r, "linen", dye(colour, "linen"), 6, 10, lump=.05, freq=4); return m

def spinning_wheel(seed=0):
    m = Mesh(seed + 548); w = wheel(seed, .36, 8, .03); m.add(w, (-.18, .62, 0)); m.beam((-.42, .34, 0), (.46, .42, 0), .14, .05, tint=vary(m, 1.0))
    for x, z in ((-.36, -.14), (-.36, .14), (.38, 0)): turned(m, (x * 1.12, 0, z * 1.3), (x, .36, z * .4), .022, beads=False)
    for z in (-.06, .06): m.beam((-.18, .36, z), (-.18, .66, z), .035, .02, tint=vary(m, 1.0), up=(1, 0, 0))
    turned(m, (.34, .42, 0), (.34, .78, 0), .022); m.lathe([(.0002, -.08), (.03, -.05), (.012, 0), (.03, .05), (.0002, .08)], 8, "oak", vary(m, 1.2), (.34, .74, .06), rot_x(pi / 2)); turned(m, (.28, .42, -.05), (.24, 1.15, -.06), .014, beads=False); blob(m, (.235, 1.17, -.06), (.13, .22, .13), "linen", dye(CREAM, "linen"), 6, 10, lump=.18, freq=3)
    rope(m, [(.24, 1.08, -.04), (.33, .77, .05)], .0025); rope(m, [(-.18, .98, .0), (.34, .765, .02)], .003); rope(m, [(-.18, .26, .0), (.34, .715, .02)], .003); return m

def potters_wheel(seed=0):
    """A kick wheel with a pot half thrown."""
    m = Mesh(seed + 551); clay = tn(1.0)
    m.lathe([(.0002, .10), (.40, .10), (.41, .12), (.41, .19), (.39, .20), (.05, .20)], 24, "oak", vary(m, .9), grime=.4); m.tube([(0, 0, 0), (0, .78, 0)], .03, 8, "iron", vary(m)); m.lathe([(.0002, .77), (.17, .77), (.175, .785), (.17, .80), (.0002, .80)], 20, "oak", vary(m, 1.0), grime=.5)
    m.lathe([(.075, .80), (.10, .86), (.115, .93), (.095, 1.0), (.10, 1.025), (.088, 1.022), (.082, .99), (.10, .93), (.07, .84)], 18, "clay", dye("#7c6252", "clay"))
    for s in (-1, 1): m.beam((s * .56, 0, -.30), (s * .56, .74, -.30), .08, .08, tint=vary(m, .9)); m.beam((s * .56, 0, .42), (s * .56, .62, .42), .08, .08, tint=vary(m, .9)); m.beam((s * .56, .60, -.34), (s * .56, .60, .48), .06, .08, tint=vary(m, .9))
    m.beam((-.62, .70, -.32), (.62, .70, -.32), .20, .05, tint=vary(m, 1.0), grime=.6); m.beam((-.62, .64, .42), (.62, .64, .42), .24, .05, tint=vary(m, 1.1), grime=.4)
    m.add(bowl(seed, "clay", None, .08), (-.4, .725, -.32)); blob(m, (.38, .77, -.32), (.17, .10, .14), "clay", dye("#6e574a", "clay"), 6, 9, lump=.15); return m

def drying_shelves(seed=0, w=1.5, h=1.7, fired=False):
    """Open rack of new pots, grey before the kiln, red after."""
    m = Mesh(seed + 561); d = .38
    for s in (-1, 1):
        for z in (-1, 1): m.beam((s * w / 2, 0, z * (d / 2 - .03)), (s * w / 2, h, z * (d / 2 - .03)), .05, .05, tint=vary(m, .95))
        for y in np.linspace(.22, h - .12, 4): m.beam((s * w / 2, y - .035, -d / 2 + .03), (s * w / 2, y - .035, d / 2 - .03), .035, .045, tint=vary(m, .95))
    for y in np.linspace(.22, h - .12, 4):
        for k in range(2): m.box((0, y, -d / 4 + k * d / 2 * .98 + 0), (w + .10, .024, d / 2 - .01), "oak", vary(m, 1.1), None, .005, "x", .005, 2, .3)
        x = -w / 2 + .12
        while x < w / 2 - .1:
            k = m.rng.integers(4); r = m.rng.uniform(.06, .10)
            with coarse(.7): q = [pot, jug, bowl, pot][k](int(m.rng.integers(99)), **({"r": r, "h": r * 1.9} if k in (0, 3) else {"h": .24, "glaze": None} if k == 1 else {"kind": "clay", "r": r}))
            if not fired:
                for i in range(len(q.c)): q.c[i][:, :3] = dye("#8d7f72" if (i + k) % 3 else "#a08f7e"); q.k[i][:] = 41
            m.add(q, (x + r, y + .013, m.rng.uniform(-.05, .05)), rot_y(m.rng.uniform(0, 6))); x += 2 * r + .035
    return m

def anvil(seed=0):
    m = Mesh(seed + 571); m.lathe([(.27, 0), (.25, .05), (.24, .46)], 12, "bark", vary(m), wobble=.05, grime=.3); m.lathe([(.24, .46), (.0002, .465)], 12, "oak", vary(m, 1.0), wobble=.05); hoop(m, .252, .36, .03, .005, segs=12)
    t = vary(m, .9); y = .46; X = np.array([-.24, -.15, -.07, .07, .15, .24]); 
    for a, b, w0, w1 in ((0, .05, .11, .10), (.05, .15, .055, .05), (.15, .20, .05, .062), (.20, .27, .066, .066)): KitMesh.box(m, (0, y + (a + b) / 2, 0), ({0: .34, .05: .17, .15: .24, .20: .36}[a], b - a, 2 * w0), "iron", t, None, .012, "x")
    m.lathe([(.062, 0), (.052, .08), (.03, .17), (.006, .24)], 10, "iron", t, (.17, y + .225, 0), rot_z(-pi / 2) @ np.diag([1, 1, 1.0]), hard=80); m.box((0, y + .272, 0), (.36, .004, .125), "iron", vary(m, 2.2), None, .001, "x")
    q = Mesh(1); q.add(hammer(seed, .32), (0, 0, 0), rot_z(pi / 2)); m.add(q, (.18, y + .29, .02), rot_y(.4)); m.box((-.05, y + .28, -.01), (.22, .012, .02), "ember", tn(), rot_y(-.3), .002, "x"); return m

def bellows(seed=0, L=1.3):
    """On a stand, nose towards +X at the origin height .8."""
    m = Mesh(seed + 581); o = [(-L * .72, -.05), (-L * .72, .05), (-L * .62, .24), (-L * .25, .30), (-.05, .10), (0, .05), (0, -.05), (-.05, -.10), (-L * .25, -.30), (-L * .62, -.24)][::-1]
    for y, tilt in ((.66, .0), (.98, .16)): m.panel(o, .035, "oak", vary(m, 1.0), (0, y + (0 if tilt == 0 else -.13), 0), rot_z(-tilt) @ rot_x(-pi / 2))
    q = np.array(o + o[:1]); k = 7; P = np.zeros((k, len(q), 3))
    for i, t in enumerate(np.linspace(0, 1, k)): f = 1 - .10 * (i % 2); P[i] = np.column_stack([q[:, 0] * f - (0 if i % 2 == 0 else .03), .68 + t * (.12 + -q[:, 0] * .20), q[:, 1] * f])
    m.cloth(P, .004, "leather", vary(m, .8)); m.lathe([(.07, 0), (.045, .12), (.025, .42), (.03, .43)], 9, "iron", vary(m), (0, .75, 0), rot_z(-pi / 2)); m.beam((-L * .7, 1.02, 0), (-L * 1.15, 1.18, 0), .05, .05, tint=vary(m, 1.1))
    for x in (-.15, -L * .55):
        for s in (-1, 1): m.beam((x, 0, s * .36), (x, 1.25 if x < -.3 else .7, s * .33), .06, .06, tint=vary(m, .8))
        m.beam((x, .62, -.38), (x, .62, .38), .06, .06, tint=vary(m, .8))
    return m

def oven(seed=0):
    """A domed brick bread oven, mouth towards +Z, loaves in the glow."""
    m = Mesh(seed + 591); t = vary(m, 1.0); m.box((0, .42, 0), (1.5, .84, 1.3), "rubble", vary(m, 1.0), None, .03, "x", .02, 3, .2); m.box((0, .865, .02), (1.58, .07, 1.36), "cut", vary(m, 1.0), None, .02, "x", .006, 2)
    blob(m, (0, .88, -.05), (1.42, 1.34, 1.16), "plaster_worn", vary(m, .85), 10, 20, lambda D, P: np.where(P[..., 1:2] < 0, P * [1, 0, 1], P), .03)
    a = np.linspace(0, pi, 9); 
    for i in range(8): c = (a[i] + a[i + 1]) / 2; m.box((math.cos(c) * .33, .93 + math.sin(c) * .33, .57), (.14, .125, .20), "brick", vary(m, 1.0), rot_z(c - pi), .01, "x", .004)
    m.panel([(math.cos(q) * .28, .93 + math.sin(q) * .28) for i, q in enumerate(np.linspace(0, pi, 9))], .01, "smooth", dye("#120c08"), (0, 0, .585)); m.panel([(math.cos(q) * .25, .90 + math.sin(q) * .16) for q in np.linspace(0, pi, 9)], .006, "ember", tn(), (0, .01, .592)); m.lamp((0, 1.05, .8), .5)
    for x in (-.13, .05): m.add(loaf(seed + 1, "round"), (x, .90, .62), None, .8)
    m.box((.45, .97, .70), (.03, 1.9, .02), "oak", vary(m, 1.4), rot_z(.12) @ rot_x(-.05), .006, "y"); m.panel([(-.14, 0), (.14, 0), (.15, .28), (.05, .36), (-.05, .36), (-.15, .28)], .015, "oak", vary(m, 1.4), (.335, 1.88, .66), rot_z(.12 + pi) @ rot_x(.05)); return m

def dough_trough(seed=0):
    m = Mesh(seed + 601); L, w, h = 1.15, .5, .22
    for s in (-1, 1):
        m.box((0, .66 + h / 2, s * w * .42), (L, h, .024), "oak", vary(m, 1.2), rot_x(s * .30), .006, "x", .003, 2); m.panel([(-w * .33, 0), (w * .33, 0), (w * .5, h), (-w * .5, h)], .024, "oak", vary(m, 1.2), (s * (L / 2 - .02), .66, 0), rot_y(pi / 2))
        for x in (-1, 1): m.beam((x * (L / 2 - .15), 0, s * .24), (x * (L / 2 - .15), .68, s * .12), .05, .05, tint=vary(m, .95))
    m.box((0, .66, 0), (L, .02, w * .68), "oak", vary(m, 1.1), None, .005, "x"); blob(m, (-.12, .76, 0), (.72, .20, .34), "smooth", dye("#e6d8b8"), 7, 14, _square, .10); m.slab((.38, .70, 0), (.3, .03, .3), "smooth", dye("#ece4d2")); return m

def scales(seed=0, load=True):
    """Brass pan scales for a counter."""
    m = Mesh(seed + 605); b = dye(BRASS, "brass"); m.lathe([(.0002, 0), (.09, 0), (.09, .015), (.03, .035), (.012, .06), (.010, .36), (.016, .37), (.0002, .39)], 12, "brass", b); m.tube([(-.2, .345, 0), (0, .355, 0), (.2, .335, 0)], [.004, .007, .004], 6, "brass", b)
    for s, y in ((-1, .345), (1, .335)):
        m.lathe([(.0002, 0), (.05, .004), (.085, .022), (.082, .023), (.0002, .006)], 12, "brass", b, (s * .2, y - .24, 0))
        for i in range(3): a = i * tau / 3; m.tube([(s * .2 + math.cos(a) * .083, y - .22, math.sin(a) * .083), (s * .2, y, 0)], .0014, 3, "brass", b, caps=False)
    if load: m.add(cheese(seed, True, .05, .03), (-.2, .113, 0)); m.lathe([(.0002, 0), (.025, 0), (.025, .03), (.008, .035), (.012, .045), (.0002, .05)], 8, "brass", b, (.2, .10, 0))
    return m


# --- fire and light ---------------------------------------------------------------------------------------------------
def fire(seed=0, w=1.0, power=1.6, logs=5):
    """Burning logs on firedogs; the light goes to the bake."""
    m = Mesh(seed + 611); logs = min(logs, 4) if LOW < .6 else logs
    for x in (-w * .32, w * .32): m.beam((x, .10, -.20), (x, .10, .20), .025, .03, "iron", vary(m, .7)); m.tube([(x, 0, .20), (x, .12, .19), (x, .30, .20)], [.014, .012, .010], 6, "iron", vary(m, .8)); m.lathe([(.0002, -.02), (.02, 0), (.0002, .02)], 7, "iron", vary(m, .9), (x, .32, .20))
    m.slab((0, .026, 0), (w * .84, .012, .34), "ember", tn(), open=("-y",))
    for i in range(26 if LOW > .6 else 15): a = m.rng.uniform(0, tau); q = math.sqrt(m.rng.random()); c_ = m.rng.uniform(.05, .10); m.stone((math.cos(a) * q * w * .45, .035, math.sin(a) * q * .19), (c_ * 1.3, c_ * .8, c_), "smooth", dye("#1d1714"), rot_y(a), 1)
    for i in range(logs):
        r = m.rng.uniform(.045, .06); L = w * m.rng.uniform(.65, .9); m.tube([(-L / 2, .17 + (i // 3) * .10, -.10 + (i % 3) * .10 + m.rng.uniform(-.02, .02)), (0, .165 + (i // 3) * .10, -.10 + (i % 3) * .10), (L / 2, .17 + (i // 3) * .10 + m.rng.uniform(-.02, .03), -.10 + (i % 3) * .10 + m.rng.uniform(-.04, .04))], [r, r * 1.05, r * .92], 7, "bark", tn(.35), grime=0)
        m.box((m.rng.uniform(-.2, .2) * w, .13 + (i // 3) * .1, -.08 + (i % 3) * .09), (w * .3, .02, .05), "ember", tn(), None, .004, "x")
    nt = 11 if LOW > .6 else 8
    for i in range(nt):
        x = (i / (nt - 1) - .5) * w * .80; h = (.52 - abs(x) / w * .55) * m.rng.uniform(.65, 1.25); tongue(m, (x, .15, m.rng.uniform(-.12, .13)), h, h * .30 + .03, m.rng.uniform(-.06, .06), m.rng.uniform(-.7, .7), i * 1.7, i % 3 != 2)
    m.lamp((-w * .2, .42, .12), power * .5); m.lamp((w * .2, .42, .12), power * .5); return m

def hearth(seed=0, w=2.55, h=2.8, d=.73, ceiling=None, pot_=True, mantel="kitchen", power=1.8, stone="cut", lintel=1.8):
    """A stone fireplace standing where frontera._fire puts its block: centre at the origin,
    front face at z=d/2, opening 1.77 wide. mantel: 'kitchen', 'hall', 'forge', 'plain'.
    ceiling: carry the hood up to this height."""
    m = Mesh(seed + 621); op, oh = 1.62, 1.50; pw = (w - op) / 2; f = d / 2; y = 0; r = 0
    while y < oh + .02:                                       # the two jambs, course by course
        ch = min(m.rng.uniform(.22, .32), oh + .02 - y); ch = oh + .02 - y if oh + .02 - y - ch < .12 else ch
        for s in (-1, 1):
            cut = pw * (.42 if r % 2 else .60); xs = [(op / 2, cut), (op / 2 + cut, pw - cut)]
            for x0, q in xs:
                k = m.rng.uniform(0, .016); t = vary(m, 1.0, .20, .03); g = .15 if y < .3 else 0; c = s * (x0 + q / 2)
                if LOW > .6: KitMesh.box(m, (c, y + ch / 2, .01), (q - .005, ch - .005, d - .02 + k), stone, t, None, .018, "x", .006, 1, g, ("-z", "+y", "-y", "-x" if (s > 0) == (x0 > op / 2 + .01) else "+x")); continue
                u, w_ = q / 2 - .002, ch / 2 - .002; X = np.array([-u, -u + .016, u - .016, u]); Y_ = np.array([-w_, -w_ + .016, w_ - .016, w_]); U, W = np.meshgrid(X, Y_, indexing="ij"); e = np.ones((4, 4)); e[1:3, 1:3] = 0; o = m.rng.random(2) * 4
                m.grid(np.stack([U + c, W + y + ch / 2, f + k - .012 * e], 2), np.stack([U + o[0], W + o[1]], 2), stone, t, True, g); sx = c + (-s * u if x0 < op / 2 + .01 else s * u); n_ = -s if x0 < op / 2 + .01 else s; m.flat([(sx, y + .002, -f), (sx, y + .002, f + k - .012), (sx, y + ch - .002, f + k - .012), (sx, y + ch - .002, -f)], (n_, 0, 0), stone, t)
        y += ch; r += 1
    for s in (-1, 1): m.slab((s * (op / 2 + pw / 2), oh / 2, 0), (pw - .02, oh, d - .05), stone, tn(.35), open=("-z", "-y", "+y"))
    m.box((0, .035, f + .20), (w + .10, .07, .52), "cut", vary(m, .9), None, .02, "x", .005, 3, .2); m.slab((0, .012, 0), (op, .024, d), "brick", tn(.28))
    soot = lambda k: tn(k)
    X = np.linspace(-op / 2, op / 2, 5); Y = np.linspace(0, oh + .35, 5); U, V = np.meshgrid(X, Y, indexing="ij"); P = np.stack([U, V, np.full(U.shape, -f + .06) + .10 * np.clip(V - .8, 0, 1)], 2); m.grid(P, P[..., :2], "brick", np.repeat(np.repeat(np.linspace(.5 * math.sqrt(.5), .5 * math.sqrt(.12), 5)[None, :, None], 5, 0), 3, 2), flip=False)
    for s in (-1, 1): P = np.stack([np.stack([np.full(3, s * op / 2), np.full(3, y_), np.linspace(-f + .05, f, 3)], 1) for y_ in Y]); P[..., 0] -= s * .0; m.grid(P, P[..., [2, 1]], "brick", np.repeat(np.repeat(np.linspace(.5 * math.sqrt(.55), .5 * math.sqrt(.12), 5)[:, None, None], 3, 1), 3, 2), flip=s > 0)
    m.beam((-w / 2 - .12, lintel - .16, f - .13), (w / 2 + .12, lintel - .16, f - .13), .34, .30, tint=vary(m, .62), rough=.012, bevel=.03, step=.5); 
    if mantel != "forge": m.box((0, lintel + .03, f + .02), (w + .36, .06, .46), "oak", vary(m, .85), None, .015, "x", .005, 4)
    top = ceiling or h; hw, hd = w / 2 - .04, f - .02; q = [(hw, lintel + .06, hd), (hw - .06, lintel + .35, hd - .03), (hw - (.55 if top - lintel > 1.2 else .18), top, hd - .22)]
    for a, b in zip(q[:-1], q[1:]):
        n = 5
        for face in range(3):
            c0, c1 = {0: ((-1, 1), (1, 1)), 1: ((1, 1), (1, -1)), 2: ((-1, -1), (-1, 1))}[face]; P = np.zeros((n, 3, 3))
            for i, t in enumerate(np.linspace(0, 1, n)):
                for j, k in enumerate(np.linspace(0, 1, 3)):
                    g = np.array(a) * (1 - k) + np.array(b) * k; p0 = np.array([c0[0] * g[0], g[1], g[2] if c0[1] > 0 else -f]); p1 = np.array([c1[0] * g[0], g[1], g[2] if c1[1] > 0 else -f]); P[i, j] = p0 * (1 - t) + p1 * t
            P += (noise3(P.reshape(-1, 3), 1.7, seed) * .012).reshape(n, 3, 1); u = np.linalg.norm(P - P[:1, :1], axis=2); m.grid(P, np.stack([P[..., 0] + P[..., 2], P[..., 1]], 2), "plaster", np.repeat(np.repeat(.5 * np.sqrt(np.array([.72, .85, .95]))[None, :, None], n, 0), 3, 2) if a is q[0] else tn(.95), flip=False)
    with m.push((0, .02, .02)): m.add(fire(seed, op * .72, power))
    if pot_:
        m.tube([(-op / 2 + .03, .15, -.18), (-op / 2 + .03, 1.32, -.18)], .018, 6, "iron", vary(m, .7)); m.tube([(-op / 2 + .03, 1.25, -.18), (-.05, 1.25, .0), (.1, 1.24, .02)], .014, 6, "iron", vary(m, .7)); m.tube([(-op / 2 + .03, .85, -.18), (-.30, 1.24, -.08)], .009, 5, "iron", vary(m, .7), caps=False)
        m.tube([(.04, 1.24, .02), (.04, 1.02, .02)], .006, 5, "iron", vary(m, .7)); m.add(cauldron(seed), (.04, .64, .02))
    if mantel == "kitchen":
        ym = lintel + .06; m.add(jug(seed, .22), (-.95, ym, f + .02)); m.add(plate(seed, "pewter", .13), (-.55, ym + .13, f - .10), rot_x(pi / 2 - .15)); m.add(candlestick(seed, lit=True), (.15, ym, f + .05)); m.add(pot(seed, .08, .14, True), (.55, ym, f + .02)); m.add(mug(seed, "clay", False), (.80, ym, f + .06)); m.add(garlic(seed), (1.12, lintel - .12, f + .06))
    elif mantel == "hall":
        ym = lintel + .06
        for s in (-1, 1): m.add(candlestick(seed + s, .28, True), (s * 1.0, ym, f + .03))
        m.box((0, ym + .13, f + .0), (.30, .24, .13), "oak", vary(m, .5), None, .015); m.lathe([(.09, 0), (.085, .012), (.0002, .013)], 14, "smooth", dye("#e8dfc6"), (0, ym + .14, f + .066), rot_x(pi / 2)); m.lathe([(.095, .0), (.10, .010), (.09, .016)], 14, "brass", dye(GOLD, "brass"), (0, ym + .14, f + .062), rot_x(pi / 2)); m.panel([(-.18, 0), (.18, 0), (0, .11)], .14, "oak", vary(m, .5), (0, ym + .25, f))
    m.add(poker_set(seed), (w / 2 + .10, 0, f + .12)); return m

def cat(seed=0, coat_="#8a5a30"):
    """Asleep in a ring, nose to tail."""
    m = Mesh(seed + 641); c, pale = dye(coat_), dye("#e2cfae"); a = np.linspace(-.5, 4.6, 11); r = np.interp(np.linspace(0, 1, 11), [0, .15, .45, .8, 1], [.035, .058, .072, .080, .045]); m.tube([(math.cos(e) * .105, .062 * q / .072 + .004, math.sin(e) * .095) for e, q in zip(a, r)], r, 9, "smooth", c)
    blob(m, (.085, .062, -.085), (.095, .080, .100), "smooth", c, 6, 9, None, .03, rot=rot_y(.9)); blob(m, (.050, .050, -.060), (.05, .04, .045), "smooth", pale, 5, 7)
    for s in (-1, 1): m.cloth(np.array([[(.105 + s * .024 - .014, .092, -.10 + s * .018), (.105 + s * .026 + .014, .092, -.10 + s * .018)], [(.107 + s * .028, .128, -.10 + s * .022)] * 2], float), .004, "smooth", c)
    e = np.linspace(4.4, 6.4, 7); m.tube([(math.cos(q) * .165, .022, math.sin(q) * .150) for q in e], [.020, .021, .020, .018, .016, .014, .006], 7, "smooth", c)
    for i in range(5): q = .5 + i * .75; m.tube([(math.cos(q) * .172 * k, y, math.sin(q) * .160 * k) for k, y in ((.98, .055), (.88, .105), (.66, .128))], .0045, 4, "smooth", c * .75, caps=False)
    return m

def poker_set(seed=0):
    m = Mesh(seed + 631)
    for i, x in enumerate((-.05, .03)): m.tube([(x, .01, .05), (x + .02, .45, -.03), (x + .03, .82, -.10)], .007, 5, "iron", vary(m, .8)); m.lathe([(.0002, 0), (.013, .01), (.0002, .04)], 6, "brass", dye(BRASS, "brass"), (x + .03, .82, -.10))
    return m

def cauldron(seed=0, r=.17, full="stew"):
    """Hanging pot; its bottom at y=0, the bail reaching about r*2.2."""
    m = Mesh(seed + 633); t = tn(.55); m.lathe([(.0002, 0), (r * .6, .02), (r * .98, r * .55), (r, r * .85), (r * .86, r * 1.25), (r * .93, r * 1.38), (r * .84, r * 1.38), (r * .78, r * 1.2)], 14, "iron", t, hard=70); disc(m, r * 1.18, r * .82, "smooth", dye("#6a4420" if full == "stew" else "#27302b"), 14); a = np.linspace(0, pi, 9); m.tube(np.stack([np.cos(a) * r * .93, r * 1.3 + np.sin(a) * r * 1.05, 0 * a], 1), .006, 5, "iron", t, caps=False)
    for i in range(3): m.tube([(math.cos(i * 2.1) * r * .5, .03, math.sin(i * 2.1) * r * .5), (math.cos(i * 2.1) * r * .62, -.05, math.sin(i * 2.1) * r * .62)], [.018, .012], 5, "iron", t)
    return m

def candle(seed=0, h=.12, lit=True, power=.03):
    m = Mesh(seed + 641); r = .013; m.lathe([(r * 1.5, 0), (r * 1.1, .006), (r, .012), (r * 1.02, h * .8), (r * .9, h), (.0002, h - .004)], 8, "smooth", dye("#eadfbf"), wobble=.06); m.tube([(r * .95, h * .95, 0), (r * 1.25, h * .7, 0), (r * 1.15, h * .45, 0)], [.002, .004, .005], 4, "smooth", dye("#eadfbf"), caps=False); m.tube([(0, h - .004, 0), (.001, h + .008, 0)], .001, 3, "smooth", dye("#1a1512"), caps=False)
    if lit: flame(m, (0, h + .003, 0), .036, power)
    return m

def candlestick(seed=0, h=.16, lit=True, metal=BRASS, power=.03):
    m = Mesh(seed + 643); m.lathe([(.0002, 0), (.055, 0), (.056, .008), (.02, .02), (.012, .04), (.018, h * .4), (.010, h * .5), (.012, h * .85), (.028, h * .92), (.028, h * .95), (.014, h), (.0002, h - .005)], 12, "brass", dye(metal, "brass")); m.add(candle(seed, .10 + .04 * (seed % 2), lit, power), (0, h - .005, 0)); return m

def candles_melted(seed=0, n=3, lit=True):
    """A saucer of candle ends run together."""
    m = Mesh(seed + 645); m.add(plate(seed, "clay", .08)); blob(m, (0, .012, 0), (.11, .016, .10), "smooth", dye("#e8dcba"), 4, 10, lump=.15)
    for i in range(n): m.add(candle(seed + i, .04 + .03 * i, lit, .025), (math.cos(i * 2.2) * .024, .012, math.sin(i * 2.2) * .024))
    return m

def chandelier(seed=0, r=.85, n=8, drop=1.4, kind="wheel", power=.10):
    """The hook is at y=0 and everything hangs below; candles at about y=-drop. kind: 'wheel' (iron-bound
    timber ring), 'cross' (two oak bars), 'crown' (two iron rings)."""
    m = Mesh(seed + 651); y = -drop; iron = tn(.7)
    if kind == "cross":
        for a in (0, pi / 2): m.box((0, y, 0), (2 * r, .08, .09), "oak", vary(m, .7), rot_y(a), .012, "x", .006, 3)
        spots = [(math.cos(k * pi / 2) * r * q, math.sin(k * pi / 2) * r * q) for k in range(4) for q in (.95, .5)]
    else:
        for q, yy in ((r, y),) + (((r * .55, y + .42),) if kind == "crown" else ()):
            a = np.linspace(0, tau, 25); sk, tt, hh = ("oak", vary(m, .75), .05) if kind == "wheel" else ("iron", iron, .022); ring = [(q - .045 if kind == "wheel" else q - .012, yy - hh), (q, yy - hh), (q, yy + hh), (q - .045 if kind == "wheel" else q - .012, yy + hh), (q - .045 if kind == "wheel" else q - .012, yy - hh)]; KitMesh.lathe(m, ring, 24 if LOW == 1 else 20, sk, tt)
            if kind == "wheel": hoop(m, q, yy, .03, .005, tint=iron, segs=24)
        if kind == "wheel":
            for a in (0, pi / 2): m.box((0, y, 0), (2 * r - .06, .05, .06), "oak", vary(m, .75), rot_y(a), .008, "x")
        k = n if kind == "wheel" else n; spots = [(math.cos(i * tau / k) * r * .975, math.sin(i * tau / k) * r * .975) for i in range(k)]
    for i in range(4): a = i * pi / 2 + (pi / 4 if kind != "cross" else 0); rr = r * .96 if kind != "cross" else r * .8; m.tube(sag((math.cos(a) * rr, y + .03, math.sin(a) * rr), (0, y + .75 if drop > .9 else -.05, 0), .02, 5), .006, 4, "iron", iron, caps=False)
    chain(m, (0, y + .75 if drop > .9 else -.05, 0), (0, 0, 0)); m.lathe([(.02, -.03), (.03, 0), (.0002, .02)], 8, "iron", iron, (0, y + .75 if drop > .9 else -.05, 0))
    lampy = sum(1 for _ in spots)
    for i, (x, z) in enumerate(spots):
        m.lathe([(.0002, 0), (.035, .008), (.045, .02), (.042, .021), (.0002, .01)], 9, "iron", iron, (x, y + .045, z)); lit = m.rng.random() > .12; m.add(candle(seed + i, m.rng.uniform(.05, .12), lit, power if i % 2 == 0 else None), (x, y + .055, z))
    return m

def chain(m, a, b, r=.018):
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a)
    if L < .02: return
    if LOW < .6: m.tube([a, b], .006, 4, "iron", tn(.6), caps=False); return
    n = max(1, int(L / (r * 3.2))); d = (b - a) / L; s = np.cross(d, [.2, .1, 1]); s = unit(s); t = np.cross(d, s)
    for i in range(n):
        c = a + d * L * (i + .5) / n; k = s if i % 2 else t; q = np.linspace(0, tau, 7); m.tube([c + d * math.sin(e) * L / n * .68 + k * math.cos(e) * r * .55 for e in q], .0035, 3, "iron", tn(.7), caps=False)

def lantern(seed=0, lit=True, h=.30, hang=True, dark=False, power=.05, clear=False):
    """Iron-framed, four panes. clear: no panes, so the candle shows (indoors). hang: its ring is at y=0 and it hangs below; otherwise it stands."""
    m = Mesh(seed + 661); w = h * .42; iron = tn(.6); b = -h * 1.32 if hang else 0
    with m.push((0, b, 0)):
        KitMesh.box(m, (0, .012, 0), (w * 2.3, .024, w * 2.3), "iron", iron, None, .005); y0, y1 = .024, h * .78
        for sx in (-1, 1):
            for sz in (-1, 1): m.beam((sx * w, y0, sz * w), (sx * w, y1, sz * w), .012, .012, "iron", iron, bevel=.003)
        for y in (y0 + .01, (y0 + y1) / 2 + .05, y1):
            for q in range(4):
                with m.push((0, 0, 0), rot_y(q * pi / 2)): m.box((0, y, w), (2 * w, .010 if y < y1 else .02, .010), "iron", iron, None, .002, "x")
        if clear: m.add(candle(seed, h * .22, lit, None), (0, y0, 0))
        for q in range(0 if clear else 4):
            with m.push((0, 0, 0), rot_y(q * pi / 2)): m.flat([(-w, y0, w - .004), (w, y0, w - .004), (w, y1, w - .004), (-w, y1, w - .004)], (0, 0, 1), "smooth" if dark else "glass_out", dye("#15181a") if dark else tn())
        for q in range(4):
            with m.push((0, 0, 0), rot_y(q * pi / 2)): m.flat([(-w * 1.3, y1, w * 1.3), (w * 1.3, y1, w * 1.3), (w * .3, h, w * .3), (-w * .3, h, w * .3)], (0, .6, 1), "iron", iron); m.flat([(-w * 1.3, y1, w * 1.3), (w * 1.3, y1, w * 1.3), (w, y1, w), (-w, y1, w)], (0, -1, 0), "iron", iron)
        m.lathe([(w * .34, h - .004), (w * .30, h + .02), (w * .42, h + .024), (.0002, h + .05)], 8, "iron", iron); a = np.linspace(0, tau, 9); m.tube(np.stack([np.cos(a) * .03, h + .08 + np.sin(a) * .03, 0 * a], 1), .004, 4, "iron", iron, caps=False)
        if lit and not dark: m.add(candle(seed, h * .28, True, power), (0, y0, 0))
    return m

def street_lantern(seed=0, h=3.6, dark=False, both=False):
    """A post with a braced arm towards +X... the glass hangs over the post's own axis, 3.15 up, as before."""
    m = Mesh(seed + 671); 
    for i in range(3): a = i * tau / 3 + .4; m.stone((math.cos(a) * .15, .04, math.sin(a) * .15), (.26, .17, .22), "rock", vary(m, 1.0), rot_y(a), grime=.5)
    m.beam((0, 0, 0), (.0, 2.72, 0), .15, .15, tint=vary(m, .62), rough=.012, bevel=.03, grime=.3); m.box((0, 2.74, 0), (.30, .05, .30), "oak", vary(m, .62), None, .012, "x"); iron = tn(.6)
    for q in range(4):
        with m.push((0, 0, 0), rot_y(q * pi / 2)): m.tube([(0, 2.45, .08), (0, 2.58, .15), (0, 2.70, .13)], .012, 5, "iron", iron, caps=False)
    l = lantern(seed, True, .62, False, dark, .10); m.add(l, (0, 2.765, 0)); return m

def sconce(seed=0, lit=True):
    """Back at z=0, candle at about y=.12."""
    m = Mesh(seed + 681); iron = tn(.65); m.panel([(-.05, -.12), (.05, -.12), (.065, .02), (.03, .16), (0, .20), (-.03, .16), (-.065, .02)], .008, "iron", iron, (0, 0, .006)); m.tube([(0, -.06, .01), (0, -.10, .07), (0, -.05, .12), (0, .0, .12)], .008, 6, "iron", iron); m.lathe([(.0002, 0), (.03, .004), (.045, .018), (.042, .019), (.0002, .008)], 10, "iron", iron, (0, 0, .12)); m.add(candle(seed, .10, lit, .07), (0, .008, .12)); return m


# --- paper and small things ---------------------------------------------------------------------------------------------
PAPER = "#e6dabb"
def sheet(m, at, w=.2, h=.28, yaw=0.0, curl=.01, tint=None, lines=0, seal=False):
    """A sheet lying flat, written on."""
    t = dye(PAPER, v=m.rng.uniform(.8, 1.05)) if tint is None else tint; U, V = np.meshgrid(np.linspace(-1, 1, 4), np.linspace(-1, 1, 4), indexing="ij"); P = np.stack([U * w / 2, curl * (np.abs(U) ** 3 + np.abs(V) ** 3) * m.rng.uniform(.4, 1) + .0012, V * h / 2], 2)
    with m.push(at, rot_y(yaw)):
        m.grid(P, P[..., [0, 2]], "smooth", t, flip=True)
        for i in range(lines): z = -h * .36 + i * h * .72 / max(lines, 1); q = w * m.rng.uniform(.28, .4); m.flat([(-w * .38, .0032, z), (-w * .38 + 2 * q * .95, .0032, z), (-w * .38 + 2 * q * .95, .0032, z + .0035), (-w * .38, .0032, z + .0035)], (0, 1, 0), "smooth", dye("#3a2e24"))
        if seal: m.lathe([(.014, .002), (.012, .006), (.0002, .006)], 8, "smooth", dye("#8d1f1a"), (w * .22, 0, h * .33))

def letters(seed=0, n=8, r=.16):
    """A drift of sealed letters."""
    m = Mesh(seed + 691)
    for i in range(n): sheet(m, (m.rng.uniform(-r, r), .002 + i * .0032, m.rng.uniform(-r, r) * .7), .17, .11, m.rng.uniform(0, 6), .004, None, 0, i % 2 == 0)
    return m

def ledger(seed=0, open_=True, w=.24, h=.32):
    m = Mesh(seed + 701); c = dye(BOOKS[seed % 7], "leather")
    if not open_: 
        with m.push((0, .025, 0), rot_z(pi / 2)): book(m, (0, -w / 2, 0), .05, w, h, c)
        return m
    m.box((0, .005, 0), (2 * w + .02, .008, h + .02), "leather", c, None, .002, "x")
    for s in (-1, 1): 
        u = np.linspace(0, 1, 6); y = .010 + .022 * np.sin(np.clip(u * 1.15, 0, 1) * pi) ** .7 * (1 - u * .4); P = np.stack([np.stack([s * u * w, y, np.full(6, z)], 1) for z in (-h / 2, h / 2)], 1); m.grid(P, P[..., [0, 2]], "smooth", dye(PAPER), flip=np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0])[1] < 0)
        m.flat(np.vstack([P[:, 1], [[s * w, .008, h / 2], [0, .008, h / 2]]]), (0, 0, 1), "smooth", dye("#cdbf9b"))
        for i in range(9): z = -h * .38 + i * h * .085; q = m.rng.uniform(.5, .82); a, b = s * w * .12, s * w * (.12 + q * .8); ya, yb = np.interp([abs(a) / w, abs(b) / w], u, y) + .0015; m.flat([(a, ya, z), (b, yb, z), (b, yb, z + .004), (a, ya, z + .004)], (0, 1, 0), "smooth", dye("#3b2f26"))
    return m

def scroll(seed=0, L=.3):
    m = Mesh(seed + 711); m.tube([(-L / 2, .02, 0), (L / 2, .02, 0)], .019, 9, "smooth", dye(PAPER)); m.lathe([(.0205, -.012), (.0205, .012)], 9, "linen", dye(RED, "linen"), (0, .02, 0), rot_z(pi / 2)); return m

def inkwell(seed=0):
    m = Mesh(seed + 721); m.lathe([(.0002, 0), (.03, 0), (.032, .03), (.014, .042), (.016, .05), (.009, .05)], 10, "smooth", dye("#2b3138")); m.tube([(0, .03, 0), (.04, .13, 0), (.09, .22, .01)], [.002, .0022, .001], 4, "smooth", dye("#e9e2cf"), caps=False); leaf(m, (.03, .10, 0), (.45, 1, .05), .16, .035, -.25, dye("#ece5d3"), .15); return m

def map_table(seed=0, w=.8, h=.55):
    """A drawn map with its corners held down."""
    m = Mesh(seed + 731); sheet(m, (0, 0, 0), w, h, 0, .012, dye("#dcc899")); rng = m.rng
    x = np.linspace(-w * .45, w * .45, 9); z = np.sin(x * 9 + seed) * h * .14
    for a, b, c, d in zip(x[:-1], z[:-1], x[1:], z[1:]): m.flat([(a, .004, b - .006), (c, .004, d - .006), (c, .004, d + .006), (a, .004, b + .006)], (0, 1, 0), "smooth", dye("#4f7486"))
    for i in range(9): p = (rng.uniform(-w * .4, w * .4), .004, rng.uniform(-h * .4, h * .4)); m.flat([(p[0] - .012, .004, p[2]), (p[0] + .012, .004, p[2]), (p[0] + .012, .004, p[2] + .016), (p[0], .004, p[2] - .012 + .0), (p[0] - .012, .004, p[2] + .016)][:3] + [(p[0], .004, p[2] - .014)], (0, 1, 0), "smooth", dye("#6b3a2a"))
    m.add(inkwell(seed), (w * .42, 0, -h * .38)); m.lathe([(.0002, 0), (.025, 0), (.025, .012), (.0002, .012)], 10, "brass", dye(BRASS, "brass"), (-w * .43, .003, h * .40)); m.stone((-w * .42, .02, -h * .38), (.06, .04, .05), "rock", vary(m)); m.add(knife(seed), (w * .3, .004, h * .4), rot_y(.2)); return m

def dice_cards(seed=0):
    """A game left in the middle: cards, coins, two dice."""
    m = Mesh(seed + 735)
    for i in range(7): sheet(m, (m.rng.uniform(-.14, .14), i * .0008, m.rng.uniform(-.12, .12)), .055, .085, m.rng.uniform(0, 6), .001, dye("#e9e0c8" if i % 3 else "#8a3a34"))
    for i in range(6): m.lathe([(.011, 0), (.011, .002), (.0002, .002)], 8, "brass", dye(COPPER if i % 2 else SILVER, "brass"), (.12 + m.rng.uniform(-.03, .03), .002 * (i // 2), -.05 + m.rng.uniform(-.03, .03)))
    for i in range(2): m.box((-.02 + i * .035, .008, .10), (.014, .014, .014), "smooth", dye("#ece3cc"), rot_y(i + .4), .003)
    return m


# --- hanging things ----------------------------------------------------------------------------------------------------
def herbs(seed=0, kind=0):
    """A tied bunch hanging head down from y=0."""
    m = Mesh(seed + 741); c = ["#5d6b3a", "#7a7f56", "#6d5a75", "#8a7c4a"][(seed + kind) % 4]
    for i in range(few(9)):
        a = i * 2.4; q = .010 + .055 * math.sqrt(i / 9); e = np.array([math.cos(a) * q * 1.4, -.30 - m.rng.uniform(0, .06), math.sin(a) * q * 1.4]); m.tube([(math.cos(a) * .008, 0, math.sin(a) * .008), (math.cos(a) * .010, -.07, math.sin(a) * .010), e], [.002, .002, .001], 3, "smooth", dye("#6b6338"), caps=False)
        for k in range(3 if LOW > .7 else 2): leaf(m, e * [.6 + .2 * k, .5 + .22 * k, .6 + .2 * k], (math.cos(a + k * 2), -1.1, math.sin(a + k * 2)), .085, .032, .1, dye(c, v=m.rng.uniform(.65, 1.15)), .3, 2)
    rope(m, [(-.014, -.055, 0), (0, -.055, .015), (.014, -.055, 0), (0, -.055, -.015), (-.014, -.055, 0)], .004); return m

def garlic(seed=0, n=8):
    """A plait of garlic hanging from y=0."""
    m = Mesh(seed + 751); n = few(n, 5); m.tube([(0, 0, 0), (.006, -.2, .0), (0, -.44, 0)], [.009, .012, .005], 5, "straw", dye("#b9a878", "straw"), caps=False)
    for i in range(n): a = i * 2.2; y = -.10 - i * .042; m.lathe([(.0002, .0), (.018, .006), (.024, .022), (.015, .04), (.004, .055)] if LOW > .6 else [(.0002, 0), (.025, .018), (.004, .055)], 7, "smooth", dye("#e6dccb" if i % 3 else "#cdb9bf"), (math.cos(a) * .024, y - .03, math.sin(a) * .024 + .01), rot_z(math.cos(a) * -.5) @ rot_x(math.sin(a) * .5))
    return m

def meat_rack(seed=0, w=1.4):
    """A rail at y=0 with hams, sausages and herbs under it."""
    m = Mesh(seed + 761); m.tube([(-w / 2, 0, 0), (w / 2, 0, 0)], .022, 7, "oak", vary(m, .8)); m.add(ham(seed, True), (-w * .33, -.02, 0), rot_y(.4)); m.add(sausages(seed, 6, .36), (0, -.02, 0)); m.add(ham(seed + 1, True), (w * .28, -.02, 0), rot_y(-.7), .85); m.add(garlic(seed), (w * .43, -.02, 0)); m.add(herbs(seed), (-w * .15, -.02, 0)); return m

def washing_line(seed=0, L=5.0, h=2.3, posts=True, drop=.22):
    """From -X to +X. Shirts, a sheet, hose and a child's smock, pegged."""
    m = Mesh(seed + 771); y = lambda x: h - drop * (1 - (2 * x / L) ** 2)
    if posts:
        for s in (-1, 1): m.beam((s * (L / 2 + .02), 0, 0), (s * (L / 2 + .06), h + .12, 0), .09, .09, tint=vary(m, .8), rough=.014, grime=.35)
    rope(m, [(x, y(x), 0) for x in np.linspace(-L / 2, L / 2, 13)], .006); x = -L / 2 + .35; i = seed; cols = [CREAM, "#8d9ca3", UNDYED, "#6f7b7c", "#a58372", "#cfc6b0"]
    while x < L / 2 - .5:
        k = ["sheet", "shirt", "hose", "smock", "shirt", "towel"][i % 6]; w = {"sheet": 1.15, "shirt": .72, "hose": .34, "smock": .48, "towel": .45}[k]
        if x + w > L / 2 - .15: break
        _washed(m, k, x, x + w, y, cols[(i * 5 + 1) % 6], i); x += w + m.rng.uniform(.06, .22); i += 1
    return m

def _washed(m, kind, x0, x1, y, colour, seed):
    """One piece of washing between x0 and x1. Shirts hang by the hem, sleeves down, as they dry best."""
    w = x1 - x0; c = (x0 + x1) / 2; r = np.random.default_rng(seed * 7 + 3); t = dye(colour, "linen") * .94; blow = .05 + .04 * math.sin(seed); f1, f2 = r.uniform(0, 6, 2)
    def hang(a, b, y0, h, shape=lambda v: 1.0, folds=6.0, deep=.030, off=0.0, ragged=.012, close=0.0, lean=0.0):
        n = max(7, int((b - a) / .035) + 1); U = np.linspace(-1, 1, n); V = np.linspace(0, 1, max(8, int(h / .07))); P = np.zeros((n, len(V), 3)); mid = (a + b) / 2; half = (b - a) / 2
        for j, v in enumerate(V):
            sag = -.035 * (1 - v) ** 3 * np.sin((U + 1) / 2 * pi) ** 2                               # droops between the pegs
            wave = np.sin(U * folds + f1 + .8 * v) * (.35 + .65 * v) + .5 * np.sin(U * folds * 2.3 + f2 - 1.3 * v) * (1 - .5 * v) + .35 * np.sin(v * 7 + U * 2 + f2) * v
            P[:, j, 0] = mid + U * half * shape(v) + .010 * np.sin(v * 5 + f1) + lean * v; P[:, j, 1] = np.array([y(mid + u * half) for u in U]) - y0 - h * v + sag + ragged * np.sin(U * 5 + f2) * v; P[:, j, 2] = off + deep * wave + blow * ((y0 + h * v) ** 1.5) + close * (U ** 2 - .5)
        m.cloth(P, .003, "linen", t, grime=.05)
    if kind in ("sheet", "towel"): hang(x0, x1, 0, 1.25 if kind == "sheet" else .62, folds=9.0 if kind == "sheet" else 4.0, deep=.045 if kind == "sheet" else .022)
    elif kind in ("shirt", "smock"):
        big = 1 if kind == "shirt" else .72; q = w * .36; H = .70 * big
        for side in (-1, 1): hang(c - q, c + q, 0, H, lambda v: 1.06 - .16 * v + .10 * np.clip(v - .8, 0, 1) * 5, 5.0, .020, side * .022, close=-side * .05)
        for e in (-1, 1):
            for side in (-1, 1): hang(c + e * q * .74 - .09 * big, c + e * q * .74 + .09 * big, H * .70, .66 * big, lambda v: 1.0 - .38 * v, 2.2, .010, side * .008, .02, -side * .05, e * q * .42)
        hang(c - q * .40, c + q * .40, H * .96, .07, lambda v: 1 - .25 * v, 3.0, .010, .01)
    else:
        hang(c - w * .46, c + w * .46, 0, .16, folds=4.0, deep=.012)
        for e in (-1, 1):
            for side in (-1, 1): hang(c + e * w * .23 - w * .23, c + e * w * .23 + w * .23, .08, .82, lambda v: 1.0 - .45 * v, 2.0, .012, side * .012, .02, -side * .06)
    for x in (x0 + .07, x1 - .07) if kind in ("sheet", "towel") else (c - w * .28, c + w * .28): m.box((x, y(x) + .005, .004), (.014, .075, .018), "oak", vary(m, 1.7), None, .004, "y")

def curtain(seed=0, w=.7, h=2.0, colour=RED, tied=False, folds=5):
    """Hangs from y=0 downwards, gathered. tied: pinched at two thirds."""
    m = Mesh(seed + 781); n, k = folds * 4 + 1, 8; U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, k), indexing="ij"); pin = 1 - (.62 * np.exp(-((V - .62) / .22) ** 2) if tied else 0); P = np.stack([U * w / 2 * pin + (.0 if not tied else w * .22 * np.exp(-((V - .62) / .25) ** 2)), -V * h, .045 * np.sin(U * pi * folds + seed) * (.6 + .4 * V) * (1 if not tied else pin) + .01 * np.sin(V * 5 + U)], 2)
    s = np.concatenate([np.zeros((1, k)), np.linalg.norm(np.diff(P, axis=0), axis=2)]).cumsum(0); m.cloth(P, .004, "linen", dye(colour, "linen", 1.0)); 
    if tied: m.tube([(w * .22 - w * .20, -h * .62, .05), (w * .22, -h * .64, .07), (w * .22 + w * .20, -h * .62, .05)], .014, 5, "brass", dye(GOLD, "brass"))
    return m

def banner(seed=0, w=1.3, h=2.36, colour=BLUE, sign="diamond", torn=False, pole=True):
    """Hangs from y=0, faces +Z and -Z. sign: 'diamond' (Frontera), 'stag', None."""
    m = Mesh(seed + 791); n, k = 11, 12; U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, k), indexing="ij"); tail = .10 * h * (1 - np.abs(np.abs(U) * 2 - 1)); H = V * (h * .90 + tail)
    if torn: H = H * (1 - .10 * np.clip(noise3(np.stack([U.ravel() * 3, 0 * U.ravel(), 0 * U.ravel()], 1), 2.0, seed), 0, 1).reshape(U.shape) * V)
    calm = lambda u, v: 1 - (.99 * np.exp(-(np.abs(u) / .80) ** 4 - (np.abs(np.asarray(v) - .42) / .30) ** 4) if sign else 0)      # the badge is stiff
    wave = lambda u, v: (.035 * np.sin(u * 5.2 + v * 2.2 + seed) * (.25 + v) + .015 * np.sin(v * 7 + seed)) * calm(u, v)
    P = np.stack([U * w / 2 * (1 - .02 * V), -H - .02, wave(U, V)], 2); T = np.repeat(np.repeat(dye(colour, "linen")[None, None], n, 0), k, 1); m.cloth(P, .004, "linen", dye(colour, "linen"))
    b = dye(GOLD, "brass"); 
    for s in (-1, 1):                                   # a gold hem either side
        E = np.stack([P[0 if s < 0 else -1], P[0 if s < 0 else -1] - [s * .05, 0, 0]], 0); m.cloth(E, .009, "linen", dye(GOLD, "linen"))
    E = np.stack([P[:, -1], P[:, -1] + [0, .05, 0]], 1); m.cloth(E, .009, "linen", dye(GOLD, "linen"))
    r = w * .30; cy = h * .42
    def patch(pts, colour_, off):
        q = np.array(pts, float); 
        for s in (-1, 1): p = np.column_stack([q[:, 0], -cy + q[:, 1], wave(q[:, 0] / (w / 2), np.full(len(q), cy / h) - q[:, 1] / h) + s * off]); m.flat(p, (0, 0, s), "linen", dye(colour_, "linen"))
    if sign == "diamond":
        for q, c_, o in ((r, GOLD, .009), (r * .72, colour, .014), (r * .46, GOLD, .019)):
            for sx in (-1, 1):
                for sy in (-1, 1): patch([(0, 0), (sx * q, 0), (0, sy * q * 1.15)], c_, o)
    elif sign == "stag": 
        for sx in (-1, 1):
            patch([(0, -r * .9), (sx * r * .16, -r * .75), (sx * r * .26, -.05 * r), (sx * r * .20, r * .25), (0, r * .3)], COPPER, .008); patch([(sx * r * .22, r * .05), (sx * r * .62, r * .22), (sx * r * .26, r * .22)], COPPER, .009)
            for a, b_ in (((.10, .28), (.42, .85)), ((.42, .85), (.32, 1.35)), ((.30, .62), (.72, .82)), ((.72, .82), (.80, 1.25)), ((.42, .85), (.62, 1.4))): d = np.array(b_) - a; nn = np.array([-d[1], d[0]]) / np.linalg.norm(d) * .035; patch([(sx * r * x_, r * y_) for x_, y_ in (np.array(a) - nn, np.array(b_) - nn * .5, np.array(b_) + nn * .5, np.array(a) + nn)], COPPER, .010)
    if pole: m.tube([(-w / 2 - .10, 0, 0), (w / 2 + .10, 0, 0)], .018, 7, "oak", vary(m, .7)); [m.lathe([(.018, 0), (.032, .02), (.0002, .06)], 8, "brass", b, (s * (w / 2 + .10), 0, 0), rot_z(-s * pi / 2)) for s in (-1, 1)]; rope(m, [(-w / 2, .01, 0), (0, .22, 0), (w / 2, .01, 0)], .006)
    return m

def rug(seed=0, w=1.4, L=2.0, colour="#7a3a33", trim=GOLD, kind="woven", worn=.4):
    """Lies flat. kind: 'woven' (border and lozenges), 'rag' (stripes), 'runner' (plain with gold edges)."""
    m = Mesh(seed + 801); nx, nz = (9, 17) if kind != "runner" else (9, max(12, int(L / .5))); U, V = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, nz), indexing="ij"); p = np.stack([U.ravel() * w / 2, V.ravel() * L / 2, 0 * U.ravel()], 1); y = .010 + .008 * np.clip(noise3(p, 1.6, seed), 0, 1).reshape(U.shape); edge = np.maximum(np.abs(U), np.abs(V)); y = np.where(edge > .99, .004, y)
    P = np.stack([U * w / 2 + .012 * np.sin(V * 5 + seed), y, V * L / 2], 2); c0, c1, c2 = dye(colour, "linen"), dye(trim, "linen"), dye("#3b4a4f", "linen"); k = np.exp(-(U / .45) ** 2) * worn * (.6 + .4 * noise3(p, 1.1, seed + 3).reshape(U.shape)); T = np.repeat(np.repeat(c0[None, None], nx, 0), nz, 1)
    if kind == "rag": pal = [dye(c, "linen") for c in (colour, UNDYED, "#4f5d66", "#7d6a48", CREAM)]; idx = (np.arange(nz) * 7 % 5); T = np.stack([np.repeat(np.array(pal[i])[None], nx, 0) for i in idx], 1)
    f = np.clip(k * .75 + .12 * noise3(p, .8, seed + 9).reshape(U.shape), 0, .7)[..., None]; T = T * (1 - f) + dye("#9a8c74", "linen") * f; m.grid(P, P[..., [0, 2]], "linen", np.clip(T, 0, 1), True, np.clip(k * .5, 0, .4), flip=True)
    def strip(a, b, ww, c):                             # laid-on bands
        a, b = np.array(a, float), np.array(b, float); d = unit(b - a); s_ = np.array([-d[2], 0, d[0]]) * ww / 2; q = max(2, int(np.linalg.norm(b - a) / .4)); C = a + (b - a) * np.linspace(0, 1, q + 1)[:, None]; m.grid(np.stack([C - s_, C + s_], 1), np.stack([np.repeat(np.linspace(0, 1, q + 1)[:, None], 2, 1), np.repeat([[0, ww]], q + 1, 0)], 2), "linen", c, flip=np.cross(C[1] - C[0], 2 * s_)[1] < 0)
    if kind in ("woven", "runner"):
        for s in (-1, 1): strip((s * w * .45, .0205, -L * .48), (s * w * .45, .0205, L * .48), .045, c1)
    if kind == "runner":
        for s in (-1, 1): strip((s * w * .39, .0205, -L * .485), (s * w * .39, .0205, L * .485), .012, c1 * .85)
        for i in range(max(1, int(L / 1.15))): z = -L / 2 + L * (i + .5) / max(1, int(L / 1.15)); q = w * .20; [m.flat([(q * e, .0195 + o, z), (0, .0195 + o, z + q * e * 1.4), (-q * e, .0195 + o, z), (0, .0195 + o, z - q * e * 1.4)], (0, 1, 0), "linen", c_) for e, o, c_ in ((1, 0, c1 * .8), (.84, .0012, dye(colour, "linen", .7)), (.42, .0024, c1 * .75))]
    if kind == "woven":
        for s in (-1, 1): strip((-w * .44, .0205, s * L * .46), (w * .44, .0205, s * L * .46), .05, c1); strip((-w * .38, .0205, s * L * .42), (w * .38, .0205, s * L * .42), .02, c2)
        for i in range(max(1, int(L / .7))): z = -L / 2 + L * (i + .5) / max(1, int(L / .7)); q = w * .22; m.flat([(q, .021, z), (0, .021, z + q), (-q, .021, z), (0, .021, z - q)], (0, 1, 0), "linen", c2); q *= .55; m.flat([(q, .022, z), (0, .022, z + q), (-q, .022, z), (0, .022, z - q)], (0, 1, 0), "linen", c1)
    if kind != "runner":
        for s in (-1, 1):
            for i in range(int(w / .035)): x = -w / 2 + (i + .5) * .035; m.flat([(x - .004, .005, s * L / 2), (x + .004, .005, s * L / 2), (x + m.rng.uniform(-.008, .008), .003, s * (L / 2 + .05))], (0, 1, 0), "linen", dye(CREAM, "linen"))
    return m

def tapestry(seed=0, w=2.4, h=1.9):
    """Old woven landscape, hangs from y=0, back at z=0: hills, trees and a stag."""
    m = Mesh(seed + 811); n, k = 25, 17; U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, k), indexing="ij"); P = np.stack([U * w / 2, -V * h - .03, .03 + .022 * np.sin(U * 9 + V)], 2); C = {k_: dye(c, "linen") for k_, c in dict(sky="#8f9c94", far="#6b7c70", near="#59663f", dark="#37442f", edge="#6d3530", gold="#a98a4a").items()}; T = np.zeros((n, k, 3))
    h1 = .42 + .10 * np.sin(U * 3 + 1); h2 = .62 + .07 * np.sin(U * 4.4 + 2); T[:] = C["sky"]; T[V > h1] = C["far"]; T[V > h2] = C["near"]; T[(V > h2 + .16)] = C["dark"]; b = np.maximum(np.abs(U), np.abs(V * 2 - 1)); T[b > .88] = C["edge"]; m.grid(P, P[..., :2], "linen", T, flip=np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0])[2] < 0)
    z = .062
    for i, (x, y, q) in enumerate(((-.66, .56, .28), (.6, .50, .34), (.78, .62, .24))): m.flat([(x * w / 2 - .02, -y * h - .02, z), (x * w / 2 + .02, -y * h - .02, z), (x * w / 2 + .015, -y * h + .16, z), (x * w / 2 - .015, -y * h + .16, z)], (0, 0, 1), "linen", dye("#4b3526", "linen")); a = np.linspace(0, tau, 10)[:-1]; m.flat([(x * w / 2 + math.cos(e) * q * .55, -y * h + .16 + q * .4 + math.sin(e) * q * .5, z + .002) for e in a], (0, 0, 1), "linen", C["dark"] * 1.15)
    s = .34; o = np.array([-.05, -h * .66, z + .003]); body = [(-.5, 0), (-.42, -.18), (.3, -.18), (.5, .0), (.45, .22), (-.4, .2)]; stag = dye("#b0885a", "linen")
    m.flat([o + [x * s, y * s, 0] for x, y in body], (0, 0, 1), "linen", stag); m.flat([o + [x * s, y * s, .001] for x, y in ((.28, .1), (.48, .1), (.68, .62), (.52, .66))], (0, 0, 1), "linen", stag); m.flat([o + [x * s, y * s, .001] for x, y in ((.5, .55), (.88, .5), (.86, .62), (.62, .74))], (0, 0, 1), "linen", stag)
    for x in (-.4, -.28, .28, .4): m.flat([o + [(x + e) * s, y * s, 0] for e, y in ((-.035, -.1), (.035, -.1), (.025, -.78), (-.02, -.78))], (0, 0, 1), "linen", stag)
    for a_, b_ in (((.6, .7), (.45, 1.15)), ((.52, .95), (.7, 1.2)), ((.64, .72), (.85, 1.1))): d = np.array(b_) - a_; nn = np.array([-d[1], d[0]]) / np.linalg.norm(d) * .025; m.flat([o + [*(q * s), .001] for q in (np.array(a_) - nn, np.array(b_) - nn, np.array(b_) + nn, np.array(a_) + nn)], (0, 0, 1), "linen", stag)
    m.tube([(-w / 2 - .12, 0, .04), (w / 2 + .12, 0, .04)], .02, 7, "oak", vary(m, .7)); return m


# --- the street ------------------------------------------------------------------------------------------------------------
def awning(seed=0, w=3.4, d=3.1, y=2.8, pitch=.11, colour=RED, second=CREAM, stripes=9, scallop=.30, sagging=.10):
    """A striped cloth over a frame: high edge at -Z when pitch is positive... front hem scalloped."""
    m = Mesh(seed + 821); n = stripes; ww = w * 1.19 / n; k = 7; sag_ = lambda u, v: -sagging * (1 - (2 * u - 1) ** 2) * math.sin(v * pi) - .03 * np.sin(u * 9 + seed) * math.sin(v * pi)
    for i in range(n):
        c = dye(colour if i % 2 == 0 else second, "linen", m.rng.uniform(.9, 1.05)); x0 = -w * 1.19 / 2 + i * ww; X = np.array([x0, x0 + ww / 2, x0 + ww]); P = np.zeros((3, k + 3, 3))
        for a, x in enumerate(X):
            u = (x + w * .595) / (w * 1.19)
            for j in range(k): v = j / (k - 1); P[a, j] = (x, y - math.sin(pitch) * (v - .5) * d + sag_(u, v), (v - .5) * d * math.cos(pitch))
            e = P[a, k - 1]; drop = scallop * (1.0 if a == 1 else .72); 
            for j in range(3): f = (j + 1) / 3; P[a, k + j] = e + [0, -drop * f, .035 * math.sin(f * 2 + x * 3)]
        m.cloth(P, .005, "linen", c, grime=.12)
    return m

GOODS = ("vegetables", "bread", "cloth", "pots", "fish", "apples", "empty")
def stall(seed=0, goods="vegetables", colour=RED):
    """The market stall where frontera._stall stands: counter 3.4 x 1.22 (front +Z), posts at 1.64 and 1.13, awning over it."""
    m = Mesh(seed + 831); v = .95
    for x in (-1, 1):
        for z, h in ((-1.13, 2.98), (1.13, 2.62)): m.beam((x * 1.64, 0, z), (x * 1.62, h, z), .085, .085, tint=vary(m, v), rough=.012, step=.6, grime=.35)
        m.beam((x * 1.62, 2.92, -1.32), (x * 1.62, 2.58, 1.42), .06, .07, tint=vary(m, v), rough=.01); m.beam((x * 1.63, .62, -1.13), (x * 1.63, .62, 1.13), .05, .07, tint=vary(m, v), rough=.008); m.beam((x * 1.63, 2.05, 1.13), (x * 1.20, 2.58, 1.13), .045, .05, tint=vary(m, v))
    for z, h in ((-1.13, 2.94), (1.13, 2.60)): m.beam((-1.78, h, z), (1.78, h, z), .07, .07, tint=vary(m, v), rough=.012)
    m.add(awning(seed, 3.4, 3.1, 2.83, .13, colour))
    for i in range(7): m.bar((-1.70 + (i + .5) * 3.4 / 7, .50, .575), (3.4 / 7 - .008, .785, .024), "oak", vary(m, v * 1.1), None, .006, "y", .003, 5, .35)       # their ends stop at the rails, or the light measured there would be black
    for s in (-1, 1):
        for i in range(3): m.box((s * 1.685, .50, -.42 + i * .40), (.024, .92, .39), "oak", vary(m, v * 1.05), None, .006, "y", .005, 1, .3)
    m.slab((0, .10, .02), (3.30, .03, 1.02), "oak", vary(m, v * .9), open=("-y",)); m.slab((0, .52, .02), (3.30, .025, 1.0), "oak", vary(m, v * .9), open=("-y",))            # what the seller sees: shelves with stock
    with coarse(.6):
        for i in range(4): m.add([crate(seed + i, .62, .30, .45), sack(seed + i, .40, .20, "slumped"), basket(seed + i, .21, .24, None, False), crate(seed + 9 + i, .5, .28, .42)][(i + seed) % 4], (-1.22 + i * .80, .12, -.22), rot_y(m.rng.uniform(-.2, .2)))
        for i in range(3): m.add([basket(seed + 5 + i, .20, .16, None, False), crate(seed + 5 + i, .5, .24, .36)][(i + seed) % 2], (-1.0 + i * 1.0, .535, -.24), rot_y(m.rng.uniform(-.2, .2)))
    m.box((0, .94, .60), (3.44, .10, .035), "oak", vary(m, v * .9), None, .008, "x", .004, 4); m.box((0, .06, .60), (3.44, .10, .03), "oak", vary(m, v * .8), None, .008, "x", .004, 4, .5)
    if goods in ("cloth", "pots"):
        for i in range(4): m.box((0, 1.015, -.46 + i * .31), (3.42, .032, .30), "oak", vary(m, v * 1.15), None, .007, "x", .004, 4)
    else:
        for i in range(2): m.box((0, .98 + (.10 if i == 0 else 0), -.46 + i * .31), (3.40, .03, .30), "oak", vary(m, v), None, .007, "x")
    n = 4; w = 3.36 / n
    if goods in ("vegetables", "apples", "bread", "fish", "empty"):
        what = {"vegetables": ["cabbages", "carrots", "onions", "leeks"], "apples": ["apples", "pears", "apples", "turnips"], "bread": ["bread", "bread", "bread", "bread"], "fish": ["fish", "fish", "fish", "fish"], "empty": [None] * 4}[goods]
        for i in range(n):
            t = Mesh(seed + i); tw, td = w - .03, 1.02
            for s in (-1, 1): t.box((s * tw / 2, .055, 0), (.02, .11, td), "oak", vary(m, 1.2), None, .005, "z", .003); t.box((0, .055, s * td / 2), (tw, .11, .02), "oak", vary(m, 1.2), None, .005, "x", .003)
            if what[i]: _tray(t, what[i], tw - .04, td - .04, .02, .09)
            else: t.slab((0, .01, 0), (tw, .016, td), "oak", vary(m, 1.0), open=("-y",)); t.stone((0, .02, .1), (.1, .03, .06), "straw", tn(.8), None, 2)
            m.add(t, (-1.68 + w * (i + .5), 1.10, .075), rot_x(.24))
        if goods == "vegetables": m.add(pumpkin(seed), (-2.02, 0, .80)); m.add(pumpkin(seed + 1), (-2.08, 0, 1.08), rot_y(2), .8); m.add(crate(seed, .6, .3, .42, True, "cabbages"), (2.05, 0, .55), rot_y(.2))
        if goods == "bread": m.add(basket(seed, .24, .24, "bread", False), (2.02, 0, .6))
        if goods == "fish": m.add(barrel(seed, .75, .27, True, "water"), (2.06, 0, .45)); [m.add(fish(seed + i), (-1.3 + i * .55, 2.30, 1.10), rot_x(-pi / 2)) for i in range(5)]
        if goods == "apples": m.add(barrel(seed, .75, .27, True, "apples"), (2.05, 0, .5)); m.add(sack(seed, .5, .2, "open", "onions"), (-2.0, 0, .75))
    elif goods == "cloth":
        cols = [BLUE, RED, "#6f7a48", UNDYED, "#6b4560", CREAM, "#a9743a", "#4b6a6e"]
        for i in range(8):
            for j in range(1 + (i * 5 + seed) % 4): fold(m, (-1.48 + i * .42, 1.033 + j * .062, .02), .38, .058, .78, cols[(i * 3 + j * 5 + seed) % 8])
        for i in range(3): m.add(curtain(seed + i, .62, 1.05, cols[i + 1], folds=4), (-1.0 + i * 1.0, 2.55, 1.02))
        m.add(scales(seed, False), (1.45, 1.03, -.35))
    elif goods == "pots":
        x = -1.5
        while x < 1.55:
            z = m.rng.uniform(-.25, .35); k = m.rng.integers(5)
            with coarse(.85): q = [pot(int(x * 9) + 40, .13, .22), jug(int(x * 9) + 40, .28), pot(int(x * 7) + 40, .10, .18, True, "#6b7d4a"), bowl(int(x * 5) + 40, "clay", None, .12), jug(int(x * 5) + 41, .20)][k]
            m.add(q, (x, 1.033, z), rot_y(m.rng.uniform(0, 6))); 
            if k == 3: m.add(q, (x + .01, 1.075, z), rot_y(1))
            x += m.rng.uniform(.17, .25)
        for i in range(4): m.add(pot(seed + i, .17, .34), (-2.05 + (i % 2) * .30 if i < 3 else 2.05, 0, .55 + (i // 2) * .32), rot_y(i))
    return m

def bracket_sign(seed=0, w=.9, h=.62, shape="board", emblem=None, colour="#3a2a22"):
    """Hangs out from a wall behind it: back at z=0, arm along +Z at y=0, board edge-on to the wall
    (faces ±X). shape: 'board', 'shield', 'round'. emblem: 'stag','loaf','pot','cloth','book','hammer'."""
    m = Mesh(seed + 841); iron = tn(.6); m.box((0, 0, .012), (.05, .36, .014), "iron", iron, None, .004, "y"); m.tube([(0, .10, .01), (0, .11, w * .5), (0, .10, w + .16)], .013, 6, "iron", iron); t = np.linspace(0, 1, 9); m.tube(np.stack([0 * t, -.16 + .26 * t ** 1.6, .01 + t * w * .55], 1), .009, 5, "iron", iron)
    a = np.linspace(0, 1.6 * tau * .55, 14); m.tube(np.stack([0 * a, .10 + .06 - (.012 + .010 * a) * np.cos(a), w + .16 + (.012 + .010 * a) * np.sin(a)], 1), .007, 4, "iron", iron, caps=False)
    y = -.05
    for z in (w * .22 + .06, w * .82 + .06): m.tube([(0, .10, z), (0, .02, z), (0, y, z)], .005, 4, "iron", iron, caps=False)
    o = {"board": [(-w / 2, -h), (w / 2, -h), (w / 2, -.04), (w * .3, 0), (-w * .3, 0), (-w / 2, -.04)], "shield": [(0, -h * 1.15), (w * .30, -h * .85), (w * .42, -h * .4), (w * .42, 0), (-w * .42, 0), (-w * .42, -h * .4), (-w * .30, -h * .85)], "round": [(math.cos(e) * h * .55, -h * .55 + math.sin(e) * h * .55) for e in np.linspace(0, tau, 17)[:-1]]}[shape]
    c = np.array(o).mean(0); at = (0, y, w * .52 + .06); R = rot_y(pi / 2); m.panel(o, .035, "oak", vary(m, .9), at, R); m.panel([(c + (np.array(q) - c) * .90) for q in o], .045, "paint", dye(colour, "paint"), at, R)
    if emblem:
        for s in (-1, 1): _emblem(m, emblem, h * .36, np.array(at) + [s * .026, c[1], -c[0] * 0], R if s > 0 else rot_y(-pi / 2))
    return m

def _emblem(m, kind, r, at, R):
    """A small carved and gilded device, lying in the x-y plane facing +Z."""
    g = dye(GOLD, "brass"); cu = dye(COPPER, "brass")
    with m.push(at, R):
        if kind == "stag": stag_head_flat(m, r, cu)
        elif kind == "loaf":
            m.panel([(math.cos(a) * r * 1.1, math.sin(a) * r * .62 - r * .1) for a in np.linspace(0, tau, 14)[:-1]], .02, "brass", g); [m.box((x * r, 0, .012), (.05 * r, .7 * r, .008), "brass", cu, rot_z(-.5), .002) for x in (-.45, 0, .45)]
        elif kind == "pot": m.panel([(-.45 * r, -r * .8), (.45 * r, -r * .8), (.8 * r, -.1 * r), (.62 * r, .45 * r), (.4 * r, .6 * r), (.55 * r, .9 * r), (-.55 * r, .9 * r), (-.4 * r, .6 * r), (-.62 * r, .45 * r), (-.8 * r, -.1 * r)], .02, "brass", cu)
        elif kind == "cloth": m.lathe([(.0002, -r), (r * .25, -r), (r * .25, r), (.0002, r)], 10, "linen", dye(BLUE, "linen"), (0, .2 * r, 0), rot_z(pi / 2)); m.panel([(-.7 * r, -.8 * r), (.7 * r, -.8 * r), (.7 * r, .1 * r), (-.7 * r, .1 * r)], .014, "linen", dye(BLUE, "linen"))
        elif kind == "book": [m.panel([(0, -.6 * r), (s * r, -.45 * r), (s * r, .65 * r), (0, .5 * r)][::s], .02, "smooth", dye("#e6dabb")) for s in (-1, 1)]; m.box((0, -.05 * r, .012), (.08 * r, 1.1 * r, .012), "brass", g, None, .002)
        elif kind == "hammer": m.box((0, -.15 * r, 0), (.16 * r, 1.6 * r, .02), "brass", g, rot_z(.5), .004); m.box((-.35 * r, .55 * r, .006), (1.0 * r, .42 * r, .026), "iron", tn(1.0), rot_z(.5), .005)
        else: [m.panel([(q, 0), (0, q), (-q, 0), (0, -q)], .012 + z, "brass" if c is g else "paint", c) for q, z, c in ((r, 0, g), (r * .7, .006, dye(BLUE, "paint")), (r * .42, .012, g))]

def stag_head_flat(m, r, t):
    """Face-on head with antlers, cut from copper."""
    m.panel([(0, -r * .95), (r * .17, -r * .78), (r * .24, -r * .2), (r * .20, r * .12), (-r * .20, r * .12), (-r * .24, -r * .2), (-r * .17, -r * .78)], .024, "brass", t)
    for s in (-1, 1):
        m.panel([(s * r * .2, -r * .02), (s * r * .6, r * .16), (s * r * .22, r * .12)][::s], .016, "brass", t)
        for a, b in (((.10, .1), (.42, .55)), ((.42, .55), (.34, .98)), ((.28, .36), (.74, .5)), ((.74, .5), (.82, .92)), ((.42, .55), (.62, 1.05))): a, b = np.array(a) * r * [s, 1], np.array(b) * r * [s, 1]; m.beam((*a, 0), (*b, 0), .055 * r * 1.6, .016, "brass", t, 0, (0, 0, 1), .003, 9)

def shop_sign(seed=0, w=3.2, h=.60, v=.8):
    """A long board to go flat on a wall (back at z=0, middle at y=0) between two iron straps. Lettering is a Label3D in front at z=.085."""
    m = Mesh(seed + 851)
    for i in range(2): m.box((0, -h / 4 + i * h / 2, .030), (w, h / 2 - .004, .035), "oak", vary(m, v), None, .008, "x", .004, 4, .15)
    for s in (-1, 1): m.box((0, s * (h / 2 + .015), .038), (w + .06, .045, .055), "oak", vary(m, v * .7), None, .012, "x", .003, 3); m.box((s * (w / 2 + .012), 0, .038), (.045, h, .055), "oak", vary(m, v * .7), None, .012, "y"); m.box((s * w * .36, 0, .052), (.05, h + .10, .012), "iron", vary(m, .7), None, .004, "y"); nails(m, [(s * w * .36, e * h * .4, .058) for e in (-1, 1)], .014)
    return m

def notice_board(seed=0, w=1.5, poor=True):
    """Two posts, a little shingled roof and a board of papers."""
    m = Mesh(seed + 861); v = .85
    for s in (-1, 1): m.beam((s * w / 2, 0, 0), (s * w / 2, 2.25, 0), .11, .11, tint=vary(m, v), rough=.01, grime=.4)
    for i in range(5): m.box((0, .92 + i * .20, -.01), (w - .10, .195, .03), "oak", vary(m, v * 1.1), None, .006, "x", .004, 2)
    m.box((0, .80, 0), (w, .06, .08), "oak", vary(m, v), None, .012, "x"); m.box((0, 1.86, 0), (w, .06, .08), "oak", vary(m, v), None, .012, "x"); m.add(shingles(seed, w + .4, .42, .62), (0, 2.22, 0))
    for i in range(9):
        x, y = -w * .36 + (i % 4) * w * .24 + m.rng.uniform(-.03, .03), 1.02 + (i // 4) * .30 + m.rng.uniform(-.03, .03); q = Mesh(seed + i); sheet(q, (0, 0, 0), m.rng.uniform(.18, .26), m.rng.uniform(.22, .30), 0, .022, dye(["#e6dabb", "#dccba2", "#e9e1cb", "#c7584a" if poor else "#e6dabb"][i % 4]), 6, i % 4 == 3); m.add(q, (x, y, .010 + i * .001), rot_z(m.rng.uniform(-.09, .09)) @ rot_x(pi / 2)); nails(m, [(x, y + .10, .028)], .008)
    return m

def shingles(seed=0, L=1.8, run=.6, rise=.5, skin="oak", v=.75, thick=.02):
    """A little ridge roof along x, laid in overlapping shingles; ridge at y=0, eaves run/rise below."""
    m = Mesh(seed + 871); s_ = math.hypot(run, rise); rows = max(2, round(s_ / .17)); a = math.atan2(rise, run)
    for side in (-1, 1):
        for r in range(rows):
            x = -L / 2 - m.rng.uniform(0, .05); t = (r + .62) / rows
            while x < L / 2 - .02:
                w = min(m.rng.uniform(.09, .16), L / 2 + .03 - x); c = np.array([x + w / 2, -t * rise + .022, side * t * run]); m.slab(c, (w - .006, thick * .7, s_ / rows * 1.45), skin, vary(m, v, .25), rot_x(side * (a + .06)) @ rot_y(m.rng.uniform(-.03, .03)), "z", .25, open=("-y", "-z" if side > 0 else "+z")); x += w
        m.slab((0, -.5 * rise - .02, side * .5 * run), (L - .06, .015, s_), "oak", tn(.4), rot_x(side * a), "x")
    m.box((0, .035, 0), (L + .04, .04, .09), "oak", vary(m, v), None, .012, "x", .005, 3); return m

def well(seed=0):
    """Stone ring about 1.5 m across, windlass, shingled roof, rope and bucket."""
    m = Mesh(seed + 881); R, H = .72, .80; rows = 4
    for r in range(rows):
        n = 13; off = (r % 2) * .5; h = H / rows
        for i in range(n): a = (i + off + m.rng.uniform(-.08, .08)) * tau / n; q = m.rng.uniform(.96, 1.05); m.stone((math.cos(a) * R, h * (r + .5), math.sin(a) * R), (.27 * q, h * 1.10, tau * R / n * 1.06), "cut", vary(m, .92, .25, .05), rot_y(-a), 2, .10, .80, .55 if r == 0 else .25)
    drop(m, lambda c, n: (n[:, 1] < -.75) | (c[:, 0] * n[:, 0] + c[:, 2] * n[:, 2] < -.25))
    for i in range(10): a = (i + .5) * tau / 10; m.box((math.cos(a) * R, H + .035, math.sin(a) * R), (.36, .09, tau * R / 10 * 1.02), "cut", vary(m, 1.05, .2), rot_y(-a), .022, None, .008, 2)
    m.lathe([(R - .13, H), (R - .13, .22)], 18, "rubble", tn(.5)); disc(m, .24, R - .12, "smooth", dye("#141b1a"), 18)
    for s in (-1, 1): m.beam((s * .86, 0, 0), (s * .86, 2.05, 0), .13, .13, tint=vary(m, .8), rough=.01, grime=.35); m.beam((s * .86, 1.72, 0), (s * .86, 2.0, .36), .06, .07, tint=vary(m, .8)); m.beam((s * .86, 1.72, 0), (s * .86, 2.0, -.36), .06, .07, tint=vary(m, .8))
    m.beam((-1.0, 2.52, 0), (1.0, 2.52, 0), .08, .10, tint=vary(m, .8)); [m.beam((s * .86, 2.0, 0), (s * .86, 2.52, 0), .10, .10, tint=vary(m, .8)) for s in (-1, 1)]; m.add(shingles(seed, 2.25, .72, .56), (0, 2.62, 0))
    m.lathe([(.0002, -.80), (.085, -.80), (.085, .80), (.0002, .80)], 12, "oak", vary(m, .9), (0, 1.42, 0), rot_z(pi / 2)); m.lathe([(.10, -.16), (.112, 0), (.10, .20)], 12, "linen", dye(BURLAP, "linen"), (0, 1.42, 0), rot_z(pi / 2)); m.tube([(.80, 1.42, 0), (1.02, 1.42, 0), (1.04, 1.18, .06), (1.22, 1.17, .06)], .016, 6, "iron", vary(m, .8))
    rope(m, [(.02, 1.42, .11), (.02, 1.1, .12), (.02, .98, .30)], .011); m.add(bucket(seed, .14, .25, "water"), (.02, H + .082, .0)) if False else m.add(bucket(seed, .135, .25), (.05, H + .082, .62), rot_y(.6)); m.add(bucket(seed + 1, .15, .27, "water"), (.95, 0, .62), rot_y(2)); return m

def hitching_post(seed=0, L=2.2):
    m = Mesh(seed + 891)
    for s in (-1, 1): m.beam((s * L / 2, 0, 0), (s * L / 2, 1.15, 0), .13, .13, tint=vary(m, .85), rough=.012, bevel=.03, grime=.4)
    m.tube([(-L / 2 - .15, .92, .01), (0, .90, 0), (L / 2 + .15, .93, 0)], .05, 9, "oak", vary(m, 1.1))
    for x in (-.4, .5): a = np.linspace(0, tau, 11); m.tube(np.stack([x + 0 * a, .82 + np.sin(a) * .055, .05 + np.cos(a) * .055], 1), .007, 5, "iron", vary(m, .8), caps=False)
    rope(m, [(.05, .96, 0), (.06, .85, .06), (.08, .5, .10), (.2, .10, .16), (.32, .02, .2)], .010); return m

def water_pump(seed=0):
    """A wooden pump with an iron spout over a stone basin (+Z)."""
    m = Mesh(seed + 901); m.beam((0, 0, 0), (0, 1.45, 0), .22, .22, tint=vary(m, .8), rough=.006, bevel=.035, grime=.35); m.lathe([(.17, 1.45), (.18, 1.48), (.10, 1.58), (.0002, 1.64)], 8, "iron", vary(m, .8))
    for y in (.25, .8, 1.3): KitMesh.box(m, (0, y, 0), (.24, .04, .24), "iron", vary(m, .75), None, .006)
    m.tube([(0, .92, .10), (0, .93, .26), (0, .88, .36), (0, .78, .38)], [.035, .033, .03, .03], 9, "iron", vary(m, .8)); m.tube([(.14, 1.2, 0), (.17, 1.32, 0), (.34, 1.20, .02), (.50, .82, .04), (.56, .62, .04)], [.014, .016, .014, .013, .018], 6, "iron", vary(m, .8)); m.add(_basin(seed), (0, 0, .62)); return m

def _basin(seed, w=.85, h=.36, d=.6):
    m = Mesh(seed + 905); 
    for s in (-1, 1): KitMesh.box(m, (0, h / 2, s * (d / 2 - .05)), (w, h, .11), "cut", vary(m, 1.0), None, .025, "x", .008, 3, .35); KitMesh.box(m, (s * (w / 2 - .055), h / 2, 0), (.11, h - .005, d - .2), "cut", vary(m, .95), None, .02, "z", .006, 2, .3)
    m.slab((0, h - .08, 0), (w - .2, .004, d - .2), "smooth", dye("#23312f"), open=("-y",)); return m

def stone_bench(seed=0, L=1.6):
    m = Mesh(seed + 911); KitMesh.box(m, (0, .42, 0), (L, .11, .42), "cut", vary(m, 1.05), None, .03, "x", .012, 4, .25); [KitMesh.box(m, (s * L * .34, .19, 0), (.22, .38, .34), "cut", vary(m, .95), None, .03, "y", .012, 2, .45) for s in (-1, 1)]; return m

def flower_box(seed=0, w=1.2, bloom=None):
    """For a window sill: back at z=0, top of the soil at y=.17."""
    m = Mesh(seed + 921); d = .22; m.box((0, .09, d - .012), (w, .18, .022), "oak", vary(m, 1.0), None, .006, "x", .003, 2, .15); m.box((0, .09, .012), (w, .18, .022), "oak", vary(m, 1.0), None, .006, "x"); [m.box((s * (w / 2 - .012), .09, d / 2), (.022, .178, d - .04), "oak", vary(m, 1.0), None, .006, "z") for s in (-1, 1)]; m.slab((0, .155, d / 2), (w - .03, .02, d - .03), "soil", tn(1.0), open=("-y",)); plants(m, (0, .16, d / 2), w * .46, d * .40, int(w * 20), seed, bloom); return m

BLOOMS = ["#b8423a", "#d9a63c", "#e6ddce", "#8a5a9a", "#c9718a"]
def plants(m, at, rx, rz, n, seed=0, bloom=None, h=.20):
    r = np.random.default_rng(seed + 77); at = np.asarray(at, float); c = dye(bloom or BLOOMS[seed % 5])
    for i in range(n):
        p = at + [r.uniform(-rx, rx), 0, r.uniform(-rz, rz)]; q = unit([r.uniform(-.5, .5), 1, r.uniform(-.3, .7)]); H = h * r.uniform(.5, 1.15); tip = p + q * H
        m.flat([p - [.002, 0, 0], p + [.002, 0, 0], tip], (0, 0, 1), "smooth", dye("#4c6430"))
        for k in range(3): a = r.uniform(0, tau); leaf(m, p + q * H * (.25 + .25 * k), (math.cos(a), .5, math.sin(a)), .085, .042, .5, dye("#4d6a2e", v=r.uniform(.6, 1.2)), .2, 2)
        if i % 2 == 0:
            f = unit(q + [0, .2, .6]); x = unit(np.cross(f, UP)); y = np.cross(x, f); rr = r.uniform(.016, .026); t = c * r.uniform(.88, 1.08)
            for k in range(5): a = k * tau / 5 + r.uniform(0, 1) * .2; e = x * math.cos(a) + y * math.sin(a); g = np.cross(f, e); m.flat([tip, tip + e * rr * .7 - g * rr * .5 + f * .004, tip + e * rr * 1.35 + f * .006, tip + e * rr * .7 + g * rr * .5 + f * .004], f, "smooth", np.clip(t, 0, 1))
            m.flat([tip + f * .005 + (x * math.cos(a) + y * math.sin(a)) * rr * .3 for a in np.linspace(0, tau, 6)[:-1]], f, "smooth", dye("#d8ac3c"))

def flower_pot(seed=0, r=.15, h=.24, bloom=None):
    m = Mesh(seed + 925); m.lathe([(.0002, 0), (r * .68, 0), (r * .92, h * .82), (r, h * .84), (r, h), (r * .88, h), (r * .86, h * .86)], 14, "clay", vary(m, 1.0), grime=.25); disc(m, h * .9, r * .87, "soil", tn(1.0), 12); plants(m, (0, h * .9, 0), r * .6, r * .6, 12, seed, bloom, .24); return m

def milestone(seed=0):
    m = Mesh(seed + 931); o = [(-.17, 0), (.17, 0), (.175, .55), (.12, .68), (0, .73), (-.12, .68), (-.175, .55)]; m.panel(o, .20, "rock", vary(m, 1.05), (0, 0, 0), rot_x(-.05) @ rot_z(.03), .3); m.panel([(x * .72, .30 + (y - .30) * .72) for x, y in o if y > .1] + [(-.12, .28), (.12, .28)], .004, "rock", vary(m, 1.5), (0, .02, .1015), rot_x(-.05) @ rot_z(.03)); [m.stone((x, .03, .10 - abs(x)), (.18, .11, .16), "rock", vary(m), rot_y(x * 5), grime=.5) for x in (-.24, .22)]; return m

def fingerpost(seed=0, arms=((0.0, 1.2, 2.1), (1.9, 1.1, 1.72))):
    """arms: (yaw, length, height); lettering is a Label3D .05 in front of each arm."""
    m = Mesh(seed + 941); m.beam((0, 0, 0), (.03, 2.5, 0), .14, .14, tint=vary(m, .85), rough=.014, bevel=.03, grime=.4); m.lathe([(.10, 0), (.0002, .12)], 4, "oak", vary(m, .8), (.03, 2.5, 0), rot_y(pi / 4), False)
    for y, L, h in arms: m.panel([(-.12, -.15), (L - .14, -.14), (L, 0), (L - .14, .14), (-.12, .15)], .045, "oak", vary(m, 1.15), (.02, h, 0), rot_y(-y) @ np.diag([1, 1, 1.0]) @ rot_x(0), .15); nails(m, [(.03, h + .08, .08), (.03, h - .08, .08)], .012)
    for i in range(3): a = i * 2.1; m.stone((math.cos(a) * .17, .05, math.sin(a) * .17), (.26, .16, .2), "rock", vary(m), rot_y(a), grime=.5)
    return m

def scaffold(seed=0, w=2.6, d=1.1, h=3.9, lifts=2):
    """One bay of lashed poles with plank platforms, a ladder and a bucket on a rope."""
    m = Mesh(seed + 951); pole = lambda a, b, r=.042: m.tube([np.array(a, float), (np.array(a, float) + b) / 2 + m.rng.uniform(-.015, .015, 3), np.array(b, float)], [r * 1.05, r, r * .92], 7, "oak", vary(m, 1.05, .2, .05))
    lash = lambda x, y, z: m.lathe([(.055, -.035), (.062, 0), (.055, .035)], 6, "linen", dye(BURLAP, "linen"), (x, y, z), rot_z(.5))
    for sx in (-1, 1):
        for sz in (-1, 1): pole((sx * w / 2, 0, sz * d / 2), (sx * (w / 2 + m.rng.uniform(-.03, .03)), h + m.rng.uniform(0, .4), sz * d / 2))
    for l in range(lifts):
        y = (l + 1) * h / (lifts + .25) 
        for sz in (-1, 1): pole((-w / 2 - .25, y, sz * (d / 2 + .06)), (w / 2 + .25, y, sz * (d / 2 + .06)), .038); pole((-w / 2 - .2, y + .95, sz * (d / 2 + .06)), (w / 2 + .2, y + .95, sz * (d / 2 + .06)), .030) if sz > 0 else None
        for x in (-w / 2, 0, w / 2): pole((x, y + .07, -d / 2 - .22), (x, y + .07, d / 2 + .22), .034)
        for i in range(4): m.box((m.rng.uniform(-.1, .1), y + .13, -d / 2 + .14 + i * (d - .28) / 3), (w + .5, .04, .24), "oak", vary(m, 1.25), rot_y(m.rng.uniform(-.02, .02)), .008, "x", .010, 4, .3)
        for sx in (-1, 1):
            for sz in (-1, 1): lash(sx * w / 2, y, sz * d / 2)
    pole((-w / 2, .1, d / 2 + .08), (w / 2, h * .44, d / 2 + .08), .03); m.add(ladder(seed, 2.4), (w * .28, 0, d / 2 + .55), rot_x(-.20)); y = lifts * h / (lifts + .25); m.add(bucket(seed), (-w * .3, y + .15, 0)); rope(m, [(-w * .1, y + 1.0, d / 2 + .1), (-w * .1, .9, d / 2 + .22)], .010); m.add(bucket(seed + 1), (-w * .1, .50, d / 2 + .24)); return m

def timber_pile(seed=0, L=2.8, n=9):
    """Squared beams on bearers, along x."""
    m = Mesh(seed + 961); [m.beam((x, .05, -.42), (x, .05, .42), .10, .10, tint=vary(m, .8), grime=.5) for x in (-L * .32, L * .32)]; k = 0; y = .10
    for row in (4, 3, 2):
        for i in range(row): q = m.rng.uniform(-.12, .12); m.beam((-L / 2 + q, y + .09, (i - (row - 1) / 2) * .205), (L / 2 + q, y + .09, (i - (row - 1) / 2) * .205 + m.rng.uniform(-.02, .02)), .19, .18, tint=vary(m, 1.7, .15), rough=.010, bevel=.012)
        y += .18
    return m

def plank_pile(seed=0, L=2.4, w=.9, n=6):
    m = Mesh(seed + 965); [m.beam((x, .04, -w / 2), (x, .04, w / 2), .08, .08, tint=vary(m, .8), grime=.5) for x in (-L * .33, L * .33)]
    for j in range(n):
        for i in range(4): m.box((m.rng.uniform(-.06, .06), .10 + j * .042, -w / 2 + w / 4 * (i + .5)), (L + m.rng.uniform(-.1, .1), .036, w / 4 - .012), "oak", vary(m, 1.8, .15), rot_y(m.rng.uniform(-.012, .012)), .005, "x", .003, 2)
        if j == n // 2 - 1 and n > 4: [m.box((x, .10 + j * .042 + .026, 0), (.03, .016, w), "oak", vary(m, 1.2), None, .003, "z") for x in (-L * .33, L * .33)]
    return m

def stone_pile(seed=0, n=22, w=1.4):
    m = Mesh(seed + 971); i = 0; y = 0
    for row, k in enumerate((n // 2, n // 3, n - n // 2 - n // 3)):
        c = max(1, round(k / 2))
        for j in range(k): x = -w / 2 * (1 - row * .18) + (j % c + .5) * w * (1 - row * .18) / c; z = (j // c - .5) * .36 * (1 - row * .15); m.stone((x + m.rng.uniform(-.03, .03), y + .12, z + m.rng.uniform(-.03, .03)), (w / c * .95, .26, .36), "rock", vary(m, 1.1, .2, .05), rot_y(m.rng.uniform(-.25, .25)), 2, .12, .8, .4 if row == 0 else .15)
        y += .22
    return m

def brick_pile(seed=0, rows=6):
    m = Mesh(seed + 975)
    for r in range(rows):
        for i in range(5 if r < rows - 1 else 3):
            for j in range(2): m.box((-.42 + i * .21, .045 + r * .078, -.13 + j * .26) if r % 2 == 0 else (-.42 + i * .21, .045 + r * .078, -.13 + j * .26), (.105 * 1.9, .072, .25), "brick", vary(m, 1.0, .22), rot_y(m.rng.uniform(-.05, .05)), .006, "z", .004, 1, .2)
    m.box((.68, .04, .12), (.22, .07, .105), "brick", vary(m, 1.0), rot_y(.7), .006); return m

def tarpaulin(seed=0, w=1.8, d=1.2, h=.8, colour="#6f6a55"):
    """An oiled cloth roped over something square."""
    m = Mesh(seed + 981); n, k = 19, 15; U, V = np.meshgrid(np.linspace(-1.5, 1.5, n), np.linspace(-1.6, 1.6, k), indexing="ij"); ox, oz = np.maximum(np.abs(U) - 1, 0), np.maximum(np.abs(V) - 1, 0); drop = np.minimum(np.hypot(ox * w / 2, oz * d / 2) * 1.6, 1e9); p = np.stack([U.ravel(), V.ravel(), 0 * U.ravel()], 1); q = noise3(p, 1.8, seed).reshape(U.shape); X = np.clip(U, -1, 1) * w / 2 + np.sign(U) * ox * w * .10; Z = np.clip(V, -1, 1) * d / 2 + np.sign(V) * oz * d * .12; Y = np.maximum(h + .05 * q - drop, .012 + .02 * (q + 1)); f = np.where(drop > 0, .035 * np.sin(U * 7 + V * 9), 0); P = np.stack([X + f * (ox > 0), Y, Z + f * (oz > 0)], 2); m.cloth(P, .006, "linen", dye(colour, "linen"), grime=.2)
    for x in (-w * .28, w * .3): rope(m, [(x, .02, -d / 2 - .14), (x, h * .6, -d / 2 - .05), (x, h + .05, -d * .4), (x, h + .05, d * .4), (x, h * .6, d / 2 + .05), (x, .02, d / 2 + .14)], .012)
    return m

def survey_stakes(seed=0, L=3.0, n=4):
    """Stakes along x with a chalked line and red rags."""
    m = Mesh(seed + 991); X = np.linspace(-L / 2, L / 2, n)
    for i, x in enumerate(X): m.beam((x, 0, 0), (x + m.rng.uniform(-.03, .03), .62, m.rng.uniform(-.03, .03)), .035, .035, tint=vary(m, 1.8), rough=.003, bevel=.008); m.cloth(np.array([[[x + .02, .60, .0], [x + .02, .54, 0]], [[x + .10, .58, .02], [x + .10, .52, .015]], [[x + .17, .54, 0], [x + .16, .49, .01]]]), .002, "linen", dye("#b03a2e", "linen"))
    m.tube([(x + d, .50 - (0 if d == 0 else .012), 0) for x in X[:-1] for d in (0, L / (n - 1) / 2)] + [(X[-1], .50, 0)], .0035, 4, "linen", dye("#efe8d6", "linen"), caps=False); m.lathe([(.0002, 0), (.03, .01), (.035, .04), (.02, .07), (.0002, .075)], 8, "oak", vary(m, 1.4), (X[0] + .1, 0, .14)); m.add(hammer(seed), (X[0] + .28, .03, .2), rot_z(pi / 2 - .1) @ rot_y(.0)); return m


# --- the tavern and the hall ---------------------------------------------------------------------------------------------------
def bottle_rack(seed=0, w=1.2, h=.9):
    """Pigeonholes of bottles lying neck out. Back at z=-.17."""
    m = Mesh(seed + 1001); d = .34; nx, ny = max(2, round(w / .15)), max(2, round(h / .15))
    for i in range(nx + 1): m.box((-w / 2 + w / nx * i, h / 2, 0), (.014, h, d), "oak", vary(m, .8), None, .003, "y")
    for j in range(ny + 1): m.box((0, h / ny * j, 0), (w, .014, d), "oak", vary(m, .8), None, .003, "x")
    m.slab((0, h / 2, -d / 2), (w, h, .012), "oak", tn(.4))
    with coarse(.6):
        for i in range(nx):
            for j in range(ny):
                if m.rng.random() < .75: m.add(bottle(int(m.rng.integers(99)), lying=True), (-w / 2 + w / nx * (i + .5), h / ny * j + .008, .06))
    return m

def bar_counter(seed=0, L=6.8, w=.94, h=1.27, top=1.26):
    """Along x, drinkers at +Z: panelled front, brass foot rail, thick waxed top; shelves behind."""
    m = Mesh(seed + 1011); v = .55; n = 8; z = w / 2; H = h - .08
    for i in range(3): KitMesh.box(m, (0, H + .04, -top / 2 + top / 3 * (i + .5)), (L + .36, .085, top / 3 - .003), "oak", vary(m, v * 1.7, .10), None, .016, "x", .005, 9)
    m.box((0, H - .05, z + .03), (L + .08, .09, .06), "oak", vary(m, v), None, .02, "x", .003, 6); m.box((0, .08, z + .01), (L, .16, .05), "oak", vary(m, v * .8), None, .014, "x", .003, 6, .3)
    for i in range(n):
        x = -L / 2 + L / n * (i + .5); pane(m, (x, H / 2 + .03, z - .012), L / n - .10, H - .36, "oak", vary(m, v * 1.35))
        for s in (-1, 1): m.box((x, H / 2 + .03 + s * (H / 2 - .16), z), (L / n - .10, .07, .04), "oak", vary(m, v), None, .010, "x")
    for i in range(n + 1): m.box((-L / 2 + L / n * i, H / 2, z + .005), (.11, H - .04, .06), "oak", vary(m, v), None, .012, "y", .002, 2, .1)
    for s in (-1, 1):
        for i in range(4): m.box((s * (L / 2 - .02), H / 2, -w / 2 + w / 4 * (i + .5)), (.04, H, w / 4 - .003), "oak", vary(m, v), None, .006, "y", 0, 2)
    m.box((0, .62, -.06), (L - .1, .03, w - .30), "oak", vary(m, v), None, .006, "x"); m.box((0, .12, -.06), (L - .1, .03, w - .30), "oak", vary(m, v), None, .006, "x")
    b = dye(BRASS, "brass"); m.tube([(-L / 2 + .1, .20, z + .20), (0, .20, z + .20), (L / 2 - .1, .20, z + .20)], .022, 9, "brass", b); [m.tube([(x, .08, z + .02), (x, .14, z + .12), (x, .20, z + .20)], .013, 6, "brass", b, caps=False) for x in np.linspace(-L / 2 + .4, L / 2 - .4, 5)]
    return m

def beer_pump(seed=0):
    m = Mesh(seed + 1015); b = dye(BRASS, "brass"); m.lathe([(.0002, 0), (.06, 0), (.055, .02), (.035, .05), (.035, .20), (.045, .22), (.0002, .24)], 12, "brass", b); m.tube([(0, .16, .03), (0, .17, .10), (0, .12, .13)], .011, 7, "brass", b); m.tube([(0, .22, 0), (0, .34, -.02), (0, .46, -.05)], [.010, .012, .018], 8, "oak", vary(m, .7)); return m

def stag_trophy(seed=0, r=1.0):
    """The Copper Stag himself: a mounted head on a shield, copper antlers. Back at z=0, middle of the shield at y=0."""
    m = Mesh(seed + 1021); m.panel([(0, -.42), (.24, -.26), (.30, .05), (.24, .30), (0, .38), (-.24, .30), (-.30, .05), (-.24, -.26)], .05, "oak", vary(m, .55), (0, 0, .025)); hide, pale, nose = dye("#6d4a2f", "leather"), dye("#a98a66", "leather"), dye("#1d1613")
    neck = np.array([(0, -.10, .03), (0, -.05, .18), (0, .10, .33), (0, .24, .42)]); m.tube(neck, [.20, .175, .125, .10], 12, "leather", hide, caps=False)
    def fn(D, P): t = np.clip(P[..., 2] / .19, -1, 1); k = np.where(t > 0, 1 - .52 * np.abs(t) ** 1.3, 1 - .08 * t * t); return np.stack([P[..., 0] * k, P[..., 1] * k - .02 * np.clip(t, 0, 1), P[..., 2]], 2)
    blob(m, (0, .28, .56), (.20, .21, .42), "leather", lambda D: np.where(D[..., 1:2] < -.45, pale, hide), 9, 12, fn, .02, rot=rot_x(.28)); blob(m, (0, .213, .755), (.07, .055, .05), "smooth", nose, 5, 8)
    for s in (-1, 1):
        m.lathe([(.016, 0), (.012, .008), (.0002, .011)], 8, "smooth", dye("#120d0a"), (s * .082, .325, .60), rot_y(s * 1.15) @ rot_x(pi / 2)); leaf(m, (s * .08, .37, .44), (s * 1, .28, -.1), .20, .10, .15, hide, .45, 3, "leather")
        c = dye(COPPER, "brass"); main = np.array([(.05, .38, .46), (.16, .52, .38), (.33, .70, .30), (.42, .90, .32), (.40, 1.10, .44)]) * [s, 1, 1]; m.tube(main, [.026, .023, .020, .016, .004], 7, "brass", c)
        for a, b, k in ((0, (.10, .56, .62), .012), (1, (.24, .66, .58), .013), (2, (.42, .86, .50), .012), (3, (.60, 1.08, .30), .013), (3, (.34, 1.12, .20), .011)): b = np.array(b) * [s, 1, 1]; m.tube([main[a] * .5 + main[min(a + 1, 4)] * .5, (main[a] * .5 + main[min(a + 1, 4)] * .5) * .45 + b * .55 + [0, -.03, 0], b], [k * 1.3, k, .003], 6, "brass", c, caps=False)
    if r != 1: o = Mesh(1); o.add(m, (0, 0, 0), None, r); return o
    return m

def portrait(seed=0, w=.8, h=1.0, empty=False):
    """A gilt frame with a dark ancestor. Back at z=0, middle at y=0. empty: only the pale patch is left."""
    m = Mesh(seed + 1031); g = dye("#a07c3c", "brass"); f = .08
    for s in (-1, 1): m.box((s * (w / 2 - f / 2), 0, .025), (f, h, .05), "brass", g, None, .018, "y"); m.box((0, s * (h / 2 - f / 2), .025), (w - .02, f, .052), "brass", g, None, .018, "x"); m.box((s * (w / 2 - f - .01), 0, .018), (.02, h - 2 * f, .03), "oak", vary(m, .4), None, .005, "y"); m.box((0, s * (h / 2 - f - .01), .018), (w - 2 * f, .02, .03), "oak", vary(m, .4), None, .005, "x")
    z = .016; iw, ih = w / 2 - f, h / 2 - f; q = min(iw, ih); D = lambda c, v=1.0: dye(c, "smooth", v * .75); back = D(["#4a3c28", "#36423c", "#4d3a2c"][seed % 3])
    U, V = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(-1, 1, 8), indexing="ij"); glow_ = np.exp(-((U + .35) ** 2 + (V - .3) ** 2) / .55)[..., None]; m.grid(np.stack([U * iw, V * ih, 0 * U + z], 2), np.stack([U, V], 2), "smooth", back * (.45 + .50 * glow_))
    if empty: return m
    tone = lambda x, y: np.clip(.80 - x / q * .55 + y / q * .25, .30, 1.05)                   # studio light from the upper left, dark varnish elsewhere
    def lay(pts, c, dz, c2=None): 
        p_ = np.array(pts, float); mid = p_.mean(0); n = len(p_); R0 = np.stack([mid + (p_ - mid) * k for k in (.001, .6, 1.0)]); R0 = np.concatenate([R0, R0[:, :1]], 1); P = np.concatenate([R0, np.full(R0.shape[:2] + (1,), z + dz)], 2); T = c * tone(P[..., 0], P[..., 1])[..., None]; T[-1] *= .72; ar = np.cross(p_[1] - p_[0], p_[2] - p_[0]); m.grid(P, P[..., :2], "smooth", T, closed=True, flip=ar < 0)
    e = lambda cx, cy, rx, ry, k=12, turn_=0.0: [(cx + math.cos(a) * rx * math.cos(turn_) - math.sin(a) * ry * math.sin(turn_), cy + math.cos(a) * rx * math.sin(turn_) + math.sin(a) * ry * math.cos(turn_)) for a in np.linspace(0, tau, k + 1)[:-1]]
    coat_ = D(["#4c1f1e", "#22303f", "#343a28", "#352a3c"][seed % 4]); skin_ = D(["#b98d6a", "#a87c5b", "#c09a78"][seed % 3]); hair = D(["#7b7468", "#33251a", "#5a3d24"][seed % 3]); lace = D("#b9ad92")
    lay([(-iw * .86, -ih * .985), (iw * .90, -ih * .985), (iw * .82, -ih * .55), (iw * .50, -ih * .30), (q * .20, -ih * .14), (-q * .20, -ih * .14), (-iw * .52, -ih * .32), (-iw * .80, -ih * .60)], coat_, .001)
    lay(e(q * .02, ih * .20, q * .40, q * .52), hair, .002); lay([(-q * .13, -ih * .28), (q * .15, -ih * .28), (q * .13, ih * .06), (-q * .11, ih * .06)], skin_ * .8, .0025); lay([(-q * .24, -ih * .17), (-q * .06, -ih * .13), (q * .02, -ih * .20), (q * .10, -ih * .13), (q * .28, -ih * .18), (q * .16, -ih * .40), (q * .02, -ih * .46), (-q * .14, -ih * .38)], lace, .003); lay(e(0, ih * .20, q * .265, q * .37, 14), skin_, .004)
    for s in (-1, 1): lay(e(s * q * .105 - q * .015, ih * .25, q * .040, q * .020, 7), D("#1d1410"), .005); lay(e(s * q * .11 - q * .015, ih * .25 + q * .055, q * .060, q * .011, 7, -s * .12), hair * .7, .005)
    lay([(-q * .035, ih * .25), (q * .012, ih * .25), (q * .035, ih * .20 - q * .09), (-q * .045, ih * .20 - q * .09)], skin_ * 1.10, .0048); lay(e(-q * .008, ih * .20 - q * .19, q * .070, q * .016, 8), D("#7a3d31"), .005)
    if seed % 2: lay([(-q * .23, ih * .20 - q * .14), (-q * .07, ih * .20 - q * .13), (q * .06, ih * .20 - q * .13), (q * .22, ih * .20 - q * .14), (q * .15, ih * .20 - q * .38), (0, ih * .20 - q * .50), (-q * .15, ih * .20 - q * .38)], hair * 1.1, .0045); lay(e(-q * .008, ih * .20 - q * .20, q * .060, q * .012, 8), D("#6a352b"), .0055)
    return m

def armour_stand(seed=0):
    """A dented harness on a cross of oak."""
    m = Mesh(seed + 1041); st = dye("#b9bdbf", "brass"); m.box((0, .03, 0), (.55, .06, .12), "oak", vary(m, .7)); m.box((0, .032, 0), (.12, .06, .5), "oak", vary(m, .7)); m.beam((0, .05, 0), (0, 1.5, 0), .07, .07, tint=vary(m, .8)); m.beam((-.26, 1.38, 0), (.26, 1.38, 0), .06, .05, tint=vary(m, .8)); A = np.linspace(0, tau, 21)
    def shell(prof, at=(0, 0, 0), rot=None, sx=1.0, sz=.72): 
        P = np.stack([np.stack([np.cos(A) * r * sx, np.full(21, y), np.sin(A) * r * sz * (1 + .12 * np.clip(np.sin(A), 0, 1) ** 8)], 1) for r, y in prof]); 
        with m.push(at, rot): m.grid(P, P[..., :2], "brass", st, closed=True)
    shell([(.14, 1.44), (.17, 1.40), (.215, 1.28), (.22, 1.15), (.18, .98), (.165, .94)][::-1]); shell([(.18, .94), (.21, .86), (.235, .76), (.225, .75)][::-1]); shell([(.0002, 1.86), (.08, 1.845), (.115, 1.77), (.118, 1.66), (.105, 1.56), (.12, 1.50)][::-1], sz=1.12); m.box((0, 1.69, .125), (.16, .012, .02), "smooth", dye("#0c0c0c"), None, .002); m.box((0, 1.72, .118), (.012, .22, .02), "brass", st, None, .003, "y")
    for s in (-1, 1):
        blob(m, (s * .265, 1.36, 0), (.17, .16, .19), "brass", st, 6, 10, lump=.02); m.tube([(s * .30, 1.32, 0), (s * .33, 1.12, .02), (s * .32, .90, .08)], [.058, .055, .042], 9, "brass", st); m.lathe([(.05, 0), (.062, .05), (.045, .10)], 9, "brass", st, (s * .32, .82, .10)); m.tube([(s * .10, .74, .0), (s * .11, .50, .02), (s * .11, .30, .0), (s * .11, .08, .01)], [.085, .068, .058, .05], 9, "brass", st); blob(m, (s * .11, .44, .055), (.10, .11, .08), "brass", st, 5, 8, lump=0); blob(m, (s * .11, .055, .07), (.10, .09, .26), "brass", st, 5, 9, lump=.02)
    m.tube([(-.17, .99, .10), (0, .955, .15), (.17, .99, .10)], .014, 5, "leather", tn(1.0), caps=False); return m

def sword(seed=0, L=.95, wood=False):
    """Point down, pommel up; blade along y from 0."""
    m = Mesh(seed + 1051); sk, t = ("oak", vary(m, 1.6)) if wood else ("brass", dye("#a9adb0", "brass")); b = L * .8; q = [(0, 0), (.022, .06), (.024, b), (-.024, b), (-.022, .06)]; m.panel(q, .014 if wood else .007, sk, t); m.box((0, b + .012, 0), (.20, .024, .022), sk if wood else "iron", t if wood else tn(.8), None, .005, "x"); m.tube([(0, b + .02, 0), (0, L - .02, 0)], .014, 7, "leather", vary(m, .9)); m.lathe([(.0002, 0), (.022, .012), (.022, .024), (.0002, .036)], 8, sk if wood else "iron", t if wood else tn(.8), (0, L - .02, 0)); return m

def weapon_rack(seed=0, w=1.8, wood=True):
    m = Mesh(seed + 1055); [m.beam((s * w / 2, 0, 0), (s * w / 2, 1.25, 0), .08, .08, tint=vary(m, .85), grime=.3) for s in (-1, 1)]; [m.box((s * w / 2, .04, .05), (.10, .08, .52), "oak", vary(m, .85), None, .012, "z") for s in (-1, 1)]; m.box((0, 1.05, -.05), (w, .09, .04), "oak", vary(m, .95), None, .008, "x"); m.box((0, .22, .05), (w, .05, .16), "oak", vary(m, .9), None, .008, "x")
    for i in range(6): m.add(sword(seed + i, .98 + .05 * (i % 3), wood or i % 3 == 0), (-w / 2 + .2 + i * (w - .4) / 5, .25, .07), rot_x(-.12))
    m.tube([(-w / 2 + .05, .0, .30), (-w / 2 + .12, 2.2, -.02)], .016, 6, "oak", vary(m, 1.4)); m.lathe([(.014, 0), (.030, .06), (.0002, .26)], 4, "iron", tn(1.2), (-w / 2 + .12, 2.18, -.02), None, False); return m

def shield(seed=0, colour=BLUE, sign="diamond"):
    """Back at z=0, middle at y=0."""
    m = Mesh(seed + 1057); o = [(0, -.42), (.17, -.24), (.27, -.02), (.28, .30), (0, .35), (-.28, .30), (-.27, -.02), (-.17, -.24)]; m.panel(o, .04, "iron", tn(.9), (0, 0, .02)); m.panel([(x * .92, y * .92) for x, y in o], .05, "paint", dye(colour, "paint"), (0, 0, .02)); _emblem(m, sign, .15, (0, .04, .05), np.eye(3)); return m

def training_dummy(seed=0):
    m = Mesh(seed + 1061); m.box((0, .04, 0), (.9, .08, .12), "oak", vary(m, .8), None, .015, "x", grime=.5); m.box((0, .045, 0), (.12, .08, .9), "oak", vary(m, .8), None, .015, "z", grime=.5); m.beam((0, 0, 0), (0, 1.45, 0), .11, .11, tint=vary(m, .9), rough=.01, grime=.3); m.beam((-.52, 1.32, 0), (.52, 1.34, 0), .08, .08, tint=vary(m, .95), rough=.012)
    blob(m, (0, 1.10, 0), (.44, .74, .32), "linen", dye(BURLAP, "linen"), 9, 14, None, .10, 2.4, grime=.2); blob(m, (0, 1.62, 0), (.25, .30, .25), "linen", dye("#b09a70", "linen"), 7, 11, None, .08); [rope(m, [(math.cos(a) * .22, y, math.sin(a) * .165) for a in np.linspace(0, tau, 13)], .010) for y in (.86, 1.12, 1.34)]; rope(m, [(math.cos(a) * .08, 1.47, math.sin(a) * .08) for a in np.linspace(0, tau, 9)], .010); _wisps(m, 26, (.17, 1.75, .13)); m.box((.03, 1.05, .165), (.20, .02, .012), "smooth", dye("#4a3a28"), rot_z(.6), .002, "x"); return m

def archery_target(seed=0, r=.55):
    m = Mesh(seed + 1071); R = rot_x(pi / 2); c = (0, 1.05, 0); T = rot_x(-.12)
    with m.push(c, T):
        for i in range(6): q0, q1 = r * i / 6, r * (i + 1) / 6; m.lathe([(q1 + .002, -.05), (q1, .035 + .012 * (i % 2)), (max(q0, .0002), .045)] if i == 5 else [(q1, .035), ((q0 + q1) / 2, .048), (max(q0, .0002), .036)], 22, "straw", dye("#b89c60", "straw", m.rng.uniform(.8, 1.1)), (0, 0, 0), R)
        disc_ = lambda q, z, h: m.flat([(math.cos(a) * q, math.sin(a) * q, z) for a in np.linspace(0, tau, 21)[:-1]], (0, 0, 1), "linen", dye(h, "linen")); disc_(r * .78, .052, CREAM); disc_(r * .56, .054, "#33566e"); disc_(r * .34, .056, "#9a332c"); disc_(r * .12, .058, GOLD)
        for i in range(3): x, y = m.rng.uniform(-.25, .25, 2); m.tube([(x, y, .03), (x + .02, y + .02, .62)], .004, 5, "oak", vary(m, 1.8)); [m.flat([(x + .015, y + .015, .50), (x + .02, y + .02, .60), (x + .02 + math.cos(a) * .03, y + .02 + math.sin(a) * .03, .60), (x + .015 + math.cos(a) * .03, y + .015 + math.sin(a) * .03, .53)], (math.sin(a), -math.cos(a), 0), "smooth", dye("#d8d2c0")) for a in (0, 2.1, 4.2)]
    for x, z in ((-.42, .22), (.42, .22), (0, -.62)): m.beam((x, 0, z), (x * .18, 1.72 if z > 0 else 1.6, -.10), .055, .055, tint=vary(m, .95), rough=.006, grime=.3)
    m.beam((-.36, .55, .13), (.36, .55, .13), .05, .06, tint=vary(m, .95)); return m


# --- things the story needs ---------------------------------------------------------------------------------
def goat(seed=0):
    """Pim's friend. Front +Z, about .95 tall at the horn tips, feet on the ground."""
    m = Mesh(seed + 1111); cream, tan, dark = dye("#e6dccb"), dye("#b9946a"), dye("#3a2d25")
    coat_ = lambda D: shades(D, cream, tan, 2.1, 5, .62, .95) * (1 - .18 * np.clip(-D[..., 1:2], 0, 1))
    def fn(D, P): t = D[..., 2]; k = 1 + .10 * np.cos(t * 3.0) - .14 * np.clip(t - .2, 0, 1); return P * np.stack([k, k * (1 + .06 * np.clip(-t, 0, 1)), np.ones_like(k)], 2)
    blob(m, (0, .52, -.02), (.30, .34, .76), "smooth", coat_, 11, 14, fn, .05, 2.2)
    m.tube([(0, .50, .12), (0, .60, .25), (0, .72, .345), (0, .84, .42)], [.10, .118, .084, .060], 11, "smooth", cream, caps=False)
    def face(D, P): t = np.clip(D[..., 2] * .5 + .5, 0, 1); k = 1 - .42 * t ** 1.2; return np.stack([P[..., 0] * k, P[..., 1] * (1 - .30 * t), P[..., 2]], 2)
    blob(m, (0, .845, .47), (.135, .15, .28), "smooth", lambda D: shades(D, cream, tan, 1.7, 8, .5, .9), 9, 12, face, .03, rot=rot_x(.42)); blob(m, (0, .782, .588), (.066, .05, .05), "smooth", dye("#b98e7c"), 5, 8)
    for s in (-1, 1):
        m.lathe([(.017, 0), (.013, .007), (.0002, .010)], 8, "smooth", dye("#c79a3a"), (s * .056, .872, .485), rot_y(s * 1.25) @ rot_x(pi / 2)); m.box((s * .066, .872, .489), (.004, .006, .019), "smooth", dye("#120d0a"), None, .001)
        leaf(m, (s * .055, .888, .415), (s, -.28, -.15), .15, .062, .35, tan, .35, 3)
        t = np.linspace(0, 1, 7); m.tube(np.stack([s * (.032 + .035 * t), .905 + .155 * np.sin(t * 1.7), .415 - .13 * t ** 1.6], 1), np.linspace(.020, .003, 7), 7, "smooth", dye("#6b5a48"))
        for z, back in ((.24, 0), (-.27, 1)):
            x = s * .095; k = .025 if back else -.012; m.tube([(x * .55, .56, z * .86), (x * .82, .46, z * .97), (x, .34, z + (.02 if back else .0)), (x, .22, z - k), (x, .12, z - k * .7), (x, .045, z)], [.03, .068, .044, .025, .021, .026], 9, "smooth", cream * .97, caps=False)
            for e in (-1, 1): m.lathe([(.0002, 0), (.019, .0), (.016, .05), (.0002, .052)], 7, "smooth", dark, (x + e * .013, 0, z + .008))
    m.tube([(0, .58, -.30), (0, .665, -.375), (0, .74, -.41), (0, .77, -.46)], [.03, .034, .030, .004], 8, "smooth", tan); 
    for i in range(7): a = (i - 3) * .008; m.tube([(a, .775, .575), (a * 1.4, .70, .56 + .004 * i), (a * .6, .655 + .012 * (i % 3), .55)], [.008, .006, .001], 4, "smooth", dye("#d3c6ac"), caps=False)
    m.tube([(math.cos(q) * .082, .735 - .045 * math.sin(q), .355 + math.sin(q) * .074) for q in np.linspace(0, tau, 13)], .008, 5, "leather", tn(1.1), caps=False); m.lathe([(.022, 0), (.018, .03), (.006, .038)], 9, "brass", dye(BRASS, "brass"), (0, .655, .432)); return m

def fiddle(seed=0, whole=True):
    """Lying on its back along x, neck towards +X, about .6 long. whole=False: neck snapped and hanging by its strings."""
    m = Mesh(seed + 1121); wood, edge, blackw = dye("#7c3a18"), dye("#4c2210"), dye("#17110e"); t = np.linspace(0, pi, 15); X = -np.cos(t) * .18
    half = np.interp(X, [-.18, -.155, -.10, -.045, 0, .045, .10, .155, .18], [.0, .066, .104, .088, .056, .064, .084, .056, .0]); O = np.concatenate([np.stack([X, half], 1), np.stack([X[::-1], -half[::-1]], 1)[1:-1]]); n = len(O)
    for y, ny in ((.040, 1), (.004, -1)):
        R0 = [np.column_stack([O[:, 0] * k, np.full(n, y + ny * .010 * (1 - k * k)), O[:, 1] * k]) for k in (1.0, .75, .45, .001)]; P = np.stack([np.vstack([r, r[:1]]) for r in R0]); m.grid(P, P[..., [0, 2]] * 2, "smooth", np.broadcast_to(wood, P.shape) * np.array([.86, 1.0, 1.08, 1.10])[:, None, None], closed=True, flip=ny > 0)
    C = np.vstack([O, O[:1]]); m.grid(np.stack([np.column_stack([C[:, 0], np.full(n + 1, y), C[:, 1]]) for y in (.004, .040)]), np.stack([np.repeat(np.linspace(0, 1, n + 1)[None], 2, 0), np.repeat([[0], [.04]], n + 1, 1)], 2), "smooth", edge, closed=True, flip=False)
    for s in (-1, 1): m.tube([(-.055, .0495, s * .040), (-.045, .0515, s * .034), (.0, .0515, s * .040), (.02, .050, s * .030)], [.004, .002, .002, .004], 4, "smooth", blackw)
    m.box((-.03, .062, 0), (.004, .026, .042), "oak", vary(m, 2.4), None, .001); m.box((-.115, .056, 0), (.10, .006, .028), "smooth", blackw, None, .002)
    N = Mesh(seed); N.box((.0, .054, 0), (.27, .010, .026), "smooth", blackw, None, .003, "x"); N.box((.06, .040, 0), (.16, .022, .022), "smooth", edge, None, .006, "x"); a = np.linspace(0, 5.2, 13); N.tube(np.stack([.215 + .017 * np.cos(a) * (1 - a / 8), .040 + .017 * np.sin(a) * (1 - a / 8), 0 * a], 1), .010, 6, "smooth", edge); N.box((.165, .040, 0), (.08, .024, .024), "smooth", edge, None, .005)
    for i in range(4): N.tube([(.145 + .017 * i, .040, -.034 if i % 2 else .034), (.145 + .017 * i, .040, 0)], [.006, .003], 5, "smooth", blackw)
    m.add(N, (.125, 0, 0), None if whole else rot_y(.55) @ rot_z(-.10))
    if not whole: m.add(N, (0, -9, 0)) if False else None; m.box((.155, .045, .006), (.018, .022, .020), "oak", vary(m, 2.6), rot_y(.4), .003)
    for i in range(4):
        z = (i - 1.5) * .007
        if whole: m.tube([(-.07, .060, z), (-.03, .0755, z * 1.3), (.30, .062, z * .6)], .0009, 3, "brass", dye(SILVER, "brass"), caps=False)
        else: m.tube([(-.07, .060, z), (-.03, .0755, z * 1.3), (.08, .085 + .012 * i, z * 5), (.17, .05, z * 9 - .03), (.25, .058, z - .06)], .0009, 3, "brass", dye(SILVER, "brass"), caps=False)
    return m

def fiddle_bow(seed=0):
    m = Mesh(seed + 1125); t = np.linspace(0, 1, 9); m.tube(np.stack([(t - .5) * .72, .012 + .010 * (2 * t - 1) ** 2, 0 * t], 1), .0045, 6, "smooth", dye("#6a3318")); m.box((0, .008, .018), (.66, .0015, .008), "smooth", dye("#e8e0cc"), None, 0); m.box((-.33, .012, .010), (.035, .016, .020), "smooth", dye("#17110e"), None, .003); return m

def mirror(seed=0, cracked=True):
    """A standing glass in an oak frame, 1.9 high; faces +Z."""
    m = Mesh(seed + 1131); v = .6; w, h = .92, 1.76; y = 1.02
    for s in (-1, 1): m.beam((s * (w / 2 - .035), y - h / 2, 0), (s * (w / 2 - .035), y + h / 2, 0), .07, .06, tint=vary(m, v), bevel=.016); m.box((s * .36, .05, 0), (.09, .09, .62), "oak", vary(m, v), None, .022, "z", .004, 3); m.beam((s * .36, .09, .0), (s * .40, .42, 0), .06, .07, tint=vary(m, v)); m.lathe([(.035, 0), (.045, .02), (.025, .05), (.0002, .085)], 10, "oak", vary(m, v * 1.4), (s * (w / 2 - .035), y + h / 2, 0))
    for yy in (y - h / 2 + .03, y + h / 2 - .03): m.box((0, yy, 0), (w - .06, .08, .06), "oak", vary(m, v), None, .016, "x")
    m.panel([(-.30, 0), (.30, 0), (.20, .07), (.07, .11), (0, .15), (-.07, .11), (-.20, .07)], .035, "oak", vary(m, v * 1.1), (0, y + h / 2 + .01, 0)); m.slab((0, y, -.02), (w - .1, h - .1, .012), "oak", vary(m, .4)); pane(m, (0, y, .008), w - .13, h - .13, "brass", dye("#a9bcc4", "brass"), None, 3, 5)
    if cracked:
        c = np.array([.10, .33]); r = np.random.default_rng(seed + 3)
        for a in (.3, 1.25, 2.1, 2.9, 3.9, 4.6, 5.5):
            p = c.copy(); L = r.uniform(.18, .52)
            for k in range(4): q = p + np.array([math.cos(a), math.sin(a)]) * L / 4; a += r.uniform(-.35, .35); q = np.clip(q, [-(w / 2 - .08), -(h / 2 - .08)], [w / 2 - .08, h / 2 - .08]); d = unit(q - p + 1e-9); e = np.array([-d[1], d[0]]) * .0022 * (1 - k / 5); m.flat([(*(p - e + [0, y]), .0105), (*(q - e * .7 + [0, y]), .0105), (*(q + e * .7 + [0, y]), .0105), (*(p + e + [0, y]), .0105)], (0, 0, 1), "smooth", dye("#2b3438")); p = q
    return m

def letter_desk(seed=0, n=41):
    """The writing desk nobody could face: 1.5 wide, .8 deep, top .8; the chair and a spill of letters on the +Z side."""
    m = Mesh(seed + 1141); v = .8; m.add(table(seed, .8, 1.5, .795), (0, 0, 0)) if False else None
    for i in range(4): m.bar((0, .775, -.4 + .8 / 4 * (i + .5)), (1.5, .036, .197), "oak", vary(m, v * 1.1), None, .008, "x", .003, 4)
    for sx in (-1, 1):
        for sz in (-1, 1): turned(m, (sx * .68, 0, sz * .33), (sx * .66, .76, sz * .32), .036, v=v)
    for s in (-1, 1): m.box((0, .69, s * .32), (1.28, .12, .022), "oak", vary(m, v), None, .005, "x"); m.box((s * .66, .69, 0), (.022, .12, .60), "oak", vary(m, v), None, .005, "z")
    m.box((0, .69, .334), (.46, .09, .012), "oak", vary(m, v * 1.3), None, .004, "x"); m.lathe([(.012, 0), (.018, .012), (.0002, .022)], 8, "brass", dye(BRASS, "brass"), (0, .69, .34), rot_x(pi / 2)); r = np.random.default_rng(seed + 9)
    for i in range(n):
        a, c = (i * .618) % 1, (i * .377) % 1; on = i < n * .73; at = (c * 1.2 - .6, .797 + (i % 7) * .010, .31 - a * .60) if on else (c * 1.7 - .85, .004 + i * .0004, .62 + a * .55); R_ = rot_y(i * 1.3) @ rot_x(r.uniform(-.05, .05) if on else 0) @ rot_z(r.uniform(-.05, .05) if on else 0)
        m.slab(at, (.20, .006, .13), "smooth", dye(PAPER, v=r.uniform(.62, 1.0)), R_, open=("-y",))
        with m.push(at, R_): m.flat([(-.1, .0035, .065), (.1, .0035, .065), (0, .0042, -.012)], (0, 1, 0), "smooth", dye(PAPER, v=r.uniform(.50, .62)))
        if i % 2 == 0: 
            with m.push(at, R_): m.lathe([(.016, .003), (.014, .008), (.0002, .007)], 8, "smooth", dye("#a03328"), (0, 0, 0))
    m.add(inkwell(seed), (.55, .795, -.24)); m.add(candlestick(seed, .16, False), (-.60, .795, -.26)); m.add(chair(seed, .8, RED), (.05, 0, .92), rot_y(pi + .25)); return m

def coat_wardrobe(seed=0):
    """2 wide, 2.3 high, .7 deep, one door open, nine good coats. Back at -Z, front +Z."""
    m = wardrobe(seed, 1.95, 2.3, .72, True); 
    for i, c in enumerate(("#6f2c36", "#8a6a2a", "#2f5a4a")): coat(m, (-.62 + .53 * i, 2.02, .07), c, 1.05, pi / 2 + .1)
    m.add(boots(seed, False), (-.55, .17, .08), rot_y(.2)); m.lathe([(.16, 0), (.165, .20), (.17, .21), (.0002, .215)], 16, "leather", tn(1.1), (.45, 2.35, 0)); return m

def boots(seed=0, muddy=True):
    """A pair of riding boots, one leaning; toes +Z."""
    m = Mesh(seed + 1151); lea, mud = dye("#40291d", "leather"), dye("#7d6245")
    for s in (-1, 1):
        with m.push((s * .10, 0, 0), rot_y(-s * .18) @ rot_z(-.10 if s > 0 else .02)):
            y = np.array([.045, .10, .18, .30, .40, .44]); rx = np.array([.042, .046, .044, .052, .058, .060]); rz = np.array([.062, .060, .052, .058, .064, .066]); a = np.linspace(0, tau, 13); P = np.stack([np.stack([np.cos(a) * i, np.full(13, k) + .012 * (k > .42) * np.cos(a), np.sin(a) * j + .006], 1) for i, j, k in zip(rx, rz, y)]); T = np.stack([np.repeat((mud if muddy and k < .15 else lea)[None], 13, 0) for k in y]); m.grid(P, np.stack([np.repeat((a * .05)[None], 6, 0), P[..., 1]], 2), "leather", T, closed=True, flip=False if False else True); m.grid(P[::-1] * [.93, 1, .93] + [0, .001, 0], np.stack([np.repeat((a * .05)[None], 6, 0), P[..., 1]], 2), "leather", lea * .6, closed=True, flip=True)
            blob(m, (0, .055, .075), (.092, .095, .22), "leather", (lambda D: np.where(D[..., 1:2] < .15 + .3 * np.sin(D[..., :1] * 7), mud, lea)) if muddy else lea, 6, 10, lambda D, P: P * np.stack([np.ones_like(D[..., 0]), np.where(D[..., 1] < 0, .55, 1.0) * (1 - .25 * np.clip(D[..., 2], 0, 1)), np.ones_like(D[..., 0])], 2), .02); m.box((0, .014, .06), (.088, .026, .245), "leather", (mud if muddy else tn(.5)), None, .008, "z"); m.box((0, .02, -.045), (.075, .042, .06), "leather", tn(.45), None, .006)
    return m

def trunk(seed=0, w=.7, h=.54, d=.6, v=.95, roped=True):
    """A flat-lidded travelling trunk with iron corners, strapped shut."""
    m = Mesh(seed + 1161); KitMesh.box(m, (0, h * .40, 0), (w, h * .80, d), "leather" if seed % 3 == 1 else "oak", vary(m, 1.05 if seed % 3 == 1 else v), None, .014, "x", .004, 2, .2); KitMesh.box(m, (0, h * .90, 0), (w + .016, h * .19, d + .016), "leather" if seed % 3 == 1 else "oak", vary(m, 1.15 if seed % 3 == 1 else v * 1.05), None, .018, "x", .004, 2)
    for s in (-1, 1): m.box((s * w * .30, h * .5, 0), (.045, h * 1.004, d + .022), "iron" if seed % 2 else "leather", vary(m, 1.0), None, .004, "y"); m.box((s * (w / 2 - .02), .03, d / 2 - .02), (.05, .06, .05), "iron", vary(m, .9), None, .006); m.tube([(s * (w / 2 + .004), h * .55, -.09), (s * (w / 2 + .04), h * .48, -.05), (s * (w / 2 + .04), h * .48, .05), (s * (w / 2 + .004), h * .55, .09)], .009, 5, "leather", tn(1.0), caps=False)
    m.box((0, h * .78, d / 2 + .014), (.085, .11, .016), "brass", dye(BRASS, "brass"), None, .004)
    if roped: 
        q = [(0, h + .012), (d / 2 + .02, h + .006), (d / 2 + .022, .01), (-d / 2 - .022, .01), (-d / 2 - .02, h + .006), (0, h + .012)]; rope(m, [(.02 * math.sin(i * 2), y_, z_) for i, (z_, y_) in enumerate(q)], .009)
    return m

def trunk_stack(seed=0, n=5, tags=True):
    """Packed already: three along the wall, the rest on top. Front +Z, a seizure tag on the last."""
    m = Mesh(seed + 1171)
    for i in range(n): c = i % 3; k = i // 3; m.add(trunk(seed + i, .70, .54, .60, roped=i % 2 == 0), ((c - 1) * .75, k * .545, (i % 2) * .10 - .05), rot_y(.06 * (i - 2)))
    if tags: m.add(tag(seed), (.14 if n > 3 else .45, (n - 1) // 3 * .545 + .40, .37)); 
    return m

def goods_stack(seed=0):
    """What has come downstairs: seven crates and trunks, 2.8 x 1.4 on the floor and 2 high."""
    m = Mesh(seed + 1181)
    for i in range(7): c = i % 3; k = i // 3; q = trunk(seed + i, .86, .64, .78, roped=i % 2 == 1) if i in (0, 2, 4) else crate(seed + i, .86, .64, .78); m.add(q, ((c - 1) * .95, k * .652, (i % 2) * .16 - .08), rot_y(.05 * (i - 3)))
    m.add(tag(seed), (.42, .5, .50)); m.add(portrait(seed + 2, .8, 1.05), (-1.62, .55, .34), rot_y(.35) @ rot_x(-.22)); m.add(candlestick(seed, .30, False, SILVER), (.95, 1.306, .10)); m.add(candlestick(seed + 1, .30, False, SILVER), (.82, 1.306, .02)); return m

def tag(seed=0, w=.13, h=.085):
    """A seizure label on a red cord; flat towards +Z, cord at the top."""
    m = Mesh(seed + 1191); m.panel([(-w / 2, -h), (w / 2, -h), (w / 2, -.018), (w / 2 - .02, 0), (-w / 2 + .02, 0), (-w / 2, -.018)], .003, "smooth", dye("#eadfc2"), (0, 0, .004), rot_z(.06)); m.tube([(0, -.008, .006), (.012, .03, .004), (0, .07, 0)], .003, 4, "linen", dye("#a03328", "linen"), caps=False); m.lathe([(.015, 0), (.013, .004), (.0002, .004)], 9, "smooth", dye("#a03328"), (w * .30, -h * .72, .006), rot_x(pi / 2)); return m

def travel_desk(seed=0):
    """Miss Pell's folding desk: 1.3 x .8, top at .8, ledger, stacked coin, a lamp. Clerk sits at -Z."""
    m = Mesh(seed + 1201); v = .55
    for i in range(3): m.bar((0, .782, -.4 + .8 / 3 * (i + .5)), (1.3, .032, .264), "oak", vary(m, v), None, .008, "x", .002, 4)
    m.box((0, .800, -.02), (1.14, .004, .62), "leather", dye("#23402f", "leather"), None, .001)
    for sx in (-1, 1):
        for q in (-1, 1): m.beam((sx * .55, 0, q * .33), (sx * .55 - sx * .03 * q, .765, -q * .30), .045, .035, tint=vary(m, v), bevel=.008)
        m.lathe([(.016, -.03), (.016, .03)], 8, "brass", dye(BRASS, "brass"), (sx * .55, .385, 0), rot_z(pi / 2))
    m.beam((-.55, .14, .27), (.55, .14, .27), .03, .03, tint=vary(m, v)); m.add(ledger(seed), (.10, .803, -.10), rot_y(pi)); m.add(inkwell(seed), (.44, .803, .02))
    for i in range(8): x, z = -.45 + (i % 4) * .065, .12 - (i // 4) * .10; k = 3 + (i * 5) % 9; m.lathe([(.022, 0), (.022, k * .0042), (.0002, k * .0042 + .0005)], 12, "brass", dye(SILVER if i % 3 else GOLD, "brass"), (x, .803, z)); [m.slab((x, .803 + j * .0042, z), (.0445, .0006, .0445), "smooth", dye("#2b2a28"), rot_y(j)) for j in range(0)]
    m.add(letters(seed, 6), (-.42, .803, -.24)); m.add(lantern(seed, True, .24, False, power=.3, clear=True), (.50, .803, .26)); return m

def drawing_table(seed=0, sheet_=True):
    """1.35 wide; the board (.85 deep, middle at .95) slopes down to the drawer at +Z."""
    m = Mesh(seed + 1211); v = .85; T = rot_x(.32)
    with m.push((0, .95, 0), T):
        for i in range(4): m.bar((0, 0, -.425 + .85 / 4 * (i + .5)), (1.35, .036, .210), "oak", vary(m, v * 1.25), None, .006, "x", .002, 4)
        m.box((0, .028, .418), (1.30, .030, .022), "oak", vary(m, v), None, .006, "x")
        if sheet_:
            U, V = np.meshgrid(np.linspace(-.5, .5, 7), np.linspace(-.33, .33, 4), indexing="ij"); m.grid(np.stack([U, .0205 + .010 * np.clip(np.abs(U) - .40, 0, 1) * 4 * (V > 0), V], 2), np.stack([U, V], 2), "smooth", dye(PAPER), flip=True); ink = dye("#3d6284")
            def line(a, b, w_=.0035): a, b = np.array(a, float), np.array(b, float); d = unit(b - a); n_ = np.array([-d[1], d[0]]) * w_ / 2; m.flat([(q[0], .0222, q[1]) for q in (a - n_, b - n_, b + n_, a + n_)], (0, 1, 0), "smooth", ink)
            for a, b in (((-.36, -.20), (.12, -.20)), ((.12, -.20), (.12, .18)), ((.12, .18), (-.36, .18)), ((-.36, .18), (-.36, -.20)), ((-.36, -.02), (-.06, -.02)), ((-.06, -.02), (-.06, .18)), ((.20, -.22), (.42, -.22)), ((.20, -.10), (.42, -.10)), ((.20, -.22), (.20, -.10)), ((.42, -.22), (.42, -.10))): line(a, b)
            for i in range(6): line((-.33 + i * .044, .00), (-.33 + i * .044, .16), .002); line((.20, .02 + i * .026), (.40 - .03 * (i % 3), .02 + i * .026), .002)
            m.box((.22, .028, .22), (.46, .008, .034), "oak", vary(m, 2.4), rot_y(.12), .002, "x"); m.box((-.42, .026, .26), (.14, .007, .007), "smooth", dye("#7a3a2a"), rot_y(.5), .002, "x"); [m.lathe([(.010, 0), (.010, .006), (.0002, .008)], 8, "brass", dye(BRASS, "brass"), (x, .021, z)) for x in (-.48, .48) for z in (-.31, .31)]
    for s in (-1, 1): m.beam((s * .55, 0, .26), (s * .55, .82, .20), .07, .07, tint=vary(m, v)); m.beam((s * .55, 0, -.30), (s * .55, 1.05, -.24), .07, .07, tint=vary(m, v)); m.box((s * .55, .30, -.02), (.05, .07, .50), "oak", vary(m, v), None, .012, "z")
    m.beam((-.55, .30, -.02), (.55, .30, -.02), .06, .06, tint=vary(m, v)); m.add(pot(seed, .05, .10), (.58, .81, .30)); [m.tube([(.58 + .01 * i, .86, .30), (.56 + .025 * i, 1.0 - .01 * i, .29 + .012 * i)], .004, 5, "oak", vary(m, 2.2)) for i in range(4)]; return m

def curtains(seed=0, w=2.4, h=2.0, colour="#7a2e3a", pole=True):
    """A pair, tied back, on a brass pole; hang from y=0, front +Z."""
    m = Mesh(seed + 1221); [m.add(curtain(seed + s, w * .24, h, colour, True, 4), (s * w * .36, -.02, 0), np.diag([s, 1.0, s]) if s < 0 else None) for s in (-1, 1)]
    if pole: m.tube([(-w / 2 - .1, 0, 0), (w / 2 + .1, 0, 0)], .016, 8, "brass", dye(BRASS, "brass")); [m.lathe([(.016, 0), (.034, .02), (.03, .045), (.0002, .06)], 9, "brass", dye(BRASS, "brass"), (s * (w / 2 + .1), 0, 0), rot_z(-s * pi / 2)) for s in (-1, 1)]
    return m

def rolled_rug(seed=0, L=2.6, r=.15, colour="#7a2e3a"):
    """Along x, tied with two cords."""
    m = Mesh(seed + 1231); a = np.linspace(0, tau * 3.1, 40); q = r * (1 - .72 * a / a[-1]); P = np.stack([np.stack([np.full(40, x), r + np.sin(a - pi / 2) * q, np.cos(a - pi / 2) * q], 1) for x in np.linspace(-L / 2, L / 2, 4)]); m.cloth(P[:, :15], .008, "linen", dye(colour, "linen"))
    for s in (-1, 1):
        for i in range(39): p0, p1 = P[0 if s < 0 else -1, i], P[0 if s < 0 else -1, i + 1]; c = np.array([0, r, 0]); k = .86; m.flat([p0, p1, c * (1 - k) + p1 * k + [p1[0] * (1 - k), 0, 0], c * (1 - k) + p0 * k + [p0[0] * (1 - k), 0, 0]], (s, 0, 0), "linen", dye(colour, "linen", .7 if i % 2 else 1.1))
        m.tube([(s * L * .27, r + math.sin(e) * (r + .012), math.cos(e) * (r + .012)) for e in np.linspace(0, tau, 13)], .009, 5, "straw", dye(BURLAP, "straw"), caps=False)
    return m

def oil_can(seed=0):
    m = Mesh(seed + 1241); c = dye("#a8602f", "brass"); m.lathe([(.0002, 0), (.105, 0), (.110, .012), (.110, .20), (.085, .245), (.035, .275), (.032, .32), (.040, .325), (.0002, .335)], 16, "brass", c, hard=50); m.tube([(.09, .06, 0), (.17, .20, 0), (.20, .33, 0)], [.020, .012, .008], 8, "brass", c); a = np.linspace(-.3, 2.6, 9); m.tube(np.stack([-.075 - np.sin(a) * .06, .17 + np.cos(a) * .085, 0 * a], 1), .007, 6, "brass", c, caps=False); hoop(m, .111, .05, .010, .002, tint=vary(m, .8), segs=16); return m

def letterbox(seed=0):
    """A blue box on a post, 1.45 high, slot towards +Z."""
    m = Mesh(seed + 1251); m.beam((0, 0, 0), (0, 1.06, 0), .10, .10, tint=vary(m, .8), rough=.006, grime=.3); c = dye("#35607c", "paint"); KitMesh.box(m, (0, 1.19, 0), (.44, .30, .30), "paint", c, None, .010, "x", .002, 1); a = np.linspace(0, pi, 9); P = np.stack([np.stack([np.full(9, x), 1.335 + np.sin(a) * .07, np.cos(a) * .165], 1) for x in (-.235, .235)]); m.cloth(P, .010, "paint", c * .92); [m.flat(np.column_stack([np.full(9, s * .22), P[0, :, 1], P[0, :, 2] * .95]), (s, 0, 0), "paint", c) for s in (-1, 1)]
    m.box((0, 1.27, .153), (.27, .030, .010), "smooth", dye("#0e1418"), None, .002); m.box((0, 1.292, .158), (.29, .014, .016), "brass", dye(BRASS, "brass"), None, .003, "x"); m.box((0, 1.14, .153), (.20, .14, .008), "paint", c * .85, None, .003); m.lathe([(.012, 0), (.012, .012), (.0002, .014)], 9, "brass", dye(BRASS, "brass"), (.07, 1.14, .156), rot_x(pi / 2)); m.flat([(.055, 1.20, .1585), (0, 1.232, .1585), (-.055, 1.20, .1585), (0, 1.168, .1585)], (0, 0, 1), "brass", dye(GOLD, "brass")); return m

def spirit_level(seed=0):
    m = Mesh(seed + 1261); m.box((0, .028, 0), (.50, .055, .045), "oak", vary(m, 1.6), None, .006, "x"); [m.box((s * .235, .028, 0), (.032, .058, .048), "brass", dye(BRASS, "brass"), None, .003) for s in (-1, 1)]; m.box((0, .056, 0), (.14, .005, .030), "brass", dye(BRASS, "brass"), None, .001); m.tube([(-.05, .058, 0), (.05, .058, 0)], .009, 8, "smooth", dye("#9fd0a8")); blob(m, (.004, .066, 0), (.022, .006, .008), "smooth", dye("#f3f8ec"), 4, 6); return m

def screw_jack(seed=0, h=.44):
    m = Mesh(seed + 1271); i = vary(m, 1.0); m.lathe([(.0002, 0), (.17, 0), (.17, .03), (.12, .05), (.085, .22), (.095, .25), (.095, .28), (.045, .285)], 16, "iron", i, hard=40)
    for k in range(10): m.lathe([(.036, .285 + k * .012), (.044, .291 + k * .012), (.036, .297 + k * .012)], 12, "iron", i * 1.1, hard=20)
    m.lathe([(.036, h - .04), (.075, h - .03), (.08, h), (.0002, h + .002)], 14, "iron", i); m.tube([(-.10, h - .055, 0), (.44, h - .055, 0)], .013, 7, "iron", vary(m, 1.3)); return m

def carry_stone(seed=0):
    """One dressed block with a lifting rope round it."""
    m = Mesh(seed + 1281); KitMesh.box(m, (0, .16, 0), (.52, .32, .38), "cut", vary(m, 1.05), None, .022, "x", .012, 3, .15); [m.tube([(x + .004 * math.sin(e * 3), .16 + math.sin(e) * .185 * (1.0 if abs(math.sin(e)) < .8 else .92), math.cos(e) * .215) for e in np.linspace(0, tau, 15)], .010, 5, "straw", dye(BURLAP, "straw"), caps=False) for x in (-.13, .13)]; return m

def rail_fence(seed=0, L=3.0):
    """Split rails on two posts, along x."""
    m = Mesh(seed + 1291); v = 1.0
    for s in (-1, 1): m.beam((s * L / 2, -.05, 0), (s * L / 2 + m.rng.uniform(-.03, .03), 1.10, 0), .12, .11, tint=vary(m, v), rough=.014, grime=.3, bevel=.03)
    for y in (.38, .68, .96): m.tube([(-L / 2 - .12, y + m.rng.uniform(-.03, .03), .03), (0, y - .03, .045), (L / 2 + .12, y + m.rng.uniform(-.03, .03), .03)], [.036, .045, .034], 6, "oak", vary(m, v * 1.1, .2))
    return m

def crop_row(seed=0, kind="leeks", L=3.0):
    """A ridge of soil with a row growing in it, along x. kind: 'leeks', 'cabbages', 'carrots', 'pumpkins'."""
    m = Mesh(seed + 1301); X = np.linspace(-L / 2, L / 2, 13); Z_ = np.array([-.30, -.17, 0, .17, .30]); U, W = np.meshgrid(X, Z_, indexing="ij"); H = np.array([-.03, .06, .12, .06, -.03])[None] + .02 * noise3(np.stack([U.ravel() * 3, 0 * U.ravel(), W.ravel() * 3], 1), 1.4, seed).reshape(U.shape); m.grid(np.stack([U, H, W], 2), np.stack([U, W], 2), "soil", tn(1.1), flip=True); n = int(L / {"leeks": .22, "cabbages": .46, "carrots": .16, "pumpkins": .75}[kind])
    with coarse(.6):
        for i in range(n):
            x = -L / 2 + L / n * (i + .5); a = m.rng.uniform(0, tau); z = m.rng.uniform(-.03, .03)
            if kind == "cabbages": m.add(cabbage(seed + i), (x, .08, z), rot_y(a), m.rng.uniform(.9, 1.25))
            elif kind == "pumpkins": m.add(pumpkin(seed + i), (x, .08, z), rot_y(a)); [leaf(m, (x + math.cos(a + k) * .1, .14, z + math.sin(a + k) * .1), (math.cos(a + k), .5, math.sin(a + k)), .22, .2, .6, dye("#4d6a2e", v=m.rng.uniform(.7, 1.1)), .25, 2) for k in (0, 1.6, 3.5)]
            else:
                h = .42 if kind == "leeks" else .24
                if kind == "leeks": m.tube([(x, .10, z), (x, .22, z)], [.018, .016], 6, "smooth", dye("#d9e0bd"), caps=False)
                for k in range(6 if kind == "leeks" else 5): b = a + k * 2.4; leaf(m, (x, .18 if kind == "leeks" else .11, z), (math.cos(b) * .45, 1, math.sin(b) * .45), h * m.rng.uniform(.75, 1.1), .042 if kind == "leeks" else .06, .8, dye("#5b7a45" if kind == "leeks" else "#4f7a2e", v=m.rng.uniform(.7, 1.15)), .12, 3)
    return m

def ferry_sign(seed=0):
    """Post with a broad board for lettering (1.5 x .5, middle at y 1.75, face at z=.04), and a hanging bell."""
    m = Mesh(seed + 1311); v = .9
    for s in (-1, 1): m.beam((s * .62, 0, 0), (s * .62, 2.15, 0), .11, .11, tint=vary(m, v), rough=.01, grime=.3)
    for i in range(3): m.bar((0, 1.58 + i * .17, .02), (1.5, .166, .035), "oak", vary(m, 1.5), None, .008, "x", .003, 4)
    m.beam((-.80, 2.17, 0), (.80, 2.17, 0), .12, .10, tint=vary(m, v)); m.tube([(.95, 2.10, 0), (.95, 1.98, 0)], .004, 4, "iron", tn(.7)); m.beam((.62, 2.10, 0), (1.05, 2.10, 0), .07, .07, tint=vary(m, v)); m.lathe([(.085, 1.76), (.070, 1.80), (.055, 1.90), (.030, 1.96), (.0002, 1.985)], 14, "brass", dye(BRASS, "brass"), (.95, 0, 0)); rope(m, [(.95, 1.80, 0), (.96, 1.5, .01), (.95, 1.3, 0)], .007); return m

def survey_arrow(seed=0):
    """A surveyor's iron pin with a red rag, .5 high."""
    m = Mesh(seed + 1321); m.tube([(0, -.05, 0), (0, .40, 0)], [.004, .007], 6, "iron", vary(m, 1.2)); a = np.linspace(-pi / 2, pi * 1.3, 11); m.tube(np.stack([np.cos(a) * .035, .435 + np.sin(a) * .035, 0 * a], 1), .006, 5, "iron", vary(m, 1.2), caps=False); m.cloth(np.array([[[.005, .39, 0], [.005, .30, 0]], [[.07, .385, .02], [.075, .30, .025]], [[.15, .355, -.01], [.14, .285, -.005]]]), .003, "linen", dye("#b5302a", "linen")); return m


# --- the props that stand on their own in assets/models/estate ----------------------------------------------------
# id: (function, options). Things in INDOOR are made for rooms: warmer oak, room light instead of open sky.
EXPORT = {
    "barrel": (barrel, dict(k_=1)), "barrel_water": (barrel, dict(k_=1, seed=2, open_=True, fill="water")), "barrel_apples": (barrel, dict(k_=1, seed=3, open_=True, fill="apples")), "keg": (keg, {}),
    "crate": (crate, {}), "crate_cabbages": (crate, dict(seed=2, open_=True, fill="cabbages")), "crate_carrots": (crate, dict(seed=4, open_=True, fill="carrots")),
    "sack": (sack, {}), "sack_slumped": (sack, dict(seed=5, state="slumped")), "sack_grain": (sack, dict(seed=3, state="open")),
    "basket_bread": (basket, dict(fill="bread", r=.22)), "basket_eggs": (basket, dict(seed=1, fill="eggs")), "basket_laundry": (basket, dict(seed=2, r=.28, h=.26, fill="laundry", handle=False)), "basket_onions": (basket, dict(seed=3, r=.24, fill="onions")),
    "bucket": (bucket, dict(fill="water")), "washtub": (washtub, {}), "trough": (trough, {}),
    "handcart": (handcart, {}), "handcart_sacks": (handcart, dict(seed=1, load="sacks")), "cart": (cart, {}), "cart_hay": (cart, dict(seed=1, load="hay")), "wagon": (wagon, {}), "wheelbarrow": (wheelbarrow, {}), "wheelbarrow_earth": (wheelbarrow, dict(seed=1, load="earth")), "wheel": (wheel, {}),
    "ladder": (ladder, {}), "firewood": (firewood, {}), "chopping_block": (chopping_block, {}), "hay_bale": (hay_bale, {}), "hay_heap": (hay_heap, {}), "tool_rack": (tool_rack, {}),
    "broom": (broom, {}), "shovel": (shovel, {}), "pick": (pick, {}), "rake": (rake, {}), "hammer": (hammer, {}), "axe": (axe, {}),
    "washing_line": (washing_line, {}),
    "stall_vegetables": (stall, dict(k_=.5, goods="vegetables", colour="#7c2f2b")), "stall_bread": (stall, dict(k_=.6, seed=1, goods="bread", colour="#a9803a")), "stall_cloth": (stall, dict(seed=2, goods="cloth", colour=BLUE)), "stall_pots": (stall, dict(seed=3, goods="pots", colour="#5f6b3c")), "stall_fish": (stall, dict(k_=.5, seed=4, goods="fish", colour="#46707c")),
    "sign_stag": (bracket_sign, dict(shape="shield", emblem="stag", colour="#23333f")), "sign_loaf": (bracket_sign, dict(seed=1, emblem="loaf")), "sign_pot": (bracket_sign, dict(seed=2, shape="round", emblem="pot")), "sign_cloth": (bracket_sign, dict(seed=3, emblem="cloth", colour="#2c4258")), "sign_book": (bracket_sign, dict(seed=4, emblem="book", colour="#4a2622")), "sign_hammer": (bracket_sign, dict(seed=5, shape="shield", emblem="hammer")), "sign_blank": (bracket_sign, dict(seed=6)), "shop_board": (shop_sign, {}),
    "notice_board": (notice_board, {}), "well": (well, dict(k_=.59)), "hitching_post": (hitching_post, {}), "water_pump": (water_pump, {}), "stone_bench": (stone_bench, {}), "bench": (bench, dict(L=1.8)),
    "flower_box": (flower_box, {}), "flower_box_2": (flower_box, dict(seed=1)), "flower_box_3": (flower_box, dict(seed=2)), "flower_pot": (flower_pot, {}), "flower_pot_2": (flower_pot, dict(seed=1)), "flower_pot_3": (flower_pot, dict(seed=3, r=.20, h=.30)),
    "milestone": (milestone, {}), "fingerpost": (fingerpost, {}), "scaffold": (scaffold, {}), "timber_pile": (timber_pile, {}), "plank_pile": (plank_pile, {}), "stone_pile": (stone_pile, {}), "brick_pile": (brick_pile, {}), "tarpaulin": (tarpaulin, {}), "survey_stakes": (survey_stakes, {}), "survey_arrow": (survey_arrow, {}),
    "street_lantern": (street_lantern, {}), "street_lantern_dark": (street_lantern, dict(dark=True)), "lantern": (lantern, {}), "banner": (banner, {}), "banner_torn": (banner, dict(seed=2, torn=True)), "banner_stag": (banner, dict(seed=3, sign="stag", colour="#6d2723", w=1.0, h=1.8)),
    "training_dummy": (training_dummy, {}), "archery_target": (archery_target, {}), "weapon_rack": (weapon_rack, {}), "rail_fence": (rail_fence, {}),
    "crop_leeks": (crop_row, {}), "crop_cabbages": (crop_row, dict(seed=1, kind="cabbages")), "crop_pumpkins": (crop_row, dict(seed=3, kind="pumpkins")),
    "letterbox": (letterbox, {}), "oil_can": (oil_can, {}), "ferry_sign": (ferry_sign, {}), "goat": (goat, {}), "carry_stone": (carry_stone, {}), "cabbage": (cabbage, {}), "pumpkin": (pumpkin, {}),
    # for rooms
    "mirror": (mirror, {}), "letter_desk": (letter_desk, {}), "coat_wardrobe": (coat_wardrobe, {}), "boots": (boots, {}), "trunk": (trunk, {}), "trunk_stack": (trunk_stack, {}), "goods_stack": (goods_stack, dict(k_=.6)), "tag": (tag, {}), "curtains": (curtains, {}), "rolled_rug": (rolled_rug, {}),
    "travel_desk": (travel_desk, {}), "drawing_table": (drawing_table, {}), "fiddle": (fiddle, {}), "fiddle_broken": (fiddle, dict(whole=False)), "fiddle_bow": (fiddle_bow, {}), "scales": (scales, {}), "scales_empty": (scales, dict(load=False)), "spirit_level": (spirit_level, {}), "screw_jack": (screw_jack, {}),
    "table": (table, {}), "trestle": (trestle, {}), "chair": (chair, {}), "stool": (stool, {}), "cradle": (cradle, {}), "anvil": (anvil, {}), "armour_stand": (armour_stand, {}), "cat": (cat, {}),
    "loaf": (loaf, {}), "mug": (mug, {}), "jug": (jug, {}), "ledger": (ledger, {}), "ledger_shut": (ledger, dict(open_=False)), "letters": (letters, {}), "map_table": (map_table, {}), "candlestick": (candlestick, {}),
}
INDOOR = list(EXPORT)[list(EXPORT).index("mirror"):]
HANGS = ("lantern", "banner", "banner_torn", "banner_stag", "curtains", "tag") + tuple(k for k in EXPORT if k.startswith(("sign_", "shop_board", "flower_box")))

def make(id_):
    f, o = EXPORT[id_]; o = dict(o); q = o.pop("k_", .72); keep = KEEP["oak"]
    if id_ in INDOOR: KEEP["oak"] = np.array([1.75, 1.48, 1.18])
    try: 
        with coarse(q): return f(**o)
    finally: KEEP["oak"] = keep

if __name__ == "__main__":                                    # python props.py [id ...]   writes $ESTATE_RAW/<id>.raw
    total = 0
    for id_ in sys.argv[1:] or EXPORT:
        m = make(id_); lamps = m.lamps; p = m.arrays()[0]; lo, hi = p.min(0), p.max(0)
        n = m.save(id_, rays=96, lod=m.count() > 500, ground=None if id_ in HANGS else 0, indoor=.08 if id_ in INDOOR else 0, meta={"hangs": True} if id_ in HANGS else None); total += n
        print(f"{id_:18s} {n:6d} tris   {hi[0] - lo[0]:.2f} x {hi[1] - lo[1]:.2f} x {hi[2] - lo[2]:.2f}")
    print(total, "triangles")
