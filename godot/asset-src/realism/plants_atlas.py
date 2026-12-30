"""Paints the one picture sheet every leaf, needle and petal in the valley is cut from.
Each spray is grown twig by twig and drawn leaf by leaf, three times too large, then
shrunk. Writes <out>/leaves_<mip>.png (RGBA, colour bled under the cut-out, coverage kept).
    /opt/bpyenv/bin/python asset-src/realism/plants_atlas.py [--out /tmp/plants_atlas]
Cells are 512 px, 4 across and 3 down; CELLS names them for plants.py.
"""
import math, os, sys
import numpy as np
from numba import njit
from PIL import Image
from scipy.ndimage import distance_transform_edt

SS = 3; CELL = 512; S = CELL * SS
CELLS = {  # name: x, y, w, h in cells
    "oak": (0, 0, 1, 1), "linden": (1, 0, 1, 1), "spruce": (2, 0, 1, 1), "pine": (3, 0, 1, 1),
    "fern": (0, 1, .5, 1), "nettle": (.5, 1, .5, 1), "bush": (1, 1, 1, 1),
    "clover": (2, 1, .5, .5), "dock": (2.5, 1, .5, .5), "tuft": (2, 1.5, .5, .5), "reed": (2.5, 1.5, .5, .5),
    "daisy": (3, 1, .25, .5), "poppy": (3.25, 1, .25, .5), "bell": (3.5, 1, .25, .5), "butter": (3.75, 1, .25, .5),
    "parsley": (3, 1.5, .5, .5), "thistle": (3.5, 1.5, .25, .5), "foxglove": (3.75, 1.5, .25, .5),
    "blossom": (0, 2, 1, 1), "ivy": (1, 2, 1, 1), "wild": (2, 2, 1, 1), "bare": (3, 2, 1, 1),
}
W, HH = 4 * CELL, 3 * CELL

def lin(h):
    h = h.lstrip("#"); c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)

@njit(cache=True, fastmath=True)
def leaf(C, Z, x0, y0, ang, L, B, z, col, kind, seed, tilt, curl):
    """One leaf: base at x0,y0, tip L away along ang, half width B.
    kind 0 oval toothed, 1 lobed oak, 2 heart (linden), 3 ivy, 4 petal, 5 small smooth."""
    h, w = Z.shape; ca = math.cos(ang); sa = math.sin(ang); r = int(L + B) + 3; p = seed * 6.283
    cx = x0 + ca * L * .5; cy = y0 + sa * L * .5
    for py in range(max(0, int(cy - r)), min(h, int(cy + r) + 1)):
        for px in range(max(0, int(cx - r)), min(w, int(cx + r) + 1)):
            dx = px - x0; dy = py - y0
            u = (dx * ca + dy * sa) / L; v = (-dx * sa + dy * ca) / B
            v -= curl * u * u
            if u < 0 or u > 1: 
                if kind != 3 and kind != 2: continue
                if u < -0.25 or u > 1: continue
            if kind == 0: lim = (math.sin(math.pi * u ** 0.80)) ** 0.85 * (1 + 0.05 * math.sin(u * 60 + p))
            elif kind == 5: lim = (math.sin(math.pi * u ** 0.9)) ** 0.8
            elif kind == 1:
                e = math.sin(math.pi * min(1.0, u ** 1.25)) ** 0.7; lim = e * (0.80 + 0.26 * math.cos(u * 27 + 0.6 * math.sin(p)))
            elif kind == 2:
                uu = (u + 0.22) / 1.22; lim = (math.sin(math.pi * uu ** 0.62)) ** 0.8 * (1 + 0.04 * math.sin(u * 55 + p)) if uu > 0 else 0.0
                if u < 0 and abs(v) < 0.28 * (-u / 0.22): continue
            elif kind == 3:
                th = math.atan2(v * .62, u - 0.30); q = math.hypot(v * .62, u - 0.30)
                lob = 0.33 + 0.25 * abs(math.cos(th * 2.5)) ** 1.5 + 0.13 * math.exp(-(th / .4) ** 2)
                if q > lob: continue
                lim = 9.0
            else: lim = (math.sin(math.pi * u ** 1.5)) ** 0.6
            if abs(v) > lim: continue
            zz = z + 0.25 * abs(v)
            if zz <= Z[py, px]: continue
            Z[py, px] = zz
            f = 1.0 + tilt * v + 0.10 * (u - .5)
            if kind == 4: f = 0.86 + 0.18 * u + 0.05 * math.sin(v * 9)
            else:
                rib = abs(v) * B
                if rib < 0.035 * B + 1.0: f *= 1.30
                else:
                    k = (u * 1.0 - abs(v) * .33) * (8.0 if kind != 3 else 5.0); k = abs(k - math.floor(k) - .5)
                    if k > 0.44: f *= 1.14
                    else: f *= 0.93 + 0.12 * k * 2
                f *= 1.0 - 0.10 * (abs(v) / max(lim, .1)) ** 3
            for c in range(3): C[py, px, c] = col[c] * f

