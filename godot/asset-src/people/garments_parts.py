"""The tailor's pieces: tops, coats, waistcoats, trousers, collars, cuffs, belts,
pouches, boots, hats, plate, gowns. Each takes the Bench first and a region (from b.stuff) for its cloth."""
import numpy as np
from garments_core import *


# ---------------------------------------------------------------- lines on the body (canonical metres)
def neckline(s, drop=0., wide=0., C=None):
    C = s.C if C is None else C; r = np.hypot(C[:, 0] / (.070 + wide), (C[:, 2] - .012) / (.066 + wide)); plane = 1.478 - drop - (C[:, 2]) * .55
    return np.maximum((r - 1) * .066, plane - C[:, 1])
def vee(s, y, slope=.5, curve=0.): C = s.C; h = C[:, 1] - y; return np.maximum(np.abs(C[:, 0]) - slope * h - curve * np.clip(h, 0, 1) ** 2, .015 - C[:, 2])
def armhole(s, inset=0.): C = s.C; h = np.clip((C[:, 1] - 1.33) / .13, 0, 1); return np.abs(C[:, 0]) - (.182 - inset) - (1.46 - C[:, 1]) * .17 + .012 * np.sin(np.pi * h)
def gap(s, half): C = s.C; y = C[:, 1]; return np.maximum(np.abs(C[:, 0]) - (half(y) if callable(half) else half), -.005 - C[:, 2])
def on_arm(s): return (np.abs(s.C[:, 0]) > .17) & (s.field("arm") > .0)
def lerp(y, *pts): p = np.array(pts); o = np.argsort(p[:, 0]); return np.interp(y, p[o, 0], p[o, 1])


def top(hem=.97, sleeve=1.92, neck=True, v=None, opening=None, drop=0., wide=0., inset=0., seams=True, centre_back=True, hemline=None):
    """Torso with or without sleeves, cut and seamed like the real thing."""
    s = Sheet(1); s.cut(lambda s: np.where(np.abs(s.C[:, 0]) > .235, 1., s.C[:, 1] - hem if hemline is None else hemline(s.C)))
    if sleeve: s.cut(lambda s: np.where(np.abs(s.C[:, 0]) > .2, sleeve - s.field("arm"), 1.))
    else: s.cut(lambda s: -armhole(s, inset))
    if neck: s.cut(lambda s: neckline(s, drop, wide))
    if v: s.cut(lambda s: vee(s, *v))
    if opening is not None: s.cut(lambda s: gap(s, opening))
    s.largest()
    if seams:
        if sleeve:
            s.seam(armhole); arm = armhole
            s.seam(lambda s: (lambda ax: np.sign(s.C[:, 0]) * (s.C[:, 0] - ax[:, 0]) * .72 + (s.C[:, 1] - ax[:, 1]) * .69 + (ax[:, 2] - s.C[:, 2]) * .25 + .006)(np.where(s.C[:, :1] > 0, s.field("armaxL"), s.field("armaxR"))), where=arm)
        body = lambda s: -armhole(s)
        s.seam(lambda s: s.C[:, 2] + .022 - .06 * np.clip(s.C[:, 1] - 1.40, 0, .1), where=body)                       # side and shoulder seam
        if centre_back: s.seam(lambda s: s.C[:, 0], where=lambda s: np.minimum(-armhole(s), -s.C[:, 2]))
        if opening is None and not v: pass
    return s


def legs(waist=1.03, end=1.95, seams=True):
    s = Sheet(1); s.cut(lambda s: waist - s.C[:, 1] + .12 * s.C[:, 2]); s.cut(lambda s: np.where(np.abs(s.C[:, 0]) > .3, -1., 1.)) if False else None
    s.drop((np.abs(s.C[s.F][:, :, 0]).max(1) > .3)); s.cut(lambda s: end - s.field("leg")); s.largest()
    if seams: s.seam(lambda s: s.C[:, 0]); s.seam(lambda s: s.C[:, 2] - .004 - .05 * np.clip(.85 - s.C[:, 1], 0, .5) * 0)
    return s


# ----------------------------------------------------------------- made-up details
def collar(b, d, reg, stand=.035, fall=.055, spread=.008, point=0., th=.004, k=30, near=None, ends=(0., 1.), open_=0., wear=.35, gapn=.004, roll=.007, lean=.10, low=1.30):
    """Stand-and-fall collar along the neckline. The good side faces the neck, rolls over and falls outside."""
    k = b.q(k, 14); lp, closed = neck_loop(b, d); P = d.Y[lp]; W = d.W[lp]
    nk = b.J[INDEX["neck"]]; a = np.arctan2(P[:, 0], P[:, 2] - nk[2]); up = d.at["C"][lp][:, 1] > np.interp(np.abs(a), [0, 3.2], [low, 1.42]); up |= (neckline(None, C=d.at["C"][lp]) < .03) & (d.at["C"][lp][:, 1] > low)
    if up.all(): i0 = int(np.argmin(np.abs(a))); P, W = np.roll(P, -i0, 0), np.roll(W, -i0, 0); P, W = np.concatenate([P, P[:1]]), np.concatenate([W, W[:1]])
    else: i0 = int(np.where(~up)[0][0]) if closed else 0; P, W, up = np.roll(P, -i0, 0), np.roll(W, -i0, 0), np.roll(up, -i0); s = np.where(up)[0]; P, W = P[s[0]:s[-1] + 1], W[s[0]:s[-1] + 1]
    L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); P, W = resample(P, k, False, W); P = fair(P, 6); W /= W.sum(1, keepdims=True); c = P.mean(0); out = P - c; out[:, 1] = 0; out = unit(out); u = np.linspace(-1, 1, k); e = np.abs(u); m = ends[1]
    st = stand * (1 - .45 * smooth(.55, 1, e)); fl = fall + point * smooth(.62, 1., e) - .0; ln = lean + open_ * smooth(.5, 1, e); pr = []
    for t in (0, .5, 1): pr.append(np.stack([.001 + ln * st * t, st * t], 1))
    for a in (60, 120): r = np.radians(a); pr.append(np.stack([ln * st + roll * (1 - np.cos(r)), st + roll * np.sin(r)], 1))
    for t in np.linspace(.33, 1, 3): pr.append(np.stack([ln * st + roll * 2 + (spread * 2.2 + .20 * fl) * t, st - fl * t], 1))
    pr = np.array(pr); return b.flange(P, out, np.broadcast_to(Y_, P.shape), pr, reg, W, closed=False, clear=(b.surf(), slice(5, None)), gap=gapn, th=th, wear=wear, fairn=1)


def cuff(b, d, side, reg, width=.09, flare=.10, lift=.006, th=.004, k=26, turn=True, rows=5, wear=.45, inner=.02, clear=True):
    """Turned-back cuff (turn=True) or a plain band at the end of a sleeve."""
    k = b.q(k, 12)
    hand = b.J[INDEX[f"hand_{side}"]]; el = b.J[INDEX[f"forearm_{side}"]]; lp, _ = d.loop(near=hand * .8 + el * .2); P, W = resample(d.Y[lp], k, True, d.W[lp]); P = fair_ring(P, 14); W /= W.sum(1, keepdims=True); c = P.mean(0); ax = unit(el - hand); q = P - c; q -= np.outer(q @ ax, ax); P = c + q * 1.02; out = unit(q)
    pr = [(-.004, inner), (-.002, .004), (.001, -.003)] if turn else []
    pr += [(lift + flare * width * t, width * t - .001) for t in np.linspace(0, 1, rows)] if turn else [(lift - .0015, .010), (lift + .001, .006)] + [(lift - flare * width * t, -width * t) for t in np.linspace(0, 1, rows)]
    return b.flange(P, out, np.broadcast_to(ax, P.shape), np.array(pr), reg, W, closed=True, clear=(d.surf, slice(3 if turn else 0, None)) if clear else (b.body, slice(0, None)), gap=.005 if turn else .0035, th=th, wear=wear, edge=-1 if turn else None, good="last" if turn else "out"), ax


def buttons(b, surf, pts, reg, r=.009, h=.0045, lift=.0, up=None, holes=None, seg=8):
    P, n, W = surf.snap(np.asarray(pts, float), 0); W = b.surf().snap(P)[2] if W is None else W
    for p, m, w in zip(P, n, W): b.dome(p + m * lift, m, reg, w, r=r, h=h, seg=seg)
    return P, n, W


def girdle(b, y, tilt=0., k=40, pad=.002, smoothn=4, surf=None, drop=None):
    """Points of a level line round whatever is worn at height y (idle pose): the way a belt runs."""
    P = np.concatenate([b.trunk] + [s.P[s.W[:, b.armb].sum(1) < .25] for s in (surf or b.layers)]); c = np.array([0, 0, b.J[INDEX["hips"]][2]]); a = np.linspace(-np.pi, np.pi, k, endpoint=False); dr = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); hy = y + tilt * np.cos(a) + (0 if drop is None else drop(a)); r = np.zeros(k); lim = b.J[INDEX["thigh_L"]][0] * 2.4
    q = P - c; q = q[np.abs(q[:, 0]) < lim]
    for i in range(k): m = (np.abs(q[:, 1] - hy[i]) < .013) & (np.abs(q[:, [0, 2]] @ [dr[i, 2], -dr[i, 0]]) < .035); v = q[m][:, [0, 2]] @ dr[i, [0, 2]]; r[i] = v.max() if len(v) else 0
    X = dr * r[:, None]                                                                                             # leather spans hollows: convex hull
    from scipy.spatial import ConvexHull
    hull = ConvexHull(X[:, [0, 2]]).vertices; ah = np.arctan2(X[hull, 0], X[hull, 2]); o = np.argsort(ah); h2 = X[hull][o]
    for i in range(k):
        d = dr[i, [0, 2]]; best = r[i]
        for j in range(len(h2)): p, e = h2[j, [0, 2]], h2[(j + 1) % len(h2), [0, 2]] - h2[j, [0, 2]]; den = d[0] * e[1] - d[1] * e[0]; t = (p[0] * e[1] - p[1] * e[0]) / den if abs(den) > 1e-9 else -1; s = (p[0] * d[1] - p[1] * d[0]) / den if abs(den) > 1e-9 else -1; best = max(best, t) if 0 <= s <= 1 and t > 0 else best
        r[i] = best
    r = fair(r[:, None], smoothn, True)[:, 0] + pad; out = c + dr * r[:, None]; out[:, 1] = hy; return out, dr


def hip_weights(b, P, hips=.7):
    W = np.zeros((len(P), len(b.J))); _, _, w = b.surf().snap(P); W[:, INDEX["hips"]] = 1; return W * hips + b.no_arms(w) * (1 - hips)


