"""Lloyd's bedroom, upstairs in the manor's west wing: the first room of the story.

    /opt/bpyenv/bin/python asset-src/realism/bedroom.py      -> lloyd_in.raw      (needs bedding.npz, see bedding.py)

Manor frame (interiors.py): middle of the ground floor at the origin; world = local + (22, 6, -96).
Chapter 1: clean and spacious, a cabinet opposite the bed, a massive bookshelf, a snack table, a mirror,
a chair beside the bed. And everything of value already gone: pale squares on the wall, a clean oblong on the floor.
The walls here are the ones frontera.gd has boxes for (_chamber)."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from estate_kit import noise3, rot_x, rot_y, rot_z, unit
import props as P, interiors as I
from props import Mesh, KitMesh, tn, vary, dye, coarse, blob, turned, pi, tau, BLUE, RED, GOLD, CREAM, UNDYED, BRASS, PEWTER, SILVER

Y = 3.605                                       # the floor upstairs
XL, XR, ZF, ZB = -19.72, -8.66, 10.72, -4.05    # inner faces: outer wall, wall to the hall, window wall, door wall
SX, SZ = -16.69, .15                            # the stairs' shaft takes the corner x < SX, z < SZ
TOP = 6.93                                      # plaster ceiling
CLOTH, PALE = "#d3b98c", "#e6d2a6"              # wall cloth, and where a picture kept it from the smoke
WOOD = np.array([1.12, .76, .50])
DOOR = (-15.5, 1.5, 2.25)                       # middle, width, height
HERE = os.path.dirname(os.path.abspath(__file__)); BED = np.load(os.path.join(HERE, "bedding.npz"))
WINDOWS = [["+z", -18.225, 5.44, 1.38, 1.66], ["+z", -14.675, 5.44, 1.38, 1.66], ["+z", -11.125, 5.44, 1.38, 1.66], ["-x", 3.74, 5.5, 1.69, 1.69]]
OPEN = 1                                        # this one stands open: the view over the square is the real one


def striped(m, face, at, a0, a1, y0, y1, holes=(), colour=CLOTH, pitch=.23, step=.45):
    """Cloth on the wall in broad faint stripes, browned towards the top by candles."""
    r = np.random.default_rng(int(abs(at * 100))); ax = face[1]; sgn = -1 if face[0] == "+" else 1; n = max(1, round((a1 - a0) / pitch)); e = sorted({round(v, 4) for v in list(np.linspace(a0, a1, n + 1)) + [q for h in holes for q in (h[0] - h[2] / 2, h[0] + h[2] / 2) if a0 < q < a1]})
    ys = sorted({round(v, 4) for v in [y0, y1] + [q for h in holes for q in (h[1] - h[3] / 2, h[1] + h[3] / 2) if y0 < q < y1]}); Ys = [ys[0]]
    for p, q in zip(ys[:-1], ys[1:]): k = max(1, round((q - p) / step)); Ys += list(np.linspace(p, q, k + 1)[1:])
    Ys = np.array(Ys)
    for p, q in zip(e[:-1], e[1:]):
        c = (p + q) / 2; i = int(math.floor((c - a0) / (a1 - a0) * n)); light = 1.0 if i % 2 else .90
        rows = [(u, v) for u, v in zip(Ys[:-1], Ys[1:]) if not any(abs(c - h[0]) < h[2] / 2 and abs((u + v) / 2 - h[1]) < h[3] / 2 for h in holes)]
        for u, v in rows:
            pts = [(p, u), (q, u), (q, v), (p, v)]; f = lambda a, y: (a, y, at) if ax == "z" else (at, y, a); quad = np.array([f(*w) for w in pts], float); nn = np.zeros(3); nn[2 if ax == "z" else 0] = sgn
            if np.cross(quad[1] - quad[0], quad[2] - quad[0]) @ nn < 0: quad = quad[::-1]; pts = pts[::-1]
            smoke = lambda y: 1 - .20 * max(0, (y - Y - 1.9) / 1.6) ** 1.5 - .10 * max(0, 1 - (y - Y - 1.1) / .35); t = np.array([dye(colour, "linen", light * smoke(y)) for a, y in pts]); uv = np.array([(a * 1.0, y * 1.0) for a, y in pts])
            for ix in ((0, 1, 2), (0, 2, 3)): m.tris(quad[None, list(ix)], np.broadcast_to(nn, (1, 3, 3)), uv[None, list(ix)], "linen", t[list(ix)], .02)

def runs(a0, a1, gaps):
    s = [(a0, a1)]
    for g in gaps: s = [q for a, b in s for q in ((a, min(b, g[0])), (max(a, g[1]), b)) if q[1] - q[0] > .02]
    return s

def dado(m, face, at, a0, a1, gaps=(), h=1.08, v=1.0):
    """Painted-over oak panels up to the rail."""
    ax = face[1]; s = 1 if face[0] == "+" else -1; rot = {"+z": pi, "-z": 0, "+x": -pi / 2, "-x": pi / 2}[face]
    for a, b in runs(a0, a1, gaps):
        n = max(1, round((b - a) / .62)); w = (b - a) / n; put = lambda c: (c, Y, at) if ax == "z" else (at, Y, c)
        for i in range(n):
            with m.push(put(a + w * (i + .5)), rot_y(rot)):
                P.pane(m, (0, h / 2 + .03, .012), w - .10, h - .26, "oak", vary(m, v * 1.12, .10), None, 2, 2)
                f = [(-w / 2 + .055, .16), (w / 2 - .055, .16), (w / 2 - .055, h - .11), (-w / 2 + .055, h - .11)]; g = [(p[0] * (1 - .06 / w), .5 * h + (p[1] - .5 * h) * .93) for p in f]
                for k in range(4): j = (k + 1) % 4; m.flat([(*f[k], .030), (*f[j], .030), (*g[j], .013), (*g[k], .013)], (0, 0, 1), "oak", vary(m, v, .1))      # the moulding's slope
                for e in ((-1, 1) if i == 0 else (1,)): m.slab((e * w / 2, h / 2, .020), (.11, h - .10, .02), "oak", vary(m, v, .1), None, "y", open=("-z", "+y", "-y"))
                for y in (.115, h - .075): m.slab((0, y, .021), (w - .10, .11, .02), "oak", vary(m, v, .1), None, "x", open=("-z", "+x", "-x"))
        with m.push(put((a + b) / 2), rot_y(rot)):
            cu = max(1, round((b - a) / 1.4)); m.bar((0, .055, .035), (b - a, .11, .03), "oak", vary(m, v * .8, .05), None, .010, "x", 0, cu, .15, open=("-z", "-y")); m.bar((0, h - .005, .036), (b - a, .045, .055), "oak", vary(m, v * .95, .05), None, .014, "x", 0, cu, 0, open=("-z",)); m.bar((0, h - .045, .028), (b - a, .035, .03), "oak", vary(m, v * .85, .05), None, .010, "x", 0, cu, 0, open=("-z",))

def cornice(m, face, at, a0, a1):
    ax = face[1]; s = -1 if face[0] == "+" else 1; prof = [(.0, -.30), (.035, -.285), (.035, -.25), (.02, -.24), (.05, -.16), (.11, -.09), (.17, -.06), (.17, -.035), (.20, -.03), (.20, 0)]; n = max(1, round((a1 - a0) / 1.2)); A = np.linspace(a0, a1, n + 1); Q = np.zeros((n + 1, len(prof), 3)); UV = np.zeros((n + 1, len(prof), 2)); run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array(prof), axis=0), axis=1))])
    for j, (o, y) in enumerate(prof): Q[:, j, 0 if ax == "z" else 2] = A; Q[:, j, 2 if ax == "z" else 0] = at + s * o; Q[:, j, 1] = TOP + y; UV[:, j] = np.stack([A, np.full(n + 1, run[j])], 1)
    flip = (ax == "z") != (s > 0); m.grid(Q, UV, "smooth", dye("#d6ccb6"), True, 0, flip=flip)

def picture_gone(m, face, at, a, y, w, h, frame=False):
    """The clean oblong a picture left, its nail, and the line of soot round it."""
    ax = face[1]; rot = {"+z": pi, "-z": 0, "+x": -pi / 2, "-x": pi / 2}[face]
    with m.push((a, y, at) if ax == "z" else (at, y, a), rot_y(rot)):
        m.flat([(-w / 2 - .018, -h / 2 - .018, .003), (w / 2 + .018, -h / 2 - .018, .003), (w / 2 + .018, h / 2 + .022, .003), (-w / 2 - .018, h / 2 + .022, .003)], (0, 0, 1), "linen", dye(CLOTH, "linen", .84)); P.pane(m, (0, 0, .005), w, h, "linen", dye(PALE, "linen", 1.0), None, 2, 3)
        m.lathe([(.004, 0), (.004, .03), (.008, .032), (.0002, .036)], 6, "iron", tn(.8), (0, h / 2 + .07, 0), rot_x(pi / 2 - .3))

def walls(m):
    holes = {f: [(w[1], w[2], w[3] + .10, w[4] + .10) for w in WINDOWS if w[0] == f] for f in ("+z", "-x")}; d0 = Y + 1.08
    # window wall, outer wall, hall wall, door wall, and the two sides of the stairs' shaft
    for f, at, a0, a1, hs, gaps in (("+z", ZF, XL, XR, holes["+z"], ()), ("-x", XL, SZ, ZF, holes["-x"], ((5.35, 7.45),)), ("+x", XR, ZB, ZF, (), ((-2.75, .15),)), ("-z", ZB, SX, XR, [(DOOR[0], Y + DOOR[2] / 2, DOOR[1], DOOR[2])], ((DOOR[0] - .86, DOOR[0] + .86),)), ("-x", SX, ZB, SZ, (), ()), ("-z", SZ, XL, SX, (), ((-19.6, -16.95),))):
        striped(m, f, at, a0, a1, d0 - .02, TOP, hs); [striped(m, f, at, a, b, Y, d0, hs) for a, b in gaps]; dado(m, f, at, a0, a1, gaps); cornice(m, f, at, a0, a1)
    # corners get a post
    for x, z in ((XL + .03, ZF - .03), (XR - .03, ZF - .03), (XR - .03, ZB + .03), (SX + .02, ZB + .03), (SX - .0, SZ + .0), (XL + .03, SZ + .03)): m.beam((x, Y, z), (x, TOP - .1, z), .12, .12, tint=vary(m, .8), rough=.004, step=1.2, bevel=.02)

def hall_side(m):
    """What the hall and the stairs see of the room: timber and lime plaster, up to the roof. It belongs to the hall's mesh and light."""
    post = [-4.2 + 14.9 * i / 5 for i in range(6)]
    for i in range(5): P.pane(m, (-8.335, 5.34, (post[i] + post[i + 1]) / 2), post[i + 1] - post[i] - .1, 3.46, "plaster", tn(.95), rot_y(pi / 2), 3, 4)
    for z in post: m.beam((-8.36, 3.36, z), (-8.36, 7.08, z), .20, .16, tint=vary(m, .62), up=(1, 0, 0), rough=.012, step=1.2, bevel=.03)
    for y in (3.70, 4.72, 6.95): m.beam((-8.35, y, -4.2), (-8.35, y, 10.8), .18, .13, tint=vary(m, .62), up=(1, 0, 0), rough=.010, step=1.5, bevel=.025)
    for i in range(5): z0, z1 = post[i], post[i + 1]; m.beam((-8.34, 3.78, z0 + .1), (-8.34, 4.66, z1 - .1), .12, .09, tint=vary(m, .62), up=(1, 0, 0), rough=.008, bevel=.02) if i % 2 else m.beam((-8.34, 3.78, z1 - .1), (-8.34, 4.66, z0 + .1), .12, .09, tint=vary(m, .62), up=(1, 0, 0), rough=.008, bevel=.02)
    a, b = SX - .3, -8.35
    for p, q in runs(a, b, ((DOOR[0] - DOOR[1] / 2, DOOR[0] + DOOR[1] / 2),)): P.pane(m, ((p + q) / 2, 5.34, -4.365), q - p, 3.46, "plaster", tn(.95), rot_y(pi), max(2, round((q - p) / 1.2)), 4)
    P.pane(m, (DOOR[0], (Y + DOOR[2] + 7.07) / 2, -4.365), DOOR[1], 7.07 - Y - DOOR[2], "plaster", tn(.95), rot_y(pi), 2, 2)
    for x in (a + .08, -13.4, -10.9, b - .1): m.beam((x, 3.62, -4.38), (x, 7.05, -4.38), .18, .10, tint=vary(m, .62), up=(0, 0, 1), rough=.010, step=1.2, bevel=.025)
    m.beam((a, 6.95, -4.38), (b, 6.95, -4.38), .18, .10, tint=vary(m, .62), up=(0, 0, 1), rough=.01, step=1.5, bevel=.025)
    # inside the shaft of the stairs: bare plaster
    P.pane(m, (-17.02, 5.34, -2.02), 4.3, 3.46, "plaster", tn(.85), rot_y(-pi / 2), 3, 3); P.pane(m, (-18.3, 5.34, -.17), 2.9, 3.46, "plaster", tn(.85), rot_y(pi), 2, 3); m.slab((-18.3, 3.5, 0), (3.0, .22, .34), "oak", vary(m, .6), None, "x"); m.slab((-16.85, 3.5, -2.1), (.34, .22, 4.4), "oak", vary(m, .6), None, "z")

