"""The grounds round the viscount's court at Lacona.

    /opt/bpyenv/bin/python asset-src/realism/court.py [name ...]     writes $ESTATE_RAW/<name>.raw
"""
from props import *
import props as P_

IVORY, WINE = "#eee6d6", "#6d1f2c"
MARBLE = lambda m, v=1.0: np.clip(dye(IVORY, "smooth", .80 * v * m.rng.uniform(.93, 1.06)), 0, 1)
GILT = dye(GOLD, "brass")

def slab_(m, at, size, v=1.0, bevel=.02, grime=.1): KitMesh.box(m, at, size, "smooth", MARBLE(m, v), None, bevel, None, .003, 2, grime)

def baluster(m, x, y0, h, z=0.0, segs=9):
    m.lathe([(.055, 0), (.055, .04), (.030, .07), (.034, .10), (.062, h * .34), (.050, h * .52), (.026, h * .74), (.030, h * .82), (.046, h * .90), (.046, h)], segs, "smooth", MARBLE(m), (x, y0, z), hard=40)

def rail(seed=0, L=2.4):
    """A length of balustrade along x with a pier at its left end."""
    m = Mesh(seed + 3001); slab_(m, (.0, .09, 0), (L, .18, .34), .85, .02, .5); slab_(m, (.0, .82, 0), (L, .12, .30), 1.05, .03)
    [baluster(m, -L / 2 + .42 + i * (L - .54) / 7, .18, .58) for i in range(8)]
    slab_(m, (-L / 2, .47, 0), (.36, .94, .38), 1.0, .02, .3); slab_(m, (-L / 2, .97, 0), (.46, .09, .48), 1.05, .03); m.add(ball(seed, .13), (-L / 2, 1.02, 0)); return m

def ball(seed=0, r=.13):
    m = Mesh(seed + 3003); a = np.linspace(-1.2, pi / 2, 8); m.lathe([(r * .55, 0), (r * .62, .02), (r * .36, .045)] + [(max(r * math.cos(e), .0002), .05 + r + r * math.sin(e)) for e in a], 12, "smooth", MARBLE(m), hard=60); return m

def urn(seed=0, bloom=True):
    m = Mesh(seed + 3005); slab_(m, (0, .24, 0), (.46, .48, .46), 1.0, .02, .4); slab_(m, (0, .51, 0), (.56, .07, .56), 1.05, .02)
    m.lathe([(.17, 0), (.18, .03), (.08, .09), (.07, .15), (.16, .24), (.25, .38), (.27, .50), (.24, .54), (.30, .58), (.30, .61), (.25, .60), (.24, .56), (.0002, .55)], 18, "smooth", MARBLE(m), (0, .545, 0)); m.lathe([(.262, 0), (.272, .012), (.262, .024)], 18, "brass", GILT, (0, 1.0, 0))
    if bloom: plants(m, (0, 1.09, 0), .17, .17, 40, seed + 3, BLOOMS[(seed + 2) % 5], .34)
    return m

def gate(seed=0):
    """Two piers 5.2 m apart, their iron leaves standing open inwards (-Z)."""
    m = Mesh(seed + 3011)
    for s in (-1, 1):
        x = s * 2.95; slab_(m, (x, .16, 0), (1.06, .32, 1.06), .85, .03, .5); slab_(m, (x, 1.62, 0), (.84, 2.60, .84), 1.0, .025, .25); slab_(m, (x, 2.98, 0), (1.06, .14, 1.06), 1.05, .03); slab_(m, (x, 3.10, 0), (.92, .12, .92), 1.0, .02)
        for q in range(4):
            with m.push((x, 0, 0), rot_y(q * pi / 2)): m.box((0, 1.62, .425), (.56, 2.16, .012), "paint", dye(WINE, "paint"), None, .003); [m.box((e * .285, 1.62, .43), (.022, 2.2, .018), "brass", GILT, None, .004, "y") for e in (-1, 1)]; [m.box((0, 1.62 + e * 1.09, .43), (.59, .022, .018), "brass", GILT, None, .004, "x") for e in (-1, 1)]; (_shield(m, (0, 2.05, .44)) if q in (0, 2) else None)
        m.add(urn(seed + s, True), (x, 2.66, 0), None, 1.0) if False else m.add(ball(seed, .30), (x, 3.15, 0))
        with m.push((s * 2.50, 0, -.10), rot_y(s * 1.32)):                  # a leaf 2.3 wide, folded back
            w = 2.3; f = -s
            for y in (.18, 1.05, 2.05): m.box((f * w / 2, y, 0), (w, .045, .03), "iron", tn(.45), None, .006, "x")
            for i in range(12): xx = f * (.04 + i * (w - .06) / 11); top = 2.35 + .35 * math.sin(pi * i / 11 * .5 + .2); m.tube([(xx, .08, 0), (xx, top, 0)], .011, 5, "iron", tn(.45)); m.lathe([(.0002, 0), (.022, .03), (.0002, .11)], 6, "brass", GILT, (xx, top, 0))
            for i in range(5): a = np.linspace(0, tau, 13); cx = f * (.35 + i * .40); m.tube(np.stack([cx + np.cos(a) * .15, 1.55 + np.sin(a) * .15, 0 * a], 1), .008, 4, "iron", tn(.45), caps=False)
    return m

