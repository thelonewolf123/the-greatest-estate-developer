"""The market's hens: round, red-brown and laced with darker edges, with a red comb and a
busy head. Feathers are painted in overlapping rows that follow the body; tail and wing
quills are real blades. The cock wears the same skin in other colours. The design is ours."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beast_quad import *

RIG = Rig([("root", None, (0, 0, 0)), ("body", "root", (0, .205, -.01)), ("neck", "body", (0, .265, .085)), ("neck2", "neck", (0, .315, .105)), ("head", "neck2", (0, .365, .115)), ("beak", "head", (0, .366, .150)), ("lid*", "head", (.0165, .374, .124)), ("wing*", "body", (.066, .235, .055)), ("wing2*", "wing*", (.080, .215, -.055)), ("tail", "body", (0, .250, -.115)), ("thigh*", "body", (.040, .165, .0)), ("shin*", "thigh*", (.046, .120, .028)), ("foot*", "shin*", (.046, .022, -.004)), ("toes*", "foot*", (.046, .010, .018))])
EYE = V(.0165, .374, .124); ER = .0062; EAX = norm(V(.95, .05, .30)); J = lambda n: RIG.pos[RIG.ix[n]]


def body():
    b = Body(); A = lambda *a, **k: b.ell(*a, side=False, **k)
    A("body", (0, .205, .000), (.082, .078, .118), k=.03, rot=(-12, 0, 0)); A("body", (0, .200, .062), (.066, .070, .060), k=.05); A("body", (0, .232, -.095), (.052, .046, .060), k=.05, rot=(24, 0, 0)); A("tail", (0, .268, -.135), (.030, .036, .046), k=.04, rot=(38, 0, 0)); A("body", (0, .160, -.050), (.058, .050, .070), k=.05)
    A("neck", (0, .265, .082), (.043, .050, .042), k=.05); A("neck2", (0, .315, .100), (.0285, .044, .0285), k=.035); A("head", (0, .366, .116), (.0205, .0215, .0265), k=.018); b.ell("head", (.012, .360, .126), (.011, .012, .014), .010)
    b.cone("beak", (0, .3665, .137), (0, .3595, .163), .0082, .0018, .006, side=False, tag="beak"); b.ell("head", EYE + EAX * .003, ER * 1.02, .002, op="cut")
    for z, h, r in ((.140, .391, .0075), (.127, .398, .0085), (.113, .402, .0092), (.099, .399, .0085), (.088, .391, .0065)): A("head", (0, h, z), (.0034, r * 1.25, r * .82), k=.004, rot=(-14, 0, 0), tag="comb")
    A("head", (0, .388, .114), (.0036, .0095, .028), k=.004, tag="comb"); b.ell("head", (.0065, .3375, .139), (.0032, .0125, .0070), .004, (10, 0, 8), tag="comb"); b.ell("head", (.0165, .3695, .124), (.0050, .0100, .0105), .004, tag="face"); b.ell("head", (.0175, .3565, .112), (.0026, .0060, .0048), .003, tag="lobe")
    b.ell("wing", (.072, .222, .018), (.0150, .044, .062), .014, (-8, -6, -8), tag="wing").ell("wing2", (.071, .214, -.052), (.0110, .034, .066), .014, (-14, 6, -6), tag="wing")
    b.ell("thigh", (.044, .150, .012), (.029, .044, .036), .03); b.cone("shin", (.046, .128, .018), (.046, .082, .006), .0195, .0085, .012); b.cone("shin", (.046, .085, .006), (.046, .026, -.004), .0062, .0056, .004, tag="leg")
    for a, l in ((-34, .038), (0, .046), (34, .038)): d = V(np.sin(np.radians(a)), 0, np.cos(np.radians(a))); c = V(.046, .0095, .002); b.cone("foot", V(.046, .022, -.004), c + d * .012, .0056, .0048, .004, tag="leg").cone("toes", c + d * .012, c + d * l + V(0, -.004, 0), .0046, .0034, .002, tag="leg")
    b.cone("foot", (.046, .020, -.006), (.046, .007, -.028), .0048, .0030, .004, tag="leg"); return b


def flow(p, n):
    f = np.tile(V(0, -.18, -1), (len(p), 1)); x, y, z = p.T; f = mix(f, V(0, -1, -.25), (smooth(.25, .30, y) * smooth(.04, .08, z))[:, None]); f = mix(f, V(0, -1, -.35), (smooth(.19, .13, y))[:, None]); f = mix(f, V(0, -.75, -.7), (smooth(.08, .12, z) * smooth(.28, .24, y))[:, None]); return mix(f, V(0, .5, -1), (smooth(.245, .275, y) * smooth(-.09, -.12, z))[:, None])


class Plumage:
    """Feathers laid like roof tiles: each covers the roots of the ones behind it."""
    def __init__(self, s, size, seed=4):
        rng = np.random.default_rng(seed); i = rng.permutation(len(s.p))[:26000]; p, t, n = s.p[i], s.T[i], s.N[i]; r = size(p); tree = cKDTree(p); dead = np.zeros(len(p), bool); keep = []
        for k in range(len(p)):
            if dead[k]: continue
            keep.append(k); dead[tree.query_ball_point(p[k], r[k])] = True
        self.p, self.t, self.n, self.r = p[keep], t[keep], n[keep], r[keep]; self.w = np.cross(self.n, self.t); self.tree = cKDTree(self.p); self.id = rng.random(len(keep)); print("  feathers", len(keep))
    def __call__(self, p):
        """How far along its feather a point lies, how near the feather's edge, how far across, and whose it is."""
        _, i = self.tree.query(p, 16); d = p[:, None] - self.p[i]; r = self.r[i]; a = (d * self.t[i]).sum(-1) / (2.55 * r) + .12; w = (d * self.w[i]).sum(-1) / (.98 * r); prof = np.sqrt(np.clip(1 - (np.clip(a - .52, 0, 1) / .48) ** 2, 0, 1)); inside = (a > 0) & (a < 1) & (np.abs(w) < prof); score = np.where(inside, a, -1) + self.id[i] * .02 * inside; k = score.argmax(1); g = np.arange(len(p)); a, w, prof = a[g, k], w[g, k], prof[g, k]; ok = inside[g, k]
        rim = np.clip(np.maximum(np.abs(w) / np.maximum(prof, .02), smooth(.55, 1., a)), 0, 1); return np.where(ok, a, .1), np.where(ok, rim, 0), np.where(ok, w, 0), self.id[i][g, k]