def doorway(m):
    x, w, h = DOOR
    for z, s in ((ZB, 1), (-4.365, -1)):
        for e in (-1, 1): m.box((x + e * (w / 2 + .06), Y + h / 2 + .06, z + s * .02), (.14, h + .12, .06), "oak", vary(m, .95), None, .018, "y", .003, 3)
        m.box((x, Y + h + .09, z + s * .025), (w + .36, .16, .08), "oak", vary(m, .95), None, .02, "x", .003, 2); m.box((x, Y + h + .19, z + s * .04), (w + .46, .05, .12), "oak", vary(m, .9), None, .015, "x")
    for e in (-1, 1): m.slab((x + e * w / 2, Y + h / 2, -4.21), (.04, h, .34), "oak", vary(m, .8), None, "y")
    m.slab((x, Y + h, -4.21), (w, .04, .34), "oak", vary(m, .8), None, "x"); m.box((x, Y + .008, -4.21), (w, .03, .36), "oak", vary(m, .8), None, .008, "x", open=("-y",))
    # the door, folded back against the wall inside, six raised panels, a brass lock
    with m.push((x + w / 2 + .02, Y, ZB + .06), rot_y(-.32)):
        W, H = w - .06, h - .03; m.box((W / 2, H / 2 + .015, 0), (W, H, .045), "oak", vary(m, 1.0), None, .008, "y", .003, 3)
        for s in (-1, 1):
            for i in range(2):
                for j, (y0, y1) in enumerate(((.16, .82), (.98, 1.50), (1.62, 2.06))): cx = W * (.27 + .46 * i); m.box((cx, (y0 + y1) / 2, s * .024), (W * .34, y1 - y0, .018), "oak", vary(m, 1.12), None, .016, "y")
            m.box((W - .09, 1.02, s * .028), (.07, .20, .010), "brass", dye(BRASS, "brass"), None, .004); m.lathe([(.010, 0), (.010, .03), (.028, .045), (.030, .062), (.018, .075), (.0002, .078)], 12, "brass", dye(BRASS, "brass"), (W - .09, 1.06, s * .03), rot_x(s * pi / 2))
        for y in (.30, 1.1, 1.95): m.box((.10, y, .026), (.22, .035, .006), "iron", vary(m, .8), None, .002, "x")

