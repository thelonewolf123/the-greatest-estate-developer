"""Writes the .import settings of everything in assets/people: pictures lossy with
mipmaps, models without shadow copies. Run after adding files, then `godot --headless --import`."""
import glob, os, re, hashlib
D = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../assets/people"))
TEX = {"compress/mode": "1", "mipmaps/generate": "true", "detect_3d/compress_to": "0", "process/fix_alpha_border": "true"}
Q = {"_n.webp": "0.86", "_cloth.webp": "0.84", "strands.webp": "0.90", "eye.webp": "0.92"}
GLB = {"meshes/create_shadow_meshes": "false", "meshes/generate_lods": "true", "meshes/light_baking": "0", "animation/import": "false"}


def put(fn, want):
    s = open(fn).read() if os.path.exists(fn) else ""
    if not s: s = f'[remap]\n\nimporter="{"scene" if fn.endswith(".glb.import") else "texture"}"\n\n[deps]\n\nsource_file="res://assets/people/{os.path.relpath(fn, D)[:-7]}"\n\n[params]\n\n'
    t = s
    for k, v in want.items():
        t = re.sub(rf"(?m)^{re.escape(k)}=.*$", f"{k}={v}", t) if re.search(rf"(?m)^{re.escape(k)}=", t) else t.rstrip("\n") + f"\n{k}={v}\n"
    if t != s: open(fn, "w").write(t); return 1
    return 0


n = 0
for f in sorted(glob.glob(f"{D}/**/*.webp", recursive=True)):
    if f.endswith("fabrics.webp"): continue
    q = next((v for k, v in Q.items() if f.endswith(k)), "0.82"); n += put(f + ".import", {**TEX, "compress/lossy_quality": q})
for f in sorted(glob.glob(f"{D}/**/*.glb", recursive=True)):
    if os.path.basename(f) == "motion.glb": n += put(f + ".import", {"animation/remove_immutable_tracks": "false", "animation/import": "true"}); continue
    beast = os.path.exists(f[:-4] + ".webp"); n += put(f + ".import", {**GLB, **({"animation/import": "true"} if beast else {})})
print(n, "changed")
