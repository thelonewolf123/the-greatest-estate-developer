"""Bangul, the rattlesnake of the novel: plump, a head as thick as her body, big round bright
eyes, and a golden bell tied with a ribbon at the tip of her tail. The book gives no colour:
the desert browns and dark diamonds are ours. She is modelled straight along -Z and her poses
lay her in coils. Built 3.4 m long; the game scales her to the book's 5 m."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beast_kit import *

LEN = 3.0; NB = 26; Y0 = .21                                                       # body length, spine bones, axis height
SEG = LEN / NB; ZS = [-SEG * i for i in range(NB)]                                  # joints: 0 is the back of the skull
RIG = Rig([("root", None, (0, Y0, 0))] + [(f"s{i}", "root" if i == 0 else f"s{i-1}", (0, Y0, -LEN + SEG * i)) for i in range(NB)] + [("head", f"s{NB-1}", (0, Y0, 0)), ("jaw", "head", (0, Y0 - .02, .07)), ("lid*", "head", (.134, Y0 + .108, .335)), ("tongue", "head", (0, Y0 - .012, .40)), ("tongue2", "tongue", (0, Y0 - .012, .56))])
EYE = V(.134, Y0 + .108, .335); ER = .072; EAX = norm(V(.80, .22, .52)); LIP0, LIP1 = .10, .60     # the lips part from LIP0 (corner) to the snout


def girth(z):
    t = np.clip(-z / LEN, 0, 1); return np.where(z > 0, .16, .150 + .068 * smooth(.02, .22, t)) * (1 - smooth(.50, 1., t) * .84) + .004


def body():
    b = Body(); A = lambda *a, **k: b.ell(*a, side=False, **k)
    for i in range(0, 60): z = -i * LEN / 59.; r = float(girth(np.array(z))); A("s", (0, Y0, z), (r * 1.04, r * .96, LEN / 59 * 1.9), k=.05)
    A("s", (0, Y0 + .02, .08), (.165, .135, .19), k=.10); A("s", (0, Y0 + .022, .29), (.175, .125, .21), k=.10); b.ell("s", (.095, Y0 + .01, .15), (.110, .095, .15), .08)
    A("s", (0, Y0 + .022, .46), (.125, .085, .155), k=.09); A("s", (0, Y0 + .034, .565), (.090, .046, .072), k=.05)            # the spade
    b.ell("s", (.092, Y0 + .142, .325), (.070, .036, .130), .06, (8, 12, -18)); b.ell("s", EYE + EAX * .004, ER * 1.16, .035); b.ell("s", EYE + EAX * .030, ER * 1.02, .012, op="cut")
    b.ell("s", (.052, Y0 + .052, .592), (.011, .008, .020), .010, (0, 40, 0), op="cut"); return b


# ------------------------------------------------------------------ surface: rings of spokes, split along the lips
NT = 26                                                                              # spokes over half the girth, top to belly
def shell_mesh(b):
    CAP = .50; fan = np.radians([.5, 9, 18, 28, 38, 49, 60, 71, 81]); zs = np.concatenate([CAP + .001 * np.arange(9, 0, -1), np.linspace(CAP, .10, 27), np.linspace(.07, -.6, 16), np.linspace(-.65, -LEN + .02, 60)]).astype(F); nz = len(zs); th = np.concatenate([np.linspace(0, np.pi / 2, NT // 2 + 1), np.linspace(np.pi / 2, np.pi, NT // 2 + 1)]).astype(F)
    tilt = np.concatenate([fan, np.full(nz - 9, np.pi / 2)]).astype(F)[:, None]; d = np.stack([np.sin(th) * np.sin(tilt), np.cos(th) * np.sin(tilt), 0 * th + np.where(tilt < 1.57, np.cos(tilt), 0)], -1).astype(F); d[:, 0, 0] = d[:, -1, 0] = 0      # the snout is a fan of rays from one point, the rest are plain rings
    Z = np.repeat(np.where(np.arange(nz) < 9, CAP, zs)[:, None], len(th), 1).astype(F); lo = np.zeros_like(Z); hi = np.full_like(Z, .45); axis = np.stack([0 * Z, np.full_like(Z, Y0), Z], -1)
    for _ in range(18): m = (lo + hi) / 2; ins = b(axis + d * m[..., None], False) < 0; lo = np.where(ins, m, lo); hi = np.where(ins, hi, m)
    r = (lo + hi) / 2; P = axis + d * r[..., None]; P[:, 0, 0] = P[:, -1, 0] = 0; nt = len(th); ix = np.arange(nz * nt).reshape(nz, nt); half = NT // 2; tri = []
    for j in range(nt - 1):
        if j == half: continue
        a, c, e, g = ix[:-1, j], ix[:-1, j + 1], ix[1:, j], ix[1:, j + 1]; tri += [np.stack([a, c, g], 1), np.stack([a, g, e], 1)]
    tri = np.concatenate(tri); return P.reshape(-1, 3), tri, Z.reshape(-1), np.repeat(np.arange(nt)[None], nz, 0).reshape(-1), zs, th, nz, nt


STRIPS = [(.66, .0), (.0, -1.25), (-1.25, -LEN - .01)]
def layout(zs, th):
    """Atlas: the head gets a broad band, the body follows in strips."""
    W = [.32, .36, .32]; x0 = np.cumsum([0] + W); out = []
    for i, (a, c) in enumerate(STRIPS): out.append((a, c, x0[i] + .006, W[i] - .012))
    return out


class Serpent(Skin):
    def __init__(self, size):
        b = self.body = body(); self.rig, self.size, self.e = RIG, size, .003; P, tri, Z, J, zs, th, nz, nt = shell_mesh(b); lay = layout(zs, th); half = NT // 2; ang = np.concatenate([np.linspace(0, .5, half + 1), np.linspace(.5, 1, half + 1)])
        # Give each strip its own points so its uv can stand alone.
        co, uv, tr, jj = [], [], [], []; cuts = [0]
        for a, c, x, w in lay: cuts.append(int(np.argmin(np.abs(zs - c))) if c > -LEN else nz - 1)
        for i, (a, c, x, w) in enumerate(lay):
            r0, r1 = cuts[i], cuts[i + 1]; k = np.arange(r0 * nt, (r1 + 1) * nt); base = sum(len(q) for q in co); co.append(P[k]); jj.append(J[k]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P.reshape(nz, nt, 3)[r0:r1 + 1, half], axis=0), axis=1))]); v = .008 + .984 * s / s[-1]
            uv.append(np.stack([np.tile(x + w * ang, r1 - r0 + 1), np.repeat(v, nt)], 1)); t = tri[(tri.min(1) >= k[0]) & (tri.max(1) <= k[-1])]; tr.append(t - k[0] + base)
        self.co = np.concatenate(co).astype(F); self.uvp = np.concatenate(uv).astype(F); self.tri = np.concatenate(tr); self.J = np.concatenate(jj); self.uvt = self.uvp[self.tri]
        z = self.co[:, 2]; self.n_co = b.grad(self.co, .008, False); mid = np.isin(self.J, (0, nt - 1)); self.n_co[mid, 0] = 0; self.n_co = norm(self.n_co); f = np.tile(V(0, 0, -1), (len(z), 1)); f = f - self.n_co * (f * self.n_co).sum(1, keepdims=True); self.lean = np.linalg.norm(f, axis=1); f[self.lean < .05] = (0, 1, 0); f = f - self.n_co * (f * self.n_co).sum(1, keepdims=True); self.flow = norm(f)
        W = np.zeros((len(z), len(RIG.names))); u = (z + LEN) / SEG - .5; i = np.floor(u).astype(int); g = smooth(0, 1, u - i)
        for k, w in ((i, 1 - g), (i + 1, g)): W[np.arange(len(z)), [RIG.ix[f"s{q}"] if 0 <= q < NB else RIG.ix["head"] if q >= NB else RIG.ix["s0"] for q in k]] += w
        low = (self.J > half); j = np.where(low, smooth(LIP0 - .10, LIP0 + .10, z), 0) * smooth(np.pi, 0, 0); W *= (1 - j)[:, None]; W[:, RIG.ix["jaw"]] += j; self.W = W; self.edge = mid; self._texels(); print("  serpent", len(self.co), "points", len(self.tri) * 2, "triangles")

    def mouth(self):
        """Pink lining: a roof that stays with the skull and a floor that goes with the jaw."""
        nt = NT + 2; h = NT // 2; pr = []
        ring = [(self.co[i], i) for i in np.nonzero((self.J == h) & (self.co[:, 2] > LIP0 - .04))[0]]; seen = {}; [seen.setdefault(round(float(p[2]), 4), p) for p, _ in ring]; L = np.array([seen[k] for k in sorted(seen)]); k = 7; a = np.linspace(1, 0, k); a[0] = .985
        for up in (1, -1):
            X = L[:, None, 0] * a[None]; dome = (1 - a[None] ** 2); dep = (.040 if up > 0 else .030) * smooth(LIP0 - .04, .22, L[:, 2])[:, None] * smooth(.60, .50, L[:, 2])[:, None]; Yy = Y0 + up * (.0015 + dep * dome); p = np.stack([X, Yy, np.repeat(L[:, 2:], k, 1)], -1); n = np.zeros_like(p); n[..., 1] = -up; n[..., 0] = -.5 * a
            i = np.arange((len(L) - 1) * k).reshape(-1, k)[:, :-1].reshape(-1); t = np.concatenate([np.stack([i, i + 1, i + k + 1], 1), np.stack([i, i + k + 1, i + k], 1)]); q = p.reshape(-1, 3); fn = np.cross(q[t[0, 1]] - q[t[0, 0]], q[t[0, 2]] - q[t[0, 0]]); t = t if fn[1] * -up > 0 else t[:, ::-1]
            W = np.zeros((len(q), len(RIG.names))); g = smooth(LIP0 - .10, LIP0 + .10, q[:, 2]) if up < 0 else np.zeros(len(q)); W[:, RIG.ix["jaw"]] = g; W[:, RIG.ix["head"]] = 1 - g; c = np.ones((len(q), 4), F); c[:, :3] = np.repeat(.22 + .60 * smooth(.12, .5, L[:, 2]), k)[:, None]; pr.append({"mat": "Mouth", "pos": q, "nrm": norm(n.reshape(-1, 3)), "uv": q[:, [0, 2]] * 6, "tan": np.tile(V(0, 0, 1, 1), (len(q), 1)), "tri": t, "W": W, "col": c})
        return [x for p in pr for x in (p, flip(p, RIG))]


def lattice(b, p):
    """Diamond scales in rows round the body: distance to the scale's edge, place along it, its own number."""
    z = p[:, 2]; r = girth(z); a = np.arctan2(np.abs(p[:, 0]), p[:, 1] - Y0) / np.pi                                         # 0 spine .. 1 belly
    n = 15.; s = -z / (.050 + .008 * smooth(0, .8, -z)) * mix(1., .8, smooth(-3.4, -5, z)); u = a * n; row = np.floor(s); best = np.full(len(p), 9.); num = np.zeros(len(p)); along = np.zeros(len(p))
    for dr in (-1, 0, 1, 2):
        R = row + dr; cu = np.round(u - .5 * (R % 2)) + .5 * (R % 2); du = np.abs(u - cu) * 1.9; ds = (s - R) / 1.55; d = np.where(ds > 0, np.sqrt(du ** 2 + (ds * 1.25) ** 2), np.sqrt(du ** 2 + (ds * .9) ** 2)) + .16 * (R - s)       # later rows lie under earlier ones
        m = d < best; best = np.where(m, d, best); num = np.where(m, np.sin(R * 12.9898 + cu * 78.233) * 43758.5453, num); along = np.where(m, ds, along)
    return a, best, num - np.floor(num), along