def window(m, w, open_=False):
    """Deep oak lining with a sill to lean on, and on one of them the casements pushed wide."""
    f, a, y, ww, hh = w; at = {"+z": ZF, "-x": XL}[f]; rot = {"+z": pi, "-x": pi / 2}[f]; back = .27
    with m.push((a, y, at) if f == "+z" else (at, y, a), rot_y(rot)):                    # x across, +z into the room
        for e in (-1, 1): m.slab((e * (ww / 2 + .025), 0, -back / 2 + .01), (.05, hh + .1, back), "oak", vary(m, 1.05), None, "y", open=("-z",)); m.box((e * (ww / 2 + .11), -.01, .02), (.15, hh + .22, .05), "oak", vary(m, .98), None, .016, "y", .002, 2, open=("-z",))
        m.slab((0, hh / 2 + .025, -back / 2 + .01), (ww + .1, .05, back), "oak", vary(m, .9), None, "x", open=("-z",)); m.box((0, hh / 2 + .15, .025), (ww + .46, .16, .07), "oak", vary(m, .98), None, .02, "x", .002, 2, open=("-z",)); m.box((0, hh / 2 + .25, .045), (ww + .56, .05, .12), "oak", vary(m, .9), None, .015, "x", open=("-z",))
        m.box((0, -hh / 2 - .03, -.02), (ww + .40, .05, .34), "oak", vary(m, 1.1), None, .014, "x", .002, 3); m.box((0, -hh / 2 - .11, .03), (ww + .24, .11, .04), "oak", vary(m, .95), None, .012, "x", open=("-z",))
        if open_:
            for e in (-1, 1):
                with m.push((e * (ww / 2 - .01), 0, -.10), rot_y(e * -1.92 if e > 0 else 1.92)):
                    q = -e * (ww / 4 - .01) if False else -e * ww / 4; lw = ww / 2 - .02
                    for s in (-1, 1): m.box((q + s * (lw / 2 - .025), 0, 0), (.05, hh - .02, .04), "oak", vary(m, 1.0), None, .008, "y"); m.box((q, s * (hh / 2 - .035), 0), (lw - .06, .05, .04), "oak", vary(m, 1.0), None, .008, "x")
                    m.box((q, 0, 0), (lw - .06, .03, .03), "oak", vary(m, 1.0), None, .006, "x")
                    for s in (-1, 1): m.flat([(q - lw / 2 + .04, -hh / 2 + .05, s * .006), (q + lw / 2 - .04, -hh / 2 + .05, s * .006), (q + lw / 2 - .04, hh / 2 - .05, s * .006), (q - lw / 2 + .04, hh / 2 - .05, s * .006)], (0, 0, s), "glass_out", tn(.6))

