#!/usr/bin/env bash
# Pull ready-made models from free libraries (assets/library/manifest.json)
# into assets/models/<name>.glb, then import them. See docs/model_library.md.
#   tools/fetch_models.sh              # fetch everything new or changed
#   tools/fetch_models.sh --dry-run    # show what would happen, touch nothing
#   tools/fetch_models.sh --update     # re-download to notice changed sources
#   tools/fetch_models.sh crate lamp   # only these entries
# Needs curl (and Blender on PATH for .blend sources). Works with any URL the
# machine can reach.
set -uo pipefail
cd "$(dirname "$0")/.."
G="${GODOT:-godot}"
timeout "${FETCH_TIMEOUT:-1800}" "$G" --headless -s tools/fetch_models.gd -- "$@"
rc=$?
case " $* " in
  *" --dry-run "*|*" -n "*) ;;
  *) timeout 600 "$G" --headless --import >/dev/null 2>&1 || true ;;
esac
exit $rc
