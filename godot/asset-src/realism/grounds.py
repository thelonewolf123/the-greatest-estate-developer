"""Town walls, gates, the mine's tunnel and the streets.

    /opt/bpyenv/bin/python asset-src/realism/grounds.py [walls|gate|adit|streets|shade ...]"""
import json, math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landmarks import *
from estate_kit import write_raw, lib, RAW
import ctypes
ROOT = os.path.dirname(os.path.dirname(HERE_ := os.path.dirname(os.path.abspath(__file__))))
META = json.load(open(ROOT + "/data/world/meta.json"))


def face(m, a, b, y0, y1, n, skin="rubble", rough=.05, step=.55, batter=0.0, tint=None, seed=0, dirt=.6, ends=0.0):
    """An uneven stone wall face from a to b (x,z), y0..y1, looking towards n (x,z). ends fades the bumps out at both ends."""
    a, b, n = np.asarray(a, float), np.asarray(b, float), np.asarray(n, float); L = np.linalg.norm(b - a); u = np.linspace(0, 1, max(1, round(L / step)) + 1); y = np.linspace(y0, y1, max(1, round((y1 - y0) / step)) + 1)
    if step > 20: u, y = np.array([0, 1.0]), np.array([y0, y1])
    U, Y = np.meshgrid(u, y, indexing="ij"); P2 = a + (b - a) * U[..., None]; q = np.stack([P2[..., 0].ravel(), Y.ravel(), P2[..., 1].ravel()], 1)
    D = (noise3(q, .9, 51 + seed) * .6 + noise3(q, 2.7, 53 + seed) * .4).reshape(U.shape) * rough
    if ends: D = D * np.clip(np.minimum(U, 1 - U) * L / .8, 0, 1)
    D = D + batter * np.clip(1 - (Y - y0) / 1.8, 0, 1) ** 2; Q = np.stack([P2[..., 0] + n[0] * D, Y, P2[..., 1] + n[1] * D], 2); g = np.clip(1 - (Y - y0) / 1.6, 0, 1) * dirt + .15
    k = float(a @ np.array([-n[1], n[0]])); UV = np.stack([U * L * (1 if True else -1) + k, -Y], 2); f = np.cross(np.array([b[0] - a[0], 0, b[1] - a[1]]), UP) @ np.array([n[0], 0, n[1]]) < 0
    m.grid(Q, UV, skin, tn(1.0) if tint is None else tint, True, g, flip=f)


def wall_module(k, fine=True):
    """Six metres of town wall; the outside looks along +Z."""
    m = Mesh(200 + k); st = .55 if fine else 99
    for z, n in ((.9, 1), (-.9, -1)): face(m, (-3, z), (3, z), -.6, 5.35, (0, n), "rubble", .055 if fine else 0, st, .16, None, k * 7, .75, 1)
    for i in range(6 if fine else 1):
        w = 1.0 if fine else 6
        for z in (.98, -.98): m.box((-3 + w * (i + .5), 5.42, z), (w - .015 * fine, .20, .30), "cut", vary(m, 1.0), None, .03, "x", .008, 1, .5) if fine else m.slab((0, 5.42, z), (6, .2, .3), "cut", tn(.95), None, "x", .4)
    m.flat([(-3, 5.5, -.95), (3, 5.5, -.95), (3, 5.5, .95), (-3, 5.5, .95)], (0, 1, 0), "flags", tn(.95), grime=.5)
    for i in range(3):                                          # merlons over the outer half
        x = -2 + 2 * i; hh = 1.05 - (.35 if (k == 1 and i == 1) else 0)
        if fine: m.box((x, 5.5 + hh / 2, .66), (1.22, hh, .52), "rubble", tn(1.0), None, .05, "x", .025, 2, .5); m.box((x, 5.5 + hh + .06, .66), (1.34, .14, .66), "cut", vary(m, 1.0), None, .04, "x", .012, 1, .6)
        else: m.slab((x, 5.5 + hh / 2, .66), (1.22, hh, .52), "rubble", tn(1.0), None, "x", .4, open=("-y",))
    m.box((0, 5.72, .66), (6, .44, .40), "rubble", tn(1.0), None, .03, "x", .01, 3, .5) if fine else None
    if fine and k == 0: m.slab((0, 3.4, .955), (.13, 1.3, .03), "smooth", dye("#0c0a08"), open=("-z",)); m.box((0, 2.66, .96), (.55, .16, .12), "cut", vary(m, 1.1), None, .02, "x", .005, 1, .3); m.box((0, 4.13, .96), (.55, .18, .12), "cut", vary(m, 1.1), None, .02, "x", .005, 1, .3)
    if fine and k == 2:                                          # an old repair, and a buttress on the town's side
        m.box((.6, 1.7, -1.18), (.95, 4.4, .62), "rubble", tn(1.05), None, .06, "y", .03, 6, .7); m.box((.6, 4.0, -1.14), (1.08, .22, .74), "cut", vary(m, .95), rot_x(.35), .03, "x", .01, 1, .6)
    return m


