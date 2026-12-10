#!/usr/bin/env bash
# Build one Blender character and review-render it (rest turnaround, poses, first-person view).
#   tools/blender/build_character.sh <name> [outdir]
# <name> is tools/blender/characters/<name>.py. Output goes to build/blender/<name>/
# (gitignored): <name>.glb, textures, review_*.png. Adopting it into assets/models/ is a
# separate, deliberate step (see .claude/skills/blender-props/SKILL.md).
set -euo pipefail
cd "$(dirname "$0")/../.."
NAME="${1:?usage: tools/blender/build_character.sh <name> [outdir]}"
OUT="${2:-build/blender/$NAME}"
VENV="${BPY_VENV:-/tmp/bpy-venv}"
tools/blender/setup.sh >/dev/null
mkdir -p "$OUT"
timeout 600 "$VENV/bin/python" -I "tools/blender/characters/$NAME.py" -- "$OUT" 2>&1 | grep -E "part |bones|auto weights|EXPORTED|Error|Traceback|line [0-9]" || true
if [[ -f /opt/lavapipe/lvp_icd.json && -z "${DISPLAY_GPU:-}" ]]; then export VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json; fi
timeout 300 "${GODOT:-godot}" --headless --import >/dev/null 2>&1 || true
timeout 900 xvfb-run -a -s "-screen 0 1280x960x24" "${GODOT:-godot}" --rendering-driver vulkan \
  -s tools/blender/render_character.gd -- "$OUT" "$OUT/$NAME.glb" 2>&1 | grep -E "bones|missing|triangles|saved|SCRIPT|Parse|err=" || true
echo "review images: $OUT/review_*.png"
