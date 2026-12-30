"""What the orcs lift. Writes assets/people/later/lifts.glb. Chapter 31: "a chandelier used as a barbell
weight, a beam studded with pearls as the bar, a treasure chest overflowing with gold coins turned into a
solid kettlebell", and a gilded statue on the shoulders. Chapter 32: Lloyd takes the gold and leaves them
the same weights in stone.
  GoldBar, StoneBar        along X, the middle at the origin, 56 mm thick where the hands close
  GoldStatue, StoneBlock   along X, resting on the shoulders at the origin
  GoldChest, StoneBell     hangs along -Y from the handle at the origin
Colours are in the vertices, two materials: Metal and Plain."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb import Glb

GOLD, DEEP, PEARL, BEAM, IRON, WAX = "d9a441", "8a5a1c", "e9e4da", "5a3a22", "4a4744", "e8dcc0"
STONE, STONE2 = "8f8b82", "6f6b63"
def norm(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255.
def turn(ax, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); x, y, z = ax; return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s], [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])
X, Y, Z = np.eye(3)


class Bench:
    def __init__(self): self.p = {"Metal": [], "Plain": []}

    def add(self, P, T, colour, mat="Plain", shade=None, smooth=True):
        """P points, T faces; shade multiplies the colour, point by point."""
        P, T = np.asarray(P, float), np.asarray(T, int); g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); q = np.linalg.norm(g, axis=1) > 1e-12; T, g = T[q], g[q]
        if smooth: N = np.zeros_like(P); [np.add.at(N, T[:, i], g) for i in range(3)]
        else: shade = None if shade is None else np.asarray(shade)[T.reshape(-1)]; P = P[T.reshape(-1)]; N = np.repeat(g, 3, 0); T = np.arange(len(P)).reshape(-1, 3)
        c = np.tile(rgb(colour), (len(P), 1)); c = c * (1 if shade is None else np.asarray(shade).reshape(-1, 1)); self.p[mat].append((P, norm(N), np.clip(c, 0, 1), T))

    def grid(self, G, colour, mat="Plain", shade=None, wrap=True, flip=False):
        """A sheet of rows and columns; wrap: the columns close into a ring."""
        a, b, _ = G.shape; I = np.arange(a * b).reshape(a, b); J = np.roll(I, -1, 1) if wrap else I[:, 1:]; K = I if wrap else I[:, :-1]
        T = np.concatenate([np.stack([K[:-1], J[:-1], J[1:]], -1).reshape(-1, 3), np.stack([K[:-1], J[1:], K[1:]], -1).reshape(-1, 3)]); T = T[:, ::-1] if flip else T; self.add(G.reshape(-1, 3), T, colour, mat, None if shade is None else np.broadcast_to(shade, (a, b)).reshape(-1))

    def lathe(self, prof, at, axis, colour, mat="Plain", k=20, shade=None, ripple=None):
        """prof: (along, radius) from one end to the other."""
        prof = np.array(prof, float); a = np.linspace(0, 2 * np.pi, k, endpoint=False); u = norm(np.cross(axis, Y if abs(axis[1]) < .9 else X)); v = np.cross(axis, u); r = prof[:, 1:2] * (1 if ripple is None else ripple(a[None], prof[:, 0:1])); G = np.asarray(at) + prof[:, None, 0:1] * np.asarray(axis) + r[..., None] * (np.cos(a)[None, :, None] * u + np.sin(a)[None, :, None] * v)
        self.grid(G, colour, mat, None if shade is None else np.asarray(shade)[:, None], flip=False)

    def ball(self, c, r, colour, mat="Plain", k=10, rough=0., seed=0, squash=(1, 1, 1)):
        t = np.linspace(0, np.pi, k // 2 + 2); a = np.linspace(0, 2 * np.pi, k, endpoint=False); D = np.stack([np.sin(t)[:, None] * np.cos(a), np.repeat(np.cos(t)[:, None], k, 1), np.sin(t)[:, None] * np.sin(a)], -1); R = np.ones(D.shape[:2])
        if rough: g = np.random.default_rng(seed); [R.__iadd__(rough * g.uniform(.3, 1) * np.sin((D @ g.normal(0, 3.2, 3)) + g.uniform(0, 6))) for _ in range(7)]
        self.grid(np.asarray(c) + D * (R * r)[..., None] * squash, colour, mat, .82 + .18 * np.clip((R - 1) / max(rough, 1e-3) * .5 + .5, 0, 1) if rough else None, flip=True)

    def tube(self, pts, r, colour, mat="Plain", k=8, shade=None):
        p = np.asarray(pts, float); t = norm(np.gradient(p, axis=0)); u = norm(np.cross(t[0], Y if abs(t[0][1]) < .9 else X)); a = np.linspace(0, 2 * np.pi, k, endpoint=False); G = []
        for i in range(len(p)): u = norm(u - t[i] * (u @ t[i])); v = np.cross(t[i], u); rr = r[i] if np.ndim(r) else r; G.append(p[i] + rr * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v))
        self.grid(np.array(G), colour, mat, shade if np.ndim(shade) != 1 else np.asarray(shade)[:, None])

    def box(self, c, s, colour, mat="Plain", R=np.eye(3), bevel=.008, seed=None, rough=0.):
        """With its edges taken off."""
        c, s = np.asarray(c, float), np.asarray(s, float) / 2; g = np.random.default_rng(seed or 0)
        P, T = [], []; cs = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
        for q in cs:
            for ax in range(3): e = q * (s - bevel); e[ax] = q[ax] * s[ax]; P.append(e + (g.uniform(-rough, rough, 3) if rough else 0))
        from scipy.spatial import ConvexHull
        P = np.array(P); h = ConvexHull(P); T = h.simplices.copy(); m = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); f = (m * h.equations[:, :3]).sum(1) < 0; T[f] = T[f][:, ::-1]; self.add(c + P @ np.asarray(R).T, T, colour, mat, None, smooth=False)

    def prims(self):
        out = []
        for m, l in self.p.items():
            if not l: continue
            n, P, N, C, T = 0, [], [], [], []
            for p, q, c, t in l: P.append(p); N.append(q); C.append(c); T.append(t + n); n += len(p)
            P = np.concatenate(P); C = np.concatenate(C); out.append(dict(mat=m, pos=P, nrm=np.concatenate(N), col=np.concatenate([C, np.ones((len(C), 1))], 1), tri=np.concatenate(T)))
        return out


def gold_bar(b):
    b.lathe([(-1.12, 0), (-1.12, .030), (-.52, .030), (-.50, .028), (.50, .028), (.52, .030), (1.12, .030), (1.12, 0)], [0, 0, 0], X, BEAM, k=12)
    for s in (-1, 1):
        for x in np.linspace(.50, .74, 7):                                                        # pearls set in rings
            for i in range(6): a = i * np.pi / 3 + x * 9; b.ball([s * x, .031 * np.cos(a), .031 * np.sin(a)], .0095, PEARL, k=6)
        c = s * .92; pr = [(-.20, .0), (-.20, .022), (-.17, .045), (-.14, .030), (-.09, .034), (-.04, .070), (.01, .085), (.06, .060), (.09, .036), (.13, .040), (.155, .058), (.18, .040), (.20, 0)]
        b.lathe(pr, [c, 0, 0], X * s, GOLD, "Metal", k=18, shade=[.6, .8, 1, .7, .75, .95, 1, .9, .7, .8, 1, .9, .8])
        for tier, (rr, x0, n, r0) in enumerate(((.36, -.02, 8, .012), (.24, .10, 6, .010))):       # arms, cups and candle ends of the chandelier, turned on its side
            for i in range(n):
                a = 2 * np.pi * i / n + tier * .3; d = np.array([0, np.cos(a), np.sin(a)]); t = np.linspace(0, 1, 11); q = [np.array([c, 0, 0]) + X * s * (x0 - .085 * np.sin(np.pi * k) * (1 - k * .3) + .05 * k * k) + d * (.05 + (rr - .05) * k) for k in t]; b.tube(q, r0 * (1.1 - .3 * t), GOLD, "Metal", k=6, shade=.75 + .25 * t)
                e = q[-1]; b.lathe([(-.012, 0), (-.010, .020), (.004, .040), (.010, .042), (.012, .016), (.030, .018), (.034, .016), (.034, 0)], e, X * s, GOLD, "Metal", k=10); b.lathe([(.030, .0125), (.085, .0115), (.090, .006), (.090, 0)], e, X * s, WAX, k=7)
                b.ball(e - X * s * .030, .013, "bcd4dc", k=6, squash=(1.5, 1, 1))                   # a glass drop
        b.tube([np.array([c + s * (x0 + .02), rr * .78 * np.cos(a), rr * .78 * np.sin(a)]) for a in np.linspace(0, 2 * np.pi, 33)], .008, GOLD, "Metal", k=5, shade=np.full(33, .85))


def stone_bar(b):
    b.lathe([(-1.05, 0), (-1.05, .028), (1.05, .028), (1.05, 0)], [0, 0, 0], X, "6b4a2c", k=12)
    for s in (-1, 1):
        for x, r, w, sd in ((.70, .34, .10, 1), (.84, .27, .09, 2)):
            g = np.random.default_rng(sd + (s > 0) * 7); f = g.uniform(0, 6, 4); b.lathe([(-w / 2, .028), (-w / 2, r * .92), (-w / 2 + .018, r), (w / 2 - .018, r), (w / 2, r * .92), (w / 2, .028)], [s * x, 0, 0], X * s, STONE, k=26, shade=[.7, .85, 1, 1, .85, .7], ripple=lambda a, u, f=f: 1 + .018 * np.sin(3 * a + f[0]) + .012 * np.sin(7 * a + f[1]) + .008 * np.sin(13 * a + f[2] + u * 40))
        b.lathe([(-.03, .030), (-.03, .046), (.03, .046), (.03, .030)], [s * .93, 0, 0], X * s, IRON, k=10); b.lathe([(-.02, .030), (-.02, .044), (.02, .044), (.02, .030)], [s * .625, 0, 0], X * s, IRON, k=10)


def gold_statue(b):
    """Some baron's ancestor in a long robe, lying along the shoulders."""
    c = np.array([-.78, .17, 0]); sh = lambda a, u: 1 + .075 * np.sin(9 * a + 5 * u) * np.clip(1.15 - u, 0, 1) + .03 * np.sin(17 * a) * np.clip(.9 - u, 0, 1)
    b.box(c + [.05, 0, 0], [.14, .40, .40], GOLD, "Metal", bevel=.02); b.box(c + [.145, 0, 0], [.05, .33, .33], DEEP, "Metal", bevel=.012)
    pr = [(.16, 0), (.16, .150), (.24, .155), (.45, .135), (.70, .122), (.86, .112), (.98, .128), (1.10, .150), (1.20, .158), (1.27, .135), (1.31, .075), (1.34, .058), (1.40, .056)]; b.lathe(pr, c, X, GOLD, "Metal", k=44, ripple=sh, shade=[.5, .7, .9, .95, 1, .9, .95, 1, 1, .95, .7, .7, .75])
    h = c + [1.49, 0, 0]; b.ball(h, .098, GOLD, "Metal", k=16, squash=(1.18, 1, .92)); b.ball(h + [0, 0, .088], .020, GOLD, "Metal", k=6, squash=(1.3, .8, 1.1)); b.ball(h + [-.07, 0, .058], .062, GOLD, "Metal", k=10, squash=(1.5, 1, .8))
    for i in range(18): a = np.pi * (.12 + .76 * i / 17); d = np.array([0, np.cos(a), -np.sin(a) * .2]); b.ball(h + [.055 + .02 * np.sin(a), .098 * np.cos(a), .072 * np.sin(a)], .020, "e8bb58", "Metal", k=6, squash=(1.2, .7, .7))      # laurel
    for s in (-1, 1):
        t = np.linspace(0, 1, 12)[:, None]; A = np.array([[1.22, .145 * s, .02], [1.03, .20 * s, .05], [.93, .15 * s, .14], [.99, .02 * s, .175 + .02 * s]]); q = (1 - t) ** 3 * A[0] + 3 * t * (1 - t) ** 2 * A[1] + 3 * t * t * (1 - t) * A[2] + t ** 3 * A[3]; b.tube(c + q, .052 - .020 * t[:, 0], GOLD, "Metal", k=10); b.ball(c + A[3], .034, GOLD, "Metal", k=8)
    b.tube([c + np.array([.80, .118 * np.cos(a), .118 * np.sin(a)]) for a in np.linspace(0, 2 * np.pi, 25)], .013, "e8bb58", "Metal", k=6)