def gate(fine=True):
    m = Mesh(301); st = .6 if fine else 99
    s = Hall("tower", 5.6, 6, 7, 1, fine, roof="slate", chimney=None, beam_v=.6, shutters=False); s.m = m; s.stone_skin = "ashlar"; s.shade_hole = []; s.jetty_top = 0
    for e in (-1, 1):
        cx = e * 7; x0, x1, z0, z1 = cx - 2.8, cx + 2.8, -3.0, 3.0
        for a, b, n in (((x0, z1), (x1, z1), (0, 1)), ((x0, z0), (x1, z0), (0, -1)), ((x0, z0), (x0, z1), (-1, 0)), ((x1, z0), (x1, z1), (1, 0))):
            face(m, a, b, -.6, 9.2, n, "ashlar" if abs(n[1]) else "rubble", .035 if fine else 0, st, .16, None, 3 + e, .7)
            if fine:
                for q in (a, b):                                 # long and short corner stones
                    for i in range(20): w = .72 if i % 2 else .42; c = np.array(q) + (np.array(b) - a) / np.linalg.norm(np.array(b) - a) * (w / 2 - .05) * (1 if q == a else -1) + np.array(n) * .05; m.box((c[0], .24 + i * .47, c[1]), (w if n[1] else .16, .45, .16 if n[1] else w), "cut", vary(m, 1.05, .2), None, .03, None, .01, 1, .25)
            for y in (4.35, 8.85):
                L = np.linalg.norm(np.array(b) - a); c = (np.array(a) + b) / 2 + np.array(n) * .10; m.box((c[0], y, c[1]), (L + .3 if n[1] else .30, .24, .30 if n[1] else L + .3), "cut", tn(1.05), None, .04, None, .01, 5, .3) if fine else m.slab((c[0], y, c[1]), (L + .3 if n[1] else .3, .24, .3 if n[1] else L + .3), "cut", tn(1.0))
        # loops and a banner either way
        for q in (-1, 1):
            for dx in (-1.6, 1.6): m.slab((cx + dx, 6.2, q * 3.045), (.15, 1.25, .03), "smooth", dye("#0c0a08"), open=("-z" if q > 0 else "+z",)); m.box((cx + dx, 5.5, q * 3.05), (.5, .14, .12), "cut", vary(m, 1.1), None, .02, "x", .004, 1, .3) if fine else None
            if fine: m.add(P.banner(20 + e + q, 1.5, 4.2, BLUE, "diamond"), (cx, 7.9, q * 3.24), rot_y(0 if q > 0 else pi))
            else: m.slab((cx, 5.9, q * 3.14), (1.5, 3.9, .04), "linen", dye(BLUE, "linen"))
        # timber gallery and a steep slate roof
        with m.push((cx, 0, 0)):
            for f in FACES:
                L = s.half(f) + .45; n = FACES[f][1]
                if fine:
                    for i in range(8): a = -L + 2 * L * i / 7; m.box(s.pt(f, a, 9.12, .36), (.17, .24, .70), "oak", vary(m, .55), s.rot(f), .02, "z", .008, 1, .2)
                s.sheet(f, -L, L, 9.2, 10.7, .55, (), "boards", tn(.8), 0, .012, .8, .1, .3)
                for a in (-L, L, -L / 3, L / 3): s.tim(s.pt(f, a, 9.2, .60), s.pt(f, a, 10.7, .60), .15, .10, n)
                s.tim(s.pt(f, -L, 9.28, .61), s.pt(f, L, 9.28, .61), .18, .12, n)
                for a in (-L * .66, 0, L * .66): m.slab(s.pt(f, a, 10.15, .57), (.62, .42, .03), "smooth", dye("#0d0b09"), s.rot(f), open=("-z",))
            s.hipped(10.6, 4.6, .85)
    # the wall over the road, on a low stone arch
    for q in (-1, 1): face(m, (-4.25, q * 1.86), (4.25, q * 1.86), 5.55, 8.0, (0, q), "ashlar", .03 if fine else 0, st, 0, None, 9, .2)
    k = 15 if fine else 7; ang = np.linspace(pi, 0, k); r = 4.2; cy = 3.3; pt = [(math.cos(a) * r, cy + math.sin(a) * 2.35) for a in ang]
    for q in (-1, 1):
        for i in range(k - 1): m.flat([(pt[i][0], pt[i][1], q * 1.80), (pt[i + 1][0], pt[i + 1][1], q * 1.80), (pt[i + 1][0], 5.62, q * 1.80), (pt[i][0], 5.62, q * 1.80)], (0, 0, q), "ashlar", tn(1.0), grime=.2)
        if fine:
            for i in range(k - 1): a = (ang[i] + ang[i + 1]) / 2; c = np.array([math.cos(a) * (r + .16), cy + math.sin(a) * (2.35 + .16), q * 1.84]); t = np.array([pt[i + 1][0] - pt[i][0], pt[i + 1][1] - pt[i][1]]); m.box(c, (np.linalg.norm(t) - .02, .46, .26), "cut", vary(m, 1.1, .2), rot_z(math.atan2(t[1], t[0])), .03, "x", .008, 1, .2)
    for i in range(k - 1): m.flat([(pt[i][0], pt[i][1], -1.8), (pt[i + 1][0], pt[i + 1][1], -1.8), (pt[i + 1][0], pt[i + 1][1], 1.8), (pt[i][0], pt[i][1], 1.8)], (-(pt[i][0]), -1.2, 0), "rubble", tn(.95), grime=.2)
    m.box((0, 8.08, 0), (9.2, .22, 4.1), "flags", tn(1.0), None, .03, "x", .01, 6, .4) if fine else m.slab((0, 8.08, 0), (9.2, .22, 4.1), "flags", tn(1.0))
    for q in (-1, 1):
        for i in range(4): m.box((-3.3 + 2.2 * i, 8.7, q * 1.7), (1.25, 1.05, .5), "rubble", tn(1.0), None, .04, "x", .02, 1, .4) if fine else m.slab((-3.3 + 2.2 * i, 8.7, q * 1.7), (1.25, 1.05, .5), "rubble", tn(1.0))
    if fine:
        for i in range(13): x = -3.9 + .65 * i; t = cy + math.sqrt(max(0, 1 - (x / r) ** 2)) * 2.35; m.tube([(x, t + .2, 1.45), (x, 4.75, 1.45), (x, 4.55, 1.45)], [.045, .045, .004], 5, "iron", vary(m, .7), caps=False) if t > 4.8 else None
        for y in (4.95, 5.3): m.slab((0, y, 1.45), (2 * r * math.sqrt(max(0, 1 - ((y - cy) / 2.35) ** 2)), .07, .05), "iron", vary(m, .7))
        # the leaves stand open along the passage
        for e in (-1, 1):
            for i in range(7): m.bar((e * 4.08, 1.98, -1.3 + .56 * i - .4), (.10, 3.9, .54), "oak", vary(m, .6), None, .012, "y", .006, 4, .25)
            for y in (.7, 2.0, 3.3): m.slab((e * 3.995, y, 0), (.03, .16, 3.9), "iron", vary(m, .6)); [m.lathe([(.05, 0), (.045, .03), (.0, .05)], 6, "iron", vary(m, .7), (e * 3.98, y, z), rot_z(e * pi / 2)) for z in np.linspace(-1.7, 1.7, 8)]
            for q in (-1, 1): lantern_arm_(m, e * 4.75, 3.0, q * 3.02, q)
    s.shade = Mesh(1); return m