def relief(b, p, parts=False):
    z = p[:, 2]; a, e, num, al = lattice(b, p); head = smooth(-.10, .12, z); belly = smooth(.735, .765, a) * smooth(.12, -.05, z); sc = np.clip(1 - e, 0, 1) ** .45; keel = np.exp(-(np.abs((a * 15 + .5 * (np.floor(-z / .05) % 2)) % 1 - .5) / .09) ** 2) * 0
    lap = sc * (.0065 + .0050 * np.clip(al + .4, 0, 1)); su = -z / .072; f = su - np.floor(su); scute = .0075 * f - .012 * smooth(.90, 1., f)
    plate, plate2, pn = worley(p * V(1, 1, .8) + (p[:, :1] < 0) * V(0, 0, 0), 15, 21, .75); edge = np.clip((plate2 - plate) / .16, 0, 1); crown = smooth(Y0 + .02, Y0 + .07, p[:, 1]); hp = (.0045 * edge ** .5) * mix(.55, 1, crown)
    h = (lap * (1 - belly) + scute * belly) * (1 - head) + hp * head; h = h * smooth(-LEN + .02, -LEN + .5, z) + .0016 * (fbm(p, 38, 3) - .5)
    return (h, a, sc, num, al, belly, head, edge, f, pn) if parts else h


