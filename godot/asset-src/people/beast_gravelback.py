"""Gravelback: a low lime-eater under a shell of living boulders. Tucked in, it is a rock
with moss on it; standing, it has a mason's trowel of a jaw and old amber eyes."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beast_kit import *

RIG = Rig([("root", None, (0, 0, 0)), ("body", "root", (0, .50, 0)), ("neck", "body", (0, .43, .66)), ("head", "neck", (0, .46, .90)), ("jaw", "head", (0, .39, .96)), ("lid*", "head", (.158, .545, 1.085)),
    ("arm*", "body", (.44, .40, .46)), ("fore*", "arm*", (.60, .26, .50)), ("hand*", "fore*", (.60, .10, .56)), ("thigh*", "body", (.44, .40, -.46)), ("shin*", "thigh*", (.62, .27, -.40)), ("foot*", "shin*", (.60, .10, -.50)),
    ("tail", "body", (0, .40, -.80)), ("tail2", "tail", (0, .34, -1.03)), ("tail3", "tail2", (0, .28, -1.24))])
EYE = V(.158, .545, 1.085); ER = .052; EAX = norm(V(.62, .34, .70))
# The shell's stones: place, size, turn. Middle ones stand on the ridge, the rest lean on them.
ROCKS = [((0, .82, .02), (.44, .33, .37), (4, 25, 3)), ((0, .73, .46), (.38, .27, .29), (18, 60, 0)), ((0, .73, -.45), (.40, .28, .31), (-16, 10, 5))]
SIDES = [((.45, .67, .27), (.30, .27, .31), (8, 30, -24)), ((.46, .65, -.22), (.31, .26, .32), (-6, -20, -26)), ((.33, .60, .66), (.25, .20, .20), (20, 40, -14)), ((.34, .57, -.70), (.26, .20, .21), (-20, 15, -16)), ((.65, .49, .06), (.17, .17, .25), (0, 12, -34)), ((.60, .46, .47), (.16, .14, .19), (10, 34, -30)), ((.60, .45, -.47), (.17, .14, .20), (-8, -30, -30)), ((.24, .93, .24), (.21, .15, .20), (10, 70, -12)), ((.25, .90, -.24), (.22, .17, .19), (-10, 40, -14))]


def facet(p, c, r, rot, cuts):
    """A boulder: an ellipsoid with flat faces broken off it."""
    q = (p - V(*c)) @ euler(*rot).astype(F) / V(*r); d = np.linalg.norm(q, axis=-1) - 1
    for n, h in cuts: d = smin_max(d, q @ n - h)
    return d * min(r)
def smin_max(a, b, k=.12): return -smin(-a, -b, k)
_r = np.random.default_rng(12); CUTS = {}
def rocks(p):
    """Distance to the nearest two stones, and which one it is."""
    x = np.abs(p[..., 0]); q = np.stack([x, p[..., 1], p[..., 2]], -1); d1 = np.full(x.shape, 9., F); d2 = d1.copy(); who = np.zeros(x.shape, int)
    for i, (c, r, rot) in enumerate(ROCKS + SIDES):
        if i not in CUTS: CUTS[i] = [(norm(_r.normal(size=3) + (0, .25, 0)).astype(F), _r.uniform(.74, .92)) for _ in range(11)]
        d = facet(q, c, r, rot, CUTS[i]); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1); who = np.where(m, i, who)
    return d1, d2, who


class Beastie(Body):
    def _eval(self, p, disp, tags):
        soft = super()._eval(p, False, tags)
        if tags is not None: return soft
        if disp:
            z, y = p[:, 2], p[:, 1]; soft = soft - .010 * np.minimum(np.sin((z + .3 * y) * 2 * np.pi / .085), .3) * smooth(.60, .66, z) * smooth(.86, .80, z) - .0055 * np.minimum(np.sin(y * 2 * np.pi / .05 + 2 * z), .3) * smooth(.09, .14, y) * smooth(.30, .24, y) * smooth(.45, .52, np.abs(p[:, 0]))
            soft = soft - .008 * (fbm(p, 9, 3) - .5)
        d1, d2, _ = rocks(p); st = d1
        if disp: st = st - .030 * (fbm(p, 4.2, 4, 1) - .5) - .012 * (fbm(p, 17, 3, 2) - .5)
        st = np.maximum(st, .30 + .05 * noise(p, 5, 1) - p[:, 1]); return smin(soft, st, .025)
    def bone_dist(self, p, bones): d = super().bone_dist(p, bones); j = bones.index("body"); d[:, j] = np.minimum(d[:, j], rocks(p)[0]); return d


def body():
    b = Beastie(); A = lambda *a, **k: b.ell(*a, side=False, **k)
    A("body", (0, .46, 0), (.54, .20, .74), k=.05); b.cone("neck", (0, .43, .60), (0, .45, .86), .175, .150, .08, side=False)
    A("head", (0, .475, .98), (.185, .135, .195), k=.07); b.cone("head", (0, .475, 1.00), (0, .425, 1.20), .125, .075, .07, side=False); A("head", (0, .405, 1.235), (.135, .040, .085), k=.05); b.ell("head", (.095, .45, 1.00), (.095, .085, .13), .05)
    b.ell("jaw", (.075, .345, 1.13), (.135, .034, .20), .035).ell("jaw", (0, .355, .99), (.13, .055, .13), .05, side=False); b.cone("jaw", (.20, .352, 1.27), (0, .350, 1.325), .024, .026, .02)
    b.ell("head", (.132, .595, 1.03), (.082, .042, .105), .025, (10, 18, -22), tag="brow").ell("head", EYE, ER * 1.25, .03).ell("head", EYE + EAX * .022, ER * 1.02, .010, op="cut"); b.ell("head", (.040, .455, 1.292), (.013, .010, .020), .010, op="cut")
    b.ell("head", (.05, .612, .93), (.07, .035, .08), .02, tag="brow")
    for n, z, k, f in (("arm", .46, (.60, .26, .50), (.60, .10, .56)), ("thigh", -.46, (.62, .27, -.40), (.60, .10, -.50))):
        lo, ft = ("fore", "hand") if n == "arm" else ("shin", "foot"); b.cone(n, (.42, .40, z), k, .150, .115, .07).cone(lo, k, f, .112, .092, .03).ell(ft, (f[0], .062, f[2] + .02), (.112, .062, .115), .035, tag="foot")
        for a in (-42, 0, 42): r = np.radians(a); c = V(f[0] + .10 * np.sin(r), .040, f[2] + .035 + .10 * np.cos(r)); b.ell(ft, c, (.036, .038, .050), .014, (0, a, 0), tag="foot")
    for i, (y, z, r) in enumerate(((.42, -.84, .125), (.375, -.97, .105), (.335, -1.09, .088), (.295, -1.20, .074), (.255, -1.30, .085))): b.ell(("tail", "tail", "tail2", "tail2", "tail3")[i], (0, y, z), (r * 1.1, r * .85, r * .95), .012, (0, 25 * i, 0), side=False, tag="tail")
    return b


def parts(b, p):
    d1, d2, who = rocks(p); brow = np.minimum(b.tag(p, "brow"), b.tag(p, "tail")); stone = np.maximum(smooth(.035, .010, d1) * smooth(.28, .36, p[..., 1]), smooth(.012, -.004, brow)); return stone, d1, d2, who
def moss_mask(b, p, n):
    stone, d1, d2, who = parts(b, p); m = fbm(p + 2, 2.7, 4, 1); seam = smooth(.075, .0, d2 - d1); return stone * smooth(.48, .60, m + .16 * seam + .22 * smooth(.35, .95, n[..., 1]) - .20) * smooth(.15, .55, n[..., 1]) * smooth(.50, .72, p[..., 1])
def flow(p, n): return np.where((p[:, 1] > .35)[:, None], V(0, -.5, -.6), V(0, -1, .1)) + .8 * np.stack([noise(p, 3, 0) - .5, 0 * p[:, 0], noise(p, 3, 1) - .5], 1)


def paint(s):
    b, p, n = s.body, s.p, s.N; q = p.copy(); q[:, 0] = np.abs(q[:, 0]); x, y, z = q.T; n1 = b.grad(p, .006); stone, d1, d2, who = parts(b, p); big = fbm(p, 3, 4); med = fbm(p, 13, 4, 1); fine = fbm(p, 60, 3, 2); grain = noise(p, 150, 1)
    own = np.array([.92, 1.06, .97, 1.12, .88, 1.03, .95, .86, 1.10, .93, 1.05, .98])[who]; warm = np.array([.2, .7, .1, .5, .0, .8, .3, .6, .2, .5, .9, .1])[who]
    st = mix(hexc("#77766f"), hexc("#8d8270"), warm[:, None]); st = mix(st, hexc("#55564f"), (smooth(.45, .75, med) * .55)[:, None]) * own[:, None] * (.82 + .36 * fine)[:, None] * (.92 + .16 * grain)[:, None]; band = smooth(.10, .0, np.abs((p[:, 1] * 9 + big * 5) % 1 - .5)) * (who % 3 == 1); st = mix(st, hexc("#b4aa96"), (band * .35)[:, None])
    streak = smooth(.52, .70, noise(p * V(1, .18, 1), 16, 2)) * smooth(.7, .1, n1[:, 1]); st = st * (1 - .30 * streak)[:, None]; seam = smooth(.050, .004, d2 - d1); st = st * (1 - .62 * seam)[:, None]; lime = smooth(.62, .74, fbm(p + 9, 5, 4)) * smooth(.12, .03, d2 - d1); st = mix(st, hexc("#d8cfba"), (lime * .8)[:, None])
    # Lichen: sage and ochre crusts with paler, crinkled rims.
    for sd, fq, c0, c1, th in ((3, 7., "#9fae8c", "#c4ccb0", .50), (8, 10., "#b9893a", "#d6ab58", .30), (15, 14., "#cfd0c4", "#e4e4da", .30)):
        a1, a2, idn = worley(p + .035 * (np.stack([noise(p, 21, k) for k in range(3)], 1) - .5), fq, sd); R = .16 + .24 * (idn * 7.3 % 1); on = (idn < th) * smooth(R, R - .05, a1 + .10 * (fine - .5)) * smooth(-.1, .35, n1[:, 1]); st = mix(st, mix(hexc(c0), hexc(c1), smooth(R * .45, R * .95, a1)[:, None]) * (.8 + .4 * fine)[:, None], (on * .82)[:, None])
    moss = moss_mask(b, p, n1); st = mix(st, mix(hexc("#3f5423"), hexc("#7d9140"), smooth(.35, .7, fbm(p, 24, 3))[:, None]) * (.75 + .5 * fine)[:, None], (moss * .95)[:, None])
    hide = mix(hexc("#7a6650"), hexc("#54453a"), smooth(.35, .7, big)[:, None]); hide = mix(hide, hexc("#a58d6c"), (smooth(.42, .30, y) * smooth(.8, 1.0, z) * .6)[:, None]); c1, c2, idc = worley(p, 24, 4); scale = np.clip((c2 - c1) / .22, 0, 1); hide = hide * (.66 + .40 * scale)[:, None] * (.88 + .24 * idc)[:, None]
    blade = smooth(1.255, 1.31, z) * smooth(.40, .37, y); hide = mix(hide, hexc("#d9cdb0") * .92, (blade * .9)[:, None]); lip = smooth(.014, .0, np.abs(y - .378 - .02 * smooth(1.1, 1., z))) * smooth(.98, 1.05, z) * (y > .30); hide = mix(hide, hexc("#2c211b"), (lip * .75)[:, None]); ey = np.linalg.norm(q - EYE, axis=1); hide = mix(hide, hexc("#1c1410"), smooth(ER * 1.28, ER * 1.08, ey)[:, None]); hide = mix(hide, hexc("#6b5a35"), (smooth(ER * 1.7, ER * 1.5, ey) * smooth(ER * 1.25, ER * 1.4, ey) * .5)[:, None])
    foot = smooth(.17, .02, y); hide = mix(hide, hexc("#6d5b45"), (foot * .55)[:, None]); col = mix(hide, st, stone[:, None]); s.ao = ao_field(b, p, n, .20, -.02); col = col * mix(.40, 1.06, s.ao)[:, None]
    fineh = lambda r: (lambda k, w: k * (.0075 * (fbm(r, 26, 4, 1) - .5) + .0022 * noise(r, 120, 2) - .005 * smooth(.10, .0, np.abs(noise(r * V(1, .5, 1), 7, 2) - .5))) + (1 - k) * (.0038 * np.clip((w[1] - w[0]) / .22, 0, 1) + .0012 * noise(r, 110, 1)) * smooth(ER * 1.1, ER * 1.5, np.linalg.norm(np.abs(r) * V(1, 1, 1) - EYE, axis=1)))(parts(b, r)[0], worley(r, 24, 4))
    rough = mix(.66 + .12 * (fine - .5), .90 - .10 * seam, stone); rough = mix(rough, .30, smooth(ER * 1.35, ER * 1.1, ey)); return col, np.concatenate([s.normals(fineh, .0026), rough[:, None]], 1)


# ------------------------------------------------------------------ motion
S = lambda u, k=1, o=0.: np.sin(2 * np.pi * (u * k + o)); J = lambda n: RIG.pos[RIG.ix[n]]
def bump(u, a, b, soft=.3): w = (b - a) * soft; return smooth(a, a + w, u) * smooth(b, b - w, u)
def blink(P, a):
    from scipy.spatial.transform import Rotation
    for q, m in (("lid_L", 1), ("lid_R", -1)): ax = norm(np.cross(EAX * V(m, 1, 1), V(0, 1, 0))); P.L[RIG.ix[q]] = Rotation.from_rotvec(ax * np.radians(150 * (1 - a))).as_matrix()
    return P
def feet(P, off=lambda f, m: ((0, 0, 0), 0)):
    for s, m in (("_L", 1), ("_R", -1)):
        d, t = off("hand", m); P.ik("arm" + s, "fore" + s, "hand" + s, J("hand" + s) + np.array(d) * (m, 1, 1), (1. * m, .25, -.6), euler(t)); d, t = off("foot", m); P.ik("thigh" + s, "shin" + s, "foot" + s, J("foot" + s) + np.array(d) * (m, 1, 1), (1. * m, .25, .6), euler(t))
    return P
def tuck(P, k): P.move("neck", z=-.30 * k, y=-.05 * k); P.move("head", z=-.16 * k, y=-.02 * k); P.rot("tail", x=-22 * k); P.rot("tail2", x=-26 * k, y=28 * k); P.rot("tail3", y=44 * k); P.move("tail", z=.14 * k); return P
def idle(u):
    b = S(u, 2); P = RIG.pose(); P.move("body", y=.006 * b); P.rot("body", z=.7 * S(u)); P.rot("neck", y=11 * (bump(u, .16, .46) - bump(u, .56, .86)), x=1.5 * b); P.rot("head", y=9 * (bump(u, .18, .46) - bump(u, .58, .86)), x=2 * S(u, 2, .2), z=5 * bump(u, .20, .44)); P.rot("jaw", x=2 + 2 * S(u, 6) * bump(u, .60, .84)); P.rot("tail", y=8 * S(u)); P.rot("tail2", y=10 * S(u, 1, -.12)); P.rot("tail3", y=12 * S(u, 1, -.2)); blink(P, max(.12, bump(u, .10, .14), bump(u, .52, .56), bump(u, .90, .94))); return feet(P)
def gait(u, reach, lift, duty, bob, ph, head=0.):
    P = RIG.pose(); P.move("body", y=bob * S(u, 2, .1) - .015, x=.02 * S(u)); P.rot("body", y=3.5 * S(u), z=3.2 * S(u, 1, .15), x=1.4 * S(u, 2, .3) + head * .15); P.rot("neck", y=-3 * S(u), x=head); P.rot("head", x=-head * .4 + 3 * S(u, 2, .4), y=-2 * S(u)); P.rot("jaw", x=3 + 3 * S(u, 2, .3)); P.rot("tail", y=11 * S(u, 1, .2)); P.rot("tail2", y=13 * S(u, 1, .08)); P.rot("tail3", y=14 * S(u, 1, -.04)); blink(P, .15 + (.25 if head else 0))
    def f(n, m):
        k = (u + ph[n] + (.5 if m < 0 else 0)) % 1
        if k < duty: return (0, 0, reach * (.5 - k / duty)), 0
        t = (k - duty) / (1 - duty); return (0, lift * np.sin(np.pi * t) ** .8, reach * (-.5 + smooth(0, 1, t))), 30 * np.sin(np.pi * t)
    return feet(P, f)
def windup(u): k = smooth(0, .6, u); P = RIG.pose(); P.move("body", z=-.13 * k, y=-.05 * k + .004 * S(u, 9)); P.rot("body", x=-7 * k, z=1.1 * S(u, 9) * k); tuck(P, .42 * k); P.rot("head", x=9 * k); P.rot("jaw", x=11 * k); P.rot("tail2", x=14 * k); blink(P, .30); scrape = bump(u, .35, .95) * (.5 + .5 * S(u, 3)); return feet(P, lambda n, m: ((0, .05 * scrape * (m > 0), -.12 * scrape * (m > 0)), 18 * scrape * (m > 0)) if n == "hand" else ((0, 0, 0), 0))
def attack(u): h = smooth(0, .22, u) * smooth(1, .55, u); P = RIG.pose(); P.move("body", z=.16 * h, y=-.03 * h); P.rot("body", x=6 * h); P.move("neck", z=.12 * h); P.move("head", z=.12 * h); P.rot("neck", x=-8 * h); P.rot("head", x=-10 * h + 20 * bump(u, .16, .55)); P.rot("jaw", x=24 * bump(u, .0, .26, .5) + 2); P.rot("tail", x=12 * h); blink(P, .2); return feet(P)
def hit(u): k = np.exp(-4 * u) * smooth(0, .08, u + .04) * smooth(1, .7, u); P = RIG.pose(); P.move("body", z=-.12 * k, y=-.05 * k); P.rot("body", x=-7 * k, z=6 * k); tuck(P, .5 * k); blink(P, .9 * k + .1); return feet(P)
def boulder(u):
    """Nobody home: rim on the ground, everything drawn in, one slow breath."""
    P = RIG.pose(); P.move("body", y=-.285 + .003 * S(u)); tuck(P, 1.); P.move("neck", z=-.34, y=.13); P.scale("neck", .72); blink(P, 1.)
    for s, m in (("_L", 1), ("_R", -1)): P.move("arm" + s, x=-.16 * m, y=.06, z=-.12); P.move("thigh" + s, x=-.16 * m, y=.06, z=.12)
    P.scale("arm", .34); P.scale("thigh", .34); return P
def flail(u, dead=0.):
    """On its back (the game turns the body over): legs row at the sky, head strains round."""
    P = RIG.pose(); a = 1 - dead; P.rot("neck", y=20 * S(u) * a, x=-14 * a + 10 * dead); P.rot("head", y=16 * S(u, 1, .1) * a, x=-14 * a + 22 * dead, z=12 * S(u, 2) * a); P.rot("jaw", x=9 + 7 * S(u, 3) * a + 6 * dead); P.rot("tail", y=22 * S(u, 2) * a, x=-14); P.rot("tail2", y=24 * S(u, 2, -.12) * a); P.rot("tail3", y=24 * S(u, 2, -.2) * a); P.rot("body", z=3 * S(u, 2) * a); blink(P, .05 + .95 * dead); ph = {("hand", 1): 0, ("hand", -1): .5, ("foot", 1): .6, ("foot", -1): .1}
    return feet(P, lambda n, m: ((-.06 * dead - .03, .10 * dead + .05 * a + .06 * a * S(u, 2, ph[n, m] + .25), .15 * a * S(u, 2, ph[n, m])), 26 * a * S(u, 2, ph[n, m] + .2) + 24 * dead))


def extras(uv):
    N = RIG.names; eye = ball(EYE, ER, EAX, N, "head", "Eye", 20, 14); lid = ball(EYE, ER * 1.07, EAX, N, "lid_L", "Hide", 16, 7, np.radians(80)); lid["uv"][:] = uv; lid["col"][:] = V(.9, 0, 0, .5); claw = []
    for f, bn in (((.60, .10, .56), "hand_L"), ((.60, .10, -.50), "foot_L")):
        for a in (-42, 0, 42): r = np.radians(a); D = V(np.sin(r), 0, np.cos(r)); e = V(f[0], .040, f[2] + .035) + D * .132; t = np.linspace(0, 1, 5)[:, None]; claw.append(tube(e + D * t * .075 + V(0, .012 - .040, 0) * t * t + V(0, .012, 0) * (1 - t), .026 * (1 - t[:, 0]) ** .6 + .002, N, bn, "Claw", 7))
    mir = lambda ps: join(*[q for p in ps for q in (p, flip(p, RIG))]); return mir([eye]), mir([lid]), mir(claw)


def build(size=1024, tris=3300, h=.0135):
    b = body(); keep = lambda p: .30 + .55 * np.maximum(smooth(.78, .95, p[:, 2]), smooth(.10, .05, p[:, 1]) * .8); s = Skin(b, RIG, (-.05, -.02, -1.42), (.92, 1.24, 1.38), h, tris, keep, size, flow, "gravelback", weps=.02, sharp=3., relaxing=3, eps=.004); col, rel = paint(s); save_webp("gravelback.webp", s.image(col), 82); save_webp("gravelback_n.webp", s.image(rel), 74)
    i = np.argmin(np.linalg.norm(s.co - EYE - V(-.02, -.10, -.02), axis=1)); uv = s.uvt.reshape(-1, 2)[np.nonzero(s.tri.reshape(-1) == i)[0][0]]; m = moss_mask(b, s.co, b.grad(s.co, .01)); n1 = b.grad(s.co, .012); A = ao_field(b, s.co, s.n_co, .20, -.02); L = .040 * smooth(.12, .6, m); c = np.stack([A, L / .12, .3 + 0 * A, fbm(s.co + 3, 3, 3)], 1); s.n_co = norm(s.n_co * .5 + n1 * .5); s.n_co[s.edge, 0] = 0; s.n_co = norm(s.n_co); s.flow = norm(s.flow - s.n_co * (s.flow * s.n_co).sum(1, keepdims=True)); green = (L[s.tri] > .010).any(1)
    w = Writer("Gravelback"); w.rig(RIG); eye, lid, claw = extras(uv); w.mesh("Coat", [s.prim("Fur", c, green)]); w.mesh("Body", [join(s.prim("Hide", c, ~green), lid), eye, claw]); print("  moss on", green.sum(), "of", len(green))
    P4 = {"hand": .75, "foot": 0.}; w.clips([(n, sec, fn, 15 if sec > 2 else 30) for n, sec, fn in (("Idle", 5., idle), ("Walk", 1., lambda u: gait(u, .34, .085, .62, .012, P4)), ("Run", .50, lambda u: gait(u, .46, .12, .50, .03, {"hand": .5, "foot": 0.}, 9.)), ("Windup", 1.2, windup), ("Attack", .5, attack), ("HitReact", .45, hit), ("Boulder", 4., boulder), ("Flipped", 1.3, flail), ("Death", .8, lambda u: flail(u, float(smooth(0, .8, u)))))])
    w.save(OUT + "gravelback.glb"); print("gravelback.glb", os.path.getsize(OUT + "gravelback.glb") // 1024, "KB")


if __name__ == "__main__": build(512 if "quick" in sys.argv else 1024)