def lantern_arm_(m, x, y, z, q):
    with m.push((x, y, z), 0 if q > 0 else pi): m.tube([(0, .42, .02), (0, .50, .30), (0, .42, .46)], .014, 5, "iron", vary(m, .7)); m.slab((0, .3, .03), (.06, .4, .025), "iron", vary(m, .7)); m.add(P.lantern(3, True, power=0.0), (0, .06, .46))


# --- the mine --------------------------------------------------------------------------------------------
def adit(k):
    """Eight metres of tunnel along X. Neighbours always meet, because the rock is calm at both ends."""
    m = Mesh(400 + k); L = 8.0; nu, nv = 21, 27; u = np.linspace(-L / 2, L / 2, nu); a = np.linspace(-.12, pi + .12, nv)
    U, A = np.meshgrid(u, a, indexing="ij"); near = np.clip((L / 2 - np.abs(U)) / 1.4, 0, 1); c, s_ = np.cos(A), np.sin(A); rz, ry = 4.95, 6.25; e = .62
    Z = np.sign(c) * np.abs(c) ** e * rz; Y = np.sign(s_) * np.abs(s_) ** e * ry; q = np.stack([U.ravel(), Y.ravel(), Z.ravel()], 1); ring = np.stack([0 * U.ravel(), Y.ravel(), Z.ravel()], 1)
    D = (np.abs(noise3(q, .55, 61 + k)) * 1.0 + noise3(q, 1.6, 63 + k) * .3).reshape(U.shape) * near + (np.abs(noise3(ring, .55, 60)) + noise3(ring, 1.6, 62) * .3).reshape(U.shape) * (1 - near)
    out = np.stack([0 * U, s_, c], 2); Q = np.stack([U, Y, Z], 2) + out * (.62 - D * .75)[..., None]; coal = np.clip(noise3(np.stack([U.ravel() * .25, Y.ravel(), Z.ravel() * .2], 1), .9, 71).reshape(U.shape) * 3 - .4, 0, 1); T = tn(.72) * (1 - coal[..., None]) + np.array(tn(.12)) * coal[..., None]
    run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(Z[0]), np.diff(Y[0])))]); m.grid(Q, np.stack([U, np.repeat(run[None], nu, 0)], 2), "rock", T, True, .0, flip=False)
    n = m.n[-1]; 
    if (m.p[-1] * n)[:, 1:].sum(1).mean() > 0: m.n[-1] = -n; [arr.__setitem__(-1, arr[-1].reshape(-1, 3, arr[-1].shape[1] if arr[-1].ndim > 1 else 1)[:, ::-1].reshape(arr[-1].shape)) for arr in (m.p, m.n, m.uv, m.c, m.k)]
    U2, W = np.meshgrid(np.linspace(-L / 2, L / 2, 17), np.linspace(-5.4, 5.4, 15), indexing="ij"); nn = np.clip((L / 2 - np.abs(U2)) / 1.0, 0, 1); H = .02 + .10 * np.clip(np.abs(W) / 5 - .35, 0, 1) + nn * .05 * noise3(np.stack([U2.ravel(), 0 * W.ravel(), W.ravel()], 1), 1.1, 81 + k).reshape(U2.shape) * np.clip(np.abs(W) / 2 - .4, .1, 1); m.grid(np.stack([U2, H, W], 2), np.stack([U2, W], 2), "gravel", tn(.55), True, .2, flip=True)
    for x in (-L / 2, 0):                                         # timber sets
        for e in (-1, 1): m.beam((x + .02, -.1, e * 4.45), (x, 5.5, e * 4.15), .34, .34, tint=vary(m, .6), rough=.03, step=.7, bevel=.05, grime=.2); m.beam((x, 4.7, e * 4.2), (x, 5.45, e * 3.2), .22, .22, tint=vary(m, .55), rough=.02)
        m.beam((x, 5.62, -4.5), (x, 5.62, 4.5), .36, .38, tint=vary(m, .55), rough=.035, step=.8, bevel=.05)
    for i in range(7): z = -3.6 + 1.2 * i; m.bar((0, 5.86, z + m.rng.uniform(-.1, .1)), (L, .06, .30), "boards", vary(m, .6), rot_y(m.rng.uniform(-.01, .01)), .01, "x", .01, 3)
    for i in range(8): m.bar((-L / 2 + .5 + i, .05, 0), (.24, .11, 2.9 + m.rng.uniform(-.2, .2)), "oak", vary(m, .5), rot_y(m.rng.uniform(-.04, .04)), .02, "z", .01, 2, .4)
    for e in (-1, 1): m.bar((0, .14, e * 1.0), (L, .09, .06), "iron", tn(.9), None, .01, "x")
    lamp = P.lantern(k, True, power=.35); m.add(lamp, (.0, 3.55, 3.72)); m.tube([(0, 3.9, 3.72), (0, 4.35, 3.95)], .01, 4, "iron", tn(.7), caps=False)
    for i in range(14): e = 1 if i % 2 else -1; r = m.rng.uniform(.15, .5); m.stone((m.rng.uniform(-3.4, 3.4), r * .25, e * m.rng.uniform(3.7, 4.5)), (r * 1.4, r, r), "rock", tn(m.rng.uniform(.15, .8)), rot_y(m.rng.uniform(0, 6)), 3, .2, .4)
    if k == 1: m.add(P.barrel(3), (2.2, .02, -3.9)); m.add(P.crate(2), (3.1, .02, -3.95), rot_y(.2)); m.add(P.pick(1), (1.4, .02, -4.1), rot_x(-.2))
    if k == 2: m.add(P.wheelbarrow(1), (1.8, .02, 3.2), rot_y(1.2)); m.add(P.shovel(1), (-2.2, .02, 4.0), rot_x(.15)); m.add(P.timber_pile(1), (-1.2, .02, -3.6), rot_y(pi / 2 * 0))
    return m