def canopy_bed(m):
    """Oak four-poster with a cloth roof. Head at -Z, floor at y=0. The mattress top is at .74."""
    v = 1.0; x, z = 1.00, 1.14; H = 2.42; blue, lining, gold = "#8c9290", "#c2b999", "#b39a62"; T = .74
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box((sx * x, .42, sz * z), (.125, .84, .125), "oak", vary(m, v), None, .018, "y", .003, 2); m.box((sx * x, .04, sz * z), (.16, .08, .16), "oak", vary(m, v * .9), None, .02, "y"); m.box((sx * x, .86, sz * z), (.145, .05, .145), "oak", vary(m, v * .9), None, .016, "y")
            m.lathe([(.055, 0), (.062, .02), (.040, .05), (.034, .09), (.060, .20), (.068, .30), (.050, .42), (.036, .50), (.048, .53), (.036, .56), (.033, .75), (.029, 1.15), (.040, 1.20), (.030, 1.23), (.046, 1.30), (.050, 1.36)], 16, "oak", vary(m, v), (sx * x, .885, sz * z), hard=60); m.box((sx * x, H - .10, sz * z), (.10, .14, .10), "oak", vary(m, v), None, .012, "y")
        m.box((sx * x, .42, 0), (.05, .24, 2 * z - .12), "oak", vary(m, v), None, .012, "z", .003, 3); m.box((sx * (x + .012), .50, 0), (.05, .03, 2 * z - .12), "oak", vary(m, v * .85), None, .010, "z", .0, 3)
    # footboard and headboard: frames, sunk panels, a carved arch over the pillows
    for zz, h, n in ((z, .92, 3), (-z, 1.42, 3)):
        m.box((0, .34, zz), (2 * x - .12, .10, .05), "oak", vary(m, v), None, .01, "x", .003, 3); m.box((0, h - .05, zz), (2 * x - .12, .10, .055), "oak", vary(m, v), None, .014, "x", .003, 3); m.box((0, h + .015, zz), (2 * x - .11, .035, .10), "oak", vary(m, v * .9), None, .012, "x", 0, 3); w = (2 * x - .12) / n
        for i in range(n): c = -x + .06 + w * (i + .5); m.box((c, (h + .34) / 2 - .02, zz), (w - .04, h - .46, .022), "oak", vary(m, v * 1.1), None, .006, "y"); m.box((c, (h + .34) / 2 - .02, zz + .014), (w - .20, h - .66, .024), "oak", vary(m, v * 1.18), None, .022, "y"); [m.box((c + e * w / 2, (h + .34) / 2, zz + .003), (.07, h - .42, .045), "oak", vary(m, v), None, .01, "y") for e in ((-1, 1) if i == 0 else (1,))]
    a = np.linspace(0, pi, 15); m.panel([(math.cos(t) * .86, math.sin(t) * .34) for t in a], .05, "oak", vary(m, v * 1.05), (0, 1.45, -z)); m.panel([(math.cos(t) * .70, .03 + math.sin(t) * .25) for t in a], .03, "oak", vary(m, v * 1.2), (0, 1.45, -z + .025)); m.panel([(0, -.12), (.10, 0), (0, .12), (-.10, 0)], .03, "brass", dye(GOLD, "brass", .8), (0, 1.60, -z + .045))
    # tester: rails, moulding, the cloth roof sagging a little
    for s in (-1, 1): m.box((s * x, H, 0), (.09, .12, 2 * z + .1), "oak", vary(m, v), None, .014, "z", .003, 3); m.box((s * (x + .02), H + .075, 0), (.15, .04, 2 * z + .2), "oak", vary(m, v * .9), None, .014, "z", 0, 3); m.box((0, H, s * z), (2 * x + .1, .12, .09), "oak", vary(m, v), None, .014, "x", .003, 3); m.box((0, H + .075, s * (z + .02)), (2 * x + .2, .04, .15), "oak", vary(m, v * .9), None, .014, "x", 0, 3)
    U, V = np.meshgrid(np.linspace(-1, 1, 17), np.linspace(-1, 1, 19), indexing="ij"); m.cloth(np.stack([U * (x + .02), H + .05 - .10 * (1 - U ** 2) * (1 - V ** 2) + .010 * np.sin(U * 13 + 2 * V) * (1 - V ** 2), V * (z + .02)], 2), .004, "linen", dye(lining, "linen", .85))
    def valance(p0, p1, out, seed):
        p0, p1 = np.array(p0, float), np.array(p1, float); L = np.linalg.norm(p1 - p0); n = int(L / .035); U, V = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, 6), indexing="ij"); drop = .27 + .035 * np.abs(np.sin(U * L / .42 * pi)); Q = p0 + U[..., None] * (p1 - p0) + np.array(out) * (.055 + .014 * np.sin(U * L * 48 + seed) * (.3 + V) + .012 * np.sin(U * L * 17 + seed))[..., None]; Q[..., 1] -= V * drop; T = np.repeat(np.repeat(dye(blue, "linen", .95)[None, None], n, 0), 6, 1); T[:, 5] = dye(gold, "linen", .9); m.cloth(Q, .004, "linen", T)
    h = H - .04; valance((-x - .02, h, z), (x + .02, h, z), (0, 0, 1), 1); [valance((s * x, h, -z), (s * x, h, z), (s, 0, 0), 2 + s) for s in (-1, 1)]
    # hangings: drawn back to the posts; one ring has let go
    for sx in (-1, 1):
        for sz in (-1, 1):
            L = .46 if (sx, sz) != (-1, 1) else .62; n, k = 33, 17; U, V = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, k), indexing="ij"); tie = np.exp(-((V - .56) / .20) ** 2); wide = L * (1 - .70 * tie) * (.72 + .28 * V); zc = sz * (z - .08) - sz * (.02 + wide * U); ph = U * tau * 4.5
            fall = np.where((sx == -1) & (sz == 1), .30 * np.clip((U - .55) / .45, 0, 1) ** 1.4 * (1 - V) ** 2, 0); X_ = sx * (x + .015) + (.040 * (1 - .55 * tie)) * np.sin(ph + sx + V * .6) + .012 * np.sin(ph * 2.1 + V * 3); m.cloth(np.stack([X_, h - .03 - V * (h - .06) - fall, zc], 2), .005, "linen", dye(blue, "linen", .9))
            m.tube([(sx * x + .07 * math.cos(q), h - .03 - .56 * (h - .06) + .012 * math.sin(q), sz * (z - .10) - sz * (.05 + .06 * math.sin(q))) for q in np.linspace(0, tau, 11)], .010, 6, "linen", dye(gold, "linen"))
    U, V = np.meshgrid(np.linspace(-1, 1, 61), np.linspace(0, 1, 7), indexing="ij"); m.cloth(np.stack([U * (x - .05), h - .02 - V * (h - .75), -z + .055 + .018 * np.sin(U * 34 + V)], 2), .004, "linen", dye(blue, "linen", .8))
    # mattress and the night
    blob(m, (0, T - .145, 0), (1.86, .30, 2.12), "linen", dye("#cfc6ad", "linen", .9), 9, 30, lambda D, P_: np.sign(D) * np.abs(D) ** .22 if False else P_, .0) if False else None
    ring = [(.0, -.29), (.05, -.27), (.06, -.15), (.05, -.03), (.0, 0)]; 
    def side(q, y): return [(-.90 - q, y, -1.02 - q), (.90 + q, y, -1.02 - q), (.90 + q, y, 1.02 + q), (-.90 - q, y, 1.02 + q), (-.90 - q, y, -1.02 - q)]
    R = np.array([side(q, T + y) for q, y in ring]); m.grid(R, np.stack([np.repeat(np.array([0, 1.8, 3.8, 5.6, 7.6])[None], 5, 0), np.repeat(np.array([0, .06, .18, .30, .36])[:, None], 5, 1)], 2), "linen", dye("#cfc6ad", "linen", .9), False, 0, flip=True)
    m.slab((0, .42, 0), (1.9, .05, 2.2), "oak", tn(.5)); sh = BED["lloyd_sheet"] * [-1, 1, 1] + [0, T, 0]; m.cloth(sh, .004, "linen", dye("#ece6d8", "linen", 1.0))
    q = BED["lloyd_quilt"] * [-1, 1, 1] + [0, T, 0]; du = np.linalg.norm(np.diff(q, axis=0), axis=2).mean(1); dv = np.linalg.norm(np.diff(q, axis=1), axis=2).mean(0); U, V = np.meshgrid(np.r_[0, np.cumsum(du)], np.r_[0, np.cumsum(dv)], indexing="ij"); N = np.cross(np.gradient(q, axis=0), np.gradient(q, axis=1)); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
    stitch = np.minimum(np.abs(((U / .17) % 1) - .5), np.abs(((V / .17) % 1) - .5)); puff = .010 * np.clip(stitch * 5, 0, 1); a, b = dye("#7d5149", "linen", .95), dye("#b9a98c", "linen", .95); k = np.where(N[..., 1].mean() > 0, 1, 1)
    m.grid(q + N * (.006 + puff)[..., None], np.stack([U, V], 2), "linen", a, True); m.grid(q - N * (.006 + puff)[..., None], np.stack([U, V], 2), "linen", b, True, flip=True); rim = [q[0], q[:, -1], q[-1][::-1], q[:, 0][::-1]]
    for e in rim: m.tube(e[::2] if len(e) % 2 else np.vstack([e[::2], e[-1:]]), .011, 5, "linen", dye("#5f3c38", "linen"), caps=False)
    for (nm, at, ry, rx, rz) in (("pillow_a", (-.42, T + .012, -.74), .10, .05, 0), ("pillow_b", (.45, T + .012, -.80), -.22, .10, 0), ("pillow_b", (.30, T + .15, -.90), .30, .62, .06)):
        with m.push(at, rot_y(ry) @ rot_x(rx) @ rot_z(rz)):
            for g, fl in ((BED[nm], False), (BED[nm + "_low"], True)):
                uv = g[..., [0, 2]] * 1.0; n0 = np.cross(g[1, 1] - g[0, 1], g[1, 2] - g[1, 1])[1]; m.grid(g, uv, "linen", dye("#efe9db", "linen", 1.0), True, 0, flip=(n0 < 0) != fl)

