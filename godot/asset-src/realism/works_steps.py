"""What changes from step to step while Lloyd builds: the model floor and the sales desk, split roof
panels and clay, the avenue's layers in section, the shield and its hot rebar, granite being split,
the icehouse's pit and floor, arrow walls and steel walls, prison and chest, shoreline, bamboo
drains, waterwheel and screw pumps, sheep, the dug basin, gates and the drinking spout.

    ESTATE_RAW=/tmp/.../raw /opt/bpyenv/bin/python asset-src/realism/works_steps.py [name,name | sh_ | all]

Same frame and masonry as works.py, which this builds on. Put up by scripts/world/estate_steps.gd and estate_works.gd."""
import works as W
from works import *
from works import _shore

PINE_RED = np.array([.62, .435, .335])           # red pine heartwood on the oak picture
CLAY = dye("#b68c56", "plaster")                # the yellow clay of the heated floor
CLAY_OUT = dye("#b68c56")                       # the same out of doors, where the plaster picture would fall off its laths
STEEL = lambda m, v=1.5, s=.12: np.clip(vary(m, v, s) * [.97, 1.0, 1.05], 0, 1)
STAY = {}                                       # finished meshes other things are measured against

def put(m, other, at=(0, 0, 0), rot=None, k=1.0): m.add(other, at, rot, k)
def rivets(m, pts, way="x", r=.016, skin="iron", v=1.8):
    """Little studs, four sides, at pts; way: the axis they look along, with a sign."""
    s = -1 if way[0] == "-" else 1; a = way[-1]; R = {"x": rot_z(-s * pi / 2), "y": np.eye(3) if s > 0 else rot_x(pi), "z": rot_x(s * pi / 2)}[a]
    for p in pts: m.lathe([(r * 1.1, 0), (.0002, r * .8)], 4, skin, STEEL(m, v), p, R)

def heap(m, at, r, h, skin, tint, n=18, seed=3, bits=0, size=.05, bitskin=None, squash=1.0, foot=.06):
    """A cone of loose stuff that has found its own slope, a little lumpy, with bits strewn on it."""
    R = np.array([0, .14, .30, .48, .66, .82, .94, 1.0, 1.08]); A = np.linspace(0, tau, n + 1); U, B = np.meshgrid(R, A, indexing="ij"); q = np.stack([U.ravel() * np.cos(B.ravel()) * 2, U.ravel() * np.sin(B.ravel()) * 2, 0 * U.ravel() + seed], 1); f = noise3(q, .9, seed).reshape(U.shape); w = 1 + .16 * f; w[:, -1] = w[:, 0]
    Y = h * (1 - np.clip(U, 0, 1) ** 1.15) * (1 + .10 * f) - foot * (U > 1.01); Y[0] = h; P_ = np.stack([U * np.cos(B) * r * w, Y, U * np.sin(B) * r * w * squash], 2); g = np.clip(.45 * U ** 3, 0, .5)
    with m.push(at):
        m.grid(P_, P_[..., [0, 2]] * 1.0, skin, np.asarray(tint) * np.ones(3), True, g, flip=True)
        for _ in range(bits): a, d = m.rng.uniform(0, tau), math.sqrt(m.rng.random()); s = size * m.rng.uniform(.5, 1.5); m.stone((math.cos(a) * d * r, h * (1 - d ** 1.15) + s * .15, math.sin(a) * d * r * squash), (s * 1.4, s, s * 1.1), bitskin or skin, np.clip(np.asarray(tint) * m.rng.uniform(.8, 1.25), 0, 1), rot_y(m.rng.uniform(0, 6)), 1 if s < .06 else 2, .25, .4)

def ground_grid(m, X, Z, fn, skin, tint, lump=.02, seed=5, grime=0.0, freq=2.2, fine=.4, ruv=1.0):
    """Worked ground: heights fn(X, Z), roughened. tint: a colour or fn(X, Z, noise)."""
    U, W_ = np.meshgrid(np.asarray(X, float), np.asarray(Z, float), indexing="ij"); q = np.stack([U.ravel(), 0 * U.ravel(), W_.ravel()], 1); n = noise3(q, freq, seed).reshape(U.shape) + fine * noise3(q, freq * 3.1, seed + 1).reshape(U.shape); Y = fn(U, W_) + lump * n
    t = tint(U, W_, n) if callable(tint) else np.asarray(tint, float); m.grid(np.stack([U, Y, W_], 2), np.stack([U, W_], 2) * ruv, skin, t, True, grime(U, W_, n) if callable(grime) else grime, flip=True); return Y


# --- the model room at the market square ---------------------------------------------------------
def ord_sample():
    """A piece of the heated floor for people to look into: 2.1 by 1.05 on a waist-high sled, every layer cut back to show the one below.
    Its little firebox is at -x, its chimney at +x, its open side towards +z."""
    m = Mesh(301); L, D = 1.05, .52; oak = lambda v=1.2: vary(m, v)
    for z in (-.40, .40):
        m.beam((-L - .08, .06, z), (L + .08, .06, z), .10, .12, tint=oak(.9), rough=.008)
        for x in (-.85, 0, .85): m.beam((x, .10, z), (x, .44, z), .09, .09, tint=oak(1.0), rough=.006)
    for x in (-.85, .85): m.beam((x, .30, -.42), (x, .30, .42), .06, .08, tint=oak(.9), rough=.005)
    for i in range(5): m.bar((0, .465, -.42 + .21 * i), (2.2, .045, .205), "oak", oak(1.1), None, .008, "x", .006, 3)
    for z, h in ((-D - .02, .22), (D + .02, .07)): m.bar((0, .49 + h / 2, z), (2.16, h, .035), "oak", oak(1.3), None, .008, "x", .004, 3)
    m.bar((L + .02, .60, 0), (.035, .22, 1.08), "oak", oak(1.3), None, .008, "z", .004, 2)
    dirt(m, -L, L, -D, D, lambda X, Z: 0 * X + .510, 19, 11, "sand", (.40, .34, .29), 12, .006, .2)
    ends = {-.36: (-.78, .80), -.12: (-.60, .80), .12: (-.78, .62), .36: (-.60, .80)}
    for z in (-.48, -.24, 0, .24, .48): bricks(m, (-.86, z - .045), (.92, z - .045), .505, 2, (0, -1), .056, .20, .09); bricks(m, (-.86, z + .045), (.92, z + .045), .505, 2, (0, 1), .056, .20, .09)
    for i in range(5): m.lathe([(.012, 0), (.03, .004), (.0002, .02)], 6, "smooth", dye("#2a211b"), (-.7 + .33 * i, .515, (-.36, .12, -.12, .36, .12)[i]))
    y0 = .617                                                                       # flat stones, then clay, then oiled paper, each a step back
    X = [-.30, .06, .40, .74, 1.02]; Z = [-.51, -.17, .17, .51]
    for i in range(4):
        for j in range(3):
            if i == 0 and j == 2: continue
            sk = m.rng.uniform(-.012, .012, 4) * (i > 0); stones(m, [[(X[i] + .006 + sk[0], y0, Z[j + 1] - .006), (X[i + 1] - .006, y0, Z[j + 1] - .006), (X[i + 1] - .006, y0, Z[j] + .006), (X[i] + .006 + sk[3], y0, Z[j] + .006)]], .034, .010, tint=GREY, var=.35, rough=.004, toward=(0, 1, 0), grime=.10)
            stones(m, [[(X[i] + .006 + sk[0], y0 - .012, Z[j + 1] - .006), (X[i + 1] - .006, y0 - .012, Z[j + 1] - .006), (X[i + 1] - .006, y0 + .022, Z[j + 1] - .006), (X[i] + .006 + sk[0], y0 + .022, Z[j + 1] - .006)]], 0, .004, tint=GREY, var=.3, toward=(0, 0, 1), grime=.1) if j == 2 or (i == 0 and j == 1) else None
            stones(m, [[(X[i] + .006 + sk[3], y0 - .012, Z[j] + .006), (X[i] + .006 + sk[0], y0 - .012, Z[j + 1] - .006), (X[i] + .006 + sk[0], y0 + .022, Z[j + 1] - .006), (X[i] + .006 + sk[3], y0 + .022, Z[j] + .006)]], 0, .004, tint=GREY, var=.3, toward=(-1, 0, 0), grime=.1) if i == 0 else None
    z = np.linspace(-.52, .52, 15); e = .20 + .05 * noise3(np.stack([z * 5, 0 * z, 0 * z], 1), 1.0, 4)
    U = np.stack([e + (1.03 - e) * t for t in (0, 0, .03, .3, .65, 1.0)]); H = np.array([-.012, .018, .030, .031, .030, .030])[:, None] + .0018 * noise3(np.stack([U.ravel() * 6, 0 * U.ravel(), np.tile(z, 6) * 6], 1), 1.0, 5).reshape(6, 15); G = np.stack([U, y0 + .034 + H, np.tile(z, (6, 1))], 2); m.grid(G, G[..., [0, 2]], "smooth", CLAY_OUT, True, .04, flip=True); m.flat([(e[-1], y0 + .02, .52), (1.03, y0 + .02, .52), (1.03, y0 + .064, .52), (e[-1], y0 + .064, .52)], (0, 0, 1), "smooth", CLAY_OUT * .95)
    e2 = .60 + .02 * noise3(np.stack([z * 9, 0 * z, 0 * z], 1), 1.0, 8); G = np.stack([np.stack([e2 + (1.03 - e2) * t, 0 * z + y0 + .067 + .002 * (t < .1), z], 1) for t in (0, .05, .5, 1.0)]); m.grid(G, G[..., [0, 2]], "smooth", dye("#a8662a", v=.95), True, 0, flip=True)
    with m.push((-1.02, .505, 0)):                                                  # the firebox: a clayed hood over a small bed of embers
        A = np.linspace(0, pi, 10); r = .20
        for x0, x1, k in ((-.20, .14, 1.0),):
            P_ = np.stack([np.stack([0 * A + x, np.maximum(np.sin(A), 0) ** .7 * (r + .06) * 1.15, np.cos(A) * (r + .08)], 1) for x in (x0, x0 + .02, x1)]); m.grid(P_, np.stack([P_[..., 0], np.repeat((A * r)[None], 3, 0)], 2), "smooth", CLAY_OUT * .82, True, .1, flip=False); m.grid(P_ * [1, .86, .82], P_[..., :2], "smooth", dye("#1a1310"), True, 0, flip=True)
            o, i_ = P_[0], P_[0] * [1, .86, .82]; m.grid(np.stack([o, i_]), np.stack([o, i_])[..., [2, 1]], "smooth", CLAY_OUT * .7, True, .3, flip=False); m.grid(np.stack([o, i_]), np.stack([o, i_])[..., [2, 1]], "smooth", CLAY_OUT * .7, True, .3, flip=True)
        m.slab((-.03, .012, 0), (.30, .02, .32), "ember", tn(), open=("-y",)); [m.tube([(-.16 + .02 * i, .035 + .02 * (i % 2), -.10 + .07 * i), (.10, .04 + .015 * i, .08 - .05 * i)], .017, 6, "bark", tn(.5)) for i in range(4)]; m.box((-.27, -.005, 0), (.18, .02, .46), "cut", GREY * .9, None, .008, "z"); m.lamp((-.10, .10, 0), .5)
    m.lathe([(.075, .60), (.065, .68), (.060, 1.25), (.078, 1.27), (.078, 1.32), (.050, 1.32), (.045, 1.2), (.0002, 1.2)], 12, "smooth", CLAY_OUT * .85, (1.0, 0, -.36), wobble=.03, grime=.2); return m

def ord_cover():
    """Sailcloth thrown over the model floor until there is somebody to show it to."""
    m = Mesh(302); U, V = np.meshgrid(np.linspace(-1.62, 1.62, 31), np.linspace(-1.02, 1.02, 21), indexing="ij"); q = np.stack([U.ravel(), 0 * U.ravel(), V.ravel()], 1); n = noise3(q, 2.4, 5).reshape(U.shape); ox, oz = np.maximum(np.abs(U) - 1.12, 0), np.maximum(np.abs(V) - .56, 0); out = np.hypot(ox, oz); a = np.arctan2(oz * np.sign(V), ox * np.sign(U) + 1e-9); fold = np.sin(np.where(ox > oz, V * 13, U * 11) + n) * np.clip(out * 3, 0, 1)
    top = .72 + .10 * np.exp(-((U + .98) / .25) ** 2) + .52 * np.exp(-(((U - 1.0) / .10) ** 2 + ((V + .36) / .10) ** 2)) * (out < .05) + .34 * np.exp(-(np.hypot(U - 1.0, V + .36) / .34) ** 1.4) - .02 * n; Y = np.where(out > 0, top - out * 1.22, top); Y = np.maximum(Y, .03 + .02 * np.abs(n)); s = np.clip(out * 3, 0, 1)
    P_ = np.stack([np.clip(U, -1.14, 1.14) + np.sign(U) * (np.minimum(ox, .5) * .16 + (.045 * fold + .03) * (ox >= oz) * s) + np.sign(U) * np.maximum(top - ox * 1.22 < .04, 0) * 0, Y, np.clip(V, -.58, .58) + np.sign(V) * (oz * .16 + (.045 * fold + .03) * (oz > ox) * s)], 2)
    m.cloth(P_, .006, "linen", dye("#b6a983", "linen"), .8, .12)
    for z in (-.35, .30): t = np.linspace(-1, 1, 25); k = np.array([np.interp(x, U[:, 0], P_[:, int((z + 1.02) / 2.04 * 20), 1]) for x in t * 1.5]); m.tube(np.stack([np.interp(t * 1.5, U[:, 0], P_[:, int((z + 1.02) / 2.04 * 20), 0]), k + .012, np.full(25, z) + .01 * np.sin(t * 9)], 1), .008, 5, "straw", dye(BURLAP, "straw"), caps=False)
    return m

def ord_desk():
    """The sales desk: a trestle under a blue cloth, ledger, bell and cash box, striped awning behind, a slate for the terms."""
    m = Mesh(303); w = P.trestle(4, 1.9, .74, .78); put(m, w, (0, 0, 0), pi / 2); b = dye(P.BLUE, "linen")
    U, V = np.meshgrid(np.linspace(-.70, .70, 15), np.linspace(0, 1, 13), indexing="ij"); L = V * 1.24 - .20; Y = np.where(L < .74, .787, .787 - (L - .74)); Z = np.where(L < .74, L - .36, .385 + .018 * np.sin(U * 11) * np.clip((L - .74) * 4, 0, 1)); hem = (np.abs(U) > .655) | (V > .95); m.cloth(np.stack([U, Y + .004, Z], 2), .006, "linen", np.where(hem[..., None], dye(P.GOLD, "linen"), b))
    m.panel([(0, -.11), (.085, 0), (0, .11), (-.085, 0)], .006, "linen", dye(P.GOLD, "linen"), (0, .555, .412))
    put(m, P.ledger(2), (.05, .795, -.02), .12); put(m, P.inkwell(3), (.38, .795, -.10)); put(m, P.chest(5, .30, .17, .20), (-.70, .782, -.08), .15)
    m.lathe([(.0002, .0), (.045, 0), (.047, .008), (.030, .02), (.024, .045), (.008, .055), (.010, .085), (.0002, .09)], 12, "brass", dye(P.BRASS, "brass"), (.74, .782, .06)); m.stone((.26, .80, .20), (.07, .04, .05), "rock", tn(.8), None, 2)
    with P.coarse(.7): a = P.awning(6, 2.1, 1.35, 2.32, .22, P.BLUE, P.CREAM, 9, .20, .07); put(m, a, (0, 0, -.18))
    for e in (-1, 1): pole(m, (e * 1.16, 0, .42), (e * 1.16, 2.16, .42), .032, 1.3); pole(m, (e * 1.16, 0, -.80), (e * 1.16, 2.46, -.80), .032, 1.3); pole(m, (e * 1.16, 2.45, -.84), (e * 1.16, 2.14, .50), .024, 1.3)
    pole(m, (-1.2, 2.17, .42), (1.2, 2.17, .42), .024, 1.3); pole(m, (-1.2, 2.46, -.80), (1.2, 2.46, -.80), .024, 1.3)
    with m.push((-1.52, 0, .18), rot_y(.35) @ rot_x(-.12)):                        # the slate on its easel; words are laid on in the game
        m.box((0, .92, 0), (.62, .78, .025), "smooth", dye("#23282a"), None, .004, "y"); [m.bar((e * .33, .74, 0), (.045, 1.52, .045), "oak", vary(m, 1.2), None, .008, "y", .004, 2) for e in (-1, 1)]; [m.bar((0, y, 0), (.70, .05, .042), "oak", vary(m, 1.2), None, .008, "x", .004, 2) for y in (.51, 1.33)]
    m.bar((-1.58, .70, -.10), (.04, 1.45, .03), "oak", vary(m, 1.0), rot_y(.35) @ rot_x(.26), .006, "y"); put(m, P.stool(5), (.15, 0, -.72)); return m

def ord_papers(full=True):
    """What lies on the desk: brochures in stacks to begin with; later a few, and a spike of signed orders beside the inkwell."""
    m = Mesh(304 + full)
    def leaflet(x, z, y, a): P.sheet(m, (x, y, z), .15, .21, a, .010, dye("#e8dcbc", v=m.rng.uniform(.88, 1.05)), 5, False)
    for k, (x, z, n) in enumerate((((-.42, .14, 16), (-.22, .20, 12), (-.40, -.14, 9), (.56, .20, 8)) if full else ((-.30, .18, 2), (.58, .20, 1)))):
        for i in range(n): leaflet(x + m.rng.uniform(-.008, .008), z + m.rng.uniform(-.008, .008), .793 + i * .0035, .1 * k + m.rng.uniform(-.06, .06))
    if not full:
        for i in range(12): P.sheet(m, (-.42 + m.rng.uniform(-.006, .006), .800 + i * .0085, -.08 + m.rng.uniform(-.006, .006)), .17, .24, m.rng.uniform(-.25, .25), .014, dye("#e9e1cb"), 6, i % 2 == 0)
        m.lathe([(.05, 0), (.05, .012), (.006, .02), (.004, .20), (.0002, .23)], 8, "iron", vary(m, 1.0), (-.42, .79, -.08)); put(m, P.letters(4, 7, .10), (.62, .79, -.10))
    return m

def faggot():
    """One of the five free bundles: split pine, tied twice."""
    m = Mesh(306); k = 0
    for ring, n in ((0, 1), (.062, 6), (.120, 11)):
        for i in range(n): a = i * tau / n + ring * 9; r = m.rng.uniform(.026, .036); L = m.rng.uniform(.27, .33); x, y = math.cos(a) * ring, math.sin(a) * ring + .155; m.tube([(x, y, -L), (x * 1.02, y, 0), (x, y, L)], [r, r * 1.05, r * .95], 5, "bark" if i % 3 else "oak", vary(m, 1.1) if i % 3 else pine(m, .8)); k += 1
    for z in (-.15, .15): m.lathe([(.150, -.012), (.158, 0), (.150, .012)], 12, "straw", dye(BURLAP, "straw"), (0, .155, z), rot_x(pi / 2))
    return m


