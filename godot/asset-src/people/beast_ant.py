"""The beast ant: chest high, mahogany chitin, a shield of a head and sickle jaws."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beast_kit import *

LEG = [((.13, .50, .27), (.50, .88, .56), (.70, .27, .88), (.80, .025, 1.06)), ((.15, .50, .03), (.60, .92, .06), (.90, .27, .12), (1.03, .025, .15)), ((.13, .50, -.20), (.55, .94, -.50), (.80, .29, -.98), (.92, .025, -1.20))]
RIG = Rig([("root", None, (0, 0, 0)), ("thorax", "root", (0, .60, .02)), ("head", "thorax", (0, .66, .42)), ("mandible*", "head", (.13, .57, .86)), ("scape*", "head", (.10, .74, .86)), ("feeler*", "scape*", (.33, 1.06, .98)), ("feeltip*", "feeler*", (.36, .98, 1.26)),
    ("petiole", "thorax", (0, .57, -.34)), ("gaster", "petiole", (0, .60, -.52)), ("gaster2", "gaster", (0, .60, -.86)), ("sting", "gaster2", (0, .52, -1.16))] + [q for i, (a, k, t, f) in enumerate(LEG) for q in ((f"femur{i}*", "thorax", a), (f"tibia{i}*", f"femur{i}*", k), (f"tarsus{i}*", f"tibia{i}*", t), (f"claw{i}*", f"tarsus{i}*", tuple(np.array(t) + .62 * (np.array(f) - t))))])
EYE = V(.262, .755, .70); ERAD = V(.058, .088, .105); EROT = (6, 58, 0)


def body():
    b = Body(); A = lambda *a, **k: b.ell(*a, side=False, **k)
    A("head", (0, .68, .66), (.27, .20, .27), k=.06).ell("head", (.135, .735, .50), (.165, .155, .17), .06).ell("head", (.20, .64, .66), (.13, .14, .20), .06)
    A("head", (0, .60, .87), (.16, .105, .10), k=.05); A("head", (0, .70, .90), (.05, .06, .05), k=.03)
    b.ell("head", EYE, ERAD, .012, EROT, tag="eye"); b.ell("head", (.10, .735, .865), (.045, .045, .03), .02, tag="socket").ell("head", (.10, .742, .892), (.024, .024, .02), .012, op="cut")
    m = [(.125, .57, .86), (.215, .555, .97), (.245, .54, 1.09), (.205, .53, 1.20), (.115, .525, 1.275), (.028, .522, 1.292)]
    b.tube("mandible", m, [.062, .060, .052, .040, .026, .008], .02, tag="jaw")
    for (x, z), (u, w) in (((.205, 1.06), (.135, 1.075)), ((.195, 1.125), (.115, 1.145)), ((.165, 1.185), (.085, 1.21))): b.cone("mandible", (x, .533, z), (u, .528, w), .026, .005, .02, tag="jaw")
    A("thorax", (0, .655, .24), (.205, .195, .20), k=.05); A("thorax", (0, .655, .02), (.165, .170, .165), k=.035); A("thorax", (0, .605, -.19), (.155, .155, .155), k=.035); A("thorax", (0, .52, .04), (.15, .11, .32), k=.06); b.cone("head", (0, .655, .40), (0, .655, .48), .085, .10, .03, side=False)
    b.cone("thorax", (.075, .72, -.27), (.125, .845, -.40), .034, .006, .04); b.cone("petiole", (0, .555, -.31), (0, .57, -.50), .058, .060, .03, side=False); A("petiole", (0, .635, -.415), (.095, .115, .058), k=.035)
    A("gaster", (0, .615, -.72), (.275, .255, .26), k=.03); A("gaster2", (0, .60, -.90), (.300, .272, .33), k=.10); b.cone("sting", (0, .535, -1.14), (0, .485, -1.31), .075, .012, .06, side=False)
    for i, (a, k, t, f) in enumerate(LEG):
        a, k, t, f = map(np.array, (a, k, t, f)); s, r = str(i), 1.12 if i == 2 else 1.
        b.ell("femur" + s, a + (.015, -.01, 0), (.078, .092, .078), .02, tag="leg"); c = a + (k - a) * .16; b.cone("femur" + s, a, c, .050, .034, .012, tag="leg")
        mid = a + (k - a) * .55 + (0, .012, 0); b.cone("femur" + s, c, mid, .034, .054 * r, .015, tag="leg").cone("femur" + s, mid, k, .054 * r, .036, .012, tag="leg").ell("femur" + s, k, .042, .008, tag="leg")
        mt = k + (t - k) * .45; b.cone("tibia" + s, k + (t - k) * .03, mt, .028, .040 * r, .010, tag="leg").cone("tibia" + s, mt, t, .040 * r, .027, .010, tag="leg").cone("tibia" + s, t + (0, .02, 0), t + (f - t) * .28 + (.01, .02, -.03), .010, .003, .008, tag="leg")
        prev = t
        for j, q in enumerate((.36, .60, .80, .97)): e = t + (f - t) * q; b.cone("tarsus" + s if j < 2 else "claw" + s, prev, e, .0215 - .003 * j, .0245 - .003 * j, .004, tag="leg"); prev = e
        d = norm((f - t) * (1, 0, 1)); w = np.array((-d[2], 0, d[0]))
        for sg in (-1, 1): b.cone("claw" + s, f + (0, .004, 0), f + d * .045 + w * sg * .026 + (0, -.016, 0), .012, .003, .006, tag="leg")
    def plates(p):
        z = p[..., 2]; back = smooth(-.52, -.60, z); u = (-z - .575) / .165 + .10 * np.cos(np.arctan2(p[..., 0], p[..., 1] - .6)); f = u - np.floor(u); step = (.011 * f - .016 * np.exp(-((1 - f) / .05) ** 2)) * back * smooth(-1.24, -1.10, z)
        sut = lambda z0, w=.010, a=.012: a * np.exp(-((z - z0 + .06 * (p[..., 1] - .62)) / w) ** 2); body = smooth(.26, .20, np.abs(p[..., 0])); return step - (sut(.125) + sut(-.095)) * body * smooth(.52, .58, p[..., 1])
    b.disp = plates; return b


def hexes(p, c, R, f):
    q = (p - c) @ R; d = norm(q / ERAD); a = np.arctan2(d[:, 0], d[:, 2]) * f; e = np.arcsin(np.clip(d[:, 1], -1, 1)) * f; r3 = np.sqrt(3); g = np.stack([a, e], 1); c1 = np.stack([np.round(g[:, 0]), np.round(g[:, 1] / r3) * r3], 1); c2 = np.stack([np.floor(g[:, 0]) + .5, (np.floor(g[:, 1] / r3) + .5) * r3], 1); d1 = np.linalg.norm(g - c1, axis=1); d2 = np.linalg.norm(g - c2, axis=1); return np.minimum(d1, d2)


def flow(p, n):
    f = np.tile(V(0, 0, -1), (len(p), 1)); D = B.bone_dist(p, RIG.names); near = D.argmin(1)
    for i, (a, k, t, e) in enumerate(LEG):
        for s, m in (("_L", 1), ("_R", -1)):
            for nm, u, w in (("femur", a, k), ("tibia", k, t), ("tarsus", t, e), ("claw", t, e)): f[near == RIG.ix[f"{nm}{i}{s}"]] = norm((np.array(w) - u) * (m, 1, 1))
    for s, m in (("_L", 1), ("_R", -1)): f[near == RIG.ix["mandible" + s]] = (0, 0, 1)
    return f


def paint(s):
    b, p, n = s.body, s.p, s.N; q = p.copy(); q[:, 0] = np.abs(q[:, 0]); x, y, z = q.T; big = fbm(p, 4, 3); med = fbm(p, 16, 3, 1); leg = smooth(.012, .0, b.tag(p, "leg")); jaw = smooth(.012, .0, b.tag(p, "jaw")); eye = smooth(.004, -.004, d_ell(q, EYE, ERAD, euler(*EROT)))
    black, wine, maho, amber = map(hexc, ("#15100f", "#33160f", "#58271a", "#7d4a26")); gas = smooth(-.50, -.58, z) * (1 - leg)
    col = mix(maho, wine, smooth(.35, .7, big)[:, None]); col = mix(col, black, (gas * .80 + smooth(.42, .50, z) * (1 - gas) * .35 * smooth(.62, .8, y))[:, None]); col = mix(col, amber, (smooth(.62, .46, y) * .25 * (1 - leg))[:, None])
    u = (-z - .575) / .165 + .10 * np.cos(np.arctan2(p[:, 0], y - .6)); f = u - np.floor(u); down = lic(p, s.T, 210, .06, 9); col = mix(col, hexc("#8d6a3c"), (gas * smooth(.55, .98, f) * smooth(.45, .62, down + .1) * .55)[:, None])
    D = np.min([np.linalg.norm(q - V(*k), axis=1) for l in LEG for k in l[1:3]], 0); col = mix(col, mix(maho, black, .55), (leg * .6)[:, None]); col = mix(col, amber, (leg * smooth(.085, .035, D) * .75)[:, None]); tip = smooth(1.06, 1.27, z) * jaw; col = mix(col, mix(wine, black, tip[:, None]), (jaw * .9)[:, None])
    col = col * (.82 + .36 * med)[:, None]; dust = smooth(.32, .0, y + (med - .5) * .2) * .55 + smooth(.55, .8, fbm(p, 7, 4, 2)) * .22 * smooth(-.1, .7, n[:, 1]); col = mix(col, hexc("#8a7557"), (dust * (1 - eye))[:, None])
    hx = hexes(q, EYE, euler(*EROT).astype(F), 11.); cell = smooth(.50, .40, hx); ec = mix(hexc("#120504"), mix(hexc("#5c1a0c"), hexc("#c2671c"), smooth(.60, .86, y)[:, None]), cell[:, None]); col = mix(col, ec, eye[:, None])
    s.ao = ao_field(b, p, n, .16, 0.); col = col * mix(.45, 1.05, s.ao)[:, None]; pits = lambda r: smooth(.26, .08, worley(r, 46, 3)[0])
    pit = pits(p) * (1 - gas) * (1 - eye) * (1 - leg * .7); ridge = lambda r: noise(r * V(1, 1, .10), 95, 1, 1); rub = smooth(.62, .72, lic(p, s.T, 120, .10, 7, 2))
    rough = .40 + .20 * med + .30 * dust + .12 * gas * smooth(.55, .98, f) + .12 * pit - .05 * rub; rough = mix(rough, .14, eye); col = col * (1 - .22 * pit)[:, None]; col = col + (rub * .035 * (1 - eye))[:, None]
    fine = lambda r: -.0014 * pits(r) * (1 - gas) * (1 - eye) * (1 - leg * .7) + .0026 * ridge(r) * (1 - .6 * gas) * (1 - .7 * jaw) * (1 - eye) + .0009 * lic(r, s.T, 210, .06, 5) * gas + .0040 * fbm(r, 40, 3) * (1 - eye) + .0045 * eye * np.sqrt(np.maximum(0, .36 - hexes(r * V(1, 1, 1), EYE, euler(*EROT).astype(F), 11.) ** 2))
    return col, np.concatenate([s.normals(fine, .002), rough[:, None]], 1)


# ------------------------------------------------------------------ motion
S = lambda u, k=1, o=0.: np.sin(2 * np.pi * (u * k + o)); FT = [np.array(l[2]) for l in LEG]
def bump(u, a, b, soft=.3): w = (b - a) * soft; return smooth(a, a + w, u) * smooth(b, b - w, u)
def legs(P, off):
    """off(i, side) -> foot displacement and tarsus tilt."""
    for i, l in enumerate(LEG):
        for s, m in (("_L", 1), ("_R", -1)):
            d, tilt = off(i, m); a, k, t, f = map(np.array, l); out = (k - a) * (m, 0, m * m); pole = np.array([(k - a)[0] * m * .5, 2.0, (k - a)[2] * .4]); P.ik(f"femur{i}{s}", f"tibia{i}{s}", f"tarsus{i}{s}", (t + d) * (m, 1, 1), pole, euler(tilt * np.sign(f[2] - t[2] + .001) * .6, 0, tilt * -m))
    return P
def feel(P, u, a=1.):
    P.rot("scape_L", x=5 * a * S(u, 2), y=8 * a * S(u, 1, .1), z=4 * S(u, 3)).rot("scape_R", x=5 * a * S(u, 2, .4), y=8 * a * S(u, 1, .55), z=4 * S(u, 3, .3)); P.rot("feeler_L", x=12 * a * S(u, 3, .2), y=9 * a * S(u, 2)).rot("feeler_R", x=12 * a * S(u, 3, .7), y=9 * a * S(u, 2, .3)); P.rot("feeltip_L", x=14 * a * S(u, 4, .1)).rot("feeltip_R", x=14 * a * S(u, 4, .5)); return P
def jaws(P, open_): P.rot("mandible", y=open_); return P
def idle(u):
    P = RIG.pose(); b = S(u, 2); P.move("thorax", y=.012 * b, z=.008 * S(u)); P.rot("thorax", x=.8 * b, y=1.5 * S(u)); P.rot("head", y=9 * (bump(u, .15, .42) - bump(u, .55, .86)), x=2 * S(u, 2, .2), z=4 * bump(u, .15, .42)); P.rot("gaster", x=2.4 * S(u, 2, .15)); P.scale("gaster2", 1 + .022 * S(u, 4), 1 + .022 * S(u, 4), 1 + .03 * S(u, 4)); jaws(P, 4 + 4 * S(u, 2) + 14 * bump(u, .45, .52)); feel(P, u)
    tap = bump(u, .62, .72); return legs(P, lambda i, m: (np.array([0, .10 * tap, .05 * tap]), 16 * tap) if (i, m) == (0, 1) else (np.zeros(3), 0))
def gait(u, reach, lift, duty, bob, lean=0.):
    P = RIG.pose(); P.move("thorax", y=-.03 + bob * S(u, 2, .1), x=.012 * S(u)); P.rot("thorax", x=lean + 1.6 * S(u, 2), y=2.5 * S(u), z=2.2 * S(u, 1, .2)); P.rot("head", x=-lean * .6 + 2.5 * S(u, 2, .4), y=-3 * S(u)); P.rot("gaster", y=-5 * S(u, 1, .1), x=2.5 * S(u, 2, .5)); jaws(P, 9 + 5 * S(u, 2)); feel(P, u, .6)
    def f(i, m):
        k = (u + (.5 if (i + (m > 0)) % 2 else 0) + .04 * i) % 1
        if k < duty: return np.array([0, 0, reach * (.5 - k / duty)]), 0
        t = (k - duty) / (1 - duty); return np.array([-.05 * np.sin(np.pi * t), lift * np.sin(np.pi * t) ** .8, reach * (-.5 + smooth(0, 1, t))]), 24 * np.sin(np.pi * t)
    return legs(P, f)
def attack(u):
    back, hit, hold = bump(u, 0, .36, .6), bump(u, .30, .72, .28), smooth(.30, .40, u); P = RIG.pose(); P.move("thorax", y=.07 * back - .05 * hit, z=-.16 * back + .26 * hit); P.rot("thorax", x=-13 * back + 9 * hit); P.rot("head", x=-16 * back + 12 * hit, z=6 * S(u, 3) * hit); P.rot("gaster", x=9 * back - 10 * hit); snap = 34 * smooth(0, .24, u) * smooth(.42, .36, u) - 5 * bump(u, .38, .60) + 12 * bump(u, .60, .92); jaws(P, snap); P.rot("scape", x=-26 * back - 20 * hit); feel(P, u, .3)
    return legs(P, lambda i, m: (np.array([.05 * back, (.24 * back + .02 * hit) * (i == 0), .10 * hit * (i == 0)]), 30 * back * (i == 0)))
def hit(u):
    k = np.exp(-4.5 * u) * np.sin(np.pi * min(1, u * 3 + .02)) ** .5 * smooth(1, .7, u); P = RIG.pose(); P.move("thorax", z=-.16 * k, y=-.06 * k); P.rot("thorax", x=-10 * k, z=7 * k); P.rot("head", x=-18 * k, y=14 * k); P.rot("gaster", x=14 * k, y=-10 * k); jaws(P, 26 * k); P.rot("scape", x=-30 * k); return legs(P, lambda i, m: (np.zeros(3), 0))
def death(u):
    c = smooth(.0, .85, u); tw = np.exp(-3 * u) * S(u, 5) * (1 - u); P = RIG.pose(); P.move("thorax", y=-.10 * c); P.rot("head", x=26 * c + 6 * tw, y=12 * c); P.rot("gaster", x=-30 * c); P.rot("gaster2", x=-24 * c); jaws(P, 16 * c + 10 * tw); P.rot("scape", x=30 * c, y=-10 * c); P.rot("feeler", x=34 * c); _, G = P.fk()
    def f(i, m): t = np.array(LEG[i][2]); goal = np.array([.13, .26, (.30, .06, -.16)[i]]); return (goal - t) * c + np.array([.03, .05, 0]) * tw * (1 + i), 70 * c
    return legs(P, f)


def extras(b):
    N = RIG.names; feel_, jaw = [], []; rng = np.random.default_rng(4); w = lambda *a: np.array([[1. if N[j] == q else 0 for j in range(len(N))] for q in a])
    a, k = V(.10, .742, .885), V(.33, 1.06, .98); t = np.linspace(0, 1, 7)[:, None]; pts = a + (k - a) * t + V(.03, 0, -.02) * np.sin(np.pi * t); feel_.append(tube(pts, .015 + .012 * smooth(.2, 1, t[:, 0]), N, "scape_L", "Chitin", 8, uv=UV["leg"]))
    e = V(.40, .86, 1.52); n = 34; t = np.linspace(0, 1, n)[:, None]; pts = k + (e - k) * t + V(.02, .055, .02) * np.sin(np.pi * t); beads = .0155 + .0060 * np.abs(np.sin(t[:, 0] * np.pi * 11)) ** .6 + .008 * smooth(.6, .95, t[:, 0]); beads *= np.sqrt(np.maximum(1 - t[:, 0] ** 9, .004)); W = np.zeros((n, len(N))); g = smooth(.35, .65, t[:, 0]); h = smooth(0, .06, t[:, 0]); W[:, N.index("feeler_L")] = 1 - g; W[:, N.index("feeltip_L")] = g
    feel_.append(tube(pts, beads, N, W, "Chitin", 8, uv=UV["joint"]))
    # Stiff hairs, thickest on the gaster's plate edges and the shins.
    for bone, c, rr, m in (("gaster", (0, .615, -.72), (.275, .255, .26), 12), ("gaster2", (0, .60, -.90), (.300, .272, .33), 46), ("head", (0, .68, .66), (.27, .20, .27), 12), ("thorax", (0, .655, .24), (.205, .195, .20), 9)):
        for _ in range(m):
            d = norm(V(abs(rng.normal()) + .05, abs(rng.normal()) * .9, rng.normal() * .8 - (.4 if "gas" in bone else 0))); p0 = V(*c) + d * V(*rr) * .97; dd = norm(d + V(0, .1, -.55)); L = rng.uniform(.05, .10); t = np.linspace(0, 1, 3)[:, None]; feel_.append(tube(p0 + dd * t * L + V(0, -.012, 0) * t * t, .0026 * (1 - t[:, 0] * .8), N, bone, "Chitin", 3, uv=UV["hair"]))
    for i, l in enumerate(LEG):
        kn, an = V(*l[1]), V(*l[2])
        for _ in range(9): u = rng.uniform(.1, .95); d = norm(np.cross(an - kn, rng.normal(size=3))).astype(F); p0 = kn + (an - kn) * u + d * .030; dd = norm(d + norm(an - kn) * .9); t = np.linspace(0, 1, 2)[:, None]; feel_.append(tube(p0 + dd * t * rng.uniform(.035, .06), .0028 * (1 - t[:, 0] * .8), N, f"tibia{i}_L", "Chitin", 3, uv=UV["hair"]))
    return join(*[q for p in feel_ for q in (p, flip(p, RIG))])


UV = {}
def build(size=1024, tris=3000, h=.0105):
    global B
    B = b = body(); keep = lambda p: .25 + .6 * np.maximum(smooth(.03, .0, b.tag(p, "jaw", "eye")), smooth(.50, .75, p[:, 2]) * smooth(.35, .3, p[:, 0]))
    s = Skin(b, RIG, (-.05, -.02, -1.36), (1.14, 1.06, 1.34), h, tris, keep, size, flow, "ant", weps=.004, sharp=3., relaxing=1, eps=.003); col, rel = paint(s); save_webp("beast_ant.webp", s.image(col), 84); save_webp("beast_ant_n.webp", s.image(rel), 80)
    at = lambda q: s.uvt.reshape(-1, 2)[np.nonzero(s.tri.reshape(-1) == np.argmin(np.linalg.norm(s.co - V(*q), axis=1)))[0][0]]; UV.update(leg=at((.42, .84, .48)), joint=at((.50, .92, .56)), hair=at((.05, .84, -.9)))
    c = np.stack([ao_field(b, s.co, s.n_co, .16, 0.), 0 * s.lean, 0 * s.lean, fbm(s.co + 3, 3, 3)], 1); w = Writer("BeastAnt"); w.rig(RIG); w.mesh("Body", [join(s.prim("Chitin", c), extras(b))])
    w.clips([(n, sec, fn, 16 if sec > 2 else 30) for n, sec, fn in (("Idle", 4., idle), ("Walk", .8, lambda u: gait(u, .40, .12, .60, .012)), ("Run", .42, lambda u: gait(u, .56, .16, .52, .020, 3.)), ("Attack", .62, attack), ("HitReact", .5, hit), ("Death", 1.1, death))])
    w.save(OUT + "beast_ant.glb"); print("beast_ant.glb", os.path.getsize(OUT + "beast_ant.glb") // 1024, "KB")


if __name__ == "__main__": build(512 if "quick" in sys.argv else 1024)
