"""Tools for painting tiling materials out of numbers: noise that repeats, stones laid as
separate solids, thousands of straws, and the light that a height throws into its hollows.
Heights are in metres, pictures are square arrays, row 0 at the top, everything wraps."""
import math, os
import numpy as np
from numba import njit, prange, set_num_threads
set_num_threads(int(os.environ.get('SKIN_THREADS', os.cpu_count())))
from scipy import ndimage as nd
from PIL import Image

OUT = os.environ.get("ESTATE_SKINS", "/home/claude/skins")
N = 2048            # worked at twice the size, then averaged down


@njit(cache=True)
def _hash(ix, iy, s):
    n = (ix * 374761393 + iy * 668265263 + s * 974711) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return (n ^ (n >> 16)) & 0xffffffff

@njit(cache=True)
def _pn(x, y, px, py, s):
    fx = math.floor(x); fy = math.floor(y); u = x - fx; v = y - fy
    ix = int(fx); iy = int(fy); r = 0.0
    a = u * u * u * (u * (u * 6 - 15) + 10); b = v * v * v * (v * (v * 6 - 15) + 10)
    for i in range(2):
        for j in range(2):
            h = _hash((ix + i) % px, (iy + j) % py, s) * 1.4629181e-09        # to 0..2pi
            r += (math.cos(h) * (u - i) + math.sin(h) * (v - j)) * (a if i else 1 - a) * (b if j else 1 - b)
    return r * 1.5

@njit(parallel=True, cache=True)
def _noise_at(X, Y, px, py, octaves, gain, seed, ridged):
    out = np.zeros(X.shape, np.float32); H, W = X.shape
    for i in prange(H):
        for j in range(W):
            a = 1.0; t = 0.0; r = 0.0; f = 1
            for o in range(octaves):
                q = _pn(X[i, j] * f, Y[i, j] * f, px * f, py * f, seed + o * 131)
                if ridged: q = 1 - 2 * abs(q)
                r += q * a; t += a; a *= gain; f *= 2
            out[i, j] = r / t
    return out

_YX = {}
def coords(n=None):
    """x, y running 0..1 across and down."""
    n = n or N
    if n not in _YX:
        a = ((np.arange(n) + .5) / n).astype(np.float32); _YX[n] = np.meshgrid(a, a)
    return _YX[n]

def noise(fx, fy=None, octaves=1, seed=0, gain=.5, x=None, y=None, ridged=False):
    """Repeating noise, about -1..1. fx, fy: cells across and down (whole numbers). x, y may be bent."""
    fy = fy or fx; X, Y = coords()
    x = X if x is None else x; y = Y if y is None else y
    return _noise_at((x * fx).astype(np.float32), (y * fy).astype(np.float32), int(fx), int(fy), octaves, gain, seed, ridged)

@njit(parallel=True, cache=True)
def _sample(A, X, Y):
    H, W = A.shape; out = np.empty(X.shape, np.float32)
    for i in prange(X.shape[0]):
        for j in range(X.shape[1]):
            x = X[i, j] * W - .5; y = Y[i, j] * H - .5
            x0 = math.floor(x); y0 = math.floor(y); u = x - x0; v = y - y0
            a = int(x0) % W; b = (a + 1) % W; c = int(y0) % H; d = (c + 1) % H
            out[i, j] = (A[c, a] * (1 - u) + A[c, b] * u) * (1 - v) + (A[d, a] * (1 - u) + A[d, b] * u) * v
    return out

def sample(A, x, y): return _sample(np.asarray(A, np.float32), np.asarray(x, np.float32), np.asarray(y, np.float32))

@njit(parallel=True, cache=True)
def _lic(A, ang, L):
    H, W = A.shape; out = np.empty((H, W), np.float32)
    for i in prange(H):
        for j in range(W):
            s = A[i, j]; n = 1.0
            for d in (-1.0, 1.0):
                x = float(j); y = float(i)
                for k in range(L):
                    a = ang[int(y) % H, int(x) % W]
                    x += d * math.cos(a); y += d * math.sin(a)
                    s += A[int(math.floor(y + .5)) % H, int(math.floor(x + .5)) % W]; n += 1
            out[i, j] = s / n
    return out

def brush(angle, length, seed=0, grain=1.0):
    """Strokes that follow `angle` (radians, picture axes), about unit strength."""
    r = np.random.default_rng(seed).standard_normal((N, N)).astype(np.float32)
    if grain > 0: r = blur(r, grain)
    r = _lic(r, np.broadcast_to(np.asarray(angle, np.float32), (N, N)).copy(), int(length))
    return (r - r.mean()) / r.std()

