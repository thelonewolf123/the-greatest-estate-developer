"""What a shop puts out by its door, and the small sellers of Market Street.

    /opt/bpyenv/bin/python asset-src/realism/market.py [name ...]     writes $ESTATE_RAW/<name>.raw

"show_*": goods along a shop front. The wall is at z=0, the street at +Z, they reach z=.95 and are 2.5 wide.
The rest stand free, front towards +Z.
"""
from props import *
import props as P_

CLOTHS = [BLUE, RED, "#6f7a48", "#a9743a", "#6b4560", CREAM, "#4b6a6e", UNDYED]
TIN = "#b9bdbd"

def slate(m, at, w=.34, h=.46, rot=None, lines=4, words=True):
    """A framed slate with prices chalked on it, facing +Z, its middle at `at`."""
    with m.push(at, rot):
        m.box((0, 0, 0), (w, h, .016), "smooth", dye("#23282a"), None, .003)
        for s in (-1, 1): m.box((s * w / 2, 0, .002), (.026, h + .03, .026), "oak", vary(m, 1.3), None, .005, "y"); m.box((0, s * h / 2, .002), (w + .03, .026, .026), "oak", vary(m, 1.3), None, .005, "x")
        c = dye("#cfd0c4")
        for i in range(lines):
            y = h * .34 - i * h * .68 / max(lines - 1, 1); x = -w * .38
            while x < w * .12: q = m.rng.uniform(.02, .05); m.flat([(x, y, .0095), (x + q, y + m.rng.uniform(-.004, .004), .0095), (x + q, y + .010, .0095), (x, y + .008, .0095)], (0, 0, 1), "smooth", c); x += q + .012
            for k in range(1 + i % 3): m.flat([(w * .24 + k * .022, y - .008, .0095), (w * .24 + k * .022 + .006, y - .008, .0095), (w * .24 + k * .022 + .010, y + .020, .0095), (w * .24 + k * .022 + .004, y + .020, .0095)], (0, 0, 1), "smooth", c)

def steps_(m, w, tiers, z0=.10, depth=.27, y0=.42, rise=.24, v=1.1):
    """A stepped rack: [(y, z)] of its shelves, lowest in front."""
    out = []
    for i in range(tiers):
        y, z = y0 + i * rise, z0 + depth * (tiers - i - .5); out.append((y, z)); m.box((0, y - .014, z), (w, .028, depth - .01), "oak", vary(m, v), None, .007, "x", .004, 3); m.box((0, y + .02, z + depth / 2 - .012), (w, .045, .018), "oak", vary(m, v * .9), None, .005, "x")
    top = y0 + (tiers - 1) * rise
    for s in (-1, 1):
        x = s * (w / 2 - .04); m.beam((x, 0, z0 + .03), (x, top, z0 + .03), .055, .055, tint=vary(m, v * .85), grime=.3); m.beam((x, 0, z0 + depth * tiers - .04), (x, y0, z0 + depth * tiers - .04), .055, .055, tint=vary(m, v * .85), grime=.3); m.beam((x, y0 - .06, z0 + depth * tiers - .06), (x, top - .06, z0 + .05), .045, .05, tint=vary(m, v * .85))
    return out

def counter(m, L=2.3, d=.62, h=.80, z=.50, cloth=None, v=1.0):
    """A plank counter on two trestles, with a cloth hanging over its front."""
    for i in range(3): m.box((0, h - .018, z - d / 2 + d / 3 * (i + .5)), (L, .034, d / 3 - .006), "oak", vary(m, v * 1.15), None, .007, "x", .004, 3)
    for s in (-1, 1):
        for e in (-1, 1): m.beam((s * L * .38, 0, z + e * d * .42), (s * L * .38, h - .03, z + e * d * .16), .05, .055, tint=vary(m, v * .85), grime=.35)
        m.beam((s * L * .38, .30, z - d * .30), (s * L * .38, .30, z + d * .30), .04, .05, tint=vary(m, v * .85))
    if cloth:
        n = 31; U = np.linspace(-L / 2 - .02, L / 2 + .02, n); rows = [(z - d * .30, h + .004), (z + d * .30, h + .004), (z + d / 2 + .012, h - .004), (z + d / 2 + .030, h - .10), (z + d / 2 + .045, h - .26), (z + d / 2 + .050, h - .42)]
        P = np.array([[[u, y - (.012 * math.sin(u * 9 + seed_(m)) if j == 5 else 0), zz + (.022 * math.sin(u * 11) + .012 * math.sin(u * 23 + 1)) * max(0, j - 2) / 2] for j, (zz, y) in enumerate(rows)] for u in U]); m.cloth(P, .003, "linen", dye(cloth, "linen"), grime=.12)
    return h + .006

def seed_(m): return float(m.rng.uniform(0, 6))

def heap_on(m, what, at, w, d, y0=0.0, y1=.09): 
    with m.push(at): P_._tray(m, what, w, d, y0, y1)

def rail_of(m, y, z, w, things, step=None):
    """A pole on iron hooks with things hanging from it."""
    m.tube([(-w / 2, y, z), (0, y - .008, z), (w / 2, y, z)], .017, 7, "oak", vary(m, .9)); n = len(things)
    for s in (-1, 0, 1): m.tube([(s * w * .42, y, z), (s * w * .42, y + .10, z - .02), (s * w * .42, y + .13, z - .10)], .006, 4, "iron", tn(.6), caps=False)
    for i, t in enumerate(things): m.add(t, (-w / 2 + w / n * (i + .5), y - .015, z), rot_y(m.rng.uniform(-.4, .4)))

