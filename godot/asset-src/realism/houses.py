"""The outsides of the estate's houses.

    /opt/bpyenv/bin/python asset-src/realism/houses.py [name,name]      -> .raw files, see estate_kit.py

House frame as in frontera.gd: middle of the floor at the origin, front door in the +Z wall,
walls centred on x=±w/2 and z=±d/2, .32 thick, storeys of 3.6 m, a gable to the street.
Each house becomes four meshes:
    <id>_out    walls, timbers, windows, roof: near
    <id>_far    the same in a few hundred triangles
    <id>_shade  casts the shadow (cheap, and lets the sun in by the windows)
    <id>_in     the furnished room (interiors.py), drawn only close by
"""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from estate_kit import noise3, rot_x, rot_y, rot_z, unit
import props as P, interiors as I, roomlight as RL
from props import Mesh, tn, vary, dye, pi, tau, BLUE, RED, GREEN, GOLD, CREAM

UP = np.array([0, 1.0, 0])
STOREY = 3.6
FACES = {"+z": (np.array([1.0, 0, 0]), np.array([0, 0, 1.0])), "-z": (np.array([-1.0, 0, 0]), np.array([0, 0, -1.0])),
         "+x": (np.array([0, 0, -1.0]), np.array([1.0, 0, 0])), "-x": (np.array([0, 0, 1.0]), np.array([-1.0, 0, 0]))}


