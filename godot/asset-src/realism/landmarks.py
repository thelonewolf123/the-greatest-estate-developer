"""The estate's one-off buildings: tavern, manor, towers, chapel, halls, forge, sheds, huts.

    /opt/bpyenv/bin/python asset-src/realism/landmarks.py [name,name]
Ids are <kind>_<width>x<depth>. Same parts and frame as houses.py."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from houses import *


class Hall(Shell):
    """A Shell whose main roof may run along the street, or be hipped."""
    def eave_board(s, a, b, n):
        s.tim(np.asarray(a, float), np.asarray(b, float), .20, .06, n, s.bv, .012, 1.6, .3)

    def gabled(s, at, w, d, h, rise, yaw=0.0, over=.6, front=True, back=True, stone=True, sag=.05, skin=None, lap=.30, width=.27, seed=3, tympanum=True):
        """A gable roof of its own: w wide, d deep along local z, walls end at height h."""
        m = s.m; L = w / 2 + .45; Z = d / 2 + over
        with m.push(at, yaw), s.shade.push(at, yaw):
            for e in (-1, 1):
                s.cover((0, h + rise, -Z), (0, h + rise, Z), (e * L, -rise, 0), sag=sag, seed=seed + e, lap=lap, width=width)
                for k in (1, -1): s.shade.flat([(0, h + rise, -Z), (0, h + rise, Z), (e * L, h, Z), (e * L, h, -Z)], (e * k, k, 0))
            s.ridge((0, h + rise + .02, -Z), (0, h + rise + .02, Z), sag)
            for q, on in ((1, front), (-1, back)):
                if not on: continue
                zz = q * (d / 2)
                if tympanum:
                    k = 15 if s.fine else 5; T = np.array([0, .10, .35, .65, .90, 1] if s.fine else [0, .15, .85, 1]); xs = np.linspace(-w / 2 - .1, w / 2 + .1, k); G = np.zeros((k, len(T), 3)); G[:, :, 0] = xs[:, None]; G[:, :, 1] = h + np.maximum(.02, rise - np.abs(xs) * rise / L - .05)[:, None] * T; G[:, :, 2] = zz + q * .16      # rows between, or every corner sits in the shade of the roof
                    m.grid(G, np.stack([G[..., 0], -G[..., 1]], 2), skin or s.stone_skin, tn(1.0), True, .15, flip=q < 0)
                    for kk in (1, -1): s.shade.flat([(-w / 2, h, zz), (w / 2, h, zz), (0, h + rise, zz)], (0, 0, kk))
                for e in (-1, 1): s.tim((0, h + rise - .06, q * Z), (e * L * 1.02, h - .08, q * Z), .26, .08, (0, 0, q), s.bv, .015, 1.0, .3)

    def hipped(s, top, rise, over=.55, sag=.0, lap=.28, width=.25):
        """Four slopes meeting in a point (or a short ridge along z)."""
        X, Z = s.x + over, s.z + over; r = max(Z - X, .01); m = s.m
        for e in (-1, 1):
            S = math.hypot(X, rise); s.cover((0, top + rise, -Z), (0, top + rise, Z), (e * X, -rise, 0), sag=sag, seed=e + 1, lap=lap, width=width, clip=(r, X / S))
            S2 = S; s.cover((-X, top + rise, e * r), (X, top + rise, e * r), (0, -rise, e * X), sag=sag, seed=e + 7, lap=lap, width=width, clip=(0, X / S2))
            for k in (1, -1): s.shade.flat([(0, top + rise, -r), (0, top + rise, r), (e * X, top, Z), (e * X, top, -Z)], (e * k, k, 0)); s.shade.flat([(0, top + rise, e * r), (X, top, e * Z), (-X, top, e * Z)], (0, k, e * k))
            for q in (-1, 1): s.ridge((0, top + rise + .02, q * r), (e * X, top + .03, q * Z), 0, .11)
            s.eave_board((e * X, top - .06, -Z), (e * X, top - .06, Z), (e, 0, 0)); s.eave_board((-X, top - .06, e * Z), (X, top - .06, e * Z), (0, 0, e))
        if r > .1: s.ridge((0, top + rise + .02, -r), (0, top + rise + .02, r), 0)

    def far_roof_ok(s): return True

    def quoin(s, x, z, y0, y1, n, w=.62):
        """A pilaster of long and short dressed stones."""
        k = max(1, round((y1 - y0) / .46)); hh = (y1 - y0) / k
        if not s.fine: s.m.slab((x, (y0 + y1) / 2, z), (w, y1 - y0, .34), "cut", tn(1.05), None, "y", .2, open=("-z", "-y")); return
        for i in range(k): s.m.box((x, y0 + hh * (i + .5), z), (w * (1.0 if i % 2 else .78), hh - .014, .34 if i % 2 else .30), "cut", vary(s.m, 1.05, .2), None, .025, "x", .008, 1, .25)

    def course(s, face, y, h=.22, out=.26, a=None, v=1.05):
        """A moulded string of stone across a wall."""
        L = (s.half(face) + out) if a is None else a; n = max(1, round(2 * L / 1.1)); c = s.pt(face, 0, y, out - .10); R = s.rot(face)
        if not s.fine: s.m.slab(c, (2 * L, h, .28), "cut", tn(v), R, "x", .2, open=("-z",)); return
        for i in range(n): b = 2 * L / n; s.m.box(s.pt(face, -L + b * (i + .5), y, out - .10), (b - .012, h, .28 + .02 * (i % 2)), "cut", vary(s.m, v, .16), R, .03, "x", .006, 1, .28)

    def chimney_at(s, x, z, y0, top, size=(1.1, 1.0), pots=3, kind=None):
        was = s.stack, s.h, s.rise; s.stack = kind or s.stack or "rubble"; m = s.m; w, d = size; skin = "brick" if s.stack == "brick" else "rubble"
        if s.fine:
            m.box((x, (y0 + top) / 2, z), (w, top - y0, d), skin, tn(.9), None, .02, "x", .012, 2, .3)
            for i, (e, hh) in enumerate(((.06, .10), (.13, .12), (.04, .09))): m.box((x, top + .05 + i * .10, z), (w + e * 2, hh, d + e * 2), "cut", tn(.95), None, .015, "x", .008, 2, .5)
            for i in range(pots): m.lathe([(.13, 0), (.15, .06), (.115, .12), (.10, .42), (.13, .46), (.13, .52), (.10, .53), (.09, .30), (.0, .30)], 10, "clay", vary(m, .8), (x + (i - (pots - 1) / 2) * .34 * (w > d), top + .29, z + (i - (pots - 1) / 2) * .34 * (w <= d)), grime=.55)
        else: m.slab((x, (y0 + top) / 2, z), (w, top - y0, d), skin, tn(.9), None, "x", .3, open=("-y",)); m.slab((x, top + .15, z), (w + .22, .3, d + .22), "cut", tn(.85), None, "x", .4)
        s.shade.slab((x, (y0 + top + .5) / 2, z), (w, top + .5 - y0, d)); s.stack = was[0]
        if not getattr(s, "smoke", None): s.smoke = (x, top + .8, z)

    def body(s, stone_floors, stone_skin="rubble", stone_gables=False, gables=True):
        s.stone_skin = stone_skin; s.shade_hole = []; s.jetty_top = s.jetty if s.floors > 1 else 0.0; s.smoke = None
        s.plinth(); s.doorway()
        for f in range(s.floors):
            for face in FACES: s.storey(face, f, f < stone_floors)
        s.jetty_()
        if gables:
            for face in ("+z", "-z"): s.gable(face, stone_gables)

    def add(s, prop, at, yaw=0.0, k=1.0):
        s.m.add(prop, at, rot_y(yaw), k)


def lantern_arm(s, x, y, z):
    """An oil lantern on an iron arm."""
    m = s.m; m.tube([(x, y + .42, z + .12), (x, y + .46, z + .40), (x, y + .40, z + .52)], .012, 5, "iron", vary(m, .7)); m.slab((x, y + .3, z + .13), (.05, .36, .02), "iron", vary(m, .7))
    s.m.add(P.lantern(int(abs(x * 7)), True, power=0.0), (x, y + .08, z + .52))


def pub(fine=True):
    s = Hall("pub", 20, 16, 2, 2, fine, style="close", roof="clay", paint="#7a2f28", chimney="rubble", hood=False, gable="cross", beam_v=.85); s.body(1, "rubble"); m = s.m; z = s.z
    s.tiles(.12); s.bargeboards(.12); s.gutters(); s.chimney_at(-4.6, -z + .5, s.h + .5, s.h + s.rise + 1.5, (1.7, 1.1), 3); s.chimney_at(6.2, 1.5, s.h + .8, s.h + s.rise + .7, (1.0, 1.0), 2, "brick")
    # the porch: tiled lean-to on oak posts, where the awning's posts stood
    y0, y1, out = 4.02, 3.36, 2.85
    for x in (-8, -4, 4, 8):
        if fine: m.beam((x, .12, z + 2.45), (x, 3.28, z + 2.45), .22, .22, tint=vary(m, .55), rough=.014, step=.6, bevel=.035, grime=.25); m.box((x, .08, z + 2.45), (.46, .30, .46), "cut", vary(m, 1.0), None, .04, "x", .01, 1, .5)
        else: m.slab((x, 1.64, z + 2.45), (.22, 3.28, .22), "oak", tn(.55), None, "y", .2)
        s.shade.slab((x, 1.64, z + 2.45), (.2, 3.28, .2))
        for e in (-1, 1):
            if abs(x + e * .8) < 9.5 and not (abs(x) == 4 and e * x < 0): s.tim((x, 2.55, z + 2.45), (x + e * .72, 3.22, z + 2.45), .13, .13)
        s.tim((x, 3.30, z + .1), (x, 3.12, z + 2.7), .16, .16, (0, 1, 0)); s.tim((x, 2.5, z + 2.45), (x, 3.16, z + 1.75), .12, .12, (1, 0, 0))
    s.tim((-9.7, 3.34, z + 2.45), (9.7, 3.34, z + 2.45), .20, .20, (0, 1, 0), None, .018, .9)
    k = 25
    for i in range(k if fine else 9): x = -9.6 + 19.2 * i / ((k if fine else 9) - 1); s.tim((x, y0 - .10, z + .16), (x, y1 - .04, z + out - .05), .09, .11, (0, 1, 0))
    s.cover((-9.9, y0, z + .16), (9.9, y0, z + .16), (0, y1 - y0, out), sag=.03, seed=21)
    for q in (1, -1): s.shade.flat([(-9.9, y0, z), (9.9, y0, z), (9.9, y1, z + out), (-9.9, y1, z + out)], (0, q, 0))
    if fine:
        # flagged step under it, hollowed
        for i in range(16):
            for j in range(3): m.box((-9.4 + 1.25 * i, .02, z + .75 + j * .8), (1.22, .10, .77), "gravel", np.clip(vary(m, 1.7, .22), 0, 1), None, .03, "x", .012, 1, .3, open=("-y",))
        s.add(P.bench(3, 2.2), (-6.0, .07, z + .62)); s.add(P.bench(4, 2.2), (6.1, .07, z + .62)); s.add(P.barrel(5), (-9.05, .07, z + .72)); s.add(P.barrel(6), (-8.55, .07, z + 1.42)); s.add(P.keg(2), (-9.1, .07, z + 1.95)); s.add(P.table(9, 1.7, .8), (7.2, .07, z + 1.6), pi / 2); s.add(P.stool(3), (6.2, .07, z + 1.7)); s.add(P.stool(4), (8.2, .07, z + 1.75))
        for i, (n, x, zz) in enumerate((("mug", 7.0, 1.55), ("tankard", 7.5, 1.7), ("jug", 7.25, 1.45))): s.add(getattr(P, n)(i), (x, .94, z + zz))
        s.add(P.stag_trophy(2, .9), (0, 5.02 + 3.0, z + .22)); s.add(P.flower_box(3), (-6.1, .95, z + .32)) 
        for x in (-2.6, 2.6): s.m.add(P.lantern(int(x) + 5, True, power=0.0), (x, 2.55, z + 2.45)); m.tube([(x, 2.88, z + 2.45), (x, 3.26, z + 2.45)], .006, 4, "iron", tn(.6), caps=False)
        for e in (-1, 1): s.add(P.banner(5 + e, 1.15, 3.2, RED, "stag"), (e * 9.35, 6.9, z + .42))
    s.shadow_walls(); return s


def manor(fine=True):
    s = Hall("manor", 40, 22, 2, 2, fine, style="plain", roof="slate", paint="#2f4a63", chimney="rubble", hood=False, shutters=False); s.body(2, "ashlar", True, False); m = s.m; x, z, h = s.x, s.z, s.h
    # the long roof runs with the front; two gabled wings break through it
    with m.push((0, 0, 0)): s.gabled((0, 0, 0), 2 * z, 2 * x, h, 7.0, pi / 2, .5, sag=.10, lap=.36, width=.34, seed=3)
    for e in (-1, 1): s.gabled((e * 12, 0, 0), 10.4, 2 * z, h, 6.4, 0, .45, sag=.05, lap=.34, width=.32, seed=9 + e, back=True)
    for y in (3.55, h - .05): s.course("+z", y); s.course("-z", y); s.course("+x", y); s.course("-x", y)
    for e in (-1, 1):
        for q in (6.75, 17.3): s.quoin(e * q, z + .22, .5, h - .1, 1)
        for face in ("+z", "-z"):                       # coat of arms and a loft light in each wing gable
            with m.push(s.pt(face, 0, h + 2.5, .16) + np.array([e * 12, 0, 0]), s.rot(face)):
                if fine: m.panel([(-.85, .9), (-.9, -.15), (-.55, -.85), (0, -1.15), (.55, -.85), (.9, -.15), (.85, .9)][::-1], .16, "gravel", tn(2.0), (0, 0, .06)); m.panel([(-.68, .74), (-.72, -.12), (-.44, -.70), (0, -.94), (.44, -.70), (.72, -.12), (.68, .74)][::-1], .06, "paint", dye(BLUE, "paint"), (0, 0, .15)); m.panel([(0, -.5), (.42, 0), (0, .5), (-.42, 0)], .05, "brass", dye(P.BRASS, "brass"), (0, .02, .20))
                else: m.slab((0, 0, .1), (1.4, 1.6, .1), "paint", dye(BLUE, "paint"))
    for cx, cz, t in ((-4.6, -z + 1.0, 8.6), (11.2, -5.2, 8.4), (-17.5, 2.0, 7.4), (17.5, 2.5, 7.4)): s.chimney_at(cx, cz, h + .5, h + t, (1.9, 1.0) if abs(cx) < 12 else (1.0, 1.7), 4)
    # the porch: four pairs of columns, one of them propped
    for e in (-1, 1):
        for j in range(4):
            c = (e * 3.25, 0, z + 1.05 + j); segs = 14 if fine else 6; prof = [(.34, 0), (.34, .16), (.30, .18), (.29, .24), (.245, .30), (.235, 1.6), (.215, 2.95), (.235, 2.98), (.25, 3.06), (.33, 3.16), (.33, 3.36)]
            m.lathe(prof if fine else [(.34, 0), (.25, .3), (.22, 2.95), (.33, 3.36)], segs, "gravel", np.clip(vary(m, 2.1, .1), 0, 1), c, grime=.25); m.box((c[0], .06, c[2]), (.74, .14, .74), "cut", vary(m, 1.1), None, .02, "x", .004, 1, .4); m.box((c[0], 3.40, c[2]), (.72, .10, .72), "cut", vary(m, 1.1), None, .02, "x", .004, 1, .2)
        m.box((e * 3.25, 3.66, z + 2.62), (.62, .42, 5.3), "cut", vary(m, 1.05), None, .03, "z", .01, 5, .3); s.shade.slab((e * 3.25, 1.8, z + 2.6), (.4, 3.6, 3.6))
    m.box((0, 3.66, z + 5.0), (7.1, .42, .62), "cut", vary(m, 1.05), None, .03, "x", .01, 6, .3); m.flat([(-3.2, 3.5, z), (3.2, 3.5, z), (3.2, 3.5, z + 5.2), (-3.2, 3.5, z + 5.2)], (0, -1, 0), "boards", tn(.7))
    s.gabled((0, 0, z + 2.72), 7.2, 5.1, 3.87, 1.9, 0, .32, True, False, sag=.02, lap=.24, width=.22, seed=31, skin="gravel")
    if fine:
        m.panel([(0, -.42), (.38, 0), (0, .42), (-.38, 0)], .10, "brass", dye(P.BRASS, "brass"), (0, 4.55, z + 5.45)); s.m.add(P.lantern(4, True, power=0.0), (0, 2.75, z + 3.2)); m.tube([(0, 3.1, z + 3.2), (0, 3.5, z + 3.2)], .008, 4, "iron", tn(.6), caps=False)
        for i in range(4): m.box((0, .03 - .0 * i, z + .75 + i * 1.28), (5.7, .12, 1.26), "gravel", np.clip(vary(m, 1.8, .15), 0, 1), None, .04, "x", .015, 5, .3, open=("-y",))
        for e in (-1, 1): s.add(P.banner(11 + e, 1.2, 3.6, BLUE, "diamond", torn=e > 0), (e * 5.1, 7.0, z + .36))
    for e in (-1, 1):
        for j in range(3):
            c = np.array([e * (5.5 + j * 3.7), 0, z + 1.22]); m.box(c + [0, .27, 0], (3.45, .60, 1.05), "rubble", tn(.95), None, .04, "x", .02, 4, .6); m.box(c + [0, .60, 0], (3.6, .11, 1.18), "cut", vary(m, 1.05), None, .02, "x", .01, 4, .4); m.slab(c + [0, .645, 0], (3.2, .03, .82), "soil", tn(1.0), open=("-y",))
    s.shadow_walls(); return s


def tower(w, d, fine=True):
    s = Hall("tower", w, d, int(w), 3, fine, style="plain", roof="slate", chimney=None, hood=False, shutters=False, paint="#2f4a63"); s.body(3, "rubble", False, False); m = s.m; h = s.h
    for y in (3.55, 7.15, h - .05):
        for face in FACES: s.course(face, y, .18, .24)
    # a timber fighting gallery on corbels under the roof
    s.hipped(h + 1.5, 5.2, .75)
    for face in FACES:
        L = s.half(face) + .42; n = FACES[face][1]; k = round(2 * L / .75)
        for i in range(k + 1): a = -L + 2 * L * i / k; m.box(s.pt(face, a, h - .02, .38), (.17, .22, .62), "oak", vary(m, .55), s.rot(face), .02, "z", .008, 1, .2) if fine else None
        s.sheet(face, -L, L, h + .08, h + 1.5, .52, (), "boards", tn(.8), 0, .012, .8, .1, .3)
        for a in (-L, L, 0): s.tim(s.pt(face, a, h, .57), s.pt(face, a, h + 1.5, .57), .16, .10, n)
        s.tim(s.pt(face, -L, h + .10, .58), s.pt(face, L, h + .10, .58), .18, .12, n)
        for a in np.linspace(-L * .66, L * .66, 3 if L < 5 else 4): m.slab(s.pt(face, a, h + .95, .54), (.62, .42, .03), "smooth", dye("#0d0b09"), s.rot(face), open=("-z",))
        s.shade.slab(s.pt(face, 0, h + .8, .45), (2 * L, 1.5, .1), rot=s.rot(face))
    top = h + 6.7; m.tube([(0, top - .4, 0), (0, top + 2.4, 0)], .045, 6, "oak", tn(.6)); m.lathe([(.0, 0), (.07, .05), (.05, .12), (.0, .2)][::1], 8, "brass", dye(P.BRASS, "brass"), (0, top + 2.38, 0))
    U, V = np.meshgrid(np.linspace(0, 1, 13 if fine else 5), np.linspace(0, 1, 5 if fine else 2), indexing="ij"); G = np.stack([.05 + U * 2.3, top + 2.2 - V * (1.15 - .3 * U) - .25 * U ** 1.5, .16 * np.sin(U * 6) * U], 2); m.cloth(G, .01, "linen", dye(BLUE, "linen"))
    s.shadow_walls(); return s


def chapel(fine=True):
    s = Hall("chapel", 16, 22, 3, 2, fine, style="plain", roof="slate", chimney=None, hood=False, shutters=False, paint="#5a4632", rise=6.6); s.body(2, "rubble", True, False); m = s.m; z, x, h = s.z, s.x, s.h
    s.gabled((0, 0, 0), 2 * x, 2 * z, h, 6.6, 0, .35, sag=.06, lap=.32, width=.30, skin="rubble")
    s.course("+z", h - .05); s.course("+x", h - .05); s.course("-x", h - .05)
    for e in (-1, 1):
        for zz in np.linspace(-z + .4, z - .4, 5):                            # buttresses, stepped
            for y0, y1, o in ((-.3, 3.2, .62), (3.2, 5.6, .40)): m.box((e * (x + .16 + o / 2), (y0 + y1) / 2, zz), (o, y1 - y0, .72), "rubble", tn(.95), None, .03, "x", .02, 1, .4); m.box((e * (x + .18 + o / 2), y1 + .05, zz), (o + .1, .16, .82), "cut", vary(m, 1.0), rot_z(-e * .42), .03, "z", .01, 1, .5)
    with m.push((0, h + 2.1, z + .16)):                                        # rose window
        m.lathe([(1.02, 0), (1.32, 0), (1.32, .16), (1.20, .22), (1.02, .16), (1.02, 0)], 24 if fine else 10, "gravel", np.clip(tn(2.0), 0, 1), (0, 0, 0), rot_x(pi / 2)); a = np.linspace(0, tau, 21 if fine else 9)[:-1]; m.flat(np.stack([np.cos(a) * 1.05, np.sin(a) * 1.05, 0 * a + .05], 1), (0, 0, 1), "glass_out", (.62, .62, .62))
        if fine:
            for i in range(8): q = i * pi / 4; m.bar((math.cos(q) * .66, math.sin(q) * .66, .09), (.07, .74, .10), "gravel", np.clip(tn(2.0), 0, 1), rot_z(q - pi / 2), .015, "y")
            m.lathe([(.20, 0), (.32, 0), (.32, .12), (.20, .12), (.20, 0)], 14, "gravel", np.clip(tn(2.0), 0, 1), (0, 0, .03), rot_x(pi / 2))
    # bell-cote on the front gable
    t = h + 6.6
    with m.push((0, t - .3, z - .35)), s.shade.push((0, t - .3, z - .35)):
        for e in (-1, 1): m.box((e * .78, 1.0, 0), (.50, 2.2, .72), "rubble", tn(1.0), None, .03, "y", .01, 2, .3); s.shade.slab((e * .78, 1.0, 0), (.5, 2.2, .7))
        m.box((0, 2.2, 0), (2.4, .3, .9), "cut", tn(1.0), None, .03, "x", .01, 2, .3); s.cover((-1.35, 3.1, 0), (1.35, 3.1, 0), (0, -.85, .72), kind="slate", seed=5, lap=.2, width=.2); s.cover((-1.35, 3.1, 0), (1.35, 3.1, 0), (0, -.85, -.72), kind="slate", seed=6, lap=.2, width=.2); m.panel([(-1.2, 2.3), (1.2, 2.3), (1.2, 2.4), (0, 3.05), (-1.2, 2.4)], .8, "rubble", tn(1.0)) if False else [m.flat([(e * 1.2, 2.35, -.4), (e * 1.2, 2.35, .4), (e * 1.2, 3.06, 0)], (e, 0, 0), "rubble", tn(1.0)) for e in (-1, 1)]
        m.lathe([(.36, 0), (.33, .04), (.24, .22), (.20, .42), (.12, .54), (.0, .56)], 14 if fine else 7, "brass", dye("#8a6a3a", "brass"), (0, 1.15, 0)); m.tube([(-.55, 1.78, 0), (.55, 1.78, 0)], .05, 6, "oak", tn(.6))
        m.box((0, 3.75, 0), (.10, 1.3, .10), "brass", dye(P.BRASS, "brass")); m.box((0, 3.95, 0), (.70, .10, .10), "brass", dye(P.BRASS, "brass"))
    s.shadow_walls(); return s


def guild(fine=True):
    s = Hall("guild", 18, 14, 3, 2, fine, style="square", roof="clay", paint="#3a5a44", chimney="brick", gable="cross", hood=True); s.body(1, "ashlar"); s.tiles(.10); s.bargeboards(.10); s.gutters(); s.chimney_at(-.68, -s.z + .5, s.h + .5, s.h + s.rise + 1.3, (1.5, 1.0), 3); s.shadow_walls(); return s

def town(fine=True):
    s = Hall("town", 22, 14, 3, 2, fine, style="square", roof="slate", paint="#7a2f28", chimney="rubble", gable="cross", hood=True); s.body(1, "ashlar"); s.tiles(.10); s.bargeboards(.10); s.gutters(); s.chimney_at(-.68, -s.z + .5, s.h + .5, s.h + s.rise + 1.3, (1.5, 1.0), 3)
    m = s.m; t = s.h + s.rise - .8                                                                         # a little belfry
    with m.push((0, t, 1.0)), s.shade.push((0, t, 1.0)):
        for e in (-1, 1):
            for q in (-1, 1): s.tim((e * .8, 0, q * .8), (e * .8, 2.6, q * .8), .2, .2)
        m.box((0, .5, 0), (1.9, 1.1, 1.9), "boards", tn(.8), None, .02, "x", .005, 1, .2); s.shade.slab((0, .6, 0), (1.8, 1.2, 1.8))
        for e in (-1, 1): s.cover((-1.25, 4.3, 0), (1.25, 4.3, 0), (0, -1.8, e * 1.25), kind="slate", seed=e + 3, lap=.2, width=.2, clip=(0, 1.25 / 2.19)); s.cover((0, 4.3, -1.25), (0, 4.3, 1.25), (e * 1.25, -1.8, 0), kind="slate", seed=e + 9, lap=.2, width=.2, clip=(0, 1.25 / 2.19))
        m.lathe([(.34, 0), (.30, .06), (.20, .26), (.17, .42), (.0, .52)], 12, "brass", dye("#8a6a3a", "brass"), (0, 1.6, 0))
    s.shadow_walls(); return s

def barracks(fine=True):
    s = Hall("barracks", 16, 12, 2, 2, fine, style="brace", roof="slate", paint="#2f4a63", chimney="rubble", hood=True); s.body(1, "rubble"); s.tiles(.08); s.bargeboards(.08); s.gutters(); s.chimney_at(5.5, -3.0, s.h + .8, s.h + s.rise + 1.0, (1.1, 1.0), 2); s.shadow_walls(); return s

def forge(fine=True):
    s = Hall("forge", 12, 14, 2, 1, fine, style="brace", roof="clay", paint="#3a3f3a", chimney="rubble", hood=False); s.body(1, "rubble"); s.tiles(.10); s.bargeboards(.10); s.gutters(); s.chimney_at(-.68, -s.z + .4, 1.0, s.h + s.rise + 1.8, (2.3, 1.3), 1); m = s.m
    if fine:
        for i, (n, x, zz, r) in enumerate((("firewood", -4.4, .62, 0), ("wheel", 3.3, .46, .1))): s.m.add(getattr(P, n)(i + 3), (x, .02, s.z + zz), rot_x(-.16) if n == "wheel" else rot_y(r))
    s.shadow_walls(); return s

def shed(w, d, fine=True):
    s = Hall("shed", w, d, 1, 1, fine, style="plain", roof="shingle", paint="#5b4a35", chimney=None, hood=False, shutters=False, plaster="boards", gable="boards"); s.body(0, "rubble"); s.tiles(.12); s.bargeboards(.12); s.shadow_walls(); return s

def hut(w, d, fine=True):
    s = Hall("hut", w, d, int(w) % 4, 1, fine, style="brace", roof="thatch", paint="#6b5a35", chimney=None, hood=False, shutters=False, plaster="boards", gable="boards", over=.8, beam_v=1.05); s.body(0, "rock"); s.thatch(.42)
    if fine:                                                                                               # tusks and hides at the door
        for e in (-1, 1): s.m.tube([(e * 1.5, 2.3, s.z + .3), (e * 1.75, 2.9, s.z + .75), (e * 1.45, 3.6, s.z + .9), (e * .9, 4.0, s.z + .8)], [.10, .085, .055, .012], 8, "smooth", dye("#d9cba8"), grime=.2)
    s.shadow_walls(); return s

def lodge(fine=True):
    s = Hall("lodge", 26, 13, 1, 1, fine, style="brace", roof="thatch", paint="#6b5a35", chimney="rubble", hood=False, shutters=False, plaster="boards", gable="boards", over=1.0, beam_v=1.05); s.body(0, "rock"); s.thatch(.5); s.chimney_at(-.68, -s.z + .6, s.h, s.h + s.rise + 1.6, (1.6, 1.2), 1)
    if fine:
        for e in (-1, 1):
            s.m.tube([(e * 1.7, 2.2, s.z + .3), (e * 2.4, 3.2, s.z + 1.0), (e * 2.1, 4.5, s.z + 1.25), (e * 1.0, 5.3, s.z + 1.1)], [.17, .15, .10, .015], 10, "smooth", dye("#d9cba8"), grime=.2)
            for x in (5, 9.5): s.m.add(P.banner(int(x) + e, 1.1, 2.0, "#7a3b22", None, torn=True), (e * x, 3.3, s.z + .35))
    s.shadow_walls(); return s


ONES = {"pub_20x16": pub, "manor_40x22": manor, "tower_9x12": lambda f: tower(9, 12, f), "tower_8x10": lambda f: tower(8, 10, f), "chapel_16x22": chapel, "guild_18x14": guild, "town_22x14": town, "barracks_16x12": barracks, "forge_12x14": forge,
        "shed_13x8": lambda f: shed(13, 8, f), "shed_11x7": lambda f: shed(11, 7, f), "hut_10x9": lambda f: hut(10, 9, f), "hut_11x9": lambda f: hut(11, 9, f), "hut_12x9": lambda f: hut(12, 9, f), "hut_13x10": lambda f: hut(13, 10, f), "lodge_26x13": lodge}
SEED = {"manor": 2, "pub": 2, "guild": 0, "chapel": 2, "town": 0, "barracks": 1, "forge": 0, "lodge": 1}

if __name__ == "__main__":
    want = sys.argv[1].split(",") if len(sys.argv) > 1 else [k + e for k in ONES for e in ("", "_in")]
    for k in want:
        base = k[:-3] if k.endswith("_in") else k; kind = base.split("_")[0]; w, d = map(float, base.split("_")[1].split("x"))
        if k.endswith("_in"):
            fl = 3 if kind == "tower" else 1 if kind in ("hut", "lodge", "shed", "forge") else 2; s = Hall(kind, w, d, 1, fl, fine=False); inside(k, s, kind, SEED.get(kind, int(w) % 4), fl, 110 if kind in ("pub", "manor") else 96)
        else: finish(base, ONES[base])
