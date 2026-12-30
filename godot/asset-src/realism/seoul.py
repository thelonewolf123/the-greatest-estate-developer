"""Kim Suho's rented room, 3.2 by 4.2 metres, at a quarter to three in the morning.

    /opt/bpyenv/bin/python asset-src/realism/seoul_prints.py      (papers, screen, city)
    /opt/bpyenv/bin/python asset-src/realism/bedding.py
    /opt/bpyenv/bin/python asset-src/realism/seoul.py             -> $ESTATE_RAW/suho_room.half
    godot --headless --path godot -s res://tools/realism/pack_room.gd -- $ESTATE_RAW/suho_room.half res://assets/models/seoul/suho_room.res

Room frame of scripts/story/prologue_set.gd: x -1.6..1.6, y 0..2.4, z -2.1 (window) .. 2.1 (door).
The light is worked out once by lights.cpp, in three parts so the game can let the screen and the phone flicker."""
import ctypes, json, math, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import estate_kit as E
from estate_kit import noise3, rot_x, rot_y, rot_z, unit
E.SKINS.update({"paper": (100, 1.0), "plastic": (101, 1.0), "metal": (102, 1.0), "print": (103, 1.0), "emit": (104, 1.0), "screen": (105, 1.0), "phone": (106, 1.0), "ceil": (107, 1.0), "board": (108, 1.0)})
import props as P
from props import Mesh, tn, vary, dye, pi, tau
HERE = os.path.dirname(os.path.abspath(__file__)); BED = np.load(os.path.join(HERE, "bedding.npz")); CELLS = json.load(open(os.path.join(HERE, "seoul_cells.json"))); TOP = .76
P.NEUTRAL.update({k: (1, 1, 1) for k in ("paper", "plastic", "metal", "print", "emit", "ceil", "board")})
def rgb(h, v=1.0): c = E.hexc(h); c = np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); return np.clip(np.sqrt(c * v) / 2, 0, 1)      # picture-less skins: the tint is the colour
GLOSS = dict(matt=.85, satin=.45, gloss=.18)

def sheet(m, o, u, v, cut, skin, tint, uv=None, grime=0.0, wave=None):
    """A flat piece from corner o along u and v, cut small enough for the light to land on."""
    o, u, v = (np.asarray(q, float) for q in (o, u, v)); a, b = np.linalg.norm(u), np.linalg.norm(v); n, k = max(1, math.ceil(a / cut)) + 1, max(1, math.ceil(b / cut)) + 1; U, V = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, k), indexing="ij"); Q = o + U[..., None] * u + V[..., None] * v
    if wave is not None: Q = Q + wave(U, V)
    T = np.stack([U * a, V * b], 2) if uv is None else np.stack([uv[0] + U * (uv[2] - uv[0]), uv[1] + V * (uv[3] - uv[1])], 2); m.grid(Q, T, skin, tint, True, grime)

def cell(name, flip=False): x, y, w, h = CELLS[name]; e = .8; q = [(x + e) / 2048, (y + h - e) / 1024, (x + w - e) / 2048, (y + e) / 1024]; return [q[2], q[1], q[0], q[3]] if flip else q
def card(m, name, w, h, at, rot=None, cut=.06, tint=None, curl=0.0, both=None):
    """A print facing +Z, bottom left at (-w/2, -h/2)."""
    with m.push(at, rot):
        sheet(m, (-w / 2, -h / 2, 0), (w, 0, 0), (0, h, 0), cut, "print", tn(1.0) if tint is None else tint, cell(name), .9, None if not curl else lambda U, V: np.stack([0 * U, 0 * U, curl * (np.abs(U - .5) * 2) ** 2.5 * (1 - V) + curl * .6 * V ** 6], 2))
        if both is not None: sheet(m, (w / 2, -h / 2, -.0008), (-w, 0, 0), (0, h, 0), cut, "plastic", both, None, .9, None if not curl else lambda U, V: np.stack([0 * U, 0 * U, curl * (np.abs(U - .5) * 2) ** 2.5 * (1 - V) + curl * .6 * V ** 6], 2))
def box(m, at, size, tint, rot=None, bevel=.004, skin="plastic", grime=.45, cuts=1): E.Mesh.box(m, at, size, skin, tint, rot, bevel, None, 0, cuts, grime)
def curve(path, k=7):
    """A cable hangs, it doesn't bend at corners."""
    q = np.asarray(path, float); q = np.vstack([2 * q[0] - q[1], q, 2 * q[-1] - q[-2]]); t = np.linspace(0, 1, k, endpoint=False)[:, None]; out = [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(q, q[1:], q[2:], q[3:])]; return np.vstack(out + [q[-2:-1]])
def rod(m, path, r, tint, segs=8, skin="plastic", grime=.4, caps=True): m.tube(curve(path) if len(path) > 3 and np.ndim(r) == 0 else path, r, segs, skin, tint, caps, grime)
def turn(m, prof, tint, at=(0, 0, 0), rot=None, segs=24, skin="plastic", grime=.4, hard=45, uv=None):
    """Turned shape; uv: name of a print wrapped round it between its lowest and highest ring."""
    if uv is None: m.lathe(prof, segs, skin, tint, at, rot, True, 0, grime, hard); return
    x0, y1, x1, y0 = cell(uv); a = np.linspace(0, tau, segs + 1); r, y = np.array(prof).T; Q = np.stack([np.cos(a)[:, None] * r, np.repeat(y[None], segs + 1, 0), np.sin(a)[:, None] * r], 2); t = (y - y[0]) / (y[-1] - y[0]); U, V = np.meshgrid(np.linspace(x1, x0, segs + 1), y1 + (y0 - y1) * t, indexing="ij")
    with m.push(at, rot): m.grid(Q, np.stack([U, V], 2), "print", tn(1), True, grime, flip=True)
def smooth_box(m, at, size, tint, rot=None, r=.02, n=4, skin="plastic", grime=.45):
    """A moulded case with properly round edges, upright."""
    w, h, d = size; a = np.linspace(0, pi / 2, n + 1); ring = [(sx * (w / 2 - r) + r * math.cos(q + k * pi / 2), sz * (d / 2 - r) + r * math.sin(q + k * pi / 2)) for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for q in a]; ring = np.array(ring + ring[:1]); lv = [(-h / 2, r * .7)] + [(-h / 2 + r * (1 - math.cos(q)), r * (1 - math.sin(q))) for q in a[1:]]; lv = lv + [(-y, i) for y, i in lv[::-1]]
    Q = np.zeros((len(ring), len(lv), 3)); 
    for j, (y, i) in enumerate(lv): k = 1 - i / np.array([w / 2, d / 2]); Q[:, j, 0] = ring[:, 0] * k[0]; Q[:, j, 2] = ring[:, 1] * k[1]; Q[:, j, 1] = y
    with m.push(at, rot):
        UV = np.stack([np.repeat(np.cumsum(np.r_[0, np.linalg.norm(np.diff(ring, axis=0), axis=1)])[:, None], len(lv), 1), Q[..., 1]], 2); m.grid(Q, UV, skin, tint, True, grime, flip=True)
        for s, j in ((-1, 0), (1, -1)): c = np.array([0, Q[0, j, 1], 0]); p = Q[:, j]; t = np.stack([np.repeat(c[None], len(p) - 1, 0), p[:-1], p[1:]], 1); t = t if s < 0 else t[:, ::-1]; m.tris(t, np.broadcast_to([0, float(s), 0], t.shape), t[..., [0, 2]], skin, tint, grime)

