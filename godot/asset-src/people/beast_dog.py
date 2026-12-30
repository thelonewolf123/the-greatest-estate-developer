"""The market dog: a middling village cur, wheat and white with a dark mask, one ear that
stands and one that never quite does, and a brushy tail carried high. The coat is grown in
the game over this hide. The design is ours."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beast_quad import *

RIG = Rig([("root", None, (0, 0, 0)), ("hips", "root", (0, .455, -.21)), ("spine", "hips", (0, .460, -.04)), ("chest", "spine", (0, .445, .13)), ("neck", "chest", (0, .495, .235)), ("neck2", "neck", (0, .565, .300)), ("head", "neck2", (0, .630, .345)), ("jaw", "head", (0, .600, .395)), ("ear*", "head", (.044, .692, .335)), ("ear2*", "ear*", (.060, .738, .330)), ("lid*", "head", (.0300, .651, .4215)),
    ("arm*", "chest", (.066, .385, .180)), ("fore*", "arm*", (.072, .255, .110)), ("hand*", "fore*", (.070, .062, .138)), ("thigh*", "hips", (.060, .435, -.235)), ("shin*", "thigh*", (.078, .285, -.165)), ("hock*", "shin*", (.070, .165, -.290)), ("foot*", "hock*", (.070, .045, -.275)), ("tail", "hips", (0, .490, -.315)), ("tail2", "tail", (0, .565, -.375)), ("tail3", "tail2", (0, .655, -.385))])
EYE = V(.0300, .651, .4215); ER = .0112; EAX = norm(V(.52, .14, .84)); EROT = (-10, 26, -20); EC = V(.058, .728, .334); EAR = V(.026, .050, .0085); EN = (euler(*EROT) @ V(0, 0, 1)).astype(F); CUP = V(.018, .040, .012)
Q = Quad(RIG, EYE, EAX, -1)
_pose = RIG.pose
def pose(): return _pose().rot("neck", x=13).rot("neck2", x=5).rot("head", x=-13).scale("head", 1.06)          # carried a little forward, as village dogs do
RIG.pose = pose


def body():
    b = Body(); A = lambda *a, **k: b.ell(*a, side=False, **k)
    A("chest", (0, .412, .120), (.096, .128, .132), k=.05); A("spine", (0, .430, -.05), (.086, .094, .150), k=.07); A("hips", (0, .450, -.215), (.076, .078, .098), k=.06); A("chest", (0, .400, .215), (.060, .075, .055), k=.05); b.ell("arm", (.066, .420, .165), (.034, .085, .060), .04, (14, 0, -4))
    A("neck", (0, .515, .235), (.060, .072, .085), k=.06, rot=(-46, 0, 0)); A("neck2", (0, .580, .300), (.050, .056, .070), k=.05, rot=(-50, 0, 0)); A("head", (0, .643, .358), (.053, .050, .062), k=.03); b.ell("head", (.030, .625, .372), (.026, .032, .038), .025)
    b.cone("head", (0, .632, .405), (0, .616, .486), .0325, .0215, .022, side=False); b.ell("head", (.0105, .609, .478), (.0135, .0165, .0215), .010); A("nose", (0, .6275, .5035), (.0135, .0100, .0095), k=.004, tag="nose") if False else A("head", (0, .6275, .5035), (.0135, .0100, .0095), k=.004, tag="nose"); b.ell("head", (.0062, .6265, .5110), (.0030, .0026, .0042), .002, (0, 25, 0), op="cut", tag="nostril"); b.cone("jaw", (0, .601, .400), (0, .5915, .470), .0215, .0125, .012, side=False, tag="jaw")
    b.ell("head", (.0270, .659, .4170), (.0170, .0125, .0150), .012); b.ell("head", EYE + EAX * .0045, (ER * 1.05, ER * .86, ER), .003, (-6, 32, 0), op="cut")
    b.ell("ear", (.046, .694, .334), (.021, .024, .014), .02, EROT).ell("ear2", EC, EAR, .012, EROT).ell("ear2", EC + EN * .0100, CUP, .005, EROT, op="cut", tag="cup")
    b.cone("arm", (.068, .385, .175), (.072, .262, .115), .040, .025, .035).cone("fore", (.072, .255, .112), (.070, .085, .134), .0215, .0135, .015).ell("fore", (.070, .082, .136), (.0145, .020, .0150), .010).cone("hand", (.070, .066, .138), (.070, .030, .158), .0135, .0145, .01)
    b.ell("thigh", (.064, .400, -.225), (.040, .092, .075), .045).cone("thigh", (.068, .370, -.215), (.078, .290, -.170), .050, .030, .03).cone("shin", (.078, .285, -.172), (.071, .175, -.280), .029, .0135, .02).ell("hock", (.070, .167, -.291), (.0125, .021, .0150), .010).cone("hock", (.070, .155, -.287), (.070, .055, -.275), .0125, .0120, .01).cone("foot", (.070, .048, -.274), (.070, .026, -.255), .0125, .0140, .01)
    for bn, z in (("hand", .160), ("foot", -.256)):
        b.ell(bn, (.070, .0185, z), (.0220, .0165, .024), .008, tag="paw")
        for x, d in ((-.0165, .010), (-.0060, .0195), (.0060, .0195), (.0165, .010)): b.ell(bn, (.070 + x, .0125, z + d + .008), (.0072, .0115, .0145), .004, (0, x * 700, 0), tag="paw")
        b.cone(bn, (.07, -.030, z - .04), (.07, -.030, z + .06), .030, .030, .002, op="cut")
    b.cone("tail", (0, .485, -.300), (0, .565, -.375), .024, .018, .03, side=False).cone("tail2", (0, .565, -.375), (0, .655, -.385), .018, .015, .01, side=False).cone("tail3", (0, .655, -.385), (0, .720, -.345), .015, .007, .01, side=False)
    b.disp = lambda p: .0012 * np.exp(-((np.moveaxis(p, -1, 0)[1] - .6005) / .0022) ** 2) * -1 * smooth(.405, .425, p[..., 2]) if False else .0 * p[..., 0]; return b


def lips(q, w=.0022): x, y, z = np.moveaxis(q, -1, 0); return np.exp(-((y - .6015 + .006 * smooth(.47, .41, z)) / w) ** 2) * smooth(.402, .418, z)
def flow(p, n):
    x, y, z = p.T; f = np.tile(V(0, -.35, -1), (len(p), 1)); f = mix(f, V(0, -1, -.45), (smooth(.44, .37, y))[:, None]); f = mix(f, V(0, -1, -.55), (smooth(.20, .25, z) * smooth(.44, .48, y))[:, None]); f = mix(f, V(0, .35, -1), (smooth(.33, .38, z) * smooth(.58, .61, y))[:, None]); f = mix(f, V(0, -1, -.1), smooth(.27, .22, y)[:, None]); f = mix(f, V(0, 1, -.1), (smooth(.69, .71, y) * smooth(.25, .3, z))[:, None]); return mix(f, V(0, .25, -1), (smooth(-.30, -.34, z) * smooth(.45, .50, y))[:, None])


def paint(s):
    b, p, n = s.body, s.p, s.N; q = p.copy(); q[:, 0] = np.abs(q[:, 0]); x, y, z = q.T; big = fbm(p, 9, 3); med = fbm(p, 34, 3, 1); wheat, tan, dark, cream, black = map(hexc, ("#a87c4e", "#8a5c34", "#3c2b20", "#dccdb4", "#1d1815"))
    head = smooth(.31, .36, z) * smooth(.56, .60, y); col = mix(wheat, tan, (smooth(.42, .54, y + (big - .5) * .10) * .75 * (1 - head))[:, None]); col = mix(col, dark, (smooth(.485, .545, y + (med - .5) * .05) * smooth(.34, .24, z) * smooth(-.36, -.30, z) * .45)[:, None])
    bib = smooth(.06, .11, z + (med - .5) * .06) * smooth(.52, .44, y - .55 * smooth(.23, .30, z) * .22) * smooth(.085, .045, x + (med - .5) * .03) + smooth(.385, .345, y + (med - .5) * .03); sock = smooth(.13, .10, y + (med - .5) * .04); col = mix(col, cream, np.clip(np.maximum(bib, sock) * .95, 0, 1)[:, None])
    mask = smooth(.405, .445, z + (med - .5) * .025 - .30 * smooth(.012, .0, x) * smooth(.62, .66, y) * .1) * head; col = mix(col, dark, (mask * .72)[:, None]); blaze = smooth(.011, .005, x + (med - .5) * .006) * smooth(.618, .635, y) * head; col = mix(col, cream, (blaze * .85)[:, None]); col = mix(col, cream, (smooth(.604, .592, y) * head * .6)[:, None]); spot = smooth(.012, .006, np.linalg.norm((q - V(.0235, .674, .408)) * V(1, 1.3, 1), axis=1)); col = mix(col, cream, (spot * .6)[:, None])
    ear = smooth(.690, .712, y) * smooth(.28, .30, z); col = mix(col, dark, (ear * .75)[:, None]); cup = smooth(.003, -.002, d_ell(q, EC + EN * .0100, CUP, euler(*EROT))) * ear; col = mix(col, hexc("#b58a78"), (cup * .8)[:, None]); tail = smooth(-.33, -.37, z); col = mix(col, cream, (tail * smooth(.64, .69, y) * .9)[:, None])
    nose = smooth(.0022, -.0005, b.tag(p, "nose")); ey = np.linalg.norm(q - EYE, axis=1); rim = smooth(ER * 1.55, ER * 1.2, ey); fine = lic(p, s.T, 420, .028, 9); lock = lic(p, s.T, 130, .055, 9, 1); fur = 1 - np.maximum(nose, rim); col = col * (1 + fur * (.55 * (fine - .5) + .60 * (lock - .5)))[:, None]; col = mix(col, black, np.clip(nose + rim + lips(q) * .9, 0, 1)[:, None])
    s.ao = ao_field(b, p, n, .08, -.004); col = col * mix(.45, 1.06, s.ao)[:, None]; fh = lambda r: (lic(r, s.T, 420, .028, 5) * .0006 + lic(r, s.T, 130, .055, 5, 1) * .0014) * fur + .0005 * fbm(r, 380, 2) * nose; rough = mix(.80, .30, np.maximum(nose, rim)); return col, np.concatenate([s.normals(fh, .0010), rough[:, None]], 1)


def fur_len(b, p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; L = np.full(len(p), .034); L = mix(L, .050, smooth(.17, .24, z) * smooth(.58, .50, y) * smooth(.34, .40, y)); L = mix(L, .046, smooth(-.20, -.27, z) * smooth(.30, .36, y)); L = mix(L, .012, smooth(.30, .22, y) * smooth(-.42, -.3, z)); L = mix(L, .078, smooth(-.325, -.365, z) * smooth(.48, .55, y)); head = smooth(.33, .37, z) * smooth(.575, .61, y); L = mix(L, .017, head); L = mix(L, .0045, head * smooth(.405, .435, z)); L = mix(L, .010, smooth(.70, .72, y) * smooth(.28, .30, z)); q = p.copy(); q[:, 0] = x
    L = L * smooth(ER * 1.3, ER * 2.2, np.linalg.norm(q - EYE, axis=1)); L = np.where(b.tag(p, "nose") < .002, 0, L); L = np.where((b.tag(p, "paw") < .004) & (y < .022), .003, L); return L * (1 - .85 * np.clip(lips(q), 0, 1))


# ------------------------------------------------------------------ motion
def ears(P, up=0., droop=1.): P.rot("ear_R", x=62 * droop - 8 * up, z=-10 * droop); P.rot("ear2_R", x=54 * droop); P.rot("ear_L", x=-6 * up); return P
def wag(P, u, a, k): P.rot("tail", y=a * S(u, k)); P.rot("tail2", y=a * .9 * S(u, k, -.10), z=a * .3 * S(u, k)); P.rot("tail3", y=a * .8 * S(u, k, -.20)); return P
def pant(P, u, a, k): P.rot("jaw", x=11 * a + 2.5 * a * S(u, k)); return P
def idle(u):
    P = RIG.pose(); b = Q.breathe(P, u, 1.2, 4); l = bump(u, .12, .38) - bump(u, .55, .80); sn = bump(u, .82, .97); P.rot("hips", z=1.5 * S(u)); P.rot("neck", y=14 * l, x=-3 + 12 * sn); P.rot("neck2", y=12 * l, x=8 * sn); P.rot("head", y=14 * l, z=11 * bump(u, .58, .78), x=.8 * b + 5 * sn); wag(P, u, 5 + 13 * bump(u, .10, .5), 10); ears(P, l); P.rot("ear_L", y=-20 * bump(u, .40, .46), z=5 * abs(S(u, 14)) * bump(u, .40, .46)); Q.blink(P, max(.08, bump(u, .20, .215), bump(u, .48, .495), bump(u, .52, .535), bump(u, .87, .885))); return Q.feet(P, knee=20)
def walk(u):
    P = RIG.pose(); Q.breathe(P, u, .6, 1); P.move("hips", y=.007 * S(u, 2, .05) - .006, x=.006 * S(u)); P.rot("hips", y=4 * S(u), z=3 * S(u, 1, .1)); P.rot("spine", y=-4 * S(u)); P.rot("chest", y=-3 * S(u), z=-2.5 * S(u, 1, .1)); P.rot("neck", x=9 + 2 * S(u, 2, .4)); P.rot("head", x=-4 - 2 * S(u, 2, .35), y=3 * S(u)); wag(P, u, 9, 1); ears(P); P.rot("ear_R", x=6 * S(u, 2, .2)); Q.blink(P, .05); return Q.gait(P, u, .30, .052, .60, {"foot": 0., "hand": .75}, 46, 18)
def trot(u):
    P = RIG.pose(); P.move("hips", y=.022 * S(u, 2, .15) - .012); P.rot("hips", y=3 * S(u), x=2 * S(u, 2, .3)); P.rot("chest", y=-3 * S(u)); P.rot("neck", x=2 + 2 * S(u, 2, .4)); P.rot("head", x=-2 * S(u, 2, .3)); wag(P, u, 8, 1); ears(P); P.rot("ear_R", x=-18 + 14 * S(u, 2, .2)); P.rot("ear_L", x=-14 + 7 * S(u, 2, .2)); pant(P, u, .8, 2); Q.blink(P, 0); return Q.gait(P, u, .42, .080, .44, {"foot": 0., "hand": .5}, 62, 22)
def low(P, k=1.):
    """Haunches down, chest up: a dog's sit."""
    P.move("hips", y=-.262 * k, z=-.020 * k); P.rot("hips", x=-46 * k); P.rot("spine", x=6 * k); P.rot("chest", x=8 * k); P.rot("neck", x=14 * k); P.rot("neck2", x=8 * k); P.rot("head", x=8 * k); P.rot("tail", x=62 * k); P.rot("tail2", x=22 * k); return P
