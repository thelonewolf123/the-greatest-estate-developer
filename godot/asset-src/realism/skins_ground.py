"""Living ground, seen from straight above: turf, leaf litter, river sand, dug earth.
Thousands of real little shapes (blades, leaves, needles, pebbles, crumbs) are laid into
one tileable height field with a depth test, then lit softly from the height itself.
    /opt/bpyenv/bin/python asset-src/realism/skins_ground.py [grass forest sand soil] [--out DIR]
Writes NN_name_c.png (colour) and NN_name_r.png (bump x, bump y, roughness, hollows).
"""
import sys, os, math
import numpy as np
from numba import njit
from scipy.ndimage import gaussian_filter
from PIL import Image

N = 2048
OUT = "/home/claude/skins"

def spectral(seed, beta=2.0, lo=1, hi=400, n=N):
    """Tileable cloud noise, mean 0, spread 1."""
    r = np.random.default_rng(seed)
    f = np.fft.rfft2(r.standard_normal((n, n)))
    ky = np.fft.fftfreq(n) * n; kx = np.fft.rfftfreq(n) * n
    k = np.hypot(ky[:, None], kx[None]); k[0, 0] = 1
    a = k ** (-beta / 2) * (k >= lo) * (k <= hi); a[0, 0] = 0
    o = np.fft.irfft2(f * a, (n, n)); return (o / o.std()).astype(np.float32)

@njit(cache=True, fastmath=True)
def strips(H, C, R, P, Z, W, col, tipcol, rough, fold):
    """Long thin things along a bent path. P (m,3,2) px, Z (m,3) m, W (m) px half width at the middle."""
    n = H.shape[0]
    for i in range(P.shape[0]):
        ax, ay = P[i, 0]; bx, by = P[i, 1]; cx, cy = P[i, 2]
        L = math.hypot(bx - ax, by - ay) + math.hypot(cx - bx, cy - by)
        ns = int(L * 1.6) + 2; nw = int(W[i] * 3.2) + 2
        for s in range(ns):
            t = s / (ns - 1); u = 1 - t
            x = u * u * ax + 2 * u * t * bx + t * t * cx; y = u * u * ay + 2 * u * t * by + t * t * cy
            dx = u * (bx - ax) + t * (cx - bx); dy = u * (by - ay) + t * (cy - by); d = math.hypot(dx, dy) + 1e-6
            nx = -dy / d; ny = dx / d
            z = u * u * Z[i, 0] + 2 * u * t * Z[i, 1] + t * t * Z[i, 2]
            w = W[i] * (1 - t * t * t) * (0.65 + 0.35 * min(1.0, t * 5))
            for q in range(nw):
                e = (q / (nw - 1)) * 2 - 1
                px = int(math.floor(x + nx * e * w)) % n; py = int(math.floor(y + ny * e * w)) % n
                zz = z + (abs(e) * fold[i] - 0.0) * 0.0016 if fold[i] >= 0 else z + math.sqrt(max(0.0, 1 - e * e)) * (-fold[i])
                if zz > H[py, px]:
                    H[py, px] = zz
                    k = 0.82 + 0.25 * e if fold[i] >= 0 else 1.0
                    if fold[i] >= 0 and abs(e) < 0.18: k *= 1.12
                    for c in range(3): C[py, px, c] = (col[i, c] * u + tipcol[i, c] * t) * k
                    R[py, px] = rough[i]