def paint(s):
    p = s.p; q = p.copy(); q[:, 0] = np.abs(q[:, 0]); x, y, z = q.T; h, a, sc, num, al, belly, head, edge, f, pn = relief(s.body, p, True); big = fbm(p, 2.2, 3); med = fbm(p, 9, 3, 1); fine = fbm(p, 45, 3, 2)
    slate, verd, deep, copper, gold, sand, cream = map(hexc, ("#8a6a42", "#a5824f", "#3d2718", "#9c6236", "#d9bf86", "#d3b88c", "#ead9b8"))
    # Saddles of deep slate along the back, copper flanks, sand underneath.
    wave = .5 + .5 * np.cos(z * 2 * np.pi / .46 + np.sin(z * 3.1) * .8 + (big - .5) * 3.4 + a * 5 + (fbm(p, 6, 2, 2) - .5) * 5); saddle = smooth(.34, .70, wave + (med - .5) * .5) * smooth(.52, .36, a + (med - .5) * .08); col = mix(verd, slate, smooth(.3, .7, big)[:, None]); col = mix(col, copper, (smooth(.42, .72, a + (med - .5) * .16) * .35)[:, None]); col = mix(col, deep, (saddle * .85)[:, None])
    rim = smooth(.42, .60, a) * 0 + smooth(.12, .0, np.abs(smooth(.34, .70, wave + (med - .5) * .5) - .5) * .4) * smooth(.50, .34, a); col = mix(col, gold, (rim * .85 * (1 - head))[:, None]); under = np.maximum(belly, smooth(.66, .80, a)); col = mix(col, mix(sand, cream, big[:, None]), under[:, None]); col = col * (.78 + .44 * num * (1 - belly) * (1 - head) + .20 * (belly + head * (1 - belly)))[:, None]
    fleck = (num > .90) * (1 - belly) * (1 - head) * smooth(.75, .55, a); col = mix(col, gold, (fleck * .75)[:, None]); ed = 1 - sc; col = mix(col, deep * .7, (smooth(.45, .95, ed) * (1 - belly) * (1 - head) * .80)[:, None]); col = mix(col, copper * 1.15, (smooth(.12, .45, al) * smooth(.75, .30, ed) * (1 - belly) * (1 - head) * .35)[:, None])
    # Head: copper spade and brow, a dark line through the eye, cream lips and throat.
    hc = mix(verd, slate, smooth(.3, .6, big)[:, None]); hc = mix(hc, copper, (smooth(.38, .58, z + (med - .5) * .10) * .85)[:, None]); hc = mix(hc, deep, (smooth(.055, .02, np.abs(y - (Y0 + .100 + (.335 - z) * .10))) * smooth(.52, .40, z) * smooth(.06, .11, x) * .70)[:, None]); lip = smooth(Y0 + .050, Y0 + .028, y + (med - .5) * .02); hc = mix(hc, mix(cream, sand, smooth(Y0 - .02, Y0 - .12, y)[:, None]), lip[:, None]); hc = hc * (.80 + .30 * pn)[:, None]; hc = mix(hc, hc * .42, (smooth(.55, .05, edge) * .75)[:, None])
    lips = smooth(.012, .002, np.abs(y - Y0)) * smooth(LIP0 - .01, LIP0 + .03, z); hc = mix(hc, hexc("#4a2a20"), (lips * .75)[:, None]); ey = np.linalg.norm(q - EYE, axis=1); hc = mix(hc, hexc("#150d0a"), smooth(ER * 1.24, ER * 1.08, ey)[:, None]); hc = mix(hc, gold, (smooth(ER * 1.62, ER * 1.5, ey) * smooth(ER * 1.24, ER * 1.34, ey) * .45)[:, None])
    pits = smooth(.017, .007, np.linalg.norm((q - V(.052, Y0 + .052, .592)) * V(1, 1, .7), axis=1)); hc = mix(hc, hexc("#120a08"), pits[:, None]); col = mix(col, hc, head[:, None])
    dust = smooth(.50, .80, fbm(p, 5, 4, 1)) * .35 + smooth(.55, .9, a) * .12; col = mix(col, hexc("#8d7a5e"), (dust * (1 - smooth(ER * 1.6, ER * 1.3, ey)))[:, None]); s.ao = ao_field(s.body, p, s.N, .14); col = col * (.88 + .24 * fine)[:, None] * mix(.55, 1.04, s.ao)[:, None]
    rough = .46 + .22 * dust + .10 * (1 - sc) * (1 - head) - .10 * fleck - .08 * under + .14 * (fine - .5); rough = mix(rough, .22, smooth(ER * 1.3, ER * 1.1, ey)); return col, np.concatenate([s.normals(lambda r: relief(s.body, r), .0022), rough[:, None]], 1)