def stone_block(b):
    """The same weight in granite, dressed on four sides, a hollow cut for the neck."""
    g = np.random.default_rng(3); n = 13; x = np.linspace(-.72, .72, n); a = np.linspace(0, 2 * np.pi, 20, endpoint=False); sq = np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a))) ** -.86; R = .165 * np.minimum(sq, 1.27) * (1 + g.normal(0, .012, (n, 20))); neck = .050 * np.exp(-(x / .13) ** 2)
    G = np.stack([np.repeat(x[:, None], 20, 1) + g.normal(0, .004, (n, 20)), .175 + R * np.sin(a) + neck[:, None] * np.clip(-np.sin(a), 0, 1) * 1.4, R * np.cos(a)], -1); G = np.concatenate([np.repeat(G[:1].mean(1, keepdims=True), 20, 1), G[:1] * [1, .985, 1], G[1:-1], G[-1:], np.repeat(G[-1:].mean(1, keepdims=True), 20, 1)]); b.grid(G, STONE, shade=.86 + .14 * g.random(G.shape[:2]), flip=True)
    for s in (-1, 1): b.lathe([(-.022, .222), (-.022, .232), (.022, .232), (.022, .222)], [s * .50, .175, 0], X, IRON, k=28, ripple=lambda a, u: np.minimum(np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a))) ** -.86, 1.27) / 1.27 + .02)