# --- the heated floor ----------------------------------------------------------------------------
def red_panel(m, L=1.05, w=.23, t=.022):
    """One roof panel split from red pine with an axe: the grain torn along its length, thicker at one edge, silver bark on some."""
    x = np.linspace(-L / 2, L / 2, 9); z = np.linspace(-w / 2, w / 2, 7); U, W_ = np.meshgrid(x, z, indexing="ij"); o = m.rng.random() * 40; q = np.stack([U.ravel() * .9 + o, W_.ravel() * 0, W_.ravel() * 26 + o], 1); rib = noise3(q, 1.0, 5).reshape(U.shape); c = np.clip(PINE_RED * m.rng.uniform(.86, 1.12) * [1, m.rng.uniform(.95, 1.07), m.rng.uniform(.92, 1.08)], 0, 1); bend = .006 * np.sin(U * 2.2 + o); W2 = W_ + .010 * noise3(np.stack([U.ravel() * 3 + o, 0 * U.ravel(), np.sign(W_).ravel()], 1), 1.0, 7).reshape(U.shape) * (np.abs(W_) > w * .4)
    hi = t * (.75 + .35 * (W_ / w + .5)) + .0035 * rib + bend; lo = bend + .003 * rib - .001; e = [(np.stack([U, hi, W2], 2), True), (np.stack([U, lo, W2], 2), False)]
    for P_, f in e: m.grid(P_, np.stack([U + o, W_ + o], 2), "oak", c, True, 0, flip=f)
    for j, f in ((0, True), (-1, False)): S = np.stack([np.stack([U[:, j], lo[:, j], W2[:, j]], 1), np.stack([U[:, j], hi[:, j], W2[:, j]], 1)], 1); m.grid(S, S[..., :2], "oak", c * .9, True, 0, flip=not f)
    for i, f in ((0, True), (-1, False)): S = np.stack([np.stack([U[i], lo[i], W2[i]], 1), np.stack([U[i], hi[i], W2[i]], 1)], 1); m.grid(S, S[..., [2, 1]], "oak", np.clip(c * 1.2, 0, 1), True, 0, flip=f)

def ondol_panel():
    m = Mesh(311); red_panel(m); return m

def ondol_split(left=True):
    """Where Javier split them: a block with the axe in it, one log opened into leaves, red chips all round."""
    m = Mesh(312); n = 14; m.lathe([(.25, 0), (.235, .06), (.225, .36)], n, "bark", vary(m), wobble=.05, grime=.3); m.lathe([(.227, .36), (.0001, .364)], n, "smooth", dye("#a56a45", v=.8), wobble=.05); ax = Mesh(3); ax.add(P.axe(2, .78), (0, -.73, 0)); m.add(ax, (.06, .42, -.05), rot_y(2.4) @ rot_z(-1.2))
    bk = tn(.9) * [1.08, .92, .82]
    for x, y, z, a, L in ((.52, .11, -.28, .12, .98), (.50, .11, -.52, .03, 1.0), (.52, .30, -.40, .08, .95)):       # round logs, ends towards +z and -z
        with m.push((x, y, z + .55), rot_y(a)): m.tube([(0, 0, -L / 2), (.006, .004, 0), (0, 0, L / 2)], .105, 11, "bark", bk, caps=False); [m.lathe([(.104, 0), (.0002, .002)], 11, "oak", np.clip(PINE_RED * 1.15, 0, 1), (0, 0, e * L / 2), rot_x(e * pi / 2)) for e in (-1, 1)]
    for i in range(4):
        with m.push((-.62 + .05 * i, .02, .10 + .16 * i), rot_y(.35 - .12 * i) @ rot_z(.80 - .03 * i)): m.push((.42, 0, 0)); red_panel(m, .84, .21, .02); m.pop()
    for i in range(38): a, d = m.rng.uniform(0, tau), m.rng.uniform(.25, .75); m.slab((math.cos(a) * d, .006 + .004 * (i % 3), math.sin(a) * d), (m.rng.uniform(.04, .11), .006, m.rng.uniform(.012, .035)), "oak", np.clip(PINE_RED * m.rng.uniform(.9, 1.3), 0, 1), rot_y(m.rng.uniform(0, 6)) @ rot_z(m.rng.uniform(-.2, .2)))
    return m

def ondol_clay():
    """Yellow clay smoothed over the stones with a wooden float, one corner still open; the float and a bucket of clay beside the gap. 2.08 by 5.6."""
    m = Mesh(313); x = np.linspace(-1.05, 1.05, 27); t = np.concatenate([np.linspace(0, .95, 48), [.965, .98, .992, 1.0]]); n1 = lambda v, s: noise3(np.stack([v, 0 * v, 0 * v + s], 1), 1.0, 4)
    end = np.minimum(2.30 - 1.15 * np.clip(x - .10, -1, 1) ** 2 * np.sign(x - .10) + .13 * n1(x * 2.6, 3.1) + .05 * n1(x * 9, 7.7), 2.81); U, V = np.meshgrid(x, t, indexing="ij"); W_ = -2.81 + (end[:, None] + 2.81) * V; q = np.stack([U.ravel(), 0 * U.ravel(), W_.ravel()], 1); n = noise3(q, 1.6, 4).reshape(U.shape); f = noise3(q * [1, 1, .35], 9.0, 6).reshape(U.shape)
    edge = np.interp(t, [0, .95, .98, .992, 1.0], [1, 1, .8, .45, 0])[None] * np.ones(U.shape); edge = np.where((end >= 2.80)[:, None], 1.0, edge); arc = np.sin(np.hypot(U - .3 * np.sin(W_ * 1.9), (W_ * 1.7) % 1.1 - .2) * 34) * .0012; H = .104 + .020 * edge + .0035 * n * edge + arc * edge; damp = (np.clip(1 - (end[:, None] - W_) / 1.0, 0, 1) * .20 + .05 * n)[..., None]
    m.grid(np.stack([U, H, W_], 2), np.stack([U, W_], 2), "plaster", np.clip(CLAY * (1 - damp) * (1 + .05 * f[..., None]), 0, 1), True, .03, flip=True)
    m.box((-.10, .146, 1.80), (.36, .022, .12), "oak", vary(m, 1.4), rot_y(.7), .004, "x"); m.tube([(-.19, .156, 1.876), (-.185, .20, 1.87), (-.015, .20, 1.728), (-.01, .156, 1.724)], .012, 6, "oak", vary(m, 1.1))
    b = P.bucket(4); put(m, b, (.62, .11, 2.30)); m.lathe([(.125, .20), (.06, .225), (.0002, .235)], 10, "plaster", CLAY * .86, (.62, .11, 2.30), wobble=.06); return m


# --- the avenue: its end, cut open ----------------------------------------------------------------
LAYERS = [(5.00, -1.28, "soil", (.46, .38, .32)), (4.05, -1.00, "sand", (.62, .56, .46)), (3.25, -.72, "gravel", (.62, .60, .57)), (2.45, -.44, "stones", None), (1.65, -.18, "gravel", (.50, .47, .43)), (.90, -.03, "sand", (.66, .60, .50))]
rise = lambda x: np.interp(x, [0, 1.5, 3.5, 5.6], [0, .08, .24, .45])        # the land climbs beyond the end of the job
def road_walls(m, L, depth=1.28, ramp=0.0):
    """The trench's earth sides and far end: cut clean by a hamster the size of a house, drying in bands."""
    band = lambda Y: np.stack([np.interp(Y, [-1.4, -.9, -.45, -.12, .05], c) for c in ((.60, .66, .56, .44, .38), (.49, .53, .45, .35, .32), (.37, .40, .36, .29, .24))], -1)
    for e in (-1, 1):
        X = np.linspace(0, L + .25, 24); y = np.linspace(-depth, .10, 9); U, V = np.meshgrid(X, y, indexing="ij"); lo = -np.clip(X / ramp, 0, 1) * depth if ramp else np.full(24, -depth); V = lo[:, None] + (V + depth) / (depth + .10) * (.10 + rise(X)[:, None] - lo[:, None]); q = np.stack([U.ravel(), V.ravel() * 2, 0 * U.ravel() + e], 1); n = noise3(q, 1.6, 3).reshape(U.shape); Zz = e * (2.46 + .10 * (V + depth) + .05 * n); G = np.stack([U, V, Zz], 2); m.grid(G, np.stack([U, V], 2), "soil", np.clip(band(V) * (1 + .12 * n[..., None]), 0, 1), True, .10, flip=e > 0)
        for i in range(9): r = m.rng.uniform(.05, .14); x = m.rng.uniform(.6, L - .3); m.stone((x, m.rng.uniform(-.9, -.1) * (1 if not ramp else np.clip(x / ramp, .2, 1)), e * 2.50), (r * 1.4, r, r), "rock", tn(m.rng.uniform(.7, 1.2)), None, 1, .25, .4)
        for i in range(9): x = m.rng.uniform(.4, L - .2); y0 = m.rng.uniform(-.28, -.05); m.tube([(x, y0, e * 2.50), (x + m.rng.uniform(-.06, .06), y0 - .08, e * 2.44), (x + m.rng.uniform(-.1, .1), y0 - m.rng.uniform(.12, .3), e * 2.42)], [.007, .004, .001], 3, "bark", tn(.7), caps=False)
    U, V = np.meshgrid(np.linspace(-2.80, 2.80, 15), np.linspace(-depth, .52, 9), indexing="ij"); n = noise3(np.stack([U.ravel(), V.ravel() * 2, 0 * U.ravel()], 1), 1.6, 9).reshape(U.shape); m.grid(np.stack([L + .10 * (V + depth) + .05 * n, V, U], 2), np.stack([U, V], 2), "soil", np.clip(band(V) * (1 + .12 * n[..., None]), 0, 1), True, .10, flip=False)
    for e in (-1, 1):                                                                # what came out, thrown to both sides
        X = np.linspace(-.1, L + .3, 21); Z = np.array([2.50, 2.62, 2.85, 3.15, 3.5, 3.8, 4.0]); prof = np.array([.06, .16, .40, .52, .34, .10, -.05]); U, W_ = np.meshgrid(X, Z, indexing="ij"); q = np.stack([U.ravel(), 0 * U.ravel(), W_.ravel() * e], 1); n = noise3(q, 1.1, 8).reshape(U.shape) * .5 + noise3(q, 3.4, 9).reshape(U.shape) * .25; low = np.clip((U + .1) / .9, 0, 1) ** .7 if not ramp else 1.0; m.grid(np.stack([U, (prof[None] * (1 + .5 * n) + .02 * n) * low - .06 * (1 - low) + rise(U), W_ * e], 2), np.stack([U, W_], 2), "soil", np.array([.56, .46, .38]) * (1 + .15 * n[..., None]), True, .12, flip=e > 0)
        for i in range(14): r = m.rng.uniform(.05, .16); xx = m.rng.uniform(0, L); m.stone((xx, .30 + float(rise(xx)) + r * .2, e * m.rng.normal(3.15, .28)), (r * 1.5, r, r * 1.1), "rock" if i % 3 else "soil", tn(m.rng.uniform(.6, 1.2)), rot_y(m.rng.uniform(0, 6)), 2 if i % 4 == 0 else 1, .25, .4, .2)

def road_ramp():
    """The trench where it leaves the ground: Ppodong's ramp going down to 1.28, claw marks across it. Starts at x=0, 5.2 long, 5 wide."""
    m = Mesh(321); road_walls(m, 5.2, ramp=2.6); X = np.linspace(-.05, 5.25, 41); claw = lambda U: -.030 * np.abs(np.sin(U * 6.6)) ** 3
    ground_grid(m, X, np.linspace(-2.56, 2.56, 15), lambda U, W_: -np.clip(U / 2.6, 0, 1) * 1.28 + claw(U + .1 * np.sin(W_ * 1.7)) * (U > .1), "soil", (.52, .43, .36), .02, 5, .12)
    m.add(P.ladder(3, 1.9), (4.4, -1.28, 2.18), rot_x(.22)); return m

def road_cut():
    """The working end of the avenue in section: each layer runs a step further out than the one on top of it. Paving ends at x=0; 5.2 long."""
    m = Mesh(322); road_walls(m, 5.2); prev = 0.0
    for i, (x1, y, skin, t) in enumerate(LAYERS[::-1]):                              # from the top down: tops and risers
        x0 = prev - .12; prev = x1; below = LAYERS[::-1][i + 1][1] if i < 5 else y; Z = np.linspace(-2.50, 2.50, 15)
        edge = lambda W_, k=i: .05 * noise3(np.stack([W_.ravel() * 1.4, 0 * W_.ravel() + k, 0 * W_.ravel()], 1), 1.0, 4).reshape(W_.shape)
        if skin != "stones":
            U, W_ = np.meshgrid(np.array([x0, (x0 + x1) / 2, x1 - .10, x1, x1 + .10, x1 + .16]), Z, indexing="ij"); n = noise3(np.stack([U.ravel(), 0 * U.ravel() + i, W_.ravel()], 1), 3.0, 6).reshape(U.shape); fall = np.array([0, 0, 0, -.03, (below - y) * .8, below - y])[:, None]; m.grid(np.stack([U + edge(W_) * (U > x0 + .01), y + fall + .012 * n, W_], 2), np.stack([U - fall, W_], 2), skin, np.array(t), True, .06, flip=True)
        for k in range({"gravel": 34, "stones": 0, "sand": 0, "soil": 9}[skin]): r = m.rng.uniform(.035, .07) if y < -.5 else m.rng.uniform(.025, .045); x = m.rng.uniform(x0 + .15, x1 + .10); m.stone((x, y + r * .15 + (below - y) * .8 * np.clip((x - x1 + .02) / .12, 0, 1), m.rng.uniform(-2.45, 2.45)), (r * 1.4, r, r * 1.15), "cut" if k % 2 else "rock", GREY * m.rng.uniform(.75, 1.15) if k % 2 else tn(m.rng.uniform(.8, 1.4)), rot_y(m.rng.uniform(0, 6)), 1, .2, .25)
        if skin == "stones":                                                         # fist stones laid by hand, and their face
            m.flat([(x0, y - .05, -2.5), (x1 + .05, y - .05, -2.5), (x1 + .05, y - .05, 2.5), (x0, y - .05, 2.5)], (0, 1, 0), "soil", np.array([.34, .30, .26]), grime=.3); m.flat([(x1 + .05, y - .05, -2.5), (x1 + .05, y - .05, 2.5), (x1 + .05, below, 2.5), (x1 + .05, below, -2.5)], (1, 0, 0), "soil", np.array([.30, .27, .24]))
            for gx in range(4):
                for gz in range(21): r = m.rng.uniform(.105, .145); m.stone((x1 - .02 - gx * .215 + m.rng.uniform(-.03, .03), y - .035 + m.rng.uniform(-.015, .015), -2.40 + gz * .24 + m.rng.uniform(-.03, .03)), (r * 1.75, r * 1.5, r * 1.7), "rock" if (gx + gz) % 3 else "cut", tn(m.rng.uniform(.7, 1.25)) if (gx + gz) % 3 else GREY * m.rng.uniform(.75, 1.0), rot_y(m.rng.uniform(0, 6)), 2 if gx < 1 else 1, .22, .35, .15)
            for gz in range(20): r = m.rng.uniform(.11, .15); m.stone((x1 + .03, y - .19, -2.35 + gz * .245), (r * 1.4, r * 1.3, r * 1.6), "rock" if gz % 3 else "cut", tn(m.rng.uniform(.65, 1.1)) if gz % 3 else GREY * .85, rot_y(m.rng.uniform(0, 6)), 2, .22, .35, .2)
    for z in np.arange(-2.3, 2.4, .5): m.box((.20, .035, z + m.rng.uniform(-.03, .03)), (.50, .15, .46), "cut", np.clip(GREY * m.rng.uniform(.78, .98), 0, 1), rot_y(m.rng.uniform(-.03, .03)), .02, "z", .012, 1, .1)      # paving, its last row
    for z in (-1.5, .6): m.box((.98, .06, z), (.44, .12, .42), "cut", np.clip(GREY * m.rng.uniform(.85, 1.0), 0, 1), rot_y(m.rng.uniform(-.5, .5)), .02, "z", .012, 1, .1)       # two more waiting to be fitted
    for y, s, z in ((.30, -1, -2.38), (.30, 1, 2.38)):                               # a string line to lay by
        m.beam((.02, -.05, z), (.02, .42, z), .035, .035, tint=pine(m)); m.beam((4.9, -1.2, z), (4.9, .42, z), .035, .035, tint=pine(m)); m.tube(sag((.02, .36, z), (4.9, .36, z), .02, 5), .004, 4, "linen", dye("#efe8d6", "linen"), caps=False)
    m.add(P.ladder(3, 1.9), (4.5, -1.28, 2.18), rot_x(.22)); put(m, P.shovel(3), (2.9, -.72, -1.6), rot_x(.35) @ rot_z(.2)); return m

def plank_way():
    """Three scaffold boards on edge blocks: the way across an open trench, 6 long along x, 1.05 wide."""
    m = Mesh(323)
    for x in (-2.9, 2.9): m.beam((x, .05, -.62), (x, .05, .62), .14, .12, tint=vary(m, 1.0), rough=.01)
    for i in range(4): m.bar((m.rng.uniform(-.05, .05), .135, -.40 + .265 * i), (6.0, .05, .255), "oak", pine(m, .75), rot_y(m.rng.uniform(-.004, .004)), .008, "x", .016, 7, .15)
    return m

def rope_rail():
    """Two stakes and a red-flagged rope between them, 2.5 along x: keep out of the hole."""
    m = Mesh(324)
    for x in (0, 2.5): m.beam((x, -.1, 0), (x + .01, 1.0, 0), .05, .05, tint=pine(m, .85), rough=.005)
    m.tube(sag((0, .92, 0), (2.5, .92, 0), .12, 9), .009, 5, "straw", dye(BURLAP, "straw"), caps=False)
    for x in (.7, 1.3, 1.9): y = .92 - .12 * 4 * (x / 2.5) * (1 - x / 2.5); m.cloth(np.array([[[x, y, 0], [x + .02, y - .20, .02]], [[x + .10, y, 0], [x + .11, y - .16, -.02]]]), .003, "linen", dye("#b5382c", "linen"))
    return m

# --- the shield: a steel drum open at both ends, 3.8 across and four long, axis along x, front at +x -----------------
SR, SY = 1.90, 1.98                             # its radius, and how high its middle stands
def ring_pts(r, n=33, x=0.0, a0=0.0): A = np.linspace(0, tau, n) + a0; return np.stack([0 * A + x, SY + np.sin(A) * r, np.cos(A) * r], 1)