# --- the shell ---------------------------------------------------------------------------------
def shell(m):
    PAPER = rgb("#d9cba6"); W, D, H = 1.6, 2.1, 2.4; wx0, wx1, wy0, wy1 = -.3, 1.1, .95, 2.05
    # boards, worn by the desk and by the bed; each its own plank
    r = np.random.default_rng(3); n = 25; w = 3.2 / n
    for i in range(n):
        z = -D - r.uniform(0, 1.0)
        while z < D:
            e = z + r.uniform(.75, 1.25); a, b = max(z, -D), min(e, D); z = e
            if b - a < .02: continue
            t = tn(1.55 * r.uniform(.72, 1.18)) * [1.06, .98, .88]; o = r.uniform(0, 5, 2); k = max(1, math.ceil((b - a) / .055)); g = np.linspace(a + .0008, b - .0008, k + 1); x0 = -W + w * i; X = np.array([x0, x0 + .0022, x0 + w * .5, x0 + w - .0022, x0 + w]); Y = np.array([-.0016, 0, .0004, 0, -.0016]) + r.uniform(-.0004, .0004); Q = np.stack([np.repeat(X[:, None], k + 1, 1), np.repeat(Y[:, None], k + 1, 1), np.repeat(g[None], 5, 0)], 2); m.grid(Q, np.stack([np.repeat(g[None], 5, 0) + o[0], np.repeat((X - x0)[:, None], k + 1, 1) * 1.6 + o[1]], 2), "oak", t, True, .5, flip=True)
    sheet(m, (-W, H, D), (0, 0, -2 * D), (2 * W, 0, 0), .10, "ceil", rgb("#d8d0bc"), None, .9); C = .055
    walls = [((-W, 0, D), (0, 0, -2 * D), "l"), ((W, 0, -D), (0, 0, 2 * D), "r"), ((W, 0, D), (-2 * W, 0, 0), "d")]
    for o, u, k in walls: sheet(m, o, u, (0, H, 0), C, "paper", PAPER, None, .9, None)
    for x0, x1, y0, y1 in ((-W, wx0, 0, H), (wx1, W, 0, H), (wx0, wx1, 0, wy0), (wx0, wx1, wy1, H)): sheet(m, (x0, y0, -D), (x1 - x0, 0, 0), (0, y1 - y0, 0), .045, "paper", PAPER, (x0 + 4, y0, x1 + 4, y1), .9)
    # one corner over the bed has let go
    a = np.linspace(0, 1, 9); m.cloth(np.stack([np.stack([np.full(9, -W + .002) + .07 * (a * t) ** 1.2, 2.39 - .22 * t * (1 - .2 * a), .45 + .20 * a], 1) for t in np.linspace(0, 1, 9)]), .0006, "plastic", rgb("#cdbf9c"), 1, .9)
    # skirting, the paper strip under the ceiling, a square lamp that is off
    for z0, z1 in ((-D, D),): [m.bar((s * (W - .006), .045, 0), (.012, .09, 2 * D), "plastic", rgb("#b7a98c"), None, .003, "z", 0, 40, .5) for s in (-1, 1)]
    m.bar((0, .045, -D + .006), (2 * W, .09, .012), "plastic", rgb("#b7a98c"), None, .003, "x", 0, 34, .5); m.bar((-.52, .045, D - .006), (2.12, .09, .012), "plastic", rgb("#b7a98c"), None, .003, "x", 0, 20, .5)
    smooth_box(m, (-.1, H - .035, .1), (.50, .07, .50), rgb("#d9d6cc"), None, .03, 4); smooth_box(m, (-.1, H - .006, .1), (.56, .014, .56), rgb("#b9b5a8"), None, .006, 2)
    # window: a plastic frame with two sashes, the right one opened a hand's breadth; ledge, latch, wet marks
    F = rgb("#dcdbd2"); 
    for x in (wx0 + .02, wx1 - .02): box(m, (x, 1.5, -D - .03), (.05, 1.14, .14), F, None, .006, cuts=12)
    for y in (wy0 + .015, wy1 - .015): box(m, ((wx0 + wx1) / 2, y, -D - .03), (1.44, .045, .14), F, None, .006, cuts=14)
    box(m, (.40, wy0 - .012, -D + .055), (1.52, .03, .15), rgb("#d6d2c4"), None, .008, cuts=16)
    for cx, z in ((.055, -.045), (.70, -.075)):
        for e in (-1, 1): box(m, (cx + e * .335, 1.5, -D + z), (.055, 1.06, .028), F, None, .006, cuts=12); box(m, (cx, 1.5 + e * .515, -D + z), (.67, .05, .028), F, None, .006, cuts=8)
    box(m, (.385, 1.44, -D - .022), (.022, .10, .022), rgb("#8f8f8c"), None, .004); m.flat([(wx0, wy0, -D - .1), (wx1, wy0, -D - .1), (wx1, wy1, -D - .1), (wx0, wy1, -D - .1)], (0, 0, 1), "emit", rgb("#000000")) if False else None
    # roller blind, half its slats gone soft
    rod(m, [(wx0 - .06, 2.13, -D + .05), (wx1 + .06, 2.13, -D + .05)], .022, rgb("#cfc8b6"), 12); U = np.linspace(0, 1, 40); m.cloth(np.stack([np.stack([wx0 - .03 + (wx1 - wx0 + .06) * U, np.full(40, 2.13 - .26 * t), -D + .072 + .004 * np.sin(U * 9 + t * 3)], 1) for t in np.linspace(0, 1, 8)]).transpose(1, 0, 2), .001, "linen", dye("#b9ab8c", "linen"), 1, .1); rod(m, [(wx0 - .03, 1.87, -D + .072), (wx1 + .03, 1.87, -D + .072)], .008, rgb("#cfc8b6"), 8); rod(m, [(1.06, 2.12, -D + .075), (1.062, 1.6, -D + .078), (1.06, 1.35, -D + .075)], .0016, rgb("#e6e0d0"), 4)
    # on the ledge: a plant that is trying, a jar of coins, an empty bottle
    y = wy0 + .003; turn(m, [(.0002, 0), (.032, 0), (.042, .07), (.045, .072), (.044, .08), (.038, .08), (.036, .066), (.0002, .066)], rgb("#a65f3f"), (-.22, y, -D + .075), grime=.8); rr = np.random.default_rng(4)
    for i in range(13): a = i * 2.4; q = .25 + .75 * i / 13; d = np.array([math.cos(a) * q, 1.1 - q * .6, math.sin(a) * q]); L = .075 * rr.uniform(.8, 1.2); b0 = np.array([-.22, y + .066, -D + .075]); wv = unit(np.cross(d, [0, 1, 0])); pts = [b0 + d * L * t - np.array([0, .02 * t * t * q, 0]) for t in np.linspace(0, 1, 5)]; m.cloth(np.stack([np.stack([p - wv * .010 * s, p, p + wv * .010 * s]) for p, s in zip(pts, (.5, 1, 1, .7, .05))]), .003, "plastic", rgb("#56743f" if i % 3 else "#7d8a4a"), 1, .5)
    turn(m, [(.0002, .001), (.034, .001), (.036, .01), (.036, .075), (.030, .088), (.030, .10)], rgb("#8e9da0"), (-.11, y, -D + .07), grime=.12); [turn(m, [(.0002, 0), (.011, 0), (.011, .0016), (.0002, .0016)], rgb("#b9b4a4" if i % 3 else "#b0713f"), (-.11 + rr.normal(0, .011), y + .004 + i * .0017, -D + .07 + rr.normal(0, .011)), rot_x(rr.normal(0, .3)), 10, "metal", .3) for i in range(26)]
    # socket, cable, an old nail
    card(m, "socket", .12, .074, (-W + .003, .32, -.62), rot_y(pi / 2)); card(m, "socket", .12, .074, (1.28, .30, -D + .003)); 