def white(seed=0, sigma=0.0):
    r = np.random.default_rng(seed).standard_normal((N, N)).astype(np.float32)
    if sigma > 0: r = blur(r, sigma)
    return r / r.std()

def blur(a, s):
    a = np.asarray(a, np.float32)
    if np.isscalar(s) and s > 24:
        k = max(2, int(s / 8)); k = 2 ** int(math.log2(k)); h, w = a.shape
        small = a.reshape(h // k, k, w // k, k).mean((1, 3)); small = nd.gaussian_filter(small, s / k, mode="wrap")
        X, Y = coords(h); return sample(small, X, Y)
    return nd.gaussian_filter(a, s, mode="wrap", truncate=3.0)

def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def hexc(h):
    h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)

def mix(a, b, m):
    a = np.asarray(a, np.float32); b = np.asarray(b, np.float32); m = np.asarray(m, np.float32)
    if m.ndim == 2: m = m[..., None]
    return a + (b - a) * m

def flat(h): return np.broadcast_to(hexc(h) if isinstance(h, str) else np.asarray(h, np.float32), (N, N, 3)).copy()

def ramp(v, stops):
    """Colour by value: stops [(0, '#..'), (1, '#..')]."""
    v = np.clip(v, 0, 1); xs = [s[0] for s in stops]; cs = np.array([hexc(s[1]) for s in stops])
    return np.stack([np.interp(v, xs, cs[:, i]) for i in range(3)], -1).astype(np.float32)


# --- laid stones ---------------------------------------------------------------------
@njit(parallel=True, cache=True)
def _cells(X, Y, P, W, sx, sy, k):
    H, C = X.shape; n = len(P); ids = np.empty((H, C), np.int32); dist = np.empty((H, C), np.float32)
    for i in prange(H):
        dx = np.empty(n); dy = np.empty(n); pw = np.empty(n)
        for j in range(C):
            best = 1e9; b = 0
            for m in range(n):
                a = X[i, j] - P[m, 0]; a -= round(a); c = Y[i, j] - P[m, 1]; c -= round(c)
                a *= sx; c *= sy; dx[m] = a; dy[m] = c; pw[m] = a * a + c * c - W[m]
                if pw[m] < best: best = pw[m]; b = m
            s = 0.0
            for m in range(n):
                if m == b: continue
                l = math.sqrt((dx[m] - dx[b]) ** 2 + (dy[m] - dy[b]) ** 2)
                if l < 1e-6: continue
                d = (pw[m] - best) / (2 * l)
                if d < 12 * k: s += math.exp(-d / k)
            ids[i, j] = b; dist[i, j] = -k * math.log(s) if s > 1e-30 else 12 * k
    return ids, dist

def cells(P, W, metres, k=.01, bend=None, stretch=(1, 1)):
    """Which stone each point belongs to, and how far (m) it is from that stone's edge.
    P: centres 0..1; W: size weights in m^2; k: roundness of corners in m; bend: (dx,dy) in m."""
    X, Y = coords()
    if bend is not None: X = X + bend[0] / metres; Y = Y + bend[1] / metres
    return _cells(X.astype(np.float32), Y.astype(np.float32), np.asarray(P, float), np.asarray(W, float), metres * stretch[0], metres * stretch[1], k)

def scatter(n, metres, seed, sizes=(1, 1), rounds=60, stretch=(1, 1)):
    """n stones of mixed size pushed apart until they sit side by side. Returns centres and radii (m)."""
    r = np.random.default_rng(seed); P = r.random((n, 2)); S = np.exp(r.uniform(math.log(sizes[0]), math.log(sizes[1]), n))
    area = metres * stretch[0] * metres * stretch[1]
    R = S * math.sqrt(area / (np.pi * (S ** 2).sum()) * 1.05); m = np.array([metres * stretch[0], metres * stretch[1]])
    for _ in range(rounds):
        d = P[:, None] - P[None]; d -= np.round(d); d = d * m; l = np.linalg.norm(d, axis=2) + np.eye(n)
        need = np.maximum(R[:, None] + R[None] - l, 0) * (1 - np.eye(n))
        P = (P + (d / l[..., None] * need[..., None]).sum(1) * .35 / m) % 1
    return P, R