def tubeskin(m, x0, x1, r, n=32, inside=False, skin="iron", tint=None, nx=2, seams=None):
    """A cylinder round the shield's axis, each plate its own shade."""
    A = np.linspace(0, tau, n + 1); X = np.linspace(x0, x1, nx)
    P_ = np.stack([np.stack([0 * A + x, SY + np.sin(A) * r, np.cos(A) * r], 1) for x in X]); uv = np.stack([P_[..., 0], np.repeat((A * r)[None], nx, 0)], 2)
    T = np.repeat(np.array([STEEL(m, 1.5, .22) for _ in range(n // 4 + 1)])[np.minimum(np.arange(n + 1) // 4, n // 4)][None], nx, 0) if tint is None else tint
    m.grid(P_, uv, skin, T, True, .10 if not inside else .22, flip=inside, closed=True)

def sh_drum():
    """The shield: riveted plates round a drum, a cutting edge, a steel honeycomb with a round seat in it for Bangul, a deck and
    jacks for the crew, and the long levers they push it on with."""
    m = Mesh(341); x0, x1 = -2.0, 2.0
    tubeskin(m, x0, x1 - .30, SR, 32); tubeskin(m, x0, x1 - .05, SR - .05, 32, True, nx=3)
    lip = lambda x, r0, r1, s: (lambda a, b: m.grid(np.stack([a, b]), np.stack([a, b])[..., [2, 1]], "iron", STEEL(m, 1.7, .05), False, .1, flip=s < 0))(ring_pts(r0, 33, x), ring_pts(r1, 33, x))
    m.lathe([(SR - .05, x0 + .01), (SR, x0)], 32, "iron", STEEL(m, 1.7), (0, SY, 0), rot_z(-pi / 2)); m.lathe([(SR, x1 - .30), (SR + .05, x1 - .30), (SR + .05, x1 - .10), (SR - .05, x1 + .02), (SR - .05, x1 - .06)], 32, "iron", STEEL(m, 2.2, .04), (0, SY, 0), rot_z(-pi / 2))       # the cutting edge
    for x in (x0 + .06, -.66, .62): tubeskin(m, x - .07, x + .07, SR + .022, 32, tint=STEEL(m, 1.3)); [lip(x + s * .07, SR, SR + .022, -s) for s in (-1, 1)]; ang = np.linspace(0, tau, 37)[:-1]; [m.lathe([(.022, 0), (.0002, .017)], 4, "iron", STEEL(m, 1.9), (x, SY + math.sin(a) * (SR + .022), math.cos(a) * (SR + .022)), rot_x(pi / 2 - a) if True else None) for a in ang if math.sin(a) > -.86]
    for a in np.linspace(0, tau, 9)[:-1] + .2: [m.lathe([(.018, 0), (.0002, .014)], 4, "iron", STEEL(m, 1.9), (x, SY + math.sin(a) * SR, math.cos(a) * SR), rot_x(pi / 2 - a)) for x in np.concatenate([np.linspace(-1.75, -.85, 5), np.linspace(-.45, .45, 5), np.linspace(.8, 1.55, 4)])]
    for x in (-1.96, -.66, .62): m.tube(ring_pts(SR - .09, 25, x), .045, 4, "iron", STEEL(m, 1.2), caps=False)          # ribs inside
    s = .43; seat = .86; seen = set(); hx = lambda a: (s * math.cos(a), s * math.sin(a))                                   # honeycomb between seat and wall
    for i in range(-4, 5):
        for j in range(-4, 5):
            cz, cy = s * 1.5 * i, s * math.sqrt(3) * (j + i / 2); d = math.hypot(cz, cy)
            if d < seat + .02 or d > SR + .18: continue
            for k in range(6):
                a, b = hx(k * pi / 3), hx((k + 1) * pi / 3); p, q = np.array([cz + a[0], cy + a[1]]), np.array([cz + b[0], cy + b[1]]); key = tuple(np.round(((p + q) / 2) * 50).astype(int)); 
                if key in seen: continue
                seen.add(key); R_ = SR - .06; lp, lq = np.linalg.norm(p), np.linalg.norm(q)
                if lp > R_ and lq > R_: continue
                if lp > R_ or lq > R_:                                               # cut where it meets the wall
                    if lp > R_: p, q = q, p
                    t = np.linspace(0, 1, 30); q = p + (q - p) * t[np.searchsorted(np.linalg.norm(p + (q - p) * t[:, None], axis=1), R_) - 1]
                L = np.linalg.norm(q - p)
                if L < .06: continue
                mid = (p + q) / 2; ang = math.atan2(q[1] - p[1], q[0] - p[0]); m.slab((1.32, SY + mid[1], mid[0]), (.62, .028, L), "iron", STEEL(m, 1.45, .2), rot_x(-ang), "x", .12)
    P_ = np.stack([ring_pts(seat, 25, x)[:, :] for x in (1.0, 1.66)]); m.grid(P_, np.stack([P_[..., 0], np.repeat(np.linspace(0, tau * seat, 25)[None], 2, 0)], 2), "iron", STEEL(m, 1.8), True, .1, flip=True, closed=True); P_ = np.stack([ring_pts(seat + .03, 25, x) for x in (1.0, 1.66)]); m.grid(P_, np.stack([P_[..., 0], np.repeat(np.linspace(0, tau * seat, 25)[None], 2, 0)], 2), "iron", STEEL(m, 1.5), True, .1, flip=False, closed=True)
    for x in (1.0, 1.66): m.tube(ring_pts(seat + .015, 25, x), .035, 6, "iron", STEEL(m, 1.9), caps=False)
    A = np.linspace(pi * 1.12, pi * 1.88, 11); pad = np.stack([np.stack([0 * A + x, SY + np.sin(A) * r, np.cos(A) * r], 1) for x, r in ((1.02, seat - .01), (1.05, seat - .09), (1.33, seat - .11), (1.6, seat - .09), (1.64, seat - .01))]); m.grid(pad, pad[..., [0, 2]] * 1.4, "linen", dye("#7a2e3a", "linen"), True, .1, flip=True); m.grid(pad, pad[..., [0, 2]] * 1.4, "linen", dye("#7a2e3a", "linen"), True, .1, flip=False)     # her cushion
    for i in range(6): m.bar((-.62 + .02 * (i % 2), .72, -.86 + .343 * i), (2.6, .05, .33), "oak", vary(m, 1.15), None, .008, "x", .010, 4, .25)                      # the crew's deck
    for x in (-1.7, -.6, .5): m.beam((x, .66, -1.2), (x, .66, 1.2), .12, .10, tint=vary(m, .9), rough=.008)
    for a in (.62, pi - .62, pi + .42, tau - .42):                                   # four screw jacks that push against the last ring
        y, z = SY + math.sin(a) * (SR - .30), math.cos(a) * (SR - .30); m.tube([(-1.95, y, z), (-1.15, y, z)], .085, 10, "iron", STEEL(m, 1.2)); m.tube([(-2.42, y, z), (-1.95, y, z)], .045, 8, "iron", STEEL(m, 2.2)); m.lathe([(.0002, 0), (.13, 0), (.13, .05), (.05, .07)], 10, "iron", STEEL(m, 1.4), (-2.47, y, z), rot_z(-pi / 2)); [m.lathe([(.055, x), (.062, x + .012), (.055, x + .024)], 6, "iron", STEEL(m, 2.0), (-2.42, y, z), rot_z(-pi / 2)) for x in np.linspace(.03, .40, 5)]; m.slab((-1.5, y * .985 + SY * .015, z * 1.09), (.5, .16, .16), "iron", STEEL(m, 1.2))
    m.tube([(-1.55, 1.02, -1.02), (-1.55, 1.02, 1.02)], .055, 9, "iron", STEEL(m, 1.4)); [m.lathe([(.0002, -.05), (.17, -.05), (.17, .05), (.0002, .05)], 14, "iron", STEEL(m, 1.5), (-1.55, 1.02, z), rot_x(pi / 2)) for z in (-.95, .95)]
    for z, t in ((-.62, .42), (0, .36), (.62, .46)):                                  # the levers: ash poles in iron sockets, as long as a man and a half
        a = np.array([-1.55, 1.02, z]); d = np.array([-math.cos(t), math.sin(t), 0]); m.tube([a, a + d * .42], .048, 8, "iron", STEEL(m, 1.4)); m.tube([a + d * .3, a + d * 1.2, a + d * 2.25], [.036, .034, .028], 7, "oak", vary(m, 1.7)); m.tube([a + d * 2.2 + [0, 0, -.22], a + d * 2.2 + [0, 0, .22]], .024, 6, "oak", vary(m, 1.5))
    for z in (-.95, .95):                                                             # skids, and chocks that keep it from rolling
        m.beam((-2.3, .10, z), (2.1, .10, z), .24, .20, tint=vary(m, .9), rough=.014, grime=.3); [m.beam((x, .18, z * 1.16), (x, .52, z * 1.36), .16, .16, tint=vary(m, .9), rough=.01) for x in (-1.6, 0, 1.4)]
    put(m, P.lantern(4, True, clear=True, power=None), (-.8, 3.30, .5)); m.lamp((-.8, 3.1, .5), .8); return m

def sh_ring():
    """What the shield leaves behind it, one metre at a time: a ring of steel leaves on tightly woven rebar, seen from inside. x from 0 to 1."""
    m = Mesh(342); r = SR - .10; tubeskin(m, .0, 1.0, r + .035, 32, True, tint=np.repeat(np.array([STEEL(m, .95, .35) for _ in range(33)])[None], 2, 0)); tubeskin(m, .0, 1.0, r + .045, 32)
    for x in np.linspace(.06, .94, 5): m.tube(ring_pts(r - .01, 33, x), .016, 5, "iron", np.clip(STEEL(m, 1.1) * [1.12, .96, .86], 0, 1), caps=False)
    for i, a in enumerate(np.linspace(0, tau, 41)[:-1]): k = -.026 if i % 2 else .008; y, z = SY + math.sin(a) * (r - .01 + k), math.cos(a) * (r - .01 + k); m.tube([(.0, y, z), (1.0, y, z)], .014, 4, "iron", np.clip(STEEL(m, 1.1) * [1.12, .96, .86], 0, 1), caps=False)
    for x in (.02, .98): m.tube(ring_pts(r + .01, 33, x), .040, 5, "iron", STEEL(m, 1.3), caps=False)
    return m

def sh_hot(cut=False):
    """Red-hot rebar: as Bangul leaves it, one long rope of it in loops; or cut to length and still glowing."""
    m = Mesh(343 + cut)
    if not cut:
        t = np.linspace(0, 1, 46); k = t * 5.2 * tau / 2; p = np.stack([-1.5 + 2.9 * t + .34 * np.sin(k), .06 + .05 * np.abs(np.sin(k * .5)) + .42 * np.clip((t - .90) / .1, 0, 1), .30 * np.cos(k) * (1 - t * .3)], 1); m.tube(p, .032, 6, "ember", tn()); return m
    for i in range(11): a = m.rng.uniform(-.35, .35); y = .035 + .062 * (i // 4); c = np.array([m.rng.uniform(-.2, .2), y, -.36 + .22 * (i % 4) + m.rng.uniform(-.05, .05)]); d = np.array([math.cos(a), 0, math.sin(a)]) * m.rng.choice([.55, .8, 1.05]); m.tube([c - d, c + d], .027, 6, "ember", tn())
    return m

def sh_cold():
    """The same steel gone cold: rods sorted by length on bearers."""
    m = Mesh(345); [m.beam((x, .06, -.55), (x, .06, .55), .12, .12, tint=vary(m, .9), rough=.01) for x in (-.8, .8)]; rust = lambda: np.clip(STEEL(m, 1.0, .3) * [1.18, .95, .82], 0, 1)
    for i in range(26): x = m.rng.uniform(-.06, .06); z = -.46 + .083 * (i % 12) + .04 * (i // 12); m.tube([(-1.25 + x, .145 + .055 * (i // 12), z), (1.25 + x, .145 + .055 * (i // 12), z)], .026, 5, "iron", rust())
    return m

def sh_pipe():
    """The air pipe: six metres of forearm-wide metal lying on the ground, flanged every two, a chalked warning rag on it."""
    m = Mesh(346)
    for i in range(3): m.tube([(-3 + 2 * i, .115, .02 * math.sin(i * 2)), (-2 + 2 * i, .115, .02), (-1 + 2 * i, .115, .02 * math.sin(i * 2 + 2))], .10, 10, "iron", STEEL(m, 1.3, .15), caps=False)
    for i in range(4): m.lathe([(.10, -.045), (.145, -.045), (.145, .045), (.10, .045)], 12, "iron", STEEL(m, 1.5), (-3 + 2 * i + (.045 if i == 0 else -.045 if i == 3 else 0), .125, 0), rot_z(pi / 2))
    for x in (-2, 0, 2): m.stone((x + .3, .03, .11), (.16, .09, .12), "rock", tn(.8), None, 2); m.stone((x + .3, .03, -.11), (.16, .09, .12), "rock", tn(.7), None, 2)
    m.cloth(np.array([[[-.6, .23, .02], [-.6, .13, .14]], [[-.5, .23, .02], [-.5, .12, .14]], [[-.42, .22, .02], [-.42, .15, .13]]]), .003, "linen", dye("#c23b2e", "linen")); return m

def sh_face():
    """The working face: the mountain closing the gallery nine wide and nearly six high, coal shining in it, and a round bore a metre deep where the shield has eaten in. Faces -x."""
    m = Mesh(347); Y, Z = np.concatenate([[-.2], np.linspace(0, 6.1, 29)]), np.linspace(-4.7, 4.7, 40); U, V = np.meshgrid(Y, Z, indexing="ij"); d = np.hypot(U - SY, V); th = np.arctan2(U - SY, V); q = np.stack([0 * U.ravel(), U.ravel(), V.ravel()], 1)
    r = d / (SR + .06); bore = np.clip((1.08 - r) / .12, 0, 1); off, k, fix = beds(V, U, 0 * U, 61, .55); X = -off * .55 * (1 - bore) + 1.15 * bore + fbm3(q, 1.2, 62).reshape(U.shape) * .26 * (1 - .4 * bore) + noise3(q, 4.2, 63).reshape(U.shape) * .07 - .35 * np.clip(1 - U / 1.0, 0, 1) * (1 - bore)
    pull = np.clip(1 - np.abs(r - 1.02) / .16, 0, 1); U2 = SY + np.sin(th) * (d * (1 - pull) + (SR + .06) * r ** .3 * pull); V2 = np.cos(th) * (d * (1 - pull) + (SR + .06) * r ** .3 * pull)
    seam = np.exp(-((U - (1.7 + .10 * V + .25 * noise3(q, .35, 64).reshape(U.shape))) / .62) ** 4); seam = np.maximum(seam, np.exp(-((U - (4.3 + .07 * V)) / .22) ** 4) * .9)[..., None]; T = np.array([.33, .30, .27]) * (.8 + .4 * fix[..., None]); T = T * (1 - seam) + np.array([.085, .085, .095]) * seam; m.grid(np.stack([X, U2, V2], 2), np.stack([V, U], 2), "rock", T, True, .15, flip=False)
    if m.n[-1][:, 0].mean() > 0: m.n[-1] = -m.n[-1]; [arr.__setitem__(-1, arr[-1].reshape((-1, 3) + arr[-1].shape[1:])[:, ::-1].reshape(arr[-1].shape)) for arr in (m.p, m.n, m.uv, m.c, m.k)]
    hew(m, 0, 30)
    for i in range(46): z = m.rng.uniform(-4.4, 4.4); r_ = m.rng.uniform(.06, .30); c = m.rng.random() < .5; m.stone((-.45 - abs(m.rng.normal(0, .35)), r_ * .3, z), (r_ * 1.4, r_, r_ * 1.2), "rock", np.array([.09, .09, .10]) if c else tn(m.rng.uniform(.3, .6)), rot_y(m.rng.uniform(0, 6)), 1 if r_ < .16 else 2, .3, .7, .2)
    return m

def sh_plates():
    """The shield taken down and stacked: its plates leaning together, the honeycomb laid flat, bolts in a box."""
    m = Mesh(348)
    for i in range(5):
        A = np.linspace(-.42, .42, 6); P_ = np.stack([np.stack([0 * A + x, np.sin(A + pi / 2) * SR * .55 - .55 + .03, np.cos(A + pi / 2) * SR], 1) for x in (-.62, .62)])
        with m.push((.05 * i, .02, -.10 * i), rot_x(-1.10)): m.grid(P_ + [0, .06 * i, 0], P_[..., [0, 2]], "iron", STEEL(m, 1.5, .2), True, .15, flip=True); m.grid(P_ + [0, .06 * i - .02, 0], P_[..., [0, 2]], "iron", STEEL(m, 1.2, .2), True, .15, flip=False)
    put(m, P.crate(3, open_=True), (1.2, 0, .1), .3); return m

# --- the quarry: one outcrop, painted, then split ---------------------------------------------------------------
GRANITE = np.array([.66, .645, .625])
def hit(tris, O, D):
    """Where rays O + t D first meet the triangles (n,3,3); nan where they miss."""
    a, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]; h = np.cross(D, e2); d = (e1 * h).sum(1); ok = np.abs(d) > 1e-9; f = np.where(ok, 1 / np.where(ok, d, 1), 0); out = []
    for o in np.atleast_2d(O): s_ = o - a; u = f * (s_ * h).sum(1); q = np.cross(s_, e1); v = f * (q @ D); t = f * (e2 * q).sum(1); good = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4); out.append(t[good].min() if good.any() else np.nan)
    return np.array(out)

def outcrop():
    """A shoulder of granite standing out of the ground, 3.1 along z and 1.9 high, its face towards -x: worn beds, cracks, scree at its foot."""
    m = Mesh(361); L = 1.62; u = np.linspace(-1, 1, 25); X = np.sign(u) * np.abs(u) ** .9 * L; a = np.concatenate([np.linspace(-.04, .45, 17), np.linspace(.45, 1.04, 13)[1:]]); U, A = np.meshgrid(X, a, indexing="ij"); th = np.clip(A, 0, 1) * pi; c, s_ = np.cos(th), np.sin(th)
    top = np.interp(U, [-1.62, -1.35, -.7, -.1, .5, 1.1, 1.45, 1.62], [.25, 1.0, 1.62, 1.86, 1.50, 1.72, .95, .2]); D = np.interp(np.abs(U), [0, 1.1, 1.62], [1.05, .95, .35]); Z = np.sign(c) * np.abs(c) ** .62 * D; Y = np.abs(s_) ** .66 * top - .3 * (A < 0) - .3 * (A > 1); off, k, fix = beds(U * 1.6, Y * 1.5, Z, 71, .62); q = np.stack([U.ravel(), Y.ravel(), Z.ravel()], 1); fine = fbm3(q, 1.6, 72).reshape(U.shape) * .13 + noise3(q, 5.0, 73).reshape(U.shape) * .03
    n = np.stack([.25 * U / L, .45 * s_, c], 2); n /= np.linalg.norm(n, axis=2, keepdims=True); d = (off * .46 + fine) * np.clip(Y / .2 + 1, .3, 1) * np.clip((L - np.abs(U)) / .3, .3, 1); G = np.stack([U + .10 * noise3(q, 1.4, 74).reshape(U.shape), Y + fine * .4 * (s_ > .85), Z], 2) + n * d[..., None]; crest = np.clip((s_ - .78) / .16, 0, 1); G = settle(G, .7 * crest, 2); G[..., 1] += (.20 * np.round(noise3(q * [1, .2, 1], 1.7, 78) * 2.5).reshape(U.shape) / 2.5 + .05 * noise3(q, 5.0, 79).reshape(U.shape)) * crest; T = GRANITE * (.86 + .26 * fix[..., None]) * (1 + .10 * noise3(q, 2.2, 75).reshape(U.shape))[..., None]; g = np.clip(.06 + .5 * noise3(q, .9, 76).reshape(U.shape) * (s_ > .6) + .22 * crest + .25 * np.clip(1 - Y / .5, 0, 1), 0, .6); run = np.cumsum(np.concatenate([np.zeros((25, 1)), np.hypot(np.diff(Y, axis=1), np.diff(Z, axis=1))], 1), 1)
    with m.push((0, 0, 0), -pi / 2): m.grid(G, np.stack([U, run], 2), "rock", np.clip(T, 0, 1), True, g, True)
    if (m.n[-1] * (m.p[-1] - [0, .4, 0])).sum(1).mean() < 0: m.n[-1] = -m.n[-1]; [arr.__setitem__(-1, arr[-1].reshape((-1, 3) + arr[-1].shape[1:])[:, ::-1].reshape(arr[-1].shape)) for arr in (m.p, m.n, m.uv, m.c, m.k)]
    hew(m, 0, 36); scree(m, [(m.rng.uniform(-1.3, 1.3), .02, m.rng.choice([-1, 1]) * m.rng.uniform(1.0, 1.8), m.rng.uniform(.08, .34)) for _ in range(12)] + [(-1.15 - abs(m.rng.normal(0, .25)), .02, m.rng.uniform(-1.4, 1.4), m.rng.uniform(.07, .26)) for _ in range(20)]); return m

def outcrop_marks():
    """Red paint on that rock: a line to split along, a cross at each place the sword goes in, a number."""
    r = STAY_("outcrop", outcrop); T = r.arrays()[0].reshape(-1, 3, 3); m = Mesh(362); red = dye("#b8382a", "paint")
    def stroke(pts, w=.05):
        c = []; pts = np.asarray(pts, float); n = max(2, int(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() / .06)); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); t = np.linspace(0, d[-1], n + 1); P_ = np.stack([np.interp(t, d, pts[:, i]) for i in (0, 1)], 1); g = np.gradient(P_, axis=0); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9); side = np.stack([-g[:, 1], g[:, 0]], 1); k = w / 2 * (1 + .35 * noise3(np.stack([t * 9, 0 * t, 0 * t + w], 1), 1.0, 3))[:, None]
        G = []
        for e in (-1, 1): q = P_ + side * k * e; x = -4 + hit(T, np.column_stack([np.full(len(q), -4.0), q[:, 1], q[:, 0]]), np.array([1.0, 0, 0])); G.append(np.column_stack([x - .014, q[:, 1], q[:, 0]]))
        G = np.stack(G); ok = np.isfinite(G[..., 0]).all(0)
        for i in range(n):
            if ok[i] and ok[i + 1] and abs(G[:, i, 0] - G[:, i + 1, 0]).max() < .16: q = G[:, i:i + 2]; m.flat([q[0, 0], q[0, 1], q[1, 1], q[1, 0]], (-1, 0, 0), "paint", red)
    for z in np.arange(-.75, .80, .30): stroke([(z, 1.02 + .05 * math.sin(z * 4)), (z + .17, 1.02 + .05 * math.sin(z * 4 + .6))], .035)
    for z, y in ((-.62, .62), (0, .60), (.62, .64), (-.32, 1.36), (.36, 1.34)): stroke([(z - .09, y - .09), (z + .09, y + .09)], .042); stroke([(z - .09, y + .09), (z + .09, y - .09)], .042)
    A = np.linspace(0, tau, 14); stroke([(math.cos(a) * .19, .60 + math.sin(a) * .19) for a in A], .03); return m

def outcrop_split():
    """The same rock a breath later: let go along the paint, bright new faces with half of each bore in them, the weathered skin still on their backs, chips over everything."""
    m = Mesh(363); fresh = lambda v=1.0: np.clip(np.array([.755, .735, .70]) * v * m.rng.uniform(.92, 1.06), 0, 1)
    def lump(at, size, yaw, tip=0.0, bores=3):
        """A block: true where it split, rough and brown where it was the outside of the rock."""
        x, y, z = np.asarray(size, float) / 2
        with m.push(at, rot_y(yaw) @ rot_z(tip)):
            for f, (O, A_, B_) in enumerate((((-x, 0, 0), (0, 0, z), (0, y, 0)), ((0, 0, z), (x, 0, 0), (0, y, 0)), ((0, 0, -z), (-x, 0, 0), (0, y, 0)), ((x, 0, 0), (0, 0, -z), (0, y, 0)), ((0, y, 0), (x, 0, 0), (0, 0, -z)))):
                rough = f in (3, 4); U, V = np.meshgrid(np.linspace(-1, 1, 6 if rough else 4), np.linspace(-1, 1, 6 if rough else 4), indexing="ij"); n_ = np.cross(np.asarray(A_, float), np.asarray(B_, float)); n_ = unit(n_); G = np.asarray(O, float) + U[..., None] * np.asarray(A_, float) + V[..., None] * np.asarray(B_, float); w = G.reshape(-1, 3) + np.asarray(at, float) * 3; e = np.minimum(1 - np.abs(U), 1 - np.abs(V)); h_ = noise3(w, 2.6, 5).reshape(U.shape) * (.11 if rough else .022) + noise3(w, 7.0, 6).reshape(U.shape) * (.03 if rough else .008) - .035 * (e < .01); G = G + n_ * h_[..., None]; m.grid(G, np.stack([(G * unit(A_)).sum(2), (G * unit(B_)).sum(2)], 2), "rock" if rough else "cut", GRANITE * .9 if rough else fresh(), True, .25 if rough else .03, flip=False)
            for q in np.linspace(-z + .18, z - .18, bores) if bores else (): m.slab((-x + .010, y * .30, q), (.03, y * 1.3, .036), "cut", GRANITE * .72)
    for a in (((.52, .55, -.66), (1.15, 1.10, 1.22), .10, 0, 4), ((.60, .46, .74), (1.02, .92, 1.15), -.16, 0, 3), ((-.62, .36, -.40), (.92, .72, 1.0), .42, .07, 3), ((-.75, .30, .85), (.78, .60, .70), -.62, -.12, 0), ((.40, 1.36, -.42), (.80, .56, .95), .34, .06, 3)): lump(*a)
    for x, z, r, a in ((-1.25, .15, .42, .3), (1.25, -.1, .7, 1.0), (.1, 1.5, .40, 2.0), (-1.1, -1.2, .34, .8)): m.stone((x, r * .3, z), (r * 1.5, r, r * 1.2), "cut" if r < .5 else "rock", fresh() if r < .5 else GRANITE, rot_y(a) @ rot_x(.3), 3, .35, .5)
    for i in range(80): a = m.rng.uniform(0, tau); d = m.rng.uniform(.5, 2.1); r = m.rng.uniform(.03, .15) * (1.5 - d * .4); r > .05 and m.stone((-.35 + math.cos(a) * d, r * .25, math.sin(a) * d), (r * 1.6, r * .8, r * 1.2), "cut" if i % 3 else "rock", fresh(.98) if i % 3 else GRANITE, rot_y(m.rng.uniform(0, 6)), 1, .35, .5)
    return m

def paint_pot():
    """The jar of red paint and the brush laid across it."""
    m = Mesh(364); m.lathe([(.0002, 0), (.10, 0), (.13, .06), (.13, .16), (.095, .22), (.105, .24), (.085, .24), (.08, .20), (.0002, .20)], 14, "clay", tn(1.2)); m.lathe([(.082, .205), (.0002, .207)], 12, "smooth", dye("#a02a20")); m.tube([(-.17, .255, .02), (.06, .25, -.01)], .011, 6, "oak", vary(m, 1.5)); m.tube([(.06, .25, -.01), (.12, .245, -.02), (.17, .22, -.02)], [.014, .022, .004], 6, "smooth", dye("#a02a20")); [m.slab((x, .004, z), (.04, .003, .03), "smooth", dye("#a02a20"), rot_y(x * 9)) for x, z in ((.2, .1), (.12, .16), (.26, -.04))]; return m


# --- the icehouse: its pit, its floor, its first course, its insulation --------------------------------------------
def ice_pit():
    """What Ppodong dug and threw up: banks of raw earth round the place on three sides, cut clean within, a way in at the front."""
    m = Mesh(371); X = np.unique(np.concatenate([np.linspace(-8.5, -5.6, 11), [-5.55, -5.5, 5.5, 5.55], np.linspace(5.6, 8.5, 11), np.linspace(-5.2, 5.2, 14)])); Z = np.unique(np.concatenate([np.linspace(-9.4, -6.6, 10), [-6.55, -6.5, 6.2, 6.25], np.linspace(6.3, 7.5, 6), np.linspace(-6, 6, 17)])); U, V = np.meshgrid(X, Z, indexing="ij")
    q = np.stack([U.ravel(), 0 * U.ravel(), V.ravel()], 1); n = noise3(q, .55, 5).reshape(U.shape); f = noise3(q, 1.9, 6).reshape(U.shape); dx, db, df = np.abs(U) - 5.5, -6.5 - V, (V - 6.2) * 2.2; d = np.maximum(np.maximum(dx, db), df); corner = np.where((dx > 0) & (db > 0), np.hypot(dx, db), d); h = np.interp(corner, [0, .06, .35, .8, 1.25, 2.1, 2.75], [.0, .55, 1.62, 1.92, 1.60, .55, -.10]) * (1 + .10 * n) + .05 * f * (d > .1); front = np.clip((V - 5.2) / 1.2, 0, 1); h = h * (1 - front * .55) * np.where((np.abs(U) < 5.4) & (V > 6), np.clip((np.abs(U) - 2.5) / 1.2, 0, 1), 1); h = np.where(d <= 0, -.3, h); cut = np.clip(1 - d / .4, 0, 1)[..., None]; band = np.array([.60, .50, .42]) * (1 - cut) + np.where((h % .55 < .12)[..., None], np.array([.70, .60, .50]), np.array([.50, .40, .34])) * cut
    ok = d > -.02; G = np.stack([U, h, V], 2); keep = ok[:-1, :-1] | ok[1:, :-1] | ok[1:, 1:] | ok[:-1, 1:]; du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1); N = -np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9); T = np.clip(band * (1 + .16 * f[..., None]), 0, 1); c = lambda A: (A[:-1, :-1][keep], A[1:, :-1][keep], A[1:, 1:][keep], A[:-1, 1:][keep]); tri = lambda A: (lambda a, b, c_, d_: np.concatenate([np.stack([a, c_, b], 1), np.stack([a, d_, c_], 1)]))(*c(A)); side = (dx >= np.maximum(db, df)); m.tris(tri(G), tri(N), tri(np.stack([U + np.where(side, np.sign(U) * h * -1.2, 0), V + np.where(side, 0, h * 1.2)], 2)), "soil", tri(T).reshape(-1, 3), .12)
    for i in range(50): a = m.rng.uniform(0, 3); e = m.rng.choice([-1, 1]); r = m.rng.uniform(.06, .24); x, z = (e * m.rng.uniform(6.0, 7.8), m.rng.uniform(-8, 6)) if a < 2 else (m.rng.uniform(-7, 7), m.rng.uniform(-8.6, -7.1)); hh = float(np.interp(max(abs(x) - 5.5, -6.5 - z), [0, .35, .8, 1.25, 2.1, 2.75], [0, 1.62, 1.92, 1.6, .55, -.1])); m.stone((x, hh, z), (r * 1.5, r, r * 1.2), "rock" if i % 3 else "soil", tn(m.rng.uniform(.6, 1.2)), rot_y(m.rng.uniform(0, 6)), 2 if r > .17 else 1, .25, .5, .2)
    for x in (-4.6, -2.3, 0, 2.3, 4.6): m.beam((x, 0, -6.44), (x, 1.75, -6.62), .12, .12, tint=pine(m, .7), rough=.01)
    for e in (-1, 1):
        for z in (-4.8, -1.6, 1.6, 4.6): m.beam((e * 5.46, 0, z), (e * 5.62, 1.7, z), .12, .12, tint=pine(m, .7), rough=.01)
        for y in (.45, .95, 1.45): m.bar((e * (5.50 + .09 * y), y, 0), (.05, .26, 12.2), "oak", pine(m, .6), rot_z(-e * .09), .01, "z", .02, 8, .35)
    for y in (.45, .95, 1.45): m.bar((0, y, -6.50 - .09 * y), (10.6, .26, .05), "oak", pine(m, .6), rot_x(-.09), .01, "x", .02, 8, .35)
    return m

