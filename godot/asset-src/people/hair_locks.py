"""Hair as a comic draws it: solid tapering locks laid over the skull, each with a ridge that catches light.

A lock is a list of stations (az, el, h): az in degrees round the head (0 front, 90 the wearer's left, 180
back), el in degrees up from the middle of the skull (90 crown), h how far off the skull, as a share of its
radius. Everything is one mesh "Hair" with the material "HairLock".
Vertex colour: r how open to the light, g the lock's own shade, b root to tip.
"""
import numpy as np


class Skull:
    def __init__(self, f, k):
        m = f.mesh("Scalp") or f.mesh("Body"); v = f.get(m["primitives"][0]["attributes"]["POSITION"])
        e, mid = k["e"], k["mid"]; h = v[(v[:, 1] > mid[1] + .2 * e) & (np.abs(v[:, 0]) < 3.2 * e)]
        face = f.get(f.mesh("Face")["primitives"][0]["attributes"]["POSITION"]); h = np.concatenate([h, face[face[:, 1] > mid[1] + .8 * e]])
        top, side = h[:, 1].max(), np.abs(h[:, 0]).max(); back, front = h[:, 2].min(), h[:, 2].max()
        self.c = np.array([0, mid[1] + .55 * e, (back + front) / 2]); self.r = np.array([side, top - self.c[1], (front - back) / 2]); self.e = e

    def at(self, s):
        s = np.atleast_2d(np.asarray(s, float)); a, l = np.radians(s[:, 0]), np.radians(s[:, 1])
        d = np.stack([np.cos(l) * np.sin(a), np.sin(l), np.cos(l) * np.cos(a)], 1); r = self.r.copy()
        r = np.where(d[:, 1:2] < 0, r * np.array([.97, 1.25, 1.0]), r)
        return self.c + d * r * (1 + s[:, 2:3])


def spline(p, n):
    p = np.asarray(p, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for t in np.linspace(0, len(p) - 3 - 1e-6, n):
        i = int(t); u = t - i; a, b, c, d = p[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)


class Head:
    def __init__(self, skull, seed=1):
        self.k = skull; self.P, self.N, self.U, self.C, self.T = [], [], [], [], []; self.n = 0; self.r = np.random.default_rng(seed)

    def lock(self, way, width, thick=.34, root=.55, n=11, wave=0., waves=1.5, curl=0., shade=None, full=.35, open_=1., placed=False):
        """width in eye-distances; root: how wide it starts; wave: sideways swing; curl: how far the tip lifts."""
        k = self.k; c = spline(np.asarray(way, float) if placed else k.at(spline(way, 8)), n); s = np.linspace(0, 1, n)
        t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
        o = (c - k.c) / k.r ** 2; o -= t * (o * t).sum(1, keepdims=True); o /= np.linalg.norm(o, axis=1, keepdims=True); b = np.cross(t, o)
        ph = self.r.uniform(0, 6.28); c = c + b * (np.sin(ph + s * waves * 6.28) * wave * k.e * s)[:, None] + o * (curl * k.e * np.maximum(s - .55, 0) ** 2 * 4.9)[:, None]
        t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); o -= t * (o * t).sum(1, keepdims=True); o /= np.linalg.norm(o, axis=1, keepdims=True); b = np.cross(t, o)
        w = np.where(s < full, root + (1 - root) * np.sin(s / full * 1.571), np.cos((s - full) / (1 - full) * 1.571).clip(0) ** .85) * width * k.e; w[-1] = 0
        sec = np.array([[-1, 0], [-.55, .72], [0, 1], [.55, .72], [1, 0], [0, -.45]]); m = len(sec)
        sn = np.array([[-1, .05], [-.62, .78], [0, 1], [.62, .78], [1, .05], [0, -1]])
        egg = (c - k.c) / k.r ** 2; egg /= np.linalg.norm(egg, axis=1, keepdims=True); g = self.r.uniform(0, 1) if shade is None else shade
        for i in range(n):
            for j in range(m):
                self.P.append(c[i] + b[i] * sec[j, 0] * w[i] + o[i] * sec[j, 1] * w[i] * thick * 1.6)
                q = b[i] * sn[j, 0] + o[i] * sn[j, 1]; q = q * .55 + egg[i] * (.6 if j < 5 else -.3); self.N.append(q / np.linalg.norm(q))
                self.U.append([j / (m - 1.), s[i]]); self.C.append([open_ * (1 if j < 5 else .35), g, s[i], 1])
        a = self.n
        for i in range(n - 1):
            for j in range(m):
                p0, p1, p2, p3 = a + i * m + j, a + i * m + (j + 1) % m, a + (i + 1) * m + j, a + (i + 1) * m + (j + 1) % m
                self.T += [[p0, p2, p1], [p1, p2, p3]]
        self.n += n * m

    def J(self, a): return self.r.uniform(-a, a)

    def arrays(self):
        P, N, T = np.array(self.P), np.array(self.N), np.array(self.T)
        f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); out = (f * (N[T].mean(1))).sum(1)
        T = np.where((out < 0)[:, None], T[:, ::-1], T); return P, N, np.array(self.U), np.array(self.C), T


