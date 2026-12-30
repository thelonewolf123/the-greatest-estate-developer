"""Light for the inside of a house: daylight by the windows and the open door, fires and candles,
with the colour that wood, plaster and cloth give it on the way. Big plain faces are cut finer only
where the light on them changes. write_room() makes a .half file for tools/realism/pack_room.gd:

  CUSTOM0  rgb daylight (1 = as much as an open sky all round), a firelight
  CUSTOM1  rgb light thrown back from a patch of sun, a how much of that sun gets here  (only with sun=)
"""
import ctypes, json, math, os, subprocess
import numpy as np
import estate_kit as E
from estate_kit import unit
HERE = os.path.dirname(os.path.abspath(__file__))
# what each skin is on average, in linear light
MEAN = {0: (.701, .615, .469), 1: (.528, .445, .333), 2: (.229, .195, .144), 3: (.284, .244, .184), 4: (.172, .134, .088), 5: (.133, .099, .062), 6: (.127, .104, .063), 7: (.213, .153, .101), 8: (.125, .106, .081), 9: (.086, .061, .037), 10: (.143, .105, .072), 11: (.162, .14, .103), 12: (.184, .11, .076), 13: (.168, .152, .118), 14: (.102, .121, .03), 15: (.122, .068, .026), 16: (.262, .205, .13), 17: (.109, .066, .036), 32: (.195, .097, .062), 33: (.122, .121, .115), 34: (.679, .609, .491), 35: (.06, .055, .048), 36: (.658, .618, .561), 37: (.213, .156, .064), 38: (.122, .084, .043), 39: (.098, .081, .055), 40: (.141, .084, .05), 41: (.7, .665, .594), 42: (.45, .264, .109), 43: (.562, .524, .471)}
_lib = None
F = ctypes.POINTER(ctypes.c_float)
def fp(a): return a.ctypes.data_as(F)
def lib():
    global _lib
    if _lib is None:
        so = "/tmp/estate_lights.so"; src = os.path.join(HERE, "lights.cpp")
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): tmp = so + ".%d" % os.getpid(); subprocess.check_call(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", src, "-o", tmp]); os.replace(tmp, so)
        _lib = ctypes.CDLL(so)
    return _lib

def albedo(c, k):
    m = np.zeros((256, 3)); 
    for i, v in MEAN.items(): m[i] = v
    a = m[k] * c[:, :3] ** 2 * 4; a[k >= 60] = 0; return np.clip(a, 0, .85)

def pane(at, way, w, h, power=1.0, group=0):
    """A window as a light: middle, the way it shines, size."""
    n = unit(np.asarray(way, float)); r = unit(np.cross([0, 1, 0], n)); u = np.array([0, 1., 0]); at = np.asarray(at, float); return [*(at - r * w / 2 - u * h / 2), *(r * w), *(u * h), power, power, power, group, 0]

def flames(p, k):
    """Burning things as small round lights, one for each heap of flame."""
    out = []
    for skin, e in ((62, 6.0), (63, 5.0)):
        t = p.reshape(-1, 3, 3)[k[::3] == skin]
        if not len(t): continue
        A = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2; c = t.mean(1); left = np.ones(len(t), bool)
        while left.any(): i = np.argmax(left); near = left & (np.linalg.norm(c - c[i], axis=1) < .55); a = A[near].sum(); q = (c[near] * A[near, None]).sum(0) / max(a, 1e-9); left &= ~near; (out.append([*q, e * a / 4 / math.pi * 1.6, .12]) if a > .03 else None)
    return out

def corners(p, n): key = np.round(np.column_stack([p * 700, n * 14])).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); return first, inv.reshape(-1)