def belt(b, y, reg, metal, width=.042, tilt=0., th=.005, k=36, buckle="frame", tail=True, pad=.002, at=0., drop=None, bw=None, loops_=True):
    k = b.q(k, 20); P, out = girdle(b, y, tilt, k, pad + th, drop=drop); W = hip_weights(b, P); w = width / 2; pr = [(-.0012, w), (.0008, w * .72), (.0008, 0), (.0008, -w * .72), (-.0012, -w)]
    G = b.flange(P, out, np.broadcast_to(Y_, P.shape), np.array(pr), reg, W, closed=True, th=th, wear=.4); T = mesh(G, True)[1]; b.wear(Surf(G.reshape(-1, 3), T, np.tile(W, (5, 1))), cloth_only=True)
    i = int(np.argmin(np.abs(np.arctan2(out[:, 0], out[:, 2]) - at))); p, n, wt = P[i], out[i], W[i]; side = np.cross(Y_, n); B = bw or width * 1.32
    if buckle == "frame":
        fr = [(-.5, -.5), (-.5, .5), (.42, .5), (.5, .42), (.5, -.42), (.42, -.5)]; q = np.array([p + n * .006 + side * x * B + Y_ * v * B * 1.02 for x, v in fr]); q = resample(q, 14, True)[0]; b.tube(q, .0032, metal, wt, seg=5, closed=True, up=n); b.tube([p + n * .008 - side * B * .5, p + n * .011, p + n * .008 + side * B * .52], .0024, metal, wt, seg=5, up=Y_)
        if loops_: q = [p + n * .0075 + side * (B * .5 + .022) + Y_ * v for v in np.linspace(-w * 1.06, w * 1.06, 5)]; b.slab(np.stack([np.array(q) + side * .005, np.array(q) - side * .005]), reg, wt, N_=np.tile(n, (2, 5, 1)), th=.0035)
    elif buckle == "plate":
        u, v = np.meshgrid(np.linspace(-1, 1, 5), np.linspace(1, -1, 5)); q = p + n * .007 + side * (u * B * .55)[..., None] + Y_ * (v * B * .5)[..., None] + n * (.004 * (1 - u ** 2) * (1 - v ** 2))[..., None]; b.slab(q, metal, wt, N_=np.tile(n, (5, 5, 1)), th=.004, stitch=False); b.dome(p + n * .0105, n, metal, wt, r=B * .2, h=.005)
    if tail:                                                                                                     # the loose end tucked behind the buckle, hanging
        t = np.linspace(0, 1, 7); x = B * .45 + .075 * np.sin(t * 1.35); yy = -.115 * t ** 1.7; base = np.stack([p + side * a + Y_ * c for a, c in zip(x, yy)]); base, nn, _ = b.surf().snap(base, .0045 + (th + .003) * smooth(-.06, -.02, yy)); base = fair(base, 2); d = unit(np.gradient(base, axis=0)); s2 = unit(np.cross(nn, d)); ww = w * .92 * np.where(t > .93, .35, 1)
        b.slab(np.stack([base + s2 * (ww * q)[:, None] for q in (1, 0, -1)]), reg, np.stack([wt] * 7)[None].repeat(3, 0), N_=np.tile(nn, (3, 1, 1)), th=.0035, wear=.45)
    return P, out, W


