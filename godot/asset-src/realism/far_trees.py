"""Makes the sheet of far-away trees from the portraits bench_plants.tscn takes.
    /opt/bpyenv/bin/python asset-src/realism/far_trees.py <dir with 00.png ..> <out dir>
"""
import sys, os
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
src, out = sys.argv[1:3]; C = 256; al = np.zeros((4 * C, 4 * C)); col = np.zeros((4 * C, 4 * C, 3)); lin = lambda s: np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)
for i in range(16):
    f = f"{src}/{i:02d}.png"
    if not os.path.exists(f): continue
    a = np.asarray(Image.open(f).convert("RGBA")).astype(float) / 255; k = a.shape[0] // C; m = a[..., 3] > .5
    A = m.reshape(C, k, C, k).mean((1, 3)); L = lin(a[..., :3]) * m[..., None]; c = L.reshape(C, k, C, k, 3).sum((1, 3)) / np.maximum(m.reshape(C, k, C, k).sum((1, 3)), 1)[..., None]
    A[:2] = 0; A[:, :2] = 0; A[:, -2:] = 0; j = distance_transform_edt(A < .02, return_distances=False, return_indices=True); y, x = divmod(i, 4); al[y * C:(y + 1) * C, x * C:(x + 1) * C] = A; col[y * C:(y + 1) * C, x * C:(x + 1) * C] = c[j[0], j[1]]
os.makedirs(out, exist_ok=True); want = [(al[y * C:(y + 1) * C, x * C:(x + 1) * C] > .42).mean() for y in range(4) for x in range(4)]
for mip in range(7):
    n = C >> mip; a = al.copy()
    for i in range(16):
        y, x = divmod(i, 4); q = a[y * n:(y + 1) * n, x * n:(x + 1) * n]; lo, hi = .3, 8.
        for _ in range(16):
            g = (lo + hi) / 2
            if (np.clip(q * g, 0, 1) > .42).mean() < want[i]: lo = g
            else: hi = g
        a[y * n:(y + 1) * n, x * n:(x + 1) * n] = np.clip(q * g, 0, 1)
    S = np.where(col <= .0031308, col * 12.92, 1.055 * np.maximum(col, 1e-9) ** (1 / 2.4) - .055); Image.fromarray((np.dstack([np.clip(S, 0, 1), a]) * 255 + .5).astype(np.uint8), "RGBA").save(f"{out}/far_{mip}.png")
    h = al.shape[0]; k = np.maximum(al, .02)[..., None]; col = (col * k).reshape(h // 2, 2, h // 2, 2, 3).sum((1, 3)) / k.reshape(h // 2, 2, h // 2, 2, 1).sum((1, 3)); al = al.reshape(h // 2, 2, h // 2, 2).mean((1, 3))