def lloyd(H):
    """Swept over from a part on his left: a long fringe across the right eye, the rest combed back and down to the nape."""
    J = H.J
    for i in range(13):            # the under layer round the back, long at the nape
        az = 82 + i * (196 / 12); H.lock([(az, 46, .02), (az + J(3), 16, .05), (az + J(4), -18, .05), (az + J(6), -50 - 14 * np.sin((az - 80) / 200 * 3.14), .10 + J(.03))], .78, wave=.10, curl=.10)
    for i in range(11):            # combed back over the crown
        az = 118 + i * 12.4; H.lock([(20 + (i - 5) * 3, 72, .05), (az, 74, .10), (az + J(4), 40, .11), (az + J(6), 6, .10), (az + J(8), -26, .13 + J(.03))], .86, wave=.10, curl=.16)
    for i in range(6):             # his left side: back from the temple, over the ear
        el = 58 - i * 9; H.lock([(30 + i * 5, el + 6, .05), (58 + i * 4, el + 2, .12), (92 + i * 3, el - 12, .11), (122 + J(4), el - 34, .12)], .60, wave=.06, curl=.22)
    for i in range(6):             # his right side, behind the fringe
        el = 60 - i * 8; H.lock([(-8 - i * 8, el + 10, .06), (-50 - i * 3, el + 2, .13), (-88 - i * 2, el - 16, .12), (-112 + J(5), el - 44, .12)], .66, wave=.08, curl=.12)
    # the fringe: rises from the part and falls across the right brow and cheek
    for a, e0, w, l in [(-14, 20, .50, -4), (-27, 16, .56, -20), (-40, 12, .60, -36), (-52, 10, .60, -44), (-64, 8, .56, -46)]:
        H.lock([(16, 62, .06), (a * .35 + 6, 58, .20), (a * .8, 34, .22), (a, e0 - 8, .16), (a - 5, l, .10)], w, wave=.05, waves=1., curl=-.05, thick=.30)
    H.lock([(18, 60, .07), (22, 50, .19), (19, 30, .18), (9, 12, .13), (4, -2, .11)], .30, curl=.05)        # one strand gone its own way
    H.lock([(24, 60, .07), (36, 50, .16), (44, 30, .14), (50, 6, .10)], .34, curl=.12)
    H.lock([(-60, 80, .1), (-100, 74, .22), (-128, 60, .32)], .22, curl=.5); H.lock([(120, 80, .1), (138, 66, .22), (150, 50, .30)], .20, curl=.4)


def javier(H):
    """A mop of loose waves with one strand standing up."""
    J = H.J
    for ring, (el, n, w, drop) in enumerate([(30, 15, .74, 62), (52, 14, .80, 66), (72, 10, .86, 62)]):
        for i in range(n):
            az = 52 + i * (256 / (n - 1)) + J(5); lift = .08 + ring * .055
            H.lock([(az + J(14), min(88, el + 26), lift), (az + J(7), el, lift + .07), (az + J(9), el - drop * .55, lift + .07), (az + J(14), el - drop * (1.12 if ring == 0 else .95), lift + .08 + J(.04))], w, wave=.24, waves=1.3, curl=.36 + J(.2))
    for a, l, w in [(-58, -26, .54), (-42, -14, .56), (-26, -6, .56), (-10, -12, .46), (4, -8, .44), (20, -4, .54), (36, -12, .56), (52, -24, .54)]:     # the fringe, parted here and there
        H.lock([(a * .3, 80, .14), (a * .7, 58, .26), (a, 32, .25), (a + J(7), (l + 30) / 2, .17), (a + J(12), l, .13)], w, wave=.16, waves=1.2, curl=.08, thick=.32)
    for a in (-70, 72): H.lock([(a * .6, 60, .12), (a, 30, .16), (a * 1.05, -4, .14), (a * .98, -42, .10)], .46, wave=.20, curl=.2)
    H.lock([(150, 84, .10), (60, 86, .46), (8, 74, .62), (-14, 60, .50)], .27, root=.7, curl=0., thick=.4)      # it will not lie down


def baron(H):
    J = H.J
    for i in range(13):
        az = 84 + i * 16; H.lock([(az, 44, .02), (az + J(3), 14, .05), (az + J(4), -14, .06), (az + J(5), -40, .07)], .74, wave=.14, curl=.16)
    for i in range(25):            # brushed back in waves
        a = -84 + i * 7; H.lock([(a, 30 + 12 * np.cos(np.radians(a)), .04), (a * 1.05, 56, .12), (a * 1.35 + (0 if a == 0 else np.sign(a) * 22), 72, .13), (180 - a * .75 if a > 0 else -180 - a * .75, 40, .10)] if abs(a) < 45 else
               [(a, 34, .04), (a * 1.2, 36, .13), (a * 1.6, 22, .11), (a * 1.85, -8, .09)], .46, wave=.16, curl=.10, root=.2)
    H.lock([(6, 46, .06), (-2, 48, .20), (-14, 30, .17), (-20, 14, .10)], .26, wave=.1, curl=.1)
    H.lock([(18, 44, .06), (24, 46, .18), (32, 28, .15), (36, 12, .09)], .24, wave=.1, curl=.1)


