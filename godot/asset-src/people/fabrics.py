"""Nine tiling cloths drawn thread by thread -> assets/people/fabrics.webp, a vertical
strip of 512 px layers for a Texture2DArray. RG normal, B albedo multiplier, A roughness.

0 linen  1 wool twill  2 leather  3 damask  4 homespun  5 knit  6 brushed steel  7 fur/felt  8 mail
Run: /opt/bpyenv/bin/python -I fabrics.py [out.webp]"""
import os, sys
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
S = 512
NAMES = ["linen", "twill", "leather", "damask", "homespun", "knit", "steel", "fur", "mail"]
TILE = [.045, .05, .11, .16, .075, .06, .16, .10, .064]        # metres covered by one tile
Y, X = np.mgrid[0:S, 0:S].astype(float)
blur = lambda a, s: gaussian_filter(a, s, mode="wrap")
def norm(a): a = a - a.mean(); return a / (a.std() + 1e-9)
def noise(rng, s): return norm(blur(rng.standard_normal((S, S)), s))
def warp(a, dx, dy): return map_coordinates(a, [Y + dy, X + dx], order=1, mode="grid-wrap")


def weave(rng, n, pattern, wob=.6, slub=.35, fuzz=.12):
    """Threads n x n per tile; pattern(i, j) says whether the warp lies on top. Returns height, thread id noise."""
    w = S / n; dx, dy = noise(rng, (14, 5)) * wob, noise(rng, (5, 14)) * wob; x, y = (X + dx) % S, (Y + dy) % S
    i, j = (x // w).astype(int) % n, (y // w).astype(int) % n; fx, fy = x / w % 1 - .5, y / w % 1 - .5; top = pattern(i, j)
    tw, th = 1 + slub * rng.uniform(-1, 1, n), 1 + slub * rng.uniform(-1, 1, n); tw = tw * .35 + .65; th = th * .35 + .65
    warpr = np.sqrt(np.clip(1 - (fx * 2 / tw[i]) ** 2, 0, 1)) * (.55 + .45 * np.cos(fy * np.pi)); weft = np.sqrt(np.clip(1 - (fy * 2 / th[j]) ** 2, 0, 1)) * (.55 + .45 * np.cos(fx * np.pi))
    under = .25; h = np.where(top, np.maximum(warpr, weft * under), np.maximum(weft, warpr * under))
    ply = np.where(top, np.sin((fy * 2.2 + fx * 1.3) * 2 * np.pi), np.sin((fx * 2.2 + fy * 1.3) * 2 * np.pi)) * .06
    tone = np.where(top, rng.normal(0, 1, n)[i], rng.normal(0, 1, n)[j]); h = h + ply * (h > .3) + fuzz * noise(rng, .8) * .3
    return h, tone


def cells(rng, n, jitter=.9):
    """Tiling Voronoi: distance to the border between the two nearest seeds, and a random value per cell."""
    g = S / n; c = np.stack(np.meshgrid(np.arange(n), np.arange(n), indexing="ij"), -1).reshape(-1, 2); p = (c + .5 + rng.uniform(-.5, .5, c.shape) * jitter) * g; v = rng.uniform(0, 1, len(p))
    from scipy.spatial import cKDTree
    q = np.concatenate([p + [a * S, b * S] for a in (-1, 0, 1) for b in (-1, 0, 1)]); d, i = cKDTree(q).query(np.stack([Y.ravel(), X.ravel()], 1), k=2)
    return ((d[:, 1] - d[:, 0]) / g).reshape(S, S), v[i[:, 0] % len(p)].reshape(S, S), (d[:, 0] / g).reshape(S, S)


def pack(h, depth, alb, rough):
    """Height in tile pixels -> RGBA."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * depth; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * depth; l = np.sqrt(gx * gx + gy * gy + 1)
    return np.stack([.5 - .5 * gx / l, .5 + .5 * gy / l, np.clip(alb, 0, 1), np.clip(rough, 0, 1)], -1)


def linen(r):
    h, t = weave(r, 64, lambda i, j: (i + j) % 2 == 0, 1.1, .45); return pack(blur(h, .7), 2.6, .80 + .20 * (h - .55) + .014 * t + .02 * noise(r, 20), .86 - .1 * h)
def twill(r):
    h, t = weave(r, 64, lambda i, j: (i - j) % 4 < 2, .8, .12); nap = noise(r, (1.0, 2.2)); lay = noise(r, 26)
    h = blur(h, 1.0) * .8 + nap * .055; return pack(h, 2.2, .82 + .15 * (h - .45) + .010 * t + .03 * nap + .02 * lay, .93 + 0 * h)
def homespun(r):
    h, t = weave(r, 40, lambda i, j: (i + j) % 2 == 0, 2.4, .8, .3); f = noise(r, (.8, 3)); g = noise(r, (3, .8)); h = blur(h, 1.0) + .04 * (f + g)
    return pack(h, 3.6, .76 + .26 * (h - .5) + .028 * t + .025 * f, .95 + 0 * h)
def leather(r):
    e, v, d = cells(r, 46); e2, v2, _ = cells(r, 17, 1.); crease = np.clip(1 - np.abs(blur(r.standard_normal((S, S)), (5, 9)) * 60) * 3.0, 0, 1)
    peb = np.clip(e * 3.0, 0, 1) ** .55; big = np.clip(e2 * 6, 0, 1); pore = np.clip(1 - d * 9, 0, 1) * (v > .55)
    h = blur(peb * .75 + big * .22 - crease * .38 - pore * .35, .9); return pack(h, 2.6, .80 + .20 * (h - .7) + .05 * (v - .5) + .02 * noise(r, 30), .50 + .22 * (1 - peb) + .06 * noise(r, 24))
def damask(r):
    """Ogee lattice of twisted stems round a palmette, satin figure on a matt ground."""
    fig = np.zeros((S, S)); u0, v0 = X / S * 2, Y / S * 2
    def petal(u, v, bx, by, ang, L, w):
        """Pointed leaf from (bx, by) towards ang (0 = up), with a vein left as ground."""
        c, s_ = np.cos(ang), np.sin(ang); du, dv = u - bx, -(v - by); t = (du * s_ + dv * c) / L; q = du * c - dv * s_; half = w * np.sin(np.pi * np.clip(t, 0, 1) ** .75) ** .9; m = (np.abs(q) < half) & (t > 0) & (t < 1); return m & ~((np.abs(q) < w * .13) & (t > .15) & (t < .80))
    for ox, oy in ((0, 0), (1, 1)):
        u = (u0 - ox + 1) % 2 - 1; v = (v0 - oy + 1) % 2 - 1
        for k in range(-4, 5): a = k * .36; fig = np.maximum(fig, petal(u, v, .015 * k, .10, a, .44 - .035 * abs(k) - .02 * (k % 2), .062))
        for sg in (1, -1):
            fig = np.maximum(fig, petal(u, v, sg * .03, .14, sg * 2.25, .30, .055)); fig = np.maximum(fig, petal(u, v, sg * .02, .20, sg * 2.75, .24, .045)); cu, cv = u - sg * .25, v - .22; rr = np.hypot(cu, cv); th = np.arctan2(cv, cu * sg); sp = .030 + .017 * ((th + np.pi) % (2 * np.pi)); fig = np.maximum(fig, (np.abs(rr - sp) < .013 + .004 * th) & (rr < .16)); fig = np.maximum(fig, np.hypot(cu, cv) < .022)
        fig = np.maximum(fig, (np.hypot(u / .06, (v - .12) / .045) < 1) | (np.hypot(u / .022, (v - .30) / .10) < 1)); fig = np.maximum(fig, (np.abs(u) < .014) & (v > .30) & (v < .62))
    x, y = u0 * np.pi, v0 * np.pi; g = np.cos(x) + np.cos(y) + .22 * np.sin(x * 2) * np.sin(y); w1 = np.abs(g) < .10; w2 = np.abs(np.abs(g) - .26) < .035; fig = np.maximum(fig, w1 | w2)
    for ox, oy in ((.5, .5), (1.5, .5), (.5, 1.5), (1.5, 1.5)): u = (u0 - ox + 1) % 2 - 1; v = (v0 - oy + 1) % 2 - 1; th = np.arctan2(v, u); rr = np.hypot(u, v); fig = np.where(rr < .135, 0, fig); fig = np.maximum(fig, (rr < .085 + .035 * np.cos(th * 6)) & (rr > .032)); fig = np.maximum(fig, rr < .017)
    f = blur(fig.astype(float), 1.0); h1, t1 = weave(r, 128, lambda i, j: (i * 5 + j) % 8 != 0, .3, .2); h2, t2 = weave(r, 128, lambda i, j: (i + j) % 2 == 0, .3, .2)
    h = f * .9 + blur(np.where(f > .5, h1 * .25, h2 * .55), .5); return pack(h, 2.2, f * .92 + .04 + .04 * np.where(f > .5, h1, h2), .85 - .38 * f)
def knit(r):
    n = 40; w = S / n; hh = S / 48; wob = noise(r, 9) * .5; x, y = X + wob, Y + noise(r, 9) * .5; fx = x / w % 1 - .5; row = y / hh; v = (row + np.abs(fx) * 1.25) % 1 - .5
    leg = np.sqrt(np.clip(1 - (v / .47) ** 2, 0, 1)); prof = np.clip(1 - (np.abs(np.abs(fx) - .25) / .27) ** 2, 0, 1) ** .5; h = blur(leg * prof, .8) + .04 * noise(r, .8)
    return pack(h, 2.9, .78 + .26 * (h - .5) + .02 * noise(r, 18), .92 + 0 * h)
def steel(r):
    br = norm(blur(r.standard_normal((S, S)), (.5, 26))); _, v, d = cells(r, 9, 1.); dent = blur(np.clip(1 - d * 1.6, 0, 1), 5); scr = np.zeros((S, S))
    for _ in range(46):
        a = r.uniform(0, np.pi); L = r.uniform(20, 150); x0, y0 = r.uniform(0, S, 2); t = np.arange(0, L, .5); b = r.uniform(-.004, .004); xs = (x0 + np.cos(a + b * t) * t).astype(int) % S; ys = (y0 + np.sin(a + b * t) * t).astype(int) % S; scr[ys, xs] += r.uniform(.3, 1)
    scr = blur(np.clip(scr, 0, 1), .6); h = br * .03 + dent * 1.8 - scr * .35; tar = np.clip(noise(r, 16) * .5, 0, 1)
    return pack(h, .85, .90 + .03 * br - .12 * tar - .08 * scr, .34 + .035 * br + .16 * tar + .22 * scr)
def fur(r):
    ang = noise(r, 34) * .55; h = np.zeros((S, S)); acc = r.uniform(0, 1, (S, S)); acc = blur((acc > .93).astype(float), .55); cur = np.zeros((S, S)); wsum = 0
    for k in range(-13, 14): wgt = np.exp(-(k / 8) ** 2); cur += warp(acc, k * 1.4 * np.sin(ang), k * 1.4 * np.cos(ang)) * wgt; wsum += wgt
    h = norm(cur); cl = noise(r, (16, 8)); h2 = h * .32 + cl * .55; return pack(h2, 2.0, .68 + .10 * h + .06 * cl, .94 + 0 * h)
def mail(r):
    """Four-in-one rings: each row leans the other way."""
    n = 16; g = S / n; h = np.zeros((S, S)) - .6; alb = np.zeros((S, S)) + .10; tone = r.uniform(-1, 1, (n * 2, n))
    for row in range(2 * n):
        cy = row * g / 2; lean = 1 if row % 2 else -1
        for c in range(n):
            cx = (c + (.5 if row % 2 else 0)) * g; dx = (X - cx + S / 2) % S - S / 2; dy = (Y - cy + S / 2) % S - S / 2; R, w = g * .43, g * .115; rad = np.hypot(dx, dy * 1.12); prof = np.clip(1 - ((rad - R) / w) ** 2, 0, 1)
            if not prof.any(): continue
            z = np.sqrt(prof) * .8 + lean * dx / R * .75; m = (prof > 0) & (z > h); h[m] = z[m]; alb[m] = (.70 + .28 * np.sqrt(prof) + .06 * tone[row, c])[m]
    return pack(blur(h, .7), 4.0, blur(alb, .5), .38 + .3 * (alb < .3))


def build(out):
    from PIL import Image
    fs = [linen, twill, leather, damask, homespun, knit, steel, fur, mail]; strip = np.concatenate([f(np.random.default_rng(40 + i)) for i, f in enumerate(fs)], 0)
    Image.fromarray((strip * 255 + .5).astype(np.uint8), "RGBA").save(out, quality=92, alpha_quality=92, method=6, exact=True); print(out, strip.shape, os.path.getsize(out) // 1024, "KB"); return strip


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/people/fabrics.webp"))