def mound(m, x0, x1, seed, cap0=False, cap1=False):
    """The hill over the tunnel, seen from outside."""
    nu, nv = max(3, round((x1 - x0) / 2.2)), 17; u = np.linspace(x0, x1, nu); a = np.linspace(0, pi, nv); U, A = np.meshgrid(u, a, indexing="ij"); q = np.stack([U.ravel(), A.ravel() * 9, 0 * U.ravel()], 1); D = noise3(q, .13, seed).reshape(U.shape) * 2.2 + noise3(q, .4, seed + 1).reshape(U.shape) * .9
    R = 11.5 + D; Q = np.stack([U, np.sin(A) * R * .92 - 1.2, np.cos(A) * R], 2); up = np.sin(A); m.grid(Q, np.stack([U, A * 11], 2), "rock", tn(.9), True, .3 * up, flip=False)


# --- streets ---------------------------------------------------------------------------------------------
def load_raw(name):
    d = open(f"{RAW}/{name}.raw", "rb").read(); n = struct.unpack("<I", d[:4])[0]; h = json.loads(d[4:4 + n]); v = h["verts"]; at = 4 + n; p = np.frombuffer(d, "<f4", v * 3, at).reshape(-1, 3); at += v * 40; i = np.frombuffer(d, "<i4", h["index"], at); return p[i].reshape(-1, 3, 3)