def ice_dirt():
    """The bottom of the pit before anyone has levelled it: 11 by 12.8, clods and claw marks."""
    m = Mesh(372); ground_grid(m, np.linspace(-5.56, 5.56, 29), np.linspace(-6.56, 6.5, 33), lambda U, V: .035 - .02 * np.abs(np.sin(V * 4.2 + .6 * np.sin(U))) ** 3, "soil", lambda U, V, n: np.array([.50, .41, .35]) * (1 + .16 * n[..., None]), .026, 5, .15)
    for i in range(40): r = m.rng.uniform(.04, .17); m.stone((m.rng.uniform(-5.2, 5.2), .05, m.rng.uniform(-6.2, 6.2)), (r * 1.5, r, r * 1.2), "rock" if i % 3 else "soil", tn(m.rng.uniform(.6, 1.1)), rot_y(m.rng.uniform(0, 6)), 2, .25, .5, .2)
    return m

def ice_floor():
    """A third of the icehouse floor: flags bedded in lime, falling to a gap left down the middle for the drain. 8.4 by 4.1."""
    m = Mesh(373); Q = []; hgt = lambda x: .085 + .045 * abs(x) / 4.2
    ground_grid(m, np.linspace(-4.22, 4.22, 13), np.linspace(-2.06, 2.06, 7), lambda U, V: .068 + .045 * np.abs(U) / 4.2 - .05 * (np.abs(U) < .2), "plaster", (.52, .50, .46), .006, 3, .2)
    for e in (-1, 1):
        X = e * np.array([.19, 1.15, 2.2, 3.2, 4.2])
        for a, b in zip(X[:-1], X[1:]): z = split(m.rng, -2.04, 2.04, m.rng.uniform(.8, 1.2)); Q += [[(a + e * .008, hgt(a), q - .008), (b - e * .008, hgt(b), q - .008), (b - e * .008, hgt(b), p + .008), (a + e * .008, hgt(a), p + .008)] for p, q in zip(z[:-1], z[1:])]
    stones(m, Q, .016, .016, "cut", GREY * .80, .34, lambda p: np.clip(.18 + .35 * noise3(p, 1.1, 4), 0, .6), .005, (0, 1, 0), .05); return m

def ice_gutter():
    """Four metres of the drain that runs down the middle: cut stone, its lid on for half the way."""
    m = Mesh(374); z = split(m.rng, -2.04, 2.04, .8)
    for a, b in zip(z[:-1], z[1:]):
        for e in (-1, 1): m.bar((e * .125, .085, (a + b) / 2), (.08, .10, b - a - .012), "cut", np.clip(GREY * 1.12 * m.rng.uniform(.92, 1.06), 0, 1), None, .012, "z", .004, 1, .1)
        m.box((0, .058, (a + b) / 2), (.18, .02, b - a), "cut", GREY * .7, None, .004, "z", grime=.4)
        if a < .3: m.bar((0, .148, (a + b) / 2), (.34, .05, b - a - .02), "cut", np.clip(GREY * 1.18 * m.rng.uniform(.92, 1.06), 0, 1), rot_y(m.rng.uniform(-.02, .02)), .014, "z", .005, 1, .08); [m.slab((0, .1745, (a + b) / 2 + q), (.13, .004, .022), "smooth", dye("#0d0e0d")) for q in (-.12, 0, .12)]
    return m

def ice_course(k):
    """The walls to a metre, in three goes: the back, the left with half the front, the right with the other half. Straw and clay between their two skins."""
    m = Mesh(375 + k); h = 1.0; g = weather(0, (), .6, .9); o = dict(grime=g, tint=GREY); T = lambda x0, x1, z0, z1: cap(m, x0, x1, z0, z1, h, 1.1, grime=.12, tint=GREY); wall = lambda x0, x1, z0, z1, s: block(m, x0, x1, 0, h, z0, z1, .46, 1.15, s, **o)
    if k == 0: wall(-OX, OX, -OZ, -OZ + .36, "zZ"); wall(-IX, IX, -IZ - .3, -IZ, "Zz"); T(-OX, OX, -OZ, -OZ + .36); T(-IX, IX, -IZ - .3, -IZ); return m
    e = -1 if k == 1 else 1; a, b = sorted((e * OX, e * (OX - .36))); wall(a, b, -OZ + .36, OZ, "X" if e > 0 else "x"); T(a, b, -OZ + .36, OZ); a, b = sorted((e * IX, e * (IX + .36))); wall(a, b, -IZ, IZ, "x" if e > 0 else "X"); T(a, b, -IZ, IZ)
    a, b = sorted((e * 1.6, e * OX)); wall(a, b, IZ - .02, OZ, "Zz" + ("x" if e > 0 else "X")); T(a, b, IZ, OZ); a, b = sorted((e * (IX + .36), e * (OX - .36))); straw(m, a, b, -IZ, IZ, h - .10); return m

def ice_daub():
    """One bay packed: husks, straw and sawdust in lime clay, trowelled between two ribs, 1.86 along z and 1.42 high, its face towards -x at x=0."""
    m = Mesh(378); U, V = np.meshgrid(np.linspace(-.93, .93, 13), np.linspace(.0, 1.42, 10), indexing="ij"); q = np.stack([U.ravel(), V.ravel(), 0 * U.ravel()], 1); n = noise3(q, 2.6, 4).reshape(U.shape); f = noise3(q, 7.0, 5).reshape(U.shape); e = np.minimum(np.minimum(.93 - np.abs(U), 1.42 - V) / .10, 1); X = -.02 - .075 * np.sqrt(np.clip(e, 0, 1)) - .014 * n - .006 * f; m.grid(np.stack([X, V, U], 2), np.stack([U, V], 2), "smooth", np.clip(np.array([.60, .54, .42]) * (1 + .10 * n[..., None]), 0, 1), True, .06, flip=False)
    if (m.n[-1][:, 0]).mean() > 0: m.n[-1] = -m.n[-1]; [arr.__setitem__(-1, arr[-1].reshape((-1, 3) + arr[-1].shape[1:])[:, ::-1].reshape(arr[-1].shape)) for arr in (m.p, m.n, m.uv, m.c, m.k)]
    for i in range(70): a = m.rng.uniform(0, pi); c = np.array([-.106, m.rng.uniform(.08, 1.32), m.rng.uniform(-.84, .84)]); d = np.array([0, math.sin(a), math.cos(a)]) * m.rng.uniform(.03, .09); w = np.array([0, d[2], -d[1]]); w = w / np.linalg.norm(w) * .004; m.flat([c - d - w, c + d - w, c + d + w - [.006, 0, 0], c - d + w - [.006, 0, 0]], (-1, 0, 0), "straw", np.array([.62, .58, .42]) * m.rng.uniform(.8, 1.15))
    return m

def ice_skin():
    """A third of the vault under its waterproof coat of lime clay, 4.1 along z, ragged where the trowel stopped."""
    m = Mesh(379); A = np.linspace(VA + .03, pi - VA - .03, 23); Z = np.concatenate([[-2.06, -1.98], np.linspace(-1.6, 1.6, 7), [1.98, 2.06]]); U, V = np.meshgrid(A, Z, indexing="ij"); q = np.stack([U.ravel() * 5, V.ravel(), 0 * U.ravel()], 1); n = noise3(q, .9, 5).reshape(U.shape); f = noise3(q, 3.1, 8).reshape(U.shape); edge = np.abs(V) > 2.0; r = VR + .565 + .03 * n + .018 * f - .09 * edge; V2 = V + np.where(np.abs(V) > 1.9, .16 * noise3(q * [1.4, 0, 0] + [0, 3, 0], 1.0, 9).reshape(U.shape), 0); m.grid(np.stack([np.cos(U) * r, VC + np.sin(U) * r, V2], 2), np.stack([U * 5, V], 2), "smooth", np.clip(np.array([.58, .52, .43]) * (1 + .12 * n[..., None]), 0, 1), True, .10, flip=True); return m

def ice_tray():
    """A mould for ice cut from left-over granite, like a very large ice tray: two cells, bedded with straw."""
    m = Mesh(380); t = lambda: np.clip(GREY * 1.05 * m.rng.uniform(.92, 1.06), 0, 1)
    for e in (-1, 1): m.box((0, .16, e * .385), (1.0, .32, .08), "cut", t(), None, .014, "x", .004, 1, .1, open=("-y",)); m.box((e * .46, .16, 0), (.08, .32, .70), "cut", t(), None, .014, "z", .004, 1, .1, open=("-y",))
    m.box((0, .15, 0), (.07, .28, .70), "cut", t(), None, .012, "z", .003, 1, .1, open=("-y",)); m.slab((0, .03, 0), (.96, .05, .76), "cut", GREY * .8); [m.slab((x, .07, 0), (.36, .02, .66), "straw", (.60, .57, .46)) for x in (-.235, .235)]; return m

def ice_tray_top():
    """The two sheets of water (or young ice) in that mould."""
    m = Mesh(381); [m.flat([(x - .19, .265, .345), (x + .19, .265, .345), (x + .19, .265, -.345), (x - .19, .265, -.345)], (0, 1, 0), "smooth") for x in (-.235, .235)]; return m

def ice_bale():
    """A bale of straw, as the icehouse's lanterns show it."""
    m = P.hay_bale(3); return m

def ice_tools():
    """Sacks of husk and sawdust, a barrow of lime clay, a shovel: what the packing is mixed from. Laid out round (-1.5, 0) in the store."""
    m = Mesh(383)
    with P.coarse(.8): put(m, P.wheelbarrow(3, "earth"), (-.75, .03, .25), 2.4); put(m, P.sack(3, state="open", fill="grain"), (-1.45, .03, -2.7), .3); put(m, P.sack(5), (-1.95, .03, -3.2), 1.0); put(m, P.sack(6, state="slumped"), (-1.1, .03, -3.3), 2.0); put(m, P.shovel(4), (-1.6, -.12, .95), rot_x(.2))
    return m