# ------------------------------------------------------------------ motion: a path on the ground (and up), the spine laid along it
S = lambda u, k=1, o=0.: np.sin(2 * np.pi * (u * k + o))
def bump(u, a, b, soft=.3): w = (b - a) * soft; return smooth(a, a + w, u) * smooth(b, b - w, u)


def lay(curve, head_dir=(0, 0, 1), head_up=(0, 1, 0), roll=0):
    """curve(d) -> points d metres behind the skull. Bones are turned to follow it, tail first."""
    P = RIG.pose(); d = np.linspace(0, LEN * 1.02, 600); c = curve(d); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); at = lambda q: np.stack([np.interp(q, s, c[:, k]) for k in range(3)], -1)
    J = at(LEN - SEG * np.arange(NB + 1)); rad = girth(-(LEN - SEG * np.arange(NB + 1.))) + .004; low = smooth(.36, .20, J[:, 1]); J[:, 1] = J[:, 1] * (1 - low) + rad * low;      # a thin tail lies as low as a fat belly
    up = np.array([0, 1., 0]); Rs = []
    for i in range(NB):
        f = J[i + 1] - J[i]; f /= np.linalg.norm(f); u = up - f * (up @ f); u /= np.linalg.norm(u); up = u if i else u; w = np.cross(u, f); Rs.append(np.stack([w, u, f], 1)); up = .82 * u + .18 * np.array([0, 1., 0]) if abs(f[1]) < .8 else u
    P.t[0] = J[0] - (RIG.pos[RIG.ix["s0"]] - RIG.pos[0]) - RIG.pos[0]; prev = np.eye(3)
    for i, R in enumerate(Rs): P.L[RIG.ix[f"s{i}"]] = prev.T @ R; prev = R
    f = np.array(head_dir, float); f /= np.linalg.norm(f); u = np.array(head_up, float); u -= f * (u @ f); u /= np.linalg.norm(u); P.L[RIG.ix["head"]] = prev.T @ np.stack([np.cross(u, f), u, f], 1); return P