PLOT = {12: ("a", 8.5), 10: ("b", 9.4), 11: ("c", 8.95)}
def mesh_of(b, part):
    kind, x, z, w, d = b[:5]; q = f"{kind}_{int(w)}x{int(d)}"
    if os.path.exists(f"{RAW}/{q}_{part}.raw"): return load_raw(f"{q}_{part}"), 1.0
    f, ww = PLOT[int(d)]; seed = abs(int(x * 13 + z * 31)); st = "low" if kind == "home" and seed % 4 == 0 else "stone"; return load_raw(f"{st}_{f}_{part}"), w / ww

def town_tris(near=None):
    """Every building's shadow mesh in town coordinates (ground at y=0)."""
    out = []
    for b in META["buildings"]:
        if near and (abs(b[1] - near[0]) > near[2] or abs(b[2] - near[1]) > near[2]): continue
        t, k = mesh_of(b, "shade"); a = (b[5] if len(b) > 5 else 0) * pi / 2; out.append((t * [k, 1, 1]).reshape(-1, 3) @ rot_y(a).T + [b[1], 0, b[2]])
    for r in META["ramparts"]: m = Mesh(1); m.slab((r[0], 2.7, r[1]), (r[2], 5.4, r[3])); out.append(m.arrays()[0])
    return np.concatenate(out).reshape(-1, 9).astype(np.float32)