class Shell:
    def __init__(s, kind, w, d, seed=0, floors=2, fine=True, style="frame", jetty=0.0, roof="clay", paint=GREEN, chimney="brick",
                 plaster=None, base="rubble", ground="frame", hood=True, thatch_wall=None, beam_v=.98, shutters=True, gable="frame", rise=None, over=.70, windows=True):
        s.kind, s.w, s.d, s.seed, s.floors, s.fine = kind, w, d, seed, floors, fine; s.unit = False
        s.x, s.z, s.h = w / 2, d / 2, floors * STOREY
        s.rise = min(4.8, w * .43) if rise is None else rise
        s.style, s.jetty, s.roof, s.paint, s.stack, s.ground = style, jetty, roof, paint, chimney, ground
        s.base, s.hood, s.bv, s.shutters, s.gable_, s.over = base, hood, beam_v, shutters, gable, over
        s.door = I.door_half(kind)
        s.m = Mesh(seed * 31 + 5); s.shade = Mesh(1); s.rng = np.random.default_rng(seed + 100)
        s.plaster = plaster or "plaster"
        s.wins = I.windows(kind, s.x, s.z, floors, 1e9) if windows else []
        s.roofs, s.units, s.occ = [], [], Mesh(2)      # slopes laid by tiles.gdshader, windows shared by all houses, and their stand-ins for the bake

    # --- small helpers ----------------------------------------------------------------
    def half(s, face): return s.x if face[1] == "z" else s.z
    def push_out(s, face, floor): return s.jetty if face == "+z" and floor > 0 else 0.0
    def pt(s, face, a, y, out=0.0, floor=0):
        """Point on a wall: a to the right as you look at the house, y up, out from the wall's middle."""
        r, n = FACES[face]; k = (s.z if face[1] == "z" else s.x) + s.push_out(face, floor) + out
        return r * a + UP * y + n * k
    def rot(s, face): r, n = FACES[face]; return np.column_stack([r, UP, n])

    def tim(s, a, b, w=.2, t=.12, n=None, v=None, rough=.014, step=1.3, grime=.12, bevel=.02):
        """A timber from a to b; w its face, t its depth along n."""
        a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a)
        if L < .05: return
        z = (b - a) / L; n = np.array([0, 0, 1.0]) if n is None else np.asarray(n, float); y = unit(n - z * (n @ z)); x = np.cross(y, z); R = np.column_stack([x, y, z])
        tint = vary(s.m, s.bv if v is None else v, .22)
        if s.fine: s.m.bar((a + b) / 2, (w, t, L), "oak", tint, R, bevel, "z", rough, max(1, round(L / step)), grime)
        else: s.m.slab((a + b) / 2, (w, t, L), "oak", tint, R, "z", grime, open=("-y", "+z", "-z"))

    def sheet(s, face, a0, a1, y0, y1, out, holes=(), skin="plaster", tint=None, floor=0, rough=.022, step=.7, dirt=.5, top_dirt=.25, top=None):
        """Wall surface between timbers, uneven, with holes (a, y, w, h). top(a) may cut it to a gable."""
        if not s.fine: step, rough = 50, 0
        r, n = FACES[face]
        cut = lambda lo, hi, marks: sorted({round(v, 4) for v in [lo, hi] + [q for q in marks if lo < q < hi]})
        A = cut(a0, a1, [h[0] + e * h[2] / 2 for h in holes for e in (-1, 1)]); Y = cut(y0, y1, [h[1] + e * h[3] / 2 for h in holes for e in (-1, 1)] + ([y0 + .35, y0 + 1.0] if s.fine else []))
        if top is not None: A = sorted(set(A) | {0.0})
        def fill(L):
            o = [L[0]]
            for a, b in zip(L[:-1], L[1:]): k = max(1, round((b - a) / step)); o += list(np.linspace(a, b, k + 1)[1:])
            return np.array(o)
        A, Y = fill(A), fill(Y); U, V = np.meshgrid(A, Y, indexing="ij")
        if top is not None: V = np.minimum(V, np.vectorize(top)(U))
        q = np.stack([U.ravel(), V.ravel(), np.full(U.size, a0 * 3.1 + s.seed)], 1); D = (noise3(q, .8, s.seed + 9) * .7 + noise3(q, 2.4, s.seed + 11) * .3).reshape(U.shape) * rough
        k = (s.z if face[1] == "z" else s.x) + s.push_out(face, floor) + out
        Q = U[..., None] * r + V[..., None] * UP + (k + D)[..., None] * n; N = np.broadcast_to(n, Q.shape)
        if s.fine and rough:
            du = np.gradient(Q, axis=0) if len(A) > 1 else 0; dv = np.gradient(Q, axis=1); N = np.cross(du, dv); N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9); N[(N @ n) < .2] = n
        g = np.clip(1 - (V - y0) / 1.0, 0, 1) * dirt + np.clip((V - y1 + .8) / .8, 0, 1) * top_dirt
        for h in holes: g = g + .35 * np.exp(-((U - h[0]) / (h[2] * .5)) ** 4) * np.clip(1 - (h[1] - h[3] / 2 - V) / .9, 0, 1) * (V <= h[1] - h[3] / 2 + .01)
        T = np.broadcast_to(tn(1.0) if tint is None else np.asarray(tint, float), Q.shape)
        ca, cy = (A[:-1] + A[1:]) / 2, (Y[:-1] + Y[1:]) / 2; keep = np.ones((len(ca), len(cy)), bool)
        for h in holes: keep &= ~((np.abs(ca - h[0]) < h[2] / 2)[:, None] & (np.abs(cy - h[1]) < h[3] / 2)[None])
        f = lambda X: np.stack([X[:-1, :-1], X[1:, :-1], X[1:, 1:], X[:-1, 1:]], 2)[keep]
        off = s.rng.random(2) * 3 if skin in ("plaster", "plaster_worn") else np.zeros(2)
        qq, nn, tt, uv, gg = f(Q), f(N), f(T), f(np.stack([U + (0 if face[1] == "z" else .8) + off[0], -V + off[1]], 2)), f(g[..., None])
        for i in ([0, 1, 2], [0, 2, 3]):
            p3 = qq[:, i]; ok = np.linalg.norm(np.cross(p3[:, 1] - p3[:, 0], p3[:, 2] - p3[:, 0]), axis=1) > 1e-6
            s.m.tris(p3[ok], nn[:, i][ok], uv[:, i][ok], skin, tt[:, i][ok].reshape(-1, 3), np.clip(gg[:, i, 0][ok], 0, 1))

    # --- parts --------------------------------------------------------------------------
    def plinth(s, h=.58, out=.26, skin=None):
        """Field-stone footing that leans out and goes into the ground."""
        skin = skin or s.base; m = s.m
        for face in FACES:
            L = s.half(face) + out; r, n = FACES[face]; k = s.z if face[1] == "z" else s.x
            for a0, a1 in (((-L, -s.door - .10), (s.door + .10, L)) if face == "+z" else ((-L, L),)):
                nA = max(2, round((a1 - a0) / .32)) + 1 if s.fine else 2; A = np.linspace(a0, a1, nA)
                rows = [(-.45, out + .06), (0.0, out + .05), (.22, out + .03), (h - .08, out), (h, out - .03), (h + .02, .05)] if s.fine else [(-.45, out + .05), (h, out), (h + .02, .05)]
                Q = np.zeros((nA, len(rows), 3)); G = np.zeros((nA, len(rows)))
                for j, (y, o) in enumerate(rows):
                    q = np.stack([A, np.full(nA, y * 2.0), np.full(nA, k)], 1); bump = noise3(q, 2.6, s.seed + 21) * .035 if s.fine and j < len(rows) - 1 else 0; lift = noise3(q, 1.7, s.seed + 22) * .035 if s.fine and 0 < j < len(rows) - 1 else 0
                    Q[:, j] = A[:, None] * r + (y + lift * np.ones(nA))[:, None] * UP + (k + o + bump * np.ones(nA))[:, None] * n; G[:, j] = np.clip(.95 - y * 1.1, .15, .95)
                run = np.array([0] + list(np.cumsum([math.hypot(rows[i + 1][0] - rows[i][0], rows[i + 1][1] - rows[i][1]) for i in range(len(rows) - 1)])))
                U, V = np.meshgrid(A + k, -run, indexing="ij"); m.grid(Q, np.stack([U, V], 2), skin, tn(.92), True, G)
        for q in (-1, 1): m.slab((q * (s.door + .06), h / 2 - .1, s.z + .08), (.1, h + .2, .36), "cut", vary(m, .8), grime=.6, open=("-y", "-z"))
        if s.fine: m.stone((0, -.02, s.z + .34), (2 * s.door + .3, .16, .62), "gravel", np.clip(np.array(vary(m, 1.7)), 0, 1), None, 4, .04, .93, .25)       # a doorstep hollowed by boots
        else: m.slab((0, -.01, s.z + .34), (2 * s.door + .3, .13, .6), "gravel", tn(1.7), open=("-y",))

    def window(s, w, open_to_room=False, stone=False):
        """Oak casement with leaded panes, a dripping sill and shutters hooked back."""
        face, a, y, ww, hh = w; fl = 0 if y < 3.6 else 1 if y < 7.2 else 2; m = s.m; r, n = FACES[face]; at = s.pt(face, a, y, 0, fl); R = s.rot(face); one = .5 * math.sqrt(.55 + .9 * s.rng.random())
        W, H = ww - .06, hh - .06
        s.shade_hole.append((face, a, y, W - .1, H - .1, fl))
        if s.fine and not s.unit:
            id_ = "win_%s_%s" % ("stone" if stone else "oak" if s.shutters else "plain", "a" if ww < 1.5 else "b"); A, b = m.stack[-1]; s.units.append([id_, [*(A @ (at)) + b, math.atan2(*(A @ R[:, 2])[[0, 2]])]])
            o = s.occ
            with o.push(at, R):
                o.slab((0, -H / 2 - .05, .20), (W + .26, .09, .32)); o.slab((0, H / 2 + .07, .14), (W + .2, .14, .2)); o.slab((0, 0, .06), (W, H, .02))
                if s.shutters and not stone: [o.slab((e * (W / 2 + .07 + W / 4), 0, .24), (W / 2, H, .04), rot=rot_y(-.3 * e)) for e in (-1, 1)]
            return
        with m.push(at, R):
            # glass, one tint a window so that rooms light up one by one
            m.slab((0, 0, .05), (W - .12, H - .12, .012), "glass_out", (one, one, one), open=("-z", "+x", "-x", "+y", "-y"))
            if open_to_room: m.slab((0, 0, .03), (W - .06, H - .06, .012), "glass_in", (one, one, one), open=("+z", "+x", "-x", "+y", "-y"))
            fr = lambda c, sz, v=.62: (m.bar(c, sz, "oak", vary(m, v), None, .014, None, .004, 1, .1) if s.fine else m.slab(c, sz, "oak", vary(m, v), open=("-z",)))
            t = .10
            for e in (-1, 1): fr((e * (W / 2 - t / 2), 0, .10), (t, H, .16)); fr((0, e * (H / 2 - t / 2), .10), (W, t, .16))
            fr((0, 0, .09), (.085, H - .1, .11)); fr((0, .16, .085), (W - .1, .06, .09))
            if s.fine:
                # lining of the hole, back to the plaster
                for e in (-1, 1):
                    if stone: m.box((e * (W / 2 + .11), 0, .10), (.22, H + .3, .24), "cut", vary(m, 1.05), None, .02, "y", .008, 3, .2)
                if stone: m.box((0, H / 2 + .15, .12), (W + .56, .28, .28), "cut", vary(m, 1.0), None, .025, "x", .01, 3, .3)
                m.box((0, -H / 2 - .05, .20), (W + .26, .09, .34), "cut" if stone else "oak", vary(m, 1.0 if stone else .7), rot_x(.10), .018, "x", .006, 2, .35)
                if not stone: m.box((0, H / 2 + .07, .16), (W + .22, .14, .22), "oak", vary(m, .6), None, .018, "x", .006, 2, .15)
            else: m.slab((0, -H / 2 - .05, .20), (W + .26, .09, .32), "cut" if stone else "oak", tn(.9), open=("-z", "+x", "-x"))
            if s.shutters and not stone:
                for e in (-1, 1): s.shutter(e, W, H)

    def shutter(s, e, W, H):
        m = s.m; sw = W / 2 - .02; ang = (.16 + s.rng.random() * .30) * e if s.fine else .12 * e; tilt = s.rng.normal(0, .012) if s.fine else 0; col = dye(s.paint, "paint", s.rng.uniform(.85, 1.1)) if not s.unit else dye("#ffffff", "paint", .62); hinge = np.array([e * (W / 2 + .07), 0, .19])
        with m.push(hinge, rot_y(-ang) @ rot_z(tilt)):
            if not s.fine: m.slab((e * sw / 2, 0, .02), (sw, H, .04), "paint", col, None, "y", .2, open=("-z",)); return
            k = 3
            for i in range(k):
                b = sw / k; dy = s.rng.uniform(-.008, .008); m.bar((e * (b * (i + .5)), dy, .02), (b - .007, H - .02 + dy, .028), "paint", np.clip(col * s.rng.uniform(.92, 1.06), 0, 1), None, .006, "y", .003, 1, .22)
            for yy in (-H * .32, H * .32):
                m.slab((e * sw / 2, yy, .046), (sw - .05, .085, .024), "paint", col * .93, None, "x", .25, open=("-z",)); m.slab((e * sw * .36, yy, .061), (sw * .7, .032, .006), "iron", vary(m, .7), None, "x", open=("-z",))
                m.lathe([(.016, -.05), (.016, .05)], 6, "iron", vary(m, .6), (0, yy, .03))
            m.slab((e * (sw - .05), -H / 2 - .02, .06), (.02, .1, .02), "iron", vary(m, .6), open=("-z",))

    def doorway(s):
        """Frame, open plank leaves turned into the room, and a little roof over the step."""
        m, d, z = s.m, s.door, s.z; top = 2.85
        for e in (-1, 1):
            if s.fine: m.beam((e * (d + .10), 0, z + .06), (e * (d + .10), top, z + .06), .24, .44, tint=vary(m, .55), rough=.012, step=.7, bevel=.03, up=(0, 0, 1), grime=.25)
            else: m.slab((e * (d + .1), top / 2, z + .06), (.24, top, .44), "oak", vary(m, .55), None, "y", .2, open=("+y", "-y"))
            # the leaf stands open along +-x = d-.1, from the frame inwards
            with m.push((e * (d - .10), 1.38, z - 1.02)):
                L, H = 1.76, 2.58; k = 5
                for i in range(k if s.fine else 1):
                    b = L / (k if s.fine else 1); m.slab((0, 0, -L / 2 + b * (i + .5)), (.055, H, b - (.008 if s.fine else 0)), "oak", vary(m, .72), None, "y", .15) if not s.fine else m.bar((s.rng.uniform(-.003, .003), 0, -L / 2 + b * (i + .5)), (.055, H, b - .008), "oak", vary(m, .74), None, .008, "y", .003, 1, .18)
                if s.fine:
                    for yy in (-.92, .0, .92):
                        for q in (-1, 1): m.slab((q * .032, yy, .04), (.010, .055, L * .84), "iron", vary(m, .7), None, "z")
                    P.hoop(m, .06, 0, .014, .012, "iron", vary(m, .7), 10, (-e * .05, -.05, -L * .36)) if False else m.tube([(-e * .045, -.02 + .07 * math.cos(q), -L * .36 + .07 * math.sin(q)) for q in np.linspace(0, tau, 11)], .008, 5, "iron", vary(m, .7), caps=False)
                else: m.slab((0, 0, 0), (.06, H, L), "oak", vary(m, .7), None, "y")
        if s.fine: m.beam((-d - .32, top + .11, z + .07), (d + .32, top + .11, z + .07), .46, .26, tint=vary(m, .5), rough=.016, step=.8, bevel=.03, up=(0, 1, 0))
        else: m.slab((0, top + .11, z + .07), (2 * d + .64, .26, .46), "oak", vary(m, .5), open=("-z",))
        if s.hood:
            y0, out, half = 3.42, 1.05, d + .62
            for e in (-1, 1):
                s.tim((e * (half - .12), y0 + .02, z + .10), (e * (half - .12), y0 - .30, z + out), .10, .10, (0, 1, 0)); s.tim((e * (half - .12), 2.45, z + .22), (e * (half - .12), y0 - .22, z + out - .15), .09, .09, (0, 1, 0))
                if s.fine: s.tim((e * (half - .12), 2.36, z + .2), (e * (half - .12), y0 - .02, z + .2), .10, .10)
            s.tim((-half, y0 - .30, z + out - .04), (half, y0 - .30, z + out - .04), .10, .09, (0, 1, 0))
            s.cover((-half, y0 + .10, z + .12), (half, y0 + .10, z + .12), (0, -.44, out + .06), kind="shingle", lap=.15, width=.13)

    def cover(s, a, b, down, kind=None, lap=.26, width=.24, sag=0.0, seed=0, skip=(), lean=None, clip=None):
        """Lay courses of tiles on a slope: ridge from a to b, `down` leads from the ridge to the eave.
        clip = (r, k): only tiles with |u - L/2| < r + k v are laid (hips); sag dips the middle.
        Near houses get their tiles from tiles.gdshader, one by one, at no cost in megabytes."""
        kind = kind or s.roof; m = s.m; a, b, down = (np.asarray(q, float) for q in (a, b, down)); L = np.linalg.norm(b - a); S = np.linalg.norm(down); u = (b - a) / L; v = down / S; n = np.cross(v, u); n = n if n[1] > 0 else -n
        dip = lambda U, V: -sag * np.sin(np.clip(U / L, 0, 1) * pi) * (1 - .35 * V / S) + (noise3(np.stack([U, V, np.full_like(U, s.seed + seed * 3.0)], 1), .55, s.seed + 40) * .035 if s.fine else 0)
        if not s.fine or kind == "plain":
            far = {"clay": ("roof", np.array(tn(1.0)) * [1.12, .86, .74]), "slate": ("roof", np.array(tn(.62)) * [.86, 1.0, 1.16]), "shingle": ("boards", tn(.7))}[kind]
            if clip is not None:
                r, k = clip; e = r + k * S; q = [a + u * (L / 2 - r), a + u * (L / 2 + r), a + u * min(L / 2 + e, L) + down, a + u * max(L / 2 - e, 0) + down]; q = [w + n * .04 for w in q]
                if r < .02: q = [q[0], q[2], q[3]]; uv = [(L / 2, 0), (L / 2 + e, S), (L / 2 - e, S)]
                else: uv = [(L / 2 - r, 0), (L / 2 + r, 0), (L / 2 + e, S), (L / 2 - e, S)]
                T = np.array([[uv[0], uv[i], uv[i + 1]] for i in range(1, len(uv) - 1)], float)
                f = np.cross(q[1] - q[0], q[2] - q[0]) @ n < 0; m.flat(q, n, far[0], far[1], T[:, ::-1] if f else T, .25); return
            k = 5 if sag else 1; U = np.linspace(0, L, k + 1); G = np.zeros((k + 1, 2, 3))
            for i, uu in enumerate(U):
                for j, vv in enumerate((0, S)): G[i, j] = a + u * uu + v * vv + n * (.04 + dip(np.array([uu]), np.array([vv]))[0])
            uv = np.stack(np.meshgrid(U, [0, S], indexing="ij"), 2); flip = np.cross(u, v) @ n < 0
            m.grid(G, uv, far[0], far[1], True, .25, flip=flip)
            # the thick edge at the eave
            e0, e1 = a + down, b + down; m.flat([e0 + n * .04, e1 + n * .04, e1 - n * .05, e0 - n * .05], v, "oak", tn(.5)); return
        # boards under the tiles
        bd = [a, b, b + down, a + down]
        if clip is not None: r, k = clip; e = min(r + k * S, L / 2); bd = [a + u * (L / 2 - r), a + u * (L / 2 + r), a + u * (L / 2 + e) + down, a + u * (L / 2 - e) + down]; bd = bd[1:] if r < .02 else bd
        m.flat([q - n * .035 for q in bd], -n, "boards", tn(.6)); m.flat([q - n * .01 for q in bd], n, "oak", tn(.22))
        A, t = m.stack[-1]; q = lambda w: [round(float(x), 4) for x in w]
        s.roofs.append({"a": q(A @ a + t), "b": q(A @ b + t), "down": q(A @ down), "kind": ["clay", "slate", "shingle"].index(kind), "lap": lap, "width": width, "sag": float(sag), "seed": float(s.seed * 7 + seed), "hip": list(map(float, clip)) if clip is not None else [0, 0]})

    def ridge(s, a, b, sag=0.0, r=.13):
        """Half-round caps along the top."""
        m = s.m; a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); u = (b - a) / L; side = unit(np.cross(u, UP)); dip = lambda t: -sag * math.sin(min(max(t / L, 0), 1) * pi); skin = "slate" if s.roof == "slate" else "clay"
        if not s.fine: m.slab((a + b) / 2 + UP * (.05 - sag * .6), (.26, .12, L), skin, tn(.8), np.column_stack([side, UP, u]), "z", .3, open=("-y",)); return
        n = round(L / .40)
        for i in range(n):
            t0, t1 = L * i / n, L * (i + 1.08) / n; ang = np.linspace(-.1, pi + .1, 7); q = s.rng.normal(0, .006); G = np.stack([[a + u * t + UP * (dip(t) + .0 + q + (.012 if t == t1 else 0)) + side * math.cos(w) * r + UP * math.sin(w) * r * .85 for w in ang] for t in (t0, t1)]); U = np.stack(np.meshgrid([t0, t1], ang * r, indexing="ij"), 2); m.grid(G, U, skin, vary(m, .95, .3, .05), True, .35, flip=True)
            m.tube([a + u * (t1 - .03) + UP * dip(t1), a + u * t1 + UP * dip(t1)], .02, 3, skin, tn(.5)) if False else None

    def chimney_(s, at=None, top=None, size=(.84, .94), pots=2):
        m = s.m; x, z, h, rise = s.x, s.z, s.h, s.rise; at = at or (x * .56, -z * .47); top = top or h + rise * 1.13 + .12; y0 = h + rise * (1 - abs(at[0]) / (x + .5)) - 1.0; w, d = size; skin = "brick" if s.stack == "brick" else "rubble"
        if s.fine:
            m.box((at[0], (y0 + top) / 2, at[1]), (w, top - y0, d), skin, tn(.9), None, .02, "x", .012, 2, .35)
            for i, (e, hh) in enumerate(((.06, .10), (.12, .10), (.03, .09))): m.box((at[0], top + .05 + i * .10, at[1]), (w + e * 2, hh, d + e * 2), skin if i < 2 else "cut", tn(.8 if i < 2 else .9), None, .015, "x", .008, 2, .5)
            m.box((at[0], y0 + 1.05 - .05, at[1]), (w + .16, .5, d + .16), "iron", tn(.75), None, .02, "x", .01, 1, .3)
            for i in range(pots): m.lathe([(.13, 0), (.15, .06), (.115, .12), (.10, .42), (.13, .46), (.13, .52), (.10, .53), (.09, .30), (.0, .30)], 10, "clay", vary(m, .8), (at[0], top + .29, at[1] + (i - (pots - 1) / 2) * .42), grime=.55)
        else: m.slab((at[0], (y0 + top) / 2, at[1]), (w, top - y0, d), skin, tn(.9), None, "x", .3, open=("-y",)); m.slab((at[0], top + .12, at[1]), (w + .2, .24, d + .2), skin, tn(.75), None, "x", .4)
        s.shade.slab((at[0], (y0 + top + .5) / 2, at[1]), (w, top + .5 - y0, d))
        s.smoke = (at[0], top + .8, at[1])

    # --- walls ----------------------------------------------------------------------------
    def storey(s, face, f, stone=False, infill=None):
        """One wall of one storey: frame and plaster, or stone."""
        L = s.half(face); y0, y1 = f * STOREY + (.55 if f == 0 else .02), (f + 1) * STOREY; fl = f; m = s.m
        wins = [w for w in s.wins if w[0] == face and f * STOREY < w[2] < (f + 1) * STOREY]; r, n = FACES[face]
        # frontera counts along +x or +z; a runs to the viewer's right
        sign = float(r @ (np.array([1, 0, 0]) if face[1] == "z" else np.array([0, 0, 1]))); wins = [[w[0], w[1] * sign, *w[2:]] for w in wins]
        door = face == "+z" and f == 0; holes = [(w[1], w[2], w[3], w[4]) for w in wins] + ([(0, 1.42, 2 * s.door, 2.86)] if door else [])
        open_ = I.openings(s.kind, s.x, s.z, s.h, s.floors, s.seed)
        for w in wins: s.window(w, any(o[0] == face and abs(o[1] * sign - w[1]) < .05 and abs(o[2] - w[2]) < .05 for o in open_), stone)
        if stone:
            out = .17; s.sheet(face, -L - .16, L + .16, y0 - (.0 if f else .2), y1, out, [(h[0], h[1], h[2] + (.0 if h[2] > 2.2 else .0), h[3]) for h in holes], s.stone_skin, tn(1.0), fl, .035, .6, .55, .2)
            if s.fine:                                          # dressed corners, long and short
                k = round((y1 - y0 + (.0 if f else .2)) / .40)
                for e in (-1, 1):
                    for i in range(k):
                        q = .62 if i % 2 else .36; hh = (y1 - y0) / k; m.box(s.pt(face, e * (L + .19 - q / 2), y0 + hh * (i + .5), .13, fl), (q, hh - .015, .18), "cut", vary(m, 1.15, .22), s.rot(face), .025, "x", .010, 1, .3)
            return
        infill = infill or s.plaster; lines = {round(-L + .02, 3), round(L - .02, 3)}
        for h in holes: lines |= {round(h[0] - h[2] / 2 - .10, 3), round(h[0] + h[2] / 2 + .10, 3)}
        lines = sorted(lines); posts = [lines[0]]
        close = .62 if s.style == "close" and f > 0 and face == "+z" else 1.55
        for a, b in zip(lines[:-1], lines[1:]):
            hole = any(abs((a + b) / 2 - h[0]) < .02 + h[2] / 2 for h in holes)
            if not hole and b - a > close * 1.25: k = round((b - a) / close); posts += list(np.linspace(a, b, k + 1)[1:-1])
            posts.append(b)
        gone = lambda p: door and abs(p) < s.door + .25
        posts = [p for i, p in enumerate(posts) if i == 0 or p - posts[i - 1] > .14]
        # plaster panels, one sheet a storey, a worn one here and there
        s.sheet(face, -L - .1, L + .1, y0 - .1, y1, .115, holes, infill, None, fl)
        ny = lambda a, y, o=.155: s.pt(face, a, y, o, fl)
        for p in posts:
            if gone(p): continue
            corner = abs(abs(p) - L) < .1; s.tim(ny(p, y0), ny(p, y1), .30 if corner else s.rng.uniform(.15, .20), .15, n, s.bv * s.rng.uniform(.85, 1.15))
        gaps = [(-L, -s.door - .2), (s.door + .2, L)] if door else [(-L, L)]
        for a, b in gaps:
            if f == 0: s.tim(ny(a, y0 + .06, .17), ny(b, y0 + .06, .17), .22, .19, n)
        s.tim(ny(-L - .12, y1 - .10, .17), ny(L + .12, y1 - .10, .17), .24, .20, n, s.bv * .9)
        # rails and braces, bay by bay
        for a, b in zip(posts[:-1], posts[1:]):
            c = (a + b) / 2
            if gone(c) or b - a < .3: continue
            h = next((h for h in holes if abs(h[0] - c) < .15), None)
            if h:
                lo, hi = h[1] - h[3] / 2, h[1] + h[3] / 2
                s.tim(ny(a, lo - .10), ny(b, lo - .10), .16, .14, n)
                if y1 - hi > .5: s.tim(ny(a, hi + .10), ny(b, hi + .10), .15, .14, n)
                if lo - y0 > .7 and b - a > 1.0 and s.style != "plain":
                    if (int(abs(h[0]) * 3) + f + s.seed) % 3: s.tim(ny(a, y0 + .1, .145), ny(b, lo - .16, .145), .13, .13, n); s.tim(ny(a, lo - .16, .14), ny(b, y0 + .1, .14), .13, .13, n)
                    else: s.tim(ny(c, y0 + .1), ny(c, lo - .14), .13, .13, n)
                continue
            if s.style == "square" or (b - a > .9 and (face[1] == "x" or f == 0)): s.tim(ny(a, (y0 + y1) / 2), ny(b, (y0 + y1) / 2), .15, .14, n)
            end = abs(a + L) < .12 or abs(b - L) < .12
            if end and s.style in ("brace", "square") and b - a > .8:
                e = 1 if a < -L + .2 else -1; p0, p1 = (a, b) if e > 0 else (b, a); mid = (y0 + y1) / 2; pts = [ny(p0 + (p1 - p0) * t, y1 - .15 - (y1 - y0 - .3) * (t ** (1.5 if s.style == "brace" else 1.0)), .145) for t in ((0, .35, .7, 1) if s.fine else (0, 1))]
                for q0, q1 in zip(pts[:-1], pts[1:]): s.tim(q0, q1 + (q1 - q0) * .03, .17, .13, n, s.bv * 1.05)

    def jetty_(s):
        """Joist ends and a moulded beam carrying the upper storey out over the street."""
        if s.jetty <= 0: return
        L = s.x; y = STOREY; m = s.m; k = round(2 * L / .62)
        for i in range(k + 1): a = -L + .08 + (2 * L - .16) * i / k; m.beam((a, y - .02, s.z - .1), (a, y - .02, s.z + s.jetty + .20), .15, .19, tint=vary(m, s.bv), rough=.01, step=2, bevel=.02) if s.fine else m.slab((a, y - .02, s.z + s.jetty * .5 + .1), (.15, .19, s.jetty + .2), "oak", vary(m, s.bv), open=("-z", "+y"))
        m.flat([(-L - .1, y - .12, s.z), (L + .1, y - .12, s.z), (L + .1, y - .12, s.z + s.jetty + .1), (-L - .1, y - .12, s.z + s.jetty + .1)], (0, -1, 0), "boards", tn(.5)) if False else None
        m.flat([(-L - .1, y + .06, s.z), (L + .1, y + .06, s.z), (L + .1, y + .06, s.z + s.jetty + .1), (-L - .1, y + .06, s.z + s.jetty + .1)], (0, -1, 0), "boards", tn(.55))
        for e in (-1, 1):
            m.flat([(e * (L + .10), y, s.z), (e * (L + .10), y, s.z + s.jetty + .12), (e * (L + .10), y + STOREY * (s.floors - 1), s.z + s.jetty + .12), (e * (L + .10), y + STOREY * (s.floors - 1), s.z)], (e, 0, 0), s.plaster, tn(.95), grime=.15)
            s.tim((e * (L + .12), y, s.z + s.jetty + .02), (e * (L + .12), s.h, s.z + s.jetty + .02), .26, .12, (e, 0, 0))
            for q in ((L - .1) * e, e * L * .38): m.beam((q, y - .95, s.z + .20), (q, y - .10, s.z + s.jetty + .16), .14, .16, tint=vary(m, s.bv), rough=.02, step=.4, bevel=.03) if s.fine else m.slab((q, y - .5, s.z + .3), (.14, .8, .14), "oak", tn(.5), rot_x(.4))

    def gable(s, face, stone=False):
        """The triangle under the roof."""
        L = s.x; h, rise = s.h, s.rise; r, n = FACES[face]; fl = s.floors - 1; slope = rise / (L + .5); top = lambda a: h + max(0.02, rise - abs(a) * slope - (.06 if s.roof != 'thatch' else -.16)); m = s.m; ny = lambda a, y, o=.155: s.pt(face, a, y, o, fl)
        if stone: s.sheet(face, -L - .16, L + .16, h, h + rise, .17, (), s.stone_skin, None, fl, .03, .6, .1, .1, top)
        else: s.sheet(face, -L - .1, L + .1, h, h + rise, .115, (), s.plaster if s.gable_ != "boards" else "boards", None if s.gable_ != "boards" else tn(.75), fl, .02, .7, .25, .2, top)
        if not stone:
            s.tim(ny(-L, h + .06, .17), ny(L, h + .06, .17), .22, .18, n)
            for t in (.36, .66): w = L * (1 - t) ; s.tim(ny(-w, h + rise * t), ny(w, h + rise * t), .17, .14, n)
            k = max(2, round(L / 1.25))
            for i in range(-k + 1, k):
                a = i * L / k
                if s.gable_ == "boards": continue
                s.tim(ny(a, h + .1), ny(a, top(a) - .05), .16 if i else .22, .14, n)
            if s.gable_ == "cross":
                for e in (-1, 1): s.tim(ny(e * L * .62, h + .1, .145), ny(e * .1, h + rise * .62, .145), .16, .13, n)
        # a small loft light
        if s.fine and face == "+z" and rise > 3:
            with m.push(s.pt(face, 0, h + rise * .52, .02, fl), s.rot(face)):
                m.slab((0, 0, .16), (.55, .62, .02), "glass_out", (.3, .3, .3), open=("-z", "+x", "-x", "+y", "-y"))
                for e in (-1, 1): m.bar((e * .30, 0, .19), (.10, .8, .12), "oak", vary(m, .55), None, .012, "y"); m.bar((0, e * .35, .19), (.74, .10, .14), "oak", vary(m, .55), None, .012, "x")
                m.bar((0, 0, .18), (.05, .62, .05), "oak", vary(m, .5), None, .008, "y")

    def bargeboards(s, sag):
        L = s.x + .5; Z = s.z + s.over; m = s.m
        for q, zz in ((1, Z + s.jetty_top), (-1, -Z)):
            for e in (-1, 1):
                a, b = np.array([0, s.h + s.rise - .06, zz]), np.array([e * L * 1.03, s.h - .10, zz]); s.tim(a, b, .26, .07, (0, 0, q), s.bv * 1.1, .018, .9, .3)
            if s.fine:
                for t in (0, .5, .97):
                    for e in ((-1, 1) if t else (1,)): x = e * L * t; y = s.h + s.rise * (1 - t) - .24; m.beam((x, y, zz - q * (s.over + .2)), (x, y, zz + q * .10), .17, .20, tint=vary(m, s.bv * .9), rough=.01, step=2, bevel=.02)
            if s.fine: m.lathe([(.05, 0), (.075, .10), (.04, .18), (.085, .30), (.05, .42), (.0, .56)], 8, "oak", vary(m, .6), (0, s.h + s.rise - .02, zz))

    def gutters(s):
        """Hollowed oak gutters on iron hooks, with a downpipe at the front corners."""
        if not s.fine: return
        m = s.m; Z0, Z1 = -s.z - s.over + .05, s.z + s.over + s.jetty_top - .05; X = s.x + .5 + .08; y = s.h - .14
        for e in (-1, 1):
            ang = np.linspace(pi, tau, 6); G = np.stack([[(e * X + .085 * math.cos(q), y + .085 * math.sin(q) + (0 if j else .05), z_) for q in ang] for j, z_ in enumerate((Z0, Z1))]); U = np.stack(np.meshgrid([0, Z1 - Z0], ang * .09, indexing="ij"), 2)
            m.grid(G, U, "oak", vary(m, .6), True, .45); m.grid(G, U, "oak", vary(m, .5), True, .5, flip=True)
            for t in np.linspace(.04, .96, 6): m.slab((e * (X - .04), y + .03, Z0 + (Z1 - Z0) * t), (.22, .02, .03), "iron", vary(m, .6))
            zz = s.z + .32; m.tube([(e * X, y - .06, Z1 - .15), (e * (X - .06), y - .22, Z1 - .28), (e * (s.x + .24), y - .62, zz), (e * (s.x + .24), 1.0, zz), (e * (s.x + .34), .92, zz + .05)], .045, 6, "iron", vary(m, .75), grime=.3)
            for q in (1.6, 3.4, 5.4):
                if q < s.h - .8: m.slab((e * (s.x + .19), q, zz), (.12, .04, .13), "iron", vary(m, .6))

    def thatch(s, thick=.34):
        """A deep coat of straw, rounded at the edges, with a pinned ridge."""
        m = s.m; L = s.x + .62; Z0, Z1 = -s.z - s.over, s.z + s.over; rise, h = s.rise, s.h; nv, nu = (17, 19) if s.fine else (7, 2)
        # across: from the left eave, over the ridge, to the right one
        t = np.linspace(-1, 1, nv); zz = np.linspace(Z0, Z1, nu); X = np.sign(t) * np.abs(t) ** .96 * L; Y = h + .02 + rise * (1 - np.sqrt((np.abs(X) / L) ** 2 + .0045) * .985) + thick * (1 - .35 * np.abs(t) ** 6)
        U, V = np.meshgrid(zz, np.arange(nv), indexing="ij"); G = np.stack([X[V], Y[V], U], 2);
        if s.fine: G[..., 1] += noise3(G.reshape(-1, 3), .7, s.seed + 3).reshape(U.shape) * .05 - .06 * np.sin((U - Z0) / (Z1 - Z0) * pi)
        run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]); mid = run[nv // 2]; UV = np.stack([U, -np.abs(run[V] - mid) * -1], 2); g = .25 + .35 * np.abs(t[V]) ** 3
        m.grid(G, UV, "thatch", tn(1.15), True, g)
        for e, i in ((-1, 0), (1, nv - 1)):                                # cut eaves
            top = G[:, i]; low = top + [-e * .10, -thick, 0]; m.grid(np.stack([top, (top + low) / 2 + [e * .05, 0, 0], low], 1), np.stack(np.meshgrid(zz, [0, .2, .4], indexing="ij"), 2), "straw", tn(.75), True, .4, flip=e < 0)
            inn = low + [-e * .75, .55, 0]; m.grid(np.stack([low, inn], 1), np.stack(np.meshgrid(zz, [0, .8], indexing="ij"), 2), "thatch", tn(.5), True, .2, flip=e < 0)
        for q, j in ((-1, 0), (1, nu - 1)):                                 # cut gable edges
            top = G[j]; low = top - UP * thick - [0, 0, q * .06]; m.grid(np.stack([top, low], 1), np.stack([np.stack([run, 0 * run], 1), np.stack([run, 0 * run + .35], 1)], 1), "straw", tn(.8), True, .3, flip=q > 0)
            inn = low - [0, 0, q * (s.over - .1)]; m.grid(np.stack([low, inn], 1), np.stack([np.stack([run, 0 * run], 1), np.stack([run, 0 * run + .7], 1)], 1), "thatch", tn(.45), True, .2, flip=q > 0)
        # the ridge: a thicker cap held by hazel rods
        k = 5; tt = np.linspace(-1, 1, 2 * k + 1); w = .85; YY = np.interp(tt * w, X, Y); zr = np.linspace(Z0 - .05, Z1 + .05, nu); G2 = np.zeros((nu, 2 * k + 1, 3)); G2[..., 0] = tt[None] * w; G2[..., 2] = zr[:, None]
        for i in range(nu): G2[i, :, 1] = np.interp(tt * w, G[i, :, 0], G[i, :, 1]) + .10
        rr = np.concatenate([[0], np.cumsum(np.hypot(np.diff(tt * w), np.diff(YY)))]); m.grid(G2, np.stack(np.meshgrid(zr, rr, indexing="ij"), 2), "thatch", tn(1.35), True, .15)
        for e in (0, -1): lo = G2[:, e] - UP * .12; m.grid(np.stack([G2[:, e], lo], 1), np.stack(np.meshgrid(zr, [0, .12], indexing="ij"), 2), "straw", tn(.8), True, .3, flip=e == 0)
        if s.fine:
            for e in (-1, 1):
                for q in (.62, .9): m.tube([(e * w * q, np.interp(e * w * q, G2[min(int((z_ - zr[0]) / (zr[-1] - zr[0]) * (nu - 1)), nu - 1), :, 0], G2[min(int((z_ - zr[0]) / (zr[-1] - zr[0]) * (nu - 1)), nu - 1), :, 1]) + .012, z_) for z_ in np.linspace(zr[0], zr[-1], 12)], .014, 4, "oak", vary(m, 1.1), caps=False)
                n = round((zr[-1] - zr[0]) / .5); zs = np.linspace(zr[0], zr[-1], n + 1)
                for i in range(n):
                    for a, b in (((.62, zs[i]), (.9, zs[i + 1])), ((.9, zs[i]), (.62, zs[i + 1]))): f = lambda q: (e * w * q[0], np.interp(e * w * q[0], G2[min(int((q[1] - zr[0]) / (zr[-1] - zr[0]) * (nu - 1)), nu - 1), :, 0], G2[min(int((q[1] - zr[0]) / (zr[-1] - zr[0]) * (nu - 1)), nu - 1), :, 1]) + .014, q[1]); m.tube([f(a), f(b)], .010, 3, "oak", vary(m, 1.1), caps=False)
        q = Mesh(1); sh = s.shade
        for e in (-1, 1): sh.flat([(0, h + rise + thick, Z0), (0, h + rise + thick, Z1), (e * L, h, Z1), (e * L, h, Z0)], (e, 1, 0)); sh.flat([(0, h + rise + thick, Z0), (0, h + rise + thick, Z1), (e * L, h, Z1), (e * L, h, Z0)], (-e, -1, 0))

    def tiles(s, sag=.07):
        L = s.x + .5; Z0, Z1 = -s.z - s.over, s.z + s.over + s.jetty_top; top = s.h + s.rise
        for e in (-1, 1):
            s.cover((0, top, Z0), (0, top, Z1), (e * L * 1.05, -s.rise * 1.05, 0), sag=sag, seed=e + 1)
            for k in (1, -1): s.shade.flat([(0, top - .02, Z0), (0, top - .02, Z1), (e * L * 1.05, s.h - s.rise * .05, Z1), (e * L * 1.05, s.h - s.rise * .05, Z0)], (e * k, k, 0))
        s.ridge((0, top + .02, Z0), (0, top + .02, Z1), sag)

    def build(s, stone_floors=0, stone_gables=False, stone_skin="rubble", sag=.07):
        s.stone_skin = stone_skin; s.shade_hole = []; s.jetty_top = s.jetty if s.floors > 1 else 0.0
        s.plinth(); s.doorway()
        for f in range(s.floors):
            for face in FACES: s.storey(face, f, f < stone_floors)
        s.jetty_()
        for face in ("+z", "-z"): s.gable(face, stone_gables)
        if s.roof == "thatch": s.thatch()
        else: s.tiles(sag); s.bargeboards(sag); s.gutters()
        if s.stack: s.chimney_()
        s.shadow_walls(); return s

    def shadow_walls(s):
        """Plain walls with the window holes, a hand inside the real ones."""
        q = s.shade
        for f in range(s.floors):
            for face in FACES:
                L = s.half(face); r, n = FACES[face]; k = (s.z if face[1] == "z" else s.x) + s.push_out(face, f); y0, y1 = f * STOREY - (.3 if f == 0 else 0), (f + 1) * STOREY
                H = [(a, y, w, h) for fc, a, y, w, h, fl in s.shade_hole if fc == face and fl == f] + ([(0, 1.3, 2 * s.door, 3.1)] if face == "+z" and f == 0 else [])
                A = sorted({-L - .05, L + .05} | {h[0] + e * h[2] / 2 for h in H for e in (-1, 1)}); Y = sorted({y0, y1} | {min(max(h[1] + e * h[3] / 2, y0), y1) for h in H for e in (-1, 1)})
                for a0, a1 in zip(A[:-1], A[1:]):
                    for b0, b1 in zip(Y[:-1], Y[1:]):
                        if a1 - a0 < .01 or b1 - b0 < .01 or any(abs((a0 + a1) / 2 - h[0]) < h[2] / 2 and abs((b0 + b1) / 2 - h[1]) < h[3] / 2 for h in H): continue
                        c = r * (a0 + a1) / 2 + UP * (b0 + b1) / 2 + n * (k + .02); q.slab(c, (a1 - a0, b1 - b0, .10), rot=np.column_stack([r, UP, n]), open=("+x", "-x", "+y", "-y"))
        L = s.x
        for e in (1, -1):
            zz = e * (s.z + (s.jetty_top if e > 0 else 0));
            for k in (1, -1): q.flat([(-L, s.h, zz), (L, s.h, zz), (0, s.h + s.rise, zz)], (0, 0, k))
        q.slab((0, s.h, 0), (2 * L, .1, 2 * s.z), open=("+x", "-x", "+z", "-z"))


# --- the row of houses ---------------------------------------------------------------------------
FOOT = {"a": (8.5, 12.0), "b": (9.4, 10.0), "c": (8.95, 11.0)}
STYLES = {
    # id: floors and looks. Three plots times these make the town's ordinary houses.
    "oak": dict(floors=2, style="close", jetty=.34, roof="clay", paint="#3e5a4b", chimney="brick"),
    "stone": dict(floors=2, style="brace", jetty=0.0, roof="slate", paint="#5a3330", chimney="rubble", _stone=1),
    "lime": dict(floors=2, style="square", jetty=.22, roof="clay", paint="#39566b", chimney="rubble", gable="cross", plaster="plaster"),
    "cot": dict(floors=1, style="brace", roof="thatch", paint="#6b5a35", chimney="rubble", hood=False, over=.55),
    "low": dict(floors=1, style="plain", roof="clay", paint="#4c5b3c", chimney="brick", gable="boards", _stone=1),
}

def ordinary(foot, style, fine=True):
    w, d = FOOT[foot]; o = dict(STYLES[style]); stone = o.pop("_stone", 0); seed = "abc".index(foot) * 5 + list(STYLES).index(style)
    s = Shell("home", w, d, seed, fine=fine, **o); return s.build(stone_floors=stone, sag=.09 if style != "stone" else .05)


ROOMS_ = ("home", "books", "cloth", "baker", "potter")

def room(kind, foot, rays=96):
    """The furnished inside of an ordinary house, baked with its shell round it."""
    w, d = FOOT[foot]; seed = "abc".index(foot) + ROOMS_.index(kind) * 3; s = Shell(kind, w, d, seed, 2, fine=False); inside(f"{kind}_{foot}_in", s, kind, seed, 2, rays)

def inside(id_, s, kind, seed, floors, rays=96):
    s.stone_skin = "rubble"; s.shade_hole = []; s.jetty_top = 0; s.stack = None
    for q in s.wins: s.shade_hole.append((q[0], q[1] * float(FACES[q[0]][0] @ (np.array([1, 0, 0]) if q[0][1] == "z" else np.array([0, 0, 1]))), q[2], q[3] - .1, q[4] - .1, int(q[2] // STOREY)))
    s.shadow_walls(); top = s.h + s.rise
    for e in (-1, 1): s.shade.flat([(0, top, -s.z - 1), (0, top, s.z + 1), (e * (s.x + .5), s.h, s.z + 1), (e * (s.x + .5), s.h, -s.z - 1)], (-e, -1, 0))
    m = Mesh(seed); info = I.furnish(m, kind, s.x, s.z, s.h, seed, floors)
    if kind == "manor":                                                   # Lloyd's room is a mesh of its own (bedroom.py); here its walls only stand in the light
        import bedroom as B; B.hall_side(m)
        for c, q in (((-8.5, 5.4, 3.3), (.3, 3.6, 15.0)), ((-12.67, 5.4, -4.2), (8.3, 3.6, .3)), ((-16.85, 5.4, -2.1), (.3, 3.6, 4.4)), ((-18.4, 5.4, 0), (3.1, 3.6, .3))): s.shade.slab(c, q)
    for w in info["windows"]:                                            # panes for the bake; the shell brings the visible ones
        fc, a, y, ww, hh = w;
        if kind == "manor" and fc == "+z" and abs(a + 14.675) < .01 and y > 4: continue      # stands open
        q = 1 if fc[0] == "+" else -1; k = (s.z if fc[1] == "z" else s.x); at = (a, y, q * (k + .02)) if fc[1] == "z" else (q * (k + .02), y, a); m.slab(at, (ww - .1, hh - .1, .01) if fc[1] == "z" else (.01, hh - .1, ww - .1), "glass_in", (.5, .5, .5))
    panes = []
    for fc, a, y, ww, hh in info["windows"]: q = 1 if fc[0] == "+" else -1; at_ = q * ((s.z if fc[1] == "z" else s.x) + .008); panes.append(RL.pane((a, y, at_) if fc[1] == "z" else (at_, y, a), (0, 0, -q) if fc[1] == "z" else (-q, 0, 0), ww - .12, hh - .12))
    if kind not in ("shed",): dw = {"manor": 2.0, "pub": 1.55}.get(kind, 1.05); panes.append(RL.pane((0, 1.42, s.z + .10), (0, 0, -1), dw * 2, 2.75))      # the door stands open
    n = RL.save_room(m, id_, s.shade, panes, rays=rays, fine=.30 if kind == "manor" else .24 if kind == "pub" else .18, more=.95 if kind == "manor" else .8 if kind == "pub" else .6, meta={"solids": info["solids"], "ceiling": float(info["ceiling"]), "lamps": [list(map(float, l)) for l in info["lamps"]]})
    print("%-12s in %6d" % (id_, n), flush=True)

def window_unit(id_):
    """One casement in a scrap of wall, for every house to share."""
    _, kind, size = id_.split("_"); s = Shell("home", 8, 8, 7, 1, shutters=kind == "oak"); s.unit = True; s.stone_skin = "rubble"; s.shade_hole = []; w = 1.38 if size == "a" else 1.69; h = 1.66 if size == "a" else 1.69
    was = s.pt; s.pt = lambda *a, **k: np.zeros(3); s.window(["+z", 0, 0, w, h], True, kind == "stone"); s.pt = was; wall = Mesh(1)
    for c, q in (((-2, 0, 0), (4 - w, 6, .24)), ((2, 0, 0), (4 - w, 6, .24)), ((0, 1.5 + h / 4 + .75, 0), (w, 3 - h / 2, .24)), ((0, -1.5 - h / 4 - .75, 0), (w, 3 - h / 2, .24))): wall.slab((c[0] if c[0] == 0 else math.copysign(w / 2 + (4 - w) / 2, c[0]), c[1] if c[1] == 0 else math.copysign(h / 2 + (3 - h / 2) / 2, c[1]), 0), q)
    print(id_, s.m.save(id_, rays=96, ground=-1.9, around=wall), flush=True)

def finish(id_, make, rays=80):
    """Bake and write the outside, the far one and the shadow."""
    near = make(True); far = make(False); meta = {"smoke": list(map(float, near.smoke))} if getattr(near, "smoke", None) else {}
    meta["roofs"] = near.roofs; meta["paint"] = near.paint
    for u in near.units: meta.setdefault("windows", {}).setdefault(u[0], []).append([round(float(q), 4) for q in u[1]])
    near.occ.add(near.shade); n = near.m.save(id_ + "_out", rays=rays, ground=0, around=near.occ, meta=meta, lift=.2)
    f = far.m.save(id_ + "_far", rays=48, ground=0, around=far.shade, lod=False, lift=.2)
    q = near.shade.save(id_ + "_shade", light=False, lod=False)
    print("%-12s out %6d  far %5d  shade %4d" % (id_, n, f, q), flush=True)


ALL = {f"{st}_{ft}": (lambda fine, ft=ft, st=st: ordinary(ft, st, fine)) for st in STYLES for ft in FOOT}

if __name__ == "__main__":
    want = sys.argv[1].split(",") if len(sys.argv) > 1 else ["windows"] + list(ALL) + [f"{k}_{f}_in" for k in ROOMS_ for f in FOOT]
    for k in want:
        if k == "windows": [window_unit(f"win_{a}_{b}") for a in ("oak", "plain", "stone") for b in "ab"]
        elif k.endswith("_in") and k[:-5] in ROOMS_: room(k[:-5], k[-4])
        else: finish(k, ALL[k])