def cut(A, long_):
    """Halve every marked edge; both its triangles do it, so nothing opens up."""
    p, n, uv, c, k = A; m = len(p) // 3; ids = np.unique(np.round(p * 2000).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1, 3); a = ids; b = np.roll(ids, -1, 1); pair = np.minimum(a, b).astype(np.int64) * (ids.max() + 1) + np.maximum(a, b); u, inv = np.unique(pair.reshape(-1), return_inverse=True); hot = np.zeros(len(u), bool); np.logical_or.at(hot, inv.reshape(-1), long_.reshape(-1)); f = hot[inv.reshape(-1)].reshape(m, 3); cnt = f.sum(1)
    if not cnt.any(): return A, False
    V = np.concatenate([p, n, uv, c], 1).reshape(m, 3, -1); M = (V + np.roll(V, -1, 1)) / 2; out = [V[cnt == 0]]; kk = [k.reshape(m, 3)[cnt == 0]]; kr = k.reshape(m, 3)
    def turn(sel, to):                                                   # rotate each triangle so that edge `to` comes first
        i = (np.arange(3)[None] + to[:, None]) % 3; r = np.arange(len(sel))[:, None]; return V[sel][r, i], M[sel][r, i]
    s = np.where(cnt == 1)[0]
    if len(s): v, e = turn(s, f[s].argmax(1)); out += [np.stack([v[:, 0], e[:, 0], v[:, 2]], 1), np.stack([e[:, 0], v[:, 1], v[:, 2]], 1)]; kk += [kr[s]] * 2
    s = np.where(cnt == 2)[0]
    if len(s): v, e = turn(s, ((~f[s]).argmax(1) + 1) % 3); out += [np.stack([v[:, 0], e[:, 0], v[:, 2]], 1), np.stack([e[:, 0], e[:, 1], v[:, 2]], 1), np.stack([e[:, 0], v[:, 1], e[:, 1]], 1)]; kk += [kr[s]] * 3
    s = np.where(cnt == 3)[0]
    if len(s): v, e = V[s], M[s]; out += [np.stack([v[:, 0], e[:, 0], e[:, 2]], 1), np.stack([e[:, 0], v[:, 1], e[:, 1]], 1), np.stack([e[:, 2], e[:, 1], v[:, 2]], 1), e]; kk += [kr[s]] * 4
    o = np.concatenate(out).reshape(-1, V.shape[2]); return (o[:, :3], o[:, 3:6], o[:, 6:8], o[:, 8:8 + c.shape[1]], np.concatenate(kk).reshape(-1)), True

def edges(p): t = p.reshape(-1, 3, 3); return np.linalg.norm(np.roll(t, -1, 1) - t, axis=2)

def even(pts, nr, soft, calm, wide):
    from scipy.spatial import cKDTree
    T = cKDTree(pts); d, j = T.query(pts, k=16, distance_upper_bound=.35, workers=-1); ok = np.isfinite(d); j = np.where(ok, j, 0); same = ok & ((nr[j] * nr[:, None]).sum(2) > .5); near = np.where(same[..., None], soft[j], np.nan)
    with np.errstate(all="ignore"):
        import warnings; warnings.simplefilter("ignore"); mid = np.nanmedian(near, 1); mid = np.where(np.isfinite(mid), mid, soft)
    soft = np.minimum(soft, mid * 1.5 + 1e-4)                             # single bright specks go
    for q in (1.0, .7): reach = np.where(wide, calm * 2.2, calm)[:, None] * q; d, j = T.query(pts, k=24, distance_upper_bound=.5, workers=-1); ok = np.isfinite(d); j = np.where(ok, j, 0); w = np.where(ok, np.exp(-(np.where(ok, d, 0) / reach) ** 2), 0) * np.clip((nr[j] * nr[:, None]).sum(2), 0, 1) ** 3 + 1e-9; soft = (soft[j] * w[..., None]).sum(1) / w.sum(1)[:, None]
    return soft

def bake(A, dark, lights, rays, bounces, direct, calm, groups, lift, only=None):
    """Irradiance / pi at every corner of A: groups x 3."""
    p, n, uv, c, k = A; first, inv = corners(p, n); pts = (p[first] + n[first] * (np.isin(k[first], [0, 1]) * lift)[:, None]).astype(np.float32); nr = np.ascontiguousarray(n[first], np.float32); tri = np.ascontiguousarray(np.vstack([p.reshape(-1, 9), dark[0]]), np.float32); alb = np.ascontiguousarray(np.vstack([albedo(c[::3], k[::3]), dark[1]]), np.float32); L = np.ascontiguousarray(lights, np.float32); miss = np.array([1, 1, 1, 0], np.float32); res = []
    for d_, r_ in ((direct, 0), (0, rays)): o = np.zeros((len(pts), groups, 3), np.float32); lib().room(fp(tri), len(tri), fp(alb), fp(pts), fp(nr), len(pts), fp(L), len(L), groups, fp(miss), d_, r_, bounces, fp(o)); res.append(o)
    soft = even(pts, nr, res[1].reshape(len(pts), -1).astype(float), calm, np.isin(k[first], [0, 1])) if calm else res[1].reshape(len(pts), -1); return (res[0] + soft.reshape(res[0].shape))[inv]