def pouch(b, belt_, ang, reg, metal, w=.10, h=.115, dep=.038, y=-.02, lift=.0, tools=None):
    """A stitched leather pouch with a flap, strap and stud, hung from the belt at an angle round the waist."""
    n0 = len(b.items); P, out, W = belt_; a = np.arctan2(out[:, 0], out[:, 2]); i = int(np.argmin(np.abs(a - ang))); p, n, wt = P[i], out[i], W[i]; s = np.cross(Y_, n); hip = np.zeros(len(b.J)); hip[INDEX["hips"]] = .7; hip[INDEX["thigh_L" if p[0] > 0 else "thigh_R"]] = .3
    n = unit(n + Y_ * .10); upv = unit(Y_ - n * (Y_ @ n)); o = p + n * .004 + upv * y; k = 11; m = 7; u = np.linspace(-1, 1, k); v = np.linspace(0, 1, m); U, V = np.meshgrid(u, v)
    prof = np.sqrt(np.clip(1 - np.abs(U) ** 5, 0, 1)) * (.55 + .45 * np.sin(np.clip(V * 1.25, 0, 1) * np.pi / 2)) * np.sqrt(np.clip(1 - np.clip((V - .72) / .28, 0, 1) ** 2.4, 0, 1)); wide = (.90 + .12 * np.sin(V * np.pi * .8)) * np.where(V > .9, .93, 1)
    F = o + s * (U * w / 2 * wide)[..., None] - upv * (V * h)[..., None] + n * (dep * prof + .002)[..., None]; b.slab(F, reg, hip, N_=np.tile(n, (m, k, 1)), th=.004, wear=.5)
    fv = np.linspace(0, 1, 7); FU, FV = np.meshgrid(u, fv); drop = h * .62 * (1 - .30 * np.abs(FU) ** 2.5); over = np.clip(FV * 3, 0, 1); bul = dep * np.sqrt(np.clip(1 - np.abs(FU) ** 6 * .9, 0, 1)) * np.sin(np.clip(FV * 2.6, 0, 1) * np.pi / 2) * .97 + .0055
    FL = o + s * (FU * w / 2 * 1.02)[..., None] + upv * (.010 * (1 - over) + .006 - drop * np.clip((FV - .16) / .84, 0, 1))[..., None] + n * bul[..., None]; b.slab(FL, reg, hip, N_=np.tile(n, (7, k, 1)), th=.004, wear=.6)
    tip = FL[-1, k // 2]; b.dome(tip + upv * .014 + n * .001, n, metal, hip, r=.0075, h=.005)
    for x in (-.32, .32):                                                                                        # belt loops over the top
        q = [o + s * (x * w) + n * t[0] + upv * t[1] for t in ((.004, -.012), (.0075, .010), (.0085, .030), (.0065, .050), (-.002, .056))]; q = np.array(q) ; b.slab(np.stack([q - s * .009, q + s * .009], 1), reg, hip, N_=np.tile(n, (5, 2, 1)), th=.003, wear=.5)
    for it in b.items[n0:]: it["stiff"] = True
    X, T = mesh(np.concatenate([FL[1:], F[m // 2 + 1:]]), False); b.wear(Surf(X, T, np.tile(hip, (len(X), 1))), cloth_only=True); return o, n, s, upv, hip          # what comes next hangs over it


# ----------------------------------------------------------------- boots and shoes
def boots(b, reg, sole, top_=1.10, ease=.007, slouch=1., fold=None, fold_reg=None, tri=1900, heel=.024, toe=.012, th=.0045, straps=None, metal=None, width=1.0, laces=None, bend=6., creases=1.2, shaft=.006):
    """Footwear from the fitting shell: one draped upper per pair, then welt, sole and heel."""
    kf = b.k; s = Sheet(1); s.drop(np.abs(s.C[s.F][:, :, 0]).max(1) > .32); s.cut(lambda s: np.minimum(s.field("leg") - top_, .8 - s.C[:, 1])); s.drop(s.C[s.F][:, :, 1].max(1) > .8)
    s.seam(lambda s: s.C[:, 0]); s.seam(lambda s: np.where(s.C[:, 0] > 0, s.field("legaxL")[:, 2], s.field("legaxR")[:, 2]) - .004 - s.C[:, 2] + .55 * np.clip(.14 - s.C[:, 1], 0, .1))
    p = b.p; an = p.J[INDEX["foot_L"]][1]; zt = p.v[:13380][p.W[:13380, INDEX["toe_L"]] > .5][:, 2].max(); zh = p.v[:13380][(p.W[:13380, INDEX["foot_L"]] > .5)][:, 2].min(); L = zt - zh; low = heel * .22 * kf + .007; b.hide_bones = list(getattr(b, 'hide_bones', [])) + [f'{n}_{q}' for n in ('foot', 'toe') for q in 'LR']
    def shape(s, X, R):
        def f(X):
            X = X.copy(); z = (X[:, 2] - zh) / L; foot = smooth(an * 1.25, an * .55, X[:, 1]); ax = np.where(X[:, 0] > 0, 1, -1) * 0
            t = smooth(.55, 1.0, z) * foot; X[:, 2] += toe * t * kf; X[:, 1] += (.006 * t) * kf
            cx = np.array([np.sign(x) * abs(p.J[INDEX["foot_L"]][0]) for x in X[:, 0]]); X[:, 0] = cx + (X[:, 0] - cx) * (1 + (.05 * width + .0) * foot)
            f0 = low + (heel * kf) * smooth(.52, .20, z) * .55; X[:, 1] = np.where(foot > 0, np.maximum(X[:, 1], f0 + 0 * z), X[:, 1]); return X
        X = f(X); A = adj(s.F, len(X)); X2 = X.copy(); ft = smooth(an * 1.6, an * .9, X[:, 1])[:, None]; bnd = np.zeros(len(X), bool); bnd[boundary(tris(s.F))] = True
        for _ in range(26): Q = A @ X2; X2 = np.where(bnd[:, None], X2, X2 + .5 * (Q - X2) * (.25 + .75 * ft)); X2[:, 1] = np.maximum(X2[:, 1], low * .98)
        return X2, X2.copy()
    leg = lambda s: s.field("leg"); d = b.cloth(s, reg, lambda s: (ease + shaft * smooth(1.92, 1.6, leg(s)) + .003 * smooth(top_ + .1, top_, leg(s))) * kf, shape=shape, grow=lambda s: 1.0 + .045 * slouch * np.exp(-((leg(s) - 1.84) / .13) ** 2) + .012 * slouch, pin=lambda s: ((leg(s) > 1.985) | (s.C[:, 1] < .066) | (leg(s) < top_ + .015)).astype(float), goal=lambda s: .10 * smooth(1.6, 1.3, leg(s)), bend=bend, seconds=.7, thick=lambda s: np.where(s.C[:, 1] < .10, -.02, .004), tri=tri, rim=th, creases=creases, pucker=1.0, mu=.4)
    for side in "LR":
        sg = 1 if side == "L" else -1; P = d.Y[d.Y[:, 0] * sg > 0]; w = np.zeros(len(b.J)); ft, tn = INDEX[f"foot_{side}"], INDEX[f"toe_{side}"]; KO, KH = b.q(30, 18), b.q(11, 7); ring = outline(P, low, low + .016, KO); zz = (ring[:, 1] - zh) / L; W = np.zeros((KO, len(b.J))); tj = b.J[tn][2]; mt = smooth(tj - .02, tj + .02, ring[:, 1]); W[:, tn] = mt; W[:, ft] = 1 - mt
        c = ring.mean(0); o2 = unit(ring - c); arch = np.exp(-((zz - .42) / .10) ** 2); R0 = lambda y, off: np.stack([ring[:, 0] + o2[:, 0] * off, np.broadcast_to(y, KO), ring[:, 1] + o2[:, 1] * off], 1)
        lift_ = heel * kf * smooth(.40, .24, zz) * .55; bot = arch * .006 * kf + heel * kf * .55 * smooth(.46, .30, zz) * 0
        prof = np.stack([R0(low + .009 + lift_, -.004), R0(low + .007 + lift_, .0045), R0(low + .003 + lift_, .0055), R0(low * .55 + lift_ * .9, .0048), R0(np.where(zz < .42, heel * kf * .5, 0) + bot, .003)]); b.slab(prof, sole, W, N_=np.tile(np.stack([o2[:, 0], o2[:, 0] * 0, o2[:, 1]], 1), (5, 1, 1)), th=.001, closed=True, wear=.5, dirt=.35)
        cap = prof[-1]; cc = np.concatenate([cap, [cap.mean(0)]]); b.solid(cc, [[i, (i + 1) % KO, KO] for i in range(KO)], sole, np.concatenate([W, W[:1]]), Nn=np.tile([0, -1., 0], (KO + 1, 1)))
        if heel > .008: # heel block
            hz = zh + .30 * L; r = ring[ring[:, 1] < hz]; a = np.arctan2(r[:, 0] - c[0], -(r[:, 1] - hz)); r = r[np.argsort(a)]; r = resample(r, KH, False)[0]; h0 = np.concatenate([r, [[r[-1, 0] * .6 + r[0, 0] * .4, hz + .004], [r[-1, 0] * .4 + r[0, 0] * .6, hz + .004]]]); cx = h0.mean(0); wf = np.zeros(len(b.J)); wf[ft] = 1
            G = np.stack([np.stack([cx[0] + (h0[:, 0] - cx[0]) * q, np.full(len(h0), yy), cx[1] + (h0[:, 1] - cx[1]) * q], 1) for yy, q in ((heel * kf * .62, 1.03), (heel * kf * .45, .985), (.003, .95), (0, .93))]); b.slab(G, sole, wf, closed=True, th=.001, wear=.5, dirt=.45); cc = np.concatenate([G[-1], [G[-1].mean(0)]]); n = len(h0); b.solid(cc, [[i, (i + 1) % n, n] for i in range(n)], sole, wf, Nn=np.tile([0, -1., 0], (n + 1, 1)))
        if fold:
            kn = b.J[INDEX[f"shin_{side}"]]; lp, _ = d.loop(near=np.array([kn[0], d.Y[:, 1].max() - .01, kn[2]])); KF = b.q(26, 14); q, wq = resample(d.Y[lp], KF, True, d.W[lp]); q = fair_ring(q, 8); wq /= wq.sum(1, keepdims=True); c = q.mean(0); out = q - c; out[:, 1] = 0; out = unit(out); an_ = np.arctan2(out[:, 0], out[:, 2]); wob = 1 + .10 * np.sin(an_ * 2 + 1.) + .05 * np.sin(an_ * 5)
            pr = np.array([np.stack([np.full(KF, x), yy * (wob if yy < 0 else np.ones(KF))], 1) for x, yy in ((-.003, -.012), (.0, .007), (.009, .009), (.0145, -.002), (.018, -fold * .5), (.022, -fold))]); b.flange(q, out, np.broadcast_to(Y_, q.shape), pr, reg if fold_reg is None else fold_reg, wq, closed=True, clear=(d.surf, slice(3, None)), gap=.008, th=.004, wear=.6, edge=-1)
        for t in straps or []:
            kn, a_ = b.J[INDEX[f"shin_{side}"]], b.J[INDEX[f"foot_{side}"]]; c = kn * (1 - (t - 1)) + a_ * (t - 1); ring3(b, d.surf, c, unit(kn - a_), reg if fold_reg is None else fold_reg, metal, width=.018, side=sg)
    return d


def adj(F, n):
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1), axis=0); E = E[E[:, 0] != E[:, 1]]; A = sp.csr_matrix((np.ones(2 * len(E)), (np.concatenate([E[:, 0], E[:, 1]]), np.concatenate([E[:, 1], E[:, 0]]))), (n, n)); return sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A


def outline(P, y0, y1, k):
    """Smoothed outline (x, z) of the points between two heights, k points."""
    q = P[(P[:, 1] > y0 - .004) & (P[:, 1] < y1 + .012)][:, [0, 2]]; from_ = q.min(0); L = np.ptp(q[:, 1]); zs = np.linspace(q[:, 1].min(), q[:, 1].max(), 26); l, r = [], []
    for z in zs: m = np.abs(q[:, 1] - z) < L / 34; x = q[m][:, 0] if m.any() else q[:, 0]; l.append(x.min()); r.append(x.max())
    ring = np.concatenate([np.stack([r, zs], 1), np.stack([l, zs], 1)[::-1]]); ring = resample(ring, 90, True)[0]; ring = fair(ring, 14, True); return resample(ring, k, True)[0]


def ring3(b, surf, c, ax, reg, metal=None, width=.02, k=22, lift=.004, th=.003, side=1, W=None, reach=.16, buckle=True):
    """A strap round a limb."""
    a = unit(np.cross(ax, [0, 0, 1.])); f = np.cross(a, ax); an = np.linspace(0, 2 * np.pi, k, endpoint=False); d = a * np.sin(an)[:, None] + f * np.cos(an)[:, None]; h, ti = surf.ray(np.tile(c, (k, 1)), d, far=reach, first=False); h = np.where(h > 0, h, np.median(h[h > 0]) if (h > 0).any() else .05); r = fair(np.maximum(h, fair(h[:, None], 6, True)[:, 0])[:, None], 2, True)[:, 0] + lift; P = c + d * r[:, None]
    _, _, w = surf.snap(P); w = w * .5 + w.mean(0) * .5; pr = np.array([(-.0008, width / 2), (.0005, 0), (-.0008, -width / 2)]); b.flange(P, d, np.broadcast_to(ax, P.shape), pr, reg, w, closed=True, th=th, wear=.5)
    if buckle and metal is not None: i = int(np.argmax(d[:, 0] * side + .2 * d[:, 2])); n, p = d[i], P[i]; s = np.cross(ax, n); q = np.array([p + n * .003 + s * x * width * .62 + ax * v * width * .72 for x, v in ((-1, -1), (-1, 1), (1, 1), (1, -1))]); b.tube(resample(q, 12, True)[0], .0021, metal, w[i], seg=5, closed=True, up=n)
    return P, d, w


def under(sleeve, y=1.24):
    """For a shirt below a coat: what the coat hides for certain (sleeve down to `sleeve`, body up to height y)."""
    return lambda at: ((at["arm"] > .02) & (at["arm"] < sleeve) & (np.abs(at["C"][:, 0]) > .17)) | ((np.abs(at["C"][:, 0]) < .23) & (at["C"][:, 1] < y))


def shirt(b, reg, tri=2400, end=1.83, hem=.96, full=.038, body=.026, drop=0., v=None, wide=0., gath=.8, level=1, seconds=1.2, opening=None, bend=1., grow=1.03, cuffs=True, collar_=None, metal=None, tucked=True, puff=(.05, .55), unseen=None):
    """A loose linen shirt: full sleeves gathered into buttoned bands, blousing over the waist."""
    arm = lambda s: np.where(on_arm(s), np.maximum(s.field("arm"), 0), 0); rest = lambda s: body + (full - body) * smooth(*puff, arm(s)) + .010 * smooth(1.2, 1.05, s.C[:, 1]) * (arm(s) == 0)
    d = b.cloth(top(hem, end, v=v, drop=drop, wide=wide, opening=opening), reg, lambda s: .005 + (rest(s) - .005) * .6 * np.where(arm(s) > 0, smooth(end, end - .3, arm(s)), smooth(hem, hem + .12, s.C[:, 1]) * smooth(1.46, 1.36, s.C[:, 1])), rest, grow=grow, pin=lambda s: (s.C[:, 1] < hem + .018) * (arm(s) == 0) * tucked | (arm(s) > end - .035) | (neckline(s, drop, wide) < .012), bend=bend, tri=tri, gather=lambda s: smooth(end - .22, end - .02, arm(s)) * gath + (.5 * smooth(1.08, .98, s.C[:, 1]) * (arm(s) == 0) if tucked else 0), mu=.15, level=level, seconds=seconds, creases=1.2, unseen=unseen)
    if cuffs:
        for q in "LR":
            P, ax = cuff(b, d, q, reg, width=.046, flare=.05, lift=.003, turn=False, k=16, rows=3, clear=False); r = P[4]; sg = 1 if q == "L" else -1; i = int(np.argmax(r[:, 0] * sg - r[:, 2] * .8)); n = unit(r[i] - r.mean(0))
            if metal is not None: w = b.surf().snap(r[i:i + 1])[2][0]; b.dome(r[i] + n * .001, n, metal, w, r=.0058, h=.003, seg=8)
    return d


def coat(b, reg, facing=None, metal=None, length=.52, sleeve=1.62, open_=lambda y: lerp(y, (1.45, .062), (1.30, .075), (1.10, .080), (1.0, .085)), flare=None, ease=.016, cuffs=.095, cuff_flare=.16, collar_=dict(stand=.034, fall=.062, point=.012, low=1.415), lapel=None, bend=3., waist=1.03, tri=3300, vent=True, flaps=True, nb=7, grow=1.012, follow=.75, slim=.0, goal=0., cuff_reg=None, sleeve_ease=.012, gores=(-2.2, -.95, .95, 2.2), seconds=1.4, back_seam=True, shin=.35, buttons_=True, creases=1., drop=0., wide=.004, k=1., vents=None):
    """A tailored coat: body and sleeves in one, waist seam, flared skirts, turned-back cuffs, collar, facings, flaps, buttons."""
    arm = lambda s: np.where(on_arm(s), np.maximum(s.field("arm"), 0), 0); flare = flare or (lambda a: .10 + .32 * smooth(.35, 1.5, a) + .10 * smooth(1.6, 2.8, a))
    s = top(waist, sleeve, opening=open_, drop=drop, wide=wide, centre_back=back_seam)
    e = lambda s: ease * (1 - .35 * smooth(1.25, 1.12, s.C[:, 1]) * slim) * (arm(s) == 0) + (arm(s) > 0) * (ease * .8 + sleeve_ease * smooth(.1, 1.2, arm(s)))
    d = b.cloth(s, reg, e, grow=lambda s: np.where(arm(s) > .3, grow + .03 * np.exp(-((arm(s) - 1.) / .3) ** 2), grow), bend=bend, pin=lambda s: (neckline(s, drop, wide) < .014).astype(float), goal=lambda s: goal + .12 * smooth(1.36, 1.44, s.C[:, 1]) * (arm(s) < .15), skirt=dict(length=length * b.k, flare=flare, follow=follow, gores=gores, vent=vents or ([(np.pi - .01, .22)] if vent else None), shin=shin) if length else None, seconds=seconds, thick=.006, tri=tri, mu=.35, creases=creases, pucker=1.1)
    f = reg if facing is None else facing
    if cuffs:
        for q in "LR":
            P, ax = cuff(b, d, q, reg if cuff_reg is None else cuff_reg, width=cuffs, flare=cuff_flare, lift=.007, k=24, rows=4)
            if metal is not None and buttons_: r = P[-1]; sg = 1 if q == "L" else -1; c = r.mean(0); i = int(np.argmax(r[:, 0] * sg - r[:, 2] * .35)); step = 2; Sf = Surf(*mesh(P[3:], True)); buttons(b, Sf, [P[5][(i + j * step) % len(P[5])] for j in (-1, 0, 1)], metal, r=.0085, h=.004)
    if collar_: collar(b, d, f, wide_ends=True, **collar_) if False else collar(b, d, f, **collar_)
    edge = front_edges(b, d) if open_ is not None else {}
    if lapel: facings(b, d, f, edge, **lapel)
    if metal is not None and buttons_:
        for sd, (P, D, W) in edge.items():
            y0, y1 = b.J[INDEX["neck"]][1] - .17, b.J[INDEX["hips"]][1] + .02; ys = np.linspace(y0, y1, nb); i = [int(np.argmin(np.abs(P[:, 1] - y))) for y in ys]; q = P[i] + D[i] * (.022 if not lapel else np.interp(ys, *lapel_w(lapel, b))[:, None] + .016); buttons(b, d.surf, q, metal, r=.0095, h=.0045)
    if flaps:
        hip = b.J[INDEX["thigh_L"]]
        for sg in (1, -1):
            o, t, _ = None, None, None; h, ti = d.surf.ray(np.array([[0, hip[1] + .045, hip[2] + .01]]), np.array([[sg * .82, 0, .57]]), far=.6, first=False)
            if h[0] > 0:
                c = np.array([0, hip[1] + .045, hip[2] + .01]) + unit(np.array([sg * .82, 0, .57])) * h[0]; P, n = b.patch(d.surf, c, Y_, (.155, .058, "flap"), reg, lift=.0035, th=.0035, n=(5, 11), bulge=.002)
                if metal is not None and buttons_: Sf = Surf(*mesh(P, False)); buttons(b, Sf, [P[-1, j] * .82 + P[0, j] * .18 for j in (1, 5, 9)], metal, r=.0085, h=.004)
    return d


def mesh(P, closed):
    r, c, _ = P.shape; i = np.arange(r * c).reshape(r, c); j = np.arange(c if closed else c - 1); jn = (j + 1) % c; F = np.stack([i[:-1][:, j], i[1:][:, j], i[1:][:, jn], i[:-1][:, jn]], -1).reshape(-1, 4); X = P.reshape(-1, 3); T = tris(F); n = normals(X, T); o = X - X.mean(0)
    if (n * o).sum() < 0: T = T[:, ::-1]
    return X, T


def front_edges(b, d):
    """The two front edges of an open garment, top to bottom: points, inward directions, weights."""
    out = {}; lp, closed = d.loop(longest=True); P = d.Y[lp]; nk = b.J[INDEX["neck"]]; hipz = b.J[INDEX["hips"]][2]; C = d.at["C"][lp]; dep = d.at["depth"][lp]; hem = P[:, 1] < P[:, 1].min() + .03
    front = (C[:, 2] > .0) & (np.abs(C[:, 0]) < .16) & (P[:, 1] < nk[1] - .055) & (dep < dep.max() * .985)
    for sd, sg in (("L", 1), ("R", -1)):
        i = np.where(front & (C[:, 0] * sg > 0))[0]
        if len(i) < 5: continue
        q = P[i]; o = np.argsort(-q[:, 1]); q = fair(resample(q[o], 60, False)[0], 3); w = d.W[lp[i[o]]]; w = resample(P[i][o], 60, False, w)[1]; _, n, _ = d.surf.snap(q); t = unit(np.gradient(q, axis=0)); D = unit(np.cross(n, t)); D *= np.sign((D[:, 0] * sg).sum()); out[sd] = (q, fair(D, 4), w / w.sum(1, keepdims=True))
    return out


def lapel_w(l, b): y1 = b.J[INDEX["neck"]][1] - .055; ys = np.array(sorted([y1 - q for q, _ in l["shape"]])); return ys, np.array([dict((round(y1 - q, 6), w) for q, w in l["shape"])[round(y, 6)] for y in ys])


def facings(b, d, reg, edge, shape=((0, .070), (.05, .078), (.052, .078), (.30, .030), (.48, .012)), th=.004, notch=.0):
    """The front edges rolled back on themselves: revers wide at the chest, narrowing to the waist."""
    for sd, (P, D, W) in edge.items():
        ys, w = lapel_w(dict(shape=shape), b); keep = P[:, 1] > ys[0]; q, D1, W1 = P[keep], D[keep], W[keep]; q, D1, W1 = resample(q, 22, False, D1, W1); D1 = unit(D1); wd = np.interp(q[:, 1], ys, w); _, n, _ = d.surf.snap(q); G = [q - D1 * .001 - n * .003, q - D1 * .0045 + n * .0005, q - D1 * .002 + n * .0065]
        for t in (.2, .45, .72, 1.): x, _, _ = d.surf.snap(q + D1 * (wd * t)[:, None] + n * .004, .0045 + .004 * (1 - t) + .002 * t ** 3); G.append(x)
        b.slab(np.stack(G), reg, W1, N_=np.tile(n, (7, 1, 1)), th=th, wear=.5)


def vest(b, reg, metal, vy=1.30, hem=.97, tri=1700, nb=7, ease=.010, bend=3., slope=.30, points=.045, grow=1.012, back_reg=None, pockets=True, drop=.0, inset=.0, stand=0.):
    """A buttoned waistcoat with a deep neck, pointed fronts, welt pockets and an overlapped edge."""
    hl = lambda C: C[:, 1] - (hem + (-points * np.exp(-((np.abs(C[:, 0]) - .055) / .05) ** 2) + points * .9 * np.exp(-(C[:, 0] / .018) ** 2)) * (C[:, 2] > .02))
    s = Sheet(1); s.cut(lambda s: hl(s.C)); s.cut(lambda s: -armhole(s, inset)); s.cut(lambda s: neckline(s, drop, .010)); s.cut(lambda s: vee(s, vy, slope, .55)); s.largest(); s.seam(lambda s: s.C[:, 2] + .022 - .06 * np.clip(s.C[:, 1] - 1.40, 0, .1)); s.seam(lambda s: s.C[:, 0])
    d = b.cloth(s, reg, ease, grow=grow, bend=bend, goal=lambda s: .06 + .3 * smooth(1.38, 1.44, s.C[:, 1]), pin=lambda s: (s.C[:, 1] > 1.44).astype(float), tri=tri, thick=.005, seconds=1.0, creases=.8)
    y0 = b.p.J[INDEX["neck"]][1] * (vy - .012) / 1.504; y1 = b.p.J[INDEX["hips"]][1] * (hem + points * .9) / .939 + .012; ys = np.linspace(y0, y1, 15); h, ti = d.surf.ray(np.stack([0 * ys + .012, ys, 0 * ys + b.J[INDEX["hips"]][2] + .02], 1), np.tile([0, 0, 1.], (15, 1)), far=.5, first=False); ok = h > 0; q = np.stack([0 * ys + .012, ys, b.J[INDEX["hips"]][2] + .02 + h], 1)[ok]; q[:, 2] = fair(q[:, 2:3], 2)[:, 0]
    G = np.stack([d.surf.snap(q + np.array([x, 0, 0]), l)[0] for x, l in ((-.028, .0012), (-.022, .0035), (-.010, .0042), (.0, .0042))]); w = d.surf.snap(q)[2]; b.slab(G, reg, w, N_=np.tile([0, 0, 1.], (4, len(q), 1)), th=.0035, wear=.45); buttons(b, Surf(*mesh(G, False)), G[2][np.linspace(1, len(q) - 2, nb).round().astype(int)] , metal, r=.0085, h=.0045)
    if pockets:
        for sg in (1, -1):
            c = d.surf.ray(np.array([[sg * .085 * b.k, b.J[INDEX["spine"]][1] - .012, 0]]), np.array([[sg * .10, 0, 1.]]), far=.5, first=False)[0][0]
            if c > 0: b.patch(d.surf, np.array([sg * .085 * b.k, b.J[INDEX["spine"]][1] - .012, 0]) + unit(np.array([sg * .10, 0, 1.])) * c, unit(np.array([sg * .12, 1, 0])), (.082, .017), reg, lift=.002, th=.0025, n=(3, 6)); b.items[-1]["stiff"] = True
    return d


def breeches(b, reg, end=1.24, tri=1500, ease=.006, full=.008, bend=1.4, waist=1.05, metal=None, band=None, grow=1.045):
    d = b.cloth(legs(waist, end), reg, lambda s: ease + full * smooth(1.0, .84, s.C[:, 1]) * smooth(end + .02, end - .3, s.field("leg")), grow=grow, pin=lambda s: (s.C[:, 1] > waist - .02) | (s.field("leg") > end - .04), bend=bend, tri=tri); return d




# ================================================================ more pieces
def trousers(b, reg, end=1.95, tri=1700, ease=.007, full=.014, knee=.012, bend=1.3, waist=1.05, grow=1.04, hemw=.006, gather=0., creases=1., unseen=None):
    """Long trousers; `full` at the thigh, `knee` below it, `hemw` at the end."""
    lg = lambda s: s.field("leg"); return b.cloth(legs(waist, end), reg, lambda s: ease + full * smooth(1.02, .84, s.C[:, 1]) * smooth(1.2, .6, lg(s)) + knee * smooth(.6, 1.1, lg(s)) * smooth(end, end - .35, lg(s)) + hemw * smooth(end - .3, end, lg(s)), grow=grow, pin=lambda s: ((s.C[:, 1] > waist - .02) | (lg(s) > end - .035)).astype(float), bend=bend, tri=tri, gather=lambda s: gather * smooth(end - .2, end, lg(s)), creases=creases, unseen=unseen)


def gloves(b, reg, tri=1000, cuff_=None, end=1.80, lift=.0016, flare=.35, width=.07, fur=None):
    """Gloves grown from the hands themselves, with an optional flared cuff."""
    W = b.p.W[:13380]; hb = [i for n, i in INDEX.items() if n.startswith(("hand", "thumb", "index", "middle", "ring", "pinky"))]; arm = fields()["arm"][:13380]; left = np.abs(canon()[0][:13380, 0]) > .3; m = left & ((W[:, hb].sum(1) > .3) | (arm > end)); q = b.p.q[b.p.g == "body"]; F = q[m[q].all(1)]; ids = np.unique(F); r = np.full(13380, -1); r[ids] = np.arange(len(ids)); T = tris(r[F]); P = b.bv[ids]; n = b.bn[ids]
    A = adj(r[F], len(ids)); S = P + n * lift; S = S + .35 * (A @ S - S) + n * lift * .4; Nn = normals(S, T); t = reduce(S, Nn, T, tri); b.solid(S, t, reg, W[ids], Nn=Nn, wear=.35)
    for s in "LR": b.hide_bones = list(getattr(b, "hide_bones", [])) + [n for n in NAMES if n.endswith(s) and n.startswith(("hand", "thumb", "index", "middle", "ring", "pinky"))]
    if cuff_ is not None:
        for q in "LR": gauntlet(b, q, cuff_, width, flare)


def gauntlet(b, q, reg, width=.09, flare=.3, start=1.93, lift=.004, k=18, th=.003, rim=None, metal=None, surf=None):
    """A flared cuff round the wrist, opening towards the elbow."""
    hd, el = b.J[INDEX[f"hand_{q}"]], b.J[INDEX[f"forearm_{q}"]]; ax = unit(el - hd); c = hd + ax * .012; a = unit(np.cross(ax, [0, 0, 1.])); f = np.cross(a, ax); an = np.linspace(0, 2 * np.pi, k, endpoint=False); d = a * np.sin(an)[:, None] + f * np.cos(an)[:, None]; S = surf or b.surf(); G = []
    for t in np.linspace(0, 1, 5): h, _ = S.ray(np.tile(c + ax * width * t, (k, 1)), d, far=.09, first=False); h = np.where(h > 0, h, .035); h = fair_ring(np.stack([np.sin(an) * h, 0 * h, np.cos(an) * h], 1), 5); G.append(np.linalg.norm(h, axis=1) + lift + flare * width * t ** 1.5)
    G = np.maximum.accumulate(np.array(G), 0); P = np.stack([c + ax * (width * t) + d * g[:, None] for t, g in zip(np.linspace(0, 1, 5), G)]); w = np.zeros(len(b.J)); w[INDEX[f"forearm_{q}"]] = 1; b.slab(P, reg, w, N_=np.tile(d, (5, 1, 1)), th=th, closed=True, wear=.5); return P


def gown_skirt(b, reg, d=None, y=1.05, length=.93, flare=.36, fullness=1.5, ease=.008, gather=.9, tri=3000, bend=1.2, gores=(-1.6, 1.6), follow=.7, shin=.45, seconds=1.5, grow=1., tear=None, drop=.02, layer=True, thick=.006, creases=1., level=1):
    """A gathered skirt from a waistband."""
    s = Sheet(1); s.drop(np.abs(s.C[s.F][:, :, 0]).max(1) > .3); s.cut(lambda s: s.C[:, 1] - y); s.cut(lambda s: y + drop - s.C[:, 1]); s.largest(); s.seam(lambda s: s.C[:, 2] - .0)
    return b.cloth(s, reg, ease, pin=1., grow=grow, thick=thick, skirt=dict(length=length * b.k, flare=flare, fullness=fullness, gather=gather, gores=gores, follow=follow, shin=shin), bend=bend, tri=tri, seconds=seconds, mu=.2, tear=tear, layer=layer, creases=creases, level=level)


def panel_down(b, reg, y=1.03, width=.42, length=.62, at=0., spread=.10, tri=1100, gather=.8, lift=.006, taper=0., round_=0., cols=26, bend=1., follow=.75, rows=None, seconds=1.1, sag=0., bib=None, grow=1.02, wrap=None, metal=None, creases=1., stitch=None):
    """Apron or tabard: hangs from a line round the waist (angle `at`, 0 = front)."""
    P, out = girdle(b, y, 0., 72, lift); a = np.arctan2(out[:, 0], out[:, 2]); per = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1).sum(); wa = width / per * 2 * np.pi; an = at + np.linspace(-.5, .5, cols) * wa; o = np.argsort(a); f = lambda x: np.stack([np.interp((x + np.pi) % (2 * np.pi) - np.pi, a[o], P[o][:, i], period=2 * np.pi) for i in range(3)], 1); top_ = f(an); dr = np.stack([np.sin(an), 0 * an, np.cos(an)], 1); rows = rows or int(length / .017); t = np.linspace(0, 1, rows); G = np.stack([top_ + (dr * [1, 0, 1]) * (spread * length * tt) + np.cross(Y_, dr) * (np.linspace(-1, 1, cols) * width * .5 * taper * tt)[:, None] - Y_ * (length * tt * (1 - round_ * np.abs(np.linspace(-1, 1, cols)) ** 4 * tt))[:, None] for tt in t]); pin = np.zeros((rows, cols)); pin[0] = 1; g = np.exp(-t * length / .06)[:, None] * gather * np.ones(cols)
    return b.panel(G, reg, pin, gather=g, tri=tri, bend=bend, follow=follow, seconds=seconds, grow=grow, creases=creases, thick=.005, bond=("all", .035, .085))


def bib(b, reg, y0, y1, w0=.30, w1=.20, lift=.004, th=.003, rows=9, cols=9, front=1, **kw):
    """A flat piece following the chest or back, between two heights: apron bibs, stomachers, tabard fronts."""
    v = np.linspace(0, 1, rows); u = np.linspace(-1, 1, cols); y = y1 + (y0 - y1) * v; o = np.stack([np.stack([u * (w1 + (w0 - w1) * vv) / 2, np.full(cols, yy), np.full(cols, b.J[INDEX["spine"]][2])], 1) for vv, yy in zip(v, y)]); S = b.surf(); h, _ = S.ray(o.reshape(-1, 3), np.tile([0, 0, float(front)], (rows * cols, 1)), far=.6, first=False); h = np.where(h > 0, h, np.nan).reshape(rows, cols); m = np.nanmax(h, axis=1, keepdims=True); h = np.where(np.isnan(h), m * .5, h); Z = h.copy()
    for _ in range(3): Z[:, 1:-1] = np.maximum(h[:, 1:-1], .25 * Z[:, :-2] + .5 * Z[:, 1:-1] + .25 * Z[:, 2:]); Z[1:-1] = np.maximum(h[1:-1], .25 * Z[:-2] + .5 * Z[1:-1] + .25 * Z[2:])
    G = o + np.array([0, 0, front]) * (Z + lift)[..., None]; w = S.snap(G.reshape(-1, 3))[2].reshape(rows, cols, -1); b.tuck(Surf(*mesh(G, False)), edge=.004); b.slab(G, reg, w, N_=np.tile([0, 0, float(front)], (rows, cols, 1)), th=th, **kw); return G


def strap(b, pts, reg, width=.03, lift=.004, th=.003, k=26, closed=False, surf=None, wear=.5, up=None, smooth_=3):
    """A band laid over whatever is worn, through the given points."""
    S = surf or b.surf(); q = resample(np.asarray(pts, float), k, closed)[0]; q = fair(q, 3, closed); P, n, w = S.snap(q, lift)
    for _ in range(smooth_): Q = fair(P, 2, closed); s = S.side(Q); _, n, w = S.snap(Q); P = Q + n * np.maximum(lift - s, 0)[:, None]
    t = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0)); s = unit(np.cross(n, t)); w = fair(w, 4, closed); w /= w.sum(1, keepdims=True); G = np.stack([P + s * (width * x) + n * (-.0008 * abs(x) * 2) for x in (.5, 0, -.5)]); b.slab(G, reg, np.stack([w] * 3), N_=np.tile(n, (3, 1, 1)), th=th, closed=closed, wear=wear); return P, n, w


