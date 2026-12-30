"""The market donkey: a small grey-dun with the dark cross on its back, pale muzzle and
spectacles, and ears that say more than it does. Built from donkey anatomy; ours."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beast_quad import *

RIG = Rig([("root", None, (0, 0, 0)), ("hips", "root", (0, .98, -.34)), ("spine", "hips", (0, .98, -.06)), ("chest", "spine", (0, .96, .20)), ("neck", "chest", (0, 1.02, .38)), ("neck2", "neck", (0, 1.19, .54)), ("head", "neck2", (0, 1.38, .69)), ("jaw", "head", (0, 1.29, .755)), ("ear*", "head", (.048, 1.455, .675)), ("ear2*", "ear*", (.070, 1.58, .655)), ("lid*", "head", (.0720, 1.347, .812)),
    ("arm*", "chest", (.112, .76, .345)), ("fore*", "arm*", (.112, .365, .350)), ("hand*", "fore*", (.112, .115, .330)), ("thigh*", "hips", (.108, .90, -.37)), ("shin*", "thigh*", (.130, .665, -.285)), ("hock*", "shin*", (.115, .415, -.505)), ("foot*", "hock*", (.115, .115, -.480)), ("tail", "hips", (0, 1.075, -.555)), ("tail2", "tail", (0, .87, -.640)), ("tail3", "tail2", (0, .66, -.655))])
EYE = V(.0720, 1.347, .812); ER = .0205; EAX = norm(V(.90, .10, .42)); EROT = (-10, 24, -13); EC = V(.076, 1.585, .655); EAR = V(.041, .140, .017); EN = (euler(*EROT) @ V(0, 0, 1)).astype(F); CUP = V(.029, .118, .024)
Q = Quad(RIG, EYE, EAX, 1)
_pose = RIG.pose
def pose(): return _pose().scale("head", 1.13)                       # a donkey is a good part head
RIG.pose = pose


def body():
    b = Body(); A = lambda *a, **k: b.ell(*a, side=False, **k)
    A("spine", (0, .895, -.08), (.232, .238, .40), k=.10); A("spine", (0, .845, -.10), (.215, .200, .34), k=.10); A("hips", (0, .965, -.36), (.200, .200, .225), k=.10); A("chest", (0, .900, .22), (.190, .245, .235), k=.12); A("chest", (0, 1.085, .20), (.060, .080, .20), k=.10); A("spine", (0, 1.075, -.08), (.075, .050, .30), k=.10); A("chest", (0, .845, .405), (.120, .150, .105), k=.09)
    b.ell("hips", (.085, 1.085, -.40), (.075, .055, .10), .09); b.ell("arm", (.118, .885, .315), (.072, .200, .105), .08, (18, 0, -6)); b.ell("arm", (.118, .755, .345), (.066, .090, .082), .06)
    A("neck", (0, 1.095, .465), (.090, .150, .255), k=.10, rot=(-46, 0, 0)); A("neck2", (0, 1.265, .600), (.070, .112, .170), k=.09, rot=(-52, 0, 0))
    A("head", (0, 1.385, .735), (.080, .083, .105), k=.05, rot=(30, 0, 0)); b.cone("head", (0, 1.360, .785), (0, 1.185, .945), .070, .049, .05, side=False); A("head", (0, 1.150, .985), (.053, .056, .060), k=.04, rot=(40, 0, 0)); b.ell("jaw", (.036, 1.285, .765), (.036, .076, .066), .04, (40, 0, 0)); b.cone("jaw", (0, 1.250, .790), (0, 1.120, .940), .046, .031, .04, side=False, tag="jaw"); A("jaw", (0, 1.098, .968), (.036, .026, .034), k=.02, rot=(40, 0, 0), tag="jaw")
    b.ell("head", (.027, 1.155, 1.022), (.021, .026, .022), .02, (30, 30, 0)); b.ell("head", (.033, 1.158, 1.044), (.0085, .016, .012), .008, (35, 35, 24), op="cut", tag="nostril")
    b.ell("head", (.060, 1.356, .802), (.030, .029, .042), .03, (30, 0, 0)); b.ell("head", (.066, 1.366, .803), (.026, .017, .036), .012, (34, 0, 0)); b.ell("head", EYE + EAX * .004, (ER * 1.0, ER * .84, ER * 1.14), .005, (30, 0, 0), op="cut"); b.cone("head", (.045, 1.300, .850), (.030, 1.215, .925), .020, .012, .03)
    b.ell("ear", (.052, 1.465, .678), (.030, .045, .026), .03, (-10, 20, -10)).ell("ear", (.060, 1.515, .668), (.030, .070, .020), .02, EROT).ell("ear2", EC, EAR, .02, EROT).ell("ear2", EC + EN * .021, CUP, .010, EROT, op="cut", tag="cup")
    b.cone("arm", (.114, .760, .345), (.112, .560, .345), .074, .050, .06).cone("arm", (.112, .560, .345), (.112, .400, .352), .050, .036, .04).ell("fore", (.112, .368, .354), (.036, .050, .040), .03).cone("fore", (.112, .345, .346), (.112, .150, .332), .0275, .0235, .025).ell("hand", (.112, .118, .328), (.031, .034, .036), .025).cone("hand", (.112, .112, .335), (.112, .066, .366), .0265, .031, .02)
    b.ell("thigh", (.112, .860, -.385), (.090, .200, .165), .09).ell("shin", (.118, .720, -.350), (.070, .130, .110), .07, (-22, 0, 0)).cone("shin", (.124, .660, -.330), (.116, .460, -.480), .074, .036, .06).ell("hock", (.115, .420, -.508), (.031, .052, .044), .03).cone("hock", (.115, .395, -.500), (.115, .150, -.480), .0290, .0245, .025).ell("foot", (.115, .118, -.482), (.031, .034, .036), .025).cone("foot", (.115, .112, -.476), (.115, .066, -.446), .0265, .030, .02)
    for bn, x, z in (("hand", .112, .372), ("foot", .115, -.440)): b.cone(bn, (x, .060, z), (x, .020, z + .012), .036, .0425, .010, tag="hoof").cone(bn, (x, -.055, z - .04), (x, -.055, z + .06), .055, .055, .006, op="cut")
    b.cone("tail", (0, 1.095, -.535), (0, .87, -.640), .040, .024, .05, side=False).cone("tail2", (0, .87, -.640), (0, .66, -.655), .024, .018, .01, side=False).cone("tail3", (0, .66, -.655), (0, .58, -.655), .0125, .009, .01, side=False)
    def form(p):
        x, y, z = np.moveaxis(p, -1, 0); x = np.abs(x); rib = np.sin((z + .22 * (y - .9)) * 2 * np.pi / .058) * smooth(-.36, -.20, z) * smooth(.20, .06, z) * smooth(.72, .80, y) * smooth(1.02, .94, y); vein = np.exp(-((x - .049 - .010 * np.sin(y * 60)) / .004) ** 2) * smooth(1.18, 1.22, y) * smooth(1.31, 1.28, y) * smooth(.80, .84, z)
        ten = np.exp(-((z - .318) / .006) ** 2) * smooth(.16, .20, y) * smooth(.34, .30, y) * smooth(.2, .25, z) - .7 * np.exp(-((z - .332) / .005) ** 2) * smooth(.16, .20, y) * smooth(.34, .30, y); return .0012 * rib + .0016 * vein + .0022 * ten
    b.disp = form; return b


def lips(q, w=.0035):
    x, y, z = np.moveaxis(q, -1, 0); s = (z - .955) * .77 - (y - 1.150) * .64; t = (y - 1.150) * .77 + (z - .955) * .64; return np.exp(-((t + .036 - .010 * smooth(.02, -.05, s)) / w) ** 2) * smooth(-.062, -.045, s)          # s runs along the face, t across it


def flow(p, n):
    q = p.copy(); x, y, z = q.T; f = np.tile(V(0, -.55, -1), (len(p), 1)); belly = smooth(.95, .75, y)[:, None]; f = mix(f, V(0, -.9, -.6), belly); neck = (smooth(.36, .50, z) * smooth(.95, 1.05, y))[:, None]; f = mix(f, V(0, -1, -.45), neck); head = (smooth(.70, .80, z) * smooth(1.05, 1.1, y))[:, None]; f = mix(f, V(0, .75, -.65), head)
    leg = smooth(.70, .60, y)[:, None]; f = mix(f, V(0, -1, .05), leg); ear = smooth(1.44, 1.48, y)[:, None]; f = mix(f, V(0, 1, -.05), ear); tail = (smooth(-.52, -.57, z))[:, None]; return mix(f, V(0, -1, -.2), tail)


def paint(s):
    b, p, n = s.body, s.p, s.N; q = p.copy(); q[:, 0] = np.abs(q[:, 0]); x, y, z = q.T; big = fbm(p, 5, 3); med = fbm(p, 17, 3, 1); D = b.bone_dist(q, RIG.names); near = lambda *a: np.min(D[:, [RIG.ix[k] for k in a]], 1)
    dun, dark, pale, sable, skin, warm = map(hexc, ("#776b60", "#574c45", "#c4b9aa", "#2a221e", "#443a36", "#8a7560")); head = smooth(.70, .78, z) * smooth(1.05, 1.10, y); legs = smooth(.62, .40, y)
    col = mix(dun, warm, (smooth(.42, .70, big) * .55)[:, None]); col = mix(col, dark, (smooth(.98, 1.14, y + (med - .5) * .08) * .45 * (1 - head))[:, None]); col = mix(col, pale, (smooth(.80, .66, y + (med - .5) * .07 + .5 * smooth(.10, .22, x) * .12) * smooth(.52, .62, y) * smooth(.46, .36, np.abs(z)) * .85)[:, None])
    inner = smooth(.10, .07, x) * smooth(.70, .55, y); col = mix(col, pale, (inner * .7 * smooth(.2, .3, y))[:, None]); col = mix(col, dark, (legs * .30)[:, None]); bars = smooth(.15, .7, np.sin((y + .02 * (med - .5) + .012 * np.sin(z * 90)) * 2 * np.pi / .062)) * smooth(.56, .50, y) * smooth(.26, .32, y); col = mix(col, sable, (bars * .28)[:, None])
    stripe = smooth(.022, .010, x + (med - .5) * .012) * smooth(1.0, 1.05, y) * smooth(.60, .40, z) + smooth(-.53, -.56, z) * smooth(.018, .008, x) * smooth(.8, .9, y); cross = smooth(.020, .009, np.abs(z - .195 - .10 * (1.13 - y) + (med - .5) * .010)) * smooth(.80, .92, y); col = mix(col, sable, np.clip(np.maximum(stripe, cross) * .82, 0, 1)[:, None])
    along = (z - .955) * .77 - (y - 1.150) * .64; muz = smooth(-.085, -.045, along + (med - .5) * .03) * head; col = mix(col, pale, (muz * .95)[:, None]); col = mix(col, skin * 1.25, (smooth(-.010, .045, along + (med - .5) * .02) * head * .62)[:, None]); col = mix(col, skin, np.clip(lips(q) * .9 + smooth(.006, -.002, b.tag(p, "nostril")), 0, 1)[:, None])
    ey = np.linalg.norm(q - EYE, axis=1); col = mix(col, pale, (smooth(.050, .030, np.linalg.norm((q - EYE) * V(1, 1.1, .9), axis=1) + (med - .5) * .018) * .80)[:, None]); col = mix(col, sable, smooth(ER * 1.42, ER * 1.16, ey)[:, None])
    fore = smooth(.05, .02, x) * smooth(1.30, 1.40, y) * head; col = mix(col, warm * .85, (fore * .5)[:, None]); ear = smooth(1.45, 1.49, y); cup = smooth(.006, -.004, d_ell(q, EC + EN * .021, CUP, euler(*EROT))) * ear; col = mix(col, mix(pale, hexc("#c9a596"), smooth(.4, .7, med)[:, None]), (cup * .85)[:, None]); tip = np.maximum(smooth(1.655, 1.70, y), smooth(.030, .037, np.abs((q - EC) @ euler(*EROT).astype(F))[:, 0]) * .8) * ear; col = mix(col, sable, (tip * .85)[:, None])
    hoof = smooth(.006, -.002, b.tag(p, "hoof")); ringed = .85 + .15 * np.sin(y * 2 * np.pi / .009 + med * 5); hc = mix(hexc("#3a322b"), hexc("#5b5044"), smooth(.4, .7, med)[:, None]) * ringed[:, None]; coro = smooth(.075, .062, y) * smooth(.050, .060, y); col = mix(col, sable, (coro * .5)[:, None])
    fine = lic(p, s.T, 330, .038, 11); lock = lic(p, s.T, 110, .075, 9, 1); clump = lic(p, s.T, 38, .12, 7, 2); fur = (1 - hoof) * (1 - smooth(ER * 1.3, ER * 1.1, ey)); col = col * (1 + fur * (.62 * (fine - .5) + .55 * (lock - .5) + .30 * (clump - .5)))[:, None]; col = mix(col, hc, hoof[:, None])
    dust = smooth(.30, .0, y + (med - .5) * .16) * .40; col = mix(col, hexc("#8b7a63"), (dust * (1 - .4 * hoof))[:, None]); s.ao = ao_field(b, p, n, .16, -.01); col = col * mix(.42, 1.06, s.ao)[:, None]
    fh = lambda r: (lic(r, s.T, 330, .038, 5) * .0008 + lic(r, s.T, 110, .075, 5, 1) * .0017 + lic(r, s.T, 38, .12, 5, 2) * .0022) * fur + .0006 * fbm(r, 90, 2) * (1 - fur)
    rough = mix(.78, .52, hoof); rough = mix(rough, .42, (smooth(.0, .045, along) * head * .8)); rough = mix(rough, .26, smooth(ER * 1.35, ER * 1.1, ey)); return col, np.concatenate([s.normals(fh, .0016), rough[:, None]], 1)


# ------------------------------------------------------------------ motion
PH = {"foot": 0., "hand": .75}
def swish(P, u, a, k=2): P.rot("tail", z=a * S(u, k), x=2); P.rot("tail2", z=a * 1.3 * S(u, k, -.12)); P.rot("tail3", z=a * 1.5 * S(u, k, -.24)); return P
def idle(u):
    P = RIG.pose(); b = Q.breathe(P, u, 1, 3); look = bump(u, .16, .40); down = bump(u, .55, .92); P.move("hips", x=.014 * S(u), y=.002 * b); P.rot("hips", z=1.4 * S(u)); P.rot("neck", x=12 * down - 3 * look + .4 * b, y=9 * look); P.rot("neck2", x=9 * down, y=10 * look); P.rot("head", x=-6 * down + .5 * b, y=12 * look, z=5 * look); P.rot("jaw", x=2.0 * max(0, S(u, 9)) * bump(u, .60, .88))
    P.rot("ear_L", y=-30 * bump(u, .14, .34), x=-16 * bump(u, .62, .80)); P.rot("ear_R", y=34 * bump(u, .30, .46), x=-34 * bump(u, .70, .78, .4)); P.rot("ear_L", z=-14 * abs(S(u, 22)) * bump(u, .47, .52)); P.rot("ear2", x=-6 * down); swish(P, u, 20 * bump(u, .02, .24) + 16 * bump(u, .60, .80) + 2, 9); Q.blink(P, max(.36, bump(u, .08, .10), bump(u, .33, .35), .35 * down, bump(u, .66, .685), bump(u, .84, .86)))
    rest = bump(u, .02, .98, .10); return Q.feet(P, lambda n, m: ((0, .020 * rest, .085 * rest), 34 * rest) if n == "foot" and m < 0 else ((0, 0, 0), 0))              # one hind hoof tipped, as they stand for hours
def walk(u):
    P = RIG.pose(); Q.breathe(P, u, .6, 1); P.move("hips", y=.010 * S(u, 2, .05) - .012, x=.010 * S(u)); P.rot("hips", y=2.5 * S(u), z=2.4 * S(u, 1, .1), x=.8 * S(u, 2, .3)); P.rot("spine", y=-2.5 * S(u)); P.rot("chest", y=-1.5 * S(u), z=-2.2 * S(u, 1, .1)); nod = S(u, 2, .40); P.rot("neck", x=6 + 3.2 * nod); P.rot("neck2", x=2 + 1.5 * S(u, 2, .34)); P.rot("head", x=-3 - 3.0 * S(u, 2, .34)); P.rot("ear", x=-10 + 9 * S(u, 2, .22), z=-3 * S(u, 2, .3)); P.rot("ear2", x=6 * S(u, 2, .08)); swish(P, u, 7, 1); Q.blink(P, .36); return Q.gait(P, u, .50, .085, .62, PH, 58)
def trot(u):
    P = RIG.pose(); P.move("hips", y=.030 * S(u, 2, .15) - .010); P.rot("hips", y=2 * S(u), x=1.0 * S(u, 2, .3)); P.rot("neck", x=-6 + 2 * S(u, 2, .4)); P.rot("head", x=3 - 2 * S(u, 2, .3)); P.rot("ear", x=-22 + 10 * S(u, 2, .2)); swish(P, u, 6, 1); P.rot("tail", x=16); Q.blink(P, 0); return Q.gait(P, u, .62, .13, .46, {"foot": 0., "hand": .5}, 78)
def eat(u):
    """Nose in the hay, pulling and chewing."""
    P = RIG.pose(); b = Q.breathe(P, u, .8, 2); tug = bump(u, .30, .46) + bump(u, .80, .92); P.rot("chest", x=5); P.move("chest", y=-.02); P.rot("neck", x=46 - 6 * tug, y=4 * S(u)); P.rot("neck2", x=24 - 7 * tug, y=5 * S(u, 1, .2)); P.rot("head", x=-26 + 7 * tug, y=5 * S(u, 2), z=4 * S(u)); P.rot("jaw", x=3 + 3.5 * S(u, 8), y=2.5 * S(u, 8, .25)); P.rot("ear", x=-14 + 5 * S(u, 3), z=5 * S(u, 1, .4)); P.rot("ear_R", y=24 * bump(u, .5, .7)); swish(P, u, 15 * bump(u, .1, .5) + 2, 6); Q.blink(P, max(.3, bump(u, .55, .60))); return Q.feet(P, lambda n, m: ((.02, 0, .05 * m), 0) if n == "hand" else ((0, 0, -.02 * m), 0))
def bray(u):
    P = RIG.pose(); up = bump(u, .06, .92, .16); saw = max(0, S(u, 5)); P.rot("hips", x=1.5 * up); P.rot("chest", x=-3 * up * saw); P.scale("spine", 1 + .05 * up * saw, 1 + .05 * up * saw, 1); P.scale("chest", 1 / (1 + .05 * up * saw), 1 / (1 + .05 * up * saw), 1); P.rot("neck", x=-16 * up - 5 * saw * up); P.rot("neck2", x=-13 * up - 4 * saw * up); P.rot("head", x=-20 * up - 6 * saw * up); P.rot("jaw", x=(6 + 17 * saw) * up); P.rot("ear", x=-52 * up); swish(P, u, 10 * up, 4); Q.blink(P, .55 * up); return Q.feet(P)


def extras(b, s):
    N = RIG.names; rng = np.random.default_rng(5); eye = ball(EYE, ER, EAX, N, "head", "Eye", 18, 12); lid = ball(EYE, ER * 1.07, EAX, N, "lid_L", "Hide", 14, 7, np.radians(80)); i = np.argmin(np.linalg.norm(s.co - V(.082, 1.40, .79), axis=1)); lid["uv"][:] = s.uvt.reshape(-1, 2)[np.nonzero(s.tri.reshape(-1) == i)[0][0]]; lid["col"][:] = V(.8, 0, 0, .5)
    # the upright mane, along the crest from the poll to the withers
    t = np.sort(rng.random(340)); crest = np.stack([rng.normal(0, .007, 340), np.zeros(340), .655 - .40 * t], 1).astype(F); top = np.zeros(340)
    lo = np.full(340, .9); hi = np.full(340, 1.62); lo = 1.40 - .32 * t
    for _ in range(20): m = (lo + hi) / 2; q = b(np.stack([crest[:, 0], m, crest[:, 2]], 1).astype(F), False) < 0; lo = np.where(q, m, lo); hi = np.where(q, hi, m)
    crest[:, 1] = lo - .008; up = b.grad(crest + V(0, .008, 0), .01, False); d = norm(up + rng.normal(0, .16, (340, 3)) + V(0, .1, .25)); L = (.052 + .020 * rng.random(340)) * (.45 + .55 * np.sin(np.pi * np.clip(t * .92 + .08, 0, 1)) ** .5); W = 1 / (np.maximum(b.bone_dist(crest, N), 0) + .03) ** 2.4; W[b.bone_dist(crest, N) > 8] = 0; W[:, [N.index(k) for k in ("ear_L", "ear_R", "ear2_L", "ear2_R", "lid_L", "lid_R")]] = 0; W /= W.sum(1, keepdims=True)
    mane = blades(RIG, crest, d, L, np.full(340, .0062), "Mane", rng, (0, -.10, .05), 4, .75 + .5 * rng.random(340), W=W)
    fr = np.stack([rng.normal(0, .016, 34), 1.452 + rng.normal(0, .005, 34), .715 + rng.random(34) * .02], 1).astype(F); lock = blades(RIG, fr, np.stack([rng.normal(0, .35, 34), np.full(34, .1), np.ones(34)], 1), .055 + .04 * rng.random(34), np.full(34, .006), "Mane", rng, (0, -.9, 0), 4, .75 + .5 * rng.random(34), bone="head")
    k = 170; a = np.stack([rng.normal(0, .006, k), .570 + .20 * rng.random(k) ** 1.5, -.655 + rng.normal(0, .006, k)], 1).astype(F); tuft = blades(RIG, a, np.stack([rng.normal(0, .16, k), -np.ones(k), rng.normal(-.05, .16, k)], 1), .16 + .10 * rng.random(k), np.full(k, .0050), "Mane", rng, (0, -.05, 0), 4, .75 + .5 * rng.random(k), bone="tail3")
    lash = [tube(EYE + EAX * ER * .72 + V(0, ER * .80, 0) + V(0, 0, -.014 + .0045 * j) + V(0, 0, 0) + np.linspace(0, 1, 3)[:, None] * V(.017, -.002, .006 - .0018 * j), np.array([.0011, .0009, .0002]), N, "head", "Mane", 3, col=(.5, .5, .5, 1)) for j in range(7)]
    mir = lambda ps: join(*[q for p in ps for q in (p, flip(p, RIG))]); return mir([eye]), mir([lid]), join(mane, lock, tuft, mir(lash))


def harness(b):
    """A leather headstall for every day; the saddle, girth, breast strap and tugs for the cart."""
    st = lambda *a, **k: strap(RIG, b, *a, **k); T = norm(V(0, .72, -.69)); stall = [st((0, 1.245, .885), T, .019, n=26, far=.2), st((0, 1.375, .745), norm(V(0, .35, -.94)), .018, n=30, far=.2, up=(0, 1, 0)), st((0, 1.400, .765), norm(V(0, .95, -.30)), .016, n=26, far=.16)]
    for m in (1, -1): stall.append(cord(RIG, [V(.066 * m, 1.270, .868), V(.0765 * m, 1.300, .820), V(.0830 * m, 1.330, .770), V(.0835 * m, 1.375, .740)], .0065, "head"))
    pad = st((0, .93, .06), (0, .05, 1), .150, "Pad", .016, n=36, a0=18, a1=162, col=(1, 1, 1, 1)); girth = st((0, .93, .06), (0, .05, 1), .050, "Strap", .024, n=44); breast = st((0, .90, .12), norm(V(0, 1, .06)), .050, "Strap", .020, n=72, far=.7)
    gear = [girth, breast]
    for m in (1, -1):
        P, d, _ = cut(b, (0, .93, .06), (0, .05, 1), n=2, a0=90 - 78 * m, a1=90 - 78 * m); top = P[0]; gear += [cord(RIG, [V(.240 * m, .945, .06), V(.330 * m, .860, .07), V(.425 * m, .775, .075), V(.485 * m, .735, .075)], .012, "chest"), cord(RIG, [V(.485 * m + .042 * np.cos(a), .712 + .058 * np.sin(a), .078) for a in np.linspace(0, 2 * np.pi, 13)], .009, "chest")]
        gear.append(cord(RIG, [V(.225 * m, .930, .10), V(.262 * m, .900, -.10), V(.262 * m, .860, -.36), V(.30 * m, .80, -.60), V(.36 * m, .74, -.74)], .010, "hips"))
    return join(*stall), [join(*gear), pad]


def build(size=1024, tris=5600, h=.0085):
    b = body(); keep = lambda p: .30 + .62 * np.maximum.reduce([smooth(.66, .78, p[:, 2]) * smooth(1.0, 1.1, p[:, 1]), smooth(.62, .48, p[:, 1]) * .75, smooth(1.44, 1.48, p[:, 1])]); s = Skin(b, RIG, (-.02, -.004, -.70), (.30, 1.76, 1.10), h, tris, keep, size, flow, "donkey", weps=.020, sharp=2.7, relaxing=8, eps=.0025)
    col, rel = paint(s); save_webp("donkey.webp", s.image(col), 82); save_webp("donkey_n.webp", s.image(rel), 74); c = np.stack([ao_field(b, s.co, s.n_co, .16, -.01), 0 * s.lean, 0 * s.lean, fbm(s.co + 3, 4, 3)], 1)
    w = Writer("Donkey"); w.rig(RIG); eye, lid, hair = extras(b, s); stall, gear = harness(b); w.mesh("Body", [join(s.prim("Hide", c), lid), eye, hair, stall]); w.mesh("Harness", gear)
    w.clips([(n, sec, fn, 16 if sec > 2 else 30) for n, sec, fn in (("Idle", 9., idle), ("Walk", 1.15, walk), ("Run", .62, trot), ("Eat", 5., eat), ("Happy", 2.6, bray))]); w.save(out("donkey.glb")); print("donkey.glb", os.path.getsize(out("donkey.glb")) // 1024, "KB")


if __name__ == "__main__": build(512 if "quick" in sys.argv else 1024)
