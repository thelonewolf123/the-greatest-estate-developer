"""Shared motion library: writes assets/people/motion.glb (skeleton + clips, no mesh).

Most clips are CMU motion capture (mocap.cs.cmu.edu, free to use, see motion.md)
retargeted onto the skeleton of rig.rest(); the rest are key poses solved with IK
and laid over a captured body. Fingers are never captured, they come from HANDS.

  git clone --depth 1 --filter=blob:none --no-checkout https://github.com/una-dinosauria/cmu-mocap
  (check out the trials listed in motion.md), then
  CMU=.../cmu-mocap/data /opt/bpyenv/bin/python motion.py [clip ...]

Everything is worked out as global rotations G (T, bones, 3, 3) and hip positions
(T, 3) at 30 fps on the mean body, and turned into local tracks when written.
Bone frames: +Y down the bone, +Z its front. Elbows bend about +X, knees about -X,
fingers curl about -X. A gripped shaft runs along the hand's X axis through GRIP.
"""
import functools, os, sys, hashlib
import numpy as np
from scipy.spatial.transform import Rotation as Ro, Slerp
from scipy.ndimage import gaussian_filter1d, binary_closing, binary_opening, maximum_filter1d
from scipy.interpolate import PchipInterpolator, CubicSpline
from rig import NAMES, INDEX, PARENT, joints, rest
from mh import morph
from glb import Glb, quat

CMU = os.environ.get("CMU", "/home/claude/lab_motion/mocap/cmu/data")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "../../assets/people/motion.glb")
FPS, NB = 30, len(NAMES)
J0 = joints(morph(dict(gender=1., age=.5, muscle=.55, weight=.5)))
R0 = rest()
OFF = np.array([R0[p].T @ (J0[i] - J0[p]) if p >= 0 else J0[i] for i, p in enumerate(PARENT)])   # joint offset in the parent's frame
LOC0 = np.array([R0[p].T @ R0[i] if p >= 0 else R0[i] for i, p in enumerate(PARENT)])
I = INDEX
UP, LAT, FWD = np.array([0, 1., 0]), np.array([1., 0, 0]), np.array([0, 0, 1.])
GRIP = np.array([0, .095, -.047])                    # centre of a 3.5 cm shaft held in the fist, in the hand's frame
FINGERS = [f"{n}{k}_{s}" for s in "LR" for n in ("thumb", "index", "middle", "ring", "pinky") for k in (1, 2, 3)]
FI = [I[n] for n in FINGERS]
SKIP = ("root", "eye_L", "eye_R")
L1, L2 = np.linalg.norm(OFF[I["shin_L"]]), np.linalg.norm(OFF[I["foot_L"]])
A1, A2 = np.linalg.norm(OFF[I["forearm_L"]]), np.linalg.norm(OFF[I["hand_L"]])
BALL_Y, ANK_Y, HIP_Y = J0[I["toe_L"]][1], J0[I["foot_L"]][1], J0[I["hips"]][1]
HEEL = R0[I["foot_L"]].T @ (np.array([J0[I["foot_L"]][0], 0, -.040]) - J0[I["foot_L"]])


def _desc():
    d = [[i] for i in range(NB)]
    for i in range(NB - 1, 0, -1):
        if PARENT[i] >= 0: d[PARENT[i]] += d[i]
    return [np.array(sorted(x)) for x in d]
DESC = _desc()


# ------------------------------------------------------------------ small maths
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def cols(x, y, z): return np.stack([x, y, z], -1)
def T_(R): return np.swapaxes(R, -1, -2)
def mul(R, v): return np.einsum("...ij,...j->...i", R, v)
def ortho(M):
    u, _, vt = np.linalg.svd(M); d = np.linalg.det(u @ vt); u[..., 2] *= d[..., None]; return u @ vt
def yx(y, x):
    """Frame with column Y = y and column X as near x as can be."""
    y = unit(y); x = unit(x - y * (x * y).sum(-1, keepdims=True)); return cols(x, y, np.cross(x, y))
def rotv(axis, deg):
    """Rotation by deg (array) about a world axis (3,) or (T,3)."""
    deg = np.asarray(deg, float); a = np.broadcast_to(axis, deg.shape + (3,))
    return Ro.from_rotvec((unit(a) * np.radians(deg)[..., None]).reshape(-1, 3)).as_matrix().reshape(deg.shape + (3, 3))
def logv(R): return Ro.from_matrix(R.reshape(-1, 3, 3)).as_rotvec().reshape(R.shape[:-2] + (3,))
def expv(v): return Ro.from_rotvec(v.reshape(-1, 3)).as_matrix().reshape(v.shape[:-1] + (3, 3))
def mix(A, B, w):
    """Rotation from A to B by weight w (broadcast over the leading axes)."""
    w = np.asarray(w, float); r = logv(T_(A) @ B); return A @ expv(r * w.reshape(w.shape + (1,) * (r.ndim - w.ndim)))
