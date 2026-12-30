"""What the four-legged animals of the village share: gaits, breathing, straps cut to the body."""
from beast_kit import *

S = lambda u, k=1, o=0.: np.sin(2 * np.pi * (u * k + o))
def bump(u, a, b, soft=.3): w = (b - a) * soft; return smooth(a, a + w, u) * smooth(b, b - w, u)


class Quad:
    """Walks a rig named arm-fore-hand in front and thigh-shin-hock-foot behind.
    front/hind: which way the middle joint bends. Feet are the joints above the hoof or paw."""
    def __init__(self, rig, eye=None, axis=None, front=1, lids=158):
        self.r, self.eye, self.axis, self.front, self.lids = rig, eye, axis, front, lids; J = lambda n: rig.pos[rig.ix[n]]; self.H, self.F, self.T, self.K = J("hand_L"), J("foot_L"), J("thigh_L"), J("shin_L")

    def blink(self, P, a):
        from scipy.spatial.transform import Rotation
        for q, m in (("lid_L", 1), ("lid_R", -1)): ax = norm(np.cross(self.axis * V(m, 1, 1), V(0, 1, 0))); P.L[self.r.ix[q]] = Rotation.from_rotvec(ax * np.radians(self.lids * (1 - a))).as_matrix()
        return P

    def breathe(self, P, u, a=1., k=1): b = S(u, k); g = 1 + .014 * a * b; P.scale("spine", g, g, 1); P.scale("chest", 1 / g, 1 / g, 1); return b

    def feet(self, P, off=lambda f, m: ((0, 0, 0), 0), knee=24, wide=.12):
        """off(name, side) -> (offset from rest, pitch of the foot)."""
        for s, m in (("_L", 1), ("_R", -1)):
            d, t = off("hand", m); d = np.array(d, float); P.ik("arm" + s, "fore" + s, "hand" + s, self.H * (m, 1, 1) + d * (m, 1, 1), (.05 * m, 0, self.front), euler(t))
            d, t = off("foot", m); d = np.array(d, float); reach = d[2] / max(self.T[1] - self.F[1], .01); P.rot("thigh" + s, x=-np.degrees(np.arctan(reach)) * .62 - knee * d[1] / max(self.K[1] - self.F[1], .01)); P.ik("shin" + s, "hock" + s, "foot" + s, self.F * (m, 1, 1) + d * (m, 1, 1), (wide * m, 0, -1), euler(t))
        return P

    def gait(self, P, u, reach, lift, duty, ph, fold=60, roll=14):
        """ph: {hand, foot} phases of the left feet; the right ones are half a turn later."""
        def f(n, m):
            k = (u + ph[n] + (.5 if m < 0 else 0)) % 1
            if k < duty: t = k / duty; return (0, 0, reach * (.5 - t)), roll * smooth(.72, 1, t)
            t = (k - duty) / (1 - duty); a = np.sin(np.pi * t); return (0, lift * a ** .8, reach * (-.5 + smooth(0, 1, t))), roll * (1 - smooth(0, .2, t)) + fold * a * (1 - .5 * t) - 6 * bumpy(t)
        return self.feet(P, f)


def bumpy(t): return np.sin(np.pi * np.clip((t - .6) / .4, 0, 1))


def cut(body, c, nrm, up=(0, 1, 0), n=40, far=.5, a0=0., a1=360.):
    """Points where rays in a plane through c leave the body: the line a strap would lie along."""
    z = norm(V(*nrm)); x = norm(np.cross(V(*up), z)); y = np.cross(z, x); a = np.radians(np.linspace(a0, a1, n)); d = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y; lo = np.zeros(n); hi = np.full(n, far); c = V(*c)
    for _ in range(22): m = (lo + hi) / 2; q = body((c + d * m[:, None]).astype(F), False) < 0; lo = np.where(q, m, lo); hi = np.where(q, hi, m)
    return c + d * hi[:, None], d, z


def strap(rig, body, c, nrm, wide, mat="Strap", thick=.005, up=(0, 1, 0), n=40, far=.5, a0=0., a1=360., col=(1, 1, 1, 1), sharp=2.6, eps=.02):
    """A flat band round the body in a plane, weighted like the hide under it."""
    P, d, z = cut(body, c, nrm, up, n, far, a0, a1); out = P + d * thick; rows = [P + z * wide / 2 - d * .004, out + z * wide * .42, out - z * wide * .42, P - z * wide / 2 - d * .004]; prof = [d + z, d + z * .5, d - z * .5, d - z]
    pos = np.stack(rows, 1).reshape(-1, 3); nn = norm(np.stack(prof, 1)).reshape(-1, 3); k = len(rows); i = (np.arange(n - 1)[:, None] * k + np.arange(k - 1)[None]).reshape(-1)
    tri = np.concatenate([np.stack([i, i + 1, i + k + 1], 1), np.stack([i, i + k + 1, i + k], 1)]); f = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
    if (f * nn[tri[:, 0]]).sum() < 0: tri = tri[:, ::-1]
    W = 1 / (np.maximum(body.bone_dist(np.repeat(P, k, 0).astype(F), rig.names), 0) + eps) ** sharp; W[body.bone_dist(np.repeat(P, k, 0).astype(F), rig.names) > 8] = 0; W /= W.sum(1, keepdims=True); t = np.repeat(np.gradient(P, axis=0), k, 0); uv = np.stack(np.broadcast_arrays(np.linspace(0, 1, k)[None], np.linspace(0, 1, n)[:, None]), -1).reshape(-1, 2)
    return {"mat": mat, "pos": pos.astype(F), "nrm": nn, "uv": uv, "tan": np.concatenate([norm(t + 1e-6), np.ones((len(t), 1), F)], 1).astype(F), "tri": tri, "W": W, "col": np.tile(np.array(col, F), (len(pos), 1))}


def cord(rig, pts, r, bone, mat="Strap", seg=6, col=(1, 1, 1, 1)): return tube(np.asarray(pts, F), np.full(len(pts), r, F), rig.names, bone, mat, seg, col=col)


def blades(rig, roots, dirs, length, width, mat, rng, bend=(0, -.4, 0), rows=4, tint=None, W=None, bone=None):
    """Thin tapering strips: mane hairs and tail feathers. Two sided."""
    ps = []
    for i, (a, d) in enumerate(zip(roots, dirs)):
        t = np.linspace(0, 1, rows)[:, None]; L = length[i]; pts = a + norm(d) * t * L + V(*bend) * t * t * L; r = width[i] * (1 - t[:, 0] ** 1.6 * .92); g = 1. if tint is None else tint[i]; ps.append(tube(pts.astype(F), r, rig.names, bone if W is None else np.repeat(W[i][None], rows, 0), mat, 4, .35, col=(g, g, g, 1)))
    return join(*ps)
