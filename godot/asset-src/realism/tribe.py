"""The middle of the Iron Sand village: the golden gym, the feast table, mats, pots and pennants overhead.

    /opt/bpyenv/bin/python asset-src/realism/tribe.py [name ...]     writes $ESTATE_RAW/<name>.raw
"""
from props import *
import props as P_
import places as Q_
from places import pole, lash, tusk, streamer, boar_head, hide, rope, RUST, OCHRE, SOOT, CREAM, IVORY
GOLDEN = lambda m, v=1.0: np.clip(dye("#e0a93c", "brass", 1.12 * v * m.rng.uniform(.92, 1.08)), 0, 1)
STONE = lambda m, v=1.0: vary(m, 1.15 * v, .2)

def _skin(gold): return ("brass", GOLDEN) if gold else ("rock", STONE)

def plate(m, x, y, z, r, w=.14, gold=True):
    sk, t = _skin(gold); m.lathe([(.0002, -w / 2), (r * .45, -w / 2), (r * .52, -w * .28), (r * .82, -w * .28), (r * .88, -w / 2), (r * .97, -w / 2), (r, -w * .3), (r, w * .3), (r * .97, w / 2), (r * .88, w / 2), (r * .82, w * .28), (r * .52, w * .28), (r * .45, w / 2), (.0002, w / 2)], 20, sk, t(m), (x, y, z), rot_z(pi / 2), hard=30)

def bar(m, y, z, L=2.3, r=.40, n=2, gold=True, x0=0.0):
    m.tube([(x0 - L / 2, y, z), (x0 + L / 2, y, z)], .026, 8, "iron", tn(1.15))
    for s in (-1, 1): [plate(m, x0 + s * (L * .31 + k * .18), y, z, r * (1 - .12 * k), .15, gold) for k in range(n)]; m.lathe([(.045, -.03), (.055, 0), (.045, .03)], 9, "iron", tn(.8), (x0 + s * (L * .31 + n * .18 - .04), y, z), rot_z(pi / 2))

def dumbbell(m, at, k=1.0, gold=True, rot=None):
    sk, t = _skin(gold)
    with m.push(at, rot):
        m.tube([(-.13 * k, 0, 0), (.13 * k, 0, 0)], .022 * k, 6, "iron", tn(1.0))
        for s in (-1, 1): m.lathe([(.0002, -.075 * k), (.085 * k, -.07 * k), (.115 * k, -.035 * k), (.115 * k, .035 * k), (.085 * k, .07 * k), (.0002, .075 * k)], 8, sk, t(m), (s * .20 * k, 0, 0), rot_z(pi / 2), hard=20)

def kettlebell(m, at, k=1.0, gold=True, yaw=0.0):
    sk, t = _skin(gold); c = t(m)
    with m.push(at, rot_y(yaw)):
        a = np.linspace(-1.15, pi / 2, 8); m.lathe([(.0002, .012 * k)] + [(max(.17 * k * math.cos(e), .0003), (.155 + .17 * math.sin(e)) * k) for e in a], 14, sk, c, hard=60)
        b = np.linspace(-.35, pi + .35, 10); m.tube(np.stack([np.cos(b) * .105 * k, (.355 + np.sin(b) * .095) * k, 0 * b], 1), .026 * k, 7, sk, c * .95)