def sit(u):
    P = low(RIG.pose()); b = Q.breathe(P, u, 1.4, 5); l = bump(u, .10, .34) - bump(u, .60, .86); P.rot("neck2", y=14 * l); P.rot("head", y=16 * l, z=12 * bump(u, .64, .84)); wag(P, u, 16 * bump(u, .06, .45) + 4, 9); ears(P, l); pant(P, u, bump(u, .02, .55, .1), 18); Q.blink(P, max(.1, bump(u, .22, .235), bump(u, .57, .59), bump(u, .90, .915)))
    for s, m in (("_L", 1), ("_R", -1)): P.ik("arm" + s, "fore" + s, "hand" + s, Q.H * (m, 1, 1) + V(0, 0, -.065), (.05 * m, 0, -1), euler(0)); P.rot("thigh" + s, x=-22, z=9 * m); P.ik("shin" + s, "hock" + s, "foot" + s, Q.F * (m, 1, 1) + V(.030 * m, 0, .115), (.3 * m, -.25, -1), euler(0))
    return P
def sleep(u):
    b = S(u); P = RIG.pose(); g = 1 + .035 * b; P.move("hips", y=-.335 + .001 * b); P.scale("spine", g, g, 1); P.scale("chest", 1 / g, 1 / g, 1); P.rot("hips", z=9); P.rot("spine", y=9, z=-3); P.rot("chest", y=11, z=-5); P.rot("neck", x=34, y=16); P.rot("neck2", x=26, y=14); P.rot("head", x=-46, y=10, z=4); P.rot("tail", x=70, y=40); P.rot("tail2", y=30); ears(P); P.rot("ear_L", y=-18 * bump(u, .60, .66), x=30); Q.blink(P, 1)
    for s, m in (("_L", 1), ("_R", -1)): P.ik("arm" + s, "fore" + s, "hand" + s, Q.H * (m, 1, 1) + V(.012 * m, -.040, .120), (.35 * m, .1, -1), euler(78)); P.rot("thigh" + s, x=-46, z=14 * m); P.ik("shin" + s, "hock" + s, "foot" + s, Q.F * (m, 1, 1) + V(.035 * m, -.018, .140), (.5 * m, .1, -1), euler(60))
    return P