def sod_stack():
    """Cut turf and a basket of thorn seed, waiting to go on the roof."""
    m = Mesh(382)
    for i, (x, y, z, a) in enumerate(((-.3, .07, 0, .1), (.28, .07, .05, -.05), (-.05, .21, .02, .2), (.75, .07, -.15, .5), (-.1, .35, .0, -.1))):
        with m.push((x, y, z), rot_y(a)): m.box((0, -.015, 0), (.54, .10, .42), "soil", np.array([.46, .38, .32]), None, .02, "x", .018, 3, .2); U, V = np.meshgrid(np.linspace(-.29, .29, 7), np.linspace(-.23, .23, 6), indexing="ij"); q = np.stack([U.ravel() + i, 0 * U.ravel(), V.ravel()], 1); m.grid(np.stack([U, .045 + .016 * noise3(q, 9, 3).reshape(U.shape) - .03 * ((np.abs(U) > .27) | (np.abs(V) > .21)), V], 2), np.stack([U, V], 2), "grass", np.array([.46, .47, .38]), True, .1, flip=True)
    put(m, P.basket(6, .17, .16, None, True), (.25, 0, .55)); heap(m, (.25, .08, .55), .15, .08, "crust", dye("#7d6238", "crust"), 10, 5); return m


# --- Ruperlan's traps -------------------------------------------------------------------------------------------
DARKSTONE = GREY * .74
def slot_wall():
    """One of three that shut the passage: black dressed stone, iron-lipped slots in two rows, arrow points in them with something green on the steel. 1.55 along z, faces -x."""
    m = Mesh(391); g = weather(0, (), .5, .8); block(m, -.26, .26, 0, 2.18, -.775, .775, .40, .62, "xXzZ", tint=DARKSTONE, grime=g); m.box((0, 2.26, 0), (.66, .17, 1.62), "cut", DARKSTONE * 1.08, None, .03, "z", .008, 2, .3)
    for y in (.92, 1.52):
        for z in (-.40, 0, .40):
            m.slab((-.275, y, z), (.03, .30, .20), "iron", STEEL(m, 1.0)); m.slab((-.293, y, z), (.008, .20, .055), "smooth", dye("#050505")); rivets(m, [(-.291, y + a * .125, z + b * .075) for a in (-1, 1) for b in (-1, 1)], "-x", .012); m.tube([(-.20, y, z), (-.345, y, z)], .009, 5, "oak", vary(m, 1.0)); m.lathe([(.020, 0), (.015, .03), (.0002, .085)], 4, "iron", np.array([.36, .52, .28]), (-.34, y, z), rot_z(pi / 2))
    return m

def slot_broken():
    """The same after the shovel: a stump, its courses torn, stones and bent iron and snapped arrows all over the floor before it."""
    m = Mesh(392); g = weather(0, (), .5, .8); block(m, -.26, .26, 0, .36, -.775, .775, .36, .62, "xXzZ", top=True, tint=DARKSTONE, grime=g); [dressed(m, (x, y, z), (.44, .36, w), tint=DARKSTONE, yaw=a, rough=.02) for x, y, z, w, a in ((.02, .54, -.55, .40, .1), (.05, .52, .60, .30, -.3))]
    for i in range(16): r = m.rng.uniform(.16, .36); a = m.rng.uniform(-1.3, 1.3); d = m.rng.uniform(.35, 1.0); m.box((-.20 - math.cos(a) * d * (1 if i % 4 else -.7), r * .32, math.sin(a) * d * .95), (r * 1.4, r * .75, r), "cut", np.clip(DARKSTONE * m.rng.uniform(.9, 1.25), 0, 1), rot_y(m.rng.uniform(0, 6)) @ rot_x(m.rng.uniform(-.5, .5)) @ rot_z(m.rng.uniform(-.4, .4)), .02, None, .02, 1, .1)
    for i in range(46): r = m.rng.uniform(.03, .11); a = m.rng.uniform(0, tau); d = m.rng.uniform(.2, 1.3); m.stone((-.25 + math.cos(a) * d, r * .3, math.sin(a) * d * .9), (r * 1.5, r * .8, r), "cut", DARKSTONE * m.rng.uniform(.8, 1.4), rot_y(m.rng.uniform(0, 6)), 1, .3, .7)
    for i in range(9): a = m.rng.uniform(0, tau); c = np.array([-.5 + m.rng.uniform(-.5, .3), .03 + .02 * (i % 3), m.rng.uniform(-.8, .8)]); L = m.rng.uniform(.10, .30); d = np.array([math.cos(a), 0, math.sin(a)]); m.tube([c, c + d * L], .008, 5, "oak", vary(m, 1.3)); (m.lathe([(.018, 0), (.014, .03), (.0002, .08)], 4, "iron", np.array([.36, .52, .28]), c + d * L, np.column_stack([unit(np.cross(d, [0, 0, 1.0]) + [0, 1e-3, 0]), d, unit(np.cross(unit(np.cross(d, [0, 0, 1.0]) + [0, 1e-3, 0]), d))])) if i % 2 else None)
    for i in range(3): m.slab((-.55 - .2 * i, .03, -.5 + .5 * i), (.20, .02, .28), "iron", STEEL(m, 1.0), rot_y(i * 1.3) @ rot_z(.12)); m.slab((-.55 - .2 * i, .043, -.5 + .5 * i), (.19, .006, .05), "smooth", dye("#050505"), rot_y(i * 1.3) @ rot_z(.12))
    return m

def steel_wall():
    """The wall that drops: riveted steel nine and a half wide and 5.6 high in the plane x=0, its face towards +x, teeth along its foot, still scraping dust off its rails."""
    m = Mesh(393); zs = np.linspace(-4.75, 4.75, 6); ys = np.array([0, 1.35, 2.7, 4.05, 5.6])
    for a, b in zip(zs[:-1], zs[1:]):
        for c, d in zip(ys[:-1], ys[1:]):
            t = dye("#767c82", "plaster", m.rng.uniform(.75, 1.1)); m.slab((0, (c + d) / 2, (a + b) / 2), (.10 + m.rng.uniform(-.006, .006), d - c - .012, b - a - .012), "plaster", t, None, "y", .25); k = [(q, w) for q in np.linspace(a + .09, b - .09, 4) for w in (c + .08, d - .08)] + [(q, w) for w in (c + .5, d - .5) for q in (a + .09, b - .09)]; rivets(m, [(.052, w, q) for q, w in k], "x", .026)
    for z in zs[1:-1]: m.box((.075, 2.8, z), (.06, 5.6, .16), "iron", STEEL(m, 1.6), None, .012, "y", .003, 3)
    for y in (1.35, 4.05): m.box((.08, y, 0), (.07, .20, 9.4), "iron", STEEL(m, 1.6), None, .012, "z", .003, 4); rivets(m, [(.117, y, z) for z in np.linspace(-4.5, 4.5, 22)], "x", .030)
    for i in range(24): z = -4.55 + 9.1 / 23 * i; m.lathe([(.075, .16), (.0002, -.14)][::-1], 4, "iron", STEEL(m, 1.5), (0, .0, z))
    for i in range(14): z, y, L, a = m.rng.uniform(-4, 4), m.rng.uniform(.6, 2.6), m.rng.uniform(.3, 1.2), m.rng.uniform(-.5, .5); m.slab((.0525, y, z), (.004, .012, L), "iron", STEEL(m, 3.0), rot_x(a))
    for i in range(40): r = m.rng.uniform(.03, .14); m.stone((m.rng.choice([-1, 1]) * m.rng.uniform(.1, .5), r * .3, m.rng.uniform(-4.4, 4.4)), (r * 1.4, r * .8, r), "rock", tn(m.rng.uniform(.4, .8)), rot_y(m.rng.uniform(0, 6)), 1, .3, .7)
    return m

def gas_vent():
    """A grate in the roof with a throat of brass: where the sweet smell comes from. Hangs down from y=0."""
    m = Mesh(394); m.box((0, -.05, 0), (.86, .10, .86), "iron", STEEL(m, 1.0), None, .02, "x"); m.slab((0, -.104, 0), (.66, .01, .66), "smooth", dye("#040504")); [m.bar((-.27 + .09 * i, -.125, 0), (.022, .03, .70), "iron", STEEL(m, 1.5), rot_z(.5), .004, "z") for i in range(7)]; m.lathe([(.05, -.30), (.13, -.22), (.10, -.14), (.10, -.10)][::1], 12, "brass", dye("#8d6a3a", "brass")); m.lathe([(.048, -.295), (.03, -.24), (.0002, -.24)], 10, "smooth", dye("#040504")); m.tube([(.40, -.05, 0), (.8, .02, 0), (1.3, .3, 0)], .05, 7, "brass", dye("#8d6a3a", "brass"), caps=False); return m

def dig_hole():
    """The way out: a shaft with its spoil thrown up all round, going down under the steel; a shovel stuck in the heap."""
    m = Mesh(395); R = np.array([0, .30, .42, .52, .66, .85, 1.1, 1.4, 1.7]); H = np.array([.030, .032, .06, .22, .42, .50, .34, .12, -.05]); A = np.linspace(0, tau, 23); U, B = np.meshgrid(np.arange(9), A, indexing="ij"); q = np.stack([np.cos(B.ravel()) * R[U.ravel()] * 2, np.sin(B.ravel()) * R[U.ravel()] * 2, 0 * B.ravel()], 1); n = noise3(q, 1.1, 5).reshape(U.shape); n[:, -1] = n[:, 0]; r = R[U] * (1 + .12 * n * (U > 1)); Y = H[U] * (1 + .35 * n); dark = np.array([.02, .03, .10, .45, .9, 1, 1, 1, 1])[U][..., None]; m.grid(np.stack([r * np.cos(B), Y, r * np.sin(B)], 2), np.stack([r * np.cos(B), r * np.sin(B)], 2), "soil", np.array([.46, .37, .30]) * dark, True, .1, flip=True)
    for i in range(34): a = m.rng.uniform(0, tau); d = m.rng.uniform(.6, 1.6); s_ = m.rng.uniform(.04, .16); m.stone((math.cos(a) * d, float(np.interp(d, R, H)) + s_ * .1, math.sin(a) * d), (s_ * 1.4, s_, s_), "rock" if i % 2 else "soil", tn(m.rng.uniform(.4, .9)), rot_y(m.rng.uniform(0, 6)), 1, .3, .6)
    put(m, P.shovel(6), (-.75, .32, .75), rot_x(.3) @ rot_z(-.25)); return m


# --- the prison behind the wall, the lever, the steel chest ----------------------------------------------------------
def prison_front():
    """Two cells cut in the rock, 5.3 wide and 2.95 high, front towards +z at z=0: dressed jambs and a long lintel, a rail for the
    sliding panels, straw and a bucket in the dark."""
    m = Mesh(401); g = weather(0, (2.3,), .5, .7); d = -1.25
    for a, b, s_ in ((-2.65, -2.12, "xXZ"), (-.26, .26, "xXZ"), (2.12, 2.65, "xXZ")): block(m, a, b, 0, 2.30, -.62, 0, .42, .5, s_, tint=DARKSTONE * 1.05, grime=g)
    block(m, -2.65, 2.65, 2.30, 2.95, -.62, .04, .33, 1.1, "xXZ", top=True, tint=DARKSTONE * 1.12, grime=.3); m.box((0, 2.32, .12), (8.4, .10, .05), "iron", STEEL(m, 1.2), None, .01, "x", .003, 5); [m.slab((x, 2.36, .06), (.10, .16, .12), "iron", STEEL(m, 1.0)) for x in (-2.4, 0, 2.4)]
    for e in (-1, 1):
        x0, x1 = sorted((e * .24, e * 2.14)); U, V = np.meshgrid(np.linspace(x0, x1, 9), np.linspace(0, 2.34, 9), indexing="ij"); n = noise3(np.stack([U.ravel(), V.ravel(), 0 * U.ravel()], 1), 1.6, 5).reshape(U.shape); m.grid(np.stack([U, V, d + .10 * n], 2), np.stack([U, V], 2), "rock", tn(.7), True, .3)
        for x, f in ((x0, 1), (x1, -1)): Z = np.linspace(d - .1, -.60, 4); G = np.stack([np.stack([0 * Z + x, 0 * Z + y, Z], 1) for y in (0, 1.2, 2.34)]); m.grid(G, G[..., [2, 1]], "rock", tn(.7), True, .3, flip=f < 0)
        m.flat([(x0, 2.33, d), (x1, 2.33, d), (x1, 2.33, -.3), (x0, 2.33, -.3)], (0, -1, 0), "rock", tn(.6)); m.flat([(x0, .03, d), (x1, .03, d), (x1, .03, 0), (x0, .03, 0)], (0, 1, 0), "flags", tn(.5), grime=.5); straw(m, x0 + .1, x1 - .1, d + .1, -.35, .07, 34, (.36, .34, .27))
    with P.coarse(.6): put(m, P.bucket(3), (1.75, .04, -.95)); put(m, P.bowl(3, "clay"), (-.6, .05, -.45))
    chain(m, (-1.7, 1.5, d + .06), (-1.55, .5, d + .25), .016); return m

def prison_bars():
    """The bars of both cells, on one frame; the lever lifts them."""
    m = Mesh(402)
    for e in (-1, 1):
        for x in np.linspace(.36, 2.02, 10): m.tube([(e * x, .02, -.30), (e * x, 2.32, -.30)], .020, 6, "iron", STEEL(m, 1.2), caps=False)
        for y in (.30, 1.15, 2.0): m.box((e * 1.19, y, -.30), (1.88, .07, .025), "iron", STEEL(m, 1.4), None, .005, "x"); 
    return m

def prison_panel():
    """One of the two timber panels that hid them: 2.05 by 2.24, hung from the rail."""
    m = Mesh(403)
    for i in range(6): m.bar((-.855 + .342 * i, 1.14, .0), (.336, 2.22, .055), "oak", vary(m, .85), None, .008, "y", .006, 4, .25)
    for y in (.35, 1.95): m.slab((0, y, .034), (2.02, .10, .016), "iron", STEEL(m, 1.0)); rivets(m, [(x, y, .042) for x in np.linspace(-.92, .92, 8)], "z", .016)
    for x in (-.72, .72): m.lathe([(.0002, -.02), (.075, -.02), (.075, .02), (.0002, .02)], 12, "iron", STEEL(m, 1.3), (x, 2.38, -.005), rot_x(pi / 2)); m.slab((x, 2.25, .02), (.06, .26, .012), "iron", STEEL(m, 1.1))
    return m

def lever_base():
    m = Mesh(404); m.box((0, .10, 0), (.62, .20, .46), "cut", DARKSTONE * 1.1, None, .02, "x", .006, 1, .2); [m.panel([(-.24, .20), (.24, .20), (.20, .42), (.10, .52), (-.10, .52), (-.20, .42)], .016, "iron", STEEL(m, 1.2), (0, 0, z)) for z in (-.07, .07)]; m.tube([(0, .30, -.11), (0, .30, .11)], .03, 8, "iron", STEEL(m, 1.6)); chain(m, (.22, .30, 0), (.95, .05, -.5), .015); return m
def lever_arm():
    """Pivots at its foot; stands straight up."""
    m = Mesh(405); m.tube([(0, 0, 0), (0, .95, 0)], [.026, .020], 7, "iron", STEEL(m, 1.5)); m.tube([(0, .90, 0), (0, 1.16, 0)], .034, 8, "oak", dye("#6a2a22", "oak") if False else vary(m, 1.3)); m.lathe([(.0002, 1.15), (.045, 1.17), (.048, 1.21), (.0002, 1.25)], 9, "brass", dye(P.BRASS, "brass")); return m

def steel_chest():
    """Ruperlan's chest without its lid: steel plate and bands, 1.3 by .72, a keyhole that wants blood, and what he collected."""
    m = Mesh(406); w, h, d = 1.3, .56, .72
    for a, s_, n in (((0, h / 2, d / 2 - .015), (w, h, .03), 0), ((0, h / 2, -d / 2 + .015), (w, h, .03), 0), ((w / 2 - .015, h / 2, 0), (.03, h, d - .06), 0), ((-w / 2 + .015, h / 2, 0), (.03, h, d - .06), 0)): m.box(a, s_, "iron", STEEL(m, 1.5, .1), None, .006, None, .002, 2, .1)
    m.slab((0, .05, 0), (w - .06, .02, d - .06), "linen", dye("#3a2440", "linen"))
    for x in (-.45, 0, .45): m.box((x, h / 2, d / 2 + .012), (.09, h + .01, .022), "iron", STEEL(m, 2.0), None, .005, "y"); rivets(m, [(x + q * .028, y, d / 2 + .023) for q in (-1, 1) for y in np.linspace(.07, h - .07, 5)], "z", .011)
    m.lathe([(.0002, 0), (.085, 0), (.085, .02), (.06, .028), (.0002, .028)], 14, "brass", dye("#8d6a3a", "brass"), (0, .38, d / 2 + .02), rot_x(pi / 2)); m.slab((0, .37, d / 2 + .049), (.012, .05, .004), "smooth", dye("#1a0505"))
    for x in (-.55, .55): [m.box((x, .03, z), (.12, .06, .12), "iron", STEEL(m, 1.1), None, .01) for z in (-.28, .28)]
    with P.coarse(.6):
        for i, (x, z, k) in enumerate(((-.45, .1, 0), (-.28, -.15, 2), (-.1, .12, 1), (.42, -.12, 3), (.22, .16, 0))): flask(m, (x, .07, z), k, .85, GLASS[(i * 5 + 2) % 6] * .5)
        put(m, P.scroll(3), (.10, .14, -.18), .4); put(m, P.ledger(5, False), (.44, .08, .16), .5)
    return m
def steel_lid():
    """Its lid, hinged at the back edge: origin on the hinge, reaching +z."""
    m = Mesh(407); w, d = 1.32, .74; U, V = np.meshgrid(np.linspace(-w / 2, w / 2, 7), np.linspace(0, 1, 9), indexing="ij"); H = .16 * np.sin(np.clip(V * pi, 0, pi)) ** .6; G = np.stack([U, H + .02, V * d], 2); m.grid(G, np.stack([U, V * d], 2), "iron", STEEL(m, 1.6), True, .1, flip=True); m.grid(G - [0, .02, 0], np.stack([U, V * d], 2), "iron", STEEL(m, .8), True, .2, flip=False)
    for e in (-1, 1): o = np.array([[0, .0]] + [[v, .16 * math.sin(v * pi) ** .6 + .02] for v in np.linspace(0, 1, 9)] + [[1, 0]]) * [d, 1]; m.panel(o if e < 0 else o, .02, "iron", STEEL(m, 1.4), (e * (w / 2 - .01), 0, 0), rot_y(-pi / 2))
    for x in (-.45, 0, .45): v = np.linspace(.0, 1, 9); y = .16 * np.sin(v * pi) ** .6 + .035; G = np.stack([np.stack([0 * v + x + e * .045, y, v * d], 1) for e in (-1, 1)]); m.grid(G, G[..., [0, 2]], "iron", STEEL(m, 2.0), True, .05, flip=True); rivets(m, [(x, float(np.interp(t, v, y)) + .002, t * d) for t in (.15, .4, .65, .88)], "y", .012)
    return m

