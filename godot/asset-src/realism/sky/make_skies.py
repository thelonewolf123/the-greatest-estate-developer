"""Makes the game's skies. Needs numpy, pillow and g++.
    /opt/bpyenv/bin/python godot/asset-src/realism/sky/make_skies.py preview|final [out dir]
Writes assets/sky/*.webp and scripts/world/sky_table.gd (tables) and data/world/sky_air.bin (clear air, and the whole sky small for mirrors)."""
import ctypes, json, math, os, subprocess, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
so = "/tmp/sky_lib_%d.so" % os.getuid()
subprocess.check_call(["g++", "-O3", "-ffast-math", "-march=native", "-fopenmp", "-shared", "-fPIC", HERE + "/sky.cpp", "-o", so])
L = ctypes.CDLL(so)
F = ctypes.POINTER(ctypes.c_float)
ptr = lambda a: a.ctypes.data_as(F)
cf = ctypes.c_float
HAZE = 2.2
L.air_init(cf(HAZE))
SUNS = [4.0, 18.0, 52.0]          # degrees: heights of the sun the clouds are lit for

def air(el, W=128, H=64):
    out = np.zeros((H, W, 3), np.float32); L.air(cf(math.radians(el)), W, H, ptr(out)); return out
def sun(el, alt=.05):
    o = np.zeros(3, np.float32); L.sun_colour(cf(math.radians(el)), cf(alt), ptr(o)); return o
def clouds(W, H, kind=0, base=1.25, thick=1.9, cover=.10, sigma=26., seed=5, suns=SUNS, steps=110, cirrus=.8):
    s = np.radians(np.asarray(suns, np.float32)).astype(np.float32); out = np.zeros((H, W, len(s) + 2), np.float32)
    L.clouds(W, H, kind, cf(base), cf(thick), cf(cover), cf(sigma), seed, ptr(s), len(s), steps, cf(cirrus), ptr(out)); return out

# --- everything the game needs -----------------------------------------------------
E0 = 3.5 * math.pi                 # sunlight above the air, so that noon sun on the ground is about 3
EL = [-14, -11, -8.5, -6, -4, -2, -.5, 1, 2.5, 4.5, 7, 11, 17, 26, 38, 50, 62]    # sun heights worked out
AW, AH = 64, 40                    # clear air: half a turn from the sun wide, horizon to zenith tall
MW, MH = 128, 32                   # whole sky, small, for mirrors
GROUND = np.array([.15, .14, .085])  # what the estate's grass and mud throw back
ROOT = os.path.abspath(HERE + "/../../..")