@njit(cache=True, fastmath=True)
def blobs(H, C, R, X, Y, Z, A, B, D, ang, col, rough, kind, seed):
    """Flat or domed shapes. A,B half axes px, D dome height m. kind 0 pebble, 1 leaf, 2 clover leaf, 3 crumb."""
    n = H.shape[0]
    for i in range(X.shape[0]):
        r = int(max(A[i], B[i]) * 1.35) + 2; ca = math.cos(ang[i]); sa = math.sin(ang[i])
        p1 = seed[i] * 6.28; 
        for yy in range(-r, r + 1):
            for xx in range(-r, r + 1):
                u = (xx * ca + yy * sa) / A[i]; v = (-xx * sa + yy * ca) / B[i]
                th = math.atan2(v, u); q = math.hypot(u, v)
                k = kind[i]
                if k == 0: lim = 1 + 0.10 * math.sin(2 * th + p1) + 0.07 * math.sin(3 * th + p1 * 2.3)
                elif k == 3:      # a clod: a few flat broken sides, softly rounded
                    lim = 1.0; m = 0.0
                    for j in range(6):
                        aj = (j + 0.7 * math.sin(p1 * (j + 2) * 3.7)) * 1.0472 + p1; dj = 0.78 + 0.2 * math.sin(p1 * (j + 1) * 5.3)
                        e = (u * math.cos(aj) + v * math.sin(aj)) / dj
                        if e > 0: m += e ** 6
                    q = m ** (1 / 6.0) + 0.05 * math.sin(u * 7 + p1) * math.sin(v * 6 + p1 * 2)
                elif k == 1:      # leaf: pointed oval, toothed or lobed edge
                    lob = seed[i] > 0.6
                    if abs(u) > 1: continue
                    wv = (1 - u * u) ** 0.75 * (1.0 + (0.28 * math.sin(u * 13 + p1) if lob else 0.05 * math.sin(u * 40)))
                    if abs(v) > wv: continue
                    lim = 9.0; q = abs(v) / max(wv, 1e-3)
                else:             # one heart-shaped leaflet, point towards -u
                    lim = 0.86 + 0.24 * math.cos(th) - 0.30 * math.exp(-(th / 0.35) ** 2)
                if k != 1:
                    q /= max(lim, 0.05)
                    if q > 1: continue
                if k == 0: z = Z[i] + D[i] * math.sqrt(1 - q * q * 0.98)
                elif k == 3: z = Z[i] + D[i] * (1 - q * q * q) ** 0.7 * (1 + .25 * math.sin(p1) * u + .25 * math.cos(p1) * v)
                elif k == 1: z = Z[i] + D[i] * (0.5 * v * v * 4 + 0.6 * u * math.sin(p1) + 0.35 * math.sin(u * 5 + p1) * v)
                else: z = Z[i] + D[i] * (0.6 * q * q)
                px = int(X[i] + xx) % n; py = int(Y[i] + yy) % n
                if z > H[py, px]:
                    H[py, px] = z; f = 1.0
                    if k == 1:
                        f = 0.92 + 0.18 * math.sin(u * 9 + v * 4 + p1)
                        if abs(v) < 0.05: f *= 1.28
                        elif abs(math.sin((u - abs(v) * 0.7) * 16)) < 0.16: f *= 1.12
                        f *= 0.85 + 0.25 * q
                    elif k == 2:
                        f = 0.9 + 0.12 * q
                        if abs(q - 0.55 - 0.12 * math.cos(th)) < 0.09: f = 1.45
                    elif k == 0: f = 0.92 + 0.12 * math.sin(u * 3.1 + p1) * math.sin(v * 4.3 + p1)
                    for c in range(3): C[py, px, c] = col[i, c] * f
                    R[py, px] = rough[i]

def lin(h):
    h = h.lstrip("#"); c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)

def pick(r, n, cols, spread=.18, w=None):
    c = np.stack([lin(x) for x in cols]); k = r.choice(len(c), n, p=None if w is None else np.array(w) / sum(w))
    k2 = r.choice(len(c), n); t = r.random(n)[:, None] * .35
    return (c[k] * (1 - t) + c[k2] * t) * np.exp(r.normal(0, spread, n))[:, None] * np.exp(r.normal(0, .05, (n, 3)))

def blades(r, n, length, width, height, cols, tips, lie=.75, metres=3.0, w=None, clump=None, base=None):
    s = N / metres; x = r.random(n) * N; y = r.random(n) * N
    if clump is not None:                                   # denser where the clump map is high
        keep = clump[y.astype(int), x.astype(int)] + r.normal(0, .5, n) > 0; x, y = x[keep], y[keep]; n = len(x)
    a = r.random(n) * 2 * np.pi; L = length * np.exp(r.normal(0, .35, n)) * s; bend = r.normal(0, .55, n)
    d = np.stack([np.cos(a), np.sin(a)], 1); d2 = np.stack([np.cos(a + bend), np.sin(a + bend)], 1)
    p0 = np.stack([x, y], 1); p1 = p0 + d * L[:, None] * .45 * lie; p2 = p1 + d2 * L[:, None] * .55 * lie
    h = height * np.exp(r.normal(0, .3, n)); g = 0 if base is None else base[y.astype(int) % N, x.astype(int) % N]
    Z = np.stack([g + 0 * h, g + h * 1.25, g + h * r.uniform(.25, .95, n)], 1)
    return np.stack([p0, p1, p2], 1), Z, width * np.exp(r.normal(0, .25, n)) * s / 2, pick(r, n, cols, .16, w), pick(r, n, tips, .16), n