def sky_at(pts, tri, rays=120, reach=26.0):
    q = Mesh(1); q.slab((0, -.06, 0), (900, .1, 900)); tri = np.vstack([tri, q.arrays()[0].reshape(-1, 9)]).astype(np.float32)
    n = np.tile(np.array([[0, 1, 0]], np.float32), (len(pts), 1)); res = np.zeros((len(pts), 3), np.float32); F = ctypes.POINTER(ctypes.c_float); f = lambda a: np.ascontiguousarray(a, np.float32).ctypes.data_as(F); e = np.zeros((len(tri), 2), np.float32); al = np.full(len(tri), .3, np.float32); L = np.zeros((1, 4), np.float32); p = np.asarray(pts, np.float32).copy()
    lib().bake(f(tri), len(tri), f(e), f(al), f(p), f(n), len(p), f(L), 0, rays, 1, ctypes.c_float(reach), res.ctypes.data_as(F)); return res[:, 0]

def shade_map():
    """How much sky the flat ground of the town sees, as a picture the ground, grass and streets share."""
    from PIL import Image
    x0, z0, S = -112.0, -148.0, 256.0; N = 640; g = (np.arange(N) + .5) / N * S; X, Z = np.meshgrid(x0 + g, z0 + g); a = sky_at(np.stack([X.ravel(), 0 * X.ravel() + .03, Z.ravel()], 1), town_tris((-10, -20, 170)), 110).reshape(N, N)
    from scipy.ndimage import gaussian_filter
    a = gaussian_filter(a, .6); Image.fromarray(np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)).save(ROOT + "/assets/textures/estate/town_sky.png"); print("town_sky", a.min(), a.mean())

def streets():
    """One sheet over all paved ground, cut into 16 m pieces. COLOR: r edge (0 rim .. 1 inside), g wheel ruts, b crown."""
    step = .4; rects = META["streets"]; cells = {}
    for i, (cx, cz, w, d) in enumerate(rects):
        for ix in range(math.floor((cx - w / 2) / step), math.ceil((cx + w / 2) / step)):
            for iz in range(math.floor((cz - d / 2) / step), math.ceil((cz + d / 2) / step)): cells.setdefault((ix, iz), i)
    def edge(x, z):                                               # metres inside the paving
        best = np.full(x.shape, -9.0)
        for cx, cz, w, d in rects: best = np.maximum(best, np.minimum(w / 2 - np.abs(x - cx), d / 2 - np.abs(z - cz)))
        return best
    group = {}
    for (ix, iz), i in cells.items(): group.setdefault((0 if i < 2 else 1, math.floor(ix * step / 16), math.floor(iz * step / 16)), []).append((ix, iz, i))
    n = 0
    for (g, a, b), cs in sorted(group.items()):
        idx = {}; tri = []
        for ix, iz, i in cs:
            q = [idx.setdefault((ix + dx, iz + dz), len(idx)) for dx, dz in ((0, 0), (1, 0), (1, 1), (0, 1))]; tri += [[q[0], q[2], q[1]], [q[0], q[3], q[2]]]
        V = np.array(list(idx)) * step; x, z = V[:, 0], V[:, 1]; e = edge(x, z); base = 9.0 if x.mean() < -200 else 6.0
        q = np.stack([x, 0 * x, z], 1); wob = noise3(q, .06, 5) * .7; rut = np.zeros(len(x)); crown = np.zeros(len(x))
        for i, (cx, cz, w, d) in enumerate(rects):
            along_z = d > w; c = (x - cx) if along_z else (z - cz); half = (w if along_z else d) / 2; inn = (np.abs(x - cx) <= w / 2 + .3) & (np.abs(z - cz) <= d / 2 + .3)
            if min(w, d) > 13: continue
            for t in (-1.55, -.15, 1.35): rut = np.maximum(rut, np.where(inn, np.exp(-((c + wob - t) / .17) ** 2), 0))
            crown = np.maximum(crown, np.where(inn, np.clip(1 - (c / half) ** 2, 0, 1), 0))
        soft = np.clip(e / .9, 0, 1); y = .012 + .055 * soft * (.55 + .45 * crown) + .018 * noise3(q, .5, 9) * soft - .035 * rut * soft + .012 * noise3(q, 1.9, 11) * soft
        P_ = np.stack([x, y, z], 1); T = np.array(tri); fn = np.cross(P_[T[:, 1]] - P_[T[:, 0]], P_[T[:, 2]] - P_[T[:, 0]]); N = np.zeros_like(P_)
        if fn[:, 1].mean() < 0: T = T[:, ::-1]; fn = -fn
        for j in range(3): np.add.at(N, T[:, j], fn)
        N /= np.linalg.norm(N, axis=1, keepdims=True); t = T.reshape(-1); c = np.stack([np.clip(e / 1.6 * .5 + .1, 0, 1), rut, crown, 0 * e], 1)
        P_[:, 1] += base; write_raw(f"street_{n}", P_[t], N[t], np.stack([x, z], 1)[t] / 3.0, c[t], np.zeros(len(t)), np.ones((len(t), 3)) * [1, 0, 0], False, {"group": g}); n += 1
    print("streets", n)