def cold_hearth(m):
    """The chimney piece on the stairs' shaft, swept but not lit."""
    c = (XL + SX) / 2 - .02
    with m.push((c, Y, SZ + .37)):
        op, oh, w, d = 1.24, 1.08, 2.30, .62; f = d / 2; cut = lambda v=1.0: np.clip(vary(m, v, .10), 0, 1)
        for s in (-1, 1):
            m.box((s * (op / 2 + .22), .06, .03), (.50, .12, d + .06), "cut", cut(1.25), None, .02, "x", .003, 2, .1); m.box((s * (op / 2 + .22), .66, 0), (.42, 1.10, d), "cut", cut(1.35), None, .018, "y", .003, 3); m.box((s * (op / 2 + .22), .66, f + .012), (.24, .86, .03), "cut", cut(1.45), None, .014, "y", 0, 2); m.box((s * (op / 2 + .22), 1.25, .03), (.48, .08, d + .05), "cut", cut(1.3), None, .02, "x")
        m.box((0, 1.21, .0), (op + .06, .26, d), "cut", cut(1.35), None, .018, "x", .003, 3); m.box((0, 1.42, .01), (w, .26, d + .02), "cut", cut(1.35), None, .015, "x", .003, 4); m.panel([(0, -.09), (.08, 0), (0, .09), (-.08, 0)], .03, "cut", cut(1.7), (0, 1.42, f + .03)); [m.box((s * .56, 1.42, f + .025), (.72, .13, .02), "cut", cut(1.5), None, .012, "x") for s in (-1, 1)]
        for i, (e, y, h) in enumerate(((.02, 1.575, .05), (.07, 1.62, .04), (.12, 1.665, .055))): m.box((0, y, .02 + e / 2), (w + e * 2, h, d + e), "cut", cut(1.4), None, .014, "x", .002, 4)
        for s in (-1, 1): m.flat([(s * op / 2, .02, f - .02), (s * op / 2 * .82, .02, -f + .05), (s * op / 2 * .82, oh + .2, -f + .05), (s * op / 2, oh + .2, f - .02)], (-s, 0, 0), "brick", tn(.42), grime=.6)
        P.pane(m, (0, .66, -f + .05), op, 1.32, "brick", tn(.30), None, 3, 4); m.flat([(-op / 2, oh + .10, f), (op / 2, oh + .10, f), (op / 2, oh + .18, -f), (-op / 2, oh + .18, -f)], (0, -1, 0), "smooth", tn(.03)); m.box((0, .02, .30), (w + .16, .05, 1.10), "cut", cut(1.05), None, .015, "x", .003, 4, .15)
        # breast up to the ceiling, with the place where the great portrait hung
        with m.push((0, 0, 0)): bx = w - .34; bd = d - .16; y0, y1 = 1.69, TOP - Y; [m.grid(np.stack([np.stack([U * bx / 2, y0 + V * (y1 - y0), 0 * U + bd / 2], 2)][0:1])[0], np.stack([U * bx / 2, y0 + V * (y1 - y0)], 2), "plaster", tn(1.0), True, .05) for U, V in [np.meshgrid(np.linspace(-1, 1, 7), np.linspace(0, 1, 6), indexing="ij")]]; [P.pane(m, (s * bx / 2, (y0 + y1) / 2, 0), bd, y1 - y0, "plaster", tn(.95), rot_y(s * pi / 2), 2, 4) for s in (-1, 1)]
        m.flat([(-.47, 1.98, bd / 2 + .003), (.47, 1.98, bd / 2 + .003), (.47, 3.02, bd / 2 + .003), (-.47, 3.02, bd / 2 + .003)], (0, 0, 1), "plaster", tn(.62)); P.pane(m, (0, 2.50, bd / 2 + .006), .90, 1.00, "plaster", tn(1.12), None, 2, 3); m.lathe([(.004, 0), (.004, .03), (.0002, .036)], 6, "iron", tn(.8), (0, 3.08, bd / 2), rot_x(pi / 2 - .3))
        # ash, a few black ends, the dogs, tools and an empty basket
        for e in (-1, 1): m.beam((e * .30, .16, -.18), (e * .30, .16, .24), .025, .035, "iron", vary(m, .7)); m.tube([(e * .30, .03, .24), (e * .30, .20, .24), (e * .30, .40, .25)], [.016, .013, .011], 8, "iron", vary(m, .8)); m.lathe([(.0002, 0), (.024, .012), (.028, .028), (.0002, .055)], 10, "brass", dye(BRASS, "brass", .8), (e * .30, .40, .25))
        U, V = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(-1, 1, 9), indexing="ij"); r2 = U ** 2 + V ** 2; m.grid(np.stack([U * .42, .05 + .055 * np.exp(-r2 * 1.6) + .010 * noise3(np.stack([U.ravel() * 4, V.ravel() * 4, 0 * U.ravel()], 1), 1.5, 3).reshape(U.shape), V * .22 - .02], 2), np.stack([U * .4, V * .2], 2), "gravel", dye("#8f8a83", "smooth", 1.6), True, flip=True)
        r = np.random.default_rng(5)
        for i in range(5): a, L = r.uniform(-.5, .5), r.uniform(.14, .30); c0 = np.array([r.uniform(-.24, .24), .12 + .03 * i % .06, r.uniform(-.12, .10)]); dv = np.array([math.cos(a), r.uniform(-.1, .1), math.sin(a)]) * L / 2; m.tube([c0 - dv, c0, c0 + dv], [.030, .034, .018], 7, "bark", tn(.10))
        for i in range(26): m.stone((r.normal(0, .22), .075, r.normal(-.02, .08)), r.uniform(.012, .04, 3), "gravel", tn(r.uniform(.05, .5)), rot_y(r.uniform(0, 3)), 1)
        m.add(P.poker_set(3), (op / 2 + .60, .04, f + .10)); ym = 1.69
        m.add(P.candles_melted(2, 3, False), (.78, ym, .10)); m.add(P.candlestick(4, .24, False, SILVER) if False else P.candles_melted(5, 2, False), (-.86, ym, .06)); m.add(P.bottle(1, None, .30), (-.55, ym, .12)); m.flat([(-.16, ym + .002, -.02), (.14, ym + .002, -.02), (.14, ym + .002, .20), (-.16, ym + .002, .20)], (0, 1, 0), "cut", cut(1.7))      # where the clock stood