def refine(A, dark, lights, groups, lift, coarse=1.2, fine=.18, steps=2, more=.6, lamp=True):
    while True:
        A, again = cut(A, (edges(A[0]) > coarse) & (A[4].reshape(-1, 3) < 60))
        if not again: break
    for i in range(steps):
        e = bake(A, dark, lights, 20, 2, 6, .10, groups, lift).reshape(len(A[0]), -1).reshape(-1, 3, groups * 3); v = np.stack([e[:, :, g * 3:g * 3 + 3].mean(2) for g in range(groups)], 2); q = np.log(v + .04); step = np.abs(np.roll(q, -1, 1) - q).max(2); A, again = cut(A, (step > more) & (edges(A[0]) > fine * 2) & (A[4].reshape(-1, 3) < 60))
        if not again: break
    return A

def save_room(m, name, around=None, panes=(), glow=1.0, rays=96, bounces=3, direct=16, calm=.10, lift=.012, skip=0, fill=.012, meta=None, fine=.18, more=.6, sun=None):
    """panes: lights from pane(). skip: that many triangles at the start only stand in the light.
    sun = (way to the sun, [windows as (axis, at, a0, a1, y0, y1)], strength): a morning sun of the room's own."""
    A = m.arrays(); p, n, uv, c, k = A; n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); q = skip * 3; D = [p[:q].reshape(-1, 9)]; G = [albedo(c[:q:3], k[:q:3])]
    if around is not None: d = around.arrays()[0].reshape(-1, 9); D.append(d); G.append(np.full((len(d), 3), (.42, .38, .31)))
    for l in panes: a, r, u = np.array(l[:3]), np.array(l[3:6]), np.array(l[6:9]); o = a - unit(np.cross(r, u)) * .03; D.append(np.array([[*o, *(o + r), *(o + r + u)], [*o, *(o + r + u), *(o + u)]])); G.append(np.zeros((2, 3)))      # what is behind a pane doesn't count twice
    dark = (np.vstack(D), np.vstack(G)); A = (p[q:], n[q:], uv[q:], c[q:], k[q:].astype(np.int64)); lamps = [[*l[:3], l[3], .05] for l in m.lamps] + flames(p, k); L = [list(l) for l in panes] + [[*l[:3], 0, 0, 0, 0, 0, 0, l[3], l[3] * .55, l[3] * .22, 1, -l[4]] for l in lamps]; groups = 2
    if not L: L = [[0, -99, 0, .1, 0, 0, 0, 0, .1, 0, 0, 0, 0, 1]]
    A = refine(A, dark, L, groups, lift, fine=fine, more=more); p, n, uv, c, k = A; e = bake(A, dark, L, rays, bounces, direct, calm, groups, lift); day = e[:, 0] * glow + fill * np.array([1.0, .93, .80]); fire = e[:, 1].sum(1) / 1.77; extra = None
    if sun: extra = sunlight(A, (np.vstack(D[:2 if around is not None else 1]), np.vstack(G[:2 if around is not None else 1])), sun, rays, bounces, calm, lift)
    write_room(name, p, n, uv, c, k, np.column_stack([day, fire]), extra, {**(meta or {}), "panes": [[float(v) for v in l[:9]] for l in panes]}); return len(p) // 3