def gym_rack(seed=0, gold=True):
    """Two shelves of dumbbells and a row of kettlebells: gold when Lloyd first sees it, cut stone once he's been paid."""
    m = Mesh(seed + 7001); L = 3.2
    for s in (-1, 1): m.beam((s * L / 2, -.1, -.20), (s * L / 2, 1.42, -.28), .15, .13, tint=vary(m, .85), rough=.01, grime=.25); m.beam((s * L / 2, 0, .32), (s * L / 2, .98, -.18), .11, .10, tint=vary(m, .9), grime=.2); tusk(m, [(s * L / 2, 1.38, -.28), (s * (L / 2 + .16), 1.60, -.26), (s * (L / 2 + .10), 1.86, -.20)], .055)
    for y, z in ((1.02, -.14), (.60, .06)): [m.beam((-L / 2 - .08, y, z + e * .115), (L / 2 + .08, y, z + e * .115), .085, .05, tint=vary(m, 1.05), rough=.006) for e in (-1, 1)]; m.box((0, y - .06, z), (L, .05, .10), "oak", vary(m, .8), None, .01, "x")
    for i in range(6): dumbbell(m, (-1.30 + i * .52, 1.155, -.14), .78 + .05 * i, gold, rot_y(pi / 2))
    for i in range(5): dumbbell(m, (-1.22 + i * .61, .755, .06), 1.0 + .05 * i, gold, rot_y(pi / 2))
    for i in range(6): kettlebell(m, (-1.36 + i * .54 + .02 * i, 0, .42 + .04 * math.sin(i * 2.3)), .72 + .13 * i, gold, i * .7)
    m.beam((-L / 2, 1.36, -.27), (L / 2, 1.36, -.27), .10, .09, tint=vary(m, .85)); [streamer(m, (x, 1.32, -.21), .26, .09, c) for x, c in ((-1.2, RUST), (-.4, OCHRE), (.4, RUST), (1.2, OCHRE))]; return m

def gym_bench(seed=0, gold=True):
    """A squat stand and a press bench with their bars."""
    m = Mesh(seed + 7021)
    for s in (-1, 1): m.beam((s * .55, -.1, 0), (s * .55, 1.78, 0), .16, .16, tint=vary(m, .85), rough=.01, grime=.25); m.beam((s * .55, .05, -.60), (s * .55, .05, .62), .14, .12, tint=vary(m, .8), grime=.4); m.beam((s * .55, .08, -.54), (s * .55, .95, -.05), .10, .10, tint=vary(m, .85)); m.tube([(s * .55, 1.52, .07), (s * .55, 1.52, .23), (s * .55, 1.66, .26)], .026, 6, "iron", tn(.8)); tusk(m, [(s * .55, 1.75, 0), (s * .70, 1.98, 0), (s * .66, 2.24, .03)], .055)
    m.beam((-.55, 1.20, -.02), (.55, 1.20, -.02), .11, .11, tint=vary(m, .85)); bar(m, 1.57, .17, 2.6, .46, 2, gold)
    with m.push((2.75, 0, .1)):
        m.box((0, .50, .25), (.44, .09, 1.8), "oak", vary(m, 1.15), None, .02, "z", .006, 3); m.add(_cover(.44, 1.55), (0, .55, .30)); [m.box((0, .23, z), (.38, .46, .13), "oak", vary(m, .85), None, .02, "y", grime=.3) for z in (-.42, .92)]; [m.beam((s * .44, 0, -.62), (s * .44, 1.18, -.62), .12, .12, tint=vary(m, .85), grime=.3) for s in (-1, 1)]; [m.tube([(s * .44, 1.06, -.56), (s * .44, 1.06, -.42), (s * .44, 1.17, -.40)], .022, 5, "iron", tn(.8)) for s in (-1, 1)]
        bar(m, 1.11, -.47, 2.1, .36, 1, gold)
    return m

def _cover(w, d):
    m = Mesh(7033); u, v = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(-1, 1, 9), indexing="ij"); m.cloth(np.stack([u * w * .56, .012 - .10 * np.maximum(np.abs(u) - .78, 0) * 4, v * d / 2 * (1 + .04 * np.sin(u * 5))], 2), .02, "leather", dye("#6e4a30", "leather"), 1.0, .1); return m