@njit(cache=True, fastmath=True)
def strip(C, Z, pts, w0, w1, z, col, tip, rnd):
    h, w = Z.shape
    for i in range(pts.shape[0] - 1):
        ax, ay = pts[i]; bx, by = pts[i + 1]; d = math.hypot(bx - ax, by - ay) + 1e-6; nx = -(by - ay) / d; ny = (bx - ax) / d
        ns = int(d * 1.5) + 2
        for s in range(ns):
            t = s / (ns - 1); T = (i + t) / (pts.shape[0] - 1); r = w0 + (w1 - w0) * T; x = ax + (bx - ax) * t; y = ay + (by - ay) * t
            nw = int(r * 3) + 2
            for q in range(nw):
                e = q / (nw - 1) * 2 - 1; px = int(x + nx * e * r); py = int(y + ny * e * r)
                if px < 0 or py < 0 or px >= w or py >= h: continue
                zz = z + 0.2 * math.sqrt(max(0.0, 1 - e * e))
                if zz > Z[py, px]:
                    Z[py, px] = zz; f = 0.78 + 0.34 * math.sqrt(max(0.0, 1 - e * e)) + rnd * e * .2
                    for c in range(3): C[py, px, c] = (col[c] * (1 - T) + tip[c] * T) * f

@njit(cache=True, fastmath=True)
def disc(C, Z, x0, y0, r, z, col, dark):
    h, w = Z.shape
    for py in range(max(0, int(y0 - r)), min(h, int(y0 + r) + 2)):
        for px in range(max(0, int(x0 - r)), min(w, int(x0 + r) + 2)):
            q = math.hypot(px - x0, py - y0) / r
            if q > 1 or z <= Z[py, px]: continue
            Z[py, px] = z + .1 * (1 - q)
            f = 1 - dark * q * q + .12 * math.sin(px * 1.9) * math.sin(py * 2.3)
            for c in range(3): C[py, px, c] = col[c] * f

class Sheet:
    def __init__(s, w, h, seed):
        s.C = np.zeros((h, w, 3)); s.Z = np.full((h, w), -1e9); s.r = np.random.default_rng(seed); s.w, s.h = w, h
    def shade(s, cols, spread=.13):
        c = lin(cols[s.r.integers(len(cols))]); c2 = lin(cols[s.r.integers(len(cols))]); t = s.r.random() * .5
        return (c * (1 - t) + c2 * t) * math.exp(s.r.normal(0, spread)) * np.exp(s.r.normal(0, .035, 3))
    def leaf(s, x, y, a, L, B, z, cols, kind, spread=.13):
        s_ = s.r.random(); leaf(s.C, s.Z, x, y, a, L, B, z, s.shade(cols, spread), kind, s_, s.r.normal(0, .16), s.r.normal(0, .12))
    def twig(s, p, w0, w1, z, col="#5b4a36", tip="#6d5e3e"): strip(s.C, s.Z, np.asarray(p, float), w0, w1, z, lin(col), lin(tip), .5)
    def curve(s, x, y, a, L, bend, n=8):
        p = [(x, y)]; 
        for i in range(n): a += bend / n; x += math.cos(a) * L / n; y += math.sin(a) * L / n; p.append((x, y))
        return np.array(p), a

UP = -math.pi / 2