# --- desk and what is on it ----------------------------------------------------------------------
def desk(m):
    top = rgb("#cfc4ae"); y = TOP; x0, x1, z0, z1 = -.50, 1.40, -2.06, -1.44
    sheet(m, (x0, y, z1), (x1 - x0, 0, 0), (0, 0, z0 - z1), .022, "board", top, (x0, 0, x1, .62), .42); box(m, (.45, y - .0125, -1.75), (1.90, .0245, .62), rgb("#b3a388"), None, .002, cuts=30); m.bar((.45, y - .012, z1 + .0006), (1.90, .022, .002), "board", rgb("#8a6d4c"), None, .0008, "x", 0, 40, .5)
    st = rgb("#5a5c5e")
    for x in (-.45, 1.35):
        for z in (-2.0, -1.5): m.bar((x, (y - .025) / 2, z), (.03, y - .03, .03), "metal", st, None, .004, "y", 0, 10, .4)
        m.bar((x, .12, -1.75), (.025, .025, .48), "metal", st, None, .004, "z", 0, 8, .4)
    m.bar((.45, y - .045, -1.98), (1.78, .04, .025), "metal", st, None, .004, "x", 0, 24, .4)
    # drawers on wheels, a pile of folders on the floor
    box(m, (1.12, .33, -1.80), (.38, .56, .46), rgb("#a9a397"), None, .005, grime=.5, cuts=8); [box(m, (1.12, .17 + i * .175, -1.566), (.36, .165, .014), rgb("#b7b1a4"), None, .004, cuts=6) or box(m, (1.12, .215 + i * .175, -1.555), (.10, .012, .016), rgb("#77756e"), None, .003) for i in range(3)]; [turn(m, [(.0002, -.012), (.018, -.012), (.02, 0), (.018, .012), (.0002, .012)], rgb("#222222"), (1.12 + a * .15, .022, -1.80 + b * .19), rot_z(pi / 2), 12) for a in (-1, 1) for b in (-1, 1)]
    # monitor
    mx, my, mz = .55, y + .32, -1.92; smooth_box(m, (mx, my, mz - .014), (.625, .385, .026), rgb("#17181b"), None, .008, 3, grime=.35); sheet(m, (mx - .302, my - .178, mz + .0015), (.604, 0, 0), (0, .356, 0), .05, "plastic", rgb("#0c0d0f"), None, .22); w, h = .58, .34; sheet(m, (mx - w / 2, my - h / 2 + .004, mz + .0032), (w, 0, 0), (0, h, 0), .05, "screen", tn(1), cell("screen"), .2); box(m, (mx + .27, my - .183, mz + .002), (.008, .003, .002), rgb("#7fb4ff"), None, .0005, "emit"); box(m, (mx, my - .176, mz + .003), (.05, .006, .001), rgb("#3a3c40"), None, .0004)
    m.bar((mx, y + .12, mz - .045), (.05, .24, .018), "plastic", rgb("#202226"), rot_x(.08), .006, "y", 0, 4, .3); smooth_box(m, (mx, y + .007, mz - .005), (.24, .012, .17), rgb("#1c1d21"), None, .005, 3, grime=.3)
    for i, (a, b) in enumerate(((.045, .0), (.125, -.012), (.202, .006))): card(m, "sticky_%d" % i, .074, .074, (.855 + a - .045 + i * .002, my + .13 - i * .074 + b, mz + .002), rot_z((-.06, .05, -.03)[i]) @ rot_x(-.05), .03, None, .006, rgb("#cdbd66")) if False else card(m, "sticky_%d" % i, .072, .072, (mx + .345 + .004 * i, my + .13 - i * .080 + b, mz - .004), rot_z((-.06, .05, -.03)[i]) @ rot_y(-.12), .024, None, .006, rgb("#c9b964"))
    # keyboard with real caps, mouse, mat
    kx, kz = .52, -1.575; smooth_box(m, (kx, y + .009, kz), (.452, .014, .150), rgb("#232427"), rot_x(.03), .005, 3, grime=.4); x_, y_, w_, h_ = CELLS["keys"]; rows = [[1] * 12 + [1.9], [1.45] + [1] * 13 + [1.45], [1.7] + [1] * 11 + [2.2], [2.2] + [1] * 10 + [2.6], [2.4, 1.4, 7.6, 3.4]]; rows = [[1.0] * 13 + [1.9], [1.45] + [1.0] * 12 + [1.45], [1.7] + [1.0] * 11 + [2.2], [2.2] + [1.0] * 10 + [2.6], [2.4, 1.4, 7.6, 3.4]]
    for r_, ws in enumerate(rows):
        n = len("`1234567890-=<") if r_ == 0 else len(ws); ws = ([1.0] * (n - 1) + [1.9]) if r_ == 0 else ws; u = 644 / sum(ws); x = 8
        for q in ws:
            a, b = x / w_, (x + u * q) / w_; c = (a + b) / 2; W_ = .440; D_ = .140; kw = (b - a) * W_ - .0026; kd = 42 / 220 * D_ - .0026; at = np.array([kx - W_ / 2 + c * W_, y + .0215 + .0016 * (4 - r_) * .0, kz - D_ / 2 + (6 + r_ * 42 + 20) / 220 * D_]); t = .0065; p0 = [(-kw / 2, 0, kd / 2), (kw / 2, 0, kd / 2), (kw / 2, 0, -kd / 2), (-kw / 2, 0, -kd / 2)]; p1 = [(s0 * (kw / 2 - .0016), t, s1 * (kd / 2 - .0014) - .0006) for s0, s1 in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
            with m.push(at - [0, .003, 0], rot_x(.03)):
                for i in range(4): j = (i + 1) % 4; nn = np.cross(np.subtract(p0[j], p0[i]), np.subtract(p1[i], p0[i])); m.flat([p0[i], p0[j], p1[j], p1[i]], nn, "plastic", rgb("#34363a"), None, .4)
                ux, uy = (x_ + x + 4) / 2048, (y_ + 6 + r_ * 42 + 3) / 1024; vx, vy = (x_ + x + u * q - 4) / 2048, (y_ + 6 + r_ * 42 + 35) / 1024; m.grid(np.array([[p1[0], p1[3]], [p1[1], p1[2]]]), np.array([[(ux, vy), (ux, uy)], [(vx, vy), (vx, uy)]]), "print", tn(.9), False, .45)
            x += u * q
    a = np.linspace(0, tau, 25); b = np.linspace(0, pi / 2, 8); U, V = np.meshgrid(a, b, indexing="ij"); Q = np.stack([np.cos(U) * np.cos(V) ** .6 * .031, np.sin(V) ** .8 * .030, np.sin(U) * np.cos(V) ** .6 * .053], 2); 
    with m.push((.885, y + .001, -1.585), rot_y(.12)): m.grid(Q, np.stack([U, V], 2) * .05, "plastic", rgb("#25272b"), True, .3, flip=True); m.box((0, .029, -.022), (.006, .006, .014), "plastic", rgb("#55585e"), None, .002, "z")
    rod(m, [(.885, y + .012, -1.638), (.90, y + .004, -1.70), (.86, y + .003, -1.80), (.80, y + .003, -1.88), (.78, y + .003, -2.04)], .0018, rgb("#1b1c1f"), 5); rod(m, [(.50, y + .008, -1.65), (.47, y + .003, -1.72), (.52, y + .003, -1.84), (.56, y + .003, -2.03)], .002, rgb("#1b1c1f"), 5)
    # textbooks: covers, pages, a few flags; the top one lies open at page 214
    yy = y; 
    for i, (w, d, h, c) in enumerate(((.255, .19, .044, "#8c2f2f"), (.265, .20, .052, "#2c4674"), (.24, .185, .034, "#2c644c"), (.215, .155, .020, "#806a2e"), (.25, .18, .036, "#5c5c60"))):
        ang = (.06, -.10, .16, -.05, .22)[i]; at = (-.24 + (.0, .008, -.006, .012, -.01)[i], yy, -1.72 + (.0, .01, -.01, .0, .006)[i])
        with m.push(at, rot_y(ang)):                                    # spine towards the room (+Z)
            cov = rgb(c, .9)
            for s in (0, 1): m.bar((0, .0014 + s * (h - .0028), 0), (w, .0028, d), "plastic", cov, None, .0008, "x", 0, 8, .4)
            E.Mesh.box(m, (.0, h / 2, -.004), (w - .008, h - .006, d - .012), "plastic", rgb("#d9cfb6"), None, .001, None, 0, 6, .9); sheet(m, (-w / 2, .0005, d / 2 + .0012), (w, 0, 0), (0, h - .001, 0), .04, "print", tn(1), cell("spine_%d" % i), .4)
            for j in range(4 if i in (0, 1) else 1): zf = -d / 2 + .03 + j * .034; m.flat([(w / 2 - .01, h * (.3 + .12 * j), zf), (w / 2 + .014, h * (.3 + .12 * j), zf), (w / 2 + .014, h * (.3 + .12 * j), zf + .012), (w / 2 - .01, h * (.3 + .12 * j), zf + .012)], (0, 1, 0), "plastic", rgb(("#f0d040", "#e8729a", "#66c0a0", "#f0d040")[j]), None, .6)
        yy += h + .0008
    # a bound notebook open under the lamp, sheets with tonight's sums, pencil, calculator, scale, cup of pens
    with m.push((.10, y + .002, -1.66), rot_y(.10)):
        for s in (-1, 1): sheet(m, (0 if s > 0 else -.15, .0, .106), (.15, 0, 0), (0, 0, -.212), .02, "print", tn(1), cell("notes_a" if s < 0 else "notes_b"), .9, lambda U, V, s=s: np.stack([0 * U, .010 * np.sin(np.clip((U if s > 0 else 1 - U), 0, 1) * pi) ** .7 * (1 - .4 * (U if s > 0 else 1 - U)), 0 * U], 2))
        m.bar((0, -.0005, 0), (.306, .002, .218), "plastic", rgb("#22324a"), None, .0006, "x", 0, 8, .5)
    card(m, "notes_b", .15, .212, (.235, y + .0012, -1.83), rot_y(-.35) @ rot_x(-pi / 2), .03, None, .004); card(m, "notes_a", .15, .212, (-.02, y + .0010, -1.90), rot_y(.5) @ rot_x(-pi / 2), .03, tn(.9), .003)
    rod(m, [(.10, y + .016, -1.60), (.232, y + .0065, -1.655)], .0036, rgb("#e0a52c"), 6); rod(m, [(.232, y + .0065, -1.655), (.246, y + .0058, -1.661)], .0024, rgb("#e6cda0"), 6); smooth_box(m, (.285, y + .008, -1.60), (.075, .015, .145), rgb("#2b2d31"), rot_y(-.2), .005, 3, grime=.4)
    with m.push((.285, y + .0158, -1.60), rot_y(-.2)): [m.box((-.026 + .013 * i + .0, .0012, .055 - .0165 * j), (.0095, .0028, .011), "plastic", rgb("#c9c7bd" if (i + j) % 5 else "#b0562e"), None, .001) for i in range(5) for j in range(5)]; m.flat([(-.03, .0006, -.062), (.03, .0006, -.062), (.03, .0006, -.040), (-.03, .0006, -.040)][::-1], (0, 1, 0), "plastic", rgb("#7f8f78"), None, .15)
    turn(m, [(.0002, 0), (.036, 0), (.038, .004), (.038, .098), (.035, .098), (.034, .006), (.0002, .006)], rgb("#3c4a58"), (-.02, y, -1.985), grime=.35); r = np.random.default_rng(8)
    for i in range(9): a, q = r.uniform(0, tau), r.uniform(.008, .026); tip = np.array([-.02 + math.cos(a) * .030, y + r.uniform(.135, .165), -1.985 + math.sin(a) * .030]); rod(m, [(-.02 - math.cos(a) * q, y + .008, -1.985 - math.sin(a) * q), tip], .0038, rgb(("#22252b", "#2f5aa8", "#b8322c", "#dba32e", "#e4e2da", "#2f6b4a")[i % 6]), 6)
    # noodles, half eaten: cup with its print, broth, a tangle, chopsticks, the peeled lid
    nx, nz = 1.13, -1.67; turn(m, [(.040, 0), (.043, .02), (.049, .06), (.055, .105)], None, (nx, y, nz), segs=32, uv="noodles", grime=.4); turn(m, [(.055, .105), (.0575, .107), (.0575, .110), (.054, .110), (.050, .080)], rgb("#e8e0cf"), (nx, y, nz), segs=32); turn(m, [(.0002, .082), (.051, .082)], rgb("#8a3517"), (nx, y, nz), segs=28, grime=.10); r = np.random.default_rng(6)
    for i in range(16): a = r.uniform(0, tau); q = r.uniform(.012, .038); c = np.array([nx + math.cos(a) * .008, y + .083, nz + math.sin(a) * .008]); t = np.linspace(0, r.uniform(2.5, 5), 12); m.tube([c + [math.cos(a + u) * q, .0035 + .004 * math.sin(u * 2 + i), math.sin(a + u) * q] for u in t], .0019, 5, "plastic", rgb("#e2c27e"), True, .3)
    for i in range(7): a, q = r.uniform(0, tau), r.uniform(.01, .04); m.stone((nx + math.cos(a) * q, y + .087, nz + math.sin(a) * q), (.007, .003, .006), "plastic", rgb(("#4c7a35", "#c8562a", "#8f4a26")[i % 3]), None, 1, .2, grime=.4)
    for s in (0, 1): rod(m, [(nx - .085, y + .1135 + .002 * s, nz + .035 + s * .012), (nx + .125, y + .1125 + .002 * s, nz - .035 + s * .004)], [.0036, .0022], rgb("#c9a36c"), 6, grime=.6)
    a = np.linspace(-.2, 1, 9); m.cloth(np.stack([np.stack([nx + .02 + .095 * np.sin(a * 1.2) + 0 * a, y + .112 + .05 * np.maximum(a, 0) ** 1.4, np.full(9, nz - .012 + (t - .5) * .10 * (1 - .4 * abs(1)))], 1) for t in np.linspace(0, 1, 6)]).transpose(1, 0, 2), .0004, "metal", rgb("#b9bcbc"), 1, .25) if False else None
    for i, (cx, cz, nm) in enumerate(((1.285, -1.90, "can_a"), (1.352, -1.86, "can_b"))): turn(m, [(.0255, .004), (.0265, .010), (.0265, .118), (.0245, .128)], None, (cx, y, cz), rot_y(1.9 + i), 28, uv=nm, grime=.2); turn(m, [(.0245, .128), (.0235, .1315), (.022, .1315), (.021, .127), (.0002, .127)], rgb("#c4c6c8"), (cx, y, cz), None, 28, "metal", .25); turn(m, [(.0002, .003), (.019, .003), (.022, 0), (.0255, .004)], rgb("#c4c6c8"), (cx, y, cz), None, 28, "metal", .25); m.box((cx + .004, y + .1285, cz), (.017, .0012, .010), "metal", rgb("#aeb0b2"), rot_y(i), .0004)
    # lamp: weighted foot, two arms, springs, an enamel shade with the bulb showing
    L = rgb("#2c3034"); bx, bz = -.40, -1.985; turn(m, [(.0002, 0), (.078, 0), (.080, .006), (.074, .016), (.02, .020), (.012, .035), (.0002, .036)], L, (bx, y, bz), segs=32, grime=.35); e = np.array([bx - .085, y + .27, bz + .02]); h = np.array([-.315, y + .455, -1.915]); b0 = np.array([bx, y + .03, bz])
    for s in (-1, 1): rod(m, [b0 + [0, 0, s * .008], e + [0, 0, s * .008]], .0038, L, 7, "metal"); rod(m, [e + [0, 0, s * .008], h + [0, 0, s * .008]], .0038, L, 7, "metal")
    for q in (b0, e, h): turn(m, [(.0002, -.014), (.011, -.014), (.011, .014), (.0002, .014)], rgb("#8c8f92"), q, rot_x(pi / 2), 14, "metal", .3)
    t = np.linspace(0, 1, 60); m.tube(b0 + (e - b0) * (.12 + .40 * t)[:, None] + np.stack([.006 * np.cos(t * 90), .006 * np.sin(t * 90) * .4, .006 * np.sin(t * 90)], 1), .0009, 4, "metal", rgb("#a9acae"), False, .3)
    R = rot_z(.18) @ rot_x(-.20); sh = [(.014, .085), (.026, .080), (.034, .055), (.060, .010), (.082, -.030), (.0835, -.030), (.0815, -.0285), (.0585, .011), (.032, .054), (.0002, .066)]
    turn(m, sh[:6], L, h + R @ [0, -.03, 0], R, 36, grime=.3); turn(m, sh[5:], rgb("#efe8d8"), h + R @ [0, -.03, 0], R, 36, grime=.6); turn(m, [(.0002, -.012), (.014, -.010), (.022, .002), (.022, .014), (.012, .034), (.0002, .036)], rgb("#fff0d2"), h + R @ [0, -.03, 0], R, 18, "emit", .5)
    # earphones, eraser crumbs, tissue, a mug
    t = np.linspace(0, 1, 40); m.tube(np.stack([.98 + .06 * np.sin(t * 11) + .04 * t, np.full(40, y + .002), -1.52 - .045 * np.cos(t * 9) * (1 - .3 * t)], 1), .0011, 4, "plastic", rgb("#dcdad2"), True, .5); turn(m, [(.036, 0), (.038, .004), (.039, .085), (.036, .086), (.035, .008), (.0002, .008)], rgb("#c9c2b2"), (-.36, y, -1.56), segs=28, grime=.2); turn(m, [(.0002, .030), (.0355, .030)], rgb("#22130a"), (-.36, y, -1.56), segs=24, grime=.08); m.tube([(-.36 - .038, y + .068, -1.56), (-.36 - .062, y + .062, -1.56), (-.36 - .064, y + .035, -1.56), (-.36 - .039, y + .022, -1.56)], .0052, 8, "plastic", rgb("#c9c2b2"), False, .2)
    # under the desk: extension lead with its red light, computer case, box
    smooth_box(m, (-.22, .23, -1.82), (.19, .42, .40), rgb("#1b1c1f"), None, .006, 3, grime=.35); box(m, (-.22, .39, -1.6185), (.010, .010, .002), rgb("#78b8ff"), None, .0006, "emit"); [box(m, (-.22, .08 + i * .014, -1.6185), (.13, .005, .002), rgb("#0a0a0b"), None, .0004) for i in range(9)]
    smooth_box(m, (.42, .022, -1.86), (.30, .034, .055), rgb("#dad7cc"), rot_y(.1), .008, 3); box(m, (.545, .041, -1.873), (.012, .003, .008), rgb("#ff5038"), rot_y(.1), .0006, "emit"); rod(m, [(.27, .02, -1.845), (.12, .008, -1.80), (-.05, .006, -1.95), (-.4, .006, -2.02), (-1.2, .006, -2.03), (-1.55, .01, -1.6), (-1.58, .2, -.8), (-1.59, .32, -.62)], .0032, rgb("#d2cec2"), 6)

def chair(m):
    """A second-hand office chair, mesh back, one arm pad worn through."""
    with m.push((1.05, 0, -.95), rot_y(.6)):
        K = rgb("#26282c"); ch = rgb("#8a8c90"); fab = dye("#3c424c", "linen")
        for i in range(5): a = i * tau / 5 + .3; d = np.array([math.cos(a), 0, math.sin(a)]); m.tube([d * .03 + [0, .105, 0], d * .16 + [0, .092, 0], d * .29 + [0, .070, 0]], [.022, .018, .014], 8, "plastic", K, True, .3); [turn(m, [(.0002, -.009), (.022, -.009), (.026, 0), (.022, .009), (.0002, .009)], rgb("#17181a"), d * .29 + [s * -d[2] * .016, .026, s * d[0] * .016], rot_y(-a) @ rot_x(pi / 2), 14) for s in (-1, 1)]
        turn(m, [(.028, .10), (.028, .24), (.018, .245), (.018, .40), (.04, .41)], ch, segs=18, skin="metal", grime=.2); smooth_box(m, (0, .42, 0), (.20, .03, .22), K, None, .01, 3)
        U, V = np.meshgrid(np.linspace(-1, 1, 21), np.linspace(-1, 1, 21), indexing="ij"); k = np.clip(1 - np.abs(U) ** 5, 0, 1) * np.clip(1 - np.abs(V) ** 5, 0, 1); lift = lambda s: .47 + s * .035 * k ** .35 - .012 * (1 - U ** 2) * (1 - V ** 2) * (s > 0) + .012 * np.clip(V, 0, 1) ** 3 * -1; c = 1 - .06 * (np.abs(U) ** 4 * np.abs(V) ** 4) * 2
        for s in (1, -1): m.grid(np.stack([U * .245 * c, lift(s), V * .235 * c], 2), np.stack([U * .24, V * .24], 2), "linen", fab, True, .2, flip=s > 0)
        # the back: a frame with cloth mesh sprung in it
        m.tube([(0, .43, -.16), (0, .46, -.25), (0, .58, -.285), (0, .80, -.27)], [.016, .018, .016, .014], 8, "plastic", K, True, .3); a = np.linspace(0, tau, 41); sq = lambda t, p: np.sign(t) * np.abs(t) ** p; X, Y = sq(np.cos(a), .45) * .225, .84 + sq(np.sin(a), .45) * .27; Z = -.225 - .05 * (1 - (X / .225) ** 2) + .045 * ((Y - .70) / .3) ** 2 * -1 * np.sign(Y - .70) * .6; m.tube(np.stack([X, Y, Z], 1), .012, 8, "plastic", K, False, .3)
        U, V = np.meshgrid(np.linspace(-1, 1, 19), np.linspace(-1, 1, 21), indexing="ij"); xx, yy = U * .222, .84 + V * .266; zz = -.225 - .05 * (1 - (xx / .225) ** 2) - .045 * ((yy - .70) / .3) ** 2 * np.sign(yy - .70) * .6; m.cloth(np.stack([xx, yy, zz], 2), .003, "linen", dye("#2f343b", "linen"), 1, .2)
        for s in (-1, 1): m.tube([(s * .17, .43, .02), (s * .27, .45, .02), (s * .285, .52, .01), (s * .28, .655, 0)], .013, 8, "plastic", K, True, .3); smooth_box(m, (s * .28, .67, .01), (.075, .03, .25), K, None, .012, 3)
        # a jacket hung on it
        U, V = np.meshgrid(np.linspace(-1, 1, 31), np.linspace(0, 1, 17), indexing="ij"); w = .24 + .035 * V; f = .016 * np.sin(U * 9 + V * 3) * V + .008 * np.sin(U * 21 + 1) * V; m.cloth(np.stack([U * w, 1.125 - .60 * V - .05 * U ** 4, -.31 - .02 * (1 - U ** 2) + f - .02 * V], 2), .006, "linen", dye("#7b8272", "linen"), 1, .1); m.cloth(np.stack([U * (.24 - .02 * V), 1.125 - .16 * V - .05 * U ** 4 + .012 * np.sin(V * pi), -.31 + .02 + .055 * np.sin(np.clip(V, 0, 1) * pi / 2) - .02 * (1 - U ** 2) + f * .5], 2), .006, "linen", dye("#7b8272", "linen"), 1, .1)

def bed(m):
    """Along the left wall: slept in, got out of, got back into. Returns the phone's place."""
    cx, cz = -1.13, .72; wood = tn(1.2) * [1.05, .95, .82]; y = .44
    with m.push((cx, 0, cz)):
        for s in (-1, 1): m.bar((s * .445, .22, 0), (.03, .17, 2.0), "oak", wood, None, .005, "z", 0, 26, .3); m.bar((0, .22, s * .995), (.90, .17, .03), "oak", wood, None, .005, "x", 0, 12, .3)
        m.bar((0, .50, -1.0), (.92, .62, .028), "oak", wood, None, .008, "x", 0, 14, .3); [m.box((a * .42, .07, b * .95), (.05, .14, .05), "oak", wood, None, .005, "y") for a in (-1, 1) for b in (-1, 1)]
        ring = [(0, -.17), (.012, -.155), (.018, -.09), (.012, -.02), (-.02, 0)]; P_ = np.array([[(-.43 - q, y + h, -.97 - q), (.43 + q, y + h, -.97 - q), (.43 + q, y + h, .97 + q), (-.43 - q, y + h, .97 + q), (-.43 - q, y + h, -.97 - q)] for q, h in ring]); 
        def split(R):                                                   # more points along the long sides
            out = []
            for a, b in zip(R[:-1], R[1:]): n = 14 if np.linalg.norm(b - a) < 1.3 else 32; out += [a + (b - a) * i / n for i in range(n)]
            return np.array(out + [R[-1]])
        S = np.array([split(r) for r in P_]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S[0], axis=0), axis=1))]; m.grid(S, np.stack([np.repeat(L[None], len(S), 0), np.repeat(np.array([0, .02, .09, .16, .19])[:, None], len(L), 1)], 2), "linen", dye("#c9bfa8", "linen"), True, .2, flip=True)
        sh = BED["suho_sheet"] + [0, y, 0]; m.cloth(sh, .003, "linen", dye("#ded8c9", "linen"), 1, .15)
        q = BED["suho_quilt"] + [0, y + .004, 0]; du = np.linalg.norm(np.diff(q, axis=0), axis=2).mean(1); dv = np.linalg.norm(np.diff(q, axis=1), axis=2).mean(0); U, V = np.meshgrid(np.r_[0, np.cumsum(du)], np.r_[0, np.cumsum(dv)], indexing="ij"); N = np.cross(np.gradient(q, axis=0), np.gradient(q, axis=1)); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9); st = np.minimum(np.abs((U / .22) % 1 - .5), np.abs((V / .22) % 1 - .5)); puff = .012 * np.clip(st * 5, 0, 1)
        # checks on the cover, plain underneath
        chk = lambda a, b, c: np.where((((U / .073).astype(int) % 3 == 0) | ((V / .073).astype(int) % 3 == 0))[..., None], b, a) * np.where((((U / .073).astype(int) % 3 == 0) & ((V / .073).astype(int) % 3 == 0))[..., None], c, 1.0); up = 1 if N[..., 1].mean() > 0 else -1
        A_, B_ = chk(dye("#92a4b4", "linen"), dye("#6c8099", "linen"), .80), np.broadcast_to(dye("#cbc4b2", "linen"), q.shape); m.grid(q + N * (.005 + puff)[..., None], np.stack([U, V], 2), "linen", np.array(B_ if up < 0 else B_), True, .15); m.grid(q - N * (.005 + puff)[..., None], np.stack([U, V], 2), "linen", np.array(A_), True, .15, flip=True)
        for e in (q[0], q[:, -1], q[-1], q[:, 0]): m.tube(e[::2] if len(e) % 2 else np.vstack([e[::2], e[-1:]]), .010, 5, "linen", dye("#6c8099", "linen"), False, .15)
        with m.push((.02, y + .008, -.72), rot_y(.14)):
            for nm, fl in (("suho_pillow", False), ("suho_pillow_low", True)): g = BED[nm]; n0 = np.cross(g[1, 1] - g[0, 1], g[1, 2] - g[1, 1])[1]; m.grid(g, g[..., [0, 2]], "linen", dye("#d8d2c4", "linen"), True, .2, flip=(n0 < 0) != fl)
        # the phone lies on whatever is highest just there
        px, pz = -1.0 - cx, .45 - cz; pts = np.vstack([q.reshape(-1, 3) + [0, .017, 0], sh.reshape(-1, 3)]); near = pts[(np.abs(pts[:, 0] - px) < .075) & (np.abs(pts[:, 2] - pz) < .10)]; A = np.c_[near[:, 0] - px, near[:, 2] - pz, np.ones(len(near))]; hi = near[:, 1] > np.quantile(near[:, 1], .5); s = np.linalg.lstsq(A[hi], near[hi, 1], rcond=None)[0]; s[:2] = np.clip(s[:2], -.25, .25); h = (near[:, 1] - A[:, :2] @ s[:2]).max() + .002
    nrm = unit(np.array([-s[0], 1, -s[1]])); f = unit(np.array([math.sin(.3), 0, math.cos(.3)]) - nrm * nrm.dot([math.sin(.3), 0, math.cos(.3)])); R = np.column_stack([np.cross(nrm, f) * 1.0, nrm, f]); at = np.array([-1.0, h + .005, .45])
    with m.push(at, R): smooth_box(m, (0, 0, 0), (.0745, .0085, .155), rgb("#121317"), None, .0040, 3, grime=.15); sheet(m, (-.0345, .0046, .0735), (.069, 0, 0), (0, 0, -.147), .03, "phone", tn(1), (0, 1, 1, 0), .1)
    rod(m, [at + R @ [0, 0, .078], at + R @ [.01, -.004, .12], (-.70, h + .015, .62), (-.655, h - .06, .63), (-.65, .10, .60), (-.60, .012, .45), (-1.0, .008, -.35), (-1.5, .01, -.45), (-1.585, .3, -.62)], .0017, rgb("#e4e2da"), 5)
    # on the wall over it: the bridges, and a shelf with more books than it was made for
    card(m, "poster", .42, .56, (-1.594, 1.52, .55), rot_y(pi / 2), .05, None, .006); [m.box((-1.590, 1.52 + s * .27, .55 + q * .20), (.003, .02, .055), "plastic", rgb("#d9d2b4"), rot_x(q * s * .6), .0004) for s in (-1, 1) for q in (-1, 1)]
    m.bar((-1.50, 1.66, 1.42), (.18, .018, .78), "oak", wood, None, .003, "z", 0, 10, .3); r = np.random.default_rng(12); z = 1.05
    while z < 1.78: w = r.uniform(.016, .042); hh = r.uniform(.17, .25); d = r.uniform(.12, .165); lean = r.normal(0, .03); E.Mesh.box(m, (-1.585 + d / 2, 1.669 + hh / 2, z + w / 2), (d, hh, w - .001), "plastic", rgb(("#7c3a34", "#38506e", "#4c6a52", "#c0b693", "#2f3036", "#8a7440", "#a8a49a")[int(r.integers(7))], r.uniform(.7, 1)), rot_x(lean), .0015, None, 0, 3, .5); m.flat([(-1.585 + d + .0008, 1.669 + hh * .55, z + w - .004), (-1.585 + d + .0008, 1.669 + hh * .55, z + .004), (-1.585 + d + .0008, 1.669 + hh * .85, z + .004), (-1.585 + d + .0008, 1.669 + hh * .85, z + w - .004)], (1, 0, 0), "plastic", rgb("#cfc6aa"), None, .6) if w > .024 else None; z += w