def baroness(H):
    J = H.J
    for i in range(16):            # drawn back softly from the face to a knot
        a = -112 + i * 15; f = np.sign(a) if a else 1
        H.lock([(a, 40 - 26 * step01(abs(a), 40, 110), .03), (a * 1.1, 52 - .22 * abs(a), .17), (a * 1.35, 54 - .20 * abs(a), .13), (f * 168, 38, .10)], .70, wave=.10)
    for i in range(12):            # the back, swept up
        az = 96 + i * 15.3; H.lock([(az, -34, .02), (az, -6, .07), (az * .4 + 108, 20, .10), (180, 40, .12)], .74, wave=.06)
    for i in range(11):            # the knot: locks turned round each other
        t = i / 11 * 6.283; H.lock([(180 + 24 * np.cos(t), 44 + 20 * np.sin(t), .16), (180 + 26 * np.cos(t + .9), 46 + 22 * np.sin(t + .9), .42), (180 + 16 * np.cos(t + 1.9), 46 + 14 * np.sin(t + 1.9), .56), (180 + 4 * np.cos(t + 2.8), 46 + 4 * np.sin(t + 2.8), .50)], .50, wave=.03)
    for a, l in [(-52, -74), (-66, -62), (52, -72), (67, -60)]: H.lock([(a * .6, 46, .08), (a, 26, .17), (a * 1.05, -14, .14), (a * .98, -44, .18), (a * 1.02, l, .12)], .28, wave=.34, waves=2., curl=.2, n=16)
    for a in (-22, 20): H.lock([(3, 56, .06), (a * .8, 50, .21), (a * 1.7, 26, .17), (a * 2.3, 2, .10)], .46, wave=.08, curl=.15)


def step01(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


STYLES = {"lloyd": lloyd, "lloyd_shirt": lloyd, "javier": javier, "baron": baron, "baroness": baroness}


def cravat(f, k):
    """Three tiers of ruffles over the front of the collar."""
    v = f.get(f.mesh("Clothes")["primitives"][0]["attributes"]["POSITION"]); neck = f.bones()["neck"]; e = k["e"]
    class Chest: pass
    s = Chest(); s.c = np.array([0, neck[1] - .10, neck[2] - .06]); s.r = np.array([.16, .40, .12]); s.e = e; H = Head(s, 3)
    top = k["chin"] - .012; front = lambda y: v[(np.abs(v[:, 0]) < .03) & (np.abs(v[:, 1] - y) < .02), 2].max()
    for tier, (drop, long, wide, n) in enumerate([(.115, .085, .070, 7), (.060, .080, .058, 7), (.005, .072, .044, 5)]):
        for i in range(n):
            t = i / (n - 1) * 2 - 1; y0 = top - drop; y1 = y0 - long * (1 - .22 * t * t); z0, z1 = front(y0), front(y1); up = .012 + .007 * tier
            H.lock([(t * .010, y0, z0 + .006), (t * wide * .55, (y0 + y1) / 2 + .012, (z0 + z1) / 2 + up + .008 - abs(t) * .012), (t * wide, y1, z1 + up - abs(t) * .020 + (.005 if i % 2 else 0))], .40, placed=True, root=.25, full=.97, thick=.30, shade=.5 if i % 2 else .3)
    for sgn in (-1, 1): H.lock([(0, top - .004, front(top - .01) + .008), (sgn * .022, top - .006, front(top - .01) + .010), (sgn * .044, top - .008, front(top - .01) - .004)], .34, placed=True, root=.8, full=.6)
    return H.arrays()


def dress(f, who, k):
    H = Head(Skull(f, k), 7); STYLES[who](H); f.mesh("Hair")["primitives"] = []
    add(f, H.arrays(), "head", "HairLock")
    if who == "javier": add(f, cravat(f, k), "chest", "Linen")


def add(f, made, bone, name):
    P, N, U, C, T = made
    head = [f.j["nodes"][n]["name"] for n in f.j["skins"][0]["joints"]].index(bone)
    jt = np.zeros((len(P), 4), np.uint8); jt[:, 0] = head; wt = np.zeros((len(P), 4), np.float32); wt[:, 0] = 1
    f.j["materials"].append({"name": name, "pbrMetallicRoughness": {"metallicFactor": 0}})
    f.mesh("Hair")["primitives"].append({"attributes": {"POSITION": f.add(P.astype(np.float32), "VEC3", 34962, minmax=True), "NORMAL": f.add(N.astype(np.float32), "VEC3", 34962),
        "TEXCOORD_0": f.add(U.astype(np.float32), "VEC2", 34962), "COLOR_0": f.add((np.clip(C, 0, 1) * 255).astype(np.uint8), "VEC4", 34962, norm=True),
        "JOINTS_0": f.add(jt, "VEC4", 34962), "WEIGHTS_0": f.add(wt, "VEC4", 34962)},
        "indices": f.add(T.reshape(-1).astype(np.uint32), "SCALAR", 34963), "material": len(f.j["materials"]) - 1})