def broad(seed, kind, cols, leafL, aspect, side=9, per=9, spreadw=.95, twigc="#5b4a36", twig_only=False, extra=None):
    """A leafy branch end: stem from the bottom middle, side twigs left and right, leaves along all of them."""
    s = Sheet(S, S, seed); r = s.r; k = SS
    stem, _ = s.curve(S * .5, S * .985, UP + r.normal(0, .05), S * .80, r.normal(0, .25), 14)
    s.twig(stem, 5.5 * k / 2, 1.6 * k / 2, 0, twigc)
    ends = [(stem, 1.0)]
    for i in range(side):
        t = .10 + .80 * i / (side - 1); j = t * (len(stem) - 1); q = stem[int(j)]; sd = 1 if i % 2 else -1
        L = S * spreadw * (.40 * math.sin(math.pi * min(1, (t * .9 + .12))) + .08) * r.uniform(.85, 1.15)
        tw, _ = s.curve(q[0], q[1], UP + sd * (1.05 - .45 * t) + r.normal(0, .1), L, -sd * r.uniform(.1, .5), 8)
        s.twig(tw, 2.6 * k / 2, 1.0 * k / 2, 1 + i * .01, twigc); ends.append((tw, .9))
        for m in range(2):
            e = tw[int((.35 + .3 * m) * (len(tw) - 1))]; a0 = math.atan2(tw[-1][1] - tw[0][1], tw[-1][0] - tw[0][0])
            t2, _ = s.curve(e[0], e[1], a0 + (1 if (m + i) % 2 else -1) * r.uniform(.5, .9), L * r.uniform(.32, .5), r.normal(0, .3), 6)
            s.twig(t2, 1.6 * k / 2, .8 * k / 2, 1.2 + i * .01, twigc); ends.append((t2, .8))
    if twig_only: return s
    z = 2.0
    for tw, sc in sorted(ends, key=lambda e: r.random()):
        run = np.linalg.norm(np.diff(tw, axis=0), axis=1).sum(); n = max(3, int(run / (leafL * k) * per / 3.4))
        for m in range(n + 1):
            t = (m + .5) / (n + 1) if m < n else 1.0; j = t * (len(tw) - 1); i0 = min(int(j), len(tw) - 2); q = tw[i0] + (tw[i0 + 1] - tw[i0]) * (j - i0)
            if tw is stem and t < .12: continue
            a = math.atan2(*(tw[i0 + 1] - tw[i0])[::-1]); off = 0 if m == n else (1 if m % 2 else -1) * r.uniform(.55, 1.15)
            L = leafL * k * sc * r.uniform(.72, 1.15); z = 2 + r.random() * 6
            pet = L * .16; x, y = q[0] + math.cos(a + off) * pet, q[1] + math.sin(a + off) * pet
            s.twig([q, (x, y)], .8 * k / 2, .7 * k / 2, z - .5, twigc)
            s.leaf(x, y, a + off + r.normal(0, .18), L, L * aspect * r.uniform(.85, 1.1), z, cols, kind)
            if extra: extra(s, x, y, z)
    return s

def spruce(seed):
    s = Sheet(S, S, seed); r = s.r; k = SS; cols = ["#3c5232", "#47603a", "#34492e", "#56703f"]
    stem, _ = s.curve(S * .5, S * .99, UP, S * .93, r.normal(0, .12), 16); tw = [(stem, 3.4, 1.0)]
    n = 17
    for i in range(n):
        t = .05 + .90 * i / (n - 1); q = stem[int(t * (len(stem) - 1))]
        for sd in (-1, 1):
            L = S * .47 * (1 - t * .86) ** .8 * r.uniform(.82, 1.08) * (0.72 + .28 * min(1, t * 6))
            a, _ = s.curve(q[0], q[1], UP + sd * r.uniform(.78, 1.0), L, -sd * r.uniform(.1, .4), 8); tw.append((a, 1.8, .9))
            if L > S * .16:
                for m in range(3):
                    e = a[int((.28 + .22 * m) * (len(a) - 1))]; a0 = math.atan2(*(a[-1] - a[0])[::-1])
                    b, _ = s.curve(e[0], e[1], a0 + (1 if m % 2 else -1) * r.uniform(.5, .8), L * r.uniform(.24, .38), 0, 5); tw.append((b, 1.2, .85))
    for p, w, sc in tw: s.twig(p, w * k / 2, .8 * k / 2, 3 + r.random(), "#6a4f35", "#7a6844")
    for p, w, sc in tw:
        run = np.linalg.norm(np.diff(p, axis=0), axis=1).sum(); m = int(run / (1.05 * k)); tipc = sc < 1
        for i in range(m):
            t = (i + r.random()) / m; j = t * (len(p) - 1); i0 = min(int(j), len(p) - 2); q = p[i0] + (p[i0 + 1] - p[i0]) * (j - i0); a = math.atan2(*(p[i0 + 1] - p[i0])[::-1])
            for sd in (-1, 1):
                L = 9.5 * k * sc * r.uniform(.7, 1.1); b = a + sd * r.uniform(.45, 1.05); c = s.shade(cols, .16) * (1.25 if tipc and t > .8 else 1)
                e = q + np.array([math.cos(b), math.sin(b)]) * L; strip(s.C, s.Z, np.array([q, e]), 1.0 * k * .62, .35 * k, 1 + r.random() * 5, c * .9, c * 1.12, .6)
    return s