def paint(s, cock=False):
    b, p, n = s.body, s.p, s.N; q = p.copy(); q[:, 0] = np.abs(q[:, 0]); x, y, z = q.T; med = fbm(p, 60, 3, 1); big = fbm(p, 20, 3); red, gold, deep, dark, cream = map(hexc, ("#7d4426", "#a06a35", "#4f281a", "#261a16", "#b8946a"))
    neck = smooth(.255, .285, y) * smooth(.02, .06, z); size = lambda r: mix(mix(.0092, .0118, smooth(.10, -.06, r[:, 2])), .0050, smooth(.255, .30, r[:, 1]) * smooth(.02, .06, r[:, 2])) * mix(1, .62, smooth(.34, .365, r[:, 1])); pl = Plumage(s, size); along, rim, across, idn = pl(p); edge = smooth(.70, .96, rim)
    col = mix(red, gold, (smooth(.35, .7, big) * .45 + .35 * neck)[:, None]); col = mix(col, cream, (smooth(.175, .125, y) * .55)[:, None]); wing = smooth(.004, -.001, b.tag(p, "wing")); col = mix(col, deep, (wing * .35)[:, None]); col = mix(col, dark, (smooth(-.105, -.14, z) * smooth(.23, .26, y) * .8)[:, None]); col = col * (.86 + .28 * idn)[:, None]; col = mix(col, dark, (edge * mix(.40, .30, neck))[:, None]); col = col * mix(.74, 1.04, smooth(.18, .60, along))[:, None]; col = col * (1 + .22 * np.exp(-(across / .07) ** 2) * smooth(.95, .6, along))[:, None]
    vane = lic(p, s.T, 900, .010, 7); shaft = lic(p, s.T, 420, .02, 7, 1); feath = 1.
    bare = np.maximum.reduce([smooth(.0012, -.0006, b.tag(p, "comb")), smooth(.0012, -.0006, b.tag(p, "face"))]); lobe = smooth(.001, -.0005, b.tag(p, "lobe")); beak = smooth(.0012, -.0008, b.tag(p, "beak")) * smooth(.138, .144, z); leg = smooth(.0015, -.0005, b.tag(p, "leg")); feath = 1 - np.maximum.reduce([bare, beak, leg, lobe])
    col = col * (1 + feath * (.95 * (vane - .5) + .75 * (shaft - .5)))[:, None]; comb = mix(hexc("#a01c1a"), hexc("#c43a30"), smooth(.3, .7, med)[:, None]) * (.86 + .28 * fbm(p, 260, 2, 2))[:, None]; col = mix(col, comb, bare[:, None]); col = mix(col, hexc("#d8c6a8"), lobe[:, None]); col = mix(col, mix(hexc("#b98a48"), hexc("#6a4a2a"), smooth(.150, .163, z)[:, None]), beak[:, None])
    scale = .80 + .30 * smooth(.2, .8, np.abs(np.sin(y * 2 * np.pi / .0068))) * smooth(.030, .035, y); col = mix(col, hexc("#b58b45") * scale[:, None], leg[:, None]); ey = np.linalg.norm(q - EYE, axis=1); col = mix(col, hexc("#5a1512"), smooth(ER * 1.35, ER * 1.1, ey)[:, None]); s.ao = ao_field(b, p, n, .045, -.002); col = col * mix(.38, 1.08, s.ao)[:, None]
    def relief(r): a, e, w, _ = pl(r); return (a * .0013 + (1 - np.minimum(np.abs(w), 1) ** 2) * .0008 * smooth(.2, .5, a) + lic(r, s.T, 420, .02, 5, 1) * .0005) * feath + .0003 * fbm(r, 260, 2) * (1 - feath)
    rough = mix(.60, .50, np.maximum(bare, leg)); rough = mix(rough, .35, beak); return col, np.concatenate([s.normals(relief, .0007), rough[:, None]], 1)


