"""The burrow hamster: a two metre golden digger with a sable back stripe, dark cheek
crescents and a cream bib. An original animal, built from hamster anatomy."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beast_kit import *

RIG = Rig([("root", None, (0, 0, 0)), ("hips", "root", (0, .52, -.16)), ("spine", "hips", (0, .82, -.14)), ("chest", "spine", (0, 1.10, -.06)), ("neck", "chest", (0, 1.34, .04)), ("head", "neck", (0, 1.50, .14)),
    ("jaw", "head", (0, 1.42, .36)), ("nose", "head", (0, 1.53, .66)), ("cheek*", "head", (.26, 1.42, .28)), ("ear*", "head", (.29, 1.83, .02)), ("lid*", "head", (.262, 1.665, .395)),
    ("upperarm*", "chest", (.34, 1.10, .20)), ("forearm*", "upperarm*", (.47, .84, .27)), ("hand*", "forearm*", (.33, .86, .56)), ("fingers*", "hand*", (.315, .80, .66)),
    ("thigh*", "hips", (.36, .50, -.10)), ("shin*", "thigh*", (.50, .42, .30)), ("foot*", "shin*", (.40, .11, -.02)), ("toes*", "foot*", (.445, .07, .33)), ("tail", "hips", (0, .30, -.58))])
EYE = V(.262, 1.665, .395); ER = .100; EAX = norm(V(.62, .16, .77))
EC = V(.325, 1.915, .0); EROT = (-12, 34, -34); EAR = V(.128, .140, .036); CUP = V(.098, .112, .060); EN = (euler(*EROT) @ V(0, 0, 1)).astype(F)
TOE_F = [(-.085, .15), (-.03, .185), (.03, .18), (.085, .14)]; TOE_B = [(-.10, .12), (-.055, .175), (0, .19), (.055, .175), (.105, .125)]


def body():
    b = Body()
    b.ell("hips", (0, .56, -.10), (.57, .49, .50), side=False).ell("spine", (0, .84, -.08), (.53, .44, .45), .2, side=False).ell("hips", (0, .50, .10), (.46, .38, .36), .2, side=False)
    b.ell("chest", (0, 1.13, -.02), (.45, .40, .38), .2, side=False).ell("chest", (0, 1.10, .14), (.34, .32, .27), .15, side=False)
    b.ell("thigh", (.42, .44, .05), (.24, .33, .37), .10, (0, 14, 10)).ell("shin", (.47, .27, .16), (.17, .20, .26), .10)
    b.ell("tail", (0, .29, -.57), (.05, .045, .085), .08, side=False)
    b.ell("neck", (0, 1.36, .05), (.42, .30, .34), .18, side=False)
    b.ell("head", (0, 1.62, .13), (.365, .315, .37), .16, side=False).ell("head", (0, 1.70, .22), (.25, .19, .25), .12, side=False)
    b.cone("head", (0, 1.60, .32), (0, 1.505, .59), .215, .115, .12, side=False)
    b.ell("cheek", (.27, 1.42, .23), (.25, .225, .29), .13, (0, 22, -10))
    b.ell("head", (.062, 1.475, .605), (.082, .068, .092), .045, tag="pad").ell("jaw", (0, 1.41, .52), (.085, .058, .105), .05, side=False)
    b.ell("nose", (0, 1.543, .69), (.052, .036, .036), .03, side=False, tag="nose")
    b.ell("nose", (.036, 1.538, .715), (.016, .011, .02), .014, (0, 25, 0), op="cut")
    b.cone("head", (0, 1.525, .728), (0, 1.462, .702), .003, .005, .018, side=False, op="cut", tag="philtrum")
    b.tube("head", [(0, 1.458, .70), (.05, 1.432, .665), (.115, 1.432, .59), (.165, 1.452, .50)], [.004, .006, .005, .002], .02, op="cut", tag="mouth")
    b.ell("head", EYE + EAX * .012, (ER * 1.24, ER * 1.18, ER * 1.06), .06, (-8, 39, 0), tag="orbit")
    b.ell("head", EYE + EAX * .035, ER * 1.0, .016, op="cut", tag="eye")
    b.ell("ear", EC, EAR, .05, EROT, tag="ear").ell("ear", (.285, 1.835, .01), (.10, .07, .075), .06)
    b.ell("ear", EC + EN * .058, CUP, .022, EROT, op="cut", tag="earcup")
    b.ell("upperarm", (.355, 1.03, .20), (.145, .19, .155), .13, (12, 0, 14)).cone("upperarm", (.36, 1.05, .20), (.46, .85, .27), .125, .095, .1).cone("forearm", (.46, .85, .27), (.335, .865, .55), .098, .062, .05)
    hx, hz = norm(V(1, .12, .15)), norm(V(-.1, -.42, .9))
    b.ell("hand", (.325, .848, .605), (.072, .043, .072), .04, (18, -8, 6), tag="hand")
    for x, l in TOE_F:
        a = V(.323, .842, .625) + hx * x * .62; e = a + norm(hz + hx * x * 3.2) * l * .72; m = (a + e) / 2 + V(0, .014, 0)
        b.cone("hand", a, m, .025, .0235, .022, tag="hand").cone("fingers", m, e, .0235, .0215, .006, tag="hand").ell("fingers", e - V(0, .006, .004), .0245, .01, tag="hand")
    b.cone("shin", (.44, .30, .06), (.40, .13, -.02), .13, .085, .1).cone("foot", (.40, .10, -.03), (.44, .072, .30), .078, .068, .05, tag="foot").ell("foot", (.44, .064, .30), (.112, .052, .09), .04, tag="foot")
    for x, l in TOE_B:
        a = V(.442 + x * .8, .062, .335); e = a + norm(V(x * 2.2, -.04, 1)) * l * .78; m = (a + e) / 2 + V(0, .018, 0)
        b.cone("foot", a, m, .034, .031, .02, tag="foot").cone("toes", m, e, .031, .027, .008, tag="foot").ell("toes", e - V(0, .004, 0), (.031, .029, .034), .01, tag="foot")
    return b


def zones(b, p):
    """Soft masks shared by the paint, the fur and the thinning."""
    z = {}; x = np.abs(p[..., 0])
    z["hand"] = smooth(.035, -.004, b.tag(p, "hand")); z["foot"] = smooth(.035, -.004, b.tag(p, "foot")); z["nose"] = smooth(.012, 0, b.tag(p, "nose")); q = V(1, 1, 1) * p; q[..., 0] = x
    de = np.linalg.norm(q - EYE, axis=-1); z["eye"] = smooth(ER * 1.20, ER * 1.10, de); z["ring"] = smooth(ER * 1.75, ER * 1.25, de)
    a = d_ell(q, EC, EAR, euler(*EROT)); z["ear"] = smooth(.03, .0, a) * smooth(1.80, 1.87, p[..., 1]); cup = d_ell(q, EC + EN * .058, CUP, euler(*EROT)); z["cup"] = smooth(.022, -.010, cup) * z["ear"]
    z["muzzle"] = smooth(.34, .12, np.linalg.norm((q - V(0, 1.49, .64)) * V(1, 1, .8), axis=-1)); z["head"] = smooth(1.22, 1.5, p[..., 1]); z["mouth"] = smooth(.022, .0, b.tag(p, "mouth", "philtrum")); z["pad"] = smooth(.02, -.01, b.tag(p, "pad"))
    bare = np.maximum.reduce([z["hand"], z["foot"] * smooth(-.06, .16, p[..., 2]), z["nose"], z["eye"], z["cup"] * .9]); z["bare"] = bare
    return z


def flow_field(b):
    def f(p, n):
        z = zones(b, p); q = p.copy(); sx = np.sign(p[:, :1]) + (p[:, :1] == 0)
        head = norm(p - V(0, 1.52, .72)); trunk = norm(np.stack([p[:, 0] * .35, -np.ones(len(p)), np.where(p[:, 2] > .05, .15, -.35)], 1))
        belly = smooth(.0, .3, p[:, 2]) * (1 - z["head"]); trunk = norm(trunk + (belly * .55)[:, None] * np.concatenate([np.sign(p[:, :1]) * smooth(0, .2, np.abs(p[:, :1])), np.zeros((len(p), 2))], 1))
        h = smooth(1.22, 1.46, p[:, 1])[:, None]; f = mix(trunk, head, h); D = b.bone_dist(p, RIG.names)
        for s in "LR":
            m = 1 if s == "L" else -1
            for bone, d in (("upperarm_", V(.35 * m, -.85, .3)), ("forearm_", V(-.4 * m, .05, .9)), ("hand_", V(-.1 * m, -.4, .9)), ("shin_", V(0, -.75, .5)), ("foot_", V(0, -.1, 1)), ("thigh_", V(.12 * m, -.85, .15))):
                w = smooth(.05, -.01, D[:, RIG.ix[bone + s]] - np.min(D, 1)) * smooth(.06, .0, D[:, RIG.ix[bone + s]]); f = mix(f, d, (w * .9)[:, None])
        e = smooth(.02, .0, D[:, RIG.ix["ear_L"]].clip(None, 9).clip(None) if False else np.minimum(D[:, RIG.ix["ear_L"]], D[:, RIG.ix["ear_R"]]))
        return norm(mix(f, V(0, 1, -.35), (e * smooth(1.79, 1.86, p[:, 1]))[:, None]))
    return f


def paint(s):
    b = s.body; p, n = s.p, s.N; z = zones(b, p); q = p.copy(); q[:, 0] = np.abs(q[:, 0]); x, y, zz = q.T
    big = fbm(p, 3.1, 3); med = fbm(p, 9, 3, 1)
    gold, rust, sable, cream, white = map(hexc, ("#c48b45", "#95582a", "#352418", "#d2bb93", "#dccfb6"))
    # Back to belly: russet saddle, gold flanks, cream bib that climbs the chin and cheeks.
    front = smooth(-.12, .30, zz + (med - .5) * .16 + .10 * smooth(.9, .4, y) - .55 * smooth(.30, .60, x) * smooth(.3, .6, y))
    bib = front * smooth(1.52, 1.34, y + (big - .5) * .10); col = mix(gold, rust, (smooth(.25, -.45, zz + (big - .5) * .35) * .75)[:, None])
    stripe = smooth(.115, .035, x + (med - .5) * .07) * smooth(.15, -.12, zz - (y - 1.6) * .75) * smooth(.30, .5, y); crown = smooth(.10, .03, x + (med - .5) * .05) * smooth(1.70, 1.82, y) * smooth(.50, .25, zz)
    col = mix(col, sable, (np.maximum(stripe * .78, crown * .5))[:, None]); col = mix(col, mix(cream, white, smooth(.45, .75, big)[:, None]), (bib * .96)[:, None])
    # Face: cream muzzle and cheeks, a dark crescent behind the cheek, pale brow over the eye.
    face = z["head"]; muzzle = smooth(.31, .17, np.linalg.norm((q - V(.05, 1.455, .60)) * V(1, 1.05, .85), axis=-1) + (med - .5) * .07); cheek = smooth(.27, .15, np.linalg.norm((q - V(.27, 1.385, .36)) * V(1, 1.1, .9), axis=-1) + (med - .5) * .08)
    col = mix(col, cream, (np.maximum(muzzle, cheek * .92) * face)[:, None])
    cres = np.linalg.norm((q - V(.22, 1.44, .42)) * V(1, .9, 1), axis=-1); col = mix(col, hexc("#5a3115"), (smooth(.065, .02, np.abs(cres - .315 + (med - .5) * .05)) * smooth(1.28, 1.42, y) * smooth(1.66, 1.50, y) * smooth(.20, .30, x) * .9)[:, None])
    brow = smooth(.085, .03, np.linalg.norm((q - V(.18, 1.815, .43)) * V(1, 1.5, 1), axis=-1)); col = mix(col, cream, (brow * .75)[:, None]); blaze = smooth(.05, .015, x + (med - .5) * .03) * smooth(1.56, 1.62, y) * smooth(1.80, 1.70, y) * smooth(.3, .42, zz); col = mix(col, cream, (blaze * .45)[:, None])
    col = mix(col, hexc("#23140c"), (smooth(ER * 1.34, ER * 1.17, np.linalg.norm(q - EYE, axis=-1)) * .88)[:, None])
    # Combed strands: fine hairs over locks, with dark ticking as on real golden fur.
    fine = lic(p, s.T, 230, .085, 11); lock = lic(p, s.T, 62, .17, 9, 1); tick = smooth(.56, .68, lic(p, s.T, 150, .05, 7, 2)); s.h = .55 * (fine - .5) * 2.2 + .45 * (lock - .5) * 2.6
    fur = 1 - z["bare"]; tone = .93 + (s.h * .55) * fur; dark = (1 - bib) * (1 - np.maximum(muzzle, cheek) * face); col = col * (1 - tick * .34 * dark * fur)[:, None] * tone[:, None]
    # Bare skin: warm pink with creases, blood under it, dirt from the diggings.
    pink = mix(hexc("#d98f7c"), hexc("#b96a5c"), med[:, None]); wr = lic(p, s.B, 90, .05, 7); skin = pink * (.86 + .3 * (wr - .3))[:, None]; dirt = smooth(.45, .75, fbm(p, 14, 3, 2)) * .5; skin = mix(skin, hexc("#6b4a35"), (dirt * np.maximum(z["hand"], z["foot"]))[:, None])
    skin = mix(skin, hexc("#d58d84"), z["nose"][:, None]); skin = mix(skin, mix(hexc("#d99a86"), hexc("#a75f52"), smooth(.05, .0, x - .30 + med * .02)[:, None]), z["cup"][:, None]); veins = smooth(.05, .0, np.abs(noise(p, 13, 1) - .5)) * z["cup"]; skin = skin * (1 - .16 * veins)[:, None]
    col = mix(col, skin, z["bare"][:, None]); col = mix(col, hexc("#1a0e0a"), z["eye"][:, None]); col = mix(col, hexc("#6d3a30"), (z["mouth"] * .85)[:, None])
    ao = ao_field(b, p, n, .30, floor_y=-.02); col = col * mix(.62, 1.05, ao)[:, None]
    pads = np.zeros(len(p))
    rough = mix(.80, .52, z["bare"]); rough = mix(rough, .30, np.maximum(z["nose"], z["eye"])); fine_h = lambda r: (lic(r, s.T, 230, .085, 5) * .0022 + lic(r, s.T, 62, .17, 5, 1) * .0060) * fur + (fbm(r, 70, 3) * .0035 + lic(r, s.B, 90, .05, 5) * .003) * z["bare"] * (1 - z["eye"])
    s.ao = ao; return col, np.concatenate([s.normals(fine_h, .0022), rough[:, None]], 1)


def fur_len(b, p):
    z = zones(b, p); q = p.copy(); q[:, 0] = np.abs(q[:, 0]); L = np.full(len(p), .088); h = z["head"]
    L = mix(L, .062, h); L = mix(L, .098, h * smooth(.30, .16, np.linalg.norm(q - V(.34, 1.36, .22), axis=1))); L = mix(L, .017, smooth(.30, .13, np.linalg.norm((q - V(0, 1.53, .66)) * V(1, 1, .9), axis=1))); L = mix(L, .012, z["ring"]); L = mix(L, .014, z["ear"])
    D = b.bone_dist(q, RIG.names); near = lambda n: smooth(.07, 0, D[:, RIG.ix[n]]); L = np.minimum(L, mix(.09, .036, near("forearm_L"))); L = np.minimum(L, mix(.09, .045, near("shin_L") * smooth(.3, .16, p[:, 1])))
    return np.where(z["bare"] > .35, 0, L * (1 - z["bare"])) * (1 - .9 * z["mouth"])


# ------------------------------------------------------------------ motion
FOOT = RIG.pos[RIG.ix["foot_L"]]; HAND = RIG.pos[RIG.ix["hand_L"]]; S = lambda u, k=1, o=0.: np.sin(2 * np.pi * (u * k + o)); C = lambda u, k=1, o=0.: np.cos(2 * np.pi * (u * k + o))
def bump(u, a, b, soft=.25): w = (b - a) * soft; return smooth(a, a + w, u) * smooth(b, b - w, u)
def blink(P, amount):
    from scipy.spatial.transform import Rotation
    for q, m in (("lid_L", 1), ("lid_R", -1)):
        ax = norm(np.cross(EAX * V(m, 1, 1), V(0, 1, 0))); P.L[RIG.ix[q]] = Rotation.from_rotvec(ax * np.radians(158 * (1 - amount))).as_matrix()
    return P                          # rests shut; open rolls it back
def feet(P, dl=(0, 0, 0), dr=(0, 0, 0), pitch=(0, 0), toe=(0, 0), knee=(.45, .35, .8)):
    for s, d, a, t, m in (("_L", dl, pitch[0], toe[0], 1), ("_R", dr, pitch[1], toe[1], -1)):
        P.ik("thigh" + s, "shin" + s, "foot" + s, FOOT * (m, 1, 1) + np.array(d, float) * (m, 1, 1), (knee[0] * m, knee[1], knee[2]), euler(a)); P.rot("toes" + s, x=t)
    return P
def hands(P, tl, tr, el=(0, 0), er=(0, 0), curl=(0, 0), pole=(.8, -.5, -.4)):
    for s, t, e, c, m in (("_L", tl, el, curl[0], 1), ("_R", tr, er, curl[1], -1)):
        P.ik("upperarm" + s, "forearm" + s, "hand" + s, np.array(t, float) * (m, 1, 1), (pole[0] * m, pole[1], pole[2]), euler(e[0], e[1] * m)); P.rot("fingers" + s, x=c)
    return P
def sniff(P, u, a=1.): P.rot("nose", x=7 * a * S(u, 9), y=3 * a * S(u, 7)); P.rot("cheek", y=1.6 * a * S(u, 9)); return P
def breathe(P, u, a=1., k=1): b = S(u, k); P.scale("spine", 1 + .013 * a * b, 1 + .004 * a * b, 1 + .018 * a * b); P.scale("chest", 1 / (1 + .013 * a * b), 1 / (1 + .004 * a * b), 1 / (1 + .018 * a * b)); return b


def idle(u):
    P = RIG.pose(); b = breathe(P, u, 1, 2); look = 13 * (bump(u, .30, .52) - bump(u, .60, .84)); tilt = 7 * bump(u, .60, .84)
    P.move("hips", x=.012 * S(u), y=.004 * b); P.rot("hips", x=-3 + .5 * S(u), z=1.2 * S(u)); P.rot("spine", x=-2 - .5 * b); P.rot("chest", x=1 + .6 * b, y=look * .15); P.rot("neck", x=1, y=look * .4); P.rot("head", x=3 - .8 * b + 3 * bump(u, .1, .26), y=look * .6, z=tilt)
    sniff(P, u, .35 + .65 * bump(u, .05, .28) + .5 * bump(u, .62, .84)); P.rot("ear_L", y=-16 * bump(u, .42, .47, .4), z=-8 * bump(u, .42, .47, .4)); P.rot("ear_R", y=16 * bump(u, .74, .79, .4), z=8 * bump(u, .74, .79, .4)); P.rot("ear", x=2 * b)
    blink(P, max(bump(u, .21, .235, .5), bump(u, .55, .575, .5), bump(u, .585, .61, .5), bump(u, .90, .925, .5))); feet(P); lift = .012 * b
    return hands(P, HAND + (0, .02 + lift + .02 * bump(u, .05, .28), .0), HAND + (.0, .02 + lift + .015 * S(u, 1, .2), .0), (4 + 3 * S(u, 2), 0), (4 + 3 * S(u, 2, .1), 0), (8, 8))


def quad(P, pitch=52, drop=-.10, back=-.10, head=0, sway=0):
    """Down on all fours: the trunk tips forward and the head lifts to look ahead."""
    P.move("hips", y=drop, z=back); P.rot("hips", x=pitch * .62, y=sway); P.rot("spine", x=pitch * .28, y=-sway * .8); P.rot("chest", x=pitch * .10, y=-sway * .6); P.rot("neck", x=-pitch * .42 + head * .4); P.rot("head", x=-pitch * .42 + head * .6, y=sway * .4); return P


def step(u, duty, reach, lift):
    """Foot path: planted and sliding back for `duty`, then a lifted swing."""
    u = u % 1
    if u < duty: return reach * (.5 - u / duty), 0., 0.
    t = (u - duty) / (1 - duty); return reach * (-.5 + smooth(0, 1, t)), lift * np.sin(np.pi * t) ** .8, np.sin(np.pi * t)


def walk(u, reach=.42, lift=.10, duty=.62, pitch=50, bob=.022, gather=0.):
    P = RIG.pose(); sway = 5 * S(u); quad(P, pitch + 2.5 * S(u, 2, .1), -.10 + bob * S(u, 2), -.12, 3 * S(u, 2, .3), sway); P.rot("hips", z=2.5 * S(u, 1, .2)); P.rot("head", z=-1.5 * S(u, 1, .1)); sniff(P, u, .5); blink(P, 0); P.rot("ear", x=-4 + 5 * S(u, 2, .3)); P.rot("cheek", z=3 * S(u, 2, .25)); P.rot("tail", y=8 * S(u))
    l, r = step(u, duty, reach, lift), step(u + .5, duty, reach, lift); feet(P, (-.02, l[1], l[0] - .02), (-.02, r[1], r[0] - .02), (28 * l[2], 28 * r[2]), (-14 * l[2], -14 * r[2]))
    a, c = step(u + .78, duty, reach, lift * 1.1), step(u + .28, duty, reach, lift * 1.1); f = lambda k: (.25, .085 + k[1], .74 + k[0])
    return hands(P, f(a), f(c), (6 + 40 * a[2], 0), (6 + 40 * c[2], 0), (-12 + 26 * a[2], -12 + 26 * c[2]), (.7, -.1, -.7))


def run(u):
    P = RIG.pose(); g = S(u); quad(P, 50 + 13 * g, -.05 + .09 * max(0, S(u, 1, .30)) - .03, -.10, -8 * g, 0); P.rot("spine", x=9 * S(u, 1, -.05)); blink(P, 0); P.rot("ear", x=-16 + 9 * S(u, 1, .2)); P.rot("cheek", z=6 * S(u, 1, .3)); P.scale("cheek", 1 + .03 * S(u, 1, .3)); P.rot("tail", x=12 * g)
    l, r = step(u + .02, .42, .66, .20), step(u + .10, .42, .66, .20); feet(P, (.0, l[1], l[0] + .02), (.0, r[1], r[0] + .02), (45 * l[2], 45 * r[2]), (-20 * l[2], -20 * r[2]))
    a, c = step(u + .52, .42, .62, .20), step(u + .62, .42, .62, .20); f = lambda k: (.24, .085 + k[1], .78 + k[0])
    return hands(P, f(a), f(c), (6 + 55 * a[2], 0), (6 + 55 * c[2], 0), (-12 + 30 * a[2], -12 + 30 * c[2]), (.7, -.1, -.7))


def dig(u):
    """Alternate scoops drawn under the belly, with a kick back every few strokes."""
    P = RIG.pose(); k = S(u, 2); kick = bump(u, .74, .97, .35); quad(P, 58 + 3 * S(u, 4), -.10 + .012 * S(u, 4) + .03 * kick, -.10 - .05 * kick, 14, 6 * k); P.rot("chest", z=-4 * k); P.rot("head", x=5 + 4 * S(u, 4, .1), y=5 * k); blink(P, .28 + .7 * bump(u, .30, .36, .5)); P.rot("ear", x=-14 + 5 * S(u, 4)); P.rot("cheek", z=3 * S(u, 4, .2)); P.rot("tail", x=8 * S(u, 4))
    def scoop(o):
        a = (u * 2 + o) % 1; q = smooth(0, .55, a) if a < .55 else 1 - smooth(.55, 1, a); up = np.sin(np.pi * smooth(.55, 1, a)) if a > .55 else 0.
        return (.17, .10 - .05 * np.sin(np.pi * q) + .22 * up, 1.02 - .52 * q), (30 + 55 * q - 45 * up, -8), 30 * q
    A, B = scoop(0), scoop(.5); z = -.02; feet(P, (.05, .10 * kick * abs(S(u, 4)), z - .28 * kick), (.05, .05 * kick * abs(S(u, 4, .25)), z - .16 * kick), (30 * kick, 18 * kick)); return hands(P, A[0], B[0], A[1], B[1], (A[2], B[2]), (.8, .1, -.6))


def eat(u):
    P = RIG.pose(); b = breathe(P, u, .7, 2); ch = S(u, 12); P.rot("hips", x=-2); P.rot("spine", x=2); P.rot("chest", x=5, y=2 * S(u)); P.rot("neck", x=5); P.rot("head", x=7 + 1.6 * ch, y=3 * S(u, 1, .2), z=2.5 * S(u)); P.rot("jaw", x=5 + 5 * ch); P.rot("nose", x=5 * S(u, 12, .3)); full = 1.10 + .05 * S(u, 12, .3); P.scale("cheek", full, 1.05, full)
    P.rot("cheek", y=3 * S(u, 12, .1)); P.rot("ear", x=3 * ch, y=4 * S(u, 3)); blink(P, max(bump(u, .3, .34, .5), .6 * bump(u, .7, .84))); feet(P); w = .012 * ch
    return hands(P, (.100, 1.215 + w, .70), (.100, 1.215 + w, .70), (-46, 24), (-46, 24), (34, 34), (.9, -.45, -.1))


def sleep(u):
    """Curled into itself, face on its paws, big slow breaths."""
    P = RIG.pose(); b = breathe(P, u, 2.4, 1); P.move("hips", y=-.12 + .006 * b, z=-.12); P.rot("hips", x=30); P.rot("spine", x=24 + 1.2 * b); P.rot("chest", x=14 + b); P.rot("neck", x=2); P.rot("head", x=-4 - 1.4 * b, z=7); blink(P, 1); P.rot("ear", x=-8 + 7 * bump(u, .55, .60, .5), y=-10); P.rot("nose", x=2 * b); P.scale("cheek", 1 + .02 * b); feet(P, (.02, 0, .04), (.02, 0, .04))
    return hands(P, (.13, .10, .66), (.13, .10, .66), (12, -20), (12, -20), (12, 12), (.8, -.2, -.5))


def happy(u):
    """Two hops with a squash and stretch, arms up."""
    k = (u * 2) % 1; air = np.sin(np.pi * np.clip((k - .22) / .56, 0, 1)); sq = bump(k, -.12, .24, .5) + bump(k, .76, 1.12, .5); P = RIG.pose(); P.move("root", y=.30 * air); P.move("hips", y=-.13 * sq + .05 * air); st = 1 + .05 * air - .06 * sq; P.scale("hips", 1 / st ** .5, st, 1 / st ** .5)
    P.rot("hips", x=-2 + 7 * sq); P.rot("spine", x=-3 * air + 4 * sq); P.rot("chest", x=-5 * air, z=4 * S(u)); P.rot("head", x=-6 * air + 6 * sq, z=9 * S(u)); P.rot("ear", x=-10 * air + 14 * sq); P.rot("cheek", z=-8 * air + 7 * sq); blink(P, .35 + .6 * bump(k, .25, .8)); P.rot("nose", x=6 * S(u, 8))
    feet(P, (0, .30 * air + .03 * air, 0), (0, .30 * air + .03 * air, 0), (26 * air, 26 * air), (10 * air, 10 * air)); y = HAND[1] + .30 * air - .10 * sq + .28 * air; f = lambda o: (.42 + .05 * air, y + .05 * S(u, 4, o), .50)
    return hands(P, f(0), f(.5), (-35 * air + 10, 0), (-35 * air + 10, 0), (-8, -8), (.9, -.5, -.2))


def extras(b):
    N = RIG.names; out = {"Eye": [], "Bare": [], "Lid": []}; rng = np.random.default_rng(3)
    eye = ball(EYE, ER, EAX, N, "head", "Eye", 26, 18); lid = ball(EYE, ER * 1.045, EAX, N, "lid_L", "Bare", 18, 8, np.radians(76)); lid["col"] = np.tile(V(1, .0, 0, 0), (len(lid["pos"]), 1)); lid["uv"][:] = l_uv
    ph = np.linspace(0, 2 * np.pi, 29); ex = norm(np.cross(V(0, 1, 0), EAX)); ey = np.cross(EAX, ex); ca = np.radians(63 + 5 * np.sin(ph) ** 2); ring = EYE + ER * 1.0 * (EAX * np.cos(ca)[:, None] + (ex * np.cos(ph)[:, None] + ey * np.sin(ph)[:, None]) * np.sin(ca)[:, None])
    rim = tube(ring[::-1], np.full(29, .0165), N, "head", "Bare", 7); rim["uv"][:] = s_uv; rim["col"][:] = V(1, 0, 0, .5)
    wh = []
    for r in range(4):
        for c in range(4):
            a = V(.075 + .018 * c, 1.445 + .022 * r, .665 - .028 * c); d = norm(V(1, -.30 + .22 * r + rng.normal(0, .05), .30 - .16 * c)); L = rng.uniform(.30, .50) * (1.05 - .1 * c); t = np.linspace(0, 1, 7)[:, None]; pts = a + d * t * L + V(0, -.16, -.10) * t * t * L
            wh.append(tube(pts, .0030 * (1 - t[:, 0] * .85), N, "nose" if c < 1 else "head", "Whisker", 3, col=(1, 1, 1, 1)))
    cl = []
    hx, hz = norm(V(1, .12, .15)), norm(V(-.1, -.42, .9))
    for x, l in TOE_F:
        a = V(.323, .842, .625) + hx * x * .62; d = norm(hz + hx * x * 3.2); e = a + d * (l * .72 + .008); t = np.linspace(0, 1, 5)[:, None]; cl.append(tube(e + d * t * .046 + V(0, -.024, 0) * t * t + V(0, .006, 0), .0115 * (1 - t[:, 0]) ** .7 + .0008, N, "fingers_L", "Claw", 6))
    for x, l in TOE_B:
        a = V(.442 + x * .8, .062, .335); d = norm(V(x * 2.2, -.04, 1)); e = a + d * (l * .78 + .012); t = np.linspace(0, 1, 5)[:, None]; cl.append(tube(e + d * t * .046 + V(0, -.024, 0) * t * t + V(0, .008, 0), .0125 * (1 - t[:, 0]) ** .7 + .0008, N, "toes_L", "Claw", 6))
    for y0, y1, bn in ((1.462, 1.418, "head"),):
        t = np.linspace(0, 1, 5)[:, None]; cl.append(tube(V(.0165, y0, .668) + V(0, y1 - y0, .012) * t, .0155 * (1 - .22 * t[:, 0]), N, bn, "Claw", 8, .62, col=(1, 1, .92, 1)))
    both = lambda ps: join(*[q for p in ps for q in (p, flip(p, RIG))])
    return [both([eye]), both(wh), both(cl), both([lid, rim])]


s_uv = l_uv = np.zeros(2, F)
def build(size=1024, tris=2500, h=.0125, quick=False):
    global s_uv, l_uv
    b = body(); keep = lambda p: np.clip(.25 + .75 * np.maximum.reduce([smooth(.50, .16, np.linalg.norm(p - V(.08, 1.52, .62), axis=1)), smooth(.22, .14, np.linalg.norm(p - EYE, axis=1)), zones(b, p)["ear"] * 1.0, zones(b, p)["hand"], zones(b, p)["foot"] * .8]), 0, 1)
    s = Skin(b, RIG, (-.05, -.03, -.80), (.85, 2.30, .95), h, tris, keep, size, flow_field(b), "hamster", weps=.05, sharp=2.4, relaxing=10)
    col, rel = paint(s); save_webp("hamster.webp", s.image(col), 84); save_webp("hamster_n.webp", s.image(rel), 78)
    L = fur_len(b, s.co); s.dark = np.linalg.norm(s.co - EYE - EAX * -.02, axis=1); i = np.argmin(np.abs(np.linalg.norm(s.co - EYE, axis=1) - ER * 1.17)); s_uv = s.uvt.reshape(-1, 2)[np.nonzero(s.tri.reshape(-1) == i)[0][0]]
    i = np.argmin(np.linalg.norm(s.co - EYE - ER * 2.3 * norm(V(.1, 1, .2)), axis=1)); l_uv = s.uvt.reshape(-1, 2)[np.nonzero(s.tri.reshape(-1) == i)[0][0]]
    A = ao_field(b, s.co, s.n_co, .3, -.02); c = np.stack([A, L / .12, s.lean, fbm(s.co + 5, 2.2, 3)], 1); furry = (L[s.tri] > .004).any(1)
    w = Writer("Hamster"); w.rig(RIG); w.mesh("Coat", [s.prim("Fur", c, furry)]); w.mesh("Body", [s.prim("Bare", c, ~furry)] + extras(b))
    w.clips([(n, sec, fn, 16 if sec > 2 else 30) for n, sec, fn in (("Idle", 6., idle), ("Walk", .9, walk), ("Run", .52, run), ("Dig", 1.5, dig), ("Eat", 3., eat), ("Sleep", 4., sleep), ("Happy", 1.2, happy))])
    w.save(OUT + "hamster.glb"); print("hamster.glb", os.path.getsize(OUT + "hamster.glb") // 1024, "KB")


if __name__ == "__main__": build(512 if "quick" in sys.argv else 1024)
