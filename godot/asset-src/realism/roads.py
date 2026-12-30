"""How far every spot of the valley is from the middle of the nearest country road.

    /opt/bpyenv/bin/python asset-src/realism/roads.py            writes assets/textures/estate/roads.png
One grey step is 1/32 m, one texel 1 m, the first texel at (-600, -600). ground.gdshader draws the
roads from it, grass.gdshader and world.gd keep off them. The lines are those the valley was made with."""
import json, os
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = {k: v["at"] for k, v in json.load(open(ROOT + "/data/world/meta.json"))["places"].items()}
P["split"] = [-240, -116]                       # where the road from West Town parts for the quay and the south
P["yardGate"] = [-86, -78]
P["eastOut"] = [84, -66]
LINES = [("fork", "split"), ("split", "quay"), ("quay", "yardGate"), ("fork", "north"), ("north", "northGate"), ("split", "outer"), ("outer", "road"), ("road", "timber"), ("timber", "campGate"), ("gate", "bend"), ("bend", "campGate"),
         ("eastOut", "works"), ("works", "gate"), ("campGate", "quarryRoad"), ("quarryRoad", "quarry"), ("quarry", "flog"), ("flog", "cave"), ("road", "filter"), ("filter", "cistern"), ("cistern", "ditch"), ("ditch", "marez"), ("marez", "farm"),
         ("filter", "radona"), ("radona", "dye"), ("dye", "lacona"), ("ditch", "arches"), ("arches", "capua"), ("orcs", "ice"), ("arch", "road"), ("gate", "mine"), ("clay", "bridge")]


def distance(x, z):
    d = np.full(np.shape(x), 99.0)
    for a, b in LINES:
        A, B = np.array(P[a], float), np.array(P[b], float); v = B - A; t = np.clip(((x - A[0]) * v[0] + (z - A[1]) * v[1]) / (v @ v), 0, 1)
        d = np.minimum(d, np.hypot(x - A[0] - t * v[0], z - A[1] - t * v[1]))
    return d


if __name__ == "__main__":
    g = np.arange(1201) - 600.0; X, Z = np.meshgrid(g, g)
    # lines drawn with a ruler look it: let every road wander a little, and nothing at the places themselves
    d = distance(X, Z); near = np.full(X.shape, 99.0)
    for q in P.values(): near = np.minimum(near, np.hypot(X - q[0], Z - q[1]))
    k = np.clip((near - 9) / 22, 0, 1) * .75
    wx = np.sin(Z * .083 + 1.3) * .6 + np.sin(X * .061 + Z * .037) * .7; wz = np.sin(X * .079 + 4.1) * .6 + np.sin(Z * .067 - X * .041 + 2.0) * .7
    d = distance(X + wx * k, Z + wz * k)
    Image.fromarray(np.clip(np.round(d * 32), 0, 255).astype(np.uint8)).save(ROOT + "/assets/textures/estate/roads.png", optimize=True)
    b = np.fromfile(ROOT + "/data/world/biome.bin", "u1").reshape(601, 601); j, i = np.where(b == 7); x, z = i * 2 - 600.0, j * 2 - 600.0
    out = ~((np.abs(x) < 92) & (z > -126) & (z < 96)) & ~((x < -252) & (x > -340) & (z < -80) & (z > -170)); q = distance(x[out], z[out])
    print("path cells", out.sum(), "further than 3.6 m from a line:", (q > 3.6).sum(), sorted({(int(a // 20 * 20), int(c // 20 * 20)) for a, c in zip(x[out][q > 3.6], z[out][q > 3.6])})[:20])