def snack_table(m, seed=3):
    """Round, on a turned foot: last night's bottles, a heel of bread, candles burnt to the dish."""
    m.lathe([(.0002, .70), (.40, .70), (.425, .712), (.43, .728), (.42, .74), (.0002, .742)], 28, "oak", vary(m, 1.1), hard=50); m.lathe([(.05, 0), (.075, .05), (.05, .10), (.035, .16), (.055, .30), (.06, .38), (.035, .46), (.05, .52), (.10, .58), (.12, .60)], 14, "oak", vary(m, 1.0), (0, .10, 0), hard=60)
    for i in range(3): a = i * tau / 3 + .4; q = np.array([math.cos(a), 0, math.sin(a)]); m.tube([q * .05 + [0, .22, 0], q * .20 + [0, .15, 0], q * .33 + [0, .045, 0], q * .40 + [0, .02, 0]], [.030, .028, .024, .028], 8, "oak", vary(m, 1.0))
    y = .742; m.add(P.plate(1, "pewter", .15), (-.06, y, .10)); m.add(P.loaf(2) if False else P.bread_cut(3), (-.05, y + .012, .10), rot_y(.5), .72); m.add(P.candles_melted(4, 3, False), (.10, y, -.20)); m.add(P.bottle(0, "#28402c", .31), (.26, y, .02)); m.add(P.bottle(2, "#4a2418", .29), (.24, y, .17), rot_y(1)); m.add(P.bottle(3, "#28402c", .30, True), (-.24, y + .04, -.12), rot_y(.9))
    gob = [(.0002, 0), (.034, 0), (.036, .005), (.008, .015), (.007, .075), (.030, .095), (.040, .125), (.038, .165), (.036, .165), (.036, .125), (.0002, .10)]; m.lathe(gob, 14, "brass", dye(SILVER, "brass"), (.02, y, .30), hard=60)
    with m.push((-.30, y + .038, .16), rot_y(2.2) @ rot_z(pi / 2)): m.lathe(gob, 14, "brass", dye(SILVER, "brass"), hard=60)
    m.add(P.cheese(1) if hasattr(P, "cheese") else P.plate(2), (-.20, y, .30), rot_y(1.0), .5)

