"""The shared hair atlas, assets/people/strands.webp: grey strand shading in RGB,
coverage in alpha, drawn from several thousand curves. Strands run down v (root
at the top). `CELLS` is the layout hair.py takes its card UVs from.

    /opt/bpyenv/bin/python strands.py [out.webp]"""
import os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

S = 1024
# name: x0, y0, x1, y1 in pixels
CELLS = {"dense0": (0, 0, 168, 664), "dense1": (168, 0, 336, 664), "loose0": (336, 0, 488, 664), "loose1": (488, 0, 640, 664),
         "wavy0": (640, 0, 776, 664), "wavy1": (776, 0, 912, 664), "wisp0": (912, 0, 968, 664), "wisp1": (968, 0, 1024, 664),
         "curl0": (0, 664, 176, 1024), "curl1": (176, 664, 352, 1024), "short0": (352, 664, 480, 1024), "short1": (480, 664, 608, 1024),
         "fine": (608, 664, 736, 1024), "beard0": (736, 664, 880, 844), "beard1": (880, 664, 1024, 844),
         "brow": (736, 844, 1024, 944), "lash": (736, 944, 1024, 1024)}
SS = 2                                                    # supersampling of the canvas


class Sheet:
    def __init__(self): self.c = np.zeros((S * SS, S * SS)); self.a = np.zeros_like(self.c)

    def strand(self, x, y, w, s, box):
        """One hair: dense samples x, y (px), half width w (px), shade s. Painted over what is there."""
        x, y, w = x * SS, y * SS, w * SS
        n = int(max(np.abs(np.diff(x)).sum(), np.abs(np.diff(y)).sum()) * 1.25) + 2
        L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))]); u = np.linspace(0, L[-1], n)
        x, y, w, s = (np.interp(u, L, k) for k in (x, y, w, s))
        dx, dy = np.gradient(x), np.gradient(y); steep = np.abs(dy) >= np.abs(dx)      # spread the width across the strand
        r = int(np.ceil(w.max() + 1)); x0, y0, x1, y1 = (b * SS for b in box)
        for k in range(-r, r + 1):
            xi = np.where(steep, np.floor(x) + k, np.floor(x)).astype(int); yi = np.where(steep, np.floor(y), np.floor(y) + k).astype(int)
            d = np.where(steep, np.abs(xi + .5 - x), np.abs(yi + .5 - y)) * np.where(steep, np.abs(dy), np.abs(dx)) / np.maximum(np.hypot(dx, dy), 1e-6)
            cov = np.clip(w + .5 - d, 0, 1) * np.minimum(1, w * 2.2); m = (cov > 0) & (xi >= x0 + 2) & (xi < x1 - 2) & (yi >= y0) & (yi < y1)
            xi, yi, cv = xi[m], yi[m], cov[m]; ph = np.clip(d[m] / np.maximum(w[m], .5), 0, 1); sh = s[m] * (1.06 - .22 * ph * ph)
            self.c[yi, xi] = self.c[yi, xi] * (1 - cv) + sh * cv; self.a[yi, xi] = 1 - (1 - self.a[yi, xi]) * (1 - cv)


def clump(sh, cell, n, rng, width=(.55, .95), spread=.40, taper=.55, short=.35, wave=0., freq=1.5, stray=.12, top=1., pinch=0., thin=1., root=.03, core=.52, mix=.45, gather=.30, point=.20):
    """A lock of n hairs. spread: half width at the root (of the cell), taper: how far it narrows to the tip,
    short: how much earlier the shortest hair ends, stray: hairs that leave the lock."""
    x0, y0, x1, y1 = cell; W, H = x1 - x0, y1 - y0; t = np.linspace(0, 1, 90)
    z = np.sort(rng.random(n)); sub = rng.normal(0, .55, 9); ph0 = rng.random() * 6.28
    for i in range(n):
        u = np.clip(rng.normal(0, core), -1, 1) if rng.random() > mix else rng.uniform(-1, 1)
        free = rng.random() < stray; L = 1 - short * rng.random() ** 1.6 - (.12 if free else 0)
        L *= 1 - point * abs(u) ** 2
        g = sub[int((u * .5 + .5) * 8.99)]                       # hairs gather in smaller strands
        half = spread * (1 - taper * t ** 1.3) * (1 - pinch * np.exp(-((t - .35) / .16) ** 2))
        x = (u + (g * gather - u * .18) * np.minimum(1, t * 1.6 + .15)) * half + (rng.normal(0, .30) * t ** 2 if free else rng.normal(0, .05) * t ** 1.5)
        p = ph0 + u * .9 + rng.normal(0, .22); x = x + wave * np.sin(6.28 * freq * t ** .9 + p) * np.minimum(1, t * 3.5) * (1 + .5 * u)
        x = x + .012 * np.sin(6.28 * (2 + 3 * rng.random()) * t + rng.random() * 6.28) * t
        w = rng.uniform(*width) * thin * np.clip((1 - t) / .22, 0, 1) ** .7 * (.55 if free else 1)
        depth = z[i]; s = (.30 + .62 * depth ** 1.25) * rng.uniform(.80, 1.14) * (.86 + .22 * np.clip(t * 1.6, 0, 1))
        s = s * (1 + .07 * np.sin(6.28 * t * rng.uniform(1, 3) + rng.random() * 6))
        a = root * rng.random() ** 1.5; y = a + (L * top - a) * t; w = w * np.clip(t / .08 + .25 + (a < .004), 0, 1)      # roots do not start on one line
        w = w * np.clip((.49 - np.abs(x)) / .05, 0, 1)                                                     # a stray fades before the cell ends
        sh.strand(x0 + W * (.5 + np.clip(x, -.6, .6)), y0 + H * y, np.maximum(w, .02), np.clip(s, .12, 1), cell)