def gym_boar(seed=0, gold=True):
    """The statue the tribe squats: a sitting boar with two carrying poles through it, on its slab."""
    m = Mesh(seed + 7041); sk, t = _skin(gold); c = t(m); m.stone((0, .14, 0), (2.0, .42, 1.7), "rock", vary(m, 1.0), None, 4, .10, .5, .35); m.box((0, .37, 0), (1.35, .08, 1.15), "cut", vary(m, 1.1), None, .02)
    y = .41; blob(m, (0, y + .56, -.08), (.86, 1.14, .82), sk, c, 11, 16, None, .02); blob(m, (0, y + .92, .10), (.76, .66, .66), sk, c, 9, 14, None, .02)
    boar_g(m, (0, y + 1.30, .28), 1.15, sk, c)
    for s in (-1, 1):
        blob(m, (s * .36, y + .20, .20), (.40, .40, .72), sk, c, 8, 11, None, .02); blob(m, (s * .37, y + .07, .54), (.24, .15, .30), sk, c * .95, 6, 9); m.tube([(s * .33, y + 1.0, .16), (s * .43, y + .72, .36), (s * .26, y + .52, .50)], [.15, .12, .10], 9, sk, c); blob(m, (s * .24, y + .46, .54), (.19, .17, .19), sk, c * .95, 6, 9)
        m.tube([(s * .62, y + .34, -.95), (s * .62, y + .34, .95)], .05, 9, "oak", vary(m, 1.0)); [lash(m, (s * .62, y + .34, z), .056, .16, (0, 0, 1)) for z in (-.68, .68)]
    m.tube([(-.70, y + .34, -.12), (.70, y + .34, -.12)], .045, 8, "iron", tn(.9)); m.tube([(0, y + .30, -.46), (.08, y + .38, -.60), (.0, y + .50, -.62), (-.06, y + .42, -.52)], .03, 6, sk, c)
    return m

def boar_g(m, at, k, sk, t):
    with m.push(at):
        blob(m, (0, 0, 0), (.52 * k, .52 * k, .56 * k), sk, t, 9, 13); blob(m, (0, -.08 * k, .30 * k), (.28 * k, .25 * k, .44 * k), sk, t, 8, 11); m.lathe([(.0002, .035 * k), (.10 * k, .035 * k), (.13 * k, 0), (.11 * k, -.05 * k)], 12, sk, t * .92, (0, -.08 * k, .50 * k), rot_x(pi / 2)); [blob(m, (s * .045 * k, -.075 * k, .535 * k), .04 * k, "smooth", dye("#1d150b"), 4, 6) for s in (-1, 1)]
        for s in (-1, 1): m.lathe([(.0002, -.02 * k), (.075 * k, 0), (.05 * k, .14 * k), (.0002, .26 * k)], 8, sk, t, (s * .19 * k, .18 * k, -.02 * k), rot_z(-s * .55) @ rot_x(-.2)); blob(m, (s * .155 * k, .07 * k, .19 * k), .055 * k, "smooth", dye("#7c1f16"), 5, 7); tusk(m, np.array([(s * .10, -.16, .38), (s * .19, -.13, .46), (s * .23, .02, .48), (s * .19, .15, .43)]) * k, .032 * k)

def mirror(seed=0):
    """A disc of polished bronze as tall as an orc. They say it's for checking their form."""
    m = Mesh(seed + 7061); r = .92; c = np.array([0, 1.42, 0]); [pole(m, (s * 1.08, -.15, 0), (s * 1.04, 2.45, 0), .085, vary(m, .85), segs=8, grime=.25) for s in (-1, 1)]; [m.beam((s * 1.06, .06, -.55), (s * 1.06, .06, .55), .13, .11, tint=vary(m, .8), grime=.4) for s in (-1, 1)]; pole(m, (-1.3, 2.38, 0), (1.3, 2.38, 0), .07, vary(m, .95), segs=8)
    m.lathe([(.0002, -.03), (r * .98, -.03), (r, 0), (r * .985, .03), (r * .95, .035), (.0002, .055)], 36, "brass", GOLDEN(m, 1.0) * [1.0, .93, .82], c, rot_x(pi / 2)); a = np.linspace(0, tau, 37); m.tube(np.stack([np.cos(a) * r, c[1] + np.sin(a) * r, 0 * a + .01], 1), .045, 7, "oak", vary(m, .75), caps=False)
    for i in range(16): b = i * tau / 16; m.box((math.cos(b) * r, c[1] + math.sin(b) * r, .05), (.07, .05, .04), "brass", GOLDEN(m, .8), rot_z(b), .01)
    for s in (-1, 1): [lash(m, (s * 1.0, y, 0), .06, .10, (1, 0, 0)) for y in (1.42,)]; m.tube([(s * .9, 1.42, 0), (s * 1.1, 1.42, 0)], .05, 7, "iron", tn(.8)); streamer(m, (s * 1.22, 2.36, .03), .62, .12, (RUST, OCHRE)[s > 0]); streamer(m, (s * .55, 2.32, .07), .22, .09, CREAM)
    return m