# ------------------------------------------------------------------ motion
def blink(P, a):
    from scipy.spatial.transform import Rotation
    for q, m in (("lid_L", 1), ("lid_R", -1)): P.L[RIG.ix[q]] = Rotation.from_rotvec(norm(np.cross(EAX * V(m, 1, 1), V(0, 1, 0))) * np.radians(160 * (1 - a))).as_matrix()
    return P
def legs(P, off=lambda m: ((0, 0, 0), 0, 0)):
    for s, m in (("_L", 1), ("_R", -1)): d, t, c = off(m); P.ik("thigh" + s, "shin" + s, "foot" + s, J("foot" + s) + np.array(d, float) * (m, 1, 1), (.1 * m, 0, 1), euler(t)); P.rot("toes" + s, x=c)
    return P
def jerk(u, *keys):
    """Birds look in steps: hold, then snap. keys: (time, value)."""
    v = keys[-1][1]
    for i, (t, x) in enumerate(keys): v = mix(v, x, smooth(t, t + .018, u))
    return v
def idle(u):
    P = RIG.pose(); y = jerk(u, (.04, 28), (.16, -14), (.30, -46), (.42, 10), (.60, 52), (.71, 20), (.86, -8)); z = jerk(u, (.10, 14), (.24, 0), (.46, -18), (.66, 6), (.92, 0)); b = S(u, 4); P.rot("neck", y=y * .25); P.rot("neck2", y=y * .25); P.rot("head", y=y * .5, z=z, x=jerk(u, (.2, 6), (.5, -6), (.8, 2))); P.scale("body", 1 + .010 * b); fl = bump(u, .74, .82, .35); P.rot("wing", z=12 * fl * abs(S(u, 24)), y=-8 * fl); P.rot("tail", y=9 * S(u, 10) * bump(u, .74, .84), x=2 * b); P.move("body", x=.004 * S(u)); blink(P, max(bump(u, .13, .145), bump(u, .52, .535), bump(u, .90, .915))); return legs(P)