def pine(seed):
    s = Sheet(S, S, seed); r = s.r; k = SS; cols = ["#4c6340", "#5a7347", "#43583c", "#6b8050"]
    stem, _ = s.curve(S * .5, S * .98, UP, S * .62, .15, 12); s.twig(stem, 4 * k / 2, 2 * k / 2, 0, "#7a5638", "#8a6a44"); tips = []
    for i in range(13):
        t = .22 + .78 * i / 12; q = stem[int(t * (len(stem) - 1))]; sd = 1 if i % 2 else -1
        L = S * .36 * math.sin(math.pi * min(1, .25 + t * .62)) * r.uniform(.8, 1.15); p, a = s.curve(q[0], q[1], UP + sd * (1.15 - .7 * t) + r.normal(0, .12), L, -sd * .5, 8)
        s.twig(p, 2.6 * k / 2, 1.4 * k / 2, 1, "#7a5638", "#8a6a44"); tips += [(p, .55), (p, 1.0)]
        e = p[4]; p2, _ = s.curve(e[0], e[1], a + sd * r.uniform(.5, 1), L * .5, 0, 5); s.twig(p2, 1.8 * k / 2, 1.2 * k / 2, 1, "#7a5638", "#8a6a44"); tips += [(p2, 1.0), (p2, .5)]
    tips += [(stem, 1.0), (stem, .85)]
    for p, t0 in tips:
        j = t0 * (len(p) - 1); i0 = min(int(j), len(p) - 2); c = p[i0] + (p[i0 + 1] - p[i0]) * (j - i0); a = math.atan2(*(p[i0 + 1] - p[i0])[::-1])
        for i in range(210):
            back = r.random() ** 1.3 * 22 * k; q = c - np.array([math.cos(a), math.sin(a)]) * back
            b = a + r.normal(0, .72); L = 27 * k * r.uniform(.65, 1.1); col = s.shade(cols, .18); e = q + np.array([math.cos(b), math.sin(b)]) * L; m = (q + e) / 2 + r.normal(0, 1.4 * k, 2)
            strip(s.C, s.Z, np.array([q, m, e]), .95 * k * .55, .3 * k, 2 + r.random() * 6, col * .75, col * 1.15, .5)
    return s

def fern(seed):
    w, h = S // 2, S; s = Sheet(w, h, seed); r = s.r; k = SS; cols = ["#5c7a32", "#69883a", "#4f6c2c"]
    st, _ = s.curve(w * .5, h * .99, UP, h * .96, .10, 24); s.twig(st, 3 * k / 2, 1 * k / 2, 9, "#7a7a42", "#6c8038"); n = 27
    for i in range(n):
        t = .10 + .89 * i / (n - 1); q = st[int(t * (len(st) - 1))]
        for sd in (-1, 1):
            L = w * .49 * math.sin(math.pi * min(1, .20 + t * .80)) ** .75 * r.uniform(.92, 1.05); p, _ = s.curve(q[0], q[1], UP + sd * (1.32 - .35 * t), L, -sd * .22, 10)
            s.twig(p, 1.2 * k / 2, .6 * k / 2, 8, "#66803a"); m = max(4, int(L / (5.2 * k)))
            for j in range(m):
                u = (j + .5) / m; e = p[min(int(u * 10), 9)] + (p[min(int(u * 10) + 1, 10)] - p[min(int(u * 10), 9)]) * (u * 10 % 1); a = math.atan2(*(p[-1] - p[0])[::-1])
                for s2 in (-1, 1): s.leaf(e[0], e[1], a + s2 * 1.15, 12.5 * k * (1 - u * .75) * (.55 + .45 * math.sin(math.pi * min(1, .3 + t * .7))) + 2 * k, 3.1 * k * (1 - u * .4), 3 + r.random() * 3, cols, 5, .09)
    return s