def curls(sh, cell, n, rng, turns=3.2, amp=.24):
    """Ringlets: hairs sharing a phase, drawn far side first."""
    x0, y0, x1, y1 = cell; W, H = x1 - x0, y1 - y0; t = np.linspace(0, 1, 260); locks = [(rng.uniform(-.2, .2), rng.random() * 6.28, rng.uniform(.8, 1.2)) for _ in range(4)]
    jobs = []
    for i in range(n):
        c, p, f = locks[i % 4]; p = p + rng.normal(0, .20); a = amp * rng.uniform(.78, 1.1); L = 1 - .3 * rng.random() ** 1.5
        th = 6.28 * turns * f * t + p; x = c * (1 - .3 * t) + a * np.minimum(1, .35 + t * 2.2) * np.sin(th) + rng.normal(0, .035); y = t * L + .035 * np.cos(th) * np.minimum(1, t * 6)
        w = rng.uniform(.55, .9) * np.clip((1 - t) / .15, 0, 1) ** .7; s = (.55 + .30 * np.cos(th)) * rng.uniform(.8, 1.15); jobs.append((x, y, w, s, rng.random() * .6))
    for x, y, w, s, o in sorted(jobs, key=lambda j: j[4]): sh.strand(x0 + W * (.5 + np.clip(x, -.48, .48)), y0 + H * np.clip(y, 0, 1), np.maximum(w, .02), np.clip(s * (.75 + .5 * o), .14, 1), cell)


def bristles(sh, cell, n, rng, length=(.30, .60), lean=.5, width=(.5, .85)):
    """Many short hairs rooted in a soft-edged blob over the upper part of the cell: beards, clipped sides."""
    x0, y0, x1, y1 = cell; W, H = x1 - x0, y1 - y0; t = np.linspace(0, 1, 40)
    R = np.stack([rng.normal(0, .19, n * 3), rng.normal(.31, .15, n * 3)], 1); R = R[(np.abs(R[:, 0]) < .42) & (R[:, 1] > .015) & (R[:, 1] < .68)][:n]; R = R[rng.permutation(len(R))]                        # no order, or patches read as shingles
    for r, ry in R:
        far = np.hypot(r / .42, (ry - .31) / .34); L = rng.uniform(*length) * min(1, (1 - ry) * 1.2) * (1 - .35 * min(far, 1)); a = rng.normal(0, .20) * lean + r * .30 * lean; b = rng.normal(0, .30) * lean
        x = r + (a * t + b * t * t) * L * H / W; y = ry + L * t * (1 - .12 * b * b); w = rng.uniform(*width) * np.clip(t / .12 + .35, 0, 1) * np.clip((1 - t) / .6, 0, 1) ** .8 * (1 - .3 * min(far, 1))
        s = rng.uniform(.50, 1.0) * (.90 + .10 * np.clip(t * 2, 0, 1)); m = np.abs(x) < .48
        if m.sum() > 6: sh.strand(x0 + W * (.5 + x[m]), y0 + H * np.clip(y[m], 0, .995), np.maximum(w[m], .02), np.clip(np.full(m.sum(), 1.) * s[m], .2, 1), cell)


def brow(sh, cell, n, rng):
    """Inner end on the left. Hairs stand up at the inner end and lie back along the arch."""
    x0, y0, x1, y1 = cell; W, H = x1 - x0, y1 - y0; t = np.linspace(0, 1, 40)
    for i in range(n):
        u = rng.beta(1.15, 1.35); th = np.interp(u, [0, .12, .55, 1], [.20, .30, .25, .06]); v = rng.uniform(-1, 1)
        ang = np.interp(u, [0, .15, .45, 1], [80, 52, 24, 12]) * (1 - .55 * (v < 0)) + rng.normal(0, 9) - 14 * (v < -.3) * (u > .15); L = np.interp(u, [0, .3, .8, 1], [.17, .22, .20, .12]) * rng.uniform(.65, 1.15) * W * .5
        a = np.radians(ang) * (1 - .55 * t); X = x0 + W * (.05 + .84 * u) + np.cumsum(np.cos(a)) * L / 40; Y = y0 + H * (.52 - v * th) - np.cumsum(np.sin(a)) * L / 40
        w = rng.uniform(.42, .80) * (.6 + .4 * min(1, u * 6)) * np.clip((1 - t) / .75, 0, 1) ** .8; sh.strand(X, Y, np.maximum(w, .02), np.full(40, rng.uniform(.4, .95)), cell)


