"""The game skeleton: the old bone names kept, with neck, shoulders, hands,
fingers, toes, eyes and jaw added. Every person has the SAME rest rotations
(the canonical pose below); only joint positions change. One animation library
of rotation tracks therefore fits everybody."""
import json, functools
import numpy as np
from mh import MPFB, N, cube, base

# name, parent, joint cube at the head, joint cube at the tail, weight groups in the source rig
B = [("root", None, None, None, []),
     ("hips", "root", "pelvis", "spine-4", ["pelvis", "Root"]),
     ("spine", "hips", "spine-3", "spine-2", ["spine_01", "spine_02"]),
     ("chest", "spine", "spine-2", "neck", ["spine_03"]),
     ("neck", "chest", "neck", "head", ["neck_01"]),
     ("head", "neck", "head", "head-2", ["head"])]
for s, m in (("L", "l"), ("R", "r")):
    B += [(f"shoulder_{s}", "chest", f"{m}-clavicle", f"{m}-shoulder", [f"clavicle_{m}"]),
          (f"upper_arm_{s}", f"shoulder_{s}", f"{m}-shoulder", f"{m}-elbow", [f"upperarm_{m}"]),
          (f"forearm_{s}", f"upper_arm_{s}", f"{m}-elbow", f"{m}-hand", [f"lowerarm_{m}"]),
          (f"hand_{s}", f"forearm_{s}", f"{m}-hand", f"{m}-finger-3-1", [f"hand_{m}"])]
    for i, (n, o) in enumerate((("thumb", "thumb"), ("index", "index"), ("middle", "middle"), ("ring", "ring"), ("pinky", "pinky"))):
        for k in (1, 2, 3):
            B.append((f"{n}{k}_{s}", f"hand_{s}" if k == 1 else f"{n}{k-1}_{s}", f"{m}-finger-{i+1}-{k}", f"{m}-finger-{i+1}-{k+1}", [f"{o}_0{k}_{m}"]))
    B += [(f"thigh_{s}", "hips", f"{m}-upper-leg", f"{m}-knee", [f"thigh_{m}"]),
          (f"shin_{s}", f"thigh_{s}", f"{m}-knee", f"{m}-ankle", [f"calf_{m}"]),
          (f"foot_{s}", f"shin_{s}", f"{m}-ankle", f"{m}-foot-1", [f"foot_{m}"]),
          (f"toe_{s}", f"foot_{s}", f"{m}-foot-1", f"{m}-toe-2-4", [f"ball_{m}"]),
          (f"eye_{s}", "head", f"{m}-eye", f"{m}-eye-target", [])]
NAMES = [b[0] for b in B]
INDEX = {n: i for i, n in enumerate(NAMES)}
PARENT = [INDEX[b[1]] if b[1] else -1 for b in B]


def frame(y, z_hint):
    y = y / np.linalg.norm(y); x = np.cross(y, z_hint); x /= np.linalg.norm(x)
    return np.stack([x, y, np.cross(x, y)], 1)


def joints(v):
    """Joint positions (nb,3) for a morphed body."""
    out = np.zeros((len(B), 3))
    for i, b in enumerate(B):
        if b[2]: out[i] = cube(v, b[2])
    return out


@functools.lru_cache(None)
def rest():
    """Global rest rotations (nb,3,3), +Y down the bone, +Z the bone's front.
    Taken once from an average man, mirrored left to right."""
    from mh import morph
    v = morph(dict(gender=1., age=.5, muscle=.55, weight=.5))
    R = np.zeros((len(B), 3, 3))
    F = np.array([0, 0, 1.])
    for i, (n, p, h, t, _) in enumerate(B):
        if n in ("root", "hips", "spine", "chest", "neck", "head") or n.startswith("eye"): R[i] = np.eye(3); continue
        a, b = cube(v, h), cube(v, t); y = b - a
        if n.startswith(("thigh", "shin")): z = F
        elif n.startswith(("foot", "toe")): z = np.array([0, 1., 0])
        elif n.startswith(("shoulder", "upper_arm", "forearm")): z = F
        else:                                    # hand and fingers: z = back of the hand
            s = "l" if n.endswith("_L") else "r"
            across = cube(v, f"{s}-finger-2-1") - cube(v, f"{s}-finger-5-1")
            along = cube(v, f"{s}-finger-3-1") - cube(v, f"{s}-hand")
            z = np.cross(across, along) * (1 if s == "l" else -1)
            if z[1] < 0: z = -z
            if n.startswith("thumb"): z = across
        R[i] = frame(y, z)
    M = np.diag([-1., 1, 1])
    for n, i in INDEX.items():                   # exact mirror: x axis flips so the frame stays right-handed
        if n.endswith("_R"): R[i] = M @ R[INDEX[n[:-1] + "L"]] @ M
    return R


@functools.lru_cache(None)
def weights():
    """Source skin weights folded onto our bones, (N, nb)."""
    d = json.load(open(f"{MPFB}/rigs/standard/weights.game_engine.json"))["weights"]
    W = np.zeros((N, len(B)))
    for i, b in enumerate(B):
        for g in b[4]:
            for vi, w in d.get(g, []): W[vi, i] += w
    _, _, q, _, g = base()
    for s, m in (("L", "l"), ("R", "r")):
        vi = np.unique(q[g == f"helper-{m}-eye"]); W[vi] = 0; W[vi, INDEX[f"eye_{s}"]] = 1
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    return W