def pretzel(m, at, r=.07, rot=None):
    R = np.eye(3) if rot is None else rot; at = np.asarray(at, float)
    K = [(.10, .55), (-.30, .10), (-.62, -.38), (-.95, .02), (-.86, .62), (-.40, .92), (0, .66), (.40, .92), (.86, .62), (.95, .02), (.62, -.38), (.30, .10), (-.10, .55)]
    m.tube([at + R @ np.array([x * r, (y - .3) * r, .012 if i < 3 else 0]) for i, (x, y) in enumerate(K)], [.008] + [.013] * 11 + [.008], 6, "crust", vary(m, 1.0), caps=True)


# --- shop fronts -----------------------------------------------------------------------------------------------------
def show_baker_a(seed=0):
    m = Mesh(seed + 2001); T = steps_(m, 2.3, 3)
    for k, (y, z) in enumerate(T):
        if k == 1:
            for i in range(4): m.add(basket(seed + i, .20, .13, "bread", False, 1.2), (-.86 + i * .57, y, z), rot_y(.1 * i))
        else: heap_on(m, "bread", (0, y + .012, z), 2.16, .24)
    slate(m, (.92, .30, .93), .36, .44, rot_x(-.10), 4); m.add(sack(seed, .55, .22, "open", "grain", CREAM), (-1.02, 0, .80)); return m