def walk(u, reach=.11, lift=.036, lean=0, duty=.60):
    """The head stays where it is while the body comes on under it, then is thrown forward."""
    P = RIG.pose(); P.move("body", y=.004 * S(u, 2, .1), x=.006 * S(u)); P.rot("body", x=lean, z=3 * S(u, 1, .1), y=4 * S(u)); k = (u * 2) % 1; hold = .021 * (1 - 2 * k / .7) if k < .7 else .021 * (-1 + 2 * smooth(.7, 1, k)); P.move("head", z=hold * .8, y=-.002); P.rot("neck", x=hold * 420 - lean * .5); P.rot("neck2", x=-hold * 500 - lean * .4); P.rot("head", x=hold * 120, y=-4 * S(u)); P.rot("tail", y=5 * S(u), x=2 * S(u, 2)); blink(P, 0)
    def f(m):
        q = (u + (.5 if m < 0 else 0)) % 1
        if q < duty: return (0, 0, reach * (.5 - q / duty)), 26 * smooth(.72, 1, q / duty), -20 * smooth(.72, 1, q / duty)
        t = (q - duty) / (1 - duty); a = np.sin(np.pi * t); return (-.006 * a, lift * a, reach * (-.5 + smooth(0, 1, t))), 26 * (1 - smooth(0, .2, t)) + 30 * a, 42 * a
    return legs(P, f)
def run(u): P = walk(u, .17, .05, 10, .42); P.rot("wing", z=16 + 10 * abs(S(u, 2)), y=-10); P.move("body", y=.010 * S(u, 2, .2)); return P
def peck(u):
    dn = bump(u, .06, .62, .18); t = max(0, S(u, 7)) ** 3 * bump(u, .12, .60, .12); sc = bump(u, .66, .92, .2); P = RIG.pose(); P.rot("body", x=30 * dn + 6 * sc); P.move("body", y=-.022 * dn, z=-.012 * dn); P.rot("neck", x=34 * dn + 10 * t); P.rot("neck2", x=26 * dn + 13 * t); P.move("head", y=-.012 * dn); P.rot("head", x=-22 * dn + 10 * t, y=8 * S(u, 2) * dn + 26 * jerk(u, (.02, 0), (.70, 1), (.82, -1), (.95, 0))); P.rot("tail", x=-10 * dn); blink(P, .2 * t)
    return legs(P, lambda m: ((0, .020 * sc * max(0, S(u, 9)), -.045 * sc * max(0, S(u, 9, -.08))), 25 * sc * max(0, S(u, 9)), 0) if m > 0 else ((0, 0, 0), 0, 0))
def sit(u): b = S(u, 2); P = RIG.pose(); P.move("body", y=-.118 + .001 * b); P.scale("body", 1.05 + .010 * b, 1, 1.02); P.rot("wing", z=8); P.rot("neck", x=-6); P.rot("neck2", x=-4); P.move("head", y=-.012); P.rot("head", y=jerk(u, (.2, 20), (.5, -24), (.8, 0)), z=jerk(u, (.3, 10), (.6, 0))); P.rot("tail", x=-6); blink(P, max(.35 + .65 * bump(u, .55, .78), bump(u, .1, .12))); return legs(P, lambda m: ((.006, 0, .012), 0, 0))
def flap(u):
    P = RIG.pose(); up = bump(u, .05, .95, .2); w = S(u, 6); P.move("body", y=.09 * np.sin(np.pi * u) ** .8); P.rot("body", x=-14 * up); P.rot("wing", z=(58 + 40 * w) * up, y=-14 * up); P.rot("wing2", z=(22 + 34 * S(u, 6, -.14)) * up, y=-26 * up); P.rot("neck", x=8 * up); P.rot("head", x=6 * up); P.rot("tail", x=22 * up); blink(P, 0); return legs(P, lambda m: ((0, .09 * np.sin(np.pi * u) ** .8 + .02 * up * abs(S(u, 3)), -.02 * up), 30 * up, 20 * up))