def _shield(m, at, r=.17):
    m.panel([(0, -r * 1.3), (r * .7, -r * .8), (r, 0), (r, r), (-r, r), (-r, 0), (-r * .7, -r * .8)], .02, "brass", GILT, at); m.panel([(0, -r * .8), (r * .5, 0), (0, r * .7), (-r * .5, 0)], .02, "paint", dye(WINE, "paint"), np.array(at) + [0, 0, .008])

def _arms(r=.30):
    """Lacona's own device: a gilt sheaf of three blades in a ring."""
    m = Mesh(3069); a = np.linspace(0, tau, 25); m.tube(np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a], 1), .022, 6, "brass", GILT, caps=False)
    for e in (-.62, 0, .62): m.panel([(-.045, -.24), (.045, -.24), (.075, .06), (0, .27), (-.075, .06)], .016, "brass", GILT, (math.sin(e) * .06, 0, 0), rot_z(-e))
    m.box((0, -.10, .012), (.22, .05, .02), "brass", GILT, None, .008); return m

def fountain(seed=0):
    m = Mesh(seed + 3021); w = dye("#4f7f88"); R = 1.9
    m.lathe([(R + .34, 0), (R + .34, .10), (R + .16, .13), (R + .16, .44), (R + .26, .48), (R + .26, .56), (R - .06, .56), (R - .06, .48), (R, .44), (R, .16), (.0002, .16)], 36, "smooth", MARBLE(m), hard=30, grime=.25); disc(m, .44, R + .01, "smooth", w, 36)
    m.lathe([(.44, .16), (.44, .52), (.24, .62), (.18, .90), (.22, 1.10), (.30, 1.14)], 20, "smooth", MARBLE(m)); m.lathe([(.28, 0), (.62, .10), (.92, .24), (.98, .30), (.90, .30), (.60, .19), (.0002, .17)], 30, "smooth", MARBLE(m), (0, 1.10, 0)); disc(m, 1.375, .88, "smooth", w * 1.1, 30)
    m.lathe([(.15, 0), (.10, .10), (.09, .34), (.16, .40), (.36, .50), (.40, .54), (.34, .54), (.0002, .46)], 20, "smooth", MARBLE(m), (0, 1.30, 0)); m.lathe([(.06, 0), (.10, .06), (.05, .16), (.09, .24), (.0002, .36)], 12, "brass", GILT, (0, 1.76, 0))
    pale = dye("#dfeef0")
    for i in range(14):                                       # water over the lips
        a = i * tau / 14; d = np.array([math.cos(a), 0, math.sin(a)])
        for r0, y0, y1, out in ((.97, 1.39, .45, .16), (.39, 1.83, 1.38, .10)): t = np.linspace(0, 1, 6); m.tube(d[None] * (r0 + out * t ** .6)[:, None] + UP[None] * (y0 - (y0 - y1) * t ** 1.8)[:, None], [.006, .010, .009, .008, .007, .010], 4, "smooth", pale, caps=False)
    return m

LEAF_ = ("#3f5f2c", "#4c6e34", "#37562a", "#587a3c")
def greenery(m, box_, at, n, size=.095, dark=.34):
    """A clipped block of box: a dark core and its leaves, standing every way."""
    at = np.asarray(at, float); s = np.asarray(box_, float); r = m.rng; m.slab(at, s * .93, "smooth", dye(LEAF_[2], v=dark))
    area = np.array([s[1] * s[2], s[0] * s[2] * 1.2, s[0] * s[1]]); area = area / area.sum() * .5
    for i in range(n):
        ax = r.choice(3, p=area / area.sum()); sg = 1 if ax == 1 or r.random() < .5 else -1; p = (r.random(3) - .5) * s; p[ax] = sg * s[ax] / 2 * r.uniform(.93, 1.05); nn = np.zeros(3); nn[ax] = sg; way = unit(nn * .8 + r.normal(0, .6, 3)); side = unit(np.cross(way, r.normal(0, 1, 3))) * size * r.uniform(.35, .55); tip = way * size * r.uniform(.8, 1.4); q = at + p; m.flat([q, q + tip * .5 + side, q + tip, q + tip * .5 - side], unit(nn + way * .4), "smooth", dye(LEAF_[i % 4], v=r.uniform(.65, 1.2)))