def nettle(seed):
    w, h = S // 2, S; s = Sheet(w, h, seed); r = s.r; k = SS; cols = ["#48642a", "#547230", "#3f5a28"]
    for x0, H, b in ((.5, .95, .05), (.33, .72, -.22), (.68, .62, .25), (.42, .55, .1), (.58, .8, .12)):
        st, _ = s.curve(w * x0, h * .995, UP + b, h * H, -b * .8, 14); s.twig(st, 3 * k / 2, 1.4 * k / 2, 5, "#6d6a3a", "#5c7032"); n = int(15 * H)
        for i in range(n):
            t = .14 + .86 * i / (n - 1); q = st[int(t * 14) if t < 1 else 14]
            for sd in (-1, 1): L = 60 * k * (1 - t * .55) * r.uniform(.85, 1.1) * (.6 + .4 * min(1, t * 4)); s.leaf(q[0], q[1], UP + sd * r.uniform(1.0, 1.7) * (1 - .35 * t), L, L * .27, 3 + t * 4 + r.random(), cols, 0, .1); s.leaf(q[0], q[1], UP + sd * r.uniform(.2, .8), L * .62, L * .17, 2 + t * 4, cols, 0, .1)
    return s

def ground_leaf(seed, kind):
    w = h = S // 2; s = Sheet(w, h, seed); r = s.r; k = SS; g = ["#547330", "#5f8038", "#4a672b"]
    if kind == "clover":
        for i in range(46):
            x = w * r.uniform(.12, .88); top = h * (1 - r.uniform(.2, .82) * (1 - abs(x / w - .5) * 1.1)); p, _ = s.curve(w * .5 + (x - w * .5) * .4, h * .99, UP, 1, 0, 1)
            s.twig([p[0], ((p[0][0] + x) / 2, (h + top) / 2 + 8), (x, top)], .9 * k / 2, .7 * k / 2, 1, "#6a7f40"); z = 2 + r.random() * 5; a = r.random() * 6.28
            for q in range(3):
                b = a + q * 2.094; L = 13.5 * k; s.leaf(x, top, b, L, L * .52, z, g, 5, .08); s.leaf(x + math.cos(b) * L * .30, top + math.sin(b) * L * .30, b, L * .38, L * .30, z + .3, ["#93a96a"], 5, .04)
        for i in range(5):
            x = w * r.uniform(.25, .75); y = h * r.uniform(.12, .4); s.twig([(w * .5 + (x - w * .5) * .5, h), (x, y)], .9 * k / 2, .7 * k / 2, 1, "#6a7f40")
            for q in range(46): a = r.random() * 6.28; s.leaf(x, y, a, 9 * k * r.uniform(.7, 1), 1.7 * k, 9 + r.random(), ["#e6d6d8", "#d9b9c4", "#efe8e2"], 4, .06)
    elif kind == "dock":
        for i in range(13):
            a = UP + (i - 6) * .19 + r.normal(0, .06); L = h * r.uniform(.50, .92) * (1 - abs(i - 6) * .085); s.leaf(w * .5 + (i - 6) * 2 * k, h * .99, a, L, L * .15, 1 + r.random() * 4, ["#55702f", "#627c36", "#4b642c", "#6d7a3a"], 0, .1)
    else:
        n, wd = (150, 1.7) if kind == "tuft" else (64, 2.6)
        for i in range(n):
            x = w * .5 + r.normal(0, .065 if kind == "tuft" else .05) * w; b = r.normal(0, .40 if kind == "tuft" else .17); L = h * (r.uniform(.42, .95) if kind == "tuft" else r.uniform(.6, .97)); p, _ = s.curve(x, h * .995, UP + b * .45, L, b * 1.5, 10)
            c = s.shade(["#5f7434", "#6d8040", "#52682d", "#7f8a4a", "#9a915c"], .12); strip(s.C, s.Z, p, wd * k * .62, .3 * k, r.random() * 5, c * .62, c * 1.2, .5)
            if kind == "tuft" and i % 9 == 0:
                for q in range(16): e = p[-1] + np.array([r.normal(0, 1.6 * k), q * 1.9 * k]); s.leaf(e[0], e[1], UP + r.normal(0, .5), 5.5 * k, 1.1 * k, 7, ["#a8976a", "#8d8058"], 5, .1)
    return s