def head_box(b):
    """Centre and half axes of the skull (idle pose), from the body itself."""
    W = b.p.W[:13380]; m = W[:, INDEX["head"]] > .6; v = b.bv[m]; top_ = v[:, 1].max(); H = b.J[INDEX["head"]]; up = v[v[:, 1] > H[1] + (top_ - H[1]) * .55]; c = np.array([0, H[1] + (top_ - H[1]) * .55, (up[:, 2].max() + up[:, 2].min()) / 2]); return c, np.percentile(np.abs(up[:, 0]), 99), top_ - c[1], (up[:, 2].max() - up[:, 2].min()) / 2


def lathe(b, prof, reg, centre, rx, rz, tilt=0., k=28, th=.0025, wob=None, W=None, rings_=None, flip=False, wear=.4, smooth_top=True, flat=False, edge=None, **kw):
    """Turned shape on the head: profile of (radius factor, height in metres), brim to crown."""
    if not hasattr(b, "brim"):                                                  # where the hat closes on the head: hair above this line stays under it. (height over the eyes, rise per metre forward)
        eye = b.p.J[INDEX["eye_L"]]; band = next((h for f, h in prof if f <= 1.035), prof[0][1]); sl = -np.sin(np.radians(tilt)); b.brim = [float(centre[1] + band - eye[1] + sl * (eye[2] - centre[2])), float(sl)]
    b.headgear = getattr(b, "headgear", "hat"); a = np.linspace(0, 2 * np.pi, k, endpoint=False); R = rot([1, 0, 0], tilt); w = np.zeros(len(b.J)); w[INDEX["head"]] = 1; w = w if W is None else W; G = []
    for i, (r, y) in enumerate(prof): e = np.stack([np.sin(a) * rx * r, np.full(k, y, float), np.cos(a) * rz * r], 1); e = e if wob is None else wob(a, i / (len(prof) - 1), e); G.append(e)
    G = np.array(G) @ R.T + centre; o = np.stack([np.sin(a), 0 * a + .35, np.cos(a)], 1) @ R.T; b.slab(G, reg, w, N_=np.tile(o, (len(prof), 1, 1)), th=th, closed=True, wear=wear, edge=edge if edge is not None else 0 if prof[-1][0] < .3 else None, **kw)
    if prof[-1][0] < .3: c = G[-1].mean(0); b.solid(np.concatenate([G[-1], [c + R @ np.array([0, .001, 0])]]), [[i, (i + 1) % k, k] for i in range(k)], reg, w, Nn=np.tile(R @ np.array([0, 1., 0]), (k + 1, 1)))
    return G, a