def finish(name, idx, H, C, R, metres, ao_scale, shade=.75, strength=1.0, hs=None):
    px = metres / N
    hol = np.zeros_like(H)
    for sig, w in ((3, .25), (9, .4), (26, .35)):
        d = gaussian_filter(H, sig, mode="wrap") - H; hol += w * np.clip(d / (ao_scale * (sig / 9) ** .6), -.35, 1)
    ao = np.clip(1 - np.clip(hol + .12, 0, 1) * 1.1, .06, 1)
    C = C * (1 - shade + shade * ao)[..., None]
    col = np.clip(C, 0, 1); col = col.reshape(N // 2, 2, N // 2, 2, 3).mean((1, 3))
    S = np.where(col <= .0031308, col * 12.92, 1.055 * np.maximum(col, 1e-9) ** (1 / 2.4) - .055)
    h = gaussian_filter(H, .8, mode="wrap")
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px) * strength; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px) * strength
    gx, gy = np.clip(gx, -2.2, 2.2), np.clip(gy, -2.2, 2.2)
    l = np.sqrt(1 + gx * gx + gy * gy); nx, ny = -gx / l, -gy / l
    def half(a): return a.reshape(N // 2, 2, N // 2, 2).mean((1, 3))
    r = np.stack([half(nx) * .5 + .5, half(ny) * .5 + .5, half(R), half(ao)], 2)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((np.clip(S, 0, 1) * 255 + .5).astype(np.uint8)).save(f"{OUT}/{idx}_{name}_c.png")
    Image.fromarray((np.clip(r, 0, 1) * 255 + .5).astype(np.uint8), "RGBA").save(f"{OUT}/{idx}_{name}_r.png")
    print(name, "mean sRGB", (S.mean((0, 1)) * 255).astype(int), "height", H.min(), H.max(), flush=True)

def start(seed, base, amp):
    b = spectral(seed, 2.2, 2, 500) * amp; f = spectral(seed + 1, 1.0, 20, 1000)
    H = (b + f * amp * .25).astype(np.float32)
    C = np.ones((N, N, 3), np.float32) * lin(base) * np.exp(.22 * spectral(seed + 2, 2.0, 2, 300) + .14 * f)[..., None]
    return H, C.astype(np.float32), np.full((N, N), .95, np.float32)

def f32(*a): return [np.asarray(x, np.float32) for x in a]

def lay(H, C, R, b, rough=.7, fold=.6):
    P, Z, W, c, t, n = b
    strips(H, C, R, *f32(P, Z, W, c, t, np.full(n, rough), np.full(n, fold) if np.isscalar(fold) else fold))

def shapes(H, C, R, r, n, kind, size, asp, dome, cols, metres, rough=.8, sink=.3, lift=0., w=None, where=None, spread=.18, sigma=.35):
    s = N / metres; x = r.random(n) * N; y = r.random(n) * N
    if where is not None: k = where[y.astype(int), x.astype(int)] + r.normal(0, .35, n) > 0; x, y = x[k], y[k]; n = len(x)
    A = size * np.exp(r.normal(0, sigma, n)) * s; B = A * asp * np.exp(r.normal(0, .12, n)); D = dome * A / (size * s)
    base = gaussian_filter(H, 5, mode="wrap")[y.astype(int), x.astype(int)]
    o = np.argsort(base) if kind == 1 else np.arange(n)
    blobs(H, C, R, *f32(x[o], y[o], (base - D * sink + lift * r.random(n))[o], A[o], B[o], D[o], r.random(n) * 6.283, pick(r, n, cols, spread, w), np.full(n, rough)), np.full(n, kind, np.int32), r.random(n).astype(np.float32))

def grass():
    r = np.random.default_rng(14); H, C, R = start(140, "#5a4632", .004)
    g = np.zeros((N, N), np.float32); thick = spectral(143, 2.4, 2, 24)
    lay(H, C, R, blades(r, 52000, .055, .0022, .006, ["#8d7a4e", "#a08f60", "#6f5f3c"], ["#a89a6c", "#8f7f52"], .95, base=g))
    shapes(H, C, R, r, 420, 1, .013, .55, .004, ["#5d6a34", "#6c7a3c"], 3, .6, lift=.01)
    greens = ["#4c5a24", "#5b6b2c", "#6b7a34", "#3f4f20", "#7a8440"]; tips = ["#7f8a46", "#6c7a34", "#98965a", "#5f7030"]
    lay(H, C, R, blades(r, 90000, .050, .0026, .016, greens, tips, .85, w=[3, 4, 3, 2, 1]))
    # clover in loose drifts
    n = 5200; s = N / 3; x = r.random(n) * N; y = r.random(n) * N; k = thick[y.astype(int), x.astype(int)] + r.normal(0, .3, n) > .75; x, y = x[k], y[k]; n = len(x)
    a = r.random(n) * 6.28; sz = .0062 * np.exp(r.normal(0, .2, n)) * s; z = .014 + r.random(n) * .012; c = pick(r, n, ["#4b6a2c", "#557634", "#436028"], .12)
    for q in range(3):
        b = a + q * 2.094
        blobs(H, C, R, *f32(x + np.cos(b) * sz * .95, y + np.sin(b) * sz * .95, z + q * .0004, sz, sz * .95, np.full(n, .003), b, c * r.uniform(.9, 1.1, n)[:, None], np.full(n, .6)), np.full(n, 2, np.int32), r.random(n).astype(np.float32))
    lay(H, C, R, blades(r, 60000, .060, .0028, .030, greens, tips, .8, w=[2, 4, 4, 1, 2], clump=thick * -.35 + .25))
    lay(H, C, R, blades(r, 5200, .070, .0022, .034, ["#a3935f", "#8d8350"], ["#c0b080", "#a99a66"], .9))
    finish("grass", 14, H, C, R, 3.0, .014, .82, .55)

def forest():
    r = np.random.default_rng(15); H, C, R = start(150, "#3a2c20", .008)
    moss = spectral(153, 2.6, 2, 14) - .9
    shapes(H, C, R, r, 26000, 3, .006, .9, .006, ["#3a2b1e", "#4a3826", "#2c2118"], 3, .95)
    lay(H, C, R, blades(r, 30000, .030, .0013, .004, ["#7a5432", "#8d6a42", "#5e4128"], ["#94724a", "#6d4d30"], 1., base=H * 1.), .8, -.0006)
    leaves = ["#7b5434", "#8f6840", "#a07c50", "#64432a", "#4e3524", "#93704a", "#6f5a3a"]
    shapes(H, C, R, r, 5200, 1, .030, .52, .010, leaves, 3, .75, 0, .006, sigma=.3)
    shapes(H, C, R, r, 5200, 1, .024, .50, .010, leaves, 3, .7, 0, .010, sigma=.3)
    shapes(H, C, R, r, 1500, 1, .034, .55, .012, leaves, 3, .7, 0, .016, sigma=.25)
    b = list(blades(r, 420, .15, .0055, .010, ["#5a4632", "#6d5840", "#463626"], ["#5a4632", "#4a3a2a"], 1.)); b[1] += .010; lay(H, C, R, tuple(b), .85, -.0028)
    lay(H, C, R, blades(r, 9000, .032, .0013, .022, ["#8a5f38", "#a07a4c"], ["#94724a", "#7a5432"], 1.), .8, -.0006)
    # moss cushions: small bright tufts
    shapes(H, C, R, r, 60000, 3, .0042, .8, .007, ["#4d5a22", "#5d6a2a", "#3f4c1c", "#6d7434"], 3, .95, 0, .004, where=moss, sigma=.3)
    lay(H, C, R, blades(r, 9000, .045, .0024, .035, ["#4c5a24", "#5b6b2c"], ["#6c7a34", "#7f8a46"], .8, clump=spectral(155, 2.4, 2, 10) - 1.1))
    finish("forest", 15, H, C, R, 3.0, .014, .8, .6)

def sand():
    r = np.random.default_rng(16); H, C, R = start(160, "#97876c", .006)
    grain = spectral(163, .3, 200, 1024); H += grain * .0004; C *= np.exp(.12 * grain)[..., None]
    damp = np.clip(spectral(164, 2.6, 1, 10) * .5, 0, 1)[..., None]; C *= 1 - .16 * damp
    st = ["#8d8478", "#a69a88", "#6f675c", "#b5a890", "#7a6650", "#cfc6b4", "#5e5850"]; w = [4, 4, 3, 3, 2, 1, 2]
    drift = spectral(165, 2.4, 1, 12) - .2
    shapes(H, C, R, r, 60000, 0, .0024, .8, .0022, st, 3, .8, .35, 0, w, drift, .2)
    shapes(H, C, R, r, 9000, 0, .0065, .78, .0055, st, 3, .7, .35, 0, w, drift, .2)
    shapes(H, C, R, r, 900, 0, .016, .76, .012, st, 3, .65, .35, 0, w, drift - .3, .2)
    shapes(H, C, R, r, 60, 0, .036, .74, .024, st, 3, .65, .4, 0, w, drift - .5, .15, .25)
    lay(H, C, R, blades(r, 260, .07, .0022, .003, ["#6d5a42", "#8d7a5a"], ["#6d5a42"], 1., base=H), .85, -.0012)
    finish("sand", 16, H, C, R, 3.0, .010, .7, .8)

def soil():
    r = np.random.default_rng(17); H, C, R = start(170, "#5e4732", .010)
    keep = C.copy()
    er = ["#5f4833"]                       # crumbs carry shape; colour comes from the earth itself
    for n, size, dome, lift in ((90000, .0028, .0034, 0), (30000, .0062, .0075, .001), (7000, .013, .014, .002), (900, .026, .024, .002)):
        shapes(H, C, R, r, n, 3, size, .84, dome, er, 3, .97, .35, lift, spread=.0, sigma=.3)
    f1 = spectral(173, 1.6, 4, 160); f2 = spectral(174, .8, 60, 1024); f3 = spectral(175, .3, 300, 1024)
    H += f2 * .0011 + f3 * .0005
    warm = np.clip(spectral(176, 2.0, 2, 60) * .5 + .5, 0, 1)[..., None]
    C[:] = lin("#5f4733") * (1 - warm) + lin("#6a563f") * warm
    C *= np.exp(.12 * f1 + .13 * f2 + .08 * f3)[..., None]
    dry = np.clip((H - gaussian_filter(H, 30, mode="wrap")) / .012, -1, 1.4)[..., None]; C *= np.exp(.28 * dry)   # tops dry pale, hollows stay damp
    shapes(H, C, R, r, 1300, 0, .0050, .78, .005, ["#81776a", "#94897a", "#6f675c", "#75634e"], 3, .75, .45)
    shapes(H, C, R, r, 70, 0, .013, .76, .011, ["#81776a", "#8a7e6d", "#6f675c"], 3, .75, .55)
    lay(H, C, R, blades(r, 2200, .032, .0015, .004, ["#97845a", "#83703f", "#6d5a3c"], ["#a4925f", "#83703f"], 1., base=H), .8, -.0008)
    finish("soil", 17, H, C, R, 3.0, .014, .85, .7)

def clouds(out="/tmp/plants_atlas"):
    """Four soft tileable clouds in one small picture: every large difference in the land reads this."""
    n = 256; a = np.stack([np.clip(.5 + .19 * spectral(190 + i, 2.3, 1, 128, n), 0, 1) for i in range(4)], 2); os.makedirs(out, exist_ok=True)
    Image.fromarray((a * 255 + .5).astype(np.uint8), "RGBA").save(out + "/clouds.png"); print("clouds", a.mean((0, 1)))

if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if "--out" in sys.argv: OUT = sys.argv[sys.argv.index("--out") + 1]; a = [x for x in a if x != OUT]
    for k in a or ["grass", "forest", "sand", "soil"]: globals()[k]()