def fridge(m):
    x, z = 1.35, -.30; smooth_box(m, (x, .42, z), (.46, .82, .48), rgb("#cfcdc4"), None, .016, 4, grime=.3); box(m, (x - .235, .44, z), (.012, .75, .455), rgb("#d5d3ca"), None, .005, grime=.28, cuts=14); box(m, (x - .246, .72, z + .18), (.016, .16, .022), rgb("#8f8f8c"), None, .005); [box(m, (x - .243, .58 - .03 * i, z - .12 + .07 * i), (.004, .034, .05), rgb(c), rot_x(.1 * i - .1), .001) for i, c in enumerate(("#c43b2e", "#e0b040", "#3a7a60"))]; card(m, "sticky_0", .07, .07, (x - .2425, .66, z - .06), rot_y(-pi / 2), .03)
    with m.push((x, .832, z)):                                         # rice cooker, warm
        turn(m, [(.0002, 0), (.125, 0), (.138, .015), (.142, .06), (.140, .13), (.134, .150)], rgb("#dcd9d0"), segs=36, grime=.25); turn(m, [(.136, .150), (.138, .154), (.132, .176), (.105, .196), (.060, .205), (.0002, .207)], rgb("#c9c6bd"), segs=36, grime=.22); turn(m, [(.030, .206), (.030, .214), (.026, .216), (.0002, .214)], rgb("#8c8a84"), segs=20); card(m, "cooker", .080, .060, (-.139, .080, .03), rot_y(-pi / 2 + .2) @ rot_x(-.05), .03, tn(1.0)); box(m, (-.139, .125, -.02), (.008, .012, .035), rgb("#8f8d86"), None, .003)
        box(m, (-.1445, .098, .035), (.003, .010, .020), rgb("#ff8a3c", .8), rot_y(.2), .0006, "emit")
    box(m, (x + .02, 1.055, z), (.22, .012, .16), rgb("#8f8a7c"), None, .003) if False else None
    for i in range(4): E.Mesh.box(m, (1.34 + .01 * i, .06 + .118 * i, .27), (.42 - .01 * i, .115, .34), "plastic", rgb("#a8834f", .9), rot_y(.03 * i), .003, None, 0, 5, .9) if i < 2 else None
    card(m, "box", .20, .10, (1.127, .175, .27), rot_y(-pi / 2 + .03), .04) if False else card(m, "box", .16, .10, (1.1225, .18, .27), rot_y(-pi / 2 + .03), .04)
    # a week's laundry in a basket on top
    U, V = np.meshgrid(np.linspace(0, tau, 33), np.linspace(0, 1, 5), indexing="ij"); 
    for i in range(6): r = np.random.default_rng(i); c = np.array([1.34 + r.normal(0, .06), .30 + .035 * i, .27 + r.normal(0, .05)]); P.blob(m, c, (r.uniform(.18, .30), .09, r.uniform(.16, .26)), "linen", dye(("#5d7088", "#cfc9ba", "#9a4a50", "#76856f", "#a9aeb3", "#686b74")[i], "linen"), 9, 18, None, .30, 3.0, rot_y(i * 1.3))