def row2el(w): return math.pi / 2 * (.30 * w + .70 * w * w)
def half(a):   # keep the half turn from the sun outwards
    W = a.shape[1]; return (a[:, W // 2:] + a[:, :W // 2][:, ::-1]) / 2

def warm(c, k):   # low sun is nearly pure orange; the eye takes some of that out
    l = c @ np.array([.2126, .7152, .0722]); return c + (l - c) * k

def lit(el):      # sunlight on the ground and on the clouds, air's own light, all in the game's unit
    k = np.interp(el, [2, 14], [.30, .06])
    return warm(sun(el, .05), k) * E0 / math.pi, warm(sun(el, 2.0), k) * E0 / math.pi

def share(el):    # how the three lit clouds mix for a sun height (the shader does the same)
    a = np.clip((el - SUNS[0]) / (SUNS[1] - SUNS[0]), 0, 1); b = np.clip((el - SUNS[1]) / (SUNS[2] - SUNS[1]), 0, 1)
    return np.array([1 - a, a * (1 - b), b])

def small(a, W, H):
    return np.stack([np.asarray(Image.fromarray(a[..., i].astype(np.float32)).resize((W, H), Image.BOX)) for i in range(a.shape[-1])], -1)

def integrate(sky, sun_e, el):
    """Light on surfaces facing up, away from the sun, towards it, and down. sky (H,W,3), sun at the middle."""
    H, W = sky.shape[:2]; w = (np.arange(H) + .5) / H; e = row2el(w); de = math.pi / 2 * (.30 + 1.4 * w) / H; az = ((np.arange(W) + .5) / W - .5) * 2 * math.pi
    E, A = np.meshgrid(e, az, indexing="ij"); dw = np.cos(E) * de[:, None] * 2 * math.pi / W
    d = np.stack([np.sin(A) * np.cos(E), np.sin(E), np.cos(A) * np.cos(E)], -1)
    def on(n): return ((np.maximum(d @ n, 0) * dw)[..., None] * sky).sum((0, 1)) / math.pi
    up = on(np.array([0, 1., 0])); g = GROUND * (up + sun_e * max(math.sin(math.radians(el)), 0))
    return up, on(np.array([0, 0, -1.])) + g * .5, on(np.array([0, 0, 1.])) + g * .5, g

def rgbe(a):      # shared-exponent pixels, as WebGL2 reads them
    a = np.maximum(a, 0).astype(np.float64); m = np.maximum(a.max(-1), 1e-9)
    e = np.maximum(-16, np.floor(np.log2(m))) + 16; d = 2.0 ** (e - 24)
    e = np.where(np.floor(m / d + .5) >= 512, e + 1, e); d = 2.0 ** (e - 24); v = np.minimum(np.floor(a / d[..., None] + .5), 511).astype(np.uint32)
    return (v[..., 0] | v[..., 1] << 9 | v[..., 2] << 18 | e.astype(np.uint32) << 27).astype("<u4")

def milky(W, H):
    rng = np.random.default_rng(4); u, v = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H); e = row2el(v); a = (u - .5) * 2 * math.pi
    d = np.stack([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)], -1); n = np.array([.62, .30, -.72]); n /= np.linalg.norm(n); t = d @ n
    x = np.cross(n, [0, 1., 0]); x /= np.linalg.norm(x); y = np.cross(n, x); l = np.arctan2(d @ y, d @ x)
    def f(k, s):      # soft noise on the sphere
        o = 0; am = .5; q = d * k
        for i in range(5):
            r = rng.normal(size=(3, 3)); r /= np.linalg.norm(r, axis=1, keepdims=True); p = q @ r.T
            i0 = np.floor(p).astype(np.int64); fr = p - i0; fr = fr * fr * (3 - 2 * fr); acc = 0
            for c in range(8):
                b = np.array([c & 1, c >> 1 & 1, c >> 2]); j = i0 + b; h = np.sin((j @ np.array([127.1, 311.7, 74.7])) + s + i) * 43758.5453; h -= np.floor(h)
                acc = acc + h * np.prod(np.where(b, fr, 1 - fr), -1)
            o = o + acc * am; am *= .5; q = q * 2.07
        return o / .97
    band = (np.exp(-(t / .11) ** 2) * .55 + np.exp(-(t / .30) ** 2) * .45) * (.55 + .45 * np.cos(l * .5) ** 2); n1 = f(3.2, 1); n2 = f(7.5, 2)
    lane = np.clip(1 - np.exp(-((t - .02 + (n1 - .5) * .16) / .05) ** 2) * np.clip(n2 * 1.9 - .45, 0, .8), 0, 1)
    return np.clip(band * (.35 + 1.1 * n1) * lane * (.7 + .6 * n2), 0, 1)