def show_baker_b(seed=0):
    m = Mesh(seed + 2011); y = counter(m, 2.3, .62, .80, .48, CREAM)
    for i in range(6): m.add(pie(seed + i, .105), (-.98 + (i % 3) * .24, y, .34 + (i // 3) * .25), rot_y(i))
    heap_on(m, "bread", (.02, y, .50), .62, .46, 0, .16); m.add(basket(seed + 3, .21, .17, "eggs", True), (.60, y, .46), rot_y(.4)); m.add(crock(seed, .10, .20), (.96, y, .36)); m.add(cheese(seed, True, .12, .08), (.92, y, .60), rot_y(2))
    for s in (-1, 1): m.beam((s * 1.10, .8, .22), (s * 1.10, 1.52, .22), .045, .045, tint=vary(m, .9))
    m.tube([(-1.16, 1.50, .22), (1.16, 1.50, .22)], .016, 6, "oak", vary(m, .9)); [pretzel(m, (-.95 + i * .27, 1.41, .245), .075, rot_z(m.rng.uniform(-.2, .2))) for i in range(8)]; m.add(sack(seed + 2, .6, .23, "tied", colour=CREAM), (-.55, 0, .52)); m.add(sack(seed + 4, .56, .22, "slumped", colour=CREAM), (.30, 0, .55), rot_y(1)); return m

def crock(seed=0, r=.13, h=.26, colour="#8b7a5a"):
    m = Mesh(seed + 2015); t = dye(colour, "clay", 1.0); m.lathe([(.0002, 0), (r * .82, 0), (r, h * .25), (r, h * .74), (r * .72, h * .92), (r * .78, h), (r * .62, h), (r * .60, h * .93)], 16, "clay", t, hard=30); disc(m, h * .94, r * .62, "linen", dye(CREAM, "linen"), 12); return m

def show_potter_a(seed=0):
    m = Mesh(seed + 2021); T = steps_(m, 2.3, 3); G = [None, "#5f7a68", "#8a5a34", "#46606e", None, "#a88a4a"]
    for k, (y, z) in enumerate(T):
        x = -1.06; i = 0
        while x < 1.04:
            g = G[(i * 2 + k) % 6]
            with coarse(.8): q, r = [(jug(seed + i + k, .19 + .05 * (i % 2), g), .085), (pot(seed + i, .095, .16, i % 2 == 0, g), .10), (bowl(seed + i, "clay", None, .105), .115), (mug(seed + i, "clay", False), .06), (crock(seed + i, .085, .17, g or "#9a6a44"), .09)][(i * 3 + k) % 5]
            x += r; m.add(q, (x, y, z + m.rng.uniform(-.03, .03)), rot_y(m.rng.uniform(0, 6)))
            if (i * 3 + k) % 5 == 2: [m.add(q, (x, y + .035 * (j + 1), z), rot_y(j)) for j in range(2)]
            x += r + m.rng.uniform(.012, .04); i += 1
    return m

def show_potter_b(seed=0):
    m = Mesh(seed + 2031); big = [(-.95, .36, .27, .62, None), (-.36, .30, .23, .50, "#5f7a68"), (.18, .34, .25, .70, "#8a5a34"), (.72, .30, .22, .46, None), (-.66, .74, .17, .34, "#46606e"), (-.10, .72, .19, .30, None), (.46, .72, .16, .36, "#a88a4a")]
    for i, (x, z, r, h, g) in enumerate(big): m.add(crock(seed + i, r * .8, h, g or "#a06a48") if i % 2 else pot(seed + i, r * .8, h, i == 2, g), (x, 0, z), rot_y(i * 1.7))
    c = crate(seed, .60, .30, .42, True); m.add(c, (1.04, 0, .62), rot_y(.15)); m.stone((1.04, .24, .62), (.52, .14, .34), "straw", tn(1.0), None, 2); [m.add(plate(seed + i, "clay", .13) if False else bowl(seed + i, "clay", None, .10), (.90 + i * .13, .29, .60 + .05 * (i % 2)), rot_z(1.1) @ rot_y(i)) for i in range(3)]
    slate(m, (-1.12, .22, .90), .30, .40, rot_x(-.12) @ rot_y(.2), 3); return m

def show_cloth_a(seed=0):
    m = Mesh(seed + 2041)
    for s in (-1, 1): m.beam((s * 1.16, 0, .34), (s * 1.16, 1.92, .30), .06, .06, tint=vary(m, .9), grime=.3); m.beam((s * 1.16, .05, .10), (s * 1.16, .05, .70), .06, .06, tint=vary(m, .85))
    m.tube([(-1.24, 1.90, .30), (1.24, 1.90, .30)], .022, 7, "oak", vary(m, .9))
    for i in range(5): m.add(curtain(seed + i, .46, 1.42 - .16 * (i % 2), CLOTHS[(i * 3 + 1) % 8], folds=4), (-.94 + i * .47, 1.90, .30))
    b = barrel(seed, .55, .24, True); m.add(b, (.92, 0, .70))
    for i in range(6): a = i * 1.05; x, z = .92 + math.cos(a) * .11, .70 + math.sin(a) * .11; m.tube([(x, .1, z), (x + math.cos(a) * .10, .98 + .10 * (i % 3), z + math.sin(a) * .10)], .052, 9, "linen", dye(CLOTHS[(i * 5 + 2) % 8], "linen"))
    m.add(basket(seed, .24, .24, None, False), (-.80, 0, .72)); [m.add(yarn(seed + i, CLOTHS[(i * 3) % 8], .068), (-.80 + math.cos(i * 2.4) * .11 * (i > 0), .19 + (i // 5) * .07, .72 + math.sin(i * 2.4) * .11 * (i > 0)), rot_y(i)) for i in range(8)]; return m

def show_cloth_b(seed=0):
    m = Mesh(seed + 2051); y = counter(m, 2.3, .62, .78, .48)
    for i in range(5):
        for j in range(2 + (i * 3 + seed) % 4): fold(m, (-.92 + i * .46, y + .029 + j * .062, .46), .40, .058, .52, CLOTHS[(i * 3 + j * 5 + seed) % 8])
    for i in range(3): m.tube([(-.95 + i * .20, .10 + (i == 1) * .0, .28), (-.95 + i * .20, .10, .78)], .085, 10, "linen", dye(CLOTHS[(i * 3 + 3) % 8], "linen"))
    m.add(chest(seed, .72, .34, .42, True), (.62, 0, .50)); x = 1.02
    m.lathe([(.05, 0), (.012, .02), (.012, .16), (.075, .20), (.080, .28), (.0002, .33)], 12, "oak", vary(m, 1.2), (x, y, .32)); m.lathe([(.19, 0), (.195, .012), (.09, .03), (.085, .11), (.0002, .13)], 16, "linen", dye("#5a4a34", "linen"), (x, y + .25, .32)); return m

def show_books_a(seed=0):
    m = Mesh(seed + 2061); y = counter(m, 2.3, .62, .80, .48, "#4b3a52")
    book_row(m, -1.08, .30, y, .30, .17, seed, .27, .95); book_row(m, -1.08, -.30, y, .60, .16, seed + 3, .20, .9)
    m.add(ledger(seed), (.02, y, .60), rot_y(.15)); 
    for i in range(5): book(m, (.62, y + .022 + i * .044, .36), .19 + .01 * (i % 3), .042, .26, dye(["#6d2f2a", "#2f4a5a", "#5b5a34", "#7a5a34", "#3d2f44"][i], "leather"), rot_y(m.rng.uniform(-.4, .4)))
    for i in range(6): m.add(scroll(seed + i, .30), (.94 + (i % 3) * .043 - (i // 3) * -.02, y + (i // 3) * .036, .52), rot_y(pi / 2 + m.rng.uniform(-.08, .08)))
    slate(m, (.98, .34, .84), .30, .40, rot_x(-.08), 4); return m

def show_books_b(seed=0):
    m = Mesh(seed + 2071)
    for s in (-1, 1): m.beam((s * 1.14, 0, .26), (s * 1.14, 1.78, .22), .05, .05, tint=vary(m, .9), grime=.3)
    for y in (1.72, 1.18):
        rope(m, [(x, y - .05 * (1 - (x / 1.14) ** 2), .24) for x in np.linspace(-1.14, 1.14, 9)], .004)
        for i in range(6):
            x = -.92 + i * .37; q = Mesh(seed + i + int(y * 10)); w, h = m.rng.uniform(.22, .29), m.rng.uniform(.30, .40); sheet(q, (0, 0, 0), w, h, 0, .02, dye(["#e6dabb", "#dccba2", "#e9e1cb"][i % 3]), 0)
            ink = dye(["#4a3a2a", "#7a3428", "#34506a"][(i + int(y)) % 3]); k = (i + int(y * 7)) % 3
            if k == 0: [q.flat([(-w * .36, .0036, z_), (w * .36, .0036, z_), (w * .36, .0036, z_ + .006), (-w * .36, .0036, z_ + .006)], (0, 1, 0), "smooth", ink) for z_ in np.linspace(-h * .36, h * .36, 9)]
            elif k == 1: q.flat([(math.cos(a) * w * .30, .0036, math.sin(a) * w * .30 - h * .06) for a in np.linspace(0, tau, 13)[:-1]], (0, 1, 0), "smooth", ink); q.flat([(math.cos(a) * w * .24, .0042, math.sin(a) * w * .24 - h * .06) for a in np.linspace(0, tau, 13)[:-1]], (0, 1, 0), "smooth", dye("#d9b45a"))
            else: [q.flat([(-w * .34 + j * w * .17, .0036, h * .28), (-w * .34 + j * w * .17 + w * .13, .0036, h * .28), (-w * .34 + j * w * .17 + w * .065, .0036, -h * (.1 + .22 * ((j * 3) % 4) / 3))], (0, 1, 0), "smooth", ink) for j in range(4)]
            m.add(q, (x, y - .05 - h / 2, .25), rot_z(m.rng.uniform(-.05, .05)) @ rot_x(pi / 2)); m.box((x, y - .055, .256), (.012, .05, .014), "oak", vary(m, 1.5), None, .002)
    m.add(chest(seed, .85, .44, .46, True, fill="empty") if False else crate(seed, .80, .34, .46, True), (-.60, 0, .62), rot_y(.05)); book_row(m, -.94, -.26, .14, .62, .30, seed + 9, .27, 1.0); m.add(stool(seed, .44, .17), (.40, 0, .62)); [book(m, (.40, .465 + i * .042, .62), .18, .040, .24, dye(["#7a5a34", "#2f4a5a", "#6d2f2a"][i], "leather"), rot_y(i * .5)) for i in range(3)]; m.add(boots(seed) if False else basket(seed, .19, .26, None, False), (.92, 0, .62)); [m.tube([(.92 + math.cos(i) * .05, .06, .62 + math.sin(i) * .05), (.92 + math.cos(i) * .14, .60 + .03 * (i % 3), .62 + math.sin(i) * .14)], .019, 7, "smooth", dye(PAPER)) for i in range(7)]; return m

def show_smith(seed=0):
    m = Mesh(seed + 2081); y = counter(m, 2.3, .62, .80, .48)
    for i in range(7): a = np.linspace(-pi * .28, pi * 1.28, 11); r = .058; m.tube(np.stack([-1.0 + i * .12 + np.cos(a) * r, y + .014 + .002 * i + 0 * a, .66 + np.sin(a) * r], 1), .010, 5, "iron", vary(m, 1.3))
    for i in range(4): m.add(P_.knife(seed + i, .22 + .03 * i), (-.95 + i * .16, y + .01, .36), rot_y(pi / 2 + m.rng.uniform(-.1, .1)))
    for i in range(3): m.add(hammer(seed + i, .30), (-.18 + i * .16, y + .03, .44), rot_y(m.rng.uniform(-.2, .2)))
    m.add(cauldron(seed, .16, "empty"), (.52, y + .05, .46)); m.add(cauldron(seed + 1, .12, "empty"), (.90, y + .04, .56)); [m.lathe([(.0002, 0), (.10, 0), (.125, .035), (.115, .035), (.095, .008), (.0002, .008)], 14, "iron", vary(m, .8), (.88, y + .012 * i, .30)) for i in range(3)]
    for s in (-1, 1): m.beam((s * 1.10, .8, .20), (s * 1.10, 1.70, .20), .05, .05, tint=vary(m, .9))
    m.box((0, 1.62, .20), (2.3, .09, .03), "oak", vary(m, 1.0), None, .008, "x", .004, 3)
    for i in range(9):
        x = -1.0 + i * .25; m.tube([(x, 1.62, .215), (x, 1.62, .25), (x, 1.65, .255)], .005, 4, "iron", tn(.7)); k = i % 4
        if k == 0: m.add(tongs(seed + i, .5), (x, 1.62, .25), rot_z(pi))
        elif k == 1: a = np.linspace(0, tau, 15); m.tube(np.stack([x + np.cos(a) * .09, 1.53 + np.sin(a) * .09, .25 + 0 * a], 1), .006, 5, "iron", vary(m, 1.1), caps=False)
        elif k == 2: chain(m, (x, 1.60, .25), (x, 1.18, .25), .014)
        else: m.lathe([(.0002, 0), (.085, .004), (.10, .03), (.09, .03)], 14, "iron", vary(m, .8), (x, 1.44, .25), rot_x(pi / 2)); m.box((x, 1.56, .245), (.020, .16, .008), "iron", vary(m, .9), None, .003)
    for i in range(3): m.add(wheel(seed + i, .42, 10, .06) if i == 0 else P_.pick(seed), (-1.02, .02, .84) if i == 0 else (.2 + .3 * i, .02, .70), rot_y(.1) @ rot_x(-.18) if i == 0 else rot_x(-.25)) if i < 1 else None
    return m


# --- small sellers -----------------------------------------------------------------------------------------------------
def shade(m, w=2.0, d=1.5, h=2.12, z=0.0, colour=UNDYED, v=.95):
    """A patched canvas on four thin poles, lower in front."""
    for sx in (-1, 1):
        for sz in (-1, 1): m.tube([(sx * w / 2, 0, z + sz * d / 2), (sx * w * .49, h - (.14 if sz > 0 else -.14), z + sz * d * .49)], [.028, .020], 6, "oak", vary(m, v), grime=.3)
        m.tube([(sx * w * .49, h + .14, z - d * .53), (sx * w * .49, h - .15, z + d * .55)], .018, 6, "oak", vary(m, v))
    n = 15; U = np.linspace(-.54, .54, n); V = np.linspace(-.5, .5, 7); P = np.zeros((n, 9, 3))
    for i, u in enumerate(U):
        for j, t in enumerate(V): e = min(1, abs(abs(u) - .49) * 4); P[i, j] = (u * w, h + .155 - .29 * (t + .5) - .10 * math.sin((t + .5) * pi) * (1 - (2 * u) ** 2 * .8) - .015 * math.sin(u * 17 + t * 5), z + t * d * 1.10)
        for k in (0, 1): P[i, 7 + k] = P[i, 6] + [0, -.09 * (k + 1) - .015 * math.sin(u * 23 + k), .012 * math.sin(u * 19) + .01]
    m.cloth(P, .004, "linen", dye(colour, "linen"), grime=.16); return m

def tray_box(m, at, w, d, what, tilt=.22, h=.10):
    with m.push(at, rot_x(tilt)):
        for s in (-1, 1): m.box((s * w / 2, h / 2, 0), (.018, h, d), "oak", vary(m, 1.2), None, .004, "z"); m.box((0, h / 2, s * d / 2), (w, h, .018), "oak", vary(m, 1.2), None, .004, "x")
        P_._tray(m, what, w - .03, d - .03, .02, h * .9)

def barrow_fruit(seed=0):
    """A two-wheeled barrow under a parasol, fruit in tilted trays."""
    m = Mesh(seed + 2101)
    for s in (-1, 1): m.add(wheel(seed, .36, 8, .05), (s * .98, .36, -.05), None); m.beam((s * .84, .62, -.52), (s * .84, .60, .50), .06, .07, tint=vary(m, .95)); m.beam((s * .84, 0, .42), (s * .84, .60, .42), .05, .05, tint=vary(m, .85), grime=.3)
    m.tube([(-1.0, .36, -.05), (1.0, .36, -.05)], .024, 7, "iron", vary(m, .8)); [m.beam((s * .60, .60, -.50), (s * .56, .74, -1.12), .045, .05, tint=vary(m, 1.0)) for s in (-1, 1)]; m.box((0, .62, 0), (1.72, .03, 1.0), "oak", vary(m, .9), None, .006, "x")
    for i, k in enumerate(["apples", "pears", "turnips"]): tray_box(m, (-.57 + i * .57, .66, .24), .55, .46, k)
    for i, k in enumerate(["onions", "apples", "carrots"]): tray_box(m, (-.57 + i * .57, .80, -.22), .55, .46, k)
    shade(m, 1.95, 1.35, 2.14, -.05, "#8a5a48"); m.add(sack(seed, .5, .2, "open", "onions"), (1.02, 0, .60)); slate(m, (-.60, .44, .56), .30, .34, rot_x(-.06), 3); return m

def flower_stand(seed=0):
    m = Mesh(seed + 2111); T = steps_(m, 1.7, 3, -.42, .28, .26, .24)
    for k, (y, z) in enumerate(T):
        for i in range(5):
            x = -.68 + i * .34 + .03 * (k % 2); b = (i * 2 + k) % 5
            if (i + k) % 2: m.add(bucket(seed + i, .105, .19), (x, y, z), rot_y(i)); plants(m, (x, y + .17, z), .095, .095, 26, seed + i * 5 + k, BLOOMS[b], .26)
            else: m.add(flower_pot(seed + i + 5 * k, .10, .17, BLOOMS[b]), (x, y, z), rot_y(i))
    for s in (-1, 1): m.add(washtub(seed, None) if False else bucket(seed + 9, .16, .28), (s * 1.02, 0, .25)); plants(m, (s * 1.02, .25, .25), .14, .14, 44, seed + 60 + s, BLOOMS[2 + s], .36)
    return m

def grill_stand(seed=0):
    """Coals in an iron trough, skewers and sausages over them, a plank to eat at. The smoke is made by the game."""
    m = Mesh(seed + 2121); i_ = vary(m, .7)
    m.box((-.30, .78, 0), (.92, .025, .42), "iron", i_, None, .004); [m.box((-.30, .86, s * .20), (.92, .16, .016), "iron", i_, None, .004, "x") for s in (-1, 1)]; [m.box((-.30 + s * .45, .86, 0), (.016, .16, .40), "iron", i_, None, .004, "z") for s in (-1, 1)]
    for x in (-.72, .12):
        for z in (-.17, .17): m.beam((x, 0, z), (x, .78, z * .9), .028, .028, "iron", i_)
    for k in range(26): x, z = -.30 + m.rng.uniform(-.40, .40), m.rng.uniform(-.15, .15); hot = k % 3 != 0; m.stone((x, .83, z), (.075, .05, .065), "rock", dye("#2a2320", v=.6), None, 2, .2); (flame(m, (x, .84, z), .035, .10) if hot and k % 2 else None)
    for k in range(8): x = -.68 + k * .108; m.tube([(x, .945, -.30), (x, .945, .30)], .004, 4, "iron", tn(1.0)); [blob(m, (x, .955, -.12 + j * .065), (.036, .034, .052), "smooth", dye(["#7a3f22", "#8d5a2c", "#5d2f1c"][(j + k) % 3]), 5, 7) for j in range(4)]
    m.box((.66, .86, .0), (.86, .035, .56), "oak", vary(m, 1.1), None, .008, "x", .004, 3); [m.beam((.66 + sx * .36, 0, sz * .22), (.66 + sx * .34, .85, sz * .20), .05, .05, tint=vary(m, .9), grime=.3) for sx in (-1, 1) for sz in (-1, 1)]
    heap_on(m, "bread", (.46, .88, -.02), .40, .40); m.add(crock(seed, .08, .16), (.80, .88, -.10)); [m.add(mug(seed + k, "wood", True), (.80 + .10 * k, .88, .14)) for k in range(2)]; m.add(trencher(seed), (.98, .88, .0))
    for s in (-1, 1): m.beam((s * 1.06, 0, -.40), (s * 1.06, 2.05, -.40), .055, .055, tint=vary(m, .85), grime=.3)
    m.beam((-1.14, 2.02, -.40), (1.14, 2.02, -.40), .05, .06, tint=vary(m, .85)); [m.add(sausages(seed + k, 6, .34), (-.70 + k * .46, 2.0, -.40)) for k in range(3)]; m.add(ham(seed, True), (.72, 2.0, -.40)); m.add(garlic(seed), (.95, 2.0, -.38)); m.add(firewood(seed, .7, .35, .3, False) if False else crate(seed, .5, .3, .38, True, None), (-.30, 0, .0)); [m.add(log(seed + k, .36, .045), (-.42 + (k % 4) * .08, .10 + (k // 4) * .08, 0), rot_y(pi / 2)) for k in range(8)]; return m

def cheese_table(seed=0):
    m = Mesh(seed + 2131); y = counter(m, 1.9, .70, .80, 0, "#5f6b3c")
    for i, (x, z, r) in enumerate([(-.72, -.14, .16), (-.38, -.16, .13), (-.72, .17, .12), (-.10, -.15, .15), (.20, .14, .10)]):
        for j in range([2, 3, 1, 1, 2][i]): m.add(cheese(seed + i + j, j == [2, 3, 1, 1, 2][i] - 1, r, .085), (x, y + j * .087, z), rot_y(i * 2 + j))
    shade(m, 2.0, 1.45, 2.14, .05, "#6f7a5c"); m.add(basket(seed, .19, .14, "eggs", False), (.48, y, -.14)); m.add(crock(seed, .10, .22), (.80, y, -.18)); m.add(crock(seed + 1, .08, .18, "#5f7a68"), (.80, y, .08)); m.add(P_.knife(seed), (-.30, y + .008, .16), rot_y(.6)); m.add(scales(seed, True), (.50, y, .18), rot_y(.1), .8); return m

def basket_seller(seed=0):
    """Baskets, brooms and a mat to sit on."""
    m = Mesh(seed + 2141); P = np.array([[[x, .010 + .004 * math.sin(x * 9 + z * 5), z] for z in np.linspace(-.62, .62, 5)] for x in np.linspace(-1.0, 1.0, 9)]); m.cloth(P[::-1], .006, "straw", dye("#a08a56", "straw"), grime=.15)
    for i, (x, z, r, h, k) in enumerate([(-.70, -.28, .26, .26, 3), (-.16, -.32, .21, .20, 4), (.36, -.30, .24, .32, 2), (-.62, .30, .18, .14, 3), (-.12, .28, .20, .18, 1), (.34, .26, .16, .16, 2), (.80, .22, .20, .24, 1)]):
        for j in range(k): m.add(basket(seed + i, r * (1 - .015 * j), h, None, j == k - 1 and i % 2 == 0), (x, .015 + j * h * .42, z), rot_y(i + j * .3))
    for i in range(4): m.add(broom(seed + i), (.74 + i * .09, 0, -.42), rot_z(-.06 * i - .06) @ rot_x(-.10))
    m.beam((.62, 0, -.60), (.62, 1.35, -.60), .05, .05, tint=vary(m, .9)); m.beam((1.16, 0, -.60), (1.16, 1.35, -.60), .05, .05, tint=vary(m, .9)); m.beam((.56, 1.28, -.60), (1.22, 1.28, -.60), .045, .05, tint=vary(m, .9)); return m

def pan_rug(seed=0):
    """A tinker's blanket with pots, pans and lanterns."""
    m = Mesh(seed + 2151); P = np.array([[[x, .010 + .005 * math.sin(x * 7 + z * 4), z] for z in np.linspace(-.60, .60, 6)] for x in np.linspace(-.95, .95, 9)]); m.cloth(P[::-1], .006, "linen", dye("#6b3a34", "linen"), grime=.15); cu, br, ir = dye(COPPER, "brass"), dye(BRASS, "brass"), tn(.8)
    for i, (x, z, r, h, t, sk) in enumerate([(-.68, -.30, .17, .20, cu, "brass"), (-.26, -.32, .13, .15, br, "brass"), (.12, -.30, .15, .24, cu, "brass"), (-.62, .20, .14, .05, ir, "iron"), (-.24, .22, .11, .12, cu, "brass"), (.52, -.26, .19, .16, ir, "iron")]):
        m.lathe([(.0002, 0), (r * .85, 0), (r, h * .3), (r, h * .95), (r * 1.06, h), (r * .95, h), (r * .92, h * .35), (.0002, .015)], 18, sk, t, (x, .016, z), hard=40); m.tube([(x + r, .016 + h * .85, z), (x + r + .24, .016 + h * .9 + .03, z + .02)], .009, 6, "iron", ir)
    for i in range(3): m.add(lantern(seed + i, False, .26, False), (.14 + i * .24, .016, .22), rot_y(i))
    for i in range(7): m.tube([(-.05 + i * .035, .02, .42), (-.05 + i * .035, .024, .54)], .004, 4, "brass", dye(TIN, "brass")); blob(m, (-.05 + i * .035, .024, .40), (.024, .010, .034), "brass", dye(TIN, "brass"), 4, 6)
    m.add(anvil(seed), (.86, 0, .12), rot_y(.4), .55); m.add(hammer(seed, .28), (.72, .03, .46), rot_y(.7)); m.add(stool(seed, .30, .16), (-.10, 0, -.78)); return m

def grinder(seed=0):
    """A knife grinder's wheel in its frame, with a treadle and a rack of blades."""
    m = Mesh(seed + 2161); v = .95
    for s in (-1, 1): m.beam((s * .17, 0, .42), (s * .17, .92, .02), .055, .06, tint=vary(m, v), grime=.3); m.beam((s * .17, 0, -.48), (s * .17, .92, -.02), .055, .06, tint=vary(m, v), grime=.3); m.beam((s * .17, .30, -.38), (s * .17, .30, .32), .045, .05, tint=vary(m, v))
    m.tube([(-.30, .90, 0), (.26, .90, 0)], .014, 7, "iron", tn(.8)); m.lathe([(.0002, -.045), (.30, -.045), (.305, -.03), (.305, .03), (.30, .045), (.0002, .045)], 28, "gravel", tn(1.5), (0, .90, 0), rot_z(pi / 2)); m.box((0, .10, .10), (.20, .025, .60), "oak", vary(m, 1.1), rot_x(.12), .006, "z"); m.tube([(.24, .90, 0), (.24, .80, .03), (.10, .14, .28)], .007, 5, "iron", tn(.8))
    m.lathe([(.05, 0), (.08, .10), (.07, .10), (.045, .01)], 10, "iron", tn(.8), (0, 1.32, 0)); m.beam((.17, .9, -.02), (.10, 1.36, 0), .03, .03, tint=vary(m, v)); m.box((-.62, .62, 0), (.50, .03, .40), "oak", vary(m, 1.1), None, .006, "x"); [m.beam((-.62 + sx * .20, 0, sz * .15), (-.62 + sx * .20, .61, sz * .15), .04, .04, tint=vary(m, v)) for sx in (-1, 1) for sz in (-1, 1)]; [m.add(P_.knife(seed + i, .20 + .02 * i), (-.80 + i * .09, .645, 0), rot_y(pi / 2)) for i in range(5)]; return m

def coop(seed=0, w=.62, h=.42, d=.46):
    """A wicker cage with straw in it, door tied."""
    m = Mesh(seed + 2171); t = lambda: dye("#a5884e", "wicker", m.rng.uniform(.7, 1.2))
    for y in (.03, h * .5, h - .01):
        for s in (-1, 1): m.tube([(-w / 2, y, s * d / 2), (w / 2, y, s * d / 2)], .011, 5, "wicker", t()); m.tube([(s * w / 2, y, -d / 2), (s * w / 2, y, d / 2)], .011, 5, "wicker", t())
    n = 9
    for i in range(n + 1):
        x = -w / 2 + w / n * i; a = np.linspace(0, pi, 7); m.tube([(x, 0, -d / 2)] + [(x, h + math.sin(e) * .10, -math.cos(e) * d / 2) for e in a] + [(x, 0, d / 2)], .008, 4, "wicker", t(), caps=False)
    for i in range(1, 6): z = -d / 2 + d / 6 * i; [m.tube([(s * w / 2, 0, z), (s * w / 2, h + .06, z)], .008, 4, "wicker", t(), caps=False) for s in (-1, 1)]
    m.slab((0, .02, 0), (w, .03, d), "oak", tn(.9)); m.stone((0, .05, 0), (w * .9, .08, d * .9), "straw", tn(1.0), None, 2); a = np.linspace(0, pi, 7); m.tube(np.stack([np.cos(a) * .09, h + .10 + np.sin(a) * .07, 0 * a], 1), .010, 5, "wicker", t(), caps=False); return m

def cask_stand(seed=0):
    """Two casks on a trestle, mugs on a shelf: the tavern's outdoor counter."""
    m = Mesh(seed + 2181)
    for s in (-1, 1): m.beam((s * .70, 0, -.26), (s * .70, .62, -.18), .07, .07, tint=vary(m, .9), grime=.3); m.beam((s * .70, 0, .26), (s * .70, .62, .18), .07, .07, tint=vary(m, .9), grime=.3)
    for z in (-.18, .18): m.beam((-.86, .62, z), (.86, .62, z), .08, .08, tint=vary(m, .9))
    for s in (-1, 1): m.add(barrel(seed + s, .74, .29, lying=True), (s * .42, .68, 0), rot_y(-pi / 2)); m.lathe([(.014, 0), (.014, .09), (.022, .10), (.02, .12)], 7, "brass", dye(BRASS, "brass"), (s * .42, .82, .36), rot_x(pi / 2)); m.add(bucket(seed + 3, .13, .20), (s * .42, 0, .52))
    m.box((0, .36, .34), (1.5, .03, .22), "oak", vary(m, 1.1), None, .006, "x"); [m.add(mug(seed + i, "wood", False), (-.66 + i * .15, .375, .33), rot_y(i)) for i in range(9)]; return m

def unload(seed=0):
    """What stands about while a wagon is emptied."""
    m = Mesh(seed + 2191); [m.add(crate(seed + i, .62, .42, .45, i == 2, "cabbages" if i == 2 else None), a, rot_y(b)) for i, (a, b) in enumerate([((-.62, 0, 0), .06), ((.05, 0, .06), -.08), ((-.30, .44, .02), .22), ((.72, 0, -.02), .30)])]
    [m.add(sack(seed + i, .60, .23, "slumped" if i % 2 else "tied"), (x, y, z), rot_y(i * 1.3)) for i, (x, y, z) in enumerate([(-.80, 0, .62), (-.34, 0, .66), (.12, 0, .64), (-.58, .30, .62)])]; m.add(barrel(seed, .74, .27), (1.24, 0, .10)); m.add(coop(seed), (1.18, 0, .66), rot_y(-.2)); return m

def a_board(seed=0):
    m = Mesh(seed + 2201); [slate(m, (0, .42, s * .15), .46, .70, (np.eye(3) if s > 0 else rot_y(pi)) @ rot_x(-.20), 5) for s in (1, -1)]; [m.beam((x, 0, s * .24), (x, .80, s * .07), .035, .035, tint=vary(m, 1.0), grime=.2) for x in (-.24, .24) for s in (-1, 1)]; return m

def posters(seed=0, n=4):
    """Notices nailed to a wall behind them at z=0, about y=0."""
    m = Mesh(seed + 2211)
    for i in range(n):
        w, h = m.rng.uniform(.22, .32), m.rng.uniform(.30, .44); x, y = -.42 + i * .84 / max(n - 1, 1) + m.rng.uniform(-.03, .03), m.rng.uniform(-.12, .14); q = Mesh(seed + i); sheet(q, (0, 0, 0), w, h, 0, .030, dye(["#e2d4ae", "#d6c193", "#eae2cc", "#cfae7c"][(i + seed) % 4]), 7 if i % 2 else 4, i % 3 == 2)
        if i % 2 == 0: ink = dye("#5a2a22"); q.flat([(-w * .34, .0036, -h * .40), (w * .34, .0036, -h * .40), (w * .34, .0036, -h * .30), (-w * .34, .0036, -h * .30)], (0, 1, 0), "smooth", ink)
        m.add(q, (x, y, .012 + i * .003), rot_z(m.rng.uniform(-.10, .10)) @ rot_x(pi / 2)); nails(m, [(x, y + h * .42, .03 + i * .003)], .008)
    return m

def wash_high(seed=0, L=16.0):
    """A line from house to house, high over the street: sheets and shirts hung close, y=0 at its ends."""
    m = Mesh(seed + 2221); y = lambda x: -.62 * (1 - (2 * x / L) ** 2)
    for z in (0, .10): rope(m, [(x, y(x) - z * .2, z) for x in np.linspace(-L / 2, L / 2, 17)], .006)
    x = -L / 2 + .9; i = seed * 3 + 1; gap = (-1.7 + seed * .8, 1.9 + seed * .8); cols = [CREAM, "#7f97a3", UNDYED, "#8a5548", "#6f7b5c", "#d8cfb8", "#b08a5a"]; K = ["shirt", "sheet", "hose", "towel", "smock", "sheet", "shirt", "towel"]
    while x < L / 2 - 1.2:
        if gap[0] - 1.0 < x < gap[1]: x = gap[1]
        k = K[i % 8]; w = {"sheet": 1.15, "shirt": .74, "hose": .34, "smock": .48, "towel": .45}[k]; P_._washed(m, k, x, x + w, y, cols[(i * 5 + 1) % 7], i); x += w + m.rng.uniform(.05, .30); i += 1
    return m

def pole_wash(seed=0):
    """A pole out of an upstairs window, a rug and shirts airing on it. Wall at z=0, the pole at y=0."""
    m = Mesh(seed + 2231); L = 1.9; m.tube([(0, -.05, -.15), (0, .06, L)], .022, 7, "oak", vary(m, 1.0)); y = lambda x: .06 * (x + .95) / L; q = Mesh(seed); i = seed
    x = -L / 2 + .22
    for k, w in ([("towel", .45), ("shirt", .72), ("hose", .34)], [("smock", .48), ("sheet", .95)], [("hose", .34), ("shirt", .72), ("towel", .42)])[seed % 3]: P_._washed(q, k, x, x + w, y, [CREAM, "#7f97a3", "#8a5548", UNDYED, "#6f7b5c"][i % 5], i + 2); x += w + .05; i += 1
    m.add(q, (0, 0, L / 2), rot_y(-pi / 2)); return m

def sill_rug(seed=0):
    """Bedding aired over a window sill: wall at z=0, sill top at y=0, hanging outside."""
    m = Mesh(seed + 2241); w = .86; c = ["#7a3a34", "#3f5a6a", "#7c6a3a", CREAM][seed % 4]; prof = [(-.10, .03), (.02, .055), (.16, .05), (.235, -.03), (.245, -.22), (.250, -.42), (.248, -.60)]          # clear of the braces under the window
    for k, (a, b) in enumerate([(-.5, -.36), (-.36, .36), (.36, .5)]): U = np.linspace(a, b, 5 if k != 1 else 13) * w; m.cloth(np.array([[[u, y + (.012 * math.sin(u * 14 + seed) if y < -.5 else 0), z + .012 * math.sin(u * 12 + j)] for j, (z, y) in enumerate(prof)] for u in U]), .02 if seed % 4 == 3 else .008, "linen", dye(c if k == 1 else (GOLD if seed % 4 != 3 else CREAM), "linen"), grime=.05)
    return m

def litter(seed=0, R=1.5):
    """Straw, leaves and peel trodden into the ground."""
    m = Mesh(seed + 2251)
    for i in range(150): a, r = m.rng.uniform(0, tau), R * m.rng.uniform(0, 1) ** .7; x, z = math.cos(a) * r, math.sin(a) * r * .7; e = m.rng.uniform(0, pi); l = m.rng.uniform(.05, .16); d = np.array([math.cos(e), 0, math.sin(e)]) * l; n = np.array([-math.sin(e), 0, math.cos(e)]) * .0035; p = np.array([x, .006 + .010 * m.rng.random(), z]); m.flat([p - n, p + n, p + d + n, p + d - n], (0, 1, 0), "straw", vary(m, 1.5, .4))
    for i in range(16): a, r = m.rng.uniform(0, tau), R * m.rng.uniform(.1, .95); leaf(m, (math.cos(a) * r, .012, math.sin(a) * r * .7), (math.cos(i), .15, math.sin(i)), m.rng.uniform(.07, .13), .08, .5, dye(["#6f8a3e", "#8a9a4e", "#a3803a", "#c0662a"][i % 4], v=m.rng.uniform(.7, 1.1)), .2, 2)
    return m

EXPORT = {k: (globals()[k], dict(k_=q)) for k, q in dict(show_baker_a=.55, show_baker_b=.6, show_potter_a=.62, show_potter_b=.8, show_cloth_a=.7, show_cloth_b=.8, show_books_a=.7, show_books_b=.8, show_smith=.7, barrow_fruit=.6, flower_stand=.6, grill_stand=.7, cheese_table=.7, basket_seller=.6, pan_rug=.8, grinder=.8, coop=.8, cask_stand=.65, unload=.6, a_board=.8, posters=1).items()}
EXPORT.update({"posters_2": (posters, dict(k_=1, seed=5, n=3)), "wash_high": (wash_high, dict(k_=1)), "wash_high_2": (wash_high, dict(k_=1, seed=2)), "litter": (litter, dict(k_=1)), "litter_2": (litter, dict(k_=1, seed=3))})
EXPORT.update({f"pole_wash_{i}": (pole_wash, dict(k_=1, seed=i)) for i in range(3)}); EXPORT.update({f"sill_rug_{i}": (sill_rug, dict(k_=1, seed=i)) for i in range(4)})
P_.EXPORT = EXPORT; P_.INDOOR = []
HANGS_ = ("posters", "wash_high", "pole_wash", "sill_rug")

if __name__ == "__main__":
    from multiprocessing import Pool
    def one(id_):
        m = make(id_); p = m.arrays()[0]; lo, hi = p.min(0), p.max(0); up = id_.startswith(HANGS_)
        n = m.save(id_, rays=96, lod=m.count() > 500 and not id_.startswith("litter"), ground=None if up else 0, meta={"hangs": True} if up else None); return f"{id_:16s} {n:6d} tris   {hi[0] - lo[0]:.2f} x {hi[1] - lo[1]:.2f} x {hi[2] - lo[2]:.2f}"
    with Pool(4) as P: [print(s, flush=True) for s in P.imap_unordered(one, sys.argv[1:] or EXPORT)]