def extras(b, s):
    N = RIG.names; rng = np.random.default_rng(9); eye = ball(EYE, ER, EAX, N, "head", "Eye", 10, 7); lid = ball(EYE, ER * 1.08, EAX, N, "lid_L", "Hide", 8, 4, np.radians(80)); i = np.argmin(np.linalg.norm(s.co - V(.019, .3645, .121), axis=1)); lid["uv"][:] = s.uvt.reshape(-1, 2)[np.nonzero(s.tri.reshape(-1) == i)[0][0]]; lid["col"][:] = V(.8, 0, 0, .5); mir = lambda ps: join(*[q for p in ps for q in (p, flip(p, RIG))])
    # tail: two leaning fans; wing tips folded along the flank
    k = 13; t = np.linspace(-1, 1, k); tr = np.stack([.005 + .011 * rng.random(k), .268 - .008 * t, -.128 - .004 * np.abs(t)], 1).astype(F); td = np.stack([.05 + .16 * (t * .5 + .5) + .05 * rng.random(k), .95 - .72 * (t * .5 + .5), -.72 - .45 * (t * .5 + .5)], 1); tail = blades(RIG, tr, td, .096 + .026 * np.cos(t * 1.2), np.full(k, .0140), "Quill", rng, (0, .10, -.12), 5, .55 + .3 * rng.random(k), bone="tail")
    t = np.linspace(0, 1, 9); wr = np.stack([.0800 - .004 * t, .236 - .050 * t, -.030 - .012 * t], 1).astype(F); wd = np.stack([np.full(9, -.05), -.16 + .10 * t, np.full(9, -1.)], 1); wing = blades(RIG, wr, wd, .092 - .030 * t, np.full(9, .0105), "Quill", rng, (-.18, 0, 0), 4, .85 + .5 * rng.random(9), bone="wing2_L")
    claws = []
    for a, l in ((-34, .038), (0, .046), (34, .038)): d = V(np.sin(np.radians(a)), -.12, np.cos(np.radians(a))); c = V(.046, .0095, .002) + d * V(1, 0, 1) * l + V(0, -.0035, 0); claws.append(tube(c + np.linspace(0, 1, 3)[:, None] * d * .012, np.array([.0026, .0018, .0003]), N, "toes_L", "Claw", 4))
    return mir([eye]), mir([lid]), mir([tail, wing]), mir(claws)


def build(size=512, tris=1500, h=.0028):
    b = body(); keep = lambda p: .20 + .72 * np.maximum(smooth(.32, .35, p[:, 1]), smooth(.095, .07, p[:, 1])); s = Skin(b, RIG, (-.008, -.004, -.20), (.10, .425, .18), h, tris, keep, size, flow, "hen", weps=.006, sharp=2.6, relaxing=5, eps=.0009)
    col, rel = paint(s); save_webp("hen.webp", s.image(col), 84); save_webp("hen_n.webp", s.image(rel), 76); c = np.stack([ao_field(b, s.co, s.n_co, .045, -.002), 0 * s.lean, 0 * s.lean, fbm(s.co + 3, 16, 3)], 1); w = Writer("Hen"); w.rig(RIG); eye, lid, quills, claws = extras(b, s); w.mesh("Body", [join(s.prim("Hide", c), lid), eye, quills, claws])
    w.clips([(n, sec, fn, 16 if sec > 2 else 30) for n, sec, fn in (("Idle", 6., idle), ("Walk", .72, walk), ("Run", .34, run), ("Eat", 3.2, peck), ("Sleep", 6., sit), ("Happy", 1.1, flap))]); w.save(out("hen.glb")); print("hen.glb", os.path.getsize(out("hen.glb")) // 1024, "KB")


if __name__ == "__main__": build(512)