def door(m):
    x, z = 1.0, 2.1; fr = rgb("#8f8878")
    for s in (-1, 1): m.bar((x + s * .455, 1.03, z - .02), (.055, 2.06, .05), "plastic", fr, None, .005, "y", 0, 26, .4)
    m.bar((x, 2.06, z - .02), (.965, .055, .05), "plastic", fr, None, .005, "x", 0, 14, .4); sheet(m, (x + .43, .012, z - .012), (-.86, 0, 0), (0, 2.02, 0), .04, "board", rgb("#7d6852"), (0, 0, .86, 2.02), .38)
    for y in (.42, 1.62): [m.bar((x + dx, y + dy, z - .016), sz, "board", rgb("#6d5a47"), None, .003, ax, 0, 10, .38) for dx, dy, sz, ax in ((0, .22, (.60, .014, .010), "x"), (0, -.22, (.60, .014, .010), "x"), (-.30, 0, (.014, .454, .010), "y"), (.30, 0, (.014, .454, .010), "y"))] if y < 1 else None
    # lever, keypad lock, peephole, chain, closer
    hx = x - .36; smooth_box(m, (hx, 1.00, z - .022), (.045, .17, .012), rgb("#a9a69e"), None, .005, 3, "metal", .25); m.tube([(hx, 1.00, z - .025), (hx, 1.00, z - .065), (hx + .015, 1.00, z - .072), (hx + .12, .997, z - .070)], [.009, .009, .009, .008], 10, "metal", rgb("#b4b1a8"), True, .2)
    smooth_box(m, (hx + .005, 1.24, z - .032), (.075, .19, .036), rgb("#1f2023"), None, .008, 3, grime=.25); card(m, "lock", .058, .094, (hx + .005, 1.255, z - .0506), rot_y(pi), .03); turn(m, [(.0002, .004), (.010, .004), (.013, 0), (.013, -.004)], rgb("#b9a46a"), (x, 1.50 + .18, z - .016), rot_x(-pi / 2), 16, "metal", .2)
    smooth_box(m, (x + .24, 1.965, z - .045), (.20, .045, .045), rgb("#8b8a84"), None, .006, 3, "metal"); m.bar((x + .10, 1.995, z - .075), (.24, .012, .02), "metal", rgb("#8b8a84"), rot_y(.35), .003, "x")
    # the notice, four strips of tape, one coming off
    card(m, "notice", .30, .40, (x, 1.45, z - .0175), rot_y(pi) @ rot_z(-.03), .035, None, .010, rgb("#a83530")); [m.box((x + sx * .135, 1.45 + sy * .195, z - .021 - (.004 if (sx, sy) == (1, -1) else 0)), (.055, .018, .0008), "plastic", rgb("#cfc7a4"), rot_z(sx * sy * .7), .0003, None, 0, 1, .3) for sx in (-1, 1) for sy in (-1, 1)]
    # light under it; the step with its lino, shoes, umbrella
    m.bar((x, .006, z - .010), (.84, .010, .012), "emit", rgb("#ffcf92"), None, .001, "x", 0, 12, .5); r = np.random.default_rng(2)
    for i in range(2): boot(m, (.56 + i * .135, 0, 1.80 + .03 * i), pi + .12 - .30 * i, .27)
    for i in range(2): sneaker(m, (.26 + i * .11, 0, 1.86 - .02 * i), pi - .1 + .25 * i)
    rod(m, [(1.50, .03, 2.03), (1.53, .55, 2.06), (1.535, .80, 2.065)], [.022, .030, .008], rgb("#27303a"), 10); m.tube([(1.535, .80, 2.065), (1.535, .85, 2.065), (1.52, .885, 2.05), (1.49, .885, 2.02), (1.48, .86, 2.01)], .008, 8, "plastic", rgb("#5a3a22"), True, .3)

