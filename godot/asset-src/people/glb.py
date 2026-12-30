"""A small GLB writer: skinned meshes with morph targets, several materials,
vertex colours, and optional animation clips."""
import json, struct
import numpy as np


def quat(R):
    """Rotation matrices (...,3,3) to xyzw quaternions."""
    from scipy.spatial.transform import Rotation
    return Rotation.from_matrix(np.asarray(R).reshape(-1, 3, 3)).as_quat().reshape(*np.shape(R)[:-2], 4)


class Glb:
    def __init__(self, name):
        self.j = {"asset": {"version": "2.0", "generator": "estate people"}, "scene": 0, "scenes": [{"nodes": []}], "nodes": [],
                  "meshes": [], "materials": [], "accessors": [], "bufferViews": [], "buffers": [{}]}
        self.bin = bytearray(); self.name = name; self.mats = {}

    def acc(self, a, kind, ct, target=None, norm=False, minmax=False):
        a = np.ascontiguousarray(a)
        while len(self.bin) % 4: self.bin.append(0)
        bv = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": a.nbytes}
        if target: bv["target"] = target
        self.bin += a.tobytes(); self.j["bufferViews"].append(bv)
        d = {"bufferView": len(self.j["bufferViews"]) - 1, "componentType": ct, "count": len(a), "type": kind}
        if norm: d["normalized"] = True
        if minmax: d["min"], d["max"] = np.atleast_1d(a.min(0)).tolist(), np.atleast_1d(a.max(0)).tolist()
        self.j["accessors"].append(d); return len(self.j["accessors"]) - 1

    def mat(self, name):
        if name not in self.mats:
            self.mats[name] = len(self.j["materials"]); self.j["materials"].append({"name": name, "pbrMetallicRoughness": {"metallicFactor": 0}, "doubleSided": name.startswith("Hair")})
        return self.mats[name]

    def skeleton(self, names, parents, pos, R):
        """pos (nb,3) and R (nb,3,3) are global rest transforms."""
        q0 = len(self.j["nodes"]); q = []
        for i, n in enumerate(names):
            p = parents[i]
            if p < 0: t, r = pos[i], R[i]
            else: t, r = R[p].T @ (pos[i] - pos[p]), R[p].T @ R[i]
            self.j["nodes"].append({"name": n, "translation": t.tolist(), "rotation": quat(r).tolist()}); q.append(q0 + i)
        for i, p in enumerate(parents):
            if p >= 0: self.j["nodes"][q0 + p].setdefault("children", []).append(q0 + i)
        ib = np.zeros((len(names), 4, 4), np.float32)
        for i in range(len(names)):
            m = np.eye(4); m[:3, :3] = R[i].T; m[:3, 3] = -R[i].T @ pos[i]; ib[i] = m.T
        self.j["skins"] = [{"joints": q, "skeleton": q0, "inverseBindMatrices": self.acc(ib.reshape(-1, 16), "MAT4", 5126)}]
        self.bones = q; self.arm = len(self.j["nodes"])
        self.j["nodes"].append({"name": self.name, "children": [q0]}); self.j["scenes"][0]["nodes"].append(self.arm)

    def mesh(self, name, prims, shapes=()):
        """prims: dicts with mat, pos, nrm, uv, tri, W (n,nb) and optional col (n,4), uv2, tan, morph {shape: dpos} , morphn."""
        out = []
        for p in prims:
            at = {"POSITION": self.acc(p["pos"].astype(np.float32), "VEC3", 5126, 34962, minmax=True), "NORMAL": self.acc(p["nrm"].astype(np.float32), "VEC3", 5126, 34962)}
            if "uv" in p: at["TEXCOORD_0"] = self.acc(p["uv"].astype(np.float32), "VEC2", 5126, 34962)
            if "uv2" in p: at["TEXCOORD_1"] = self.acc(p["uv2"].astype(np.float32), "VEC2", 5126, 34962)
            if "tan" in p: at["TANGENT"] = self.acc(p["tan"].astype(np.float32), "VEC4", 5126, 34962)
            if "col" in p: at["COLOR_0"] = self.acc(np.clip(p["col"] * 255 + .5, 0, 255).astype(np.uint8), "VEC4", 5121, 34962, True)
            if "W" in p:
                k = np.argsort(-p["W"], 1)[:, :4]; w = np.take_along_axis(p["W"], k, 1); w[w < .004] = 0; w /= np.maximum(w.sum(1, keepdims=True), 1e-9); k[w == 0] = 0
                at["JOINTS_0"] = self.acc(k.astype(np.uint8), "VEC4", 5121, 34962); at["WEIGHTS_0"] = self.acc(w.astype(np.float32), "VEC4", 5126, 34962)
            d = {"attributes": at, "indices": self.acc(p["tri"].reshape(-1).astype(np.uint32), "SCALAR", 5125, 34963), "material": self.mat(p["mat"])}
            if shapes:
                d["targets"] = []
                for s in shapes:
                    dp = p.get("morph", {}).get(s, np.zeros_like(p["pos"])); dn = p.get("morphn", {}).get(s, np.zeros_like(p["pos"]))
                    d["targets"].append({"POSITION": self.acc(dp.astype(np.float32), "VEC3", 5126, 34962, minmax=True), "NORMAL": self.acc(dn.astype(np.float32), "VEC3", 5126, 34962)})
            out.append(d)
        m = {"name": name, "primitives": out}
        if shapes: m["extras"] = {"targetNames": list(shapes)}; m["weights"] = [0.] * len(shapes)
        self.j["meshes"].append(m)
        node = {"name": name, "mesh": len(self.j["meshes"]) - 1}
        if "skins" in self.j: node["skin"] = 0
        self.j["nodes"].append(node); i = len(self.j["nodes"]) - 1
        if hasattr(self, "arm"): self.j["nodes"][self.arm]["children"].append(i)
        else: self.j["scenes"][0]["nodes"].append(i)

    def clip(self, name, times, tracks):
        """tracks: {(bone, 'rotation'|'translation'): array (nt,4|3)}"""
        t = self.acc(np.asarray(times, np.float32), "SCALAR", 5126, minmax=True); s, c = [], []
        for (bone, path), v in tracks.items():
            c.append({"sampler": len(s), "target": {"node": self.bones[bone], "path": path}})
            s.append({"input": t, "output": self.acc(np.asarray(v, np.float32), "VEC4" if path == "rotation" else "VEC3", 5126), "interpolation": "LINEAR"})
        self.j.setdefault("animations", []).append({"name": name, "samplers": s, "channels": c})

    def save(self, path):
        while len(self.bin) % 4: self.bin.append(0)
        self.j["buffers"][0]["byteLength"] = len(self.bin)
        if not self.j["materials"]: del self.j["materials"]
        js = json.dumps(self.j, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(self.bin))); f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js)
            f.write(struct.pack("<II", len(self.bin), 0x004E4942)); f.write(self.bin)
