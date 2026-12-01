#!/usr/bin/env bash
# One-time (per container) setup for the Blender prop workflow: a venv with Blender's
# Python module (bpy), Pillow and numpy. Prints the python path to use.
#   tools/blender/setup.sh            # creates ${BPY_VENV:-/tmp/bpy-venv}
set -euo pipefail
VENV="${BPY_VENV:-/tmp/bpy-venv}"
if [[ ! -x "$VENV/bin/python" ]] || ! "$VENV/bin/python" -c "import bpy, PIL, numpy" 2>/dev/null; then
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install -q bpy pillow numpy
fi
"$VENV/bin/python" -c "import bpy; print('bpy', bpy.app.version_string)"
echo "python: $VENV/bin/python"