def spline(pts, n=500):
    from scipy.interpolate import CubicSpline
    pts = np.array(pts, float); t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1) ** .5)]); return CubicSpline(t, pts)(np.linspace(0, t[-1], n))
def blink(P, a):
    from scipy.spatial.transform import Rotation
    for q, m in (("lid_L", 1), ("lid_R", -1)): ax = norm(np.cross(EAX * V(m, 1, 1), V(0, 1, 0))); P.L[RIG.ix[q]] = Rotation.from_rotvec(ax * np.radians(160 * (1 - a))).as_matrix()
    return P
def tongue(P, o): P.scale("tongue", 1, 1, .02 + .98 * o); P.t[RIG.ix["tongue"]] = (0, 0, -.16 * (1 - o)); return P
def coil(top=.86, fwd=.30, sway=0., breath=0., turns=.80, tight=.86):
    """A loose coil on the ground; the front rises out of it in an S."""
    a = np.linspace(0, 2 * np.pi * turns, 26); r = (.62 - .16 * a / a[-1]) * tight; ring = np.stack([r * np.sin(a + .6), .20 + 0 * a + .0 * a, -.35 + r * np.cos(a + .6)], 1); g = np.linspace(0, 1, 26); ring[:, 1] = .20 + .20 * smooth(.84, 1, g) + breath * .006
    tail = np.stack([np.linspace(1.15, .75, 6), np.full(6, .06) + np.linspace(0, .10, 6), np.linspace(-.95, -.10, 6)], 1); e = ring[-1]; neck = [(e[0] * .55 - .10, .46 + breath * .01, -.40), (-.06 + sway * .3, .66, -.28), (sway * .7, top - .06, -.04 + fwd * .25), (sway, top, fwd)]
    P = np.concatenate([tail[:-1] * (1, 1, 1), ring[2:], neck]); return spline(P[::-1])
def along(c): s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); ex = norm(c[-1] - c[-2]); return lambda d: np.stack([np.interp(d, s, c[:, k]) for k in range(3)], -1) + np.maximum(0, d - s[-1])[:, None] * ex