@njit(parallel=True, cache=True)
def _facets(X, Y, P, G, C, metres, bend):
    H, W = X.shape; out = np.empty((H, W), np.float32); n = len(P)
    for i in prange(H):
        for j in range(W):
            a = -1e9; b = -1e9
            for m in range(n):
                u = X[i, j] - P[m, 0]; u -= round(u); v = Y[i, j] - P[m, 1]; v -= round(v); u *= metres; v *= metres
                z = C[m] + u * G[m, 0] + v * G[m, 1] - bend * (u * u + v * v)
                if z > a: b = a; a = z
                elif z > b: b = z
            out[i, j] = a
    return out

def facets(n, metres, seed, slope, bend, warp=None):
    """Broken faces: flat planes that cut into each other, as rock splits. Heights in metres."""
    r = np.random.default_rng(seed); P = scatter(n, metres, seed, (1, 1.6), 20)[0]; X, Y = coords(); s = metres / math.sqrt(n)
    if warp is not None: X = X + warp[0] / metres; Y = Y + warp[1] / metres
    return _facets(X.astype(np.float32), Y.astype(np.float32), P, r.normal(0, slope, (n, 2)), r.normal(0, slope * s * .35, n), metres, bend / s)

def per(ids, values): return np.asarray(values, np.float32)[ids]

def offsets(ids, P, metres):
    """Where a point is inside its own stone, in metres from the centre."""
    X, Y = coords(); a = X - P[ids, 0]; b = Y - P[ids, 1]
    return ((a - np.round(a)) * metres).astype(np.float32), ((b - np.round(b)) * metres).astype(np.float32)


# --- laid straws ---------------------------------------------------------------------
@njit(cache=True)
def _straws(H, Z, I, T, S, n):
    """S rows: x, y (px), dx, dy (px, whole length), radius px, z start, z end, bow px, thickness m."""
    for m in range(len(S)):
        x0, y0, dx, dy, r, z0, z1, bow, th = S[m]
        l = math.sqrt(dx * dx + dy * dy); ux = dx / l; uy = dy / l; steps = int(l * 1.6) + 1
        for k in range(steps + 1):
            t = k / steps; b = bow * 4 * t * (1 - t)
            cx = x0 + dx * t - uy * b; cy = y0 + dy * t + ux * b; z = z0 + (z1 - z0) * t
            for i in range(int(math.floor(cy - r)), int(math.ceil(cy + r)) + 1):
                for j in range(int(math.floor(cx - r)), int(math.ceil(cx + r)) + 1):
                    q = (j - cx) * -uy + (i - cy) * ux; w = (j - cx) * ux + (i - cy) * uy
                    if abs(w) > .9 or abs(q) > r: continue
                    zz = z + th * math.sqrt(max(0.0, 1 - (q / r) ** 2)); a = i % n; c = j % n
                    if zz > Z[a, c]: Z[a, c] = zz; I[a, c] = m; T[a, c] = t; H[a, c] = q / r

def straws(S, base):
    """Lay round straws over a ground `base` (m). Returns height, which straw (-1 none), along 0..1, across -1..1."""
    Z = np.asarray(base, np.float32).copy(); I = np.full(Z.shape, -1, np.int32); T = np.zeros_like(Z); A = np.zeros_like(Z)
    _straws(A, Z, I, T, np.asarray(S, float), Z.shape[0]); return Z, I, T, A


# --- light and saving ----------------------------------------------------------------
@njit(parallel=True, cache=True)
def _hollow(h, px, reach, dirs, steps, depth):
    H, W = h.shape; out = np.empty((H, W), np.float32)
    for i in prange(H):
        for j in range(W):
            s = 0.0
            for d in range(dirs):
                a = 6.2831853 * (d + ((i * 7 + j * 13) % 5) * .2) / dirs; cx = math.cos(a); cy = math.sin(a); best = 0.0
                for k in range(1, steps + 1):
                    r = reach * (k / steps) ** 1.7
                    if r < 1: r = float(k)
                    q = (h[int(i + cy * r + .5) % H, int(j + cx * r + .5) % W] - h[i, j]) / (r * px)
                    if q > best: best = q
                s += 1 - best / math.sqrt(1 + best * best)
            out[i, j] = s / dirs
    return out

def hollows(h, metres, reach=.05):
    n = h.shape[0]; return _hollow(np.asarray(h, np.float32), metres / n, reach / metres * n, 12, 9, 0.0)