def smooth(x, s, mode="nearest"): return gaussian_filter1d(np.asarray(x, float), s, axis=0, mode=mode) if s > 0 else np.asarray(x, float)
def step(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def yaw(deg): return rotv(UP, np.asarray(deg, float))
def heading(R): return np.arctan2(R[..., 0, 2], R[..., 2, 2])       # of a frame whose +Z looks ahead


def curve(keys, T, dur=None, loop=False, kind="pchip"):
    """Smooth curve through [(time s, value...)] sampled at T frames."""
    t = np.array([k[0] for k in keys], float); v = np.array([np.atleast_1d(np.asarray(k[1], float)) for k in keys])
    x = np.arange(T) / FPS
    if len(t) == 1: r = np.repeat(v, T, 0)
    elif loop:
        d = dur or (T - 1) / FPS
        t = np.concatenate([t - d, t, t + d]); v = np.concatenate([v, v, v]); m = np.concatenate([[True], np.diff(t) > 1e-6]); t, v = t[m], v[m]
        r = (CubicSpline if kind == "cubic" else PchipInterpolator)(t, v)(x)
    else: r = (CubicSpline(t, v, bc_type="clamped") if kind == "cubic" else PchipInterpolator(t, v))(np.clip(x, t[0], t[-1]))
    return r[:, 0] if v.shape[1] == 1 else r


def noise(T, seed, period=2.5, loop=True):
    """Slow band-limited noise in about -1..1, periodic over T-1 frames when looped."""
    r = np.random.default_rng(seed); n = max(2, int(round((T - 1) / FPS / period * 2))); x = np.linspace(0, 1, T); y = np.zeros(T)
    for k in range(1, n + 1): y += np.sin(2 * np.pi * (k * x if loop else k * x * .83) + r.uniform(0, 6.3)) * r.uniform(.4, 1) / np.sqrt(k)
    return y / max(1e-6, np.abs(y).max())


# ------------------------------------------------------------------ hands
def _curls(index, middle, ring, pinky, thumb=(0, 0, 0), t1=(0, 0), spread=0):
    """Finger joint bends in degrees added to the open rest hand. t1 = (across the palm, roll) of the thumb root."""
    out = {}
    for n, c, sp in (("index", index, 1), ("middle", middle, .3), ("ring", ring, -.4), ("pinky", pinky, -1)):
        for k in (1, 2, 3): out[f"{n}{k}"] = Ro.from_euler("ZX", [(spread * sp if k == 1 else 0), -c[k - 1]], degrees=True).as_matrix()
    for k in (1, 2, 3): out[f"thumb{k}"] = Ro.from_euler("ZYX", [t1[0] if k == 1 else 0, t1[1] if k == 1 else 0, -thumb[k - 1]], degrees=True).as_matrix()
    return out

HANDS = {
    "relaxed": _curls((14, 20, 12), (20, 26, 14), (25, 30, 16), (28, 30, 18), (15, 11, 14)),
    "soft":    _curls((24, 32, 18), (30, 38, 20), (34, 42, 22), (36, 42, 24), (18, 16, 18)),
    "open":    _curls((-2, 6, 4), (2, 8, 5), (4, 10, 6), (4, 10, 8), (-4, 0, 0), spread=4),
    "splay":   _curls((-12, 2, 2), (-10, 3, 2), (-10, 4, 3), (-12, 4, 3), (-10, -6, -8), spread=11),
    "flat":    _curls((-6, 2, 1), (-4, 2, 1), (-4, 3, 1), (-6, 3, 2), (2, 4, 4), spread=-2),
    "fist":    _curls((72, 88, 50), (74, 90, 52), (74, 88, 50), (72, 82, 48), (18, 30, 38)),
    "grip":    _curls((50, 66, 42), (54, 68, 42), (56, 66, 40), (56, 60, 38), (14, 24, 26)),
    "point":   _curls((2, 6, 3), (66, 84, 46), (72, 86, 48), (72, 80, 46), (16, 28, 34)),
    "pinch":   _curls((44, 40, 22), (46, 44, 24), (40, 44, 22), (34, 40, 22), (12, 16, 14)),
    "cup":     _curls((34, 42, 26), (36, 44, 26), (38, 44, 26), (38, 42, 26), (2, 8, 12), spread=2),
}


# ------------------------------------------------------------------ clip
class Clip:
    mode = "nearest"                                 # how smoothing treats the ends; loops switch it to "wrap" while they are built
    def __init__(self, G, hip):
        self.G, self.hip = np.asarray(G, float), np.asarray(hip, float)

    @property
    def T(self): return len(self.G)
    @property
    def t(self): return np.arange(self.T) / FPS
    def copy(self): return Clip(self.G.copy(), self.hip.copy())

    def P(self):
        P = np.zeros((self.T, NB, 3)); P[:, 1] = self.hip
        for i in range(2, NB): P[:, i] = P[:, PARENT[i]] + mul(self.G[:, PARENT[i]], OFF[i])
        return P

    def local(self):
        L = np.zeros_like(self.G); L[:, 0] = np.eye(3)
        for i in range(1, NB): L[:, i] = T_(self.G[:, PARENT[i]]) @ self.G[:, i]
        return L

    @staticmethod
    def of(L, hip):
        G = np.zeros_like(L); G[:, 0] = np.eye(3)
        for i in range(1, NB): G[:, i] = G[:, PARENT[i]] @ L[:, i]
        return Clip(G, hip)

    # -- edits, all in degrees
    def rot(self, bone, R, w=None):
        """Turn a bone and all it carries by a world rotation."""
        R = np.broadcast_to(R, (self.T, 3, 3))
        if w is not None: R = mix(np.broadcast_to(np.eye(3), R.shape), R, np.broadcast_to(w, (self.T,)))
        d = DESC[I[bone]]; self.G[:, d] = R[:, None] @ self.G[:, d]; return self

    def bend(self, bone, x=0, y=0, z=0):
        """Turn a bone and all it carries in its own frame: x nods, y turns, z leans (torso bones)."""
        T = self.T; e = np.stack([np.broadcast_to(np.asarray(a, float), (T,)) for a in (y, x, z)], 1)
        G = self.G[:, I[bone]]; return self.rot(bone, G @ Ro.from_euler("YXZ", e, degrees=True).as_matrix() @ T_(G))

    def torso(self, x=0, y=0, z=0):
        """A bend shared by spine and chest."""
        x, y, z = (np.asarray(a, float) for a in (x, y, z)); self.bend("spine", x * .45, y * .4, z * .5); return self.bend("chest", x * .55, y * .6, z * .5)

    def gaze(self, x=0, y=0, z=0):
        x, y, z = (np.asarray(a, float) for a in (x, y, z)); self.bend("neck", x * .4, y * .4, z * .5); return self.bend("head", x * .6, y * .6, z * .5)

    def move(self, x=0, y=0, z=0):
        self.hip = self.hip + np.stack([np.broadcast_to(np.asarray(a, float), (self.T,)) for a in (x, y, z)], 1); return self

    def hands(self, keys="relaxed", side="LR", seed=1, life=.12):
        """Finger poses: a name, or [(time, name)], with a little slow movement of its own."""
        if isinstance(keys, str): keys = [(0, keys)]
        for s in side:
            for n in ("thumb", "index", "middle", "ring", "pinky"):
                w = noise(self.T, seed + hash_(n + s), 3.) * life
                for k in (1, 2, 3):
                    i = I[f"{n}{k}_{s}"]; vs = []
                    for _, name in keys:
                        R = HANDS[name][f"{n}{k}"]
                        if s == "R": R = MIR @ R @ MIR
                        vs.append(logv(R))
                    v = curve([(t, x) for (t, _), x in zip(keys, vs)], self.T) if len(keys) > 1 else np.repeat(np.array(vs), self.T, 0)
                    v = v * (1 + w)[:, None]
                    self.G[:, i] = self.G[:, PARENT[i]] @ LOC0[i] @ expv(v)
        return self

    def set_hand(self, s, R):
        """Set a hand's global rotation and bring its fingers along."""
        h = I[f"hand_{s}"]; self.rot(f"hand_{s}", R @ T_(self.G[:, h])); return self

    # -- IK
    def arm(self, s, wrist, pole=None, hand=None, w=1., lift=True):
        """Put a wrist somewhere. pole: way the elbow points (world), hand: hand rotation, w: weight."""
        T = self.T; w = np.broadcast_to(np.asarray(w, float), (T,)); iu, il, ih = (I[f"{b}_{s}"] for b in ("upper_arm", "forearm", "hand"))
        P = self.P(); hand0 = self.G[:, ih].copy()
        goal = P[:, ih] + (np.broadcast_to(wrist, (T, 3)) - P[:, ih]) * w[:, None]
        a0 = unit(P[:, ih] - P[:, iu]); e0 = P[:, il] - P[:, iu]; e0 = unit(e0 - a0 * (e0 * a0).sum(-1, keepdims=True) - self.G[:, iu][:, :, 2] * .03)
        if lift: self.clavicle(s, unit(goal - P[:, iu]), w); P = self.P()
        a = goal - P[:, iu]; d = np.maximum(np.linalg.norm(a, axis=1), .12); a = unit(a)
        L = (A1 + A2) * .999; k = L * .955; d = np.where(d > k, k + (L - k) * (1 - np.exp(-(d - k) / (L - k))), d)             # eases into full stretch instead of locking
        e = e0 if pole is None else unit(e0 * (1 - w)[:, None] + unit(np.broadcast_to(np.asarray(pole, float), (T, 3))) * w[:, None])
        e = unit(e - a * (e * a).sum(-1, keepdims=True)); e = smooth(e, 1.6, Clip.mode); e = unit(e - a * (e * a).sum(-1, keepdims=True))       # no elbow pops when the arm is nearly straight
        c = np.clip((A1 ** 2 + d ** 2 - A2 ** 2) / (2 * A1 * d), -1, 1); u = a * (A1 * c)[:, None] + e * (A1 * np.sqrt(1 - c * c))[:, None]; f = a * d[:, None] - u
        x = np.cross(e, a); self.rot(f"upper_arm_{s}", yx(u, x) @ T_(self.G[:, iu])); F = yx(f, x)
        H = hand0 if hand is None else mix(hand0, np.broadcast_to(hand, (T, 3, 3)), w)
        self.rot(f"forearm_{s}", F @ T_(self.G[:, il])); self.set_hand(s, H); self.pronate(s, F); return self

    def pronate(self, s, F, share=.55):
        """Give the forearm its share of the hand's twist; F is the forearm frame with no twist."""
        il, ih = I[f"forearm_{s}"], I[f"hand_{s}"]; H = self.G[:, ih].copy()
        rel = T_(F) @ H @ LOC0[ih].T; y = rel[:, :, 1]                                  # twist about the bone, swing removed
        tw = np.degrees(np.arctan2(rel[:, 0, 2] - rel[:, 2, 0], rel[:, 0, 0] + rel[:, 2, 2])); tw = np.degrees(np.unwrap(np.radians(tw)))
        tw -= 360 * np.round(np.median(tw) / 360)
        self.G[:, il] = F @ rotv(UP, np.clip(tw, -110, 110) * share); self.set_hand(s, H); return self

    def clavicle(self, s, d=None, w=1.):
        """Collarbone follows the upper arm: up when the arm lifts, forward when it reaches."""
        ch = self.G[:, I["chest"]]; sg = 1 if s == "L" else -1
        if d is None: d = self.G[:, I[f"upper_arm_{s}"]][:, :, 1]; keep = True
        else: keep = False
        l = mul(T_(ch), d); el = np.degrees(np.arccos(np.clip(-l[:, 1], -1, 1)))
        up = 26 * step(45, 165, el); fw = 14 * step(0, 1, l[:, 2]) * step(15, 80, el) - 8 * step(0, 1, -l[:, 2]) * step(15, 60, el)
        R = ch @ rotv(FWD, up * sg) @ rotv(UP, -fw * sg) @ T_(ch); i = I[f"shoulder_{s}"]
        new = R @ ch @ LOC0[i]; new = mix(self.G[:, i], new, np.broadcast_to(w, (self.T,)))
        if keep: self.G[:, i] = new
        else: self.rot(f"shoulder_{s}", new @ T_(self.G[:, i]))
        return self

    def leg(self, s, ankle, foot=None, knee=None, w=1.):
        T = self.T; w = np.broadcast_to(np.asarray(w, float), (T,)); it, ik, ia = (I[f"{b}_{s}"] for b in ("thigh", "shin", "foot")); P = self.P()
        F = self.G[:, ia].copy() if foot is None else mix(self.G[:, ia], np.broadcast_to(foot, (T, 3, 3)), w)
        e = unit(self.G[:, it][:, :, 2] + self.G[:, ik][:, :, 2])
        if knee is not None: e = unit(e * (1 - w)[:, None] + unit(np.broadcast_to(np.asarray(knee, float), (T, 3))) * w[:, None])
        goal = P[:, ia] + (np.broadcast_to(ankle, (T, 3)) - P[:, ia]) * w[:, None]
        a = goal - P[:, it]; d = np.linalg.norm(a, axis=1); m = (L1 + L2) * .9985; d = np.clip(d, .2, m); a = unit(a)
        e = unit(e - a * (e * a).sum(-1, keepdims=True)); c = np.clip((L1 ** 2 + d ** 2 - L2 ** 2) / (2 * L1 * d), -1, 1)
        u = a * (L1 * c)[:, None] + e * (L1 * np.sqrt(1 - c * c))[:, None]; f = a * d[:, None] - u; x = np.cross(a, e)
        self.rot(f"thigh_{s}", yx(u, x) @ T_(self.G[:, it])); self.rot(f"shin_{s}", yx(f, x) @ T_(self.G[:, ik])); self.rot(f"foot_{s}", F @ T_(self.G[:, ia])); return self

    def reach_hips(self, ankles, sm=2., cap=1.):
        """Lower the hips where a planted ankle would be out of reach."""
        P = self.P(); drop = np.zeros(self.T)
        for s, A in ankles.items():
            h = P[:, I[f"thigh_{s}"]]; r = (L1 + L2) * .9975; hz = np.hypot(*(h - A)[:, [0, 2]].T); top = A[:, 1] + np.sqrt(np.maximum(r * r - np.minimum(hz, r * .98) ** 2, 1e-4)); drop = np.maximum(drop, h[:, 1] - top)
        drop = np.minimum(drop, cap)
        if drop.max() > 0: self.hip[:, 1] -= np.maximum(smooth(maximum_filter1d(drop, 5, mode="nearest"), sm), 0)
        return self

    def feet(self, balls, foots, contact=None, cap=1., knees=0.):
        """Solve both legs for ball-of-foot positions (T,3) and foot rotations; toes stay flat while they bear weight."""
        ank = {}
        for s in "LR":
            F = foots[s].copy(); B = balls[s].copy(); A = B - mul(F, OFF[I[f"toe_{s}"]]); A[:, 1] += np.maximum(0, -(A + mul(F, HEEL * [1 if s == "L" else -1, 1, 1]))[:, 1]); ank[s] = A
        self.reach_hips(ank, cap=cap)
        for s in "LR":
            a = np.radians(toeing(foots[s])); k = unit(self.G[:, I[f"thigh_{s}"]][:, :, 2] + self.G[:, I[f"shin_{s}"]][:, :, 2]); k = k * (1 - knees) + np.stack([np.sin(a), a * 0, np.cos(a)], 1) * knees
            self.leg(s, ank[s], foots[s], k); F = self.G[:, I[f"foot_{s}"]]; c = np.ones(self.T) if contact is None else contact[s]
            rel = logv(T_(self.G[:, I[f"shin_{s}"]]) @ F @ LOC0[I[f"foot_{s}"]].T); a = np.linalg.norm(rel, axis=1, keepdims=True); F = self.G[:, I[f"shin_{s}"]] @ expv(rel * np.minimum(1, np.radians(58) / np.maximum(a, 1e-6))) @ LOC0[I[f"foot_{s}"]]; self.G[:, I[f"foot_{s}"]] = F
            p = pitch(F, s); self.G[:, I[f"toe_{s}"]] = rotv(F[:, :, 0], np.clip(p, 0, 50) * c) @ F @ LOC0[I[f"toe_{s}"]]
        return self

    def tall(self, ankles, when, reach=.9955):
        """Raise the hips so that the standing leg is nearly straight; captured knees are all some 15 degrees too bent."""
        P = self.P(); g = []
        for s, A in ankles.items():
            h = P[:, I[f"thigh_{s}"]]; hz = np.hypot(*(h - A)[:, [0, 2]].T); m = when[s] & (hz < .25)
            if m.any(): g.append((A[:, 1] + np.sqrt(((L1 + L2) * reach) ** 2 - hz ** 2) - h[:, 1])[m])
        if g: self.hip[:, 1] += np.median(np.minimum(*g) if len(g) == 2 and len(g[0]) == len(g[1]) == self.T else np.concatenate(g))
        return self

    def plant(self, L=None, R=None, toe=(8, 8), tall=True):
        """Both feet flat and still. L, R: (x, z) of the ball of each foot, default the clip's own median."""
        P = self.P(); b, f = {}, {}
        for s, g, tq in (("L", L, toe[0]), ("R", R, -toe[1])):
            m = np.median(P[:, I[f"toe_{s}"]], 0); m = m if g is None else np.array([g[0], 0, g[1]])
            b[s] = np.tile([m[0], BALL_Y, m[2]], (self.T, 1)); f[s] = np.tile(yaw(tq) @ flat(s), (self.T, 1, 1))
        if tall: self.tall({s: b[s] - mul(f[s], OFF[I[f"toe_{s}"]]) for s in "LR"}, {s: np.ones(self.T, bool) for s in "LR"}, .997)
        return self.feet(b, f, knees=.65)

    def stance(self, L=(.115, .035), R=(-.11, .0), toe=(12, 12), sway=1., lim=.08, tall=True, ahead=.03):
        """Stand on two given spots (ball of each foot, x z), keeping the sway of the hips over the captured feet, whatever steps those took."""
        P = self.P(); m = smooth((P[:, I["foot_L"]] + P[:, I["foot_R"]]) / 2, 12)[:, [0, 2]]; rel = self.hip[:, [0, 2]] - m; c = rel.mean(0); d = (rel - c) * sway; d = lim * np.tanh(d / lim)
        a = np.mean([np.array([g[0], 0, g[1]]) - (yaw(t) @ flat(s) @ OFF[I[f"toe_{s}"]]) * [1, 0, 1] for s, g, t in (("L", L, toe[0]), ("R", R, -toe[1]))], 0)
        self.hip[:, 0] = a[0] + c[0] * .5 + d[:, 0]; self.hip[:, 2] = a[2] + ahead + d[:, 1]; return self.plant(L, R, toe, tall)

    def seat(self, y=.545, L=(.13, .47), R=(-.13, .43), toe=(12, 12), sway=.5):
        """Sit on a stool: hips over the origin at height y, feet planted ahead."""
        d = self.hip - self.hip.mean(0); self.hip = np.array([0, y, 0]) + d * sway; return self.plant(L, R, toe, False)

    def shaft(self, gr, gl, el=None, er=None, w=1., thumb_r=1, sm=1.5):
        """Both fists on one shaft: gr, gl (T,3) are the grip centres of the right (near the butt) and left hand.
        Thumbs point towards the blade, wrists turn round the shaft as the forearms like it."""
        T = self.T; gr, gl = np.broadcast_to(gr, (T, 3)), np.broadcast_to(gl, (T, 3)); u = unit(gl - gr); P = self.P()[:, I["upper_arm_L"]]; room = .35 * np.linalg.norm(gl - gr, axis=1)
        for _ in range(3):                                                             # the leading hand slides up the shaft where it could not reach
            q = gl - P; n = np.linalg.norm(q, axis=1); ex = np.maximum(0, n - (A1 + A2) * .985); sl = np.minimum(room, ex / np.maximum((unit(q) * u).sum(1), .45)); room = room - sl; gl = gl - u * smooth(sl, 1.2, Clip.mode)[:, None]
        for s, g, sg, pole in (("L", gl, 1, el), ("R", gr, -thumb_r, er)): self.hold(s, g, u * sg, pole, w, sm=sm)
        return self

    def hold(self, s, g, x, pole=None, w=1., y=None, n=5, sm=1.5):
        """One fist round a shaft at g whose direction is x (the hand's X axis)."""
        g = np.broadcast_to(g, (self.T, 3)); x = unit(np.broadcast_to(x, (self.T, 3))); base = self.copy(); wrist = None
        for k in range(n):
            c = base.copy()
            if wrist is None: P = self.P(); f = unit(g - P[:, I[f"upper_arm_{s}"]] + [0, -.15, 0])
            H = self._gripframe(f if y is None else np.broadcast_to(y, (self.T, 3)), x)
            wrist = g - mul(H, GRIP); c.arm(s, wrist, pole, H, w); P = c.P(); f = unit(smooth(f + unit(P[:, I[f"hand_{s}"]] - P[:, I[f"forearm_{s}"]]), sm, Clip.mode))
        self.G = c.G; return self

    @staticmethod
    def _gripframe(y, x):
        """X exactly along the shaft, Y as near the forearm as that allows."""
        y = unit(y - x * (y * x).sum(-1, keepdims=True)); return cols(x, y, np.cross(x, y))

    # -- time
    def cut(self, a, b): return Clip(self.G[a:b].copy(), self.hip[a:b].copy())
    def warp(self, x):
        """Resample at fractional frames x."""
        x = np.clip(np.asarray(x, float), 0, self.T - 1); a = np.floor(x).astype(int); b = np.minimum(a + 1, self.T - 1); w = x - a; L = self.local()
        return Clip.of(mix(L[a], L[b], w), self.hip[a] * (1 - w)[:, None] + self.hip[b] * w[:, None])
    def speed(self, k): n = max(2, int(round((self.T - 1) / k)) + 1); return self.warp(np.linspace(0, self.T - 1, n))
    def fit(self, sec): return self.warp(np.linspace(0, self.T - 1, int(round(sec * FPS)) + 1))

    def blend(self, o, w, bones=None, hip=None):
        """Towards clip o by weight w (T,), on some bones only if given."""
        w = np.broadcast_to(np.asarray(w, float), (self.T,)); L, M = self.local(), o.local(); idx = np.arange(1, NB) if bones is None else np.array([I[b] for b in bones]); L[:, idx] = mix(L[:, idx], M[:, idx], w)
        h = self.hip if (hip is False or (hip is None and bones is not None)) else self.hip + (o.hip - self.hip) * w[:, None]; return Clip.of(L, h)

    def loop(self, lo, hi, over=.6, a=None):
        """Best looping stretch lo..hi seconds long, its end cross-faded into what comes before its start."""
        n = int(over * FPS); P = self.P(); K = [I[x] for x in ("head", "chest", "hand_L", "hand_R", "forearm_L", "forearm_R", "shin_L", "shin_R")]
        X = np.concatenate([P[:, K] , np.gradient(P[:, K], axis=0) * 6], 1).reshape(self.T, -1); best = (1e9, 0, 0)
        for s in (range(n, self.T - int(lo * FPS)) if a is None else [int(a * FPS)]):
            e = np.arange(s + int(lo * FPS), min(self.T, s + int(hi * FPS) + 1))
            if len(e) == 0: continue
            c = np.linalg.norm(X[e] - X[s], axis=1); k = c.argmin()
            if c[k] < best[0]: best = (c[k], s, int(e[k]))
        _, s, e = best; self.info = f"{s/FPS:.2f}-{e/FPS:.2f}s err {best[0]:.2f}"; Clip.mode = "wrap"; body = self.cut(s, e + 1); w = np.zeros(e + 1 - s); w[-n - 1:] = step(0, 1, np.linspace(0, 1, n + 1))
        pre = Clip(self.G[np.r_[np.full(e - s - n, s - n), s - n:s + 1]].copy(), self.hip[np.r_[np.full(e - s - n, s - n), s - n:s + 1]].copy())
        out = body.blend(pre, w); out.info = self.info; return out

    def soften(self, s=1.5, bones=("upper_arm", "forearm", "hand")):
        """Smooth the arms' own joints in time, for poses blended across a wide turn of the wrist."""
        L = self.local()
        for i in (I[f"{b}_{x}"] for b in bones for x in "LR"): L[:, i] = ortho(smooth(L[:, i], s, Clip.mode))
        return Clip.of(L, self.hip)

    def close(self):
        """Make the last frame equal the first by spreading the difference over the clip."""
        L = self.local(); r = logv(T_(L[-1]) @ L[0]); u = np.linspace(-.5, .5, self.T); h = self.hip + (self.hip[0] - self.hip[-1]) * u[:, None]; return Clip.of(L @ expv(r[None] * u[:, None, None]), h)

    def spin(self, deg):
        """Turn the whole clip about the vertical axis."""
        R = yaw(float(deg)); self.G[:, 1:] = R @ self.G[:, 1:]; self.hip = self.hip @ R.T; return self

    def centre(self, on="hips"):
        """Middle of the hips (or feet) over the clip to x = z = 0."""
        P = self.P(); c = self.hip.mean(0) if on == "hips" else P[:, [I["toe_L"], I["toe_R"], I["foot_L"], I["foot_R"]]].mean((0, 1)) if on == "feet" else self.hip[0]
        self.hip = self.hip - c * [1, 0, 1]; return self

    def mirror(self):
        G = np.zeros_like(self.G)
        for n, i in INDEX.items(): j = I[n[:-1] + ("R" if n[-1] == "L" else "L")] if n[-2:] in ("_L", "_R") else i; G[:, i] = MIR @ self.G[:, j] @ MIR
        return Clip(G, self.hip * [-1, 1, 1])

    # -- finish
    def coat(self, deg=9, side="LR"):
        """Upper arms further out, so sleeves clear a coat; fades as an arm lifts by itself."""
        ch = self.G[:, I["chest"]]
        for s in side:
            sg = 1 if s == "L" else -1; d = mul(T_(ch), self.G[:, I[f"upper_arm_{s}"]][:, :, 1]); el = np.degrees(np.arctan2(sg * d[:, 0], -d[:, 1])); w = 1 - step(12, 50, el);
            self.rot(f"upper_arm_{s}", rotv(ch[:, :, 2], sg * deg * w))
        return self

    def breathe(self, period=3.6, amp=1., phase=0.):
        """Ribs and shoulders; the period is rounded so that it fits a loop."""
        n = max(1, round((self.T - 1) / FPS / period)); u = np.linspace(0, n, self.T) + phase; b = np.sin(2 * np.pi * u - .35 * np.sin(2 * np.pi * u)); hs = self.G[:, I["head"]].copy()
        self.bend("chest", -1.1 * amp * b); self.bend("spine", -.35 * amp * b)
        for s, sg in (("L", 1), ("R", -1)): self.bend_free(f"shoulder_{s}", self.G[:, I["chest"]] @ rotv(FWD, 1.3 * amp * b * sg) @ T_(self.G[:, I["chest"]]))
        self.rot("head", mix(np.broadcast_to(np.eye(3), hs.shape), hs @ T_(self.G[:, I["head"]]), .8)); return self

    def bend_free(self, bone, R):
        """Turn a collarbone but let the arm hang as it did."""
        i = I[bone]; keep = self.G[:, i].copy(); self.G[:, i] = R @ keep; return self


MIR = np.diag([-1., 1, 1])
def hash_(s): return int(hashlib.md5(s.encode()).hexdigest()[:6], 16)


def flat(s):
    """A flat foot pointing straight ahead."""
    R = R0[I[f"foot_{s}"]]; return yaw(-toeing(R)) @ R
def toeing(F): return np.degrees(np.arctan2(F[..., 2, 0], -F[..., 0, 0]))            # from the hinge axis, which stays level when the heel lifts
def pitch(F, s):
    """Heel-up angle of a foot, 0 when flat."""
    a = np.radians(toeing(F)); y = F[..., :, 1]; f = flat(s)[:, 1]; return np.degrees(np.arctan2(-y[..., 1], y[..., 0] * np.sin(a) + y[..., 2] * np.cos(a)) - np.arctan2(-f[1], np.hypot(f[0], f[2])))


# ------------------------------------------------------------------ capture
@functools.lru_cache(6)
def bvh(trial):
    names, par, off, st = [], [], [], []
    with open(f"{CMU}/{int(trial.split('_')[0]):03d}/{trial}.bvh") as f:
        for l in f:
            p = l.split()
            if not p: continue
            if p[0] in ("ROOT", "JOINT", "End"): names.append(p[1] if p[0] != "End" else names[st[-1]] + "_end"); par.append(st[-1] if st else -1); st.append(len(names) - 1)
            elif p[0] == "OFFSET": off.append([float(x) for x in p[1:4]])
            elif p[0] == "}": st.pop()
            elif p[0] == "MOTION": break
        f.readline(); f.readline(); a = np.array(f.read().split(), np.float32)
    nj = [i for i, n in enumerate(names) if not n.endswith("_end")]; w = 3 + 3 * len(nj); a = a[:len(a) // w * w].reshape(-1, w)
    off = np.array(off) * .056444; T = len(a); G = np.zeros((T, len(names), 3, 3)); P = np.zeros((T, len(names), 3)); k = {i: j for j, i in enumerate(nj)}
    for i in range(len(names)):
        L = Ro.from_euler("ZYX", a[:, 3 + 3 * k[i]:6 + 3 * k[i]], degrees=True).as_matrix() if i in k else np.eye(3)
        if par[i] < 0: G[:, i], P[:, i] = L, a[:, :3] * .056444
        else: G[:, i] = G[:, par[i]] @ L; P[:, i] = P[:, par[i]] + mul(G[:, par[i]], off[i])
    return {n: i for i, n in enumerate(names)}, off, G, P                              # frame 0 is the T pose


def take(trial, a, b, speed=1., face="mean", smooth_f=2.2, pad=0., wrist=.5, head=0., mirror=False):
    """Retarget seconds a..b of a trial. Limb directions are copied exactly, twists come from
    the elbow and knee hinge axes, torso and feet from their change since the T pose.
    face: mean (hips look at +Z on average), start, travel (path along +Z), track (slow turning removed) or degrees."""
    N, off, Gs, Ps = bvh(trial); fr = np.arange(0, (b - a) / speed + 1e-6, 1 / FPS) * speed + a; x = 1 + fr * 120; lo, hi = max(1, int(x[0]) - 12), min(len(Gs), int(x[-1]) + 14)
    xs = np.clip(x - lo, 0, hi - lo - 1.001); i0 = xs.astype(int); w = xs - i0
    G = ortho(smooth(Gs[lo:hi], smooth_f)); P = smooth(Ps[lo:hi], smooth_f); G = ortho(G[i0] * (1 - w)[:, None, None, None] + G[i0 + 1] * w[:, None, None, None]); P = P[i0] * (1 - w)[:, None, None] + P[i0 + 1] * w[:, None, None]
    T = len(x); D = lambda n: G[:, N[n]] @ Gs[0, N[n]].T; dr = lambda p, c: unit(P[:, N[c]] - P[:, N[p]])
    k = (L1 + L2) / np.mean([np.linalg.norm(off[N[s + "Leg"]]) + np.linalg.norm(off[N[s + "Foot"]]) for s in ("Left", "Right")]); P = P * k
    hd = heading(D("Hips"))
    if face == "mean": h = np.full(T, np.arctan2(np.sin(hd).mean(), np.cos(hd).mean()))
    elif face == "start": h = np.full(T, hd[:5].mean())
    elif face == "travel": v = P[-1, 0] - P[0, 0]; h = np.full(T, np.arctan2(v[0], v[2]))
    elif face == "track": h = smooth(np.unwrap(hd), 12)
    else: h = np.full(T, np.radians(float(face)))
    Y = yaw(-np.degrees(h)); piv = smooth((P[:, N["LeftFoot"]] + P[:, N["RightFoot"]]) / 2, 12) if face == "track" else np.zeros((T, 3)); P = mul(Y[:, None], P - piv[:, None] * [1, 0, 1]); G = Y[:, None] @ G
    c = Clip(np.tile(R0, (T, 1, 1, 1)), np.zeros((T, 3))); O = c.G
    O[:, 1] = D("Hips"); O[:, 2] = mix(D("LowerBack"), D("Spine"), .55); O[:, 3] = D("Spine1"); O[:, 4] = mix(D("Neck"), D("Neck1"), .5); O[:, 5] = D("Head")
    if head: O[:, 4] = O[:, 4] @ rotv(LAT, np.full(T, head * .4)); O[:, 5] = O[:, 5] @ rotv(LAT, np.full(T, float(head)))
    for s, S, m in (("L", "Left", 1), ("R", "Right", -1)):
        kx = -mul(G[:, N[S + "UpLeg"]], np.array([.93969, .34202 * m, 0])); O[:, I[f"thigh_{s}"]] = yx(dr(S + "UpLeg", S + "Leg"), kx); O[:, I[f"shin_{s}"]] = yx(dr(S + "Leg", S + "Foot"), kx)
        O[:, I[f"foot_{s}"]] = D(S + "Foot") @ R0[I[f"foot_{s}"]]; O[:, I[f"toe_{s}"]] = O[:, I[f"foot_{s}"]] @ LOC0[I[f"toe_{s}"]]
        O[:, I[f"shoulder_{s}"]] = O[:, 3] @ LOC0[I[f"shoulder_{s}"]]
        h_ = np.array([0, -.866 * m, .5 * m]); ax = mul(G[:, N[S + "Arm"]], h_); O[:, I[f"upper_arm_{s}"]] = yx(dr(S + "Arm", S + "ForeArm"), ax); F = yx(dr(S + "ForeArm", S + "Hand"), ax)
        W = G[:, N[S + "Hand"]]; B = T_(W) @ G[:, N[S + "FingerBase"]]; r = logv(B); r = (r - np.median(r, 0)) * wrist; r = r / np.maximum(1, np.linalg.norm(r, axis=1, keepdims=True) / np.radians(55)); H = W @ expv(r)
        O[:, I[f"forearm_{s}"]] = F; O[:, I[f"hand_{s}"]] = yx(mul(H, np.array([1. * m, 0, 0])), mul(H, np.array([0, 0, 1. * m])))       # x is the thumb's side on the left, its mirror on the right
    leg = (P[:, N["LeftUpLeg"]] + P[:, N["RightUpLeg"]]) / 2; mid = (OFF[I["thigh_L"]] + OFF[I["thigh_R"]]) / 2; c.hip = leg - mul(O[:, 1], mid)
    for s in "LR": c.pronate(s, O[:, I[f"forearm_{s}"]].copy()); c.clavicle(s)
    c.hands("relaxed", seed=hash_(trial))
    return c.mirror() if mirror else c


def calibrate(c, ref=None):
    """Remove the constant error of each captured foot, so a foot that bears weight lies flat, and drop the floor to 0."""
    P = c.P(); lows = []
    for s in "LR":
        i = I[f"foot_{s}"]; F = c.G[:, i]; b = P[:, I[f"toe_{s}"]]; a = P[:, i]
        v = np.linalg.norm(np.gradient(b, axis=0) * FPS, axis=1) + np.linalg.norm(np.gradient(a, axis=0) * FPS, axis=1); y = a[:, 1]
        m = (v <= np.quantile(v, .35)) & (y <= np.quantile(y, .6)); m = m if m.any() else v <= np.quantile(v, .35)
        if ref: m = np.zeros(c.T, bool); m[ref[0]:ref[1]] = True                       # frames known to stand flat
        C = T_(F[m]) @ (yaw(toeing(F[m])) @ flat(s)); C = ortho(np.median(C, 0)[None])[0]; c.rot(f"foot_{s}", F @ C @ T_(F)); lows.append((s, m))
    P = c.P(); c.hip = c.hip - [0, np.median(np.concatenate([P[m, I[f"foot_{s}"], 1] - ANK_Y for s, m in lows])), 0]; return c


def contacts(c, v=0., thr=.35, high=.05, cyc=False):
    """Frames where the ball of each foot stands still on the ground (moving back at v m/s in place)."""
    P = c.P(); out = {}
    for s in "LR":
        b = P[:, I[f"toe_{s}"]]; d = np.gradient(b, axis=0) * FPS + [0, 0, v]; m = (np.hypot(d[:, 0], d[:, 2]) < thr) & (b[:, 1] < BALL_Y + high)
        mode = "wrap" if cyc else "edge"; q = np.pad(m, 6, mode); q = binary_opening(binary_closing(q, np.ones(4)), np.ones(3)); out[s] = q[6:-6]
    return out


def ground(c, con, flatten=7., tall=None, stride=1., cap=1., heel=1.):
    """Pin each foot while it bears weight, flatten it, keep it above the ground, and solve the legs."""
    P = c.P(); balls, foots, ws = {}, {}, {}
    for s in "LR":
        F = c.G[:, I[f"foot_{s}"]].copy(); b = P[:, I[f"toe_{s}"]].copy(); b[:, 2] = c.hip[:, 2] + (b[:, 2] - c.hip[:, 2]) * stride; m = con[s]; w = smooth(m.astype(float), 1.0); p = pitch(F, s)
        F0 = yaw(toeing(F)) @ flat(s); lean = rotv(F0[:, :, 0], -p) @ F0                 # the same foot without roll
        F = mix(F, lean, .35 + .6 * w); F = mix(F, F0, w * (1 - step(flatten * .5, flatten * 1.6, np.where(p < 0, -p / heel, p)))); F = ortho(smooth(F, .7))
        idx = np.where(m)[0]; t = np.arange(c.T)
        if len(idx):
            runs = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1); key, val = [], []
            for r in runs:
                q = np.median(b[r], 0); q[1] = BALL_Y
                for f in r: key.append(f); val.append(q - b[f])
            d = np.stack([np.interp(t, key, np.array(val)[:, k]) for k in range(3)], 1); b = b + smooth(d, .8); 
            for r in runs: b[r] = np.array([np.median(b[r], 0)]) * [1, 0, 1] + [0, BALL_Y, 0]
            b = b * .5 + smooth(b, .7) * .5
        b[:, 1] = np.maximum(b[:, 1], BALL_Y); balls[s], foots[s], ws[s] = b, F, w
    if tall:
        ank = {s: balls[s] - mul(foots[s], OFF[I[f"toe_{s}"]]) for s in "LR"}; h = P[:, 1, [0, 2]]
        c.tall(ank, {s: con[s] & (np.abs(pitch(foots[s], s)) < 5) & (np.linalg.norm(ank[s][:, [0, 2]] - P[:, I[f"thigh_{s}"]][:, [0, 2]], axis=1) < .14) for s in "LR"}, tall)
    return c.feet(balls, foots, ws, cap)


def gait(trial, a, b, speed=1., v=None, narrow=0., sym=.5, head=0., cycles=None, period=None, tall=.996, flatten=4., bob=.75, stride=1., cap=1., lift=0., high=.045, heel=1., **kw):
    """One in-place walk or run cycle: every full left-foot cycle in a..b averaged, feet pinned, travel removed.
    Returns the clip and its ground speed in m/s."""
    from scipy.signal import find_peaks
    c = calibrate(take(trial, a, b, speed, face="travel", head=head, **kw)); P = c.P(); hz = c.hip[:, 2]
    f = smooth(P[:, I["foot_L"], 2] - hz, 1.5); pk, _ = find_peaks(f, distance=12, prominence=.4 * np.ptp(f))
    if cycles is not None: pk = pk[cycles[0]:cycles[1] + 1]
    if len(pk) < 2:                                                               # short take: the two frames most alike, 0.5 to 1.3 s apart
        K = [I[x] for x in ("chest", "hand_L", "hand_R", "shin_L", "shin_R", "foot_L", "foot_R")]; X = P[:, K] - c.hip[:, None]; X = np.concatenate([X, np.gradient(X, axis=0) * 3], 1).reshape(c.T, -1)
        D = np.array([[np.linalg.norm(X[i] - X[j]) if 15 <= j - i <= 39 else 1e9 for j in range(c.T)] for i in range(c.T)]); pk = list(np.unravel_index(D.argmin(), D.shape)); print(f"  {trial}: pair {pk} err {D.min():.2f}")
    n = int(round((np.diff(pk).mean() if period is None else period * FPS))) + 1; Ls, hs, vs = [], [], []
    for s, e in zip(pk, pk[1:]):
        d = c.warp(np.linspace(s, e, n)); R = yaw(-np.degrees(np.arctan2(*(d.hip[-1] - d.hip[0])[[0, 2]]))); d.hip = d.hip @ R.T; d.G = R @ d.G
        u = np.linspace(0, 1, n)[:, None]; hs.append(d.hip - d.hip[0] * [1, 0, 1] - u * (d.hip[-1] - d.hip[0]) * [1, 0, 1]); Ls.append(d.local()); vs.append((d.hip[-1] - d.hip[0])[2] / ((n - 1) / FPS))
    L = ortho(np.mean(Ls, 0)); h = np.mean(hs, 0); vel = float(np.mean(vs)); h[:, [0, 2]] -= h[:, [0, 2]].mean(0); d = Clip.of(L, h).close()
    k = int(np.argmax(d.P()[:-1, I["foot_L"], 2])); q = np.r_[k:n - 1, 0:k + 1]; d = Clip(d.G[q].copy(), d.hip[q].copy())      # starts as the left foot reaches out
    if sym:                                                                       # half way to its own mirror image, half a cycle later
        m = d.mirror(); k = (n - 1) // 2; r = np.arange(n - 1); q = (r + k) % (n - 1)
        if (n - 1) % 2: q2 = (q + 1) % (n - 1); Lm = m.local(); Lm = mix(Lm[q], Lm[q2], np.full(n - 1, .5)); hm = (m.hip[q] + m.hip[q2]) / 2
        else: Lm = m.local()[q]; hm = m.hip[q]
        o = Clip.of(np.concatenate([Lm, Lm[:1]]), np.concatenate([hm, hm[:1]])); d = d.blend(o, np.full(n, sym))
    if v is not None: k = v / vel / stride; n2 = int(round((n - 1) / k)) + 1; d = d.warp(np.linspace(0, n - 1, n2)); vel *= (n - 1) / (n2 - 1); n = n2
    # three cycles over real ground, feet cleaned there, the middle one kept
    q = np.r_[0:n - 1, 0:n - 1, 0:n]; w = Clip(d.G[q].copy(), d.hip[q].copy()); z = np.arange(len(q)) / FPS * vel; w.hip[:, 2] += z
    if narrow:
        for s, sg in (("L", 1), ("R", -1)): w.rot(f"thigh_{s}", rotv(FWD, np.full(w.T, narrow * sg)))
    P = w.P(); lo = min(np.quantile(P[:, I[f"foot_{s}"], 1], .2) for s in "LR"); w.hip[:, 1] -= lo - ANK_Y; con = contacts(w, thr=.28 * vel + .12, high=high)
    w.hip[:, 2] += z * (stride - 1); z = z * stride; vel *= stride; m = w.hip[:, 1].mean(); w.hip[:, 1] = m + (w.hip[:, 1] - m) * bob
    w.hip[:, 1] += lift; w = ground(w, con, flatten, tall, stride, cap, heel); w.hip[:, 2] -= z; out = w.cut(n - 1, 2 * n - 1).close(); out.v = vel; return out


# ------------------------------------------------------------------ the clips
CLIPS = {}
SEATED = "Walk WalkF WalkProud WalkOld Run Sprint CarryWalk Sit SitTalk StandUp Sleep WakeUp Kneel PushUp".split()
def clip(name, loop, src):
    """Register a clip: loop flag and where the movement comes from. Standing clips are planted on
    fixed spots about the origin; they move ahead a little so that the hips, not the feet, are over it as in the gaits."""
    def f(fn): CLIPS[name] = (fn if name in SEATED else lambda: fn().move(z=.08), loop, src); return fn
    return f


HEAD = {"mouth": (0, 1.585, .168), "chin": (0, 1.532, .150), "brow": (0, 1.685, .158), "nose": (0, 1.60, .176), "eye_L": (.03, 1.64, .152), "eye_R": (-.03, 1.64, .152),
        "cheek_L": (.062, 1.592, .115), "cheek_R": (-.062, 1.592, .115), "crown_L": (.055, 1.745, .06), "crown_R": (-.055, 1.745, .06)}
PALM, TIP = np.array([0, .085, -.032]), np.array([-.002, .185, -.034])
def aim(y, z):
    """Hand rotation from the way the fingers point and the way the back of the hand faces."""
    y = unit(np.asarray(y, float)); z = np.asarray(z, float); z = unit(z - y * (y * z).sum(-1, keepdims=True)); return cols(np.cross(y, z), y, z)
def on(c, bone, p):
    """World path of a point given on the rest body."""
    i = I[bone]; return c.P()[:, i] + mul(c.G[:, i], R0[i].T @ (np.asarray(p, float) - J0[i]))
def turn(c, bone, R): return c.G[:, I[bone]] @ R                                      # a hand rotation that rides on a bone
def still(sec, a=.4, src="77_02", head=-13, coat=9, hand="relaxed", **kw):
    """A quiet captured stand of the given length to lay poses over."""
    c = calibrate(take(src, a, a + sec)).stance(**kw); return c.gaze(x=head).coat(coat).hands(hand, seed=hash_(src) + int(a * 10))
def quiet(lo=5, hi=7.4, head=-13, coat=9, **kw):
    """The same as a loop."""
    return calibrate(take("77_02", .1, 7.7)).stance(**kw).gaze(x=head).loop(lo, hi, .8).coat(coat)
def life(c, amp=1., a=.3, src="77_02", bones=("spine", "chest", "neck", "head", "shoulder_L", "shoulder_R", "upper_arm_L", "upper_arm_R", "forearm_L", "forearm_R")):
    """Small captured movements of a standing man, added to a held pose. Loops when the pose does."""
    n = c.T; s = calibrate(take(src, a, a + min(7.2, (n - 1) / FPS))); L = s.local(); w = np.linspace(0, 1, len(L)); k = min(18, len(L) // 3); M = c.local(); tt = np.linspace(0, len(L) - 1, n)
    for b in bones:
        i = I[b]; r = logv(LOC0[i].T @ L[:, i]); r = r - r.mean(0); r = r - (r[-1] - r[0]) * (w - .5)[:, None]; r = r - r.mean(0); r = np.stack([np.interp(tt, np.arange(len(L)), smooth(r, 3)[:, q]) for q in range(3)], 1); r = r - (r[-1] - r[0]) * np.linspace(-.5, .5, n)[:, None]
        M[:, i] = M[:, i] @ expv(r * amp)
    return Clip.of(M, c.hip)
def hold_pose(c, frame, sec):
    """One frame held for a while."""
    n = int(round(sec * FPS)) + 1; return Clip(np.repeat(c.G[frame:frame + 1], n, 0), np.repeat(c.hip[frame:frame + 1], n, 0))
def footwork(c, L, R, knees=.5):
    """Feet from keys (time, x, z of the ball, height, toe-out, heel lift); hips stay as they are."""
    b, f = {}, {}
    for s, k, sg in (("L", L, 1), ("R", R, -1)):
        v = curve([(q[0], q[1:]) for q in k], c.T) if len(k) > 1 else np.repeat(np.array([k[0][1:]], float), c.T, 0)
        b[s] = np.stack([v[:, 0], BALL_Y + v[:, 2], v[:, 1]], 1); f[s] = yaw(v[:, 3] * sg) @ rotv(LAT, v[:, 4]) @ flat(s)
    return c.feet(b, f, knees=knees)
def named(c, **kw):
    for k, v in kw.items(): setattr(c, k, v)
    return c
def walk(*a, coat=8, hand="relaxed", post=None, **k):
    c = gait(*a, **k); v = c.v; c.coat(coat); c = post(c) if post else c; c.hands(hand, seed=3); return named(c, v=v)


# -- standing about
@clip("Idle", True, "CMU 77_02 (standing)")
def _(): c = calibrate(take("77_02", .1, 7.7)).stance().gaze(x=-11); c.torso(x=-3); return c.loop(6, 7.4, .8).coat(9).breathe(3.2, .8).hands("relaxed", seed=2)

@clip("Idle_2", True, "CMU 137_41 (strong man, waiting), hand on hip")
def _():
    c = calibrate(take("137_41", 29.5, 38)).stance(L=(.14, .05), R=(-.12, -.01), toe=(18, 12)).gaze(x=11); c = c.loop(4.4, 7.5, .7); c.coat(5)
    w = on(c, "hips", (.205, 1.02, .03)); H = turn(c, "hips", aim((-.05, -.35, -.93), (.93, .25, .1))); c.arm("L", w - mul(H, np.array([.02, .05, -.03])), None, H, .85); return c.hands([(0, "soft")], seed=5)

@clip("IdleOld", True, "CMU 137_32 (old man, waiting) eased by half, right hand on a stick keyed")
def _():
    o = calibrate(take("137_32", 11.5, 21)).stance(L=(.12, .06), R=(-.12, -.02), toe=(20, 20), tall=False)
    s = calibrate(take("77_02", .2, 7.7)).stance(L=(.12, .06), R=(-.12, -.02), toe=(20, 20)).gaze(x=-10); q = np.abs((np.arange(o.T) + s.T) % (2 * s.T - 2) - (s.T - 1)); s = s.warp(q)
    c = s.blend(o, .42); c.gaze(x=-8); c = c.loop(6, 8.5, .8); c.breathe(3.4, 1.2)
    g = np.array([-.27, .84, .33]); c.hold("R", np.tile(g, (c.T, 1)), np.array([-.03, 1., .06]), pole=(-.8, -.4, -.5), y=(.15, -.55, .8))
    H = turn(c, "hips", aim((-.75, -.45, -.25), (-.25, .15, -.95))); c.arm("L", on(c, "hips", (.11, 1.03, -.14)), (.75, .1, -.65), H)
    c.plant((.12, .06), (-.12, -.02), (20, 20), False); c.hands("grip", "R", life=.03); return c.hands("soft", "L")

@clip("Listen", True, "CMU 77_02 mirrored, weight on one leg, nods keyed")
def _():
    c = calibrate(take("77_02", .1, 7.7)).mirror().stance(L=(.16, .09), R=(-.09, -.02), toe=(24, 8), sway=1.2).gaze(x=-13); c = c.loop(6, 7.4, .8)
    t = c.t; nod = sum(8 * np.exp(-((t - a) / .13) ** 2) + 5 * np.exp(-((t - a - .36) / .14) ** 2) for a in (1.0, 3.9)); c.gaze(x=nod + 2, z=5 * curve([(0, 0), (1.8, 0), (2.6, 1), (4.6, 1), (5.5, 0)], c.T), y=-4)
    c.move(x=-.035).torso(z=-2.5); c.plant((.16, .09), (-.09, -.02), (24, 8), True); c = c.close(); return c.coat(9).breathe(3.2).hands("relaxed", seed=8)


@clip("IdleFolded", True, "CMU 77_02 mirrored, hands folded in front keyed")
def _():
    c = calibrate(take("77_02", .1, 7.7)).mirror().stance(L=(.11, .05), R=(-.07, -.01), toe=(16, 8), sway=1.1).gaze(x=-12); c = c.loop(6, 7.4, .8); c.move(x=-.018).torso(z=-1.5, x=1.); c.plant((.11, .05), (-.07, -.01), (16, 8), True); c = c.close(); c.breathe(3.3, .9)
    p = on(c, "hips", (.0, 1.005, .235))
    H = aim((-.80, -.42, .22), (.16, .22, .95)); c.arm("L", p + [.020, -.006, -.012] - mul(H, PALM), (.42, -.80, -.42), H); H = aim((.82, -.36, .20), (-.14, .26, .95)); c.arm("R", p + [-.020, .008, .024] - mul(H, PALM), (-.42, -.80, -.42), H); return c.hands("soft", life=.04)

@clip("IdleCrossed", True, "CMU 137_41 (strong man, waiting), arms crossed keyed")
def _():
    c = calibrate(take("137_41", 29.5, 38)).stance(L=(.15, .04), R=(-.13, -.02), toe=(20, 14)).gaze(x=10); c = c.loop(4.4, 7.5, .7); c.coat(5)
    H = turn(c, "chest", aim((-.90, .30, .06), (.10, .10, .98))); c.arm("L", on(c, "chest", (-.045, 1.205, .200)), (.86, -.55, .10), H); H = turn(c, "chest", aim((.92, .16, -.20), (-.02, .42, .90))); c.arm("R", on(c, "chest", (.050, 1.185, .245)), (-.86, -.55, .12), H); return c.hands("soft", life=.03)

@clip("IdleHilt", True, "CMU 77_02, left hand resting on a sword's pommel keyed")
def _():
    c = calibrate(take("77_02", .1, 7.7)).stance(L=(.15, .07), R=(-.12, -.03), toe=(22, 14), sway=1.1).gaze(x=-12); c = c.loop(6, 7.4, .8); c.move(x=-.02).torso(x=-3, z=-1.5); c.plant((.15, .07), (-.12, -.03), (22, 14), True); c = c.close(); c.coat(10).breathe(3.4, 1.); c.hands("relaxed", "R", seed=4)
    H = turn(c, "hips", aim((-.22, -.52, .82), (.42, .78, .46))); c.arm("L", on(c, "hips", (.232, 1.055, .062)) - mul(H, PALM), (.86, -.05, -.62), H); return c.hands("cup", "L", life=.03)

@clip("IdleBehind", True, "CMU 77_02, hands clasped behind the back keyed")
def _():
    c = calibrate(take("77_02", .1, 7.7)).stance(L=(.10, .03), R=(-.10, .0), toe=(16, 16), sway=.7).gaze(x=-13); c = c.loop(6, 7.4, .8); c.torso(x=-4); c.breathe(3.4, 1.)
    p = on(c, "hips", (.0, .985, -.195)); H = aim((-.72, -.62, -.05), (.05, .05, -1.)); c.arm("L", p + [.02, 0, .014] - mul(H, PALM), (.80, .02, -.60), H); H = aim((.72, -.60, -.05), (-.05, .05, -1.)); c.arm("R", p + [-.02, .012, -.022] - mul(H, PALM), (-.80, .02, -.60), H); return c.hands("soft", life=.03)

@clip("IdleBrute", True, "CMU 137_41 (strong man, waiting), stooped, arms hung wide keyed")
def _():
    c = calibrate(take("137_41", 29.5, 38)).stance(L=(.21, .08), R=(-.20, -.04), toe=(28, 26), tall=False).gaze(x=10); c = c.loop(4.4, 7.5, .7); c.torso(x=13); c.gaze(x=-11); c.breathe(3.6, 2.); c.plant((.21, .08), (-.20, -.04), (28, 26), False)
    for s, sg in (("L", 1), ("R", -1)): H = turn(c, "chest", aim((-.10 * sg, -.93, .30), (.62 * sg, .05, .75))); c.arm(s, on(c, "chest", (.375 * sg, .895, .185)), (.80 * sg, .0, -.60), H)
    return c.hands([(0, "fist")], "R", life=.05).hands("soft", "L", life=.08)


# -- gaits (speeds are exact for playback at 1.0)
@clip("Walk", True, "CMU 35_01 (walk)")
def _(): return walk("35_01", .2, 2.9, v=1.4)

@clip("WalkF", True, "CMU 113_25 (walk, a woman)")
def _(): return walk("113_25", .5, 5.6, v=1.25, coat=8, narrow=-1.2, post=lambda c: c.gaze(x=3))

@clip("WalkProud", True, "CMU 82_09 (confident walk), head levelled, chest up")
def _():
    def f(c): c.bend("chest", -3); c.gaze(x=7); return c
    return walk("82_09", 6, 10.7, v=1.3, coat=7, post=f)

@clip("WalkOld", True, "CMU 142_07 (elderly man), stoop eased")
def _():
    def f(c): c.torso(x=-9); c.gaze(x=-3); return c
    return walk("142_07", 4, 16, v=.62, stride=1.6, coat=5, hand="soft", post=f, tall=.985, sym=.35, flatten=8)

@clip("Run", True, "CMU 35_22 (run/jog)")
def _(): return walk("35_22", 0, 1.4, v=4.2, stride=1.08, tall=None, lift=.045, cap=.025, bob=1.1, high=.075, flatten=6, heel=4., coat=5, hand="soft")

@clip("Sprint", True, "CMU 127_06 (run), stride lengthened by 15%")
def _(): return walk("127_06", 0, 1.5, v=5.8, stride=1.15, tall=None, lift=.085, cap=.03, bob=1.15, high=.085, flatten=6, heel=4., coat=4, hand="soft", post=lambda c: c.torso(x=-3).gaze(x=2))


# -- carrying
def crate(c, y=1.06, z=.385, half=.215, lean=-5):
    """Hands under and beside a crate about 43 cm wide, held against the belly; it rides on the chest."""
    c.torso(x=lean * np.ones(c.T)); q = np.tile(np.eye(3), (c.T, 1, 1)); ch = mix(q, c.G[:, I["chest"]] @ yaw(0), .55)
    for s, sg in (("L", 1), ("R", -1)):
        p = smooth(c.P()[:, I["chest"]], 1, "wrap") + mul(ch, np.array([half * sg, y - J0[I["chest"]][1], z])); H = ch @ aim((-.12 * sg, .12, 1.), (.75 * sg, -.66, 0))
        c.arm(s, p - mul(H, np.array([0, .10, -.02])), (.75 * sg, -.45, -.5), H)
    return c.hands("cup", life=.03)

@clip("Carry", True, "CMU 77_02, arms keyed round a crate")
def _(): c = calibrate(take("77_02", .1, 7.7)).stance(L=(.14, .04), R=(-.14, 0)).gaze(x=-16); return crate(c.loop(5, 7.4, .8)).breathe(2.8, 1.2)

@clip("CarryWalk", True, "CMU 113_26 (walk and carry), arms keyed round a crate")
def _(): c = gait("113_26", 7, 11, v=1.1); v = c.v; c.gaze(x=-4); return named(crate(c), v=v)


# -- work
def spread(c, sep, u=None, shift=0., s=1.5):
    """Open two captured fists to sep metres apart on one straight shaft."""
    gl, gr = on(c, "hand_L", J0[I["hand_L"]] + R0[I["hand_L"]] @ GRIP), on(c, "hand_R", J0[I["hand_R"]] + R0[I["hand_R"]] @ GRIP); d = unit(smooth(gl - gr, s)); m = smooth((gl + gr) / 2, .8)
    return m + d * (shift - sep / 2), m + d * (shift + sep / 2), d

@clip("Work", True, "CMU 79_04 (digging), hands moved apart on one shaft, blade brought down to the ground")
def _():
    c = calibrate(take("79_04", .9, 6.4)); c.plant(); c = c.loop(2.0, 3.4, .35); c.coat(3); gr, gl, u = spread(c, .82, shift=.03)
    tip = gr + u * 1.38; k = step(1.15, .45, tip[:, 1]); k = smooth(k, 1.5, "wrap"); tip[:, 1] -= .17 * k; u = unit(tip - gr); c.torso(x=12 * k); c.gaze(x=-5 * k); c.hip[:, 1] -= .05 * k; gr[:, 1] -= .07 * k; c.shaft(gr, gr + u * .82, (.85, -.25, -.45))
    c.plant(tall=False); return c.close().spin(-38).centre("feet").hands("grip", life=0.)

@clip("Hammer", True, "CMU 62_08 (hammering a nail) for the body, the swing keyed")
def _():
    n = 49; b = calibrate(take("62_08", 2.6, 4.2)); c = hold_pose(b.stance((.14, .10), (-.13, -.02), (16, 16)), 20, (n - 1) / FPS); c = life(c, .7); t = c.t; c.gaze(x=-6); u = (t / .8) % 1.0
    # one blow each .8 s: lift slowly, drop fast, small rebound
    up = curve([(0, 0.), (.07, .10), (.13, .04), (.22, .12), (.46, .9), (.56, 1.), (.62, .97), (.72, .35), (.8, 0.)], 25); up = np.r_[up, up[1:] * np.r_[np.linspace(1, .9, 12), np.full(12, .9)]]
    c.torso(x=-5 * up, y=-7 * up); hit = np.array([-.04, 1.02, .47]); P = np.stack([hit[0] - .20 * up, hit[1] + .33 * up, hit[2] - .19 * up], 1) + [-.05, -.02, -.15]
    a = up * 92 - 38; H = rotv(LAT, -a) @ aim((.18, -.42, .89), (-.95, .05, .2)); c.arm("R", P, (-.75, -.5, -.45), H)
    L = aim((-.62, -.30, .72), (.35, .72, .6)); c.arm("L", np.tile([.13, 1.02, .40], (c.T, 1)), (.8, -.4, -.4), L); c.hands("fist", "R", life=.0); c.hands("pinch", "L", life=.05)
    c.plant((.14, .10), (-.13, -.02), (16, 16)); return c.close()

@clip("Saw", True, "CMU 62_03 (hand saw)")
def _(): c = calibrate(take("62_03", 4.4, 9.4)).plant(tall=False).gaze(x=-6); c = c.loop(1.6, 3.2, .3); c.coat(3).centre("feet").hands("grip", "R", life=.02); return c.hands("flat", "L")

@clip("Sweep", True, "CMU 79_55 (sweeping), broom kept on the floor")
def _():
    c = calibrate(take("79_55", 1.6, 4.5)); c.plant(); c = c.loop(1.6, 2.6, .35); c.coat(3); gr, gl, d = spread(c, .5); gr = gr + [-.02, -.07, .04]; a = np.unwrap(np.arctan2(d[:, 0], d[:, 2])); a = smooth(a.mean() + (a - a.mean()) * .8, 1.5, "wrap"); h = gr[:, 1] - .02
    z = np.sqrt(np.maximum(1.42 ** 2 - h ** 2, .3)); u = unit(np.stack([np.sin(a) * z, -h, np.cos(a) * z], 1)); c.torso(x=5); c.shaft(gr, gr + u * .52, (.8, -.35, -.4), mul(c.G[:, I["chest"]], np.array([-.55, -.80, -.15])), thumb_r=-1); c = c.soften(1.); c.plant(tall=False); return c.close().spin(-32).centre("feet").hands("grip", life=0.)



# -- talk
def talk(trial, a, b, lo, hi, over=.7, face="track", head=0., coat=6, seed=1, keys=None, damp=0., **kw):
    c = calibrate(take(trial, a, b, face=face)).stance(**kw).gaze(x=head)
    if damp:
        s = calibrate(take("77_02", .2, 7.7)).stance(**kw).gaze(x=-13); q = np.abs((np.arange(c.T) + s.T) % (2 * s.T - 2) - (s.T - 1)); c = c.blend(s.warp(q), damp)
    c = c.loop(lo, hi, over); info = c.info; c.coat(coat); return named(c.hands(keys or "open", seed=seed, life=.5), info=info)

@clip("Talk", True, "CMU 19_08 (conversation, explaining with the hands), eased by a third")
def _(): return talk("19_08", .6, 8.0, 5.5, 7, damp=.30, seed=4)

@clip("Talk_2", True, "CMU 19_08 (conversation, explaining with the hands), the big gestures")
def _(): return talk("19_08", 5.5, 17, 8, 11, seed=5, L=(.14, .06), R=(-.12, -.03))

@clip("Talk_3", True, "CMU 19_10 (quarrel, angry hand gestures)")
def _(): return talk("19_10", .4, 8.4, 5, 7.4, .6, seed=6, L=(.16, .05), R=(-.15, -.03))


# -- eat, drink, sit
@clip("Eat", True, "CMU 80_33 (eating soup)")
def _():
    c = calibrate(take("80_33", 2, 14)).stance().gaze(x=2); c = c.loop(5.5, 8.5, .6); c.coat(5); H = turn(c, "chest", aim((-.80, .02, .60), (.05, -1, .02))); c.arm("L", on(c, "chest", (.135, 1.205, .235)), (.75, -.65, -.1), H); c.hands("cup", "L", life=.05); return c.hands("pinch", "R", life=.1)

@clip("Drink", True, "CMU 13_09 (drinking soda)")
def _():
    c = calibrate(take("13_09", 0, 9)).stance(L=(.13, .04), R=(-.12, -.01)); c = c.loop(5, 8, .7); c.coat(7); c.hands("cup", "R", life=.03); return c.hands("relaxed", "L")

def sitting(): c = calibrate(take("14_31", 3.3, 6.0)); c.torso(x=-3); c.gaze(x=-5); return hold_pose(c, 40, 7.0)

@clip("Sit", True, "CMU 14_31 (sitting on a stepstool) held, small movements of 77_02 added")
def _():
    c = life(sitting().seat(), 1.); c.hip += np.array([.006, 0, .004]) * np.stack([noise(c.T, 3, 5), c.t * 0, noise(c.T, 4, 5)], 1); c.seat(sway=1.); c.gaze(x=3 * noise(c.T, 5, 3.5), y=7 * noise(c.T, 6, 4.5)); c.breathe(3.5, 1.3)
    for s, sg in (("L", 1), ("R", -1)):
        k = on(c, f"shin_{s}", J0[I[f"shin_{s}"]]) + [-.015 * sg, .068, -.11]; c.arm(s, k - mul(aim((-.22 * sg, -.05, .97), (0, 1, .05)), PALM), None, aim((-.22 * sg, -.12, .97), (.08 * sg, 1, .1)))
    return c.hands("soft", life=.1)

@clip("SitTalk", True, "CMU 19_08 from the waist up on the seat of 14_31")
def _():
    t = talk("19_08", .6, 8.0, 5.5, 7, damp=.38, seed=9, coat=6); s = sitting().fit((t.T - 1) / FPS).seat(); up = [n for n in NAMES if n not in SKIP and n != "hips" and not n.startswith(("thigh", "shin", "foot", "toe"))]
    c = s.blend(t, 1., up); c.torso(x=5); c.seat(); return named(c, info=t.info)


# -- lying, waking
LIE = -.90                                           # the hips lie behind the origin, the feet reach it, as in the old clip
def lying(sec):
    T = int(round(sec * FPS)) + 1; X = rotv(LAT, -90.); c = Clip(np.tile(X @ R0, (T, 1, 1, 1)), np.tile([0, .115, LIE], (T, 1))); c.G[:, 0] = np.eye(3); c.torso(x=2)
    for s, sg in (("L", 1), ("R", -1)):
        out = 34 if s == "L" else 26; F = rotv(FWD, -out * sg) @ rotv(LAT, -62.) @ flat(s); c.leg(s, np.array([(.115 if s == "L" else .10) * sg, .070, LIE + .855]), F, np.array([.30 * sg, 1, 0])); c.G[:, I[f"toe_{s}"]] = c.G[:, I[f"foot_{s}"]] @ LOC0[I[f"toe_{s}"]]
    return c

@clip("Sleep", True, "keyed: on the back, one hand on the belly, breathing")
def _():
    c = lying(8.); b = np.sin(2 * np.pi * c.t / 4.); br = b - .3 * np.sin(4 * np.pi * c.t / 4.); c.bend("chest", -.8 * br); c.bend("neck", 5 + .4 * br); c.gaze(x=3, y=curve([(0, 14), (3, 15.5), (5.5, 13), (8, 14)], c.T), z=2)
    c.arm("L", on(c, "spine", (.075, 1.09, .165)) + np.stack([b * 0, .006 * br, b * 0], 1), (.8, -.55, .1), aim((-.93, .02, -.12), (.10, 1, .15)))
    c.arm("R", np.tile([-.33, .055, LIE + .10], (c.T, 1)), (-.5, -.25, -.75), aim((-.12, -.03, 1), (-.95, .3, 0))); return c.hands("soft", seed=3, life=.04)

@clip("WakeUp", False, "keyed on the lying pose: jolts awake, sits up on both hands, stares about")
def _():
    c = lying(3.2); T, t = c.T, c.t; up = curve([(0, 0), (.22, 0), (.34, .06), (.45, .03), (.62, .16), (1.05, .93), (1.22, 1.04), (1.5, .98), (3.2, 1.0)], T); jolt = np.exp(-((t - .30) / .07) ** 2)
    # the pelvis rolls up on the seat bones, the spine follows with a lag
    pel = up * 62; c.rot("hips", rotv(LAT, pel)); c.hip += np.stack([up * 0, -.004 * up, .035 * up], 1); lag = curve([(0, 0), (.3, .3), (.62, 1), (.95, .8), (1.3, .15), (3.2, 0)], T)
    c.bend("spine", 13 * up + 10 * lag); c.bend("chest", 9 * up + 9 * lag - 4 * jolt); c.gaze(x=5 + 12 * lag - 16 * up + 6 * jolt, y=curve([(0, 14), (.3, 8), (.7, 0), (1.3, 0), (1.62, 34), (1.95, 36), (2.35, -30), (2.75, -33), (3.2, -6)], T))
    c.breathe(1.05, 2.6, .1); c.bend("chest", 0, curve([(0, 0), (1.3, 0), (1.7, 9), (2.0, 9), (2.45, -8), (2.8, -8), (3.2, 0)], T))
    kn = curve([(0, 0), (.5, 0), (1.05, 1), (3.2, 1)], T)
    for s, sg, k in (("L", 1, .62), ("R", -1, 1.)):
        out = 34 if s == "L" else 26; q = kn * k; F = mix(np.tile(rotv(FWD, -out * sg) @ rotv(LAT, -62.) @ flat(s), (T, 1, 1)), np.tile(yaw(10 * sg) @ rotv(LAT, -12.) @ flat(s), (T, 1, 1)), step(.2, .95, q))
        z = LIE + .855 - .36 * q; y = .070 + .006 * q; c.leg(s, np.stack([np.full(T, .11 * sg), y, z], 1), F, np.array([.30 * sg, 1, 0])); c.G[:, I[f"toe_{s}"]] = c.G[:, I[f"foot_{s}"]] @ LOC0[I[f"toe_{s}"]]
    # arms: belly and side -> props behind the hips
    w = curve([(0, 0), (.40, 0), (.90, 1), (3.2, 1)], T); arms = [f"{b}_{x}" for b in ("shoulder", "upper_arm", "forearm", "hand") for x in "LR"]; d = c.copy()
    c.arm("L", on(c, "spine", (.075, 1.09, .165)), (.8, -.55, .1), turn(c, "spine", rotv(LAT, 90.) @ aim((-.93, .02, -.12), (.10, 1, .15)))); c.arm("R", on(c, "hips", (-.33, .84, -.05)), (-.5, -.25, -.75), turn(c, "hips", rotv(LAT, 90.) @ aim((-.12, -.03, 1), (-.95, .3, 0))))
    d.arm("L", np.array([.29, .042, LIE - .19]), (.75, .1, -.65), aim((.80, -.02, -.58), (0, 1, 0))); d.arm("R", np.array([-.31, .042, LIE - .16]), (-.75, .1, -.65), aim((-.78, -.02, -.62), (0, 1, 0))); c = c.blend(d, w, arms); b = np.sin(np.pi * np.clip(w, 0, 1))[:, None]
    for s, sg in (("L", 1), ("R", -1)): q = c.P()[:, I[f"hand_{s}"]] + b * [.13 * sg, .04, .02]; q[:, 1] = np.maximum(q[:, 1], .042 + .09 * b[:, 0]); c.arm(s, q, None, None)
    c = c.soften(2.); return c.hands([(0, "soft"), (.3, "splay"), (.5, "open"), (.9, "flat"), (3.2, "flat")], life=.03)

@clip("StandUp", False, "CMU 14_31 (standing up from a stepstool), start seated as in Sit, end as in Idle")
def _():
    c = calibrate(take("14_31", 6.5, 7.75, speed=.9, face="start")); s = sitting().seat(); i = still(3.0, .4); T = c.T; u = step(.30, .84, np.linspace(0, 1, T)); P = c.P()
    y = c.hip[:, 1]; h = (y - y[:4].mean()) / (y[-1] - y[:4].mean()); z = c.hip[:, 2] - c.hip[0, 2]; z = z / z[-6:].mean() * .455; z = np.minimum(z, .47)
    c.hip = np.stack([c.hip[:, 0] - c.hip[:, 0].mean(), .545 + (HIP_Y - .012 - .545) * np.clip(h, 0, 1.0), np.maximum(z, -.02)], 1); e = i.copy(); e.hip = e.hip + [0, 0, .455]
    c = c.blend(s.cut(0, T), 1 - step(0, .28, np.linspace(0, 1, T))); c = c.blend(e.cut(0, T), step(.72, 1., np.linspace(0, 1, T))); return c.plant((.12, .46), (-.12, .43), (12, 12), False).hands([(0, "soft"), (1.2, "relaxed")])


# -- on the ground
@clip("Kneel", True, "keyed: one knee down, head bowed; small movements of 77_02 added")
def _():
    c = quiet(); c.hip = np.tile([.0, .497, .0], (c.T, 1)); c.torso(x=11); c.gaze(x=24); c.breathe(3.3, 1.2)
    c.leg("R", np.array([-.115, .145, -.40]), rotv(LAT, 66.) @ flat("R"), np.array([-.10, -.75, .75])); c.G[:, I["toe_R"]] = rotv(LAT, 5.) @ flat("R") @ LOC0[I["toe_R"]]
    c.leg("L", np.array([.135, ANK_Y, .335]), yaw(8.) @ flat("L"), np.array([.12, .5, 1])); c.G[:, I["toe_L"]] = c.G[:, I["foot_L"]] @ LOC0[I["toe_L"]]
    k = on(c, "shin_L", J0[I["shin_L"]]); H = aim((-.80, -.25, .50), (.10, .93, .35)); c.arm("L", k + [.055, .115, .0] - mul(H, np.array([0, .05, 0])), (.8, -.2, -.5), H)
    H = aim((.50, -.15, .85), (-.55, .75, .35)); c.arm("R", on(c, "hips", (-.155, .95, .20)) + [0, .05, .06], (-.85, -.1, -.5), aim((.25, -.35, .9), (-.35, .9, .2))); c.hands("fist", "R", life=.02); return c.hands("soft", "L", life=.05)

@clip("Cower", True, "keyed on 77_02: crouched, arms over the head, trembling")
def _():
    c = quiet(4, 5.2); T, t = c.T, c.t; f0 = (T - 1) / FPS; sh = sum(np.sin(2 * np.pi * f * t + p) * a for f, p, a in ((round(6.5 * f0) / f0, 0, .5), (round(8.2 * f0) / f0, 1.3, .4), (round(5.2 * f0) / f0, 2.2, .3))) * (.65 + .35 * noise(T, 5, 1.6)); peek = curve([(0, 0), (1.6, 0), (2.0, 1), (2.45, 1), (2.75, 0), (f0, 0)], T)
    c.hip = c.hip * 0 + np.stack([.012 * noise(T, 2, 2.), .60 + .012 * noise(T, 3, 1.6) + .03 * peek, -.06 + 0 * t], 1); c.torso(x=36 - 4 * peek + .7 * sh, y=6 * noise(T, 4, 2) + .5 * sh); c.gaze(x=16 - 20 * peek + .8 * sh, y=10 * peek)
    for s, sg in (("L", 1), ("R", -1)):
        H = turn(c, "head", aim((-.55 * sg, .62, -.52), (.15 * sg, .72, .70))); c.arm(s, on(c, "head", (.085 * sg, 1.70, .175)) + np.stack([.003 * sh * sg, .022 * peek, .03 * peek], 1), (.55 * sg, -.75, .35), H)
    c.plant((.13, .07), (-.12, -.05), (14, 14), False); return c.hands("soft", life=.1)

@clip("PushUp", True, "keyed")
def _():
    T = 49; t = np.arange(T) / FPS; dn = curve([(0, 0), (.12, .02), (.72, 1.), (.82, .98), (1.3, .06), (1.45, -.02), (1.6, 0)], T); c = Clip(np.tile(R0, (T, 1, 1, 1)), np.zeros((T, 3))); a = 18.2 - 12.6 * dn; d = np.stack([0 * a, np.sin(np.radians(a)), np.cos(np.radians(a))], 1)
    b, f = {}, {}
    for s, sg in (("L", 1), ("R", -1)): b[s] = np.tile([.085 * sg, BALL_Y, -.86], (T, 1)); f[s] = np.tile(rotv(LAT, 66.) @ flat(s), (T, 1, 1))
    an = (b["L"] - mul(f["L"], OFF[I["toe_L"]]) + b["R"] - mul(f["R"], OFF[I["toe_R"]])) / 2; c.hip = an + d * .862; c.rot("hips", rotv(LAT, 90 - a)); c.torso(x=-3 + 2 * dn); c.gaze(x=-24 + 5 * dn)
    c.feet(b, f, knees=0.); z = np.median(c.P()[:, I["upper_arm_L"], 2]) + .02
    for s, sg in (("L", 1), ("R", -1)): c.arm(s, np.tile([.255 * sg, .040, z], (T, 1)), (.72 * sg, .15, -.7), aim((-.10 * sg, .0, 1), (0, 1, 0)))
    return c.hands("flat", life=0.)

def reps(sec, down, hold=.0, base="137_41"):
    """How deep one repetition is, frame by frame: eased down, held, pushed up faster than it went down."""
    T = int(round(sec * FPS)) + 1; return curve([(0, 0), (.25, .0), (down, 1.), (down + .10 + hold, 1.), (down + .62 + hold, .10), (down + .80 + hold, -.015), (sec - .3, 0), (sec, 0)], T)

@clip("Squat", True, "keyed on 77_02: a loaded bar across the shoulders, down till the thighs are level and up again")
def _():
    sec = 3.6; d = reps(sec, 1.35, .10); c = still(sec, L=(.24, .03), R=(-.24, .03), toe=(30, 30), sway=.15); c.hip = np.repeat(c.hip.mean(0)[None], c.T, 0); T = c.T
    c.hip = c.hip - np.stack([0 * d, .375 * d, .165 * d], 1); c.rot("hips", rotv(LAT, 27. * d)); c.torso(x=5 + 5 * d); c.gaze(x=-24 * d - 2)
    c = footwork(c, [(0, .245, .035, 0, 32, 0)], [(0, -.245, .035, 0, 32, 0)], knees=.85); c.breathe(sec, 2.)
    for s, sg in (("L", 1), ("R", -1)):
        H = turn(c, "chest", aim((.10 * sg, .80, -.42), (0, -.42, -.90))); p = on(c, "chest", (.335 * sg, 1.470, -.055)); c.arm(s, p - mul(H, PALM), (.55 * sg, -.80, -.25), H)
    return c.hands("fist", life=.02)

@clip("Swing", True, "keyed on 77_02: a heavy thing swung with both hands from between the knees to the eyes")
def _():
    sec = 1.7; T = int(round(sec * FPS)) + 1; t = np.linspace(0, 1, T); w = .5 - .5 * np.cos(2 * np.pi * t); w = w ** .85; d = 1 - w                     # w: 0 between the knees, 1 up in front
    c = still(sec, L=(.24, .02), R=(-.24, .02), toe=(24, 24), sway=.1); c.hip = np.repeat(c.hip.mean(0)[None], c.T, 0) - np.stack([0 * d, .13 * d, .155 * d - .015], 1); c.rot("hips", rotv(LAT, 50. * d - 3)); c.torso(x=6 * d - 3); c.gaze(x=-30 * d - 2)
    c = footwork(c, [(0, .235, .03, 0, 24, 0)], [(0, -.235, .03, 0, 24, 0)], knees=.6); mid = (on(c, "chest", (.17, 1.40, .02)) + on(c, "chest", (-.17, 1.40, .02))) / 2
    a = np.radians(-14 + 92 * w); r = .60 + .03 * w; u = np.stack([0 * a, -np.cos(a), np.sin(a)], 1)
    for s, sg in (("L", 1), ("R", -1)):
        q = np.cross(LAT, u); H = aim(u + np.array([-.16 * sg, 0, 0]), np.stack([.25 * sg * np.ones(T), q[:, 1], q[:, 2]], 1) * [1, 1, 1]); c.arm(s, mid + u * (r - .085)[:, None] + np.array([.055 * sg, 0, 0]), (.7 * sg, -.35, -.35), H)
    return c.hands("fist", life=.02)

@clip("Curl", True, "keyed on 77_02: a bar lifted from the thighs to the chest, elbows still")
def _():
    sec = 2.8; d = 1 - reps(sec, 1.05, .05); d = (d - d.min()) / np.ptp(d); c = still(sec, L=(.19, .04), R=(-.19, .01), toe=(20, 20), sway=.15); c.torso(x=-2 - 4 * np.sin(np.pi * d)); c.gaze(x=8 - 8 * d); c.breathe(sec, 1.5)
    for s, sg in (("L", 1), ("R", -1)):
        el = on(c, "chest", (.255 * sg, 1.10, .015)); a = np.radians(12 + 118 * d); u = np.stack([0 * a, -np.cos(a), np.sin(a)], 1); b = np.stack([0 * a, -np.sin(a), -np.cos(a)], 1); H = aim(u, b); c.arm(s, el + u * .245, (.35 * sg, -.6, -.75), H)
    return c.hands("fist", life=.02)

@clip("Guard", True, "CMU 77_02, chin up, both hands stacked on a pommel keyed")
def _():
    c = calibrate(take("77_02", .1, 7.7)).stance(L=(.15, .02), R=(-.15, .02), toe=(16, 16), sway=.45).gaze(x=-15); c = c.loop(6, 7.4, .8); c.bend("chest", -4); c.gaze(x=2); c.breathe(3.2, 1.2); p = np.array([0, 1.035, .285]) + smooth(c.hip - c.hip.mean(0), 4) * .2
    H = aim((-.62, -.30, .72), (.10, .92, .38)); c.arm("L", p - mul(H, PALM), (.85, -.35, -.4), H); H = aim((.60, -.30, .74), (-.10, .92, .38)); c.arm("R", p + [0, .032, .0] - mul(H, PALM), (-.85, -.35, -.4), H); return c.hands("cup", life=.03)

@clip("Cheer", True, "CMU 79_69 (very happy)")
def _(): c = calibrate(take("79_69", .8, 6.2, face="track")).stance(L=(.15, .03), R=(-.14, 0)).gaze(x=5); c = c.loop(2.8, 4.9, .5); return named(c.coat(4).hands("open", life=.5), info=c.info)

@clip("Dance", True, "CMU 141_12 (dance, the twist)")
def _(): c = calibrate(take("141_12", .75, 3.4, face="track")); c.stance(L=(.16, .03), R=(-.15, .0), tall=False, sway=1.3, lim=.10); c = c.loop(1.0, 2.0, .3); return named(c.coat(4).hands("soft", life=.4), info=c.info)


# -- one-shots
@clip("Wave", False, "CMU 113_27 (wave), hand raised")
def _():
    c = calibrate(take("113_27", .35, 2.55, face="mean")).stance().gaze(x=-2); T, t = c.T, c.t; c.coat(9); b = still((T - 1) / FPS, .5); c = c.blend(b, 1 - step(0, .3, t)); c = c.blend(b, step(1.7, 2.2, t)); w = curve([(0, 0), (.12, 0), (.5, 1), (1.45, 1), (2.0, 0), (2.2, 0)], T); s = np.sin(2 * np.pi * 2.3 * (t - .45)) * step(.40, .55, t) * (1 - step(1.35, 1.55, t))
    p = on(c, "chest", (-.40, 1.50, .24)) + np.stack([-.045 * s, -.006 * s * s, 0 * s], 1); H = rotv(FWD, 17 * s) @ aim((-.05, 1, .12), (.12, .08, -1)); c.arm("R", p, (-.45, -.85, -.1), H, w); c.torso(z=-2 * w); c.gaze(z=-4 * w, x=-3 * w); return c.hands([(0, "relaxed"), (.45, "open"), (1.5, "open"), (2.1, "relaxed")], "R").hands("relaxed", "L")

@clip("Bow", False, "CMU 113_02 (bow), right hand brought to the heart")
def _():
    c = calibrate(take("113_02", .15, 3.15, face="start")).stance(L=(.10, .05), R=(-.10, -.04), toe=(16, 16), sway=.4, ahead=.01); T = c.T; c.coat(7); b = still((T - 1) / FPS, .5, L=(.10, .05), R=(-.10, -.04), toe=(16, 16)); u = np.arange(T) / FPS; c = c.blend(b, 1 - step(0, .35, u)); c = c.blend(b, step(2.45, 3.0, u)); w = curve([(0, 0), (.10, 0), (.62, 1), (2.15, 1), (2.8, 0), (3., 0)], T); c.torso(x=-30 * w); c.gaze(x=-4 * w); c.hip[:, 2] -= .05 * w; c.plant((.10, .05), (-.10, -.04), (16, 16)); H = turn(c, "chest", aim((.80, .28, .30), (-.25, -.1, .95)))
    c.arm("R", on(c, "chest", (.045, 1.30, .185)) - mul(H, PALM), (-.85, -.45, .1), H, w); q = c.P()[:, I["hand_L"]]; c.arm("L", q + mul(c.G[:, I["hips"]], np.array([.05, .03, -.075])) * w[:, None], None, None); return c.hands([(0, "relaxed"), (.6, "flat"), (2.2, "flat"), (3, "relaxed")], "R").hands([(0, "relaxed"), (.8, "open"), (2.2, "open"), (3, "relaxed")], "L")

@clip("Nod", False, "CMU 77_02, nod keyed")
def _():
    c = still(1.3, 2.); k = curve([(0, 0), (.10, -4), (.32, 19), (.54, 1), (.74, 12), (.98, -1), (1.3, 0)], c.T); c.gaze(x=k); c.torso(x=np.r_[np.zeros(1), k[:-1]] * .12); return c

@clip("ShakeHead", False, "CMU 77_02, shake keyed")
def _():
    c = still(1.7, 2.6); k = curve([(0, 0), (.18, 17), (.46, -20), (.74, 17), (1.02, -13), (1.28, 5), (1.7, 0)], c.T); c.gaze(y=k, x=3 * step(0, .3, c.t) * (1 - step(1.2, 1.7, c.t)), z=-k * .12); c.torso(y=-np.r_[np.zeros(2), k[:-2]] * .10); return c

@clip("Laugh", False, "CMU 79_70 (laughing)")
def _():
    c = calibrate(take("79_70", .75, 3.95, face="mean")).stance(L=(.14, .04), R=(-.14, .0), sway=1.2); c.coat(5); s = still((c.T - 1) / FPS, .5, L=(.14, .04), R=(-.14, .0)); u = c.t; c = c.blend(s, 1 - step(0, .25, u)); c = c.blend(s, step(2.55, 3.2, u))
    c.plant((.14, .04), (-.14, 0)); return c.hands([(0, "relaxed"), (.3, "open"), (2.5, "open"), (3.2, "relaxed")], life=.4)

@clip("Shock", False, "keyed on 77_02: recoils a step, hands up")
def _():
    c = still(2.0, .6); T, t = c.T, c.t; r = curve([(0, 0), (.05, -.06), (.22, 1.08), (.36, .94), (.8, .82), (1.5, .62), (2.0, .5)], T); sh = np.sin(2 * np.pi * 7 * t) * np.exp(-((t - .55) / .35) ** 2)
    c.hip += np.stack([0 * t, -.055 * curve([(0, 0), (.16, 1.2), (.4, .8), (2, .45)], T), -.115 * step(.03, .30, t)], 1); c.torso(x=-13 * r + .5 * sh, y=-6 * r); c.gaze(x=curve([(0, 0), (.16, -13), (.42, 4), (.9, 7), (2.0, 4)], T) + .5 * sh, y=5 * r)
    w = curve([(0, 0), (.04, 0), (.24, 1), (1.35, 1), (2.0, .72)], T)
    for s, sg, dy in (("L", 1, .0), ("R", -1, .035)):
        p = on(c, "chest", (.245 * sg, 1.345 + dy, .345)) + np.stack([sg * .03 * (r - .8), .05 * (r - .8), .02 * sh * .3], 1); H = turn(c, "chest", aim((.16 * sg, .93, .22), (.18 * sg, .22, -.95))); c.arm(s, p, (.75 * sg, -.62, -.2), H, w)
    footwork(c, [(0, .115, .035, 0, 12, 0)], [(0, -.11, 0, 0, 12, 0), (.05, -.11, 0, 0, 12, 8), (.17, -.125, -.12, .05, 14, 22), (.31, -.14, -.235, 0, 18, 9), (.42, -.14, -.235, 0, 18, 0), (2.0, -.14, -.235, 0, 18, 0)])
    return c.hands([(0, "relaxed"), (.22, "splay"), (1.1, "splay"), (2., "open")], life=.1)

@clip("Facepalm", False, "keyed on 77_02")
def _():
    c = still(2.6, 1.); T, t = c.T, c.t; w = curve([(0, 0), (.12, 0), (.55, 1), (1.9, 1), (2.45, 0), (2.6, 0)], T); k = curve([(0, 0), (.35, .2), (.72, 1), (1.9, 1), (2.5, .1), (2.6, 0)], T); c.torso(x=7 * k); c.gaze(x=21 * k, y=(curve([(0, 0), (.9, 0), (1.15, 7), (1.45, -7), (1.75, 4), (1.95, 0), (2.6, 0)], T)))
    H = turn(c, "head", aim((.36, .88, -.20), (-.28, .28, .93))); c.arm("R", on(c, "head", (.004, 1.655, .180)) - mul(H, np.array([.004, .118, -.030])), (-.62, -.72, .30), H, w); return c.hands([(0, "relaxed"), (.55, "open"), (.8, "soft"), (1.9, "soft"), (2.5, "relaxed")], "R", life=.05).hands("relaxed", "L")

@clip("Point", False, "keyed on 77_02")
def _():
    c = still(1.9, 1.6); T, t = c.T, c.t; w = curve([(0, 0), (.10, 0), (.40, 1), (1.35, 1), (1.85, 0), (1.9, 0)], T); o = curve([(0, 0), (.3, .6), (.42, 1.06), (.52, .98), (1.9, .98)], T); c.torso(y=13 * w, x=3 * w); c.gaze(y=-11 * w, x=2 * w)
    c.arm("R", on(c, "chest", (-.15, 1.38, .02)) * [1, 1, 0] + np.stack([0 * t, 0 * t, .30 + .30 * o], 1), (-.75, -.65, -.1), aim((.05, .01, 1), (-.55, .82, 0)), w); c.move(z=.02 * w); c.plant((.115, .035), (-.11, 0), (12, 12), False); return c.hands([(0, "relaxed"), (.36, "point"), (1.4, "point"), (1.9, "relaxed")], "R", life=.02).hands("relaxed", "L")

@clip("Shrug", False, "keyed on 77_02")
def _():
    c = still(1.7, 3.); T, t = c.T, c.t; w = curve([(0, 0), (.08, 0), (.42, 1), (.95, 1), (1.5, 0), (1.7, 0)], T); up = curve([(0, 0), (.14, 0), (.44, 1.05), (.56, 1), (.92, .95), (1.35, 0), (1.7, 0)], T); c.gaze(z=9 * w, x=-3 * w); c.torso(x=-3 * w)
    for s, sg in (("L", 1), ("R", -1)):
        H = turn(c, "chest", aim((.62 * sg, .10, .78), (.10 * sg, -.97, .12))); c.arm(s, on(c, "chest", (.375 * sg, 1.12, .225)), (.35 * sg, -.9, -.45), H, w); c.G[:, I[f"shoulder_{s}"]] = rotv(FWD, 17 * sg * up) @ c.G[:, I[f"shoulder_{s}"]]
    return c.hands([(0, "relaxed"), (.4, "open"), (1.0, "open"), (1.6, "relaxed")])

@clip("Think", False, "keyed on 77_02: hand on chin, the other arm under the elbow")
def _():
    c = still(4.0, .8); T, t = c.T, c.t; w = curve([(0, 0), (.1, 0), (.75, 1), (3.35, 1), (3.95, 0), (4, 0)], T); c.torso(x=3 * w); tap = 2.2 * np.sin(2 * np.pi * 1.5 * t) * step(1.3, 1.5, t) * (1 - step(2.6, 2.9, t)); c.gaze(x=6 * w, y=curve([(0, 0), (.9, 5), (2., -8), (3., -5), (4., 0)], T), z=curve([(0, 0), (.9, 4), (2.2, 6), (4., 0)], T))
    H = aim((.95, .02, .22), (.05, .55, .84)); c.arm("L", on(c, "chest", (-.03, 1.165, .235)) - mul(np.broadcast_to(H, (T, 3, 3)), np.array([0, .03, -.03])) * [0, 1, 1], (.75, -.65, .05), aim((-.97, .0, .10), (.05, -.55, .85)), w)
    H = turn(c, "head", aim((.30, .86, -.12), (-.62, .05, .78))); H = H @ rotv(LAT, tap); c.arm("R", on(c, "head", (-.012, 1.528, .160)) - mul(H, np.array([.022, .112, -.036])), (-.35, -.92, .18), H, w); return c.hands([(0, "relaxed"), (.7, "point"), (3.4, "point"), (4, "relaxed")], "R", life=.02).hands([(0, "relaxed"), (.7, "soft"), (3.4, "soft"), (4, "relaxed")], "L")

@clip("Clap", False, "keyed on 77_02")
def _():
    c = still(2.4, 2.2); T, t = c.T, c.t; w = curve([(0, 0), (.05, 0), (.36, 1), (1.95, 1), (2.35, 0), (2.4, 0)], T); f = 3.4; ph = (t - .40) * f; op = np.where(ph > 0, np.abs(np.sin(np.pi * ph)) ** .8, 1.); op = op * step(-.2, 0, ph) * .8 + .2 * (ph < 0); c.torso(x=2 * w + .8 * op * w); c.gaze(x=3 * op * w - 2 * w)
    m = on(c, "chest", (0, 1.30, .36))
    for s, sg in (("L", 1), ("R", -1)):
        H = aim((-.12 * sg, .55 if s == "L" else .72, .80), (.98 * sg, .05, .12)); H = rotv(UP, sg * 13 * op) @ H; c.arm(s, m + np.stack([sg * (.0 + .105 * op), .012 * op * (1 if s == "R" else -.3), 0 * t], 1) - mul(H, PALM + [0, 0, -.004]), (.75 * sg, -.6, -.2), H, w)
    return c.hands([(0, "relaxed"), (.35, "flat"), (2.0, "flat"), (2.4, "relaxed")], life=.05)

@clip("PickUp", False, "CMU 137_27 (normal pick up)")
def _():
    c = calibrate(take("137_27", 5.2, 7.05, face="start")); T = c.T; c.stance(L=(.12, .06), R=(-.13, -.05), tall=False, ahead=-.02, lim=.14); s = still((T - 1) / FPS, .5, L=(.12, .06), R=(-.13, -.05)); u = np.linspace(0, 1, T); c.coat(4)
    c = c.blend(s, 1 - step(0, .2, u)); c = c.blend(s, step(.80, 1, u)); c.plant((.12, .06), (-.13, -.05), (12, 12), False); q = c.P()[:, I["hand_R"]]; q[:, 1] = np.maximum(q[:, 1], .185 - .06 * step(1.0, 1.2, c.t)); c.arm("R", q, None, None); return c.hands([(0, "relaxed"), (.7, "open"), (1.0, "pinch"), (1.85, "pinch")], "R").hands("relaxed", "L")

@clip("Give", False, "keyed on 77_02")
def _():
    c = still(2.2, 2.8); T, t = c.T, c.t; w = curve([(0, 0), (.1, 0), (.62, 1), (1.45, 1), (2.05, 0), (2.2, 0)], T); c.torso(x=7 * w, y=9 * w); c.gaze(y=-7 * w, x=curve([(0, 0), (.4, 7), (.8, 0), (2.2, 0)], T)); c.move(z=.03 * w); H = aim((.10, .12, 1), (-.28, -.95, .1)); c.arm("R", on(c, "hips", (-.12, 1.20, .50)), (-.55, -.8, -.2), H, w); c.plant((.115, .035), (-.11, 0), (12, 12), False)
    return c.hands([(0, "relaxed"), (.6, "cup"), (1.05, "cup"), (1.25, "open"), (2.2, "relaxed")], "R").hands("relaxed", "L")

@clip("LookHands", False, "keyed on 77_02: stares at both hands, turns them over, flexes the fingers")
def _():
    c = still(4.2, .3); T, t = c.T, c.t; c.breathe(1.5, 1.8); w = {"R": curve([(0, 0), (.15, 0), (.85, 1), (3.65, 1), (4.2, .55)], T), "L": curve([(0, 0), (.32, 0), (1.05, 1), (3.65, 1), (4.2, .55)], T)}
    th = {"R": curve([(0, 0), (1.55, 0), (2.10, 1), (2.85, 1), (3.35, .15), (4.2, .1)], T), "L": curve([(0, 0), (1.70, 0), (2.28, 1), (2.95, 1), (3.45, .15), (4.2, .1)], T)}
    c.torso(x=4 * w["R"]); c.gaze(x=24 * curve([(0, 0), (.2, .1), (.8, 1), (4.2, .85)], T), y=curve([(0, 0), (.7, -8), (1.2, 7), (1.6, -6), (2.2, -5), (2.6, 7), (3.2, 0), (3.45, -5), (3.7, 5), (4.2, 0)], T))
    for s, sg in (("L", 1), ("R", -1)):
        H = turn(c, "chest", aim((-.26 * sg, .60, .75), (.18 * sg, -.76, .60))) @ rotv(UP, sg * 168 * th[s]); p = on(c, "chest", ((.150 if s == "L" else .140) * sg, 1.225, .335)) + np.stack([.006 * noise(T, 4 + sg, 1.2, False), .008 * noise(T, 8 + sg, 1.4, False) + .02 * np.sin(np.pi * th[s]), 0 * t], 1); c.arm(s, p, (.62 * sg, -.78, -.15), H, w[s])
    return c.hands([(0, "relaxed"), (.8, "open"), (1.15, "open"), (1.4, "fist"), (1.65, "splay"), (2.5, "open"), (2.75, "soft"), (3.4, "open"), (4.2, "soft")], "R", life=.1).hands([(0, "relaxed"), (1.0, "open"), (1.9, "soft"), (2.3, "splay"), (2.9, "open"), (3.4, "open"), (3.65, "fist"), (4.2, "soft")], "L", life=.1)

@clip("TouchFace", False, "keyed on 77_02: feels his own cheeks and jaw")
def _():
    c = still(3.2, 1.2); T, t = c.T, c.t; c.breathe(1.4, 1.6); c.gaze(x=4, y=curve([(0, 0), (1.2, 0), (1.7, 9), (2.3, -9), (2.8, 0), (3.2, 0)], T)); pat = curve([(0, 0), (.62, 0), (.80, 1), (.95, 0), (1.12, 1), (1.27, 0), (3.2, 0)], T); dr = curve([(0, 0), (1.35, 0), (2.3, 1), (3.2, 1)], T)
    for s, sg, d in (("L", 1, .06), ("R", -1, 0)):
        w = curve([(0, 0), (.08 + d, 0), (.60 + d, 1), (2.55, 1), (3.1, 0), (3.2, 0)], T); H = turn(c, "head", aim((-.16 * sg, .93, -.10), (.90 * sg, .12, .42))); q = on(c, "head", (.078 * sg, 1.602, .098)); q = q + mul(c.G[:, I["head"]], np.stack([sg * (.028 * pat - .016 * dr), -.040 * dr, .038 * dr], 1)); c.arm(s, q - mul(H, np.array([0, .130, -.036])) + np.sin(np.pi * np.clip(w, 0, 1))[:, None] * [.07 * sg, -.10, .10], (.42 * sg, -.9, .12), H, w)
    return c.hands([(0, "relaxed"), (.55, "open"), (1.4, "open"), (2.3, "soft"), (3.2, "relaxed")], life=.05)

@clip("Salute", False, "keyed on 77_02: fist to the heart")
def _():
    c = still(2.0, 1.4, L=(.09, .02), R=(-.09, .02)); T, t = c.T, c.t; w = curve([(0, 0), (.06, 0), (.34, 1), (1.45, 1), (1.9, 0), (2., 0)], T); hit = np.exp(-((t - .37) / .06) ** 2); c.bend("chest", -4 * w + 1.5 * hit); c.gaze(x=curve([(0, 0), (.3, -3), (.6, 5), (1.1, 5), (1.5, 0), (2, 0)], T))
    H = turn(c, "chest", aim((.93, .22, .10), (.05, .35, .93))); c.arm("R", on(c, "chest", (.075, 1.325, .165)) - mul(H, np.array([0, .085, -.055])), (-.92, -.30, .15), H, w); return c.hands([(0, "relaxed"), (.25, "fist"), (1.5, "fist"), (2, "relaxed")], "R").hands("relaxed", "L")

@clip("HitReact", False, "keyed on 77_02: struck from the front right")
def _():
    c = still(.8, .5); T, t = c.T, c.t; k = curve([(0, 0), (.09, 1.), (.17, .85), (.42, .2), (.8, 0)], T); lag = curve([(0, 0), (.05, -.15), (.15, 1.), (.3, .55), (.8, 0)], T); c.hip += np.stack([.02 * k, -.045 * curve([(0, 0), (.14, .6), (.26, 1), (.8, 0)], T), -.07 * curve([(0, 0), (.16, 1), (.4, .7), (.8, 0)], T)], 1)
    c.bend("hips", -4 * k, 6 * k); c.torso(x=-17 * k, y=20 * k, z=-7 * k); c.gaze(x=-6 * k + 20 * lag, y=-16 * lag, z=9 * lag)
    for s, sg in (("L", 1), ("R", -1)): c.arm(s, on(c, "chest", ((.40 if s == "R" else .33) * sg, 1.13 + (.07 if s == "R" else 0), .27)), (.7 * sg, -.4, -.6), None, .85 * lag.clip(0))
    c = c.soften(1.)
    footwork(c, [(0, .115, .035, 0, 12, 0)], [(0, -.11, 0, 0, 12, 0), (.04, -.11, 0, 0, 12, 6), (.13, -.12, -.09, .035, 12, 20), (.22, -.125, -.16, 0, 14, 6), (.45, -.125, -.16, 0, 14, 0), (.60, -.115, -.07, .03, 12, 14), (.78, -.11, 0, 0, 12, 0), (.8, -.11, 0, 0, 12, 0)]); return c.hands([(0, "relaxed"), (.12, "splay"), (.35, "soft"), (.8, "relaxed")])

@clip("Attack", False, "CMU 02_09 (swordplay), retimed: draws back and cuts across")
def _():
    c = calibrate(take("02_09", 3.9, 5.6, face="mean")).stance(L=(.24, .10), R=(-.18, -.14), toe=(26, 26), tall=False, lim=.12, ahead=.04); x = curve([(0, 2), (.18, 14), (.30, 21), (.38, 29), (.46, 37), (.56, 44), (.85, 49)], 26)
    c = c.warp(x); k = curve([(0, -10), (.18, 5), (.30, 28), (.37, 15), (.47, -42), (.60, -48), (.85, -25)], c.T); c.set_hand("R", c.G[:, I["hand_R"]] @ rotv(FWD, k))      # the wrist cocks, then the blade leads
    return c.coat(3).hands("grip", "R", life=.02).hands("soft", "L")

@clip("ShovelStrike", False, "keyed on 77_02: two-handed chop from over the left shoulder, contact at 0.293 s (44%)")
def _():
    T = 21; c = still(.667, .5, L=(.15, .13), R=(-.15, -.13), toe=(14, 24)); q = lambda *k: curve(list(k), T); e = .6667
    wind, hit = q((0, 0), (.15, 1), (.20, .85), (.293, 0), (e, 0)), q((0, 0), (.16, -.15), (.293, 1), (.36, 1.1), (.50, .5), (e, 0))
    c.hip += np.stack([0 * wind, .012 * wind - .075 * np.maximum(hit, 0), -.05 * wind + .07 * hit], 1); c.bend("hips", 0, 10 * wind - 6 * hit); c.torso(x=-13 * wind + 23 * hit, y=20 * wind - 9 * hit); c.gaze(x=4 * wind - 10 * hit, y=-26 * wind + 8 * hit)
    g = q((0, (-.17, 1.00, .21)), (.08, (-.10, 1.22, .27)), (.15, (.02, 1.43, .27)), (.22, (.0, 1.42, .35)), (.293, (-.02, 1.06, .36)), (.36, (-.03, .93, .33)), (.50, (-.10, .94, .26)), (e, (-.17, 1.00, .21)))
    u = unit(q((0, (.75, .38, .55)), (.08, (.62, .75, .15)), (.15, (.40, .74, -.57)), (.20, (.26, 1.0, -.10)), (.25, (.12, .75, .80)), (.293, (.04, -.06, 1.)), (.36, (.05, -.42, .90)), (.50, (.40, -.05, .85)), (e, (.75, .38, .55))))
    c.shaft(g, g + u * .42, (.75, -.45, -.3), (-.8, -.5, -.25), sm=1.); c.plant((.15, .13), (-.15, -.13), (14, 24), False); return c.hands("grip", life=0.)

@clip("Jump", False, "CMU 118_01 (jump), retimed; the rise itself is left to the game: at the top the feet hang at ground height")
def _():
    c = calibrate(take("118_01", 2.9, 4.5)); s = still((c.T - 1) / FPS, .5); P = c.P(); rise = np.maximum(0, np.minimum(P[:, I["toe_L"], 1], P[:, I["toe_R"], 1]) - BALL_Y); c.hip[:, 1] -= smooth(rise, .6); c.centre("feet"); c = c.blend(s, step(1.18, 1.6, c.t))
    x = curve([(0, 4.), (.14, 11.), (.26, 17.), (.45, 23.), (.66, 30.), (.80, 33.), (1.1, 46.)], 34); a = c.blend(s, 1 - step(3, 9, np.arange(c.T))); return a.warp(x).soften(1.).coat(3).hands([(0, "relaxed"), (.4, "open"), (1.1, "relaxed")])

@clip("Death", False, "CMU 90_18 (rug-pull fall): buckles, falls on the back and stays down")
def _():
    c = calibrate(take("90_18", .30, 2.3, face="start"), (0, 6)); T, t = c.T, c.t; P = c.P(); c.hip -= (P[0, I["toe_L"]] + P[0, I["toe_R"]]) / 2 * [1, 0, 1]; h = on(c, "foot_L", J0[I["foot_L"]] + R0[I["foot_L"]] @ HEEL), on(c, "foot_R", J0[I["foot_R"]] + R0[I["foot_R"]] @ (HEEL * [-1, 1, 1])); P = c.P()
    low = np.min([P[:, I[b], 1] - r for b, r in (("hips", .112), ("chest", .098), ("head", .095), ("toe_L", .008), ("toe_R", .008), ("shin_L", .055), ("shin_R", .055), ("hand_L", .025), ("hand_R", .025), ("forearm_L", .04), ("forearm_R", .04))] + [q[:, 1] for q in h], 0)
    c.hip[:, 1] -= smooth(np.minimum(low, .02), 1.2); s = still((T - 1) / FPS, .5); s.hip += c.hip[0] * [1, 0, 1] - s.hip[0] * [1, 0, 1]; c = c.blend(s, 1 - step(0, .28, t)); st = np.minimum(np.arange(T), 48.); c = c.warp(st)
    w = step(.80, 1.20, t); P = c.P(); feet = {x: (P[:, I[f"foot_{x}"]] - w[:, None] * [0, .018, 0], c.G[:, I[f"foot_{x}"]].copy()) for x in "LR"}      # settles: seat, back and head all on the ground
    c.hip[:, 1] -= .066 * w; c.bend("hips", 12 * w); c.bend("chest", -12 * w); c.gaze(x=-2 * w)
    for x in "LR": c.leg(x, *feet[x]); c.G[:, I[f"toe_{x}"]] = c.G[:, I[f"foot_{x}"]] @ LOC0[I[f"toe_{x}"]]
    l = lying((T - 1) / FPS)                                                       # the arms go limp beside him
    for sd, sg in (("L", 1), ("R", -1)): l.arm(sd, np.array([(.40 if sd == "L" else .33) * sg, .045, LIE - (.10 if sd == "L" else -.06)]), (.8 * sg, .1, -.5), aim((.30 * sg, -.05, .95), (.25 * sg, -.95, -.05)))
    c = c.blend(l, step(.80, 1.35, t), [f"{b}_{x}" for b in ("shoulder", "upper_arm", "forearm", "hand") for x in "LR"])
    return c.hands([(0, "relaxed"), (.5, "splay"), (1.2, "soft"), (2., "soft")])



# ------------------------------------------------------------------ writing
def thin(q, tol, isrot=True):
    """Indices to keep so that linear interpolation stays within tol (degrees or metres)."""
    T = len(q); keep = {0, T - 1}; st = [(0, T - 1)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        u = (np.arange(a + 1, b) - a) / (b - a); m = q[a] * (1 - u)[:, None] + q[b] * u[:, None]
        if isrot: m /= np.linalg.norm(m, axis=1, keepdims=True); e = np.degrees(2 * np.arccos(np.clip(np.abs((m * q[a + 1:b]).sum(1)), 0, 1)))
        else: e = np.linalg.norm(m - q[a + 1:b], axis=1)
        k = int(e.argmax())
        if e[k] > tol: k += a + 1; keep.add(k); st += [(a, k), (k, b)]
    return np.array(sorted(keep))


def tol(n):
    if n in ("hips", "spine") or n.startswith(("thigh", "shin")): return .16
    if n.startswith(("thumb", "index", "middle", "ring", "pinky")): return .9
    return .3


class Writer(Glb):
    """Glb.clip with key times per track, 16-bit rotations and shared accessors in one buffer view,
    so that half a hundred clips stay near a megabyte."""
    def __init__(self, name): super().__init__(name); self.seen = {}; self.keys = bytearray()

    def shared(self, a, kind, ct, norm=False, span=False):
        h = (a.tobytes(), kind)
        if h not in self.seen:
            while len(self.keys) % 4: self.keys.append(0)
            d = {"bufferView": -1, "byteOffset": len(self.keys), "componentType": ct, "count": len(a), "type": kind}
            if norm: d["normalized"] = True
            if span: d["min"], d["max"] = [round(float(a[0]), 5)], [round(float(a[-1]), 5)]
            self.keys += h[0]; self.j["accessors"].append(d); self.seen[h] = len(self.j["accessors"]) - 1
        return self.seen[h]

    def put(self, name, c):
        L = c.local(); s, ch = [], []
        for i, n in enumerate(NAMES):
            if n in SKIP: continue
            r = L[:, i]
            if np.abs(r - LOC0[i]).max() < .008: r = r @ rotv(LAT, .9)                    # importers drop tracks that never leave the rest pose
            q = quat(r); q = q * np.cumprod(np.r_[1, np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1)])[:, None]; k = thin(q, tol(n))
            if len(k) == 2 and np.abs(q[0] - q[-1]).max() < 1e-3: k = k[:1]
            self.track(s, ch, i, "rotation", k, np.round(q[k] * 32767).astype(np.int16), "VEC4", 5122, True)
        k = thin(c.hip, .0012, False); self.track(s, ch, 1, "translation", k, c.hip[k].astype(np.float32), "VEC3", 5126, False)     # always keyed at both ends, so it carries the length
        self.j.setdefault("animations", []).append({"name": name, "samplers": s, "channels": ch})

    def track(self, s, ch, bone, path, k, v, kind, ct, norm):
        ch.append({"sampler": len(s), "target": {"node": self.bones[bone], "path": path}})
        s.append({"input": self.shared((k / FPS).astype(np.float32), "SCALAR", 5126, span=True), "output": self.shared(v, kind, ct, norm)})

    def save(self, path):
        while len(self.bin) % 4: self.bin.append(0)
        self.j["bufferViews"].append({"buffer": 0, "byteOffset": len(self.bin), "byteLength": len(self.keys)}); self.bin += self.keys
        for a in self.j["accessors"]:
            if a["bufferView"] < 0: a["bufferView"] = len(self.j["bufferViews"]) - 1
        super().save(path)


# People at rest let their arms hang; captured actors in marker suits hold them off the body. Degrees brought in.
TUCK = dict(Idle=8, Idle_2=4, IdleOld=3, Listen=8, Walk=7, WalkF=5, WalkProud=7, WalkOld=4, Nod=8, ShakeHead=8, Run=3)


def tuck(c, deg):
    for sd, sg in (("L", -1), ("R", 1)): c.rot(f"upper_arm_{sd}", Ro.from_euler("z", sg * deg, degrees=True).as_matrix()); c.rot(f"forearm_{sd}", Ro.from_euler("z", -sg * deg * .35, degrees=True).as_matrix())
    return c


def build(only=()):
    g = Writer("Motion"); g.skeleton(NAMES, PARENT, J0, R0); rows = []
    for name, (fn, loop, src) in CLIPS.items():
        if only and name not in only: continue
        Clip.mode = "nearest"; c = fn()
        if name in TUCK: c = tuck(c, TUCK[name])
        if loop: c = seal(c)
        g.put(name, c); rows.append((name, c, loop, src))
    return g, rows


def seal(c):
    """First and last frame of a loop exactly alike."""
    c.G[-1] = c.G[0]; c.hip[-1] = c.hip[0]; return c


if __name__ == "__main__":
    only = [a for a in sys.argv[1:] if "=" not in a]; opt = dict(a.split("=") for a in sys.argv[1:] if "=" in a)
    g, rows = build(only); out = opt.get("out", OUT); g.save(out)
    for n, c, l, s in rows: print(f"{n:12s} {(c.T-1)/FPS:5.2f}s {'loop' if l else 'once'} {getattr(c,'v',0):.2f} m/s  hips {c.hip[:,1].min():.2f}..{c.hip[:,1].max():.2f}  {s}")
    print(out, os.path.getsize(out) // 1024, "KB")
