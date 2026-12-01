# Handoff: Arthur's first-person body (branch `claude/art-player-body`)

**What it is for.** The user asked for a fully articulated character model of Arthur, built with
the Blender workflow, for a game played entirely in first person. In first person it gives
the player legs, boots and a coat front when looking down, and a full-body shadow. The head
and arms are drawn only into the shadow; the visible hands stay the existing viewmodel
(`anim/hand_rig.gd`, 1.5x scale). The full rig also covers any later mirror, cutscene or
reflection shot.

**Status.** Review stage. The review sheet has been shown to the user. **Nothing is adopted
into the game yet** and the user has not approved the look. Per the blender-props skill, get
approval before copying the GLB into `assets/models/`. No PR is open yet.

## What exists
| File | What |
|---|---|
| `tools/blender/characters/arthur.py` | Builds the GLB with bpy. A skin-modifier body, subdivided, hands-only decimation, automatic weights; split into `BodyHead`, `BodyArms`, `BodyTorso` and `BodyLegs`. Hand-weighted `CoatSkirt` (open front), `Collar`, `Cap`, `Buttons` (ray-cast onto the coat) and `Eyes`. Procedural Pillow textures. |
| `tools/blender/build_character.sh` | `tools/blender/build_character.sh arthur` builds to `build/blender/arthur/` (gitignored) and renders the review in about 30 s. |
| `tools/blender/render_character.gd` | Review renders: rest front, side and back, walk, crouch, reach (left fist, right hand open), face and hands close-ups, and first person at 50, 72 and 88 degrees. Prints the bone list, any missing humanoid-profile bones and the triangle counts. |
| Blender workflow (merged in from `claude/exciting-mendel-3ww6ku`, not on main yet) | `.claude/skills/blender-props/SKILL.md`, `tools/blender/{setup.sh,prop_kit.py,build_prop.sh,render_props.gd}`. Run `tools/blender/setup.sh` once per container. |

**Conventions.**
- glTF/Godot space: +Y up, metres, the model **faces +Z**, his left is +X, the origin is between the feet.
- A-pose rest. Height 1.83 m, eyes at 1.72 m (= `player.gd` `EYE`).
- The player faces -Z, so the body needs a 180-degree turn when parented to the player.
- Bone axes come from Blender: local +Y runs along the bone, +Z is the roll vector (forward for limbs and spine, the palm side for fingers), so +X rotation is flexion. Knees bend with negative X.

## Done
- 56 bones, exactly Godot's `SkeletonProfileHumanoid` set; the render reports none missing. Every vertex is weighted.
- About 11.7k triangles: arms 5.1k, legs 3.0k, head 1.5k, torso 0.9k, the rest small.
- Poses checked in renders: walk, deep crouch with the hips lowered, reach, fist, open hand, head turn, jaw.
- First person works with the body **0.16 m behind the camera** (`FP_BACK` in the render script). Without the offset, the camera sits inside the collar.

## Not done
- No integration: nothing in `player/`, no walk or idle animation, no hiding or offset in game, no shadow check in a real scene.
- Tests: `tests/body_rig_tests.gd` (standalone, 12 checks on the built GLB, skips if none; wired into `tools/run_all_tests.sh`). After adopting, point it at `assets/models/arthur.glb` (it already looks there first) and add in-game checks (body_rig.gd offset, shadow-only parts).
- The finger bones are rolled to match `anim/hand_pose.gd` flexion (+X toward the palm), but nothing drives them from HandPose data yet. The mapping is a 90-degree turn about X (hand -Z along the bone corresponds to the body's +Y).

## Known problems
- The face is minimal: dot eyes, a round nose, a beard drawn by per-face material.
- The material edges (beard, cuffs, boot tops) are ragged, because materials change face by face.
- The coat is rigid weights, with no cloth simulation. A wide stride or sitting is untested. There is a visible ledge where the coat skirt's top meets the torso.
- The materials are plain GLB `StandardMaterial3D`, not the painterly shader. The skill's note on re-skinning GLB materials applies.
- Age is unresolved: the prologue implies Arthur is in his fifties; open PR #16's character bible says 41. The body is age-neutral.
- All renders are lavapipe stills in a test rig: the look on a real GPU and the motion are unchecked.

## Next three steps
1. **Get the user's verdict** on the review sheet (rebuild with `build_character.sh arthur` and send the `review_*.png`). Fix what they ask, in `arthur.py`.
2. **Adopt and integrate:**
   - Copy the GLB to `assets/models/arthur.glb` and import it.
   - Add `anim/body_rig.gd`: it loads the model under `player`, turns it 180 degrees, offsets it 0.16 m back, sets `BodyHead`, `BodyArms`, `Cap`, `Eyes` and `Collar` to `SHADOWS_ONLY`, and lets the body follow yaw (not pitch).
   - Add tests, and run `SKIP_DOTNET=1 tools/run_all_tests.sh`.
3. **Animate:**
   - A procedural walk, driven by `player.velocity`, the same cadence as the head bob, and respecting `reduce_motion`.
   - Idle breathing.
   - A crouch or kneel for tide pools.
   - Check the legs and shadow in the cottage and on the causeway with `tests/screenshot.gd`.

   Then open the PR "Art: Arthur first-person body" and tell Admin.