def save(a, name, q=88):
    d = np.random.default_rng(1).random(a.shape) - .5
    Image.fromarray(np.clip(a * 255 + .5 + d * .8, 0, 255).astype(np.uint8)[::-1]).save(ROOT + "/assets/sky/" + name, quality=q, method=6)
    print(name, os.path.getsize(ROOT + "/assets/sky/" + name) // 1024, "KB")

def final(W=4096):
    os.makedirs(ROOT + "/assets/sky", exist_ok=True)
    cache = "/tmp/sky_final_%d.npz" % W
    if os.path.exists(cache): z = np.load(cache); day, rain = z["day"], z["rain"]
    else:
        day = clouds(W, W // 4, thick=1.15, cover=.012, sigma=26., seed=8, steps=130)
        rain = clouds(W // 2, W // 8, 1, base=.75, thick=1.1, cover=.12, sigma=22., seed=11, suns=[4., 18., 40.], steps=100, cirrus=0.)
        np.savez(cache, day=day, rain=rain)
    S, A, K = day[..., :3], day[..., 3], day[..., 4]
    save(np.sqrt(np.clip(S, 0, 1)), "clouds_sun.webp"); save(np.dstack([np.sqrt(np.clip(A, 0, 1)), K, (K + np.sqrt(np.clip(A, 0, 1))) / 2]), "clouds_body.webp")
    veil = rain[..., 2] * .55 + rain[..., 3] * .42 + rain[..., 4] * .72                      # one grey is enough for a rain sheet
    Image.fromarray((np.clip(small(veil[..., None], 1536, 384)[..., 0], 0, 1) * 255 + .5).astype(np.uint8)[::-1]).save(ROOT + "/assets/sky/veil.png", optimize=True)   # soft all over: lossy packing shows blocks
    from scipy.ndimage import gaussian_filter
    mw = gaussian_filter(milky(1024, 256), 1.2, mode=("nearest", "wrap")); save(np.dstack([mw] * 3), "milky_way.webp", 85)
    # tables
    clear, mirror, tab = [], [], {k: [] for k in ("sun", "high", "mean", "up", "side", "glow", "down", "air", "air_glow")}
    sS, sA, sK = small(S, MW, MH), small(A[..., None], MW, MH), small(K[..., None], MW, MH)
    for el in EL:
        g = air(el, 256, AH) * E0; clear.append(small(half(g), AW, AH)); big = air(el, MW, MH) * E0
        s, h = lit(el); w = (np.arange(MH) + .5) / MH; e = row2el(w); mean = (big * np.cos(e)[:, None, None]).sum((0, 1)) / np.cos(e).sum() / MW
        whole = (sS @ share(el))[..., None] * h + sA * mean * 1.2 + sK * big
        up, away, to, down = integrate(whole, s, el)
        hz = big[1:4].mean(0); far = np.concatenate([hz[:MW // 4], hz[-MW // 4:]]).mean(0); near = hz[MW // 2 - 6:MW // 2 + 6].mean(0)
        for k, v in dict(sun=s, high=h, mean=mean, up=up, side=away, glow=np.maximum(to - away, 0), down=down, air=far, air_glow=np.maximum(near - far, 0)).items(): tab[k].append(v)
        mirror.append(whole)
    v = small(veil[..., None], MW, MH) * RAIN_GREY; up, away, to, down = integrate(v, np.zeros(3), 40)
    mirror.append(v); r = dict(up=up, side=(away + to) / 2, down=down, air=v[1:4].mean((0, 1)))
    clear = np.stack(clear); mirror = np.stack(mirror)
    # the seam of the mirror and the last row need no care: U wraps, V is clamped per picture in the shader
    with open(ROOT + "/data/world/sky_air.bin", "wb") as f: f.write(rgbe(clear.reshape(-1, AW, 3)).tobytes()); f.write(rgbe(mirror.reshape(-1, MW, 3)).tobytes())
    def c(v): return "Color(%s)" % ", ".join("%.5g" % x for x in v)
    with open(ROOT + "/scripts/world/sky_table.gd", "w") as f:
        f.write("class_name SkyTable\nextends RefCounted\n## Written by asset-src/realism/sky/make_skies.py. Colours are linear light in the game's unit.\n")
        f.write("const EL := %s\nconst AIR_SIZE := Vector2i(%d, %d)\nconst MIRROR_SIZE := Vector2i(%d, %d)\n" % (json.dumps(EL), AW, AH, MW, MH))
        for k, a in tab.items(): f.write("const %s: Array[Color] = [%s]\n" % (k.upper(), ", ".join(c(v) for v in a)))
        for k, a in r.items(): f.write("const RAIN_%s := %s\n" % (k.upper(), c(a)))
    for i, el in enumerate(EL): print(el, *(k + " " + " ".join("%.3g" % x for x in tab[k][i]) for k in ("sun", "up", "side", "glow", "down", "air", "air_glow")), sep=" | ")
    print("rain", r)

RAIN_GREY = np.array([.93, 1.0, 1.08]) * 2.0
if __name__ == "__main__" and len(sys.argv) > 1: final(int(sys.argv[1]))
