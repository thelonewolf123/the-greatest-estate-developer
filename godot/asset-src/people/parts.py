"""Turns the morphed body and its fitted parts into render meshes."""
import numpy as np
from mh import base, Proxy, delta, expand, exists, N
from rig import weights, INDEX, NAMES
from skin import layout

SHAPES = {  # expression -> source targets
    "Blink": {"eye-left-closure": 1, "eye-right-closure": 1},
    "Wide": {"eye-left-opened-up": .8, "eye-right-opened-up": .8},
    "Squint": {"eye-left-slit": .8, "eye-right-slit": .8},
    "BrowUp": {"eyebrows-left-up": .9, "eyebrows-right-up": .9, "eyebrows-left-extern-up": .3, "eyebrows-right-extern-up": .3},
    "BrowDown": {"eyebrows-left-down": .9, "eyebrows-right-down": .9, "nose-compression": .3},
    "BrowSad": {"eyebrows-left-inner-up": 1, "eyebrows-right-inner-up": 1},
    "Open": {"mouth-open": .6},
    "Round": {"mouth-pursing": .55, "mouth-protusion": .35},
    "Smile": {"mouth-corner-puller": .75, "mouth-part-later": .15, "eye-left-slit": .2, "eye-right-slit": .2},
    "Frown": {"mouth-depression": .75, "neck-platysma": .15},
    "Teeth": {"mouth-upward-retraction": .5, "mouth-depression-retraction": .3},
    "Press": {"mouth-compression": .7},
    "Smirk": {"mouth-corner-puller": .95, "eye-left-slit": .25},                       # one side only, see shape_delta
    "BrowOne": {"eyebrows-left-up": 1., "eyebrows-left-extern-up": .5},
}


def shape_delta(name, v):
    d = delta({f"expression/units/caucasian/{k}": w for k, w in SHAPES[name].items()})
    if name == "Smirk": u = np.clip((v[:, 0] + .008) / .026, 0, 1); d = d * (u * u * (3 - 2 * u))[:, None]
    return d


def vnormals(v, q):
    """Smooth normals for quads (area weighted), for all vertices."""
    a = np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]]); n = np.zeros_like(v)
    for k in range(4): np.add.at(n, q[:, k], a)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def split(q, quv):
    """Weld (vertex, uv) corners: returns vertex ids, corner uvs and new triangles. quv is (F,4,2)."""
    key = np.concatenate([q.reshape(-1, 1).astype(float), np.round(quv.reshape(-1, 2), 6)], 1)
    u, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(-1, 4)
    t = np.concatenate([inv[:, [0, 1, 2]], inv[:, [0, 2, 3]]]); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    return u[:, 0].astype(int), u[:, 1:], t


def eyeball(c, r, side, front=.62):
    """An eye looking along +Z: sphere with a cornea bulge. uv is the direction in the iris plane."""
    rings, seg = 14, 24
    th = np.concatenate([np.linspace(0, .5, 7), np.linspace(.5, np.pi * front, rings - 6)[1:]])
    P, U, NN = [], [], []
    for t in th:
        for s in range(seg + 1):
            a = 2 * np.pi * s / seg; d = np.array([np.sin(t) * np.cos(a), np.sin(t) * np.sin(a), np.cos(t)])
            bulge = .085 * np.clip(1 - (np.sin(t) / .5) ** 2, 0, 1) if t < np.pi / 2 else 0
            P.append(c + d * r * (1 + bulge)); NN.append(d)
            k = np.sin(t) if t < np.pi / 2 else 2 - np.sin(t); U.append([.5 + .5 * k * np.cos(a) * .98, .5 - .5 * k * np.sin(a) * .98] if k <= 1 else [.5 + .49 * np.cos(a), .5 - .49 * np.sin(a)])
    T = []
    for i in range(len(th) - 1):
        for s in range(seg):
            a = i * (seg + 1) + s; b = a + seg + 1; T += [[a, b, a + 1], [a + 1, b, b + 1]]
    P, T = np.array(P), np.array(T); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = T[np.linalg.norm(f, axis=1) > 1e-12]
    f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    if (f * (P[T[:, 0]] - c)).sum() < 0: T = T[:, ::-1]
    W = np.zeros((len(P), len(NAMES))); W[:, INDEX[f"eye_{side}"]] = 1
    return P, np.array(NN), np.array(U), T, W


def teeth(v, which):
    """The base mesh's own tooth band, mapped onto a painted strip."""
    _, _, q, _, g = base(); f = q[g == f"helper-{which}-teeth"]; ids = np.unique(f)
    p = v[ids]; c = p.mean(0); a = np.arctan2(p[:, 0] - c[0], p[:, 2] - (p[:, 2].min() - .01))
    y = (p[:, 1] - p[:, 1].min()) / np.ptp(p[:, 1])
    uv = np.stack([np.clip(.5 + a / 2.6, .02, .98), 1 - y], 1)
    r = np.full(N, -1); r[ids] = np.arange(len(ids)); q2 = r[f]
    return ids, uv, np.concatenate([q2[:, [0, 1, 2]], q2[:, [0, 2, 3]]])