def hood(b, reg, tri=1300, ease=.018, bend=.8, seconds=.7, grow=1.04, face=.045, chin=128, low=.0, thick=.008, peak=0., out=0., neck_=.05, creases=1.3, front_drop=0., tilt=.42):
    """Cloth over the head: headscarf, coif, wimple or cowl. Arcs round the face travel back over the skull and close behind it.
    face = metres the opening stands in front of the ears, chin = how far (degrees from the crown) it wraps under the jaw."""
    c, rx, ry, rz = head_box(b); rows, cols = 17, 31; S = b.body; cy = c[1] - .035 * b.k; c0 = np.array([0, cy, c[2]]); G = np.zeros((rows, cols, 3)); O = np.zeros((rows, 3)); D = np.zeros((rows, cols, 3)); R = np.zeros((rows, cols))
    for i, s in enumerate(np.linspace(0, 1, rows)):
        al = np.radians(86) * smooth(.30, 1., s) ** .9; T = np.radians(chin + (179 - chin) * smooth(.35, .75, s)); th = np.linspace(-T, T, cols); o = c0 + np.array([0, 0, (face + out) * (1 - s / .45) if s < .45 else -.25 * rz * smooth(.45, 1, s)]); d = np.stack([np.sin(th) * np.cos(al), np.cos(th) * np.cos(al), np.full(cols, -np.sin(al)) + tilt * np.cos(th) * max(0., 1 - s / .42)], 1); d = unit(d); o2 = o.copy(); o2[2] = min(o2[2], c0[2] + face); h, _ = S.ray(np.tile(o2, (cols, 1)), d, far=.24, first=False); O[i], D[i] = o, d; R[i] = np.where(h > 0, h, np.nan)
    b.headgear = "hood"; med = np.nanmedian(R); R = np.where(np.isnan(R), med, R); R = np.minimum(R, med * 1.45); R0 = R.copy()
    for _ in range(4): R[1:-1] = np.maximum(R0[1:-1], .25 * R[:-2] + .5 * R[1:-1] + .25 * R[2:]); R[:, 1:-1] = np.maximum(R0[:, 1:-1], .25 * R[:, :-2] + .5 * R[:, 1:-1] + .25 * R[:, 2:])
    G = O[:, None] + D * (R + ease)[..., None]; s = np.linspace(0, 1, rows)[:, None]; th = np.linspace(-1, 1, cols)[None]; up = np.exp(-(th / .35) ** 2)
    G[..., 1] += peak * up * smooth(.1, .5, s) * .5 - front_drop * up * smooth(.2, 0, s); G[..., 2] -= peak * up * smooth(.4, 1., s) * 1.2; G[..., 1] -= (low + neck_ * smooth(.3, .8, s)) * smooth(.62, 1, np.abs(th)) * smooth(1., .85, s)
    pin = np.zeros((rows, cols)); pin[:2] = 1; pin[-1] = 1; shut = np.linspace(0, 1, rows) > .72; G[shut, 0] = G[shut, -1] = .5 * (G[shut, 0] + G[shut, -1]); pin[shut, 0] = pin[shut, -1] = 1; w = np.zeros((rows * cols, len(b.J))); y = G.reshape(-1, 3)[:, 1]; nk = b.J[INDEX["head"]][1]; m = smooth(nk - .07, nk + .03, y); w[:, INDEX["head"]] = m; w[:, INDEX["neck"]] = 1 - m
    return b.panel(G, reg, pin, W=w, tri=tri, bend=bend, seconds=seconds, grow=grow, thick=thick, creases=creases)


