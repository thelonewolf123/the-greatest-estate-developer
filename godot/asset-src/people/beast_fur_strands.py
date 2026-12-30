"""A tiling field of hair cross-sections: r how tall the hair stands here, g its own shade."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beast_kit import *
n = 256; cells = 34; r = np.random.default_rng(5); g = np.stack(np.meshgrid(np.arange(cells), np.arange(cells), indexing="ij"), -1).reshape(-1, 2); pts = (g + .5 + (r.random((len(g), 2)) - .5) * .95) / cells
tall = .45 + .55 * r.random(len(pts)); tone = r.random(len(pts)); clump = r.random((7, 7))
o = np.array([(x, y) for x in (-1, 0, 1) for y in (-1, 0, 1)]); allp = (pts[None] + o[:, None]).reshape(-1, 2); q = (np.stack(np.meshgrid(np.arange(n), np.arange(n), indexing="ij"), -1) + .5) / n
d, i = cKDTree(allp).query(q.reshape(-1, 2)); i = i % len(pts); c = ndimage.map_coordinates(clump, (q.reshape(-1, 2) * 7).T, order=1, mode="grid-wrap")
h = tall[i] * (.86 + .22 * c) * np.clip(1 - (d * cells / .74) ** 2, 0, 1) ** .55
save_webp("fur_strands.webp", np.stack([h, .85 * tone[i] + .15 * c, 0 * h], -1).reshape(n, n, 3), 88)
# A loose lock seen flat: tapering guard hairs, r shade, g coverage. Root at the bottom.
w, hh = 128, 256; im = np.zeros((hh, w)); sh = np.full((hh, w), .5); Y = (np.arange(hh) + .5) / hh
for k in range(20):
    x0 = r.normal(.5, .17); x1 = x0 + (x0 - .5) * r.uniform(.3, 1.5) + r.normal(0, .07); top = r.uniform(.5, .99) * (1 - .8 * abs(x0 - .5)); bend = r.normal(0, .07); t = np.clip(Y / top, 0, 1); cx = x0 + (x1 - x0) * t ** 1.4 + bend * np.sin(t * np.pi); wd = .017 * (1 - t ** 1.6) + .003
    c = np.clip((wd[:, None] - np.abs((np.arange(w) + .5)[None] / w - cx[:, None])) * w + .5, 0, 1) * (Y < top)[:, None] * smooth(0, .1, Y)[:, None]; v = r.uniform(.25, 1); sh = np.where(c > .3, v, sh); im = np.maximum(im, c)
save_webp("fur_tuft.webp", np.stack([sh, im, im * 0], -1)[::-1], 88)