def flower(seed, kind):
    w, h = S // 4, S // 2; s = Sheet(w, h, seed); r = s.r; k = SS; g = ["#5c7434", "#688040"]
    heads = {"daisy": 4, "poppy": 3, "bell": 3, "butter": 6, "thistle": 3, "foxglove": 2}[kind]
    for i in range(16):
        x = w * .5 + r.normal(0, .08) * w; L = h * r.uniform(.22, .5); p, _ = s.curve(x, h * .995, UP + r.normal(0, .35), L, r.normal(0, .7), 6); c = s.shade(g, .1)
        strip(s.C, s.Z, p, 1.6 * k * .6, .4 * k, r.random() * 2, c * .7, c * 1.1, .5)
    for i in range(heads):
        x = w * (.24 + .52 * (i + .5) / heads) + r.normal(0, .03) * w; y = h * (.10 + .30 * r.random() if i else .09); st = np.array([(w * .5 + (x - w * .5) * .25, h * .995), (w * .5 + (x - w * .5) * .7, (h + y) * .52), (x, y + (10 * k if kind != "bell" else 0))]); s.twig(st, 1.5 * k / 2, 1.1 * k / 2, 3, "#6a7c3e", "#74863f")
        z = 10 + i * 3
        for q in range(3): t = .35 + .17 * q; e = st[1] * (1 - t) + st[0] * t; s.leaf(e[0], e[1], UP + (1 if q % 2 else -1) * r.uniform(.5, 1.1), 24 * k * r.uniform(.6, 1), 3.4 * k, 4, g, 1 if kind in ("poppy", "thistle") else 5, .1)
        if kind == "daisy":
            R = 13 * k; sq = r.uniform(.55, .95)
            for q in range(22): a = q / 22 * 6.283 + r.normal(0, .05); s.leaf(x, y + 10 * k, math.atan2(math.sin(a) * sq, math.cos(a)), R * math.hypot(math.cos(a), math.sin(a) * sq), 2.0 * k, z, ["#ece8dc", "#dedacc"], 4, .05)
            disc(s.C, s.Z, x, y + 10 * k, 4.6 * k, z + 2, lin("#d8a62e"), .35)
        elif kind == "poppy":
            for q in range(5): a = UP + (q - 2) * .62; s.leaf(x, y + 15 * k, a, 17 * k, 11 * k, z + (2 - abs(q - 2)) * .4, ["#b5301f", "#c23a24", "#a82a1c"], 4, .06)
            disc(s.C, s.Z, x, y + 12 * k, 3.2 * k, z + 3, lin("#2a2420"), .2)
        elif kind == "bell":
            for m in range(6):
                yy = y + m * 14 * k; xx = x + (1 if m % 2 else -1) * 8 * k
                for q in range(4): s.leaf(xx, yy, math.pi / 2 + (q - 1.5) * .42, 13 * k, 4.2 * k, z + q * .1, ["#6f6cae", "#7f7cba", "#5f5fa2"], 4, .06)
                s.twig([(x, yy - 3 * k), (xx, yy)], 1.0 * k / 2, 1.0 * k / 2, z - 1, "#6a7c3e")
        elif kind == "butter":
            for q in range(5): a = q * 1.2566 + r.random(); s.leaf(x, y + 9 * k, math.atan2(math.sin(a) * .7, math.cos(a)), 7.5 * k, 4.6 * k, z, ["#e2bb2c", "#d9ad22"], 4, .05)
            disc(s.C, s.Z, x, y + 9 * k, 2.4 * k, z + 2, lin("#b48a1e"), .3)
        elif kind == "thistle":
            for q in range(60): a = UP + r.normal(0, .5); s.leaf(x, y + 14 * k, a, 14 * k * r.uniform(.7, 1), 1.0 * k, z + r.random(), ["#8d5f94", "#9d6fa2", "#7a4f86"], 4, .1)
            disc(s.C, s.Z, x, y + 17 * k, 6.4 * k, z + 3, lin("#66743e"), .5)
        else:
            for m in range(11):
                yy = y + 6 * k + m * 10.5 * k; sd = 1 if m % 2 else -1; sz = (.45 + .055 * m)
                for q in (0, 1): s.leaf(x + q * sd * 2 * k, yy, math.pi / 2 - sd * (.75 + .25 * q), 21 * k * sz, 6.6 * k * sz, z + q * .2 + m * .3, ["#a8628a", "#b87298", "#c58aa8"], 4, .07)
    return s