def happy(u):
    """Front down, rump up, tail like a flag; then a hop."""
    bow = bump(u, .02, .56, .2); hop = np.sin(np.pi * np.clip((u - .62) / .30, 0, 1)); P = RIG.pose(); P.rot("hips", x=22 * bow - 9 * hop); P.move("hips", y=-.030 * bow + .070 * hop); P.rot("chest", x=5 * bow); P.rot("neck", x=-24 * bow); P.rot("neck2", x=-10 * bow); P.rot("head", x=-4 * bow, z=8 * S(u, 2)); wag(P, u, 32, 5); ears(P, 1); P.rot("ear", x=-10 * bow); pant(P, u, 1, 6); Q.blink(P, 0)
    return Q.feet(P, lambda n, m: ((.012 * bow, .10 * hop if n == "hand" else .055 * hop, .075 * bow if n == "hand" else 0), (18 if n == "hand" else 10) * hop), 20)
def eat(u): t = S(u, 5); P = RIG.pose(); P.rot("chest", x=8); P.move("chest", y=-.02); P.rot("neck", x=62 + 2 * t, y=6 * S(u)); P.rot("neck2", x=34 + 2 * t); P.rot("head", x=-34 + 3 * t, y=8 * S(u, 2)); P.rot("jaw", x=3 + 3 * max(0, t)); wag(P, u, 12, 4); ears(P); Q.blink(P, .2); return Q.feet(P, lambda n, m: ((.012, 0, .035 * m), 0) if n == "hand" else ((0, 0, 0), 0), 20)