def boot(m, at, yaw, L):
    lea = dye("#5a4128", "leather", 1.0)
    with m.push(at, rot_y(yaw)):
        a = np.linspace(0, tau, 21); t = np.linspace(0, 1, 13); Q = []
        for u in t:                                                      # rings from toe to heel, then up the shaft
            if u < .62: k = u / .62; w = .040 + .012 * math.sin(k * pi * .9); h = .050 + .045 * k ** 2; z = L * (.5 - k * .72); ring = np.stack([np.cos(a) * w * (1 if k > .02 else .3), .030 + np.maximum(np.sin(a), -.0) * h + np.minimum(np.sin(a), 0) * .004, np.full(21, z)], 1)
            else: k = (u - .62) / .38; ring = np.stack([np.cos(a) * (.046 + .004 * k), .10 + k * .085 + .012 * np.sin(a) * (1 - k), -L * .22 - .012 * k + np.sin(a) * -.052 * (1 if k > 0 else .9)], 1)
            Q.append(ring)
        Q = np.array(Q); m.grid(Q, np.stack([np.repeat((a * .05)[None], len(t), 0), np.repeat((t * .4)[:, None], 21, 1)], 2), "leather", lea, True, .5); m.tris(np.stack([np.repeat(Q[0].mean(0)[None], 20, 0), Q[0][1:], Q[0][:-1]], 1), np.broadcast_to([0, 0, 1.0], (20, 3, 3)), np.zeros((20, 3, 2)), "leather", lea, .5)
        o = np.stack([np.cos(a) * (.052 + .006 * np.sin(a * 1 - .4)), 0 * a, np.sin(a) * L * .52 - .010], 1); S = np.array([o * [1, 0, 1] + [0, y, 0] for y in (.002, .016, .030)]) * [1, 1, 1]; m.grid(S, np.zeros((3, 21, 2)), "plastic", rgb("#2b2119"), True, .7, flip=False); m.grid(S[::-1], np.zeros((3, 21, 2)), "plastic", rgb("#2b2119"), True, .7, flip=False)
        for i in range(6): z = L * (.12 - i * .055); y = .083 + .014 * i ** 1.2; m.tube([(-.022, y - .004, z), (0, y + .006, z - .012), (.022, y - .002, z - .02)], .0022, 4, "linen", dye("#b89a5a", "linen"), False, .4)
        m.tube([(math.cos(q) * .050, .190 + .003 * math.sin(3 * q), -L * .22 - .012 - math.sin(q) * .052) for q in a], .006, 6, "leather", lea * .85, False, .5); P.blob(m, (0, .035, .02), (.10, .03, L * .9), "plastic", rgb("#a79b86"), 6, 14, None, .15, 3, None, .95)

def sneaker(m, at, yaw):
    with m.push(at, rot_y(yaw)):
        a = np.linspace(0, tau, 25); foot = np.stack([np.cos(a) * (.043 + .006 * np.sin(a)), np.sin(a) * .132], 1); S = np.array([[(x * k, y, z * k) for x, z in foot] for y, k in ((.0, .96), (.004, 1.0), (.024, 1.0), (.028, .97))]); m.grid(S, np.zeros((4, 25, 2)), "plastic", rgb("#d4d0c4"), True, .5); T = np.array([[(x * k, y + g * np.clip(-z / .132, 0, 1), z * k2 - .006 * (1 - k)) for x, z in foot] for y, k, k2, g in ((.026, .95, .96, 0), (.050, .90, .88, .02), (.066, .66, .70, .035), (.072, .50, .52, .035))]); m.grid(T, np.stack([np.repeat((a * .05)[None], 4, 0), T[..., 1] * 2], 2), "linen", dye("#5c6a78", "linen"), True, .2); m.grid(T[::-1] * [.96, 1, .96] - [0, .004, 0], np.zeros((4, 25, 2)), "linen", dye("#2b2f36", "linen"), True, .2); [m.tube([(-.02, .064 + .004 * i, .045 - .018 * i), (.02, .064 + .004 * i, .040 - .018 * i)], .0025, 4, "linen", dye("#e8e4d8", "linen"), False, .3) for i in range(5)]