def idle(u):
    b = S(u, 2); look = .5 * (bump(u, .22, .46) - bump(u, .56, .84)); sw = .10 * S(u) + .06 * look; P = lay(along(coil(.86 + .012 * b, .30, sw, b)), (look * .9 + .10 * S(u), -.10 + .05 * S(u, 2, .2), 1), (.16 * S(u, 1, .2) - .25 * bump(u, .56, .84), 1, 0)); blink(P, max(bump(u, .18, .20), bump(u, .49, .515), bump(u, .53, .555), bump(u, .90, .92))); P.rot("jaw", x=1.2 + b * .8)
    fl = max(bump(u, .10, .17), bump(u, .36, .44), bump(u, .70, .78)); tongue(P, fl); P.rot("tongue2", x=24 * S(u, 26) * fl); return P
def crawl(u, amp=.34, wave=1.55, lift=.16):
    ph = 2 * np.pi * u; c = lambda d: np.stack([amp * smooth(0, .9, d) * (1 - .25 * d / LEN) * np.sin(2 * np.pi * d / wave + ph) + .05 * np.sin(ph + .4) * smooth(.9, 0, d), .20 - .14 * smooth(1.8, 2.95, d) + lift * smooth(.75, 0, d), .15 - d * .86], 1); d = np.linspace(0, 5, 900); P = lay(along(c(d)), (.12 * np.sin(ph + .9), -.02, 1)); blink(P, 0); tongue(P, bump(u, .3, .6)); P.rot("tongue2", x=20 * S(u, 6)); return P
def chew(u, bites=4):
    """Bites a wall of rock in front, grinds, swallows: the lump travels down the neck."""
    k = (u * bites) % 1; op = bump(k, .02, .42, .5); lunge = smooth(.18, .40, k) * smooth(.95, .6, k); g = 5 * abs(S(k, 3)) * smooth(.45, .55, k) * smooth(1, .9, k); shake = .05 * S(k, 4) * smooth(.4, .5, k) * smooth(1, .8, k); P = lay(along(coil(.74 - .05 * lunge, .42 + .26 * lunge, .06 * S(u) + shake)), (shake * 3, -.12 - .12 * lunge + .20 * op, 1), (shake * 5, 1, 0)); P.rot("jaw", x=34 * op + g); P.rot("head", x=-13 * op); blink(P, .25 + .6 * bump(k, .30, .6)); tongue(P, 0)
    for i in range(6): w = np.exp(-((u * 9 - 1.5 - i) / .8) ** 2); n = f"s{NB-1-i}"; P.scale(n, 1 + .16 * w, 1 + .16 * w, 1); m = f"s{NB-i}" if i else "head"; P.scale(m, 1 / (1 + .16 * w), 1 / (1 + .16 * w), 1)
    return P
def sleep(u):
    b = S(u); c = coil(.42, .30, .02 * b, b, .8); a = np.linspace(0, 2 * np.pi * .92, 34); r = .60 - .040 * a; ring = np.stack([r * np.sin(a + .4), .20 + .11 * smooth(.62, 1, np.linspace(0, 1, 34)) * 1.9, r * np.cos(a + .4) - .10], 1); tail = np.array([(1.3, .06, -.55), (1.05, .08, .2)]); c = spline(np.concatenate([tail, ring[2:], [(-.10, .46 + .008 * b, .30), (.02, .43 + .010 * b, .42)]])[::-1]); P = lay(along(c), (.35, -.16, 1), (.10, 1, 0)); blink(P, 1); tongue(P, 0); P.rot("jaw", x=.8 + .8 * b)
    for i in range(4, NB - 1, 3): P.scale(f"s{i}", 1 + .03 * b, 1 + .03 * b, 1); P.scale(f"s{i+1}", 1 / (1 + .03 * b), 1 / (1 + .03 * b), 1)
    return P
def happy(u):
    k = S(u, 2); P = lay(along(coil(.92 + .08 * abs(S(u, 2)), .26, .24 * S(u), 0)), (.55 * S(u, 1, .10), .10 + .06 * k, 1), (.45 * S(u, 1, .1), 1, 0)); blink(P, .35 + .6 * bump(u, .25, .75)); P.rot("jaw", x=9 + 4 * k); tongue(P, bump(u, .55, .95)); P.rot("tongue2", x=26 * S(u, 14)); return P