def extras(b, s):
    N = RIG.names; rng = np.random.default_rng(6); eye = ball(EYE, ER, EAX, N, "head", "Eye", 14, 9); lid = ball(EYE, ER * 1.07, EAX, N, "lid_L", "Hide", 12, 6, np.radians(80)); i = np.argmin(np.linalg.norm(s.co - V(.034, .665, .415), axis=1)); lid["uv"][:] = s.uvt.reshape(-1, 2)[np.nonzero(s.tri.reshape(-1) == i)[0][0]]; lid["col"][:] = V(.8, 0, 0, .5); mir = lambda ps: join(*[q for p in ps for q in (p, flip(p, RIG))])
    t = np.linspace(0, 1, 6)[:, None]; tongue = tube(V(0, .6035, .425) + V(0, -.004, .062) * t + V(0, -.010, .004) * t * t, .0105 * (1 - .35 * t[:, 0] ** 3) * np.append(np.ones(5), .5), N, "jaw", "Tongue", 8, 1.); tongue["pos"][:, 1] = .6015 + (tongue["pos"][:, 1] - .6015) * .30; wh = []
    for k in range(7): a = V(.017 + .002 * rng.random(), .604 + .012 * rng.random(), .478 - .004 * k); d = norm(V(1, rng.normal(-.1, .15), -.35)); q = np.linspace(0, 1, 4)[:, None]; wh.append(tube(a + d * q * rng.uniform(.022, .036) + V(0, -.008, -.006) * q * q, .0005 * (1 - q[:, 0] * .8), N, "head", "Whisker", 3))
    claws = []
    for bn, z in (("hand_L", .160), ("foot_L", -.256)):
        for x, d in ((-.0165, .010), (-.0060, .0195), (.0060, .0195), (.0165, .010)): q = np.linspace(0, 1, 3)[:, None]; claws.append(tube(V(.070 + x * 1.06, .0125, z + d + .019) + V(x * .1, -.004, .008) * q, np.array([.0026, .0020, .0004]), N, bn, "Claw", 4))
    return mir([eye]), mir([lid]), tongue, mir(wh), mir(claws)