def work_clothes(m):
    """Hard hat and vest on the wall by the door, dusty from the site."""
    m.bar((1.588, 1.72, 1.42), (.018, .07, .74), "oak", tn(1.0), None, .003, "z", 0, 10, .3); [m.tube([(1.578, 1.72, z), (1.535, 1.715, z), (1.52, 1.735, z)], .006, 7, "metal", rgb("#9a9890"), True, .3) for z in (1.12, 1.32, 1.52, 1.72)]
    R = rot_z(.42) @ rot_y(pi / 2); at = np.array([1.475, 1.655, 1.60]); Y_ = rgb("#dfa21e"); a = np.linspace(0, tau, 49); t = np.linspace(0, pi / 2, 14); U, V = np.meshgrid(a, t, indexing="ij"); rib = .006 * np.exp(-((np.abs(np.sin(U)) - .0) / .10) ** 2) * (np.cos(V) > .05) + .004 * np.exp(-((np.abs(np.sin(U)) - .34) / .07) ** 2); rx = .112 + rib; 
    with m.push(at, R):
        Q = np.stack([np.cos(U) * np.cos(V) * (rx + .018), np.sin(V) * (.142 + rib), np.sin(U) * np.cos(V) * rx], 2); m.grid(Q, np.stack([U * .1, V * .1], 2), "plastic", Y_, True, .34, flip=True); m.grid(Q * .97, np.stack([U * .1, V * .1], 2), "plastic", rgb("#b9851c"), True, .5)
        br = lambda k: np.stack([np.cos(a) * (.130 + k * (.016 + .042 * np.clip(np.cos(a), 0, 1) ** 1.5)), -.002 - .008 * k * np.clip(np.cos(a), 0, 1) + 0 * a, np.sin(a) * (.112 + k * .016)], 1); B = np.array([br(0), br(.5), br(1.0), br(1.0) - [0, .004, 0], br(0) - [0, .004, 0]]); m.grid(B, np.zeros((5, 49, 2)), "plastic", Y_, True, .36, flip=False); m.box((.128, .045, 0), (.004, .035, .05), "plastic", rgb("#d8d4c6"), rot_z(.18), .001, None, 0, 1, .4)
        m.tube([(0, -.002, .11), (.05, -.10, .075), (.06, -.14, 0), (.05, -.10, -.075), (0, -.002, -.11)], .0045, 6, "linen", dye("#2f3136", "linen"), False, .2)
    # vest: yellow-green, two grey bands, hung by the collar
    U, V = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(0, 1, 30), indexing="ij"); W = .15 + .10 * np.clip(V * 5, 0, 1) ** .7; f = .020 * np.sin(U * 7.5 + 1.2 * V) * (.2 + V) + .009 * np.sin(U * 17 + 2) * V; band = ((np.abs(V - .52) < .045) | (np.abs(V - .80) < .045))[..., None]; T = np.where(band, dye("#c9cbc6", "linen"), dye("#b9c22e", "linen"))
    m.cloth(np.stack([1.545 - .022 * (1 - np.abs(U) ** 3) - f, 1.70 - .66 * V - .07 * (np.abs(U) ** 1.5) * (1 - V) ** 3, 1.32 + U * W], 2), .004, "linen", tuple(T.reshape(-1, 3)[0]) if False else T, 1, .25); m.cloth(np.stack([1.515 - .02 * (1 - np.abs(U)) - f * .8, 1.70 - .64 * V - .13 * (1 - np.abs(U)) * (1 - V) ** 2 - .05 * (np.abs(U) ** 1.5) * (1 - V) ** 3, 1.32 + np.sign(U) * (.012 + .012 * V + np.abs(U) * (W - .012))], 2)[:20], .004, "linen", T[:20], 1, .25); m.cloth(np.stack([1.515 - .02 * (1 - np.abs(U)) - f * .8, 1.70 - .64 * V - .13 * (1 - np.abs(U)) * (1 - V) ** 2 - .05 * (np.abs(U) ** 1.5) * (1 - V) ** 3, 1.32 + np.sign(U) * (.012 + .012 * V + np.abs(U) * (W - .012))], 2)[21:], .004, "linen", T[21:], 1, .25)
    # work gloves over a hook, a lanyard
    for s in (0, 1): P.blob(m, (1.555, 1.60 - .02 * s, 1.10 + .035 * s), (.035, .19, .085), "linen", dye("#c9c4b4" if s else "#a9543a", "linen"), 9, 14, None, .18, 3, rot_x(.1 - .2 * s), .5)

def laundry(m):
    y, z = 1.545, 1.86; rod(m, [(-1.02, y, z), (-.12, y, z)], .009, rgb("#b9b8b2"), 10, "metal"); [rod(m, [(x, y, z), (x, y + .30, z + .10), (x, 2.40, z + .10)], .004, rgb("#b9b8b2"), 6, "metal") for x in (-.98, -.16)]
    r = np.random.default_rng(5); x = -.93
    for i, (w, h, c) in enumerate(((.20, .62, "#3b4a5c"), (.17, .50, "#cfc8b8"), (.21, .66, "#6d2f34"), (.15, .44, "#7d848a"))):
        n = 23; U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, 18), indexing="ij"); f = r.uniform(0, 6); sh = .55 + .45 * np.clip(V * 6, 0, 1) ** .6; deep = .06 * np.sin(U * 5 + f + V) * V + .025 * np.sin(U * 12 + f) * V
        for s in (-1, 1): m.cloth(np.stack([x + w / 2 + U * .028 + .022 * np.sin(V * 3 + f) + .012 * np.sin(U * 9 + f) * V, y - .045 - h * V - .06 * np.abs(U) ** 1.5 * (1 - V) ** 2, z + U * w * .95 * sh + s * .012 * (1 - U ** 2)], 2), .003, "linen", dye(c, "linen"), 1, .1)
        m.tube([(x + w / 2, y + .010, z), (x + w / 2, y - .02, z), (x + w / 2, y - .05, z - w * .5)], .0022, 5, "metal", rgb("#9a9a98"), False, .3); m.tube([(x + w / 2, y - .02, z), (x + w / 2, y - .05, z + w * .5)], .0022, 5, "metal", rgb("#9a9a98"), False, .3); x += w

HEAT = np.array([-.22, .245, -.38]); HEAT_WAY = unit(np.array([-.60, .10, .79]))
def heater(m):
    """The dish heater he has instead of a gas bill."""
    w = rgb("#d6d3c8"); x, _, z = HEAT; turn(m, [(.0002, 0), (.105, 0), (.110, .008), (.104, .022), (.035, .032), (.014, .045), (.0002, .046)], w, (x, 0, z), segs=32, grime=.35); rod(m, [(x, .03, z), (x, .13, z)], .010, rgb("#a9a79e"), 10, "metal"); f = HEAT_WAY; r = unit(np.cross([0, 1, 0], f)); u = np.cross(f, r); R = np.column_stack([r, f, u])       # y of the turned shape looks at the bed
    with m.push(HEAT, R):
        out = [(.012, -.075), (.055, -.068), (.100, -.040), (.135, .000), (.142, .004), (.142, .010), (.135, .012)]; turn(m, out, w, segs=40, grime=.35); prof = [(.135, .012), (.128, .002), (.095, -.032), (.050, -.058), (.0002, -.064)]; [turn(m, prof[i:i + 2], rgb("#ff5a16", (.010, .020, .045, .10)[i]), segs=40, skin="emit", grime=.16) for i in range(4)]
        turn(m, [(.0002, -.060), (.016, -.058), (.016, .018), (.0002, .020)], rgb("#cfcac0"), segs=16, grime=.5); t = np.linspace(0, 1, 120); m.tube(np.stack([np.cos(t * tau * 7) * .021, -.040 + .052 * t, np.sin(t * tau * 7) * .021], 1), .0032, 6, "emit", rgb("#ff4a0c", .30), True, .5)
        for q in np.linspace(.03, .135, 7): a = np.linspace(0, tau, 41); m.tube(np.stack([np.cos(a) * q, np.full(41, .012 + .028 * (1 - (q / .135) ** 2)), np.sin(a) * q], 1), .0012, 4, "metal", rgb("#c9c7c0"), False, .3)
        for q in np.arange(10) * tau / 10: k = np.linspace(.02, .138, 7); m.tube(np.stack([np.cos(q) * k, .0125 + .028 * (1 - (k / .138) ** 2), np.sin(q) * k], 1), .0014, 4, "metal", rgb("#c9c7c0"), False, .3)
    rod(m, [(x + .02, .02, z - .10), (x + .10, .004, z - .30), (.05, .004, -1.0), (.20, .004, -1.45), (.33, .02, -1.80)], .0030, rgb("#d8d5cb"), 6)

