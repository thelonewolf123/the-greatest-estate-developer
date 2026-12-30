"""Hamang, the baby hippo of the novel: tiny, chubby and pink, round everywhere (body, head,
rump and legs). It drinks a pond and swells like a water balloon. The design is ours."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beast_kit import *

RIG = Rig([("root", None, (0, 0, 0)), ("hips", "root", (0, .47, -.34)), ("spine", "hips", (0, .47, -.08)), ("chest", "spine", (0, .49, .16)), ("neck", "chest", (0, .54, .33)), ("head", "neck", (0, .60, .46)), ("jaw", "head", (0, .545, .50)), ("nostril*", "head", (.062, .645, .79)), ("ear*", "head", (.125, .735, .43)), ("lid*", "head", (.118, .712, .575)),
    ("arm*", "chest", (.150, .42, .17)), ("fore*", "arm*", (.165, .265, .125)), ("hand*", "fore*", (.165, .105, .150)), ("thigh*", "hips", (.150, .43, -.35)), ("shin*", "thigh*", (.170, .275, -.27)), ("foot*", "shin*", (.165, .115, -.365)), ("tail", "hips", (0, .53, -.565)), ("tail2", "tail", (0, .44, -.605))])
EYE = V(.118, .712, .575); ER = .040; EAX = norm(V(.72, .26, .64)); EC = V(.142, .785, .425); EROT = (-8, 42, -28); EN = (euler(*EROT) @ V(0, 0, 1)).astype(F); EAR = V(.044, .052, .017); CUP = V(.031, .039, .024)


def body():
    b = Body(); A = lambda *a, **k: b.ell(*a, side=False, **k)
    A("spine", (0, .455, -.10), (.318, .272, .37), k=.12); A("hips", (0, .470, -.36), (.285, .255, .235), k=.13); A("chest", (0, .485, .15), (.262, .236, .23), k=.13); A("spine", (0, .360, -.08), (.280, .200, .32), k=.12); A("neck", (0, .545, .33), (.182, .180, .19), k=.10)
    A("head", (0, .645, .49), (.158, .128, .170), k=.08); b.cone("head", (0, .630, .52), (0, .600, .70), .122, .108, .07, side=False); A("head", (0, .582, .735), (.150, .090, .100), k=.06); b.ell("head", (.080, .553, .765), (.083, .068, .072), .045)
    A("jaw", (0, .505, .665), (.122, .058, .155), k=.030, tag="jaw"); A("jaw", (0, .495, .52), (.110, .065, .12), k=.07); b.ell("head", (.095, .565, .55), (.078, .085, .105), .07)
    b.ell("nostril", (.062, .652, .785), (.036, .026, .036), .03).ell("nostril", (.066, .668, .806), (.010, .016, .019), .010, (30, 30, 20), op="cut", tag="nostril")
    b.ell("head", (.108, .716, .562), (.054, .050, .060), .035); b.ell("head", EYE + EAX * .012, ER * 1.02, .010, op="cut")
    b.ell("ear", EC, EAR, .022, EROT).ell("ear", (.122, .738, .425), (.030, .034, .026), .03).ell("ear", EC + EN * .022, CUP, .012, EROT, op="cut")
    b.cone("arm", (.150, .42, .17), (.170, .265, .13), .128, .098, .08).cone("fore", (.165, .265, .13), (.165, .11, .152), .076, .064, .03).ell("hand", (.166, .058, .165), (.074, .058, .078), .03, tag="foot")
    b.cone("thigh", (.150, .43, -.35), (.178, .275, -.275), .150, .108, .08).cone("shin", (.172, .275, -.275), (.166, .12, -.36), .082, .064, .03).ell("foot", (.166, .056, -.345), (.074, .056, .080), .03, tag="foot")
    for z0, bn in ((.165, "hand"), (-.345, "foot")):
        for a in (-58, -20, 18, 56): r = np.radians(a); b.ell(bn, (.166 + .066 * np.sin(r), .034, z0 + .010 + .072 * np.cos(r)), (.0275, .034, .034), .012, (0, a, 0), tag="foot")
    b.cone("tail", (0, .545, -.555), (0, .44, -.605), .030, .018, .03, side=False).cone("tail2", (0, .44, -.605), (0, .365, -.61), .018, .015, .01, side=False)
    def folds(p):
        x, y, z = np.moveaxis(p, -1, 0); neck = smooth(.24, .30, z) * smooth(.46, .40, z) * smooth(.66, .50, y); w = np.sin((z + .16 * y + .05 * np.abs(x)) * 2 * np.pi / .062); f = .0055 * np.minimum(w, .35) * neck
        leg = smooth(.24, .19, y) * smooth(.10, .14, y); f = f + .0030 * np.minimum(np.sin(y * 2 * np.pi / .036 + z * 6), .3) * leg; crease = smooth(.13, .06, np.abs(z - .03 - .3 * (y - .4))) * smooth(.40, .28, y) * .0; return f + crease
    b.disp = folds; return b


def lips(p, w=.0055):
    """The long hippo smile: along under the muzzle, then up into the cheek."""
    x, y, z = np.moveaxis(p, -1, 0); line = .528 - .010 * smooth(.10, .0, np.abs(x)) + .040 * smooth(.700, .565, z) ** 1.6; return np.exp(-((y - line) / w) ** 2) * smooth(.548, .585, z)


def flow(p, n): f = np.tile(V(0, -.25, -1), (len(p), 1)); f[p[:, 1] < .28] = (0, -1, 0); return f


def paint(s):
    b, p, n = s.body, s.p, s.N; q = p.copy(); q[:, 0] = np.abs(q[:, 0]); x, y, z = q.T; big = fbm(p, 5, 3); med = fbm(p, 18, 3, 1); fine = fbm(p, 70, 3, 2)
    storm, deep, haze, apri, rose, pale = map(hexc, ("#c98a8c", "#a96a70", "#dcaaa8", "#e2b8a8", "#b86a70", "#ecc9c2")); under = smooth(.44, .27, y + (big - .5) * .12 + .10 * smooth(.3, .6, z)) * smooth(.03, .10, y)
    col = mix(storm, deep, smooth(.50, .75, y + (big - .5) * .25)[:, None] * .45); col = mix(col, haze, (smooth(.55, .8, med) * .30)[:, None]); col = mix(col, apri, (under * .82)[:, None])
    # Tide lines: pale contour rings, as a pond leaves on a stone.
    lvl = (y + .035 * np.sin(z * 7) + (fbm(p, 6, 2, 1) - .5) * .13) / .052; ln = smooth(.36, .47, np.abs(lvl - np.floor(lvl) - .5)) * smooth(.30, .36, y) * smooth(.62, .54, y) * smooth(.26, .18, z) * smooth(.06, .14, x); col = mix(col, pale, (ln * smooth(.35, .6, med + .1) * .0)[:, None])
    cheek = smooth(.115, .045, np.linalg.norm((q - V(.155, .575, .60)) * V(.6, 1, 1), axis=1)); muz = smooth(.60, .53, y + (med - .5) * .04) * smooth(.52, .60, z); col = mix(col, apri, (np.maximum(cheek * .70, muz * .85))[:, None]); lip = lips(p, .0045); col = mix(col, rose * .55, (lip * .8)[:, None])
    top = smooth(.70, .80, z) * smooth(.60, .66, y); col = mix(col, rose, (top * .30)[:, None]); cup = smooth(.008, -.004, d_ell(q, EC + EN * .022, CUP, euler(*EROT))) * smooth(.74, .76, y); col = mix(col, rose, (cup * .85)[:, None]); nos = smooth(.008, -.002, b.tag(p, "nostril")); col = mix(col, hexc("#2a1512"), nos[:, None])
    ey = np.linalg.norm(q - EYE, axis=1); col = mix(col, rose * .8, (smooth(ER * 1.62, ER * 1.3, ey) * .55)[:, None]); col = mix(col, hexc("#1a1210"), smooth(ER * 1.24, ER * 1.10, ey)[:, None])
    foot = smooth(.10, .03, y); col = mix(col, deep, (foot * .35)[:, None]); mud = smooth(.10, .0, y + (med - .5) * .10) * .35; col = mix(col, hexc("#5a4937"), mud[:, None])
    d1, d2, idn = worley(p, 26, 5); weed = (idn > .93) * smooth(.30, .24, d1) * smooth(.55, .62, y) * smooth(.25, .1, z) * smooth(.3, .7, n[:, 1]); col = mix(col, hexc("#5f7433"), .0 * weed[:, None])
    c1, c2, _ = worley(p * V(1, 1.5, .8), 62, 9); crack = smooth(.10, .0, c2 - c1); f1, f2, _ = worley(p, 170, 12); peb = np.clip(f2 - f1, 0, .4) / .4; col = col * (.88 + .24 * fine)[:, None] * (1 - .05 * crack)[:, None]; s.ao = ao_field(b, p, n, .13, -.01); col = col * mix(.45, 1.06, s.ao)[:, None]
    def skin(r): c1, c2, _ = worley(r * V(1, 1.5, .8), 62, 9); f1, f2, _ = worley(r, 210, 12); k = 1 - .75 * smooth(ER * 1.8, ER * 1.3, np.linalg.norm(np.abs(r) * V(1, 1, 1) - EYE, axis=1)); return (.00050 * np.clip((c2 - c1) / .30, 0, 1) + .00042 * np.clip(f2 - f1, 0, .4) / .4) * k + .0012 * fbm(r, 30, 2) + .0008 * noise(r * V(1, 3, .6), 34, 1)
    rough = .50 + .12 * (fine - .5) + .20 * mud + .08 * crack - .06 * smooth(.45, .65, y); rough = mix(rough, .26, np.maximum(lip, smooth(ER * 1.35, ER * 1.1, ey))); rough = mix(rough, .6, weed); return col, np.concatenate([s.normals(skin, .0012), rough[:, None]], 1)


# ------------------------------------------------------------------ motion
S = lambda u, k=1, o=0.: np.sin(2 * np.pi * (u * k + o)); J = lambda n: RIG.pos[RIG.ix[n]]
def bump(u, a, b, soft=.3): w = (b - a) * soft; return smooth(a, a + w, u) * smooth(b, b - w, u)
def blink(P, a):
    from scipy.spatial.transform import Rotation
    for q, m in (("lid_L", 1), ("lid_R", -1)): ax = norm(np.cross(EAX * V(m, 1, 1), V(0, 1, 0))); P.L[RIG.ix[q]] = Rotation.from_rotvec(ax * np.radians(158 * (1 - a))).as_matrix()
    return P
def feet(P, off=lambda f, m: ((0, 0, 0), 0)):
    for s, m in (("_L", 1), ("_R", -1)):
        d, t = off("hand", m); P.ik("arm" + s, "fore" + s, "hand" + s, J("hand" + s) + np.array(d) * (m, 1, 1), (.1 * m, .1, -1), euler(t)); d, t = off("foot", m); P.ik("thigh" + s, "shin" + s, "foot" + s, J("foot" + s) + np.array(d) * (m, 1, 1), (.1 * m, .1, 1), euler(t))
    return P
def flick(P, u, *at):
    for i, a in enumerate(at): k = bump(u, a, a + .06, .4); s, m = ("_L", 1) if i % 2 == 0 else ("_R", -1); P.rot("ear" + s, y=-34 * m * k * abs(S(u, 24)), z=-22 * m * k)
    return P
def breathe(P, u, a=1., k=1): b = S(u, k); g = 1 + .016 * a * b; P.scale("spine", g, g, 1); P.scale("chest", 1 / g, 1 / g, 1); n = 1 + .10 * a * max(0, S(u, k, .15)); P.scale("nostril", n); return b
def idle(u):
    P = RIG.pose(); b = breathe(P, u, 1, 2); up = bump(u, .20, .50); P.move("hips", x=.010 * S(u), y=.003 * b); P.rot("hips", z=1.2 * S(u)); P.rot("neck", x=-7 * up + b * .6, y=10 * (bump(u, .58, .88)) * 1.); P.rot("head", x=-13 * up + .8 * b, y=9 * bump(u, .58, .88), z=10 * bump(u, .24, .48) - 5 * bump(u, .60, .86)); P.rot("jaw", x=1.5 + 1.2 * S(u, 4) * bump(u, .60, .86)); flick(P, u, .12, .42, .66, .92); P.rot("tail", z=22 * S(u, 8) * bump(u, .50, .74), x=5); P.rot("tail2", z=26 * S(u, 8, -.12) * bump(u, .50, .74))
    blink(P, max(bump(u, .08, .105), bump(u, .37, .40), bump(u, .42, .445), bump(u, .80, .825))); return feet(P)
def gait(u, reach, lift, duty, bob, ph):
    P = RIG.pose(); breathe(P, u, .5, 1); P.move("hips", y=bob * S(u, 2, .1) - .012, x=.012 * S(u)); P.rot("hips", y=4 * S(u), z=3.5 * S(u, 1, .1), x=1.6 * S(u, 2, .3)); P.rot("spine", y=-4 * S(u)); P.rot("chest", y=-3 * S(u), z=-3 * S(u, 1, .1)); P.rot("neck", x=3 * S(u, 2, .45) + 2); P.rot("head", x=4 * S(u, 2, .35) - 1, y=2 * S(u)); P.rot("jaw", x=1.5 + 2 * S(u, 2, .2)); P.rot("ear", z=-9 * S(u, 2, .2), y=-6); P.rot("tail", z=16 * S(u)); P.rot("tail2", z=18 * S(u, 1, -.12)); blink(P, bump(u, .4, .5) * 0)
    def f(n, m):
        k = (u + ph[n] + (.5 if m < 0 else 0)) % 1
        if k < duty: return (0, 0, reach * (.5 - k / duty)), 0
        t = (k - duty) / (1 - duty); return (0, lift * np.sin(np.pi * t) ** .8, reach * (-.5 + smooth(0, 1, t))), 34 * np.sin(np.pi * t)
    return feet(P, f)
def drink(u):
    """Lips to the water, gulp after gulp, and the belly swelling as it goes."""
    dn = bump(u, -.02, 1.02, .16) if False else 1.; g = (u * 6) % 1; s = np.sin(np.pi * g) ** 2; fill = .5 - .5 * np.cos(2 * np.pi * u); P = RIG.pose(); P.move("hips", y=-.012, z=-.03); P.rot("hips", x=4); P.rot("spine", x=5); P.rot("chest", x=11 + .8 * s); P.move("chest", y=-.035); P.rot("neck", x=20 + 1.5 * s); P.rot("head", x=12 - 3 * s, y=3 * S(u)); P.rot("jaw", x=7 * s + 2)
    w = 1 + .05 * s; k = 1 + .10 * fill; P.scale("neck", w); P.scale("head", 1 / w); P.scale("spine", k, k, 1 + .02 * fill); P.scale("chest", 1 / k, 1 / k, 1 / (1 + .02 * fill)); flick(P, u, .15, .55, .78); blink(P, .45 * bump(u, .2, .8) + .5 * bump(u, .45, .52)); P.rot("tail", z=26 * S(u, 6)); P.rot("tail2", z=26 * S(u, 6, -.12)); return feet(P, lambda n, m: ((.030, 0, .035), 0) if n == "hand" else ((0, 0, 0), 0))
def sleep(u):
    b = S(u); P = RIG.pose(); g = 1 + .030 * b; P.move("hips", y=-.245 + .003 * b); P.scale("spine", g, g, 1); P.scale("chest", 1 / g, 1 / g, 1); P.rot("hips", z=5); P.rot("chest", x=1, y=8); P.rot("neck", x=17 + .8 * b, y=14); P.rot("head", x=4 + .6 * b, y=12, z=5); blink(P, 1); P.scale("nostril", 1 + .16 * max(0, b)); P.rot("ear", x=-12, z=-10); flick(P, u, .55); P.rot("tail", z=20, x=-20)
    return feet(P, lambda n, m: ((.045, 0, .075), 0) if n == "hand" else ((.050, 0, .10), 0))
def happy(u):
    k = (u * 2) % 1; air = np.sin(np.pi * np.clip((k - .25) / .5, 0, 1)); sq = bump(k, -.12, .26, .5) + bump(k, .74, 1.12, .5); P = RIG.pose(); P.move("hips", y=.11 * air - .05 * sq); P.rot("hips", x=-7 * air + 3 * sq, y=6 * S(u), z=6 * S(u, 1, .1)); P.rot("chest", y=-7 * S(u)); P.rot("neck", x=-8 * air + 5 * sq); P.rot("head", x=-15 * air + 6 * sq, z=9 * S(u)); P.rot("jaw", x=16 * air + 4); P.rot("ear", z=-26 * S(u, 4)); P.rot("tail", z=34 * S(u, 6)); P.rot("tail2", z=30 * S(u, 6, -.12)); blink(P, .8 * bump(k, .28, .78))
    return feet(P, lambda n, m: ((0, .10 * air + .012 * air, .02 * air * (1 if n == "hand" else -1)), 24 * air))


def extras(uv_lid):
    N = RIG.names; rng = np.random.default_rng(5); eye = ball(EYE, ER, EAX, N, "head", "Eye", 20, 14); lid = ball(EYE, ER * 1.055, EAX, N, "lid_L", "Hide", 16, 7, np.radians(78)); lid["uv"][:] = uv_lid; lid["col"][:] = V(.9, 0, 0, .5); hair = []; nail = []
    for i in range(16): u = rng.random(); a = V(.03 + .10 * u, .560 + .05 * rng.random(), .835 - .05 * u); d = norm(V(.5 * u + .1, -.15 + rng.normal(0, .15), 1)); t = np.linspace(0, 1, 3)[:, None]; hair.append(tube(a + d * t * rng.uniform(.018, .034) + V(0, -.006, 0) * t * t, .0009 * (1 - t[:, 0] * .7), N, "head", "Whisker", 3))
    for i in range(18): a = V(abs(rng.normal(0, .006)), .372 + .012 * rng.random(), -.611 + rng.normal(0, .007)); t = np.linspace(0, 1, 4)[:, None]; hair.append(tube(a + norm(V(rng.normal(0, .3) * .5 + .1, -1, rng.normal(-.1, .3))) * t * rng.uniform(.045, .075), .0017 * (1 - t[:, 0] * .7), N, "tail2", "Bristle", 3))
    for z0, bn in ((.165, "hand_L"), (-.345, "foot_L")):
        for a in (-58, -20, 18, 56): r = np.radians(a); D = V(np.sin(r), 0, np.cos(r)); nail.append(ball(V(.166, .030, z0 + .010) + D * .092, .018, norm(D + V(0, .45, 0)), N, bn, "Claw", 8, 4, np.radians(80), squash=(1, 1.15, 1)))
    mir = lambda ps: join(*[q for p in ps for q in (p, flip(p, RIG))]); return mir([eye]), mir([lid]), mir([h for h in hair if h["mat"] == "Whisker"]), mir([h for h in hair if h["mat"] == "Bristle"]), mir(nail)


def build(size=1024, tris=3800, h=.0075):
    b = body(); keep = lambda p: .15 + .75 * np.maximum(smooth(.42, .56, p[:, 2]), np.maximum(smooth(.09, .05, p[:, 1]) * .7, 1.2 * smooth(.012, .0, np.minimum(d_ell(p, EC, EAR, euler(*EROT)), np.abs(np.linalg.norm(p - EYE, axis=1) - ER) - .004)))); s = Skin(b, RIG, (-.02, -.02, -.68), (.34, .88, .90), h, tris, keep, size, flow, "hippo", weps=.03, sharp=2.6, relaxing=7, eps=.0025); col, rel = paint(s); save_webp("pool_hippo.webp", s.image(col), 82); save_webp("pool_hippo_n.webp", s.image(rel), 76)
    i = np.argmin(np.linalg.norm(s.co - V(.045, .768, .47), axis=1)); uv = s.uvt.reshape(-1, 2)[np.nonzero(s.tri.reshape(-1) == i)[0][0]]; c = np.stack([ao_field(b, s.co, s.n_co, .13, -.01), 0 * s.lean, 0 * s.lean, fbm(s.co + 3, 4, 3)], 1)
    w = Writer("PoolHippo"); w.rig(RIG); eye, lid, wh, br, na = extras(uv); w.mesh("Body", [join(s.prim("Hide", c), lid), eye, wh, br, na])
    w.clips([(n, sec, fn, 16 if sec > 2 else 30) for n, sec, fn in (("Idle", 6., idle), ("Walk", 1.05, lambda u: gait(u, .24, .055, .64, .008, {"hand": .75, "foot": 0.})), ("Run", .52, lambda u: gait(u, .34, .085, .48, .018, {"hand": .5, "foot": 0.})), ("Eat", 4., drink), ("Sleep", 4.5, sleep), ("Happy", 1.1, happy))])
    w.save(OUT + "pool_hippo.glb"); print("pool_hippo.glb", os.path.getsize(OUT + "pool_hippo.glb") // 1024, "KB")


if __name__ == "__main__": build(512 if "quick" in sys.argv else 1024)