def feast_table(seed=0, L=4.4):
    """A long low table on trestles, laid: a roast, bowls, bread, mugs of something white. Protein first."""
    m = Mesh(seed + 7081); w = .95; h = .74
    for i, z in enumerate(np.linspace(-w / 2 + .12, w / 2 - .12, 4)): m.box((m.rng.uniform(-.04, .04), h - .035, z), (L * m.rng.uniform(.98, 1.02), .065, w / 4 - .012), "oak", vary(m, 1.25), None, .012, "x", .006, 6)
    for x in (-L * .36, L * .36): [m.beam((x, 0, s * w * .46), (x, h - .06, s * w * .22), .12, .10, tint=vary(m, .85), grime=.3) for s in (-1, 1)]; m.beam((x, h - .12, -w * .46), (x, h - .12, w * .46), .10, .10, tint=vary(m, .9)); 
    m.beam((-L * .38, .26, 0), (L * .38, .26, 0), .09, .07, tint=vary(m, .85))
    for s in (-1, 1):                                        # benches of split log
        z = s * 1.02; m.tube([(-L / 2 + .1, .33, z), (0, .33, z + .02), (L / 2 - .1, .33, z)], [.155, .165, .155], 9, "bark", vary(m, .9), grime=.2); m.box((0, .475, z), (L - .3, .035, .27), "oak", vary(m, 1.45), None, .01, "x", .006, 5); [m.stone((x, .09, z), (.30, .24, .42), "rock", vary(m, .9), None, 2, .14, .6, .4) for x in (-L * .33, L * .33)]
    m.box((0, h + .012, 0), (1.25, .03, .62), "oak", vary(m, .8), None, .02, "x"); roast(m, (0, h + .03, 0))
    for i, x in enumerate((-1.75, -1.15, 1.15, 1.75, -1.45, 1.45)):
        z = (-.30, .28, -.28, .30, .0, .02)[i]; r = .155
        if i < 4: m.lathe([(.05, 0), (.07, .01), (r, .085), (r * .95, .09), (r * .86, .055), (.0002, .045)], 12, "clay", vary(m, 1.1), (x, h, z)); [blob(m, (x + m.rng.uniform(-.06, .06), h + .07, z + m.rng.uniform(-.06, .06)), .08, "smooth", dye(c), 4, 7) for c in (("#efe6cf", "#f0ead8", "#e8dcbc") if i % 2 else ("#7a3a24", "#94502c", "#6b7a34"))]
        else: m.add(P_.loaf(i), (x, h, z))
    for i, (x, z) in enumerate(((-2.0, .28), (-.86, -.34), (-.78, .34), (.82, .36), (.84, -.32), (2.02, -.26))): m.lathe([(.052, 0), (.056, .01), (.050, .13), (.046, .13), (.044, .10), (.0002, .10)], 10, "oak", vary(m, 1.2), (x, h, z)); disc(m, .108, .044, "smooth", dye("#efe9da"), 9, (x, h, z)); [hoop(m, .055, y, .012, .003, at=(x, h, z), segs=10) for y in (.03, .10)]
    m.add(P_.jug(seed + 1), (-1.42, h, .32)); m.add(P_.jug(seed + 2), (1.42, h, -.34)); return m

def roast(m, at):
    """A boar off the spit, an apple in its mouth."""
    c = dye("#8a4319"); g = dye("#b0642a")
    with m.push(at):
        blob(m, (0, .17, 0), (.86, .36, .42), "smooth", c, 9, 14, None, .06); blob(m, (.42, .19, 0), (.34, .30, .32), "smooth", c * 1.05, 8, 11, None, .04); blob(m, (.60, .15, 0), (.20, .16, .17), "smooth", g, 6, 9); blob(m, (.71, .12, 0), .085, "smooth", dye("#b3271d"), 6, 9)
        for s in (-1, 1): m.lathe([(.0002, 0), (.04, .01), (.02, .08), (.0002, .11)], 6, "smooth", c, (.40, .30, s * .10), rot_x(s * .5)); [m.tube([(x, .10, s * .15), (x + .06, .05, s * .24), (x + .14, .05, s * .23)], [.065, .045, .03], 7, "smooth", g) for x in (-.30, .22)]
        for i in range(16): b = i * tau / 16; leaf(m, (math.cos(b) * .48, .01, math.sin(b) * .25), (math.cos(b), .25, math.sin(b)), .15, .08, .4, dye(("#4e7a32", "#648c3a")[i % 2]))
        for i in range(7): b = i * tau / 7 + .3; blob(m, (math.cos(b) * .50, .045, math.sin(b) * .24), .085, "smooth", dye(("#c78a2e", "#a83a22", "#d8b04a")[i % 3]), 5, 8)

