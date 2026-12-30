# People

Everything here builds the realistic characters in `assets/people` from CC0
anatomy. Plain numpy, plus Blender's Python module (bpy) where cloth has to fall.

- Units are metres, +Y up, characters face +Z, feet on y = 0, resting in an A pose.
- `mh.py` base mesh (N = 19158 vertices, body is 0..13379, the rest are fitting
  helpers), morph targets, `Proxy` for CC0 fitted meshes (.mhclo).
- `rig.py` the skeleton. Old bone names are kept (hips spine chest head
  upper_arm_L forearm_L thigh_L shin_L foot_L ...), with neck, shoulder_, hand_,
  thumb1-3_, index1-3_, middle, ring, pinky, toe_, eye_ added. EVERY person has the
  same rest rotations (`rest()`); only joint positions differ. Clips are therefore
  shared: rotation tracks for all bones, and a position track for `hips` only.
- `skin.py` skin atlases, `parts.py` face shapes and eyes, `glb.py` the writer.
- `person.py` `Person(macro, details)`: `.v` morphed vertices (all N), `.n` body
  normals, `.J` joints, `.W` (N, bones) skin weights, `.q`/`.g` quads and their group.
  `add(mesh_name, prim)`, `save(path, name)`.

A prim is a dict: `mat` material name, `pos` (n,3), `nrm` (n,3), `uv` (n,2) with v
down, `tri` (t,3) counter-clockwise from outside, `W` (n, bones), optional `col` (n,4)
0..1, `uv2` (n,2), and for the Face mesh `morph`/`morphn` {shape: (n,3)}.

| material | shader | vertex colour | notes |
|---|---|---|---|
| Skin | skin.gdshader | occlusion, scalp, beard, lips | |
| Eye | eye.gdshader | - | |
| Mouth | standard | - | teeth.webp |
| HairMain, HairBeard, HairBrow, HairLash | hair.gdshader | occlusion, random, root-to-tip | one shared strand atlas |
| Cloth | cloth.gdshader | occlusion, region / 8, wear, free | one surface per outfit; region picks colour and fabric |

Tools: Blender's module lives in /opt/bpyenv (python3.11, bpy 5.0.1, numpy, scipy,
pillow). Run bpy scripts from /tmp with `/opt/bpyenv/bin/python -I`. Godot 4.8 is `godot`.
The game runs in WebGL2 (gl_compatibility): no compute, no subsurface, no screen reads.

- `shovels.py` Lloyd's two shovels, modelled and painted; `grip.py` fits his fingers round their shafts
  (Hands.CLASP); `tools.py` everything else people hold; `mend.py` finds scraps of cloth caught between
  an arm and the body.

## Building

    cd godot/asset-src/people
    PYTHONPATH=. OMP_NUM_THREADS=1 JOBS=3 /opt/bpyenv/bin/python people.py [ids]   # one to two minutes a person
    PYTHONPATH=. /opt/bpyenv/bin/python people.py --looks                          # colours, stances, resting faces and gear only
    python3 imports.py && (cd ../.. && godot --headless --import .)

- `PEOPLE_OUT=/some/folder` builds somewhere else, so the game's files stay whole meanwhile.
- Lloyd, Javier, the baron and the baroness are whole models. Everybody else is a dressed body (`body_<frame>_<outfit>`)
  and a head of the same frame (`head_<id>`), joined in the game; `who(...)` in `people.py` says which, with dye, stance,
  resting face and gear.
- What only later chapters need goes to `assets/people/later` (`LATER` in `people.py` and `beast_kit.py`): the web build
  fetches that folder behind the title screen. Look files up with `People.file()`.
- See them: `tools/people/stage.tscn` (one person or animal, any pose), `street.tscn` (in the game's own light),
  `portraits.tscn` (draws the pictures beside the lines).