# --- Marez: the shoreline, the drains, the levee and its engines ---------------------------------------------------
GREENBAMBOO = [dye("#847c55"), dye("#6e7044"), dye("#8f865c")]
def shore_peg():
    """One stake of the line Lloyd marks along the water's edge, its red rag, and two metres of string to the next. Its meta holds where they go."""
    m = Mesh(411); m.beam((0, -.35, 0), (.015, .82, 0), .055, .055, tint=pine(m), rough=.004, bevel=.01); m.box((.012, .70, 0), (.062, .07, .062), "paint", dye("#b5382c", "paint")); m.tube(sag((.01, .60, 0), (2.0, .60, 0), .07, 6), .005, 4, "linen", dye("#efe6d0", "linen"), caps=False); m.cloth(np.array([[[.02, .80, .03], [.02, .66, .03]], [[.13, .78, .06], [.11, .66, .05]], [[.22, .72, .03], [.20, .62, .04]]]), .003, "linen", dye("#c23b2e", "linen")); return m
def shore_ring():
    t = np.linspace(0, tau, 721); r = np.linspace(3, 22, 400); P_ = []
    for a in t: x, z = np.cos(a) * r, np.sin(a) * r; f = _shore("swamp", x[None], z[None])[0]; i = int(np.argmax(f > 1.02)); P_.append((x[i], z[i]))
    P_ = np.array(P_); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]); n = int(d[-1] / 2.0); s_ = np.linspace(0, d[-1], n + 1)[:-1]; q = np.stack([np.interp(s_, d, P_[:, i]) for i in (0, 1)], 1); nx = np.roll(q, -1, 0) - q; return [round(float(v), 3) for a, b in zip(q, nx) for v in (a[0], a[1], math.atan2(-b[1], b[0]), np.linalg.norm(b) / 2.0)]

def depth_staff():
    """A gauge driven into the bed: two metres, every hand's breadth black or white, a brass collar slid to today's water."""
    m = Mesh(412); [m.box((0, .10 * i + .05, 0), (.10, .10, .035), "paint", dye("#efe9dc" if i % 2 else "#26282a", "paint"), None, .004, "y") for i in range(20)]; [m.slab((.056, .5 * i, 0), (.012, .02, .05), "paint", dye("#c23b2e", "paint")) for i in range(1, 4)]; m.box((0, .78, 0), (.125, .05, .055), "brass", dye(P.BRASS, "brass"), None, .008); m.beam((-.02, -.4, -.06), (-.02, 1.2, -.05), .07, .06, tint=vary(m, 1.0)); return m

def bamboo_drain():
    """A hollow bamboo planted in the peat: a metre and a half of its eleven stand out of a cone of sand, cut square and open at the top."""
    m = Mesh(413); r = .095; H = 1.52; c = GREENBAMBOO[0]; y = [0, .02, .32, .335, .35, .68, .695, .71, 1.05, 1.065, 1.08, H]; k = [1, 1, .97, 1.10, .97, .95, 1.08, .95, .93, 1.05, .93, .92]
    m.lathe([(r * a, b) for a, b in zip(k, y)], 9, "smooth", c, hard=60, grime=.12); m.lathe([(r * .92, H), (r * .70, H + .001)], 9, "smooth", dye("#d9cc94")); m.lathe([(r * .70, H), (r * .66, H - .30), (.0002, H - .30)][::-1], 9, "smooth", dye("#2a2412"), hard=60); m.grid(*(lambda g: (g, g[..., :2]))(np.stack([np.stack([np.cos(t_ := np.linspace(0, tau, 10)) * r * q, 0 * t_ + yy, np.sin(t_) * r * q], 1) for q, yy in ((.70, H), (.62, H - .35))])), "smooth", dye("#6b5a30"), True, 0, flip=True)
    heap(m, (0, 0, 0), .46, .27, "sand", (.62, .56, .47), 13, 4); return m

def drain_hole():
    """Ten metres straight down, as wide as a hand: a black hole, its rim whitened with lime, a numbered peg."""
    m = Mesh(414); m.lathe([(.0002, .052), (.105, .052), (.13, .066), (.17, .062), (.21, .040), (.30, .01)][::1], 13, "soil", BLACK * 1.1, wobble=.08); m.lathe([(.0002, .058), (.10, .058)], 13, "smooth", dye("#040404")); A = np.linspace(0, tau, 19); G = np.stack([np.stack([np.cos(A) * r_ * (1 + .05 * np.sin(A * 5)), 0 * A + .070, np.sin(A) * r_ * (1 + .05 * np.sin(A * 5))], 1) for r_ in (.205, .255)]); m.grid(G, G[..., [0, 2]], "smooth", dye("#efeadd"), flip=False); m.grid(G, G[..., [0, 2]], "smooth", dye("#efeadd"), flip=True); m.beam((.36, -.1, .05), (.36, .42, .05), .04, .04, tint=pine(m)); m.cloth(np.array([[[.37, .40, .05], [.37, .31, .05]], [[.46, .39, .07], [.45, .31, .06]], [[.53, .36, .05], [.52, .29, .05]]]), .003, "linen", dye("#d9b24a", "linen")); return m

def peat(flat=False):
    """5.5 by 4.25 of drained marsh: heaved black peat with water standing in its hollows; or the same after Ppodong has rolled over it."""
    m = Mesh(415 + flat); X, Z = (np.linspace(-2.75, 2.75, 14), np.linspace(-2.125, 2.125, 11)) if not flat else (np.linspace(-2.75, 2.75, 13), np.linspace(-2.125, 2.125, 7)); near = lambda U, V: np.clip(np.minimum(2.75 - np.abs(U), 2.125 - np.abs(V)) / .5, 0, 1)
    if flat: ground_grid(m, X, Z, lambda U, V: .045 + .012 * np.cos(U * tau / .92) * near(U, V), "soil", lambda U, V, n: BLACK * (1.05 + .10 * n[..., None] + .08 * np.cos(U * tau / .92)[..., None]), .004, 7, .05); return m
    U, V = np.meshgrid(X, Z, indexing="ij"); n = 0; wu, wv = (U + 2.75) / 5.5, (V + 2.125) / 4.25                      # runs on into the next tile without a seam
    for a, b, k in ((0, 0, (1 - wu) * (1 - wv)), (5.5, 0, wu * (1 - wv)), (0, 4.25, (1 - wu) * wv), (5.5, 4.25, wu * wv)): q = np.stack([(U - a).ravel(), 0 * U.ravel(), (V - b).ravel()], 1); n = n + k * (noise3(q, 1.0, 8).reshape(U.shape) + .5 * noise3(q, 3.4, 9).reshape(U.shape))
    n = n / np.sqrt((1 - wu) ** 2 + wu ** 2) / np.sqrt((1 - wv) ** 2 + wv ** 2) * .9; Y = .115 + .15 * n; m.grid(np.stack([U, Y, V], 2), np.stack([U, V], 2), "soil", BLACK * (1.0 + .25 * n[..., None]) * np.clip(.6 + Y[..., None] * 4, .5, 1), True, np.clip(.5 - Y * 3, 0, .5), flip=True)
    for i in range(16): r = m.rng.uniform(.06, .20); m.stone((m.rng.uniform(-2.5, 2.5), .13 + r * .2, m.rng.uniform(-1.9, 1.9)), (r * 1.5, r, r * 1.2), "soil", BLACK * m.rng.uniform(.9, 1.4), rot_y(m.rng.uniform(0, 6)), 2 if r > .16 else 1, .3, .35)
    for i in range(8): x, z, a = m.rng.uniform(-2.5, 2.5), m.rng.uniform(-1.9, 1.9), m.rng.uniform(0, tau); m.tube([(x, .08, z), (x + math.cos(a) * .2, .20, z + math.sin(a) * .2), (x + math.cos(a) * .45, .10, z + math.sin(a) * .45)], [.012, .010, .004], 3, "bark", (.40, .33, .25), caps=False)
    return m

WA, WB = np.array([0, -.62, -3.25]), np.array([0, 1.98, -7.25])          # foot and head of a screw's shaft, in the site's frame
WL = float(np.linalg.norm(WB - WA)); WY = (WB - WA) / WL
SHAFT = np.array([0, 2.72, -7.52])                                        # the line shaft that drives all six
def ww_screw():
    """An Archimedes screw, 4.8 long up +y: an oak shaft, one long blade of steamed ash wound round it, iron hoops, and the peg wheel that turns it."""
    m = Mesh(421); m.tube([(0, -.10, 0), (0, WL + .25, 0)], .075, 8, "oak", vary(m, 1.2)); R = .40; n = int(7.5 * 14); t = np.linspace(0, 1, n + 1); a = t * 7.5 * tau; y = .12 + t * (WL - .45)
    G = np.stack([np.stack([np.cos(a) * r, y, np.sin(a) * r], 1) for r in (.07, R)]); m.grid(G, np.stack([np.stack([a * .25, 0 * a], 1), np.stack([a * .25, 0 * a + R], 1)]), "oak", vary(m, 1.7), True, .2, flip=True); m.grid(G - [0, .022, 0], np.stack([np.stack([a * .25, 0 * a], 1), np.stack([a * .25, 0 * a + R], 1)]), "oak", vary(m, 1.3), True, .25, flip=False); E = np.stack([G[1] - [0, .022, 0], G[1]]); m.grid(E, E[..., [0, 1]], "iron", vary(m, 1.3), True, .1, flip=True)
    m.lathe([(.0002, -.035), (.40, -.035), (.40, .035), (.0002, .035)], 14, "oak", vary(m, 1.3), (0, WL + .06, 0), grime=.1); m.lathe([(.405, -.03), (.415, -.03), (.415, .03), (.405, .03)], 14, "iron", vary(m, 1.0), (0, WL + .06, 0)); [m.tube([(math.cos(b) * .33, WL + .09, math.sin(b) * .33), (math.cos(b) * .33, WL + .23, math.sin(b) * .33)], .020, 5, "oak", vary(m, 1.9)) for b in np.linspace(0, tau, 15)[:-1]]; return m

def ww_trough():
    """What that screw lies in: a half-round of staves from the ditch up the bank, hooped, on trestles, with a lip at its head over the launder."""
    m = Mesh(422); Rm = np.column_stack([[1, 0, 0], WY, np.cross([1.0, 0, 0], WY)]); A = np.linspace(-.20, pi + .20, 12)                        # local: x across, y along, z = up out of the trough... towards the sky
    up = np.cross([1.0, 0, 0], WY); up = up if up[1] > 0 else -up
    with m.push(WA, np.column_stack([[1, 0, 0], WY, np.cross([1.0, 0, 0], WY)])):
        s_ = 1 if (np.cross([1.0, 0, 0], WY) @ up) > 0 else -1
        for a, b in zip(A[:-1], A[1:]):
            c = (a + b) / 2; x, z = math.cos(c) * .455, -s_ * math.sin(c) * .455; m.bar((x, WL * .5 - .06, z), (.122, WL - .12, .034), "oak", vary(m, 1.15), rot_y(math.atan2(-z, x) + pi / 2), .006, "y", .004, 3, .3)
        for y in (.35, 1.6, 2.9, 4.2): t = np.linspace(-.24, pi + .24, 13); m.tube(np.stack([np.cos(t) * .482, 0 * t + y, -s_ * np.sin(t) * .482], 1), .016, 4, "iron", vary(m, 1.0)); m.bar((0, y, s_ * .13), (1.06, .09, .09), "oak", vary(m, 1.1), None, .012, "x") if y in (.35, 4.2) else None
    for t in (.42, .80):
        p = WA + (WB - WA) * t
        for e in (-1, 1): m.beam((e * .60, max(-.1, p[1] - 1.7), p[2] + .05), (e * .50, p[1] + .10, p[2]), .10, .10, tint=vary(m, .95), rough=.01, grime=.3)
        m.beam((-.66, p[1] - .52, p[2]), (.66, p[1] - .52, p[2]), .11, .12, tint=vary(m, 1.0), rough=.01, grime=.2)
    m.box((0, WB[1] - .50, WB[2] - .30), (.80, .035, .62), "oak", vary(m, 1.2), rot_x(-.12), .008, "z", .004, 1, .3); return m

def ww_frame():
    """The timber along the crest of the levee: a launder that catches what six screws lift and runs it west, and seven trestles that carry the line shaft."""
    m = Mesh(423); x0, x1 = -9.15, 7.4
    for a, b in zip(np.linspace(x0, x1, 5)[:-1], np.linspace(x0, x1, 5)[1:]):
        L = b - a - .02; c = (a + b) / 2; m.bar((c, 1.30, -7.95), (L, .05, .74), "oak", vary(m, 1.0), None, .008, "x", .008, 4, .4); [m.bar((c, 1.50, -7.95 + e * .39), (L, .44, .05), "oak", vary(m, 1.2), None, .008, "x", .008, 4, .25) for e in (-1, 1)]
    for x in np.arange(-8.6, 7.4, 1.3): m.bar((x, 1.24, -7.95), (.10, .09, 1.0), "oak", vary(m, 1.0), None, .01, "z"); [m.bar((x, 1.48, -7.95 + e * .44), (.08, .50, .06), "oak", vary(m, 1.05), None, .01, "y") for e in (-1, 1)]
    for x in (-8.7, -7.3, -4.9, -2.45, 0, 2.45, 4.9, 7.2):
        for z in (-8.62, -7.10): m.beam((x, 1.2, z), (x, 2.60, SHAFT[2] + (z + 7.86) * .28), .13, .13, tint=vary(m, 1.05), rough=.010, grime=.15)
        m.beam((x, 2.58, SHAFT[2] - .42), (x, 2.58, SHAFT[2] + .42), .15, .14, tint=vary(m, 1.1), rough=.008); m.box((x, SHAFT[1], SHAFT[2]), (.14, .20, .26), "iron", vary(m, .9), None, .015)
    return m

def ww_shaft():
    """The line shaft, along x, round its own middle: iron-hooped oak with a lantern pinion over each screw."""
    m = Mesh(424); m.tube([(-9.6, 0, 0), (-1, 0, 0), (7.4, 0, 0)], .085, 9, "oak", vary(m, 1.25))
    for i in range(6):
        x = -6.0 + 2.4 * i
        for e in (-1, 1): m.lathe([(.0002, -.022), (.24, -.022), (.24, .022), (.0002, .022)], 12, "oak", vary(m, 1.4), (x + .32 + e * .13, 0, 0), rot_z(pi / 2))
        for b in np.linspace(0, tau, 10)[:-1]: m.tube([(x + .20, math.cos(b) * .19, math.sin(b) * .19), (x + .44, math.cos(b) * .19, math.sin(b) * .19)], .018, 5, "oak", vary(m, 1.8), caps=False)
    for x in np.arange(-8, 7.4, 1.2): m.lathe([(.086, -.03), (.097, -.03), (.097, .03), (.086, .03)], 9, "iron", vary(m, 1.0), (x, 0, 0), rot_z(pi / 2))
    return m

def ww_wheel():
    """The waterwheel, 4.7 across and 1.1 wide, round its own middle, axle along x: twin rims, eight pairs of arms, twenty-four floats, all of new timber."""
    m = Mesh(425); R, w = 2.35, .52; new = lambda v=1.0: pine(m, .82 * v)
    m.tube([(-1.05, 0, 0), (1.1, 0, 0)], .16, 10, "oak", vary(m, 1.2)); [m.lathe([(.162, -.05), (.18, -.05), (.18, .05), (.162, .05)], 10, "iron", vary(m, 1.0), (x, 0, 0), rot_z(pi / 2)) for x in (-.8, -.25, .25, .8)]
    A = np.linspace(0, tau, 25)
    for e in (-1, 1):
        for a, b in zip(A[:-1], A[1:]): c = (a + b) / 2; m.bar((e * w, math.sin(c) * (R - .30), math.cos(c) * (R - .30)), (.07, .20, (R - .20) * tau / 24 * 1.02), "oak", new(), rot_x(-c + pi / 2) @ np.eye(3), .012, "z", .004, 1, .15) if False else m.beam((e * w, math.sin(a) * (R - .32), math.cos(a) * (R - .32)), (e * w, math.sin(b) * (R - .32), math.cos(b) * (R - .32)), .075, .22, tint=new(), rough=.004, up=(0, math.sin(c), math.cos(c)), bevel=.01, step=2)
        for i in range(8): a = i * tau / 8 + .1; m.beam((e * (w - .16), 0, 0), (e * (w - .02), math.sin(a) * (R - .34), math.cos(a) * (R - .34)), .085, .12, tint=new(.9), rough=.006, up=(1, 0, 0), step=2)
    for a in A[:-1]: m.box((0, math.sin(a) * (R - .16), math.cos(a) * (R - .16)), (1.12, .035, .50), "oak", new(1.05), rot_x(-a), .006, "x", .006, 2, .25); m.bar((0, math.sin(a) * (R - .34) , math.cos(a) * (R - .34)), (1.10, .07, .06), "oak", new(.9), rot_x(-a), .008, "x")
    return m

def ww_race():
    """The tributary's race that turns the wheel: a stone flume 1.35 wide inside, its water higher than the sunken fields; a pier each side for the axle, a culvert at either end."""
    m = Mesh(426); g = weather(0, (), .7, .9); xi, xo = .68, 1.06; z0, z1 = -5.2, 5.0
    for e in (-1, 1): block(m, *sorted((e * xi, e * xo)), -.05, .92, z0, z1, .33, .85, "xX", tint=GREY, grime=g); L = split(m.rng, z0, z1, 1.0); [m.bar((e * (xi + xo) / 2, .98, (a + b) / 2), (.50, .13, b - a - .012), "cut", np.clip(GREY * 1.1 * m.rng.uniform(.9, 1.08), 0, 1), None, .025, "z", .008, 1, .3) for a, b in zip(L[:-1], L[1:])]; block(m, *sorted((e * (xi + .02), e * (xo + .16))), .9, 2.30, -.42, .42, .36, .5, "xXzZ", top=True, tint=GREY * 1.02, grime=.25); m.box((e * (xi + .30), 2.40, 0), (.34, .22, .44), "oak", vary(m, 1.0), None, .02)
    for q, zz in ((1, z1), (-1, z0)):
        with m.push((0, 0, zz)): block(m, -1.5, 1.5, -.05, 1.36, -.28 if q > 0 else 0, 0 if q > 0 else .28, .36, .6, "xXzZ", top=True, tint=GREY, grime=g); m.flat([(-xi, .15, -q * .29), (xi, .15, -q * .29), (xi, .95, -q * .29), (-xi, .95, -q * .29)], (0, 0, -q), "smooth", dye("#060808")); arch(m, 0, .72, xi - .06, xi + .20, *sorted((-q * .30, -q * .28)), 9, faces=(-q,), soffit=0, tint=GREY * 1.06, grime=.3, squash=.6)
    m.flat([(-xi, .05, z0), (xi, .05, z0), (xi, .05, z1), (-xi, .05, z1)], (0, 1, 0), "gravel", tn(.6), grime=.6); return m

def ww_ditch():
    """The basin all the drains run to: 19 metres of stone-faced ditch a metre deep, 1.7 wide, coped, bank side towards -z. Its water is put in by the game."""
    m = Mesh(427); x0, x1, z0, z1, d = -9.4, 9.4, -4.02, -2.30, 1.02; wet = lambda p: np.clip(.55 - (p[:, 1] + .3) * .9, .1, .8)
    for z, q in ((z0, 1), (z1, -1)): coursed(m, Frame((0, 0, z), (q, 0, 0)), [(a, b, x0, x0, x1, x1) for a, b in ((-d, -.66), (-.66, -.33), (-.33, .03))], .95, tint=GREY * .92, grime=wet)
    for x, q in ((x0, 1), (x1, -1)): coursed(m, Frame((x, 0, 0), (0, 0, -q)), [(a, b, *([-z1, -z1, -z0, -z0] if q > 0 else [z0, z0, z1, z1])) for a, b in ((-d, -.5), (-.5, .03))], .8, tint=GREY * .92, grime=wet)
    for z, q in ((z0 - .16, -1), (z1 + .16, 1)): L = split(m.rng, x0 - .2, x1 + .2, 1.05); [m.bar(((a + b) / 2, .055, z), (b - a - .012, .13, .38), "cut", np.clip(GREY * 1.08 * m.rng.uniform(.88, 1.08), 0, 1), rot_y(m.rng.uniform(-.008, .008)), .025, "x", .008, 1, .3) for a, b in zip(L[:-1], L[1:])]
    for x, q in ((x0 - .16, -1), (x1 + .16, 1)): m.bar((x, .055, (z0 + z1) / 2), (.34, .13, z1 - z0), "cut", GREY * 1.05, None, .025, "z", .008, 1, .3)
    m.flat([(x0, -d, z0), (x1, -d, z0), (x1, -d, z1), (x0, -d, z1)], (0, 1, 0), "gravel", tn(.55), grime=.6)
    for x in (-7.2, -2.4, 2.4, 7.2): m.lathe([(.13, 0), (.16, 0), (.16, .22), (.13, .22)], 10, "smooth", GREENBAMBOO[1], (x, -.20, z1 + .06), rot_x(-pi / 2)); m.lathe([(.0002, .16), (.13, .16)], 10, "smooth", dye("#0a0a08"), (x, -.20, z1 + .02), rot_x(-pi / 2))       # the field drains come in here
    return m