def mat(m, w, d, cols, at=(0, 0, 0), yaw=0.0, n=12):
    """A woven rug on the ground, its stripes across, tassels at both ends."""
    with m.push(at, rot_y(yaw)):
        for i in range(n): x = -w / 2 + (i + .5) * w / n; m.box((x, .018 + .003 * m.rng.uniform(-1, 1), 0), (w / n + .002, .022, d * m.rng.uniform(.99, 1.01)), "linen", dye(cols[i % len(cols)], "linen", m.rng.uniform(.85, 1.1)), None, .005, "z", .004, 5)
        for i in range(3): m.panel([(0, -.16), (.14, 0), (0, .16), (-.14, 0)], .006, "linen", dye(CREAM, "linen"), (-w * .3 + i * w * .3, .034, 0), rot_x(-pi / 2)); m.panel([(0, -.09), (.08, 0), (0, .09), (-.08, 0)], .008, "linen", dye(SOOT, "linen"), (-w * .3 + i * w * .3, .037, 0), rot_x(-pi / 2))
        for s in (-1, 1): [m.tube([(s * w / 2, .02, z), (s * (w / 2 + .10), .008, z + m.rng.uniform(-.02, .02))], [.010, .005], 4, "linen", dye(CREAM, "linen"), caps=False) for z in np.linspace(-d / 2 + .05, d / 2 - .05, 11)]

def rug_ring(seed=0):
    """Where the elders sit: mats and hide cushions round a low board with a game of tooth and stone."""
    m = Mesh(seed + 7101)
    for i, cols in enumerate(([RUST, CREAM, RUST, OCHRE, SOOT, OCHRE], [OCHRE, SOOT, OCHRE, RUST, CREAM, RUST], [SOOT, RUST, OCHRE, RUST, SOOT, CREAM])): a = i * tau / 3 + .5; mat(m, 2.2, 1.35, cols, (math.cos(a) * 1.55, 0, math.sin(a) * 1.55), -a + pi / 2)
    for i in range(5): a = i * tau / 5 + .2; r = 1.55; blob(m, (math.cos(a) * r, .13, math.sin(a) * r), (.62, .24, .56), "leather", dye(("#7a4a2e", "#8f6a44", "#5f3a28")[i % 3], "leather"), 7, 12, None, .03, rot=rot_y(a))
    m.lathe([(.52, 0), (.54, .05), (.54, .28), (.50, .34), (.0002, .34)], 14, "bark", vary(m, .9), grime=.2); disc(m, .343, .50, "smooth", dye("#b08e62"), 16)
    a = np.linspace(0, tau, 21); [m.tube(np.stack([np.cos(a) * r, 0 * a + .345, np.sin(a) * r], 1), .006, 4, "smooth", dye("#2a1c12"), caps=False) for r in (.42, .26)]
    for i in range(12): b = i * tau / 12 + (i % 3) * .1; r = (.42, .26)[i % 2]; at = (math.cos(b) * r, .365, math.sin(b) * r); m.lathe([(.0002, 0), (.028, .005), (.020, .05), (.0002, .085)], 6, "smooth", dye(IVORY), at) if i % 2 else blob(m, at, (.06, .035, .06), "rock", vary(m, .6), 4, 7)
    [m.lathe([(.05, 0), (.045, .12), (.04, .12), (.0002, .09)], 9, "oak", vary(m, 1.2), (math.cos(b) * .95, 0, math.sin(b) * .95)) for b in (.9, 3.0, 5.1)]; return m