def floor_things(m):
    # rucksack against the desk leg, a tissue or two, a water bottle
    P.blob(m, (-.78, .19, -1.72), (.30, .40, .20), "linen", dye("#39424e", "linen"), 15, 26, lambda D, Q: Q if Q is None else Q, .14, 2.2, rot_x(-.18) @ rot_y(.5), .1); P.blob(m, (-.72, .13, -1.62), (.21, .20, .10), "linen", dye("#313944", "linen"), 10, 18, None, .10, 2.2, rot_x(-.15) @ rot_y(.5), .1); m.tube([(-.86, .36, -1.75), (-.82, .43, -1.74), (-.74, .42, -1.70), (-.72, .36, -1.68)], .008, 6, "linen", dye("#23282f", "linen"), False, .1)
    for s in (0, 1): sneaker(m, (-.45 + .12 * s, .0, .62 + .10 * s), 1.4 + .5 * s) if False else None
    turn(m, [(.0002, 0), (.031, 0), (.033, .01), (.033, .15), (.026, .185), (.013, .20), (.013, .212), (.0002, .212)], rgb("#9db4bd"), (-.52, 0, .20), segs=20, grime=.08); turn(m, [(.015, .206), (.015, .222), (.0002, .223)], rgb("#3a78b0"), (-.52, 0, .20), segs=14); r = np.random.default_rng(3)
    for c in ((.30, .025, -1.30), (.02, .022, -1.10), (.62, .02, -1.12)): m.stone(c, (.055, .045, .05), "plastic", rgb("#dcd8ca"), rot_y(c[0] * 9), 3, .45, .2, .9)
    card(m, "notes_a", .15, .212, (.46, .003, -.62), rot_y(.7) @ rot_x(-pi / 2), .04, None, .005); card(m, "calendar", .235, .31, (1.5935, 1.55, -1.2), rot_y(-pi / 2), .04, None, .004); m.lathe([(.0002, .006), (.005, .005), (.006, 0)], 8, "plastic", rgb("#c43b2e"), (1.592, 1.70, -1.2), rot_z(pi / 2))

# --- light ------------------------------------------------------------------------------------------
def lib():
    so = "/tmp/estate_lights.so"; src = os.path.join(HERE, "lights.cpp")
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.check_call(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", src, "-o", so])
    return ctypes.CDLL(so)

MEAN = {4: (.169, .132, .089), 34: (.652, .600, .483), 40: (.157, .078, .05), 41: (.68, .655, .587), 103: (.45, .42, .36)}
def light(m, direct=24, rays=int(os.environ.get("RAYS", 96)), calm=.05):
    p, n, uv, c, k = m.arrays(); n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); solid = ~np.isin(k[::3], [104, 105, 106]); tri = p.reshape(-1, 9)[solid].astype(np.float32); alb = np.array([MEAN.get(int(q), (1, 1, 1)) for q in k[::3]]) * (c[::3, :3] ** 2 * 4); alb = np.clip(alb[solid], 0, .82).astype(np.float32)
    h = np.array([-.315, TOP + .455, -1.915]); R = rot_z(.18) @ rot_x(-.20); down = lambda a, b: (R @ [a, 0, b]); lamp = h + R @ [0, -.052, 0]
    L = [list(lamp + down(-.02, -.02)) + list(down(.04, 0)) + list(down(0, .04)) + [470, 272, 124, 0, 1],                       # a x b looks down out of the shade
         [-.28, 1.52, -2.105, 1.36, 0, 0, 0, .52, 0, .80, .86, 1.15, 3, 1], [-.28, .97, -2.105, 1.36, 0, 0, 0, .55, 0, 1.0, .88, .98, 3, 1],      # wet sky; the street's light on the clouds of rain
         [1.42, .002, 2.070, -.84, 0, 0, 0, .012, 0, 34, 22, 11.5, 0, 1],                                                                    # the corridor under the door
         [.26, 1.254 - .34 + .01, -1.9165 + .004, .58, 0, 0, 0, .34, 0, .78 * 1.7, .90 * 1.7, 1.12 * 1.7, 1, 1.4]]
    f = m.phone; L.append(list(f[0]) + list(f[1]) + list(f[2]) + [9.0 * 2.6, 10.6 * 2.6, 13.0 * 2.6, 2, 1]); L.append([6.4, 2.05, -9.35, .23, 0, .19, 0, .30, 0, 560, 800, 1230, 3, 1]); r_ = unit(np.cross([0, 1, 0], HEAT_WAY)); u_ = np.cross(HEAT_WAY, r_); L.append(list(HEAT + HEAT_WAY * .045 - (r_ + u_) * .07) + list(r_ * .14) + list(u_ * .14) + [34, 10.5, 2.2, 0, 1.5])
    L[4][1] = TOP + .32 - .17 + .004; L = np.array(L, np.float32)
    key = np.round(np.column_stack([p * 1500, n * 12])).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); pts = (p[first] + n[first] * .0006).astype(np.float32); nr = n[first].astype(np.float32); hull = np.isin(k[first], [4, 100, 107]) & (pts[:, 1] > -.01); pts[hull] = np.clip(pts[hull], [-1.594, .0005, -2.094], [1.594, 2.394, 2.094]); G = 4; out = [np.zeros((len(pts), G, 3), np.float32) for _ in range(2)]
    fp = lambda a: np.ascontiguousarray(a, np.float32).ctypes.data_as(ctypes.POINTER(ctypes.c_float)); tri = np.ascontiguousarray(tri); print(len(tri), "tris", len(pts), "points", flush=True)
    for o, (d_, r_, b_) in zip(out, ((direct, 0, 0), (0, rays, 4))): lib().lights(fp(tri), len(tri), fp(alb), fp(pts), fp(nr), len(pts), fp(L), len(L), G, d_, r_, b_, o.ctypes.data_as(ctypes.POINTER(ctypes.c_float)))
    from scipy.spatial import cKDTree                                                            # the bounced part is soft; even out its grain
    T = cKDTree(pts); soft = out[1].reshape(len(pts), -1); d_, j = T.query(pts, k=16, distance_upper_bound=.12, workers=-1); ok = np.isfinite(d_); near = np.where(ok[..., None], soft[np.where(ok, j, 0)], np.nan); near[(nr[np.where(ok, j, 0)] * nr[:, None]).sum(2) < .5] = np.nan; mid_ = np.nanmedian(near, 1); mid_ = np.where(np.isfinite(mid_), mid_, soft); soft = np.minimum(soft, mid_ * 1.35 + 1e-4)       # single bright specks go
    wide = np.isin(k[first], [100, 107])                                                        # bare wall and ceiling have nothing small on them
    for reach in (np.where(wide, .15, calm), np.where(wide, .11, calm * .7)): d_, j = T.query(pts, k=28, distance_upper_bound=.3, workers=-1); reach = reach[:, None]; ok = np.isfinite(d_); j = np.where(ok, j, 0); w = np.where(ok, np.exp(-(np.where(ok, d_, 0) / reach) ** 2), 0) * np.clip((nr[j] * nr[:, None]).sum(2), 0, 1) ** 3 + 1e-9; soft = (soft[j] * w[..., None]).sum(1) / w.sum(1)[:, None]
    e = out[0] + soft.reshape(out[1].shape); return p, n, uv, c, k, e[inv]

def write(name, m):
    p, n, uv, c, k, e = light(m); col = np.round(np.column_stack([np.clip(c[:, :3], 0, 1), k / 255]) * 255).astype(np.uint8); scr = e[:, 1] @ np.array([.3, .4, .3]) / (np.array([.78, .90, 1.12]) @ [.3, .4, .3]); win = e[:, 3] @ np.array([1, 1, 1.]) / 2.85; ph = e[:, 2] @ np.array([.3, .4, .3]) / (np.array([9., 10.6, 13.]) @ [.3, .4, .3])
    a = np.column_stack([e[:, 0], scr]).astype(np.float16); b = np.column_stack([ph * 9, np.clip(c[:, 3], 0, 1), win, 0 * ph]).astype(np.float16)
    row = np.column_stack([np.round(p * 5000), np.round(n * 100), np.round(uv * 4096), col, np.round(a * 2000), np.round(b * 500)]).astype(np.int64); _, first, inv = np.unique(row, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1).astype("<i4"); os.makedirs(E.RAW, exist_ok=True)
    with open(f"{E.RAW}/{name}.half", "wb") as f:
        h = json.dumps({"verts": int(len(first)), "index": int(len(inv)), "phone": [list(map(float, q)) for q in m.phone]}).encode(); f.write(np.uint32(len(h)).tobytes()); f.write(h); [f.write(q[first].astype("<f4").tobytes()) for q in (p, n, uv)]; f.write(col[first].tobytes()); f.write(a[first].astype("<f2").tobytes()); f.write(b[first].astype("<f2").tobytes()); f.write(inv.reshape(-1, 3)[:, ::-1].astype("<i4").tobytes())
    print(name, len(p) // 3, "tris", len(first), "verts")

def build():
    m = Mesh(5); KEEP = P.KEEP["oak"]; P.KEEP["oak"] = 1.0; n = []
    for f in (shell, desk, chair, bed, fridge, door, work_clothes, laundry, heater, floor_things): a = m.count(); f(m); n.append((f.__name__, m.count() - a))
    print(n); P.KEEP["oak"] = KEEP; p, _, _, _, k = m.arrays(); q = p[k == 106]; lo = q; c = q.mean(0); m.phone = None
    # the phone's glass as a light: its corner and two edges, so that a x b points up
    sh = q.reshape(-1, 3); x = sh[np.argmin(sh @ [math.cos(.3), 0, -math.sin(.3)])]; nrm = np.cross(*(np.diff(q[:3], axis=0))); nrm = unit(nrm); nrm = nrm if nrm[1] > 0 else -nrm; f = unit(np.array([math.sin(.3), 0, math.cos(.3)]) - nrm * nrm.dot([math.sin(.3), 0, math.cos(.3)])); r = np.cross(f, nrm); c = c + nrm * .001; m.phone = (c - r * .0345 - f * .0735, f * .147, -r * -.069) if np.cross(f, r) @ nrm > 0 else (c - r * .0345 - f * .0735, r * .069, f * .147)
    assert np.cross(m.phone[1], m.phone[2]) @ nrm > 0; return m

if __name__ == "__main__": write("suho_room", build())