if __name__ == "__main__":
    want = sys.argv[1:] or ["walls", "gate", "adit", "door", "streets", "shade"]
    if "door" in want: m = Mesh(1); m.flat([(-1.22, 0, 0), (1.22, 0, 0), (1.22, 2.85, 0), (-1.22, 2.85, 0)], (0, 0, 1), "smooth", (.06, .055, .05)); m.save("dark_door", light=False, lod=False)
    if "walls" in want:
        for k in range(3):
            w = wall_module(k); side = Mesh(1); [side.slab((q * 6, 2.7, 0), (6, 5.4, 1.7)) for q in (-1, 1)]
            print("wall", k, w.save(f"wall_{k}", ground=0, around=side), wall_module(k, False).save(f"wall_{k}_far", rays=40, ground=0, around=side, lod=False))
    if "gate" in want: print("gate", gate().save("gate_out", ground=0), gate(False).save("gate_far", rays=40, ground=0, lod=False))
    if "adit" in want:
        for k in range(3):
            m = adit(k); both = Mesh(1)
            for q in (-1, 1): a = adit((k + 1) % 3); a.lamps = []; both.add(a, (q * 8, 0, 0))
            m.lamps += [[q * 8, 3.7, 3.72, .35] for q in (-1, 1)]; mound(m, -4, 4, 90); print("adit", k, m.save(f"adit_{k}", rays=64, ground=None, around=both, fill=.003))
        m = Mesh(9); U, V = np.meshgrid(np.linspace(-5.4, 5.4, 15), np.linspace(-.3, 7, 11), indexing="ij"); D = np.abs(noise3(np.stack([U.ravel(), V.ravel(), 0 * U.ravel()], 1), .5, 4)).reshape(U.shape) * 1.6 + noise3(np.stack([U.ravel(), V.ravel(), 0 * U.ravel()], 1), 1.6, 6).reshape(U.shape) * .3; m.grid(np.stack([-D, V, U], 2), np.stack([U, V], 2), "rock", tn(.35), True, 0, flip=False); m.save("adit_end", light=False)
        m = Mesh(10)                                                    # rocks heaped round the way in
        rg = np.random.default_rng(4)
        for i in range(70):
            a = rg.uniform(-.1, pi + .1); r = rg.uniform(6.6, 11.5); s_ = rg.uniform(1.2, 3.4); m.stone((rg.uniform(-1.2, 2.2) - (r - 6.6) * .1, max(math.sin(a) * r * .95 - .4, -.2), math.cos(a) * r), (s_, s_ * .8, s_ * 1.1), "rock", vary(m, .95, .3), rot_y(rg.uniform(0, 6)), 4, .22, .45, .35)
        for e in (-1, 1): m.beam((-.6, -.2, e * 4.6), (-.6, 5.9, e * 4.35), .46, .46, tint=vary(m, .7), rough=.03, step=.6, bevel=.06)
        m.beam((-.6, 6.1, -5.4), (-.6, 6.1, 5.4), .5, .5, tint=vary(m, .7), rough=.04, step=.8, bevel=.06); m.beam((-.6, 6.55, -4.2), (-.6, 6.55, 4.2), .3, .3, tint=vary(m, .7), rough=.03)
        print("mouth", m.save("adit_mouth", ground=0))
    if "streets" in want: streets()
    if "shade" in want: shade_map()