def pennants(seed=0, L=10.0, n=17):
    """A line of cloth and bone strung overhead, from x = -L/2 to L/2, its ends at y = 0."""
    m = Mesh(seed + 7121); t = np.linspace(-1, 1, 15); drop = .85; rope(m, np.stack([t * L / 2, -drop * (1 - t ** 2), .02 * np.sin(t * 9)], 1), .014)
    for i in range(n):
        u = (i + .5) / n * 2 - 1; y = -drop * (1 - u ** 2)
        if i % 5 == 2: m.tube([(u * L / 2, y, 0), (u * L / 2, y - .16, 0)], .006, 4, "linen", dye(BURLAP, "linen"), caps=False); tusk(m, [(u * L / 2, y - .14, 0), (u * L / 2 + .06, y - .30, .01), (u * L / 2 + .02, y - .46, .02)], .032)
        else: streamer(m, (u * L / 2, y + .01, .0), .62 + .22 * ((i * 7) % 3) / 2, .24, (RUST, OCHRE, CREAM, RUST, SOOT)[i % 5], m.rng.uniform(-.15, .15), .07)
    return m

def pots(seed=0):
    """New pots drying on boards, painted in the tribe's bands."""
    m = Mesh(seed + 7141); L = 2.4
    for x in (-.85, .85): m.stone((x, .12, 0), (.42, .34, .62), "rock", vary(m, .9), None, 2, .14, .5, .4)
    [m.box((0, .30, z), (L, .045, .30), "oak", vary(m, 1.2), None, .01, "x", .006, 4) for z in (-.17, .17)]
    for i in range(7):
        x = -1.0 + i * .335; z = (-.12, .14)[i % 2]; r = .12 + .035 * ((i * 5) % 3); c = vary(m, 1.15); prof = [(.0002, 0), (r * .6, .0), (r, r * .95), (r * .9, r * 1.7), (r * .5, r * 2.2), (r * .62, r * 2.45), (r * .5, r * 2.42), (.0002, r * 1.6)]; m.lathe(prof, 14, "clay", c, (x, .325, z)); m.lathe([(r * 1.008, r * .85), (r * 1.012, r * 1.05)], 14, "paint", dye((RUST, SOOT, CREAM)[i % 3], "paint"), (x, .325, z)); m.lathe([(r * .955, r * 1.42), (r * .925, r * 1.58)], 14, "paint", dye((OCHRE, CREAM, SOOT)[i % 3], "paint"), (x, .325, z))
    for x, z, r in ((-1.45, .15, .30), (1.5, -.05, .26)): m.lathe([(.0002, 0), (r * .55, 0), (r, r * .9), (r * .92, r * 1.7), (r * .5, r * 2.2), (r * .6, r * 2.4), (r * .5, r * 2.38), (.0002, r * 1.7)], 16, "clay", vary(m, 1.05), (x, 0, z), grime=.25); m.lathe([(r * 1.006, r * .8), (r * 1.01, r * 1.1)], 16, "paint", dye(SOOT, "paint"), (x, 0, z))
    return m

def rib_arch(seed=0, w=4.6, H=4.7):
    """Two ribs of something the tribe ate, set up as a doorway to the lifting ground."""
    m = Mesh(seed + 7161); t = np.linspace(0, 1, 12)
    for s in (-1, 1):
        x = s * (w / 2 + .55 * np.sin(t * pi) - (w / 2 - .22) * np.clip(t - .30, 0, 1) ** 2.0 / .49); y = -.3 + (H + .3) * np.sin(t * pi / 2) ** .92; m.tube(np.stack([x, y, .06 * np.sin(t * 3)], 1), np.interp(t, [0, .12, .5, 1], [.24, .19, .15, .05]), 10, "smooth", np.clip(dye(IVORY) * m.rng.uniform(.95, 1.02), 0, 1), grime=.5)
        [m.stone((s * (w / 2 + math.cos(a) * .42), .08, math.sin(a) * .42), (.46, .36, .38), "rock", vary(m, .95, .25), rot_y(a), 3, .16, .5, .45) for a in np.arange(7) * tau / 7]
        for q, c in ((.18, RUST), (.23, OCHRE), (.42, SOOT)): i = q * 11; p = np.array([np.interp(q, t, x), np.interp(q, t, y), .06 * math.sin(q * 3)]); d = np.array([np.interp(q + .02, t, x), np.interp(q + .02, t, y), 0]) - np.array([np.interp(q - .02, t, x), np.interp(q - .02, t, y), 0]); m.add(Q_._ring(np.interp(q, [0, .12, .5, 1], [.24, .19, .15, .05]) + .004, .13, 1, dye(c, "linen")), p, Q_._along(d))
        streamer(m, (s * (w / 2 + .1), 2.2, .16), .9, .13, RUST)
    m.lathe([(.10, -.14), (.13, 0), (.10, .14)], 9, "linen", dye(BURLAP, "linen"), (0, H - .03, .03), rot_z(pi / 2))
    with m.push((0, H - .42, .14)): Q_.horned_skull(m, .95)
    return m