def hedge(seed=0): m = Mesh(seed + 3031); greenery(m, (2.4, .78, .52), (0, .40, 0), 1100, .12, .32); return m
def cone(seed=0):
    """A clipped cone of box in a marble tub."""
    m = Mesh(seed + 3033); slab_(m, (0, .22, 0), (.62, .44, .62), 1.0, .02, .3); slab_(m, (0, .46, 0), (.70, .07, .70), 1.05, .02); r = m.rng; H, R = 1.5, .36; m.lathe([(R * .9, 0), (.0002, H * .95)], 9, "smooth", dye(LEAF_[2], v=.5), (0, .48, 0))
    for i in range(620): t = 1 - math.sqrt(r.random()); a = r.uniform(0, tau); d = np.array([math.cos(a), .25, math.sin(a)]); q = np.array([0, .48 + H * t, 0]) + d * [1, 0, 1] * R * (1 - t) * r.uniform(.92, 1.06); way = unit(d + r.normal(0, .5, 3)); side = unit(np.cross(way, r.normal(0, 1, 3))) * .032; m.flat([q, q + way * .04 + side, q + way * .09, q + way * .04 - side], unit(d + way * .4), "smooth", dye(LEAF_[i % 4], v=r.uniform(.65, 1.2)))
    return m

def bed(seed=0):
    """A parterre 3 by 3 with its inner corner (towards +X +Z) cut away for the fountain."""
    m = Mesh(seed + 3041); m.slab((0, .05, 0), (2.7, .10, 2.7), "soil", tn(1.1), open=("-y",))
    for s in (-1, 1): greenery(m, (3.0, .30, .22), (0, .16, s * 1.42), 420, .085); greenery(m, (.22, .30, 2.7), (s * 1.42, .16, 0), 380, .085)
    greenery(m, (.9, .34, .20), (0, .18, 0), 130, .085); greenery(m, (.20, .34, .9), (0, .18, 0), 130, .085)
    for i, (x, z) in enumerate(((-.72, -.72), (.72, -.72), (-.72, .72), (.72, .72))): plants(m, (x, .09, z), .52, .52, 46, seed + i * 7, BLOOMS[(seed + i) % 5], .30)
    m.add(cone(seed), (0, 0, 0), None, .62); return m

def tent(seed=0, w=3.2, h=2.1, colour=WINE):
    """A striped pavilion, its front (+Z) tied open on a table with wine."""
    m = Mesh(seed + 3051); n = 8; cs = (dye(colour, "linen"), dye(CREAM, "linen")); top = h + 1.35
    for q in range(4):
        with m.push((0, 0, 0), rot_y(q * pi / 2)):
            for i in range(n):
                x0, x1 = -w / 2 + w / n * i, -w / 2 + w / n * (i + 1); xm = (x0 + x1) / 2; c = cs[i % 2]
                if q != 0: m.cloth(np.array([[[x, h - (h - .02) * t, w / 2 + (.05 * math.sin(pi * t * .5) + .02 * math.sin(x * 9 + t * 4))] for t in np.linspace(0, 1, 5)] for x in (x0, xm, x1)]), .004, "linen", c, grime=.15)
                m.cloth(np.array([[[x * (1 - t) , h + (top - h) * t ** 1.18 - .05 * math.sin(pi * t), w / 2 * (1 - t) + .06 * (1 - t)] for t in np.linspace(0, .97, 6)] for x in (x0, xm, x1)]), .004, "linen", c, grime=.08)
                m.cloth(np.array([[[x, h - y, w / 2 + .09 + .01 * math.sin(x * 11)] for y in (0, .14 + (.09 if k == 1 else 0))] for k, x in enumerate((x0, xm, x1))]), .004, "linen", cs[(i + 1) % 2])
    for s in (-1, 1):
        for e in (-1, 1): m.tube([(s * w / 2, 0, e * w / 2), (s * w / 2, h + .02, e * w / 2)], .035, 7, "oak", vary(m, 1.2)); rope(m, [(s * w / 2, h, e * w / 2), (s * (w / 2 + .9), .02, e * (w / 2 + .9))], .007); m.beam((s * (w / 2 + .9), 0, e * (w / 2 + .9)), (s * (w / 2 + .95), .22, e * (w / 2 + .95)), .04, .04, tint=vary(m, .9))
        P = np.array([[[s * (w / 2 - .10 - .20 * abs(math.sin(t * pi)) * j / 3 - .06 * j), h * (1 - t), w / 2 + .03 * math.sin(j * 2 + t * 3)] for j in range(4)] for t in np.linspace(0, .98, 9)]); m.cloth(P, .004, "linen", cs[0])
    m.tube([(0, 0, 0), (0, top + .10, 0)], .04, 8, "oak", vary(m, 1.2)); m.lathe([(.0002, 0), (.07, .05), (.05, .11), (.015, .15), (.0002, .30)], 10, "brass", GILT, (0, top + .08, 0))
    y = .80; m.add(table(seed, 1.7, .8, .80), (-.1, 0, -.75)); [m.add(bottle(seed + i), (-.6 + i * .16, y, -.8)) for i in range(4)]; [m.add(P_.goblet(seed + i) if hasattr(P_, "goblet") else mug(seed + i, "pewter"), (.15 + i * .15, y, -.65)) for i in range(3)]; m.add(ham(seed), (.52, y + .02, -.85)); m.add(chest(seed, .9, .5, .5), (1.05, 0, .4), rot_y(-pi / 2)); return m