def parsley(seed):
    w = h = S // 2; s = Sheet(w, h, seed); r = s.r; k = SS
    for i in range(3):
        x = w * (.28 + .23 * i); y = h * (.24 - .10 * (i == 1)); st = np.array([(w * .5, h * .995), (w * .5 + (x - w * .5) * .6, h * .6), (x, y + 26 * k)]); s.twig(st, 1.9 * k / 2, 1.3 * k / 2, 3, "#6a7c3e", "#7a8a4a")
        for q in range(19):
            a = UP + (q - 9) * .135; L = (27 + 3 * r.random()) * k; e = (x + math.cos(a) * L, y + 26 * k + math.sin(a) * L * .85); s.twig([(x, y + 26 * k), e], .7 * k / 2, .6 * k / 2, 4, "#7a8a4a")
            for m in range(16): disc(s.C, s.Z, e[0] + r.normal(0, 3.6 * k), e[1] + r.normal(0, 1.9 * k), 1.35 * k, 6 + r.random(), lin("#e4e2d2") * r.uniform(.75, 1.05), .25)
    for i in range(14): t = r.random(); s.leaf(w * .5 + r.normal(0, 8 * k), h * (.95 - .4 * t), UP + r.choice([-1, 1]) * r.uniform(.6, 1.3), 40 * k * r.uniform(.6, 1), 9 * k, 1 + r.random(), ["#5c7a38", "#688642"], 1, .1)
    return s

def ivy(seed):
    s = Sheet(S, S, seed); r = s.r; k = SS; cols = ["#3f5a2a", "#4a6830", "#34502a", "#587538", "#6a7f42"]
    for i in range(9):
        x = S * (.10 + .80 * i / 8); p, _ = s.curve(x, S * .995, UP + r.normal(0, .12), S * r.uniform(.72, .97), r.normal(0, .5), 14); s.twig(p, 2.6 * k / 2, 1.2 * k / 2, 0, "#5a4a38", "#6a5c40")
        for m in range(78):
            t = r.random() ** .85; j = t * 13.99; q = p[int(j)] + (p[int(j) + 1] - p[int(j)]) * (j % 1) + r.normal(0, 20 * k, 2) * (1 - .4 * t)
            L = 30 * k * r.uniform(.6, 1.15) * (1 - .35 * t); s.leaf(q[0], q[1], math.pi / 2 + r.normal(0, .75), L, L * .62, 2 + r.random() * 6, cols, 3, .13)
    return s

def bare(seed):
    s = broad(seed, 0, ["#000000"], 20, .5, 10, 9, 1.0, "#6d6050", True); return s

def blossom_dots(s, x, y, z):
    r = s.r; k = SS
    for m in range(r.integers(2, 5)):
        cx, cy = x + r.normal(0, 13 * k), y + r.normal(0, 13 * k); a0 = r.random() * 6; R = 7.6 * k * r.uniform(.75, 1.1); sq = r.uniform(.6, 1); zz = z + 3 + r.random() * 3
        for q in range(5): a = a0 + q * 1.2566; s.leaf(cx, cy, math.atan2(math.sin(a) * sq, math.cos(a)), R * math.hypot(math.cos(a), sq * math.sin(a)), R * .52, zz, ["#e9e2e0", "#f3eeea", "#ded4d4"], 4, .05)
        disc(s.C, s.Z, cx, cy, 1.5 * k, zz + 1, lin("#b9a24e"), .3)