def ww_levee():
    """The levee: 19 metres of rolled earth under sod, a path along its crest."""
    m = Mesh(428); X = np.linspace(-8.95, 10.6, 33); Z = np.array([-12.6, -12.2, -11.4, -10.5, -9.7, -9.2, -8.5, -7.6, -7.0, -6.4, -5.7, -5.0, -4.6, -4.36]); H = np.array([-.08, .0, .42, .95, 1.34, 1.42, 1.40, 1.36, 1.24, .98, .58, .22, .08, .02]); U, V = np.meshgrid(X, Z, indexing="ij"); q = np.stack([U.ravel(), 0 * U.ravel(), V.ravel()], 1); n = noise3(q, .8, 5).reshape(U.shape); end = np.clip((10.6 - U) / 2.4, 0, 1); end = end * end * (3 - 2 * end); Y = H * end + .05 * n * np.clip(H * 2, 0, 1) * end - .06 * (1 - end); path = np.exp(-((V + 8.9) / .55) ** 2)[..., None]; m.grid(np.stack([U, Y, V], 2), np.stack([U, V - Y * .6], 2), "grass", np.clip(np.array([.45, .465, .375]) * (1 + .20 * noise3(q, .45, 8).reshape(U.shape)[..., None]) * (1 - .18 * path), 0, 1), True, np.clip(.12 + .30 * noise3(q, .7, 9).reshape(U.shape) + .4 * path[..., 0], 0, .7), flip=True)
    Yy = H * 1.0; G = np.stack([np.stack([0 * Z - 8.95, np.minimum(Yy, y), Z], 1) for y in (-.1, 9)]); m.grid(G, G[..., [2, 1]], "soil", BLACK * 1.4, True, .2, flip=False); return m


# --- the tenants' plots -------------------------------------------------------------------------------------------
def level_staff():
    """How far the peat has sunk: an old pile that used to stand level with the ground, its painted ring now knee-high in the air, and a graduated board beside it."""
    m = Mesh(431); m.tube([(0, -.3, 0), (.01, .30, 0), (0, .72, .01)], [.13, .125, .12], 10, "bark", tn(.8), grime=.3); m.lathe([(.122, .70), (.10, .722), (.0002, .725)], 10, "oak", vary(m, 1.4)); m.lathe([(.127, .50), (.132, .51), (.132, .565), (.127, .575)], 12, "paint", dye("#c23b2e", "paint")); heap(m, (0, .0, 0), .42, .10, "soil", BLACK * 1.2, 12, 3, 8)
    with m.push((.36, 0, 0)): [m.box((0, .10 * i + .05, 0), (.10, .10, .025), "paint", dye("#efe9dc" if i % 2 else "#26282a", "paint"), None, .003, "y") for i in range(14)]; m.beam((0, -.2, -.04), (0, 1.45, -.04), .05, .04, tint=pine(m)); m.tube([(-.36, .545, .12), (0, .545, .02)], .006, 4, "linen", dye("#efe8d6", "linen"), caps=False)
    return m

def border_stone():
    """The old march between Frontera and Lacona: a leaning stone nobody had looked at for a hundred years, a line cut across its head."""
    m = Mesh(432)
    with m.push((0, 0, 0), rot_z(.09) @ rot_x(-.05)): m.stone((0, .34, 0), (.50, 1.10, .34), "rock", GRANITE, rot_y(.1), 7, .10, .82, .55); m.slab((0, .895, 0), (.40, .012, .035), "smooth", dye("#2a2723")); m.slab((0, .62, .178), (.20, .025, .012), "smooth", dye("#3a352e"), rot_z(.05)); m.slab((0, .62, .178), (.025, .20, .012), "smooth", dye("#3a352e"), rot_z(.05))
    heap(m, (0, 0, 0), .45, .07, "grass", np.array([.44, .46, .37]), 12, 3); return m

def border_pole():
    """A claim in wine red and gold: the viscount's pennant on a lance stuck in the soil."""
    m = Mesh(433); m.tube([(0, -.2, 0), (.01, 1.3, 0), (0, 2.75, 0)], [.022, .020, .016], 7, "oak", vary(m, 1.5)); m.lathe([(.018, 2.72), (.034, 2.80), (.012, 2.95), (.0002, 3.0)], 6, "iron", vary(m, 1.8)); U, V = np.meshgrid(np.linspace(0, 1, 12), np.linspace(0, 1, 5), indexing="ij"); w = .46 * (1 - .82 * U); G = np.stack([.02 + U * 1.15, 2.66 - V * w - .16 * U ** 1.5 - .06 * np.sin(U * 7), .10 * np.sin(U * 6.5) * U], 2); m.cloth(G, .004, "linen", np.where(((V < .14) | (V > .86))[..., None], dye(P.GOLD, "linen"), dye("#6d1f33", "linen"))); return m

def onions():
    """A bed of ripe onions, 4.25 along z: red-brown bulbs half out of the black soil, their necks gone over."""
    m = Mesh(434); K = []; leafc = [np.array([.42, .47, .24]), np.array([.50, .48, .24]), np.array([.36, .43, .24])]
    for x in (-.47, 0, .47):
        for i in range(12):
            z = -2.0 + 4.0 / 11 * i + m.rng.uniform(-.05, .05); xx = x + m.rng.uniform(-.04, .04); r = m.rng.uniform(.048, .066); y = .115; c = np.clip(dye("#a8653a") * m.rng.uniform(.85, 1.12), 0, 1); m.lathe([(r * .75, -.02), (r, r * .55), (r * .72, r * 1.25), (r * .22, r * 1.75), (r * .16, r * 2.3)], 7, "smooth", c, (xx, y, z)); a0 = m.rng.uniform(0, tau); top = np.array([xx, y + r * 2.1, z])
            for k in range(5): a = a0 + m.rng.uniform(-.9, .9) + (pi if k == 4 else 0); d = np.array([math.cos(a), m.rng.uniform(.25, 1.3) if k < 3 else .1, math.sin(a)]); K.append((top - UP * .02, d, m.rng.uniform(.20, .34), .020, .55, leafc[k % 3] * m.rng.uniform(.85, 1.1)))
    kites(m, K); return m

