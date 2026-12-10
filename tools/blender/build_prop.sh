#!/usr/bin/env bash
# Build one Blender prop and review-render it beside the factory model it replaces.
#   tools/blender/build_prop.sh <name> [floor|wall] [outdir]
# <name> is tools/blender/props/<name>.py (and the factory model assets/models/<name>.res).
# Output goes to build/blender/<name>/ (gitignored): <name>.glb, textures, review_*.png.
# Nothing is copied into assets/models/ here; that is a separate, deliberate step (see
# .claude/skills/blender-props/SKILL.md) because a GLB replaces the factory model in-game.
set -euo pipefail
cd "$(dirname "$0")/../.."
NAME="${1:?usage: tools/blender/build_prop.sh <name> [floor|wall] [outdir]}"
MODE="${2:-floor}"
OUT="${3:-build/blender/$NAME}"
VENV="${BPY_VENV:-/tmp/bpy-venv}"
tools/blender/setup.sh >/dev/null
mkdir -p "$OUT"
timeout 600 "$VENV/bin/python" -I "tools/blender/props/$NAME.py" -- "$OUT"
if [[ -f /opt/lavapipe/lvp_icd.json && -z "${DISPLAY_GPU:-}" ]]; then export VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json; fi
# Refresh Godot's class cache (autoloads fail to parse on a stale one); ~15 s.
timeout 300 "${GODOT:-godot}" --headless --import >/dev/null 2>&1 || true
FAC="$NAME"; [[ -f "assets/models/$NAME.res" ]] || FAC="-"
timeout 600 xvfb-run -a -s "-screen 0 1280x720x24" "${GODOT:-godot}" --rendering-driver vulkan \
  -s tools/blender/render_props.gd -- "$OUT" "$OUT/$NAME.glb" "$FAC" "$MODE" 2>&1 | grep -E "glb|saved|SCRIPT|Parse" || true
echo "review images: $OUT/review_*.png"