def shawl(b, reg, radius=(.05, .25), rows=13, cols=48, tri=1500, open_=.0, drop=.0, bend=1.2, lift=.012, seconds=1.2, grow=1.02, y=None, front=.10, back=.06, flare=.45, pinr=2, wrinkle=1., gather=0., tear=None, gap_=0., up=None, thick=.008, rim=.0035, hang=.30):
    """Cape, capelet or shawl: rings of cloth from the base of the neck out over the shoulders, open at the front by `gap_` radians."""
    nk = b.J[INDEX["neck"]]; c = np.array([0, (nk[1] - .055 * b.k) if y is None else y, nk[2] - .012]); closed = gap_ <= 0; a = np.linspace(-np.pi, np.pi, cols, endpoint=False) if closed else np.linspace(gap_, 2 * np.pi - gap_, cols); d = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); r0, r1 = radius; S = b.surf(); t = np.linspace(0, 1, rows); G = []
    fr = front * (.5 + .5 * np.cos(a)) + back * (.5 - .5 * np.cos(a))
    for tt in t:
        r = r0 + (r1 - r0) * tt; ex = 1 + .35 * np.abs(np.sin(a)) * tt; p = c + d * (r * ex)[:, None] + Y_ * (.03 * (1 - tt) + .05)
        o = p.copy(); o[:, 1] = nk[1] + .030 * b.k; h, _ = S.ray(o, np.tile([0, -1., 0], (cols, 1)), far=.8); yy = np.where(h > 0, o[:, 1] - h + lift, c[1] - .5); yy = np.maximum(yy, c[1] - (r - r0) * (1 - flare) - fr * tt); p[:, 1] = yy; G.append(p)
    G = np.array(G); 
    for _ in range(3): G[1:-1] = .5 * G[1:-1] + .25 * (G[:-2] + G[2:])
    pin = np.zeros((rows, cols)); pin[:pinr] = 1; W = S.snap(G.reshape(-1, 3))[2]; ch = np.zeros_like(W); ch[:, INDEX["chest"]] = 1; fr_ = hang * np.repeat(t, cols)[:, None]; W = W * (1 - fr_) + ch * fr_; return b.panel(G, reg, pin, W=W, closed=closed, tri=tri, bend=bend, seconds=seconds, grow=grow, gather=np.exp(-t * (r1 - r0) / .05)[:, None] * gather * np.ones(cols), thick=thick, creases=wrinkle, tear=tear, rim=rim, bond=("arms", .030, .115))


def robe(b, reg, length=.95, sleeve=1.9, waist=1.10, flare=.22, ease=.018, sleeve_ease=.03, opening=None, tri=4200, bend=1.6, tear=None, collar_=None, gather=.0, fullness=1.05, drop=.0, wide=.0, seconds=1.5, metal=None, follow=.7, shin=.5, grow=1.02, bell=0., thick=.006, v=None, creases=1., gores=(-2., -.8, .8, 2.), quilt=None, mu=.3, belt_pin=False, vent=None, centre_back=True, rim=.0035):
    """One long garment from the shoulders down: tunics, gowns, cassocks, robes."""
    arm = lambda s: np.where(on_arm(s), np.maximum(s.field("arm"), 0), 0); s = top(waist, sleeve, opening=opening, drop=drop, wide=wide, v=v, centre_back=centre_back)
    e = lambda s: ease * (arm(s) == 0) + (arm(s) > 0) * (ease * .8 + sleeve_ease * smooth(.1, 1.0, arm(s)) + bell * smooth(1.0, 2.0, arm(s)))
    return b.cloth(s, reg, e, grow=lambda s: np.where(arm(s) > .3, grow + .02, grow), bend=bend, pin=lambda s: ((neckline(s, drop, wide) < .014) | (belt_pin and (s.C[:, 1] < waist + .008))).astype(float), goal=lambda s: .12 * smooth(1.36, 1.44, s.C[:, 1]) * (arm(s) < .15), skirt=dict(length=length * b.k, flare=flare, fullness=fullness, follow=follow, gores=gores, shin=shin, gather=gather, vent=vent), seconds=seconds, thick=thick, tri=tri, mu=mu, creases=creases, tear=tear, quilt=quilt, rim=rim)


def cuirass(b, metal, leather=None, brass=None, y0=1.045, tri=1300, ease=.022, back=True, keel=.018, arm=.030, neck=(.035, .028)):
    """Breast and back plate, beaten smooth, with straps and a rolled edge."""
    s = Sheet(1); s.cut(lambda s: s.C[:, 1] - y0 - .02 * np.cos(np.clip(s.C[:, 0] / .16, -1, 1) * np.pi) * 0); s.cut(lambda s: -armhole(s, arm)); s.cut(lambda s: neckline(s, *neck)); s.largest(); s.seam(lambda s: s.C[:, 2] + .012)
    def sh(s, X, R):
        A = adj(s.F, len(X)); bd = np.zeros(len(X), bool); bd[boundary(tris(s.F))] = True; Y = X.copy(); body = X.copy(); n = normals(X, tris(s.F))
        for _ in range(90): Q = A @ Y; Y = Y + .6 * (Q - Y); d = ((body - Y) * n).sum(1); Y += n * np.maximum(d + .002, 0)[:, None]
        C = s.C; front_ = smooth(.03, .07, C[:, 2]); Y[:, 2] += keel * front_ * np.exp(-np.abs(C[:, 0]) / .035) * smooth(1.42, 1.25, C[:, 1]) * smooth(y0 - .02, y0 + .12, C[:, 1]); Y += n * (.012 * smooth(y0 + .035, y0, C[:, 1]))[:, None]; return Y, Y.copy()
    def wt(s, W): R = np.zeros_like(W); t = smooth(1.05, 1.22, s.C[:, 1]); R[:, INDEX["chest"]] = t; R[:, INDEX["spine"]] = 1 - t; return R
    d = b.cloth(s, metal, ease, shape=sh, weights=wt, seconds=0, tri=tri, creases=0, pucker=0., rim=.004)
    for lp, closed in d._loops:                                               # rolled edges
        if len(lp) < 30: continue
        k = int(np.clip(np.linalg.norm(np.diff(d.Y[lp], axis=0), axis=1).sum() / .028, 12, 40)); P, W = resample(d.Y[lp], k, True, d.W[lp]); b.tube(P + 0, .0042, metal, W / W.sum(1, keepdims=True), seg=5, closed=True, wear=.7)
    if leather is not None:
        sh_ = b.J[INDEX["neck"]]
        for sg in (1, -1):
            x = sg * .088 * b.k; ys = d.surf.P[:, 1].max(); pts = [[x * 1.0, sh_[1] - .115 * b.k, .14], [x * 1.02, sh_[1] - .055 * b.k, .06], [x * 1.05, sh_[1] - .035 * b.k, -.01], [x * 1.0, sh_[1] - .06 * b.k, -.07], [x * .97, sh_[1] - .095 * b.k, -.10]]; P, n, w = strap(b, pts, leather, width=.030, lift=.004, k=16)
            if brass is not None: [b.dome(P[i] + n[i] * .001, n[i], brass, w[i], r=.007, h=.004) for i in (1, -2)]
    return d