def stone_ring(seed=0, R=5.4):
    """The meeting place: flat stones let into the earth in rings, a darker band and a pair of tusks in the middle."""
    m = Mesh(seed + 7181)
    for k, (r0, r1, n, v) in enumerate(((.95, 1.75, 11, 1.15), (1.8, 2.6, 17, 1.0), (2.65, 3.1, 24, .62), (3.15, 4.0, 25, 1.05), (4.05, 4.85, 31, 1.15), (4.9, R, 38, .72))):
        for i in range(n):
            if k in (3, 4, 5) and m.rng.uniform() < (.06, .10, .28)[k - 3]: continue
            a0 = (i + .5 * (k % 2)) * tau / n; w = tau / n; g = .035 / r0; e = m.rng.uniform(-.03, .03, 4); q = [(r0 + e[0], a0 + g), (r0 + e[1], a0 + w - g), (r1 + e[2], a0 + w - g * .8), (r1 + e[3], a0 + g * .8)]
            c = np.array([(r * math.cos(a), r * math.sin(a)) for r, a in q]); mid = c.mean(0); c = c - mid; c = np.concatenate([c[:2], [(c[1] + c[2]) / 2 * 1.02], c[2:], [(c[3] + c[0]) / 2 * 1.02]]); P = [(p[0], -p[1]) for p in c]
            if np.cross(np.array(P[1]) - P[0], np.array(P[2]) - P[1]) < 0: P = P[::-1]
            m.panel(P, .09, "cut", vary(m, v * .80, .20) * [1.06, 1.0, .90], (mid[0], -.022 + m.rng.uniform(-.006, .006), mid[1]), rot_x(-pi / 2))
    m.lathe([(.90, 0), (.90, .022), (.86, .03), (.0002, .032)], 22, "cut", vary(m, .7)); 
    for s in (-1, 1): a = np.linspace(-.5, 1.5, 9); m.tube(np.stack([s * (.18 + .42 * np.sin(a + .5) * .9), 0 * a + .034, .30 - .42 * a], 1), np.linspace(.085, .012, 9), 6, "smooth", dye(IVORY) * .95)
    return m

EXPORT = {k: (globals()[f], dict(k_=q, **o)) for k, (f, q, o) in {
    "gym_rack": ("gym_rack", .8, {}), "gym_rack_stone": ("gym_rack", .8, dict(gold=False)), "gym_bench": ("gym_bench", .8, {}), "gym_bench_stone": ("gym_bench", .8, dict(gold=False)), "gym_boar": ("gym_boar", .9, {}), "gym_boar_stone": ("gym_boar", .9, dict(gold=False)),
    "gym_mirror": ("mirror", .9, {}), "feast_table": ("feast_table", .8, {}), "rug_ring": ("rug_ring", .8, {}), "pennants": ("pennants", .8, {}), "tribe_pots": ("pots", .8, {}), "rib_arch": ("rib_arch", 1, {}), "stone_ring": ("stone_ring", 1, {})}.items()}
P_.EXPORT = EXPORT; P_.INDOOR = []

if __name__ == "__main__":
    from multiprocessing import Pool
    def one(id_):
        try: m = make(id_)
        except Exception as e: import traceback; return id_ + " " + traceback.format_exc()[-600:]
        p = m.arrays()[0]; lo, hi = p.min(0), p.max(0); n = m.save(id_, rays=96, lod=m.count() > 500 and id_ not in ("stone_ring",), ground=0); return f"{id_:16s} {n:6d} tris   {hi[0] - lo[0]:.2f} x {hi[1] - lo[1]:.2f} x {hi[2] - lo[2]:.2f}"
    with Pool(4) as P: [print(s, flush=True) for s in P.imap_unordered(one, sys.argv[1:] or EXPORT)]