def sunlight(A, dark, sun, rays, bounces, calm, lift):      # A and dark without their panes
    """What one low sun does: straight in by the windows (the shader cuts out the lead), and thrown back by floor and bed."""
    way, wins, power = sun; way = unit(np.asarray(way, float)); p, n, uv, c, k = A; first, inv = corners(p, n); pts = np.ascontiguousarray(p[first] + n[first] * (np.isin(k[first], [0, 1]) * lift)[:, None], np.float32); nr = np.ascontiguousarray(n[first], np.float32); solid = k[::3] < 60; tri = np.ascontiguousarray(np.vstack([p.reshape(-1, 9)[solid], dark[0]]), np.float32); alb = np.ascontiguousarray(np.vstack([albedo(c[::3], k[::3])[solid], dark[1]]), np.float32); far = np.full(len(pts), 99.0)
    for ax, at, a0, a1, y0, y1 in wins: i = 0 if ax == "x" else 2; t = (at - pts[:, i]) / (way[i] if abs(way[i]) > 1e-4 else 1e-4); far = np.where(t > 0, np.minimum(far, t), far)
    far = np.ascontiguousarray(np.maximum(far - .22, 0) * (far < 98), np.float32); w = np.ascontiguousarray(way, np.float32); v = np.zeros(len(pts), np.float32); lib().sees(fp(tri), len(tri), fp(pts), fp(nr), len(pts), fp(w), ctypes.c_float(.02), fp(far), fp(v))
    # each window as a tight panel just outside it, for what the floor gives back
    L = []
    for ax, at, a0, a1, y0, y1 in wins:
        i = 0 if ax == "x" else 2; mid = np.zeros(3); mid[i] = at; mid[2 - i] = (a0 + a1) / 2; mid[1] = (y0 + y1) / 2; r = unit(np.cross([0, 1, 0], -way)); u = unit(np.cross(-way, r)); far_ = mid + way * 14; s = .8; area = s * s; L.append([*(far_ - r * s / 2 - u * s / 2), *(r * s), *(u * s), *(np.array([1, .80, .56]) * power * math.pi * 14 ** 2 / area), 0, 1])
    L = np.ascontiguousarray(L, np.float32); o = np.zeros((len(pts), 1, 3), np.float32); lib().room(fp(tri), len(tri), fp(alb), fp(pts), fp(nr), len(pts), fp(L), len(L), 1, None, 0, rays * 2, bounces, fp(o)); b = even(pts, nr, o[:, 0].astype(float), calm, np.isin(k[first], [0, 1])); return np.column_stack([b, v])[inv]

def half(a, keep=5):
    """Half floats with fewer digits: steps of one and a half percent, and the file packs much better."""
    x = np.clip(a, 0, 60).astype("<f2").view("<u2").astype(int); s = 10 - keep; return (((x + (1 << (s - 1))) >> s) << s).astype("<u2").view("<f2")

def tidy(p, n, uv, *rest):
    """Join equal corners and put neighbours next to each other, so the file packs well."""
    p = np.round(p * 1000) / 1000; n = np.round(n * 60) / 60; uv = np.round(uv * 512) / 512; row = np.column_stack([np.round(p * 1000), np.round(n * 60), np.round(uv * 512), *[r.view("<u2") if r.dtype == np.float16 else r for r in rest]]).astype(np.int64); _, first, inv = np.unique(row, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); q = p[first]; g = np.round((q - q.min(0)) / max((q.max(0) - q.min(0)).max(), 1e-6) * 1023).astype(np.int64); code = np.zeros(len(q), np.int64)
    for i in range(10):
        for a in range(3): code |= ((g[:, a] >> i) & 1) << (3 * i + a)
    o = np.lexsort((uv[first, 0], n[first, 1], n[first, 0], code)); back = np.empty(len(o), int); back[o] = np.arange(len(o)); T = back[inv].reshape(-1, 3); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; r = T.argmin(1); T = T[np.arange(len(T))[:, None], (np.arange(3)[None] + r[:, None]) % 3]; T = T[np.argsort(T[:, 0], kind="stable")]; first = first[o]
    return [x[first] for x in (p, n, uv, *rest)], T

def write_room(name, p, n, uv, c, k, a, b=None, meta=None):
    col = np.clip(c[:, :3] * np.where(k >= 60, 1, 1 - .30 * c[:, 3])[:, None], 0, 1); col = np.round(np.column_stack([col, k / 255]) * 255).astype(np.uint8); (p, n, uv, col, *light), T = tidy(p, n, uv, col, half(a), *([half(b)] if b is not None else [])); os.makedirs(E.RAW, exist_ok=True)
    with open(f"{E.RAW}/{name}.half", "wb") as f:
        h = json.dumps({"verts": int(len(p)), "index": int(T.size), "custom1": b is not None, "meta": meta or {}}).encode(); f.write(np.uint32(len(h)).tobytes()); f.write(h); [f.write(q.astype("<f4").tobytes()) for q in (p, n, uv)]; f.write(col.tobytes()); [f.write(q.astype("<f2").tobytes()) for q in light]; f.write(T[:, ::-1].astype("<i4").tobytes())