def pauldron(b, side, metal, trim=None, plates=((.075, .165, .020), (.030, .110, .026), (-.074, .062, .032)), span=112, cols=15, rivets=True, size=1.):
    """Overlapping shoulder plates, beaten round and riveted: (from, to, clearance) along the arm in metres."""
    sg = 1 if side == "L" else -1; sh, el = b.J[INDEX[f"upper_arm_{side}"]], b.J[INDEX[f"forearm_{side}"]]; k = b.k * size; u = unit(el - sh); o = unit(np.array([sg * .80, .60, .0]) - u * (np.array([sg * .80, .60, 0]) @ u)); f = np.cross(u, o); f *= np.sign(f[2]); ph = np.radians(np.linspace(-span, span, cols)); d = o * np.cos(ph)[:, None] + f * np.sin(ph)[:, None]; S = b.surf(); base = []
    for s in np.linspace(-.02, .16, 7) * k: h, _ = S.ray(np.tile(sh + u * s, (cols, 1)), d, far=.2, first=False); h = np.where(h > 0, h, np.nan); base.append(np.where(np.isnan(h), np.nanmedian(h), h))
    base = np.array(base); base = np.minimum(base, np.median(base) * 1.45); r0 = fair(np.median(base, 0)[:, None], 6)[:, 0]; r0 = np.maximum(r0, np.percentile(base, 60)); W = np.zeros(len(b.J))
    for i, (s0, s1, e) in enumerate(plates):
        rows = 10 if i == len(plates) - 1 else 5; t = np.linspace(0, 1, rows); G = []
        for tt in t:
            s = s0 + (s1 - s0) * tt; rr = r0 + e
            if s < .01: q = np.clip((.01 - s) / .085, 0, .985); rr = rr * np.sqrt(1 - q ** 2)                  # the cop closes towards the neck
            wing = 1 + .06 * smooth(.8, 1, tt); cut = np.cos(ph) * .010 + (-.012 * (np.abs(ph) / ph.max()) ** 2); G.append(sh + u * ((s + cut * tt) * k)[:, None] + d * (rr * wing)[:, None] + o * (.010 * (1 - tt) * (i == len(plates) - 1)))
        G = np.array(G); w = np.zeros(len(b.J)); a = [.95, .80, .45][i] if len(plates) == 3 else .5; w[INDEX[f"upper_arm_{side}"]] = a; w[INDEX[f"shoulder_{side}"]] = 1 - a; b.slab(G, metal, w, N_=np.tile(d, (rows, 1, 1)), th=.0032, wear=.6); b.tube(G[-1] + d * .001, .0030, trim if trim is not None else metal, w, seg=5, wear=.7)
        if rivets: n = unit(d); [b.dome(G[-1][j] * .75 + G[-2][j] * .25 + n[j] * .002, n[j], trim if trim is not None else metal, w, r=.0055, h=.0035, seg=6) for j in (2, cols // 2, cols - 3)]
    return W


def fauld(b, y, metal, trim=None, lames=3, depth=.050, k=40, flare=.007):
    """Hoops of plate below the breastplate, each tucked under the one above. Returns the lowest edge (points, outward)."""
    k = b.q(k, 24); edge = None
    for i in range(lames):
        a, z = y - (i * depth - .006) * b.k, y - ((i + 1) * depth + .008) * b.k; rows = []
        for t in np.linspace(0, 1, 4): P, out = girdle(b, a + (z - a) * t, 0, k, .010 + (lames - i) * .0022 + flare * (i + t)); rows.append(P)
        G = np.array(rows); W = np.stack([hip_weights(b, r, .85) for r in rows]); b.slab(G, metal, W, N_=np.tile(out, (4, 1, 1)), th=.0030, closed=True, wear=.6); edge = (G[-1], out, W[-1])
        if trim is not None: b.tube(G[-1] + out * .001, .0026, trim, W[-1] / W[-1].sum(1, keepdims=True), seg=5, closed=True, wear=.6)
    return edge


def tassets(b, y, metal, leather, trim=None, length=.20, at=.62, span=.46, cols=11, plates=3):
    """Thigh plates hung from the fauld on straps; they swing with the leg."""
    k = 48
    for sg, q in ((1, "L"), (-1, "R")):
        a = sg * at + np.linspace(-span, span, cols); w = np.zeros(len(b.J)); w[INDEX["hips"]] = .42; w[INDEX[f"thigh_{q}"]] = .58; L = length * b.k / plates
        for i in range(plates):
            rows = []
            for t in np.linspace(0, 1, 5):
                h = y - (i * L - .010 * b.k * (i > 0)) - (L + .012 * b.k) * t; P, dr = girdle(b, h, 0, k, .020 + .0026 * (plates - i) + .010 * (i + t) / plates); an = np.arctan2(dr[:, 0], dr[:, 2]); r = np.linalg.norm((P - [0, 0, b.J[INDEX["hips"]][2]])[:, [0, 2]], axis=1)
                aa = a if i < plates - 1 else sg * at + (a - sg * at) * (1 - .30 * t ** 2); rr = np.interp(aa, an, r, period=2 * np.pi); d = np.stack([np.sin(aa), 0 * aa, np.cos(aa)], 1); X = d * rr[:, None]; X[:, 1] = h - .012 * b.k * (1 - ((a - sg * at) / span) ** 2) * t; X[:, 2] += b.J[INDEX["hips"]][2]; rows.append(X)
            G = np.array(rows); b.slab(G, metal, w, N_=np.tile(d, (5, 1, 1)), th=.0032, wear=.6)
            if trim is not None: b.tube(G[-1] + d * .001, .0026, trim, w, seg=5, wear=.6)
            [b.dome(G[1][j] + d[j] * .002, d[j], trim if trim is not None else metal, w, r=.0055, h=.0035, seg=6) for j in (1, cols - 2)]


def sash(b, y, reg, width=.10, tails=True, side=1, folds=4, k=40, tilt=.0):
    """A soft waist sash with rolled folds, knotted at the hip."""
    P, out = girdle(b, y, tilt, k, .006); W = hip_weights(b, P, .6); m = 11; v = np.linspace(-1, 1, m); a = np.arctan2(out[:, 0], out[:, 2]); pr = np.stack([np.stack([.007 * (1 - v0 ** 2) + .0035 * np.cos(v0 * np.pi * folds + 1.1 * np.sin(a * 2) + .6 * np.sin(a * 5)), np.full(k, -v0 * width / 2) + .006 * np.sin(a + v0 * 2)], 1) for v0 in v]); G = b.flange(P, out, np.broadcast_to(Y_, P.shape), pr, reg, W, closed=True, th=.004, sense=None, wear=.3); b.wear(Surf(G.reshape(-1, 3), mesh(G, True)[1], np.tile(W, (m, 1))), cloth_only=True)
    if tails:
        an = side * .95; i = int(np.argmin(np.abs(a - an))); n, p, w = out[i], P[i], W[i]; s = np.cross(Y_, n); b.dome(p + n * .012, n, reg, w, r=.026, h=.020, seg=10, rings=3)
        for dx, L in ((-.012, .34), (.016, .27)): c = 6; r = int(L / .018); X = np.stack([np.stack([p + n * (.020 + .006 * np.cos(u * 6)) + s * (dx + u * (.022 + .030 * t)) - Y_ * (L * t + .01) for u in np.linspace(-1, 1, c)]) for t in np.linspace(0, 1, r)]); pin = np.zeros((r, c)); pin[0] = 1; b.panel(X, reg, pin, tri=130, bend=1., seconds=.7, ups=1, thick=.006, layer=False)
    return P


def chain(b, pts, metal, r=.0045, k=46, pendant=True, lift=.004, seg=5):
    """A livery collar of beads with a medallion."""
    S = b.surf(); q = fair(resample(np.asarray(pts, float), k, False)[0], 3); zc = b.J[INDEX["spine"]][2]; h, _ = S.ray(np.stack([q[:, 0], q[:, 1], 0 * q[:, 0] + zc], 1), np.tile([0, 0, 1.], (k, 1)), far=.6, first=False); h = np.where(h > 0, h, np.median(h[h > 0])); h = np.maximum(h, fair(h[:, None], 25)[:, 0]); P = np.stack([q[:, 0], q[:, 1], zc + fair(h[:, None], 4)[:, 0] + lift + r], 1); _, n, w = S.snap(P); w = fair(w, 6); w /= w.sum(1, keepdims=True); b.tube(P, r, metal, w, seg=seg, taper=np.where(np.arange(k) % 2 == 0, 1.15, .45), wear=.5)
    if pendant: i = int(np.argmin(P[:, 1])); c = P[i] - Y_ * .022; c, m, ww = (x[0] for x in S.snap(c, .003)); b.dome(c, m, metal, ww, r=.021, h=.006, seg=14, rings=3, dish=.3); b.dome(c + m * .004, m, metal, ww, r=.009, h=.005, seg=8)



def neck_loop(b, d):
    """The boundary that passes behind the neck."""
    c = b.J[INDEX["neck"]] + [0, -.02, -.06]; return min(d._loops, key=lambda l: np.linalg.norm(d.Y[l[0]] - c, axis=1).min())


def neck_path(b, d, low=1.30, k=30):
    """The neckline of a draped garment as an open (front to front) or closed curve: points, outward directions, weights."""
    lp, closed = neck_loop(b, d); P, W, C = d.Y[lp], d.W[lp], d.at["C"][lp]; nk = b.J[INDEX["neck"]]; a = np.arctan2(P[:, 0], P[:, 2] - nk[2]); up = C[:, 1] > np.interp(np.abs(a), [0, 3.2], [low, 1.42]); up |= (neckline(None, C=C) < .03) & (C[:, 1] > low); up |= np.ptp(C[:, 0]) < 1e-9
    if up.all(): i0 = int(np.argmin(np.abs(a))); P, W = np.roll(P, -i0, 0), np.roll(W, -i0, 0); P, W = np.concatenate([P, P[:1]]), np.concatenate([W, W[:1]])
    else: i0 = int(np.where(~up)[0][0]) if closed else 0; P, W, up = np.roll(P, -i0, 0), np.roll(W, -i0, 0), np.roll(up, -i0); s = np.where(up)[0]; P, W = P[s[0]:s[-1] + 1], W[s[0]:s[-1] + 1]
    P, W = resample(P, k, False, W); P = fair(P, 5); c = P.mean(0); out = P - c; out[:, 1] = 0; return P, unit(out), W / W.sum(1, keepdims=True)


def stand_collar(b, d, reg, h=.045, lean=.02, th=.004, inner=None, k=28, trim=None, r=.002, low=1.36, front=.7, inh=.007, gapx=.0):
    """An upright collar; `inner` shows an edge of shirt above it, `trim` pipes the top."""
    P, out, W = neck_path(b, d, low, k); e = np.abs(np.linspace(-1, 1, k)); hh = h * (front + (1 - front) * smooth(1., .6, e)); nW = np.zeros_like(W); nW[:, INDEX["neck"]] = 1
    pr = np.array([np.stack([lean * t * hh + .001, hh * t], 1) for t in (-.08, .3, .65, 1.)]); w = np.stack([W, W, W * .8 + nW * .2, W * .65 + nW * .35]); G = b.flange(P, out, np.broadcast_to(Y_, P.shape), pr, reg, w, closed=False, th=th, good="out", clear=(b.body, slice(0, None)), gap=.006, wear=.35)
    if (np.cross(G[0, 1] - G[0, 0], G[1, 0] - G[0, 0]) @ out[0]) < 0: pass
    if trim is not None: b.tube(np.concatenate([G[0][:1], G[-1], G[0][-1:]]) if True else G[-1], r, trim, np.concatenate([w[0][:1], w[-1], w[0][-1:]]), seg=5)
    if inner is not None: q = np.array([np.stack([lean * hh + 0 * hh - .005 - .001, hh + v], 1) for v in (-.018, -.002, inh)]); b.flange(P, out, np.broadcast_to(Y_, P.shape), q, inner, w[-1], closed=False, th=.0018, good="out", clear=(b.body, slice(0, None)), gap=.0035)
    return G


def piping(b, surf, pts, reg, r=.0022, k=20, lift=.001, closed=False, seg=5):
    """Cord sewn along a line on a surface."""
    q = resample(np.asarray(pts, float), k, closed)[0]; P, n, w = surf.snap(q, lift); P = fair(P, 1, closed); w = fair(w, 2, closed); b.tube(P, r, reg, w / w.sum(1, keepdims=True), seg=seg, closed=closed); return P, n


def front_line(b, surf, y0, y1, x=0., k=20, back=False):
    """Points down the middle of the chest (or back) of a surface."""
    ys = np.linspace(y0, y1, k); s = -1. if back else 1.; h, _ = surf.ray(np.stack([0 * ys + x, ys, 0 * ys + b.J[INDEX["spine"]][2] + .02], 1), np.tile([0, 0, s], (k, 1)), far=.6, first=False); ok = h > 0; return np.stack([0 * ys + x, ys, b.J[INDEX["spine"]][2] + .02 + s * h], 1)[ok]


def placket(b, d, reg, y0, y1, metal=None, nb=6, width=.028, x=.0, r=.008, k=14, trim=None):
    """The overlapped, buttoned edge down a front."""
    q = front_line(b, d.surf, y0, y1, x, k); q[:, 2] = fair(q[:, 2:3], 2)[:, 0]; G = np.stack([d.surf.snap(q + np.array([u, 0, 0]), l)[0] for u, l in ((-width, .001), (-width * .8, .0034), (-width * .35, .004), (0., .004))]); w = d.surf.snap(q)[2]; b.slab(G, reg, w, N_=np.tile([0, 0, 1.], (4, len(q), 1)), th=.0035, wear=.45)
    if metal is not None and nb: buttons(b, Surf(*mesh(G, False)), G[2][np.linspace(1, len(q) - 2, nb).round().astype(int)], metal, r=r, h=r * .5)
    if trim is not None: b.tube(G[3] + [0, 0, .001], .0019, trim, w, seg=5)
    return G


def lacing(b, surf, y0, y1, w, reg, n=6, r=.0019, lift=.003, eye=None, taper=.6):
    """Criss-cross lacing down a bodice, tied at the top."""
    ys = np.linspace(y1, y0, n); q = front_line(b, surf, y0, y1, 0, 2); z = q[:, 2].max() + .03; pts = []
    for s in (1, -1):
        p = [[s * (1 if i % 2 == 0 else -1) * w * .5 * (1 - (1 - taper) * i / (n - 1)), y, z] for i, y in enumerate(ys)]; q2 = resample(np.array(p), n * 3, False)[0]; P, nn, ww = surf.snap(q2, lift); b.tube(P, r, reg, ww, seg=4)
        if eye is not None: E, en, ew = surf.snap(np.array(p), .001); [b.dome(E[i], en[i], eye, ew[i], r=.0045, h=.002, seg=6) for i in range(n)]
    P, nn, ww = surf.snap(np.array([[0, ys[0] + .004, z]]), .006); p, m, w0 = P[0], nn[0], ww[0]
    for s in (1, -1):                                                                             # the bow
        t = np.linspace(0, 1, 7); q = p + np.outer(np.sin(t * np.pi) * .030, [s * .9, .25, 0]) + np.outer(np.cos(t * np.pi) * .010 - .010, [0, 1, 0]) + np.outer(np.sin(t * np.pi) * .006, m); b.tube(q, r * 1.2, reg, w0, seg=4); q = p + np.outer(t, [s * .018, -.085, 0]) + np.outer(t, m * .002); Q, _, _ = surf.snap(q, .004); b.tube(Q, r * 1.2, reg, w0, seg=4)


def bodice(b, reg, hem=1.045, sleeve=0, neck=(.035, .035), tri=1700, ease=.004, bend=4., v=None, grow=1.0, sleeve_ease=.012, gather=0., inset=.0, thick=.0035, opening=None, points=.03, goal=.25, creases=.8, puff=None):
    """A fitted body, with or without sleeves, wide at the neck."""
    arm = lambda s: np.where(on_arm(s), np.maximum(s.field("arm"), 0), 0); hl = lambda C: C[:, 1] - hem + points * np.exp(-(C[:, 0] / .05) ** 2) * (C[:, 2] > .02); end = sleeve or 2.
    s = top(hem, sleeve, drop=neck[0], wide=neck[1], v=v, inset=inset, opening=opening, hemline=hl)
    e = lambda s: ease + (arm(s) > 0) * sleeve_ease * smooth(.05, .5, arm(s)) + (0 if puff is None else puff * np.exp(-((arm(s) - .38) / .30) ** 2) * (arm(s) > 0))
    return b.cloth(s, reg, lambda s: np.minimum(e(s), .012) if puff else e(s), e if puff else None, grow=grow, bend=bend, pin=lambda s: ((neckline(s, *neck) < .013) | ((hl(s.C) < .012) & (arm(s) == 0)) | ((arm(s) > end - .06) & (gather > 0))).astype(float), goal=lambda s: goal * (arm(s) == 0), tri=tri, thick=thick, seconds=.9, gather=lambda s: gather * smooth(end - .22, end - .02, arm(s)), creases=creases)


def rolled(b, d, side, reg, width=.045, k=20, bulk=.012):
    """A shirt sleeve rolled up into a soft doughnut."""
    k = b.q(k, 12)
    hd, el = b.J[INDEX[f"hand_{side}"]], b.J[INDEX[f"forearm_{side}"]]; lp, _ = d.loop(near=hd * .5 + el * .5) if side else None; P, W = resample(d.Y[lp], k, True, d.W[lp]); P = fair_ring(P, 6); W /= W.sum(1, keepdims=True); c = P.mean(0); ax = unit(el - hd); q = P - c; q -= np.outer(q @ ax, ax); out = unit(q); P = c + q; a = np.arange(k) * 2 * np.pi / k; wob = .0018 * np.sin(a * 3 + 1) + .0012 * np.sin(a * 7)
    pr = [np.stack([x + wob * (x > .003), np.full(k, y) + wob], 1) for x, y in ((-.002, .012), (.002, -.002), (bulk * .8, -.004), (bulk, .010), (bulk * .72, .017), (bulk * .98, .024), (bulk * .9, width), (.002, width + .003))]; b.flange(P, out, np.broadcast_to(ax, P.shape), np.array(pr), reg, W, closed=True, th=.001, clear=(d.surf, slice(2, None)), gap=.003, good="mid", wear=.3)


def shoes(b, reg, sole, top_=1.88, heel=.010, laces=None, metal=None, tri=900, buckle=False, **kw):
    d = boots(b, reg, sole, top_, heel=heel, tri=tri, slouch=.2, **{**dict(ease=.006, shaft=.002, creases=.8), **kw})
    for q in "LR":
        f, t = b.J[INDEX[f"foot_{q}"]], b.J[INDEX[f"toe_{q}"]]; sg = 1 if q == "L" else -1; a = np.array([f[0], .10 * b.k, f[2] + .045 * b.k]); e = np.array([t[0], .055 * b.k, t[2] - .010]); wd = np.zeros(len(b.J)); wd[INDEX[f"foot_{q}"]] = 1; S = d.surf
        if laces is not None:
            for i, u in enumerate(np.linspace(0, 1, 5)):
                c = a + (e - a) * u; x = np.linspace(-1, 1, 5); p = np.stack([c[0] + x * .020 * b.k, np.full(5, c[1] + .05), np.full(5, c[2]) + .004 * x * (1 if i % 2 else -1)], 1); h, _ = S.ray(p, np.tile([0, -1., 0], (5, 1)), far=.2); ok = h > 0
                if ok.all(): b.tube(p - Y_ * (h - .002)[:, None], .0026, laces, wd, seg=4)
        if buckle and metal is not None:
            c = a + (e - a) * .25; h, _ = S.ray(np.array([[c[0], c[1] + .06, c[2]]]), np.array([[0, -1., 0]]), far=.2)
            if h[0] > 0:
                c = np.array([c[0], c[1] + .06 - h[0], c[2]]); n = S.snap(c)[1][0]; s = np.array([1., 0, 0]); l = np.cross(s, n); G = np.stack([S.snap(c + s * x + l * y, .003)[0][0] for y in (-.012, .012) for x in np.linspace(-.032, .032, 7)]).reshape(2, 7, 3); b.slab(G, reg, wd, N_=np.tile(n, (2, 7, 1)), th=.003); q4 = np.array([c + n * .0065 + s * x * .017 + l * y * .015 for x, y in ((-1, -1), (-1, 1), (1, 1), (1, -1))]); b.tube(resample(q4, 12, True)[0], .0022, metal, wd, seg=5, closed=True, up=n)
    return d


def wraps(b, reg, side, y0=1.45, y1=1.95, n=7, limb="leg", width=.034, lift=.004):
    """Strips of cloth or hide bound round a shin or forearm."""
    a, c = (b.J[INDEX[f"shin_{side}"]], b.J[INDEX[f"foot_{side}"]]) if limb == "leg" else (b.J[INDEX[f"forearm_{side}"]], b.J[INDEX[f"hand_{side}"]]); S = b.surf(); ax = unit(a - c); u = unit(np.cross(ax, [0, 0, 1.])); f = np.cross(u, ax); m = b.q(11, 8) * n; an = np.linspace(0, 2 * np.pi * n * .96, m); t = (y0 - 1) + (y1 - y0) * np.linspace(0, 1, m); d = u * np.sin(an)[:, None] + f * np.cos(an)[:, None]; o = a + (c - a) * t[:, None]; h, _ = S.ray(o, d, far=.14, first=False); h = np.where(h > 0, h, np.median(h[h > 0])); h = fair(h[:, None], 2)[:, 0]
    P = o + d * (h + lift)[:, None]; w = S.snap(P)[2]; tn = unit(np.gradient(P, axis=0)); s = unit(np.cross(d, tn)); s *= np.sign((s @ ax).mean()); G = np.stack([P + s * (width * x) + d * z for x, z in ((.55, -.002), (.2, .0012), (-.35, .0008), (-.5, .001))]); b.slab(G, reg, np.stack([w] * 4), N_=np.tile(d, (4, 1, 1)), th=.0025, wear=.6, edge=-1)


def bag_hood(b, d, reg, size=1., low=1.36, k=30, lining=None):
    """A hood lying on the back."""
    P, out, W = neck_path(b, d, low, k); u = np.abs(np.linspace(-1, 1, k)); bk = smooth(.85, .15, u); z = size; pr = []
    for o, y, o2, y2 in ((0, -.006, 0, -.004), (.006, .034, .004, .022), (.022, .050, .012, .036), (.060, .046, .024, .032), (.100, .014, .034, .012), (.118, -.045, .036, -.012), (.104, -.105, .032, -.030), (.062, -.140, .022, -.044), (.02, -.140, .012, -.050)): pr.append(np.stack([(o * bk + o2 * (1 - bk)) * z, (y * bk + y2 * (1 - bk)) * z], 1))
    pr = np.array(pr); wob = .004 * np.sin(np.linspace(0, 19, k)); pr[3:7, :, 1] += wob; G = b.flange(P, out, np.broadcast_to(Y_, P.shape), pr, reg, W, closed=False, clear=(b.surf(), slice(4, None)), gap=.004, th=.004, fairn=1, wear=.3, good="up"); return G


def band_hem(b, d, reg, y, width=.055, lift=.002, k=40):
    """A ribbed band round the hips."""
    P, out = girdle(b, y, 0, k, lift, smoothn=2); W = hip_weights(b, P, .4); w = width / 2; b.flange(P, out, np.broadcast_to(Y_, P.shape), np.array([(-.004, w), (.001, w * .6), (.0015, 0), (.001, -w * .6), (-.003, -w)]), reg, W, closed=True, th=.004, wear=.3)
