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
STEEL = lambda m, v=1.5, s=.12: np.clip(vary(m, v, s) * [.97, 1.0, 1.05], 0, 1)
STAY = {}                                       # finished meshes other things are measured against

def put(m, other, at=(0, 0, 0), rot=None, k=1.0): m.add(other, at, rot, k)
def rivets(m, pts, way="x", r=.016, skin="iron", v=1.8):
    """Little domes, five sides, at pts; way: the axis they look along, with a sign."""
    s = -1 if way[0] == "-" else 1; a = way[-1]; R = {"x": rot_z(-s * pi / 2), "y": np.eye(3) if s > 0 else rot_x(pi), "z": rot_x(s * pi / 2)}[a]
    for p in pts: m.lathe([(r, 0), (r * .8, r * .55), (.0002, r * .85)], 5, skin, STEEL(m, v), p, R)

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
    U = np.stack([e + (1.03 - e) * t for t in (0, 0, .03, .3, .65, 1.0)]); H = np.array([-.012, .018, .030, .031, .030, .030])[:, None] + .0018 * noise3(np.stack([U.ravel() * 6, 0 * U.ravel(), np.tile(z, 6) * 6], 1), 1.0, 5).reshape(6, 15); G = np.stack([U, y0 + .034 + H, np.tile(z, (6, 1))], 2); m.grid(G, G[..., [0, 2]], "plaster", CLAY, True, .04, flip=True); m.flat([(e[-1], y0 + .02, .52), (1.03, y0 + .02, .52), (1.03, y0 + .064, .52), (e[-1], y0 + .064, .52)], (0, 0, 1), "plaster", CLAY * .95)
    e2 = .60 + .02 * noise3(np.stack([z * 9, 0 * z, 0 * z], 1), 1.0, 8); G = np.stack([np.stack([e2 + (1.03 - e2) * t, 0 * z + y0 + .067 + .002 * (t < .1), z], 1) for t in (0, .05, .5, 1.0)]); m.grid(G, G[..., [0, 2]], "smooth", dye("#a8662a", v=.95), True, 0, flip=True)
    with m.push((-1.02, .505, 0)):                                                  # the firebox: a clayed hood over a small bed of embers
        A = np.linspace(0, pi, 10); r = .20
        for x0, x1, k in ((-.20, .14, 1.0),):
            P_ = np.stack([np.stack([0 * A + x, np.maximum(np.sin(A), 0) ** .7 * (r + .06) * 1.15, np.cos(A) * (r + .08)], 1) for x in (x0, x0 + .02, x1)]); m.grid(P_, np.stack([P_[..., 0], np.repeat((A * r)[None], 3, 0)], 2), "plaster", CLAY * .82, True, .1, flip=False); m.grid(P_ * [1, .86, .82], P_[..., :2], "smooth", dye("#1a1310"), True, 0, flip=True)
            o, i_ = P_[0], P_[0] * [1, .86, .82]; m.grid(np.stack([o, i_]), np.stack([o, i_])[..., [2, 1]], "plaster", CLAY * .7, True, .3, flip=False); m.grid(np.stack([o, i_]), np.stack([o, i_])[..., [2, 1]], "plaster", CLAY * .7, True, .3, flip=True)
        m.slab((-.03, .012, 0), (.30, .02, .32), "ember", tn(), open=("-y",)); [m.tube([(-.16 + .02 * i, .035 + .02 * (i % 2), -.10 + .07 * i), (.10, .04 + .015 * i, .08 - .05 * i)], .017, 6, "bark", tn(.5)) for i in range(4)]; m.box((-.27, -.005, 0), (.18, .02, .46), "cut", GREY * .9, None, .008, "z"); m.lamp((-.10, .10, 0), .5)
    m.lathe([(.075, .60), (.065, .68), (.060, 1.25), (.078, 1.27), (.078, 1.32), (.050, 1.32), (.045, 1.2), (.0002, 1.2)], 12, "plaster", CLAY * .85, (1.0, 0, -.36), wobble=.03, grime=.2); return m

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
def road_walls(m, L, depth=1.28, ramp=0.0):
    """The trench's earth sides and far end: cut clean by a hamster the size of a house, drying in bands."""
    band = lambda Y: np.stack([np.interp(Y, [-1.4, -.9, -.45, -.12, .05], c) for c in ((.60, .66, .56, .44, .38), (.49, .53, .45, .35, .32), (.37, .40, .36, .29, .24))], -1)
    for e in (-1, 1):
        X = np.linspace(0, L, 23); y = np.linspace(-depth, .10, 9); U, V = np.meshgrid(X, y, indexing="ij"); lo = -np.clip(X / ramp, 0, 1) * depth if ramp else np.full(23, -depth); V = lo[:, None] + (V + depth) / (depth + .10) * (.10 - lo[:, None]); q = np.stack([U.ravel(), V.ravel() * 2, 0 * U.ravel() + e], 1); n = noise3(q, 1.6, 3).reshape(U.shape); Zz = e * (2.46 + .10 * (V + depth) + .05 * n); G = np.stack([U, V, Zz], 2); m.grid(G, np.stack([U, V], 2), "soil", np.clip(band(V) * (1 + .12 * n[..., None]), 0, 1), True, .10, flip=e < 0)
        for i in range(9): r = m.rng.uniform(.05, .14); x = m.rng.uniform(.6, L - .3); m.stone((x, m.rng.uniform(-.9, -.1) * (1 if not ramp else np.clip(x / ramp, .2, 1)), e * 2.50), (r * 1.4, r, r), "rock", tn(m.rng.uniform(.7, 1.2)), None, 2, .25, .4)
        for i in range(12): x = m.rng.uniform(.4, L - .2); y0 = m.rng.uniform(-.28, -.05); m.tube([(x, y0, e * 2.50), (x + m.rng.uniform(-.06, .06), y0 - .08, e * 2.44), (x + m.rng.uniform(-.1, .1), y0 - m.rng.uniform(.12, .3), e * 2.42)], [.007, .004, .001], 4, "bark", tn(.7), caps=False)
    U, V = np.meshgrid(np.linspace(-2.52, 2.52, 15), np.linspace(-depth, .10, 9), indexing="ij"); n = noise3(np.stack([U.ravel(), V.ravel() * 2, 0 * U.ravel()], 1), 1.6, 9).reshape(U.shape); m.grid(np.stack([L + .10 * (V + depth) + .05 * n, V, U], 2), np.stack([U, V], 2), "soil", np.clip(band(V) * (1 + .12 * n[..., None]), 0, 1), True, .10, flip=False)
    for e in (-1, 1):                                                                # what came out, thrown to both sides
        X = np.linspace(-.1, L + .3, 21); Z = np.array([2.50, 2.62, 2.85, 3.15, 3.5, 3.8, 4.0]); prof = np.array([.06, .16, .40, .52, .34, .10, -.05]); U, W_ = np.meshgrid(X, Z, indexing="ij"); q = np.stack([U.ravel(), 0 * U.ravel(), W_.ravel() * e], 1); n = noise3(q, 1.1, 8).reshape(U.shape) * .5 + noise3(q, 3.4, 9).reshape(U.shape) * .25; m.grid(np.stack([U, prof[None] * (1 + .5 * n) + .02 * n, W_ * e], 2), np.stack([U, W_], 2), "soil", np.array([.56, .46, .38]) * (1 + .15 * n[..., None]), True, .12, flip=e > 0)
        for i in range(14): r = m.rng.uniform(.05, .16); m.stone((m.rng.uniform(0, L), .30 + r * .2, e * m.rng.normal(3.15, .28)), (r * 1.5, r, r * 1.1), "rock" if i % 3 else "soil", tn(m.rng.uniform(.6, 1.2)), rot_y(m.rng.uniform(0, 6)), 2, .25, .4, .2)