def build(size=1024, tris=2600, h=.0045):
    b = body(); keep = lambda p: .22 + .72 * np.maximum(smooth(.36, .40, p[:, 2]) * smooth(.57, .60, p[:, 1]), smooth(.06, .03, p[:, 1]) * .8); s = Skin(b, RIG, (-.012, -.004, -.46), (.13, .80, .54), h, tris, keep, size, flow, "dog", weps=.012, sharp=2.6, relaxing=6, eps=.0014)
    col, rel = paint(s); save_webp("dog.webp", s.image(col), 82); save_webp("dog_n.webp", s.image(rel), 74); L = fur_len(b, s.co); c = np.stack([ao_field(b, s.co, s.n_co, .08, -.004), L / .12, s.lean, fbm(s.co + 3, 8, 3)], 1); furry = (L[s.tri] > .0015).any(1)
    w = Writer("Dog"); w.rig(RIG); eye, lid, tongue, wh, claws = extras(b, s); w.mesh("Coat", [s.prim("Fur", c, furry)]); w.mesh("Body", [join(s.prim("Hide", c, ~furry), lid) if (~furry).any() else lid, eye, tongue, wh, claws])
    w.clips([(n, sec, fn, 16 if sec > 2 else 30) for n, sec, fn in (("Idle", 7., idle), ("Walk", .80, walk), ("Run", .46, trot), ("Sit", 7., sit), ("Sleep", 4.5, sleep), ("Eat", 2.4, eat), ("Happy", 1.7, happy))]); w.save(out("dog.glb")); print("dog.glb", os.path.getsize(out("dog.glb")) // 1024, "KB")


if __name__ == "__main__": build(512 if "quick" in sys.argv else 1024)
