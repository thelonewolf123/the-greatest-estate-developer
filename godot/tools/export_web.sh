#!/bin/bash
# Builds the web release in three parts, each under GitHub's 100 MB limit:
#   site/index.pck   the game (loads before the title screen)
#   site/later.pck   everything under an assets/*/later/ folder (later chapters)
#   site/voices.pck  spoken lines
# The last two download behind the title screen (scripts/core/extra_packs.gd).
# Run from godot/.
set -e
cd "$(dirname "$0")/.."
python3 - <<'PY'
import glob, re
def files(pattern):
    return sorted(f for f in glob.glob(pattern, recursive=True) if not f.endswith(('.import', '.uid')))
p = 'export_presets.cfg'
s = open(p).read()
for name, pattern in [('Web voices', 'assets/voices/*.mp3'), ('Web later', 'assets/*/later/**/*.*')]:
    head = s.index('name="%s"' % name)
    lst = ', '.join('"res://%s"' % f for f in files(pattern))
    tail = s.index('export_files=', head)
    end = s.index(')', tail) + 1
    s = s[:tail] + 'export_files=PackedStringArray(%s)' % lst + s[end:]
open(p, 'w').write(s)
PY
godot --headless --export-release "Web" ../site/index.html
godot --headless --export-pack "Web voices" ../site/voices.pck
if ls assets/*/later/ >/dev/null 2>&1; then godot --headless --export-pack "Web later" ../site/later.pck; else rm -f ../site/later.pck; fi
for f in ../site/*.pck; do
  size=$(stat -c %s "$f")
  printf '%6.1f MB  %s\n' "$(echo "$size/1048576" | bc -l)" "$f"
  if [ "$size" -gt 95000000 ]; then echo "TOO BIG for GitHub (keep each pack under 95 MB): $f"; exit 1; fi
done