def extras(uv_lid):
    N = RIG.names; eye = ball(EYE, ER, EAX, N, "head", "Eye", 22, 14); lid = ball(EYE, ER * 1.06, EAX, N, "lid_L", "Hide", 16, 7, np.radians(76)); lid["uv"][:] = uv_lid; lid["col"][:] = V(.9, 0, 0, .5); t = np.linspace(0, 1, 6); w = lambda a: np.array([[1 - g if n == "tongue" else g if n == "tongue2" else 0 for n in N] for g in a])
    T = [tube(np.stack([0 * t, Y0 - .010 + 0 * t, .40 + .20 * t], 1), np.full(6, .0115), N, w(smooth(.6, 1, t)), "Tongue", 6, 1.7)]; T += [tube(np.stack([s * .035 * t ** 1.3, Y0 - .010 + .012 * t, .598 + .11 * t], 1), .008 * (1 - t * .85), N, w(np.ones(6)), "Tongue", 5) for s in (-1, 1)]; z0 = -LEN + .03; bell = ball(V(0, Y0, z0 - .075), .082, V(0, 0, 1), N, "s0", "Bell", 20, 14, squash=(1, 1, 1.02)); a = np.linspace(0, 2 * np.pi, 25); ring = lambda r, z, w: tube(np.stack([r * np.cos(a), Y0 + r * np.sin(a), 0 * a + z], 1), np.full(25, w), N, "s0", "Bell", 6)
    slot = tube(np.stack([np.linspace(-.060, .060, 9), Y0 + 0 * np.linspace(0, 1, 9), z0 - .075 - .001 - np.sqrt(np.maximum(0, .0835 ** 2 - np.linspace(-.060, .060, 9) ** 2))], 1), np.full(9, .0075), N, "s0", "Tongue", 6)
    rib = [ring(.045, z0 + .015, .012)]; rib[0]["mat"] = "Ribbon"; g = np.linspace(0, 1, 15)
    for sg in (1, -1): loop = np.stack([sg * .115 * np.sin(np.pi * g), Y0 + .050 + .055 * np.sin(2 * np.pi * g) * .8 + .02 * np.sin(np.pi * g), z0 + .015 + 0 * g], 1); rib.append(tube(loop, np.full(15, .019), N, "s0", "Ribbon", 6, .28)); t2 = np.linspace(0, 1, 8); rib.append(tube(np.stack([sg * (.015 + .075 * t2), Y0 + .045 - .13 * t2 ** 1.3, z0 + .02 + .02 * np.sin(t2 * 4)], 1), np.full(8, .020), N, "s0", "Ribbon", 6, .25))
    rib.append(ball(V(0, Y0 + .055, z0 + .015), .024, V(0, 0, 1), N, "s0", "Ribbon", 10, 8)); return [join(eye, flip(eye, RIG)), join(lid, flip(lid, RIG)), join(*T, slot), join(bell, ring(.083, z0 - .075, .0065)), join(*rib)]


def build(size=1024):
    s = Serpent(size); col, rel = paint(s); save_webp("ore_serpent.webp", s.image(col), 84); save_webp("ore_serpent_n.webp", s.image(rel), 80); i = np.argmin(np.linalg.norm(s.co - EYE - V(.0, .01, -ER * 2.3), axis=1)); A = ao_field(s.body, s.co, s.n_co, .14); c = np.stack([A, 0 * A, 0 * A, fbm(s.co, 1.7, 3)], 1)
    p = {"mat": "Hide", "pos": s.co, "nrm": s.n_co, "uv": s.uvp, "tan": np.concatenate([s.flow, np.ones((len(s.co), 1), F)], 1), "tri": s.tri, "W": s.W, "col": c}; w = Writer("OreSerpent"); w.rig(RIG); eye, lid, tg, bell, rib = extras(s.uvp[i]); w.mesh("Body", [join(p, flip(p, RIG), lid), join(s.mouth()), eye, tg, bell, rib])
    w.clips([(n, sec, fn, 15) for n, sec, fn in (("Idle", 6., idle), ("Walk", 1.6, crawl), ("Dig", 3.6, chew), ("Sleep", 5., sleep), ("Happy", 1.8, happy))])
    w.save(OUT + "ore_serpent.glb"); print("ore_serpent.glb", os.path.getsize(OUT + "ore_serpent.glb") // 1024, "KB")


if __name__ == "__main__": build(512 if "quick" in sys.argv else 1024)
