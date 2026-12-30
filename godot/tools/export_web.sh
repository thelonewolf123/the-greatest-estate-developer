#!/bin/bash
# Builds the web release in two parts: site/index.pck (the game) and
# site/voices.pck (spoken lines, fetched after the title screen by
# scripts/core/extra_packs.gd). Run from godot/.
set -e
cd "$(dirname "$0")/.."
godot --headless --export-release "Web" ../site/index.html
godot --headless --export-pack "Web voices" ../site/voices.pck
ls -la ../site/*.pck