def furniture(m):
    at = lambda mesh, p, yaw=0.0, k=1.0: m.add(mesh, (p[0], Y + p[1], p[2]), rot_y(yaw), k)
    with m.push((-9.86, Y, 7.6), rot_y(-pi / 2)): canopy_bed(m)
    at(P.coat_wardrobe(3), (-19.33, 0, 6.4), pi / 2); at(P.letter_desk(2), (-9.10, 0, 1.6), -pi / 2); at(P.mirror(4), (-16.30, 0, -1.2), pi / 2)
    at(P.shelf(11, 2.7, 2.72, .44, "books", 1.0), (-8.90, 0, -1.3), -pi / 2)
    with m.push((-11.95, Y, 4.45), rot_y(.3)): snack_table(m)
    at(P.chair(5, 1.0, "#6f3a36"), (-10.75, 0, 5.72), .42); at(P.chair(6, 1.0, "#6f3a36"), (-12.95, 0, 4.15), 1.35)
    at(P.boots(1), (-13.9, 0, -3.62), .35); at(P.chest(4, 1.10, .56, .52, False, 1.0), (-13.0, 0, 10.32), pi); at(P.washstand(2), (-17.0, 0, 10.36), pi)
    at(P.rug(4, 1.7, 2.7, "#80604f", "#b3a27c", "runner", .8), (-12.0, .012, 7.5), 0)
    at(P.bottle(5, None, .29, True), (-11.35, .045, 6.05), 2.2); at(P.boots(2, False), (-11.45, 0, 8.9), 2.1) if False else None
    cold_hearth(m)
    c = lambda p, yaw, w=1.95, h=2.42: m.add(P.curtains(3, w, h, "#8c9290"), p, rot_y(yaw))
    for w in WINDOWS:
        if w[0] == "+z": c((w[1], w[2] + 1.13, ZF - .13), pi)
        else: c((XL + .13, w[2] + 1.13, w[1]), pi / 2, 2.2)