def down(a, n=1024):
    k = a.shape[0] // n
    if k == 1: return a
    s = a.shape; return a.reshape(n, k, n, k, *s[2:]).mean((1, 3))

def save(num, name, colour, height, rough, metres, bump=1.0, reach=.06, shade=.35, deep=1.0, ao=None, sharpen=.35):
    """Write NN_name_c.png and NN_name_r.png. colour sRGB 0..1, height in metres."""
    os.makedirs(OUT, exist_ok=True)
    h = down(np.asarray(height, np.float32)); n = h.shape[0]; px = metres / n
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px) * bump; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px) * bump
    l = np.sqrt(1 + gx * gx + gy * gy); bx = np.clip(-gx / l, -.93, .93); by = np.clip(-gy / l, -.93, .93)
    o = hollows(h * deep, metres, reach) if ao is None else ao
    c = down(np.asarray(colour, np.float32)); c = c * (1 - shade * (1 - o))[..., None]
    if sharpen:
        soft = np.stack([nd.gaussian_filter(c[..., i], .9, mode="wrap") for i in range(3)], -1); c = np.clip(c + (c - soft) * sharpen, 0, 1)
    r = down(np.broadcast_to(np.asarray(rough, np.float32), (N, N)) if np.ndim(rough) == 0 else np.asarray(rough, np.float32))
    c8 = np.clip(c * 255 + np.random.default_rng(num).uniform(-.5, .5, c.shape) + .5, 0, 255).astype(np.uint8)
    rel = np.stack([bx * .5 + .5, by * .5 + .5, np.clip(r, .04, 1), np.clip(o, 0, 1)], -1)
    for arr, tail in ((c8, "c"), (np.clip(rel * 255 + .5, 0, 255).astype(np.uint8), "r")):
        p = f"{OUT}/{num:02d}_{name}_{tail}"; Image.fromarray(arr).save(p + ".tmp.png"); os.replace(p + ".tmp.png", p + ".png")
    lum = c ** 2.2; print(f"{num:02d} {name}: linear mean {lum.mean((0, 1)).round(3)}  height {float(h.max() - h.min()) * 1000:.0f} mm  hollows {o.mean():.2f}", flush=True)


def courses(tall, wide, metres, seed, slip=0.0, bend=None, snap=None):
    """Blocks in rows. tall: row heights in m (stretched to fit); wide: (least, most) block width in m.
    Returns block id, metres from its left, right, top and bottom edge, row number, blocks."""
    r = np.random.default_rng(seed); tall = np.asarray(tall, float); tall = tall / tall.sum(); top = np.concatenate([[0], np.cumsum(tall)])
    X, Y = coords(); x = X + (0 if bend is None else bend[0] / metres); y = (Y + (0 if bend is None else bend[1] / metres)) % 1
    row = np.clip(np.searchsorted(top, y, "right") - 1, 0, len(tall) - 1); ids = np.zeros((N, N), np.int32); L = np.zeros((N, N), np.float32); R = np.zeros((N, N), np.float32); m = 0; blocks = []; last = None
    for k in range(len(tall)):
        for _ in range(60):
            w = []
            while sum(w) < metres - wide[0] * .4: w.append(r.uniform(*wide))
            w = np.array(w) * metres / sum(w); cut = np.concatenate([[0], np.cumsum(w)]) / metres; off = r.random() if snap is None else snap[r.integers(0, len(snap))] / metres
            a = (cut[:-1] + off) % 1
            if last is None or min(abs(((p - q + .5) % 1) - .5) for p in a for q in last) * metres > slip: break
        last = a; sel = row == k; t = (x[sel] - off) % 1; j = np.clip(np.searchsorted(cut, t, "right") - 1, 0, len(w) - 1)
        ids[sel] = m + j; L[sel] = (t - cut[j]) * metres; R[sel] = (cut[j + 1] - t) * metres; m += len(w); blocks += [(k, q) for q in w]
    T = ((y - top[row]) * metres).astype(np.float32); B = ((top[row + 1] - y) * metres).astype(np.float32)
    return ids, L, R, T, B, row, blocks

def inset(L, R, T, B, round_=.01):
    """Distance to the nearest edge of a block with rounded corners."""
    a = np.minimum(L, R); b = np.minimum(T, B); k = round_
    q = np.where((a < k) & (b < k), k - np.sqrt((k - a) ** 2 + (k - b) ** 2), np.minimum(a, b)); return q.astype(np.float32)
