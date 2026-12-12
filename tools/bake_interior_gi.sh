#!/usr/bin/env bash
# Bake the interiors' VoxelGI data (software Vulkan is fine, about a minute per room).
#   tools/bake_interior_gi.sh [Cottage WatchRoom LanternRoom]
# Run tools/build_assets.sh assets first if the interior scenes changed, then bake, then commit
# scenes/interiors/*_gi.res.
set -euo pipefail
cd "$(dirname "$0")/.."
G="${GODOT:-godot}"
if [[ -f /opt/lavapipe/lvp_icd.json ]]; then export VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json; fi
timeout "${STAGE_TIMEOUT:-1800}" xvfb-run -a -s "-screen 0 640x360x24" "$G" --rendering-driver vulkan -s tools/bake_interior_gi.gd -- "$@"