def reg_desk():
    """The register: a trestle with a green cloth, the great book open, a red pad for thumbs, a list already half full of prints, pulled onions in a trug, a bench for the queue."""
    m = Mesh(435); put(m, P.trestle(5, 1.7, .72, .78), (0, 0, 0), pi / 2); U, V = np.meshgrid(np.linspace(-.86, .86, 12), np.linspace(0, 1, 9), indexing="ij"); L = V * 1.06 - .30; Y = np.where(L < .37, .790, .790 - (L - .37)); Z = np.where(L < .37, L, .372 + .015 * np.sin(U * 9) * np.clip((L - .37) * 4, 0, 1)); m.cloth(np.stack([U, Y, Z], 2), .006, "linen", dye("#3f5c40", "linen"))
    put(m, P.ledger(3, True, .30, .40), (-.18, .797, .02), .04); put(m, P.inkwell(4), (.26, .797, -.12)); m.box((.42, .803, .12), (.13, .018, .10), "brass", dye(P.BRASS, "brass"), None, .004); m.slab((.42, .814, .12), (.11, .004, .08), "linen", dye("#a8241c", "linen")); P.sheet(m, (.62, .796, -.02), .24, .34, .12, .008, dye("#e9e1cb"), 9)
    for i in range(11): m.lathe([(.011, .0), (.0002, .001)], 7, "smooth", dye("#a8241c"), (.54 + .055 * (i % 3) + .02 * (i // 6), .8015, -.14 + .062 * (i // 3)), wobble=.2)
    for i in range(14): P.sheet(m, (-.64 + m.rng.uniform(-.006, .006), .796 + i * .0045, .04), .22, .30, m.rng.uniform(-.07, .07), .008, dye("#e8dcbc", v=m.rng.uniform(.88, 1.05)), 4 if i == 13 else 0)
    with P.coarse(.7): put(m, P.basket(4, .26, .16, None, True, 1.35), (1.25, 0, .25)); [put(m, P.onion(i), (1.25 + .13 * math.cos(i * 2.4) * (i % 3) * .9, .14 + .04 * (i % 2), .25 + .11 * math.sin(i * 2.4) * (i % 3) * .9), i, 1.35) for i in range(9)]
    put(m, P.bench(4, 1.5), (0, 0, 1.15), pi / 2); put(m, P.stool(5), (-.1, 0, -.70)); return m


# --- the Prona: sheep that will not drink, and what comes down from the dye works -------------------------------------------
def fleece(m, at, size, rows, segs, curls, tint, skew=lambda P_: P_, deep=.052):
    """Wool: a body grown over with curls, each a small round cushion, dark and dirty down between them."""
    from scipy.spatial import cKDTree
    K = m.rng.normal(size=(curls, 3)); K /= np.linalg.norm(K, axis=1)[:, None]; size = np.array(size); k_ = K * size / 2
    for _ in range(12): d, q = cKDTree(k_).query(k_, k=7); away = (k_[:, None] - k_[q[:, 1:]]) / np.maximum(d[:, 1:, None], 1e-3) ** 2; K = K + away.mean(1) * .0016 / size; K /= np.linalg.norm(K, axis=1)[:, None]; k_ = K * size / 2      # spread them evenly
    T = cKDTree(k_); reach = float(np.median(T.query(k_, k=2)[0][:, 1]))
    def round_(D): d = T.query((D * size / 2).reshape(-1, 3))[0].reshape(D.shape[:-1]); return np.sqrt(np.clip(1 - (d / (reach * .78)) ** 2, 0, 1))
    blob(m, at, tuple(size), "linen", lambda D: tint * ((.66 + .34 * round_(D)) * (.86 + .16 * D[..., 1]))[..., None], rows, segs, lambda D, P_: skew(P_ + D * (deep * (round_(D) - .5))[..., None]), .05, 1.6)

def dirt_circle():
    """Three rings round a heart and the paths between them, scratched in the yard with a stick."""
    m = Mesh(446); dark = np.array([.27, .235, .20])
    def scratch(pts, w=.045):
        pts = np.asarray(pts, float); g = np.gradient(pts, axis=0); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9); side = np.stack([-g[:, 1], g[:, 0]], 1); k = w * (1 + .5 * noise3(np.column_stack([pts * 5, 0 * pts[:, 0]]), 1.0, 4)); G = np.stack([np.column_stack([q[:, 0], np.full(len(q), y), q[:, 1]]) for q, y in ((pts - side * k[:, None] * 1.5, 0), (pts - side * k[:, None] * .7, .014), (pts + side * k[:, None] * .7, .002), (pts + side * k[:, None] * 1.4, 0))]); T = np.array([1.5, 1.75, .8, 1.2])[:, None, None] * dark; m.grid(G, G[..., [0, 2]], "soil", np.broadcast_to(T, G.shape), True, .1, flip=True)
    for r, n in ((.16, 12), (.50, 24), (.82, 34), (1.14, 44)): A = np.linspace(.1, tau + .02, n + 1); scratch(np.stack([np.cos(A), np.sin(A)], 1) * r * (1 + .02 * np.sin(A * 3 + r * 9))[:, None])
    for i in range(6): a = i * tau / 6 + .3; scratch([(math.cos(a + .25 * t) * (.2 + .9 * t), math.sin(a + .25 * t) * (.2 + .9 * t)) for t in np.linspace(0, 1, 5)], .03)
    return m

def sheep(down=False):
    """A ewe in full wool, .85 at the shoulder, front +z, head up and turned away; or with her nose down in the trough."""
    m = Mesh(441 + down); wool, face = dye("#d8ccb2"), dye("#3a302a")
    barrel_ = lambda P_: P_ * np.stack([1 + .10 * np.sin(P_[..., 2] * 5 + 2.4), 1 + .10 * np.clip(-P_[..., 1] * 4, 0, 1) * (P_[..., 2] < .25), 0 * P_[..., 0] + 1], -1) + np.stack([0 * P_[..., 0], .035 * np.cos(P_[..., 2] * 6.5), 0 * P_[..., 0]], -1)
    fleece(m, (0, .60, 0), (.50, .47, .90), 27, 38, 230, wool, barrel_); nk = [(0, .70, .30), (.05, .84, .46), (.08, .93, .54)] if not down else [(0, .64, .34), (0, .50, .56), (0, .39, .68)]; hd = np.array(nk[-1]); yaw, pit = (.55, .35) if not down else (0, 1.05)
    a, b = np.array(nk[0]), np.array(nk[2]); mid = (a + b) / 2; way = b - a; L = np.linalg.norm(way); way /= L
    with m.push(mid, rot_y(math.atan2(way[0], way[2])) @ rot_x(-math.asin(way[1]))): fleece(m, (0, 0, 0), (.28, .30, L + .20), 12, 18, 60, wool * .96, lambda P_: P_ * (1 - .55 * np.clip(P_[..., 2:3] + .1, 0, .3) / .3 * .8), .040)
    with m.push(hd, rot_y(yaw) @ rot_x(pit)):
        blob(m, (0, .0, .085), (.15, .175, .29), "smooth", lambda D: face * (1 + .10 * D[..., 1:2]), 9, 11, lambda D, P_: P_ * np.stack([1 - .42 * np.clip(D[..., 2], 0, 1), 1 - .36 * np.clip(D[..., 2], 0, 1), 0 * D[..., 0] + 1], 2), .02); fleece(m, (0, .085, -.015), (.155, .11, .15), 7, 10, 14, wool, deep=.03)
        for s_ in (-1, 1): leaf(m, (s_ * .065, .03, .0), (s_, -.12, -.1), .13, .055, .3, face * 1.1, .3, 3); m.lathe([(.013, 0), (.009, .006), (.0002, .008)], 6, "smooth", dye("#c79a3a"), (s_ * .064, .035, .10), rot_y(s_ * 1.3) @ rot_x(pi / 2))
    for x in (-.12, .12):
        for z in (-.29, .26): back = z < 0; m.tube([(x, .46, z), (x, .33, z + .02 * back), (x, .22, z - .025 * back), (x, .05, z + .008)], [.088, .050, .027, .023], 7, "smooth", [wool * .72, face * 1.3, face, face][1], caps=False); m.lathe([(.032, 0), (.029, .05), (.0002, .055)], 7, "smooth", dye("#1c1714"), (x, 0, z + .006))
    fleece(m, (0, .56, -.47), (.10, .24, .09), 6, 8, 12, wool * .85, deep=.03); return m

def pulp():
    """What the dye works throws away: skins and stones of Radona fruit in a raft of violet froth."""
    m = Mesh(443); n = 30; A = np.linspace(0, tau, n + 1); R = np.array([0, .5, .85, 1.0]); U, B = np.meshgrid(R, A, indexing="ij"); w = 1 + .35 * noise3(np.stack([np.cos(B).ravel() * 1.6, np.sin(B).ravel() * 1.6, 0 * B.ravel()], 1), 1.0, 17).reshape(B.shape) + .22 * noise3(np.stack([np.cos(B).ravel() * 6, np.sin(B).ravel() * 6, 0 * B.ravel()], 1), 1.0, 18).reshape(B.shape) * U; w[:, -1] = w[:, 0]; X, Z = U * w * np.cos(B) * .8, U * w * np.sin(B) * .42; q = np.stack([X.ravel(), 0 * X.ravel(), Z.ravel()], 1); f = noise3(q, 6, 3).reshape(X.shape); m.grid(np.stack([X, .012 * (1 - U ** 6) + .008 * f, Z], 2), np.stack([X, Z], 2) * 3, "smooth", np.clip(dye("#9a6a96", "smooth") * (1 + .15 * f[..., None] - .25 * U[..., None]), 0, 1), True, 0, flip=True)
    for i in range(24): a, d = m.rng.uniform(0, tau), math.sqrt(m.rng.random()) * 1.15; r = m.rng.uniform(.030, .052); c = np.clip(dye(["#5a1a4a", "#7a2a58", "#3f1238"][i % 3]) * m.rng.uniform(.9, 1.2), 0, 1); m.lathe([(r * .5, -.01), (r, .006), (r * .8, r * .55), (.0002, r * .75)], 7, "smooth", c, (math.cos(a) * d * .8, .008, math.sin(a) * d * .42), wobble=.12)
    return m

def cask_leak():
    """A burst cask on the bank with the viscount's mark burnt in its head, and a purple tongue running out of it to the water at +z."""
    m = Mesh(444); b = P.barrel(7, .86, .29, lying=True); put(m, b, (0, 0, 0), .35); t = np.linspace(0, 1, 13); w = .16 + .20 * np.sin(t * 3.0) + .05 * np.sin(t * 13); cx = .25 + .12 * np.sin(t * 5); z = .22 + 1.45 * t; G = np.stack([np.stack([cx + e * w * .5, 0 * t + .014, z], 1) for e in (-1, 1)]); m.grid(G, G[..., [0, 2]], "smooth", dye("#5a1a4a"), flip=False); m.grid(G, G[..., [0, 2]], "smooth", dye("#5a1a4a"), flip=True)
    for i in range(26): r = m.rng.uniform(.026, .045); a = m.rng.random(); m.lathe([(r * .6, 0), (r, r * .6), (r * .7, r * 1.4), (.0002, r * 1.7)], 7, "smooth", np.clip(dye(["#5a1a4a", "#7a2a58", "#4a1540"][i % 3]) * m.rng.uniform(.9, 1.25), 0, 1), (.25 + m.rng.normal(0, .22), .012, .25 + a * 1.2), wobble=.1)
    return m


# --- reservoir and purification works ------------------------------------------------------------------------------
def cist_dig():
    """The basin being dug, at its full depth of 1.15: beaten banks of clay thrown up all round, a gap and a ramp at the left front where the barrows go. Shallower, it is this squashed."""
    m = Mesh(451); X = np.unique(np.concatenate([np.linspace(-9.0, 9.0, 37), [-6.6, 6.6]])); Z = np.unique(np.concatenate([np.linspace(-4.4, 4.6, 25), [-2.2, 2.2]])); U, V = np.meshgrid(X, Z, indexing="ij"); q = np.stack([U.ravel(), 0 * U.ravel(), V.ravel()], 1); n = noise3(q, .9, 5).reshape(U.shape); f = noise3(q, 2.6, 6).reshape(U.shape); d = np.minimum(6.6 - np.abs(U), 2.2 - np.abs(V)); gap = np.clip((1.9 - np.abs(U + 4.5)) / .7, 0, 1) * (V < 0); H = np.interp(d, [-2.0, -1.7, -1.1, -.65, -.25, .0, .22, .55, 1.1, 2.2], [-.12, .02, .42, .62, .40, .04, -.50, -.98, -1.12, -1.15]); H = np.where(d < 0, H * (1 - gap) + .02 * gap, H); ramp = np.clip((V + 2.3) / 2.6, 0, 1) * -1.1; H = np.where((gap > 0) & (d >= 0), H * (1 - gap) + np.maximum(H, ramp) * gap, H); H = H + (.10 * n + .04 * f) * np.clip(np.abs(d) * 2, .15, 1) * np.where(d > 0, .35, .9) * (1 - .8 * gap * (d < 0)); wet = np.clip(-H / 1.1, 0, 1)[..., None]
    with m.push((0, 0, 4)):
        ends = (6.6 - np.abs(U)) < (2.2 - np.abs(V)); m.grid(np.stack([U, H, V], 2), np.stack([U + np.where(ends & (d > -.1), H * np.sign(U), 0), V + np.where(~ends & (d > -.1), H * np.sign(V), 0)], 2), "mud", np.clip((np.array([.74, .60, .48]) * (1 - wet) + np.array([.52, .43, .36]) * wet) * (1 + .12 * f[..., None]), 0, 1), True, .10, flip=True)
        for i in range(44): x, z = m.rng.uniform(-8, 8), m.rng.choice([-1, 1]) * m.rng.uniform(2.6, 3.7); r = m.rng.uniform(.06, .24); m.stone((x, .30 * (abs(z) < 3.5) + r * .2, z), (r * 1.4, r, r), "mud" if i % 3 else "rock", np.array([.78, .62, .48]) if i % 3 else tn(.9), rot_y(m.rng.uniform(0, 6)), 2, .3, .6) if not (-6.6 < x < -2.4 and z < 0) else None
        for x, a in ((-5.0, .05), (-4.0, -.06)): m.box((x, -.16, -1.55), (.36, .05, 3.0), "oak", pine(m, .8), rot_y(a) @ rot_x(.24), .01, "z", .012, 5, .3)
    return m

def valve_gate():
    """Where the main comes in: a great bamboo pipe bound in steel along the tank's near wall, and between two stone cheeks the frame of a steel gate with its hand wheel. Set at the wall, x=0 its middle, front towards -z."""
    m = Mesh(452); z = .02
    for e in (-1, 1): block(m, *sorted((e * .44, e * .80)), .70, 1.62, z - .10, z + .46, .31, .5, "xXzZ", top=True, tint=GREY * 1.04, grime=.2); m.box((e * .40, 1.55, z + .10), (.07, 1.70, .10), "iron", STEEL(m, 1.5), None, .01, "y")
    m.box((0, 2.42, z + .10), (.94, .12, .16), "iron", STEEL(m, 1.4), None, .012, "x"); rivets(m, [(x, 2.42, z + .018) for x in (-.40, -.25, .25, .40)], "-z", .02)
    with m.push((0, 2.42, z - .02)): A = np.linspace(0, tau, 19); m.tube(np.stack([np.cos(A) * .34, np.sin(A) * .34, 0 * A - .16], 1), .022, 7, "iron", dye("#8a2f2b", "paint") if False else STEEL(m, 1.8), caps=False); [m.tube([(math.cos(a) * .34, math.sin(a) * .34, -.16), (-math.cos(a) * .34, -math.sin(a) * .34, -.16)], .014, 5, "iron", STEEL(m, 1.7)) for a in (.3, .3 + pi / 3, .3 + 2 * pi / 3)]; m.tube([(0, 0, .08), (0, 0, -.18)], .035, 8, "iron", STEEL(m, 1.4)); m.tube([(math.cos(.3) * .34, math.sin(.3) * .34, -.16), (math.cos(.3) * .34, math.sin(.3) * .34, -.28)], .020, 6, "oak", vary(m, 1.6))
    path = np.array([(-6.9, .42, -.75), (-6.0, .95, -.42), (-4.6, 1.02, -.30), (-2.6, 1.02, -.28), (-1.4, 1.02, -.20), (-.86, 1.02, .08), (-.62, 1.02, .18)]); mainpipe(m, path, .21)
    for x in (-5.5, -3.6, -1.9): m.beam((x - .32, 0, -.30), (x - .04, .84, -.29), .09, .09, tint=vary(m, 1.0)); m.beam((x + .32, 0, -.30), (x + .04, .84, -.29), .09, .09, tint=vary(m, 1.0)); m.beam((x, .82, -.62), (x, .82, .02), .10, .09, tint=vary(m, 1.0))
    return m

def mainpipe(m, path, r, segs=11, gap=1.0):
    """Giant bamboo for water under pressure: pale green-gold, a swollen ring at every joint, a steel ring shrunk on between."""
    path = np.asarray(path, float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); n = max(3, int(round(d[-1] / gap)) * 2 + 1); t = np.linspace(0, d[-1], n); c = np.stack([np.interp(t, d, path[:, i]) for i in range(3)], 1)
    for _ in range(2): c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
    m.tube(c, r, segs, "smooth", GREENBAMBOO[0], caps=True, grime=.15)
    for i in range(1, n - 1):
        w = unit(c[i + 1] - c[i - 1]); X = unit(np.cross(w, [.3, .9, .2])); R = np.column_stack([X, w, np.cross(X, w)])
        if i % 2: m.lathe([(r * 1.0, -.05), (r * 1.07, 0), (r * 1.0, .05)], segs, "smooth", GREENBAMBOO[1] * .85, c[i], R, grime=.2)
        else: m.lathe([(r * 1.0, -.045), (r * 1.10, -.04), (r * 1.10, .04), (r * 1.0, .045)], segs, "iron", STEEL(m, 1.7), c[i], R); m.box(c[i] + R @ np.array([0, 0, r * 1.12]), (.05, .08, .05), "iron", STEEL(m, 1.5), R, .008)

def valve_paddle():
    """The gate's steel leaf with its toothed rack; let down it stands in the frame, turned up it hangs above."""
    m = Mesh(453); m.box((0, .40, .12), (.72, .80, .035), "iron", STEEL(m, 1.7), None, .006, "y"); [m.box((0, y, .098), (.72, .06, .02), "iron", STEEL(m, 1.9), None, .004, "x") for y in (.08, .40, .72)]; rivets(m, [(x, y, .086) for x in (-.30, -.1, .1, .30) for y in (.08, .40, .72)], "-z", .014); m.box((0, 1.32, .12), (.06, 1.10, .035), "iron", STEEL(m, 1.5), None, .004, "y"); [m.slab((.036, .84 + .05 * i, .12), (.02, .024, .034), "iron", STEEL(m, 1.9)) for i in range(20)]; return m

def drink_spout():
    """The first public tap in the barony: a dressed post against the tank wall, a bronze spout, a shell-shaped bowl, a tin cup on a chain. Front towards -z."""
    m = Mesh(454); g = weather(0, (), .5, .6); block(m, -.30, .30, 0, 1.36, -.20, .22, .34, .6, "xXzZ", tint=GREY * 1.08, grime=g); moulding(m, [(-.30, .22), (.30, .22), (.30, -.20), (-.30, -.20)], [(0, 1.36), (.05, 1.40), (.05, 1.47), (-.06, 1.55), (-.22, 1.58)], .6, True, tint=GREY * 1.12, grime=.2)
    A = np.linspace(pi, tau, 13); prof = [(.12, .40), (.30, .52), (.40, .66), (.42, .70), (.36, .70), (.32, .64), (.0002, .60)]; G = np.stack([np.stack([np.cos(A) * r, 0 * A + y, np.sin(A) * r * .95 - .18], 1) for r, y in prof]); m.grid(G, np.stack([np.repeat((A * .4)[None], 7, 0), np.repeat(np.arange(7)[:, None] * .1, 13, 1)], 2), "cut", GREY * 1.1, True, .2, flip=True)
    if (m.n[-1] * (m.p[-1] - [0, .5, -.1])).sum(1).mean() < 0: m.n[-1] = -m.n[-1]; [arr.__setitem__(-1, arr[-1].reshape((-1, 3) + arr[-1].shape[1:])[:, ::-1].reshape(arr[-1].shape)) for arr in (m.p, m.n, m.uv, m.c, m.k)]
    m.lathe([(.0002, 0), (.10, .0), (.10, .015), (.07, .03), (.03, .035)], 14, "brass", dye("#a8762f", "brass"), (0, 1.08, -.215), rot_x(-pi / 2)); m.tube([(0, 1.08, -.22), (0, 1.11, -.32), (0, 1.09, -.40), (0, 1.03, -.43)], [.030, .028, .026, .030], 9, "brass", dye("#a8762f", "brass")); m.lathe([(.022, .006), (.0002, .006)], 9, "smooth", dye("#151210"), (0, 1.022, -.431), rot_x(pi))
    chain(m, (.20, 1.22, -.215), (.27, .93, -.24), .006); return m

def tin_cup():
    m = Mesh(455); m.lathe([(.0002, 0), (.036, .0), (.040, .09), (.043, .092), (.040, .092), (.035, .010), (.0002, .010)], 12, "iron", STEEL(m, 2.6)); m.tube([(.04, .078, 0), (.072, .07, 0), (.072, .03, 0), (.038, .02, 0)], .005, 5, "iron", STEEL(m, 2.4)); return m

def aq_pipe():
    """The line itself, six metres of it on top of the aqueduct: giant bamboo .8 across, bound with steel rings, strapped down on stone cradles that ride the channel's walls."""
    m = Mesh(456); Y = 17.10; mainpipe(m, [(-3.0, Y, 0), (-1, Y, 0), (1, Y, 0), (3.0, Y, 0)], .40, 9, 1.5)
    for x in (-2.0, 0, 2.0): t = np.clip(LIME * m.rng.uniform(.9, 1.02), 0, 1); m.box((x, 16.66, 0), (.42, .24, 1.62), "cut", t, None, .03, "z", .008, 2, .2); [m.box((x, 16.88, e * .52), (.36, .24, .34), "cut", t, rot_x(-e * .35), .03, "x", .008, 1, .15) for e in (-1, 1)]; m.tube([(x, 16.80, -.66), (x, 17.20, -.43), (x, 17.53, 0), (x, 17.20, .43), (x, 16.80, .66)], .020, 3, "iron", STEEL(m, 1.4), caps=False)
    return m

def bamboo_stack():
    """Poles cut to length, waiting to be planted: eleven, tied, on two bearers, five metres of each to be seen."""
    m = Mesh(461); [m.beam((x, .05, -.62), (x, .05, .62), .12, .10, tint=vary(m, .9), rough=.01) for x in (-1.6, 1.6)]
    for i, (z, y) in enumerate([(-.42 + .21 * k, .20) for k in range(5)] + [(-.315 + .21 * k, .38) for k in range(4)] + [(-.105, .56), (.105, .56)]): r = .092; e = m.rng.uniform(-.12, .12); m.tube([(-2.5 + e, y, z), (0, y, z), (2.5 + e, y, z)], [r, r * .97, r * .92], 8, "smooth", GREENBAMBOO[i % 3], caps=False, grime=.12); [m.lathe([(r * .99, -.02), (r * 1.09, 0), (r * .99, .02)], 8, "smooth", GREENBAMBOO[(i + 1) % 3] * .85, (x + e, y, z), rot_z(pi / 2)) for x in (-1.9, -.7, .5, 1.7)]; [m.lathe([(r * .93, 0), (r * .64, .001)], 8, "smooth", dye("#d9cc94"), (s_ * 2.5 + e, y, z), rot_z(-s_ * pi / 2)) for s_ in (-1, 1)]; [m.lathe([(r * .66, .0005), (.0002, .001)], 8, "smooth", dye("#171308"), (s_ * 2.5 + e, y, z), rot_z(-s_ * pi / 2)) for s_ in (-1, 1)]
    for x in (-1.3, 1.3): A = np.linspace(0, tau, 13); m.tube(np.stack([0 * A + x, .38 + np.sin(A) * np.where(np.abs(np.cos(A)) > .6, .27, .30), np.cos(A) * .52], 1), .011, 4, "straw", dye(BURLAP, "straw"), caps=False)
    return m

def peat_core():
    """A sample out of the swamp, a metre long in its split pipe: black peat, a grey band, wood, and clay at the bottom. Lies along z on two pegs."""
    m = Mesh(462); A = np.linspace(pi, tau, 8); G = np.stack([np.stack([np.cos(A) * .075, np.sin(A) * .075, 0 * A + z], 1) for z in (-.55, .55)]); m.grid(G, G[..., [2, 0]], "iron", STEEL(m, 1.4), True, .1, flip=False); m.grid(G, G[..., [2, 0]], "iron", STEEL(m, 1.2), True, .1, flip=True)
    for a, b, c in ((-.52, -.12, BLACK), (-.12, .02, np.array([.44, .43, .42])), (.02, .24, BLACK * 1.25), (.24, .52, np.array([.56, .47, .38]))): t = np.linspace(a, b, 4); m.tube(np.stack([0 * t, .010 + 0 * t, t], 1), .060, 8, "soil", c * 1.2, grime=.1)
    for z in (-.42, .42): [m.beam((e * .10, -.40, z), (-e * .06, -.02, z), .025, .025, tint=pine(m)) for e in (-1, 1)]
    return m

def ghost_water():
    """A water level to come: a sheet 13.4 by 5.2 with ripples in it, for the light."""
    m = Mesh(463); ground_grid(m, np.linspace(-6.7, 6.7, 15), np.linspace(-2.6, 2.6, 7), lambda U, V: 0 * U, "smooth", (.5, .5, .5), .02, 4); return m

def loose_heap(kind):
    """What the carts tipped beside the job, a shovel in it."""
    m = Mesh(325); h = {"sand": ("sand", (.62, .56, .46), 1.35, .72, 0, None), "gravel": ("gravel", (.60, .58, .55), 1.25, .62, 40, "rock"), "peat": ("soil", BLACK * 1.1, 1.3, .60, 20, None)}[kind]; heap(m, (0, 0, 0), h[2], h[3], h[0], h[1], 20, 7, h[4], .06, h[5]); put(m, P.shovel(5), (.55, .28, .3), rot_x(.25) @ rot_z(.3)); return m

STEPS = {
    "ord_sample": (ord_sample, dict(ground=0)), "ord_cover": (ord_cover, dict(ground=0)), "ord_desk": (ord_desk, dict(ground=0)), "ord_papers": (ord_papers, dict(around=lambda: STAY_("ord_desk", ord_desk))), "ord_papers_few": (lambda: ord_papers(False), dict(around=lambda: STAY_("ord_desk", ord_desk))), "faggot": (faggot, dict(ground=0)),
    "ondol_panel": (ondol_panel, dict(indoor=.08)), "ondol_split": (ondol_split, IN), "ondol_clay": (ondol_clay, IN),
    "road_ramp": (road_ramp, {}), "road_cut": (road_cut, {}), "plank_way": (plank_way, dict(ground=0)), "rope_rail": (rope_rail, dict(ground=0)),
    "heap_sand": (lambda: loose_heap("sand"), dict(ground=0)), "heap_gravel": (lambda: loose_heap("gravel"), dict(ground=0)),
    "sh_drum": (sh_drum, dict(ground=0)), "sh_ring": (sh_ring, dict(ground=0)), "sh_hot": (sh_hot, dict(light=False)), "sh_cut": (lambda: sh_hot(True), dict(light=False)), "sh_cold": (sh_cold, dict(ground=0)), "sh_pipe": (sh_pipe, dict(ground=0)), "sh_face": (sh_face, dict(around=lambda: mine_air(), fill=.004)), "sh_plates": (sh_plates, dict(ground=0)),
    "outcrop": (outcrop, dict(ground=0)), "outcrop_marks": (outcrop_marks, dict(ground=0, around=lambda: STAY_("outcrop", outcrop))), "outcrop_split": (outcrop_split, dict(ground=0)), "paint_pot": (paint_pot, dict(ground=0)),
    "ice_pit": (ice_pit, dict(ground=0)), "ice_dirt": (ice_dirt, dict(around=lambda: STAY_("ice_pit", ice_pit))), "ice_floor": (ice_floor, dict(around=lambda: STAY_("ice_pit", ice_pit))), "ice_gutter": (ice_gutter, dict(ground=0)), "ice_course_0": (lambda: ice_course(0), dict(ground=0)), "ice_course_1": (lambda: ice_course(1), dict(ground=0)), "ice_course_2": (lambda: ice_course(2), dict(ground=0)),
    "ice_daub": (ice_daub, dict(around=lambda: ice_lit(4.25, 0, 1.19), fill=.035)), "ice_skin": (ice_skin, dict(ground=0)), "ice_tray": (ice_tray, dict(around=lambda: ice_lit(3.38, .81, 0), fill=.035)), "ice_tray_top": (ice_tray_top, dict(light=False)), "sod_stack": (sod_stack, dict(around=lambda: ice_lit(0, 0, 0), fill=.06)), "ice_bale": (ice_bale, dict(around=lambda: ice_lit(-1.5, 0, 2.2), fill=.045)), "ice_tools": (ice_tools, dict(around=lambda: ice_lit(0, 0, 0), fill=.045)),
    "slot_wall": (slot_wall, dict(rays=60, around=lambda: lab_lit(.05), fill=.022)), "slot_broken": (slot_broken, dict(rays=60, around=lambda: lab_lit(.05), fill=.022)), "steel_wall": (steel_wall, dict(rays=60, around=lambda: lab_lit(.05), fill=.05)), "gas_vent": (gas_vent, dict(light=False)), "dig_hole": (dig_hole, dict(rays=60, around=lambda: lab_lit(.05), fill=.022)),
    "prison_front": (prison_front, dict(ground=0)), "prison_bars": (prison_bars, dict(ground=0)), "prison_panel": (prison_panel, dict(ground=0)), "lever_base": (lever_base, dict(ground=0)), "lever_arm": (lever_arm, {}), "steel_chest": (steel_chest, dict(ground=0)), "steel_lid": (steel_lid, {}),
    "shore_peg": (shore_peg, dict(ground=0, meta_=shore_ring)), "depth_staff": (depth_staff, dict(ground=0)), "bamboo_drain": (bamboo_drain, dict(ground=0)), "drain_hole": (drain_hole, dict(ground=0)), "peat_rough": (peat, {}), "peat_flat": (lambda: peat(True), {}),
    "ww_screw": (ww_screw, {}), "ww_trough": (ww_trough, {}), "ww_frame": (ww_frame, dict(ground=1.3)), "ww_shaft": (ww_shaft, {}), "ww_wheel": (ww_wheel, {}), "ww_race": (ww_race, dict(ground=0)), "ww_ditch": (ww_ditch, {}), "ww_levee": (ww_levee, dict(ground=0)),
    "level_staff": (level_staff, dict(ground=0)), "border_stone": (border_stone, dict(ground=0)), "border_pole": (border_pole, dict(ground=0)), "onions": (onions, dict(ground=.1)), "reg_desk": (reg_desk, dict(ground=0)),
    "dirt_circle": (dirt_circle, dict(ground=0)), "sheep": (sheep, dict(ground=0)), "sheep_down": (lambda: sheep(True), dict(ground=0)), "pulp": (pulp, dict(light=False)), "cask_leak": (cask_leak, dict(ground=0)),
    "cist_dig": (cist_dig, {}), "cist_basin": (lambda: W.eased(1, lambda: W.basin(1.1)), {}), "valve_gate": (valve_gate, dict(ground=0)), "valve_paddle": (valve_paddle, {}), "drink_spout": (drink_spout, dict(ground=0)), "tin_cup": (tin_cup, {}), "aq_pipe": (aq_pipe, dict(ground=16.4)),
    "bamboo_stack": (bamboo_stack, dict(ground=0)), "peat_core": (peat_core, dict(ground=-.4)), "ghost_water": (ghost_water, dict(light=False)), "heap_peat": (lambda: loose_heap("peat"), dict(ground=0)),
#STEPS
}

def STAY_(id_, fn):
    if id_ not in STAY: STAY[id_] = fn(); STAY[id_].lamps = []
    return STAY[id_]

if __name__ == "__main__": bake(STEPS)
