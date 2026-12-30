"""Builds the animals in assets/people. All are original designs.

    cd /tmp && /opt/bpyenv/bin/python -I .../asset-src/people/beasts.py [hamster ant serpent hippo gravelback donkey hen dog]

beast_quad.py holds the walk of the four-legged ones. beast_kit.py is the workshop: distance fields blended into a body, meshed, thinned,
unwrapped, then relief, occlusion and paint baked straight from the field; plus the rig,
two-bone reaching and the glb writer. One file per animal holds its anatomy, paint and
clips. beast_fur_strands.py makes the two small fur textures. In the game,
scripts/people/beast.gd dresses the models and grows the coats from fur.gdshader."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ALL = ["hamster", "ant", "serpent", "hippo", "gravelback", "donkey", "hen", "dog"]
for name in ["fur_strands"] + (sys.argv[1:] or ALL):
    print(name); subprocess.run([sys.executable, "-I", os.path.join(HERE, f"beast_{name}.py")], check=True)