def coach(seed=0):
    """The viscount's coach, wine red with gilding, its shafts on the ground towards +Z."""
    m = Mesh(seed + 3061); p = dye(WINE, "paint"); w = .74
    for z, r in ((-1.05, .62), (1.15, .46)):
        for s in (-1, 1): m.add(wheel(seed, r, 12, .06), (s * .82, r, z)); m.lathe([(.0002, -.05), (.07, -.05), (.07, .05), (.0002, .07)], 10, "brass", GILT, (s * .88, r, z), rot_z(-s * pi / 2))
        m.tube([(-.82, r, z), (.82, r, z)], .035, 7, "iron", tn(.6))
    for s in (-1, 1): m.tube([(s * .45, .62, -1.35), (s * .45, .56, 0), (s * .45, .62, 1.35)], .04, 6, "oak", p)
    O = [(-.98, .74), (-.62, .60), (.62, .60), (.98, .74), (1.10, 1.25), (1.12, 2.05), (-1.12, 2.05), (-1.10, 1.25)]       # the body seen from the side, along z
    for s in (-1, 1):
        m.panel([(z, y) for z, y in O], .05, "paint", p, (s * w, 0, 0), rot_y(pi / 2 if s > 0 else -pi / 2) if s > 0 else rot_y(-pi / 2)); X = s * (w + .032)
        for z, ww in ((-.70, .50), (0, .56), (.70, .50)): m.box((X, 1.66, z), (.012, .52, ww), "smooth", dye("#1d2a30"), None, .003); [m.box((X + s * .004, 1.66 + e * .28, z), (.016, .03, ww + .05), "brass", GILT, None, .004) for e in (-1, 1)]; [m.box((X + s * .004, 1.66, z + e * (ww / 2 + .01)), (.016, .56, .03), "brass", GILT, None, .004) for e in (-1, 1)]
        m.box((X, 1.20, 0), (.014, .035, 2.1), "brass", GILT, None, .004); m.box((X, 1.98, 0), (.014, .035, 2.2), "brass", GILT, None, .004); m.box((X, 1.10, .26), (.03, .03, .10), "brass", GILT, None, .006); m.box((s * (w + .12), .46, 0), (.22, .03, .40), "iron", tn(.6), None, .006)
        with m.push((s * (w + .034), .96, 0), rot_y(s * pi / 2)): _shield(m, (0, 0, 0), .13)
        m.add(lantern(seed, True, .28, False), (s * (w + .12), 1.62, 1.12))
    for z, t in ((-1.11, -.0), (1.11, .0)): m.box((0, 1.65, z), (1.46, .82, .04), "paint", p, None, .006); m.box((0, 1.0, z * .97), (1.46, .56, .04), "paint", p, rot_x(-.18 if z > 0 else .18), .006)
    U = np.linspace(-1, 1, 9); V = np.linspace(-1, 1, 5); m.grid(np.array([[[u * .86, 2.06 + .20 * (1 - u ** 2) * (1 - .3 * v ** 2), v * 1.26] for v in V] for u in U]), np.array([[[u, v * 1.2] for v in V] for u in U]), "leather", dye("#1c1614", "leather"), flip=True); m.box((0, 2.05, 0), (1.70, .05, 2.5), "paint", p * .8, None, .012); [m.lathe([(.0002, 0), (.05, .03), (.04, .09), (.0002, .15)], 9, "brass", GILT, (x, 2.10, z)) for x in (-.76, .76) for z in (-1.15, 1.15)]
    m.box((0, 1.30, 1.52), (1.05, .10, .46), "leather", dye("#5a2a20", "leather"), None, .03); m.box((0, 1.02, 1.50), (.95, .46, .40), "paint", p * .8, None, .01); m.box((0, .84, 1.86), (1.0, .03, .42), "oak", vary(m, 1.0), rot_x(-.45), .006)
    for s in (-1, 1): m.tube([(s * .40, .50, 1.35), (s * .44, .42, 2.4), (s * .40, .10, 3.6)], [.035, .032, .025], 7, "oak", p)
    m.box((0, .86, -1.42), (1.15, .42, .46), "leather", dye("#4a3020", "leather"), None, .03); [m.box((x, .86, -1.42), (.05, .44, .48), "brass", GILT * .8, None, .006) for x in (-.35, .35)]; return m