def road_ramp():
    """The trench where it leaves the ground: Ppodong's ramp going down to 1.28, claw marks across it. Starts at x=0, 5.2 long, 5 wide."""
    m = Mesh(321); road_walls(m, 5.2, ramp=2.6); X = np.linspace(-.05, 5.25, 41); claw = lambda U: -.030 * np.abs(np.sin(U * 6.6)) ** 3
    ground_grid(m, X, np.linspace(-2.56, 2.56, 15), lambda U, W_: -np.clip(U / 2.6, 0, 1) * 1.28 + claw(U + .1 * np.sin(W_ * 1.7)) * (U > .1), "soil", (.52, .43, .36), .02, 5, .12)
    m.add(P.ladder(3, 1.9), (4.4, -1.28, 2.18), rot_x(.22)); return m

def road_cut():
    """The working end of the avenue in section: each layer runs a step further out than the one on top of it. Paving ends at x=0; 5.2 long."""
    m = Mesh(322); road_walls(m, 5.2); prev = 0.0
    for i, (x1, y, skin, t) in enumerate(LAYERS[::-1]):                              # from the top down: tops and risers
        x0 = prev - .12; prev = x1; below = LAYERS[::-1][i + 1][1] if i < 5 else y; Z = np.linspace(-2.50, 2.50, 19)
        edge = lambda W_, k=i: .05 * noise3(np.stack([W_.ravel() * 1.4, 0 * W_.ravel() + k, 0 * W_.ravel()], 1), 1.0, 4).reshape(W_.shape)
        if skin != "stones":
            U, W_ = np.meshgrid(np.array([x0, (x0 + x1) / 2, x1 - .10, x1, x1 + .10, x1 + .16]), Z, indexing="ij"); n = noise3(np.stack([U.ravel(), 0 * U.ravel() + i, W_.ravel()], 1), 3.0, 6).reshape(U.shape); fall = np.array([0, 0, 0, -.03, (below - y) * .8, below - y])[:, None]; m.grid(np.stack([U + edge(W_) * (U > x0 + .01), y + fall + .012 * n, W_], 2), np.stack([U - fall, W_], 2), skin, np.array(t), True, .06, flip=True)
        for k in range({"gravel": 46, "stones": 0, "sand": 0, "soil": 12}[skin]): r = m.rng.uniform(.035, .07) if y < -.5 else m.rng.uniform(.025, .045); x = m.rng.uniform(x0 + .15, x1 + .10); m.stone((x, y + r * .15 + (below - y) * .8 * np.clip((x - x1 + .02) / .12, 0, 1), m.rng.uniform(-2.45, 2.45)), (r * 1.4, r, r * 1.15), "cut" if k % 2 else "rock", GREY * m.rng.uniform(.75, 1.15) if k % 2 else tn(m.rng.uniform(.8, 1.4)), rot_y(m.rng.uniform(0, 6)), 1, .2, .25)
        if skin == "stones":                                                         # fist stones laid by hand, and their face
            m.flat([(x0, y - .05, -2.5), (x1 + .05, y - .05, -2.5), (x1 + .05, y - .05, 2.5), (x0, y - .05, 2.5)], (0, 1, 0), "soil", np.array([.34, .30, .26]), grime=.3); m.flat([(x1 + .05, y - .05, -2.5), (x1 + .05, y - .05, 2.5), (x1 + .05, below, 2.5), (x1 + .05, below, -2.5)], (1, 0, 0), "soil", np.array([.30, .27, .24]))
            for gx in range(4):
                for gz in range(21): r = m.rng.uniform(.105, .145); m.stone((x1 - .02 - gx * .215 + m.rng.uniform(-.03, .03), y - .035 + m.rng.uniform(-.015, .015), -2.40 + gz * .24 + m.rng.uniform(-.03, .03)), (r * 1.75, r * 1.5, r * 1.7), "rock" if (gx + gz) % 3 else "cut", tn(m.rng.uniform(.7, 1.25)) if (gx + gz) % 3 else GREY * m.rng.uniform(.75, 1.0), rot_y(m.rng.uniform(0, 6)), 2 if gx < 2 else 1, .22, .35, .15)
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
    for x in (x0 + .06, -.66, .62): tubeskin(m, x - .07, x + .07, SR + .022, 32, tint=STEEL(m, 1.3)); [lip(x + s * .07, SR, SR + .022, -s) for s in (-1, 1)]; ang = np.linspace(0, tau, 37)[:-1]; [m.lathe([(.020, 0), (.016, .011), (.0002, .017)], 5, "iron", STEEL(m, 1.9), (x, SY + math.sin(a) * (SR + .022), math.cos(a) * (SR + .022)), rot_x(pi / 2 - a) if True else None) for a in ang if math.sin(a) > -.86]
    for a in np.linspace(0, tau, 9)[:-1] + .2: [m.lathe([(.016, 0), (.013, .009), (.0002, .014)], 5, "iron", STEEL(m, 1.9), (x, SY + math.sin(a) * SR, math.cos(a) * SR), rot_x(pi / 2 - a)) for x in np.concatenate([np.linspace(-1.75, -.85, 5), np.linspace(-.45, .45, 5), np.linspace(.8, 1.55, 4)])]
    for x in (-1.96, -.66, .62): m.tube(ring_pts(SR - .09, 33, x), .045, 6, "iron", STEEL(m, 1.2), caps=False)          # ribs inside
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
        y, z = SY + math.sin(a) * (SR - .30), math.cos(a) * (SR - .30); m.tube([(-1.95, y, z), (-1.15, y, z)], .085, 10, "iron", STEEL(m, 1.2)); m.tube([(-2.42, y, z), (-1.95, y, z)], .045, 8, "iron", STEEL(m, 2.2)); m.lathe([(.0002, 0), (.13, 0), (.13, .05), (.05, .07)], 10, "iron", STEEL(m, 1.4), (-2.47, y, z), rot_z(-pi / 2)); [m.lathe([(.055, x), (.062, x + .012), (.055, x + .024)], 8, "iron", STEEL(m, 2.0), (-2.42, y, z), rot_z(-pi / 2)) for x in np.linspace(.03, .40, 8)]; m.slab((-1.5, y * .985 + SY * .015, z * 1.09), (.5, .16, .16), "iron", STEEL(m, 1.2))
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
    """The same steel gone cold: rods sorted by length on bearers, a few hoops bent for the next ring."""
    m = Mesh(345); [m.beam((x, .06, -.55), (x, .06, .55), .12, .12, tint=vary(m, .9), rough=.01) for x in (-.8, .8)]; rust = lambda: np.clip(STEEL(m, 1.0, .3) * [1.18, .95, .82], 0, 1)
    for i in range(26): x = m.rng.uniform(-.06, .06); z = -.46 + .083 * (i % 12) + .04 * (i // 12); m.tube([(-1.25 + x, .145 + .055 * (i // 12), z), (1.25 + x, .145 + .055 * (i // 12), z)], .026, 5, "iron", rust())
    for i in range(3): A = np.linspace(.1, pi - .1, 15); m.tube(np.stack([-1.5 - .05 * i + 0 * A, np.sin(A) * 1.35 + .02 - .16 * (0 * A + 1), np.cos(A) * 1.35], 1), .024, 5, "iron", rust())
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
    m = Mesh(347); Y, Z = np.concatenate([[-.2], np.linspace(0, 6.1, 34)]), np.linspace(-4.7, 4.7, 48); U, V = np.meshgrid(Y, Z, indexing="ij"); d = np.hypot(U - SY, V); th = np.arctan2(U - SY, V); q = np.stack([0 * U.ravel(), U.ravel(), V.ravel()], 1)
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

def loose_heap(kind):
    """What the carts tipped beside the job, a shovel in it."""
    m = Mesh(325); h = {"sand": ("sand", (.62, .56, .46), 1.35, .72, 0, None), "gravel": ("gravel", (.60, .58, .55), 1.25, .62, 40, "rock"), "peat": ("soil", BLACK * 1.1, 1.3, .60, 20, None)}[kind]; heap(m, (0, 0, 0), h[2], h[3], h[0], h[1], 20, 7, h[4], .06, h[5]); put(m, P.shovel(5), (.55, .28, .3), rot_x(.25) @ rot_z(.3)); return m

STEPS = {
    "ord_sample": (ord_sample, dict(ground=0)), "ord_cover": (ord_cover, dict(ground=0)), "ord_desk": (ord_desk, dict(ground=0)), "ord_papers": (ord_papers, dict(around=lambda: STAY_("ord_desk", ord_desk))), "ord_papers_few": (lambda: ord_papers(False), dict(around=lambda: STAY_("ord_desk", ord_desk))), "faggot": (faggot, dict(ground=0)),
    "ondol_panel": (ondol_panel, dict(indoor=.08)), "ondol_split": (ondol_split, IN), "ondol_clay": (ondol_clay, IN),
    "road_ramp": (road_ramp, {}), "road_cut": (road_cut, {}), "plank_way": (plank_way, dict(ground=0)), "rope_rail": (rope_rail, dict(ground=0)),
    "heap_sand": (lambda: loose_heap("sand"), dict(ground=0)), "heap_gravel": (lambda: loose_heap("gravel"), dict(ground=0)),
    "sh_drum": (sh_drum, dict(ground=0)), "sh_ring": (sh_ring, dict(ground=0)), "sh_hot": (sh_hot, dict(light=False)), "sh_cut": (lambda: sh_hot(True), dict(light=False)), "sh_cold": (sh_cold, dict(ground=0)), "sh_pipe": (sh_pipe, dict(ground=0)), "sh_face": (sh_face, dict(around=lambda: mine_air(), fill=.004)), "sh_plates": (sh_plates, dict(ground=0)),
#STEPS
}

def STAY_(id_, fn):
    if id_ not in STAY: STAY[id_] = fn(); STAY[id_].lamps = []
    return STAY[id_]

if __name__ == "__main__": bake(STEPS)