def build():
    KEEP = P.KEEP["oak"]; P.KEEP["oak"] = WOOD; m = Mesh(77)
    # what is there already, for the light only: outer walls with their windows, floor, roof boards
    for f, at_, a0, a1, hs in (("+z", 10.83, -20, -8, [w[1:] for w in WINDOWS if w[0] == "+z"]), ("-x", -19.83, -5, 11, [w[1:] for w in WINDOWS if w[0] == "-x"])): I.wall(m, f, at_, a0, a1, 3.5, 7.2, hs, "plaster")
    for i, w in enumerate(WINDOWS):
        if True: continue                                                   # their light comes from roomlight.pane()
        if i != OPEN: m.slab((w[1], w[2], 10.95) if w[0] == "+z" else (-19.95, w[2], w[1]), (w[3], w[4], .01) if w[0] == "+z" else (.01, w[4], w[3]), "glass_in")
        else: m.slab((w[1], w[2], 10.99), (w[3], w[4], .01), "glass_in")
    # nothing gets in behind the panelling: a dark box round everything but the windows
    for q, z in (((XR + .10, 5.3, 3.3), (.06, 3.9, 15.2)), ((-12.6, 5.3, ZB - .42), (8.4, 3.9, .06)), (((XL + SX) / 2 - .1, 5.3, SZ - .12), (3.4, 3.9, .06)), ((SX - .12, 5.3, -2.0), (.06, 3.9, 4.4)), ((-14.2, TOP + .06, 3.3), (11.8, .06, 15.4)), ((-14.2, Y - .06, 3.3), (11.8, .06, 15.4))): m.slab(q, z, "smooth", tn(.55))
    n0 = m.count()
    I.planks(m, XL + .02, XR, SZ, ZF, Y + .016, .19, "x", 1.6, 1.55, wear=lambda x, z: .8 * math.exp(-((x + 13.4) / 2.6) ** 2), length=3.0); I.planks(m, SX, XR, ZB - .1, SZ, Y + .016, .19, "x", 1.6, 1.55, wear=lambda x, z: .8 * math.exp(-((x + 14.6) / 1.6) ** 2), length=3.0)
    z0 = SZ + .19 * round((1.0 - SZ) / .19); I.planks(m, -16.2, -12.9, z0, z0 + .19 * 22, Y + .0178, .19, "x", 1.6, 2.35, length=3.0)          # where the great carpet lay
    m.flat([(XL, TOP, SZ), (XR, TOP, SZ), (XR, TOP, ZF), (XL, TOP, ZF)], (0, -1, 0), "plaster", tn(1.0)) if False else None
    for (a, b, c, d) in ((XL, XR, SZ, ZF), (SX, XR, ZB, SZ)): U, V = np.meshgrid(np.linspace(a, b, round((b - a) / .8) + 1), np.linspace(c, d, round((d - c) / .8) + 1), indexing="ij"); m.grid(np.stack([U, 0 * U + TOP, V], 2), np.stack([U, V], 2), "smooth", dye("#ddd5c2"), True, 0, flip=False)
    # two moulded beams under the ceiling
    for z in (2.7, 6.9): m.box((-14.19, TOP - .11, z), (11.5, .24, .26), "oak", vary(m, 1.6), None, .035, "x", .004, 7); m.box((-14.19, TOP - .02, z), (11.5, .06, .38), "oak", vary(m, 1.5), None, .02, "x", 0, 7)
    walls(m); doorway(m); [window(m, w, i == OPEN) for i, w in enumerate(WINDOWS)]
    picture_gone(m, "-z", ZB, -12.0, Y + 1.95, 1.05, 1.35); picture_gone(m, "+x", XR, 3.7, Y + 1.95, .8, 1.0); picture_gone(m, "+z", ZF, -12.92, Y + 2.0, .75, .95); picture_gone(m, "-x", XL, 8.9, Y + 1.95, .9, .7)
    furniture(m); P.KEEP["oak"] = KEEP; return m, n0

SUN = (-.32, .60, 1.0)                          # a low morning sun, the way to it: it comes in over the square and falls on the bed

if __name__ == "__main__":
    import roomlight as RL
    m, n0 = build(); panes = []
    for f, a, y, w, h in WINDOWS: panes.append(RL.pane((a, y, 10.80), (0, 0, -1), w - .12, h - .12) if f == "+z" else RL.pane((-19.80, y, a), (1, 0, 0), w - .12, h - .12))
    sun = (SUN, [("z", 10.80, a - w / 2, a + w / 2, y - h / 2, y + h / 2) if f == "+z" else ("x", -19.80, a - w / 2, a + w / 2, y - h / 2, y + h / 2) for f, a, y, w, h in WINDOWS], 1.0)
    n = RL.save_room(m, "lloyd_in", None, panes, rays=int(os.environ.get("RAYS", 96)), skip=n0, calm=.09, fill=.02, fine=.16, sun=sun); print("lloyd_in", n - n0, "of", n)