def main(out):
    sheets = {
        "oak": broad(11, 1, ["#566f2e", "#637c36", "#4a6229", "#728743"], 40, .33, 13, 14, 1.12),
        "linden": broad(12, 2, ["#5f7f34", "#6d8d3e", "#52702e", "#7f9a4c"], 30, .42, 13, 10, 1.22),
        "spruce": spruce(13), "pine": pine(14), "fern": fern(15), "nettle": nettle(16),
        "bush": broad(17, 0, ["#4f6b30", "#5d7a38", "#455f2b", "#6f8644"], 24, .36, 14, 10, 1.15),
        "clover": ground_leaf(18, "clover"), "dock": ground_leaf(19, "dock"), "tuft": ground_leaf(20, "tuft"), "reed": ground_leaf(21, "reed"),
        "parsley": parsley(28), "blossom": broad(29, 0, ["#7a8a4e", "#8a8a52"], 14, .4, 12, 5, 1.2, "#5a4640", extra=blossom_dots),
        "ivy": ivy(30), "wild": broad(31, 0, ["#5a7434", "#6a843e", "#4e672f", "#7d8d4c"], 32, .27, 11, 10, 1.05, "#6a5238"), "bare": bare(32)}
    for i, n in enumerate(("daisy", "poppy", "bell", "butter", "thistle", "foxglove")): sheets[n] = flower(40 + i, n)
    col = np.zeros((HH, W, 3)); al = np.zeros((HH, W))
    for n, s in sheets.items():
        x, y, w, h = [int(v * CELL) for v in CELLS[n]]; m = (s.Z > -1e8).astype(float)
        A = m.reshape(h, SS, w, SS).mean((1, 3)); C = (np.clip(s.C, 0, 1) * m[..., None]).reshape(h, SS, w, SS, 3).sum((1, 3)) / np.maximum(m.reshape(h, SS, w, SS).sum((1, 3)), 1e-6)[..., None]
        A[:2] = A[-1:] = 0; A[:, :2] = A[:, -2:] = 0
        i = distance_transform_edt(A < .02, return_distances=False, return_indices=True); C = C[i[0], i[1]]
        col[y:y + h, x:x + w] = C; al[y:y + h, x:x + w] = A
        print(n, "covers %.0f%%" % (100 * (A > .5).mean()), flush=True)
    os.makedirs(out, exist_ok=True); want = {}
    for mip in range(8):
        a = al.copy()
        if mip:                                            # keep each cell as leafy as the full picture
            for n, (x, y, w, h) in CELLS.items():
                f = CELL / 2 ** mip; X, Y, X2, Y2 = int(x * f), int(y * f), max(int((x + w) * f), int(x * f) + 1), max(int((y + h) * f), int(y * f) + 1); q = a[Y:Y2, X:X2]; lo, hi = .3, 6.
                for _ in range(18):
                    m = (lo + hi) / 2
                    if (np.clip(q * m, 0, 1) > .45).mean() < want[n]: lo = m
                    else: hi = m
                a[Y:Y2, X:X2] = np.clip(q * m, 0, 1)
        else:
            for n, (x, y, w, h) in CELLS.items(): q = a[int(y * CELL):int((y + h) * CELL), int(x * CELL):int((x + w) * CELL)]; want[n] = (q > .45).mean()
        S_ = np.where(col <= .0031308, col * 12.92, 1.055 * np.maximum(col, 1e-9) ** (1 / 2.4) - .055)
        Image.fromarray((np.dstack([np.clip(S_, 0, 1), a]) * 255 + .5).astype(np.uint8), "RGBA").save(f"{out}/leaves_{mip}.png")
        h, w = al.shape
        if h % 2 or w % 2: break
        k = np.maximum(al, .02)[..., None]; c = (col * k).reshape(h // 2, 2, w // 2, 2, 3).sum((1, 3)) / k.reshape(h // 2, 2, w // 2, 2, 1).sum((1, 3)); al = al.reshape(h // 2, 2, w // 2, 2).mean((1, 3)); col = c

if __name__ == "__main__": main(sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "/tmp/plants_atlas")