def lash(sh, cell, rng, n=66):
    """Root line at the top, tips down; the inner corner is on the left. Hairs lean together in threes and fours."""
    x0, y0, x1, y1 = cell; W, H = x1 - x0, y1 - y0; t = np.linspace(0, 1, 40); tuft = rng.uniform(-.10, .10, 24)
    for i in range(n):
        u = (i + rng.uniform(.1, .9)) / n; L = np.interp(u, [0, .2, .65, .9, 1], [.55, .75, .95, .92, .7]) * (rng.uniform(.70, 1.03) if rng.random() < .75 else rng.uniform(.35, .6)); j = int(u * 23.99); lean = tuft[j] * .6 + ((j + .5) / 24 - u) * 7 * rng.uniform(.4, 1) + rng.normal(0, .05)
        X = x0 + W * (.02 + .95 * u) + lean * L * H * t ** 1.8; w = 1.0 * (1 - t) ** .8 + .1
        sh.strand(X, y0 + H * L * t * .97, np.maximum(w, .02), np.full(40, .5), cell)


def build(seed=4):
    r = np.random.default_rng(seed); sh = Sheet(); C = CELLS
    clump(sh, C["dense0"], 270, r, root=.08, spread=.45, taper=.38, short=.40, stray=.05)
    clump(sh, C["dense1"], 205, r, root=.11, point=.12, spread=.45, taper=.30, short=.55, stray=.07, wave=.012, freq=1.1, mix=.35)
    clump(sh, C["loose0"], 105, r, root=.14, point=.12, spread=.47, taper=.30, short=.55, stray=.12, mix=.10, core=.40, gather=.55)
    clump(sh, C["loose1"], 72, r, root=.16, point=.10, spread=.48, taper=.18, short=.65, stray=.16, wave=.02, freq=1.2, mix=.25, core=.45, gather=.8)
    clump(sh, C["wavy0"], 150, r, spread=.34, taper=.40, short=.35, stray=.06, wave=.080, freq=1.9, mix=.2, core=.45)
    clump(sh, C["wavy1"], 85, r, spread=.36, taper=.25, short=.45, stray=.14, wave=.095, freq=1.5, mix=.2, core=.45, gather=.6)
    clump(sh, C["wisp0"], 20, r, root=.25, spread=.36, taper=.3, short=.5, stray=.2, thin=.85)
    clump(sh, C["wisp1"], 11, r, root=.25, spread=.40, taper=.0, short=.6, stray=.4, thin=.8)
    curls(sh, C["curl0"], 170, r); curls(sh, C["curl1"], 110, r, turns=2.3, amp=.27)
    clump(sh, C["short0"], 130, r, spread=.45, taper=.05, short=.62, stray=.08, width=(.55, .95), root=.10, mix=.4, point=.06)
    clump(sh, C["short1"], 74, r, spread=.45, taper=.0, short=.75, stray=.14, width=(.55, .95), root=.16, mix=.5, point=.05, gather=.6)
    clump(sh, C["fine"], 46, r, spread=.44, taper=.0, short=.8, stray=.18, thin=.75, root=.28, mix=.7, point=.05)
    bristles(sh, C["beard0"], 360, r); bristles(sh, C["beard1"], 170, r, length=(.35, .75), lean=.9)
    brow(sh, C["brow"], 330, r); lash(sh, C["lash"], r)
    down = lambda a: a.reshape(S, SS, S, SS).mean((1, 3))
    a = down(sh.a); c = down(sh.c * sh.a) / np.maximum(a, 1e-4)
    a = np.clip(a * 1.18, 0, 1)                             # a little fuller, so small mips keep their cover
    rgb, w = c * a, a.copy()                                # bleed the shade into the gaps
    for s in (1.5, 4, 12, 40):
        g, gw = gaussian_filter(c * a, s), gaussian_filter(a, s); k = np.clip(1 - w, 0, 1); rgb += k * g / np.maximum(gw, 1e-5) * np.minimum(1, gw * 30); w += k * np.minimum(1, gw * 30)
    rgb = np.clip(rgb / np.maximum(w, 1e-4), 0, 1)
    return np.dstack([rgb] * 3 + [a])


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/people/strands.webp")
    im = Image.fromarray((build() * 255 + .5).astype(np.uint8), "RGBA"); im.save(out, quality=60, alpha_quality=70, method=6, exact=True)
    print(out, os.path.getsize(out) // 1024, "KB")