def handle(b, w, h, r, colour, mat): t = np.linspace(0, np.pi, 17); b.tube([[w * np.cos(q), -h + h * np.sin(q) ** .6, 0] for q in t], r, colour, mat, k=10)


def gold_chest(b):
    handle(b, .13, .15, .024, IRON, "Metal"); y = -.40; b.box([0, y, 0], [.54, .30, .36], BEAM, bevel=.010)
    for x in (-.255, -.09, .09, .255): b.box([x, y, 0], [.045, .312, .374], GOLD, "Metal", bevel=.006)
    b.box([0, y - .145, 0], [.556, .030, .376], GOLD, "Metal", bevel=.006); b.box([0, y + .130, .0], [.556, .036, .376], GOLD, "Metal", bevel=.006); b.box([0, y + .06, .190], [.085, .11, .03], "e8bb58", "Metal", bevel=.006); b.ball([0, y + .05, .206], .014, IRON, "Metal", k=6)
    R = turn(X, -38); a = np.linspace(0, np.pi, 11); hinge = np.array([0, y + .155, -.18])                       # the lid cannot close over it
    for x0, x1, c, m, q in ((-.27, .27, BEAM, "Plain", 0.), (-.278, -.232, GOLD, "Metal", .008), (.232, .278, GOLD, "Metal", .008), (-.112, -.068, GOLD, "Metal", .008), (.068, .112, GOLD, "Metal", .008)):
        G = np.array([[[x, (.115 + q) * np.sin(t), .18 - (.18 + q) * np.cos(t)] for t in a] for x in (x0, x0, x1, x1)]); G[0, :, 1:] = G[0].mean(0)[1:] * [0.4, 1]; G[3, :, 1:] = G[0, :, 1:]; G[..., 1] += .0; b.grid(hinge + (G @ R.T), c, m, wrap=False)
    g = np.random.default_rng(5); b.ball([0, y + .135, .01], .20, "c08f34", "Metal", k=14, squash=(1.25, .42, .82))
    for i in range(110):
        x, z = g.uniform(-.25, .25), g.uniform(-.155, .185); d = 1 - (x / .27) ** 2 - ((z - .01) / .19) ** 2
        if d < 0: continue
        n = norm(np.array([x * 1.2 + g.normal(0, .35), 1., z * 1.6 + g.normal(0, .35)])); b.lathe([(-.003, 0), (-.003, .021), (.003, .021), (.003, 0)], [x, y + .140 + .075 * np.sqrt(d) + g.uniform(0, .01), z], n, GOLD if i % 3 else "e8bb58", "Metal", k=9)
    for s in (-1, 1): b.tube([[s * .13, -.15, 0], [s * .135, -.20, 0], [s * .14, y + .15, .0]], .020, IRON, "Metal", k=8)


def stone_bell(b): handle(b, .125, .16, .024, IRON, "Metal"); [b.tube([[s * .125, -.16, 0], [s * .12, -.24, 0]], .026, IRON, "Metal", k=8) for s in (-1, 1)]; b.ball([0, -.40, 0], .215, STONE, k=22, rough=.012, seed=4); b.lathe([(-.012, .0), (-.012, .13), (.0, .14), (.0, 0)], [0, -.615, 0], Y, STONE2, k=18)


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/people/later/lifts.glb"); g = Glb("Lifts")
    for name, f in (("GoldBar", gold_bar), ("StoneBar", stone_bar), ("GoldStatue", gold_statue), ("StoneBlock", stone_block), ("GoldChest", gold_chest), ("StoneBell", stone_bell)): b = Bench(); f(b); p = b.prims(); g.mesh(name, p); print(name, sum(len(q["tri"]) for q in p), "faces")
    g.save(out); print(os.path.getsize(out) // 1024, "KB")