def standard(seed=0):
    m = Mesh(seed + 3071); m.lathe([(.20, 0), (.20, .06), (.09, .12), (.06, .22)], 14, "smooth", MARBLE(m)); m.tube([(0, .1, 0), (0, 5.2, 0)], [.045, .030], 8, "oak", dye("#e6dcc4", "oak") if "oak" in NEUTRAL else vary(m, 2.2)); m.lathe([(.0002, 0), (.07, .06), (.05, .12), (.0002, .28)], 10, "brass", GILT, (0, 5.18, 0)); m.tube([(-.62, 5.0, .06), (.62, 5.0, .06)], .018, 6, "brass", GILT); m.add(P_.banner(seed, 1.1, 2.7, WINE, None, pole=False), (0, 4.98, .06)); [m.add(_arms(), (0, 3.95, .06 + s * .055), np.diag([1, 1, 1.0]) if s > 0 else rot_y(pi)) for s in (1, -1)]; return m

def paving(seed=0, L=12.0, W=8.0):
    """Pale flags with a darker edge, flush with the turf."""
    m = Mesh(seed + 3081); z = -W / 2; row = 0
    while z < W / 2 - .05:
        d = min(m.rng.uniform(.55, .80), W / 2 - z); x = -L / 2
        while x < L / 2 - .05:
            w = min(m.rng.uniform(.6, 1.15), L / 2 - x); edge = row == 0 or z + d > W / 2 - .1 or x == -L / 2 or x + w > L / 2 - .1
            m.slab((x + w / 2, .015 + m.rng.uniform(-.004, .004), z + d / 2), (w - .014, .05, d - .014), "cut", vary(m, .8 if edge else 1.45, .16), open=("-y",)); x += w
        z += d; row += 1
    return m

EXPORT = {k: (globals()[f], dict(k_=q, **o)) for k, (f, q, o) in {
    "lac_rail": ("rail", .7, {}), "lac_gate": ("gate", .8, {}), "lac_urn": ("urn", .8, {}), "lac_fountain": ("fountain", 1, {}), "lac_hedge": ("hedge", 1, {}), "lac_cone": ("cone", 1, {}), "lac_bed": ("bed", 1, {}), "lac_bed_2": ("bed", 1, dict(seed=2)),
    "lac_tent": ("tent", .7, {}), "lac_coach": ("coach", .8, {}), "lac_standard": ("standard", .8, {}), "lac_paving": ("paving", 1, {}), "lac_path": ("paving", 1, dict(seed=3, L=10.0, W=3.0))}.items()}
P_.EXPORT = EXPORT; P_.INDOOR = []

if __name__ == "__main__":
    from multiprocessing import Pool
    def one(id_):
        m = make(id_); p = m.arrays()[0]; lo, hi = p.min(0), p.max(0); n = m.save(id_, rays=96, lod=m.count() > 500 and id_ not in ("lac_paving", "lac_path"), ground=0); return f"{id_:14s} {n:6d} tris   {hi[0] - lo[0]:.2f} x {hi[1] - lo[1]:.2f} x {hi[2] - lo[2]:.2f}"
    with Pool(4) as P: [print(s, flush=True) for s in P.imap_unordered(one, sys.argv[1:] or EXPORT)]
